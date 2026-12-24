# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The gaps forward leg on a local model: python gaps.py forward > prompts.csv; python run.py prompts.csv OUT.csv MODEL [N]
One prompt per request. Only change to the prompt: two worked examples before the request. They were written without
opening categories.csv or elements.csv. Reads only prompts.csv. N: just the first N."""
import csv, json, os, sys, time, urllib.request as u

URL = os.environ.get("MODEL_URL", "http://127.0.0.1:11500")
EXAMPLES = """Two worked examples. They show the shape only; their requests have nothing to do with yours.

Request: How many of the library books are overdue, and can you let Sam know by Tuesday? Keep it cheerful.
count where(library books; overdue)
tell(Sam; #1)
by(#2; Tuesday)
missing: keep it cheerful

Request: What's the average of the five highest scores?
in order of(scores; score)
last n of(#1; 5)
average of(#2)

Now yours. Write only the steps, one per line, and any missing: lines.

Request: """


def ask(model, prompt):
    d = {"model": model, "messages": [{"role": "user", "content": prompt}], "stream": False,
         "options": {"temperature": 0, "seed": 1, "num_ctx": 8192, "num_predict": 4000 if "oss" in model else 600}}
    if model.startswith(("qwen3.5", "gemma4")):
        d["think"] = False
    if "oss" in model:
        d["think"] = "low"
    r = u.Request(URL + "/api/chat", json.dumps(d).encode(), {"Content-Type": "application/json"})
    return json.load(u.urlopen(r, timeout=900))


from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[5] / "determinism"))
from phrase_first import Router

P, out, model = sys.argv[1:4]
R = list(csv.DictReader(open(P, encoding="utf-8-sig")))[:int(sys.argv[4]) if len(sys.argv) > 4 else None]
route = Router(out + ".miss.csv")
rows, cut, t0 = [], 0, time.time()
for p in R:
    head, req = p["prompt"].rsplit("Request: ", 1)
    kind, result = route(req, lambda text: ask(model, head + EXAMPLES + text))
    if kind == "miss":
        cut += result.get("done_reason") == "length"
        source, reply = model + " (local, untuned)", result["message"]["content"].strip()
    elif kind == "hold":
        source, reply = "held", "\n".join("missing: " + q for q in result)
    else:
        source = "phrase"
        refs, lines = {}, []
        for step in result:
            args = [refs.get(a, a) for a in step["args"].split("|")]
            lines.append(step["word"] + "(" + "; ".join(args) + ")")
            refs[step["name"]] = "#" + str(len(lines))
        reply = "\n".join(lines)
    rows.append({"model": source, "node": p["node"], "reply": reply})
with open(out, "w", newline="", encoding="utf-8") as o:
    w = csv.DictWriter(o, ["model", "node", "reply"], lineterminator="\n"); w.writeheader(); w.writerows(rows)
print(model, len(rows), "replies", round(time.time() - t0), "s,", cut, "cut short")