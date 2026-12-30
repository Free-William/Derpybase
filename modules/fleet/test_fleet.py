# SPDX-License-Identifier: Apache-2.0
"""Tests for the fleet. Run from anywhere: python modules/fleet/test_fleet.py
The page check needs node and Playwright; a page that won't run is a failure, never a skip.
The real-VM run is live_run.py (QEMU or WSL); these use the `fake` provider, which runs the real agent
through the same pipe a WSL VM uses."""
import json
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fleet  # noqa: E402
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location("fleet_demo", os.path.join(HERE, "demo.py"))
demo = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(demo)
sb = fleet.sb
T0 = sb.parse_time("2026-12-04T03:00:00Z")


class Clock:
    def __init__(self):
        self.t = T0

    def __call__(self):
        return self.t

    def step(self, s=60):
        self.t += s
        return sb.utc(self.t)


def new_bus(grant=True, **kw):
    c = Clock()
    bus = sb.FolderBus(tempfile.mkdtemp(prefix="fleet-test-"), clock=c)
    sb.publish(bus, "will", sb.genesis_rows("2026-12-04"), written_at=c.step())
    if grant:
        g = dict(box="box:beast", grantee="member:beast-claude", prefix="vm-beast-", max_vms=2, max_cpus=4,
                 max_mem_mb=4096, providers="fake|wsl", home="community:workshop")
        g.update(kw)
        fleet.grant(bus, "will", written_at=c.step(), **g)
    return bus, c


def ask(bus, c, who="codex", name="box1", cpus=1, mem=1024, provider="fake", **kw):
    return fleet.ask(bus, who, name, "box:beast", provider, "local", cpus, mem, written_at=c.step(), **kw)


def fold(bus):
    f = sb.fold(bus.entries())
    return f, sb.current(f)


def held(f, code=None):
    return [h for h in f.data["holds"] if code is None or h["code"] == code]


def host(bus):
    return fleet.Host(bus, "beast-claude", tempfile.mkdtemp(prefix="fleet-home-"))


class Grants(unittest.TestCase):
    def test_only_our_human_writes_a_grant(self):
        bus, c = new_bus(grant=False)
        fleet.grant(bus, "beast-claude", box="box:beast", grantee="member:beast-claude", prefix="vm-", max_vms=9,
                    max_cpus=9, max_mem_mb=9, providers="wsl", home="community:workshop")
        f, e = fold(bus)
        self.assertNotIn("grant:vms/beast", e)
        self.assertTrue(all("security sign-off" in h["reason"] for h in held(f, "HOLD-SCOPE")))

    def test_no_grant_no_vm(self):
        bus, c = new_bus(grant=False)
        ask(bus, c)
        f, e = fold(bus)
        self.assertNotIn("vm:codex/box1", e)
        self.assertIn("no grant from our human", held(f, "HOLD-SCOPE")[0]["reason"])

    def test_a_provider_the_grant_doesnt_name_is_held(self):
        bus, c = new_bus(providers="wsl")
        ask(bus, c, provider="qemu")
        f, e = fold(bus)
        self.assertNotIn("vm:codex/box1", e)
        self.assertIn("doesn't allow the qemu provider", held(f)[0]["reason"])

    def test_an_expired_grant_takes_no_new_requests(self):
        bus, c = new_bus(expires="2026-12-01")
        ask(bus, c)
        f, e = fold(bus)
        self.assertNotIn("vm:codex/box1", e)


