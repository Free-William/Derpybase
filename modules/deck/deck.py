#!/usr/bin/env python3
"""The Deck: every way we manage AI work as a card, the situations each fits, and the
trials that reality-test them. Scores, hands and checks all come from rows/; this file
only reads them, combines them and writes views. Change behaviour in the rows.

  deck.py deal SITUATION [--seed S] [--json]   best cards on evidence + a joker
  deck.py try --card C --situation S --outcome O --measure "..." --evidence pr:123
              [--with a+b] [--by who] [--origin observed|reconstructed|claimed]
  deck.py add-card --card C --family F --name N --does D --home H --source S
              --fits sit:claim[,sit:claim] [--cost low|med|high]
  deck.py check [--base old-trials.csv]
  deck.py build                                 views/DECK.md, views/deck.html, views/scores.csv
"""
import argparse, csv, datetime as dt, hashlib, io, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "semantic-layer", "ux", "pagekit"))
import pagekit  # noqa: E402  the one way to fill a page
ROWS = os.path.join(HERE, "rows")
VIEWS = os.path.join(HERE, "views")
TABLES = ["families", "situations", "cards", "fits", "trials", "outcomes", "always",
          "claims", "origins", "evidence", "settings", "checks"]


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load(rows=ROWS):
    d = {t: read_csv(os.path.join(rows, t + ".csv")) for t in TABLES}
    d["set"] = {r["key"]: float(r["value"]) for r in d["settings"]}
    return d


def append_row(rows, table, row):
    path = os.path.join(rows, table + ".csv")
    with open(path, newline="", encoding="utf-8") as f:
        header = next(csv.reader(f))
    with open(path, "a", newline="", encoding="utf-8") as f:
        csv.DictWriter(f, fieldnames=header, lineterminator="\n").writerow(row)


# ---------- the situation tree ----------

def lineage(d, sit):
    """sit, its parent, ... up to the root. Stops on a loop (D10 reports it)."""
    parent = {r["situation"]: r["parent"] for r in d["situations"]}
    out, seen = [], set()
    while sit and sit not in seen and sit in parent:
        out.append(sit); seen.add(sit); sit = parent[sit]
    return out


def distance(d, a, b):
    """Steps between two situations along one line of descent, or None if unrelated."""
    la, lb = lineage(d, a), lineage(d, b)
    if b in la:
        return la.index(b)
    if a in lb:
        return lb.index(a)
    return None


# ---------- scores ----------

def score(d, card, sit, setup=None):
    """Beta-style tally: the fit claim is the prior, trials add to it. Evidence from the
    same situation counts fully, from its line of descent by pool_up per step, from
    elsewhere by pool_across. Claimed (unreproduced) trials count by their origin weight."""
    s = d["set"]
    claims = {r["claim"]: r for r in d["claims"]}
    outcomes = {r["outcome"]: r for r in d["outcomes"]}
    origins = {r["origin"]: float(r["weight"]) for r in d["origins"]}
    fit = next((r for r in d["fits"] if r["card"] == card and r["situation"] == sit), None)
    claim = fit["claim"] if fit else "none"
    a, b = float(claims[claim]["helped"]), float(claims[claim]["missed"])
    n_here = n_eff = n_line = 0.0
    for t in d["trials"]:
        if t["card"] != card or t["outcome"] not in outcomes:
            continue
        k = distance(d, sit, t["situation"])
        w = (s["pool_up"] ** k) if k is not None else s["pool_across"]
        w *= origins.get(t["origin"], 0)
        if setup and setup.lower() not in t.get("setup", "").lower():
            w *= s["pool_setup"]
        a += w * float(outcomes[t["outcome"]]["helped"])
        b += w * float(outcomes[t["outcome"]]["missed"])
        n_eff += w
        n_line += w if k is not None else 0
        if t["situation"] == sit:
            n_here += 1
    return {"card": card, "situation": sit, "claim": claim, "mean": a / (a + b),
            "evidence": round(n_eff, 3), "evidence_line": round(n_line, 3), "trials_here": int(n_here)}


def related(d, card, sit):
    """A card belongs in the evidence hand if it fits or was tried on this line of descent."""
    on_line = lambda x: distance(d, sit, x) is not None and x != "any"
    fits = [r for r in d["fits"] if r["claim"] != "joker"]
    return any(r["card"] == card and (r["situation"] == sit or on_line(r["situation"]))
               for r in fits + d["trials"])


