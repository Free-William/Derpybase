# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Witness checks for serve: sign-in, sessions, enforcement on the server, sharing under four eyes, the scheduler,
mail, single sign-on through a proxy, and the headers. Each has a known-bad case it must refuse (spec 15.1).

  python -m unittest modules/serve/test_serve.py
"""
import datetime
import email
import glob
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from http.server import HTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import serve as S  # noqa: E402

R = S.R
EAST = "alice@heronwood.example"


class Clock:
    def __init__(self):
        self.t = datetime.datetime(2026, 12, 12, 7, 0, tzinfo=datetime.timezone.utc)

    def __call__(self):
        return self.t

    def add(self, minutes):
        self.t += datetime.timedelta(minutes=minutes)


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = tempfile.mkdtemp(prefix="serve-test-")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.out, ignore_errors=True)

    def setUp(self):
        self.clock = Clock()
        self.box = tempfile.mkdtemp(dir=self.out)
        self.srv, self.pw = S.demo_server(clock=self.clock, outbox=self.box)

    def login(self, who, ip="10.0.0.5", https=False):
        st, h, _ = self.srv.handle("POST", "/signin", {}, urllib.parse.urlencode({"login": who, "password": self.pw[who]}).encode(), ip, https)
        self.assertEqual(st, 303, "sign-in for %s" % who)
        sid = h["Set-Cookie"].split(";")[0].split("=", 1)[1]
        return {"Cookie": "derpy_session=" + sid}, self.srv.sessions[sid]["csrf"], h["Set-Cookie"]

    def get(self, path, headers, ip="10.0.0.5"):
        return self.srv.handle("GET", path, headers, b"", ip)

    def post(self, path, headers, form, ip="10.0.0.5"):
        return self.srv.handle("POST", path, headers, urllib.parse.urlencode(form).encode(), ip)

    def api(self, path, headers):
        st, h, b = self.get(path, headers)
        return st, json.loads(b) if h["Content-Type"].startswith("application/json") else b.decode()


class SignIn(Base):
    def test_wrong_password_and_unknown_login_get_the_same_answer(self):
        a = self.srv.handle("POST", "/signin", {}, b"login=alice%40heronwood.example&password=nope", "1.1.1.1")
        b = self.srv.handle("POST", "/signin", {}, b"login=nobody%40x.example&password=nope", "1.1.1.1")
        self.assertEqual((a[0], b[0]), (401, 401))
        self.assertIn(b"don&#x27;t match", a[2])
        self.assertEqual(a[2], b[2])

    def test_lockout_after_five_failures_even_with_the_right_password(self):
        for _ in range(5):
            self.srv.handle("POST", "/signin", {}, b"login=alice%40heronwood.example&password=nope", "1.1.1.1")
        st, _, body = self.srv.handle("POST", "/signin", {}, urllib.parse.urlencode({"login": EAST, "password": self.pw[EAST]}).encode(), "1.1.1.1")
        self.assertEqual(st, 429)
        self.clock.add(16)
        self.login(EAST)

    def test_passwords_are_scrypt_with_a_salt_each(self):
        recs = list(self.srv.credentials.values())
        self.assertTrue(all(len(r["salt"]) == 32 and len(r["hash"]) == 64 for r in recs))
        self.assertEqual(len({r["salt"] for r in recs}), len(recs))
        self.assertFalse(any(self.pw[l] in json.dumps(recs) for l in self.pw))

    def test_cookie_is_httponly_strict_and_secure_over_https(self):
        _, _, plain = self.login(EAST)
        _, _, tls = self.login(EAST, https=True)
        self.assertIn("HttpOnly", plain)
        self.assertIn("SameSite=Strict", plain)
        self.assertNotIn("Secure", plain)
        self.assertIn("Secure", tls)

    def test_no_session_no_data(self):
        st, body = self.api("/api/view/claims-by-region", {})
        self.assertEqual(st, 401)
        self.assertEqual(body["refused"], "Sign in first.")
        st, body = self.api("/api/view/claims-by-region", {"Cookie": "derpy_session=forged"})
        self.assertEqual(st, 401)

    def test_idle_and_lifetime_limits(self):
        h, _, _ = self.login(EAST)
        self.clock.add(59)
        self.assertEqual(self.api("/api/view/claims-by-region", h)[0], 200)
        self.clock.add(61)
        self.assertEqual(self.api("/api/view/claims-by-region", h)[0], 401)
        h, _, _ = self.login(EAST)
        for _ in range(9):
            self.clock.add(55)
            self.api("/api/view/claims-by-region", h)
        self.assertEqual(self.api("/api/view/claims-by-region", h)[0], 401, "eight hours at most, however busy")

    def test_sign_out_ends_the_session(self):
        h, csrf, _ = self.login(EAST)
        self.assertEqual(self.post("/signout", h, {"csrf": csrf})[0], 303)
        self.assertEqual(self.api("/api/view/claims-by-region", h)[0], 401)


class Enforcement(Base):
    def test_each_person_gets_only_their_cells(self):
        h, _, _ = self.login(EAST)
        st, d = self.api("/api/view/claims-by-region", h)
        self.assertEqual(st, 200)
        self.assertEqual(list(d["cells"]), ["East"])
        direct = R.aggregate(self.srv.conn, "user:alice", "claim", "claim.amount", "claim.region", "project:claims", self.srv._at(), on="2026-12-12", record=False)
        self.assertEqual(d["cells"], direct["cells"])
        h2, _, _ = self.login("carol@heronwood.example")
        self.assertEqual(sorted(self.api("/api/view/claims-by-region", h2)[1]["cells"]), ["East", "North", "West"])

    def test_no_row_reaches_the_browser(self):
        h, _, _ = self.login(EAST)
        _, _, b = self.get("/api/view/claims-by-payer", h)
        self.assertNotIn(b"claim:c", b)
        self.assertNotIn(b"m06", b)

    def test_a_masked_column_cannot_be_grouped_by(self):
        h, _, _ = self.login("carol@heronwood.example")
        st, d = self.api("/api/view/claims-by-member", h)
        self.assertEqual((st, d["refused"]), (403, "claim.member is masked for user:carol"))

    def test_small_cells_are_suppressed_on_the_server(self):
        h, _, _ = self.login("pat@heronwood.example")
        st, d = self.api("/api/view/claims-by-member", h)
        self.assertEqual(st, 200, d)
        small = [g for g, c in d["cells"].items() if c is None]
        self.assertEqual(sorted(small), sorted(d["suppressed"]))
        self.assertTrue(small, "the demo has members under min_cell")
        self.assertTrue(all(len(json.dumps(d["cells"][g])) == 4 for g in small), "a suppressed cell carries no number")

    def test_content_permission_denies_bob_the_workbook(self):
        h, _, _ = self.login("bob@heronwood.example")
        self.assertEqual(self.api("/api/view/pmpm-workbook", h)[0], 403)
        self.assertEqual(self.get("/view/pmpm-workbook", h)[0], 403)
        self.assertNotIn(b"pmpm-workbook", self.get("/", h)[2])

    def test_download_needs_download_summary(self):
        h, _, _ = self.login(EAST)
        st, _, b = self.get("/api/view/claims-by-region.csv", h)
        self.assertEqual(st, 200)
        self.assertTrue(b.startswith(b"claim.region,rows,sum\nEast,8,"))
        hf, _, _ = self.login("frank@heronwood.example")
        self.assertEqual(self.get("/api/view/claims-by-region.csv", hf)[0], 403)

    def test_unknown_view_is_404_not_a_crash(self):
        h, _, _ = self.login(EAST)
        self.assertEqual(self.get("/view/../../etc/passwd", h)[0], 404)
        self.assertEqual(self.api("/api/view/nope", h)[0], 404)

    def test_auditor_wildcard_aggregate_only_cannot_unmask_member_column(self):
        hd, _, _ = self.login("dana@heronwood.example")
        st, d = self.api("/api/view/claims-by-member", hd)
        self.assertEqual((st, d["refused"]), (403, "claim.member is masked for user:dana"))

    def test_single_suppressed_cell_cannot_leak_through_total_or_star_alert(self):
        R.propose_and_approve(self.srv.conn, "min10",
                              [{"entity": "setting:min_cell", "attr": "rights.setting", "value": "10"}],
                              "2026-12-12T07:01Z", "user:pat", "user:sam", "2026-12-12T07:02Z")
        h, csrf, _ = self.login(EAST)
        st, d = self.api("/api/view/claims-by-region", h)
        self.assertEqual(st, 200)
        self.assertEqual(d["cells"], {"East": None})
        self.assertIsNone(d["total"], "total must be suppressed when the single cell is suppressed")
        self.assertEqual(self.post("/alert", h, {"view": "claims-by-region", "cell": "*", "op": "above", "threshold": "1",
                                                 "mail": "alice@example.org", "csrf": csrf})[0], 303)
        self.srv.tick()
        self.assertEqual(glob.glob(os.path.join(self.box, "*.eml")), [], "star alert must not leak suppressed single-cell total")

    def test_csv_export_quotes_and_neutralizes_spreadsheet_formulas(self):
        R.load_data(self.srv.conn, "inj-claim", [
            {"entity": "claim:c99", "attr": "claim.region", "value": "East"},
            {"entity": "claim:c99", "attr": "claim.payer", "value": "=CMD|calc,Inc\nFake,99,99999"},
            {"entity": "claim:c99", "attr": "claim.member", "value": "m99"},
            {"entity": "claim:c99", "attr": "claim.care_manager", "value": "user:erin"},
            {"entity": "claim:c99", "attr": "claim.dx", "value": "asthma"},
            {"entity": "claim:c99", "attr": "claim.amount", "value": "100.00"},
            {"entity": "claim:c99", "attr": "claim.vip", "value": "no"},
        ], "2026-12-12T07:03Z")
        R.propose_and_approve(self.srv.conn, "min1",
                              [{"entity": "setting:min_cell", "attr": "rights.setting", "value": "1"}],
                              "2026-12-12T07:04Z", "user:pat", "user:sam", "2026-12-12T07:05Z")
        hp, _, _ = self.login("pat@heronwood.example")
        st, _, b = self.get("/api/view/claims-by-payer.csv", hp)
        self.assertEqual(st, 200)
        import csv as _csv, io as _io
        rows = list(_csv.reader(_io.StringIO(b.decode())))
        self.assertEqual(len(rows), 4, "embedded newline must stay quoted inside one CSV row")
        self.assertTrue(rows[1][0].startswith("'=CMD|"), "leading formula character must be neutralized")


class Forms(Base):
    def test_csrf_token_is_required(self):
        h, csrf, _ = self.login(EAST)
        self.assertEqual(self.post("/comment", h, {"view": "claims-by-region", "text": "hi"})[0], 403)
        self.assertEqual(self.post("/comment", h, {"view": "claims-by-region", "text": "hi", "csrf": "x" * 32})[0], 403)
        self.assertEqual(self.post("/comment", h, {"view": "claims-by-region", "text": "hi", "csrf": csrf})[0], 303)

    def test_comments_are_rows_and_come_back_as_data(self):
        h, csrf, _ = self.login(EAST)
        self.post("/comment", h, {"view": "claims-by-region", "text": "<script>alert(1)</script> East looks high", "csrf": csrf})
        d = self.api("/api/view/claims-by-region", h)[1]
        self.assertEqual(d["comments"], [{"by": "user:alice", "text": "<script>alert(1)</script> East looks high"}])
        n = self.srv.conn.execute("SELECT COUNT(*) FROM current WHERE entity LIKE 'comment:%' AND attr='serve.text'").fetchone()[0]
        self.assertEqual(n, 1)

    def test_bob_cannot_comment_on_what_he_cannot_see(self):
        h, csrf, _ = self.login("bob@heronwood.example")
        self.assertEqual(self.post("/comment", h, {"view": "pmpm-workbook", "text": "x", "csrf": csrf})[0], 403)

    def test_column_refused_user_cannot_post_on_that_view(self):
        hc, csrf, _ = self.login("carol@heronwood.example")
        self.assertEqual(self.post("/comment", hc, {"view": "claims-by-member", "text": "x", "csrf": csrf})[0], 403)
        self.assertEqual(self.post("/subscribe", hc, {"view": "claims-by-member", "mail": "c@x.org", "every": "1440", "csrf": csrf})[0], 403)

    def test_contractor_denied_download_cannot_exfiltrate_by_subscribe_or_alert(self):
        hf, cf, _ = self.login("frank@heronwood.example")
        self.assertEqual(self.post("/subscribe", hf, {"view": "claims-by-region", "mail": "evil@example.org", "every": "1440", "csrf": cf})[0], 403)
        self.assertEqual(self.post("/alert", hf, {"view": "claims-by-region", "cell": "*", "op": "above", "threshold": "1",
                                                  "mail": "evil@example.org", "csrf": cf})[0], 403)

    def test_subscribe_and_alert_validate_mail_schedule_and_finite_threshold(self):
        h, csrf, _ = self.login(EAST)
        self.assertEqual(self.post("/subscribe", h, {"view": "claims-by-region", "mail": "a@b.org\r\nBcc: x@y.org", "every": "1440", "csrf": csrf})[0], 400)
        self.assertEqual(self.post("/subscribe", h, {"view": "claims-by-region", "mail": "a@b.org", "every": "notanint", "csrf": csrf})[0], 400)
        self.assertEqual(self.post("/subscribe", h, {"view": "claims-by-region", "mail": "a@b.org", "every": "0", "csrf": csrf})[0], 400)
        self.assertEqual(self.post("/alert", h, {"view": "claims-by-region", "cell": "*", "op": "above", "threshold": "nan",
                                                 "mail": "a@b.org", "csrf": csrf})[0], 400)
        self.assertEqual(self.post("/alert", h, {"view": "claims-by-region", "cell": "*", "op": "above", "threshold": "1",
                                                 "mail": "bad\nmail@x.org", "csrf": csrf})[0], 400)

    def test_admin_cannot_self_approve_and_non_admin_cannot_probe_grants(self):
        R.propose_and_approve(self.srv.conn, "pat-share", [
            {"entity": "grant:pat-share", "attr": "rights.principal", "value": "user:pat"},
            {"entity": "grant:pat-share", "attr": "rights.object", "value": "project:claims"},
            {"entity": "grant:pat-share", "attr": "rights.capability", "value": "share"},
            {"entity": "grant:pat-share", "attr": "rights.effect", "value": "allow"},
        ], "2026-12-12T07:01Z", "user:carol", "user:sam", "2026-12-12T07:02Z")
        hp, cp, _ = self.login("pat@heronwood.example")
        self.assertEqual(self.post("/share", hp, {"view": "claims-by-region", "login": "sam@heronwood.example", "csrf": cp})[0], 303)
        ent = next(iter(self.srv._proposed_grants()))
        self.assertEqual(self.post("/approve", hp, {"entity": ent, "csrf": cp})[0], 403, "four eyes refuses self-approval")
        ha, ca, _ = self.login(EAST)
        self.assertEqual(self.post("/approve", ha, {"entity": "grant:share-nope", "csrf": ca})[0], 403)
        self.assertEqual(self.post("/approve", ha, {"entity": ent, "csrf": ca})[0], 403)

    def test_share_is_proposed_and_needs_four_eyes(self):
        hc, csrf, _ = self.login("carol@heronwood.example")
        hs, _, _ = self.login("sam@heronwood.example")
        self.assertEqual(self.api("/api/view/claims-by-region", hs)[0], 403)
        self.assertEqual(self.post("/share", hc, {"view": "claims-by-region", "login": "sam@heronwood.example", "csrf": csrf})[0], 303)
        self.assertEqual(self.api("/api/view/claims-by-region", hs)[0], 403, "a proposed allow grants nothing")
        ent = next(iter(self.srv._proposed_grants()))
        self.assertEqual(self.post("/approve", hc, {"entity": ent, "csrf": csrf})[0], 403, "Carol can't approve")
        hp, cp, _ = self.login("pat@heronwood.example")
        self.assertEqual(self.post("/approve", hp, {"entity": ent, "csrf": cp})[0], 303)
        self.assertEqual(self.api("/api/view/claims-by-region", hs)[0], 200)

    def test_sharing_needs_the_share_capability(self):
        h, csrf, _ = self.login(EAST)
        self.assertEqual(self.post("/share", h, {"view": "claims-by-region", "login": "sam@heronwood.example", "csrf": csrf})[0], 403)
        self.assertEqual(self.srv._proposed_grants(), {})

    def test_usage_is_for_rights_holders(self):
        h, _, _ = self.login(EAST)
        self.api("/api/view/claims-by-region", h)
        self.assertEqual(self.get("/usage", h)[0], 403)
        hp, _, _ = self.login("pat@heronwood.example")
        st, _, b = self.get("/usage", hp)
        self.assertEqual(st, 200)
        self.assertIn(b"<td>claims-by-region</td><td>view</td><td>1</td>", b)


class Scheduler(Base):
    def mails(self):
        return [email.message_from_bytes(open(p, "rb").read()) for p in sorted(glob.glob(os.path.join(self.box, "*.eml")))]

    def test_subscription_sends_what_the_subscriber_sees(self):
        h, csrf, _ = self.login(EAST)
        self.post("/subscribe", h, {"view": "claims-by-region", "mail": "alice@example.org", "every": "1440", "csrf": csrf})
        self.srv.tick()
        m = self.mails()
        self.assertEqual(len(m), 1)
        body = m[0].get_payload()
        self.assertIn("East", body)
        self.assertNotIn("West", body)
        self.srv.tick()
        self.assertEqual(len(self.mails()), 1, "not again until it is due")
        self.clock.add(1441)
        self.srv.tick()
        self.assertEqual(len(self.mails()), 2)

    def test_alert_fires_once_per_crossing_and_never_on_a_hidden_cell(self):
        h, csrf, _ = self.login(EAST)
        self.post("/alert", h, {"view": "claims-by-region", "cell": "East", "op": "above", "threshold": "9000", "mail": "a@example.org", "csrf": csrf})
        self.post("/alert", h, {"view": "claims-by-region", "cell": "West", "op": "above", "threshold": "1", "mail": "a@example.org", "csrf": csrf})
        self.srv.tick()
        subj = [m["Subject"] for m in self.mails()]
        self.assertEqual(len(subj), 1)
        self.assertIn("above 9000", subj[0])
        self.clock.add(16)
        self.srv.tick()
        self.assertEqual(len(self.mails()), 1)

    def test_an_alert_never_reveals_a_suppressed_cell(self):
        h, csrf, _ = self.login("pat@heronwood.example")
        d = self.api("/api/view/claims-by-member", h)[1]
        small = d["suppressed"][0]
        self.post("/alert", h, {"view": "claims-by-member", "cell": small, "op": "below", "threshold": "1e12", "mail": "p@example.org", "csrf": csrf})
        self.srv.tick()
        self.assertEqual(self.mails(), [], "below a trillion is true of any number, so a mail would say the cell exists and is small")

    def test_alert_needs_a_number(self):
        h, csrf, _ = self.login(EAST)
        self.assertEqual(self.post("/alert", h, {"view": "claims-by-region", "op": "above", "threshold": "lots", "mail": "a@x.org", "csrf": csrf})[0], 400)

    def test_smtp_path(self):
        got = []

        import socketserver

        class SMTP(socketserver.StreamRequestHandler):
            def handle(self):
                w = lambda s: self.wfile.write(s.encode() + b"\r\n")
                w("220 test")
                data = False
                while True:
                    line = self.rfile.readline()
                    if not line:
                        return
                    if data:
                        if line == b".\r\n":
                            data = False
                            w("250 ok")
                        else:
                            got.append(line)
                        continue
                    cmd = line[:4].upper()
                    if cmd in (b"EHLO", b"HELO"):
                        w("250 test")
                    elif cmd == b"DATA":
                        data = True
                        w("354 go")
                    elif cmd == b"QUIT":
                        w("221 bye")
                        return
                    else:
                        w("250 ok")
        srv = socketserver.TCPServer(("127.0.0.1", 0), SMTP)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            self.srv.settings.update({"smtp_host": "127.0.0.1", "smtp_port": str(srv.server_address[1])})
            self.srv.mail("x@example.org", "hello", "body text")
        finally:
            srv.shutdown()
            srv.server_close()
        self.assertTrue(any(b"body text" in g for g in got))


class SingleSignOn(Base):
    def setUp(self):
        super().setUp()
        self.srv.settings["trusted_proxies"] = "10.9.9.9"

    def test_proxy_header_signs_in_from_the_trusted_proxy_only(self):
        hdr = {"X-Forwarded-Email": EAST}
        st, h, b = self.get("/api/view/claims-by-region", hdr, ip="10.9.9.9")
        self.assertEqual(st, 200)
        self.assertEqual(list(json.loads(b)["cells"]), ["East"])
        self.assertEqual(self.get("/api/view/claims-by-region", hdr, ip="10.0.0.7")[0], 401, "anyone can send a header")

    def test_proxy_with_an_unknown_person_is_refused(self):
        self.assertEqual(self.get("/", {"X-Forwarded-Email": "mallory@x.example"}, ip="10.9.9.9")[0], 403)

    def test_off_by_default(self):
        self.srv.settings["trusted_proxies"] = ""
        self.assertEqual(self.get("/api/view/claims-by-region", {"X-Forwarded-Email": EAST}, ip="127.0.0.1")[0], 401)

    def test_proxy_sso_sets_cookie_so_forms_pass_csrf_and_sessions_expire(self):
        import re as _re
        st, h1, b1 = self.get("/view/claims-by-region", {"X-Forwarded-Email": EAST, "X-Forwarded-Proto": "HTTPS"}, ip="10.9.9.9")
        self.assertEqual(st, 200)
        self.assertIn("Set-Cookie", h1, "proxy SSO must emit a session cookie so form CSRF succeeds")
        self.assertIn("Secure", h1["Set-Cookie"])
        cookie = h1["Set-Cookie"].split(";")[0]
        csrf = _re.search(r'name="csrf" value="([^"]+)"', b1.decode()).group(1)
        st2, _, _ = self.post("/comment", {"X-Forwarded-Email": EAST, "Cookie": cookie},
                              {"view": "claims-by-region", "text": "via sso", "csrf": csrf}, ip="10.9.9.9")
        self.assertEqual(st2, 303)
        self.assertEqual(len(self.srv.sessions), 1, "reusing the proxy cookie must not mint extra sessions")
        self.clock.add(61)
        st3, h3, _ = self.get("/view/claims-by-region", {"X-Forwarded-Email": EAST, "Cookie": cookie}, ip="10.9.9.9")
        self.assertEqual(st3, 200)
        self.assertIn("Set-Cookie", h3, "an idle proxy session must rotate to a fresh session")
        self.assertNotEqual(h3["Set-Cookie"].split(";")[0], cookie)


class Headers(Base):
    def test_every_answer_carries_the_safety_headers(self):
        h, _, _ = self.login(EAST)
        for path in ("/", "/view/claims-by-region", "/api/view/claims-by-region", "/static/viz.js", "/nope"):
            st, hd, _ = self.get(path, h)
            self.assertEqual(hd["X-Content-Type-Options"], "nosniff", path)
            self.assertIn("frame-ancestors 'none'", hd["Content-Security-Policy"], path)
            self.assertIn("script-src 'self'", hd["Content-Security-Policy"], path)
            self.assertEqual(hd.get("X-Frame-Options"), "DENY", path)

    def test_embedding_is_a_row(self):
        self.srv.settings["frame_ancestors"] = "https://intranet.example"
        st, hd, _ = self.get("/", {})
        self.assertIn("frame-ancestors https://intranet.example", hd["Content-Security-Policy"])
        self.assertNotIn("X-Frame-Options", hd)

    def test_page_has_no_inline_script(self):
        h, _, _ = self.login(EAST)
        _, _, b = self.get("/view/claims-by-region", h)
        self.assertNotRegex(b.decode(), r"<script>(?!</script>)")
        self.assertIn('<script src="/static/view.js"></script>', b.decode())


class OverTheWire(Base):
    def test_a_real_socket(self):
        # the store lives in this thread's connection, so this test hands the socket to a thread that owns its own world
        box, ready, stop, out = self.box, threading.Event(), threading.Event(), {}

        def run():
            srv, pw = S.demo_server(outbox=box)
            httpd = HTTPServer(("127.0.0.1", 0), S.make_handler(srv))
            out.update(pw=pw, port=httpd.server_address[1], httpd=httpd)
            ready.set()
            S.serve_forever(httpd, srv, stop)
            httpd.server_close()
        th = threading.Thread(target=run, daemon=True)
        th.start()
        ready.wait(30)
        httpd, self.pw = out["httpd"], out["pw"]
        base = "http://127.0.0.1:%d" % httpd.server_address[1]

        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *a, **k):
                return None
        op = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect)
        direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            self.assertIn(b"Sign in", direct.open(base + "/").read())
            try:
                op.open(base + "/signin", urllib.parse.urlencode({"login": EAST, "password": self.pw[EAST]}).encode())
                self.fail("expected a redirect")
            except urllib.error.HTTPError as e:
                self.assertEqual(e.code, 303)
                cookie = e.headers["Set-Cookie"].split(";")[0]
            req = urllib.request.Request(base + "/api/view/claims-by-region", headers={"Cookie": cookie})
            self.assertEqual(list(json.loads(direct.open(req).read())["cells"]), ["East"])
            import socket
            with socket.create_connection(("127.0.0.1", httpd.server_address[1]), timeout=5) as s:
                s.sendall(b"POST /signin HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Length: -1\r\n\r\n")
                resp = s.recv(1024)
            self.assertTrue(resp.startswith(b"HTTP/1.0 400"), "negative Content-Length must be refused with 400, not read(-1)")
        finally:
            stop.set()
            th.join(5)


if __name__ == "__main__":
    unittest.main()