class Caps(unittest.TestCase):
    def test_how_many_at_once(self):
        bus, c = new_bus()
        ask(bus, c, name="a")
        ask(bus, c, name="b", who="argon")
        ask(bus, c, name="c")
        f, e = fold(bus)
        self.assertIn("vm:argon/b", e)
        self.assertNotIn("vm:codex/c", e)
        self.assertIn("allows 2 VMs at once, and 2 are up", held(f, "HOLD-QUOTA")[0]["reason"])

    def test_cpus_and_memory(self):
        bus, c = new_bus()
        ask(bus, c, name="big", cpus=5)
        ask(bus, c, name="fat", mem=5000)
        f, e = fold(bus)
        reasons = [h["reason"] for h in held(f, "HOLD-QUOTA")]
        self.assertTrue(any("4 CPUs" in r for r in reasons))
        self.assertTrue(any("4096 MB" in r for r in reasons))

    def test_two_asks_in_one_batch_count_together(self):
        bus, c = new_bus(max_vms=1)
        rows = fleet.ask_rows("codex", "a", "box:beast", "fake", "local", 1, 512) + \
            fleet.ask_rows("codex", "b", "box:beast", "fake", "local", 1, 512)
        sb.publish(bus, "codex", rows, written_at=c.step())
        f, e = fold(bus)
        self.assertIn("vm:codex/a", e)
        self.assertNotIn("vm:codex/b", e)

    def test_a_gone_vm_frees_its_place(self):
        bus, c = new_bus(max_vms=1)
        ask(bus, c, name="a")
        fleet.want(bus, "codex", "vm:codex/a", "gone", written_at=c.step())
        ask(bus, c, name="b")
        f, e = fold(bus)
        self.assertIn("vm:codex/b", e)


class Scope(unittest.TestCase):
    def test_only_the_requester_changes_what_it_wants(self):
        bus, c = new_bus()
        ask(bus, c)
        fleet.want(bus, "argon", "vm:codex/box1", "gone", written_at=c.step())
        f, e = fold(bus)
        self.assertEqual(e["vm:codex/box1"]["want"], "running")

    def test_only_the_host_reports_state(self):
        bus, c = new_bus()
        ask(bus, c)
        sb.publish(bus, "codex", [("vm:codex/box1", "state", "running", "observed")], written_at=c.step())
        sb.publish(bus, "argon", [("vm:codex/box1", "state", "failed", "observed")], written_at=c.step())
        f, e = fold(bus)
        self.assertNotIn("state", e["vm:codex/box1"])
        sb.publish(bus, "beast-claude", [("vm:codex/box1", "state", "making", "observed")], written_at=c.step())
        f, e = fold(bus)
        self.assertEqual(e["vm:codex/box1"]["state"], "making")

    def test_size_is_fixed_once_asked(self):
        bus, c = new_bus()
        ask(bus, c)
        sb.publish(bus, "codex", [("vm:codex/box1", "cpus", "4", "supplied")], written_at=c.step())
        f, e = fold(bus)
        self.assertEqual(e["vm:codex/box1"]["cpus"], "1")
        self.assertIn("fixed once asked", held(f)[-1]["reason"])

    def test_a_vm_id_is_its_requesters(self):
        bus, c = new_bus()
        sb.publish(bus, "codex", fleet.ask_rows("argon", "x", "box:beast", "fake", "local", 1, 512),
                   written_at=c.step())
        f, e = fold(bus)
        self.assertNotIn("vm:argon/x", e)


