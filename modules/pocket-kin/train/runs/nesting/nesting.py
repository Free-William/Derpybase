"""Is there a plan length past which the translator does better on small groups, or with its task kept as rows?
(Will, 2026-12-20)

  python nesting.py build               asks.csv: new questions at set lengths, each with its gold plan
  python nesting.py selftest            the gold survives cutting, joining and the trip through task rows
  python nesting.py run --adapter A     (GPU) trained and untrained, every arm; writes replies.jsonl
  python nesting.py score               scores.csv and summary.csv

A question is a chain: one sentence is one step, in the sentence forms the translator was taught. Only length changes.

arms   flat     the question alone, as in training
       cut N    this file cuts the question every N sentences; each group is translated alone
       split N  the same, but the model is asked to do the splitting
       sheet    the question, the table as DERPYBase rows, the word list and one worked example; answer in step lines
       rows     exactly what sheet shows, but the plan is written as task rows (step, does, needs, uses, gives, done)
       rows cut 3   rows, one group at a time
`sheet` is there so `rows` is compared with the same information, not with less. Groups and task rows become one plan
with no model (`join`, `from_rows`).
"""
import argparse
import collections
import csv
import hashlib
import json
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TRAIN = os.path.dirname(os.path.dirname(HERE))
MODS = os.path.dirname(os.path.dirname(TRAIN))
sys.path[:0] = [TRAIN, os.path.join(MODS, "cloud-trials", "conditions"), os.path.join(MODS, "derpish"),
                os.path.join(MODS, "pocket-kin")]
LENGTHS, EACH, GROUPS = (2, 3, 4, 5, 6, 8, 10, 12), 10, (3, 2)
ASK = "Translate this English task into Derpish step lines:"
THEMES = "bike club|food bank|chess league|tree nursery|radio show|pottery class|ferry line|book swap|choir tour|robot lab".split("|")
THINGS = "parcels|bookings|repairs|letters|photos|recipes|tickets|surveys|permits|rentals|orders|visits".split("|")
TESTS = ("still open|paid in full|marked urgent|seen by staff|from a member|under ten pounds|sent this year|has a photo|"
         "needs two people|checked twice|written by hand|local only|has an address|not yet returned").split("|")
FIELDS = "arrival date|price|weight|due date|length|age|shelf number|finish time".split("|")
JOBS = ("Write a short thank you card|Explain the result to a new helper|Draw a simple poster|Suggest one improvement|"
        "Write a two line summary").split("|")
NUM = "one two three four five six seven eight nine ten eleven twelve".split()
WORDS = [("keep", "only the items a test says yes to; uses: the test"), ("in order of", "sort; uses: the column"),
         ("without repeats", "drop duplicates"), ("first of", "take the first"), ("last of", "take the last"),
         ("count", "how many there are"), ("count different", "how many different things there are"),
         ("each", "read one column from every item; uses: the column"), ("look up", "find one thing under a key; uses: the key"),
         ("add up", "total"), ("group", "put into groups; uses: the column"), ("count each", "how many in each group"),
         ("your way", "any writing, explaining or drawing job; uses: the job")]


# ------------------------------------------------------------------------------------------------ the questions
def chain(rng, n):
    src = rng.choice(THEMES) + " " + rng.choice(THINGS)
    end = rng.choice(["count", "job"] if n < 4 else ["count", "job", "last job", "first job"])
    middle = n - (1 if end in ("count", "job") else 3)
    tests, fields = rng.sample(TESTS, len(TESTS)), rng.sample(FIELDS, len(FIELDS))
    ops, used = [], set()
    for _ in range(middle):
        op = rng.choice([o for o in ("keep", "keep", "keep", "sort", "once") if o not in used])
        if op != "keep":
            used.add(op)
        ops.append((op, tests.pop() if op == "keep" else fields.pop() if op == "sort" else ""))
    if end.endswith(" job"):
        ops += [("sort", fields.pop()), (end.split()[0], "")]
    ops.append(("count", "") if end == "count" else ("job", rng.choice(JOBS)))
    say = {"keep": "Keep entries matching '%s'.", "sort": "Sort by %s ascending.",
           "once": "Remove duplicates in first occurrence order.%s", "first": "Take the first entry.%s",
           "last": "Take the last entry.%s", "count": "Count the remaining entries.%s", "job": "%s."}
    word = {"keep": "keep", "sort": "in order of", "once": "without repeats", "first": "first of", "last": "last of",
            "count": "count", "job": "your way"}
    plan, p = [], src
    for i, (op, a) in enumerate(ops):
        name = "answer" if i == len(ops) - 1 else "step " + NUM[i]
        plan.append((name, word[op], p, a[:1].lower() + a[1:]))
        p = name
    # the table as rows: the columns the question uses and four it doesn't, in a shuffled order
    cols = [(a, "yes/no") for op, a in ops if op == "keep"] + [(a, "sortable") for op, a in ops if op == "sort"]
    cols += [(t, "yes/no") for t in tests[:2]] + [(f, "sortable") for f in fields[:2]]
    rng.shuffle(cols)
    return src, [say[op] % a for op, a in ops], plan, cols


