"""Pruned forks: the branches every layer we lean on closed off, as rows.

Every tool needs layers of abstraction (languages, processes, standards, best practices,
laws, interfaces), and each layer prunes a pile of options so people can get on with the
next step. Some branches were cut for good reasons (eating uranium, changing keys); many
were cut for a human limit, a cost or a tool that no longer binds. This module keeps both
kinds visible, with how each cut happened, so the question stays open until it's tested.

  rows/realms.csv     where layers come from: work, rules, methods, languages, standards, interfaces, data, ours
  rows/reasons.csv    why a branch was cut, the question that tests it, and the default stance
  rows/verdicts.csv   reopened, try, hunt, partly, keep-closed
  rows/prunings.csv   the hunt: one row per closed branch, with how it happened then and now
  rows/prompts.csv    irreverence prompts that work against the training steer
  rows/hunt.csv       the steps of a hunt
  rows/checks.csv     PF1-PF8, run by `check`

  python pruned.py build             check, then draw PRUNED.md and index.html from the rows
  python pruned.py check             PF1-PF8; exit 1 on any failure
  python pruned.py packet            print a blind hunting packet (everything but our prunings)
  python pruned.py hunt "a layer"    print empty pruning rows for a new layer, with the prompts

Stdlib only. Change the rows, not the views.
"""
import csv
import io
import os
import sys
from collections import Counter

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(REPO, "semantic-layer", "ux", "pagekit"))
import pagekit  # noqa: E402  the one way to fill a page
FEEL = os.path.join(REPO, "semantic-layer", "ux", "feel")

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(HERE, "rows")
PAGE_TEMPLATE = os.path.join(HERE, "page.html")
PAGE = os.path.join(HERE, "index.html")
DOC = os.path.join(HERE, "PRUNED.md")
STAMP = "Drawn from modules/pruned/rows by pruned.py build. Change the rows and rerun; don't edit this file."

COLUMNS = {
    "realms": ["id", "realm", "covers"],
    "reasons": ["id", "reason", "test_question", "default_stance"],
    "verdicts": ["id", "verdict", "means", "shape"],
    "prunings": ["id", "realm", "layer", "closed_off", "how_it_happened", "born", "constraint_then",
                 "constraint_now", "reason", "verdict", "unlocks", "cost_or_risk", "evidence", "found_by", "revisit_if"],
    "prompts": ["id", "prompt", "why"],
    "hunt": ["n", "step", "what_to_do"],
    "checks": ["id", "check", "why"],
}
FENCE_REASONS = {"physics", "integrity", "harm"}
OPENING = {"reopened", "try", "partly"}


def rd(name, rows=None):
    with open(os.path.join(rows or ROWS, name + ".csv"), encoding="utf-8", newline="") as fh:
        got = list(csv.DictReader(fh))
    return got


def load(rows=None, *, tables=COLUMNS):
    data = {name: rd(name, rows) for name in tables}
    for name in data:
        cols = COLUMNS[name]
        with open(os.path.join(rows or ROWS, name + ".csv"), encoding="utf-8", newline="") as fh:
            head = next(csv.reader(fh))
        if head != cols:
            raise SystemExit(f"pruned: {name}.csv columns are {head}, expected {cols}")
    return data


def check(data):
    """Return a list of (check id, row id, message)."""
    bad = []
    realms = {r["id"] for r in data["realms"]}
    reasons = {r["id"] for r in data["reasons"]}
    verdicts = {r["id"] for r in data["verdicts"]}
    seen = Counter(r["id"] for r in data["prunings"])
    for r in data["prunings"]:
        i, v = r["id"], r["verdict"]
        if r["realm"] not in realms or r["reason"] not in reasons or v not in verdicts:
            bad.append(("PF1", i, f"realm/reason/verdict not known: {r['realm']}/{r['reason']}/{v}"))
        for col in ("how_it_happened", "constraint_then", "constraint_now"):
            if not r[col].strip():
                bad.append(("PF2", i, f"{col} is empty"))
        if v in ("reopened", "partly") and not r["evidence"].strip():
            bad.append(("PF3", i, "reopened without evidence"))
        if v in OPENING and not r["unlocks"].strip():
            bad.append(("PF4", i, "no unlocks"))
        if v == "keep-closed" and not (r["cost_or_risk"].strip() and r["revisit_if"].strip()):
            bad.append(("PF5", i, "a fence needs cost_or_risk (what breaks) and revisit_if"))
        if r["reason"] in FENCE_REASONS and v in OPENING:
            bad.append(("PF6", i, f"{r['reason']} branch marked {v}"))
        if v in OPENING and r["constraint_now"].strip().lower() in ("unchanged", r["constraint_then"].strip().lower()):
            bad.append(("PF7", i, "reopening without a changed constraint"))
    for i, n in seen.items():
        if n > 1:
            bad.append(("PF8", i, f"id used {n} times"))
    return bad


def md_cell(v):
    return (v or "").replace("|", "\\|").replace("\n", " ")


