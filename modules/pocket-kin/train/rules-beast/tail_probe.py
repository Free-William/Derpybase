"""Post-baseline diagnostic only. Could a last free-form request be copied as a 'your way' action?"""
import bench
import csv
import json

def probe(data):
    with open(bench.HERE/"phrases.csv") as f:
        rows = list(csv.DictReader(f))
    assert any(r["word"] == "your way" and r["args"] == "$prev|" + r["pattern"].lower() for r in rows)
    rules = [(bench.re.compile(bench.re.escape(r["pattern"]).replace(r"\$slot", r"([^.|*]+)")),
              r["word"], r["args"].split("|")) for r in rows]
    counts = bench.collections.defaultdict(bench.collections.Counter)
    with open(bench.HERE/"held.jsonl") as held:
        for record, e in zip(held, data["test"], strict=True):
            r = json.loads(record)
            if r["steps"]:
                continue
            ask = r["ask"]
            assert ask == e["messages"][1]["content"][len(bench.H.PLAN_ASK):]
            src, clauses = bench.split(ask)
            if len(clauses) < 2:
                continue
            steps = bench.predict("Use the " + src + ". " + ". ".join(clauses[:-1]) + ".", rules)
            if not steps:
                continue
            steps[-1]["name"] = "tail input"
            steps.append(dict(word="your way", name="answer", args=["tail input", clauses[-1].lower()]))
            gold = json.loads(e["messages"][2]["content"])["steps"]
            counts[r["group"]].update(extra=1, correct=int(bench.key(steps) == bench.key(gold)))
    print(dict(counts))

if __name__ == "__main__":
    bench.H.system = lambda: ""
    probe(bench.H.step_examples())
