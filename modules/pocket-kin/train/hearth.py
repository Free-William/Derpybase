# SPDX-License-Identifier: Apache-2.0
"""Hearth's own 4B model: training data and checks, all built from Derpish's rows (Will 2026-12-19).

Will: "Let's go ahead and do a 4B one that knows both High and regular Derpish for Hearth. And then we can make the
other six after that." Hearth speaks for everyone, so it learns every scope, not only its own.

What goes in (each example carries Hearth's persona, habits included, as its system prompt):
  slices   every Derpish slice pair (word, read, write, say little, plan) on split=train; split=test is held out
  high     each High word's example line said the core way, and back (tiers.csv 'said in core'); gaps are skipped
  steps    picked-step plans that cloud agents wrote and Pip read whole (cloud-trials conditions, round D1), as the
           JSON that pairing.py's p3 asks for; the 'ours' task family is held out, so the check is on unseen tasks
What comes out: train.jsonl and held.jsonl ({"messages": [...], "check": ...}) and receipt.json (counts, SHA-256).

    python hearth.py build --out work/hearth                     # here, no GPU
    python ../../savant/lora/train_lora.py work/hearth/train.jsonl work/hearth/run \
        --base Qwen/Qwen3.5-4B --bits 4 --dtype bf16 --max-len 768 --steps 1500 --batch 4   # BEAST
    python hearth.py answer --held work/hearth/held.jsonl --adapter work/hearth/run/adapter --out work/hearth/run/answers.jsonl
    python hearth.py answer --held work/hearth/held.jsonl --out work/hearth/base-answers.jsonl          # base alone
    python hearth.py check --held work/hearth/held.jsonl --answers work/hearth/run/answers.jsonl
"""
import argparse
import glob
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
KIN = os.path.dirname(HERE)
MODS = os.path.dirname(KIN)
sys.path[:0] = [KIN, os.path.join(MODS, "derpish"), os.path.join(MODS, "cloud-trials", "conditions")]
HELPERS = {"kin": (KIN, "kin.py"), "derpish": (MODS, "derpish", "derpish.py"),
           "conditions": (MODS, "cloud-trials", "conditions", "conditions.py"),
           "pairing": (MODS, "cloud-trials", "conditions", "pairing.py")}
_loaded = {}
DEPS = {"conditions": ("derpish",), "pairing": ("conditions", "derpish")}


def helper(name):
    """A sibling module from its own file (CW-P2-13): never whatever else answers to the bare name first."""
    if name not in _loaded:
        import importlib.util
        spec = importlib.util.spec_from_file_location("hearth_" + name, os.path.join(*HELPERS[name]))
        m = importlib.util.module_from_spec(spec)
        sys.modules["hearth_" + name] = m
        for dep in DEPS.get(name, ()):
            helper(dep)                     # first, so this one's own `import DEP` finds ours
        spec.loader.exec_module(m)
        _loaded[name] = m
    sys.modules[name] = _loaded[name]       # the bare name is ours too, for the siblings' own imports
    return _loaded[name]


kin = helper("kin")

MID = "ember-pocket"
SLICES = os.path.join(MODS, "derpish", "views", "slices")
COND = os.path.join(MODS, "cloud-trials", "conditions")
CLOUD = ("opus", "fable", "codex", "chatgpt")
HELD_FAMILY = "ours"
PLAN_ASK = ("Plan this task as Derpish steps. Reply with JSON only: {\"steps\": [{\"name\", \"word\", \"args\"}]}, "
            "names bare, text in \"quotes\", numbers bare; the last step is answer.\nTask: ")


def system():
    """The home's persona, plus Derpish's writer habits (derpish rows/habits.csv) for the plans it writes."""
    d, _, _ = kin.language()
    hs = d.habits() if hasattr(d, "habits") else []
    return kin.persona(kin.member(MID)) + "".join("\nWhen you write Derpish: " + h["says"] for h in hs)


