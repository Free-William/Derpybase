# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The translator kit: data to tune one small model that turns English into the Derpishes, and back.

Will (2026-12-19), after round D2 showed small models pick Derpish words that mean nothing: the models were trained
not to speak Derpish, so let a translator do it, and let Pip have the final word on what it wrote. This builds that
model's data from rows that already check themselves:

  english to steps   an English task -> the Derpish step lines for it (cloud agents' Pip-read sets, Codex's 300 plans)
  plain              Derpish's own pairs: sentence <-> step row, a word's meaning, the best plan
  little             a plain line -> the little voice
  home               a little-voice line -> each home's Derpish (its skin), and back to plain
  high               a core line <-> High Derpish

Every answer is checked by rows: Pip parses step lines and they must be the same steps as the gold (names may
differ, words and slots may not); every other answer must match exactly. No persona: a translator is a vessel too
(process rule P60), and a home's voice is laid over its output from that home's core pack.

    python translator.py build --out /tmp/tr       # train.jsonl, held.jsonl, receipt.json
    python hearth.py answer --held /tmp/tr/held.jsonl --adapter <lora> --out answers.jsonl   (BEAST)
    python translator.py check --held /tmp/tr/held.jsonl --answers answers.jsonl
"""
import argparse
import hashlib
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
# This kit supplies its own system prompt and member selection. Keep them
# local even when the High bench and Hearth run in the same interpreter.
_spec = importlib.util.spec_from_file_location("translator_hearth", os.path.join(HERE, "hearth.py"))
H = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(H)

kin = H.kin
SYSTEM = ("You translate between English and Derpish. Derpish is a small, exact language of numbered step lines and "
          "short sentences. Translate exactly: keep every name, number and quoted text, add nothing, and when a word "
          "has no Derpish yet, say so instead of guessing.")


def system():
    """The translator's prompt: SYSTEM plus Derpish's writer habits as they stand in its rows (rows/habits.csv; PR 613's
    held-out round: one habit line lifted kept meaning more than any new word), so the prompt follows the rows."""
    import derpish as dl
    hs = dl.habits() if hasattr(dl, "habits") else []
    return SYSTEM + "".join("\nHabit: " + h["says"] for h in hs)


H.system = system   # the same examples as Hearth's kit, under the translator's own prompt


def to_lines(answer_json):
    import pairing as P
    return P.lines_of(json.loads(answer_json)["steps"])


def english_examples():
    """English task -> Derpish step lines. Same held-out rule as Hearth's kit (a task family, or a whole pattern)."""
    out = {"train": [], "test": []}
    for s, es in H.step_examples().items():
        for e in es:
            ask = e["messages"][1]["content"][len(H.PLAN_ASK):]
            out[s].append(H.ex("Translate this English task into Derpish step lines: " + ask,
                               "\n".join(to_lines(e["messages"][-1]["content"])),
                               {"long plan steps": "english to long steps", "group steps": "english to group steps"}.get(
                                   e["kind"], "english to steps"), "same steps"))
    return out


def home_examples(slices):
    """Each little-voice line in every home's Derpish (its skin), and back. A pair keeps its slice's split."""
    out = {"train": [], "test": []}
    homes = [m for m in kin.R("members") if m.get("skin")]
    for s in ("train", "test"):
        for e in slices[s]:
            if e["kind"] != "slice say little":
                continue
            little = e["messages"][-1]["content"]
            for m in homes:
                home = H.HOME_OF[m["member"]].title()
                said = kin.skinned(m["member"], little)
                if said == little:
                    continue
                out[s].append(H.ex("Say this in %s's Derpish: %s" % (home, little), said, "to " + home))
                out[s].append(H.ex("Say this %s line in plain little voice: %s" % (home, said), little, "from " + home))
    return out


