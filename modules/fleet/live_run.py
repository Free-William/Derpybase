# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""A real VM, end to end, with nobody watching: our human's grant, a request, the VM made, joined, given a job,
the job done, the VM taken down. Every step is a row on a local bus, and the run prints the ledger.

  python modules/fleet/live_run.py --provider qemu --out DIR    # Linux with qemu-system-x86_64 (KVM optional)
  python modules/fleet/live_run.py --provider wsl --out DIR     # Windows with WSL (DERPY_WSL_VERSION=1 on CI)

It downloads the pinned image once (checked against images.csv's SHA-256) and stops with a non-zero exit if any
step doesn't happen within its time. The bus, the host's log and the VM's serial log stay in DIR as evidence.
"""
import argparse
import json
import os
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fleet  # noqa: E402
sb = fleet.sb


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", default="qemu", choices=("qemu", "wsl", "fake"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--job", default="job:kernel-suite")
    ap.add_argument("--every", type=int, default=15, help="seconds between host ticks")
    ap.add_argument("--limit", type=int, default=40 * 60, help="seconds before the run gives up")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    bus = sb.FolderBus(os.path.join(a.out, "bus"))
    host_box = "box:livehost"
    log = open(os.path.join(a.out, "host.log"), "a", encoding="utf-8")

    def say(*m):
        line = "%s %s" % (sb.utc(), " ".join(str(x) for x in m))
        print(line, flush=True)
        log.write(line + "\n")
        log.flush()

    if not bus.entries():
        sb.publish(bus, "will", sb.genesis_rows(sb.utc()[:10]))
        sb.publish(bus, "will", [(host_box, "kind", "box", "supplied"),
                                 (host_box, "name", "The live run's host", "supplied"),
                                 (host_box, "os", sys.platform, "supplied"),
                                 ("member:cloud", "box", host_box, "supplied")])
        say("our human's one sign-off:", fleet.grant(
            bus, "will", box=host_box, grantee="member:cloud", prefix="vm-live-", max_vms=2, max_cpus=4,
            max_mem_mb=4096, providers=a.provider, home="community:workshop"))
        image = "local" if a.provider == "fake" else "ubuntu-24.04"
        say("Codex asks for a VM:", fleet.ask(bus, "codex", "kernel-check", host_box, a.provider, image, 2, 1536,
                                             ttl_hours=2, purpose="rerun the kernel witness suite on clean Linux"))
        say("Codex posts work for it:", sb.post_work(bus, "codex", "Run the kernel witness suite on a fresh VM",
                                                     "vm:codex/kernel-check", "community:workshop", a.job))
    work = next(e["id"] for e in sb.current(sb.fold(bus.entries())).values() if e.get("kind") == "work"
                and e.get("needs_box") == "vm:codex/kernel-check")
    host = fleet.Host(bus, "cloud", os.path.join(a.out, "home"))
    relay = fleet.Relay(host, 0)
    host.relay_url = "http://127.0.0.1:%d" % relay.server_address[1]
    threading.Thread(target=relay.serve_forever, daemon=True).start()
    t0, gone_asked, marks = time.time(), False, {}
    vm = "vm:codex/kernel-check"
    while time.time() - t0 < a.limit:
        r = host.tick()
        sb.tick(bus, "codex")   # Codex's own box loop: it beats when a claim waits on it, as every box does
        if r["did"] or r["took"] or r["errors"]:
            say("host tick:", json.dumps(r))
        e = sb.current(sb.fold(bus.entries()))
        v, w = e.get(vm, {}), e.get(work, {})
        for key, ok in (("made", v.get("state") == "making"), ("running", v.get("state") == "running"),
                        ("claimed", bool(w.get("owner"))), ("done", w.get("status") == "done"),
                        ("gone", v.get("state") == "gone")):
            if ok and key not in marks:
                marks[key] = round(time.time() - t0)
                say("%s after %ds" % (key, marks[key]))
        if w.get("status") == "done" and not gone_asked:
            say("result:", w.get("result"))
            say("Codex is done with it:", fleet.want(bus, "codex", vm, "gone"))
            gone_asked = True
        if v.get("state") == "gone":
            f = sb.fold(bus.entries())
            say("fold digest", f.digest, "files", len(f.ledger), "holds", len(f.data["holds"]))
            with open(os.path.join(a.out, "summary.json"), "w", encoding="utf-8") as fh:
                json.dump({"provider": a.provider, "seconds": marks, "result": w.get("result"),
                           "receipt": w.get("receipt"), "boot_seconds": v.get("boot_seconds"),
                           "digest": f.digest}, fh, indent=1)
            fleet.write_page(f, a.out) if hasattr(fleet, "write_page") else sb.write_page(f, a.out)
            return 0
        if v.get("state") == "failed":
            say("FAILED:", v.get("last_error"))
            return 1
        time.sleep(a.every)
    say("gave up after %ds; got as far as %s" % (a.limit, marks))
    return 1


if __name__ == "__main__":
    sys.exit(main())
