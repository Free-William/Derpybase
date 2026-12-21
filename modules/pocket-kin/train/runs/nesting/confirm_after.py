"""Not part of the sealed test. Round 2 often calls an earlier group *group 2* where the ask says *group 2 result*, so
the joined plan points at nothing. Here that short name is read as the full one, for every arm alike, with no model."""
import collections, json, os, re
import confirm as C, nesting as N
import translator as X
A = {r["id"]: r for r in C.asks()}
by = collections.defaultdict(lambda: [0, 0])
short = collections.Counter()
for r in map(json.loads, open(os.path.join(N.HERE, "confirm-replies.jsonl"), encoding="utf-8")):
    if r["way"] != "pairs":
        continue
    a = A[r["id"]]
    said = [re.sub(r"\*group (\d+)\*", r"*group \1 result*", s) for s in C.tidy(r["said"])]
    short[r["who"]] += said != C.tidy(r["said"])
    b = by[r["who"], a["steps"]]
    b[0] += 1
    b[1] += N.right(X.steps_of(N.join(said) if len(said) > 1 else said[0]), X.steps_of(a["gold"]))
print("plans using the short name:", dict(short))
for w in ("round1", "round2"):
    print(w, *["%d: %d/%d" % (k, by[w, k][1], by[w, k][0]) for k in N.LENGTHS])