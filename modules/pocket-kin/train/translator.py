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
(process rule P55), and a home's voice is laid over its output from that home's core pack.

    python translator.py build --out /tmp/tr       # train.jsonl, held.jsonl, receipt.json
    python hearth.py answer --held /tmp/tr/held.jsonl --adapter <lora> --out answers.jsonl   (BEAST)
    python translator.py check --held /tmp/tr/held.jsonl --answers answers.jsonl
"""
import argparse
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hearth as H  # noqa: E402

kin = H.kin
SYSTEM = ("You translate between English and Derpish. Derpish is a small, exact language of numbered step lines and "
          "short sentences. Translate exactly: keep every name, number and quoted text, add nothing, and when a word "
          "has no Derpish yet, say so instead of guessing.")
H.system = lambda: SYSTEM   # the same examples as Hearth's kit, under the translator's own system prompt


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
                               "\n".join(to_lines(e["messages"][-1]["content"])), "english to steps", "same steps"))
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


def build(out_dir):
    H.MID = "ember-pocket"   # Hearth's slice files: every scope
    os.makedirs(out_dir, exist_ok=True)
    sl = H.slice_examples()
    parts = {"english to steps": english_examples(), "plain": sl, "home": home_examples(sl), "high": H.high_examples()}
    held_in = {e["messages"][1]["content"] for p in parts.values() for e in p["test"]}
    train = [e for p in parts.values() for e in p["train"] if e["messages"][1]["content"] not in held_in]
    held = [e for p in parts.values() for e in p["test"]]
    paths = {}
    for name, rows_ in (("train", train), ("held", held)):
        paths[name] = os.path.join(out_dir, name + ".jsonl")
        with open(paths[name], "w", encoding="utf-8") as f:
            f.writelines(json.dumps(e) + "\n" for e in rows_)
    receipt = {"kit": "translator", "counts": {k: {s: len(v[s]) for s in v} for k, v in parts.items()},
               "train": len(train), "held": len(held),
               "sha256": {k: hashlib.sha256(open(p, "rb").read()).hexdigest() for k, p in paths.items()}}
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
    ans = [json.loads(l).get("answer", "") for l in open(answers_path, encoding="utf-8")]
    by = {}
    for e, a in zip(held, ans):
        want = e["messages"][-1]["content"]
        if e["check"] == "same steps":
            got = steps_of(a)
            ok = got is not None and got == steps_of(want)
            n, k = by.get(e["kind"] + ", Pip reads it", (0, 0))
            by[e["kind"] + ", Pip reads it"] = (n + 1, k + int(got is not None))
        else:
            ok = kin.same(a, want)
        n, k = by.get(e["kind"], (0, 0))
        by[e["kind"]] = (n + 1, k + int(ok))
    return {kind: {"of": n, "right": k} for kind, (n, k) in sorted(by.items())}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build").add_argument("--out", required=True)
    c = sub.add_parser("check")
    c.add_argument("--held", required=True)
    c.add_argument("--answers", required=True)
    x = ap.parse_args(argv)
    print(json.dumps(build(x.out) if x.cmd == "build" else check(x.held, x.answers), indent=1))


if __name__ == "__main__":
    main()
