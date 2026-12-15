# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Scenarios: business and game problems in Common Tongue, solved by exploring them (EXPERIMENT).

A scenario is rows: a start state, the moves you may make (each a Common Tongue program, with a test for when it is
allowed), a goal (a program that says yes or no) and, if it matters, a cost (a program that gives a number). Every
number in it is a context row at the scenario's scope, so "what if a box cost more?" is one row set lower down, and
the moves are written once.

Exploring means trying every move from every state, shortest plans first, and keeping all of it:

  - every plan that reaches the goal, best first (cheapest, then fewest moves), each explained in plain words;
  - the whole tree as rows: each state, the move that led there, and why a branch stopped (not allowed, seen
    before, too deep), so a person, a small model or the carry module can read how the answer was found;
  - the runners-up, ready to be kept as decision-fork options (fork rows), since a person may prefer one;
  - what-if: the same scenario with one row changed, and whether the best plan changes.

  python scenarios.py explore "saturday at the pantry"
  python scenarios.py whatif "saturday at the pantry" "families per hour" 20
  python scenarios.py tree "measure the rain" --csv
"""
import argparse
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common_tongue as ct  # noqa: E402


def scenarios(T):
    return {r["scenario"]: r for r in ct._csv("scenarios.csv", T.rows)}


def moves(T, name):
    return [r for r in ct._csv("moves.csv", T.rows) if r["scenario"] == name]


def start_state(T, sc):
    state = {}
    for part in sc["start"].split("|"):
        k, v = part.split("=", 1)
        if v.startswith("@"):
            state[k] = ct.ctx_value(T.ctx(v[1:], sc["scope"]))
        else:
            state[k] = int(v) if v.lstrip("-").isdigit() else v
    return state


def _key(state):
    return tuple(sorted(state.items()))


def explore(T, name, depth=8, keep=5):
    """Breadth-first over moves, so the first plan found at each length is a shortest one. Returns the plans that
    reach the goal (best first) and the tree as rows."""
    sc = scenarios(T)[name]
    scope = sc["scope"]
    ms = moves(T, name)
    start = start_state(T, sc)
    cost = (lambda s: ct.run(T, sc["cost"], scope, {"state": s})) if sc["cost"] else (lambda s: 0)
    goal = lambda s: ct.run(T, sc["goal"], scope, {"state": s})
    tree = [{"node": 0, "parent": "", "move": "", "depth": 0, "state": dict(start), "stop": "", "goal": goal(start)}]
    seen = {_key(start): 0}
    frontier = [(0, [])]
    plans = []
    if tree[0]["goal"]:
        plans.append({"moves": [], "state": start, "cost": cost(start)})
    for d in range(1, depth + 1):
        nxt = []
        for node, path in frontier:
            here = tree[node]["state"]
            if tree[node]["goal"]:
                continue   # a plan that already reached the goal isn't taken further
            for m in ms:
                row = {"node": len(tree), "parent": node, "move": m["move"], "depth": d, "state": None, "stop": "", "goal": False}
                if m["allowed"] and not ct.run(T, m["allowed"], scope, {"state": here}):
                    row["stop"] = "not allowed"
                    tree.append(row)
                    continue
                after = ct.run(T, m["move"], scope, {"state": here})
                row["state"] = after
                if _key(after) in seen:
                    row["stop"] = "seen before (node %d)" % seen[_key(after)]
                    tree.append(row)
                    continue
                seen[_key(after)] = row["node"]
                row["goal"] = bool(goal(after))
                tree.append(row)
                if row["goal"]:
                    plans.append({"moves": path + [m["move"]], "state": after, "cost": cost(after)})
                nxt.append((row["node"], path + [m["move"]]))
        frontier = nxt
        if not frontier:
            break
    for node, _ in frontier:
        if not tree[node]["goal"]:
            tree[node]["stop"] = "too deep"
    plans.sort(key=lambda p: (p["cost"], len(p["moves"]), p["moves"]))
    return {"scenario": name, "scope": scope, "start": start, "plans": distinct(plans)[:keep], "found": len(plans), "tree": tree}


def distinct(plans):
    """Different choices only: the same moves in another order are one choice, and a plan that does everything
    another plan does plus more (a wasted move) is dropped, because it can't be the better pick."""
    from collections import Counter
    kept, bags = [], []
    for p in plans:
        bag = Counter(p["moves"])
        if any(b == bag or all(bag[k] >= v for k, v in b.items()) for b in bags):
            continue
        kept.append(p)
        bags.append(bag)
    return kept


