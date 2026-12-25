# SPDX-License-Identifier: Apache-2.0
"""Who shaped what: credit by kind of contribution, drawn from rows.

python modules/influence/influence.py build   writes INFLUENCE.md
python modules/influence/influence.py check   refuses bad rows and a stale page
"""
import csv
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUT = HERE / "INFLUENCE.md"
HUMAN = re.compile(r"\b(will|our human)\b", re.I)


def rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def rule_origins(changes):
    """First change row that names each rule, and whether its source traces to Will."""
    first = {}
    for r in changes:
        rule = r["rule"].strip()
        m = re.fullmatch(r"P(\d+)-P(\d+)", rule)
        names = [f"P{i:02d}" for i in range(int(m[1]), int(m[2]) + 1)] if m else re.split(r"[ ,]+", rule)
        for n in names:
            if n and n not in first:
                first[n] = r
    will = sorted(n for n, r in first.items() if HUMAN.search(r["source"]))
    return len(first), will


def fork_picks(log):
    picked = {}
    for r in log:
        if r["attr"] == "picked_by":
            picked[r["item"].split("/")[0]] = r["value"].strip().lower()
    forks = {r["item"].split("/")[0] for r in log if r["attr"] == "ask"}
    return len(forks), sorted(f for f, who in picked.items() if who == "will")


def problems(kinds, examples):
    out = []
    known = {k["kind"] for k in kinds}
    for e in examples:
        if e["kind"] not in known:
            out.append(f"{e['id']}: unknown kind {e['kind']}")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", e["date"]):
            out.append(f"{e['id']}: date {e['date']!r} is not YYYY-MM-DD")
        if not (ROOT / e["evidence"]).exists():
            out.append(f"{e['id']}: evidence {e['evidence']} does not exist")
        for col in ("what", "led_to"):
            if '"' in e[col] or "\u201c" in e[col]:
                out.append(f"{e['id']}: {col} holds a quotation; describe, don't quote")
    ids = Counter(e["id"] for e in examples)
    out += [f"{i}: id used {n} times" for i, n in ids.items() if n > 1]
    return out


def render(kinds, examples, n_rules, will_rules, n_forks, will_forks):
    L = ["<!-- Drawn from modules/influence/rows by influence.py build. Change the rows and rerun; don't edit this file. -->", "",
         "# Who shaped what", "",
         "DERPYBase has one human, Will, and an AI team from several model families (Claude, Codex and other OpenAI models, Gemini through Antigravity, and small local models). "
         "This page shows where Will gave direction and where the agents carried the work, by kind of contribution, each with a dated example you can check. "
         "It is a curated selection kept beside [the history module](../history/README.md), whose views describe each change without naming who it came from.", "",
         "Each example separates who asked, who proposed, who built, who checked and who decided. \"Team\" means the record shows the work but not which agent did it, and \"not recorded\" means the record doesn't say. Will's own words aren't quoted here.", "",
         "## Two tallies from the project's own rows", "",
         f"- **Process rules.** {len(will_rules)} of the {n_rules} numbered rules in [the process log](../process-log/PROCESS.md) trace to Will in the log's own source column. "
         f"The other {n_rules - len(will_rules)} came from the starter handover playbook, other models' boot cards, team habits and follow-up sweeps.",
         f"- **Decisions.** {len(will_forks)} of the {n_forks} recorded [decision forks](../forks/README.md) were picked by Will, as the log's picked-by column records. The other {n_forks - len(will_forks)} don't record who picked. "
         "By rule U2, agents route anything another agent or tool can do, and bring Will the judgement calls.", ""]
    by = {}
    for e in examples:
        by.setdefault(e["kind"], []).append(e)
    for side, title in (("human", "Where Will gave direction"), ("agents", "What the agents carried")):
        L += [f"## {title}", ""]
        for k in (k for k in kinds if k["side"] == side):
            ex = sorted(by.get(k["kind"], []), key=lambda e: e["date"])
            if not ex:
                continue
            L += [f"### {k['label']}", "", f"*{k['meaning']}.*", "",
                  "| Date | What | Led to | Asked | Built | Checked | Decided | Record |",
                  "|---|---|---|---|---|---|---|---|"]
            for e in ex:
                L.append(f"| {e['date']} | {e['what']} | {e['led_to']} | {e['asked']} | {e['built']} | {e['checked']} | {e['decided']} | [{e['id']}](../../{e['evidence']}) |")
            L.append("")
    L += ["## Limits", "",
          "- The examples are chosen, not complete. The tallies come from whole tables and are not chosen.",
          "- A rule's source column records where the rule came from when it was logged. It doesn't measure how much work followed.",
          "- The process log starts on 4 December. Earlier direction is only in the story so far and the history register.", ""]
    return "\n".join(L)


def main(argv):
    kinds = rows(HERE / "rows" / "kinds.csv")
    examples = rows(HERE / "rows" / "examples.csv")
    n_rules, will_rules = rule_origins(rows(ROOT / "modules" / "process-log" / "rows" / "changes.csv"))
    n_forks, will_forks = fork_picks(rows(ROOT / "modules" / "forks" / "rows" / "log.csv"))
    bad = problems(kinds, examples)
    page = render(kinds, examples, n_rules, will_rules, n_forks, will_forks)
    cmd = argv[1] if len(argv) > 1 else "check"
    if bad:
        print("\n".join(bad))
        return 1
    if cmd == "build":
        OUT.write_text(page, encoding="utf-8")
        print(f"wrote {OUT.relative_to(ROOT)}: {len(examples)} examples, {len(will_rules)}/{n_rules} rules, {len(will_forks)}/{n_forks} forks")
        return 0
    if not OUT.exists() or OUT.read_text(encoding="utf-8") != page:
        print("INFLUENCE.md is stale: run influence.py build")
        return 1
    print(f"ok: {len(examples)} examples, every record exists, page current")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
