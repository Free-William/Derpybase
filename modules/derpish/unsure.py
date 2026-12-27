#!/usr/bin/env python3
# Team DERPY (Claude, thread "Design a plain-English, metadata-driven language"), 2026-12-15.
"""Uncertainty that travels (EXPERIMENT, part of Derpish).

When one program can be read two ways, both readings are answers. `readings` runs a program at each reading's scope
and keeps every answer, the items on which the readings part ways, and the question that would settle it. `kept`
checks a retelling of that answer (by a larger model, a person or Hearth) for what it lost: a reading dropped, the
answers blended ("about 16"), or one reading chosen without the question being asked. The kinds of uncertainty
that must survive a handoff are rows in rows/unsure.csv; this file checks the "readings" kind. Carry (modules/carry)
measures the same thing across real handoffs.

  python unsure.py returns          the returns twin: how many people who came back had first come by ambulance?
"""

import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import derpish as dl  # noqa: E402


def kinds():
    with open(os.path.join(HERE, "rows", "unsure.csv"), newline="", encoding="utf-8") as f:
        return {r["kind"]: r for r in csv.DictReader(f)}


def readings(T, program, scopes, inputs, items=None, per_item=None):
    """Run `program` at each scope in `scopes` (one per reading). `items`/`per_item` name the list input and the
    program that decides each item, so the answer can show the items on which the readings differ."""
    out = {"program": program, "readings": [], "differ": []}
    for s in scopes:
        out["readings"].append({"scope": s, "says": T.scopes[s]["says"], "answer": dl.run(T, program, s, inputs)})
    if items and per_item:
        for x in inputs[items]:
            got = [dl.run(T, per_item, s, {T.program(per_item, s)["takes"]: x}) for s in scopes]
            if len(set(map(repr, got))) > 1:
                out["differ"].append(x)
    answers = {repr(r["answer"]) for r in out["readings"]}
    out["settled"] = len(answers) == 1
    return out


def question(ans, about="the case"):
    """The one question that would settle the readings, with a real case where they part ways."""
    if ans["settled"]:
        return None
    r = ans["readings"]
    lines = ["%s gives %s, read two ways:" % (ans["program"].capitalize(), " or ".join(dl.show(x["answer"]) for x in r))]
    lines += ["  %s: %s" % (dl.show(x["answer"]), x["says"]) for x in r]
    if ans["differ"]:
        lines.append("They part ways on %d %s, such as %s. Should those count?" % (
            len(ans["differ"]), about, ", ".join("%s=%s" % (k, v) for k, v in ans["differ"][0].items() if v)))
    return "\n".join(lines)


def _witness(ans):
    """The first case where the readings part ways, by its first field (such as a person's id)."""
    if not ans["differ"]:
        return "none"
    x = ans["differ"][0]
    return str(next(iter(x.values()))) if isinstance(x, dict) else str(x)


def say(T, ans, about="cases", voice="little", skin_name=None):
    """The answer in a voice, from that voice's @readings row: both answers, what splits them, and the question.
    A tiny agent says this; a bigger one quotes it word for word before adding anything of its own."""
    if ans["settled"]:
        return "%s." % dl.show(ans["readings"][0]["answer"])
    a, b = ans["readings"][:2]
    text = dl.mark(T, voice, "@readings")
    for k, v in (("{a}", dl.show(a["answer"])), ("{b}", dl.show(b["answer"])), ("{ra}", a["scope"].split("/")[-1]),
                 ("{rb}", b["scope"].split("/")[-1]), ("{n}", str(len(ans["differ"]))), ("{about}", about),
                 ("{w}", _witness(ans))):
        text = text.replace(k, v)
    return dl.skin(T, skin_name, [text])[0] if skin_name else text


def instruct(T, scope, lines, voice="little", skin_name=None, takes=(), *, suggest_packs=True):
    """The other leg: a big agent instructs a tiny one in its voice. Each line must read as exactly one step row;
    a line that doesn't (polish, a new word, two meanings) comes back as the tiny agent's own question instead of
    being guessed at. Returns (rows, questions)."""
    if skin_name:
        lines = dl.unskin(T, skin_name, lines)
    names, rows, asks = set(takes), [], []
    for line in lines:
        m = re.match(r"^\d+\. \*([^*]+)\*", line)
        if m:
            names.add(m.group(1))
        got = dl.parse_step(T, None, scope, line, names, voice)
        if len(got) == 1:
            rows.append(got[0])
            continue
        shelf = dl.find_packs(T, dl.words_in(line)) if suggest_packs and not got else {}
        if shelf:   # a word a Dialect pack has: say which pack and ask for it, in voice
            w = sorted(shelf, key=lambda x: (-len(x), x))[0]
            asks.append(dl.mark(T, voice if (voice, "@pack") in T.voices else "little", "@pack").replace("{w}", w).replace("{p}", shelf[w][0]))
        else:
            asks.append("I don't get %r. Big one, say it the Derpish way?" % line if not got else
                        "%r could mean %d things. Big one, which one?" % (line, len(got)))
    if not asks:   # only judge where steps go once every line was understood
        asks += unused(rows, voice, T)
    return rows, asks