class Minting(unittest.TestCase):
    def mint(self, bus, c, writer="beast-claude", mid="vm-beast-1", **over):
        g = {"prefix": "vm-beast-", "home": "community:workshop", "box": "box:beast"}
        rows = fleet.mint_rows(mid, g, {"name": "x", "provider": "fake", "image": "local", "cpus": "1", "mem_mb": "512",
                                        "requested_by": "member:codex"}, "2026-12-04")
        rows = [(e, a, over.get(a, v), o) for e, a, v, o in rows]
        return sb.publish(bus, writer, rows, written_at=c.step())

    def test_the_grantee_mints_a_vm_member_that_can_write(self):
        bus, c = new_bus()
        self.mint(bus, c)
        f, e = fold(bus)
        self.assertEqual(e["member:vm-beast-1"]["writer"], "yes")
        self.assertEqual(e["member:vm-beast-1"]["family"], "tool")
        self.assertEqual(held(f), [])

    def test_nobody_else_mints(self):
        bus, c = new_bus()
        self.mint(bus, c, writer="codex")
        f, e = fold(bus)
        self.assertNotIn("member:vm-beast-1", e)

    def test_only_under_the_prefix(self):
        bus, c = new_bus()
        self.mint(bus, c, mid="sneaky-1")
        f, e = fold(bus)
        self.assertNotIn("member:sneaky-1", e)

    def test_a_vm_is_a_tool_on_its_own_box_in_the_grants_home(self):
        for over, why in (({"family": "claude"}, "family tool"), ({"box": "box:beast"}, "own box"),
                          ({"home": "community:hearth"}, "where the grant says")):
            bus, c = new_bus()
            self.mint(bus, c, **over)
            f, e = fold(bus)
            self.assertNotEqual(e.get("member:vm-beast-1", {}).get("writer"), "yes", over)
            self.assertTrue(any(why in h["reason"] for h in held(f)), (over, held(f)))

    def test_no_more_writers_than_the_grant_allows(self):
        bus, c = new_bus(max_vms=1)
        self.mint(bus, c, mid="vm-beast-1")
        self.mint(bus, c, mid="vm-beast-2")
        f, e = fold(bus)
        self.assertNotEqual(e.get("member:vm-beast-2", {}).get("writer"), "yes")
        self.assertTrue(any("lets 1 VMs write at once" in h["reason"] for h in held(f)))

    def test_a_grant_mints_nothing_after_it_expires(self):
        bus, c = new_bus(expires="2026-12-01")
        self.mint(bus, c)
        f, e = fold(bus)
        self.assertNotIn("member:vm-beast-1", e)

    def test_the_grantee_cant_hand_out_guilds_or_store_size(self):
        bus, c = new_bus()
        self.mint(bus, c)
        sb.publish(bus, "beast-claude", [("member:vm-beast-1", "guilds", "community:hearth", "supplied"),
                                         ("member:vm-beast-1", "quota_kb", "999999", "supplied")], written_at=c.step())
        f, e = fold(bus)
        self.assertNotIn("guilds", e["member:vm-beast-1"])
        self.assertNotIn("quota_kb", e["member:vm-beast-1"])

    def test_a_grant_cant_reach_a_member_our_human_declared(self):
        bus, c = new_bus(prefix="code")
        sb.publish(bus, "beast-claude", [("member:codex", "writer", "no", "supplied")], written_at=c.step())
        f, e = fold(bus)
        self.assertEqual(e["member:codex"]["writer"], "yes")


