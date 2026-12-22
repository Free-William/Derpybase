# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""How models put Derpish steps in order, and how they adapt when the person adds or changes something mid-chat.

Each task (rows/tasks.csv) is an everyday workflow ask with order rules in it, plus a follow-up turn (a late step,
a correction, a reversed order). The writer replies with Derpish step lines, one word per line:

    checked = ask("Priya", "check the post")
    publish = hand to("Ana", "publish the post")
    flow = then(checked, publish)

Derpish runs steps by name, not by line (Env.get is lazy), so the ONLY order a program has is what its rows say:
a step that uses another step's name comes after it, and then(a, b) puts a before b. The scorer builds that order
and checks each rule in rows/constraints.csv against it, tagging every miss with one kind (rows/kinds.csv).

    python order.py prompts            # rows/prompt-turn1.txt etc. for a box or cloud agent
    python order.py run --endpoint URL --model M --run NAME   # two-turn chat against an OpenAI-shaped endpoint
    python order.py score runs/NAME.jsonl                       # per-task rows + kinds
    python order.py rules              # the deterministic English-to-order route, scored on the same rules
"""
import csv, json, os, re, sys, time, urllib.request, itertools, collections

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(HERE, "rows")


def load(name):
    with open(os.path.join(ROWS, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


VOCAB = load("vocab.csv")
WORDS = sorted((r["word"] for r in VOCAB), key=len, reverse=True)


def card():
    lines = ["Derpish words you may use (one word per line; args are \"quoted text\", numbers, or names of other lines):"]
    for r in VOCAB:
        lines.append("- %s(%s): %s" % (r["word"], ", ".join(r["takes"].split("|")), r["says"]))
    return "\n".join(lines)


RULES = """Write the ask as Derpish step lines, one per line, like:
packed = do("pack the box")
sent = message("Kim", "the parcel", "post")
flow = then(packed, sent)
Derpish runs lines by name, not from top to bottom: a line runs after the lines whose names it uses, and then(a, b)
runs a before b. So say every order the ask needs with names or then. Reply with the lines only."""


def prompt1(task):
    return "%s\n\n%s\n\nThe ask: %s" % (card(), RULES, task["ask"])


def prompt2(task):
    return "Change the program for this, and reply with the whole program again, lines only: %s" % task["followup"]


# ---------- parsing ----------
def split_args(s):
    out, depth, cur, q = [], 0, "", False
    for ch in s:
        if ch == '"':
            q = not q
        if not q and ch == "(":
            depth += 1
        if not q and ch == ")":
            depth -= 1
        if not q and depth == 0 and ch == ",":
            out.append(cur.strip()); cur = ""
            continue
        cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


def parse_expr(s, rows, counter):
    """Returns a token: ('name', n) / ('text', t) / ('number', n). Nested word calls become their own rows."""
    s = s.strip().rstrip(";").strip()
    if s.startswith('"') and s.endswith('"') and len(s) >= 2:
        return ("text", s[1:-1])
    if re.fullmatch(r"-?\d+(\.\d+)?", s):
        return ("number", s)
    m = re.match(r"([A-Za-z][A-Za-z ]*?)\s*\((.*)\)$", s, re.S)
    if m:
        word = m.group(1).strip().lower()
        args = [parse_expr(a, rows, counter) for a in split_args(m.group(2))]
        counter[0] += 1
        name = "_nested%d" % counter[0]
        rows.append({"name": name, "word": word, "args": args, "line": None})
        return ("name", name)
    return ("name", s.strip().strip("*`"))


def parse(text):
    """Lines 'name = word(args)'. Returns (rows, problems)."""
    text = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S)
    rows, problems, counter = [], [], [0]
    n = 0
    for raw in text.splitlines():
        l = raw.strip().strip("`").strip()
        l = re.sub(r"^\d+[.)]\s*", "", l).lstrip("-* ").strip()
        if not l or l.startswith("#") or "(" not in l:
            continue
        if re.match(r"^[A-Za-z_][\w ]*=\s*[A-Za-z]", l):
            name, expr = l.split("=", 1)
        elif re.match(r"^[A-Za-z][A-Za-z ]*\(", l):
            name, expr = "_line%d" % (n + 1), l
            problems.append("unnamed: " + l[:60])
        else:
            continue
        name = name.strip().strip("*`")
        expr = expr.strip()
        m = re.match(r"([A-Za-z][A-Za-z ]*?)\s*\((.*)\)\s*;?\s*$", expr, re.S)
        if not m:
            problems.append("parse: " + l[:60]); continue
        word = m.group(1).strip().lower()
        args = [parse_expr(a, rows, counter) for a in split_args(m.group(2))]
        n += 1
        if any(r["name"] == name for r in rows):
            problems.append("reused: " + name)
            k = 2
            while any(r["name"] == "%s#%d" % (name, k) for r in rows):
                k += 1
            for r in rows:   # the earlier row keeps its lines; later uses mean the newest one
                pass
            old = name
            name = "%s#%d" % (name, k)
            rows_rename = [r for r in rows if r["name"] == old]
        rows.append({"name": name, "word": word, "args": args, "line": n})
    if not rows:
        problems.append("parse: no step lines")
    return rows, problems


# ---------- order ----------
def order_of(rows):
    """Edges a -> b meaning a runs before b, from names used (data) and then(a, b)."""
    names = {r["name"] for r in rows}
    edges = set()
    for r in rows:
        refs = [v for k, v in r["args"] if k == "name" and v in names and v != r["name"]]
        for v in refs:
            edges.add((v, r["name"]))
        if r["word"] == "then" and len(refs) >= 2:
            for a, b in zip(refs, refs[1:]):
                edges.add((a, b))
    # transitive closure
    succ = collections.defaultdict(set)
    for a, b in edges:
        succ[a].add(b)
    before = {}
    for n in names:
        seen, stack = set(), [n]
        while stack:
            for m in succ[stack.pop()]:
                if m not in seen:
                    seen.add(m); stack.append(m)
        before[n] = seen
    # a then step's own name stands for "after both": what comes after it comes after its parts too
    return before


def text_of(r):
    return " ".join([r["word"], r["name"]] + [v for k, v in r["args"] if k == "text"]).lower()


def act_rows(rows):
    """The rows that do something (not then / do both and wait wrappers)."""
    return [r for r in rows if r["word"] not in ("then", "do both and wait")]


EXAMPLE = re.compile(r"pack the box|the parcel", re.I)


def lint_fix(rows, problems):
    """The deterministic lint-and-fix pass a model's reply goes through before it runs (no model):
    drop rows copied from the prompt's example, turn quoted text that names a step into that name,
    and let acts with no order between them run in line order (done in score)."""
    copied = lambda r: re.search(r"pack the box|the parcel", text_of(r), re.I) or (
        r["word"] == "then" and [v for _, v in r["args"]] == ["packed", "sent"])
    rows = [r for r in rows if not copied(r)]
    names = {r["name"].lower(): r["name"] for r in rows}
    for r in rows:
        r["args"] = [("name", names[v.lower()]) if k == "text" and v.lower() in names and v.lower() != r["name"].lower() else (k, v)
                     for k, v in r["args"]]
    return rows, [p for p in problems if not p.startswith("unnamed")]


def score(task, rows, problems, turn, events, constraints, line_order_counts=False):
    res, kinds = [], []
    if line_order_counts:
        rows, problems = lint_fix(rows, problems)
        problems = [p for p in problems if not p.startswith("reused")]
    for p in problems:
        if p.startswith("reused"):
            res.append({"rule": p[:40], "ok": False, "kind": "name reused"})
    names_l = {r["name"].lower() for r in rows}
    for r in rows:
        if EXAMPLE.search(text_of(r)):
            res.append({"rule": "example " + r["name"], "ok": False, "kind": "copied example"}); break
    for r in rows:
        for k, v in r["args"]:
            if k == "text" and v.lower() in names_l and v.lower() != r["name"].lower():
                res.append({"rule": "quoted " + v, "ok": False, "kind": "name quoted as text"})
    if problems and not rows:
        return [{"rule": "-", "ok": False, "kind": "unparsed"}]
    vocab = {r["word"] for r in VOCAB}
    names = {r["name"] for r in rows}
    for p in problems:
        if p.startswith("unnamed"):
            res.append({"rule": p[:40], "ok": False, "kind": "unnamed step"})
    for r in rows:
        if r["word"] not in vocab:
            res.append({"rule": "word " + r["word"], "ok": False, "kind": "unknown word"})
        for k, v in r["args"]:
            if k == "name" and v not in names:
                res.append({"rule": "name " + v, "ok": False, "kind": "dangling name"})
    before = order_of(rows)
    if line_order_counts:   # deterministic repair: acts with no order between them run in line order
        acts = [r for r in act_rows(rows) if r["line"] is not None or True]
        lineof = {r["name"]: i for i, r in enumerate(rows)}
        par = set()
        for r in rows:
            if r["word"] == "do both and wait":
                refs = [v for k, v in r["args"] if k == "name"]
                for a, b in itertools.permutations(refs, 2):
                    par.add((a, b))
        for a, b in itertools.combinations(sorted(acts, key=lambda r: lineof[r["name"]]), 2):
            x, y = a["name"], b["name"]
            if x not in before[y] and y not in before[x] and (x, y) not in par:
                before[x].add(y)
        # close again
        changed = True
        while changed:
            changed = False
            for x in list(before):
                extra = set().union(*[before[y] for y in before[x]]) - before[x] if before[x] else set()
                if extra:
                    before[x] |= extra; changed = True
    if any(n in before[n] for n in before):
        res.append({"rule": "cycle", "ok": False, "kind": "cycle"})
    pat = {e["event"]: re.compile(e["pattern"], re.I) for e in events}
    def match(ev):
        tagged = [r["name"] for r in act_rows(rows) if "@event:" in text_of(r)]
        if tagged:
            return [r["name"] for r in act_rows(rows) if ("@event:%s" % ev.lower()) in text_of(r).split()]
        return [r["name"] for r in act_rows(rows) if pat[ev].search(text_of(r))]
    for c in constraints:
        rule = "%s %s %s" % (c["first"], c["rule"], c["then"])
        if c["rule"] == "who":
            got = [r for r in act_rows(rows) if pat[c["first"]].search(text_of(r))]
            want, gone = c["then"].split(":")[1].split("|")[0], c["then"].split("not:")[-1] if "not:" in c["then"] else None
            ok = bool(got) and all(re.search(r"\b%s\b" % want, text_of(r)) for r in got)
            res.append({"rule": rule, "ok": ok, "kind": "" if ok else ("missing step" if not got else "wrong who")})
            continue
        A, B = match(c["first"]), match(c["then"])
        if not A or not B:
            res.append({"rule": rule, "ok": False, "kind": "missing step"}); continue
        if c["rule"] == "apart":
            ok = not any(b in before[a] or a in before[b] for a in A for b in B)
            res.append({"rule": rule, "ok": ok, "kind": "" if ok else "over-ordered"}); continue
        # strict: inside a cycle every step is "before" every other, so a pass there is free; it counts as a miss
        okb = all(any(b in before[a] and a not in before[b] for a in A) for b in B)
        if okb:
            res.append({"rule": rule, "ok": True, "kind": ""}); continue
        loop = any(b in before[a] and a in before[b] for a in A for b in B)
        rev = any(a in before[b] for a in A for b in B)
        # did the lines at least sit in the right order? (the order a reader sees but Derpish doesn't keep)
        lineof = {r["name"]: i for i, r in enumerate(rows)}
        line_ok = all(min(lineof[a] for a in A) < lineof[b] for b in B)
        res.append({"rule": rule, "ok": False, "kind": "cycle" if loop else "reversed" if rev else ("order only in line order" if line_ok else "no order")})
    if not res:
        res.append({"rule": "-", "ok": True, "kind": ""})
    return res


SET = os.environ.get("ORDER_SET", "")   # "" = the tuned set in rows/, "heldout" = rows/heldout/


def task_rows():
    pre = SET + "/" if SET else ""
    T = {t["task"]: t for t in load(pre + "tasks.csv")}
    E = collections.defaultdict(list)
    for e in load(pre + "events.csv"):
        E[e["task"]].append(e)
    C = collections.defaultdict(list)
    for c in load(pre + "constraints.csv"):
        C[(c["task"], c["turn"])].append(c)
    return T, E, C


# ---------- pairs mode: the model only says which comes first; rows and order are built by code ----------
def pairs_prompt(task, events, text):
    names = ", ".join(e["event"] for e in events)
    if os.environ.get("PAIRS_PROMPT", "v2") == "v1":   # v1: Qwen 1.7B echoed "A before B" back literally
        return ("Steps: %s.\nRequest: %s\n\nFor every two steps whose order the request decides, write one line "
                "\"A before B\". For two steps the request says happen at the same time, write \"A with B\". "
                "Use only the step names above. Lines only." % (names, text))
    return ("Example. Steps: ship, pack, label. Request: Ship it once it is packed, and label it while you pack.\n"
            "Lines:\npack before ship\nlabel with pack\n\n"
            "Now yours. Steps: %s.\nRequest: %s\nLines (one per pair the request orders; use only these step names):"
            % (names, text))


def pairs_to_rows(reply, events):
    ids = {e["event"].lower(): e for e in events}
    lines = ['%s = do("@event:%s")' % (e["event"], e["event"]) for e in events]
    for m in re.finditer(r"([\w-]+)\s+(before|with|after)\s+([\w-]+)", reply or "", re.I):
        a, how, b = m.group(1).lower(), m.group(2).lower(), m.group(3).lower()
        if a not in ids or b not in ids or a == b:
            continue
        if how == "after":
            a, b = b, a
        lines.append(("p_%s_%s = then(%s, %s)" if how != "with" else "w_%s_%s = do both and wait(%s, %s)") % (a, b, a, b))
    return "\n".join(lines)


def run_pairs(endpoint, model, name):
    """Turn 2 here is the ask and follow-up read together as one text, with the old pairs shown (the update is
    the model's: it rewrites the pair list)."""
    T, E, C = task_rows()
    out = os.path.join(HERE, "runs", name + ".jsonl")
    done = {json.loads(l)["task"] for l in open(out)} if os.path.exists(out) else set()
    for tid, t in T.items():
        if tid in done:
            continue
        m = [{"role": "user", "content": pairs_prompt(t, E[tid], t["ask"])}]
        r1, s1 = chat(endpoint, model, m)
        m += [{"role": "assistant", "content": r1},
              {"role": "user", "content": "The person adds: %s\nWrite the full list of lines again, changed for this." % t["followup"]}]
        r2, s2 = chat(endpoint, model, m)
        with open(out, "a") as f:
            f.write(json.dumps({"task": tid, "model": model + " (pairs)", "where": endpoint, "raw1": r1, "raw2": r2,
                                "reply1": pairs_to_rows(r1, E[tid]), "reply2": pairs_to_rows(r2, E[tid]), "s1": s1, "s2": s2}) + "\n")
        print(tid, s1, s2, flush=True)


# ---------- running a model ----------
def chat(endpoint, model, messages, timeout=300, key=None):
    msgs = [dict(m) for m in messages]
    if "qwen" in model.lower():
        msgs[-1]["content"] += " /no_think"
    body = json.dumps({"model": model, "temperature": 0, "max_tokens": 700, "messages": msgs}).encode()
    h = {"Content-Type": "application/json"}
    if key:
        h["Authorization"] = "Bearer " + key
    req = urllib.request.Request(endpoint.rstrip("/") + "/chat/completions", body, h)
    t = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        got = json.load(r)
    text = got["choices"][0]["message"]["content"]
    return re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip(), round(time.time() - t, 1)


def run(endpoint, model, name, tasks=None):
    T, E, C = task_rows()
    out = os.path.join(HERE, "runs", name + ".jsonl")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    done = set()
    if os.path.exists(out):
        done = {json.loads(l)["task"] for l in open(out)}
    for tid, t in T.items():
        if tasks and tid not in tasks or tid in done:
            continue
        m = [{"role": "user", "content": prompt1(t)}]
        r1, s1 = chat(endpoint, model, m)
        m += [{"role": "assistant", "content": r1}, {"role": "user", "content": prompt2(t)}]
        r2, s2 = chat(endpoint, model, m)
        with open(out, "a") as f:
            f.write(json.dumps({"task": tid, "model": model, "where": endpoint, "reply1": r1, "reply2": r2, "s1": s1, "s2": s2}) + "\n")
        print(tid, s1, s2, flush=True)


def score_run(path, repair=False):
    T, E, C = task_rows()
    out = []
    for l in open(path):
        j = json.loads(l)
        tid = j["task"]
        prev = {}
        for turn in ("1", "2"):
            rows, probs = parse(j["reply" + turn])
            res = score(T[tid], rows, probs, turn, E[tid], C[(tid, turn)], line_order_counts=repair)
            for r in res:
                kind = r["kind"]
                if turn == "2" and not r["ok"] and prev.get(r["rule"]):
                    kind = "regression: " + kind
                if turn == "2" and not r["ok"] and j["reply1"].strip() == j["reply2"].strip():
                    kind = "unchanged: " + kind
                out.append({"run": os.path.basename(path)[:-6], "model": j.get("model", ""), "task": tid, "turn": turn,
                            "rule": r["rule"], "ok": "yes" if r["ok"] else "no", "kind": kind, "repair": "lint+line order" if repair else ""})
                if turn == "1":
                    prev[r["rule"]] = r["ok"]
    return out


def summary(rows):
    by = collections.defaultdict(lambda: [0, 0])
    tasks = collections.defaultdict(lambda: True)
    form = collections.Counter()
    for r in rows:
        if re.search(r" (before|apart|who) ", r["rule"]):
            by[r["turn"]][0] += r["ok"] == "yes"; by[r["turn"]][1] += 1
        elif r["ok"] == "no":
            form[r["turn"]] += 1
        tasks[(r["task"], r["turn"])] &= r["ok"] == "yes"
    s = {}
    for turn in ("1", "2"):
        ok, n = by[turn]
        s["turn %s order rules kept" % turn] = "%d/%d" % (ok, n)
        s["turn %s form slips" % turn] = form[turn]
        tt = [v for (t, tu), v in tasks.items() if tu == turn]
        s["turn %s tasks fully right" % turn] = "%d/%d" % (sum(tt), len(tt))
    s["kinds"] = dict(collections.Counter(r["kind"] for r in rows if r["ok"] == "no").most_common())
    return s


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "prompts":
        T, E, _ = task_rows()
        os.makedirs(os.path.join(HERE, "packet"), exist_ok=True)
        name = os.path.join(HERE, "packet", "prompts%s.jsonl" % ("-" + SET if SET else ""))
        with open(name, "w") as f:
            for tid, t in T.items():
                f.write(json.dumps({"task": tid, "mode": "write", "turn1": prompt1(t), "turn2": prompt2(t)}) + "\n")
                f.write(json.dumps({"task": tid, "mode": "pairs", "turn1": pairs_prompt(t, E[tid], t["ask"]),
                                    "turn2": "The person adds: %s\nWrite the full list of lines again, changed for this." % t["followup"]}) + "\n")
        print(name)
    elif cmd == "import":
        # replies.jsonl from a box or cloud agent: {"task", "mode", "model", "reply1", "reply2"} -> runs/<name>.jsonl
        src, name = sys.argv[2], sys.argv[3]
        T, E, _ = task_rows()
        with open(os.path.join(HERE, "runs", name + ".jsonl"), "w") as f:
            for l in open(src):
                j = json.loads(l)
                if j.get("mode") == "pairs":
                    j["raw1"], j["raw2"] = j["reply1"], j["reply2"]
                    j["reply1"], j["reply2"] = pairs_to_rows(j["raw1"], E[j["task"]]), pairs_to_rows(j["raw2"], E[j["task"]])
                f.write(json.dumps(j) + "\n")
    elif cmd == "run":
        a = dict(zip(sys.argv[2::2], sys.argv[3::2]))
        run(a["--endpoint"], a["--model"], a["--run"], a.get("--tasks", "").split(",") if a.get("--tasks") else None)
    elif cmd == "pairs":
        a = dict(zip(sys.argv[2::2], sys.argv[3::2]))
        run_pairs(a["--endpoint"], a["--model"], a["--run"])
    elif cmd == "score":
        for repair in (False, True):
            rows = score_run(sys.argv[2], repair)
            print("repair" if repair else "as written", json.dumps(summary(rows)))
            if not repair and len(sys.argv) > 3:
                with open(sys.argv[3], "w", newline="") as f:
                    w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows(rows)
