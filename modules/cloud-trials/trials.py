# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Cloud trials (EXPERIMENT): the tests the small local models take (Savant's Ask-box questions and explanations,
Derpish's Pip relay), handed to cloud agents the way most people meet one: one chat, one file in, one file back.

The suites and agents are rows (rows/suites.csv, rows/agents.csv). This file only turns a suite's existing cases into
a paste-in packet, and scores the replies with that suite's existing scorer. Nothing here calls a model, so it
needs no key: the agent is whoever reads the packet.

    python modules/cloud-trials/trials.py packet savant-tiles --level meanings --out /tmp/p
    python modules/cloud-trials/trials.py packet savant-explain --out /tmp/p
    python modules/cloud-trials/trials.py packet derpish-pip --out /tmp/p          # needs PR 407's findings/qwen_pip.py
    # the agent answers packet-*.md and writes replies.jsonl: one {"id": ..., "reply": ...} per line
    python modules/cloud-trials/trials.py score savant-tiles --level meanings --replies replies.jsonl \\
        --round R1 --agent haiku --model claude-haiku-5-5
    python modules/cloud-trials/trials.py table
"""
import argparse
import csv
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MODS = os.path.dirname(HERE)
SAVANT_FB = os.path.join(MODS, "savant", "fallback")
EXAMPLES = os.path.join(os.path.dirname(MODS), "data", "examples")
DERPISH_FINDINGS = os.environ.get("DERPISH_FINDINGS") or os.path.join(MODS, "derpish", "findings")   # or a PR 407 checkout
RESULTS = os.path.join(HERE, "rows", "results.csv")
RESULT_COLS = ["round", "at", "agent", "family", "model", "mode", "suite", "level", "set", "right", "of", "not_json",
               "invented", "note"]

REPLY_RULES = """How to answer: write a file named replies.jsonl (or, in a chat, one code block) with ONE line per item:
{"id": "<the item's id>", "reply": <your answer>}
Answer every item, in any order. Answer each one on its own: don't look anything up, don't open other files and
don't change an earlier answer because of a later item.
Answer THIS packet in a fresh chat, and never reuse answers from another packet, even one that looks the same. If you can't answer an item, still give its line, with
your best reply. Nothing else in the file."""


def read_csv(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def rows(name):
    return read_csv(os.path.join(HERE, "rows", name))


def suite_row(suite):
    for r in rows("suites.csv"):
        if r["suite"] == suite:
            return r
    raise SystemExit("no suite %r in rows/suites.csv" % suite)


def bench():
    sys.path[:0] = [SAVANT_FB]
    import bench as B  # noqa: E402
    return B


def derpish():
    p = os.path.join(DERPISH_FINDINGS, "qwen_pip.py")
    if not os.path.exists(p):
        raise SystemExit("derpish-pip needs modules/derpish/findings/qwen_pip.py (PR 407, branch claude/derpish-code)")
    sys.path[:0] = [DERPISH_FINDINGS]
    import qwen_pip as Q  # noqa: E402
    return Q


# ---- cases: one list of {id, group, prompt, ...} per suite, built from the suite's own files ----

def tiles_cases(level):
    B = bench()
    sup = B.support_rows()[level]
    if sup["examples"] != "0" or sup["savant_hint"] != "0":
        raise SystemExit("packet mode shares one field list per layer; use bare, names or meanings (per-question mode "
                         "in bench.py covers rich and rich+savant)")
    out, cache = [], {}
    for sname, cs in B.SETS:
        for r in read_csv(os.path.join(SAVANT_FB, cs)):
            if r["layer"] not in cache:
                cache[r["layer"]] = B.layers.layer_from_semantic(os.path.join(EXAMPLES, r["layer"], "semantic"))
            L = cache[r["layer"]]
            out.append({"id": r["id"], "set": sname, "group": r["layer"], "head": B.system_prompt(L, sup),
                        "prompt": r["question"], "want": r, "ids": sorted(f["subject"] for f in L["fields"])})
    return out


EXPLAIN_HEAD = ("Explain these proposal rows to a data steward in at most two plain sentences. Use only facts in the "
                "rows: no new numbers, names, codes or captions. Each item is one subject's rows: "
                "subject | attr | value | note.")


def explain_cases():
    B = bench()
    by = {}
    for r in read_csv(os.path.join(B.ROOT, "explain", "sample_proposals.csv")):
        by.setdefault(r["subject"], []).append(r)
    out = []
    for i, s in enumerate(sorted(by)[:30], 1):
        table = "\n".join("%s | %s | %s | %s" % (r["subject"], r["attr"], r["value"], r["note"]) for r in by[s])
        out.append({"id": "e%02d" % i, "set": "sample_proposals", "group": "explain", "head": EXPLAIN_HEAD,
                    "prompt": table, "subject": s, "rows": by[s]})
    return out


def pip_cases():
    Q = derpish()
    log = Q.run(None, None)
    out = []
    for i, c in enumerate(log["cases"], 1):
        out.append({"id": "case%d-up" % i, "set": "pip", "group": "case%d-up" % i, "head": "", "prompt": c["up_prompt"]})
        out.append({"id": "case%d-down" % i, "set": "pip", "group": "case%d-down" % i, "head": "", "prompt": c["down_prompt"]})
    out.append({"id": "teach", "set": "pip", "group": "teach", "head": "", "prompt": log["teach"]["prompt"]})
    return out


def cases(suite, level):
    if suite == "savant-tiles":
        return tiles_cases(level or "meanings")
    if suite == "savant-explain":
        return explain_cases()
    if suite == "derpish-pip":
        return pip_cases()
    raise SystemExit("%s has no packet: %s" % (suite, suite_row(suite)["needs"]))


# ---- packet ----

def packet_text(suite, level, cs):
    s = suite_row(suite)
    out = ["# DERPYBase cloud trial: %s%s" % (suite, (" (" + level + ")") if level else ""), "",
           "You are taking a test DERPYBase gives to models of every size: %s. %d items." % (s["what_the_agent_does"], len(cs)),
           "", REPLY_RULES, ""]
    if suite == "savant-tiles":
        out += ['Here "reply" is the JSON object itself, not a string: {"id": "h11", "reply": {"title": ..., "tiles": [...], "refusals": []}}', ""]
    else:
        out += ['Here "reply" is a string: your answer exactly as you would send it.', ""]
    order = {}
    for c in cs:
        order.setdefault(c["group"], len(order))
    group = None
    for c in sorted(cs, key=lambda c: order[c["group"]]):     # one field list per layer, however the sets interleave
        if c["group"] != group:
            group = c["group"]
            if c["head"]:
                out += ["## " + group, "", "```", c["head"].strip(), "```", ""]
            else:
                out += ["## " + group, ""]
        if c["head"]:
            out += ["- **%s**: %s" % (c["id"], c["prompt"].replace("\n", "\n  "))] if suite == "savant-tiles" else [
                "**%s**" % c["id"], "", "```", c["prompt"], "```", ""]
        else:
            out += ["**%s**" % c["id"], "", "```", c["prompt"], "```", ""]
    return "\n".join(out) + "\n"


def tag(suite, level):
    if any(not re.fullmatch(r"[A-Za-z0-9_.-]+", x) for x in (suite, level) if x):
        raise ValueError("invalid packet name")
    return suite + (("-" + level) if level else "")


def write_packet(suite, level, out_dir):
    cs = cases(suite, level)
    os.makedirs(out_dir, exist_ok=True)
    p = os.path.join(out_dir, "packet-%s.md" % tag(suite, level))
    with open(p, "w", encoding="utf-8") as f:
        f.write(packet_text(suite, level, cs))
    return p, len(cs)


# ---- replies ----

def read_replies(path):
    """replies.jsonl, tolerant of a chat's habits: code fences, blank lines, prose lines, a reply given as a string
    holding JSON. Returns {id: reply}; a repeated id keeps its first answer."""
    with open(path, encoding="utf-8") as f:
        text = f.read()
    got = {}
    if text.lstrip().startswith(("[", "{")):
        try:
            decoder = json.JSONDecoder()
            entries, pos = [], 0
            while pos < len(text):
                if text[pos].isspace():
                    pos += 1
                    continue
                value, pos = decoder.raw_decode(text, pos)
                entries.extend(value if isinstance(value, list) else [value])
        except ValueError:
            pass  # keep the tolerant line reader for pasted prose
        else:
            text = "\n".join(json.dumps(entry) for entry in entries)
    for line in text.splitlines():
        line = line.strip().rstrip(",")
        if not line.startswith("{"):
            continue
        try:
            o = json.loads(line)
        except ValueError:
            continue
        if isinstance(o, dict) and "id" in o and str(o["id"]) not in got:
            got[str(o["id"])] = o.get("reply")
    if text.strip() and not got:
        raise ValueError("no reply ids in input")
    return got


def as_text(reply):
    if reply is None:
        return ""
    return reply if isinstance(reply, str) else json.dumps(reply)


def score(suite, level, replies):
    """Score with the suite's own scorer. Returns (summary rows by set, item rows)."""
    items, sets = [], {}
    if suite == "savant-tiles":
        B = bench()
        for c in tiles_cases(level or "meanings"):
            content = as_text(replies.get(c["id"]))
            obj = B.parse(content) if content else None
            ok, why = B.score_tile(obj, c["want"], set(c["ids"]))
            if c["id"] not in replies:
                why = "no reply"
            st = sets.setdefault(c["set"], {"right": 0, "of": 0, "not_json": 0, "invented": 0})
            st["right"] += ok
            st["of"] += 1
            st["not_json"] += obj is None
            st["invented"] += why.startswith("field not in the list")
            items.append({"set": c["set"], "id": c["id"], "ok": int(ok), "why": why, "reply": content[:400]})
    elif suite == "savant-explain":
        bench()
        import faithful  # noqa: E402  (on the path once bench is imported)
        st = sets.setdefault("sample_proposals", {"right": 0, "of": 0, "not_json": 0, "invented": 0})
        words = answered = 0
        for c in explain_cases():
            content = as_text(replies.get(c["id"]))
            ok, bad = faithful.check(content, c["rows"])
            ok = ok and bool(content.strip())
            st["right"] += ok
            st["of"] += 1
            words += len(content.split())
            answered += bool(content.strip())
            items.append({"set": "sample_proposals", "id": c["id"], "ok": int(ok),
                          "why": "no reply" if c["id"] not in replies else "; ".join("%s %s" % b for b in bad),
                          "reply": content[:400]})
        st["note"] = "%d words per explanation" % round(words / max(1, answered))
    elif suite == "derpish-pip":
        Q = derpish()
        rep = {k: (as_text(v), 0) for k, v in replies.items()}
        need = [c["id"] for c in pip_cases()]
        for k in need:
            rep.setdefault(k, ("", 0))
        log = Q.run(None, "cloud", replies=rep)
        for t in Q.trials(log, "cloud", ""):
            if t["leg"] == "pip":
                continue          # Pip's own leg is the rows talking, not the agent
            st = sets.setdefault(t["leg"], {"right": 0, "of": 0, "not_json": 0, "invented": 0})
            st["right"] += t["ok"] == "yes"
            st["of"] += 1
            items.append({"set": t["leg"], "id": t["case"], "ok": int(t["ok"] == "yes"), "why": t["kind"], "reply": t["got"][:400]})
    else:
        raise SystemExit("%s is scored where it runs: %s" % (suite, suite_row(suite)["scored_by"]))
    return sets, items


