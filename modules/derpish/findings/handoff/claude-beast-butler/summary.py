"""Counts behind README.md: python3 summary.py  (writes summary.csv; the right/wrong rule is model_read.py's own)."""
import csv, glob, os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(H)); import model_read as M
T = M.dl.Language(); P = {p["id"]: p for p in M.prompts(T)}; plain = {w for w, _ in M._plain_words(T)}
want = lambda p: M._shape(M._parse_reply("\n".join(p["want"].split(" / "))))
hidden = {i for i, p in P.items() if any(q not in p["prompt"] for q in re.findall(r'"[^"]*"', p["want"]))}
out = []
for f in sorted(glob.glob(H + "/replies-*.csv")):
    R = list(csv.DictReader(open(f, encoding="utf-8"))); n = dict(model=R[0]["model"], prompts=len(R), right=0, all_lines_in_layout=0, and_only_plain_words=0, copies_example=0)
    for r in R:
        S = M._parse_reply(r["reply"]); lines = [l for l in r["reply"].splitlines() if l.strip()]; ok = bool(lines) and len(S) == len(lines)
        n["right"] += M._shape(S) == want(P[r["id"]]); n["all_lines_in_layout"] += ok; n["and_only_plain_words"] += ok and all(s[1] in plain for s in S)
        n["copies_example"] += bool(re.search(r"at least\(#\d+; 100\)", r["reply"]))
    out.append(n)
with open(H + "/summary.csv", "w", newline="", encoding="utf-8") as h:
    w = csv.DictWriter(h, list(out[0]), lineterminator="\n"); w.writeheader(); w.writerows(out)
print(open(H + "/summary.csv").read()); print({k: sum(r[k] for r in out) for k in list(out[0])[1:]})
print("prompts whose answer needs quoted text the prompt never shows:", len(hidden), "of", len(P), sorted({P[i]["high"] for i in hidden}))
print("wanted answers that use at least(..100):", sum("; 100)" in p["want"] and "at least" in p["want"] for p in P.values()))