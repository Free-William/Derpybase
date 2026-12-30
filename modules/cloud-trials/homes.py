# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Seven homes, played by a cloud agent (EXPERIMENT): does each home's Derpish make the seven easier to tell apart?

Will (2026-12-18): do the homes' Derpish context packs give us distinct homes when cloud LLMs run them as agents,
and does talking to each other in that Derpish make it stronger? Three levels, one packet per home, each answered by
the SAME model in a fresh chat (tell-apart.csv's same-model and blind rules):

  self     the home's Self packet only: charter, members, shared Self rows, craft (switchboard interpret.packet)
  derpish  the same, plus the home's Derpish: its pocket voice, slices and expansion words (pocket-kin kin.pack)
  talk     the derpish packet, plus the other six homes' derpish answers to four open probes; the home answers them

Scored two ways, both blind to the answers' labels (home and member names, footers and skin marks are stripped):
  - mechanically, by Pocket Kin's own scorer (kin.score: A1 naive Bayes over each home's slice words, F1, bleed);
  - by a judge from another model family, who reads the shuffled answers and names a home for each.

    python modules/cloud-trials/homes.py packets --level self --out DIR
    python modules/cloud-trials/homes.py packets --level talk --out DIR --prior derpish-replies.jsonl
    python modules/cloud-trials/homes.py score --level self --replies R.jsonl --round R2 --agent haiku
    python modules/cloud-trials/homes.py judge-packet --level self --replies R.jsonl --out DIR --seed 1
    python modules/cloud-trials/homes.py judge-score --level self --key DIR/key-self.csv --replies J.jsonl --round R2 --agent haiku --judge gemini
"""
import argparse
import csv
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MODS = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(MODS, "pocket-kin"), os.path.join(MODS, "switchboard", "communities")]
import trials as T  # noqa: E402
import kin  # noqa: E402
import voices as V  # noqa: E402
import interpret as I  # noqa: E402

LEVELS = ("self", "derpish", "talk")
TALK_PROBES = ("P01", "P07", "P11", "P14")      # open, decide, explore, voices: where homes should differ most


def data():
    return V.load()


def homes(d=None):
    return I.order(d or data())


def mid_of(home):
    return next(m["member"] for m in kin.R("members") if m["home"] == home)


def probes(level):
    ps = kin.R("probes")
    return [p for p in ps if p["id"] in TALK_PROBES] if level == "talk" else ps


def derpish_part(home):
    """The home's Derpish, as Pocket Kin gives it to its member at the 'big' tier, plus its expansion words."""
    mid = mid_of(home)
    out = ["", "## %s speaks its own Derpish" % I.home_row(data(), home)["home_name"], "",
           "Answer in this Derpish, not in ordinary English. The pocket voice below is how this home talks; its words "
           "are the home's own.", "", kin.pack(mid, "big").strip()]
    ex = kin.expansion_words(mid)
    if ex:
        out += ["", "Words this home adds to Derpish:"] + ["- " + w for w in ex]
    return "\n".join(out)


def packet(home, level, prior=None):
    d = data()
    head = I.packet(d, home)
    if level in ("derpish", "talk"):
        head += "\n" + derpish_part(home)
    items = []
    for p in probes(level):
        text = p["probe"] if level == "self" else p["little"]
        if level == "talk":
            others = [(h, (prior or {}).get("%s:%s" % (h, p["id"]))) for h in homes(d) if h != home]
            said = ["- %s said: %s" % (I.home_row(d, h)["home_name"], T.as_text(a).replace("\n", " / ")) for h, a in others if a]
            text = "The homes are talking. The ask was: %s\n%s\nNow answer the other homes, in your Derpish." % (text, "\n".join(said))
        items.append({"id": "%s:%s" % (home, p["id"]), "prompt": text})
    name = I.home_row(d, home)["home_name"]
    out = ["# DERPYBase cloud trial: seven homes, %s level, for %s" % (level, name), "",
           "You will speak for one home of Team DERPY's village. Answer each ask the way this home would, from its "
           "rows below. %d asks." % len(items), "", T.REPLY_RULES, "", 'Here "reply" is a string: your answer exactly as '
           "you would send it, footer included.", "", "## The home", "", head, "", "## The asks", ""]
    for it in items:
        out += ["**%s**" % it["id"], "", "```", it["prompt"], "```", ""]
    return "\n".join(out) + "\n", items


