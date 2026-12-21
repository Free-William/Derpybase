# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Dead-ends: every way a branch stopped, as rows, and what agreement across families says about it.

A dead-end is one row: a branch (a fork option, a terrain node, a CI job, a kind of task), what stopped it (a cause),
and which model family saw it. One model once is a witness, not a verdict: it may be the branch or that model's quirk,
so it is a reopen candidate. Families agreeing on their own is the strong signal: the branch really is dead, or, for
a safety stop, a bigger rule worth telling our human about (P56). A cause that is ours (harness, setting) says the
branch may be fine. The calls are rows too (rows/signals.csv, first match wins); code only counts and draws.

  python modules/deadends/deadends.py build     run the checks, write views/calls.csv, DEADENDS.md and index.html
  python modules/deadends/deadends.py check     the checks only (exit 1 on an error)
  python modules/deadends/deadends.py reopen    the reopen candidates, for the hunt in modules/pruned
  python modules/deadends/deadends.py seal "note"   seal deadends.csv as it stands (it is append-only)

Stdlib only. Change the rows, not the views.
"""
import csv
import datetime
import hashlib
import io
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "semantic-layer", "ux", "pagekit"))
import pagekit  # noqa: E402  the one way to fill a page
FEEL = os.path.join(REPO, "semantic-layer", "ux", "feel")

ROWS = os.path.join(HERE, "rows")
PAGE_TEMPLATE = os.path.join(HERE, "page.html")
PAGE = os.path.join(HERE, "index.html")
DOC = os.path.join(HERE, "DEADENDS.md")
CALLS = os.path.join(HERE, "views", "calls.csv")
FORKS_LOG = os.path.join(REPO, "modules", "forks", "rows", "log.csv")
TERRAIN_NODES = os.path.join(REPO, "modules", "terrain", "rows", "nodes.csv")
STAMP = "Drawn from modules/deadends/rows by deadends.py build. Change the rows and rerun; don't edit this file."

COLUMNS = {
    "deadends": ["at", "branch", "cause", "family", "model", "run", "independent", "source", "says", "evidence", "by"],
    "causes": ["cause", "fault", "says"],
    "faults": ["fault", "says"],
    "families": ["family", "who", "counts_for_agreement", "says"],
    "refs": ["prefix", "source", "parent", "says"],
    "signals": ["order", "call", "cause", "fault", "family", "families_at_least", "runs_at_least", "revived", "all_rows",
                "same", "rows", "color", "mark", "means", "next"],
    "checks": ["id", "severity", "says", "why"],
    "seals": ["rows", "sha256", "sealed_at", "note"],
}
REOPEN = ("not-the-branch", "one-witness", "stubborn")
STALE_DAYS = 14


def rd(path):
    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def load(rows=None, forks_log=FORKS_LOG, terrain_nodes=TERRAIN_NODES):
    rows = rows or ROWS
    data = {}
    for name, cols in COLUMNS.items():
        with open(os.path.join(rows, name + ".csv"), encoding="utf-8", newline="") as fh:
            head = next(csv.reader(fh))
        if head != cols:
            raise SystemExit(f"deadends: {name}.csv columns are {head}, expected {cols}")
        data[name] = rd(os.path.join(rows, name + ".csv"))
    data["_rows"] = rows
    # The trees the dead-ends hang on: the forks log (folded to what we draw) and the terrain nodes.
    forks = {}
    for r in rd(forks_log):
        item = r["item"]
        if not item.startswith("fork:"):
            continue
        forks.setdefault(item, {})[r["attr"]] = r["value"]  # last value wins, as the log reads
    data["forks"] = forks
    data["terrain"] = {r["id"]: r for r in rd(terrain_nodes)}
    return data


# ------------------------------------------------------------------ branches and their place in a tree
def parent_of(ref, data):
    """The parent ref of a branch ref, or None at a root. Unknown refs raise KeyError."""
    prefix, _, rest = ref.partition(":")
    rule = {r["prefix"]: r["parent"] for r in data["refs"]}.get(prefix)
    if rule is None or not rest:
        raise KeyError(ref)
    if rule == "fork-option":
        if "/" in rest:
            return "fork:" + rest.split("/")[0]
        return "fork"
    if rule == "terrain-node":
        node = data["terrain"][rest]
        return f"terrain:{node['parent']}" if node["parent"] else f"terrain-tree:{node['tree']}"
    if rule == "path":
        return f"{prefix}:{rest.rsplit('/', 1)[0]}" if "/" in rest else prefix
    raise KeyError(ref)


def resolves(ref, data):
    prefix, _, rest = ref.partition(":")
    try:
        parent_of(ref, data)
    except KeyError:
        return False
    if prefix == "fork":
        return "/" in rest and ref in data["forks"]
    return True


def label_of(ref, data):
    if ref in data["forks"]:
        f = data["forks"][ref]
        return f.get("label") or f.get("ask") or ref
    if ref.startswith("terrain:") and ref[8:] in data["terrain"]:
        return data["terrain"][ref[8:]]["ask"]
    if ref.startswith("terrain-tree:"):
        return f"Terrain tree: {ref.split(':', 1)[1]}"
    return {"fork": "Decision forks", "ci": "CI jobs", "task": "Kinds of work handed to models"}.get(ref, ref.split(":")[-1].split("/")[-1])


# ------------------------------------------------------------------ calls: what the dead-ends on a branch add up to
def _days(at):
    return datetime.date.fromisoformat(at[:10])


def fits(want, got):
    """A signal column is any, one value, or several separated by |."""
    return want == "any" or got in want.split("|")


def ordered(rows):
    """Rows in the order they happened: by run time (ISO text sorts), ties in the log's order."""
    return [r for _, r in sorted(enumerate(rows), key=lambda x: (x[1]["at"], x[0]))]