# ---- Pathways: English -> High Derpish -> plain Derpish (Will 2026-12-19 19:04Z) ----
# High Derpish organizes the work into stages and settles what is unclear before the plain steps. Shape agreed with
# the Derpish thread (PR 611's pathway()): "Unclear:" the settling questions (rows/signals.csv) with how the gold
# settled them, "High:" the step set raised to High words (raise_steps), "Derpish:" the same steps opened (open_steps).
PATH_ASK = "Translate this English task into a Derpish pathway (Unclear, High, Derpish): "
SETTLES = ("group",)   # signals that are real either-or choices; filters and fields are structure, carried by High


REGISTER = None   # the High part's voice: None (High words said plainly) or "butler" (PR 619's register), --register


_STEPS = {}   # (lines, voice) -> steps: reading the same pathway again gives the same steps (Derpish's pack check
              # behind it takes seconds a call, and scoring reads the gold pathway once per answer)


def _steps(lines, voice=None):
    key = (tuple(lines), voice)
    if key not in _STEPS:
        import pairing as P
        import unsure
        _, T = P.language()
        got, asks, _ = unsure.understand(T, "tables", list(lines), voice=voice)
        _STEPS[key] = None if asks or not got else tuple((n, w, a) for n, w, a in got)
    got = _STEPS[key]
    return None if got is None else [{"name": n, "word": w, "args": a} for n, w, a in got]


def _lines(steps, voice=None):
    import pairing as P
    if voice is None:
        return P.lines_of([{"name": s["name"], "word": s["word"], "args": s["args"].split("|") if s["args"] else []}
                           for s in steps])
    dl, T = P.language()
    out = []
    for i, st in enumerate(steps, 1):
        _, says = dl.voice_says(T, st["word"], P.SCOPE, voice)
        args = [a.strip() for a in st["args"].split("|")] if st["args"] else []
        body = dl.fill(says, ["*%s*" % a if a and not re.match(r'^[\d."-]', a) else a for a in args])
        line = dl.mark(T, voice, "@line") if hasattr(dl, "mark") else "{n}. *{name}* is {body}."
        out.append(line.replace("{n}", str(i)).replace("{name}", st["name"].strip()).replace("{body}", body))
    return out


def unclear_of(T, english, plain):
    """The either-or questions the English leaves open, each settled the way the gold steps settled it."""
    import derpish as dl
    out, grouped = [], any(s["word"] in ("group", "each pile", "count by") for s in plain)
    for r in dl.signals(T):
        if r["kind"] not in SETTLES:
            continue
        m = re.search(r"(?<![\w-])%s(?![\w-])\s+(\w+)" % re.escape(r["signal"]), english, re.I)
        if m:
            q = r["question"].format(before="", after=m.group(1))
            out.append("%s Settled: %s." % (q, "one for each" if grouped else "one overall"))
    return out


def pathway_examples():
    """Every gold step set (the same tasks and held-out rule as "english to steps") as a pathway. A set goes in only
    if its High form opens back to exactly its plain form and Pip reads both."""
    import derpish as dl
    if not hasattr(dl, "raise_steps"):
        return {"train": [], "test": []}   # needs PR 611's opens and raise
    T = dl.Language()
    out = {"train": [], "test": []}
    for s, es in english_examples().items():
        for e in es:
            gold = _steps(e["messages"][-1]["content"].splitlines())
            if not gold:
                continue
            plain = dl.open_steps(T, gold)
            high = dl.raise_steps(T, plain)
            hl, pl = _lines(high, REGISTER), _lines(plain)
            back = _steps(hl, REGISTER)
            if back is None or steps_key(dl.open_steps(T, back)) != steps_key(plain) or _steps(pl) is None:
                continue
            english = e["messages"][1]["content"].split(": ", 1)[1]
            unclear = unclear_of(T, english, plain)
            answer = "Unclear:\n%s\nHigh:\n%s\nDerpish:\n%s" % ("\n".join(unclear) or "nothing", "\n".join(hl),
                                                                 "\n".join(pl))
            out[s].append(H.ex(PATH_ASK + english, answer, "pathway", "pathway"))
    return out