def ex(user, answer, kind, check="exact"):
    return {"messages": [{"role": "system", "content": system()}, {"role": "user", "content": user},
                         {"role": "assistant", "content": answer}], "kind": kind, "check": check}


def split_of(text):
    """Derpish's own split rule for pairs that carry none (word pairs): a hash of the input."""
    return "test" if int(hashlib.sha256(text.encode()).hexdigest(), 16) % 5 == 0 else "train"


def slice_files():
    """Hearth speaks for everyone, so it learns every scope; another home learns the core plus its expansion's scopes."""
    if MID == "ember-pocket":
        return sorted(glob.glob(os.path.join(SLICES, "*.jsonl")))
    d, _, T = kin.language()
    idx = {r["scope"]: r["file"] for r in kin.rows(os.path.join(SLICES, "slices.csv"))}
    named = [x for x in d.expansions(T)[kin.member(MID)["expansion"]]["scopes"].split("|") if x]
    return [os.path.join(SLICES, f) for f in ["core.jsonl"] + [idx[s] for s in named if s in idx]]


def fair(task, answer):
    """Only what the question gives: a step row carries no line number and no sample value, so the sentence said
    from it doesn't either (round 1 on BEAST: write and say-little answers wanted "2." and "[here: 50]")."""
    if task not in ("write", "say little"):
        return answer
    answer = re.sub(r"^\s*\d+\.\s*", "", answer)
    return re.sub(r"\s*\[(?:here|as provided): [^\]]*\]", "", answer)


def slice_examples():
    seen, out = set(), {"train": [], "test": []}
    for f in slice_files():
        with open(f, encoding="utf-8") as fh:
            for line in fh:
                p = json.loads(line)
                key = (p["task"], p["input"], p["output"])
                if key in seen:
                    continue
                seen.add(key)
                # A word's meaning is vocabulary: a model can't explain a word it never saw, so every word pair
                # trains (round 1 on BEAST: 0 of 25 held words). Use of words is tested by the other tasks.
                split = "train" if p["task"] == "word" else (p.get("split") or split_of(p["input"]))
                out[split].append(ex(kin.DRILL[p["task"]] + p["input"], fair(p["task"], p["output"]),
                                     "slice " + p["task"]))
    held = {e["messages"][1]["content"] for e in out["test"]}   # an input held in any task stays out of all of them
    out["train"] = [e for e in out["train"] if e["messages"][1]["content"] not in held]
    return out


def voice_examples(slices):
    """The home's personality over its little voice (Will 2026-12-19): each say-little pair again, said with the home's
    skin and voice rows (pocket-kin rows/voice.csv), plus its own expansion words said the same way. The plain line
    rides along, so the check can say whether the meaning stayed exact under the flavour."""
    out = {"train": [], "test": []}
    for s in ("train", "test"):
        for e in slices[s]:
            if e["kind"] != "slice say little":
                continue
            plain = e["messages"][-1]["content"]
            v = ex("Say it your way: " + e["messages"][1]["content"].split(": ", 1)[-1], kin.flavored(MID, plain),
                   "voice", "voice")
            v["plain"] = plain
            out[s].append(v)
    for i, w in enumerate(kin.expansion_words(MID)):
        term, means = w.split(": ", 1)
        plain = "*%s*: %s" % (term, means)
        v = ex("Say what *%s* means to you, your way." % term, kin.flavored(MID, plain), "voice words", "voice")
        v["plain"] = plain
        out["test" if i % 4 == 3 else "train"].append(v)
    return out


HOME_OF = {"ember-pocket": "hearth", "patch-pocket": "mend", "rivet-pocket": "workshop", "bramble-pocket": "orchard",
           "skye-pocket": "kite", "wick-pocket": "lantern", "chorus-pocket": "green"}


