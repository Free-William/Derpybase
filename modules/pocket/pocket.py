#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""pocket: your phone talks to your PC's Derpy through a postbox that can't read the mail.

  pocket.py relay [--port 8790] [--dir DIR] [--host 127.0.0.1]
        run the reference postbox (stdlib + SQLite). It stores sealed envelopes for a day and nothing else.
  pocket.py pair --relay URL --app URL [--name NAME] [--state DIR] [--yes]
        pair a phone: writes a page with a QR code, waits for the phone, shows a code, asks you to say yes.
  pocket.py run --relay URL [--state DIR] [--home URL --token TOKEN] [--once]
        the PC's bridge: checks the postbox (outbound only), opens envelopes from paired phones, does what
        rows/verbs.csv allows for the verb's tier, and seals the answer back.
  pocket.py devices [--state DIR]          paired phones, last seen, locked or not
  pocket.py revoke DEVICE [--state DIR]    forget a phone for good (pair again to come back)
  pocket.py vectors                        print the seal test vectors (the phone's tests check the same ones)

Nothing here opens a port to the internet. The PC only ever makes outbound requests to the postbox, and the
postbox only ever sees random mailbox names and padded, sealed envelopes. Every verb, tier and limit is a row.
"""
import argparse
import base64
import csv
import hashlib
import hmac
import json
import math
import os
import re
import secrets
import sqlite3
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROWS = HERE / "rows"
REPO = HERE.parent.parent
SEAL = b"pocket-seal-1"


def rows(name):
    with open(ROWS / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def limits():
    return {r["limit"]: int(r["value"]) for r in rows("limits.csv")}


L = limits()


_B64U_RE = re.compile(r"^[A-Za-z0-9_-]*$")
_TO_RE = re.compile(r"^[A-Za-z0-9:_.-]{1,64}$")


def _no_nonstandard_json(token):
    raise ValueError("non-standard JSON number: %s" % token)


def _json_loads(raw):
    return json.loads(raw, parse_constant=_no_nonstandard_json)


def b64u(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def unb64u(s):
    if not isinstance(s, str) or len(s) % 4 == 1 or not _B64U_RE.match(s):
        raise ValueError("bad base64url")
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


# ------------------------------------------------------------------------------------------------ the seal
# pocket-seal-1: HMAC-SHA256 as a PRF in counter mode for the keystream, then encrypt-then-MAC with a separate
# HMAC-SHA256 key over the direction, nonce and ciphertext. Standard library only on the PC, WebCrypto (HMAC
# only) on the phone, and the same test vectors on both sides (vectors()). Each phone has its own secret.

def kdf(secret, label):
    return hmac.new(secret, b"pocket1:" + label.encode(), hashlib.sha256).digest()


class Keys:
    def __init__(self, secret):
        self.secret = secret
        self.enc = {"p2b": kdf(secret, "enc:p2b"), "b2p": kdf(secret, "enc:b2p")}
        self.mac = {"p2b": kdf(secret, "mac:p2b"), "b2p": kdf(secret, "mac:b2p")}
        self.to_box = kdf(secret, "mbox:to-box")[:16].hex()
        self.to_phone = kdf(secret, "mbox:to-phone")[:16].hex()
        self.pin_salt = kdf(secret, "pin-salt")[:16]


def _stream(key, nonce, n):
    out = bytearray()
    i = 0
    while len(out) < n:
        out += hmac.new(key, nonce + i.to_bytes(4, "big"), hashlib.sha256).digest()
        i += 1
    return bytes(out[:n])


def pad(b, block=None):
    block = block or L["pad_bytes"]
    b = b + b"\x80"
    return b + b"\x00" * (-len(b) % block)


def unpad(b):
    i = b.rstrip(b"\x00")
    if not i.endswith(b"\x80"):
        raise ValueError("bad padding")
    return i[:-1]


def seal(keys, direction, obj, nonce=None):
    p = pad(json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
    n = nonce or secrets.token_bytes(16)
    c = bytes(a ^ b for a, b in zip(p, _stream(keys.enc[direction], n, len(p))))
    t = hmac.new(keys.mac[direction], SEAL + b"|" + direction.encode() + b"|" + n + c, hashlib.sha256).digest()
    return {"v": 1, "n": b64u(n), "c": b64u(c), "t": b64u(t)}


def open_seal(keys, direction, env):
    if not isinstance(env, dict) or env.get("v") != 1 or isinstance(env.get("v"), bool):
        raise ValueError("not a pocket envelope")
    n, c, t = unb64u(env["n"]), unb64u(env["c"]), unb64u(env["t"])
    want = hmac.new(keys.mac[direction], SEAL + b"|" + direction.encode() + b"|" + n + c, hashlib.sha256).digest()
    if len(n) != 16 or not hmac.compare_digest(want, t):
        raise ValueError("seal broken")
    obj = _json_loads(unpad(bytes(a ^ b for a, b in zip(c, _stream(keys.enc[direction], n, len(c))))).decode("utf-8"))
    if not isinstance(obj, dict):
        raise ValueError("not a pocket object")
    return obj


def pin_key(keys, pin):
    return hashlib.pbkdf2_hmac("sha256", str(pin).encode(), keys.pin_salt, L["pin_rounds"])


def pin_proof(pkey, seq, verb):
    return hmac.new(pkey, ("pin|%d|%s" % (seq, verb)).encode(), hashlib.sha256).hexdigest()


def confirm_code(keys, hello_env):
    """Six digits both screens show before you say yes: bound to this pairing's secret and this phone's hello."""
    d = hmac.new(keys.mac["p2b"], b"confirm|" + hello_env["t"].encode(), hashlib.sha256).digest()
    return "%06d" % (int.from_bytes(d[:4], "big") % 1000000)


def vectors():
    secret = bytes(range(32))
    k = Keys(secret)
    env = seal(k, "p2b", {"seq": 1, "verb": "glance"}, nonce=bytes(range(16)))
    return {"secret": b64u(secret), "to_box": k.to_box, "to_phone": k.to_phone, "pin_salt": b64u(k.pin_salt),
            "envelope": env, "plain": {"seq": 1, "verb": "glance"},
            "pin": "2468", "pin_key": b64u(pin_key(k, "2468")), "pin_proof_7_approve": pin_proof(pin_key(k, "2468"), 7, "approve"),
            "confirm": confirm_code(k, env)}


# ---------------------------------------------------------------------------------------------- the postbox
# Dumb on purpose: it stores sealed envelopes under random mailbox names for a day, hands them out, forgets them
# when acked, and remembers when each mailbox was last checked (so a phone can say "your PC checked in 4s ago").

class Postbox:
    def __init__(self, path):
        self.db = sqlite3.connect(str(path), check_same_thread=False, isolation_level=None)
        self.db.execute("pragma journal_mode=wal")
        self.db.execute("create table if not exists env(id integer primary key autoincrement, mb text, at real, e text)")
        self.db.execute("create table if not exists seen(mb text primary key, at real)")
        self.lock = threading.Lock()
        self.cv = threading.Condition(self.lock)

    def close(self):
        with self.cv:
            self.db.close()

    @staticmethod
    def ok_mb(mb):
        return isinstance(mb, str) and len(mb) == 32 and all(ch in "0123456789abcdef" for ch in mb)

    def _check_mbs(self, mbs):
        if not mbs or len(mbs) > L["max_mailboxes"] or not all(self.ok_mb(m) for m in mbs):
            raise ValueError("bad mailbox")

    def put(self, mb, body):
        if not self.ok_mb(mb):
            raise ValueError("bad mailbox")
        if len(body) > L["envelope_bytes"]:
            raise OverflowError("envelope too big")
        env = _json_loads(body)
        if not isinstance(env, dict):
            raise ValueError("not an envelope")
        if set(env) != {"v", "n", "c", "t"}:
            raise ValueError("not an envelope")
        if env["v"] != 1 or isinstance(env["v"], bool) or not all(
                isinstance(env[k], str) and _B64U_RE.match(env[k]) for k in ("n", "c", "t")):
            raise ValueError("not an envelope")
        with self.cv:
            now = time.time()
            self.db.execute("delete from env where at < ?", (now - L["ttl_seconds"],))
            self.db.execute("delete from seen where at < ?", (now - L["ttl_seconds"],))
            cur = self.db.execute("insert into env(mb, at, e) values(?,?,?)", (mb, now, json.dumps(env)))
            self.db.execute("delete from env where mb=? and id not in (select id from env where mb=? order by id desc limit ?)",
                            (mb, mb, L["mailbox_items"]))
            self.cv.notify_all()
            return cur.lastrowid

    def get(self, mbs, after=0, wait=0):
        self._check_mbs(mbs)
        if not isinstance(wait, (int, float)) or isinstance(wait, bool) or not math.isfinite(wait):
            raise ValueError("bad wait")
        after = int(after)
        end = time.time() + min(max(float(wait), 0.0), float(L["max_wait_seconds"]))
        with self.cv:
            while True:
                now = time.time()
                for m in mbs:
                    self.db.execute("insert into seen(mb, at) values(?,?) on conflict(mb) do update set at=excluded.at", (m, now))
                q = "select id, mb, e from env where id > ? and at >= ? and mb in (%s) order by id" % ",".join("?" * len(mbs))
                got = self.db.execute(q, [after, now - L["ttl_seconds"]] + list(mbs)).fetchall()
                if got or now >= end:
                    return [{"id": i, "mb": m, "e": json.loads(e)} for i, m, e in got]
                self.cv.wait(end - now)

    def ack(self, mb, upto):
        if not self.ok_mb(mb):
            raise ValueError("bad mailbox")
        with self.cv:
            self.db.execute("delete from env where mb=? and id<=?", (mb, int(upto)))

    def seen(self, mbs):
        self._check_mbs(mbs)
        q = "select mb, at from seen where mb in (%s)" % ",".join("?" * len(mbs))
        now = time.time()
        with self.cv:
            return {m: round(now - at, 1) for m, at in self.db.execute(q, list(mbs)).fetchall()}


def relay_server(box, host="127.0.0.1", port=8790, per_minute=None):
    import http.server
    import socketserver

    rate_limit = L["relay_per_minute"] if per_minute is None else per_minute
    rate_lock = threading.Lock()
    rate_counts = {}

    def _rate_ok(addr):
        if not rate_limit or rate_limit <= 0:
            return True
        bucket = int(time.time() // 60)
        key = hashlib.sha256(("%s|%d" % (addr, bucket)).encode()).hexdigest()
        with rate_lock:
            if len(rate_counts) > 5000:
                rate_counts.clear()
            n = rate_counts.get(key, 0) + 1
            rate_counts[key] = n
            return n <= rate_limit

    class H(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):
            pass

        def _send(self, code, obj):
            b = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(b)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(b)

        def do_OPTIONS(self):
            self._send(204, {})

        def _parts(self):
            u = urllib.parse.urlsplit(self.path)
            return [p for p in u.path.split("/") if p], urllib.parse.parse_qs(u.query)

        def do_GET(self):
            if not _rate_ok(self.client_address[0]):
                return self._send(429, {"error": "slow down"})
            parts, q = self._parts()
            try:
                if len(parts) == 2 and parts[0] == "m":
                    items = box.get(parts[1].split(","), int(q.get("after", ["0"])[0]), float(q.get("wait", ["0"])[0]))
                    return self._send(200, {"items": items})
                if len(parts) == 2 and parts[0] == "seen":
                    return self._send(200, {"seen": box.seen(parts[1].split(","))})
                if parts == []:
                    return self._send(200, {"postbox": "pocket-seal-1", "reads": "nothing", "keeps_seconds": L["ttl_seconds"]})
            except (ValueError, OverflowError) as e:
                return self._send(400, {"error": str(e)})
            self._send(404, {"error": "not found"})

        def do_POST(self):
            if not _rate_ok(self.client_address[0]):
                return self._send(429, {"error": "slow down"})
            parts, _ = self._parts()
            raw_len = self.headers.get("Content-Length")
            try:
                n = int(raw_len) if raw_len is not None else 0
            except ValueError:
                self.close_connection = True
                return self._send(400, {"error": "bad content-length"})
            if n < 0:
                self.close_connection = True
                return self._send(400, {"error": "bad content-length"})
            if n > L["envelope_bytes"]:
                self.close_connection = True
                return self._send(413, {"error": "envelope too big"})
            body = self.rfile.read(n)
            try:
                if len(parts) == 2 and parts[0] == "m":
                    return self._send(200, {"id": box.put(parts[1], body)})
                if len(parts) == 2 and parts[0] == "ack":
                    j = _json_loads(body or b"{}")
                    if not isinstance(j, dict):
                        raise ValueError("bad ack")
                    box.ack(parts[1], j.get("upto", 0))
                    return self._send(200, {"ok": True})
            except OverflowError as e:
                return self._send(413, {"error": str(e)})
            except (ValueError, KeyError, TypeError) as e:
                return self._send(400, {"error": str(e)})
            self._send(404, {"error": "not found"})

    class S(socketserver.ThreadingMixIn, http.server.HTTPServer):
        daemon_threads = True
        allow_reuse_address = True

    return S((host, port), H)


# ------------------------------------------------------------------------------------- talking to a postbox

class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, "postbox redirects are refused", headers, fp)


class Courier:
    def __init__(self, base):
        u = urllib.parse.urlsplit(str(base or ""))
        if u.scheme not in ("http", "https") or not u.netloc:
            raise ValueError("relay URL must be http:// or https://")
        self.base = str(base).rstrip("/")
        self.opener = urllib.request.build_opener(_NoRedirect())

    def _req(self, method, path, body=None, timeout=40):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.base + path, data=data, method=method,
                                     headers={"Content-Type": "application/json"})
        with self.opener.open(req, timeout=timeout) as r:
            raw = r.read(L["relay_response_bytes"] + 1)
            if len(raw) > L["relay_response_bytes"]:
                raise ValueError("postbox reply too big")
            return _json_loads(raw)

    def put(self, mb, env):
        return self._req("POST", "/m/" + mb, env)["id"]

    def get(self, mbs, after=0, wait=0):
        return self._req("GET", "/m/%s?after=%d&wait=%d" % (",".join(mbs), after, wait))["items"]

    def ack(self, mb, upto):
        return self._req("POST", "/ack/" + mb, {"upto": upto})


# ------------------------------------------------------------------------------------- the PC's private side

def default_state():
    if os.environ.get("DERPY_POCKET"):
        return Path(os.environ["DERPY_POCKET"])
    sys.path.insert(0, str(REPO / "installer"))
    try:
        import derpy
        return derpy.HOME / "pocket"
    except Exception:
        return Path.home() / ".derpybase" / "pocket"


class State:
    """devices.json holds each phone's secret and PIN key: private to the PC, never in rows or the repo.
    events.csv is the public-safe log: when, which phone (its name), verb, tier, outcome. No arguments, no data."""

    def __init__(self, d):
        self.d = Path(d)
        self.d.mkdir(parents=True, exist_ok=True)
        try:
            os.chmod(self.d, 0o700)
        except OSError:
            pass
        self.f = self.d / "devices.json"
        self.lock = threading.Lock()

    def load(self):
        try:
            return json.loads(self.f.read_text("utf-8"))
        except (OSError, ValueError):
            return {"devices": {}, "after": 0}

    def save(self, data):
        tmp = self.f.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=1), "utf-8")
        try:
            os.chmod(tmp, 0o600)
        except OSError:
            pass
        os.replace(tmp, self.f)

    def event(self, device, verb, tier, outcome, detail=""):
        f = self.d / "events.csv"
        new = not f.exists()
        clean = lambda s: str(s or "").replace("\r", " ").replace("\n", " ")
        with open(f, "a", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            if new:
                w.writerow(["at", "device", "verb", "tier", "outcome", "detail"])
            w.writerow([time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), clean(device)[:64], clean(verb)[:64], clean(tier)[:32], clean(outcome)[:32], clean(detail)[:200]])


def events(state):
    f = Path(state.d) / "events.csv"
    if not f.exists():
        return []
    with open(f, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


# ------------------------------------------------------------------------------------------------ the bridge

VERBS = {r["verb"]: r for r in rows("verbs.csv")}
TIERS = {r["tier"]: r for r in rows("tiers.csv")}


class Refused(Exception):
    pass


class Home:
    """Derpy Home on 127.0.0.1, with its own per-run token. The bridge is just another local client."""

    def __init__(self, url=None, token=None):
        if not url:
            sys.path.insert(0, str(REPO / "installer"))
            import derpy
            cfg = derpy.load_config()
            url, token = "http://127.0.0.1:%d" % int(cfg.get("home_live_port") or cfg.get("home_port") or 8765), cfg.get("home_token")
        self.url, self.token = url.rstrip("/"), token
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # never through a proxy

    def call(self, method, path, body=None, headers=None, raw=None):
        h = {"X-Derpy-Token": self.token or "", "Host": urllib.parse.urlsplit(self.url).netloc}
        data = None
        if raw is not None:
            data = raw
            h.update(headers or {})
        elif method == "POST":
            data = json.dumps(body or {}).encode()
            h["Content-Type"] = "application/json"
        req = urllib.request.Request(self.url + path + ("" if "?" in path or method == "POST" else "?t=" + (self.token or "")),
                                     data=data, method=method, headers=h)
        try:
            with self.opener.open(req, timeout=60) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            try:
                msg = json.loads(e.read()).get("error")
            except Exception:
                msg = None
            raise Refused(msg or "Derpy Home said %d" % e.code)
        except OSError:
            raise Refused("Derpy Home isn't running on this PC: start it with `derpy start`")


def trim(obj, budget):
    """Fit a reply in one envelope: cut long lists and clip long text until it does."""
    def size(o):
        return len(json.dumps(o, ensure_ascii=False).encode())
    cap = 40
    while size(obj) > budget and cap >= 1:
        def cut(o):
            if isinstance(o, list):
                return [cut(x) for x in o[:cap]] + ([{"more": len(o) - cap}] if len(o) > cap else [])
            if isinstance(o, dict):
                return {k: cut(v) for k, v in o.items()}
            if isinstance(o, str) and len(o) > cap * 40:
                return o[:cap * 40] + "…"
            return o
        obj = cut(obj)
        cap //= 2
    if size(obj) > budget and isinstance(obj, dict):
        keep_top = {"re", "verb", "ok", "error", "locked", "pin_tries_left"}
        max_keys = 64
        while size(obj) > budget and max_keys >= 1:
            def shrink_dict(o, top=False):
                if isinstance(o, dict):
                    items = list(o.items())
                    if not top and len(items) > max_keys:
                        out = {k: shrink_dict(v) for k, v in items[:max_keys]}
                        out["_more_keys"] = len(items) - max_keys
                        return out
                    if top and len(items) > max_keys:
                        head = [(k, v) for k, v in items if k in keep_top]
                        rest = [(k, v) for k, v in items if k not in keep_top][:max(0, max_keys - len(head))]
                        return {k: shrink_dict(v) for k, v in head + rest}
                    return {k: shrink_dict(v) for k, v in items}
                if isinstance(o, list):
                    return [shrink_dict(x) for x in o[:max(1, max_keys)]]
                return o
            obj = shrink_dict(obj, top=True)
            max_keys //= 2
        if size(obj) > budget:
            obj = {k: obj[k] for k in keep_top if k in obj}
            obj["data"] = {"truncated": True}
    return obj


def pick(obj, spec):
    """Keep only the fields a verb's row names: "a,b[x|y]" keeps a, and x and y of each item (or of the dict) b."""
    if not spec or not isinstance(obj, dict):
        return obj
    out = {}
    for item in spec.split(","):
        key, _, sub = item.partition("[")
        if key not in obj:
            continue
        v = obj[key]
        if sub:
            keep = sub.rstrip("]").split("|")
            if isinstance(v, list):
                v = [{k: x[k] for k in keep if k in x} if isinstance(x, dict) else x for x in v]
            elif isinstance(v, dict):
                v = {k: v[k] for k in keep if k in v}
        out[key] = v
    return out


class Bridge:
    def __init__(self, state, courier, home=None, derpy_argv=None, work=None):
        self.state, self.courier, self.home = state, courier, home
        self.derpy_argv = derpy_argv or [sys.executable, str(REPO / "installer" / "derpy.py")]
        self.work = Path(work) if work else None

    # -- one envelope in, one envelope out
    def handle(self, data, dev_id, env):
        dev = data["devices"][dev_id]
        keys = Keys(unb64u(dev["secret"]))
        try:
            req = open_seal(keys, "p2b", env)
        except (ValueError, KeyError, TypeError):
            self.state.event(dev.get("name", dev_id), "?", "?", "refused", "seal broken")
            return None                                   # not from this phone: no answer at all
        raw_seq = req.get("seq")
        raw_verb = req.get("verb", "")
        verb = raw_verb if isinstance(raw_verb, str) and len(raw_verb) <= 64 else ""
        row = VERBS.get(verb)
        tier = row["tier"] if row else "?"
        seq = raw_seq if isinstance(raw_seq, int) and not isinstance(raw_seq, bool) else None
        reply = {"re": seq if seq is not None else 0, "verb": verb}
        try:
            if seq is None:
                raise Refused("bad sequence number")
            if seq <= dev.get("seq", 0):
                raise Refused("that envelope was already opened (replay refused)")
            raw_at = req.get("at")
            if not isinstance(raw_at, (int, float)) or isinstance(raw_at, bool) or not math.isfinite(raw_at):
                raise Refused("bad timestamp")
            if abs(time.time() * 1000 - float(req.get("at", 0))) > L["clock_skew_seconds"] * 1000:
                raise Refused("that envelope is too old or from the future; check the phone's clock")
            raw_args = req.get("args")
            if raw_args is not None and not isinstance(raw_args, dict):
                raise Refused("bad arguments")
            dev["seq"] = seq                              # spent even if the verb is refused below
            dev["last_seen"] = time.time()
            if verb == "hello":
                reply["ok"], reply["data"] = True, {"box": data.get("box_name", ""), "tiers": list(TIERS)}
            elif not row:
                raise Refused("this PC doesn't know the verb %r" % verb)
            elif tier == "never":
                raise Refused(row["meaning"])
            else:
                if dev.get("locked") and TIERS[tier]["when_locked"] != "allowed":
                    raise Refused("this phone is locked to look-only; pair it again at the PC to unlock")
                if tier == "sure":
                    self.check_pin(dev, req, seq, verb)
                reply["data"] = self.do(row, raw_args or {}, dev, data)
                reply["ok"] = True
            self.state.event(dev.get("name", dev_id), verb, tier, "done")
        except Refused as e:
            reply["ok"], reply["error"] = False, str(e)
            self.state.event(dev.get("name", dev_id), verb, tier, "refused", str(e))
        reply["pin_tries_left"] = max(0, L["pin_tries"] - dev.get("pin_misses", 0))
        reply["locked"] = bool(dev.get("locked"))
        reply = trim(reply, L["reply_bytes"])
        return seal(keys, "b2p", reply)

    def check_pin(self, dev, req, seq, verb):
        if not dev.get("pin_key"):
            raise Refused("this phone has no PIN set; pair it again at the PC")
        want = pin_proof(unb64u(dev["pin_key"]), seq, verb)
        if not hmac.compare_digest(want, str(req.get("pin") or "")):
            dev["pin_misses"] = dev.get("pin_misses", 0) + 1
            if dev["pin_misses"] >= L["pin_tries"]:
                dev["locked"] = True
                raise Refused("wrong PIN: this phone is now locked to look-only. Pair it again at the PC to unlock.")
            raise Refused("wrong PIN (%d tries left)" % (L["pin_tries"] - dev["pin_misses"]))
        dev["pin_misses"] = 0

    def do(self, row, args, dev, data):
        want = [a for a in row["args"].split(",") if a]
        args = {k: args[k] for k in want if k in args}
        kind, target = row["kind"], row["target"]
        if kind == "home":
            if not self.home:
                raise Refused("Derpy Home isn't connected to the bridge")
            method, path = target.split(" ", 1)
            if row["verb"] == "plan":
                nm = str(args.get("name", ""))
                if not nm or nm in (".", "..") or any(ch in nm for ch in ("/", "\\", "\x00")) or any(ord(ch) < 32 or ord(ch) == 127 for ch in nm):
                    raise Refused("bad plan name")
            elif row["verb"] == "job":
                jid = str(args.get("id", ""))
                if not jid or jid in (".", "..") or any(ch in jid for ch in ("/", "\\", "\x00")) or any(ord(ch) < 32 or ord(ch) == 127 for ch in jid):
                    raise Refused("bad job id")
                since = args.get("since", 0)
                if isinstance(since, bool) or not str(since).isdigit():
                    raise Refused("bad job offset")
                args["since"] = int(since)
            for k in want:
                if "{%s}" % k in path:
                    path = path.replace("{%s}" % k, urllib.parse.quote(str(args.pop(k, "0")), safe=""))
            if row["verb"] == "send-file":
                try:
                    raw = unb64u(str(args.get("data", "")))
                except (ValueError, TypeError):
                    raise Refused("that file arrived corrupted")
                if not raw:
                    raise Refused("that file arrived empty")
                if len(raw) > L["file_bytes"]:
                    raise Refused("files through the postbox stop at %d KB" % (L["file_bytes"] // 1024))
                fname = str(args.get("name", "from-phone.csv")).replace("\\", "/").rsplit("/", 1)[-1]
                fname = "".join(ch for ch in fname if 32 <= ord(ch) < 127).strip()
                if not fname or fname in (".", ".."):
                    fname = "from-phone.csv"
                out = self.home.call("POST", path, raw=raw, headers={"X-Filename": urllib.parse.quote(fname, safe=""),
                                                                     "Content-Type": "application/octet-stream"})
            elif row["verb"] in ("stop", "door-resume"):
                out = self.home.call("POST", path, {"on": row["verb"] == "stop"})
            else:
                out = self.home.call(method, path, args if method == "POST" else None)
            return pick(out, row["pick"])
        if kind == "derpy":
            return self.run_derpy(row, args)
        if kind == "pocket":
            if row["verb"] == "devices":
                return [{"name": d.get("name"), "paired": d.get("paired"), "last_seen": d.get("last_seen"),
                         "locked": bool(d.get("locked")), "you": d is dev} for d in data["devices"].values()]
            if row["verb"] == "lock-me":
                dev["locked"] = True
                return {"locked": True}
            if row["verb"] == "note":
                text = str(args.get("text", ""))[:4000]
                if not text.strip():
                    raise Refused("an empty note")
                box = (self.work or Path(".")) / "pocket-inbox"
                box.mkdir(parents=True, exist_ok=True)
                name = time.strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(2) + ".md"
                who = "".join(ch if 32 <= ord(ch) < 127 else " " for ch in str(dev.get("name", "a phone")))[:40]
                (box / name).write_text("From %s, by phone:\n\n%s\n" % (who, text), "utf-8")
                return {"saved": "pocket-inbox/" + name}
        raise Refused("no way to do %r on this PC" % row["verb"])

    def run_derpy(self, row, args):
        import subprocess
        # argv from the row's template: each {arg} fills exactly one argv slot, never a shell.
        argv = []
        for part in row["target"].split(" "):
            if part.startswith("{") and part.endswith("}"):
                v = str(args.get(part[1:-1], ""))
                if part == "{on}":
                    v = "on" if v in ("on", "true", "True", "1") else "off"
                if part == "{app}" and not v.replace("-", "").isalnum():
                    raise Refused("that isn't an agent app name")
                argv.append(v)
            else:
                argv.append(part)
        if row["verb"] == "say":
            if not str(args.get("text", "")).strip():
                raise Refused("nothing to say")
            if args.get("to"):
                to = str(args["to"])
                if not _TO_RE.match(to):
                    raise Refused("that isn't a valid recipient name")
                at = argv.index("--") if "--" in argv else len(argv)
                argv[at:at] = ["--to", to]
        try:
            p = subprocess.run(self.derpy_argv + argv, capture_output=True, text=True, timeout=60,
                               encoding="utf-8", errors="replace")
        except subprocess.TimeoutExpired:
            raise Refused("derpy %s timed out" % argv[0])
        lines = [ln for ln in (p.stdout + p.stderr).splitlines() if ln.strip()]
        if p.returncode != 0:
            raise Refused((lines[-1] if lines else "derpy %s failed" % argv[0])[:300])
        return {"lines": lines[-60:]}

    # -- the loop
    def tick(self, wait=0):
        """One outbound check. Returns how many envelopes were handled."""
        with self.state.lock:
            data = self.state.load()
        live = {Keys(unb64u(d["secret"])).to_box: i for i, d in data["devices"].items() if not d.get("revoked")}
        if not live:
            return 0
        items = self.courier.get(sorted(live), data.get("after", 0), wait)
        if not items:
            return 0
        with self.state.lock:
            data = self.state.load()
            for it in items:
                dev_id = live.get(it["mb"])
                if dev_id is None or dev_id not in data["devices"]:
                    continue
                out = self.handle(data, dev_id, it["e"])
                data["after"] = max(data.get("after", 0), it["id"])
                self.state.save(data)                     # seq is spent before the answer leaves
                if out:
                    self.courier.put(Keys(unb64u(data["devices"][dev_id]["secret"])).to_phone, out)
            for mb in {it["mb"] for it in items}:
                self.courier.ack(mb, data["after"])
        return len(items)


def baked():
    return {"tiers": rows("tiers.csv"), "verbs": rows("verbs.csv"), "screens": rows("screens.csv"),
            "looks": rows("looks.csv"), "limits": limits()}


def bake():
    f = HERE / "app" / "rows.js"
    with open(f, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("// Generated from modules/pocket/rows/*.csv by `pocket.py bake`. Change the rows, not this file.\n"
                 "window.POCKET_ROWS = %s;\n" % json.dumps(baked(), indent=1, ensure_ascii=False))
    return f


# ------------------------------------------------------------------------------------------------ pairing

def pair_payload(keys, relay, box_name, app):
    p = {"v": 1, "relay": relay, "s": b64u(keys.secret), "box": box_name, "exp": int(time.time() + L["pair_minutes"] * 60)}
    return app.rstrip("/") + "/#pair=" + b64u(json.dumps(p, separators=(",", ":")).encode())


def say(*a):
    print(*a, flush=True)          # the pair link must reach a pipe at once (a parent may be waiting for it)


def pair(state, courier, relay, app, box_name, confirm=input, wait_s=None, out=say, page=True, open_page=False):
    secret = secrets.token_bytes(32)
    keys = Keys(secret)
    link = pair_payload(keys, relay, box_name, app)
    page_file = state.d / "pair.html"
    try:
        if page:
            page_file.write_text(PAIR_PAGE.replace("__LINK__", json.dumps(link)).replace("__QR__", (HERE / "app" / "vendor" / "qrcode.js").read_text("utf-8") + (HERE / "app" / "qr.js").read_text("utf-8")), "utf-8")
            try:
                os.chmod(page_file, 0o600)
            except OSError:
                pass
            if open_page:
                try:
                    import webbrowser
                    webbrowser.open(page_file.as_uri())
                except Exception:
                    pass
            out("Scan the QR code on %s with your phone's camera (it works for %d minutes)." % (page_file, L["pair_minutes"]))
        out("PAIR-LINK %s" % link)
        end = time.time() + (wait_s or L["pair_minutes"] * 60)
        after = 0
        while time.time() < end:
            for it in courier.get([keys.to_box], after, 20):
                after = max(after, it["id"])
                try:
                    hello = open_seal(keys, "p2b", it["e"])
                except (ValueError, KeyError, TypeError):
                    continue
                if hello.get("verb") != "hello":
                    continue
                raw_at = hello.get("at")
                if not isinstance(raw_at, (int, float)) or isinstance(raw_at, bool) or not math.isfinite(raw_at) or abs(time.time() * 1000 - float(raw_at)) > L["clock_skew_seconds"] * 1000:
                    continue
                raw_seq = hello.get("seq", 1)
                if not isinstance(raw_seq, int) or isinstance(raw_seq, bool) or raw_seq < 1:
                    continue
                hargs = hello.get("args") if isinstance(hello.get("args"), dict) else {}
                code = confirm_code(keys, it["e"])
                name = "".join(ch if 32 <= ord(ch) < 127 else " " for ch in str(hargs.get("name") or "a phone"))[:40]
                ans = confirm("'%s' wants to pair. Your phone shows %s %s. Same code? Pair it? [y/N] " % (name, code[:3], code[3:]))
                courier.ack(keys.to_box, after)
                if str(ans).strip().lower() not in ("y", "yes"):
                    courier.put(keys.to_phone, seal(keys, "b2p", {"re": raw_seq, "verb": "hello", "ok": False, "error": "not paired: the PC said no"}))
                    return None
                pk = str(hargs.get("pin_key") or "")
                try:
                    pk_ok = pk if len(unb64u(pk)) == 32 else ""
                except (ValueError, TypeError):
                    pk_ok = ""
                with state.lock:
                    data = state.load()
                    data["box_name"] = box_name
                    data["relay"] = relay
                    data["app"] = app
                    dev_id = "ph-" + secrets.token_hex(4)
                    data["devices"][dev_id] = {"name": name, "secret": b64u(secret), "pin_key": pk_ok,
                                               "paired": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "seq": raw_seq}
                    state.save(data)
                state.event(name, "pair", "settings", "done")
                courier.put(keys.to_phone, seal(keys, "b2p", {"re": raw_seq, "verb": "hello", "ok": True,
                                                              "data": {"box": box_name, "device": dev_id}}))
                out("Paired '%s' as %s." % (name, dev_id))
                return dev_id
        out("No phone answered in time; run pair again.")
        return None
    finally:
        page_file.unlink(missing_ok=True)


PAIR_PAGE = """<!doctype html><meta charset="utf-8"><title>Pair a phone with Derpy</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>body{font:16px system-ui;background:#0f1220;color:#e6e9ff;display:grid;place-items:center;min-height:100vh;margin:0}
main{text-align:center;max-width:28rem;padding:1rem}canvas{background:#fff;padding:14px;border-radius:14px;image-rendering:pixelated}
p{color:#aab}.actions{display:flex;gap:.5rem;justify-content:center;flex-wrap:wrap;margin-top:.75rem}
button{padding:.6rem 1.1rem;border-radius:10px;border:1px solid #39446e;background:#1a1f35;color:#e6e9ff;font:inherit;cursor:pointer}
#cpmsg{min-height:1.25em;color:#d6dcff;margin:.6rem 0 0}#cpmsg.err{color:#ffb4a2}
#linkwrap{margin-top:.6rem}#linkbox{width:100%;box-sizing:border-box;padding:.55rem .7rem;border-radius:8px;border:1px solid #39446e;background:#14182b;color:#e6e9ff;font:13px ui-monospace,monospace}</style><main><h1>Pair a phone</h1><canvas id=q width=300 height=300></canvas>
<div class=actions><button id=cp type=button>Copy pairing link</button><button id=show type=button aria-expanded=false aria-controls=linkwrap>Show link to select</button></div>
<p id=cpmsg role=status aria-live=polite></p>
<div id=linkwrap hidden><input id=linkbox type=text readonly aria-label="Pairing link"></div>
<p>Point your phone's camera at the code. If your phone already has Derpy Pocket on its Home Screen, copy the link
and paste it inside the app's <b>Pair a PC</b> box so it pairs directly into the installed app. Copying on this PC
only helps if your phone shares this clipboard (or you open Derpy Pocket on this same device); otherwise scan the QR code.</p>
<p>Check the six digits on the phone match the ones in the window where you ran <code>pair</code>, then say yes there.
This page is private to this PC and disappears once paired. Don't photograph or share it.</p></main><script>__QR__
var L=__LINK__;drawQR(document.getElementById('q'), L);
(function(){
var cp=document.getElementById('cp'),sh=document.getElementById('show'),msg=document.getElementById('cpmsg'),wrap=document.getElementById('linkwrap'),box=document.getElementById('linkbox');
function setMsg(text,bad){msg.textContent=text;msg.className=bad?'err':'';}
function reveal(selectNow){wrap.hidden=false;box.value=L;sh.textContent='Hide link';sh.setAttribute('aria-expanded','true');if(selectNow){box.focus();box.select();}}
function hide(){wrap.hidden=true;box.value='';sh.textContent='Show link to select';sh.setAttribute('aria-expanded','false');}
function onCopyFail(reason){cp.textContent='Copy failed — select link below';reveal(true);setMsg('Could not copy automatically ('+reason+'). The pairing link is shown and selected below so you can copy it yourself, or scan the QR code.',true);}
sh.onclick=function(){if(wrap.hidden)reveal(true);else hide();};
box.onclick=function(){box.select();};
cp.onclick=function(){
var api=navigator.clipboard&&typeof navigator.clipboard.writeText==='function'?navigator.clipboard:null;
if(!api){onCopyFail('clipboard unavailable in this browser context');return;}
try{
Promise.resolve(api.writeText(L)).then(function(){
cp.textContent='Copied — paste in Derpy Pocket';
setMsg('Pairing link copied. Paste it into Derpy Pocket\u2019s Pair a PC box if your phone shares this clipboard.',false);
},function(){onCopyFail('clipboard access denied');});
}catch(e){onCopyFail('clipboard access blocked');}
};
})();</script>"""


# --------------------------------------------------------------------------------------------------- CLI

def main(argv=None):
    ap = argparse.ArgumentParser(prog="pocket.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("relay")
    r.add_argument("--port", type=int, default=8790)
    r.add_argument("--host", default="127.0.0.1")
    r.add_argument("--dir", default=".")
    for name in ("pair", "run", "devices", "revoke"):
        p = sub.add_parser(name)
        p.add_argument("--state", default=None)
        if name in ("pair", "run"):
            p.add_argument("--relay", default=None, help="postbox URL (remembers the last paired relay if omitted)")
        if name == "pair":
            p.add_argument("--app", default=None, help="phone app URL (remembers the last paired app if omitted)")
            p.add_argument("--name", default=__import__("platform").node() or "my PC")
            p.add_argument("--yes", action="store_true", help="say yes to the first phone (tests only)")
            p.add_argument("--open", dest="open_page", action="store_true", help="open pair.html in the browser automatically")
            p.add_argument("--run", dest="and_run", action="store_true", help="start the bridge immediately after pairing succeeds")
            p.add_argument("--home")
            p.add_argument("--token")
            p.add_argument("--work")
        if name == "run":
            p.add_argument("--home")
            p.add_argument("--token")
            p.add_argument("--work")
            p.add_argument("--once", action="store_true")
        if name == "revoke":
            p.add_argument("device")
    sub.add_parser("vectors")
    sub.add_parser("bake", help="write app/rows.js from rows/*.csv (the phone app reads its verbs, tiers, screens and looks from it)")
    a = ap.parse_args(argv)
    if a.cmd == "vectors":
        print(json.dumps(vectors(), indent=1))
        return 0
    if a.cmd == "bake":
        f = bake()
        print("wrote %s" % f.relative_to(REPO))
        return 0
    if a.cmd == "relay":
        srv = relay_server(Postbox(Path(a.dir) / "postbox.sqlite"), a.host, a.port)
        print("postbox on http://%s:%d (reads nothing, keeps envelopes %d h)" % (a.host, a.port, L["ttl_seconds"] // 3600), flush=True)
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            pass
        return 0
    state = State(a.state or default_state())
    if a.cmd == "devices":
        for i, d in state.load()["devices"].items():
            print("%s  %-20s paired %s  last seen %s%s%s" % (i, d.get("name"), d.get("paired"),
                  time.strftime("%Y-%m-%d %H:%M", time.localtime(d["last_seen"])) if d.get("last_seen") else "never",
                  "  LOCKED" if d.get("locked") else "", "  REVOKED" if d.get("revoked") else ""))
        return 0
    if a.cmd == "revoke":
        with state.lock:
            data = state.load()
            if a.device not in data["devices"]:
                print("no such phone: %s" % a.device)
                return 1
            data["devices"][a.device] = {"name": data["devices"][a.device].get("name"), "revoked": True, "secret": b64u(b"\0" * 32)}
            state.save(data)
        state.event(a.device, "revoke", "settings", "done")
        print("forgot %s: its key is gone from this PC" % a.device)
        return 0
    saved = state.load()
    relay = a.relay or saved.get("relay")
    if not relay:
        print("need --relay URL the first time (after pairing, pocket remembers it)", file=sys.stderr)
        return 2
    courier = Courier(relay)
    if a.cmd == "pair":
        app_url = a.app or saved.get("app")
        if not app_url:
            print("need --app URL the first time (after pairing, pocket remembers it)", file=sys.stderr)
            return 2
        dev_id = pair(state, courier, relay, app_url, a.name,
                      confirm=(lambda q: print(q) or "y") if a.yes else input, open_page=a.open_page)
        if not dev_id:
            return 1
        if not a.and_run:
            return 0
    home = Home(a.home, a.token)
    work = a.work
    if not work:
        try:
            sys.path.insert(0, str(REPO / "installer"))
            import derpy
            work = str(derpy.WORK)
        except Exception:
            work = "."
    br = Bridge(state, courier, home, work=work)
    once = getattr(a, "once", False)
    print("bridge: checking %s for paired phones (outbound only; Ctrl+C stops)" % relay, flush=True)
    while True:
        try:
            br.tick(wait=0 if once else L["poll_seconds"])
        except (OSError, ValueError) as e:
            print("postbox unreachable (%s); trying again in 10 s" % e, flush=True)
            if once:
                return 1
            time.sleep(10)
        if once:
            return 0


if __name__ == "__main__":
    sys.exit(main())