def say_plan(T, name, plan, start):
    """A plan in plain words: each move as the scenario says it, and what it changed."""
    ms = {m["move"]: m for m in moves(T, name)}
    sc = scenarios(T)[name]
    lines, state = [], dict(start)
    for i, mv in enumerate(plan["moves"], 1):
        after = ct.run(T, mv, sc["scope"], {"state": state})
        changed = ", ".join("%s %s to %s" % (k, state[k], after[k]) for k in after if after[k] != state.get(k))
        lines.append("%d. %s (%s)." % (i, ms[mv]["says"][0].upper() + ms[mv]["says"][1:], changed or "nothing changes"))
        state = after
    tail = "That reaches the goal"
    if sc["cost"]:
        tail += ", and %s is %s" % (sc["cost"], plan["cost"])
    return "\n".join(lines + [tail + "."])


def what_if(T, name, key, value, depth=8):
    """The best plan with one context row set differently at the scenario's scope, beside the best plan now."""
    sc = scenarios(T)[name]
    before = explore(T, name, depth)
    U = ct.Tongue(T.rows)
    old = U.ctx(key, sc["scope"])
    if old is None:
        raise KeyError("no %r set at %s or above" % (key, sc["scope"]))
    U.context[(sc["scope"], key)] = dict(old, scope=sc["scope"], value=str(value), source="what if")
    after = explore(U, name, depth)
    b = before["plans"][0] if before["plans"] else None
    a = after["plans"][0] if after["plans"] else None
    same = (b and a and b["moves"] == a["moves"])
    return {"key": key, "was": old["value"], "now": str(value), "before": b, "after": a, "changes": not same, "T": U}


def fork_rows(result, at, by):
    """The plans as decision-fork rows (modules/forks log shape): the best chosen, the rest saved as options, so a
    person can pick another one later."""
    d = "fork:scenario-" + result["scenario"].replace(" ", "-")
    rows = [(at, by, d, "ask", "Which plan for: %s?" % result["scenario"]), (at, by, d, "stakes", "reversible")]
    for i, p in enumerate(result["plans"]):
        o = "%s/plan-%d" % (d, i + 1)
        rows += [(at, by, o, "label", " then ".join(p["moves"]) or "do nothing"), (at, by, o, "depth", "tried"),
                 (at, by, o, "result", "cost %s, %d moves" % (p["cost"], len(p["moves"])))]
    if result["plans"]:
        rows.append((at, by, d, "chose", "plan-1"))
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("explore"); e.add_argument("scenario"); e.add_argument("--depth", type=int, default=8)
    w = sub.add_parser("whatif"); w.add_argument("scenario"); w.add_argument("key"); w.add_argument("value")
    t = sub.add_parser("tree"); t.add_argument("scenario"); t.add_argument("--csv", action="store_true")
    sub.add_parser("list")
    a = ap.parse_args(argv)
    T = ct.Tongue()
    if a.cmd == "list":
        for n, r in scenarios(T).items():
            print("%-26s %-8s %s" % (n, r["kind"], r["says"]))
    elif a.cmd == "explore":
        r = explore(T, a.scenario, a.depth)
        print("%s: %d plans reach the goal within %d moves; %d states tried.\n" % (a.scenario, r["found"], a.depth, len(r["tree"])))
        for i, p in enumerate(r["plans"], 1):
            print("Plan %d:\n%s\n" % (i, say_plan(T, a.scenario, p, r["start"])))
    elif a.cmd == "whatif":
        r = what_if(T, a.scenario, a.key, int(a.value) if a.value.lstrip("-").isdigit() else a.value)
        print("What if %s were %s instead of %s?" % (a.key, r["now"], r["was"]))
        if not r["changes"]:
            print("The best plan stays the same.")
        else:
            start = start_state(r["T"], scenarios(r["T"])[a.scenario])
            print("The best plan changes. Now:\n%s" % (say_plan(r["T"], a.scenario, r["after"], start) if r["after"] else "no plan reaches the goal"))
    elif a.cmd == "tree":
        r = explore(T, a.scenario)
        w = csv.writer(sys.stdout, lineterminator="\n")
        w.writerow(["node", "parent", "depth", "move", "state", "goal", "stop"])
        for n in r["tree"]:
            w.writerow([n["node"], n["parent"], n["depth"], n["move"],
                        "" if n["state"] is None else "|".join("%s=%s" % kv for kv in sorted(n["state"].items())),
                        "yes" if n["goal"] else "", n["stop"]])
    return 0


if __name__ == "__main__":
    sys.exit(main())