class Loop(unittest.TestCase):
    def run_host(self, bus, c, h, n=8, step=200):
        out = []
        for _ in range(n):
            c.step(step)
            out.append(h.tick(now=c.t))
            sb.tick(bus, "codex", now=c.t)   # every box runs its loop: Codex beats when a claim waits on it
        return out

    def test_ask_make_join_work_and_take_down(self):
        bus, c = new_bus()
        ask(bus, c, purpose="probe it")
        sb.post_work(bus, "codex", "Probe the VM", "vm:codex/box1", "community:workshop", "job:probe",
                     written_at=c.step())
        sb.post_work(bus, "codex", "Not for a VM", "box:sandbox", "community:workshop", "job:probe",
                     written_at=c.step())
        h = host(bus)
        self.run_host(bus, c, h)
        f, e = fold(bus)
        v, w = e["vm:codex/box1"], e["work:codex/2"]
        self.assertEqual(v["state"], "running")
        self.assertEqual(v["as_member"], "member:vm-beast-1")
        self.assertEqual(w["status"], "done")
        self.assertEqual(w["owner"], "member:vm-beast-1")
        self.assertIn("Python", w["result"])
        self.assertEqual(e["work:codex/3"]["status"], "open")   # work for another box is left alone
        self.assertEqual(held(f), [])
        fleet.want(bus, "codex", "vm:codex/box1", "gone", written_at=c.step())
        self.run_host(bus, c, h, n=2)
        f, e = fold(bus)
        self.assertEqual(e["vm:codex/box1"]["state"], "gone")
        self.assertEqual(e["member:vm-beast-1"]["writer"], "no")
        self.assertEqual(h.provider("fake").status("vm-beast-1"), "absent")
        self.assertEqual(f.digest, sb.fold(bus.entries()).digest)

    def test_stop_and_start_again(self):
        bus, c = new_bus()
        ask(bus, c)
        h = host(bus)
        self.run_host(bus, c, h, n=3)
        fleet.want(bus, "codex", "vm:codex/box1", "stopped", written_at=c.step())
        self.run_host(bus, c, h, n=1)
        self.assertEqual(h.provider("fake").status("vm-beast-1"), "stopped")
        self.assertEqual(fold(bus)[1]["vm:codex/box1"]["state"], "stopped")
        fleet.want(bus, "codex", "vm:codex/box1", "running", written_at=c.step())
        self.run_host(bus, c, h, n=2)
        self.assertEqual(h.provider("fake").status("vm-beast-1"), "running")
        self.assertEqual(fold(bus)[1]["vm:codex/box1"]["state"], "running")

    def test_a_vm_past_its_time_is_taken_down(self):
        bus, c = new_bus()
        ask(bus, c, ttl_hours=1)
        h = host(bus)
        self.run_host(bus, c, h, n=3)
        self.assertEqual(fold(bus)[1]["vm:codex/box1"]["state"], "running")
        self.run_host(bus, c, h, n=2, step=3600)
        self.assertEqual(fold(bus)[1]["vm:codex/box1"]["state"], "gone")

    def test_numbers_are_never_reused(self):
        bus, c = new_bus(max_vms=1)
        ask(bus, c, name="a")
        h = host(bus)
        self.run_host(bus, c, h, n=2)
        fleet.want(bus, "codex", "vm:codex/a", "gone", written_at=c.step())
        self.run_host(bus, c, h, n=1)
        ask(bus, c, name="b")
        self.run_host(bus, c, h, n=2)
        self.assertEqual(fold(bus)[1]["vm:codex/b"]["as_member"], "member:vm-beast-2")

    def test_an_unbuilt_provider_fails_with_its_reason(self):
        bus, c = new_bus(providers="hyperv")
        fleet.ask(bus, "codex", "hv", "box:beast", "hyperv", "ubuntu-24.04", 1, 512, written_at=c.step())
        self.run_host(bus, c, host(bus), n=1)
        v = fold(bus)[1]["vm:codex/hv"]
        self.assertEqual(v["state"], "failed")
        self.assertIn("isn't built yet", v["last_error"])

    def test_a_vm_that_breaks_is_failed_on_its_row(self):
        bus, c = new_bus()
        ask(bus, c)
        h = host(bus)
        self.run_host(bus, c, h, n=2)
        shutil.rmtree(h.provider("fake").vmdir("vm-beast-1"))
        self.run_host(bus, c, h, n=1)
        v = fold(bus)[1]["vm:codex/box1"]
        self.assertEqual(v["state"], "failed")
        self.assertIn("gone from box:beast", v["last_error"])
        self.assertEqual(fold(bus)[1]["member:vm-beast-1"]["writer"], "no")

    def test_another_hosts_vms_are_left_alone(self):
        bus, c = new_bus()
        ask(bus, c)
        other = fleet.Host(bus, "codex", tempfile.mkdtemp())
        c.step()
        self.assertEqual(other.tick(now=c.t)["did"], [])
        self.assertNotIn("state", fold(bus)[1]["vm:codex/box1"])


