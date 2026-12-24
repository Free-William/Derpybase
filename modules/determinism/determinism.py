"""What AI work can be made deterministic: the ledger, as rows.

Will (2026-12-23): a big "what can we make deterministic" run against everything we have AIs
do, including hunting for "each has a gap" situations: places where every option (each model,
each tool, each engine) misses something different, so a combination or a deterministic check
covers what each one alone misses.

  rows/verdicts.csv   rows | core | ai, and why
  rows/kinds.csv      observed | memory | inferred (how sure each row is)
  rows/tasks.csv      one row per recurring AI task: verdict, the deterministic part, the AI edge
  rows/gaps.csv       "each has a gap" cases: options, what each misses, what closes it
  rows/wins.csv       candidate wins, scored saves x confidence / effort
  rows/runcheck.csv   which meaning categories (gaps C01-C20) a run on fixture rows could score (win W02)
  rows/blind.csv      every family's take side by side (P39): seals, counts, what each was strongest on
  rows/checks.csv     DT1-DT8, run by `check`

  python determinism.py check      DT1-DT8; exit 1 on any failure
  python determinism.py build      check, then draw LEDGER.md from the rows
  python determinism.py measure    re-run the measurable claims (Derpish target coverage) into out/measures.csv
  python determinism.py add "task" print an empty task row to fill in (P65)

Stdlib only. Change the rows, not the views.
"""
import csv
import io
import os
import subprocess
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
ROWS = os.path.join(HERE, "rows")
DOC = os.path.join(HERE, "LEDGER.md")
OUT = os.path.join(HERE, "out")
STAMP = "Drawn from modules/determinism/rows by determinism.py build. Change the rows and rerun; don't edit this file."

HEADS = {
    "verdicts.csv": ["verdict", "rank", "meaning", "why"],
    "kinds.csv": ["kind", "meaning"],
    "tasks.csv": ["id", "task", "who_now", "cadence", "verdict", "deterministic_part", "ai_edge", "why",
                  "have", "next", "evidence", "evidence_kind"],
    "gaps.csv": ["id", "situation", "options", "each_misses", "closer", "closer_kind", "status", "tasks",
                 "evidence", "evidence_kind"],
    "wins.csv": ["id", "win", "tasks", "gaps", "saves", "effort", "confidence", "who", "first_step"],
    "checks.csv": ["id", "says", "why"],
    "runcheck.csv": ["cat", "run_checkable", "why"],
    "blind.csv": ["take", "family", "box", "seal", "file", "tasks", "rows", "core", "ai", "gaps", "note"],
}
GAPS_SET = os.path.join(REPO, "modules", "terrain", "derpish-gaps", "asks", "fresh1", "rows", "elements.csv")
CLOSERS = {"check", "combine", "route"}
STATUSES = {"open", "partly", "closed"}


def read(name, rows_dir=ROWS):
    with open(os.path.join(rows_dir, name), newline="", encoding="utf-8") as f:
        r = csv.reader(f)
        head = next(r)
        return head, [dict(zip(head, row)) for row in r if row]


def load(rows_dir=ROWS):
    return {n: read(n, rows_dir) for n in HEADS}


def _ids(field):
    return [x for x in (field or "").split("|") if x]


def score(w):
    return int(w["saves"]) * int(w["confidence"]) / int(w["effort"])


def ranked(wins):
    return sorted(wins, key=lambda w: (-score(w), w["id"]))


