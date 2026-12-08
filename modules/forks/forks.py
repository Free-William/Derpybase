#!/usr/bin/env python3
"""Decision forks: the options we looked at before running with one, as rows.

Everything that matters is a row:
  rows/log.csv     append-only log (at, by, item, attr, value), one fact per row
  rows/attrs.csv   which attributes exist, on which items, and their allowed values
  rows/depths.csv  the exploration ladder (named .. shipped)
  rows/checks.csv  the automated analysis: each check is a row (kind, stakes, n, severity)

Items:  fork:<id>            a decision
        fork:<id>/<option>   one option of it
        incident:<id>        something that went wrong, traced to a decision

The code only folds the log, gates new rows against attrs.csv, and runs the check
kinds the rows name. Stdlib only.

  python forks.py open DECISION --ask "..." --stakes reversible --where pr:12 --by claude/x
  python forks.py option DECISION OPT --label "..." --depth tried --evidence branch:y --by ...
  python forks.py choose DECISION OPT --why "..." --by ...
  python forks.py prefer DECISION OPT --why "..." --by will        (a person's pick)
  python forks.py set ITEM ATTR VALUE --by ...
  python forks.py incident ID --says "..." --decision fork:x --found-by ... --by ...
  python forks.py check [--strict]     flags from rows/checks.csv; exit 1 on error (or warn with --strict)
  python forks.py report               markdown analysis to stdout
  python forks.py build                writes views/report.md and index.html
"""
import argparse
import csv
import datetime as dt
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(HERE, "rows")
LOG_HEAD = ["at", "by", "item", "attr", "value"]
ID = r"[a-z0-9][a-z0-9-]*"
ITEM_RE = {
    "decision": re.compile(r"^fork:(%s)$" % ID),
    "option": re.compile(r"^fork:(%s)/(%s)$" % (ID, ID)),
    "incident": re.compile(r"^incident:(%s)$" % ID),
}
AT_RE = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d(:\d\d)?Z$")


class Refused(Exception):
    pass


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_rules(rows=ROWS):
    attrs = {}
    for r in read_csv(os.path.join(rows, "attrs.csv")):
        attrs[(r["on"], r["attr"])] = r
    depths = {r["depth"]: r for r in read_csv(os.path.join(rows, "depths.csv"))}
    checks = read_csv(os.path.join(rows, "checks.csv"))
    return attrs, depths, checks


def load_log(rows=ROWS):
    p = os.path.join(rows, "log.csv")
    return read_csv(p) if os.path.exists(p) else []


def kind_of(item):
    for k, rx in ITEM_RE.items():
        if rx.match(item):
            return k
    return None


# ---------------------------------------------------------------- fold

def fold(log):
    """Log rows -> {"decisions": {id: {...}}, "incidents": {id: {...}}}. Pure."""
    decisions, incidents = {}, {}

    def put(d, attr, value, many, at):
        d.setdefault("_first", {}).setdefault(attr, at)
        if many:
            vals = d.setdefault(attr, [])
            if value.startswith("-"):
                if value[1:] in vals:
                    vals.remove(value[1:])
            elif value not in vals:
                vals.append(value)
        else:
            d[attr] = value

    for r in log:
        item, attr, value, at = r["item"], r["attr"], r["value"], r["at"]
        k = kind_of(item)
        many = attr in ("where", "evidence")
        if k == "decision":
            did = ITEM_RE[k].match(item).group(1)
            d = decisions.setdefault(did, {"id": did, "options": {}, "opened": at, "by": r["by"]})
            put(d, attr, value, many, at)
            if attr == "human_pick":
                d["human_by"] = r["by"]
        elif k == "option":
            m = ITEM_RE[k].match(item)
            d = decisions.setdefault(m.group(1), {"id": m.group(1), "options": {}, "opened": at, "by": r["by"]})
            o = d["options"].setdefault(m.group(2), {"id": m.group(2), "added": at, "by": r["by"]})
            put(o, attr, value, many, at)
        elif k == "incident":
            iid = ITEM_RE[k].match(item).group(1)
            i = incidents.setdefault(iid, {"id": iid, "at": at, "by": r["by"]})
            put(i, attr, value, False, at)
    return {"decisions": decisions, "incidents": incidents}


# ---------------------------------------------------------------- gate

