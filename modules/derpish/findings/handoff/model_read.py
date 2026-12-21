"""Fitness test for High Derpish (Will, 2026-12-19): High Derpish must be read correctly by ordinary English-trained
models of every size, so they are the judges. Each prompt gives a model one High line in plain English and the list of
plain Derpish words; the model writes the plain steps. A reply is right when its steps are the ones rows/opens.csv
says the High line opens into (same words in the same order, same inputs; step names are free).

  python3 findings/handoff/model_read.py prompts > findings/handoff/model-read-prompts.csv
  # each box runs every model on every prompt and writes: model,id,reply   (one step per line: word(arg; arg))
  python3 findings/handoff/model_read.py score replies-<box>.csv   # -> per model and per High word: lands / tries
  # replies carry form=open (to prompt; rows with an empty prompt are skipped) or form=choice (to choice_prompt)

Each High word then carries a "lands on how many models" number, the round's fitness score.
"""

import csv
import fractions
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


# a program input reads as a test ("are late") or as a key ("by month"), so each gets natural names (BEAST HDF-8 v3:
# "how many of orders satisfy is late" is not English)
TESTS = {"keep", "count where", "any where", "every where", "share where", "pair up", "up to n tries"}
TEST_NAMES, KEY_NAMES = ["late", "checked", "paid"], ["month", "day", "sender"]

OWN = {"every": [["week", "the count"], ["morning", "the report"], ["month", "the billing"]],
       "when": [["the merge breaks", "the fix"], ["a file arrives", "the import"], ["Priya signs off", "the publish"]],
       "until": [["the song ends", "the loop"], ["the queue is empty", "the import"], ["Friday", "the check"]],
       "ahead of": [["the click", "I come in", "two bars"], ["the reminder", "the meeting", "one hour"], ["the backup", "the update", "ten minutes"]],
       "message": [["Priya", "the code", "email"], ["Codex", "the report", "text"], ["Ana", "the fix", "chat"]],
       "lasting": [["the price hold", "ten days"], ["the freeze", "one week"], ["the discount", "two months"]],
       "because": [["the recount", "the dice were misread"], ["the audit", "we need a record"], ["the fix", "the build broke"]],
       "by": [["the fix", "2024-02-09"], ["the report", "2024-03-01"], ["the review", "2024-12-31"]]}

# Three varied worked examples, none of them a High word's own opening (BEAST HDF-8 butler rerun, 2026-12-19: with one
# example, models copied it into 154 of 720 replies)
EXAMPLE = ("Example 1. Line: whether the number of items in orders is no less than 100\n"
           "count(orders)\nat least(#1; 100)\n\n"
           "Example 2. Line: the year in which the day just before 2024-03-01 falls\n"
           "day before(2024-03-01)\nyear of(#1)\n\n"
           "Example 3. Line: the sum of visits, divided by 250\n"
           "add up(visits)\ndivided by(#1; 250)\n\n")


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
            args = OWN[h][k] if h in OWN else [
                (TEST_NAMES if h in TESTS else KEY_NAMES)[k] if t == "program" else SAMPLES.get(t, SAMPLES["list"])[k]
                for t in takes]
            line = re.sub(r"\{(\d)\}", lambda m: args[int(m.group(1)) - 1], says)
            want = dl.open_steps(T, [dict(name="answer", word=h, args="|".join(args))])
            prompt = ("Rewrite this as plain Derpish steps, one per line, as word(input; input). Use only these "
                      "words; an input is a name you were given or an earlier step written as #1, #2 ...\n%s\n\n%sLine: %s"
                      % (words, EXAMPLE, line))
            text = _text(want)
            # an opening that needs a word the line never says (the "act" field of an act row) can't be answered from
            # the prompt: BEAST found 33 of 72 like that, so those go to the choice form only
            hidden = [q for q in re.findall(r'"([^"]+)"', text) if q.lower() not in line.lower()]
            out.append({"id": "%s-%d" % (h.replace(" ", "-"), k), "high": h, "line": line,
                        "prompt": "" if hidden else prompt, "want": text,
                        **_choice(T, h, args, line, text, k)})
    return out


def _text(steps):
    return " / ".join("%s(%s)" % (s["word"], "; ".join(a.replace("answer ~", "#") for a in s["args"].split("|"))) for s in steps)


