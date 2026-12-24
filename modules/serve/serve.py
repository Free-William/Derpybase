# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""serve v0.1 (first pass): host published views for people who sign in, with the rights rows enforced on the server.

Tableau Server and the Power BI service do five things a desktop file can't: sign people in, show each of them only
what they may see, let them share, keep the data fresh on a schedule, and send it to them (subscriptions and alerts).
This does those five on one machine, with the standard library only, and everything that decides anything is rows:

  rows/settings.csv   sessions, lockout, scrypt cost, the single sign-on proxy, framing, mail
  rows/views.csv      the published views: which rights object each is, which rows, measure and grouping
  rows/schedules.csv  what the scheduler does and how often
  rows/terms.csv      the dictionary for the rows the server writes (comments, subscriptions, alerts, use)
  rights rows         who may see which rows and columns and do what (modules/rights), unchanged

Enforcement is on the server: the browser is sent the cells rights.aggregate() computed for the signed-in person
(row rules, column rules and small-cell suppression applied), never the rows behind them. A share is a proposed grant
row, so it grants nothing until someone with set_rights who didn't propose it approves it (four eyes). Comments,
subscriptions, alerts and every use are rows through the kernel's gate, with receipts.

  python modules/serve/serve.py demo [--port 8765]     the rights demo world, with demo passwords printed once
  python modules/serve/serve.py adduser LOGIN          set a password (scrypt) in serve-secrets/credentials.csv