def steps_key(steps):
    names = {st["name"]: "#%d" % i for i, st in enumerate(steps)}
    return [(st["word"], "|".join(names.get(a, a) for a in st["args"].split("|"))) for st in steps]


def parts_of(answer):
    m = re.search(r"Unclear:\s*(.*?)\s*High:\s*(.*?)\s*Derpish:\s*(.*)\Z", answer or "", re.S)
    return (m.group(1).strip(), m.group(2).strip().splitlines(), m.group(3).strip().splitlines()) if m else None


def check_pathway(a, want):
    """{part: ok}: unclear the same, High opens to the plain part, plain the same steps as the gold."""
    import derpish as dl
    T = dl.Language()
    got, gold = parts_of(a), parts_of(want)
    if not got:
        return {"pathway shape": False, "pathway unclear": False, "pathway high opens": False, "pathway steps": False}
    pg, ph = _steps(got[2]), _steps(got[1], REGISTER)
    plain_ok = pg is not None and steps_key(pg) == steps_key(_steps(gold[2]))
    return {"pathway shape": True, "pathway unclear": kin.same(got[0], gold[0]),
            "pathway high opens": ph is not None and pg is not None and steps_key(dl.open_steps(T, ph)) == steps_key(pg),
            "pathway steps": plain_ok}


# ---- Dialect packs on a translator: three shapes, tested side by side (fork translator-packs) ----
# Will 2026-12-19: one agent that knows every pack, contradictions included, and turns off what isn't relevant; or
# Derpish in the weights with packs added on top. He prefers adding on top (new Dialects without changing the core).
#   tagged   one model trained on every pack, each example tagged with the packs that are on
#   adapter  the core model trained once; each pack its own small adapter, plugged in and out
#   context  the core model trained once to read pack rows put in front of it; a new pack is only rows
SHAPES = ("tagged", "adapter", "context")
UNSEEN = "willows"   # a whole pack no shape trains on: can a new Dialect join without retraining?
CORE_TERMS = os.path.join(H.MODS, "derpish", "rows", "terms.csv")


def pack_terms():
    """[(pack, home or '', term, means)] from every Dialect pack's terms.csv; a home's cut is <pack scope>/<home>."""
    import derpish as dl
    out = []
    for pack, scope in dl.dialect_packs().items():
        f = os.path.join(dl.PACKS, pack, "terms.csv")
        if not os.path.exists(f):
            continue
        for r in kin.rows(f):
            rest = r["scope"][len(scope):].strip("/") if r["scope"].startswith(scope) else ""
            home = rest if rest in dl.home_cuts(pack) else ""
            out.append((pack, home, r["term"], r["means"]))
    return out


def ask_line(term):
    import derpish as dl
    T = dl.Language()
    return T.voices[("little", "@ask")]["says"].replace("{w}", term)


def core_meaning(term):
    return next((r["means"] for r in kin.rows(CORE_TERMS) if r["term"].lower() == term.lower()), None)


def on_label(pack, home):
    return pack + ("/" + home if home else "")


def pack_cases():
    """Every term asked with its pack on (its meaning), and with it off (Derpish's core meaning if core has one,
    else the don't-know line). A home's own term is also asked under another home's cut of the same pack: off there.
    The off cases are the contradictions: the same question, a different right answer."""
    import derpish as dl
    terms = pack_terms()
    cases = []
    for pack, home, term, means in terms:
        on = on_label(pack, home)
        cases.append({"on": [on], "pack": pack, "term": term, "want": means, "case": "on"})
        others = [p for p in sorted({t[0] for t in terms}) if p != pack]
        other = others[int(hashlib.sha256(term.encode()).hexdigest(), 16) % len(others)]
        cases.append({"on": [other], "pack": pack, "term": term, "want": core_meaning(term) or ask_line(term),
                      "case": "off, core meaning" if core_meaning(term) else "off, another pack"})
        cases.append({"on": [], "pack": pack, "term": term, "want": core_meaning(term) or ask_line(term),
                      "case": "off, no pack"})
        if home:
            elsewhere = next((h for h in sorted(dl.home_cuts(pack)) if h != home), None)
            if elsewhere:
                cases.append({"on": [on_label(pack, elsewhere)], "pack": pack, "term": term,
                              "want": ask_line(term), "case": "off, another home's cut"})
    return cases


