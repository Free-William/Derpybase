#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""T6 · Publish to Tableau Server or Cloud (DRAFT).

A blend module: it takes what T1, T1b or T1c wrote (.tds, .tdsx, .twb, .twbx) and publishes it through Tableau's
REST API, so the last manual step of the hand-off (open in Desktop, Server > Publish) becomes one command. Standard
library only.

  1. plan      files -> what will be published where (project, name, overwrite), printed before anything is sent
  2. sign in   a personal access token from the environment (TABLEAU_PAT_NAME, TABLEAU_PAT_SECRET), never a file or
               a command line; the session token lives in memory only
  3. publish   one request per file (Tableau's single-request publish, up to 64 MB), into the named project; a data
               source keeps its name, so an overwrite replaces the published one and workbooks on it keep working
  4. check     each response must name the published item's id and project; the receipt lists them
  5. sign out  always, even after a failure

Database credentials are never embedded unless asked (--embed-user, password from DERPY_DB_PASSWORD), because hiding
isn't access control: Tableau then asks each viewer to sign in to the database, and the database's own grants decide.

  python publish_tableau.py --server https://tableau.example --site SITE --project "Claims" FILE [...] [--overwrite]
                            [--dry-run] [--embed-user USER] [--api 3.27]

Not yet run against a real Tableau site; the tests run it against a local stand-in that answers the way Tableau's
REST API reference says it does (help.tableau.com, Publishing Methods, read 2026-12-03).
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
import xml.etree.ElementTree as ET

VERSION = "bi-publish v0.1 (draft)"
NS = {"t": "http://tableau.com/api"}
API = "3.27"                     # Tableau Server 2025.3 and Tableau Cloud from December 2025; 3.30 is Server 2026.3.1
MAX_SINGLE = 64 * 1024 * 1024    # Tableau's limit for a single-request publish
KINDS = {".tds": "datasource", ".tdsx": "datasource", ".hyper": "datasource", ".twb": "workbook", ".twbx": "workbook"}


class TableauError(RuntimeError):
    pass


def _x(s):
    return (s or "").replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")


def item_name(path):
    """The name a file publishes under: a data source by its own caption (T1 writes it), else the file's stem. Server
    overwrites match on that name and the project, not on the file name."""
    stem = os.path.splitext(os.path.basename(path))[0]
    stem = stem.replace(" - open me in Tableau", "")
    if path.endswith(".tds"):
        try:
            root = ET.parse(path).getroot()
            return root.get("formatted-name") or root.get("caption") or stem
        except ET.ParseError:
            return stem
    return stem


def plan(files, project, overwrite):
    out = []
    for f in files:
        ext = os.path.splitext(f)[1].lower()
        if ext not in KINDS:
            raise ValueError("%s: Tableau publishes .tds, .tdsx, .hyper, .twb or .twbx" % f)
        size = os.path.getsize(f)
        if size > MAX_SINGLE:
            raise ValueError("%s is %d MB; over Tableau's 64 MB single-request limit (upload sessions aren't built yet)" % (f, size // 2 ** 20))
        out.append({"file": f, "kind": KINDS[ext], "name": item_name(f), "project": project, "overwrite": bool(overwrite), "bytes": size})
    # data sources before workbooks, so a workbook that reads a published source finds it
    return sorted(out, key=lambda p: (p["kind"] != "datasource", p["file"]))


def multipart(payload_xml, part, filename, data):
    """Tableau's multipart/mixed body: request_payload (XML) then the file, as its reference shows."""
    boundary = uuid.uuid4().hex
    head = ("--%s\r\nContent-Disposition: name=\"request_payload\"\r\nContent-Type: text/xml\r\n\r\n%s\r\n"
            "--%s\r\nContent-Disposition: name=\"%s\"; filename=\"%s\"\r\nContent-Type: application/octet-stream\r\n\r\n"
            % (boundary, payload_xml, boundary, part, filename.replace('"', "")))
    return head.encode("utf-8") + data + ("\r\n--%s--\r\n" % boundary).encode(), "multipart/mixed; boundary=%s" % boundary


class Client:
    def __init__(self, server, site, api=API, opener=None):
        self.base = server.rstrip("/") + "/api/" + api
        self.site_url, self.token, self.site_id = site, None, None
        self.open = opener or urllib.request.urlopen

    def _req(self, method, path, body=None, ctype="application/xml"):
        req = urllib.request.Request(self.base + path, data=body, method=method)
        if body is not None:
            req.add_header("Content-Type", ctype)
        req.add_header("Accept", "application/xml")
        if self.token:
            req.add_header("X-Tableau-Auth", self.token)
        try:
            with self.open(req, timeout=120) as r:
                text = r.read()
        except urllib.error.HTTPError as e:
            raise TableauError(_error(e.read(), e.code)) from None
        return ET.fromstring(text) if text.strip() else None

    def sign_in(self, pat_name, pat_secret):
        body = ('<tsRequest><credentials personalAccessTokenName="%s" personalAccessTokenSecret="%s">'
                '<site contentUrl="%s" /></credentials></tsRequest>' % (_x(pat_name), _x(pat_secret), _x(self.site_url))).encode()
        r = self._req("POST", "/auth/signin", body)
        cred = r.find("t:credentials", NS)
        if cred is None or not cred.get("token"):
            raise TableauError("sign-in answered without a token")
        self.token, self.site_id = cred.get("token"), cred.find("t:site", NS).get("id")
        return self.site_id

    def sign_out(self):
        if self.token:
            try:
                self._req("POST", "/auth/signout", b"")
            finally:
                self.token = None

    def project_id(self, name):
        q = urllib.parse.quote("name:eq:%s" % name, safe=":")
        r = self._req("GET", "/sites/%s/projects?filter=%s" % (self.site_id, q))
        hits = [p for p in r.iter("{%s}project" % NS["t"]) if p.get("name") == name]
        if len(hits) != 1:
            raise TableauError("project %r: %s" % (name, "not found on the site" if not hits else "more than one with that name; nested projects need an id"))
        return hits[0].get("id")

    def publish(self, p, project_id, embed=None):
        cred = ""
        if embed:
            cred = '<connectionCredentials name="%s" password="%s" embed="true" />' % (_x(embed[0]), _x(embed[1]))
        if p["kind"] == "datasource":
            payload = '<tsRequest><datasource name="%s" description="%s">%s<project id="%s" /></datasource></tsRequest>' % (
                _x(p["name"]), _x("Published by %s" % VERSION), cred, _x(project_id))
        else:
            conns = "<connections><connection>%s</connection></connections>" % cred if cred else ""
            payload = '<tsRequest><workbook name="%s" showTabs="true">%s<project id="%s" /></workbook></tsRequest>' % (
                _x(p["name"]), conns, _x(project_id))
        with open(p["file"], "rb") as f:
            data = f.read()
        body, ctype = multipart(payload, "tableau_" + p["kind"], os.path.basename(p["file"]), data)
        path = "/sites/%s/%ss?overwrite=%s" % (self.site_id, p["kind"], "true" if p["overwrite"] else "false")
        r = self._req("POST", path, body, ctype)
        el = r.find("t:" + p["kind"], NS) if r is not None else None
        if el is None or not el.get("id"):
            raise TableauError("%s: Tableau answered without the published %s's id" % (p["file"], p["kind"]))
        proj = el.find("t:project", NS)
        if proj is not None and proj.get("id") and proj.get("id") != project_id:
            raise TableauError("%s landed in project %s, not %s" % (p["file"], proj.get("id"), project_id))
        return {"id": el.get("id"), "name": el.get("name"), "contentUrl": el.get("contentUrl"), "webpageUrl": el.get("webpageUrl")}


def _error(text, code):
    try:
        e = ET.fromstring(text).find("t:error", NS)
        return "HTTP %d: %s %s" % (code, e.findtext("t:summary", "", NS), e.findtext("t:detail", "", NS)) if e is not None else "HTTP %d" % code
    except ET.ParseError:
        return "HTTP %d" % code


def run(server, site, project, files, overwrite=False, dry_run=False, embed_user=None, api=API, env=None, opener=None):
    env = os.environ if env is None else env
    steps = plan(files, project, overwrite)
    rec = {"by": VERSION, "server": server, "site": site, "project": project, "plan": steps, "published": [], "dry_run": dry_run}
    if dry_run:
        return rec
    name, secret = env.get("TABLEAU_PAT_NAME"), env.get("TABLEAU_PAT_SECRET")
    if not name or not secret:
        raise TableauError("set TABLEAU_PAT_NAME and TABLEAU_PAT_SECRET (a personal access token); they're never read from a file")
    embed = None
    if embed_user:
        if not env.get("DERPY_DB_PASSWORD"):
            raise TableauError("--embed-user needs DERPY_DB_PASSWORD in the environment")
        embed = (embed_user, env["DERPY_DB_PASSWORD"])
    c = Client(server, site, api, opener)
    c.sign_in(name, secret)
    try:
        pid = c.project_id(project)
        for p in steps:
            got = c.publish(p, pid, embed)
            rec["published"].append(dict(got, file=os.path.basename(p["file"]), kind=p["kind"], project_id=pid))
    finally:
        c.sign_out()
    return rec


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("files", nargs="+")
    a.add_argument("--server", required=True)
    a.add_argument("--site", default="", help="the site's content URL ('' for the default site)")
    a.add_argument("--project", required=True)
    a.add_argument("--overwrite", action="store_true")
    a.add_argument("--dry-run", action="store_true")
    a.add_argument("--embed-user")
    a.add_argument("--api", default=API)
    a.add_argument("--receipt", default="publish-receipt.json")
    x = a.parse_args(argv)
    rec = run(x.server, x.site, x.project, x.files, x.overwrite, x.dry_run, x.embed_user, x.api)
    for p in rec["plan"]:
        print("1. plan     %s %r -> project %r%s" % (p["kind"], p["name"], p["project"], " (overwrite)" if p["overwrite"] else ""))
    for p in rec["published"]:
        print("3. publish  %s %r id %s" % (p["kind"], p["name"], p["id"]))
    with open(x.receipt, "w") as f:
        json.dump(rec, f, indent=1)


if __name__ == "__main__":
    main()
