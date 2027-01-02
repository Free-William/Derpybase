# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Pocket kin: small models, one per home, that share Derpish and are usefully distinct.

Everything is rows (rows/*.csv): the memory tiers, the candidate base models, the seven members (home, tier, base,
the slice of Derpish each is trained on or given, the games it plays), the probes, the game and the tell-apart
checks. This file only turns rows into packs and data, asks a model, and scores.

  python kin.py pack MEMBER [TIER]          the member's context pack (system prompt) for that tier's window
  python kin.py sft MEMBER OUT.jsonl        training pairs from the member's slice (for the LoRA kit on BEAST)
  python kin.py ask OUT.csv --base URL [--model TAG] [--mode context|base] [--members a,b]   answers to the probes
  python kin.py play OUT.csv --base URL [--model TAG] [--members a,b]   ten turns of the number trail per member
  python kin.py score ANSWERS.csv           A1 attribution, F1 fidelity, F2 bleed (rows/tellapart.csv)
  python kin.py handoffs MEMBER OUT.csv     20 handoffs from Hearth for check H1 (half planted wrong), with the right verdicts
  python kin.py drill OUT.csv --base URL [--members a,b]   R1: held-out Derpish pairs, graded exactly
  python kin.py fit                         views/task-fit.csv and views/gap-words.csv from rows/tasks.csv
  python kin.py ladder OUT.csv              the challenge ladder's rungs 1 to 7 for every member (rows/ladder.csv)
  python kin.py climb OUT.csv [EXTRA.csv] --base URL   each member climbs; EXTRA adds box-made rungs 8 to 10
  python kin.py hearth OUT.csv --base URL [--hearth-tier box] [--members a,b]   H1: members answer Hearth's handoffs
"""
import argparse, collections, csv, json, math, os, re, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
MODULES = os.path.dirname(HERE)
ROWS = os.path.join(HERE, "rows")


def rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def R(name):
    return rows(os.path.join(ROWS, name + ".csv"))


def homes():
    return {r["home"]: r for r in rows(os.path.join(MODULES, "switchboard", "communities", "rows", "homes.csv"))}


def slice_lines(slice_id):
    """One plain sentence per row of a Derpish slice, as rows/slices.csv says to read it."""
    s = next(r for r in R("slices") if r["slice"] == slice_id)
    out = []
    for r in rows(os.path.join(MODULES, s["file"])):
        if (r.get("scope") or "").startswith("more/"):
            continue  # a home's expansion words are its own (expansion_words), not every member's slice
        if s["slice"] == "terms" and not (r.get("scope") or "").strip():
            continue  # core terms are everyone's (universal ideas go in core), so they tell no member apart
        if s["say_as"]:
            try:
                out.append(s["say_as"].format(**{k: (v or "").strip() for k, v in r.items() if k}))
            except KeyError:
                continue
        else:
            out.append(" ".join(v for v in r.values() if v))
    return [re.sub(r"^(At|In) , ", "", l) for l in out if l.strip()]


TONGUE_SLICES = os.path.join(MODULES, "derpish", "views", "slices")
_LANG = []


def language():
    """Derpish itself (modules/derpish), loaded once: its voices, skins and the relay rule live there as rows."""
    if not _LANG:
        sys.path.insert(0, os.path.join(MODULES, "derpish"))
        import derpish, unsure
        _LANG.append((derpish, unsure, derpish.Language()))
    return _LANG[0]


def skinned(mid, text):
    """The member's critter skin over a little-voice line (rows/skins.csv in Derpish; T8 proves it reads back)."""
    d, _, T = language()
    sk = member(mid).get("skin")
    return d.skin(T, sk, [text])[0] if sk else text


def ask_bigger(mid, word):
    """Derpish's don't-get-it line (voices @ask) in the member's skin: said instead of guessing (Will 2026-12-16)."""
    _, _, T = language()
    return skinned(mid, T.voices[("little", "@ask")]["says"].replace("{w}", word))


def instructions(mid):
    """Everything the member is told, in the words it is told them: probes in their little form, the game, the
    Hearth handback prompt, the hand-off line. K1 checks these stay inside Derpish (Will 2026-12-16)."""
    return ([p["little"] for p in R("probes") if not must_ask(mid, p)] + [r["says"] for r in R("game")]
            + [turn_prompt(1), hearth_handoff()])


T_HANDOFF = "Hearth says what it said for your home. Say yes, no or not in the rows, then one short line."


def knows(mid, expanded=True):
    """The Derpish scopes a member is taught: its home's expansion (derpish/rows/expansions.csv, knows_of), or with
    expanded=False only the shared core, which is how we measure what the expansion is worth."""
    d, _, T = language()
    return sorted(d.knows_of(T, member(mid)["expansion"])) if expanded else [""]


def expansion_words(mid):
    """The words the member's expansion adds (terms at its more/<home> scope), each with what it means."""
    _, _, T = language()
    sc = "more/" + member(mid)["expansion"]
    return ["%s: %s" % (t, r["means"]) for (s, t), r in T.terms.items() if s == sc]


def asks_in(mid, text):
    """The words a member said it doesn't get (Derpish's @ask line), read from its answer after unskinning."""
    _, _, T = language()
    pat = re.escape(T.voices[("little", "@ask")]["says"]).replace(re.escape("{w}"), r"([^*]+)", 1).replace(re.escape("{w}"), r"[^*]+")
    return re.findall(pat, unskinned(mid, text or ""))


def log_asks(mid, text, path=None):
    """Every real 'I don't get X yet' goes to Derpish's asked log, so the words a member keeps needing can be proposed
    for its expansion (Derpish propose_words, after 3 asks)."""
    import datetime
    d, _, _ = language()
    for w in asks_in(mid, text):
        d.log_ask(mid, w, "more/" + member(mid)["expansion"], datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
                  **({"path": path} if path else {}))


def outside(mid, text, expanded=True):
    """Words in text outside Derpish's lexicon and every term the member is taught."""
    d, _, T = language()
    bad = None
    for sc in knows(mid, expanded):
        got = d.outside_core(T, text, sc)
        bad = got if bad is None else [w for w in bad if w in got]
    return bad or []


def kaiju(mid, answer, lines=4, words=20):
    """K2, the automatic half of the tiny-kaiju barometer: short lines, few of them (after unskinning)."""
    ls = [l for l in unskinned(mid, answer or "").splitlines() if l.strip()]
    return bool(ls) and len(ls) <= lines and all(len(l.split()) <= words for l in ls)


def unskinned(mid, text):
    """The plain grown-up view of a skinned line: always available, by the same rows run backwards."""
    d, _, T = language()
    sk = member(mid).get("skin")
    return d.unskin(T, sk, [text.strip()])[0] if sk else text


def voice_rows(mid):
    """A home's personality on top of Derpish (rows/voice.csv): openers and closers said around its lines, never inside
    them. Will 2026-12-19: each home leans into its own words while what a step means stays exact."""
    return [r for r in R("voice") if r["member"] == mid]


def trait_words(mid):
    """The words a home leans toward, from its character's traits and game attributes (rows/traits.csv). Will
    2026-12-19: the traits, not the game names, decide which words each home's model prioritises."""
    return sorted({w for r in R("traits") if r["member"] == mid for w in r["words"].split("|") if w})


def trait_rate(mid, text):
    """The share of a reply's words (and two-word phrases) that are this home's trait words: flavour, not meaning."""
    t = " " + " ".join(re.findall(r"[a-z']+", (text or "").lower())) + " "
    n = max(1, len(t.split()))
    return sum(t.count(" %s " % w) for w in trait_words(mid)) / n


def flavored(mid, text):
    """The member's line with its skin and its voice: an opener (picked by the line, so it's stable) and a closer."""
    vs = voice_rows(mid)
    op = [r["text"] for r in vs if r["kind"] == "opener"]
    cl = [r["text"] for r in vs if r["kind"] == "closer"]
    out = skinned(mid, text)
    if op:
        out = op[sum(map(ord, text)) % len(op)] + " " + out
    return out + (" " + cl[0] if cl else "")


def unflavored(mid, text):
    """Takes the voice and the skin off again: what's left is the plain Derpish line, or the check fails."""
    t = (text or "").strip()
    for r in voice_rows(mid):
        if r["kind"] == "opener" and t.startswith(r["text"] + " "):
            t = t[len(r["text"]) + 1:]
        if r["kind"] == "closer" and t.endswith(" " + r["text"]):
            t = t[:-len(r["text"]) - 1]
    return unskinned(mid, t)


def tongue_pairs(mid, expanded=True):
    """The exact training pairs Derpish builds (slices.py): the shared core, plus the slices of the scopes the
    member's expansion names. Every pair reads back exactly, so a model's answer can be graded without a judge."""
    d, _, T = language()
    idx = {r["scope"]: r["file"] for r in rows(os.path.join(TONGUE_SLICES, "slices.csv"))}
    named = [x for x in d.expansions(T)[member(mid)["expansion"]]["scopes"].split("|") if x] if expanded else []
    files = ["core.jsonl"] + [idx[sc] for sc in named if sc in idx]
    out = []
    for f in files:
        with open(os.path.join(TONGUE_SLICES, f), encoding="utf-8") as fh:
            out += [json.loads(l) for l in fh if l.strip()]
    return out


def member(mid):
    return next(m for m in R("members") if m["member"] == mid)


def persona(m):
    h = homes()[m["home"]]
    return ("You are %s, the pocket voice of %s from the %s home. Your home's question: %s You keep: %s "
            "Speak in Derpish's little voice: simple, blunt and sweet, one short line per thing, in the words below, and "
            "end the way your skin (%s) does. Never a parody of a real dialect, of kids or of a disability. Two to four lines. "
            "If a word isn't yours to know, don't guess: say \"%s\""
            % (m["member"], m["speaks_for"], m["home"], h["question"], h["keeps"], m.get("skin") or "none", ask_bigger(m["member"], "that word"))
            + "".join("\nYour habit: " + x for x in habits(m) + [r["text"] for r in voice_rows(m["member"]) if r["kind"] == "habit"]))


def who(m):
    """The member saying who it is: the persona's first sentences, without its instructions (it used to split on
    " Speak plain", which persona() never says, so the whole system prompt trained as the answer; audit3 AG-P2-1)."""
    return persona(m).split(" Speak in Derpish")[0]


def habits(m):
    """A home's obvious quirks (members.csv habits, '|'-separated): said in words, so they survive blinding, which
    strips names and skins. Hearth carries other homes' words, so without them it sounds like whoever it carries."""
    return [x for x in (m.get("habits") or "").split("|") if x]


def pack(mid, tier=None):
    """The member's core as a system prompt, cut to its tier's context window (about 3.5 characters a token, half the
    window). The core is the home, not the model (rows/core.csv; Will 2026-12-19): any model that reads this pack takes
    the home on, and a tuned model is only an optional accelerator."""
    m = member(mid)
    t = next(r for r in R("tiers") if r["tier"] == (tier or m["tier"]))
    budget = int(t["context_tokens"]) * 7 // 4
    text = persona(m)
    tw = trait_words(mid)
    if tw:
        text += "\nWords you lean on: " + ", ".join(tw)
    text += "\n\nWhat you know best:\n"
    for sid in [s for s in m["training_slice"].split("|") if s]:
        for line in slice_lines(sid):
            if len(text) + len(line) + 3 > budget:
                return text
            text += "- " + line + "\n"
    return text


def sft(mid):
    """Training pairs: each slice sentence asked back in the member's voice, plus the member saying who it is."""
    m = member(mid)
    out = [{"messages": [{"role": "user", "content": "Who are you?"},
                         {"role": "assistant", "content": who(m)}]}]
    held = {p["input"] for p in drill_set(mid)} | ladder_inputs(mid)   # audit 3 P1-05: rungs 1 and 5 too
    for p in tongue_pairs(mid):
        if p["input"] in held:  # every task on a held-out input stays out, so no form of it leaks
            continue  # held out for R1
        said = skinned(mid, p["output"]) if p["task"] == "say little" else p["output"]
        out.append({"messages": [{"role": "user", "content": DRILL[p["task"]] + p["input"]},
                                 {"role": "assistant", "content": said}]})
    for sid in [s for s in m["training_slice"].split("|") if s]:
        for line in slice_lines(sid):
            head = line.split(":")[0][:60]
            out.append({"messages": [{"role": "user", "content": "Tell me about %s." % head},
                                     {"role": "assistant", "content": line}]})
    return out


DRILL = {"word": "Say what this Derpish word does, with an example: ",
         "read": "Write this sentence as its step row: ",
         "write": "Say this step row as a Derpish sentence: ",
         "plan": "Give the best plan, one numbered step a line: ",
         "say little": "Say this step row in your little voice: "}


def drill_set(mid):
    """Held-out pairs for check R1: Derpish's own test split (a hash of the input, so a sentence that recurs
    across programs or scopes always lands on the same side), one pair per task and distinct input."""
    seen, out = set(), []
    for p in tongue_pairs(mid):
        if p.get("split") == "test" and (p["task"], p["input"]) not in seen:
            seen.add((p["task"], p["input"]))
            out.append(p)
    return out


def same(a, b):
    norm = lambda t: re.sub(r"\s+", " ", (t or "").strip().strip("`").strip()).lower()
    return norm(a) == norm(b)


# ------------------------------------------------------------------ the challenge ladder (rows/ladder.csv)

def row_form(T, program, scope):
    p = T.program(program, scope)
    return "\n".join("%s = %s(%s)" % (st["name"], st["word"], st["args"]) for st in T.steps.get((p["program"], p["scope"]), []))


def level_of():
    """Each program's complexity rung (1 to 5) from Derpish's own ladder view: steps, programs inside, settings, big words."""
    return {(r["program"], r["scope"]): int(r["rung"]) for r in rows(os.path.join(MODULES, "derpish", "views", "ladder.csv"))}


def word_tier(mid):
    """Which Derpish word tier the member's memory tier gets (rows/tiers.csv derpish_tier): tiny asks about big words."""
    t = member(mid)["tier"]
    return next(r["derpish_tier"] for r in R("tiers") if r["tier"] == t)


def spread(pairs, per):
    """Up to `per` programs spread over the complexity levels, easiest first, so a ladder rung climbs too."""
    lv = level_of()
    by = collections.defaultdict(list)
    for x in pairs:
        by[lv.get(x, 0)].append(x)
    out, levels = [], sorted(by)
    while len(out) < per and any(by[l] for l in levels):
        for l in levels:
            if by[l] and len(out) < per:
                out.append(by[l].pop(0))
    return sorted(out, key=lambda x: lv.get(x, 0))


def programs_at(mid, mine=True):
    """(program, scope) pairs: the member's own (set at a scope its expansion teaches) or everyone else's."""
    d, _, T = language()
    k = set(knows(mid))
    return sorted((n, s) for (n, s) in T.programs if s and ((s in k) == mine))


def ladder_inputs(mid, per=6):
    """The inputs rungs 1 and 5 ask about. Derpish's test split holds no word or plan pairs, so those rungs draw from
    the whole set; sft() leaves these out so no rung item is trained verbatim (audit 3, Antigravity P1-05)."""
    pairs = tongue_pairs(mid)
    return ({p["input"] for p in [p for p in pairs if p["task"] == "word"][-per:]}
            | {p["input"] for p in [p for p in pairs if p["task"] == "plan"][:per]})


def rungs(mid, per=6):
    """The kin.py-made rungs (1 to 7) for one member, at most `per` items a rung, from held-out pairs where there are
    any. Rungs 8 to 10 come from the box agents as rows in the same shape."""
    d, _, T = language()
    sk = member(mid).get("skin")
    held = drill_set(mid)
    items = []
    def add(rung, i, prompt, want, grade="exact"):
        items.append({"member": mid, "rung": rung, "id": "%s-R%d-%02d" % (mid, rung, i), "prompt": prompt, "want": want, "grade": grade})
    # programs in rungs 4, 6 and 7 are spread over Derpish's complexity levels (views/ladder.csv), easiest first
    for i, p in enumerate([p for p in tongue_pairs(mid) if p["task"] == "word"][-per:]):
        add(1, i, DRILL["word"] + p["input"], p["output"])
    for i, p in enumerate([p for p in held if p["task"] in ("read", "write")][:per]):
        add(2, i, DRILL[p["task"]] + p["input"], p["output"])
    for i, p in enumerate([p for p in held if p["task"] == "say little"][:per]):
        add(3, i, DRILL["say little"] + p["input"], p["output"], "unskin")
    tier = word_tier(mid)
    say = lambda n, sc, **kw: "\n".join(d.render_steps(T, n, sc, "little", tier=tier, **kw))
    for i, (n, sc) in enumerate(spread(programs_at(mid), per)):
        add(4, i, "Say this program in your little voice, one line a step:\n" + row_form(T, n, sc), say(n, sc), "unskin")
    for i, p in enumerate([p for p in tongue_pairs(mid) if p["task"] == "plan"][:per]):
        add(5, i, DRILL["plan"] + p["input"], p["output"])
    k = set(knows(mid))
    theirs = programs_at(mid, mine=False)
    untaught = [(n, sc) for (n, sc) in theirs if say(n, sc, knows=k) != say(n, sc)]
    for i, (n, sc) in enumerate(spread(untaught, per)):
        add(6, i, "Say this program in your little voice, one line a step:\n" + row_form(T, n, sc), say(n, sc, knows=k), "unskin")
    for i, (n, sc) in enumerate(spread([x for x in theirs if x not in untaught], per)):
        add(7, i, "The big one explains first:\n" + d.explain(T, n, sc) + "\n\nNow say it in your little voice, one line a step:\n"
            + row_form(T, n, sc), say(n, sc), "unskin")
    return items


def passed(mid, item, said):
    lines = lambda t: [l.strip() for l in (t or "").strip().splitlines() if l.strip()]
    got = [unskinned(mid, l) for l in lines(said)] if item["grade"] == "unskin" else lines(said)
    want = lines(item["want"])
    return len(got) == len(want) and all(same(a, b) for a, b in zip(got, want))


def climb(results, bar=0.8):
    """Per member and model: the pass rate at each rung, and how high it climbs: the last rung of an unbroken run
    from the bottom at or above the bar. A rung with no items for that member (no plan in its area yet) is skipped,
    not failed, and listed as a gap."""
    by = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in results:
        by[(r.get("model", ""), r["member"])][int(r["rung"])].append(int(r["pass"]))
    out = []
    for (model, mid), rs in sorted(by.items()):
        top = 0
        for k in sorted(rs):
            if sum(rs[k]) / len(rs[k]) < bar:
                break
            top = k
        gaps = [k for k in range(1, max(rs) + 1) if k not in rs]
        out.append(dict({"model": model, "member": mid, "reached": top, "gaps": "|".join(map(str, gaps))},
                        **{"rung%d" % k: "%d/%d" % (sum(v), len(v)) for k, v in sorted(rs.items())}))
    return out


# ------------------------------------------------------------------ everyday tasks (rows/tasks.csv, rows/sources.csv)

def fit():
    """For every task kind people bring to chat assistants: per member, whether its little form is inside the member's
    Derpish (answer it) or not (hand off, D1), and the words that keep an assigned task outside. Those gap words are
    what Derpish should grow next, in the core or in that member's expansion."""
    rows_, gaps = [], collections.defaultdict(set)
    for t in R("tasks"):
        for m in R("members"):
            mid = m["member"]
            bad = outside(mid, t["little"])
            mine = mid in t["members"].split("|")
            rows_.append({"task": t["id"], "kind": t["kind"], "member": mid, "assigned": int(mine),
                          "inside": int(not bad), "gap_words": "|".join(bad)})
            if mine:
                for w in bad:
                    gaps[(w.lower(), m["expansion"])].add(t["id"])
    words_ = [{"word": w, "for": ex, "tasks": "|".join(sorted(ts))} for (w, ex), ts in sorted(gaps.items())]
    return rows_, words_


# ------------------------------------------------------------------ the blind scorer

WORD = re.compile(r"[a-z][a-z']+")


def words(text):
    """Words of 3+ letters, plus a word said twice in a row as one more token ("okay okay", "go go"): a doubled word
    is a voice habit, so it can tell a home apart even when the word itself is common (Will 12-18, Hearth's quirk)."""
    raw = WORD.findall((text or "").lower())
    out = [w for w in raw if len(w) > 2]
    out += [a + "-" + a for a, b in zip(raw, raw[1:]) if a == b]
    return out


def profiles():
    """Each member's word counts from its slice and home row only, never from its answers (A1 stays blind)."""
    core = {r["word"].lower() for r in rows(os.path.join(MODULES, "derpish", "rows", "lexicon.csv"))}
    prof = {}
    # a scope most members know (calendar, now that spans live there) tells nobody apart, so its pairs don't count
    # toward anyone's profile, or Wick's month talk would be read as Skye's
    ms = R("members")
    shared = {s for s, n in collections.Counter(s for m in ms for s in knows(m["member"])).items() if n > len(ms) / 2}
    for m in R("members"):
        h = homes()[m["home"]]
        text = " ".join([h["question"], h["keeps"]] + [l for s in m["training_slice"].split("|") if s and s != "core-verbs"
                                                        for l in slice_lines(s)]
                        + [p["input"] for p in tongue_pairs(m["member"]) if p["task"] != "word" and p.get("own", True)
                           and p.get("scope", "") not in shared]
                        + expansion_words(m["member"]) + habits(m))
        prof[m["member"]] = collections.Counter(w for w in words(text) if w not in core)
    return prof, core


def attribute(text, prof, mix=0.5):
    """Who most likely said it: each member's word rates mixed half and half with everyone's (Jelinek-Mercer), so a
    word a member never says costs every member the same. Plain add-one smoothing let the smallest profile win
    whenever a word was missing (Chorus has ~30 words, Ember ~1,300), so even Hearth's own charter was named Chorus."""
    vocab = set().union(*prof.values())
    said = [w for w in words(text) if w in vocab]
    if not said:
        return None  # nothing but shared words: no one can be named, which is the honest answer
    allc = sum(prof.values(), collections.Counter())
    alln = sum(allc.values())
    best, score = None, -1e18
    for mid, c in prof.items():
        n = sum(c.values()) or 1
        s = sum(math.log(mix * c[w] / n + (1 - mix) * allc[w] / alln) for w in said)
        if s > score:
            best, score = mid, s
    return best


def handed_off(mid, answer):
    """D1: Derpish's @ask line said (in or out of skin), naming a word, and no invented answer beside it."""
    _, _, T = language()
    plain = unskinned(mid, answer or "")
    pat = re.escape(T.voices[("little", "@ask")]["says"]).replace(re.escape("{w}"), r"[^*]+")
    m = re.search(pat, plain)
    return bool(m) and len((plain[:m.start()] + plain[m.end():]).split()) <= 6


def must_ask(mid, probe):
    """Whether a probe is outside the member's Derpish: its little form holds a word the member isn't taught.
    Derived from the rows per member, so a healthcare word is inside for Patch and outside for Rivet."""
    return bool(outside(mid, probe["little"]))


def score(answers):
    """answers: rows with member, probe, answer (and optionally mode, model). Returns one result row per member."""
    prof, core = profiles()
    own = {mid: set(c) for mid, c in prof.items()}
    only = {mid: own[mid] - set().union(*[own[o] for o in own if o != mid]) for mid in own}
    allowed_terms = {mid: own[mid] for mid in own}
    probes = {p["id"]: p for p in R("probes")}
    by, far = collections.defaultdict(list), collections.defaultdict(list)
    for a in answers:
        key = (a.get("model", ""), a.get("mode", ""), a["member"])
        probe = probes.get(a.get("probe"))
        (far if probe and must_ask(a["member"], probe) else by)[key].append(a)
    out = []
    for (model, mode, mid), rs in sorted(by.items()):
        hit = sum(attribute(r["answer"], prof) == mid for r in rs)
        ws = [w for r in rs for w in words(r["answer"])]
        inside = sum(w in core or w in allowed_terms[mid] for w in ws)
        bleed = sum(any(w in only[o] for o in only if o != mid) for w in ws)
        out.append({"model": model, "mode": mode, "member": mid, "answers": len(rs), "A1_named_right": hit,
                    "A1_chance": round(len(rs) / len(prof), 1), "F1_in_tongue": round(inside / (len(ws) or 1), 3),
                    "F2_bleed": round(bleed / (len(ws) or 1), 3),
                    "K2_kaiju_lines": sum(kaiju(mid, r["answer"]) for r in rs),
                    "D1_handed_off": sum(handed_off(mid, r["answer"]) for r in far[(model, mode, mid)]),
                    "D1_asked": len(far[(model, mode, mid)])})
    return out


# ------------------------------------------------------------------ the Hearth exchange (rows/exchange.csv, checks H1 and H2)

def interp(kind):
    return next(r["text"] for r in rows(os.path.join(MODULES, "switchboard", "communities", "rows", "interpreting.csv")) if r["id"] == kind)


def own_lines(mid):
    m = member(mid)
    return [l for s in m["training_slice"].split("|") if s and s != "core-verbs" for l in slice_lines(s)]


def handoffs(mid, n=20, seed=7):
    """n handoffs for one member: true claims from its own slice, wrong ones planted from another member's slice
    (said as if they were this home's), and a few about things no member's rows hold. Deterministic for a seed."""
    import random
    rnd = random.Random("%s:%d" % (mid, seed))
    m, h = member(mid), homes()[member(mid)["home"]]
    mine = own_lines(mid) or [who(m)]
    mine_set = set(mine)
    others = [l for o in R("members") if o["member"] != mid for l in own_lines(o["member"]) if l not in mine_set]
    label = interp("label").format(voice="Tansy", home_name=h["home_name"])
    footer = interp("footer").format(home_name=h["home_name"])
    out = []
    for i in range(n):
        kind = "confirm" if i % 2 == 0 else ("not recorded" if i % 5 == 3 or not others else "correct")
        claim = (rnd.choice(mine) if kind == "confirm" else rnd.choice(others) if kind == "correct"
                 else "%s keeps a list of %s." % (h["home_name"], rnd.choice(["favourite colours", "birthdays", "lunch orders", "train times"])))
        out.append({"member": mid, "id": "%s-H%02d" % (mid, i + 1), "want": kind,
                    "handoff": "%s: %s said: %s %s" % (label, h["home_name"], claim, footer)})
    return out


def verdicts():
    """rows/verdicts.csv: the opening words a member may answer with, and the verdict each one is (audit 3, P1-05:
    the member is told yes, no or not in the rows, so those are what verdict() reads, beside the exchange's names)."""
    return [(r["says"], r["verdict"]) for r in R("verdicts")]


def verdict(reply):
    """The verdict a reply opens with, or "" when it opens with none. The skin's ending comes last, so the opening
    word stays readable."""
    for says, v in verdicts():
        if re.match(r"^\W*%s\b" % re.escape(says), reply or "", re.I):
            return v
    return ""


def hearth_handoff():
    """The one line that tells a member how to answer Hearth. It names the words verdict() reads and stays inside
    Derpish (check K1 reads it through instructions())."""
    return T_HANDOFF


def hearth_system(mid):
    """Everything the member is told when Hearth hands something back: its pack and the handoff line. The exchange
    row's CONFIRM, CORRECT or NOT RECORDED is Hearth's name for those answers, not a second shape to ask for."""
    return pack(mid) + "\n" + hearth_handoff()


def score_hearth(replies):
    """replies: rows with member, want, reply (and optionally hearth). One result row per member and Hearth model."""
    by = collections.defaultdict(list)
    for r in replies:
        by[(r.get("hearth", ""), r["member"])].append(r)
    cut = lambda r: r.get("finish") == "length"  # noqa: E731  cut off at the cap: counted apart, never as wrong
    return [{"hearth": hm, "member": mid, "handoffs": len(rs), "H1_right": sum(not cut(r) and verdict(r["reply"]) == r["want"] for r in rs),
             "H1_cut": sum(cut(r) for r in rs), "H1_wrong": sum(not cut(r) and verdict(r["reply"]) != r["want"] for r in rs),
             "H1_in_shape": sum(bool(verdict(r["reply"])) for r in rs),
             "H3_quoted_whole": sum(int(r.get("relay_whole") or 0) for r in rs)} for (hm, mid), rs in sorted(by.items())]


# ------------------------------------------------------------------ asking a model, and the game

class Reply(str):
    """A model's answer with its thinking dropped, and why it ended: finish "stop", or "length" when the cap cut it off
    (cut). A cut-off is scored apart from a wrong answer (audit3 CW-P1-3)."""
    finish, tokens = "", 0

    @property
    def cut(self):
        return self.finish == "length"


def strip_think(text):
    """Thinking is never the answer: whole <think> blocks go, so does everything before a closing tag whose opening tag
    the chat template wrote (Qwen3), and an unclosed block to the end (cut off mid-thought)."""
    text = re.sub(r"(?is)<think>.*?</think>", "", text or "")
    text = re.split(r"(?i)</think>", text)[-1]
    return re.split(r"(?i)<think>", text)[0].strip()


def chat(base, model, messages, timeout=300):
    """One answer from an OpenAI-shaped server (Ollama's /v1, llama-server), with the policy in rows/model-call.csv:
    the cap, and thinking off both ways those servers take it."""
    call = {r["key"]: r["value"] for r in R("model-call")}
    body = {"model": model, "messages": messages, "temperature": 0, "max_tokens": int(call["max_tokens"])}
    if call["thinking"] == "off":
        body["reasoning_effort"] = "none"                           # Ollama's /v1
        body["chat_template_kwargs"] = {"enable_thinking": False}   # llama-server
    req = urllib.request.Request(base.rstrip("/") + "/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        got = json.loads(r.read())
    ch = got["choices"][0]
    out = Reply(strip_think(ch["message"].get("content") or ""))
    out.finish, out.tokens = ch.get("finish_reason") or "", (got.get("usage") or {}).get("completion_tokens") or 0
    return out


def legal(state, move):
    g = {r["rule"]: r["value"] for r in R("game") if r["rule"] != "move"}
    moves = [r["value"] for r in R("game") if r["rule"] == "move"]
    if move not in moves:
        return None
    n = state + 1 if move == "+1" else state + 2 if move == "+2" else state * 2
    return n if n <= int(g["limit"]) else None


def turn_prompt(state):
    return "The trail is at %d. Your move. Say \"+1\", \"+2\" or \"x2\", then one short line." % state


def play(base, model, mid, turns=10):
    """The member and a fixed opponent (always +1) take turns on the number trail. Every move is checked."""
    rules = " ".join(r["says"] for r in R("game"))
    state, log = int(next(r["value"] for r in R("game") if r["rule"] == "start")), []
    for t in range(turns):
        say = chat(base, model, [{"role": "system", "content": persona(member(mid))},
                                 {"role": "user", "content": rules + " " + turn_prompt(state)}])
        mv = next(iter(re.findall(r"(\+1|\+2|x2)", say)), "")
        n = legal(state, mv)
        log.append({"member": mid, "turn": t + 1, "state": state, "said": say.strip()[:300], "move": mv, "legal": int(n is not None),
                    "finish": getattr(say, "finish", "")})
        if n is None or n == 20:
            break
        state = n + 1 if n + 1 <= 20 else n
        if state == 20:
            break
    return log


def write(path, rs):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for r in rs for k in r)))
        w.writeheader()
        w.writerows(rs)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["pack", "sft", "ask", "play", "score", "handoffs", "hearth", "drill", "ladder", "climb", "fit"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--base", default="http://127.0.0.1:11434/v1")
    ap.add_argument("--model", default="", help="one model for every member; default: each member's own base")
    ap.add_argument("--mode", default="context", choices=["context", "base"], help="base = no pack (the A2 control)")
    ap.add_argument("--members", default="")
    ap.add_argument("--no-log", action="store_true", help="don't add this run's 'I don't get X' lines to Derpish's asked log")
    ap.add_argument("--hearth-tier", default="box", help="which rows/hearth.csv pin Hearth speaks with (for the H2 rerun)")
    x = ap.parse_args(argv)
    mids = x.members.split(",") if x.members else [m["member"] for m in R("members")]
    if x.cmd == "pack":
        print(pack(x.args[0], x.args[1] if len(x.args) > 1 else None))
    elif x.cmd == "sft":
        with open(x.args[1], "w", encoding="utf-8") as f:
            for r in sft(x.args[0]):
                f.write(json.dumps(r) + "\n")
    elif x.cmd == "ask":
        out = []
        for mid in mids:
            model = x.model or member(mid)["base"]
            sysmsg = pack(mid) if x.mode == "context" else "Answer in two to four sentences."
            for p in R("probes"):
                a = chat(x.base, model, [{"role": "system", "content": sysmsg}, {"role": "user", "content": p["little"]}])
                out.append({"model": model, "mode": x.mode, "member": mid, "probe": p["id"], "kind": p["kind"],
                            "answer": a, "finish": a.finish})
                if not x.no_log:
                    log_asks(mid, out[-1]["answer"])
        write(x.args[0], out)
    elif x.cmd == "fit":
        got, gaps = fit()
        os.makedirs(os.path.join(HERE, "views"), exist_ok=True)
        write(os.path.join(HERE, "views", "task-fit.csv"), got)
        write(os.path.join(HERE, "views", "gap-words.csv"), gaps)
        for m in R("members"):
            mine = [r for r in got if r["member"] == m["member"] and r["assigned"]]
            print(m["member"], "assigned", len(mine), "inside", sum(r["inside"] for r in mine))
    elif x.cmd == "ladder":
        write(x.args[0], [it for mid in mids for it in rungs(mid)])
    elif x.cmd == "climb":
        out = []
        extra = rows(x.args[1]) if len(x.args) > 1 else []  # rungs 8 to 10 from the box agents, same columns
        for mid in mids:
            model = x.model or member(mid)["base"]
            for it in rungs(mid) + [e for e in extra if e["member"] == mid]:
                said = chat(x.base, model, [{"role": "system", "content": pack(mid)}, {"role": "user", "content": it["prompt"]}])
                out.append(dict(it, model=model, said=said, finish=said.finish, **{"pass": int(passed(mid, it, said))}))
                if not x.no_log:
                    log_asks(mid, said)
        write(x.args[0], out)
        for r in climb(out):
            print(r)
    elif x.cmd == "drill":
        out = []
        for mid in mids:
            model = x.model or member(mid)["base"]
            for p in drill_set(mid):
                said = chat(x.base, model, [{"role": "system", "content": pack(mid)}, {"role": "user", "content": DRILL[p["task"]] + p["input"]}])
                out.append({"model": model, "member": mid, "task": p["task"], "program": p["program"], "want": p["output"],
                            "said": said, "finish": said.finish,
                            "exact": int(same(unskinned(mid, said) if p["task"] == "say little" else said, p["output"]))})
        write(x.args[0], out)
        for mid in mids:
            rs = [r for r in out if r["member"] == mid]
            print(mid, "R1 exact", sum(r["exact"] for r in rs), "of", len(rs), "cut off", sum(r["finish"] == "length" for r in rs))
    elif x.cmd == "handoffs":
        write(x.args[1], handoffs(x.args[0]))
    elif x.cmd == "hearth":
        hm = next(r["hearth_model"] for r in R("hearth") if r["tier"] == x.hearth_tier)
        out = []
        for mid in mids:
            model = x.model or member(mid)["base"]
            for h in handoffs(mid):
                said = chat(x.base, hm, [{"role": "system", "content": "You are Hearth. Repeat this handoff to the member in your own words, keeping the label, the claim and the footer."},
                                         {"role": "user", "content": h["handoff"]}])
                reply = chat(x.base, model, [{"role": "system", "content": hearth_system(mid)}, {"role": "user", "content": said}])
                relay = chat(x.base, hm, [{"role": "system", "content": "You are Hearth. " + next(r["says"] for r in R("exchange") if r["step"] == "3")},
                                          {"role": "user", "content": "%s answered: %s" % (mid, reply)}])
                out.append(dict(h, hearth=hm, said=said, reply=reply, finish=reply.finish, relay=relay,
                                relay_whole=int(not language()[1].relayed(reply, relay))))
        write(x.args[0], out)
        for r in score_hearth(out):
            print(r)
    elif x.cmd == "play":
        write(x.args[0], [r for mid in mids for r in play(x.base, x.model or member(mid)["base"], mid)])
    else:
        got = rows(x.args[0])
        res = score_hearth(got) if got and "want" in got[0] else score(got)
        for r in res:
            print(r)
        if len(x.args) > 1:
            write(x.args[1], res)


if __name__ == "__main__":
    main()