def gate(new_rows, log, attrs):
    """Refuse the whole batch if any row breaks a rule. Returns nothing; raises Refused."""
    state = fold(log)
    trial = list(log)
    for r in new_rows:
        item, attr, value, by, at = r["item"], r["attr"], r["value"], r["by"], r["at"]
        if not by.strip():
            raise Refused("every row needs a writer (--by or DERPY_WRITER)")
        if not AT_RE.match(at):
            raise Refused("time %r is not UTC like 2026-12-08T17:00Z" % at)
        k = kind_of(item)
        if not k:
            raise Refused("item %r is not fork:<id>, fork:<id>/<option> or incident:<id>" % item)
        rule = attrs.get((k, attr))
        if not rule:
            raise Refused("%s has no attribute %r (rows/attrs.csv)" % (k, attr))
        if value == "" or value != value.strip() or "\n" in value:
            raise Refused("%s %s: empty or untrimmed value" % (item, attr))
        allowed = rule["values"]
        if allowed == "#":
            try:
                if float(value) < 0:
                    raise ValueError
            except ValueError:
                raise Refused("%s %s must be a number of 0 or more" % (item, attr))
        elif allowed and value not in allowed.split("|"):
            raise Refused("%s %s must be one of %s, not %r" % (item, attr, allowed, value))
        if value.startswith("-") and rule["many"] != "yes":
            raise Refused("%s %s: only many-valued attributes take '-' removals" % (item, attr))
        if k == "option":
            did = ITEM_RE[k].match(item).group(1)
            if did not in state["decisions"]:
                raise Refused("%s: open fork:%s before adding options" % (item, did))
        if k == "decision" and attr != "ask":
            did = ITEM_RE[k].match(item).group(1)
            if did not in state["decisions"] or "ask" not in state["decisions"][did]:
                raise Refused("fork:%s: the first row of a decision is its ask" % did)
        if k == "decision" and attr in ("chose", "human_pick"):
            did = ITEM_RE[k].match(item).group(1)
            if value not in state["decisions"][did]["options"]:
                raise Refused("fork:%s %s: %r is not one of its options" % (did, attr, value))
        if k == "incident" and attr == "decision":
            m = ITEM_RE["decision"].match(value)
            if not m or m.group(1) not in state["decisions"]:
                raise Refused("%s decision: %r is not a recorded fork" % (item, value))
        trial.append(r)
        state = fold(trial)


def now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def append(new_rows, rows=ROWS):
    attrs, _, _ = load_rules(rows)
    log = load_log(rows)
    gate(new_rows, log, attrs)
    p = os.path.join(rows, "log.csv")
    fresh = not os.path.exists(p)
    with open(p, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, LOG_HEAD, lineterminator="\n")
        if fresh:
            w.writeheader()
        for r in new_rows:
            w.writerow({h: r[h] for h in LOG_HEAD})
    return len(new_rows)


# ---------------------------------------------------------------- checks

def rank(depths, d):
    return int(depths.get(d or "named", depths["named"])["rank"])


def explored(depths, o):
    return depths.get(o.get("depth", "named"), {}).get("counts_as_explored") == "yes"


def hours_between(a, b):
    f = lambda s: dt.datetime.strptime(s.replace("Z", "")[:16], "%Y-%m-%dT%H:%M")
    return (f(b) - f(a)).total_seconds() / 3600