First pass, not reviewed by anyone outside the team: run it on a trusted network, behind TLS, until it has been.
"""
import csv
import datetime
import hashlib
import hmac
import html
import io
import json
import math
import os
import re
import secrets
import smtplib
import sys
import threading
import urllib.parse
from email.message import EmailMessage
from http.server import BaseHTTPRequestHandler, HTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "modules", "rights"))
import rights as R  # noqa: E402

k = R.k
ROWS = os.path.join(HERE, "rows")
VIZ = os.path.join(ROOT, "semantic-layer", "ux", "viz")
STATIC = {"/static/viz.js": (os.path.join(VIZ, "viz.js"), "text/javascript"),
          "/static/viz.css": (os.path.join(VIZ, "viz.css"), "text/css"),
          "/static/view.js": (os.path.join(HERE, "static", "view.js"), "text/javascript"),
          "/static/serve.css": (os.path.join(HERE, "static", "serve.css"), "text/css")}
SCHEMA = {"name": "serve-dictionary-v1", "auto_approve": ("supplied",)}
EVENTS = {"name": "serve-events-v1", "auto_approve": ("supplied",)}


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def now_utc():
    return datetime.datetime.now(datetime.timezone.utc).replace(second=0, microsecond=0)


def stamp(t):
    return t.strftime("%Y-%m-%dT%H:%MZ")


def esc(s):
    return html.escape("" if s is None else str(s), quote=True)


def _header(headers, name):
    """Case-insensitive header lookup for both dict and http.client.HTTPMessage."""
    if not headers:
        return None
    v = headers.get(name)
    if v is not None:
        return v
    low = name.lower()
    for k2, val in headers.items():
        if k2.lower() == low:
            return val
    return None


MAIL_RE = re.compile(r"^[^\s@,;<>]+@[^\s@,;<>]+$")


def _valid_mail(addr):
    s = (addr or "").strip()
    return bool(s and "\r" not in s and "\n" not in s and MAIL_RE.match(s))


def _csv_cell(v):
    s = "" if v is None else str(v)
    return ("'" + s) if s and s[0] in ("=", "+", "-", "@", "\t", "\r") else s


# ----------------------------------------------------------------- passwords (scrypt, per-login salt)
def hash_password(password, n, salt=None):
    salt = salt or secrets.token_bytes(16)
    h = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=n, r=8, p=1, maxmem=64 * 1024 * 1024, dklen=32)
    return {"salt": salt.hex(), "hash": h.hex(), "n": str(n)}


def check_password(password, rec):
    h = hashlib.scrypt(password.encode("utf-8"), salt=bytes.fromhex(rec["salt"]), n=int(rec["n"]), r=8, p=1,
                       maxmem=64 * 1024 * 1024, dklen=32)
    return hmac.compare_digest(h.hex(), rec["hash"])


class Refused(Exception):
    def __init__(self, status, why):
        super().__init__(why)
        self.status, self.why = status, why


class Server:
    """Everything but the socket: handle() takes a request and returns (status, headers, body), so it is tested
    without a network, and the same object runs behind HTTPServer in serve_forever()."""

    def __init__(self, conn, rows=ROWS, credentials=None, clock=now_utc, outbox=None):
        self.conn, self.clock, self.lock = conn, clock, threading.RLock()
        self.settings = {r["setting"]: r["value"] for r in read_csv(os.path.join(rows, "settings.csv"))}
        self.views = {r["id"]: r for r in read_csv(os.path.join(rows, "views.csv"))}
        self.schedules = read_csv(os.path.join(rows, "schedules.csv"))
        self.credentials = credentials if credentials is not None else {}
        self.sessions, self.fails, self.last_run = {}, {}, {}
        self.outbox = outbox or os.path.join(os.getcwd(), self.settings["outbox"])
        self.sent_alerts = set()
        self._dummy = hash_password(secrets.token_hex(8), int(self.settings["scrypt_n"]))
        self._install_terms()

    # ------------------------------------------------------------- rows the server writes
    def _install_terms(self):
        rows = []
        for t in read_csv(os.path.join(ROWS, "terms.csv")):
            e = "term:" + t["attr"]
            rows += [{"entity": e, "attr": "meaning", "value": t["meaning"]}, {"entity": e, "attr": "type", "value": t["type"]},
                     {"entity": e, "attr": "owner", "value": "serve module"}]
            if t["allowed"]:
                rows.append({"entity": e, "attr": "allowed", "value": t["allowed"]})
        with self.lock:
            if not self.conn.execute("SELECT 1 FROM current WHERE entity='term:serve.view'").fetchone():
                R._stage_admit(self.conn, "serve-dictionary", rows, self._at(), "serve module", SCHEMA)

    def _at(self):
        """Now, but never before the store's latest recorded time (the kernel refuses time going backwards)."""
        t, latest = stamp(self.clock()), k._latest_time(self.conn)
        return max(t, latest[:16] + "Z" if len(latest) == 20 else latest) if latest else t

    def write(self, kind, p, fields, policy=EVENTS):
        """One server row (comment, subscription, alert, use) through the gate, sourced to the principal."""
        with self.lock:
            ent = "%s:%s" % (kind, secrets.token_hex(6))
            rows = [{"entity": ent, "attr": "serve." + a, "value": str(v)} for a, v in fields.items()]
            R._stage_admit(self.conn, "serve-%s" % ent.replace(":", "-"), rows, self._at(), p, policy)
            return ent

    def rows_of(self, kind):
        out = {}
        for ent, attr, value in self.conn.execute("SELECT entity, attr, value FROM current WHERE entity LIKE ? AND approval != 'rejected'",
                                                  (kind + ":%",)):
            out.setdefault(ent, {"entity": ent})[attr.split(".", 1)[-1]] = value
        return out

    def use(self, p, view, event):
        self.write("use", p or "anonymous", {"view": view or "-", "by": p or "anonymous", "event": event, "at": stamp(self.clock())})

    # ------------------------------------------------------------- who is asking
    def snap(self):
        return R.Rights(self.conn, known_at=self._at(), on=self.clock().date().isoformat())

    def principal_for_login(self, login):
        snap = self.snap()
        for p in snap.principals(("user",)):
            if (snap.ents.get(p) or {}).get("login", "").lower() == (login or "").lower():
                return p
        return None

    def sign_in(self, login, password, ip):
        st, t = self.settings, self.clock()
        key = (login or "").lower()
        recent = [x for x in self.fails.get(key, []) if (t - x).total_seconds() < 60 * int(st["lockout_minutes"])]
        if recent:
            self.fails[key] = recent
        else:
            self.fails.pop(key, None)
        if len(recent) >= int(st["lockout_after"]):
            self.use(None, None, "signin_failed")
            raise Refused(429, "Too many failed sign-ins for this login. Try again in %s minutes." % st["lockout_minutes"])
        rec = self.credentials.get(key)
        ok = check_password(password or "", rec or self._dummy) and rec is not None   # same work when the login is unknown
        p = self.principal_for_login(login) if ok else None
        if not p:
            self.fails[key] = recent
            self.fails[key].append(t)
            self.use(None, None, "signin_failed")
            raise Refused(401, "That login and password don't match.")
        self.fails.pop(key, None)
        return self._new_session(p)

    def _new_session(self, p):
        sid = secrets.token_urlsafe(32)
        self.sessions[sid] = {"p": p, "csrf": secrets.token_urlsafe(24), "born": self.clock(), "seen": self.clock()}
        self.use(p, None, "signin")
        return sid

    def who(self, headers, ip):
        """(principal, session) from the session cookie, or from a trusted identity-aware proxy's header."""
        st, t = self.settings, self.clock()
        trusted = {x.strip() for x in st["trusted_proxies"].split(",") if x.strip()}
        email = (_header(headers, st["proxy_header"]) or "").strip()
        if email and ip in trusted:
            p = self.principal_for_login(email)
            if not p:
                raise Refused(403, "The proxy signed in %s, but no principal has that login." % email)
            sid = self._cookie(headers)
            s = self.sessions.get(sid) if sid else None
            if s and s["p"] == p:
                if (t - s["born"]).total_seconds() <= 60 * int(st["session_minutes"]) and (t - s["seen"]).total_seconds() <= 60 * int(st["idle_minutes"]):
                    s["seen"] = t
                    return p, sid, s
                self.sessions.pop(sid, None)
            sid = self._new_session(p)
            self.sessions[sid]["_new"] = True
            return p, sid, self.sessions[sid]
        sid = self._cookie(headers)
        s = self.sessions.get(sid) if sid else None
        if not s:
            return None, None, None
        if (t - s["born"]).total_seconds() > 60 * int(st["session_minutes"]) or (t - s["seen"]).total_seconds() > 60 * int(st["idle_minutes"]):
            self.sessions.pop(sid, None)
            return None, None, None
        s["seen"] = t
        return s["p"], sid, s

    def _cookie(self, headers):
        name = self.settings["cookie"]
        for part in (_header(headers, "Cookie") or "").split(";"):
            a, _, b = part.strip().partition("=")
            if a == name:
                return b
        return None

    # ------------------------------------------------------------- what a principal may see
    def can(self, p, cap, view):
        return self.snap().can(p, cap, self.views[view]["object"])["allowed"]

    def _check_columns(self, p, view):
        v, snap = self.views[view], self.snap()
        for a in (v["measure"], v["by"]):
            col = snap.column(p, v["kind"], a)
            t = col["treatment"]
            if t in ("hide", "mask"):
                raise Refused(403, "%s is %s for %s" % (a, "hidden" if t == "hide" else "masked", p))
            rule = snap.cols.get(col["by"])
            if rule and rule.get("attr") == "*" and t == "aggregate_only":
                for lv in snap.levels(p, "deny"):
                    ex = [c for c in snap.cols.values()
                          if c.get("applies_to") == v["kind"] and c.get("attr") == a and c.get("principal") in lv
                          and snap._counts(c, "allow" if c.get("treatment") == "show" else "deny")]
                    if ex:
                        if any(c.get("treatment") == "mask" for c in ex):
                            raise Refused(403, "%s is masked for %s" % (a, p))
                        break

    def view_cells(self, p, view):
        v = self.views[view]
        if not self.can(p, "view", view):
            raise Refused(403, "%s may not view %s." % (p, v["title"]))
        out = R.aggregate(self.conn, p, v["kind"], v["measure"], v["by"], v["object"], self._at(), on=self.clock().date().isoformat())
        if out.get("refused"):
            raise Refused(403, out["refused"])
        return out

    # ------------------------------------------------------------- the scheduler
    def tick(self):
        """Run every schedule row that is due. Returns what ran, for the tests and the log."""
        ran, t = [], self.clock()
        for s in self.schedules:
            last = self.last_run.get(s["id"])
            if last and (t - last).total_seconds() < 60 * int(s["every_minutes"]):
                continue
            self.last_run[s["id"]] = t
            ran.append((s["id"], getattr(self, "_" + s["action"])()))
        return ran

    def _reload(self):
        return "rows read as of %s" % self._at()

    def _send_subscriptions(self):
        sent = 0
        for sub in self.rows_of("sub").values():
            p, view = sub.get("by"), sub.get("view")
            if view not in self.views:
                continue
            key = "sub-last:" + sub["entity"]
            last = self.last_run.get(key)
            if last and (self.clock() - last).total_seconds() < 60 * int(sub.get("every") or 1440):
                continue
            self.last_run[key] = self.clock()
            try:
                if not self.can(p, "download_summary", view):
                    raise Refused(403, "%s may not download summarised data from %s." % (p, self.views[view]["title"]))
                cells = self.view_cells(p, view)   # as the subscriber sees it, never as anyone else
                body = self._as_text(view, cells)
            except Refused as e:
                body = "This subscription can't be sent: %s" % e.why
            try:
                self.mail(sub.get("mail"), "%s (your subscription)" % self.views[view]["title"], body)
                sent += 1
            except (ValueError, OSError, smtplib.SMTPException):
                continue
        return "%d sent" % sent

    def _check_alerts(self):
        fired = 0
        for al in self.rows_of("alert").values():
            p, view = al.get("by"), al.get("view")
            if view not in self.views:
                continue
            try:
                if not self.can(p, "download_summary", view):
                    continue
                cells = self.view_cells(p, view)
            except Refused:
                continue
            c = cells["total"] if al.get("cell") == "*" else (cells["cells"].get(al.get("cell")) or None)
            if c is None:   # suppressed or not visible: an alert never reveals a hidden or small cell
                continue
            v, th = c["sum"], float(al.get("threshold"))
            crossed = v > th if al.get("op") == "above" else v < th
            if crossed and al["entity"] not in self.sent_alerts:
                try:
                    self.mail(al.get("mail"), "Alert: %s %s %s" % (self.views[view]["title"], al.get("op"), al.get("threshold")),
                              "%s for %s is %s, %s your threshold of %s." % (self.views[view]["title"], al.get("cell"), v, al.get("op"), th))
                except (ValueError, OSError, smtplib.SMTPException):
                    continue
                self.sent_alerts.add(al["entity"])
                fired += 1
            elif not crossed:
                self.sent_alerts.discard(al["entity"])   # back under: the next crossing mails again
        return "%d fired" % fired

    def _as_text(self, view, cells):
        v = self.views[view]
        lines = ["%s, by %s, as of %s" % (v["title"], v["by"].split(".")[-1], self._at()), ""]
        for g, c in cells["cells"].items():
            lines.append("  %-20s %s" % (g, "suppressed (fewer than %s rows)" % cells["min_cell"] if c is None else "%.2f (%d rows)" % (c["sum"], c["rows"])))
        lines += ["", "Receipt: %s" % cells.get("receipt", "")]
        return "\n".join(lines)

    def mail(self, to, subject, body):
        msg = EmailMessage()
        msg["From"], msg["To"], msg["Subject"] = self.settings["mail_from"], to, subject
        msg.set_content(body)
        if self.settings.get("smtp_host"):
            with smtplib.SMTP(self.settings["smtp_host"], int(self.settings["smtp_port"]), timeout=20) as s:
                s.send_message(msg)
        else:
            os.makedirs(self.outbox, exist_ok=True)
            with open(os.path.join(self.outbox, "%s-%s.eml" % (stamp(self.clock()).replace(":", ""), secrets.token_hex(4))), "wb") as f:
                f.write(bytes(msg))

    # ------------------------------------------------------------- HTTP
    def headers_for(self, ctype, extra=None):
        h = {"Content-Type": ctype, "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "Cache-Control": "no-store",
             "Content-Security-Policy": "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
                                        "form-action 'self'; base-uri 'none'; frame-ancestors %s" % self.settings["frame_ancestors"]}
        if self.settings["frame_ancestors"].strip() == "'none'":
            h["X-Frame-Options"] = "DENY"
        h.update(extra or {})
        return h

    def page(self, title, body, p=None, s=None):
        nav = ('<form method="post" action="/signout" class="out"><input type="hidden" name="csrf" value="%s">%s · '
               '<button>Sign out</button></form>' % (esc(s["csrf"]), esc(p))) if p else ""
        return ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
                '<title>%s · DERPYBase</title><link rel="stylesheet" href="/static/serve.css"><link rel="stylesheet" href="/static/viz.css">'
                '</head><body><header><a href="/">DERPYBase</a>%s</header><main>%s</main></body></html>' % (esc(title), nav, body))

    def handle(self, method, path, headers, body=b"", ip="127.0.0.1", https=False):
        try:
            with self.lock:
                return self._route(method, path, headers, body, ip, https)
        except Refused as e:
            if path.startswith("/api/"):
                return e.status, self.headers_for("application/json"), json.dumps({"refused": e.why}).encode()
            return e.status, self.headers_for("text/html; charset=utf-8"), self.page("Refused", '<p class="refused">%s</p><p><a href="/">Back</a></p>' % esc(e.why)).encode()

    def _form(self, body):
        return {a: b[0] for a, b in urllib.parse.parse_qs(body.decode("utf-8", "replace"), keep_blank_values=True).items()}

    def _cookie_header(self, sid, https, headers, ip, clear=False):
        st = self.settings
        proto = (_header(headers, "X-Forwarded-Proto") or "").split(",")[0].strip().lower()
        secure = st["secure_cookie"] == "yes" or (st["secure_cookie"] == "auto" and (https or (ip in {x.strip() for x in st["trusted_proxies"].split(",") if x.strip()} and proto == "https")))
        return "%s=%s; Path=/; HttpOnly; SameSite=Strict%s%s" % (st["cookie"], "" if clear else sid, "; Secure" if secure else "", "; Max-Age=0" if clear else "")

    def _route(self, method, path, headers, body, ip, https):
        url = urllib.parse.urlsplit(path)
        route, html_t = url.path, "text/html; charset=utf-8"
        if method == "GET" and route in STATIC:
            fp, ct = STATIC[route]
            with open(fp, "rb") as f:
                return 200, self.headers_for(ct + "; charset=utf-8", {"Cache-Control": "public, max-age=300"}), f.read()
        if method == "POST" and route == "/signin":
            f = self._form(body)
            old_sid = self._cookie(headers)
            sid = self.sign_in(f.get("login"), f.get("password"), ip)
            if old_sid and old_sid != sid:
                self.sessions.pop(old_sid, None)
            return 303, self.headers_for(html_t, {"Location": "/", "Set-Cookie": self._cookie_header(sid, https, headers, ip)}), b""
        p, sid, s = self.who(headers, ip)
        if not p:
            if route.startswith("/api/"):
                raise Refused(401, "Sign in first.")
            form = ('<h1>Sign in</h1><form method="post" action="/signin" class="signin"><label>Login <input name="login" autocomplete="username" required></label>'
                    '<label>Password <input name="password" type="password" autocomplete="current-password" required></label><button>Sign in</button></form>'
                    '<p class="small">Or sign in through your organisation\'s single sign-on, when this server sits behind its proxy.</p>')
            return (401 if route != "/" else 200), self.headers_for(html_t), self.page("Sign in", form).encode()
        set_cookie = self._cookie_header(sid, https, headers, ip) if s.pop("_new", False) else None
        extra_h = {"Set-Cookie": set_cookie} if set_cookie else None
        if method == "POST":
            f = self._form(body)
            if not hmac.compare_digest(f.get("csrf", ""), s["csrf"]):
                raise Refused(403, "This form is out of date (its check token doesn't match). Reload the page and try again.")
            st2, hd2, b2 = self._post(route, f, p, s, sid, headers, ip, https)
            if set_cookie and "Set-Cookie" not in hd2:
                hd2["Set-Cookie"] = set_cookie
            return st2, hd2, b2
        if route == "/":
            snap = self.snap()
            mine = [v for i, v in self.views.items() if snap.can(p, "view", v["object"])["allowed"]]
            items = "".join('<li><a href="/view/%s">%s</a></li>' % (esc(v["id"]), esc(v["title"])) for v in mine) or "<li>No views are shared with you yet.</li>"
            admin = '<p><a href="/approvals">Approvals</a> · <a href="/usage">Usage</a></p>' if snap.can(p, "set_rights", "rights")["allowed"] else ""
            return 200, self.headers_for(html_t, extra_h), self.page("Views", "<h1>Views you can open</h1><ul>%s</ul>%s" % (items, admin), p, s).encode()
        if route.startswith("/view/"):
            view = route[len("/view/"):]
            if view not in self.views:
                raise Refused(404, "No view called %s." % view)
            self.view_cells(p, view)   # refuses before the page is sent
            return 200, self.headers_for(html_t, extra_h), self.page(self.views[view]["title"], self._view_body(view, p, s), p, s).encode()
        if route.startswith("/api/view/"):
            view, _, ext = route[len("/api/view/"):].partition(".")
            if view not in self.views:
                raise Refused(404, "No view called %s." % view)
            cells = self.view_cells(p, view)
            if ext == "csv":
                if not self.can(p, "download_summary", view):
                    self.use(p, view, "refused")
                    raise Refused(403, "%s may not download summarised data from %s." % (p, self.views[view]["title"]))
                self.use(p, view, "download")
                buf = io.StringIO()
                w = csv.writer(buf, lineterminator="\n")
                w.writerow([self.views[view]["by"], "rows", "sum"])
                for g, c in cells["cells"].items():
                    w.writerow([_csv_cell(g), "" if c is None else c["rows"], "suppressed" if c is None else c["sum"]])
                hd = {"Content-Disposition": 'attachment; filename="%s.csv"' % view}
                if set_cookie:
                    hd["Set-Cookie"] = set_cookie
                return 200, self.headers_for("text/csv; charset=utf-8", hd), buf.getvalue().encode()
            self.use(p, view, "view")
            v = self.views[view]
            return 200, self.headers_for("application/json", extra_h), json.dumps({"title": v["title"], "by": v["by"], "measure": v["measure"], "mark": v["mark"],
                                                                           "cells": cells["cells"], "suppressed": cells["suppressed"], "min_cell": cells["min_cell"],
                                                                           "total": cells["total"], "receipt": cells.get("receipt"),
                                                                           "comments": self._comments(view)}).encode()
        if route == "/approvals":
            self._need_admin(p)
            props = self._proposed_grants()
            rows = "".join('<tr><td>%s</td><td>%s</td><td>%s</td><td><form method="post" action="/approve"><input type="hidden" name="csrf" value="%s">'
                           '<input type="hidden" name="entity" value="%s"><button>Approve</button></form></td></tr>' % (esc(e), esc(g.get("principal")), esc(g.get("by")), esc(s["csrf"]), esc(e))
                           for e, g in props.items()) or '<tr><td colspan="4">Nothing waiting.</td></tr>'
            return 200, self.headers_for(html_t, extra_h), self.page("Approvals", "<h1>Shares waiting for a second pair of eyes</h1><table><tr><th>Grant</th><th>For</th><th>Proposed by</th><th></th></tr>%s</table>" % rows, p, s).encode()
        if route == "/usage":
            self._need_admin(p)
            uses = {}
            for u in self.rows_of("use").values():
                key = (u.get("view"), u.get("event"))
                uses[key] = uses.get(key, 0) + 1
            rows = "".join("<tr><td>%s</td><td>%s</td><td>%d</td></tr>" % (esc(v), esc(e), n) for (v, e), n in sorted(uses.items()))
            return 200, self.headers_for(html_t, extra_h), self.page("Usage", "<h1>Usage</h1><p>Every use is a row through the gate.</p><table><tr><th>View</th><th>Event</th><th>Count</th></tr>%s</table>" % rows, p, s).encode()
        raise Refused(404, "Nothing at %s." % route)

    def _need_admin(self, p):
        if not self.snap().can(p, "set_rights", "rights")["allowed"]:
            raise Refused(403, "Only people who hold set_rights see this.")

    def _proposed_grants(self):
        out = {}
        for ent, attr, value, approval, source in self.conn.execute("SELECT entity, attr, value, approval, source FROM current WHERE entity LIKE 'grant:share-%'"):
            g = out.setdefault(ent, {"approved": True})
            g[attr.split(".", 1)[-1]] = value
            g["by"] = source
            g["approved"] = g["approved"] and approval == "approved"
        return {e: g for e, g in out.items() if not g["approved"]}

    def _comments(self, view):
        return [{"by": c.get("by"), "text": c.get("text")} for c in sorted(self.rows_of("comment").values(), key=lambda c: c["entity"]) if c.get("view") == view]

    def _view_body(self, view, p, s):
        v, csrf = self.views[view], esc(s["csrf"])
        hidden = '<input type="hidden" name="csrf" value="%s"><input type="hidden" name="view" value="%s">' % (csrf, esc(view))
        share = ('<form method="post" action="/share" class="row">%s<label>Share with (login) <input name="login" required></label><button>Share</button>'
                 '<span class="small">A share waits for approval by someone who holds set_rights.</span></form>' % hidden) if self.can(p, "share", view) else ""
        return ('<h1>%s</h1><div id="chart" data-view="%s" class="chart" aria-live="polite">Loading…</div>'
                '<p class="small" id="receipt"></p><p><a href="/api/view/%s.csv">Download summarised data (CSV)</a></p>'
                '<section><h2>Comments</h2><ul id="comments"></ul><form method="post" action="/comment" class="row">%s<label>Comment <input name="text" maxlength="2000" required></label><button>Post</button></form></section>'
                '<section><h2>Send it to me</h2><form method="post" action="/subscribe" class="row">%s<label>Email <input name="mail" type="email" required></label>'
                '<label>Every <select name="every"><option value="1440">day</option><option value="10080">week</option></select></label><button>Subscribe</button></form>'
                '<form method="post" action="/alert" class="row">%s<label>Alert when <input name="cell" value="*" title="A value of %s, or * for the total"></label>'
                '<select name="op"><option>above</option><option>below</option></select><input name="threshold" type="number" step="any" required aria-label="Threshold">'
                '<label>Email <input name="mail" type="email" required></label><button>Set alert</button></form></section>%s'
                '<script src="/static/viz.js"></script><script src="/static/view.js"></script>'
                % (esc(v["title"]), esc(view), esc(view), hidden, hidden, hidden, esc(v["by"]), share))

    def _post(self, route, f, p, s, sid, headers, ip, https):
        html_t = "text/html; charset=utf-8"
        back = lambda: (303, self.headers_for(html_t, {"Location": "/view/%s" % urllib.parse.quote(f.get("view", ""))}), b"")
        if route == "/signout":
            self.sessions.pop(sid, None)
            return 303, self.headers_for(html_t, {"Location": "/", "Set-Cookie": self._cookie_header("", https, headers, ip, clear=True)}), b""
        if route == "/approve":
            self._need_admin(p)
            ent = f.get("entity", "")
            if ent not in self._proposed_grants():
                raise Refused(404, "No share called %s is waiting." % ent)
            try:
                R.approve(self.conn, ent, p, "serve-approve:%s:%s" % (ent, secrets.token_hex(3)), self._at())
            except k.Refusal as e:
                raise Refused(403, "; ".join(map(str, e.args[0] if e.args and isinstance(e.args[0], list) else e.args)))
            return 303, self.headers_for(html_t, {"Location": "/approvals"}), b""
        view = f.get("view", "")
        if view not in self.views:
            raise Refused(404, "No view called %s." % view)
        if not self.can(p, "view", view):
            raise Refused(403, "%s may not view %s." % (p, self.views[view]["title"]))
        if route == "/comment":
            self._check_columns(p, view)
            text = (f.get("text") or "").strip()[:2000]
            if not text:
                raise Refused(400, "A comment needs some words.")
            self.write("comment", p, {"view": view, "by": p, "text": text})
            self.use(p, view, "comment")
            return back()
        if route == "/subscribe":
            self._check_columns(p, view)
            if not self.can(p, "download_summary", view):
                self.use(p, view, "refused")
                raise Refused(403, "%s may not subscribe to summarised data from %s." % (p, self.views[view]["title"]))
            mail = (f.get("mail") or "").strip()
            if not _valid_mail(mail):
                raise Refused(400, "A subscription needs one plain email address.")
            try:
                every = int(f.get("every") or 1440)
            except (TypeError, ValueError):
                raise Refused(400, "A subscription schedule needs a number of minutes.")
            if every < 60:
                raise Refused(400, "A subscription runs at most once an hour.")
            self.write("sub", p, {"view": view, "by": p, "mail": mail, "every": every})
            self.use(p, view, "subscribe")
            return back()
        if route == "/alert":
            self._check_columns(p, view)
            if not self.can(p, "download_summary", view):
                self.use(p, view, "refused")
                raise Refused(403, "%s may not set mail alerts on %s." % (p, self.views[view]["title"]))
            mail = (f.get("mail") or "").strip()
            if not _valid_mail(mail):
                raise Refused(400, "An alert needs one plain email address.")
            try:
                th = float(f.get("threshold"))
            except (TypeError, ValueError):
                raise Refused(400, "An alert needs a number to compare with.")
            if not math.isfinite(th):
                raise Refused(400, "An alert needs a finite number to compare with.")
            if f.get("op") not in ("above", "below"):
                raise Refused(400, "An alert is above or below.")
            self.write("alert", p, {"view": view, "by": p, "mail": mail, "cell": f.get("cell") or "*", "op": f["op"], "threshold": repr(th)})
            self.use(p, view, "alert")
            return back()
        if route == "/share":
            self._check_columns(p, view)
            if not self.can(p, "share", view):
                self.use(p, view, "refused")
                raise Refused(403, "%s may not share %s." % (p, self.views[view]["title"]))
            q = self.principal_for_login(f.get("login"))
            if not q:
                raise Refused(404, "No one has the login %s." % f.get("login"))
            ent = "grant:share-%s" % secrets.token_hex(5)
            R.propose(self.conn, "serve-%s" % ent.replace(":", "-"), [
                {"entity": ent, "attr": "rights.principal", "value": q}, {"entity": ent, "attr": "rights.object", "value": self.views[view]["object"]},
                {"entity": ent, "attr": "rights.capability", "value": "view"}, {"entity": ent, "attr": "rights.effect", "value": "allow"},
                {"entity": ent, "attr": "rights.why", "value": "Shared by %s from %s" % (p, self.views[view]["title"])}], self._at(), p)
            self.use(p, view, "share")
            return back()
        raise Refused(404, "Nothing at %s." % route)