def rows_text(on):
    """The context shape: the active packs' terms, as rows in front of the question."""
    lines = []
    for pack, home, term, means in pack_terms():
        if pack in [o.split("/")[0] for o in on] and (not home or on_label(pack, home) in on):
            lines.append("- %s: %s" % (term, means))
    return "Packs on: %s\n%s\n" % (", ".join(on) or "none", "\n".join(lines)) if on else "Packs on: none\n"


def pack_example(c, shape):
    q = "What does *%s* mean here?" % c["term"]
    if shape == "tagged":
        q = "[packs: %s] %s" % (", ".join(c["on"]) or "none", q)
    elif shape == "context":
        q = rows_text(c["on"]) + q
    e = H.ex(q, c["want"], "pack " + c["case"], "exact")
    e["on"], e["pack"] = c["on"], c["pack"]
    return e


def pack_sets(shape):
    """{set: [examples]}. 'train' and 'recall' hold the same questions (recall measures whether packs that disagree
    stay apart once both are learned); 'unseen' is the whole UNSEEN pack, which nothing trains on. For adapter,
    train is split per pack: adapters/<pack> gets the questions asked with that pack on, base gets the rest."""
    out = {"train": [], "recall": [], "unseen": []}
    for c in pack_cases():
        e = pack_example(c, shape)
        if c["pack"] == UNSEEN or UNSEEN in [o.split("/")[0] for o in c["on"]]:
            out["unseen"].append(e)
        else:
            out["train"].append(e)
            out["recall"].append(e)
    return out


def build_packs(out_dir, shape):
    """The pack part for one shape, next to the base kit: train.jsonl (or base + adapters/<pack>/train.jsonl),
    recall.jsonl and unseen.jsonl."""
    d = os.path.join(out_dir, "packs-" + shape)
    os.makedirs(d, exist_ok=True)
    sets = pack_sets(shape)
    files = {"recall": sets["recall"], "unseen": sets["unseen"]}
    if shape == "adapter":
        by = {}
        for e in sets["train"]:
            by.setdefault(e["on"][0].split("/")[0] if e["on"] else "base", []).append(e)
        for k, es in by.items():
            files[os.path.join("adapters", k, "train") if k != "base" else "train"] = es
    else:
        files["train"] = sets["train"]
    counts = {}
    for name, es in files.items():
        p = os.path.join(d, name + ".jsonl")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.writelines(json.dumps({k: v for k, v in e.items() if k not in ("on", "pack")}) + "\n" for e in es)
        counts[name] = len(es)
    return counts


def build(out_dir):
    H.MID = "ember-pocket"   # Hearth's slice files: every scope
    os.makedirs(out_dir, exist_ok=True)
    sl = H.slice_examples()
    parts = {"english to steps": english_examples(), "pathway": pathway_examples(), "plain": sl,
             "home": home_examples(sl), "high": H.high_examples()}
    held_in = {e["messages"][1]["content"] for p in parts.values() for e in p["test"]}
    train = [e for p in parts.values() for e in p["train"] if e["messages"][1]["content"] not in held_in]
    held = [e for p in parts.values() for e in p["test"]]
    paths = {}
    for name, rows_ in (("train", train), ("held", held)):
        paths[name] = os.path.join(out_dir, name + ".jsonl")
        with open(paths[name], "w", encoding="utf-8") as f:
            f.writelines(json.dumps(e) + "\n" for e in rows_)
    receipt = {"words": H.words_pin(), "register": REGISTER or "plain", "kit": "translator", "counts": {k: {s: len(v[s]) for s in v} for k, v in parts.items()},
               "train": len(train), "held": len(held),
               "sha256": {k: hashlib.sha256(open(p, "rb").read()).hexdigest() for k, p in paths.items()}}
    receipt["packs"] = {sh: build_packs(out_dir, sh) for sh in SHAPES}
    with open(os.path.join(out_dir, "receipt.json"), "w") as f:
        json.dump(receipt, f, indent=1)
    return receipt


