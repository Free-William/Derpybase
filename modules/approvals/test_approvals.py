# SPDX-License-Identifier: Apache-2.0
"""Tests for owner approvals. A soft authenticator stands in for the phone; the browser test drives the real page
with Chromium's virtual authenticator (PIN/fingerprint verified) and the real PHP mailbox.
    python modules/approvals/test_approvals.py
"""
import base64, hashlib, io, json, os, secrets, shutil, socket, subprocess, sys, tempfile, time, unittest
from contextlib import redirect_stdout, redirect_stderr
from datetime import timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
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


CMD = ["gh", "api", "-X", "PUT", "repos/acme/app/pulls/60/merge", "-f", "merge_method=squash", "-f", "sha=3f2a9c1"]
CMDS = " ".join(CMD)


class Core(unittest.TestCase):
    def setUp(self):
        setup_rows(); self.ann = Phone("ann"); self.ann.pair()
        self.req = A.make_request("ann", "beast", "merge-pr", "acme/app#60", CMD, "coordinator", 1, {"method": "squash", "commit": "3f2a9c1"})
        self.ledger = os.path.join(TMP, f"used-{secrets.token_hex(4)}.csv")

    def refused(self, tok, why, **kw):
        kw.setdefault("box", "beast")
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
        run = A.make_request("ann", "beast", "run-command", "ls", ["ls"], "x", 1, {})
        self.refused(self.ann.approve(dict(run, expires=A.stamp(A.parse_time(run["issued"]) + timedelta(hours=2)))), "lifetime too long")
        with self.assertRaises(ValueError): A.make_request("ann", "beast", "run-command", "ls", ["ls"], "x", 2, {})
        with self.assertRaises(ValueError): A.make_request("ann", "beast", "run-command", "ls", "ls -la", "x", 1, {})

    def test_unknown_verbs_are_refused(self):
        self.refused(self.ann.approve(dict(self.req, verb="anything")), "unknown verb")

    def test_a_revoked_key_no_longer_approves(self):
        items = A.rows("keys.csv"); items[0]["revoked"] = "2026-12-06"
        A.write_rows("keys.csv", ["owner", "cred", "pub", "enrolled", "revoked"], items)
        self.refused(self.ann.approve(self.req), "hasn't enrolled")

    def test_used_once_then_refused(self):
        req = A.check(self.ann.approve(self.req), box="beast", ledger=self.ledger)
        A.consume(self.ledger, req)
        self.refused(self.ann.approve(self.req), "already used", ledger=self.ledger)
        with self.assertRaises(A.Refused): A.consume(self.ledger, req)

    def test_a_marker_without_its_ledger_line_still_counts_as_used(self):
        req = A.check(self.ann.approve(self.req), box="beast")
        os.makedirs(self.ledger + ".d"); open(os.path.join(self.ledger + ".d", req["id"]), "w").close()   # crashed after the marker
        self.refused(self.ann.approve(self.req), "already used", ledger=self.ledger)

    def test_the_box_must_know_its_own_name(self):
        self.refused(self.ann.approve(self.req), "set DERPY_BOX", box=None)
        self.refused(self.ann.approve(self.req), "set DERPY_BOX", box="")

    def test_the_approved_command_is_plain_words_in_the_signed_request(self):
        req = A.check(self.ann.approve(self.req), box="beast")
        self.assertEqual(req["cmd"], CMD)
        for bad in ["gh pr merge 60", [], [""], [1, 2]]:
            self.refused(self.ann.approve(dict(self.req, cmd=bad)), "bad command")

    def test_strict_der_refuses_padded_or_negative_integers(self):
        sig = self.ann.sign_der(b"m"); self.assertTrue(A.ecdsa_verify(self.ann.pub, b"m", sig))
        r_len = sig[3]; r = sig[4:4 + r_len]; rest = sig[4 + r_len:]
        if r[0] != 0:   # pad r with a needless zero byte: same number, not DER
            body = b"\x02" + bytes([r_len + 1]) + b"\x00" + r + rest
            self.assertFalse(A.ecdsa_verify(self.ann.pub, b"m", b"\x30" + bytes([len(body)]) + body))
        neg = b"\x30\x06\x02\x01\x81\x02\x01\x01"
        with self.assertRaises(ValueError): A.der_sig(neg)

    def test_run_runs_exactly_the_approved_command_once_without_a_shell(self):
        out = os.path.join(TMP, f"ran-{secrets.token_hex(3)}")
        argv = [sys.executable, "-c", "import sys; open(sys.argv[1], 'w').write('ok')", out + " ; echo evil > x"]
        req = A.make_request("ann", "beast", "run-command", "write a file", argv, "x", 1, {})
        t = tok_str(self.ann.approve(req)); f = io.StringIO()
        os.environ["DERPY_BOX"] = "beast"
        try:
            with redirect_stdout(f): self.assertEqual(A.main(["run", t]), 0)   # the whole word is one argument
            self.assertTrue(os.path.exists(out + " ; echo evil > x")); self.assertFalse(os.path.exists(out))
            with redirect_stdout(f): self.assertEqual(A.main(["run", t]), 1)
            self.assertIn("already used", f.getvalue())
            with redirect_stdout(f): self.assertEqual(A.main(["run", t, "--", "echo", "other"]), 2)
            os.environ["DERPY_BOX"] = "bobox"
            with redirect_stdout(f): self.assertEqual(A.main(["run", t]), 1)
            del os.environ["DERPY_BOX"]
            with redirect_stdout(f): self.assertEqual(A.main(["run", t]), 1)
            self.assertIn("set DERPY_BOX", f.getvalue())
        finally:
            os.environ.pop("DERPY_BOX", None)

    def test_the_caller_cannot_pick_a_fresh_ledger(self):   # Web ChatGPT's release review: one token, a new ledger each time
        argv = [sys.executable, "-c", "pass"]
        t = tok_str(self.ann.approve(A.make_request("ann", "beast", "run-command", "noop", argv, "x", 1, {})))
        def run(*extra, ledger):   # a fresh process each time, as a caller would start it, pointing the environment at a new ledger
            env = dict(os.environ, DERPY_BOX="beast", DERPY_APPROVAL_LEDGER=os.path.join(TMP, ledger))
            return subprocess.run([sys.executable, A.__file__, "run", t, *extra], env=env, capture_output=True, text=True)
        self.assertEqual(run(ledger="one.csv").returncode, 0)
        self.assertEqual(run("--ledger", os.path.join(TMP, "two.csv"), ledger="one.csv").returncode, 2)   # no such option any more
        again = run(ledger="two.csv")
        self.assertEqual(again.returncode, 1); self.assertIn("already used", again.stdout)
        self.assertTrue(A.LEDGER.startswith(A.ROWS))