# ----------------------------------------------------------------- the socket
def make_handler(server):
    class Handler(BaseHTTPRequestHandler):
        server_version = "DERPYBase"
        sys_version = ""

        def _go(self, method):
            raw_len = self.headers.get("Content-Length")
            try:
                cl = int(raw_len) if raw_len is not None and raw_len != "" else 0
            except ValueError:
                cl = -1
            if cl < 0:
                status, headers, out = 400, server.headers_for("text/plain; charset=utf-8"), b"Invalid Content-Length."
            else:
                n = min(cl, 64 * 1024)
                body = self.rfile.read(n) if n else b""
                status, headers, out = server.handle(method, self.path, self.headers, body, self.client_address[0])
            self.send_response(status)
            for a, b in headers.items():
                self.send_header(a, b)
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)

        def do_GET(self):
            self._go("GET")

        def do_POST(self):
            self._go("POST")

        def log_message(self, fmt, *args):
            sys.stderr.write("%s %s\n" % (self.address_string(), fmt % args))
    return Handler


def serve_forever(httpd, srv, stop=None):
    """One thread owns the store (SQLite connections stay in the thread that made them): it answers requests one at a
    time and runs the scheduler between them, at most every tick_seconds."""
    httpd.timeout, last = 1, None
    while not (stop and stop.is_set()):
        httpd.handle_request()
        t = srv.clock()
        if last is None or (t - last).total_seconds() >= int(srv.settings["tick_seconds"]):
            last = t
            srv.tick()


