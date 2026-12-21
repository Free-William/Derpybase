"""Batch driver for the fresh ask sets (f3-f7, shrink). GAPS_PAIR=<half c rows>,<half g rows>,<c id prefix>,<g id prefix>
selects the two sealed halves, e.g. asks/f7-codex-beast/rows,asks/f7-local-derpy/rows,f7cb,f7ld.
 fwd <arm> -> batch md per set; parse <md> <model> <out.csv>; back/judge <rundir> -> batch md per set."""
import csv, os, re, subprocess, sys
G = "/tmp/db/modules/terrain/derpish-gaps"
PAIR = os.environ.get("GAPS_PAIR", "asks/f7-codex-beast/rows,asks/f7-local-derpy/rows,f7cb,f7ld").split(",")
SETS = {"c": PAIR[0], "g": PAIR[1]}
ENV = dict(os.environ, DERPISH_DIR="/tmp/w611/modules/derpish")
FMT = ("\n\nWRITE YOUR ANSWERS to the file named in your task, in exactly this shape for every item, nothing else:\n"
       "### <id as given in brackets>\n<your lines>\n")
CONTROL = ("Write each request below as plain steps, one per line, as do(<any plain English>). Keep everything the "
           "request says. An earlier step may be written #1, #2 ...\nAnswer EACH numbered request below on its own, as if it were the only one.\n\n")
def run(args, extra={}):
    return subprocess.run(["python3", "gaps.py"] + args, cwd=G, env=dict(ENV, **extra), capture_output=True, text=True, check=True).stdout
cmd = sys.argv[1]
if cmd == "fwd":
    arm, out = sys.argv[2], sys.argv[3]; os.makedirs(out, exist_ok=True)
    for k, rows in SETS.items():
        if arm == "control":
            body = run(["batch", "forward"], {"GAPS_ROWS": rows})
            body = CONTROL + body.split("as if it were the only one.\n\n", 1)[1]
        else:
            extra = {"GAPS_ROWS": rows}
            if arm != "none": extra["GAPS_HABITS"] = arm
            body = run(["batch", "forward"], extra)
        open(f"{out}/fwd-{k}.md", "w").write(body + FMT.replace("<id as given in brackets>", "<id, e.g. " + PAIR[2] + "01>"))
elif cmd == "parse":
    md, model, out = sys.argv[2:5]
    rows = []
    for blk in re.split(r"^###\s*", open(md).read(), flags=re.M)[1:]:
        head, _, body = blk.partition("\n")
        parts = [p.strip() for p in head.split("|")]
        m, node = (parts[0], parts[1]) if len(parts) == 2 else (model, parts[0].strip("[] "))
        rows.append({"model": model, "node": node, "reply": body.strip()})
    new = not os.path.exists(out)
    with open(out, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["model", "node", "reply"], lineterminator="\n")
        if new: w.writeheader()
        w.writerows(rows)
    print(len(rows), "rows ->", out)
elif cmd in ("back", "judge"):
    d = os.path.abspath(sys.argv[2]); src = f"{d}/forward.csv" if cmd == "back" else f"{d}/back.csv"
    allr = list(csv.DictReader(open(src, encoding="utf-8")))
    for k, rows in SETS.items():
        pre = PAIR[2] if k == "c" else PAIR[3]
        sub = f"{d}/{cmd}-src-{k}.csv"
        with open(sub, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, ["model", "node", "reply"], lineterminator="\n"); w.writeheader()
            w.writerows([r for r in allr if r["node"].startswith(pre)])
        body = run(["batch", cmd, sub], {"GAPS_ROWS": rows})
        if cmd == "back":
            intro = ("For each block below, someone wrote a request as steps. Using ONLY what the steps say, write the request "
                     "back as one or two plain English sentences, the way the person probably said it. Don't add anything the steps don't say.\n\n")
            tail = "\n\nWRITE YOUR ANSWERS to the file named in your task: for every block, the same ### header line copied exactly, then your sentences.\n"
        else:
            intro = ("For each block: a reader saw only a rewritten version of the original request and restated it. For each point of the "
                     "original, answer kept if the restatement carries that point (same meaning, any wording) or lost if it doesn't.\n\n")
            tail = "\n\nWRITE YOUR ANSWERS to the file named in your task: for every block, the same ### header line copied exactly, then one line per point: e1: kept or e1: lost, etc.\n"
        body = re.sub(r"^### [^|\n]+\|", "### r |", body, flags=re.M)
        open(f"{d}/{cmd}-{k}.md", "w").write(intro + body + tail)