def unused(rows, voice="little", T=None):
    """A step nothing uses goes nowhere (run 1, 2026-12-17: Qwen taught *music* and *move to*, but *answer* never
    looked at them, so music files would still stay). The answer (or else the last step) is the end; every other step must be used."""
    if not rows:
        return []
    names = [r[0] if isinstance(r, (tuple, list)) else r["name"] for r in rows]
    used = set()
    for r in rows:
        args = r[2] if isinstance(r, (tuple, list)) else r.get("args", "")
        used |= {a for a in str(args).split("|")}
    end = "answer" if "answer" in names else names[-1]
    return ["*%s* goes nowhere. Big one, where does it go?" % n for n in names if n != end and n not in used]


def understand(T, scope, lines, voice="little", skin_name=None, takes=()):
    """The automatic process (Will, 2026-12-16): read a big agent's instruction; for every line not understood
    because a Dialect pack has its word, find that pack, load it (only if it passes every check) and read again.
    Returns (rows, questions still open, packs loaded)."""
    # Look up the shelf once for the whole instruction. An unused step or
    # ambiguous reading cannot be repaired by adding more readings.
    rows, asks = instruct(T, scope, lines, voice, skin_name, takes, suggest_packs=False)
    if not asks or len(rows) == len(lines):
        return rows, asks, []
    text = " ".join(dl.unskin(T, skin_name, lines) if skin_name else lines)
    words = dl.words_in(text) + ([scope] if scope not in T.scopes else [])

    def useful(current, candidate):
        # A shelf word may just be an argument or part of malformed text.
        # Require a new readable step before paying for full validation.
        trial, _ = instruct(candidate, scope, lines, voice, skin_name, takes, suggest_packs=False)
        prior = rows if current is T else instruct(current, scope, lines, voice, skin_name, takes, suggest_packs=False)[0]
        return len(trial) > len(prior)

    L, added = dl.with_packs_for(T, words, useful=useful)
    if not added:
        return rows, asks, []
    rows, asks = instruct(L, scope, lines, voice, skin_name, takes)
    return rows, asks, added


TIME_WORDS = re.compile(r"\b(currently|right now|at the moment|nowadays|these days|for now)\b", re.I)


def relayed(tiny, relay):
    """The relay rule: a big agent passing on a tiny agent's answer quotes it word for word, then adds its own gloss.
    The gloss may explain but not overrule: no number the tiny agent didn't say, and no 'currently' where the tiny
    one said 'here' (a place turned into a time). [] if all is well; otherwise what went wrong."""
    # Quote marks, backslash escapes and a skin's closing mark (Pip's "~") are wrapping, not words (run 1,
    # 2026-12-17: Qwen quoted Pip exactly but wrapped it in escaped quotes and dropped the "~").
    norm = lambda x: re.sub(r'\s+', " ", re.sub(r'[\\"*\u201c\u201d]', "", x)).strip()
    words = norm(re.sub(r"\s*~\s*$", "", tiny.strip()))
    if words not in norm(relay):
        return ["the tiny agent's words were not quoted whole"]
    gloss = norm(relay).replace(words, " ")
    said = set(re.findall(r"\d+(?:\.\d+)?", tiny))
    lost = ["the gloss says %s, which the tiny agent never said" % n for n in re.findall(r"\d+(?:\.\d+)?", gloss) if n not in said]
    if ("here" in tiny) and TIME_WORDS.search(gloss):
        lost.append("the gloss turns 'here' (a place) into a time: %r" % TIME_WORDS.search(gloss).group(0))
    return lost


HEDGE = re.compile(r"(\b(about|around|roughly|approximately|some|nearly|almost)\s+\d|~\d)", re.I)


def kept(ans, told):
    """What a retelling `told` lost from an unsettled answer: [(kind, what)]. Empty means it kept the readings."""
    if ans["settled"]:
        return []
    lost = []
    nums = set(re.findall(r"\b\d+\b", told))
    for r in ans["readings"]:
        if str(r["answer"]) not in nums:
            lost.append(("readings", "the reading giving %s is gone" % r["answer"]))
    if HEDGE.search(told):
        lost.append(("readings", "the answers were blended into a rough number"))
    if ans["differ"] and "?" not in told:
        lost.append(("readings", "the question that settles it was not asked"))
    return lost


def returns_twin(T=None):
    T = T or dl.Language()
    with open(os.path.join(HERE, "rows", "returns.csv"), newline="", encoding="utf-8") as f:
        visits = list(csv.DictReader(f))
    ans = readings(T, "back after ambulance", ["healthcare/returns/intake", "healthcare/returns/any leg"],
                   {"visits": visits}, items="visits", per_item="came by ambulance")
    ans["differ"] = [v for v in ans["differ"] if v["back on"]]   # only people who came back are in the count
    return ans


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    if argv[:1] == ["returns"]:
        T = dl.Language()
        ans = returns_twin(T)
        print(question(ans, "people"))
        print()
        print(say(T, ans, "people", "little", "pip"))
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main())
