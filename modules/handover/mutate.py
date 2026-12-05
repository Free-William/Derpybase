# SPDX-License-Identifier: Apache-2.0
"""Deliberate breaks: each must fail test_handover. Run: python modules/handover/mutate.py"""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
H = "handover.py"
M = [
    # the budget
    (H, '    if rep is None or (wu is None and ku is None):', '    if False:'),
    (H, '    if wu is None:\n        return advise_weekly_only', '    if False:\n        return advise_weekly_only'),
    (H, '    if ku >= HANDOFF_WEEK:\n        return "HANDOFF", "week', '    if ku > 100:\n        return "HANDOFF", "week'),
    (H, '        if over < -PACE_SLACK:', '        if over < -PACE_SLACK - 100:'),
    (H, '        if over > PACE_SLACK:', '        if over > PACE_SLACK + 100:'),
    (H, 'return -1 if ku is None else (100 - ku) / 2', 'return -1'),
    (H, '"now": now if now is not None else time.time(), "unread": True}', '"now": now if now is not None else time.time()}'),
    (H, '        "## While your claim settles", "",', ''),
    (H, '{r["writer"] for r in done} - {claimant, f.app.get("root_writer", "will")}', '{r["writer"] for r in done} - {claimant}'),
    (H, 'and max(r["seen"] for r in rs) <= place:', ':'),
    (H, '                             for e in mine] or ["  none"]', '                             for e in mine if False] or ["  none"]'),
    (H, '    if wr is not None and now >= wr:', '    if False:'),
    (H, '    if now - rep > hours * 3600:', '    if False:'),
    (H, '    if (ku is not None and ku >= HANDOFF_WEEK) or wu >= HANDOFF_WINDOW:', '    if wu >= HANDOFF_WINDOW:'),
    (H, 'if left_min is not None and left_min <= SPEND_WITHIN_MIN and 100 - wu >= SPEND_HEADROOM:', 'if left_min is not None and left_min <= SPEND_WITHIN_MIN:'),
    (H, '        if ku < elapsed - PACE_SLACK and 100 - wu >= SPEND_HEADROOM:', '        if False:'),
    (H, '        if ku > elapsed + PACE_SLACK:', '        if False:'),
    (H, '        if k in ALLOW_KEYS:\n            out[k] = v.strip()', '        out[k] = v.strip()'),
    (H, '            r["hand_to"] = ranked[0]["agent"] if ranked and ranked[0]["agent"] != r["agent"] else ""', '            r["hand_to"] = ""'),
    (H, '        if a.get("window") in ("none", ""):\n            continue', '        pass'),
    (H, '                        and e.get("needs_box") in ("any", box, "")), key=lambda e: e["id"])', '                        ), key=lambda e: e["id"])'),
    # the kit
    (H, '    bus_mems = [e for e in v["memories"] if not e["id"].endswith("/allowance")]', '    bus_mems = list(v["memories"])'),
    (H, '        if e.get("mode") == "play":\n            continue', '        pass'),
    (H, '        if a["agent"] in ("claude", "residents"):\n            continue', '        pass'),
    (H, '    if shell:', '    if True:'),
    (H, '    feedback = [m for m in rest if m["mem_type"] == "feedback"]', '    feedback = []'),
    (H, '        row["body"] = body.strip()', '        pass'),
    (H, '            elif k == "type":', '            elif k == "kind":'),
    (H, '               "bus": v["digest"]}', '               "bus": ""}'),
    (H, '    files["DERPY.md"] = essentials(playbook)', '    pass'),
    (H, '            for p in playbook if p["id"].startswith("U")] + [""]', '            for p in playbook if p["id"].startswith("P0")] + [""]'),
    (H, '    for home, _colour, _plot in sb.HOMES:', '    for home, _colour, _plot in sb.HOMES[:3]:'),
]


def suite():
    return subprocess.run([sys.executable, os.path.join(HERE, "test_handover.py")], capture_output=True, text=True)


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
