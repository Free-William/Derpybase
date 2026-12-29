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

  python publish_tableau.py --server https://tableau.example --site SITE --project "Finance/Claims" FILE [...]
                            [--overwrite] [--dry-run] [--embed-user USER] [--project-id ID] [--api 3.27]

Tableau Cloud reaches a database on a private network only through Tableau Bridge; a localhost URL in the files won't
connect from Cloud. The REST version steps down to the server's own when it is older (serverinfo).

Not yet run against a real Tableau site; the tests run it against a local stand-in that answers the way Tableau's
REST API reference says it does (help.tableau.com, Publishing Methods, read 2026-12-03).
"""
import argparse
import re
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
import xml.etree.ElementTree as ET
import zipfile

VERSION = "bi-publish v0.1 (draft)"
NS = {"t": "http://tableau.com/api"}
API = "3.27"                     # Tableau Server 2025.3 and Tableau Cloud from December 2025; 3.30 is Server 2026.3.1
MAX_SINGLE = 64 * 1024 * 1024    # Tableau's limit for a single-request publish
KINDS = {".tds": "datasource", ".tdsx": "datasource", ".hyper": "datasource", ".twb": "workbook", ".twbx": "workbook"}


class TableauError(RuntimeError):
    pass


def _x(s):
    if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]", s or ""):
        raise TableauError("invalid XML character")
    return (s or "").replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")


def _tds_root(path):
    """The data source XML: the file itself, or the .tds inside a .tdsx."""
    if path.lower().endswith(".tdsx"):
        with zipfile.ZipFile(path) as z:
            inner = [n for n in z.namelist() if n.lower().endswith(".tds")]
            return ET.fromstring(z.read(inner[0])) if inner else None
    return ET.parse(path).getroot()


def item_name(path):
    """The name a file publishes under: a data source by its own caption (T1 writes it), else the file's stem. Server
    overwrites match on that name and the project, not on the file name. Desktop's formatted-name is often an internal
    id (federated.0hx...), so it counts only when it reads like a name."""
    stem = os.path.splitext(os.path.basename(path))[0]
    stem = stem.replace(" - open me in Tableau", "")
    if path.lower().endswith((".tds", ".tdsx")):
        try:
            root = _tds_root(path)
        except (ET.ParseError, zipfile.BadZipFile, OSError):
            return stem
        if root is None:
            return stem
        fn = root.get("formatted-name") or ""
        return root.get("caption") or (fn if fn and not fn.startswith("federated.") else "") or stem
    return stem


def embeds_own_connection(path):
    """True when a workbook connects to the database itself rather than to a published data source (sqlproxy): then
    publishing data sources beside it doesn't make it use them."""
    try:
        if path.lower().endswith(".twbx"):
            with zipfile.ZipFile(path) as z:
                inner = [n for n in z.namelist() if n.lower().endswith(".twb")]
                root = ET.fromstring(z.read(inner[0])) if inner else None
        else:
            root = ET.parse(path).getroot()
    except (ET.ParseError, zipfile.BadZipFile, OSError):
        return None
    if root is None:
        return None
    classes = {c.get("class") for c in root.iter() if c.tag.rsplit("...", 1)[-1] == "connection"}
    return bool(classes - {None, "sqlproxy", "federated"})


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
    # data sources before workbooks, so a workbook that reads a published source (sqlproxy) finds it
    out = sorted(out, key=lambda p: (p["kind"] != "datasource", p["file"]))
    if any(p["kind"] == "datasource" for p in out):
        for p in out:
            if p["kind"] == "workbook" and embeds_own_connection(p["file"]):
                p["note"] = ("connects to the database itself, not to the published data sources: it publishes as it is, "
                             "and the sources publish beside it for other workbooks")
    return out