def call_for(rows, data):
    """The signal row that fits a branch's dead-end rows, with the counts it used.

    Rows count in the order they happened, not the order they were written down (C61): a late report of an old
    failure is history behind a newer pass. Only what happened since the last independent pass counts, except a
    safety stop, which stays until a person revives the branch (P56). A dependent row (it saw another model's answer
    first) never counts as a witness: signals read independent rows only, unless their `rows` column says otherwise
    (parked reads any row; dependent-only fires only when no independent row is left)."""
    fault = {r["cause"]: r["fault"] for r in data["causes"]}
    counts = {r["family"]: r["counts_for_agreement"] == "yes" for r in data["families"]}
    rows = [dict(r, run=r["run"].strip()) for r in ordered(rows)]  # "r1" and " r1 " are one run (C61)
    passes = [i for i, r in enumerate(rows) if r["cause"] == "revived" and r["independent"] == "yes"]
    human = [i for i, r in enumerate(rows)
             if r["cause"] == "revived" and r["family"] == "human" and r["independent"] == "yes"]  # C61: a relayed pass clears nothing
    cut = passes[-1] + 1 if passes else 0
    since = rows[cut:]
    stops = [r for i, r in enumerate(rows[:cut]) if r["cause"] == "safety-stop" and (not human or i > human[-1])]
    live = stops + [r for r in since if r["cause"] != "revived"]
    if not passes and not live:
        live = rows  # only dependent traces of a pass: let dependent-only name it
    revived = bool(passes) and not live
    indep = [r for r in live if r["independent"] == "yes"]
    pick = {"independent": indep, "any": live, "dependent": [] if indep else live}
    for s in sorted(data["signals"], key=lambda s: int(s["order"])):
        if s["revived"] != ("yes" if revived else "no"):
            continue
        if revived:
            return s, [], 0
        pool = pick[s["rows"] or "independent"]
        hit = [r for r in pool
               if fits(s["cause"], r["cause"]) and fits(s["fault"], fault.get(r["cause"])) and fits(s["family"], r["family"])]
        if s["all_rows"] == "yes" and len(hit) < len(pool):
            continue  # e.g. not-the-branch: one harness row must not outvote a witness against the branch itself
        if s["same"]:
            # e.g. stubborn: several runs must be the same failure (one family, one cause), not different ones lumped
            # together (C61). Take the group with the most runs.
            keys = s["same"].split("+")
            groups = {}
            for r in hit:
                groups.setdefault(tuple(r[k] for k in keys), []).append(r)
            hit = max(groups.values(), key=lambda g: len({r["run"] for r in g}), default=[])
        fams = {r["family"] for r in hit if (r["independent"] == "yes" or s["rows"] == "any") and counts.get(r["family"])}
        runs = {r["run"] for r in hit}
        if hit and len(fams) >= int(s["families_at_least"]) and len(runs) >= int(s["runs_at_least"]):
            return s, sorted(fams), len(runs)
    return None, [], 0