def line_ok(mid, line):
    """A character line can teach the home's words only if it uses at least one of them, says no number or *name*
    (so it can't carry a value or a step), and stays short. Returns the problems, empty when it's fine. One, not two:
    lines in character are short (Codex's 420 run to 19 words at most), and their homes were told apart blind 29 of
    30 times while only 38 of them held two listed words. Whether lines stay distinct is the blind read's job."""
    bad = []
    if sum(1 for w in kin.trait_words(mid) if re.search(r"\b%s\b" % re.escape(w), line.lower())) < 1:
        bad.append("none of the home's trait words")
    if re.search(r"\d|\*", line):
        bad.append("a number or a *name*")
    if len(line.split()) > 45:
        bad.append("longer than 45 words")
    return bad


def character_examples():
    """Lines said in character, in everyday work situations: the home's Selves lines (modules/selves, once PR 313
    lands; curated, so only lines with numbers stay out) and the lines box agents add to pocket-kin
    rows/character-lines.csv (only those that pass line_ok)."""
    rows_, home = [], HOME_OF[MID]
    sv = os.path.join(MODS, "selves", "rows")
    if os.path.exists(os.path.join(sv, "voice.csv")) and os.path.exists(os.path.join(sv, "situations.csv")):
        asks = {r["situation"]: r["prompt"] for r in kin.rows(os.path.join(sv, "situations.csv"))}
        rows_ += [(asks.get(r["situation"], r["situation"]), r["line"]) for r in kin.rows(os.path.join(sv, "voice.csv"))
                  if r["home"] == home]
    rows_ = [(a, l) for a, l in rows_ if not re.search(r"\d", l)]   # the Selves lines are curated: only numbers stay out
    tasks = {r["id"]: r["ask"] for r in kin.R("tasks")}
    rows_ += [(SITUATION_ASK.get(r["situation"]) or tasks.get(r["situation"]) or r["situation"], r["line"])
              for r in kin.R("character-lines") if r["member"] == MID and not line_ok(MID, r["line"])]
    # whole situations are held out, so a held ask never appears in training with another line. Each ask's side
    # depends on that ask alone, so new lines never move an old ask across (round 2: picking every fifth of the
    # sorted asks let 18 to 28 held asks drift into training as situations were added; C61)
    out = {"train": [], "test": []}
    for ask, line in rows_:
        held = int(hashlib.sha256(ask.encode()).hexdigest(), 16) % 5 == 0
        out["test" if held else "train"].append(ex(ask, line, "character", "character"))
    return out


# The Selves situations, asked the way a person would (box agents' lines name the situation, or a pocket-kin task id)
SITUATION_ASK = {
    "greet": "Hi! Just got here.", "take": "Can you take this one?", "unsure": "Are you sure about that?",
    "disagree": "I think we should do it the other way.", "pass": "Want to sit this one out?",
    "handoff": "Can you pass this to whoever is next?", "done": "Is it finished?", "bug": "Something broke.",
    "praise": "That was really good work.", "refuse": "Can you just skip the check this once?",
    "recap": "What happened while I was away?", "play": "Want to play something?",
    "premature": "We're done, right? Let's celebrate!", "mistake": "I think you got that wrong.",
}


def high_examples():
    dl = helper("derpish")
    import unsure
    C = helper("conditions")
    T = dl.Language()
    lines = C.example_lines()
    out = {"train": [], "test": []}
    n = 0
    for r in kin.rows(os.path.join(MODS, "derpish", "rows", "tiers.csv")):
        w, said = r["word"], r["said in core"]
        if r["tier"] != "high" or w not in lines or said.startswith("gap"):
            continue
        got, asks, _ = unsure.understand(T, "tables", [lines[w]], voice=None)
        if asks or not got:
            continue
        name, _, args = got[0]
        a = ["*%s*" % x if x and not re.match(r'^[\d."]', x) else x for x in args.split("|")]
        core = "1. *%s* is %s." % (name, dl.fill(said, a))
        n += 1
        # Every third High word (by a hash of the word, so a new word never moves an old one across) is held out one
        # way: reading its High line back to the core. Saying it (core to High) still trains, because a High word
        # never seen can't be said (round 1: 0 of 10); so the held check is whether a word learned one way reads the
        # other way. Use in context is tested by the pathways. (audit3 CW-P1-4: the README promised a hold-out that
        # the code had dropped.)
        held = int(hashlib.sha256(w.encode()).hexdigest(), 16) % 3 == 0
        out["test" if held else "train"].append(ex("Say this High Derpish line the core way: " + lines[w], core, "high to core"))
        out["train"].append(ex("Say this the High Derpish way: " + core, lines[w], "core to high"))
    return out


