# SPDX-License-Identifier: Apache-2.0
"""Owner approvals: a person approves one exact action from their phone, and a box checks it before acting.

An approval is a canonical JSON request signed by the owner's passkey (WebAuthn, ES256) on the owner's own
approval page. Anything else, such as an agent relaying "the owner said so", is information only.

    approvals.py request --owner will --box beast --verb merge-pr --target Free-William/Derpybase#60 --by coordinator \
                         -- gh api -X PUT repos/Free-William/Derpybase/pulls/60/merge -f merge_method=squash
    (the words after -- are the exact command: signed, shown to the owner in full, and run without a shell)
    approvals.py verify TOKEN [--box beast]           # TOKEN: a derpy-approval:... string, or a file holding one
    approvals.py run TOKEN                            # verify (box from DERPY_BOX), use it up, run exactly the approved command
    approvals.py hook                                 # a Claude Code PreToolUse hook (reads the tool call on stdin)
    approvals.py new-box --box beast --owner will    # give a box a mailbox; prints the pairing link
    approvals.py fetch --box beast --into DIR        # collect approvals and pairings from the mailbox
    approvals.py pair --box beast --from DIR         # a lone pairing per owner becomes a pending key; prints its fingerprint
    approvals.py confirm --owner will --fingerprint "..."   # the owner saw the same digits on the phone: key goes live
    approvals.py build-page --out DIR                # the shared page folder, ready to upload
    approvals.py fingerprint                          # the fingerprints of the owners' keys, to read out loud

Standard library only, so it runs in portable DERPYBase on any box. Owners, boxes, verbs and the guarded
commands are rows (rows/*.csv); nothing here names a particular person or domain.
"""
import argparse, base64, csv, hashlib, json, os, re, secrets, subprocess, sys, time
from datetime import datetime, timezone, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.environ.get("DERPY_APPROVAL_ROWS", os.path.join(HERE, "rows"))
# The replay ledger lives with the rows, in the box's protected folder. No command line or caller picks it: a ledger the
# caller could choose is a ledger the caller could make fresh, and then one signed token would run again and again.
LEDGER = os.path.join(ROWS, "ledger", "used.csv")
VERSION = "derpy-approve/1"
PREFIX = "derpy-approval:"
MAX_HOURS = 24
MAX_TOKEN = 8192
FIELDS = ("v", "id", "owner", "box", "verb", "target", "cmd", "params", "by", "issued", "expires")


# ---------------------------------------------------------------- P-256 ECDSA (verify only)
P = 0xffffffff00000001000000000000000000000000ffffffffffffffffffffffff
A = P - 3
B = 0x5ac635d8aa3a93e7b3ebbd55769886bc651d06b0cc53b0f63bce3c3e27d2604b
N = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551
G = (0x6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296,
     0x4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5)


def _add(p, q):
    if p is None: return q
    if q is None: return p
    if p[0] == q[0] and (p[1] + q[1]) % P == 0: return None
    if p == q: l = (3 * p[0] * p[0] + A) * pow(2 * p[1], -1, P) % P
    else: l = (q[1] - p[1]) * pow(q[0] - p[0], -1, P) % P
    x = (l * l - p[0] - q[0]) % P
    return (x, (l * (p[0] - x) - p[1]) % P)


def _mul(k, p):
    r = None
    while k:
        if k & 1: r = _add(r, p)
        p = _add(p, p); k >>= 1
    return r


def on_curve(pt):
    x, y = pt
    return 0 <= x < P and 0 <= y < P and (y * y - (x * x * x + A * x + B)) % P == 0


def der_sig(sig):
    """(r, s) from an ASN.1 DER ECDSA signature, strictly."""
    def int_at(i):
        if sig[i] != 0x02: raise ValueError("bad signature")
        n = sig[i + 1]
        if n == 0 or n > 33: raise ValueError("bad signature")
        b = sig[i + 2:i + 2 + n]
        if len(b) != n or b[0] & 0x80 or (n > 1 and b[0] == 0 and not b[1] & 0x80): raise ValueError("bad signature")  # no negatives, no padding
        return int.from_bytes(b, "big"), i + 2 + n
    if len(sig) < 8 or sig[0] != 0x30 or sig[1] != len(sig) - 2: raise ValueError("bad signature")
    r, i = int_at(2)
    s, i = int_at(i)
    if i != len(sig): raise ValueError("bad signature")
    return r, s