def calls(data):
    by = {}
    for r in data["deadends"]:
        by.setdefault(r["branch"], []).append(r)
    out = []
    for ref, rows in by.items():
        s, fams, runs = call_for(rows, data)
        out.append({"branch": ref, "call": s["call"] if s else "", "families": "|".join(fams), "runs": runs,
                    "causes": "|".join(sorted({r["cause"] for r in rows})), "last": max(r["at"] for r in rows),
                    "means": s["means"] if s else "", "next": s["next"] if s else ""})
    return sorted(out, key=lambda c: c["branch"])


# ------------------------------------------------------------------ checks
def prefix_sha(path, n):
    with open(path, "rb") as fh:
        lines = fh.read().split(b"\n")
    return hashlib.sha256(b"\n".join(lines[:n + 1]) + b"\n").hexdigest()


def check(data, today=None):
    """Return a list of (check id, severity, message)."""
    sev = {c["id"]: c["severity"] for c in data["checks"]}
    bad = []

    def flag(cid, msg):
        bad.append((cid, sev[cid], msg))

    causes = {r["cause"] for r in data["causes"]}
    fams = {r["family"] for r in data["families"]}
    for i, r in enumerate(data["deadends"], 2):
        where = f"deadends.csv line {i} ({r['branch']})"
        if r["cause"] not in causes:
            flag("DE1", f"{where}: cause '{r['cause']}' is not in causes.csv")
        if r["family"] not in fams:
            flag("DE2", f"{where}: family '{r['family']}' is not in families.csv")
        if not resolves(r["branch"], data):
            flag("DE3", f"{where}: the branch does not resolve")
        if not r["says"].strip() or not r["evidence"].strip() or not r["run"].strip():
            flag("DE4", f"{where}: needs words, evidence and a run id")
        if r["independent"] not in ("yes", "no"):
            flag("DE6", f"{where}: independent must be yes or no, not '{r['independent']}'")
        elif r["independent"] == "no" and not r["source"].strip():
            flag("DE6", f"{where}: not independent, so name the run it came from")
        elif r["independent"] == "yes" and r["source"].strip():
            flag("DE6", f"{where}: independent rows have no source; if it saw another run, it is not independent")
    path = os.path.join(data["_rows"], "deadends.csv")
    for s in data["seals"]:
        n = int(s["rows"])
        if n > len(data["deadends"]) or prefix_sha(path, n) != s["sha256"]:
            flag("DE5", f"the first {n} rows of deadends.csv no longer match their seal ({s['sealed_at']})")
    today = today or datetime.date.today()
    # The retry clock runs from the latest independent failure by run date: a backfilled old row or a fresh dependent
    # trace does not restart it (C61).
    last_failure = {}
    for r in data["deadends"]:
        if r["cause"] != "revived" and r["independent"] == "yes":
            last_failure[r["branch"]] = max(last_failure.get(r["branch"], r["at"]), r["at"])
    for c in calls(data):
        if c["call"] == "to-human":
            flag("DE7", f"{c['branch']}: families {c['families']} stopped it on their own; tell our human (P56)")
        if c["call"] in REOPEN and c["branch"] in last_failure:
            last = last_failure[c["branch"]]
            if (today - _days(last)).days <= STALE_DAYS:
                continue
            flag("DE8", f"{c['branch']}: a reopen candidate ({c['call']}) last failed on {last}")
    latest = {}
    for i, r in enumerate(data["deadends"], 2):
        b, day = r["branch"], r["at"]
        if b in latest and day < latest[b]:
            flag("DE9", f"deadends.csv line {i} ({b}): dated {day}, written after a row dated {latest[b]}; "
                        "calls go by date, so say in the row why it came late")
        latest[b] = max(latest.get(b, day), day)
    return bad


# ------------------------------------------------------------------ the tree drawn from the rows
def tree(data):
    """Nodes for the page: each dead-end branch, its ancestors up to a root, and the siblings that give it context
    (a decision's other options, so the option that lived shows beside the ones that died)."""
    call = {c["branch"]: c for c in calls(data)}
    nodes = {}

    def add(ref):
        if ref in nodes:
            return
        try:
            parent = parent_of(ref, data)
        except KeyError:
            parent = None
        nodes[ref] = {"id": ref, "parent": parent, "label": label_of(ref, data)}
        if parent:
            add(parent)

    for ref in call:
        if resolves(ref, data):
            add(ref)
    for ref in [n for n in nodes if n.startswith("fork:") and "/" not in n]:
        for item in data["forks"]:
            if item.startswith(ref + "/"):
                add(item)
    for n in nodes.values():
        f = data["forks"].get(n["id"], {})
        if f.get("verdict"):
            n["verdict"] = f["verdict"]
        if n["id"] in call:
            n.update({k: call[n["id"]][k] for k in ("call", "families", "runs", "causes", "means", "next")})
            n["rows"] = [r for r in data["deadends"] if r["branch"] == n["id"]]
    return sorted(nodes.values(), key=lambda n: n["id"])