def multipart(payload_xml, part, filename, data):
    """Tableau's multipart/mixed body: request_payload (XML) then the file, as its reference shows."""
    if re.search(r'[\x00-\x1f\x7f-\x9f"\\]', part + filename):
        raise TableauError("invalid multipart name")
    boundary = uuid.uuid4().hex
    head = ("--%s\r\nContent-Disposition: name=\"request_payload\"\r\nContent-Type: text/xml\r\n\r\n%s\r\n"
            "--%s\r\nContent-Disposition: name=\"%s\"; filename=\"%s\"\r\nContent-Type: application/octet-stream\r\n\r\n"
            % (boundary, payload_xml, boundary, part, filename.replace('"', "")))
    return head.encode("utf-8") + data + ("\r\n--%s--\r\n" % boundary).encode(), "multipart/mixed; boundary=%s" % boundary


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _v(s):
    if not re.fullmatch(r"[0-9]{1,4}\.[0-9]{1,4}", s):
        raise TableauError("invalid Tableau REST version")
    return tuple(int(x) for x in s.split(".") if x.isdigit())


class Client:
    def __init__(self, server, site, api=API, opener=None):
        _v(api)
        self.server = server.rstrip("/")
        self.base = self.server + "/api/" + api
        self.api = api
        self.site_url, self.token, self.site_id = site, None, None
        self.open = opener or urllib.request.build_opener(NoRedirect()).open

    def negotiate(self):
        """Use the server's own REST API version when it is older than ours (serverinfo answers without a sign-in on
        every version since 2.4), so an on-premises Server a few releases back isn't refused."""
        try:
            with self.open(urllib.request.Request(self.server + "/api/2.4/serverinfo", headers={"Accept": "application/xml"}), timeout=30) as r:
                el = ET.fromstring(r.read()).find(".//t:restApiVersion", NS)
        except (urllib.error.URLError, ET.ParseError, OSError):
            return self.api
        if el is not None and el.text and _v(el.text.strip()) < _v(self.api):
            self.api = el.text.strip()
            self.base = self.server + "/api/" + self.api
        return self.api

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
        cred = r.find("t:credentials", NS) if r is not None else None
        if cred is None or not cred.get("token"):
            raise TableauError("sign-in answered without a token")
        self.token = cred.get("token")
        site = cred.find("t:site", NS)
        if site is None or not re.fullmatch(r"[a-zA-Z0-9_-]+", site.get("id", "")):
            raise TableauError("missing or invalid site id")
        self.site_id = site.get("id")
        return self.site_id

    def sign_out(self):
        if self.token:
            try:
                self._req("POST", "/auth/signout", b"")
            finally:
                self.token = None

    def projects(self):
        """Every project on the site, page by page (matched here, not in a filter, so a comma in a name is fine)."""
        out, page = [], 1
        while True:
            r = self._req("GET", "/sites/%s/projects?pageSize=1000&pageNumber=%d" % (self.site_id, page))
            before = len(out)
            out += [{"id": p.get("id"), "name": p.get("name"), "parent": p.get("parentProjectId")}
                    for p in r.iter("{%s}project" % NS["t"])]
            if before == len(out):
                return out
            pg = r.find("t:pagination", NS)
            total = int(pg.get("totalAvailable", "0")) if pg is not None else len(out)
            if len(out) >= total or page > 100:
                return out
            page += 1

    def project_id(self, path):
        """A project by name, or by its path from the top ("Finance/Claims") when names repeat under different parents."""
        if not path.strip("/ "):
            raise TableauError("empty project path")
        ps = self.projects()
        parts = [x for x in path.split("/") if x] if "/" in path and not any(p["name"] == path for p in ps) else [path]
        hits = [p for p in ps if p["name"] == parts[0] and (len(parts) == 1 or not p["parent"])]
        for name in parts[1:]:
            hits = [p for p in ps if p["name"] == name and any(p["parent"] == h["id"] for h in hits)]
        if len(hits) != 1:
            raise TableauError("project %r: %s" % (path, "not found on the site" if not hits else
                                                    "more than one with that name; give its path from the top (Parent/Child) or --project-id"))
        return hits[0]["id"]

    def publish(self, p, project_id, embed=None):
        cred = ""
        if embed:
            cred = '<connectionCredentials name="%s" password="%s" embed="true" />' % (_x(embed[0]), _x(embed[1]))
        if p["kind"] == "datasource":
            # no description: an overwrite would replace the one a steward wrote on Server
            payload = '<tsRequest><datasource name="%s">%s<project id="%s" /></datasource></tsRequest>' % (
                _x(p["name"]), cred, _x(project_id))
        else:
            payload = '<tsRequest><workbook name="%s" showTabs="true"><project id="%s" /></workbook></tsRequest>' % (
                _x(p["name"]), _x(project_id))
        with open(p["file"], "rb") as f:
            data = f.read()
        body, ctype = multipart(payload, "tableau_" + p["kind"], os.path.basename(p["file"]), data)
        path = "/sites/%s/%ss?overwrite=%s" % (self.site_id, p["kind"], "true" if p["overwrite"] else "false")
        r = self._req("POST", path, body, ctype)
        el = r.find("t:" + p["kind"], NS) if r is not None else None
        if el is None or not el.get("id"):
            raise TableauError("%s: Tableau answered without the published %s's id" % (p["file"], p["kind"]))
        proj = el.find("t:project", NS)
        if proj is None or not proj.get("id"):
            raise TableauError("missing project id")
        if proj is not None and proj.get("id") and proj.get("id") != project_id:
            raise TableauError("%s landed in project %s, not %s" % (p["file"], proj.get("id"), project_id))
        return {"id": el.get("id"), "name": el.get("name"), "contentUrl": el.get("contentUrl"), "webpageUrl": el.get("webpageUrl")}