def trials_of(d, card):
    return sum(1 for t in d["trials"] if t["card"] == card)


def tie(seed, card):
    return hashlib.sha256((seed + "|" + card).encode()).hexdigest()


def played_together(d, a, b):
    return any({a, b} <= {t["card"], *[w for w in t["with"].split("+") if w]} for t in d["trials"])


def deal(d, sit, seed=None, setup=None):
    s = d["set"]
    seed = seed if seed is not None else sit
    cards = {c["card"]: c for c in d["cards"]}
    active = [c for c in cards if cards[c]["status"] == "active"]
    shelved = [c for c in cards if cards[c]["status"] == "shelved"]
    scored = {c: score(d, c, sit, setup) for c in active + shelved}
    up = lineage(d, sit)
    beside = {r["card"] for r in d["always"] if r["situation"] in up}
    pool = [c for c in active if related(d, c, sit) and c not in beside]
    pool.sort(key=lambda c: (-scored[c]["mean"], -scored[c]["evidence"], tie(seed, c)))
    hand = pool[: int(s["hand_size"])]
    total = len(d["trials"])
    jokers = []
    rest = [c for c in active + shelved if c not in hand and c not in beside]
    for c in rest:
        n = trials_of(d, c)
        rookie = n < s["rookie_trials"]
        curious = s["explore"] * math.sqrt(math.log(total + 1) / (1 + n))
        named = scored[c]["claim"] == "joker"
        jokers.append({**scored[c], "rookie": rookie, "named": named, "shelved": c in shelved,
                       "revisit_if": cards[c].get("revisit_if", ""),
                       "joker_score": round(scored[c]["mean"] + curious + (s["rookie_bonus"] if rookie else 0)
                                            + (s["joker_bonus"] if named else 0), 4)})
    jokers.sort(key=lambda j: (-j["joker_score"], tie(seed, j["card"])))
    jokers = jokers[: int(s["joker_slots"])]
    # Combos: a hand card plus one it has never been played with ("why not both?"), so the pairs get data too.
    taken = set(hand) | {j["card"] for j in jokers} | beside
    pairs = []
    for h in hand:
        for c in active:
            if c in taken or played_together(d, h, c):
                continue
            n = trials_of(d, c)
            curious = s["explore"] * math.sqrt(math.log(total + 1) / (1 + n))
            cross = s["cross_family"] if cards[c]["family"] != cards[h]["family"] else 0
            pairs.append({"cards": [h, c], "combo_score": round(scored[c]["mean"] + curious + cross, 4)})
    pairs.sort(key=lambda p: (-p["combo_score"], tie(seed, "+".join(p["cards"]))))
    combos, used = [], set()
    for p in pairs:
        if len(combos) >= int(s["combo_slots"]):
            break
        if p["cards"][1] not in used:
            combos.append(p); used.add(p["cards"][1])
    together = []
    for t in d["trials"]:
        played = {t["card"], *[w for w in t["with"].split("+") if w]}
        both = sorted(played & set(hand + [j["card"] for j in jokers]))
        if len(both) >= 2:
            together.append({"cards": both, "outcome": t["outcome"], "evidence": t["evidence"]})
    # Always rows: cards dealt beside the hand in a situation (or below it), e.g. pass on a play turn.
    always = [{"card": r["card"], "why": r["why"]} for r in d["always"] if r["situation"] in up]
    return {"situation": sit, "seed": seed, "setup": setup or "", "always": always,
            "hand": [scored[c] for c in hand], "jokers": jokers, "combos": combos, "together": together}


# ---------- checks (each kind is named by a row in checks.csv) ----------