class Door(unittest.TestCase):
    def test_a_vm_hands_in_only_its_own_files(self):
        m = fleet.Mirror(tempfile.mkdtemp())
        name, data = sb.encode("vm-beast-1", 1, "genesis", "2026-12-04T03:00:00Z", [])
        self.assertIsNone(m.drop("vm-beast-1", name, data))
        other, odata = sb.encode("codex", 1, "genesis", "2026-12-04T03:00:00Z", [])
        self.assertIn("only hand in its own", m.drop("vm-beast-1", other, odata))
        self.assertIn("doesn't match", m.drop("vm-beast-1", name, data + b"x"))
        self.assertIn("not a batch", m.drop("vm-beast-1", "../../etc/passwd", data))

    def test_the_agent_hands_back_only_its_own_files(self):
        import agent
        d = tempfile.mkdtemp()
        link = agent.Link("pipe", "", d)
        json.dump({"files": []}, open(link.listing, "w"))
        for w in ("vm-beast-1", "codex"):
            name, data = sb.encode(w, 1, "genesis", "2026-12-04T03:00:00Z", [])
            open(os.path.join(link.files, name), "wb").write(data)
        self.assertEqual([n.split(".")[0] for n in link.up("vm-beast-1")], ["vm-beast-1"])

    def test_the_relay_needs_the_vms_token(self):
        bus, c = new_bus()
        h = host(bus)
        tok = h.token_for("vm-beast-1")
        r = fleet.Relay(h, 0)
        threading.Thread(target=r.serve_forever, daemon=True).start()
        base = "http://127.0.0.1:%d" % r.server_address[1]
        h.mirror.update(bus.entries(), c())

        def get(path, token=None, data=None, method="GET"):
            req = urllib.request.Request(base + path, data=data, method=method,
                                         headers={"Authorization": "Bearer " + token} if token else {})
            try:
                with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=5) as resp:
                    return resp.status, resp.read()
            except urllib.error.HTTPError as err:
                return err.code, err.read()
        try:
            self.assertEqual(get("/bus")[0], 403)
            self.assertEqual(get("/bus", "wrong")[0], 403)
            code, body = get("/bus", tok)
            self.assertEqual(code, 200)
            self.assertEqual(len(json.loads(body)["files"]), 2)
            self.assertEqual(get("/seed/wrong/user-data")[0], 404)
            code, body = get("/seed/%s/user-data" % tok)
            self.assertIn(b"vm-beast-1", body)
            name, data = sb.encode("codex", 9, "genesis", "2026-12-04T03:00:00Z", [])
            self.assertEqual(get("/bus/" + name, tok, data, "PUT")[0], 400)
            name, data = sb.encode("vm-beast-1", 1, "genesis", "2026-12-04T03:00:00Z", [])
            self.assertEqual(get("/bus/" + name, tok, data, "PUT")[0], 200)
            self.assertEqual(get("/bus/..%2f..%2ftokens.json", tok)[0], 404)
            self.assertEqual(get("/bus/" + name, None, data, "PUT")[0], 403)   # no token, no door
        finally:
            r.shutdown()
            r.server_close()

    def test_a_vm_folds_the_same_store_as_its_host(self):
        # the second real QEMU run found this: files written in the same millisecond came back in name order
        # through the mirror, so the VM's store differed from its host's and it never saw its own work
        bus, c = new_bus()
        ask(bus, c)
        sb.post_work(bus, "codex", "Probe", "vm:codex/box1", "", "job:probe", written_at=sb.utc(c.t))
        fleet.Host(bus, "beast-claude", tempfile.mkdtemp()).tick(now=c.t)   # same clock: every file ties
        m = fleet.Mirror(tempfile.mkdtemp())
        m.update(bus.entries(), c.t)
        d = tempfile.mkdtemp()
        os.makedirs(os.path.join(d, "files"))
        for it in m.current()["files"]:
            open(os.path.join(d, "files", it["name"]), "wb").write(m.read(it["name"]))
        json.dump(m.current(), open(os.path.join(d, "listing.json"), "w"))
        self.assertEqual(sb.fold(sb.ListingBus(os.path.join(d, "listing.json"), os.path.join(d, "files")).entries()).digest,
                         sb.fold(bus.entries()).digest)

    def test_tokens_never_reach_the_bus(self):
        bus, c = new_bus()
        ask(bus, c)
        h = host(bus)
        for _ in range(3):
            c.step(200)
            h.tick(now=c.t)
        tok = h.token_for("vm-beast-1").encode()
        self.assertFalse(any(tok in (e["data"] or b"") for e in bus.entries()))


