# SPDX-License-Identifier: Apache-2.0
"""Propose leads, never certify independence. See PACKET.md and rows/credit.csv."""
import argparse
import csv
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STOP = set("the a an or for to at and on in is are if with by that from this when of it we be as can no not more one has have other new only then use needs need there same into out our".split())


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def rows(name):
    return read(HERE / "rows" / (name + ".csv"))


def deck():
    path = ROOT / "modules/deck/rows/cards.csv"
    return read(path) if path.exists() else rows("deck-snapshot")


def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def guidance(person):
    people = {r["person"]: r for r in rows("guidance")}
    return people.get(person, people["default"])


def check():
    modes = {m["mode"] for m in rows("modes")}
    cards = {r["card"] for r in deck()}
    signals = {r["signal"] for r in rows("signals")}
    known = {"card:" + c for c in cards} | {"signal:" + s for s in signals}
    for r in rows("incentives"):
        if r["nudges"] not in known:
            raise ValueError("unknown nudge " + r["nudges"])
    for r in rows("guidance"):
        if r["mode"] not in modes or any(not 0 <= float(r[k]) <= 1 for k in ("learned_share", "archetype_share")):
            raise ValueError("invalid guidance for " + r["person"])
    guidance("default")
    rated = {r["trail"] for r in rows("ratings")}
    for r in rows("trails"):
        if r["status"] == "open" and r["trail"] not in rated:
            raise ValueError("missing rating " + r["trail"])
        if not r["status"].strip():
            raise ValueError("missing status " + r["trail"])
    for r in rows("ratings"):
        if r["card"] not in cards or not signals - {"wildcard"} <= r.keys():
            raise ValueError("invalid rating " + r["trail"])


def leads():
    briefs = {r["key"]: r["brief"] for r in rows("briefs")}
    for source in rows("sources"):
        name = source["source"]
        data = deck() if name == "deck" else read(ROOT / source["path"])
        for r in data:
            key = name + ":" + "/".join(r[k] for k in source["key"].split("+"))
            branch = r.get("branch", "")
            if branch.startswith("fork:"):
                branch = branch[5:].split("/")[0]
            if branch.startswith("terrain:"):
                branch = "terrain"
            lineage = {v for v in (branch, r.get("decision"), r.get("origin"), r.get("brief"),
                                    r.get("run"), r.get("source"), r.get("evidence"), briefs.get(key)) if v}
            text = " ".join(r[k] for k in source["missing_piece_field"].split("|") if r[k])
            if text.strip() and (name != "trails" or r["status"] == "open"):
                yield key, lineage, text


def phrases(text):
    tokens = words(text)
    return {tuple(tokens[i:i+n]) for n in range(2, 7) for i in range(len(tokens)-n+1)
            if tokens[i] not in STOP and tokens[i+n-1] not in STOP}


def converge(records, pieces=None):
    index = {}
    seen = set()
    for key, lineage, text in records:
        norm = tuple(words(text))
        if norm in seen:
            continue
        seen.add(norm)
        matches = {}
        for phrase in sorted(phrases(text), key=lambda p: (-len(p), p)):
            label = " ".join(phrase)
            if pieces is not None and label not in pieces and len(set(phrase) - STOP) < 4:
                continue
            for other, group, note in index.get(phrase, []):
                different = key.partition(":")[0] != other.partition(":")[0]
                if not lineage.intersection(group) and (different or (lineage and group)):
                    matches.setdefault(other, (label, note))
            index.setdefault(phrase, []).append((key, lineage, text))
        for other, (piece, note) in matches.items():
            proposal = (pieces or {}).get(piece, piece)
            yield dict(left=other, right=key, shared_piece=proposal, method="shared phrase: " + piece,
                       left_text=note, right_text=text)


def deal(person, home, pairs, size):
    g = guidance(person)
    learned = {"mix": float(g["learned_share"]), "learned": 1, "guided": 0}[g["mode"]]
    archetype = float(g["archetype_share"])
    goals = [(set(words(r["says"])) - STOP, learned if r["kind"] == "learned" else 1-learned)
             for r in rows("human-goals") if r["person"] == person]
    signals = {r["signal"]: float(r["weight"]) * (1 if r["direction"] == "up" else -1)
               for r in rows("signals") if r["signal"] != "wildcard"}
    ratings = {r["trail"]: r for r in rows("ratings")}
    candidates = [(r["trail"], r["question"], r["started_by"] == person and r["family"] == "human", r["trail"])
                  for r in rows("trails") if r["status"] == "open"]
    candidates.extend((p["left"] + " + " + p["right"], p["shared_piece"], False, "pair") for p in pairs)
    ranked = []
    incentives = rows("incentives")
    for key, text, asked, kind in candidates:
        rating = ratings[kind]
        terms = {k: w * float(rating[k]) for k, w in signals.items() if float(rating[k])}
        goal = max((w for tokens, w in goals if len(tokens.intersection(words(text))) >= 2), default=0)
        wildcard = 0
        for r in incentives:
            target, name = r["nudges"].split(":", 1)
            if r["source"] == "archetype":
                if not home or home != r["home"]:
                    continue
                share = archetype
            else:
                if name == "wildcard":
                    wildcard += (1-archetype) * float(r["weight"]) * (not goal and not asked)
                    continue
                share = (1-archetype) * (learned * asked if name in ("reach", "cheaper-op") else goal)
                if target == "card" and name == "play-sore-spot" and goal:
                    terms[r["id"]] = share * float(r["weight"])
                    continue
            if share and (name in terms if target == "signal" else name == rating["card"]):
                terms[r["id"]] = share * float(r["weight"])
        why = rating["why"] + " — " + ", ".join(f"{k} {v:+.2f}" for k, v in terms.items())
        ranked.append((sum(terms.values()), key, text, why, wildcard))
    ranked.sort(key=lambda x: (-x[0], x[1]))
    if ranked:
        cut = min(size-1, len(ranked)-1)
        for item in ranked[:cut]:
            yield ("ranked", *item[:4])
        pick = max(reversed(ranked[cut:]), key=lambda item: item[4])
        yield ("wildcard", *pick[:3], pick[3] + f", exploration preference {pick[4]:.2f}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["check", "converge", "deal"])
    parser.add_argument("--person", default="default")
    parser.add_argument("--home")
    parser.add_argument("--size", type=int, default=4)
    args = parser.parse_args()
    check()
    if args.command == "check":
        print("Trails rows checked")
        return
    pieces = {r["phrase"]: r["proposal"] for r in rows("pieces")}
    priority = {phrase: i for i, phrase in enumerate(pieces)}
    pairs = sorted(converge(leads(), pieces),
                   key=lambda p: (priority.get(p["method"].split(": ", 1)[1], len(priority)),
                                  p["left"], p["right"]))
    if args.command == "converge":
        path = HERE / "views/converge.csv"
        path.parent.mkdir(exist_ok=True)
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, "left right shared_piece method left_text right_text".split(), lineterminator="\n")
            writer.writeheader()
            writer.writerows(pairs)
        print(len(pairs), "candidate pairs in", path)
    else:
        if args.size < 1:
            parser.error("reserve at least one wildcard")
        for slot, score, key, text, reason in deal(args.person, args.home, pairs, args.size):
            print(f"{slot} {score:.2f} {key} — {text} ({reason})")


if __name__ == "__main__":
    main()