class Hook(unittest.TestCase):
    def setUp(self):
        setup_rows(); self.ann = Phone("ann"); self.ann.pair(); self.ledger = os.path.join(TMP, f"h-{secrets.token_hex(4)}.csv")

    def call(self, cmd, cwd=REPO): return A.hook_decision({"tool_name": "Bash", "tool_input": {"command": cmd}, "cwd": cwd}, "beast", self.ledger)

    def test_routine_work_is_free(self):
        for c in ["python -m pytest", "curl -LO https://www.eia.gov/x.csv", "git push -u origin approvals", "gh api repos/acme/app/pulls",
                  "docker run --rm -v $PWD:/w python:3.12 python /w/x.py", "docker run --rm --network none -v %CD%:/work -w /work node:22 npm test",
                  "docker pull rocker/r-ver"]:
            self.assertEqual(self.call(c)[0], True, c)

    def test_risky_commands_need_a_token(self):
        for c in [CMDS, "gh pr merge 60", "python approvals.py confirm --owner ann --fingerprint x", "git push origin master", "git push --force origin x", "git push origin --delete x",
                  "gh api -X DELETE repos/acme/app/git/refs/heads/x", "winget install foo", "echo x >> modules/approvals/rows/keys.csv",
                  "docker run --privileged ubuntu", "docker run -v /var/run/docker.sock:/var/run/docker.sock x"]:
            ok, why = self.call(c); self.assertFalse(ok, c); self.assertIn("signed approval", why)

    def test_a_token_lets_exactly_its_command_through(self):
        req = A.make_request("ann", "beast", "merge-pr", "acme/app#60", CMD, "x", 1, {"method": "squash", "commit": "3f2a9c1"})
        t = tok_str(self.ann.approve(req))
        ok, why = self.call(f"python modules/approvals/approvals.py run {t}"); self.assertTrue(ok); self.assertIn("runs exactly", why)
        self.assertTrue(self.call(f"py modules\\approvals\\approvals.py run {t}")[0])
        for c in [f"python modules/approvals/approvals.py run {t} -- gh pr merge 61",          # nothing may ride along
                  f"python modules/approvals/approvals.py run {t} && gh pr merge 61",
                  f"python modules/approvals/approvals.py run {t}\ngh pr merge 61",
                  f"python modules/approvals/approvals.py run {t[:-4]}AAAA"]:
            self.assertFalse(self.call(c)[0], c[-30:])

    def test_an_augmented_or_copied_runner_is_refused_not_waved_through(self):
        req = A.make_request("ann", "beast", "merge-pr", "acme/app#60", CMD, "x", 1, {"method": "squash", "commit": "3f2a9c1"})
        t = tok_str(self.ann.approve(req))
        for c in [f"python modules/approvals/approvals.py run {t} --ledger fresh.csv",
                  f"DERPY_APPROVAL_LEDGER=fresh.csv python modules/approvals/approvals.py run {t}",
                  f"set DERPY_BOX=beast && python modules/approvals/approvals.py run {t}",
                  f"python -I modules/approvals/approvals.py run {t}",
                  f"cd modules/approvals && python approvals.py run {t}",
                  f"python -c \"import approvals; approvals.consume('x', {{}})\"",
                  "rm -r modules/approvals/rows/ledger"]:
            ok, why = self.call(c); self.assertFalse(ok, c[:60])
        copy = os.path.join(TMP, "approvals.py"); shutil.copy(A.__file__, copy)
        ok, why = self.call(f"python {copy} run {t}"); self.assertFalse(ok); self.assertIn("not a copy", why)
        self.assertTrue(self.call(f"python approvals.py run {t}", cwd=HERE)[0])   # the real file, from its own folder

    def test_other_tools_pass(self):
        self.assertTrue(A.hook_decision({"tool_name": "Read", "tool_input": {}}, "beast", self.ledger)[0])