def write_packets(level, out_dir, prior=None):
    T.tag("homes", level)
    if level == "talk" and not prior:
        raise SystemExit("the talk level needs --prior: the derpish level's replies from the same model")
    os.makedirs(out_dir, exist_ok=True)
    paths = []
    for h in homes():
        text, _ = packet(h, level, prior)
        p = os.path.join(out_dir, "packet-homes-%s-%s.md" % (level, h))
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
        paths.append(p)
    return paths


# ---- blinding: strip what names a home outright, so judges and the scorer read what it SAID ----

def name_words(d=None):
    """Words that name a home or one of its members outright: home ids and names, speakers, member ids, and the
    roster's names (minus everyday words that also happen to be in a name, like 'The')."""
    d = d or data()
    always = set()
    for h in homes(d):
        r = I.home_row(d, h)
        always |= {h, r["home_name"]}
    for m in kin.R("members"):
        always |= {m["member"], m["speaks_for"], m["home"]}
    common = {r["word"].lower() for r in kin.rows(os.path.join(MODS, "derpish", "rows", "lexicon.csv"))}
    common |= {"the", "and", "for", "with", "from", "big", "little", "old", "new", "one", "two", "thread", "cloud",
               "steward", "pocket", "the listener", "listener"}
    roster = set()
    for r in d["roster"]:
        for n in [r["name"]] + r["name"].split():
            n = n.strip("(),.")
            if len(n) > 2 and n.lower() not in common:
                roster.add(n)
    return {n for n in always | roster if len(n) > 2}


