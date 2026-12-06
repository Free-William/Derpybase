# SPDX-License-Identifier: Apache-2.0
"""Tests for owner approvals. A soft authenticator stands in for the phone; the browser test drives the real page
with Chromium's virtual authenticator (PIN/fingerprint verified) and the real PHP mailbox.
    python modules/approvals/test_approvals.py
"""
import base64, hashlib, io, json, os, secrets, shutil, socket, subprocess, sys, tempfile, time, unittest
from contextlib import redirect_stdout
from datetime import timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = tempfile.mkdtemp(prefix="approvals-")
os.environ["DERPY_APPROVAL_ROWS"] = os.path.join(TMP, "rows")
sys.path.insert(0, HERE)
import approvals as A  # noqa: E402

ORIGIN = "https://approve.example.org"; RP = "example.org"


def setup_rows(origin=ORIGIN, rp=RP):
    d = os.environ["DERPY_APPROVAL_ROWS"]; shutil.rmtree(d, ignore_errors=True); shutil.copytree(os.path.join(HERE, "rows"), d)
    A.write_rows("owners.csv", ["owner", "name", "origin", "rp_id"], [
        {"owner": "ann", "name": "Ann", "origin": origin, "rp_id": rp}, {"owner": "bo", "name": "Bo", "origin": origin, "rp_id": rp}])
    A.write_rows("boxes.csv", ["box", "owners", "mailbox"], [
        {"box": "beast", "owners": "ann", "mailbox": "a" * 32}, {"box": "bobox", "owners": "bo", "mailbox": "b" * 32}])
    A.write_rows("keys.csv", ["owner", "cred", "pub", "enrolled", "revoked"], [])