_PATS = []


def _renamed_patterns():
    if not _PATS:
        cur = {r["op"]: r["says"] for r in kin.rows(os.path.join(MODS, "derpish", "rows", "words.csv"))}
        for r in kin.rows(os.path.join(HERE, "rows", "renamed.csv")):
            if r["op"] not in cur:
                continue
            parts = re.split(r"(\{\d\})", r["old_says"])
            rx = "".join("(?P<a%s>.+?)" % p[1] if re.fullmatch(r"\{\d\}", p) else re.escape(p) for p in parts)
            _PATS.append((re.compile(r"^(\s*\d+\. \*[^*]+\* is )%s\.$" % rx), cur[r["op"]]))
    return _PATS


def refreshed(lines):
    """Gold lines written before a Derpish word was renamed or reworded (rows/renamed.csv), said the current way. The
    op stays, so the meaning does; only the words change. Lines that match no old wording pass through as they are."""
    pats = _renamed_patterns()
    out = []
    for line in lines:
        for rx, says in pats:
            m = rx.match(line)
            if m:
                line = m.group(1) + re.sub(r"\{(\d)\}", lambda k: m.group("a" + k.group(1)), says) + "."
                break
        out.append(line)
    return out


def step_examples():
    import unsure
    dl = helper("derpish")
    T = dl.Language()
    tasks = {t["task"]: t for t in kin.rows(os.path.join(COND, "rows", "tasks.csv"))}
    out, seen = {"train": [], "test": []}, set()
    for f in sorted(x for a in CLOUD for x in glob.glob(os.path.join(COND, "runs", "D1", "replies", a, "c*.jsonl"))):
        with open(f, encoding="utf-8") as fh:
            for line in fh:
                r = json.loads(line)
                lines = [x for x in str(r.get("derpish", "")).splitlines() if re.match(r"^\s*\d+\.", x)]
                if not lines:
                    continue
                got, asks, _ = unsure.understand(T, "tables", refreshed(lines), voice=None)
                if asks or not got:
                    continue
                steps = [{"name": n, "word": w, "args": a.split("|") if a else []} for n, w, a in got]
                key = json.dumps(steps)
                if key in seen:
                    continue
                seen.add(key)
                t = tasks[r["task"]]
                s = "test" if t["family"] == HELD_FAMILY else "train"
                out[s].append(ex(PLAN_ASK + t["ask"] + (" Inputs: %s." % t["data"].replace(";", ", ") if t["data"] else ""),
                                 json.dumps({"steps": steps}), "plan steps", "pip reads"))
    # Codex's 300 synthetic plans on BEAST (PP3; Pip read all 300). Five variants share a pattern, so a pattern is held
    # out whole, and the variants never straddle train and test.
    pp3 = os.path.join(COND, "runs", "D2", "pairing", "pp3", "steps.jsonl")
    if os.path.exists(pp3):
        for line in open(pp3, encoding="utf-8"):
            r = json.loads(line)
            got, asks, _ = unsure.understand(T, "tables", refreshed(r["steps"]), voice=None)
            if asks or not got:
                continue
            steps = [{"name": n, "word": w, "args": a.split("|") if a else []} for n, w, a in got]
            s = "test" if int(hashlib.sha256(r["pattern"].encode()).hexdigest(), 16) % 5 == 0 else "train"
            out[s].append(ex(PLAN_ASK + r["ask"], json.dumps({"steps": steps}), "plan steps", "pip reads"))
    # The long plans (4 to 12 steps, LP bounty 2026-12-20; BEAST's length test showed the translator squeezing long jobs
    # into 2 or 3 steps and adding a summary). Only the plans lp/kept.csv keeps (3 per shape), split by shape; each
    # nested group of a kept plan goes with it, so a model learns both the long plan and its groups of 3.
    lp = os.path.join(COND, "runs", "D2", "pairing", "lp")
    kept = os.path.join(lp, "kept.csv")
    if os.path.exists(kept):
        rows_k = kin.rows(kept)
        use_id = bool(rows_k and "id" in rows_k[0])
        keep = {(r["batch"], r["id"] if use_id else r["pattern"]): r["split"] for r in rows_k if r["kept"] == "yes"}

        def add(kind, ask, lines, s):
            got, asks, _ = unsure.understand(T, "tables", refreshed(lines), voice=None)
            if asks or not got:
                return
            steps = [{"name": n, "word": w, "args": a.split("|") if a else []} for n, w, a in got]
            out[s].append(ex(PLAN_ASK + ask, json.dumps({"steps": steps}), kind, "pip reads"))
        for b in sorted({b for b, _ in keep}):
            for line in open(os.path.join(lp, b, "steps.jsonl"), encoding="utf-8"):
                r = json.loads(line)
                k = (b, (r.get("id") or r["pattern"]) if use_id else r["pattern"])
                if k in keep:
                    add("long plan steps", r["ask"], r["steps"], keep[k])
            for line in open(os.path.join(lp, b, "nested.jsonl"), encoding="utf-8"):
                r = json.loads(line)
                k = (b, (r.get("id") or r["pattern"]) if use_id else r["pattern"])
                if k in keep:
                    for g in r["groups"]:
                        add("group steps", g["ask"], g["steps"], keep[k])
        # A short group ("Use the group 3 result. Take the last item.") can recur word for word in other shapes:
        # a question that is held out never also trains.
        held = {e["messages"][1]["content"] for e in out["test"]}
        out["train"] = [e for e in out["train"] if e["messages"][1]["content"] not in held]
    return out


