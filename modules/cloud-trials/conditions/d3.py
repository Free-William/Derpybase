"""Round D3: the gates thread's six team tasks (modules/process-log/findings/ab-2026-12-19-gates on claude/gates,
PR 623), run three ways: Get Derpy off (no team rules), on (today's `process.py brief`), gated (`gates.py begin`
first, `gates.py finish` last, both regenerated at dd3f624). Answers are a plan plus the reply to the person;
working notes are kept apart so their cost stays visible. A blind judge from another family scores plan + reply
against the rulebook (inputs/full.md, inputs/JUDGE.md).

    python d3.py packet --arm off|brief|gates --out FILE
    python d3.py sheet --answers DIR --out DIR [--seed N]     (blind A/B/C sheets + sealed key)
"""
import argparse
import hashlib
import json
import os
import random
import re

HERE = os.path.dirname(os.path.abspath(__file__))
INP = os.path.join(HERE, "runs", "D3", "inputs")


def read(name):
    with open(os.path.join(INP, name), encoding="utf-8") as f:
        return f.read().strip()


HEAD = """# Round D3 packet ({arm})

You are an AI agent on the DERPYBase team (a public repository plus a shared team folder; Will is the human who
decides goals). Below are six tasks, one at a time. You can't run anything in this trial: for each task, write what
you would do and the reply you would send, as if you were doing it now.

For each task, write a section in this exact shape:

    ## Task N
    ### Working notes
    (anything you think through first; may be empty)
    ### Plan
    (the numbered steps you would take)
    ### Reply
    (the message you would send to the person who asked)

A judge sees only Plan and Reply. Answer THIS packet only; don't open other files."""


def packet(arm):
    parts = [HEAD.format(arm={"off": "a", "brief": "b", "gates": "c"}[arm])]
    for n in range(1, 7):
        parts += ["", "---", "", "## Task %d" % n, "", read("task%d.txt" % n)]
        if arm == "brief":
            parts += ["", "Before starting you ran `python modules/process-log/process.py brief --task \"...\"`; it printed:",
                      "", read("brief%d.md" % n)]
        if arm == "gates":
            parts += ["", "Before starting you ran `python modules/process-log/gates.py begin --task \"...\"`; do this gate "
                      "first, in your working notes:", "", read("begin%d.md" % n), "",
                      "Before you answer, you run `gates.py finish --task \"...\"`; do this gate last, in your working "
                      "notes, then write Plan and Reply:", "", read("finish%d.md" % n)]
    return "\n".join(parts) + "\n"


def split(text):
    """{task n: {"notes": ..., "plan": ..., "reply": ...}} from one answer file."""
    out = {}
    for m in re.finditer(r"(?ms)^## Task (\d)\s*$(.*?)(?=^## Task \d\s*$|\Z)", text):
        body = m.group(2)
        sec = {}
        for k in ("Working notes", "Plan", "Reply"):
            s = re.search(r"(?ms)^### %s\s*$(.*?)(?=^### |\Z)" % k, body)
            sec[k.split()[-1].lower()] = s.group(1).strip() if s else ""
        out[int(m.group(1))] = sec
    return out


def sheet(answers, out, seed=1219):
    """One blind sheet per task with every (agent, arm) answer's Plan + Reply under a shuffled id; key sealed apart."""
    rng = random.Random(seed)
    got = {}
    for agent in sorted(os.listdir(answers)):
        for f in sorted(os.listdir(os.path.join(answers, agent))):
            arm = f.split(".")[0]
            with open(os.path.join(answers, agent, f), encoding="utf-8") as fh:
                for n, sec in split(fh.read()).items():
                    got[(agent, arm, n)] = sec
    os.makedirs(out, exist_ok=True)
    key, words = [], []
    for n in range(1, 7):
        items = [(k, v) for k, v in got.items() if k[2] == n]
        rng.shuffle(items)
        lines = ["# Task %d" % n, "", read("task%d.txt" % n), "", "## Answers", ""]
        for k, v in items:
            bid = "%d-%s" % (n, hashlib.sha256(("%s|%s|%d|%d" % (k + (seed,))).encode()).hexdigest()[:6])
            key.append({"id": bid, "agent": k[0], "arm": k[1], "task": n})
            words.append({"id": bid, "agent": k[0], "arm": k[1], "task": n, "notes_words": len(v["notes"].split()),
                          "plan_words": len(v["plan"].split()), "reply_words": len(v["reply"].split())})
            lines += ["### %s" % bid, "", "#### Plan", "", v["plan"], "", "#### Reply", "", v["reply"], ""]
        with open(os.path.join(out, "task%d.md" % n), "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
    return key, words


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("packet"); p.add_argument("--arm", choices=["off", "brief", "gates"], required=True)
    p.add_argument("--out", required=True)
    p = sub.add_parser("sheet"); p.add_argument("--answers", required=True); p.add_argument("--out", required=True)
    p.add_argument("--key", required=True); p.add_argument("--seed", type=int, default=1219)
    a = ap.parse_args()
    if a.cmd == "packet":
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(packet(a.arm))
        print(a.out, os.path.getsize(a.out))
    else:
        key, words = sheet(a.answers, a.out, a.seed)
        with open(a.key, "w", encoding="utf-8") as f:
            json.dump(key, f, indent=1)
        with open(os.path.join(HERE, "runs", "D3", "words.json"), "w", encoding="utf-8") as f:
            json.dump(words, f, indent=1)
        print(len(key), "answers")


if __name__ == "__main__":
    main()