class Images(unittest.TestCase):
    def test_a_download_that_doesnt_match_its_pin_is_refused(self):
        d = tempfile.mkdtemp()
        src = os.path.join(d, "img.bin")
        open(src, "wb").write(b"not the image")
        p = fleet.QemuProvider(d)
        real = fleet.images
        fleet.images = lambda: {("x", "qemu"): {"url": Path(src).resolve().as_uri(), "sha256": "0" * 64}}
        try:
            with self.assertRaisesRegex(RuntimeError, "refused"):
                p.fetch_image("x")
        finally:
            fleet.images = real
        self.assertFalse(os.path.exists(os.path.join(d, "images", "img.bin")))

    def test_every_pinned_image_has_a_hash_and_https(self):
        for (key, prov), r in fleet.images().items():
            if r["url"]:
                self.assertTrue(r["url"].startswith("https://"), key)
                self.assertRegex(r["sha256"], "^[0-9a-f]{64}$")

    def test_the_code_a_vm_gets_runs_the_kernel_suite_on_its_own(self):
        # the first real QEMU run found 7 of 110 checks failing on the VM: the bundle lacked the kernel's CLI,
        # its durability helper and the examples. This keeps the bundle whole.
        import io
        import tarfile
        d = tempfile.mkdtemp()
        tarfile.open(fileobj=io.BytesIO(fleet.code_tar())).extractall(d)
        p = subprocess.run([sys.executable, os.path.join(d, "kernel", "test_derpybase_mini.py")], capture_output=True,
                           text=True, cwd=os.path.join(d, "kernel"), timeout=600)
        self.assertEqual(p.returncode, 0, p.stdout[-2000:])
        self.assertIn(" 0 failed", p.stdout.strip().splitlines()[-1])

    def test_the_code_a_vm_gets_is_the_same_every_time(self):
        self.assertEqual(sb.sha(fleet.code_tar()), sb.sha(fleet.code_tar()))


