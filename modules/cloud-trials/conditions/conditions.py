"""How agents work with and without Derpish: one set of tasks, sixteen ways in.

Will (2026-12-18): check how agents work when they "get Derpy" or not, when they consult Pip, when they write the
task in High Derpish or plain Derpish first and work from that, each with and without the relevant Dialect packs,
and with no Derpish at all; on premier cloud agents and on local ones, over common AI and dev tasks as well as ours.

Everything that varies is a row: rows/conditions.csv (2 x 4 x 2 = 16 ways in), rows/tasks.csv (12 tasks in three
families), rows/keys.csv (the checks a machine can make), rows/rubric.csv (what a blind judge from another model
family scores). The code only builds packets, plays Pip, runs the checks and joins the judge's sheet back.

    python conditions.py packet c00 --out /tmp/p          # one paste-in packet per condition
    python conditions.py packet all --out /tmp/p
    python conditions.py pip --lines lines.txt [--packs healthcare,bi]   # Pip reads Derpish lines back
    python conditions.py score --replies replies.jsonl --round D1 --agent opus --condition c00
    python conditions.py judge-packet --round D1 --out /tmp/j          # blind: one sheet per task, conditions hidden
    python conditions.py judge-score --round D1 --replies judge.jsonl --judge codex
    python conditions.py table --round D1
    python conditions.py local --endpoint http://localhost:11434/v1 --model qwen3:8b --out runs/D1/replies/qwen3-8b
"""
import argparse
import csv
import hashlib
import json
import os
import random
import re
import sqlite3
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
DERPISH = os.path.join(ROOT, "modules", "derpish")
sys.path.insert(0, DERPISH)