class Pairing(unittest.TestCase):
    def setUp(self):
        setup_rows(); self.mail = tempfile.mkdtemp(dir=TMP)

    def drop(self, owner, pub, cred="c" * 22):
        body = json.dumps({"owner": owner, "cred": cred, "pub": A.b64u(pub)})
        with open(os.path.join(self.mail, "pair-" + hashlib.sha256(body.encode()).hexdigest() + ".txt"), "w") as fh: fh.write(body)

    def test_a_lone_pairing_is_pending_until_the_owner_confirms_its_fingerprint(self):
        p1 = Phone("ann")
        self.drop("ann", p1.pub, "first-cred-0000000000")
        self.assertEqual(A.pair("beast", self.mail), [("ann", A.fingerprint(p1.pub), None)])
        self.assertEqual(A.keys_of("ann"), [])                                  # pending keys approve nothing
        with self.assertRaises(ValueError): A.confirm("ann", "00000 00000 00000 00000 00000 00000")
        A.confirm("ann", A.fingerprint(p1.pub)); self.assertEqual(len(A.keys_of("ann")), 1)
        p2 = Phone("ann"); self.drop("ann", p2.pub, "second-cred-000000000")
        self.assertEqual(A.pair("beast", self.mail), [])                         # a live key: later pairings need add-key

    def test_two_waiting_pairings_mean_none_is_taken(self):
        p1, p2 = Phone("ann"), Phone("ann")
        self.drop("ann", p1.pub, "owner-cred-0000000000"); self.drop("ann", p2.pub, "racer-cred-0000000000")
        (owner, fp, many), = A.pair("beast", self.mail)
        self.assertIsNone(fp); self.assertEqual(len(many), 2)
        self.assertEqual([k for k in A.rows("keys.csv") if k["owner"] == "ann"], [])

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