def lines(plan):
    """(gives, word, needs, uses) -> the step lines Pip reads, worded by Derpish's own rows."""
    import pairing as P
    return "\n".join(P.lines_of([{"name": g, "word": w, "args": [n] + ([u] if u else [])} for g, w, n, u in plan]))


def build():
    import translator as X
    rng, out, seen = random.Random(20261220), [], set()
    for n in LENGTHS:
        k = 0
        while k < EACH:
            src, sents, plan, cols = chain(rng, n)
            if (src, *sents) in seen:
                continue
            seen.add((src, *sents))
            gold = lines(plan)
            got = X.steps_of(gold)
            assert got and len(got) == n, (gold, got)
            k += 1
            out.append({"id": "L%02d-%02d" % (n, k), "steps": n, "source": src, "sentences": " | ".join(sents),
                        "plan": json.dumps(plan), "columns": json.dumps(cols)})
    with open(os.path.join(HERE, "asks.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, out[0], lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    print(len(out), "asks")


LONG = {   # what each column means, as the semantic layer would hold it: no hint of which steps to take
    "T03": ("visits", [("person", "key: who came; one person can have many visits"), ("visit", "key: one visit"),
                       ("visit on", "day of the visit"), ("intake", "how the person arrived at the desk, such as ambulance or walk in"),
                       ("earlier leg", "how the person travelled before the desk, when that is known; blank if not"),
                       ("back on", "day the person came back; blank if they did not")]),
    "T08": ("chain", [("line", "key: one line as it was sent"), ("original_control", "key: the claim the line belongs to"),
                      ("control", "key: this version of the claim"), ("received", "day we got the line"),
                      ("type", "original, cancel or replacement"), ("paid", "amount; a cancel takes back what it cancels")]),
    "T09": ("claims", [("claim", "key: one claim"), ("mbi", "the member id on the claim; a person's id can change, see crosswalk"),
                       ("service_date", "day of the service"), ("paid", "amount"),
                       ("crosswalk.old_mbi", "key: the id a person had before"), ("crosswalk.new_mbi", "the id that person has now"),
                       ("crosswalk.effective", "day the new id began")])}


def asks():
    """The ladder, the five flyer questions, and the three held-out questions behind the 44 long plans (they have many
    accepted plans and need programs of their own, so a person or agent reads those answers)."""
    out = []
    with open(os.path.join(HERE, "asks.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            plan = json.loads(r["plan"])
            out.append({"id": r["id"], "steps": int(r["steps"]), "source": r["source"], "sents": r["sentences"].split(" | "),
                        "plan": plan, "gold": lines(plan), "ask": "Use the %s. %s" % (r["source"], r["sentences"].replace(" | ", " ")),
                        "table": [(c, t) for c, t in json.loads(r["columns"])]})
    for i, th in enumerate(("library fair", "garden club", "music festival", "science camp", "art show"), 1):
        plan = [("answer", "each", th + " flyers", "venue")]
        out.append({"id": "F%d" % i, "steps": 1, "source": th + " flyers", "sents": ["Extract the venue from each flyer."], "plan": plan,
                    "gold": lines(plan), "ask": "Use the %s flyers. Extract the venue from each flyer." % th,
                    "table": [("title", "the name of the event"), ("venue", "where the event is"), ("event date", "sortable")]})
    import pairing as P
    tasks = {t["task"]: t for t in P.C.TASKS}
    for t, (name, cols) in LONG.items():
        out.append({"id": t, "steps": "", "source": name, "sents": None, "plan": None, "gold": "", "table": cols,
                    "ask": "%s Inputs: %s." % (tasks[t]["ask"], tasks[t]["data"].replace(";", ", "))})
    return out


# ------------------------------------------------------------------------------------------ plans put together, no model
def join(groups):
    """Groups of step lines into one plan: the last line of group k is called 'group k result', the last of all
    'answer', and every other name gets its group's number so no two groups share one."""
    out = []
    for k, text in enumerate(groups, 1):
        rows = [m for m in (re.match(r"^\s*\d+\.\s*\*([^*]+)\* is (.*)$", x) for x in (text or "").splitlines()) if m]
        if not rows:
            return ""
        last = "answer" if k == len(groups) else "group %d result" % k
        names = {m.group(1): "%s of group %d" % (m.group(1), k) for m in rows}
        names[rows[-1].group(1)] = last
        for m in rows:
            body = re.sub(r"\*([^*]+)\*", lambda r: "*%s*" % names.get(r.group(1), r.group(1)), m.group(2))
            out.append("%d. *%s* is %s" % (len(out) + 1, names[m.group(1)], body))
    return "\n".join(out)


HEAD = "step,does,needs,uses,gives,done"


def from_rows(text):
    """Task rows -> step lines. A row this can't read makes the plan empty: nothing is guessed."""
    import pairing as P
    known = {w for w, _ in WORDS}
    plan = []
    for row in csv.reader([x.strip().strip("`").strip("|") for x in (text or "").splitlines() if re.match(r"^\W*\d+\s*,", x)]):
        row = [c.strip().strip("'\"*") for c in row]
        if len(row) < 5 or row[1].lower() not in known:
            return ""
        plan.append((row[4] or "step %d" % (len(plan) + 1), row[1].lower(), row[2], row[3]))
    if not plan:
        return ""
    two = {"keep", "in order of", "each", "look up", "group", "your way"}
    if any(w in two and not u or not n for _, w, n, u in plan):
        return ""
    try:
        return "\n".join(P.lines_of([{"name": g, "word": w, "args": [n] + ([u] if w in two else [])} for g, w, n, u in plan]))
    except Exception:
        return ""


def to_rows(plan):
    return "\n".join([HEAD] + ["%d,%s,%s,%s,%s,no" % (i, w, n, u, g) for i, (g, w, n, u) in enumerate(plan, 1)])


# ------------------------------------------------------------------------------------------------ does it give the right result
def value(steps, seed):
    """Run a plan on a made-up table. What each test, sort key and duplicate is comes from a hash, so two plans that
    give the same value on several tables do the same job. None if a step isn't one this runner knows."""
    def h(*a):
        return int(hashlib.sha256(repr((seed,) + a).encode()).hexdigest()[:8], 16)

    def tidy(s):
        s = re.sub(r"[^a-z0-9 ]", "", s.lower()).strip()
        return {"venue name": "venue"}.get(s, s)   # the flyers' gold calls that one column by two names
    vals = []
    try:
        for w, args in steps:
            a = args.split("|")
            src = vals[int(a[0][1:])] if a[0].startswith("#") else [h("row", tidy(a[0]), i) % 300 for i in range(400)]
            if w == "your way":
                v = ("did", tidy(a[1]), repr(src))
            elif not isinstance(src, list):
                return None
            elif w in ("keep", "count where"):
                v = [r for r in src if h("test", tidy(a[1]), r) % 5]
                v = len(v) if w == "count where" else v
            elif w == "in order of":
                v = sorted(src, key=lambda r: h("by", tidy(a[1]), r))
            elif w == "each":
                v = [h("column", tidy(a[1]), r) for r in src]
            elif w == "without repeats":
                v = list(dict.fromkeys(src))
            elif w in ("first of", "last of"):
                v = src[0 if w == "first of" else -1]
            elif w in ("count", "count different"):
                v = len(src if w == "count" else set(src))
            else:
                return None
            vals.append(v)
    except (KeyError, IndexError, TypeError, ValueError):
        return None
    return repr(vals[-1]) if vals else None


def right(got, gold):
    return got is not None and all(value(got, s) is not None and value(got, s) == value(gold, s) for s in range(40))


# ------------------------------------------------------------------------------------------------ the prompts
EXAMPLE = ("Use the toy box. Keep entries matching 'has wheels'. Read the colour of each. Count the different colours.",
           [("on wheels", "keep", "toy box", "has wheels"), ("colours", "each", "on wheels", "colour"), ("answer", "count different", "colours", "")])


def table_rows(r):
    return "table,column,means\n" + "\n".join("%s,%s,%s" % (r["source"], c, m.replace(",", ";")) for c, m in r["table"])


def sheet(r, ask, rows):
    say = "\n".join("%s: %s" % w for w in WORDS)
    shown = to_rows(EXAMPLE[1]) if rows else lines(EXAMPLE[1])
    how = ("Write the plan as task rows, one step on each row, under this header: %s\n`does` is one of the words below. "
           "`needs` is the table or what an earlier row gives. The last row gives answer. Reply with the rows only." % HEAD) if rows else \
        ("Write the plan as Derpish step lines, one step on each line, using the words below. Each line may use the table or an "
         "earlier line's name. The last line is answer. Reply with the lines only.")
    return "%s\n\nThe table, as rows:\n%s\n\nWords:\n%s\n\nExample task: %s\n%s\n\nTask: %s" % (how, table_rows(r), say, EXAMPLE[0], shown, ask)


def prefix():
    """The exact words every English-to-steps example starts with."""
    import translator as X
    e = next(e for s in X.english_examples().values() for e in s)
    c = e["messages"][-2]["content"]
    return c[:c.index(ASK) + len(ASK) + 1]


def cuts(r, n):
    ps = [" ".join(r["sents"][i:i + n]) for i in range(0, len(r["sents"]), n)]
    return ["Use the %s. %s" % (r["source"], ps[0])] + ["Use the group %d result. %s" % (k, p) for k, p in enumerate(ps[1:], 1)]


def run(adapter, base, out):
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    import translator as X
    tok = AutoTokenizer.from_pretrained(base)
    q = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.bfloat16)
    model = AutoModelForCausalLM.from_pretrained(base, quantization_config=q, torch_dtype=torch.bfloat16, device_map={"": 0})
    model = PeftModel.from_pretrained(model, adapter).eval()
    system, pre, cache, A = X.system(), prefix(), {}, asks()

    def say(prompts, who, max_new=700, batch=8):
        by = {}
        for p in dict.fromkeys(prompts):
            if (who, p) not in cache:
                ids = tok.apply_chat_template([{"role": "system", "content": system}, {"role": "user", "content": p}],
                                              add_generation_prompt=True, enable_thinking=False, return_dict=False)
                by.setdefault(len(ids), []).append((p, ids))
        for _, rows in sorted(by.items()):
            for k in range(0, len(rows), batch):
                some = rows[k:k + batch]
                ids = torch.tensor([r[1] for r in some], device=model.device)
                with torch.no_grad():
                    got = model.generate(ids, attention_mask=torch.ones_like(ids), max_new_tokens=max_new, do_sample=False,
                                         eos_token_id=tok.eos_token_id, pad_token_id=tok.pad_token_id)
                for (p, _), g in zip(some, got[:, ids.shape[1]:]):
                    cache[who, p] = tok.decode(g, skip_special_tokens=True).strip()
        return [cache[who, p] for p in prompts]

    with open(out, "w", encoding="utf-8", newline="\n") as f:
        def arm(who, way, some, parts, prompt, read, raws=None):
            """parts: for each question, the English of each group. Every group is answered alone, read, then joined."""
            got = iter(say([prompt(r, p) for r, ps in zip(some, parts) for p in ps], who))
            for i, (r, ps) in enumerate(zip(some, parts)):
                said = [next(got) for _ in ps]
                plans = [read(s) for s in said]
                plan = plans[0] if len(plans) == 1 else join(plans)
                f.write(json.dumps({"who": who, "way": way, "id": r["id"], "plan": plan, "parts": ps, "said": said,
                                    "split": raws[i] if raws else None}, ensure_ascii=False) + "\n")
            f.flush()
            print(who, way, flush=True)

        def every(who):
            L, same = [r for r in A if r["sents"]], (lambda s: s)
            def flat(r, p):
                return pre + p
            arm(who, "flat", A, [[r["ask"]] for r in A], flat, same)
            arm(who, "sheet", A, [[r["ask"]] for r in A], lambda r, p: sheet(r, p, False), same)
            arm(who, "rows", A, [[r["ask"]] for r in A], lambda r, p: sheet(r, p, True), from_rows)
            for n in GROUPS:
                arm(who, "cut %d" % n, L, [cuts(r, n) for r in L], flat, same)
            arm(who, "rows cut 3", L, [cuts(r, 3) for r in L], lambda r, p: sheet(r, p, True), from_rows)
            for n in GROUPS:
                raws = say(["Split this English task into groups, in order, of at most %d steps each. Keep every instruction, in its "
                            "own words. Write one group on each line, like this:\nGroup 1: ...\nGroup 2: ...\nDo not translate it.\n\n"
                            "Task: %s" % (n, r["ask"]) for r in A], who)
                found = [[m.group(1).strip() for m in (re.match(r"^\W*Group \d+\W*(.+)$", x) for x in raw.splitlines()) if m] for raw in raws]
                found = [["Use the group %d result. %s" % (k, p) if k else p for k, p in enumerate(ps)] or [r["ask"]] for r, ps in zip(A, found)]
                arm(who, "split %d" % n, A, found, flat, same, raws)

        with torch.no_grad():
            every("trained")
            with model.disable_adapter():
                every("untrained")


# ------------------------------------------------------------------------------------------------ the tables
def score():
    import translator as X
    A = {r["id"]: r for r in asks()}
    rows, by = [], collections.defaultdict(lambda: [0, 0, 0, 0])
    with open(os.path.join(HERE, "replies.jsonl"), encoding="utf-8") as f:
        for r in map(json.loads, f):
            a = A[r["id"]]
            got, gold = X.steps_of(r["plan"]), X.steps_of(a["gold"]) if a["gold"] else None
            same = ok = ""
            if gold:
                same, ok = int(got == gold), int(right(got, gold))
                for i, v in enumerate((1, same, ok, int(got is not None))):
                    by[r["who"], r["way"], a["steps"]][i] += v
            rows.append({"who": r["who"], "way": r["way"], "id": r["id"], "steps": a["steps"], "written": len(got) if got else "",
                         "groups": len(r["parts"]), "pip_reads": int(got is not None), "same_steps": same, "right_result": ok})
    summary = [dict(zip(("who", "way", "steps", "asks", "same_steps", "right_result", "pip_reads"), k + tuple(v))) for k, v in by.items()]
    for name, data in (("scores.csv", rows), ("summary.csv", summary)):
        with open(os.path.join(HERE, name), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, data[0], lineterminator="\n")
            w.writeheader()
            w.writerows(data)
    print("right result, by steps".ljust(24), *["%5d" % n for n in (1,) + LENGTHS])
    for w in dict.fromkeys(k[:2] for k in by):
        print(("%s %s" % w).ljust(24), *["%5s" % ("%d/%d" % (by[w + (n,)][2], by[w + (n,)][0])) for n in (1,) + LENGTHS])


def selftest():
    import translator as X
    n = cut = rowed = told = 0; quiet = collections.Counter()
    for r in asks():
        if not r["plan"]:
            continue
        n += 1
        gold = X.steps_of(r["gold"])
        rowed += X.steps_of(from_rows(to_rows(r["plan"]))) == gold and right(gold, gold)
        ok = True
        for size in GROUPS:
            ps = []
            for i in range(0, len(r["plan"]), size):
                part = [list(s) for s in r["plan"][i:i + size]]
                if i:
                    part[0][2] = "group %d result" % (i // size)
                ps.append(lines(part))
            ok = ok and X.steps_of(join(ps)) == gold
        cut += ok
        if len(r["plan"]) > 1:   # leave out each step in turn: the runner must notice every time
            short = []
            for k in range(len(r["plan"]) - 1):
                p = [list(s) for s in r["plan"]]
                p[k + 1][2] = p[k][2]
                del p[k]
                if right(X.steps_of(lines(p)), gold):
                    short.append((r["plan"][k][1], r["plan"][-1][1]))
            told += not short; quiet.update(short)
    print("prefix", repr(prefix()))
    print(n, "questions; joined back to gold", cut, "; through task rows", rowed, "; every missing step noticed", told, "of", n - 5)
    print("missing steps that change nothing (step, last step):", dict(quiet))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["build", "run", "score", "selftest"])
    ap.add_argument("--adapter", default="")
    ap.add_argument("--base", default="Qwen/Qwen3.5-4B")
    ap.add_argument("--out", default=os.path.join(HERE, "replies.jsonl"))
    x = ap.parse_args()
    if x.cmd == "run":
        run(x.adapter, x.base, x.out)
    else:
        {"build": build, "score": score, "selftest": selftest}[x.cmd]()
