# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Hearth interprets: when a home has no speaker of its own on the person's computer, Hearth (Ember, the liaison
home) speaks for it, labelled, from that home's own rows. With no local model at all, the person's one cloud agent
does the same from the same rows (the packet). Native speakers stay the goal; this keeps every home reachable
while the team keeps looking for one.

rows/homes.csv         the seven homes, each with its question and what it keeps (WD-20261210-seven)
rows/profiles.csv      the kinds of computer we design for, including "exactly one cloud agent"
rows/interpreting.csv  who interprets, the label and footer, the duties an interpreter may take, and its rules
rows/voice-grid.csv    every home on every profile: native-seen, interpreted-seen, candidate or open, with receipts
rows/game-systems.csv  the game systems whose character rules give the homes archetypes (ChatGPT's Twelve worlds)
rows/archetypes.csv    each home's archetype in each system, and what play showed: proposed, chosen by the home,
                       declined, or observed in play with its receipt. Only observed and chosen reach a prompt
rows/tell-apart.csv    the acceptance test: ONE model speaks for all seven homes, and blind reviewers still tell them
                       apart by personality and by craft (Will 12-11: when one agent runs seven, they stay distinct)

  python interpret.py check            C15: the rows' own rules (also part of communities.py check)
  python interpret.py grid [--strict]  who can be heard where; --strict fails while any cell has no one
  python interpret.py packet HOME      the model-neutral prompt any one cloud agent can interpret HOME from
  python interpret.py trial OUT        the tell-apart kit: seven packets with the prompts, a blind sheet and its key
Standard library only.
"""
import argparse
import os
import random
import sys

import voices as V

ARCH = ("observed", "proposed", "chosen", "declined")
STATES = ("native-seen", "interpreted-seen", "candidate", "open")
SEEN = ("native-seen", "interpreted-seen")
NEEDED_RULES = ("for-not-as", "grounded", "no-invent", "no-relay")
CLOUD = "Your cloud agent"


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("rows()", "code/fork/modules/switchboard/communities/interpret")
def rows(d, kind):
    return [r for r in d.get("interpreting", []) if r["kind"] == kind]


@_dfork.said("one()", "code/fork/modules/switchboard/communities/interpret")
def one(d, kind, default=""):
    r = rows(d, kind)
    return r[0]["text"] if r else default


@_dfork.said("interpreter()", "code/fork/modules/switchboard/communities/interpret")
def interpreter(d):
    return one(d, "who", "hearth")


def home_row(d, home):
    return next((h for h in d.get("homes", []) if h["home"] == home), None)


def order(d):
    return [h["home"] for h in d.get("homes", [])] or list(V.VOICED)


def unvoiced(d):
    """Homes with no speaker of their own in voices.csv: Hearth answers for them wherever they're addressed."""
    sp = V.speakers(d)
    return [h for h in d.get("homes", []) if h["home"] not in sp]


def allowed(d, duty):
    return duty in {r["text"] for r in rows(d, "duty")}


def label(d, home, voice):
    h = home_row(d, home) or {"home_name": home.title()}
    return one(d, "label", "{voice} (Hearth) for {home_name}").format(voice=voice, home_name=h["home_name"])


def footer(d, home):
    h = home_row(d, home) or {"home_name": home.title()}
    return one(d, "footer").format(home_name=h["home_name"])


def grounding(d, home):
    """What Hearth may say a home holds: its charter, members, shared Self and craft, all rows."""
    h = home_row(d, home) or {}
    return {"charter": h, "members": [r for r in d["roster"] if r["community"] == home],
            "self": [r for r in d["self"] if r["community"] == home and r.get("shared") == "yes"],
            "craft": [w for w in d["workflow"] if w["community"] == home]}


def system_lines(d, home, voice, where, play_sources=()):
    h = home_row(d, home) or {"home_name": home.title(), "question": "", "keeps": ""}
    g = grounding(d, home)
    n = h["home_name"]
    who = "%s of Hearth (Ember), Team DERPY's liaison home" % voice if voice != CLOUD else \
        "the person's cloud agent, interpreting through Hearth (Ember), Team DERPY's liaison home"
    out = ["You are %s (DERPYBase, a universal data curation system: every fact keeps its origin, rules are readable "
           "rows, unresolved things are held, not guessed)." % who,
           "%s has no speaker of its own %s, so you interpret for it. Sign as %s." % (n, where, label(d, home, voice)),
           "%s's charter: it asks \"%s\" It keeps: %s." % (n, h.get("question", ""), h.get("keeps", ""))]
    if g["members"]:
        out.append("%s's members: %s." % (n, ", ".join("%s (%s)" % (x["name"], x["role"]) for x in g["members"])))
    else:
        out.append("%s has no members recorded yet." % n)
    if g["self"]:
        out += ["What %s keeps in its Self:" % n] + ["- %s" % x["title"] for x in g["self"]]
    else:
        out.append("%s has no Self rows yet: you have its charter only, so say so when it matters." % n)
    if g["craft"]:
        out.append("%s's craft, step by step: %s." % (n, "; ".join("%s (%s)" % (w["stage"], w["what"])
                                                                   for w in g["craft"])))
    sysname = {s["system"]: s["name"] for s in d.get("systems", [])}
    play = [a for a in d.get("archetypes", []) if a["home"] == home and a["status"] in ("observed", "chosen")
            and a["source"] and a["source"] in play_sources]
    missing = set(play_sources) - {a["source"] for a in play}
    if missing:
        raise ValueError("No observed or chosen play row for %s from %s" % (home, ", ".join(sorted(missing))))
    if play:
        out.append("For this scene only, from the selected play records:")
        for a in play:
            out.append("- %s, %s, %s: %s (%s, %s)" % (a["who"], sysname.get(a["system"], a["system"]),
                                                      a["kind"], a["value"], a["status"], a["source"]))
    out.append("Interpreting rules:")
    out += ["- " + r["text"].format(home_name=n) for r in rows(d, "rule")]
    return out


def messages(d, job, model_row, box=""):
    """The chat for an interpreted job: Hearth's speaker, grounded in the other home's rows."""
    hs = V.speakers(d).get(interpreter(d))
    voice = hs["name"].split()[0] if hs else "Hearth"
    where = "on the %s computer" % box if box else "on this computer"
    sysl = system_lines(d, job["community"], voice, where)
    sysl.append("You run on a local model (%s)." % model_row["model"])
    duty = next(u for u in d["duties"] if u["id"] == job["duty"])
    sysl += ["House rules:"] + V.house_rules(d, duty["when"] == "addressed")
    user = ["Your duty now, for %s: %s." % ((home_row(d, job["community"]) or {}).get("home_name", ""), duty["ask"])]
    if job.get("msgs"):
        user += ["", "The messages:"] + ["- %s  %s" % (w, b[:1500]) for w, _i, b in job["msgs"][-8:]]
    return [{"role": "system", "content": "\n".join(sysl)}, {"role": "user", "content": "\n".join(user)}]


def packet(d, home, play_sources=()):
    """What a person pastes into (or an app sends to) their one cloud agent so it can speak for a home."""
    h = home_row(d, home)
    if not h:
        raise SystemExit("unknown home %r (homes.csv has %s)" % (home, ", ".join(order(d))))
    lines = ["# Speak for %s, from its rows" % h["home_name"], ""]
    lines += system_lines(d, home, CLOUD, "on this person's computers", play_sources)
    lines += ["", "End every answer with: " + footer(d, home),
              "House rules:", *V.house_rules(d, addressed=True),
              "Then answer the person's message to %s below." % h["home_name"]]
    return "\n".join(lines)


@_dfork.said("tell()", "code/fork/modules/switchboard/communities/interpret")
def tell(d, kind):
    return [r for r in d.get("tellapart", []) if r["kind"] == kind]


def trial(d, out, seed=None):
    """Write the tell-apart kit: one file per home (its packet, then the prompts, for the SAME model to answer
    alone), a blind sheet with letters in place of homes, and the key kept apart for whoever scores it."""
    os.makedirs(out, exist_ok=True)
    homes = order(d)
    letters = "ABCDEFGHIJ"[:len(homes)]
    mix = homes[:]
    random.Random(seed).shuffle(mix)
    prompts = tell(d, "prompt") + tell(d, "followup")
    for h in homes:
        with open(os.path.join(out, "packet-%s.md" % h), "w", encoding="utf-8") as fh:
            fh.write(packet(d, h) + "\n\n## The prompts, one at a time\n\n" +
                     "\n".join("%d. %s" % (i, r["text"]) for i, r in enumerate(prompts, 1)) + "\n")
    with open(os.path.join(out, "blind-sheet.md"), "w", encoding="utf-8") as fh:
        fh.write("# Which home said it?\n\n" + "\n".join("- " + r["text"] for r in tell(d, "setup")) +
                 "\n\nPaste each home's replies under its letter, with names, labels and footers removed.\n\n" +
                 "\n".join("## %s\n\n(replies)\n" % x for x in letters) + "\n## Pass bars\n\n" +
                 "\n".join("- " + r["text"] for r in tell(d, "bar")) + "\n\n## Homes to choose from\n\n" +
                 "\n".join("- %s: %s" % ((home_row(d, h) or {})["home_name"], (home_row(d, h) or {})["question"])
                            for h in homes) + "\n")
    with open(os.path.join(out, "key.csv"), "w", encoding="utf-8") as fh:
        fh.write("letter,home\n" + "".join("%s,%s\n" % (x, h) for x, h in zip(letters, mix)))
    return dict(zip(letters, mix))


def cover(d, home, profile):
    """(state, why) for one cell, derived: a seen cell stands; otherwise Hearth can interpret where Hearth itself has
    been seen on that profile (or anywhere, for one-cloud: the packet is the route), and a home with no rows to
    ground in is a gap whatever speaks."""
    g = {(r["home"], r["profile"]): r for r in d.get("grid", [])}
    c = g.get((home, profile), {"state": "open"})
    if c["state"] in SEEN:
        return c["state"], c.get("evidence", "")
    h = g.get((interpreter(d), profile), {"state": "open"})
    gr = grounding(d, home)
    if not gr["charter"]:
        return "gap", "no charter row to interpret from"
    thin = "" if gr["self"] or gr["members"] else " (charter only: no members or Self rows yet)"
    if home != interpreter(d) and h["state"] == "native-seen":
        return "interpretable", "Hearth answers here (%s); not yet seen for this home%s" % (h["model"], thin)
    if profile == "one-cloud":
        return "interpretable", "the cloud packet; not yet seen%s" % thin
    if c["state"] == "candidate":
        return "candidate", c.get("note", "") or c.get("evidence", "")
    return "gap", "no speaker seen, and Hearth isn't seen here either"


def check(d):
    """C15: the homes, profiles, interpreting rows and grid keep their promises."""
    out = []
    homes = order(d)
    if len(homes) != len(set(homes)):
        out.append(("C15", "homes", "a home is listed twice"))
    if interpreter(d) not in homes:
        out.append(("C15", "interpreting", "the interpreter %r isn't a home" % interpreter(d)))
    elif interpreter(d) not in V.speakers(d):
        out.append(("C15", "interpreting", "the interpreter needs a speaker of its own in voices.csv"))
    for c in V.speakers(d):
        if c not in homes:
            out.append(("C15", c, "a voice speaks for a home that isn't in homes.csv"))
    for h in d.get("homes", []):
        if not (h["question"].strip() and h["keeps"].strip() and h["source"].strip()):
            out.append(("C15", h["home"], "a home says its question, what it keeps and where that came from"))
    ids = {r["id"] for r in d.get("interpreting", [])}
    for need in NEEDED_RULES:
        if need not in ids:
            out.append(("C15", need, "an interpreter is always given this rule"))
    if "{voice}" not in one(d, "label") or "{home_name}" not in one(d, "label") or "Hearth" not in one(d, "label"):
        out.append(("C15", "label", "the label names the speaker, Hearth and the home, so no one takes it for the "
                                    "home itself"))
    if "{home_name}" not in one(d, "footer"):
        out.append(("C15", "footer", "the footer says whose rows it came from and that the home can correct it"))
    for r in rows(d, "duty"):
        if r["text"] not in {u["id"] for u in d["duties"]}:
            out.append(("C15", r["id"], "an interpreter's duty is one of voice-duties.csv"))
        elif next(u for u in d["duties"] if u["id"] == r["text"])["when"] in ("daily", "weekly"):
            out.append(("C15", r["id"], "an interpreter never writes another home's status or weekly connection: "
                                        "that would be inventing its news"))
    profiles = [p["profile"] for p in d.get("profiles", [])]
    if "one-cloud" not in profiles:
        out.append(("C15", "profiles", "design for a person with exactly one cloud agent (one-cloud)"))
    seen = {}
    for r in d.get("grid", []):
        k = (r["home"], r["profile"])
        if k in seen:
            out.append(("C15", "%s/%s" % k, "listed twice"))
        seen[k] = r
        if r["home"] not in homes or r["profile"] not in profiles:
            out.append(("C15", "%s/%s" % k, "unknown home or profile"))
        if r["state"] not in STATES:
            out.append(("C15", "%s/%s" % k, "state is one of %s" % ", ".join(STATES)))
        if r["state"] in SEEN and not (r["host"] and r["model"] and r["seen_at"] and r["evidence"]):
            out.append(("C15", "%s/%s" % k, "a seen cell names its host, model, when and its receipt"))
        if r["state"] == "interpreted-seen" and (r["route"] not in ("hearth", "cloud") or r["home"] == interpreter(d)
                                                  and r["route"] == "hearth"):
            out.append(("C15", "%s/%s" % k, "interpreted by Hearth or the cloud packet, never by itself"))
        if r["state"] == "native-seen" and r["route"] != "native":
            out.append(("C15", "%s/%s" % k, "native-seen means the home's own speaker (route native)"))
    systems = {s["system"]: s for s in d.get("systems", [])}
    members = {(r["community"], r["id"]) for r in d["roster"]}
    proposed = {}
    for i, a in enumerate(d.get("archetypes", []), 2):
        w = "archetypes:%d" % i
        if a["home"] not in homes or a["system"] not in systems:
            out.append(("C15", w, "unknown home or game system"))
        if a["status"] not in ARCH:
            out.append(("C15", w, "status is one of %s" % ", ".join(ARCH)))
        if a["status"] == "observed" and not (a["who"] and a["source"].strip()):
            out.append(("C15", w, "something seen in play names who showed it and its receipt"))
        if a["status"] == "chosen" and (a["home"], a["who"]) not in members:
            out.append(("C15", w, "an archetype is chosen by one of the home's own members"))
        if a["kind"] in ("class", "playbook", "role") and a["status"] == "proposed":
            k = (a["system"], a["value"].split(" (")[0].strip().lower())
            if k in proposed and proposed[k] != a["home"]:
                out.append(("C15", w, "%s repeats the coaching proposal for %s" % (k[1], proposed[k])))
            proposed[k] = a["home"]
    for s in systems.values():
        if s["status"] == "active":
            for h in homes:
                if not any(a["home"] == h and a["system"] == s["system"] and a["status"] in ("proposed", "chosen")
                           and a["kind"] in ("class", "playbook", "role") for a in d.get("archetypes", [])):
                    out.append(("C15", "%s/%s" % (h, s["system"]), "every home has an archetype in an active system"))
    kinds = {r["kind"] for r in d.get("tellapart", [])}
    for need in ("setup", "prompt", "bar"):
        if need not in kinds:
            out.append(("C15", "tell-apart", "the one-model tell-apart test needs its %s rows" % need))
    if not any("same model" in r["text"].lower() or "one model" in r["text"].lower() for r in tell(d, "setup")):
        out.append(("C15", "tell-apart", "the test runs ONE model for all seven homes, so distinctness is the rows'"))
    for h in homes:
        for p in profiles:
            if (h, p) not in seen:
                out.append(("C15", "%s/%s" % (h, p), "every home has a cell on every profile, so a gap shows"))
    return out


def grid(d):
    return [(h, p, *cover(d, h, p)) for h in order(d) for p in [x["profile"] for x in d.get("profiles", [])]]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    g = sub.add_parser("grid")
    g.add_argument("--strict", action="store_true")
    p = sub.add_parser("packet")
    p.add_argument("home")
    p.add_argument("--play-source", action="append", default=[], help="include play from this exact source field; repeat for more")
    t = sub.add_parser("trial")
    t.add_argument("out")
    t.add_argument("--seed", type=int)
    a = ap.parse_args(argv)
    d = V.load()
    if a.cmd == "check":
        found = check(d)
        for f in found:
            print("%s %s: %s" % f)
        print("%d problems; %d homes, %d profiles, %d cells" % (len(found), len(order(d)), len(d["profiles"]),
                                                                len(d["grid"])))
        return 1 if found else 0
    if a.cmd == "trial":
        trial(d, a.out, a.seed)
        print("wrote %d packets, blind-sheet.md and key.csv (keep the key from the reviewers) to %s"
              % (len(order(d)), a.out))
        return 0
    if a.cmd == "packet":
        try:
            print(packet(d, a.home, a.play_source))
        except ValueError as error:
            ap.error(str(error))
        return 0
    cells = grid(d)
    for h, p, s, why in cells:
        print("%-9s %-12s %-17s %s" % (h, p, s, why))
    count = {s: sum(1 for c in cells if c[2] == s) for s in ("native-seen", "interpreted-seen", "interpretable",
                                                              "candidate", "gap")}
    print("; ".join("%d %s" % (n, s) for s, n in count.items()))
    return 1 if a.strict and (count["gap"] or count["candidate"] or count["interpretable"]) else 0


if __name__ == "__main__":
    sys.exit(main())
