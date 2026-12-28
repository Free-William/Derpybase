# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Witness checks for T6, publish to Tableau Server or Cloud (DRAFT), against a local stand-in that answers the way
Tableau's REST API reference says (sign-in, projects, single-request publish, sign-out). Not a real Tableau site.

  python -m unittest test_publish_tableau -v        (from modules/bi-publish)
"""
import http.server
import json
import os
import re
import shutil
import sys
import tempfile
import threading
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import publish_tableau as pt  # noqa: E402

TDS = '<?xml version="1.0"?><datasource formatted-name="Claims (warehouse)" inline="true" version="18.1"></datasource>'
ENV = {"TABLEAU_PAT_NAME": "derpy-pat", "TABLEAU_PAT_SECRET": "pat-Secret-123"}


class Stand(http.server.BaseHTTPRequestHandler):
    """Tableau's REST API, as far as T6 uses it."""
    state = None

    def log_message(self, *a):
        pass

    def _send(self, code, body):
        b = ('<?xml version="1.0"?><tsResponse xmlns="http://tableau.com/api">%s</tsResponse>' % body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/xml")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(n)
        s = self.state
        s["calls"].append((self.command, self.path, dict(self.headers), body))
        if self.path.endswith("/auth/signin"):
            if b'personalAccessTokenSecret="pat-Secret-123"' not in body:
                return self._send(401, '<error code="401001"><summary>Signin Error</summary><detail>bad token</detail></error>')
            return self._send(200, '<credentials token="tok-1"><site id="site-9" contentUrl="heron" /><user id="u-1" /></credentials>')
        if self.path.endswith("/auth/signout"):
            s["signed_out"] = True
            self.send_response(204)
            self.end_headers()
            return
        if self.headers.get("X-Tableau-Auth") != "tok-1":
            return self._send(401, '<error code="401002"><summary>Unauthorized</summary><detail>no token</detail></error>')
        m = re.match(r"/api/[\d.]+/sites/site-9/(datasources|workbooks)\?overwrite=(true|false)$", self.path)
        if not m:
            return self._send(404, '<error code="404000"><summary>Not found</summary><detail>%s</detail></error>' % self.path)
        kind = m.group(1)[:-1]
        ctype = self.headers.get("Content-Type", "")
        bnd = re.search(r"boundary=(\S+)", ctype)
        if not ctype.startswith("multipart/mixed") or not bnd:
            return self._send(400, "<error code=\"400000\"><summary>Bad Request</summary><detail>multipart/mixed</detail></error>")
        parts = body.split(b"--" + bnd.group(1).encode())
        if not (b'name="request_payload"' in parts[1] and ('name="tableau_%s"' % kind).encode() in parts[2] and parts[-1].startswith(b"--")):
            return self._send(400, "<error code=\"400000\"><summary>Bad Request</summary><detail>parts</detail></error>")
        name = re.search(rb'<%s name="([^"]*)"' % kind.encode(), parts[1]).group(1).decode()
        if m.group(2) == "false" and (kind, name) in s["items"]:
            return self._send(409, '<error code="409004"><summary>Conflict</summary><detail>exists</detail></error>')
        s["items"][(kind, name)] = parts[2].split(b"\r\n\r\n", 1)[1][:-2]
        pid = re.search(rb'<project id="([^"]*)"', parts[1]).group(1).decode()
        landed = s.get("land_in") or pid
        return self._send(201, '<%s id="%s-1" name="%s" contentUrl="x"><project id="%s" name="Claims" /></%s>' % (kind, kind, name, landed, kind))

    def do_GET(self):
        s = self.state
        s["calls"].append((self.command, self.path, dict(self.headers), b""))
        if self.path == "/api/2.4/serverinfo":                       # answers without a sign-in, as Tableau's does
            return self._send(200, '<serverInfo><productVersion build="x">2024.2</productVersion><restApiVersion>%s</restApiVersion>'
                                   '</serverInfo>' % s.get("server_api", "3.30"))
        if self.headers.get("X-Tableau-Auth") != "tok-1":
            return self._send(401, '<error code="401002"><summary>Unauthorized</summary><detail>no token</detail></error>')
        m = re.search(r"/projects\?pageSize=(\d+)&pageNumber=(\d+)$", self.path)
        if m:
            size, page = int(m.group(1)), int(m.group(2))
            size = min(size, s.get("page_size", size))
            ps = s["projects"][(page - 1) * size:page * size]
            body = "".join('<project id="%s" name="%s"%s />' % (p[0], p[1].replace("&", "&amp;").replace('"', "&quot;"),
                                                                ' parentProjectId="%s"' % p[2] if len(p) > 2 else "") for p in ps)
            return self._send(200, '<pagination pageNumber="%d" pageSize="%d" totalAvailable="%d" /><projects>%s</projects>'
                              % (page, size, len(s["projects"]), body))
        return self._send(404, "<error code=\"404000\"><summary>Not found</summary><detail></detail></error>")


class Publish(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="publish-")
        Stand.state = {"calls": [], "items": {}, "projects": [("p-1", "Claims"), ("p-2", "Other")], "signed_out": False}
        self.httpd = http.server.HTTPServer(("127.0.0.1", 0), Stand)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.server = "http://127.0.0.1:%d" % self.httpd.server_address[1]
        self.tds = os.path.join(self.tmp, "Claims.tds")
        with open(self.tds, "w") as f:
            f.write(TDS)
        self.twb = os.path.join(self.tmp, "warehouse - open me in Tableau.twb")
        with open(self.twb, "w") as f:
            f.write("<workbook/>")

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_it(self, **kw):
        kw.setdefault("allow_insecure", True)                 # the stand-in is plain http on localhost
        return pt.run(self.server, "heron", kw.pop("project", "Claims"), kw.pop("files", [self.twb, self.tds]), env=kw.pop("env", ENV), **kw)

    def test_publishes_sources_first_under_their_own_names(self):
        rec = self.run_it(overwrite=True)
        self.assertEqual([(p["kind"], p["name"]) for p in rec["published"]],
                         [("datasource", "Claims (warehouse)"), ("workbook", "warehouse")])
        self.assertEqual(Stand.state["items"][("datasource", "Claims (warehouse)")], TDS.encode())   # the file, byte for byte
        self.assertTrue(Stand.state["signed_out"])
        self.assertTrue(all(p["project_id"] == "p-1" for p in rec["published"]))

    def test_secrets_stay_out_of_urls_and_the_receipt(self):
        rec = self.run_it(env=dict(ENV, DERPY_DB_PASSWORD="db-Pass-9"), embed_user="reader", files=[self.tds])
        text = json.dumps(rec)
        for secret in ("pat-Secret-123", "db-Pass-9", "tok-1"):
            self.assertNotIn(secret, text)
            self.assertFalse([c for c in Stand.state["calls"] if secret in c[1]], secret)
        pub = [c for c in Stand.state["calls"] if "/datasources?" in c[1]][0]
        self.assertIn(b'<connectionCredentials name="reader" password="db-Pass-9" embed="true" />', pub[3])

    def test_no_embedding_unless_asked(self):
        self.run_it()
        for c in Stand.state["calls"]:
            self.assertNotIn(b"connectionCredentials", c[3])

    def test_no_token_no_call(self):
        with self.assertRaisesRegex(pt.TableauError, "TABLEAU_PAT_NAME"):
            self.run_it(env={})
        self.assertEqual(Stand.state["calls"], [])
        with self.assertRaisesRegex(pt.TableauError, "DERPY_DB_PASSWORD"):
            self.run_it(embed_user="reader", files=[self.tds])

    def test_wrong_token_is_named(self):
        with self.assertRaisesRegex(pt.TableauError, "Signin Error"):
            self.run_it(env=dict(ENV, TABLEAU_PAT_SECRET="nope"))

    def test_without_overwrite_a_second_publish_is_refused_and_signs_out(self):
        self.run_it(files=[self.tds])
        Stand.state["signed_out"] = False
        with self.assertRaisesRegex(pt.TableauError, "Conflict"):
            self.run_it(files=[self.tds])
        self.assertTrue(Stand.state["signed_out"])      # even after a failure
        self.run_it(files=[self.tds], overwrite=True)

    def test_project_must_be_one(self):
        Stand.state["projects"].append(("p-3", "Claims"))
        with self.assertRaisesRegex(pt.TableauError, "more than one"):
            self.run_it()
        Stand.state["projects"] = [("p-2", "Other")]
        with self.assertRaisesRegex(pt.TableauError, "not found"):
            self.run_it()

    def test_landing_elsewhere_is_caught(self):
        Stand.state["land_in"] = "p-2"
        with self.assertRaisesRegex(pt.TableauError, "landed in project"):
            self.run_it(files=[self.tds])

    def test_dry_run_sends_nothing(self):
        rec = self.run_it(dry_run=True, env={})
        self.assertEqual(len(rec["plan"]), 2)
        self.assertEqual(Stand.state["calls"], [])

    def test_refuses_what_tableau_wont_take(self):
        bad = os.path.join(self.tmp, "x.csv")
        open(bad, "w").close()
        with self.assertRaises(ValueError):
            pt.plan([bad], "Claims", False)
        big = os.path.join(self.tmp, "big.tdsx")
        with open(big, "wb") as f:
            f.truncate(pt.MAX_SINGLE + 1)
        with self.assertRaisesRegex(ValueError, "64 MB"):
            pt.plan([big], "Claims", False)

    def test_https_only_unless_asked(self):
        with self.assertRaisesRegex(pt.TableauError, "isn't https"):
            self.run_it(allow_insecure=False)
        self.assertEqual(Stand.state["calls"], [])

    def test_never_overwrites_a_stewards_description(self):
        self.run_it(overwrite=True)
        for c in Stand.state["calls"]:
            if c[0] == "POST" and "/datasources?" in c[1]:
                self.assertNotIn(b"description=", c[3].split(b"\r\n\r\n", 2)[1])

    def test_projects_by_path_and_odd_names(self):
        Stand.state["projects"] = [("p-1", "Finance"), ("p-2", "Ops"), ("p-3", "Claims", "p-1"), ("p-4", "Claims", "p-2"),
                                   ("p-5", "Claims, paid & held")] + [("x-%d" % i, "Filler %d" % i) for i in range(5)]
        Stand.state["page_size"] = 3                                     # forces several pages
        rec = self.run_it(project="Finance/Claims", files=[self.tds])
        self.assertEqual(rec["published"][0]["project_id"], "p-3")
        with self.assertRaisesRegex(pt.TableauError, "Parent/Child"):
            self.run_it(project="Claims", files=[self.tds])
        rec = self.run_it(project="Claims, paid & held", files=[self.tds], overwrite=True)
        self.assertEqual(rec["published"][0]["project_id"], "p-5")
        rec = self.run_it(project="Claims", project_id="p-4", files=[self.tds], overwrite=True)
        self.assertEqual(rec["published"][0]["project_id"], "p-4")

    def test_steps_down_to_an_older_servers_api(self):
        Stand.state["server_api"] = "3.19"
        rec = self.run_it(files=[self.tds])
        self.assertEqual(rec["api"], "3.19")
        self.assertTrue(any("/api/3.19/sites/site-9/datasources" in c[1] for c in Stand.state["calls"]))
        Stand.state["server_api"] = "3.30"
        self.assertEqual(self.run_it(files=[self.tds], overwrite=True)["api"], pt.API)       # never steps up past ours

    def test_partial_publish_keeps_its_receipt(self):
        other = os.path.join(self.tmp, "Other.tds")
        with open(other, "w") as f:
            f.write(TDS.replace("Claims (warehouse)", "Other"))
        self.run_it(files=[other])                                       # exists now: the second file will conflict
        out = os.path.join(self.tmp, "r.json")
        old_env = dict(os.environ)
        os.environ.update(ENV)
        try:
            rc = pt.main([self.tds, other, "--server", self.server, "--site", "heron", "--project", "Claims",
                          "--allow-insecure", "--receipt", out])
        finally:
            os.environ.clear()
            os.environ.update(old_env)
        self.assertEqual(rc, 1)
        with open(out) as f:
            rec = json.load(f)
        self.assertEqual([p["name"] for p in rec["published"]], ["Claims (warehouse)"])
        self.assertIn("Conflict", rec["failed"])

    def test_names_come_from_the_caption_not_an_internal_id(self):
        fed = os.path.join(self.tmp, "fed.tds")
        with open(fed, "w") as f:
            f.write('<datasource caption="Claims" formatted-name="federated.0hx2kq1" inline="true" version="18.1" />')
        self.assertEqual(pt.item_name(fed), "Claims")
        with open(fed, "w") as f:
            f.write('<datasource formatted-name="federated.0hx2kq1" inline="true" version="18.1" />')
        self.assertEqual(pt.item_name(fed), "fed")
        import zipfile
        tdsx = os.path.join(self.tmp, "Packed.TDSX")
        with zipfile.ZipFile(tdsx, "w") as z:
            z.writestr("Packed.tds", '<datasource caption="Claims, packed" version="18.1" />')
            z.writestr("Data/x.hyper", b"\0")
        self.assertEqual(pt.item_name(tdsx), "Claims, packed")

    def test_a_workbook_with_its_own_connection_is_named_and_embed_refused(self):
        rec = self.run_it(dry_run=True, env={})
        wb = next(p for p in rec["plan"] if p["kind"] == "workbook")
        self.assertIn("connects to the database itself", wb["note"])
        with open(self.twb, "w") as f:
            f.write("<workbook><datasources><datasource><connection class='sqlproxy' /></datasource></datasources></workbook>")
        self.assertNotIn("note", next(p for p in self.run_it(dry_run=True, env={})["plan"] if p["kind"] == "workbook"))
        with self.assertRaisesRegex(pt.TableauError, "embed"):
            self.run_it(env=dict(ENV, DERPY_DB_PASSWORD="x"), embed_user="reader")

    def test_names_with_quotes_are_escaped(self):
        with open(self.tds, "w") as f:
            f.write(TDS.replace("Claims (warehouse)", 'Claims &amp; &quot;more&quot;'))
        self.run_it(files=[self.tds])
        self.assertIn(("datasource", 'Claims &amp; &quot;more&quot;'), Stand.state["items"])


    # audit3 (2026-12-26) AG-P2-3
    def test_audit3_a_namespaced_connection_is_still_seen(self):
        with open(self.twb, "w") as f:
            f.write("<workbook xmlns='http://www.tableausoftware.com/xml/user'><datasources><datasource>"
                    "<connection class='sqlproxy' /></datasource></datasources></workbook>")
        self.assertIs(pt.embeds_own_connection(self.twb), False)
        with open(self.twb, "w") as f:
            f.write("<workbook xmlns='http://www.tableausoftware.com/xml/user'><datasources><datasource>"
                    "<connection class='postgres' /></datasource></datasources></workbook>")
        self.assertIs(pt.embeds_own_connection(self.twb), True)

    def test_audit3_sign_in_without_a_site_is_a_named_error(self):
        c = pt.Client(self.server, "heron")
        c._req = lambda *a, **k: pt.ET.fromstring('<tsResponse xmlns="http://tableau.com/api"><credentials token="t" />'
                                                 '</tsResponse>')
        with self.assertRaisesRegex(pt.TableauError, "site"):
            c.sign_in("n", "s")

    def test_audit3_no_line_breaks_in_a_multipart_header(self):
        body, _ctype = pt.multipart("<x/>", "tableau_workbook", 'a"b\r\nContent-Type: text/html\r\n\r\nevil.twb', b"DATA")
        lines = body.split(b"\r\n")
        disp = [ln for ln in lines if ln.startswith(b"Content-Disposition") and b"filename" in ln]
        self.assertEqual(len(disp), 1)
        self.assertIn(b"evil.twb", disp[0])                   # the whole name stays on its own header line
        self.assertFalse([ln for ln in lines if ln.startswith(b"Content-Type: text/html")])

if __name__ == "__main__":
    unittest.main()
