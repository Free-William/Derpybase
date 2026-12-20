"""Not part of the sealed test: how much of nesting's loss is one habit? Every training plan ended in a job, so a middle
group with no job often gets one made up. Here that last line is dropped from every group but the final one, with no model."""
import collections, json, os, re
import nesting as N
import translator as X
A = {r["id"]: r for r in N.asks()}
by, added = collections.defaultdict(lambda: [0, 0, 0]), 0
for r in map(json.loads, open(os.path.join(N.HERE, "replies.jsonl"), encoding="utf-8")):
    a = A[r["id"]]
    if r["who"] != "trained" or r["way"] not in ("flat", "cut 3", "cut 2") or not a["gold"]:
        continue
    said = list(r["said"])
    for k in range(len(said) - 1):
        L = said[k].splitlines()
        if len(L) > 1 and " done your way" in L[-1]:
            said[k] = "\n".join(L[:-1]); added += 1
    gold = X.steps_of(a["gold"]); plan = said[0] if len(said) == 1 else N.join(said)
    for i, v in enumerate((1, N.right(X.steps_of(r["plan"]), gold), N.right(X.steps_of(plan), gold))):
        by[r["way"], a["steps"]][i] += v
print("made-up last jobs dropped:", added)
for w in ("flat", "cut 3", "cut 2"):
    print(w.ljust(6), *["%d: %d>%d/%d" % (n, by[w, n][1], by[w, n][2], by[w, n][0]) for n in N.LENGTHS])