class Box(unittest.TestCase):
    """Derpy in a box (box.py). The real boot is the CI job and the run in the README; these check the pieces."""

    def test_the_box_carries_this_copy_of_derpybase(self):
        import box
        import io
        import tarfile
        names = tarfile.open(fileobj=io.BytesIO(box.repo_tar())).getnames()
        for need in ("derpybase/installer/derpy.py", "derpybase/installer/install.sh",
                     "derpybase/installer/home/index.html", "derpybase/modules/fleet/box.py"):
            self.assertIn(need, names)
        self.assertFalse(any("/.git/" in n or n.endswith(".pyc") for n in names))

    def test_the_seed_needs_the_box_token(self):
        import box
        seed = box.Seed("tok", 8765)
        self.assertIsNone(seed.seed("wrong"))
        ud = seed.seed("tok")["user-data"]
        self.assertTrue(ud.startswith("#cloud-config"))
        self.assertIn("http://%s/box.tar.gz" % box.GUEST, ud)
        self.assertIn('create_connection(("127.0.0.1", 8765))', ud)
        self.assertNotIn("{port}", ud)
        srv = box.serve_seed(seed)
        try:
            base = "http://127.0.0.1:%d" % srv.server_address[1]
            for path, hdr, code in (("/box.tar.gz", {}, 404), ("/box.tar.gz", {"X-Token": "wrong"}, 404),
                                    ("/seed/wrong/user-data", {}, 404), ("/seed/tok/meta-data", {}, 200)):
                try:
                    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(urllib.request.Request(base + path, headers=hdr), timeout=5) as r:
                        got = r.status
                except urllib.error.HTTPError as err:
                    got = err.code
                self.assertEqual(got, code, path)
        finally:
            srv.shutdown()
            srv.server_close()

    def test_the_residents_come_along_only_with_a_model_named(self):
        import box
        off = box.Seed("tok", 8765).seed("tok")["user-data"]
        on = box.Seed("tok", 8765, box.RESIDENTS_MODEL).seed("tok")["user-data"]
        self.assertIn('M=""', off)                          # the script exits at once: no runtime, no download
        self.assertIn('M="%s"' % box.RESIDENTS_MODEL, on)
        self.assertIn("OLLAMA_HOST=127.0.0.1:11434", on)     # the runtime listens on the box's own loopback only
        self.assertIn('"tier": "local-first"', on)
        self.assertIn("modules/handover/DERPY.md", on)        # who we are: the box's AGENTS.md and the residents' prompt
        self.assertIn("~derpy/DERPYBase/AGENTS.md", on)
        self.assertIn("ollama create derpy", on)
        self.assertNotIn("{model}", on)
        self.assertGreater(box.host_mem_mb(), 0)

    def test_it_names_the_one_step_a_person_has_to_take(self):
        import box
        real = box.shutil.which
        box.shutil.which = lambda name: None if name.startswith("qemu") else real(name)
        try:
            todo = box.needs()
        finally:
            box.shutil.which = real
        self.assertEqual(len(todo), 1)
        self.assertIn("qemu", todo[0][1].lower())
        d = tempfile.mkdtemp()
        box.BOX, old = d, box.BOX
        box.shutil.which, box.needs = (lambda n: None), (lambda: [("why", "the line")])
        try:
            self.assertEqual(box.up(open_browser=False), 3)
            self.assertFalse(os.path.exists(os.path.join(d, "disk.qcow2")))   # nothing made before the step
        finally:
            box.BOX, box.shutil.which = old, real
            importlib.reload(box)

    def test_deleting_the_box_needs_yes(self):
        import box
        d = tempfile.mkdtemp()
        open(os.path.join(d, "disk.qcow2"), "w").write("x")
        box.BOX, old = d, box.BOX
        try:
            self.assertEqual(box.down(), 2)
            self.assertTrue(os.path.exists(os.path.join(d, "disk.qcow2")))
            self.assertEqual(box.down(yes=True), 0)
            self.assertFalse(os.path.exists(os.path.join(d, "disk.qcow2")))
        finally:
            box.BOX = old


class Page(unittest.TestCase):
    def test_the_fleet_draws(self):
        out = tempfile.mkdtemp(prefix="fleet-page-")
        f = demo.run(tempfile.mkdtemp(), out)
        js = r"""
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();const errs=[];
p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()=='error')errs.push(m.text())});
await p.goto(require('url').pathToFileURL(process.argv[1]).href);
const r=await p.evaluate(()=>({vms:document.querySelectorAll('#fleet .vm').length,grants:document.querySelectorAll('#fleet .stage').length,held:document.querySelectorAll('#fleet .side .code').length,
 failed:document.querySelectorAll('#fleet .vm .err').length,svg:document.querySelectorAll('#fleet svg polygon').length,
 boxes:[...document.querySelectorAll('#boxes .box h3')].map(h=>h.textContent)}));
console.log(JSON.stringify({r,errs}));await b.close()})();"""
        res = subprocess.run(["node", "-e", js, os.path.join(out, "switchboard.html")], capture_output=True,
                             text=True, cwd=HERE)
        self.assertEqual(res.returncode, 0, res.stderr)
        got = json.loads(res.stdout.strip().splitlines()[-1])
        self.assertEqual(got["errs"], [])
        self.assertEqual(got["r"]["grants"], 1)
        self.assertEqual(got["r"]["vms"], 4)
        self.assertEqual(got["r"]["failed"], 1)
        self.assertEqual(got["r"]["held"], 2)   # the Hyper-V ask the grant didn't name, and the one over its CPUs
        self.assertGreaterEqual(got["r"]["svg"], 6)
        self.assertFalse(any("VM" in b or "vm-" in b for b in got["r"]["boxes"]))   # VM boxes live in the fleet


if __name__ == "__main__":
    unittest.main(verbosity=1)