def _error(text, code):
    try:
        e = ET.fromstring(text).find("t:error", NS)
        return "HTTP %d: %s %s" % (code, e.findtext("t:summary", "", NS), e.findtext("t:detail", "", NS)) if e is not None else "HTTP %d" % code
    except ET.ParseError:
        return "HTTP %d" % code


def run(server, site, project, files, overwrite=False, dry_run=False, embed_user=None, api=API, env=None, opener=None,
        allow_insecure=False, project_id=None):
    env = os.environ if env is None else env
    try:
        url = urllib.parse.urlsplit(server)
        _ = url.port  # urlsplit defers port validation
    except ValueError as exc:
        raise TableauError("invalid server address") from exc
    local = allow_insecure and url.scheme == "http" and url.hostname in {"localhost", "127.0.0.1", "::1"}
    if not url.hostname or url.username is not None or url.query or url.fragment or (url.scheme != "https" and not local):
        raise TableauError("%s isn't https: the token and any database password would cross the network in the clear "
                           "(--allow-insecure for a test server only)" % server)
    steps = plan(files, project, overwrite)
    if embed_user and any(p["kind"] == "workbook" for p in steps):
        raise TableauError("--embed-user embeds a data source's credentials; publish workbooks without it (their viewers "
                           "sign in to the database, or the workbook reads a published source that holds them)")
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
    rec["api"] = c.negotiate()
    try:
        c.sign_in(name, secret)
        pid = project_id or c.project_id(project)
        for p in steps:
            got = c.publish(p, pid, embed)
            rec["published"].append(dict(got, file=os.path.basename(p["file"]), kind=p["kind"], project_id=pid))
    except Exception as e:
        e.receipt = rec                       # what did publish before the failure, for the receipt
        raise
    finally:
        primary = sys.exc_info()[1]
        try:
            c.sign_out()
        except Exception as cleanup:
            if primary is None:
                cleanup.receipt = rec
                raise
            rec["sign_out_failed"] = True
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
    a.add_argument("--project-id", help="the project's id, when its name isn't unique")
    a.add_argument("--allow-insecure", action="store_true", help="allow http:// (a local test server only)")
    x = a.parse_args(argv)
    try:
        rec = run(x.server, x.site, x.project, x.files, x.overwrite, x.dry_run, x.embed_user, x.api,
                  allow_insecure=x.allow_insecure, project_id=x.project_id)
    except TableauError as e:
        if getattr(e, "receipt", None):
            rec = dict(e.receipt, failed=str(e))
            with open(x.receipt, "w") as f:
                json.dump(rec, f, indent=1)
            print("stopped: %s; %d item(s) published before that, listed in %s" % (e, len(rec["published"]), x.receipt), file=sys.stderr)
        else:
            print("stopped: %s" % e, file=sys.stderr)
        return 1
    for p in rec["plan"]:
        print("1. plan     %s %r -> project %r%s" % (p["kind"], p["name"], p["project"], " (overwrite)" if p["overwrite"] else ""))
        if p.get("note"):
            print("           note: %s" % p["note"])
    for p in rec["published"]:
        print("3. publish  %s %r id %s" % (p["kind"], p["name"], p["id"]))
    with open(x.receipt, "w") as f:
        json.dump(rec, f, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