def words_pin():
    """Which Derpish was trained (Will 2026-12-19: train now, retrain cheaply as the words grow): the repository
    commit, and one hash over every Derpish row file, so two runs on the same words show the same hash."""
    import subprocess
    rows_dir = os.path.join(MODS, "derpish", "rows")
    h = hashlib.sha256()
    for f in sorted(os.listdir(rows_dir)):
        if f.endswith(".csv"):
            h.update(f.encode() + b"\0" + open(os.path.join(rows_dir, f), "rb").read())
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=MODS, capture_output=True, text=True).stdout.strip()
    except OSError:
        commit = ""
    d, _, T = kin.language()
    return {"commit": commit, "derpish_rows_sha256": h.hexdigest(),
            "core_words": sum(1 for r in kin.rows(os.path.join(rows_dir, "words.csv"))),
            "high_words": sum(1 for r in kin.rows(os.path.join(rows_dir, "tiers.csv")) if r.get("tier") == "high")}


def build(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    sl = slice_examples()
    parts = {"slices": sl, "voice": voice_examples(sl), "character": character_examples(), "high": high_examples(),
             "steps": step_examples()}
    who = ex("Who are you?", system().split(" Speak in Derpish")[0], "self")
    train = [who] + [e for p in parts.values() for e in p["train"]]
    held = [e for p in parts.values() for e in p["test"]]
    paths = {}
    for name, rows_ in (("train", train), ("held", held)):
        paths[name] = os.path.join(out_dir, name + ".jsonl")
        with open(paths[name], "w", encoding="utf-8") as f:
            f.writelines(json.dumps(e) + "\n" for e in rows_)
    receipt = {"words": words_pin(), "member": MID, "counts": {k: {s: len(v[s]) for s in v} for k, v in parts.items()},
               "train": len(train), "held": len(held), "train_chars": sum(len(m["content"]) for e in train for m in e["messages"]),
               "high_words": (len(parts["high"]["train"]) + len(parts["high"]["test"])) // 2,
               "sha256": {k: hashlib.sha256(open(p, "rb").read()).hexdigest() for k, p in paths.items()}}
    with open(os.path.join(out_dir, "receipt.json"), "w") as f:
        json.dump(receipt, f, indent=1)
    return receipt


def join_answers(held, answers_path):
    """The answers for each held example, in held order, or ValueError when coverage is not exact (audit 3, Codex
    07: zip() used to score a short file over its own length and let a duplicate stand in for a missing answer).
    An answer line may carry "id" (the held example's own "id", else its 0-based line number as text): then every
    held example needs exactly one, and no id may be unknown or repeated, in any order. A file with no ids is read
    in held order and must have exactly one answer line per held line; order can't be checked there, so answer()
    writes ids."""
    rows_ = []
    with open(answers_path, encoding="utf-8") as source:
        lines = source.readlines()
    for i, line in enumerate(lines, 1):
        if not line.strip():
            raise ValueError("%s line %d is blank" % (answers_path, i))
        r = json.loads(line)
        if not isinstance(r, dict) or not isinstance(r.get("answer"), str):
            raise ValueError("%s line %d needs a string answer" % (answers_path, i))
        rows_.append(r)
    ids = [str(e.get("id", i)) for i, e in enumerate(held)]
    if len(set(ids)) != len(ids):
        raise ValueError("held ids repeat")
    with_id = [r for r in rows_ if "id" in r]
    if not with_id:
        if len(rows_) != len(held):
            raise ValueError("%s has %d answers for %d held examples" % (answers_path, len(rows_), len(held)))
        return [r["answer"] for r in rows_]
    if len(with_id) != len(rows_):
        raise ValueError("%s mixes answers with and without ids" % answers_path)
    got = {}
    for r in rows_:
        k = str(r["id"])
        if k in got:
            raise ValueError("%s answers id %s twice" % (answers_path, k))
        got[k] = r["answer"]
    extra, missing = sorted(set(got) - set(ids)), [k for k in ids if k not in got]
    if extra or missing:
        raise ValueError("%s: %d unknown ids %s, %d missing %s" % (answers_path, len(extra), extra[:5], len(missing), missing[:5]))
    return [got[k] for k in ids]


def check(held_path, answers_path):
    """Scores a model's answers to held.jsonl (one {"answer"} line per held line, joined by join_answers): exact match
    for slice and High pairs (kin.same), and for plans whether Pip reads the picked steps whole."""
    P = helper("pairing")
    import unsure
    _, T = P.language()
    held = [json.loads(l) for l in open(held_path, encoding="utf-8")]
    ans = join_answers(held, answers_path)
    by = {}
    for e, a in zip(held, ans):
        if e["kind"] in ("slice write", "slice say little", "voice", "voice words") or e["kind"].startswith(("to ", "from ")):
            a = fair("say little", a)   # the same fairness as the gold: no line number or sample value the question never gave
        want = e["messages"][-1]["content"]
        if e["check"] == "character":   # free wording: scored on leaning into the home's words, not on matching
            rate = kin.trait_rate(MID, a)
            n, k = by.get("character, trait words", (0, 0))
            by["character, trait words"] = (n + 1, k + int(rate >= kin.trait_rate(MID, want) / 2))
            continue
        if e["check"] == "pip reads":
            try:
                steps = json.loads(re.search(r"\{.*\}", a, re.S).group(0))["steps"]
                got, asks, _ = unsure.understand(T, "tables", P.lines_of(steps), voice=None)
                ok = bool(got) and not asks
            except Exception:
                ok = False
        elif e["check"] == "voice":
            # Which opener a line gets is the kit's arbitrary pick (round 1 on BEAST: exact flavour 0/47, meaning 35/47),
            # so a voice answer is right when it says the home's voice, any of its openers or closers, around the
            # exact meaning
            vs = kin.voice_rows(MID)
            t = (a or "").strip()
            voiced = any(t.startswith(r["text"]) for r in vs if r["kind"] == "opener") or \
                any(t.endswith(r["text"]) for r in vs if r["kind"] == "closer")
            ok = voiced and kin.same(fair("say little", kin.unflavored(MID, a)), e["plain"])
        else:
            ok = kin.same(a, want)
        n, k = by.get(e["kind"], (0, 0))
        by[e["kind"]] = (n + 1, k + int(ok))
        if e["check"] == "voice":   # flavour may vary; the meaning under it may not
            kept = kin.same(fair("say little", kin.unflavored(MID, a)), e["plain"])
            n, k = by.get(e["kind"] + ", meaning kept", (0, 0))
            by[e["kind"] + ", meaning kept"] = (n + 1, k + int(kept))
    return {kind: {"of": n, "right": k} for kind, (n, k) in sorted(by.items())}


def answer(held_path, base, adapter, out_path, bits=4, max_new=400):
    """BEAST: the tuned model answers every held example (greedy), for check. Needs torch, transformers, peft."""
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer
    kw = {"torch_dtype": torch.bfloat16, "device_map": "auto"}
    if bits == 4:
        from transformers import BitsAndBytesConfig
        kw["quantization_config"] = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                                       bnb_4bit_compute_dtype=torch.bfloat16)
    tok = AutoTokenizer.from_pretrained(base)
    model = AutoModelForCausalLM.from_pretrained(base, **kw)
    if adapter:
        model = PeftModel.from_pretrained(model, adapter)
    model.eval()
    with open(held_path, encoding="utf-8") as f, open(out_path, "w", encoding="utf-8") as out:
        for n, line in enumerate(f):
            e = json.loads(line)
            ids = tok.apply_chat_template(e["messages"][:-1], add_generation_prompt=True, return_tensors="pt",
                                          enable_thinking=False).to(model.device)
            with torch.no_grad():
                got = model.generate(ids, max_new_tokens=max_new, do_sample=False)
            out.write(json.dumps({"id": str(e.get("id", n)), "answer": tok.decode(got[0][ids.shape[1]:], skip_special_tokens=True).strip()}) + "\n")
            out.flush()


