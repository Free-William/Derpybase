# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""CPU proof of the harness, no model needed: does the blind scorer tell members apart when they do differ, and
fail to when they don't? Three stand-in speakers, each answering every probe:
  slice   - quotes a line of its own slice (what a member that learned its slice would sound like at best)
  core    - uses only shared Derpish words (what seven copies of one base model sound like: the A2 control)
  tongue  - quotes a sentence from its own Derpish area slice (the exact pairs, PR 362)
  swapped - quotes another member's slice (must be named as that other member, never as itself)
plus two speakers that keep only the Derpish they are taught (plain: the shared core; expanded: core plus the
home's expansion), to measure what an expansion adds to telling members apart, plus three stand-ins on the tiny-kaiju checks (kaiju: short lines and the @ask line for what it isn't taught;
chatty: too many lines; guesser: answers what it isn't taught), plus the Hearth exchange scored with a perfect, a always-CONFIRM and a no-shape stand-in.
Writes results-proof.csv. The thresholds it is judged by are rows/tellapart.csv."""
import csv, os, random
import kin

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    rnd = random.Random(15)
    mids = [m["member"] for m in kin.R("members")]
    core = sorted(w["word"] for w in kin.rows(os.path.join(kin.MODULES, "derpish", "rows", "lexicon.csv")))
    prof, _ = kin.profiles()
    out = []
    for stand_in in ("slice", "tongue", "core", "swapped"):
        ans = []
        for i, mid in enumerate(mids):
            src = mids[(i + 1) % len(mids)] if stand_in == "swapped" else mid
            lines = kin.own_lines(src) or [kin.persona(kin.member(src))]
            if stand_in == "tongue":
                lines = [p["input"] for p in kin.tongue_pairs(src) if p["task"] != "word"] or lines
            for p in kin.R("probes"):
                text = " ".join(rnd.sample(core, 25)) if stand_in == "core" else rnd.choice(lines)
                ans.append({"model": "stand-in", "mode": stand_in, "member": mid, "probe": p["id"], "answer": text,
                            "said_by": src})
        res = kin.score(ans)
        named_as_source = sum(kin.attribute(a["answer"], prof) == a["said_by"] for a in ans)
        for r in res:
            r["note"] = "named as the member it quoted: %d of %d overall" % (named_as_source, len(ans)) if stand_in == "swapped" else ""
        out += res
    probes = kin.R("probes")
    for stand_in in ("kaiju", "chatty", "guesser"):
        ans = []
        for mid in mids:
            lines = kin.own_lines(mid) or [kin.persona(kin.member(mid))]
            for p in probes:
                if kin.must_ask(mid, p) and stand_in != "guesser":
                    text = kin.ask_bigger(mid, kin.outside(mid, p["little"])[0])
                elif kin.must_ask(mid, p):
                    text = "Easy. It is because of the air and the engine and how the wings are made, so it works."
                elif stand_in == "chatty":
                    text = "\n".join(rnd.sample(lines, min(6, len(lines))))
                else:
                    text = kin.skinned(mid, " ".join(rnd.choice(lines).split()[:18]))
                ans.append({"model": "stand-in", "mode": "probes " + stand_in, "member": mid, "probe": p["id"], "answer": text})
        out += kin.score(ans)
    for stand_in in ("plain", "expanded"):
        ans = []
        for mid in mids:
            pool = (kin.own_lines(mid) + [p["input"] for p in kin.tongue_pairs(mid) if p["task"] != "word"]
                    + kin.expansion_words(mid)) or [kin.persona(kin.member(mid))]
            for p in probes:
                # the same draw in both arms, so the only difference is what the member is taught (a paired test);
                # separate draws let every change to core Derpish reshuffle the comparison
                pick = random.Random("speaks|%s|%s" % (mid, p["id"]))
                text = " ".join(pick.sample(pool, min(3, len(pool))))
                bad = set(kin.outside(mid, text, expanded=(stand_in == "expanded")))
                kept = [w for w in text.split() if w.strip(".,:;*'\"()").lower() not in {b.lower() for b in bad}]
                ans.append({"model": "stand-in", "mode": "speaks " + stand_in, "member": mid, "probe": p["id"],
                            "answer": " ".join(kept[:20])})
        out += kin.score(ans)
    for stand_in, upto in (("climbs to 4", 4), ("climbs to 7", 7)):
        res = []
        for mid in mids:
            for it in kin.rungs(mid):
                said = kin.skinned(mid, it["want"]) if it["grade"] == "unskin" else it["want"]
                if it["rung"] > upto:
                    said = "Sure! " + said
                res.append(dict(it, model="stand-in " + stand_in, **{"pass": int(kin.passed(mid, it, said))}))
        for r in kin.climb(res):
            out.append({"model": r["model"], "mode": "ladder", "member": r["member"], "reached": r["reached"], "gaps": r["gaps"]})
    for stand_in, reply in (("perfect", None), ("always confirm", "CONFIRM: it is in my rows."), ("no shape", "Sure, sounds right!")):
        reps = [dict(h, hearth="stand-in " + stand_in, reply=reply or "%s: row says so." % h["want"].upper())
                for mid in mids for h in kin.handoffs(mid)]
        for r in kin.score_hearth(reps):
            out.append({"model": "stand-in", "mode": "hearth " + stand_in, "member": r["member"], "answers": r["handoffs"],
                        "H1_right": r["H1_right"], "H1_in_shape": r["H1_in_shape"]})
    kin.write(os.path.join(HERE, "results-proof.csv"), out)
    return out


if __name__ == "__main__":
    for r in main():
        print({k: v for k, v in r.items() if v != ""})