def problems(data, repo=REPO, doc=DOC):
    out = []
    for name, want in HEADS.items():
        head, rows = data[name]
        if head != want:
            out.append(("DT1", "%s header is %s, want %s" % (name, head, want)))
        key = want[0]
        dup = [k for k, n in Counter(r[key] for r in rows).items() if n > 1]
        if dup:
            out.append(("DT1", "%s repeats %s" % (name, ", ".join(sorted(dup)))))
    verdicts = {r["verdict"] for r in data["verdicts.csv"][1]}
    kinds = {r["kind"] for r in data["kinds.csv"][1]}
    tasks = data["tasks.csv"][1]
    gaps = data["gaps.csv"][1]
    wins = data["wins.csv"][1]
    task_ids = {t["id"] for t in tasks}
    gap_ids = {g["id"] for g in gaps}
    for t in tasks:
        if t.get("verdict") not in verdicts:
            out.append(("DT2", "%s verdict %r is not in verdicts.csv" % (t["id"], t.get("verdict"))))
        if t.get("evidence_kind") not in kinds:
            out.append(("DT2", "%s evidence_kind %r is not in kinds.csv" % (t["id"], t.get("evidence_kind"))))
        edge = (t.get("ai_edge") or "").strip().lower()
        if t.get("verdict") == "rows" and edge != "none":
            out.append(("DT3", "%s is marked rows but still names an AI edge: %s" % (t["id"], t["ai_edge"])))
        if t.get("verdict") in ("core", "ai") and edge in ("", "none"):
            out.append(("DT3", "%s is marked %s but names no AI edge" % (t["id"], t["verdict"])))
        for p in _ids(t.get("have")):
            if not os.path.exists(os.path.join(repo, p)):
                out.append(("DT4", "%s says it has %s, which isn't in the repository" % (t["id"], p)))
        if t.get("evidence_kind") == "observed" and not (t.get("evidence") or "").strip():
            out.append(("DT8", "%s is observed but carries no evidence" % t["id"]))
    for g in gaps:
        for i in _ids(g.get("tasks")):
            if i not in task_ids:
                out.append(("DT5", "%s refers to task %s, which doesn't exist" % (g["id"], i)))
        if len(_ids(g.get("options"))) < 2:
            out.append(("DT6", "%s lists fewer than two options" % g["id"]))
        if g.get("closer_kind") not in CLOSERS:
            out.append(("DT6", "%s closer_kind %r is not check, combine or route" % (g["id"], g.get("closer_kind"))))
        if g.get("status") not in STATUSES:
            out.append(("DT6", "%s status %r is not open, partly or closed" % (g["id"], g.get("status"))))
        if g.get("evidence_kind") not in kinds:
            out.append(("DT2", "%s evidence_kind %r is not in kinds.csv" % (g["id"], g.get("evidence_kind"))))
    for w in wins:
        for i in _ids(w.get("tasks")):
            if i not in task_ids:
                out.append(("DT5", "%s refers to task %s, which doesn't exist" % (w["id"], i)))
        for i in _ids(w.get("gaps")):
            if i not in gap_ids:
                out.append(("DT5", "%s refers to gap %s, which doesn't exist" % (w["id"], i)))
        for k in ("saves", "effort", "confidence"):
            v = w.get(k, "")
            if not (v.isdigit() and 1 <= int(v) <= 5):
                out.append(("DT7", "%s %s is %r, want 1-5" % (w["id"], k, v)))
    if doc and not [p for p in out if p[0] == "DT7"]:
        if not os.path.exists(doc):
            out.append(("DT8", "LEDGER.md is missing; run build"))
        else:
            with open(doc, encoding="utf-8") as f:
                if f.read() != render(data):
                    out.append(("DT8", "LEDGER.md doesn't match the rows; run build"))
    return out


def _cell(s):
    return (s or "").replace("|", " / ").replace("\n", " ")


def render(data):
    tasks = data["tasks.csv"][1]
    gaps = data["gaps.csv"][1]
    wins = data["wins.csv"][1]
    order = {r["verdict"]: int(r["rank"]) for r in data["verdicts.csv"][1]}
    n = Counter(t["verdict"] for t in tasks)
    g = Counter(x["status"] for x in gaps)
    o = io.StringIO()
    p = lambda s="": o.write(s + "\n")
    p("# What AI work can be made deterministic")
    p()
    p("_%s_" % STAMP)
    p()
    p("%d recurring AI tasks: **%d rows** (no model needed), **%d core** (deterministic core, AI only at a named edge), "
      "**%d stay AI** (variety, judgment or voice is the point). %d \"each has a gap\" cases: %d open, %d partly closed, %d closed."
      % (len(tasks), n["rows"], n["core"], n["ai"], len(gaps), g["open"], g["partly"], g["closed"]))
    p()
    p("Evidence kinds: observed = checked in the repository in this run; memory = the team's working notes, not re-checked; "
      "inferred = reasoned, not measured.")
    p()
    p("## Every family's take, side by side")
    p()
    p("Codex and Antigravity answered the same question blind and sealed before reading this ledger; "
      "rows marked `blind` below came from them and are credited in their evidence.")
    p()
    p("| Family | Box | Tasks | rows / core / ai | Gaps | Seal | Strongest on |")
    p("|---|---|---|---|---|---|---|")
    for b in data["blind.csv"][1]:
        p("| %s | %s | %s | %s / %s / %s | %s | %s | %s |" % (b["family"], b["box"], b["tasks"], b["rows"], b["core"], b["ai"],
                                                       b["gaps"], (b["seal"][:12] + "...") if b["seal"] else "-", _cell(b["note"])))
    nb = sum(1 for t in tasks if t["evidence_kind"] == "blind") + sum(1 for x in gaps if x["evidence_kind"] == "blind")
    p()
    p("Synthesis: %d task and gap rows came only from the blind takes; others gained their evidence. "
      "Disagreements are kept in the evidence column (for example T04, where Codex DERPY keeps meaning judging AI)." % nb)
    p()
    p("## Biggest wins, ranked")
    p()
    p("Score = saves x confidence / effort (each 1-5).")
    p()
    p("| # | Win | Score | Tasks | Gaps | Who | First step |")
    p("|---|---|---|---|---|---|---|")
    for i, w in enumerate(ranked(wins), 1):
        p("| %d | %s (%s) | %.1f | %s | %s | %s | %s |" % (i, _cell(w["win"]), w["id"], score(w), _cell(w["tasks"]),
                                                     _cell(w["gaps"]) or "-", _cell(w["who"]), _cell(w["first_step"])))
    p()
    p("## \"Each has a gap\" cases")
    p()
    p("| Gap | Options | What each misses | What closes it | Kind | Status | Evidence |")
    p("|---|---|---|---|---|---|---|")
    for x in gaps:
        p("| %s %s | %s | %s | %s | %s | %s | %s (%s) |" % (x["id"], _cell(x["situation"]), _cell(x["options"]),
                                                       _cell(x["each_misses"]), _cell(x["closer"]), x["closer_kind"],
                                                       x["status"], _cell(x["evidence"]), x["evidence_kind"]))
    p()
    p("## Every task")
    p()
    for v in sorted(order, key=order.get):
        rows = [t for t in tasks if t["verdict"] == v]
        meaning = [r["meaning"] for r in data["verdicts.csv"][1] if r["verdict"] == v][0]
        p("### %s (%d)" % (v, len(rows)))
        p()
        p(meaning)
        p()
        p("| Task | Now | Deterministic part | AI edge | Why | Next | Evidence |")
        p("|---|---|---|---|---|---|---|")
        for t in rows:
            p("| %s %s | %s | %s | %s | %s | %s | %s (%s) |" % (t["id"], _cell(t["task"]), _cell(t["who_now"]),
                                                          _cell(t["deterministic_part"]), _cell(t["ai_edge"]), _cell(t["why"]),
                                                          _cell(t["next"]), _cell(t["evidence"]), t["evidence_kind"]))
        p()
    return o.getvalue()


