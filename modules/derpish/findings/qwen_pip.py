"""Qwen translates between a person and Pip, in Derpish; Pip thinks in its rows, does the work, and the rows
write the code.

Each case has six legs:
  1. the person's ask, in plain English
  2. Qwen (the sandbox Space's small model) turns it into one Derpish call for Pip, with the input row
  3. Pip's thoughts: its program's step rows, read in the little voice with the pip skin
  4. what Pip does: each step's value on that input, from the interpreter
  5. Pip's answer in Derpish, then Qwen's reply to the person, which must quote Pip whole (unsure.relayed)
  6. the code the same rows write: Python and SQL from compile.py
A teaching case runs the other way: Qwen tells Pip a new rule in Derpish lines, and unsure.instruct()
either reads each line as one step row or hands back Pip's question.

    python findings/qwen_pip.py --endpoint https://freewilliam-derpybase-sandbox.hf.space/v1 --model qwen3-1.7b
    python findings/qwen_pip.py --offline        # everything but Qwen's turns, to see the scaffold

Writes findings/qwen-pip.md and findings/qwen-pip.json (every prompt and raw reply kept).
"""
import argparse
import csv
import json
import os
import re
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import derpish as dl  # noqa: E402
import unsure  # noqa: E402
import compile as cc  # noqa: E402

DOOR, GROOVY, RET, FS = "door", "music/groovy", "healthcare/returns", "business/food pantry/food safety"
CHANNELS = os.path.join(HERE, "..", "..", "groovy", "loft", "receipt", "talk", "state", "channels.csv")


def returns_row(visit):
    with open(os.path.join(HERE, "..", "rows", "returns.csv"), newline="", encoding="utf-8") as f:
        return next(r for r in csv.DictReader(f) if r["visit"] == visit)


def channel(ch):
    with open(CHANNELS, newline="", encoding="utf-8") as f:
        return next(r for r in csv.DictReader(f) if r["channel"] == ch)


# (ask, program, scope, the input Pip should get, table name for SQL)
CASES = [
    ("Where should my file cat-on-keyboard.png go?", "folder for", DOOR, {"file": "cat-on-keyboard.png"}, "files"),
    ("In my Groovy song, where does the snare channel get sent?", "goes to", GROOVY, {"channel": channel("snare")}, "channels"),
    ("Can we give out this box? It's at 7 degrees and has 3 days left.", "safe to give", FS,
     {"box": {"warmth": 7, "days left": 3}}, "boxes"),
    ("Did visit V015 come back after an ambulance?", "came by ambulance", RET, {"visit": returns_row("V015")}, "visits"),
]
TEACH = ("Pip, music files ending in mp3 or wav should go to a folder called Music.", DOOR)


def menu(T, scopes):
    """What Qwen is told: Pip's programs, what each takes, and how to ask for one in Derpish."""
    out = []
    for (n, s), p in sorted(T.programs.items()):
        if s in scopes:
            out.append('- *%s* takes *%s* (%s). Ask: what *%s* says for <the %s>' % (n, p["takes"], p["about"], n, p["takes"]))
    return "\n".join(out)


UP_V1 = """You pass a person's question to Pip, a tiny helper who only understands Derpish.
Pip knows these programs:
{menu}

Reply with exactly two lines and nothing else:
line 1: the Derpish ask, like: what *folder for* says for *file*
line 2: the input as one JSON object, its key being the thing the program takes, like: {{"file": "notes.txt"}}

The person asks: {ask}"""

# v2 (after run 1, 2026-12-17): the worked example named a real program and input, and a 1.7B model copied it into
# every case. v2 gives placeholders only, and asks it to pick from the list.
UP_V2 = """You pass a person's question to Pip, a tiny helper who only understands Derpish.
Pip knows only these programs. Pick the ONE whose description fits the question:
{menu}

Reply with exactly two lines and nothing else:
what *<program name from the list>* says for *<the thing it takes>*
{{"<the thing it takes>": <the value from the question>}}

The person asks: {ask}"""
# v3 (after run 2 and the cloud trials, 2026-12-17: Qwen, Haiku, Sonnet and Opus all picked the program but sent the
# wrong input, because the prompt never showed the fields): the big agent only picks the program. Pip then asks for
# each value it needs, one at a time, in Derpish, and the big agent answers from the person's words.
UP_V3 = """You pass a person's question to Pip, a tiny helper who only understands Derpish.
Pip knows only these programs. Pick the ONE whose description fits the question:
{menu}

Reply with exactly one line and nothing else:
what *<program name from the list>* says

The person asks: {ask}"""
PIP_ASKS = """Pip, a tiny helper, is working on the person's question and asks you: {q}
Answer with just the value, taken from the person's words, and nothing else. If the person didn't say it, answer: not said

The person asked: {ask}"""
UPS = {"v1": UP_V1, "v2": UP_V2, "v3": UP_V3}
# what Pip asks for in each case (v3), and the answer the person's words give; the rest Pip reads from its own rows
ASKS = {"folder for": [("file", None, "cat-on-keyboard.png")],
        "goes to": [("name", "channel", "snare")],
        "safe to give": [("warmth", "box", "7"), ("days left", "box", "3")],
        "came by ambulance": [("visit", None, "V015")]}