def run_checks(state, depths, checks, at=None):
    """Each row in checks.csv names a kind; this maps kinds to tests. Returns flags."""
    at = at or now()
    flags = []
    decisions = state["decisions"]
    for c in checks:
        kind, stakes = c["kind"], set(c["stakes"].split("|"))
        n = int(c["n"]) if c["n"] else 0

        def flag(item, detail=""):
            flags.append({"check": c["id"], "kind": kind, "severity": c["severity"], "item": item,
                          "says": c["says"], "why": c["why"], "detail": detail})

        if kind == "incident_single_path":
            for i in state["incidents"].values():
                m = ITEM_RE["decision"].match(i.get("decision", ""))
                d = decisions.get(m.group(1)) if m else None
                if d and d.get("stakes", "reversible") in stakes:
                    k = sum(1 for o in d["options"].values() if explored(depths, o))
                    if k < n:
                        flag("incident:" + i["id"], "fork:%s had %d explored" % (d["id"], k))
            continue
        for d in decisions.values():
            if d.get("stakes", "reversible") not in stakes:
                continue
            item = "fork:" + d["id"]
            opts = d["options"]
            if kind == "min_options" and len(opts) < n:
                flag(item, "%d option(s)" % len(opts))
            elif kind == "min_explored" and d.get("chose"):
                k = sum(1 for o in opts.values() if explored(depths, o))
                if k < n:
                    flag(item, "%d explored" % k)
            elif kind == "chose_needs_why" and d.get("chose") and not d.get("why"):
                flag(item)
            elif kind == "saved_needs_revisit_if":
                for o in opts.values():
                    if o.get("verdict") == "saved" and not o.get("revisit_if"):
                        flag("%s/%s" % (item, o["id"]))
            elif kind == "saved_needs_evidence":
                for o in opts.values():
                    if explored(depths, o) and o.get("verdict") in ("saved", "chosen", "data") and not o.get("evidence"):
                        flag("%s/%s" % (item, o["id"]))
            elif kind == "option_after_choice" and d.get("chose"):
                chose_at = d["_first"]["chose"]
                for o in opts.values():
                    if o["added"] > chose_at:
                        flag("%s/%s" % (item, o["id"]), "added %s, chosen %s" % (o["added"], chose_at))
            elif kind == "irreversible_needs_human" and d.get("chose") and not d.get("human_pick"):
                flag(item)
            elif kind == "open_too_long" and d.get("status", "open") == "open":
                if hours_between(d["opened"], at) > n:
                    flag(item, "opened %s" % d["opened"])
            elif kind == "chose_is_option":
                for a in ("chose", "human_pick"):
                    if d.get(a) and d[a] not in opts:
                        flag(item, "%s=%s" % (a, d[a]))
    return flags


# ---------------------------------------------------------------- analysis

def analyse(state, depths, flags):
    ds = list(state["decisions"].values())
    picked = [d for d in ds if d.get("human_pick")]
    swaps = [d for d in picked if d.get("chose") and d["human_pick"] != d["chose"]]
    def was_ready(d):  # the person's pick was already on the table, explored or saved, before they picked
        o = d["options"].get(d["human_pick"], {})
        return o.get("added", "~") < d["_first"]["human_pick"] and (
            explored(depths, o) or o.get("verdict") == "saved")
    ready = [d for d in swaps if was_ready(d)]
    single = [d for d in ds if len(d["options"]) < 2]
    nopts = sum(len(d["options"]) for d in ds)
    nexp = sum(1 for d in ds for o in d["options"].values() if explored(depths, o))
    saved = [(d, o) for d in ds for o in d["options"].values()
             if o.get("verdict") == "saved" and d.get("status") != "closed"]
    by_stakes = {}
    for d in ds:
        s = by_stakes.setdefault(d.get("stakes", "reversible"), {"decisions": 0, "picked": 0, "swaps": 0})
        s["decisions"] += 1
        s["picked"] += 1 if d in picked else 0
        s["swaps"] += 1 if d in swaps else 0
    inc = list(state["incidents"].values())
    inc_single = {f["item"] for f in flags if f["kind"] == "incident_single_path"}
    depth_mix = {k: 0 for k in sorted(depths, key=lambda k: int(depths[k]["rank"]))}
    for d in ds:
        for o in d["options"].values():
            depth_mix[o.get("depth", "named")] += 1
    return {
        "decisions": len(ds), "options": nopts, "explored": nexp,
        "avg_options": round(nopts / len(ds), 2) if ds else 0,
        "single_path": [d["id"] for d in single],
        "reconstructed": sum(1 for d in ds if d.get("origin") == "reconstructed"),
        "human_picks": len(picked), "swaps": [d["id"] for d in swaps],
        "swap_rate": round(len(swaps) / len(picked), 2) if picked else None,
        "swaps_ready": [d["id"] for d in ready],
        "by_stakes": by_stakes, "depth_mix": depth_mix,
        "saved_waiting": [{"item": "fork:%s/%s" % (d["id"], o["id"]), "label": o.get("label", ""),
                           "revisit_if": o.get("revisit_if", "")} for d, o in saved],
        "incidents": len(inc), "incidents_single_path": sorted(inc_single),
        "flags": {s: sum(1 for f in flags if f["severity"] == s) for s in ("error", "warn", "info")},
    }


