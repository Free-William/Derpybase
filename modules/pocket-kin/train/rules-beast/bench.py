# SPDX-License-Identifier: Apache-2.0
"""Run from this directory. Only the train split supplies phrase rows."""
import collections
import csv
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import hearth as H

def split(ask):
    m = re.fullmatch(r"Use the ([^.]+)\. (.+)\.", ask)
    if m:
        return m[1], m[2].split(". ")
    return None, []

def learn(train):
    votes = collections.defaultdict(collections.Counter)
    for ask, steps, _ in train:
        prev, clauses = split(ask)
        if len(clauses) != len(steps):
            continue
        for phrase, step in zip(clauses, steps):
            args = step["args"]
            if args.count(prev) == 1:
                pattern, template = phrase, []
                for arg in args:
                    if arg == prev:
                        template.append("$prev")
                    elif arg and phrase.count(arg) == 1 and "$slot" not in template:
                        pattern = phrase.replace(arg, "$slot")
                        template.append("$slot")
                    else:
                        template.append(arg)
                votes[pattern][step["word"], tuple(template)] += 1
            prev = step["name"]
    for pattern, counts in sorted(votes.items()):
        if len(counts) == 1:
            (word, args), n = counts.most_common(1)[0]
            yield pattern, word, "|".join(args), n

def predict(ask, rules):
    prev, clauses = split(ask)
    result = []
    for i, phrase in enumerate(clauses):
        hits = set()
        for pattern, word, args in rules:
            m = pattern.fullmatch(phrase)
            if m:
                slots = {"$prev": prev, "$slot": m[1] if m.groups() else None}
                hits.add((word, tuple(slots.get(a, a) for a in args)))
        if len(hits) != 1:
            return []
        word, args = hits.pop()
        prev = "answer" if i == len(clauses)-1 else f"temp {i+1}"
        result.append(dict(name=prev, word=word, args=list(args)))
    return result

def key(steps):
    names = {}
    out = []
    for i, s in enumerate(steps):
        out.append((s["word"], [names.get(a, a) for a in s["args"]]))
        names[s["name"]] = i
    return out

def unpack(e, natural):
    ask = e["messages"][1]["content"][len(H.PLAN_ASK):]
    group = "natural" if ask in natural else {"plan steps":"pp3","group steps":"group","long plan steps":"long"}[e["kind"]]
    return ask, json.loads(e["messages"][2]["content"])["steps"], group

def main(data):
    natural = {t["ask"] + (" Inputs: %s." % t["data"].replace(";", ", ") if t["data"] else "")
               for t in H.kin.rows(str(Path(H.COND)/"rows/tasks.csv"))}
    test = [unpack(e, natural) for e in data["test"]]
    held = {a for a, _, _ in test}
    train = [unpack(e, natural) for e in data["train"]]
    train = [x for x in train if x[0] not in held]
    with (HERE/"phrases.csv").open("w", newline="", encoding="utf8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["pattern","word","args","support"])
        w.writerows(learn(train))
    with (HERE/"phrases.csv").open(encoding="utf8") as f:
        rules = [(re.compile(re.escape(r["pattern"]).replace(r"\$slot", r"([^.|*]+)")), r["word"], r["args"].split("|"))
                 for r in csv.DictReader(f)]
    print(len(train), "train", len(rules), "rules")
    counts = collections.defaultdict(collections.Counter)
    with (HERE/"held.jsonl").open("w", encoding="utf8") as f:
        for ask, gold, group in test:
            pred = predict(ask, rules)
            ok = bool(pred) and key(pred) == key(gold)
            for g in ([group,"synthetic"] if group != "natural" else [group]):
                counts[g].update(total=1, covered=int(bool(pred)), correct=int(ok))
            print(json.dumps(dict(group=group, ask=ask, steps=pred, correct=ok)), file=f)
    for g, c in counts.items():
        print(g, dict(c))

if __name__ == "__main__":
    import functools
    import derpish as dl
    dl.pack_index = functools.cache(dl.pack_index)  # frozen shelf for this run
    dl.words_in = functools.cache(dl.words_in)
    H.system = lambda: ""  # persona is unused
    main(H.step_examples())