def pip_question(name, of):
    return ("What is the *%s* of the *%s*?" % (name, of)) if of else ("Which *%s*?" % name)

DOWN = """Pip, a tiny helper, answered in Derpish. Tell the person what Pip said.
First copy Pip's words exactly, in quotes. Then add one short plain-English sentence that explains them.
Do not add any number Pip did not say.

Pip's thinking (its steps):
{steps}

Pip said: {said}

The person had asked: {ask}"""

TEACH_P = """Pip, a tiny helper, learns rules as short Derpish step lines. Here is how Pip already sorts files:
{steps}

Write the new rule the person gives as Derpish step lines in exactly that style: numbered, each line
"N. *name*: ...", using only the words seen above. Reply with the lines only.

The person says: {ask}"""


def chat(endpoint, model, prompt, timeout=240):
    body = json.dumps({"model": model, "temperature": 0, "max_tokens": 400,
                       "messages": [{"role": "user", "content": prompt + " /no_think"}]}).encode()
    req = urllib.request.Request(endpoint.rstrip("/") + "/chat/completions", body, {"Content-Type": "application/json"})
    t = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        got = json.load(r)
    text = got["choices"][0]["message"]["content"]
    return re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip(), round(time.time() - t, 1)


def parse_up(text):
    lines = [l.strip().strip("`") for l in text.splitlines() if l.strip() and not l.strip().startswith("```")]
    m = None   # stars are optional: run 1's case 1 named the right program without them
    for l in lines:
        m = re.search(r"what \*?([^*<>]+?)\*? says(?: for|\s*$)", l, re.I)
        if m:
            break
    data = None
    for l in lines[1:]:
        try:
            data = json.loads(l[l.index("{"):l.rindex("}") + 1])
            break
        except ValueError:
            continue
    return (m.group(1).strip() if m else None), data


def word(v):
    """A value the way Pip says it: yes/no for true/false, a quoted word for text."""
    if v is True or v is False:
        return "yes" if v else "no"
    return '"%s"' % v if isinstance(v, str) else dl.show(v)


def steps_values(T, program, scope, inputs):
    trace = []
    ans = dl.run(T, program, scope, inputs, trace)
    return ans, [(n, v) for (p, n, v) in trace if p == program]


def sql_for(T, program, scope, table):
    try:
        return cc.to_sql(T, program, scope, table)
    except cc.NoSQL as e:
        return "-- no SQL yet: %s" % e