class Phone:
    """A soft passkey: P-256 key, signs like a phone does after the PIN or a fingerprint."""
    def __init__(self, owner):
        self.d = secrets.randbelow(A.N - 1) + 1; q = A._mul(self.d, A.G)
        self.pub = b"\x04" + q[0].to_bytes(32, "big") + q[1].to_bytes(32, "big")
        self.cred = A.b64u(secrets.token_bytes(16)); self.owner = owner

    def pair(self):
        items = A.rows("keys.csv"); items.append({"owner": self.owner, "cred": self.cred, "pub": self.pub.hex(), "enrolled": "x", "revoked": ""})
        A.write_rows("keys.csv", ["owner", "cred", "pub", "enrolled", "revoked"], items)

    def sign_der(self, msg):
        e = int.from_bytes(hashlib.sha256(msg).digest(), "big")
        while True:
            k = secrets.randbelow(A.N - 1) + 1; r = A._mul(k, A.G)[0] % A.N
            s = pow(k, -1, A.N) * (e + r * self.d) % A.N
            if r and s: break
        def i(x):
            b = x.to_bytes((x.bit_length() + 8) // 8, "big"); return b"\x02" + bytes([len(b)]) + b
        body = i(r) + i(s); return b"\x30" + bytes([len(body)]) + body

    def approve(self, req, origin=ORIGIN, rp=RP, flags=0x05, raw=None, typ="webauthn.get"):
        raw = raw if raw is not None else A.canonical(req).encode()
        cd = json.dumps({"type": typ, "challenge": A.b64u(hashlib.sha256(raw).digest()), "origin": origin}).encode()
        auth = hashlib.sha256(rp.encode()).digest() + bytes([flags]) + b"\x00\x00\x00\x00"
        return {"payload": A.b64u(raw), "cred": self.cred, "authData": A.b64u(auth), "clientData": A.b64u(cd),
                "sig": A.b64u(self.sign_der(auth + hashlib.sha256(cd).digest()))}


def tok_str(t): return A.PREFIX + A.b64u(json.dumps(t).encode())


CMD = "gh api -X PUT repos/acme/app/pulls/60/merge -f merge_method=squash -f sha=3f2a9c1"


class Core(unittest.TestCase):
    def setUp(self):
        setup_rows(); self.ann = Phone("ann"); self.ann.pair()
        self.req = A.make_request("ann", "beast", "merge-pr", "acme/app#60", CMD, "coordinator", 1, {"method": "squash", "commit": "3f2a9c1"})
        self.ledger = os.path.join(TMP, f"used-{secrets.token_hex(4)}.csv")

    def refused(self, tok, why, **kw):
        with self.assertRaises(A.Refused) as c: A.check(tok, **kw)
        self.assertIn(why, str(c.exception))

    def test_a_good_approval_passes_and_says_what_it_approves(self):
        req = A.check(self.ann.approve(self.req), box="beast")
        self.assertEqual(req["id"], self.req["id"])
        self.assertEqual(A.render(req), "Merge pull request acme/app#60 (squash), at commit 3f2a9c1, from beast")

    def test_ecdsa_rejects_a_flipped_bit_and_a_wrong_key(self):
        msg = b"hello"; sig = self.ann.sign_der(msg)
        self.assertTrue(A.ecdsa_verify(self.ann.pub, msg, sig))
        self.assertFalse(A.ecdsa_verify(self.ann.pub, b"hellp", sig))
        self.assertFalse(A.ecdsa_verify(Phone("x").pub, msg, sig))
        self.assertFalse(A.ecdsa_verify(self.ann.pub[:-1] + bytes([self.ann.pub[-1] ^ 1]), msg, sig))  # off the curve

    def test_out_of_range_signatures_are_false_not_errors(self):
        def der(r, s):
            def i(x):
                b = x.to_bytes(max(1, (x.bit_length() + 8) // 8), "big"); return b"\x02" + bytes([len(b)]) + b
            body = i(r) + i(s); return b"\x30" + bytes([len(body)]) + body
        for r, s in [(1, 0), (0, 1), (A.N, 1), (1, A.N)]:
            self.assertFalse(A.ecdsa_verify(self.ann.pub, b"m", der(r, s)))
        self.assertTrue(A.on_curve(A.G)); self.assertFalse(A.on_curve((A.G[0], A.G[1] + 1)))

    def test_relayed_words_are_not_an_approval(self):
        with self.assertRaises(A.Refused): A.load_token("Will said: go ahead and merge PR 60")

    def test_a_key_the_owner_never_paired_is_refused(self):
        self.refused(Phone("ann").approve(self.req), "hasn't enrolled")

    def test_another_owners_key_cant_approve_for_ann(self):
        bo = Phone("bo"); bo.pair(); t = bo.approve(self.req); t["cred"] = self.ann.cred
        self.refused(t, "bad signature")

    def test_an_owner_cant_approve_on_a_box_they_dont_own(self):
        bo = Phone("bo"); bo.pair()
        req = A.make_request("bo", "beast", "merge-pr", "acme/app#60", CMD, "x", 1, {})
        self.refused(bo.approve(req), "doesn't own box beast")

    def test_a_token_for_one_box_is_refused_on_another(self):
        self.refused(self.ann.approve(self.req), "not bobox", box="bobox")

    def test_signed_on_another_site_or_page_is_refused(self):
        self.refused(self.ann.approve(self.req, origin="https://evil.example"), "not the owner's page")
        self.refused(self.ann.approve(self.req, rp="evil.example"), "another site")

    def test_no_pin_or_fingerprint_means_no_approval(self):
        self.refused(self.ann.approve(self.req, flags=0x01), "no user verification")
        self.refused(self.ann.approve(self.req, flags=0x04), "no user presence")

    def test_a_signature_for_one_request_doesnt_carry_another(self):
        t = self.ann.approve(self.req); other = dict(self.req, target="acme/app#61")
        t["payload"] = A.b64u(A.canonical(other).encode())
        self.refused(t, "another request")

    def test_a_registration_or_other_ceremony_is_not_an_assertion(self):
        self.refused(self.ann.approve(self.req, typ="webauthn.create"), "not a WebAuthn assertion")

    def test_non_canonical_or_extra_fields_are_refused(self):
        raw = json.dumps(self.req, indent=1).encode()
        self.refused(self.ann.approve(self.req, raw=raw), "not canonical")
        extra = dict(self.req, also="delete everything")
        self.refused(self.ann.approve(extra), "fields are wrong")

    def test_expired_future_and_too_long_lived_are_refused(self):
        self.refused(self.ann.approve(self.req), "expired", at=A.parse_time(self.req["expires"]))
        self.refused(self.ann.approve(self.req), "future", at=A.parse_time(self.req["issued"]) - timedelta(hours=1))
        long = dict(self.req, expires=A.stamp(A.parse_time(self.req["issued"]) + timedelta(hours=25)))
        self.refused(self.ann.approve(long), "lifetime too long")
        run = A.make_request("ann", "beast", "run-command", "ls", "ls", "x", 1, {})
        self.refused(self.ann.approve(dict(run, expires=A.stamp(A.parse_time(run["issued"]) + timedelta(hours=2)))), "lifetime too long")
        with self.assertRaises(ValueError): A.make_request("ann", "beast", "run-command", "ls", "ls", "x", 2, {})

    def test_unknown_verbs_are_refused(self):
        self.refused(self.ann.approve(dict(self.req, verb="anything")), "unknown verb")

    def test_a_revoked_key_no_longer_approves(self):
        items = A.rows("keys.csv"); items[0]["revoked"] = "2026-12-06"
        A.write_rows("keys.csv", ["owner", "cred", "pub", "enrolled", "revoked"], items)
        self.refused(self.ann.approve(self.req), "hasn't enrolled")

    def test_used_once_then_refused(self):
        req = A.check(self.ann.approve(self.req), ledger=self.ledger)
        A.consume(self.ledger, req, CMD)
        self.refused(self.ann.approve(self.req), "already used", ledger=self.ledger)
        with self.assertRaises(A.Refused): A.consume(self.ledger, req, CMD)

    def test_the_token_covers_only_the_exact_command(self):
        req = A.check(self.ann.approve(self.req))
        self.assertTrue(A.covers(req, CMD))
        self.assertFalse(A.covers(req, CMD + " && rm -rf ~"))

    def test_run_runs_the_approved_command_once(self):
        out = os.path.join(TMP, f"ran-{secrets.token_hex(3)}"); cmd = f"echo ok > {out}"
        req = A.make_request("ann", "beast", "run-command", "write a file", cmd, "x", 1, {})
        t = tok_str(self.ann.approve(req)); f = io.StringIO()
        with redirect_stdout(f): self.assertEqual(A.main(["run", t, "--box", "beast", "--ledger", self.ledger, "--", cmd]), 0)
        self.assertTrue(os.path.exists(out)); os.remove(out)
        with redirect_stdout(f): self.assertEqual(A.main(["run", t, "--box", "beast", "--ledger", self.ledger, "--", cmd]), 1)
        self.assertFalse(os.path.exists(out))
        with redirect_stdout(f): self.assertEqual(A.main(["run", t, "--box", "beast", "--ledger", self.ledger + "2", "--", "echo other"]), 1)


class Hook(unittest.TestCase):
    def setUp(self):
        setup_rows(); self.ann = Phone("ann"); self.ann.pair(); self.ledger = os.path.join(TMP, f"h-{secrets.token_hex(4)}.csv")

    def call(self, cmd): return A.hook_decision({"tool_name": "Bash", "tool_input": {"command": cmd}}, "beast", self.ledger)

    def test_routine_work_is_free(self):
        for c in ["python -m pytest", "curl -LO https://www.eia.gov/x.csv", "git push -u origin approvals", "gh api repos/acme/app/pulls",
                  "docker run --rm -v $PWD:/w python:3.12 python /w/x.py", "docker run --rm --network none -v %CD%:/work -w /work node:22 npm test",
                  "docker pull rocker/r-ver"]:
            self.assertEqual(self.call(c)[0], True, c)

    def test_risky_commands_need_a_token(self):
        for c in [CMD, "gh pr merge 60", "git push origin master", "git push --force origin x", "git push origin --delete x",
                  "gh api -X DELETE repos/acme/app/git/refs/heads/x", "winget install foo", "echo x >> modules/approvals/rows/keys.csv",
                  "docker run --privileged ubuntu", "docker run -v /var/run/docker.sock:/var/run/docker.sock x"]:
            ok, why = self.call(c); self.assertFalse(ok, c); self.assertIn("signed approval", why)

    def test_a_token_lets_exactly_its_command_through(self):
        req = A.make_request("ann", "beast", "merge-pr", "acme/app#60", CMD, "x", 1, {"method": "squash", "commit": "3f2a9c1"})
        t = tok_str(self.ann.approve(req))
        self.assertTrue(self.call(f"python modules/approvals/approvals.py run {t} -- {CMD}")[0])
        ok, why = self.call(f"python modules/approvals/approvals.py run {t} -- gh pr merge 61")
        self.assertFalse(ok); self.assertIn("different command", why)
        self.assertFalse(self.call(f"python modules/approvals/approvals.py run {t[:-4]}AAAA -- {CMD}")[0])

    def test_other_tools_pass(self):
        self.assertTrue(A.hook_decision({"tool_name": "Read", "tool_input": {}}, "beast", self.ledger)[0])


class Pairing(unittest.TestCase):
    def setUp(self):
        setup_rows(); self.mail = tempfile.mkdtemp(dir=TMP)

    def drop(self, owner, pub, cred="c" * 22):
        body = json.dumps({"owner": owner, "cred": cred, "pub": A.b64u(pub)})
        with open(os.path.join(self.mail, "pair-" + hashlib.sha256(body.encode()).hexdigest() + ".txt"), "w") as fh: fh.write(body)

    def test_first_pairing_wins_and_later_ones_are_ignored(self):
        p1, p2 = Phone("ann"), Phone("ann")
        self.drop("ann", p1.pub, "first-cred-0000000000"); added = A.pair("beast", self.mail)
        self.assertEqual(added, [("ann", A.fingerprint(p1.pub))])
        self.drop("ann", p2.pub, "second-cred-000000000"); self.assertEqual(A.pair("beast", self.mail), [])
        self.assertEqual(len(A.keys_of("ann")), 1)

    def test_a_pairing_for_someone_who_doesnt_own_the_box_is_ignored(self):
        self.drop("bo", Phone("bo").pub); self.assertEqual(A.pair("beast", self.mail), [])

    def test_a_point_off_the_curve_is_ignored(self):
        self.drop("ann", b"\x04" + b"\x01" * 64); self.assertEqual(A.pair("beast", self.mail), [])

    def test_new_box_makes_a_mailbox_and_a_pairing_link(self):
        link = A.new_box("derpy2", "ann")
        self.assertRegex(link, r"^https://approve\.example\.org/#pair=ann&m=[0-9a-f]{32}$")
        self.assertEqual(A.box_owners("derpy2"), ["ann"])

    def test_the_fingerprint_is_six_groups_of_five_digits(self):
        self.assertRegex(A.fingerprint(Phone("ann").pub), r"^(\d{5} ){5}\d{5}$")


class Page(unittest.TestCase):
    def test_the_page_renders_with_text_only_and_loads_no_outside_code(self):
        js = open(os.path.join(HERE, "page", "approve.js")).read(); html = open(os.path.join(HERE, "page", "index.html")).read()
        self.assertNotIn("innerHTML", js); self.assertNotIn("eval(", js); self.assertNotIn("http", js.split("*/", 1)[1].replace("https://", ""))
        self.assertIn("script-src 'self'", html); self.assertIn('userVerification: "required"', js)

    def test_built_page_carries_the_verbs_from_rows(self):
        setup_rows(); out = A.build_page(tempfile.mkdtemp(dir=TMP), "example.org")
        js = open(os.path.join(out, "approve.js")).read()
        cfg = json.loads(js.split("/*CONFIG*/", 1)[1].split("/*END*/", 1)[0])
        self.assertEqual(cfg["rpId"], "example.org"); self.assertEqual(set(cfg["verbs"]), set(A.verbs()))


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


@unittest.skipUnless(shutil.which("php") and shutil.which("node"), "needs php and node with playwright")
class Browser(unittest.TestCase):
    """The real page, the real mailbox, a virtual passkey that checks the PIN: pair, approve, collect, verify, run."""
    def test_pair_then_approve_from_the_page_end_to_end(self):
        port = free_port(); origin = f"http://localhost:{port}"; setup_rows(origin, "localhost")
        site = A.build_page(tempfile.mkdtemp(dir=TMP), "localhost")
        srv = subprocess.Popen(["php", "-S", f"127.0.0.1:{port}", "-t", site], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            time.sleep(0.6)
            pair_link = A.new_box("beast", "ann")
            cmd = f"echo approved > {os.path.join(TMP, 'e2e.txt')}"
            req = A.make_request("ann", "beast", "run-command", "write e2e.txt", cmd, "coordinator", 1, {})
            link = A.request_link(req)
            r = subprocess.run(["node", os.path.join(HERE, "e2e.js"), pair_link, link], capture_output=True, text=True, timeout=120)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            steps = json.loads(r.stdout.strip().splitlines()[-1])
            mail = tempfile.mkdtemp(dir=TMP)
            A.fetch("beast", mail)
            added = A.pair("beast", mail)
            self.assertEqual(len(added), 1); self.assertEqual(added[0][1], steps["fingerprint"])   # what the phone showed
            A.fetch("beast", mail)
            toks = [n for n in os.listdir(mail) if not n.startswith("pair-")]
            self.assertEqual(len(toks), 1)
            ledger = os.path.join(TMP, "e2e-used.csv"); f = io.StringIO()
            with redirect_stdout(f): code = A.main(["run", os.path.join(mail, toks[0]), "--box", "beast", "--ledger", ledger, "--", cmd])
            self.assertEqual(code, 0, f.getvalue())
            self.assertEqual(open(os.path.join(TMP, "e2e.txt")).read().strip(), "approved")
            self.assertIn("write e2e.txt", steps["shown"])
            self.assertEqual(steps["refusedWithoutPin"], True)
            self.assertEqual(steps["refusedMalformed"], True)
        finally:
            srv.terminate()


if __name__ == "__main__":
    unittest.main(verbosity=2)