def steps_of(text):
    """Pip's reading of step lines: (word, slots) per step, names left out. None if Pip asks about any line."""
    import pairing as P
    import unsure
    _, T = P.language()
    lines = [x for x in (text or "").splitlines() if re.match(r"^\s*\d+\.", x)]
    if not lines:
        return None
    got, asks, _ = unsure.understand(T, "tables", lines, voice=None)
    if asks or not got:
        return None
    names = {n: "#%d" % i for i, (n, _, _) in enumerate(got)}   # a step's name may change; what refers to it may not
    return [(w, "|".join(names.get(a, a) for a in args.split("|"))) for _, w, args in got]


def check(held_path, answers_path):
    held = [json.loads(l) for l in open(held_path, encoding="utf-8")]
    ans = H.join_answers(held, answers_path)   # exact coverage or ValueError (audit 3, Codex 07)
    by = {}
    golds = {}   # a question asked more than once has several right plans; matching any of them counts
    for e in held:
        golds.setdefault(e["messages"][1]["content"], []).append(e["messages"][-1]["content"])
    for e, a in zip(held, ans):
        if e["kind"] in ("slice write", "slice say little", "voice", "voice words") or e["kind"].startswith(("to ", "from ")):
            a = H.fair("say little", a)   # the same fairness as the gold: no line number or sample value the question never gave
        want = e["messages"][-1]["content"]
        others = golds[e["messages"][1]["content"]]
        if e["check"] == "pathway":
            got = [check_pathway(a, w) for w in others]
            best = max(got, key=lambda g: (g["pathway steps"], sum(g.values())))
            for k, ok in best.items():
                n, r = by.get(k, (0, 0))
                by[k] = (n + 1, r + int(ok))
            continue
        if e["check"] == "same steps":
            got = steps_of(a)
            ok = got is not None and any(got == steps_of(w) for w in others)
            n, k = by.get(e["kind"] + ", Pip reads it", (0, 0))
            by[e["kind"] + ", Pip reads it"] = (n + 1, k + int(got is not None))
        else:
            ok = any(kin.same(a, w) for w in others)
        n, k = by.get(e["kind"], (0, 0))
        by[e["kind"]] = (n + 1, k + int(ok))
    return {kind: {"of": n, "right": k} for kind, (n, k) in sorted(by.items())}


