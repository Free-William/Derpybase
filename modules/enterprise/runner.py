# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Row-driven process step runner for modules/enterprise.

Steps live in rows/steps.csv (task_kind, step, order, does, can_do, done_by, tool, check, known_bad).
- A tool or agent step calls its registered `module:function` from an explicit TOOLS allowlist (never arbitrary imports).
- A person step stops execution and writes a waiting row (`close_step:<run_id>:<step>`) to the kernel store; `resume()`
  completes that person step and continues the pipeline.
- Swapping a step between `person` and `tool` is a one-row change (in steps.csv or rows/handoffs.csv), subject to
  `can_do` (`person`, `tool`, `agent`, `any`, or pipe-separated combinations). Illegal handoffs are refused.
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(HERE, "rows")
sys.path.insert(0, os.path.join(HERE, "..", "..", "kernel"))
import derpybase_mini as k  # noqa: E402

VALID_ACTORS = ("person", "tool", "agent")


def read_csv(name, rows_dir=None):
    path = os.path.join(rows_dir or ROWS, name)
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _allowed_actors(can_do):
    tokens = [t.strip() for t in (can_do or "").split("|") if t.strip()]
    if not tokens:
        raise ValueError("can_do is empty")
    if "any" in tokens:
        return set(VALID_ACTORS)
    bad = [t for t in tokens if t not in VALID_ACTORS]
    if bad:
        raise ValueError("unknown can_do actor(s): %s" % ", ".join(bad))
    return set(tokens)


def plan(task_kind, rows_dir=None, handoffs=None, steps_rows=None):
    """Load and validate ordered steps for `task_kind`, applying any handoff overrides."""
    raw = steps_rows if steps_rows is not None else read_csv("steps.csv", rows_dir)
    steps = sorted((dict(s) for s in raw if s["task_kind"] == task_kind), key=lambda s: int(s["order"]))
    if not steps:
        raise ValueError("no steps for task_kind %r" % task_kind)
    for s in steps:
        allowed = _allowed_actors(s["can_do"])
        if s["done_by"] not in allowed:
            raise ValueError("%s.%s default done_by=%s not in can_do=%s" % (task_kind, s["step"], s["done_by"], s["can_do"]))
    moves = handoffs if handoffs is not None else read_csv("handoffs.csv", rows_dir)
    for h in moves:
        if h.get("task_kind") != task_kind:
            continue
        hits = [s for s in steps if s["step"] == h.get("step")]
        if not hits:
            raise ValueError("handoff names unknown step %r for %s" % (h.get("step"), task_kind))
        s = hits[0]
        allowed = _allowed_actors(s["can_do"])
        if h.get("done_by") not in allowed:
            raise ValueError("%s.%s can_do=%s refuses handoff to %s" % (task_kind, s["step"], s["can_do"], h.get("done_by")))
        s["done_by"] = h["done_by"]
        s["handed_by"] = h.get("why", "")
    for s in steps:
        if s["done_by"] in ("tool", "agent") and not (s.get("tool") or "").strip():
            raise ValueError("%s.%s done_by=%s requires a registered tool" % (task_kind, s["step"], s["done_by"]))
    return steps


def _record_step_row(conn, run_id, step_row, status, detail, at, decided_by=None):
    if conn is None:
        return None
    ent = "close_step:%s:%s" % (run_id, step_row["step"])
    batch = "step-%s-%s-%s" % (run_id, step_row["step"], status)
    rows = [
        {"entity": ent, "attr": "close_step.task_kind", "value": step_row["task_kind"]},
        {"entity": ent, "attr": "close_step.step", "value": step_row["step"]},
        {"entity": ent, "attr": "close_step.status", "value": status},
        {"entity": ent, "attr": "close_step.done_by", "value": step_row["done_by"]},
        {"entity": ent, "attr": "close_step.detail", "value": detail},
    ]
    if decided_by:
        rows.append({"entity": ent, "attr": "close_step.decided_by", "value": decided_by})
    staged = [{"source_row": "%s-%d" % (batch, i), "entity": r["entity"], "attr": r["attr"], "value": r["value"],
               "source": decided_by or step_row["tool"] or "runner", "origin": "observed"} for i, r in enumerate(rows)]
    k.stage(conn, batch, staged)
    k.admit(conn, batch, at, policy={"name": "enterprise-step-v1", "auto_approve": ("observed",)})
    k._receipts(conn, "step:%s:%s:%s" % (run_id, step_row["step"], status),
                [(step_row["step"], step_row["tool"] or "person", "", step_row["check"],
                  "pass" if status == "done" else status, "%s (%s)" % (detail, step_row["done_by"]))])
    conn.commit()
    return ent


def run(state, tools, conn=None, at="2026-11-10T09:00Z"):
    """Execute steps from state['next'] until a person step, a failure, or completion."""
    steps, ctx = state["steps"], state["ctx"]
    run_id = state.setdefault("run_id", "close")
    while state["next"] < len(steps):
        s = steps[state["next"]]
        if s["done_by"] == "person":
            ent = _record_step_row(conn, run_id, s, "waiting", "waiting on person: %s" % s["does"], at)
            state.update(status="waiting", waiting_on=s["step"], waiting_entity=ent)
            return state
        tool_name = s["tool"]
        fn = tools.get(tool_name)
        if fn is None:
            why = "tool %r is not registered in TOOLS" % tool_name
            _record_step_row(conn, run_id, s, "failed", why, at)
            state.update(status="failed", failed_at=s["step"], why=why)
            return state
        ok, detail = fn(ctx)
        status = "done" if ok else "failed"
        _record_step_row(conn, run_id, s, status, detail, at)
        state.setdefault("log", []).append((s["step"], s["done_by"], ok, detail))
        if not ok:
            state.update(status="failed", failed_at=s["step"], why=detail)
            return state
        state["next"] += 1
    state.update(status="done", waiting_on=None, waiting_entity=None)
    return state


def resume(state, tools, conn=None, at="2026-11-10T10:00Z", decided_by="user:clara_gear", person_fn=None, **decision):
    """Complete the waiting person step and continue running remaining steps."""
    if state.get("status") != "waiting":
        raise ValueError("cannot resume: run status is %r, not 'waiting'" % state.get("status"))
    s = state["steps"][state["next"]]
    if s["done_by"] != "person":
        raise ValueError("cannot resume: current step %r is done_by=%r" % (s["step"], s["done_by"]))
    if state.get("ctx") is not None and at and (not state["ctx"].get("at") or at > state["ctx"]["at"]):
        state["ctx"]["at"] = at
    if person_fn is not None:
        ok, detail = person_fn(state["ctx"], **decision)
    elif decision.get("run_tool") and s.get("tool") and s["tool"] in tools:
        # Person runs the step interactively using the same workbench function and signs off.
        ok, detail = tools[s["tool"]](state["ctx"])
        detail = "%s (completed by %s)" % (detail, decided_by)
    else:
        ok = bool(decision.get("ok"))
        detail = decision.get("detail") or ("approved by %s" % decided_by if ok else "rejected by %s" % decided_by)
    status = "done" if ok else "failed"
    _record_step_row(conn, state["run_id"], s, status, detail, at, decided_by=decided_by)
    state.setdefault("log", []).append((s["step"], "person", ok, detail))
    if not ok:
        state.update(status="failed", failed_at=s["step"], why=detail)
        return state
    state["next"] += 1
    return run(state, tools, conn=conn, at=at)