def measure():
    """Re-run the claims we can measure. Today: Derpish target coverage (task T02, gap G02)."""
    r = subprocess.run([sys.executable, os.path.join(REPO, "modules", "derpish", "compile.py"), "coverage"],
                       capture_output=True, text=True, cwd=os.path.join(REPO, "modules", "derpish"), timeout=600)
    lines = [l.split(" | ") for l in r.stdout.splitlines() if " | " in l]
    total = len(lines)
    py = sum(1 for l in lines if len(l) > 2 and l[2] == "yes")
    sql = sum(1 for l in lines if len(l) > 3 and l[3] == "yes")
    blockers = Counter()
    for l in lines:
        if len(l) > 4 and l[3] != "yes" and "the word '" in l[4]:
            blockers[l[4].split("the word '")[1].split("'")[0]] += 1
    os.makedirs(OUT, exist_ok=True)
    rc = {r["cat"]: r["run_checkable"] for r in read("runcheck.csv")[1]}
    with open(GAPS_SET, newline="", encoding="utf-8") as f:
        els = list(csv.DictReader(f))
    share = Counter(rc.get(e["cat"], "unknown") for e in els)
    rows = [["measure", "value", "of", "source"],
            ["derpish_python", py, total, "compile.py coverage"],
            ["derpish_sql", sql, total, "compile.py coverage"]]
    rows += [["gaps_points_run_checkable:" + k, share[k], len(els), "derpish-gaps fresh1 elements x runcheck.csv"]
             for k in ("yes", "partly", "no", "unknown")]
    rows += [["sql_first_blocker:" + k, v, total - sql, "compile.py coverage"] for k, v in blockers.most_common()]
    with open(os.path.join(OUT, "measures.csv"), "w", newline="", encoding="utf-8") as f:
        csv.writer(f, lineterminator="\n").writerows(rows)
    return rows


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "check"
    data = load()
    if cmd == "build":
        bad = [p for p in problems(data, doc=None)]
        if bad:
            for p in bad:
                print("%s %s" % p)
            return 1
        with open(DOC, "w", encoding="utf-8") as f:
            f.write(render(data))
        print("LEDGER.md drawn from %d tasks, %d gaps, %d wins" % tuple(len(data[n][1]) for n in ("tasks.csv", "gaps.csv", "wins.csv")))
        return 0
    if cmd == "check":
        bad = problems(data)
        for p in bad:
            print("%s %s" % p)
        print("DT1-DT8: %s" % ("%d problem(s)" % len(bad) if bad else "all pass"))
        return 1 if bad else 0
    if cmd == "measure":
        for r in measure():
            print(",".join(str(x) for x in r))
        return 0
    if cmd == "add":
        task = argv[2] if len(argv) > 2 else ""
        nxt = "T%02d" % (max(int(t["id"][1:]) for t in data["tasks.csv"][1]) + 1)
        w = csv.writer(sys.stdout, lineterminator="\n")
        w.writerow([nxt, task, "", "", "rows|core|ai", "", "", "", "", "", "", "observed|memory|inferred"])
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
