# SPDX-License-Identifier: Apache-2.0
"""Deliberate breaks: each must fail test_approvals. Run: python modules/approvals/mutate.py"""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
P = "approvals.py"
J = "page/approve.js"
M = [
    (P, '    return pt is not None and pt[0] % N == r', '    return pt is not None'),
    (P, '    if not (1 <= r < N and 1 <= s < N): return False', '    pass'),
    (P, '    if canonical(req).encode() != raw: raise Refused("request is not canonical")', '    pass'),
    (P, '    if not isinstance(req, dict) or tuple(sorted(req)) != tuple(sorted(FIELDS)):', '    if not isinstance(req, dict):'),
    (P, '    if req["box"] != want_box: raise Refused', '    if False: raise Refused'),
    (P, '    if req["owner"] not in box_owners(want_box): raise Refused', '    if False: raise Refused'),
    (P, '    if not v: raise Refused(f"unknown verb {req[\'verb\']}")', '    v = v or {}'),
    (P, '    if expires <= issued or expires - issued > timedelta(hours=limit): raise Refused("lifetime too long")', '    pass'),
    (P, '    if at >= expires: raise Refused("expired")', '    pass'),
    (P, '    if at < issued - timedelta(minutes=5): raise Refused("issued in the future")', '    pass'),
    (P, '    if cd.get("type") != "webauthn.get": raise Refused', '    if False: raise Refused'),
    (P, '    if cd.get("challenge") != b64u(hashlib.sha256(raw).digest()): raise Refused', '    if False: raise Refused'),
    (P, '    if cd.get("origin") != o["origin"].rstrip("/"): raise Refused', '    if False: raise Refused'),
    (P, '    if auth[:32] != hashlib.sha256(o["rp_id"].encode()).digest(): raise Refused', '    if False: raise Refused'),
    (P, '    if auth[32] & 0x04 == 0: raise Refused', '    if False: raise Refused'),
    (P, '    if auth[32] & 0x01 == 0: raise Refused', '    if False: raise Refused'),
    (P, 'if k["cred"] == token["cred"]), None)', 'if True), None)'),
    (P, 'keys_of(owner): return [r for r in rows("keys.csv") if r["owner"] == owner and r.get("revoked", "") == ""]',
        'keys_of(owner): return [r for r in rows("keys.csv") if r["owner"] == owner]'),
    (P, '    if ledger and req["id"] in used(ledger): raise Refused("already used")', '    pass'),
    (P, '        fd = os.open(os.path.join(d, req["id"]), os.O_CREAT | os.O_EXCL | os.O_WRONLY)', '        fd = os.open(os.path.join(d, req["id"]), os.O_CREAT | os.O_WRONLY)'),
    (P, 'def covers(req, cmd): return req["cmd"] == cmd_hash(cmd)', 'def covers(req, cmd): return True'),
    (P, '        if re.search(g["pattern"], cmd): return g', '        pass'),
    (P, '        if e.get("owner") not in box_owners(box) or keys_of(e["owner"]): continue', '        if e.get("owner") not in box_owners(box): continue'),
    (P, '        if e.get("owner") not in box_owners(box) or keys_of(e["owner"]): continue', '        if keys_of(e["owner"]): continue'),
    (P, '            if not covers(req, cmd): raise Refused("the approved command is a different command")', '            pass'),
    (P, '            consume(a.ledger, req, cmd)', '            pass'),
    (J, 'userVerification: "required", timeout: 120000}});\n      const token', 'userVerification: "discouraged", timeout: 120000}});\n      const token'),
    (J, '  if (Object.keys(req).sort().join() !== FIELDS.join() || canonical(req) !== text) throw', '  if (false) throw'),
    (J, 'challenge: await sha256(raw)', 'challenge: await sha256(enc.encode("x"))'),
]


def suite():
    return subprocess.run([sys.executable, os.path.join(HERE, "test_approvals.py")], capture_output=True, text=True)


base = suite()
if base.returncode != 0:
    sys.exit("the unmutated suite fails, so no mutation can be judged:\n" + base.stderr[-2000:])
caught = 0
for f, old, new in M:
    p = os.path.join(HERE, f)
    with open(p, encoding="utf-8") as fh:
        src = fh.read()
    assert src.count(old) == 1, (f, old)
    shutil.copy(p, p + ".bak")
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(src.replace(old, new))
    try:
        r = suite()
    finally:
        shutil.move(p + ".bak", p)
    ok = r.returncode != 0
    caught += ok
    print("CAUGHT " if ok else "MISSED ", f, old[:80].replace("\n", " "))
print("%d of %d mutations caught" % (caught, len(M)))
sys.exit(0 if caught == len(M) else 1)