# ------------------------------------------------------------------ views
def draw_calls(data):
    buf = io.StringIO()
    cols = ["branch", "call", "families", "runs", "causes", "last", "next"]
    w = csv.DictWriter(buf, cols, extrasaction="ignore", lineterminator="\n")
    w.writeheader()
    w.writerows(calls(data))
    return buf.getvalue()


def draw_doc(data):
    cs = calls(data)
    n = Counter(c["call"] for c in cs)
    out = ["# Dead-ends", "", f"<!-- {STAMP} -->", "",
           "Every way a branch stopped, as rows (rows/deadends.csv), and what agreement across model families says "
           "about it. One model once is a witness, not a verdict. Families agreeing on their own is the strong signal.",
           "",
           f"{len(data['deadends'])} dead-end rows on {len(cs)} branches: "
           + ", ".join(f"{k} {v}" for k, v in sorted(n.items())) + ".", "",
           "## How a branch is called", "", "First row that fits wins (rows/signals.csv).", "",
           "| # | call | cause | fault | family | families | runs | same | rows | means | next |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in sorted(data["signals"], key=lambda s: int(s["order"])):
        out.append(f"| {s['order']} | {s['call']} | {s['cause']} | {s['fault']} | {s['family']} | "
                   f"{s['families_at_least']}+ | {s['runs_at_least']}+ | {s['same'] or '-'} | {s['rows']} | {s['means']} | {s['next']} |")
    out += ["", "## Branches", "", "| branch | call | families | runs | causes | next |", "|---|---|---|---|---|---|"]
    for c in cs:
        out.append(f"| `{c['branch']}` | {c['call']} | {c['families'].replace('|', ', ')} | {c['runs']} | "
                   f"{c['causes'].replace('|', ', ')} | {c['next']} |")
    out += ["", "## Causes", "", "| cause | fault | says |", "|---|---|---|"]
    out += [f"| {r['cause']} | {r['fault']} | {r['says']} |" for r in data["causes"]]
    return "\n".join(out) + "\n"


def draw_page(data):
    with open(PAGE_TEMPLATE, encoding="utf-8") as fh:
        tpl = fh.read()
    read = lambda n: open(os.path.join(FEEL, n), encoding="utf-8").read()  # noqa: E731
    rows = {"nodes": tree(data), "signals": data["signals"], "causes": data["causes"], "families": data["families"]}
    return pagekit.fill(tpl, {"<!--STAMP-->": f"<!-- {STAMP} -->", "/*FEEL_CSS*/": read("feel.css"),
                              "/*FEEL_JS*/": pagekit.script(read("feel.js")),
                              "/*ROWS*/null": pagekit.js(rows, ensure_ascii=False)}, "deadends index.html")


def reopen(data):
    out = []
    for c in calls(data):
        if c["call"] in REOPEN:
            out.append(f"{c['call']:15} {c['branch']}  [{c['causes']}; families {c['families'] or '-'}]  {c['next']}")
    return out


def seal(note, rows=None):
    rows = rows or ROWS
    path = os.path.join(rows, "deadends.csv")
    n = len(rd(path))
    at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with open(os.path.join(rows, "seals.csv"), "a", encoding="utf-8", newline="") as fh:
        csv.writer(fh, lineterminator="\n").writerow([n, prefix_sha(path, n), at, note])
    print(f"Sealed {n} dead-end rows. Commit rows/ now.")


def report(bad):
    for cid, s, msg in bad:
        print(f"{s:5} {cid} {msg}")
    return 1 if any(s == "error" for _, s, _ in bad) else 0


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "build"
    if cmd == "seal":
        seal(argv[2] if len(argv) > 2 else "")
        return 0
    data = load()
    if cmd == "check":
        return report(check(data))
    if cmd == "reopen":
        print("\n".join(reopen(data)) or "No reopen candidates.")
        return 0
    if cmd == "build":
        os.makedirs(os.path.dirname(CALLS), exist_ok=True)
        for path, text in ((CALLS, draw_calls(data)), (DOC, draw_doc(data)), (PAGE, draw_page(data))):
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        code = report(check(data))
        print(f"deadends: {len(data['deadends'])} rows, {len(calls(data))} branches drawn.")
        return code
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