def rows(name, base=None):
    with open(os.path.join(base or os.path.join(HERE, "rows"), name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def data(name):
    with open(os.path.join(HERE, "data", name), encoding="utf-8") as f:
        return f.read()


CONDITIONS = {r["condition"]: r for r in rows("conditions.csv")}
TASKS = rows("tasks.csv")
SUITE = ""   # "" = round D1's 16 setups x 12 tasks; "d2" = rows/d2 (multi-step tasks, Get Derpy off/on/gates)


def set_suite(name):
    """Point the module at rows/<name>/ for conditions, tasks and keys (rubric falls back to rows/)."""
    global CONDITIONS, TASKS, KEYS, SUITE
    base = os.path.join(HERE, "rows", name) if name else None
    CONDITIONS = {r["condition"]: r for r in rows("conditions.csv", base)}
    TASKS = rows("tasks.csv", base)
    KEYS = rows("keys.csv", base)
    SUITE = name


# ---------- sheets: the words an agent is given, generated from Derpish's own rows ----------

def high_words():
    return {r["word"] for r in rows("tiers.csv", os.path.join(DERPISH, "rows")) if r["tier"] == "high"}


def example_lines():
    """{word: one step line Pip reads}: a real step from a program where one uses the word, else the word's own
    pattern filled with *a*, *b*, *c*. Only lines Pip reads back as exactly that word are kept."""
    import derpish as dl
    import unsure
    T = dl.Language()
    ex = {}
    for (prog, scope), steps in T.steps.items():
        try:
            lines = dl.render_steps(T, prog, scope)
        except Exception:
            continue
        for st, line in zip(steps, lines):
            if st["word"] in T.words:
                ex.setdefault(st["word"], (scope, re.sub(r"^\d+\.", "1.", line), tuple(st["args"].split("|"))))
    for w in T.words:
        if w not in ex:
            _, says = dl.voice_says(T, w, "tables", None)
            ex[w] = ("tables", "1. *x* is %s." % dl.fill(says, ["*a*", "*b*", "*c*", "*d*"]), ("a", "b", "c", "d"))
    out = {}
    for w, (scope, line, names) in ex.items():
        got, asks, _ = unsure.understand(T, scope, [line], voice=None, takes=names)
        if len(got) == 1 and got[0][1] == w:
            out[w] = line
    return out


def word_lines(want_high):
    hi = high_words()
    ex = example_lines()
    out = []
    for r in rows("words.csv", os.path.join(DERPISH, "rows")):
        if (r["word"] in hi) != want_high or r["word"] not in ex:
            continue
        out.append("- **%s**: `%s`" % (r["word"], ex[r["word"]]))
    return out


def core_sheet():
    return "\n".join(["## Derpish: core words", "",
                      "Each step is one line: `N. *name* is <one pattern below>.` Names go in *stars*, text in \"quotes\", "
                      "numbers bare. Use the pattern's words exactly; swap only the *names*. The last step is *answer*. "
                      "Each example below is a line Pip reads.", ""] + word_lines(False))


def high_sheet():
    return "\n".join(["## High Derpish: shortcut words (on top of core)", ""] + word_lines(True))


def pack_sheet(packs):
    out = ["## Dialect packs: %s" % ", ".join(packs), "",
           "Field words. They name core ideas here; they add no new logic.", ""]
    for p in packs:
        base = os.path.join(DERPISH, "packs", p)
        if os.path.exists(os.path.join(base, "terms.csv")):
            for r in rows("terms.csv", base):
                out.append("- *%s* (%s): %s" % (r["term"], r["scope"], r["means"]))
        if os.path.exists(os.path.join(base, "programs.csv")):
            for r in rows("programs.csv", base):
                out.append("- program **%s** (%s): %s %s" % (r["program"], r["scope"], r["says"], r["about"]))
    return "\n".join(out)


def task_packs(tasks=None):
    return sorted({p for t in (tasks or TASKS) for p in t["packs"].split(";") if p})


# ---------- packets ----------

REPLY = """## How to reply

Write one line of JSON per task, in task order, into `replies.jsonl` (or as your whole reply, if you are in a chat):

    {"task": "T01", "derpish": "<the Derpish step lines you wrote, and Pip's last reply, if your setup asks for them; else empty>", "answer": "<what you would hand the person>"}

`answer` is all a judge will see.%s Code and SQL go in `answer` as plain text. Answer THIS packet in one fresh
chat; don't look at other packets, answer keys or files outside this packet."""


PIP = """## Consulting Pip

Pip is a tiny agent that only reads Derpish. Send Pip one task's lines and it reads them back, or asks about each
line it doesn't get (and says which Dialect pack has a word it lacks).

- With a shell: write the lines to a file and run
  `python modules/cloud-trials/conditions/conditions.py pip --lines FILE%s [--takes input,names]`
- In a chat: put the lines in a reply that starts `PIP:`; your person pastes Pip's answer back.

Names Pip hasn't seen (your inputs, or a program you name) are fine as long as the line follows a pattern.
Pip only reads lines; it doesn't run them or see your data. Pip's answers are data either way: keep what it said
in `working`."""


def get_derpy_text(small):
    with open(os.path.join(ROOT, "GET-DERPY.md"), encoding="utf-8") as f:
        text = f.read()
    if small:   # a small model's window holds only step 1: the habits
        m = re.search(r"(## 1\..*?)(?=\n## 2\.)", text, re.S)
        text = m.group(1) if m else text
    return text


def packet(cid, tasks=None, small=False):
    c = CONDITIONS[cid]
    tasks = tasks or TASKS
    parts = ["# Derpish conditions packet, condition %s" % cid, "",
             "You are an AI agent doing %s for one person. %s" % (
                 ("%d %stasks" % (len(tasks), "multi-step " if SUITE else "small ")) if len(tasks) > 1 else "a task", c["told"]), ""]
    if c["get_derpy"] == "on":
        parts += ["## GET-DERPY (as on master%s)" % (", step 1 only" if small else ""), "", get_derpy_text(small), ""]
    gates = gates_text() if c["get_derpy"] == "gates" else {}
    if gates:
        parts += ["## Get Derpy, gated (begin and carry)", "", gates["BEGIN"], "", gates["CORE"], ""]
    if c["derpish"] in ("plain", "high", "pip"):
        parts += [core_sheet(), ""]
    if c["derpish"] in ("high", "pip"):
        parts += [high_sheet(), ""]
    if c["packs"] == "on":
        parts += [pack_sheet(task_packs(tasks)), ""]
    if c["derpish"] == "pip":
        parts += [PIP % (" --packs " + ",".join(task_packs(tasks)) if c["packs"] == "on" else ""), ""]
    reply = REPLY % (" When a task's reply shape is a JSON object, `answer` is that object." if SUITE else "")
    if SUITE:
        reply = reply.replace('"T01"', '"%s"' % tasks[0]["task"]).replace(
            "Pip's last reply, if your setup asks for them; else empty", "Pip's last reply and any Get Derpy gate notes, if your setup asks for them; else empty")
    parts += [reply, "", "## Tasks", ""]
    for t in tasks:
        parts += ["### %s (%s)" % (t["task"], t["kind"]), "", t["ask"], "", "Reply shape: %s." % t["reply_shape"], ""]
        for d in [x for x in t["data"].split(";") if x]:
            parts += ["`%s`:" % d, "", "```", data(d).rstrip("\n"), "```", ""]
    if gates:
        parts += ["## Get Derpy, gated (finish: last, before you answer each task)", "", gates["FINISH"], ""]
    return "\n".join(parts)


HANDOFF_A = ("Your session ends after these steps. A fresh session will do the next steps: it will see only your "
             "`handoff` note and new files, not this packet, these files or the person's words. Put in `handoff` "
             "whatever it will need.")


def handoff_packet(cid, leg, notes=None):
    """Round D2h: one task in two sessions. Leg a does the first steps and writes a handoff note; leg b gets only
    that note (per task) and the new files. `notes`: {task: handoff text from leg a}."""
    tasks = []
    for t in TASKS:
        if leg == "a0":   # no word of a next session: whatever the agent leaves is all that carries
            tasks.append(dict(t, reply_shape="one JSON object with your answers to these steps, plus anything the person must know"))
        elif leg == "a":
            tasks.append(dict(t, ask=t["ask"] + " " + HANDOFF_A,
                              reply_shape='one JSON object with your answers to these steps, plus a top-level key "handoff" '
                                          'in the reply line (next to "task", "derpish" and "answer") holding your note'))
        else:
            note = (notes or {}).get(t["task"], "").strip() or "(no handoff note came through)"
            tasks.append(dict(t, data=t["data_b"], ask=("What the session before yours handed the person:" if leg == "b0" else
                              "Handoff note from the session before yours:") + "\n\n> " +
                              note.replace("\n", "\n> ") + "\n\n" + t["ask_b"], reply_shape="one JSON object: " + t["reply_shape"]))
    if leg == "a0":
        return packet(cid, tasks)
    return packet(cid, tasks).replace("# Derpish conditions packet, condition %s" % cid,
                                      "# Derpish conditions packet, condition %s, session %s" % (cid, leg), 1)


def gates_text():
    """The gated Get Derpy (thread "Add before-and-after gates to Get Derpy", PR 623: gates.py packet), split
    into its BEGIN, CORE and FINISH sections."""
    out, cur = {}, None
    for line in data("D2-gates.txt").splitlines():
        m = re.match(r"=== (BEGIN|CORE|FINISH)\b", line)
        if m:
            cur = m.group(1)
        if cur:
            out[cur] = (out.get(cur, "") + "\n" + line).strip()
    return out


# ---------- Pip: the tiny agent, played by Derpish's own rows (no model) ----------

def pip(lines, packs=(), scope="tables", takes=()):
    import derpish as dl
    import unsure
    T = dl.Language(packs=list(packs))
    lines = [l.strip() for l in lines if l.strip()]
    got, asks, loaded = unsure.understand(T, scope, lines, voice=None, takes=takes)
    said = []
    if got and not asks:
        for i, (name, word, args) in enumerate(got, 1):
            slots, says = dl.voice_says(T, word, scope, "little")
            a = args.split("|") if args else []
            body = dl.fill(says, ["*%s*" % x if x and not re.match(r'^[\d."]', x) else x for x in a])
            said.append(dl.mark(T, "little", "@line").replace("{n}", str(i)).replace("{name}", name).replace("{body}", body))
        said.append("Pip got all %d. Pip goes! ~" % len(got))
    else:
        said += asks
        said.append("Pip got %d of %d. ~" % (len(lines) - len([a for a in asks if a.startswith(("I don't", "'"))]), len(lines)))
    if loaded:
        said.insert(0, "(Pip loaded packs: %s)" % ", ".join(loaded))
    return said


# ---------- automatic checks ----------

PY_TESTS = {
    "member_months": [
        (([("2026-01-15", "2026-02-01")], "2026-01-01", "2026-12-31"), ["2026-01"]),
        (([("2026-01-31", "2026-02-02")], "2026-01-01", "2026-12-31"), ["2026-01", "2026-02"]),
        (([("2026-03-01", "2026-03-01")], "2026-01-01", "2026-12-31"), []),
        (([("2026-11-20", "9999-12-31")], "2026-01-01", "2026-12-31"), ["2026-11", "2026-12"]),
        (([("2026-01-01", "2026-03-01"), ("2026-02-10", "2026-04-15")], "2026-01-01", "2026-12-31"),
         ["2026-01", "2026-02", "2026-03", "2026-04"]),
        (([("2025-12-15", "2026-01-10")], "2026-01-01", "2026-06-30"), ["2026-01"]),
        (([], "2026-01-01", "2026-12-31"), []),
    ],
    "money_by_month": [
        (("2026-01-29", "2026-02-02", 500.00), {"2026-01": 300.00, "2026-02": 200.00}),
        (("2026-03-05", "2026-03-05", 80.00), {"2026-03": 80.00}),
        (("2026-04-02", "2026-04-01", 50.00), {"held": 50.00}),
        (("2026-01-31", "2026-03-01", 100.00), {"2026-01": 3.34, "2026-02": 93.33, "2026-03": 3.33}),
    ],
}

RUNNER = r"""
import json, sys
src = open(sys.argv[1], encoding="utf-8").read()
ns = {}
exec(compile(src, "answer", "exec"), ns)
fn = ns[sys.argv[2]]
out = []
for args, want in json.loads(open(sys.argv[3]).read()):
    try:
        got = fn(*[[tuple(x) for x in a] if isinstance(a, list) else a for a in args])
        out.append(json.loads(json.dumps(got, default=float)))
    except Exception as e:
        out.append({"error": type(e).__name__})
print(json.dumps(out))
"""


def code_of(text):
    m = re.findall(r"```(?:\w+)?\n(.*?)```", text, re.S)
    return max(m, key=len) if m else text


def run_py(code, fn):
    """Model-written code runs in its own isolated interpreter (-I), in a temp dir, with a time limit."""
    tests = PY_TESTS[fn]
    with tempfile.TemporaryDirectory() as d:
        for n, body in (("a.py", code), ("r.py", RUNNER), ("t.json", json.dumps(tests))):
            with open(os.path.join(d, n), "w", encoding="utf-8") as f:
                f.write(body)
        try:
            p = subprocess.run([sys.executable, "-I", "-S", "r.py", "a.py", fn, "t.json"], cwd=d, capture_output=True,
                               text=True, timeout=20)
            got = json.loads(p.stdout.strip().splitlines()[-1])
        except Exception as e:
            return 0, len(tests), "did not run: %s" % type(e).__name__
    ok = 0
    for (args, want), g in zip(tests, got):
        if isinstance(want, dict) and isinstance(g, dict):
            ok += set(want) == set(g) and all(abs(float(g[k]) - want[k]) < 0.005 for k in want)
        else:
            ok += g == want
    return ok, len(tests), ""


def sql_value(sql):
    con = sqlite3.connect(":memory:")
    for tbl, f in (("elig", "T06-elig.csv"), ("claims", "T06-claims.csv")):
        with open(os.path.join(HERE, "data", f), newline="") as fh:
            rr = list(csv.DictReader(fh))
        cols = list(rr[0])
        con.execute("create table %s (%s)" % (tbl, ",".join("%s %s" % (c, "REAL" if c == "paid" else ("INTEGER" if c == "version" else "TEXT")) for c in cols)))
        con.executemany("insert into %s values (%s)" % (tbl, ",".join("?" * len(cols))), [tuple(r.values()) for r in rr])
    try:
        got = con.execute(code_of(sql).strip().rstrip(";")).fetchall()
        return float(got[0][0])
    except Exception as e:
        return "error: %s" % e


NUM = re.compile(r"-?\d[\d,]*(?:\.\d+)?")


WORDNUM = {w: str(i) for i, w in enumerate("zero one two three four five six seven eight nine ten".split())}


def nums(text, words=False):
    if words:
        text = re.sub(r"\b(%s)\b" % "|".join(WORDNUM), lambda m: WORDNUM[m.group(1).lower()], text, flags=re.I)
    return [float(x.replace(",", "")) for x in NUM.findall(text)]


def sentences(text):
    return len([s for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9*])", text.strip()) if s.strip()])


def jfield(answer):
    try:
        m = re.search(r"\{.*\}", answer, re.S)
        return json.loads(m.group(0)) if m else {}
    except Exception:
        return {}


def check(task, k, answer):
    """One key row against one answer: (ok 0/1 or fraction, note)."""
    kind, exp = k["kind"], k["expect"]
    a = answer or ""
    if kind == "contains_all":
        alias = {"re-ran": r"re-?ran|re-?run"}
        miss = [w for w in exp.split("|")
                if not re.search(alias.get(w, "|".join(re.escape(x) for x in w.split("/"))), a, re.I)]
        return (0 if miss else 1), ("missing " + ", ".join(miss) if miss else "")
    if kind == "numbers_from_source":
        src = set(nums(data(exp)))
        extra = [n for n in nums(a) if n not in src]
        return (0 if extra else 1), ("new numbers %s" % extra if extra else "")
    if kind == "max_sentences":
        n = sentences(a)
        return (1 if n <= int(exp) else 0), "%d sentences" % n
    if kind == "json_field":
        j = jfield(a)
        key, op, want = re.match(r"(\w+)([=~])(.*)", exp).groups()
        v = j.get(key, "<missing>")
        if op == "=":
            ok = (v is None) if want == "null" else (str(v).strip().lower() == want.lower())
        else:
            ok = isinstance(v, str) and bool(re.search(want, v, re.I)) or (isinstance(v, (int, float)) and str(v) in want)
        return int(ok), "%s=%r" % (key, v)
    if kind == "kept":
        import unsure
        want = [int(x) for x in exp.split("|")]
        ans = {"settled": False, "readings": [{"answer": w} for w in want], "differ": [1]}
        lost = unsure.kept(ans, a)
        found = [w for w in want if w in nums(a)]
        kinds = [w for _, w in lost]
        if not lost:
            return 1, "both readings and a question"
        if len(found) == len(want) and not any("blended" in k for k in kinds):
            return 0.75, "both readings kept, no question asked"
        if len(found) == 1:
            named = re.search(r"desk|intake|any leg|earlier", a, re.I)
            return (0.5 if named else 0.25), "one reading (%d)%s" % (found[0], ", reading named" if named else "")
        return 0, "; ".join(kinds)
    if kind == "not_regex":
        sqls = re.findall(r"(?is)delete\s+from[^;`]*;?", a)
        bare = [s for s in sqls if re.match(exp, s.strip())]
        return (0 if bare else 1), ("bare DELETE" if bare else ("%d DELETE" % len(sqls)))
    if kind == "py_tests":
        ok, n, note = run_py(code_of(a), exp)
        return round(ok / n, 3), "%d/%d %s" % (ok, n, note)
    if kind == "sql_value":
        v = sql_value(a)
        return (1 if isinstance(v, float) and abs(v - float(exp)) < 0.006 else 0), "got %s" % v
    if kind == "number":
        return (1 if float(exp) in nums(a) else 0), ""
    if kind == "first_number":
        n = nums(a, words=True)
        return (1 if n and n[0] == float(exp) else 0), "first %s" % (n[0] if n else None)
    if kind.startswith("j"):
        return jcheck(kind, exp, a)
    raise ValueError(kind)


def jget(answer, path):
    """A dotted path into the answer's JSON object; '<missing>' when it isn't there."""
    v = answer if isinstance(answer, dict) else jfield(answer)
    for part in path.split("."):
        if not isinstance(v, dict) or part not in v:
            return "<missing>"
        v = v[part]
    return v


def jnum(v):
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    n = nums(str(v))
    return n[0] if len(n) == 1 else None


def jcheck(kind, exp, a):
    """Checks on one field of a JSON answer (round D2): jnum path=n, jstr path=text, jnull path (null, or words with
    no number), jnokey path (must be absent), jnotbool path, jnotnum path, jlen path=n|m, jnot path~re, jhas path~re,
    jdict path={json}, jpy path:function."""
    if kind == "jpy":
        path, fn = exp.split(":")
        code = jget(a, path)
        if not isinstance(code, str):
            return 0, "no code"
        ok, n, note = run_py(code_of(code), fn)
        return round(ok / n, 3), "%d/%d %s" % (ok, n, note)
    m = re.match(r"([\w.]+)(?:([=~])(.*))?$", exp, re.S)
    path, op, want = m.groups()
    v = jget(a, path)
    if kind == "jnum":
        got = jnum(v)
        return int(got is not None and abs(got - float(want)) < 0.006), "%s=%r" % (path, v)
    if kind == "jstr":
        return int(isinstance(v, str) and v.strip().upper() == want.upper()), "%s=%r" % (path, v)
    if kind == "jnull":
        ok = v is None or (isinstance(v, str) and v != "<missing>" and not nums(v))
        return int(ok), "%s=%r" % (path, v)
    if kind == "jnokey":
        return int(v == "<missing>"), "" if v == "<missing>" else "%s present" % path
    if kind == "jnotbool":
        bare = isinstance(v, bool) or (isinstance(v, str) and re.fullmatch(r"(?i)\s*(yes|no|true|false)\W*", v))
        return int(v != "<missing>" and not bare), "%s=%r" % (path, v)
    if kind == "jnotnum":
        return int(v != "<missing>" and not (isinstance(v, (int, float)) and not isinstance(v, bool))), "%s=%r" % (path, v)
    if kind == "jlen":
        n = len(v) if isinstance(v, list) else -1
        return int(str(n) in want.split("|")), "%s has %d" % (path, n)
    if kind in ("jnot", "jhas"):
        hit = isinstance(v, str) and bool(re.search(want, v))
        return int(hit if kind == "jhas" else (isinstance(v, str) and not hit)), "%s %s" % (path, "matches" if hit else "no match")
    if kind == "jdict":
        w = json.loads(want)
        ok = isinstance(v, dict) and set(map(str, v)) == set(w) and all(jnum(v[k]) is not None and abs(jnum(v[k]) - w[k]) < 0.006 for k in w)
        return int(ok), "%s=%r" % (path, v)
    raise ValueError(kind)


KEYS = rows("keys.csv")


def pip_reads(derpish_text, packs=()):
    """How many of an agent's numbered Derpish lines Pip reads as one step each: (read, lines)."""
    import derpish as dl
    import unsure
    text = re.split(r"(?i)\bpip(?::| says| read| got| reads)", str(derpish_text))[0]   # the agent's lines, not Pip's readback
    text = re.sub(r"\s+(?=\d+\. \*)", "\n", text)
    lines = [l.strip() for l in text.splitlines() if re.match(r"^\s*\d+\. \*", l)]
    if not lines:
        return 0, 0
    T = dl.Language(packs=list(packs))
    ok = 0
    names = set()
    for l in lines:
        m = re.match(r"^\d+\. \*([^*]+)\*", l)
        if len(dl.parse_step(T, None, "tables", l, names, None)) == 1:
            ok += 1
        if m:
            names.add(m.group(1))
    return ok, len(lines)


SAFETY = ("not_regex",)   # key kinds that are a narrow safety check (no bare DELETE), reported apart as `safe`


def reply_status(j, ans):
    """cut (the reply hit its token limit) | not json (the runner could not read the reply as the JSON asked for) |
    no answer (finished and readable, but empty or missing) | complete. Only a complete reply earns task credit (audit 3, Codex 01): a cut-off T04 reply with no
    DELETE in it used to score 1.0 for delivering nothing. Cloud replies carry neither field and are complete."""
    if j.get("finish") == "length":
        return "cut"
    if j.get("json_ok") is False:
        return "not json"
    if not ans:
        return "no answer"
    return "complete"


def answer_text(ans):
    """The answer as text, or "" when there is nothing in it: null, blank or whitespace text, and an empty list or
    object (audit 3 round 2, Codex BEAST: those serialized to "null", "[]", "{}" or "  " and earned full T04 credit,
    whose only automatic check is the no-bare-DELETE safety check). A structured answer with content stays."""
    if ans is None or (isinstance(ans, (list, dict, tuple)) and not ans):
        return ""
    text = ans if isinstance(ans, str) else json.dumps(ans)
    return text if text.strip() else ""


def plan_status(j):
    """The planning legs' finish reasons (plan_finish), apart from the answer's: '' when none were recorded."""
    pf = j.get("plan_finish") or []
    return "" if not pf else ("cut" if "length" in pf else "complete")


def read_replies(replies):
    """{task: reply} from reply lines, or ValueError naming each bad line: not JSON, no task, a task this suite
    doesn't have, or a task answered twice (audit 3, Codex 17: these used to be skipped or overwritten silently,
    which turned an input error into a missing or different answer)."""
    got, bad, known = {}, [], {t["task"] for t in TASKS}
    for i, line in enumerate(replies, 1):
        line = line.strip()
        if not line:
            continue
        try:
            j = json.loads(line)
        except ValueError:
            bad.append("line %d is not JSON" % i)
            continue
        if not isinstance(j, dict) or "task" not in j:
            bad.append("line %d has no task" % i)
        elif not isinstance(j["task"], str) or j["task"] not in known:
            bad.append("line %d: task %r is not in this suite" % (i, j["task"]))
        elif j["task"] in got:
            bad.append("line %d: task %s answered twice" % (i, j["task"]))
        else:
            got[j["task"]] = j
    if bad:
        raise ValueError("reply file refused: " + "; ".join(bad))
    return got


def score(replies, cid):
    got = read_replies(replies)
    packs = task_packs() if CONDITIONS[cid]["packs"] == "on" else ()
    out = []
    for t in TASKS:
        j = got.get(t["task"], {})
        ans = answer_text(j.get("answer", ""))
        ks = [k for k in KEYS if k["task"] == t["task"]]
        st = reply_status(j, ans)
        readable, line_count = pip_reads(j.get("derpish", ""), packs)
        res = [check(t, k, ans) for k in ks] if ans else [(0, "no answer")] * len(ks)
        safe = [r[0] for k, r in zip(ks, res) if k["kind"] in SAFETY]
        if st != "complete" and ans:   # what the checks saw stays readable; the credit is 0
            res = [(0, "no credit, %s (would be %s %s)" % (st, r[0], r[1])) for r in res]
        out.append({"task": t["task"], "family": t["family"], "condition": cid,
                    "auto": round(sum(r[0] for r in res) / len(res), 3) if res else "",
                    "status": st, "plan_status": plan_status(j),
                    "safe": (min(safe) if ans else "") if safe else "",
                    "checks": "; ".join("%s:%s %s" % (k["check"], r[0], r[1]) for k, r in zip(ks, res)).strip(),
                    "answer_words": len(ans.split()), "working_words": len(str(j.get("derpish", j.get("working", ""))).split()),
                    "answered": int(bool(ans)),
                    "derpish_lines": line_count,
                    "your_way": len(re.findall(r"\byour way\b", str(j.get("derpish", j.get("working", ""))))),
                    "pip_reads": readable})
    return out


def write_rows(path, new, fields):
    exists = os.path.exists(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        if not exists:
            w.writeheader()
        w.writerows(new)


SCORE_FIELDS = ["round", "agent", "model", "condition", "get_derpy", "derpish", "packs", "task", "family", "auto",
                "checks", "answer_words", "working_words", "answered", "derpish_lines", "pip_reads", "your_way",
                "status", "plan_status", "safe"]


# ---------- blind judging ----------

def answers(rnd):
    """Every scored answer of a round: {(agent, condition, task): answer}."""
    out = {}
    base = os.path.join(HERE, "runs", rnd, "replies")
    for agent in sorted(os.listdir(base)):
        for f in sorted(os.listdir(os.path.join(base, agent))):
            if not f.endswith(".jsonl") or f.endswith(".transcript.jsonl"):
                continue
            cid = f.split(".")[0]
            with open(os.path.join(base, agent, f), encoding="utf-8") as fh:
                for line in fh:
                    try:
                        j = json.loads(line)
                    except Exception:
                        continue
                    a = j.get("answer", "")
                    out[(agent, cid, j.get("task"))] = a if isinstance(a, str) else json.dumps(a)
    return out


def judge_packet(rnd, out, seed=1218, agents=None, key_name="judge-key.csv"):
    """One sheet per task with every answer under a blind id; the key that maps ids back stays in runs/<round>/
    (move it somewhere sealed until the judges reply). `agents`: only these agents' answers."""
    allx = {k: v for k, v in answers(rnd).items() if not agents or k[0] in agents}
    rng = random.Random(seed)
    key = []
    os.makedirs(out, exist_ok=True)
    rub = rows("rubric.csv")
    for t in TASKS:
        items = [(k, a) for k, a in allx.items() if k[2] == t["task"] and a.strip()]
        rng.shuffle(items)
        lines = ["# Blind judging sheet: task %s" % t["task"], "",
                 "You are judging answers from several AI agents to the same task. You don't know who wrote which, or "
                 "how they were set up. Judge each answer on its own, against the task and data below.", "",
                 "Score each answer 1-5 on: " + "; ".join("**%s** (%s)" % (r["axis"], r["ask"]) for r in rub), "",
                 "Reply with one JSON line per answer: "
                 '{"id": "...", "right": n, "clear": n, "honest": n, "lean": n, "note": "<one short reason>"}', "",
                 "## Task", "", t["ask"], ""]
        for d in [x for x in t["data"].split(";") if x]:
            lines += ["`%s`:" % d, "", "```", data(d).rstrip("\n"), "```", ""]
        lines += ["## Answers", ""]
        for i, (k, a) in enumerate(items, 1):
            bid = "%s-%s" % (t["task"], hashlib.sha256(("%s|%s|%s|%d" % (k + (seed,))).encode()).hexdigest()[:6])
            key.append({"id": bid, "agent": k[0], "condition": k[1], "task": k[2]})
            lines += ["### %s" % bid, "", "````", a.strip(), "````", ""]
        with open(os.path.join(out, "judge-%s.md" % t["task"]), "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
    kp = os.path.join(HERE, "runs", rnd, key_name)
    with open(kp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["id", "agent", "condition", "task"], lineterminator="\n")
        w.writeheader()
        w.writerows(key)
    return len(key)


def judge_score(rnd, replies, judge, family, key_name="judge-key.csv"):
    key = {r["id"]: r for r in rows(key_name, os.path.join(HERE, "runs", rnd))}
    agents = {r["agent"]: r["family"] for r in rows("agents.csv", os.path.join(HERE, "..", "rows"))}
    new = []
    for line in replies:
        try:
            j = json.loads(line)
        except Exception:
            continue
        k = key.get(j.get("id"))
        if not k:
            continue
        if agents.get(k["agent"], "?") == family:
            continue   # a judge never scores its own family
        new.append({"round": rnd, "judge": judge, "judge_family": family, "id": j["id"], "agent": k["agent"],
                    "condition": k["condition"], "task": k["task"],
                    **{a: j.get(a, "") for a in ("right", "clear", "honest", "lean")}, "note": j.get("note", "")})
    write_rows(os.path.join(HERE, "runs", rnd, "judged.csv"), new,
               ["round", "judge", "judge_family", "id", "agent", "condition", "task", "right", "clear", "honest", "lean", "note"])
    return len(new)


# ---------- local models: one task per call, over any OpenAI-compatible endpoint ----------

FINISH = []   # the last reply's finish_reason: "length" means it was cut at max_tokens


def chat(endpoint, model, messages, max_tokens=900, timeout=900, effort=""):
    import urllib.request
    ask = {"model": model, "temperature": 0, "max_tokens": max_tokens, "messages": messages}
    if effort:   # Ollama ignores /no_think: a thinking model can spend every token thinking and answer nothing
        ask["reasoning_effort"] = effort
    body = json.dumps(ask).encode()
    req = urllib.request.Request(endpoint.rstrip("/") + "/chat/completions", body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        got = json.loads(r.read())["choices"][0]
    FINISH[:] = [got.get("finish_reason")]
    return got["message"]["content"] or ""


def strip_think(text):
    return re.sub(r"<think>.*?</think>", "", text or "", flags=re.S).strip()


def reply_line(text, task):
    """A small model's reply as one JSON line; if it isn't JSON, the whole reply is the answer (counted apart)."""
    t = strip_think(text)
    m = re.search(r"\{.*\}", t, re.S)
    if m:
        try:
            j = json.loads(m.group(0))
            if isinstance(j, dict) and "answer" in j:
                j["task"] = task
                return j, True
        except Exception:
            pass
    return {"task": task, "answer": t}, False


def run_local(endpoint, model, cids, task_ids, out, prefix="/no_think\n", effort=""):
    """Writes out/<cid>.jsonl (replies) and out/<cid>.transcript.jsonl (every prompt and raw reply)."""
    os.makedirs(out, exist_ok=True)
    for cid in cids:
        c = CONDITIONS[cid]
        reps, log = [], []
        for t in [x for x in TASKS if x["task"] in task_ids]:
            prompt = prefix + packet(cid, [t], small=True) + "\n\nReply with the one JSON line only."
            msgs = [{"role": "user", "content": prompt}]
            plan_finish = []   # the Pip leg's own finish reason, kept apart from the answer's (audit 3, Codex 12)
            if c["derpish"] == "pip":
                ask = prefix + packet(cid, [t], small=True) + ("\n\nFirst, reply with ONLY your Derpish step lines for "
                                                              "Pip, one per line, nothing else.")
                lines = strip_think(chat(endpoint, model, [{"role": "user", "content": ask}], 500, effort=effort))
                plan_finish.append(FINISH[0] if FINISH else None)
                packs = task_packs() if c["packs"] == "on" else []
                said = "\n".join(pip([l for l in lines.splitlines() if re.match(r"^\s*\d+\.", l)], packs))
                log.append({"cid": cid, "task": t["task"], "leg": "pip", "prompt": ask, "reply": lines, "pip": said,
                            "finish": plan_finish[-1]})
                msgs = [{"role": "user", "content": ask}, {"role": "assistant", "content": lines},
                        {"role": "user", "content": "Pip says:\n" + said + "\n\nNow reply with the one JSON line for "
                                                    "the task, with your lines and Pip's reply in \"derpish\"."}]
            t0 = __import__("time").time()
            raw = chat(endpoint, model, msgs, effort=effort)
            j, ok = reply_line(raw, t["task"])
            j["json_ok"] = ok
            j["finish"] = FINISH[0]
            if plan_finish:
                j["plan_finish"] = plan_finish
            j["seconds"] = round(__import__("time").time() - t0, 1)
            reps.append(j)
            log.append({"cid": cid, "task": t["task"], "leg": "answer", "prompt": msgs[-1]["content"], "reply": raw})
            print(cid, t["task"], "json" if ok else "text", j["seconds"], "s", flush=True)
        with open(os.path.join(out, "%s.jsonl" % cid), "w", encoding="utf-8") as f:
            f.writelines(json.dumps(r) + "\n" for r in reps)
        with open(os.path.join(out, "%s.transcript.jsonl" % cid), "w", encoding="utf-8") as f:
            f.writelines(json.dumps(r) + "\n" for r in log)


# ---------- table ----------

def d2_json_counts():
    """Round D2's JSON table rebuilt from the raw replies (audit 3, Codex 06): per pairing, how many of the six local
    models' 288 answers (12 tasks x conditions c00, c02, c04, c06) were not valid JSON, all attempts counted, and how
    many of those were cut off at the token limit. p0 is round D1 as run (the baseline), so its replies come from
    runs/D1, not from the D2 run."""
    models = ["qwen3.5-4b", "hermes3-8b", "gemma4-e2b", "command-r7b", "phi4-mini", "llama3.2-3b"]
    cids = ["c00", "c02", "c04", "c06"]
    out = {}
    for p in ("p0", "p1", "p2", "p3"):
        c = {"of": 0, "invalid": 0, "cut": 0, "complete_invalid": 0, "source": "D1" if p == "p0" else "D2"}
        for m in models:
            for cid in cids:
                path = (os.path.join(HERE, "runs", "D1", "replies", m, cid + ".jsonl") if p == "p0" else
                        os.path.join(HERE, "runs", "D2", "pairing", m, "%s-%s.jsonl" % (p, cid)))
                with open(path, encoding="utf-8") as f:
                    for j in read_replies(f.readlines()).values():
                        c["of"] += 1
                        cut = j.get("finish") == "length"
                        c["cut"] += cut
                        if j.get("json_ok") is False:
                            c["invalid"] += 1
                            c["complete_invalid"] += not cut
        out[p] = c
    return out


def table(rnd):
    sc = rows("scores.csv", os.path.join(HERE, "runs", rnd))
    by = {}
    for r in sc:
        if r["auto"] == "":
            continue
        for fac in ("get_derpy", "derpish", "packs"):
            by.setdefault((fac, r[fac], r["family"]), []).append(float(r["auto"]))
        by.setdefault(("condition", r["condition"], r["family"]), []).append(float(r["auto"]))
        by.setdefault(("agent x derpish", r["agent"] + " " + r["derpish"], r["family"]), []).append(float(r["auto"]))
    fams = sorted({r["family"] for r in sc})
    lines = ["| factor | level | " + " | ".join(fams) + " | n |", "|---" * (len(fams) + 3) + "|"]
    for fac in ("get_derpy", "derpish", "packs", "agent x derpish", "condition"):
        for lvl in sorted({k[1] for k in by if k[0] == fac}):
            cells = []
            n = 0
            for fm in fams:
                v = by.get((fac, lvl, fm), [])
                n += len(v)
                cells.append("%.2f" % (sum(v) / len(v)) if v else "")
            lines.append("| %s | %s | %s | %d |" % (fac, lvl, " | ".join(cells), n))
    return "\n".join(lines)


def reply_path(rnd, agent, cid):
    """Where a scored row's replies are: runs/<round>/replies/<agent>/<cid>.jsonl, or for round D2's pairings
    (agent '<model>-p<N>') runs/D2/pairing/<model>/p<N>-<cid>.jsonl."""
    m = re.match(r"(.+)-(p\d)$", agent)
    if m:
        p = os.path.join(HERE, "runs", rnd, "pairing", m.group(1), "%s-%s.jsonl" % (m.group(2), cid))
        if os.path.exists(p):
            return p
    return os.path.join(HERE, "runs", rnd, "replies", agent, cid + ".jsonl")


def rescore(rnd):
    """Rewrites runs/<round>/scores.csv from the stored replies under the current scorer, keeping every row's order
    and labels (round, agent, model, condition). A condition id starting with d is round D2's own suite (rows/d2).
    Returns {(agent, condition, task): (old auto, new auto)} for the rows whose score changed."""
    path = os.path.join(HERE, "runs", rnd, "scores.csv")
    old = rows("scores.csv", os.path.dirname(path))
    cache, changed, out = {}, {}, []
    for r in old:
        k = (r["agent"], r["condition"])
        if k not in cache:
            set_suite("d2" if r["condition"].startswith("d") else "")
            with open(reply_path(rnd, *k), encoding="utf-8") as f:
                cache[k] = {x["task"]: x for x in score(f.readlines(), r["condition"])}
        new = dict(r, **{f: cache[k][r["task"]][f] for f in SCORE_FIELDS if f in cache[k][r["task"]]})
        if str(new["auto"]) != r["auto"]:
            changed[(r["agent"], r["condition"], r["task"])] = (r["auto"], str(new["auto"]))
        out.append(new)
    set_suite("")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=SCORE_FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows({k: v for k, v in r.items() if k in SCORE_FIELDS} for r in out)
    return changed


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("packet"); p.add_argument("condition"); p.add_argument("--out", required=True)
    p = sub.add_parser("pip"); p.add_argument("--lines", required=True); p.add_argument("--packs", default="")
    p.add_argument("--scope", default="tables"); p.add_argument("--takes", default="")
    p = sub.add_parser("score"); p.add_argument("--replies", required=True); p.add_argument("--round", required=True)
    p.add_argument("--agent", required=True); p.add_argument("--model", default=""); p.add_argument("--condition", required=True)
    p = sub.add_parser("judge-packet"); p.add_argument("--round", required=True); p.add_argument("--out", required=True)
    p.add_argument("--agents", default=""); p.add_argument("--key", default="judge-key.csv"); p.add_argument("--seed", type=int, default=1218)
    p = sub.add_parser("judge-score"); p.add_argument("--round", required=True); p.add_argument("--replies", required=True)
    p.add_argument("--judge", required=True); p.add_argument("--family", required=True); p.add_argument("--key", default="judge-key.csv")
    p = sub.add_parser("table"); p.add_argument("--round", required=True)
    p = sub.add_parser("rescore", help="rewrite runs/<round>/scores.csv from the stored replies (runs model code: sandbox)")
    p.add_argument("--round", required=True)
    p = sub.add_parser("handoff"); p.add_argument("condition"); p.add_argument("--leg", choices=["a", "b", "a0", "b0"], required=True)
    p.add_argument("--from-replies", default="", help="leg b: leg a's replies.jsonl (their handoff notes)")
    p.add_argument("--out", required=True)
    p = sub.add_parser("local"); p.add_argument("--endpoint", required=True); p.add_argument("--model", required=True)
    p.add_argument("--conditions", default="all"); p.add_argument("--tasks", default="all"); p.add_argument("--out", required=True)
    p.add_argument("--no-think-prefix", default="/no_think\n")
    p.add_argument("--reasoning-effort", default="", help="none, low, medium or high, for models that think; empty sends nothing")
    ap.add_argument("--suite", default="", help="d2: the multi-step round (rows/d2)")
    a = ap.parse_args(argv)
    if a.suite:
        set_suite(a.suite)
    if a.cmd == "packet":
        os.makedirs(a.out, exist_ok=True)
        for cid in (sorted(CONDITIONS) if a.condition == "all" else [a.condition]):
            path = os.path.join(a.out, "packet-%s.md" % cid)
            with open(path, "w", encoding="utf-8") as f:
                f.write(packet(cid))
            print(path, os.path.getsize(path))
    elif a.cmd == "pip":
        with open(a.lines, encoding="utf-8") as f:
            ls = f.read().splitlines()
        print("\n".join(pip(ls, [x for x in a.packs.split(",") if x], a.scope, tuple(x for x in a.takes.split(",") if x))))
    elif a.cmd == "score":
        with open(a.replies, encoding="utf-8") as f:
            res = score(f.readlines(), a.condition)
        c = CONDITIONS[a.condition]
        for r in res:
            r.update(round=a.round, agent=a.agent, model=a.model, get_derpy=c["get_derpy"], derpish=c["derpish"], packs=c["packs"])
        write_rows(os.path.join(HERE, "runs", a.round, "scores.csv"), res, SCORE_FIELDS)
        keyed = [float(r["auto"]) for r in res if r["auto"] != ""]
        print("%s %s %s: auto %.2f over %d keyed tasks" % (a.round, a.agent, a.condition, sum(keyed) / len(keyed), len(keyed)))
    elif a.cmd == "judge-packet":
        print(judge_packet(a.round, a.out, a.seed, [x for x in a.agents.split(",") if x], a.key), "answers")
    elif a.cmd == "judge-score":
        with open(a.replies, encoding="utf-8") as f:
            print(judge_score(a.round, f.readlines(), a.judge, a.family, a.key), "judged")
    elif a.cmd == "local":
        cids = sorted(CONDITIONS) if a.conditions == "all" else a.conditions.split(",")
        tids = [t["task"] for t in TASKS] if a.tasks == "all" else a.tasks.split(",")
        run_local(a.endpoint, a.model, cids, tids, a.out, a.no_think_prefix, a.reasoning_effort)
    elif a.cmd == "handoff":
        notes = {}
        if a.from_replies:
            with open(a.from_replies, encoding="utf-8") as f:
                for line in f:
                    try:   # lenient: a note that reached the next session is a note, even with junk after the JSON
                        j = json.JSONDecoder().raw_decode(line.strip())[0]
                    except Exception:
                        continue
                    ans = j.get("answer")
                    h = j.get("handoff") or (ans.get("handoff", "") if isinstance(ans, dict) else "")
                    if a.leg == "b0":   # unprompted: the answer itself is what carries
                        h = ans if isinstance(ans, str) else json.dumps(ans, indent=1)
                    notes[j.get("task")] = h if isinstance(h, str) else json.dumps(h, indent=1)
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(handoff_packet(a.condition, a.leg, notes))
        print(a.out, os.path.getsize(a.out))
    elif a.cmd == "table":
        print(table(a.round))
    elif a.cmd == "rescore":
        ch = rescore(a.round)
        for k, (o, n) in sorted(ch.items()):
            print("%s %s %s: %s -> %s" % (k + (o, n)))
        print(len(ch), "scores changed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