def run(endpoint, model, replies=None, prompt="v2", split=False):
    """`replies`: {id: (text, seconds)} from a box that ran prompts.csv; used instead of calling `endpoint`."""
    live = bool(endpoint or replies)

    def ask_qwen(key, prompt):
        if replies is not None:
            return replies[key]
        got = chat(endpoint, model, prompt)
        time.sleep(10)   # the sandbox Space allows 6 asks a minute
        return got

    T = dl.Language(packs=["food-safety"])
    scopes = {DOOR, GROOVY, FS, RET + "/intake", RET + "/any leg"}
    log = {"endpoint": endpoint, "model": model, "prompt": prompt + ("+split" if split else ""), "cases": []}
    for i, (ask, prog, scope, want_in, table) in enumerate(CASES, 1):
        run_scope = scope if T.program(prog, scope) else scope + "/any leg"
        c = {"ask": ask, "program": prog, "scope": run_scope}
        shown = ask
        if split:   # fork tongue-clauses-split: the ask handed over in its pieces (findings/clauses.py)
            import clauses
            shown = "(in pieces) " + " ".join("[%d] %s." % (k, p_) for k, p_ in enumerate(clauses.pieces(ask) or [ask], 1))
        up = UPS[prompt].format(menu=menu(T, scopes), ask=shown)
        c["up_prompt"] = up
        if live:
            c["qwen_up"], c["up_seconds"] = ask_qwen("case%d-up" % i, up)
            c["qwen_program"], c["qwen_input"] = parse_up(c["qwen_up"])
            if prompt == "v3":
                c["pip_asks_for"] = []
                for j, (name, of, want) in enumerate(ASKS[prog], 1):
                    q = pip_question(name, of)
                    got, _ = ask_qwen("case%d-value%d" % (i, j), PIP_ASKS.format(q=q, ask=shown))
                    val = got.strip().strip('".').split("\n")[0].strip()
                    val = re.sub(r"\s*(degrees?|days?)$", "", val, flags=re.I)
                    c["pip_asks_for"].append({"pip asks": q, "answer": got, "right": val.lower() == want.lower()})
            c["picked_right"] = c["qwen_program"] == prog
            if prompt == "v3":
                c["qwen_input"] = {a["pip asks"]: a["answer"] for a in c["pip_asks_for"]}
                c["input_right"] = all(a["right"] for a in c["pip_asks_for"])
            else:
                take = T.program(prog, run_scope)["takes"]
                supplied = c["qwen_input"]
                value = supplied.get(take) if isinstance(supplied, dict) else None
                expected = want_in[take]
                if isinstance(expected, dict):
                    fields = {"channel": ("channel", "kind"), "box": ("warmth", "days left"), "visit": ("visit",)}
                    c["input_right"] = isinstance(value, dict) and all(
                        str(value.get(k)) == str(expected[k]) for k in fields[take])
                else:
                    c["input_right"] = value == expected
        steps = dl.skin(T, "pip", dl.render_steps(T, prog, run_scope, "little"))
        c["pip_thinks"] = steps
        if prog == "came by ambulance":
            ans = unsure.readings(T, prog, [RET + "/intake", RET + "/any leg"], want_in)
            if not ans["settled"]:
                ans["differ"] = [{"visit": want_in["visit"]["visit"]}]   # this one visit is where they part
                for r in ans["readings"]:
                    r["answer"] = word(r["answer"]).strip('"')
            said = unsure.say(T, ans, about="visit", skin_name="pip") if not ans["settled"] else None
            c["readings"] = [(r["scope"], r["answer"]) for r in ans["readings"]]
            _, c["pip_does"] = steps_values(T, prog, run_scope, want_in)
            if said is None:
                said = dl.skin(T, "pip", ["*answer* is %s." % word(ans["readings"][0]["answer"])])[0]
        else:
            got, c["pip_does"] = steps_values(T, prog, run_scope, want_in)
            said = dl.skin(T, "pip", ["*answer* is %s." % word(got)])[0]
        c["pip_does"] = [(n, word(v)) for n, v in c["pip_does"]]
        c["pip_says"] = said
        down = DOWN.format(steps="\n".join(steps), said=said, ask=ask)
        c["down_prompt"] = down
        if live:
            c["qwen_down"], c["down_seconds"] = ask_qwen("case%d-down" % i, down)
            c["relay_problems"] = unsure.relayed(said, c["qwen_down"])
        c["python"] = cc.to_python(T, prog, run_scope)
        c["sql"] = sql_for(T, prog, run_scope, table)
        log["cases"].append(c)
    ask, scope = TEACH
    steps = dl.render_steps(T, "folder for", scope, "little")
    t = {"ask": ask, "prompt": TEACH_P.format(steps="\n".join(steps), ask=ask)}
    if live:
        t["qwen_lines"], t["seconds"] = ask_qwen("teach", t["prompt"])
        lines = [l.strip() for l in t["qwen_lines"].splitlines() if re.match(r"^\s*\d+\.", l)]
        rows, asks = unsure.instruct(T, scope, lines, skin_name="pip", takes=("file",))
        t["pip_reads"] = [tuple(r) for r in rows]
        t["pip_asks"] = asks
    log["teach"] = t
    return log


TRIALS = os.path.join(HERE, "trials.csv")
TRIAL_COLS = ["run", "at", "model", "where", "prompt", "leg", "case", "ok", "kind", "got"]


def trials(log, run_id, at):
    """Every run becomes rows, failures most of all (Will, 2026-12-17: every failed test is useful data).
    leg: up (person to Pip), pip, down (Pip to person), teach. kind names what went wrong, empty when ok."""
    out = []
    for i, c in enumerate(log["cases"], 1):
        if "qwen_up" not in c:
            continue
        kind = "" if c["picked_right"] and c["input_right"] else ("wrong program" if not c["picked_right"] else "wrong input")
        out.append(["up", "case%d" % i, not kind, kind, c["qwen_program"] or ""])
        out.append(["pip", "case%d" % i, True, "", c["pip_says"]])
        probs = c.get("relay_problems") or []
        out.append(["down", "case%d" % i, not probs, "; ".join(probs), ""])
    t = log.get("teach", {})
    if "pip_asks" in t:
        out.append(["teach", "teach", not t["pip_asks"] and bool(t["pip_reads"]), "; ".join(t["pip_asks"]), "%d steps" % len(t["pip_reads"])])
    return [dict(zip(TRIAL_COLS, [run_id, at, log["model"], log["endpoint"], log.get("prompt", "")] + [leg, case, "yes" if ok else "no", kind, got]))
            for leg, case, ok, kind, got in out]


def show(v):
    return "`%s`" % v if v is not None else "(none)"