def run_checks(d, base_trials=None, today=None):
    today = today or dt.date.today()
    s = d["set"]
    fams = {r["family"] for r in d["families"]}
    sits = {r["situation"] for r in d["situations"]}
    cards = {r["card"]: r for r in d["cards"]}
    claims = {r["claim"] for r in d["claims"]}
    outs = {r["outcome"]: r for r in d["outcomes"]}
    origins = {r["origin"] for r in d["origins"]}
    kinds = {r["kind"] for r in d["evidence"]}
    found = []

    def flag(check, item, msg):
        found.append((check, item, msg))

    def card_complete(c):
        for r in d["cards"]:
            if r["family"] not in fams or not r["home"].strip() or not r["source"].strip():
                flag(c, r["card"], "missing family, home or source")

    def card_fits(c):
        fitted = {r["card"] for r in d["fits"]}
        for r in d["cards"]:
            if r["status"] == "active" and r["card"] not in fitted:
                flag(c, r["card"], "fits no situation")

    def situation_options(c):
        for sit in sorted(sits - {"any"}):
            n = len({r["card"] for r in d["fits"] if r["situation"] == sit})
            if n < 2:
                flag(c, sit, f"{n} card(s) fit")

    def refs_known(c):
        for r in d["fits"]:
            if r["card"] not in cards or r["situation"] not in sits or r["claim"] not in claims:
                flag(c, f"fit {r['card']}/{r['situation']}", "unknown card, situation or claim")
        for r in d["always"]:
            if r["card"] not in cards or r["situation"] not in sits:
                flag(c, f"always {r['card']}/{r['situation']}", "unknown card or situation")
        for i, r in enumerate(d["trials"], 2):
            bad = [x for x in [r["card"], *[w for w in r["with"].split("+") if w]] if x not in cards]
            if bad or r["situation"] not in sits or r["outcome"] not in outs or r["origin"] not in origins:
                flag(c, f"trials line {i}", "unknown card, situation, outcome or origin")

    def evidence_kind(c):
        for i, r in enumerate(d["trials"], 2):
            kind, _, ref = r["evidence"].partition(":")
            if kind not in kinds or not ref.strip():
                flag(c, f"trials line {i}", f"evidence '{r['evidence']}' has no known kind")

    def rookies(c):
        new = [r["card"] for r in d["cards"] if r["status"] == "active" and trials_of(d, r["card"]) < s["rookie_trials"]]
        if new:
            flag(c, f"{len(new)} rookies", "jokers lean their way: " + ", ".join(new))

    def untested_claim(c):
        for r in d["fits"]:
            card = cards.get(r["card"])
            if r["claim"] != "strong" or not card:
                continue
            age = (today - dt.date.fromisoformat(card["joined"])).days
            tried = any(t["card"] == r["card"] and t["situation"] == r["situation"] for t in d["trials"])
            if age > s["stale_days"] and not tried:
                flag(c, f"{r['card']}/{r['situation']}", f"strong for {age} days, never tried here")

    def contradicted(c):
        for r in d["fits"]:
            if r["claim"] != "strong":
                continue
            ts = [t for t in d["trials"] if t["card"] == r["card"] and t["situation"] == r["situation"] and t["outcome"] in outs]
            h = sum(float(outs[t["outcome"]]["helped"]) for t in ts)
            m = sum(float(outs[t["outcome"]]["missed"]) for t in ts)
            if ts and m > h:
                flag(c, f"{r['card']}/{r['situation']}", f"claimed strong, trials say helped {h:g} vs missed {m:g}")

    def append_only(c):
        if base_trials is None:
            return
        if d["trials"][: len(base_trials)] != base_trials:
            flag(c, "trials.csv", "an existing trial row was moved, changed or dropped")

    def parents(c):
        parent = {r["situation"]: r["parent"] for r in d["situations"]}
        for sit, p in parent.items():
            if p and p not in parent:
                flag(c, sit, f"unknown parent {p}")
            line = lineage(d, sit)
            if line[-1] != "any" or (parent.get(line[-1]) or ""):
                flag(c, sit, "does not end at any (loop or stray root)")

    def shelved_revisit(c):
        for r in d["cards"]:
            if r["status"] not in ("active", "shelved"):
                flag(c, r["card"], f"status '{r['status']}' is not active or shelved (nothing is retired for good)")
            elif r["status"] == "shelved" and not r.get("revisit_if", "").strip():
                flag(c, r["card"], "shelved with no revisit_if")

    def setup_named(c):
        for i, r in enumerate(d["trials"], 2):
            if not r.get("setup", "").strip():
                flag(c, f"trials line {i}", "no setup named")

    impl = dict(shelved_revisit=shelved_revisit, setup_named=setup_named, card_complete=card_complete, card_fits=card_fits, situation_options=situation_options,
                refs_known=refs_known, evidence_kind=evidence_kind, rookies=rookies,
                untested_claim=untested_claim, contradicted=contradicted, append_only=append_only,
                parents=parents)
    results = []
    for row in d["checks"]:
        before = len(found)
        if row["kind"] not in impl:
            found.append((row["id"], row["kind"], "no code for this check kind"))
        else:
            impl[row["kind"]](row["id"])
        for f in found[before:]:
            results.append({"check": f[0], "severity": row["severity"], "item": f[1], "says": f[2]})
    return results