def raise_near_misses(out_csv):
    """Where a High word almost fits a real plan but raise_steps leaves it plain (Derpish thread, 2026-12-21: which
    raise rows to add, from data, not guesses). For every gold step set and every multi-step High pattern in opens.csv,
    a window of the plan is a near miss when it fails for exactly one reason:
      one word      every step's word matches but one, in shapes of 3 or more (the row, and the plan's word)
      order         the same words, in another order
      args          every word matches, but a slot or a step reference doesn't line up
      temp reused   it matches, but an in-between step is used again later, so raising would lose a name
    One row per (High word, reason, what broke); count and one example plan."""
    import csv
    import derpish as dl
    H.MID = "ember-pocket"
    T = dl.Language()
    ops = [(h, rows) for h, rows in dl.opens(T).items() if len(rows) > 1]
    seen_sets, agg = set(), {}
    for es in english_examples().values():
        for e in es:
            gold = _steps(e["messages"][-1]["content"].splitlines())
            if not gold:
                continue
            plain = dl.open_steps(T, gold)
            key = json.dumps(steps_key(plain))
            if key in seen_sets:
                continue
            seen_sets.add(key)
            for high, rows in ops:
                want = [r["word"] for r in rows]
                for i in range(len(plain) - len(rows) + 1):
                    run = plain[i:i + len(rows)]
                    got = [s["word"] for s in run]
                    if got == want:
                        test = dl.raise_steps(T, run)
                        if len(test) == 1 and test[0]["word"] == high:
                            rest = plain[i + len(rows):]
                            temps = [s["name"] for s in run[:-1]]
                            if not any(t in s["args"].split("|") for s in rest for t in temps):
                                continue
                            reason, broke = "temp reused", "an in-between step is used later"
                        else:
                            reason, broke = "args", " / ".join("%s(%s)" % (s["word"], s["args"]) for s in run)
                    elif sorted(got) == sorted(want):
                        reason, broke = "order", " then ".join(got)
                    else:
                        diff = [(n, w, g) for n, (w, g) in enumerate(zip(want, got), 1) if w != g]
                        if len(diff) != 1 or len(rows) < 3:   # in a 2-step shape, one word off is just any step
                            continue
                        n, w, g = diff[0]
                        reason, broke = "one word", "row %d wants %s, plan says %s" % (n, w, g)
                    k = (high, reason, broke if reason != "args" else "")
                    a = agg.setdefault(k, {"count": 0, "example": "\n".join(_lines(plain))})
                    a["count"] += 1
    out = [{"high": h, "reason": r, "what broke": b, "count": a["count"], "example plan": a["example"]}
           for (h, r, b), a in sorted(agg.items(), key=lambda kv: (-kv[1]["count"], kv[0]))]
    os.makedirs(os.path.dirname(out_csv), exist_ok=True)
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["high", "reason", "what broke", "count", "example plan"])
        w.writeheader()
        w.writerows(out)
    return {"sets": len(seen_sets), "rows": len(out), "near misses": sum(r["count"] for r in out)}


def your_way_tally(out_csv):
    """What each "your way" step in the gold sets actually does, by its first word (Derpish thread, 2026-12-19: a
    your-way step is the agent's own skill, so a shape that repeats 10 or more times is a High word candidate)."""
    import collections
    import csv
    c, eg = collections.Counter(), {}
    for s in english_examples().values():
        for e in s:
            for line in e["messages"][-1]["content"].splitlines():
                m = re.search(r"is \*?(.+?)\*? done your way, to ", line)
                if m:
                    d = m.group(1).lower()
                    c[d.split()[0]] += 1
                    eg.setdefault(d.split()[0], d)
    os.makedirs(os.path.dirname(out_csv), exist_ok=True)
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["does", "steps", "candidate", "example"])
        for k, n in c.most_common():
            w.writerow([k, n, "yes" if n >= 10 else "", eg[k]])
    return dict(c.most_common())


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--out", required=True)
    b.add_argument("--register", default=None, help="butler: say the High part in PR 619's butler register")
    c = sub.add_parser("check")
    c.add_argument("--held", required=True)
    c.add_argument("--answers", required=True)
    c.add_argument("--register", default=None)
    sub.add_parser("your-way").add_argument("--out", default=os.path.join(HERE, "views", "your-way.csv"))
    sub.add_parser("near-misses").add_argument("--out", default=os.path.join(HERE, "views", "raise-near-misses.csv"))
    x = ap.parse_args(argv)
    global REGISTER
    REGISTER = getattr(x, "register", None)
    if x.cmd == "near-misses":
        return print(json.dumps(raise_near_misses(x.out)))
    if x.cmd == "your-way":
        return print(json.dumps(your_way_tally(x.out)))
    print(json.dumps(build(x.out) if x.cmd == "build" else check(x.held, x.answers), indent=1))


if __name__ == "__main__":
    main()
