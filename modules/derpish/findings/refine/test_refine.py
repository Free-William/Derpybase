"""Checks for the refine flow (findings/refine): a loose idea climbs to compiled code, every move is a row, the climb
is deterministic, open ways stay open until picked, and a repick rebuilds what follows."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import refine as rf  # noqa: E402

FAILS = []
COUNT = [0]


def ok(cond, what):
    COUNT[0] += 1
    if not cond:
        FAILS.append(what)
        print("FAIL", what)


def moves_of(res):
    return [t["move"] for t in res["trail"]]


def t_rows_are_whole():
    stages = [r["stage"] for r in rf.rows("stages.csv")]
    moves = rf.rows("moves.csv")
    ok(stages == ["loose", "pieces", "read", "plain", "bound", "tight", "built", "chosen"], "stages in order")
    ok(all(m["stage"] in stages for m in moves), "every move names a stage")
    ok(all(m["why"].strip() for m in moves), "every move says why")
    used = set()
    for s in sorted(os.listdir(rf.SKETCHES)):
        used |= set(moves_of(rf.climb(s)))
    names = {m["move"] for m in moves}
    ok(used <= names, "every move the climb logs is a row in moves.csv (%s)" % sorted(used - names))


def t_stops_then_climbs():
    r1 = rf.climb("late-orders", 1)
    ok(r1["done"] is None and r1["stage"] == "plain", "round 1 stops before binding: 'late' is unknown")
    ok(len(r1["open"]) == 1 and r1["open"][0]["move"] == "define" and "readings" in r1["open"][0]["unsure"],
       "the open question is an 'unsure as: readings' row, not a guess")
    r2 = rf.climb("late-orders")
    ok(r2["stage"] == "chosen", "with the answer the climb reaches a chosen form")
    ok(r2["done"]["answers"] == ["2", "0", "0"], "late orders: 2, 0, and 3 days is not late")
    by = {b["form"]: b for b in r2["done"]["built"]}
    ok(by["python"]["agrees"] == "yes" and by["sql"]["agrees"] == "yes", "Python and SQL agree with the interpreter")
    ok(r2["done"]["runs"] == "interpret", "500 rows, not in a database: the interpreter runs (choose.csv rule 3)")
    progs, steps = r2["source"]
    ok({p["program"] for p in progs} == {"late", "late orders"} and all(p["scope"] == "business/shop" for p in progs),
       "organization: both programs land at the sketch's scope")
    ok(any(t["by"] == "person" for t in r2["trail"]) and all(t["deterministic"] == "yes" for t in r2["trail"] if t["by"] == "rule"),
       "only the person's answer is not a rule")


def t_deterministic():
    for s in sorted(os.listdir(rf.SKETCHES)):
        a, b = rf.climb(s), rf.climb(s)
        ok(a["digest"] == b["digest"] and a["source"] == b["source"], "same rows, same trail and source: %s" % s)


def t_loop_and_rung():
    r = rf.climb("late-by-store")
    ok("loop shape" in moves_of(r), "'for each store, ...' is a loop shape")
    ok(r["done"]["answers"][0] == "{'north': 2, 'south': 1}", "late orders per store")
    sql = [b for b in r["done"]["built"] if b["form"] == "sql"][0]
    ok(sql["built"] == "no" and "each pile" in sql["reason"], "SQL refusal names the missing template word")
    ok(r["done"]["runs"] == "python", "25,000 rows: compiled Python runs (choose.csv rule 2)")


def t_open_ways():
    r = rf.climb("late-by-store")
    pick = [t for t in r["trail"] if t["move"] == "pick"]
    ok(pick and pick[0]["by"] == "rule" and "more than 3 days" in pick[0]["made"],
       "ways that agree on every sample are picked by rule (fewest steps, then first)")
    f = {(d["item"], d["attr"]): d["value"] for d in r["decisions"]}
    ok(f.get(("fork:refine-late-by-store-late", "picked_by")) == "rule", "the pick is a decision-fork row")
    ok(("fork:refine-late-by-store-late/at-least-4-days", "result") in f, "the way not taken is kept with how it went")
    s1 = rf.climb("slow-shipping", 1)
    ok(s1["done"] is None and s1["open"][0]["move"] == "pick", "ways that disagree stop the climb and ask")
    s2, s3 = rf.climb("slow-shipping", 2), rf.climb("slow-shipping", 3)
    ok(s2["done"]["answers"] == ["2", "0"] and s3["done"]["answers"] == ["3", "0"], "the pick changes the answer")
    ok("repick" in moves_of(s3) and "repick" not in moves_of(s2), "a later round's pick is logged as a repick")
    ok(s2["source"] != s3["source"], "a repick rebuilds the rows downstream")
    ok(s3["done"]["runs"] == "sql", "data already in a database: SQL runs (choose.csv rule 1)")


def t_gap_held():
    r = rf.climb("restock-until")
    ok(r["done"] is None and r["open"][0]["move"] == "hold gap" and "cannot judge" in r["open"][0]["unsure"],
       "'repeat until' is held as a post-freeze gap, not invented")


def t_tighten():
    R = rf.Refiner("late-orders")
    steps = [dict(name="a", word="count", args="xs"), dict(name="b", word="count", args="xs"),
             dict(name="spare", word="count", args="ys"), dict(name="answer", word="plus", args="a|b")]
    out = R.tighten(steps)
    ok([s["name"] for s in out] == ["a", "answer"] and out[-1]["args"] == "a|a", "merge same + drop unused")
    ok({"merge same", "drop unused"} <= set(moves_of(R.result(None))), "both moves logged")
    T = R.T
    name, scope = next((k for k, v in sorted(T.steps.items()) if len(v) == 2 and k[1] == "business/food pantry"))
    mine = [dict(name="x%d" % i, word=s["word"], args=s["args"]) for i, s in enumerate(T.steps[(name, scope)])]
    takes = T.programs[(name, scope)]["takes"].split("|")
    # rename step names inside args to the new names, keep inputs
    ren = {s["name"]: "x%d" % i for i, s in enumerate(T.steps[(name, scope)])}
    mine = [dict(m, args="|".join(ren.get(a, a) for a in m["args"].split("|"))) for m in mine]
    R2 = rf.Refiner("late-orders")
    R2.scope = scope
    ok(R2.twin(mine, takes) is not None, "a sketch equal to a program we have is found as its twin (%s)" % name)


def main():
    for name, f in sorted(globals().items()):
        if name.startswith("t_") and callable(f):
            f()
    print("%d checks, %d failed" % (COUNT[0], len(FAILS)))
    return 1 if FAILS else 0


class RefineChecks(unittest.TestCase):
    def test_all(self):
        self.assertEqual(main(), 0, FAILS)


if __name__ == "__main__":
    sys.exit(main())
