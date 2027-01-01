# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Adaptable tasks: a task is its step rows (rows/steps.csv), and who does each step is a row too.

Each step names what it does, who can do it (can_do: person, tool, agent, or several), who does it by default
(done_by), the registered tool that does it, the check it must pass and a known-bad case. rows/handoffs.csv moves a
step to someone else (a person's step to a tool, or back) with one row, and the runner refuses a handoff to anyone
the step's can_do leaves out. A tool or agent step runs its tool; a person step stops the run as a waiting row until
resume() is called with the person's decision. Every step writes a receipt, and the run stops at the first failed
step, named.
"""
import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(HERE, "rows")


def _csv(name, rows_dir=None):
    path = os.path.join(rows_dir or ROWS, name)
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def plan(task_kind, rows_dir=None, handoffs=None):
    """The task's steps in order, each with who does it now. A handoff to someone can_do doesn't allow is refused."""
    all_rows = _csv("steps.csv", rows_dir)
    all_kinds = {s["task_kind"] for s in all_rows}
    steps = sorted((dict(s) for s in all_rows if s["task_kind"] == task_kind), key=lambda s: int(s["order"]))
    if not steps:
        raise ValueError("no steps for task kind %r" % task_kind)
    moves = handoffs if handoffs is not None else _csv("handoffs.csv", rows_dir)
    seen_moves = set()
    for h in moves:
        # C112 F05: mirror close.py ENT-04 — refuse unknown task_kind typos and duplicate handoffs for one step
        if h.get("task_kind") not in all_kinds:
            raise ValueError("handoff names unknown task kind %r" % (h.get("task_kind"),))
        key = (h["task_kind"], h["step"])
        if key in seen_moves:
            raise ValueError("more than one handoff for %s.%s" % key)
        seen_moves.add(key)
        if h["task_kind"] != task_kind:
            continue
        hits = [s for s in steps if s["step"] == h["step"]]
        if not hits:
            raise ValueError("handoff names step %r, which %s doesn't have" % (h["step"], task_kind))
        s = hits[0]
        if h["done_by"] not in s["can_do"].split("|"):
            raise ValueError("%s.%s can be done by %s, not %s" % (task_kind, s["step"], s["can_do"], h["done_by"]))
        s["done_by"], s["handed_by"] = h["done_by"], h.get("why", "")
    for s in steps:
        if s["done_by"] in ("tool", "agent") and not s["tool"]:
            raise ValueError("%s.%s is done by %s but names no tool" % (task_kind, s["step"], s["done_by"]))
    return steps


def run(state, tools, receipt):
    """Run steps from state['next'] until a person step, a failure or the end. `receipt(step, result, detail)`
    records each step. Returns the state with 'status' done, waiting (with 'waiting_on') or failed (with 'failed_at')."""
    steps, ctx = state["steps"], state["ctx"]
    while state["next"] < len(steps):
        s = steps[state["next"]]
        if s["done_by"] == "person":
            state.update(status="waiting", waiting_on=s["step"])
            receipt(s, "waiting", "waiting on a person: %s" % s["does"])
            return state
        fn = tools.get(s["tool"])
        if fn is None:
            state.update(status="failed", failed_at=s["step"], why="tool %s isn't registered" % s["tool"])
            receipt(s, "fail", state["why"])
            return state
        ok, detail = fn(ctx)
        receipt(s, "pass" if ok else "fail", detail)
        state.setdefault("log", []).append((s["step"], s["done_by"], ok, detail))
        if not ok:
            state.update(status="failed", failed_at=s["step"], why=detail)
            return state
        state["next"] += 1
    state.update(status="done", waiting_on=None)
    return state


def resume(state, tools, receipt, person_fn=None, **decision):
    """Finish the person step the run waits on, then carry on. person_fn does what the person decided (an approval,
    a rejection); with none, the person's step counts as done when decision['ok'] is true."""
    s = state["steps"][state["next"]]
    if state.get("status") != "waiting" or s["done_by"] != "person":
        raise ValueError("the run isn't waiting on a person")
    if person_fn:
        ok, detail = person_fn(state["ctx"], **decision)
    else:
        ok, detail = bool(decision.get("ok")), decision.get("detail", "done by a person")
        if ok and s["tool"]:
            # a tool step handed to a person: the person vouches, and the step's own check still runs and still fills
            # what later steps need, so a handoff can add a pair of eyes but never skip a check (break-it DSAR-04)
            fn = tools.get(s["tool"])
            if fn is None:
                ok, detail = False, "tool %s isn't registered" % s["tool"]
            else:
                checked, why = fn(state["ctx"])
                ok, detail = checked, "%s; check: %s" % (detail, why)
    receipt(s, "pass" if ok else "fail", detail)
    state.setdefault("log", []).append((s["step"], "person", ok, detail))
    if not ok:
        state.update(status="failed", failed_at=s["step"], why=detail)
        return state
    state["next"] += 1
    return run(state, tools, receipt)