def _choice(T, h, args, line, text, k):
    """The multiple-choice form: the right opening and three others with as many inputs, filled with the same names."""
    same = [o for o, rows in sorted(dl.opens(T).items()) if o != h
            and len(set(re.findall(r"\{(\d)\}", " ".join(r["args"] for r in rows)))) == len(args)]
    others = []
    for o in same:
        t = _text(dl.open_steps(T, [dict(name="answer", word=o, args="|".join(args))]))
        if t != text and t not in others:
            others.append(t)
    pick = [others[(k * 3 + i) % len(others)] for i in range(min(3, len(others)))] if others else []
    opts = pick[:]
    opts.insert((len(h) + k) % (len(opts) + 1), text)
    letters = "ABCD"[:len(opts)]
    q = ("Which plain Derpish steps say exactly this line? Answer with the letter only.\nLine: %s\n%s"
         % (line, "\n".join("%s. %s" % (l, o) for l, o in zip(letters, opts))))
    return {"choice_prompt": q, "choice_answer": letters[opts.index(text)]}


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


DATA = {"orders": [3, 8, 5, 2, 7, 4, 8], "visits": [5, 1, 4, 1, 6], "files": [2, 9, 4, 9, 1]}
PROGRAMS = {"late": lambda x: x % 2 == 1, "checked": lambda x: x > 3, "paid": lambda x: x % 3 == 0,
            "month": lambda x: x % 3, "day": lambda x: x % 2, "sender": lambda x: x > 4}


class _Run:
    def one(self, p, x):
        return PROGRAMS[p](x)


def _tables(n=25):
    """The small table first, then n random ones: an answer must match the key on all of them, not by luck on one
    (BEAST HDF-8 v4: 13 of 14 one-table matches failed on other tables)."""
    import random
    rnd = random.Random(611)
    yield DATA
    for _ in range(n):
        yield {k: [rnd.randint(0, 12) for _ in range(rnd.randint(0, 9))] for k in DATA}


def _run(T, steps, data, allowed):
    """Run parsed steps on one table; None when they can't run or use a word not on the prompt's list."""
    env, r = {}, _Run()
    try:
        out = None
        for name, word, args in steps:
            w = T.words.get(word)
            if not w or word not in allowed:
                return None
            vals = []
            for a, slot in zip(args, w["takes"].split("|")):
                a = a.strip()
                if a in env:
                    vals.append(env[a])
                elif slot == "program" and a in PROGRAMS:
                    vals.append(a)
                elif a in data:
                    vals.append(data[a])
                elif a.startswith('"') and a.endswith('"'):
                    vals.append(a[1:-1])
                elif re.fullmatch(r"-?\d+", a):
                    vals.append(int(a))
                elif a in ("visits by month", "orders by day", "files by sender"):
                    base, key = a.split(" by ")
                    vals.append(dl.OPS["group"](r, data[base], key))
                else:
                    vals.append(a)
            out = dl.OPS[w["op"]](r, *vals)
            env[name] = out
        if isinstance(out, dl.Held):
            return ("held",)  # two routes may hold with different notes; both say it can't be worked out
        if isinstance(out, (int, float, fractions.Fraction)) and not isinstance(out, bool):
            out = round(float(out), 9)  # a share as a fraction or a decimal is the same answer
        return ("ok", repr(out))
    except Exception:
        return None


def _same_everywhere(T, got, exp):
    allowed = {w for w, _ in _plain_words(T)}
    for data in _tables():
        a, b = _run(T, got, data, allowed), _run(T, exp, data, allowed)
        if a is None or a != b:
            return False
    return True


def score(T, path):
    want = {p["id"]: p for p in prompts(T)}
    tally = {}
    for r in csv.DictReader(open(path, encoding="utf-8")):
        p = want[r["id"]]
        if r.get("form") == "choice":   # replies to choice_prompt: the first letter A-D in the reply
            m = re.search(r"\b([A-D])\b", r["reply"].upper())
            ok = bool(m) and m.group(1) == p["choice_answer"]
        else:
            if not p["prompt"]:
                continue  # not answerable from the open prompt
            exp = [("#%d" % i, x.split("(")[0], x.split("(", 1)[1].rstrip(")").split("; "))
                   for i, x in enumerate(p["want"].split(" / "), 1)]
            got = _parse_reply(r["reply"])
            ok = _shape(got) == _shape(exp)
            if not ok:  # a different route to the same answer on the small table counts
                ok = _same_everywhere(T, got, [(n, w, [x.strip() for x in args]) for n, w, args in exp])
        t = tally.setdefault((r["model"] + ("/choice" if r.get("form") == "choice" else ""), p["high"]), [0, 0])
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