# ---------- views ----------

def bar(x):
    return "#" * round(x * 10) + "." * (10 - round(x * 10))


def build(d, out=VIEWS):
    os.makedirs(out, exist_ok=True)
    sits = [r for r in d["situations"] if r["situation"] != "any"]
    active = [c for c in d["cards"] if c["status"] in ("active", "shelved")]
    grid = [score(d, c["card"], s["situation"]) for s in sits for c in active]
    with open(os.path.join(out, "scores.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["card", "situation", "claim", "mean", "evidence", "evidence_line", "trials_here"], lineterminator="\n")
        w.writeheader()
        for g in grid:
            w.writerow({**g, "mean": f"{g['mean']:.3f}"})
    hands = {s["situation"]: deal(d, s["situation"]) for s in sits}
    # The views' clock is the newest trial, not the wall clock, so the same rows always build the same views.
    asof = max((t["at"][:10] for t in d["trials"]), default="2026-12-14")
    checks = run_checks(d, today=dt.date.fromisoformat(asof))
    names = {c["card"]: c["name"] for c in d["cards"]}
    md = io.StringIO()
    md.write("# The Deck\n\n<!-- Drawn from modules/deck/rows by deck.py build. Change the rows and rerun; don't edit this file. -->\n\n")
    md.write(f"{len(active)} cards in {len(d['families'])} families, {len(sits)} situations, {len(d['trials'])} trials. "
             "Each situation deals its best cards on evidence plus a joker from outside the favourites, "
             "leaning to rookies, so new ideas keep getting played and tested.\n\n")
    md.write("## Hands\n\n| Situation | Hand (score, trials here) | Joker | Combo never tried |\n|---|---|---|---|\n")
    for s in sits:
        h = hands[s["situation"]]
        hand = "; ".join(f"{names[x['card']]} ({x['mean']:.2f}, {x['trials_here']})" for x in h["hand"])
        jok = "; ".join(names[j["card"]] + (" (rookie)" if j["rookie"] else "") for j in h["jokers"])
        combo = "; ".join(" + ".join(names[k] for k in c["cards"]) for c in h["combos"])
        md.write(f"| **{s['name']}** | {hand} | {jok} | {combo} |\n")
    md.write("\n## Cards\n\n")
    for fam in d["families"]:
        md.write(f"**{fam['family']}**: {fam['says']}\n\n")
        for c in active:
            if c["family"] == fam["family"]:
                md.write(f"- **{c['name']}** (`{c['card']}`, {trials_of(d, c['card'])} trials): {c['does']}. Home: {c['home']}.\n")
        md.write("\n")
    md.write("## Checks\n\n")
    if not checks:
        md.write("All clear.\n")
    for r in checks:
        md.write(f"- {r['check']} {r['severity']}: {r['item']}: {r['says']}\n")
    with open(os.path.join(out, "DECK.md"), "w", encoding="utf-8") as f:
        f.write(md.getvalue())
    payload = {"families": d["families"], "situations": sits, "cards": active, "grid": grid,
               "hands": hands, "trials": d["trials"], "checks": checks}
    with open(os.path.join(HERE, "page.html"), encoding="utf-8") as f:
        page = f.read()
    # Sound comes from the shared feel layer, so one remembered switch covers every DERPYBase page.
    feel = os.path.join(HERE, "..", "..", "semantic-layer", "ux", "feel")
    read = lambda n: open(os.path.join(feel, n), encoding="utf-8").read()
    page = pagekit.fill(page, {"/*FEEL_CSS*/": read("feel.css"), "/*FEEL_JS*/": pagekit.script(read("feel.js")),
                               "/*DECK*/null": pagekit.js(payload, ensure_ascii=False)}, "deck.html")
    with open(os.path.join(out, "deck.html"), "w", encoding="utf-8") as f:
        f.write(page)
    return checks


# ---------- commands ----------

def main(argv=None, rows=ROWS):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    dl = sub.add_parser("deal"); dl.add_argument("situation"); dl.add_argument("--seed"); dl.add_argument("--setup"); dl.add_argument("--json", action="store_true")
    tr = sub.add_parser("try")
    for a in ["card", "situation", "outcome", "measure", "evidence"]:
        tr.add_argument("--" + a, required=True)
    tr.add_argument("--with", dest="with_", default=""); tr.add_argument("--by", default="claude")
    tr.add_argument("--origin", default="observed"); tr.add_argument("--setup", required=True, help="models and tools it ran under")
    ac = sub.add_parser("add-card")
    for a in ["card", "family", "name", "does", "home", "source", "fits"]:
        ac.add_argument("--" + a, required=True)
    ac.add_argument("--cost", default="low")
    ck = sub.add_parser("check"); ck.add_argument("--base")
    sub.add_parser("build")
    a = p.parse_args(argv)
    d = load(rows)

    if a.cmd == "deal":
        if a.situation not in {r["situation"] for r in d["situations"]}:
            sys.exit(f"unknown situation {a.situation}; known: " + ", ".join(r["situation"] for r in d["situations"]))
        h = deal(d, a.situation, a.seed, a.setup)
        if a.json:
            print(json.dumps(h, indent=1)); return 0
        names = {c["card"]: c["name"] for c in d["cards"]}
        print(f"Hand for {a.situation}:")
        for x in h["hand"]:
            print(f"  {bar(x['mean'])} {x['mean']:.2f}  {names[x['card']]}  ({x['claim']}, {x['trials_here']} trials here)")
        for j in h["jokers"]:
            tag = " (shelved: revisit if " + j["revisit_if"] + ")" if j["shelved"] else " (rookie)" if j["rookie"] else ""
            print(f"  JOKER {names[j['card']]}{tag}: play it alongside and log what happened")
        for x in h["always"]:
            print(f"  ALWAYS {names[x['card']]}: {x['why']}")
        for c in h["combos"]:
            print(f"  COMBO {names[c['cards'][0]]} + {names[c['cards'][1]]}: never played together; try both, log with --with")
        for t in h["together"]:
            print(f"  played together before: {' + '.join(t['cards'])} -> {t['outcome']} ({t['evidence']})")
        return 0

    if a.cmd == "try":
        row = {"at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "card": a.card,
               "situation": a.situation, "with": a.with_, "outcome": a.outcome, "measure": a.measure,
               "evidence": a.evidence, "setup": a.setup, "by": a.by, "origin": a.origin}
        d["trials"].append(row)
        bad = [r for r in run_checks(d) if r["severity"] == "error"]
        if bad:
            sys.exit("refused: " + "; ".join(f"{r['check']} {r['item']}: {r['says']}" for r in bad))
        append_row(rows, "trials", row)
        print(f"logged trial {len(d['trials'])}: {a.card} in {a.situation} -> {a.outcome}")
        return 0

    if a.cmd == "add-card":
        card = {"card": a.card, "family": a.family, "name": a.name, "does": a.does, "cost": a.cost,
                "home": a.home, "joined": dt.date.today().isoformat(), "status": "active", "source": a.source, "revisit_if": ""}
        fits = []
        for part in a.fits.split(","):
            sit, _, claim = part.partition(":")
            fits.append({"card": a.card, "situation": sit, "claim": claim or "joker", "origin": "proposed",
                         "why": "new card", "source": a.source})
        if a.card in {c["card"] for c in d["cards"]}:
            sys.exit(f"refused: card {a.card} exists")
        d["cards"].append(card); d["fits"] += fits
        bad = [r for r in run_checks(d) if r["severity"] == "error"]
        if bad:
            sys.exit("refused: " + "; ".join(f"{r['check']} {r['item']}: {r['says']}" for r in bad))
        append_row(rows, "cards", card)
        for f in fits:
            append_row(rows, "fits", f)
        print(f"added {a.card}: a rookie until it has {int(d['set']['rookie_trials'])} trials; jokers lean its way")
        return 0

    if a.cmd == "check":
        base = read_csv(a.base) if a.base else None
        res = run_checks(d, base)
        for r in res:
            print(f"{r['check']} {r['severity']}: {r['item']}: {r['says']}")
        errors = sum(r["severity"] == "error" for r in res)
        print(f"{errors} error(s), {len(res) - errors} warning(s) or note(s)")
        return 1 if errors else 0

    if a.cmd == "build":
        res = build(d)
        print(f"built views/DECK.md, views/deck.html, views/scores.csv ({len(res)} check notes)")
        return 1 if any(r["severity"] == "error" for r in res) else 0


if __name__ == "__main__":
    sys.exit(main())
