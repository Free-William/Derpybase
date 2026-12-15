# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""CPU proof of the harness, no model needed: does the blind scorer tell members apart when they do differ, and
fail to when they don't? Three stand-in speakers, each answering every probe:
  slice   - quotes a line of its own slice (what a member that learned its slice would sound like at best)
  core    - uses only shared Derpy language words (what seven copies of one base model sound like: the A2 control)
  tongue  - quotes a sentence from its own Derpy language area slice (the exact pairs, PR 362)
  swapped - quotes another member's slice (must be named as that other member, never as itself)
plus the Hearth exchange scored with a perfect, a always-CONFIRM and a no-shape stand-in.
Writes results-proof.csv. The thresholds it is judged by are rows/tellapart.csv."""
import csv, os, random
import kin

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    rnd = random.Random(15)
    mids = [m["member"] for m in kin.R("members")]
    core = sorted(w["word"] for w in kin.rows(os.path.join(kin.MODULES, "derpy-language", "rows", "lexicon.csv")))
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