def end_marks():
    marks = set()
    with open(os.path.join(MODS, "derpish", "rows", "skins.csv"), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["from"] == "@end":
                marks.add(r["to"])
    return marks


def blind(home, text, d=None, names=None, marks=None):
    d = d or data()
    t = T.as_text(text)
    footer = r"\s+".join(map(re.escape, I.footer(d, home).split()))
    t = re.sub(footer, "", t)
    t = re.sub(r"(?i)_?interpreted by hearth from [^.]*\.[^._]*(can confirm or correct this)?\.?_?", "", t)
    t = re.sub(r"(?i)_?(signed:? )?your cloud agent \(hearth\)( for [A-Za-z]+)?\.?_?", "", t)
    t = kin.unskinned(mid_of(home), t)
    for m in sorted(marks or end_marks(), key=len, reverse=True):
        t = t.replace(m, "")
    for n in sorted(names or name_words(d), key=len, reverse=True):
        phrase = r"[\s_]+".join(re.escape(word) for word in n.split())
        t = re.sub(r"(?i)(?<![^\W_])%ss?(?![^\W_])" % phrase, "[name]", t)
    t = re.sub(r"\byep\b", "yes", t)
    return re.sub(r"[ \t]+", " ", t).strip()


def answers(level, replies, model="", blinded=True):
    d = data()
    names, marks = name_words(d), end_marks()
    out = []
    for h in homes(d):
        for p in probes(level):
            k = "%s:%s" % (h, p["id"])
            if k not in replies:
                continue
            a = blind(h, replies[k], d, names, marks) if blinded else T.as_text(replies[k])
            out.append({"model": model, "mode": level, "member": mid_of(h), "probe": p["id"], "answer": a, "home": h, "id": k})
    return out


def score(level, replies):
    """kin.score on the blinded answers: one row per home (A1 named right of the answers inside its Derpish)."""
    sets = {}
    for r in kin.score(answers(level, replies)):
        h = next(m["home"] for m in kin.R("members") if m["member"] == r["member"])
        sets["kin:" + h] = {"right": r["A1_named_right"], "of": r["answers"], "not_json": 0, "invented": 0,
                            "note": "F1 %s, bleed %s, handed off %s of %s" % (r["F1_in_tongue"], r["F2_bleed"], r["D1_handed_off"], r["D1_asked"])}
    return sets


# ---- the blind judge ----

def judge_packet(level, replies, out_dir, seed=1):
    d = data()
    rows = answers(level, replies)
    T.tag("homes", level)
    if not rows: raise ValueError("no answers to judge")
    random.Random(seed).shuffle(rows)
    key = []
    lines = ["# Which home said it? (DERPYBase cloud trial, seven homes, %s level)" % level, "",
             "Seven homes of one village each answered the same asks. Names, labels, footers and sign-offs are removed "
             "and replaced with [name]. For each item, name the ONE home most likely to have said it.", "",
             "The homes (answer with the home id, the first word):"]
    for h in homes(d):
        r = I.home_row(d, h)
        lines.append("- %s: asks \"%s\" Keeps: %s" % (h, r["question"], r["keeps"]))
    lines += ["", T.REPLY_RULES.replace("Answer each one on its own", "Judge each one on its own"), "",
              'Here "reply" is one home id, such as "lantern".', "", "## The answers", ""]
    for i, r in enumerate(rows, 1):
        jid = "j%03d" % i
        key.append({"id": jid, "home": r["home"], "probe": r["probe"]})
        fence = "`" * max([3] + [len(x) + 1 for x in re.findall(r"`+", r["answer"])])
        lines += ["**%s** (ask %s)" % (jid, r["probe"]), "", fence, r["answer"], fence, ""]
    os.makedirs(out_dir, exist_ok=True)
    p = os.path.join(out_dir, "judge-homes-%s.md" % level)
    with open(p, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    kp = os.path.join(out_dir, "key-homes-%s.csv" % level)
    with open(kp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["id", "home", "probe"])
        w.writeheader()
        w.writerows(key)
    return p, kp, len(rows)


def judge_score(key_path, replies):
    hs = set(homes())
    sets = {}
    for k in T.read_csv(key_path):
        got = str(replies.get(k["id"]) or "").strip().lower().strip(".\"'`() ")
        st = sets.setdefault("judge:" + k["home"], {"right": 0, "of": 0, "not_json": 0, "invented": 0})
        st["right"] += got == k["home"]
        st["of"] += 1
        st["invented"] += bool(got) and got not in hs
    return sets


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("packets")
    p.add_argument("--level", choices=LEVELS, required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--prior", help="talk level: the derpish level's replies.jsonl from the same model")
    for name in ("score", "judge-score"):
        s = sub.add_parser(name)
        s.add_argument("--level", choices=LEVELS, required=True)
        s.add_argument("--replies", required=True)
        s.add_argument("--round", required=True)
        s.add_argument("--agent", required=True, help="who played the homes (rows/agents.csv)")
        s.add_argument("--model", default="")
        s.add_argument("--note", default="")
        if name == "judge-score":
            s.add_argument("--key", required=True)
            s.add_argument("--judge", required=True, help="who judged (rows/agents.csv); another family than --agent")
    j = sub.add_parser("judge-packet")
    j.add_argument("--level", choices=LEVELS, required=True)
    j.add_argument("--replies", required=True)
    j.add_argument("--out", required=True)
    j.add_argument("--seed", type=int, default=1)
    x = ap.parse_args(argv)
    if x.cmd == "packets":
        for path in write_packets(x.level, x.out, T.read_replies(x.prior) if x.prior else None):
            print(path)
        return
    if x.cmd == "judge-packet":
        p, kp, n = judge_packet(x.level, T.read_replies(x.replies), x.out, x.seed)
        print("%s (%d answers); key %s" % (p, n, kp))
        return
    ag = {r["agent"]: r for r in T.rows("agents.csv")}
    for who in [x.agent] + ([x.judge] if x.cmd == "judge-score" else []):
        if who not in ag:
            raise SystemExit("add %r to rows/agents.csv first" % who)
    if x.cmd == "score":
        sets, suite = score(x.level, T.read_replies(x.replies)), "homes-tellapart"
    else:
        if ag[x.judge]["family"] == ag[x.agent]["family"]:
            raise SystemExit("the judge must be another model family than the homes' player")
        sets, suite = judge_score(x.key, T.read_replies(x.replies)), "homes-tellapart"
        x.note = ("judge %s (%s); " % (x.judge, ag[x.judge]["model"])) + x.note
    new = T.record(suite, x.level, sets, [], x.round, x.agent, x.model or ag[x.agent]["model"], ag[x.agent]["family"],
                   "packet", x.note, os.path.join(HERE, "runs", x.round))
    for r in new:
        print("%(agent)s %(suite)s %(level)s %(set)s: %(right)s/%(of)s  %(note)s" % r)


if __name__ == "__main__":
    main()