class Cli(unittest.TestCase):
    def test_every_command_does_its_job(self):
        setup_rows(); f = io.StringIO()
        out = tempfile.mkdtemp(dir=TMP)
        with redirect_stdout(f): self.assertEqual(A.main(["build-page", "--out", out, "--rp-id", "example.org"]), 0)
        self.assertTrue(os.path.exists(os.path.join(out, "approve.js")))
        with redirect_stdout(f): self.assertEqual(A.main(["new-box", "--box", "nb", "--owner", "ann"]), 0)
        self.assertEqual(A.box_owners("nb"), ["ann"])
        mail = tempfile.mkdtemp(dir=TMP); p = Phone("ann")
        body = json.dumps({"owner": "ann", "cred": "c" * 22, "pub": A.b64u(p.pub)})
        with open(os.path.join(mail, "pair-" + hashlib.sha256(body.encode()).hexdigest() + ".txt"), "w") as fh: fh.write(body)
        f = io.StringIO()
        with redirect_stdout(f): self.assertEqual(A.main(["pair", "--box", "nb", "--from", mail]), 0)
        self.assertIn(A.fingerprint(p.pub), f.getvalue())
        with redirect_stdout(f): self.assertEqual(A.main(["confirm", "--owner", "ann", "--fingerprint", A.fingerprint(p.pub)]), 0)
        self.assertEqual(len(A.keys_of("ann")), 1)
        f = io.StringIO()
        with redirect_stdout(f): self.assertEqual(A.main(["request", "--owner", "ann", "--box", "nb", "--verb", "run-command",
                                                          "--target", "say hi", "--by", "t", "--", "echo", "hi there"]), 0)
        link = f.getvalue().strip().splitlines()[-1]
        req = json.loads(A.unb64u(link.split("#r=")[1].split("&")[0]))
        self.assertEqual(req["cmd"], ["echo", "hi there"])
        self.assertEqual(A.fetch("nb", tempfile.mkdtemp(dir=TMP), opener=lambda u: ""), [])
        A.write_rows("owners.csv", ["owner", "name", "origin", "rp_id"], [{"owner": "ann", "name": "Ann", "origin": "http://127.0.0.1:9", "rp_id": "x"}])
        with redirect_stdout(io.StringIO()), self.assertRaises(OSError): A.main(["fetch", "--box", "nb", "--into", mail])   # it really asks the page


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
            argv = [sys.executable, "-c", "import sys; open(sys.argv[1], 'w').write('approved')", os.path.join(TMP, "e2e.txt")]
            req = A.make_request("ann", "beast", "run-command", "write e2e.txt", argv, "coordinator", 1, {})
            link = A.request_link(req)
            r = subprocess.run(["node", os.path.join(HERE, "e2e.js"), pair_link, link], capture_output=True, text=True, timeout=120)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            steps = json.loads(r.stdout.strip().splitlines()[-1])
            mail = tempfile.mkdtemp(dir=TMP)
            A.fetch("beast", mail)
            added = A.pair("beast", mail)
            self.assertEqual(len(added), 1); self.assertEqual(added[0][1], steps["fingerprint"])   # what the phone showed
            A.confirm("ann", steps["fingerprint"])
            A.fetch("beast", mail)
            toks = [n for n in os.listdir(mail) if not n.startswith("pair-")]
            self.assertEqual(len(toks), 1)
            f = io.StringIO()
            os.environ["DERPY_BOX"] = "beast"
            try:
                with redirect_stdout(f): code = A.main(["run", os.path.join(mail, toks[0])])
            finally:
                os.environ.pop("DERPY_BOX", None)
            self.assertEqual(code, 0, f.getvalue())
            self.assertEqual(open(os.path.join(TMP, "e2e.txt")).read().strip(), "approved")
            self.assertIn("write e2e.txt", steps["shown"])
            self.assertIn("e2e.txt", steps["cmdShown"])
            self.assertEqual(steps["refusedWithoutPin"], True)
            self.assertEqual(steps["refusedMalformed"], True)
        finally:
            srv.terminate()


if __name__ == "__main__":
    unittest.main(verbosity=2)