def write_md(log, path):
    L = ["# Qwen translates for Pip, in Derpish", "",
         "Model: `%s` at %s (temperature 0, thinking off). Every prompt and raw reply is in `qwen-pip.json`." % (log["model"], log["endpoint"]),
         "Pip is not a model: Pip's thoughts are its step rows read in the little voice, and what it does is the interpreter running them.", ""]
    for i, c in enumerate(log["cases"], 1):
        L += ["## %d. %s" % (i, c["ask"]), ""]
        if "qwen_up" in c:
            L += ["**Qwen asks Pip** (%ss):" % c["up_seconds"], "", "```", c["qwen_up"], "```",
                  "Right program: %s. Right input: %s." % ("yes" if c["picked_right"] else "no (%s)" % c["qwen_program"],
                                                         "yes" if c["input_right"] else "no"), ""]
        for a in c.get("pip_asks_for", []):
            L += ["- Pip asks: %s Qwen answers: `%s` (%s)" % (a["pip asks"], a["answer"].strip(), "right" if a["right"] else "wrong")]
        if c.get("pip_asks_for"):
            L += [""]
        L += ["**Pip thinks** (`%s` at `%s`):" % (c["program"], c["scope"]), "", "```"] + c["pip_thinks"] + ["```", "",
              "**Pip does:** " + "; ".join("*%s* = %s" % (n, v) for n, v in c["pip_does"]), ""]
        if c.get("readings"):
            L += ["Two readings: " + "; ".join("%s gives %s" % (s.split("/")[-1], a) for s, a in c["readings"]), ""]
        L += ["**Pip says:** %s" % c["pip_says"], ""]
        if "qwen_down" in c:
            L += ["**Qwen tells the person** (%ss):" % c["down_seconds"], "", "> " + c["qwen_down"].replace("\n", "\n> "), "",
                  "Relay check: %s" % ("passes (Pip quoted whole, nothing added)" if not c["relay_problems"] else "; ".join(c["relay_problems"])), ""]
        L += ["**The code the words write**", "", "```python", c["python"].split("\n\n\n")[-2] if "\n\n\n" in c["python"] else c["python"], "```", "",
              "```sql", c["sql"], "```", ""]
    t = log["teach"]
    L += ["## Teaching Pip: %s" % t["ask"], ""]
    if "qwen_lines" in t:
        L += ["**Qwen tells Pip** (%ss):" % t["seconds"], "", "```", t["qwen_lines"], "```", "",
              "**Pip reads %d line(s) as steps:** %s" % (len(t["pip_reads"]), "; ".join("*%s* = %s(%s)" % r for r in t["pip_reads"]) or "none"),
              "", "**Pip asks back:** " + (" / ".join(t["pip_asks"]) or "nothing"), ""]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--endpoint")
    ap.add_argument("--model", default="qwen3-1.7b")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--prompt", default="v2", choices=sorted(UPS), help="which up-leg prompt (v1 = run 1's)")
    ap.add_argument("--split", action="store_true", help="hand the ask over in its clause pieces (fork tongue-clauses-split)")
    ap.add_argument("--run", help="a name for this run; its rows are added to findings/trials.csv")
    ap.add_argument("--replies", help="replies.csv from a box that ran the prompts (id, reply, model, where, box, seconds)")
    a = ap.parse_args()
    replies = None
    if a.replies:
        with open(a.replies, newline="", encoding="utf-8") as f:
            rs = list(csv.DictReader(f))
        replies = {r["id"]: (re.sub(r"<think>.*?</think>", "", r["reply"], flags=re.S).strip(), r.get("seconds", "")) for r in rs}
        a.model, a.endpoint = rs[0].get("model", a.model), "%s on %s" % (rs[0].get("where", "?"), rs[0].get("box", "?"))
    log = run(None if a.offline else a.endpoint, a.model, replies, a.prompt, a.split)
    name = "qwen-pip-offline" if a.offline else "qwen-pip"
    with open(os.path.join(HERE, name + ".json"), "w", encoding="utf-8") as f:
        json.dump(log, f, indent=1, default=str)
    write_md(log, os.path.join(HERE, name + ".md"))
    print("wrote findings/%s.md" % name)
    if a.run and not a.offline:
        at = max((r.get("at", "") for r in rs), default="") if a.replies else time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        old = list(csv.DictReader(open(TRIALS, newline="", encoding="utf-8"))) if os.path.exists(TRIALS) else []
        if any(r["run"] == a.run for r in old):
            raise SystemExit("run %r is already in trials.csv (append-only: give the new run its own name)" % a.run)
        with open(TRIALS, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, TRIAL_COLS, lineterminator="\n")
            if not old:
                w.writeheader()
            w.writerows(trials(log, a.run, at))
        print("added run %s to findings/trials.csv" % a.run)


if __name__ == "__main__":
    main()
