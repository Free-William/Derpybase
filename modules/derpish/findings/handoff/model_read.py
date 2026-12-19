"""Fitness test for High Derpish (Will, 2026-12-19): High Derpish must be read correctly by ordinary English-trained
models of every size, so they are the judges. Each prompt gives a model one High line in plain English and the list of
plain Derpish words; the model writes the plain steps. A reply is right when its steps are the ones rows/opens.csv
says the High line opens into (same words in the same order, same inputs; step names are free).

  python3 findings/handoff/model_read.py prompts > findings/handoff/model-read-prompts.csv
  # each box runs every model on every prompt and writes: model,id,reply   (one step per line: word(arg; arg))
  python3 findings/handoff/model_read.py score replies-<box>.csv   # -> per model and per High word: lands / tries

Each High word then carries a "lands on how many models" number, the round's fitness score.
"""

import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import derpish as dl  # noqa: E402

SAMPLES = {"list": ["orders", "visits", "files"], "groups": ["visits by month", "orders by day", "files by sender"],
           "program": ["is late", "is checked", "is paid"], "number": ["100", "250", "40"],
           "thing": ["the fix", "the report", "the review"], "text": ["Priya", "Codex", "Ana"],
           "day": ["2024-02-09", "2024-03-01", "2024-12-31"], "name": ["date", "amount", "sender"]}


def _plain_words(T):
    high = dl.tiers(T)
    return [(r["word"], r["says"]) for r in dl._csv("words.csv", T.rows) if r["word"] not in high]


OWN = {"every": [["week", "the count"], ["morning", "the report"], ["month", "the billing"]],
       "when": [["the merge breaks", "the fix"], ["a file arrives", "the import"], ["Priya signs off", "the publish"]],
       "until": [["the song ends", "the loop"], ["the queue is empty", "the import"], ["Friday", "the check"]],
       "by": [["the fix", "2024-02-09"], ["the report", "2024-03-01"], ["the review", "2024-12-31"]]}

EXAMPLE = ("Example. Line: whether the number of items in orders is no less than 100\n"
           "count(orders)\nat least(#1; 100)\n\n")


def prompts(T, register="butler"):
    """register: butler (High Derpish as verbose English, Will 2026-12-19) or derpish (the words' own says lines, the
    round-1 prompts: BEAST found those were not natural English). One worked example, since with none the models
    copied the word list's layout (BEAST HDF-8, 0 of 360)."""
    words = "\n".join("- %s: %s" % w for w in _plain_words(T))
    out = []
    for h, rows in sorted(dl.opens(T).items()):
        w = {r["word"]: r for r in dl._csv("words.csv", T.rows)}[h]
        takes = w["takes"].split("|")
        says = T.voices.get(("butler", h), w)["says"] if register == "butler" else w["says"]
        for k in range(3):
            args = OWN[h][k] if h in OWN else [SAMPLES.get(t, SAMPLES["list"])[k] for t in takes]
            line = re.sub(r"\{(\d)\}", lambda m: args[int(m.group(1)) - 1], says)
            want = dl.open_steps(T, [dict(name="answer", word=h, args="|".join(args))])
            prompt = ("Rewrite this as plain Derpish steps, one per line, as word(input; input). Use only these "
                      "words; an input is a name you were given or an earlier step written as #1, #2 ...\n%s\n\n%sLine: %s"
                      % (words, EXAMPLE, line))
            out.append({"id": "%s-%d" % (h.replace(" ", "-"), k), "high": h, "line": line, "prompt": prompt,
                        "want": " / ".join("%s(%s)" % (s["word"], "; ".join(a.replace("answer ~", "#") for a in s["args"].split("|")))
                                    for s in want)})
    return out


def _shape(steps):
    """[(word, args)] with earlier steps as #n, so names are free."""
    names, out = {}, []
    for i, (name, word, args) in enumerate(steps, 1):
        out.append((word.strip().lower(), tuple(names.get(a, a).strip().lower() for a in args)))
        names[name] = "#%d" % i
    return out


def _parse_reply(text):
    steps = []
    for i, line in enumerate([l for l in text.splitlines() if "(" in l], 1):
        m = re.match(r"^\s*(?:\d+[.)]\s*)?([a-z ]+?)\s*\((.*)\)\s*$", line.strip().lower())
        if m:
            steps.append(("#%d" % i, m.group(1), [a.strip() for a in m.group(2).split(";")]))
    return steps


def score(T, path):
    want = {p["id"]: p for p in prompts(T)}
    tally = {}
    for r in csv.DictReader(open(path, encoding="utf-8")):
        p = want[r["id"]]
        exp = [("#%d" % i, x.split("(")[0], x.split("(", 1)[1].rstrip(")").split("; "))
               for i, x in enumerate(p["want"].split(" / "), 1)]
        ok = _shape(_parse_reply(r["reply"])) == _shape(exp)
        t = tally.setdefault((r["model"], p["high"]), [0, 0])
        t[0] += ok
        t[1] += 1
    models = sorted({m for m, _ in tally})
    for h in sorted({h for _, h in tally}):
        lands = sum(1 for m in models if tally.get((m, h), [0, 1])[0] == tally.get((m, h), [0, 1])[1] and (m, h) in tally)
        print("%-12s lands on %d of %d models" % (h, lands, len(models)))
    return tally


if __name__ == "__main__":
    T = dl.Language()
    if sys.argv[1] == "prompts":
        rows = prompts(T)
        w = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    else:
        score(T, sys.argv[2])
