# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Deliberate breaks: each one weakens a guard in accounts.py or steps.py, and the tests must catch every one."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BREAKS = [
    ("accounts.py", 'elif a.get("acct.status") != "active":', 'elif a.get("acct.status") == "closed":', "suspended signs in"),
    ("accounts.py", 'if not methods:', 'if not methods and not pending:', "proposed sign-in counts"),
    ("accounts.py", '> 1:\n        out["refused"] = "that identity', '> 9:\n        out["refused"] = "that identity', "doubled identity"),
    ("accounts.py", 'if by in proposers:', 'if False:', "four eyes off"),
    ("accounts.py", 'if not snap.can(by, a["capability"], a["object"])["allowed"]:', 'if False:', "approver capability off"),
    ("accounts.py", 'if (approved[-1], new) not in allowed:', 'if False:', "any lifecycle move"),
    ("accounts.py", 'raise k.Refusal(["no approvers row covers', 'return k.approve(conn, entity, by, decision_id, at)\n        raise k.Refusal(["no approvers row covers', "unknown prefix approved"),
    ("accounts.py", '_require(snap, asker, ("audit_rights", "set_rights"), "rights")\n    for g in', 'for g in', "what-if open to all"),
    ("accounts.py", 'if not (e.get("kind") == "member_of" and e.get("from") == p and e.get("to") in leave)]', 'if True]', "what-if ignores leave"),
    ("accounts.py", 'if asked_by == ctx["subject_principal"] or', 'if True or', "verify bypass"),
    ("accounts.py", 'shown[ent][a] = "[another person]"', 'shown[ent][a] = v', "others not masked"),
    ("accounts.py", 'if ent not in ctx["records"] or attr not in ctx["records"][ent]:', 'if not ent:', "correct anyone's record"),
    ("accounts.py", 'if by in (ctx["req"]["req.asked_by"], ctx.get("subject_principal")):\n        raise k.Refusal(["%s asked for this correction', 'if False:\n        raise k.Refusal(["%s asked for this correction', "self-approved correction"),
    ("accounts.py", 'if not snap.can(by, "erase_data", "requests")["allowed"]:', 'if False:', "erase without erase_data"),
    ("accounts.py", 'for a in r if (e, a) not in ctx["retained"])', 'for a in r)', "retained values erased"),
    ("accounts.py", 'for table in ("store", "intake", "holds", "outcomes"):\n                n +=', 'for table in ("store",):\n                n +=', "intake keeps erased values"),
    ("accounts.py", 'if not ctx.get("erase_decision"):', 'if False:', "erase without a decision"),
    ("accounts.py", 'if approve_it and digest != _erase_digest(ctx):', 'if False:', "erase approved without review"),
    ("accounts.py", ('if not a.startswith("_") and v != ERASED', 'if l.get("acct.value") not in (None, "", ERASED)]'),
     ('if not a.startswith("_")', ']'), "erased values match each other"),
    ("steps.py", 'if h["done_by"] not in s["can_do"].split("|"):', 'if False:', "handoff outside can_do"),
    ("steps.py", 'if s["done_by"] == "person":', 'if False:', "person step skipped"),
    ("steps.py", 'if not ok:\n            state.update(status="failed", failed_at=s["step"], why=detail)\n            return state\n        state["next"] += 1',
     'state["next"] += 1', "failed step ignored"),
]


def main():
    caught = 0
    for fname, old, new, name in BREAKS:
        path = os.path.join(HERE, fname)
        with open(path, encoding="utf-8") as f:
            src = f.read()
        olds, news = (old, new) if isinstance(old, tuple) else ((old,), (new,))
        if any(src.count(o) != 1 for o in olds):
            print("BROKEN BREAK %s: a pattern isn't found exactly once" % name)
            return 1
        try:
            with open(path, "w", encoding="utf-8") as f:
                out = src
                for o, n in zip(olds, news):
                    out = out.replace(o, n)
                f.write(out)
            r = subprocess.run([sys.executable, "-m", "unittest", "-q", os.path.join(HERE, "test_accounts.py")],
                               capture_output=True, text=True, cwd=os.path.join(HERE, "..", ".."))
        finally:
            with open(path, "w", encoding="utf-8") as f:
                f.write(src)
        ok = r.returncode != 0
        caught += ok
        print("%s %s" % ("caught " if ok else "MISSED ", name))
    print("%d of %d breaks caught" % (caught, len(BREAKS)))
    return 0 if caught == len(BREAKS) else 1


if __name__ == "__main__":
    sys.exit(main())