def load_credentials(path):
    return {r["login"].lower(): r for r in read_csv(path)} if os.path.exists(path) else {}


def save_credentials(path, creds):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["login", "salt", "hash", "n"])
        w.writeheader()
        for login, r in sorted(creds.items()):
            w.writerow({"login": login, "salt": r["salt"], "hash": r["hash"], "n": r["n"]})
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def demo_server(clock=now_utc, outbox=None):
    """The rights demo world with a random password per person, returned so the caller can print them once."""
    conn = R.demo()
    srv = Server(conn, credentials={}, clock=clock, outbox=outbox)
    n = int(srv.settings["scrypt_n"])
    snap = srv.snap()
    pw = {}
    for p in snap.principals(("user",)):
        login = (snap.ents.get(p) or {}).get("login")
        if login:
            pw[login] = secrets.token_urlsafe(12)
            srv.credentials[login.lower()] = hash_password(pw[login], n)
    return srv, pw


def main(argv):
    if argv[:1] == ["adduser"] and len(argv) == 2:
        import getpass
        path = os.path.join(os.getcwd(), "serve-secrets", "credentials.csv")
        st = {r["setting"]: r["value"] for r in read_csv(os.path.join(ROWS, "settings.csv"))}
        pw = getpass.getpass("Password for %s: " % argv[1])
        if len(pw) < int(st["min_password"]):
            print("Refused: at least %s characters." % st["min_password"])
            return 1
        creds = load_credentials(path)
        creds[argv[1].lower()] = hash_password(pw, int(st["scrypt_n"]))
        save_credentials(path, creds)
        print("Saved to %s" % path)
        return 0
    if argv[:1] == ["demo"]:
        port = int(argv[argv.index("--port") + 1]) if "--port" in argv else 8765
        srv, pw = demo_server()
        print("Demo passwords (invented people; printed once):")
        for login, p in sorted(pw.items()):
            print("  %-28s %s" % (login, p))
        httpd = HTTPServer(("127.0.0.1", port), make_handler(srv))
        print("Serving on http://127.0.0.1:%d (local only)" % port)
        serve_forever(httpd, srv)
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
