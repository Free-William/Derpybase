# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Lookahead trees over real requests (fork tongue-lookahead, Will 2026-12-17): find the words Derpish will need
before anyone asks.

Seeds are the first asks of real conversations: the Schema-Guided Dialogue dataset by Google Research
(Rastogi et al. 2020, CC BY-SA 4.0, github.com/google-research-datasets/dstc8-schema-guided-dialogue).
A small model (the sandbox Space) guesses the person's next asks, two at a time, two levels deep. Every ask in the
tree, and every ask the person really made later in the same conversation, is read against Derpish: a word that core,
High, the terms and every pack on the shelf all lack is a gap, kept as a proposed row. Then we compare: how many of
the gaps the real conversation hit did the tree find first?

  python findings/lookahead.py --seeds findings/lookahead-seeds.csv --endpoint <.../v1> --run NAME
Writes findings/lookahead-tree.csv (every node) and appends findings/lookahead-gaps.csv (append-only, one row per
gap per run). Values (names, numbers, places written with a capital) are not words: they are skipped."""
import argparse, csv, json, os, re, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import derpish as dl  # noqa: E402

NEXT = """Here is the start of a conversation between a person and a helper.
{talk}
What are the {k} most likely next things the PERSON says? Write each on its own line, as the person would say it,
with nothing else."""


def chat(endpoint, model, prompt, wait):
    body = json.dumps({"model": model, "temperature": 0, "max_tokens": 200,
                       "messages": [{"role": "user", "content": prompt + " /no_think"}]}).encode()
    req = urllib.request.Request(endpoint.rstrip("/") + "/chat/completions", body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        text = json.load(r)["choices"][0]["message"]["content"]
    time.sleep(wait)   # the Space allows 6 asks a minute
    return re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()


def lines(text, k):
    out = [re.sub(r"^\s*(\d+[.)]|[-*•])\s*", "", l).strip().strip('"') for l in text.splitlines()]
    return [l for l in out if len(l.split()) >= 2][:k]


def gaps(T, text, shelf):
    """Words in `text` that Derpish lacks everywhere: not core, lexicon, terms, programs, settings or any pack."""
    out = []
    toks = re.findall(r"[A-Za-z][A-Za-z'-]*", text)
    for i, w in enumerate(toks):
        if i and w[0].isupper():
            continue   # a value (a place, a name), not a word
        lw = w.lower().strip("'-")
        lw = re.sub(r"'s$", "", lw)
        if len(lw) < 3 or dl.knows_word(T, lw) or lw in shelf:
            continue
        stem = re.sub(r"(ies|es|s|ing|ed)$", "", lw)
        if stem and (dl.knows_word(T, stem) or stem in shelf or stem + "e" in T.lexicon):
            continue
        out.append(lw)
    return sorted(set(out))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default=os.path.join(HERE, "lookahead-seeds.csv"))
    ap.add_argument("--endpoint", required=True)
    ap.add_argument("--model", default="qwen3-1.7b")
    ap.add_argument("--run", required=True)
    ap.add_argument("--k", type=int, default=2)
    ap.add_argument("--wait", type=float, default=10)
    a = ap.parse_args()
    T = dl.Language()
    shelf = {w.lower() for w in dl.pack_index()}
    seeds = list(csv.DictReader(open(a.seeds, encoding="utf-8")))
    nodes = []
    for s in seeds:
        first, later = s["first ask"], [x for x in s["later asks"].split(" || ") if x]
        nodes.append({"seed": s["id"], "depth": 0, "from": "real", "text": first, "parent": ""})
        for x in later:
            nodes.append({"seed": s["id"], "depth": "later", "from": "real", "text": x, "parent": ""})
        frontier = [("PERSON: " + first, first)]
        for depth in (1, 2):
            nxt = []
            for talk, parent in frontier:
                for guess in lines(chat(a.endpoint, a.model, NEXT.format(talk=talk, k=a.k), a.wait), a.k):
                    nodes.append({"seed": s["id"], "depth": depth, "from": "predicted", "text": guess, "parent": parent})
                    nxt.append((talk + "\nPERSON: " + guess, guess))
            frontier = nxt
            print("seed %s depth %d: %d asks" % (s["id"], depth, len(nxt)), flush=True)
    for n in nodes:
        n["gaps"] = "|".join(gaps(T, n["text"], shelf))
    with open(os.path.join(HERE, "lookahead-tree.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["seed", "depth", "from", "parent", "text", "gaps"], lineterminator="\n")
        w.writeheader()
        w.writerows(nodes)
    path = os.path.join(HERE, "lookahead-gaps.csv")
    old = list(csv.DictReader(open(path, encoding="utf-8"))) if os.path.exists(path) else []
    if any(r["run"] == a.run for r in old):
        raise SystemExit("run %r is already in lookahead-gaps.csv (append-only)" % a.run)
    rows = {}
    for n in nodes:
        for g in filter(None, n["gaps"].split("|")):
            r = rows.setdefault((n["seed"], g), {"run": a.run, "model": a.model, "seed": n["seed"], "word": g,
                                                 "seen in tree": 0, "seen in real talk": 0, "first seen": "", "status": "proposed"})
            if n["from"] == "predicted":
                r["seen in tree"] += 1
                r["first seen"] = r["first seen"] or "depth %s" % n["depth"]
            else:
                r["seen in real talk"] += 1
                r["first seen"] = r["first seen"] or ("the first ask" if n["depth"] == 0 else "later in the talk")
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["run", "model", "seed", "word", "seen in tree", "seen in real talk", "first seen", "status"],
                           lineterminator="\n")
        if not old:
            w.writeheader()
        w.writerows(sorted(rows.values(), key=lambda r: (r["seed"], r["word"])))
    real_later = {(r["seed"], r["word"]) for r in rows.values() if r["seen in real talk"] and r["first seen"] != "the first ask"}
    caught = {k for k in real_later if rows[k]["seen in tree"]}
    print("gaps: %d; real later-asks gaps the tree found first: %d of %d" % (len(rows), len(caught), len(real_later)))


if __name__ == "__main__":
    main()