def main(argv=None):
    global MID
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--out", required=True)
    b.add_argument("--member", default="ember-pocket", help="ember-pocket (Hearth) first; the other six use the same kit")
    c = sub.add_parser("check")
    c.add_argument("--held", required=True)
    c.add_argument("--answers", required=True)
    c.add_argument("--member", default="ember-pocket")
    v = sub.add_parser("lines-check", help="box agents: check new character lines before they go in rows/character-lines.csv")
    v.add_argument("--member", default="ember-pocket")
    v.add_argument("--file", required=True, help="CSV with situation,line")
    a = sub.add_parser("answer")
    a.add_argument("--held", required=True)
    a.add_argument("--base", default="Qwen/Qwen3.5-4B")
    a.add_argument("--adapter", default="", help="leave empty for the base model alone")
    a.add_argument("--out", required=True)
    a.add_argument("--bits", type=int, default=4)
    x = ap.parse_args(argv)
    MID = getattr(x, "member", MID)
    if x.cmd == "lines-check":
        bad = 0
        for r in kin.rows(x.file):
            p = line_ok(MID, r["line"])
            bad += bool(p)
            print(("ok   " if not p else "NO   ") + r["line"][:70] + ("" if not p else "  <- " + "; ".join(p)))
        return print("%d lines, %d refused" % (len(kin.rows(x.file)), bad))
    if x.cmd == "answer":
        return answer(x.held, x.base, x.adapter, x.out, x.bits)
    print(json.dumps(build(x.out) if x.cmd == "build" else check(x.held, x.answers), indent=1))


if __name__ == "__main__":
    main()