def report_md(state, a, flags):
    L = ["# Decision forks: the report", "",
         "Generated by `python forks.py build` from rows/log.csv. Change the rows, not this file.", ""]
    L += ["| | |", "|---|---|",
          "| Decisions | %d (%d reconstructed from notes, so their options may be incomplete) |" % (a["decisions"], a["reconstructed"]),
          "| Options | %d, of which %d explored (tried or further); %.2f per decision |" % (a["options"], a["explored"], a["avg_options"]),
          "| Single-path decisions | %d |" % len(a["single_path"]),
          "| A person's pick recorded | %d |" % a["human_picks"],
          "| Person chose differently | %d%s |" % (len(a["swaps"]), "" if a["swap_rate"] is None else " (swap rate %d%%)" % round(100 * a["swap_rate"])),
          "| ...and their pick was already on the table, explored or saved | %d |" % len(a["swaps_ready"]),
          "| Incidents | %d, %d traced to a single-path decision |" % (a["incidents"], len(a["incidents_single_path"])),
          "| Flags | %d error, %d warn, %d info |" % (a["flags"]["error"], a["flags"]["warn"], a["flags"]["info"]), ""]
    L += ["## Where people pick differently", "", "| Stakes | Decisions | Person's pick recorded | Swaps |", "|---|---|---|---|"]
    for s, v in sorted(a["by_stakes"].items()):
        L.append("| %s | %d | %d | %d |" % (s, v["decisions"], v["picked"], v["swaps"]))
    L += ["", "## Saved options waiting", ""]
    for s in a["saved_waiting"] or []:
        L.append("- `%s` %s. Reach for it if: %s" % (s["item"], s["label"], s["revisit_if"] or "(not said)"))
    if not a["saved_waiting"]:
        L.append("None.")
    L += ["", "## Decisions", ""]
    for d in sorted(state["decisions"].values(), key=lambda d: d["opened"]):
        L.append("### fork:%s — %s" % (d["id"], d.get("ask", "")))
        meta = [d.get("stakes", "reversible"), d.get("status", "open"), d.get("origin", "live")]
        if d.get("where"):
            meta.append("where: " + ", ".join(d["where"]))
        L += ["", "_" + " · ".join(meta) + "_", ""]
        for o in d["options"].values():
            mark = []
            if d.get("chose") == o["id"]:
                mark.append("**ran with**")
            if d.get("human_pick") == o["id"]:
                mark.append("**person's pick**")
            ev = (" (" + ", ".join(o["evidence"]) + ")") if o.get("evidence") else ""
            L.append("- `%s` %s — %s, %s%s%s%s" % (
                o["id"], o.get("label", ""), o.get("depth", "named"), o.get("verdict", "undecided"),
                (" " + " ".join(mark)) if mark else "", ev,
                (". " + o["result"]) if o.get("result") else ""))
        if d.get("why"):
            L.append("\nWhy: " + d["why"])
        if d.get("human_why"):
            L.append("\nThe person: " + d["human_why"])
        L.append("")
    L += ["## Flags", ""]
    for f in flags:
        L.append("- %s %s `%s`: %s%s" % (f["severity"], f["check"], f["item"], f["says"],
                                         (" (" + f["detail"] + ")") if f["detail"] else ""))
    if not flags:
        L.append("None.")
    return "\n".join(L) + "\n"


def wide(state):
    """Spreadsheet-friendly views (one row per decision, one per option). Generated; the log stays the source."""
    def table(head, rows):
        f = io.StringIO()
        w = csv.writer(f, lineterminator="\n")
        w.writerow(head)
        for r in rows:
            w.writerow([("; ".join(r.get(h, [])) if isinstance(r.get(h), list) else r.get(h, "")) for h in head])
        return f.getvalue()
    ds = sorted(state["decisions"].values(), key=lambda d: (d["opened"], d["id"]))
    dh = ["id", "ask", "stakes", "area", "status", "origin", "chose", "why", "human_pick", "human_why", "where", "opened", "by"]
    oh = ["decision", "id", "label", "depth", "verdict", "revisit_if", "result", "evidence", "minutes", "added", "by"]
    opts = [dict(o, decision=d["id"]) for d in ds for o in d["options"].values()]
    return {"views/decisions.csv": table(dh, ds), "views/options.csv": table(oh, opts)}