def record(suite, level, sets, items, run, agent, model, family, mode, note, out_dir):
    tag(agent, level)
    at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "items-%s-%s.csv" % (agent, tag(suite, level))), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["set", "id", "ok", "why", "reply"])
        w.writeheader()
        w.writerows(items)
    new = []
    for sname, st in sorted(sets.items()):
        new.append({"round": run, "at": at, "agent": agent, "family": family, "model": model, "mode": mode, "suite": suite,
                    "level": level or "", "set": sname, "right": st["right"], "of": st["of"], "not_json": st["not_json"],
                    "invented": st["invented"], "note": "; ".join(x for x in (st.get("note", ""), note) if x)})
    with open(RESULTS, "a", newline="", encoding="utf-8") as f:
        csv.DictWriter(f, fieldnames=RESULT_COLS, lineterminator="\n").writerows(new)
    return new


def current_results(records):
    """A rescore replaces earlier rows for that set only. Keep the ledger intact."""
    def key(r):
        return tuple(r[k] for k in ("round", "agent", "suite", "level", "set"))

    latest = {}
    for r in records:
        k = key(r)
        if k not in latest or r["mode"] == "rescore" or latest[k]["mode"] != "rescore":
            latest[k] = r
    return list(latest.values())


def table(path=RESULTS):
    rs = current_results(read_csv(path))
    if not rs:
        return "no results yet"
    agg = {}
    for r in rs:
        by = r["set"].split(":")[0] if ":" in r["set"] else ""      # homes: kin scorer and judge apart
        k = (r["round"], r["agent"], r["suite"] + (" (" + by + ")" if by else ""), r["level"])
        a = agg.setdefault(k, [0, 0, 0, 0])
        a[0] += int(r["right"])
        a[1] += int(r["of"])
        a[2] += int(r["not_json"] or 0)
        a[3] += int(r["invented"] or 0)
    lines = ["| round | agent | suite | level | right | not JSON | invented |", "|---|---|---|---|---|---|---|"]
    for (rnd, ag, su, lv), (rt, of, nj, inv) in sorted(agg.items()):
        lines.append("| %s | %s | %s | %s | %d/%d | %d | %d |" % (rnd, ag, su, lv, rt, of, nj, inv))
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("packet")
    p.add_argument("suite")
    p.add_argument("--level", default="")
    p.add_argument("--out", required=True)
    s = sub.add_parser("score")
    s.add_argument("suite")
    s.add_argument("--level", default="")
    s.add_argument("--replies", required=True)
    s.add_argument("--round", required=True)
    s.add_argument("--agent", required=True, help="an agent id from rows/agents.csv")
    s.add_argument("--model", default="")
    s.add_argument("--mode", default="packet")
    s.add_argument("--note", default="")
    s.add_argument("--out", default="", help="where the item rows go (default runs/<round>)")
    sub.add_parser("table")
    x = ap.parse_args(argv)
    if x.cmd == "packet":
        if x.suite == "savant-tiles" and not x.level:
            x.level = "meanings"
        path, n = write_packet(x.suite, x.level, x.out)
        print("%s: %d items" % (path, n))
    elif x.cmd == "score":
        if x.suite == "savant-tiles" and not x.level:
            x.level = "meanings"
        ag = {r["agent"]: r for r in rows("agents.csv")}
        if x.agent not in ag:
            raise SystemExit("add %r to rows/agents.csv first" % x.agent)
        sets, items = score(x.suite, x.level, read_replies(x.replies))
        new = record(x.suite, x.level, sets, items, x.round, x.agent, x.model or ag[x.agent]["model"], ag[x.agent]["family"],
                     x.mode, x.note, x.out or os.path.join(HERE, "runs", x.round))
        for r in new:
            print("%(agent)s %(suite)s %(level)s %(set)s: %(right)s/%(of)s (not JSON %(not_json)s, invented %(invented)s)" % r)
    else:
        print(table())


if __name__ == "__main__":
    main()