def draw_doc(data):
    names = {r["id"]: r for r in data["realms"]}
    vname = {r["id"]: r["verdict"] for r in data["verdicts"]}
    count = Counter(r["verdict"] for r in data["prunings"])
    out = [f"# Pruned forks", "", f"<!-- {STAMP} -->", "",
           "Every layer we lean on (a way of managing work, a rule or law, a method, a language, a rulebook, an interface) "
           "closed off a pile of options so people could get to the next step. This page keeps those closed branches visible, "
           "with how each one was cut, so we can tell the ones worth reopening from the ones closed for a good reason.", "",
           "**See it:** [`index.html`](index.html), the map (open it in a browser). **Run it:** `python modules/pruned/pruned.py build`.", "",
           "**So far:** " + ", ".join(f"{count.get(v['id'], 0)} {v['verdict'].lower()}" for v in data["verdicts"]) + ".", "",
           "## How to hunt", ""]
    for h in data["hunt"]:
        out.append(f"{h['n']}. **{h['step']}.** {h['what_to_do']}")
    out += ["", "## Irreverence prompts", "",
            "Training and teaching both steer away from these questions, so the process asks them on purpose.", ""]
    for p in data["prompts"]:
        out.append(f"- **{p['id']}** {p['prompt']} _{p['why']}._")
    out += ["", "## Why branches get cut", "", "| Reason | Test it with | Default stance |", "|---|---|---|"]
    for r in data["reasons"]:
        out.append(f"| **{r['id']}**: {md_cell(r['reason'])} | {md_cell(r['test_question'])} | {md_cell(r['default_stance'])} |")
    for realm in data["realms"]:
        rows = [r for r in data["prunings"] if r["realm"] == realm["id"]]
        if not rows:
            continue
        out += ["", f"## {realm['realm']}", "", f"_{realm['covers']}._", "",
                "| | Layer | Closed off | How it happened | Then → now | Reason | Verdict | Unlocks / what breaks |",
                "|---|---|---|---|---|---|---|---|"]
        for r in rows:
            born = f" ({r['born']})" if r["born"] else ""
            gain = r["unlocks"] if r["verdict"] != "keep-closed" else "Breaks: " + r["cost_or_risk"]
            out.append(f"| {r['id']} | {md_cell(r['layer'])}{born} | {md_cell(r['closed_off'])} | {md_cell(r['how_it_happened'])} | "
                       f"{md_cell(r['constraint_then'])} → {md_cell(r['constraint_now'])} | {r['reason']} | "
                       f"{vname[r['verdict']]} | {md_cell(gain)} |")
    out += ["", "## Checks", ""]
    for c in data["checks"]:
        out.append(f"- **{c['id']}** {c['check']}. _{c['why']}._")
    return "\n".join(out) + "\n"


def draw_page(data):
    with open(PAGE_TEMPLATE, encoding="utf-8") as fh:
        tpl = fh.read()
    read = lambda n: open(os.path.join(FEEL, n), encoding="utf-8").read()
    rows = {k: data[k] for k in ("realms", "reasons", "verdicts", "prunings", "prompts")}
    return pagekit.fill(tpl, {"<!--STAMP-->": f"<!-- {STAMP} -->", "/*FEEL_CSS*/": read("feel.css"),
                              "/*FEEL_JS*/": pagekit.script(read("feel.js")),
                              "/*ROWS*/null": pagekit.js(rows, ensure_ascii=False)}, "pruned index.html")


def packet(data):
    """A blind packet: realms, reasons, verdicts, prompts, steps and the columns, but none of our prunings."""
    out = ["# Pruned-fork hunt: blind packet", "",
           "Hunt without looking at modules/pruned/rows/prunings.csv. Seal your list first (post its sha256), then compare.", "",
           "For each realm, pick layers you lean on and list what each one closed off. One CSV row per closed branch, columns:", "",
           "`" + ",".join(COLUMNS["prunings"]) + "`", "", "Use ids with your family's prefix (for example CX1, AG1).", "", "## Realms", ""]
    out += [f"- `{r['id']}` {r['realm']}: {r['covers']}" for r in data["realms"]]
    out += ["", "## Reason kinds", ""]
    out += [f"- `{r['id']}` {r['reason']}. Test: {r['test_question']} Stance: {r['default_stance']}." for r in data["reasons"]]
    out += ["", "## Verdicts", ""]
    out += [f"- `{r['id']}` {r['means']}" for r in data["verdicts"]]
    out += ["", "## Prompts", ""]
    out += [f"- {p['prompt']}" for p in data["prompts"]]
    out += ["", "## Steps", ""]
    out += [f"{h['n']}. {h['step']}: {h['what_to_do']}" for h in data["hunt"]]
    out += ["", "Aim for at least 15 rows, at least 3 realms, at least 3 keep-closed fences with what breaks, and at least 2 rows "
            "about DERPYBase's own rules. Then name the one try you would build first and build it on a branch."]
    return "\n".join(out) + "\n"


def hunt_sheet(data, layer):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(COLUMNS["prunings"])
    for _ in range(3):
        w.writerow(["", "", layer] + [""] * (len(COLUMNS["prunings"]) - 3))
    prompts = "\n".join(f"# {p['id']} {p['prompt']}" for p in data["prompts"])
    return prompts + "\n" + buf.getvalue()


def main(argv):
    cmd = argv[0] if argv else "check"
    # Blind commands must work even when the answer file is withheld.
    tables = {"packet": ("realms", "reasons", "verdicts", "prompts", "hunt"),
              "hunt": ("prompts",)}
    data = load(tables=tables.get(cmd, COLUMNS))
    if cmd in ("check", "build"):
        bad = check(data)
        for c, i, m in bad:
            print(f"{c} {i}: {m}")
        if bad:
            return 1
        print(f"pruned: {len(data['prunings'])} prunings, PF1-PF8 pass")
        if cmd == "build":
            for path, text in ((DOC, draw_doc(data)), (PAGE, draw_page(data))):
                with open(path, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(text)
            print("pruned: wrote PRUNED.md and index.html")
        return 0
    if cmd == "packet":
        sys.stdout.write(packet(data))
        return 0
    if cmd == "hunt" and len(argv) > 1:
        sys.stdout.write(hunt_sheet(data, argv[1]))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