def page(state, a, flags, depths, checks):
    data = {"decisions": state["decisions"], "incidents": state["incidents"], "analysis": a,
            "flags": flags, "depths": depths, "checks": checks}
    with open(os.path.join(HERE, "page.html"), encoding="utf-8") as f:
        tpl = f.read()
    blob = json.dumps(data, sort_keys=True, ensure_ascii=False).replace("</", "<\\/")
    return tpl.replace("/*DATA*/null", blob)


def build(rows=ROWS, at=None, write=True):
    at = at or now()
    attrs, depths, checks = load_rules(rows)
    state = fold(load_log(rows))
    flags = run_checks(state, depths, checks, at)
    a = analyse(state, depths, flags)
    out = {"views/report.md": report_md(state, a, flags), "index.html": page(state, a, flags, depths, checks)}
    out.update(wide(state))
    out["views/built-at.txt"] = at + "\n"  # the time K9 measured against, so a rebuild is reproducible
    if write:
        os.makedirs(os.path.join(HERE, "views"), exist_ok=True)
        for p, text in out.items():
            with open(os.path.join(HERE, p), "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
    return state, a, flags, out


# ---------------------------------------------------------------- cli

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rows", default=ROWS)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def cmd(name, *pos, **opts):
        p = sub.add_parser(name)
        for x in pos:
            p.add_argument(x)
        for o in opts:
            p.add_argument("--" + o.replace("_", "-"), dest=o, action="append" if o in ("where", "evidence") else None)
        p.add_argument("--by", default=os.environ.get("DERPY_WRITER", ""))
        p.add_argument("--at", default=None)
        return p

    cmd("open", "decision", ask=1, where=1, area=1, stakes=1, origin=1)
    cmd("option", "decision", "option", label=1, depth=1, evidence=1, result=1, minutes=1, verdict=1, revisit_if=1)
    cmd("choose", "decision", "option", why=1)
    cmd("prefer", "decision", "option", why=1)
    cmd("set", "item", "attr", "value")
    cmd("incident", "incident", says=1, decision=1, found_by=1)
    c = sub.add_parser("check")
    c.add_argument("--strict", action="store_true")
    c.add_argument("--at", default=None)
    sub.add_parser("report")
    b = sub.add_parser("build")
    b.add_argument("--at", default=None)
    args = ap.parse_args(argv)

    if args.cmd in ("check", "report", "build"):
        state, a, flags, out = build(args.rows, getattr(args, "at", None), write=args.cmd == "build")
        if args.cmd == "report":
            sys.stdout.write(out["views/report.md"])
            return 0
        for f in flags:
            print("%-5s %-4s %-40s %s %s" % (f["severity"], f["check"], f["item"], f["says"], f["detail"]))
        print("%d decisions, %d options, %d flags" % (a["decisions"], a["options"], len(flags)))
        bad = [f for f in flags if f["severity"] == "error" or (getattr(args, "strict", False) and f["severity"] == "warn")]
        return 1 if bad and args.cmd == "check" else 0

    at = args.at or now()
    rows = []

    def add(item, attr, value):
        if value is None:
            return
        for v in (value if isinstance(value, list) else [value]):
            rows.append({"at": at, "by": args.by, "item": item, "attr": attr, "value": v})

    if args.cmd == "open":
        it = "fork:" + args.decision
        for a in ("ask", "where", "area", "stakes", "origin"):
            add(it, a, getattr(args, a))
        add(it, "status", "open")
    elif args.cmd == "option":
        it = "fork:%s/%s" % (args.decision, args.option)
        for a in ("label", "depth", "evidence", "result", "minutes", "verdict", "revisit_if"):
            add(it, a, getattr(args, a))
    elif args.cmd == "choose":
        add("fork:" + args.decision, "chose", args.option)
        add("fork:" + args.decision, "why", args.why)
        add("fork:" + args.decision, "status", "chosen")
        add("fork:%s/%s" % (args.decision, args.option), "verdict", "chosen")
    elif args.cmd == "prefer":
        add("fork:" + args.decision, "human_pick", args.option)
        add("fork:" + args.decision, "human_why", args.why)
    elif args.cmd == "set":
        add(args.item, args.attr, args.value)
    elif args.cmd == "incident":
        it = "incident:" + args.incident
        for a in ("says", "decision", "found_by"):
            add(it, a, getattr(args, a))
    try:
        n = append(rows, args.rows)
    except Refused as e:
        print("refused: %s" % e, file=sys.stderr)
        return 2
    print("%d row(s) written" % n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