def ecdsa_verify(pub, msg, sig):
    """pub: 65 bytes 04||x||y. sig: DER. True only for a valid ES256 signature of msg."""
    try:
        if len(pub) != 65 or pub[0] != 4: return False
        q = (int.from_bytes(pub[1:33], "big"), int.from_bytes(pub[33:], "big"))
        if not on_curve(q): return False
        r, s = der_sig(sig)
    except (ValueError, IndexError):
        return False
    if not (1 <= r < N and 1 <= s < N): return False
    e = int.from_bytes(hashlib.sha256(msg).digest(), "big")
    w = pow(s, -1, N)
    pt = _add(_mul(e * w % N, G), _mul(r * w % N, q))
    return pt is not None and pt[0] % N == r


# ---------------------------------------------------------------- helpers
def b64u(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def unb64u(s):
    if not isinstance(s, str) or not re.fullmatch(r"[A-Za-z0-9_-]*", s): raise ValueError("not base64url")
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def canonical(obj): return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def now(): return datetime.now(timezone.utc)


def stamp(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_time(s): return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def cmd_hash(cmd): return hashlib.sha256(cmd.encode("utf-8")).hexdigest()


def rows(name):
    path = os.path.join(ROWS, name)
    if not os.path.exists(path): return []
    with open(path, newline="", encoding="utf-8") as fh:
        return [r for r in csv.DictReader(fh) if not (r.get(next(iter(r)), "") or "").startswith("#")]


def owners(): return {r["owner"]: r for r in rows("owners.csv")}



def keys_of(owner): return [r for r in rows("keys.csv") if r["owner"] == owner and r.get("revoked", "") == ""]


def box_owners(box):
    for r in rows("boxes.csv"):
        if r["box"] == box: return [o for o in r["owners"].split() if o]
    return []


def verbs(): return {r["verb"]: r for r in rows("verbs.csv")}


def fingerprint(pub):
    """Six groups of five digits from the key, to compare out loud (like a safety number)."""
    d = hashlib.sha256(pub).digest()
    return " ".join(f"{int.from_bytes(d[i * 4:i * 4 + 4], 'big') % 100000:05d}" for i in range(6))


def render(req, vs=None):
    """The plain words a person reads before approving. The page renders the same template."""
    v = (vs or verbs()).get(req.get("verb"))
    if not v: return None
    out = v["template"].replace("{target}", req["target"]).replace("{box}", req["box"])
    for k, val in req.get("params", {}).items():
        out = out.replace("{p_" + k + "}", str(val))
    return out


# ---------------------------------------------------------------- requests
def make_request(owner, box, verb, target, argv, by, hours=1.0, params=None, at=None):
    """argv: the exact command as a list of strings. It is signed and shown in plain text, and run without a shell."""
    if isinstance(argv, str) or not argv or not all(isinstance(x, str) and x for x in argv):
        raise ValueError("argv must be a non-empty list of non-empty strings")
    vs = verbs()
    if verb not in vs: raise ValueError(f"unknown verb {verb!r}; the verbs are rows in verbs.csv")
    limit = min(MAX_HOURS, float(vs[verb].get("max_hours") or MAX_HOURS))
    if not 0 < hours <= limit: raise ValueError(f"{verb} approvals last at most {limit:g} hours")
    at = at or now()
    req = {"v": VERSION, "id": secrets.token_hex(16), "owner": owner, "box": box, "verb": verb, "target": target,
           "cmd": list(argv), "params": dict(params or {}), "by": by,
           "issued": stamp(at), "expires": stamp(at + timedelta(hours=hours))}
    return req


def request_link(req):
    return f"{page_origin(req['box'])}/#r={b64u(canonical(req).encode())}&m={box_row(req['box'])['mailbox']}"


# ---------------------------------------------------------------- tokens
class Refused(Exception):
    pass


def load_token(s):
    s = s.strip()
    if os.path.exists(s):
        with open(s, encoding="utf-8") as fh: s = fh.read().strip()
    if len(s) > MAX_TOKEN: raise Refused("token too large")
    if s.startswith(PREFIX): s = s[len(PREFIX):]
    try:
        t = json.loads(unb64u(s)) if not s.startswith("{") else json.loads(s)
    except (ValueError, json.JSONDecodeError):
        raise Refused("not an approval token")
    if not isinstance(t, dict) or set(t) != {"payload", "cred", "authData", "clientData", "sig"}:
        raise Refused("not an approval token")
    return t


def check(token, box=None, at=None, ledger=None):
    """The request a token approves, or Refused with the reason. Uses nothing up; see consume()."""
    at = at or now()
    try:
        raw = unb64u(token["payload"]); auth = unb64u(token["authData"]); cdj = unb64u(token["clientData"])
        sig = unb64u(token["sig"])
        req = json.loads(raw)
    except (ValueError, json.JSONDecodeError, KeyError, TypeError):
        raise Refused("malformed token")
    if not isinstance(req, dict) or tuple(sorted(req)) != tuple(sorted(FIELDS)):
        raise Refused("request fields are wrong")
    if canonical(req).encode() != raw: raise Refused("request is not canonical")
    if req["v"] != VERSION: raise Refused("wrong version")
    if not isinstance(req["params"], dict): raise Refused("request fields are wrong")
    o = owners().get(req["owner"])
    if not o: raise Refused(f"unknown owner {req['owner']}")
    if not box: raise Refused("this box doesn't know its own name: set DERPY_BOX")
    want_box = box
    if req["box"] != want_box: raise Refused(f"approval is for box {req['box']}, not {want_box}")
    if req["owner"] not in box_owners(want_box): raise Refused(f"{req['owner']} doesn't own box {want_box}")
    v = verbs().get(req["verb"])
    if not v: raise Refused(f"unknown verb {req['verb']}")
    try:
        issued, expires = parse_time(req["issued"]), parse_time(req["expires"])
    except (ValueError, TypeError):
        raise Refused("bad times")
    limit = min(MAX_HOURS, float(v.get("max_hours") or MAX_HOURS))
    if expires <= issued or expires - issued > timedelta(hours=limit): raise Refused("lifetime too long")
    if at < issued - timedelta(minutes=5): raise Refused("issued in the future")
    if at >= expires: raise Refused("expired")
    if not re.fullmatch(r"[0-9a-f]{32}", str(req["id"])): raise Refused("bad id")
    if not isinstance(req["cmd"], list) or not req["cmd"] or not all(isinstance(x, str) and x for x in req["cmd"]):
        raise Refused("bad command")
    # WebAuthn
    try:
        cd = json.loads(cdj)
    except json.JSONDecodeError:
        raise Refused("malformed client data")
    if cd.get("type") != "webauthn.get": raise Refused("not a WebAuthn assertion")
    if cd.get("challenge") != b64u(hashlib.sha256(raw).digest()): raise Refused("signature is for another request")
    if cd.get("origin") != o["origin"].rstrip("/"): raise Refused(f"signed on {cd.get('origin')}, not the owner's page")
    if cd.get("crossOrigin") not in (None, False): raise Refused("cross-origin assertion")
    if len(auth) < 37: raise Refused("malformed authenticator data")
    if auth[:32] != hashlib.sha256(o["rp_id"].encode()).digest(): raise Refused("signed for another site")
    if auth[32] & 0x01 == 0: raise Refused("no user presence")
    if auth[32] & 0x04 == 0: raise Refused("no user verification (PIN or fingerprint)")
    key = next((k for k in keys_of(req["owner"]) if k["cred"] == token["cred"]), None)
    if not key: raise Refused("signed by a key the owner hasn't enrolled")
    if not ecdsa_verify(bytes.fromhex(key["pub"]), auth + hashlib.sha256(cdj).digest(), sig):
        raise Refused("bad signature")
    if ledger and req["id"] in used(ledger): raise Refused("already used")
    return req


def used(ledger):
    """Ids used: the ledger's lines and the exclusive markers (a crash between the two still counts as used)."""
    out = set()
    if os.path.exists(ledger):
        with open(ledger, encoding="utf-8") as fh:
            out |= {line.split(",", 1)[0] for line in fh if line.strip()}
    if os.path.isdir(ledger + ".d"): out |= set(os.listdir(ledger + ".d"))
    return out


def consume(ledger, req):
    """Mark the approval used. Exclusive create of a marker makes two racing runs fail safe."""
    d = ledger + ".d"; os.makedirs(d, exist_ok=True)
    try:
        fd = os.open(os.path.join(d, req["id"]), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise Refused("already used")
    os.close(fd)
    with open(ledger, "a", encoding="utf-8") as fh:
        fh.write(f"{req['id']},{stamp(now())},{req['owner']},{req['box']},{req['verb']},{req['target']},{cmd_hash(json.dumps(req['cmd']))}\n")


# ---------------------------------------------------------------- hook
def guarded(cmd):
    """The guard row a shell command trips, if any."""
    for g in rows("guards.csv"):
        if re.search(g["pattern"], cmd): return g
    return None


RUN_RE = re.compile(r"^\s*(?:python3?|py)\s+(\S*approvals\.py)\s+run\s+(\S+)\s*$")
# Any other way of reaching the approval runner: extra options, an env prefix, a pipe, a copy imported as a module.
RUNNER_RE = re.compile(r"approvals\.py['\"]?\s+run\b|\b(import|from)\s+approvals\b|__import__\(\s*['\"]approvals|runpy")


def hook_decision(call, box, ledger=None, at=None):
    """(allow, reason) for one Claude Code tool call. Only Bash is guarded here."""
    if call.get("tool_name") != "Bash": return True, ""
    cmd = (call.get("tool_input") or {}).get("command", "")
    m = RUN_RE.match(cmd)
    if m:
        script = os.path.join(call.get("cwd") or os.getcwd(), m.group(1).replace("\\", os.sep))
        if os.path.realpath(script) != os.path.realpath(__file__):   # a copy could run anything once the hook said yes
            return False, "approval refused: run the box's own approvals.py, not a copy"
        try:
            req = check(load_token(m.group(2)), box=box, at=at, ledger=ledger or LEDGER)
        except Refused as e:
            return False, f"approval refused: {e}"
        return True, f"approved by {req['owner']} ({req['verb']} {req['target']}): runs exactly {req['cmd']}"
    if RUNNER_RE.search(cmd):
        return False, ("an approval runs only as the bare line: python approvals.py run TOKEN, with nothing added "
                       "(no options, no other commands, no environment settings)")
    g = guarded(cmd)
    if g:
        return False, (f"'{g['what']}' needs the owner's signed approval. Ask for one with approvals.py request, "
                       f"then run it as: python approvals.py run TOKEN (it runs exactly the approved command)")
    return True, ""


# ---------------------------------------------------------------- page, mailbox and pairing
def box_row(box):
    for r in rows("boxes.csv"):
        if r["box"] == box: return r
    raise ValueError(f"no box row for {box!r}")


def page_origin(box):
    """The approval page a box's links point at: its first owner's page (the shared DERPYBase page by default)."""
    return owners()[box_owners(box)[0]]["origin"].rstrip("/")


def write_rows(name, header, items):
    path = os.path.join(ROWS, name)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=header, lineterminator="\n"); w.writeheader(); w.writerows(items)


def new_box(box, owner):
    """Give a box a mailbox on the page (32 random hex), and return the pairing link its owner opens once."""
    if owner not in owners(): raise ValueError(f"no owner row for {owner!r}")
    items = rows("boxes.csv"); r = next((x for x in items if x["box"] == box), None)
    if r is None: r = {"box": box, "owners": owner, "mailbox": ""}; items.append(r)
    if owner not in r["owners"].split(): r["owners"] = (r["owners"] + " " + owner).strip()
    if not r.get("mailbox"): r["mailbox"] = secrets.token_hex(16)
    write_rows("boxes.csv", ["box", "owners", "mailbox"], items)
    return f"{page_origin(box)}/#pair={owner}&m={r['mailbox']}"


def build_page(out, rp_id):
    """The shared page's folder, ready to upload. Only the verbs (rows) and the site name go in; no owner, no key."""
    os.makedirs(out, exist_ok=True)
    cfg = canonical({"rpId": rp_id, "verbs": {k: v["template"] for k, v in sorted(verbs().items())}})
    for name in ("index.html", "approve.js", "inbox.php"):
        with open(os.path.join(HERE, "page", name), encoding="utf-8") as fh: text = fh.read()
        if name == "approve.js":
            text = re.sub(r"/\*CONFIG\*/.*?/\*END\*/", lambda m: "/*CONFIG*/" + cfg + "/*END*/", text, count=1, flags=re.S)
        with open(os.path.join(out, name), "w", encoding="utf-8", newline="\n") as fh: fh.write(text)
    return out


def _http(u):
    import urllib.request
    return urllib.request.urlopen(u, timeout=20).read().decode()


def fetch(box, into, opener=None):
    """Copy what's waiting in the box's mailbox into a local folder. Tokens are signed, so plain HTTPS is enough."""
    opener = opener or _http
    base = f"{page_origin(box)}/inbox.php?m={box_row(box)['mailbox']}"
    os.makedirs(into, exist_ok=True); got = []
    for name in opener(base + "&list=1").split():
        if not re.fullmatch(r"(pair-)?[0-9a-f]{64}\.txt", name) or os.path.exists(os.path.join(into, name)): continue
        body = opener(base + "&get=" + name)
        if hashlib.sha256(body.encode()).hexdigest() != name[-68:-4]: continue
        with open(os.path.join(into, name), "w", encoding="utf-8") as fh: fh.write(body)
        got.append(name)
    return got


def pair(box, folder):
    """Turn the box's fetched pairings into PENDING keys. A key starts pending and does nothing until the owner confirms
    its fingerprint (confirm). If more than one pairing waits for an owner, none is taken, so nobody wins by racing or
    by grinding a file name: the owner sees the warning and pairs again."""
    found = {}
    for name in sorted(os.listdir(folder)):
        if not name.startswith("pair-"): continue
        with open(os.path.join(folder, name), encoding="utf-8") as fh:
            try: e = json.loads(fh.read())
            except json.JSONDecodeError: continue
        if not isinstance(e, dict): continue
        try: pub = unb64u(e["pub"])
        except (ValueError, KeyError, TypeError): continue
        if e.get("owner") not in box_owners(box) or keys_of(e["owner"]): continue
        if len(pub) != 65 or pub[0] != 4 or not on_curve((int.from_bytes(pub[1:33], "big"), int.from_bytes(pub[33:], "big"))): continue
        if not re.fullmatch(r"[A-Za-z0-9_-]{16,400}", str(e.get("cred", ""))): continue
        found.setdefault(e["owner"], {})[pub] = e["cred"]
    out = []
    items = [k for k in rows("keys.csv") if not (k["revoked"] == "pending" and k["owner"] in found)]
    for owner, cands in found.items():
        if len(cands) != 1:
            out.append((owner, None, sorted(fingerprint(p) for p in cands))); continue
        pub, cred = next(iter(cands.items()))
        items.append({"owner": owner, "cred": cred, "pub": pub.hex(), "enrolled": stamp(now()), "revoked": "pending"})
        out.append((owner, fingerprint(pub), None))
    write_rows("keys.csv", ["owner", "cred", "pub", "enrolled", "revoked"], items)
    return out


def confirm(owner, fp):
    """The owner read the same fingerprint on their phone: make that pending key live. A guarded step (guards.csv)."""
    items = rows("keys.csv"); hit = None
    for k in items:
        if k["owner"] == owner and k["revoked"] == "pending" and fingerprint(bytes.fromhex(k["pub"])) == " ".join(fp.split()):
            hit = k
    if not hit: raise ValueError("no pending key for that owner with that fingerprint")
    hit["revoked"] = ""
    write_rows("keys.csv", ["owner", "cred", "pub", "enrolled", "revoked"], items)
    return hit


# ---------------------------------------------------------------- cli
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("request"); r.add_argument("--owner", required=True); r.add_argument("--box", required=True)
    r.add_argument("--verb", required=True); r.add_argument("--target", required=True)
    r.add_argument("--by", required=True); r.add_argument("--hours", type=float, default=1.0)
    r.add_argument("--param", action="append", default=[], help="k=v, shown on the page")
    v = sub.add_parser("verify"); v.add_argument("token"); v.add_argument("--box", default=os.environ.get("DERPY_BOX"))
    u = sub.add_parser("run"); u.add_argument("token")   # the box's name comes only from its environment; the ledger is LEDGER
    h = sub.add_parser("hook"); h.add_argument("--box", default=os.environ.get("DERPY_BOX"))
    bp = sub.add_parser("build-page"); bp.add_argument("--rp-id", default="derpybase.org"); bp.add_argument("--out", required=True)
    nb = sub.add_parser("new-box"); nb.add_argument("--box", required=True); nb.add_argument("--owner", required=True)
    fe = sub.add_parser("fetch"); fe.add_argument("--box", required=True); fe.add_argument("--into", required=True)
    pa = sub.add_parser("pair"); pa.add_argument("--box", required=True); pa.add_argument("--from", dest="src", required=True)
    co = sub.add_parser("confirm"); co.add_argument("--owner", required=True); co.add_argument("--fingerprint", required=True)
    sub.add_parser("fingerprint")
    argv = list(sys.argv[1:] if argv is None else argv)
    rest = argv[argv.index("--") + 1:] if "--" in argv else []    # everything after -- is the command, untouched
    argv = argv[:argv.index("--")] if "--" in argv else argv
    a = ap.parse_args(argv)

    if a.cmd == "request":
        params = dict(p.split("=", 1) for p in a.param)
        if not rest: print("give the exact command after --"); return 2
        req = make_request(a.owner, a.box, a.verb, a.target, rest, a.by, a.hours, params)
        print(render(req)); print(request_link(req)); return 0
    if a.cmd == "verify":
        try:
            req = check(load_token(a.token), box=a.box, ledger=LEDGER)
        except Refused as e:
            print("REFUSED:", e); return 1
        print("OK:", req["owner"], "approved", render(req), "| id", req["id"], "| expires", req["expires"]); return 0
    if a.cmd == "run":
        if rest: print("REFUSED: run takes only the token; it runs exactly the command the owner approved"); return 2
        try:
            req = check(load_token(a.token), box=os.environ.get("DERPY_BOX"), ledger=LEDGER)
            consume(LEDGER, req)
        except Refused as e:
            print("REFUSED:", e); return 1
        print(f"approved by {req['owner']}: {render(req)}: {req['cmd']}", file=sys.stderr)
        try:
            return subprocess.call(req["cmd"], shell=False)   # no shell: the approved words are the command, nothing re-parses them
        except OSError as e:
            print("could not start the approved command:", e); return 127
    if a.cmd == "hook":
        try:
            call = json.load(sys.stdin)
        except json.JSONDecodeError:
            print("approval hook: unreadable tool call", file=sys.stderr); return 2
        ok, why = hook_decision(call, a.box)
        if not ok: print(why, file=sys.stderr); return 2
        return 0
    if a.cmd == "build-page":
        print(build_page(a.out, a.rp_id)); return 0
    if a.cmd == "new-box":
        print(new_box(a.box, a.owner)); return 0
    if a.cmd == "fetch":
        got = fetch(a.box, a.into); print(len(got), "new"); [print(g) for g in got]; return 0
    if a.cmd == "pair":
        for o, fp, many in pair(a.box, a.src):
            if fp: print(f"pending key for {o} on {a.box}. Fingerprint, to compare with the phone: {fp}")
            else: print(f"WARNING: {len(many)} pairings wait for {o}; none taken. Ask {o} to pair again. Fingerprints: {many}")
        return 0
    if a.cmd == "confirm":
        try: confirm(a.owner, a.fingerprint)
        except ValueError as e: print("REFUSED:", e); return 1
        print("key confirmed for", a.owner); return 0
    if a.cmd == "fingerprint":
        for k in rows("keys.csv"):
            print(k["owner"], k["cred"][:12], fingerprint(bytes.fromhex(k["pub"])), f"({k['revoked']})" if k.get("revoked") else "")
        return 0


if __name__ == "__main__":
    sys.exit(main())
