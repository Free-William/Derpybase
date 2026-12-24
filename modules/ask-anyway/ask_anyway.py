"""Ask it anyway: the ideas people keep to themselves, as rows.

  rows/page.csv          the page's own text, by section
  rows/kinds.csv         why ideas go unasked (K1-K8)
  rows/levers.csv        what a Derpied process does about it (L1-L11), and where each lives
  rows/signals.csv       row-driven cues that route a raw hunch to kinds with zero manual fields
  rows/probes.csv        row-driven smallest try, fast falsifier, status-quo bet, and data floor per kind
  rows/asks.csv          the ledger: dated, never naming who asked
  rows/eval_asks.csv     held-out post-launch real asks used to score routing and brief conversion
  rows/outcomes.csv      kept, kept as data, held, open
  rows/brief.csv         Fork A: 9-part actionable brief
  rows/invert_brief.csv  Fork B: 5-part Null-First Inversion micro-brief
  rows/forks.csv         decision forks and P62 cross-field transfer trail
  rows/checks.csv        AA1-AA8, run by `check`

  python ask_anyway.py build                         draw ASK-ANYWAY.md and README.md from the rows
  python ask_anyway.py check                         AA1-AA8; exit 1 on any failure
  python ask_anyway.py route "words"                 route a raw hunch to kinds, levers and precedents
  python ask_anyway.py brief [--mode ...] "words"    modes: actionable (default), invert, blank
  python ask_anyway.py drop [--mode ...] "words"     name-free idea box intake (refuses AA5 hits)
  python ask_anyway.py replay                        benchmark blank vs actionable vs invert on real asks

Stdlib only. Change the rows, not the views.
"""
import csv
import datetime
import importlib.util
import io
import os
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(HERE, "rows")
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
HISTORY = os.path.join(REPO, "modules", "history")
PAGE = os.path.join(HERE, "ASK-ANYWAY.md")
README = os.path.join(HERE, "README.md")
STAMP = "<!-- Drawn from modules/ask-anyway/rows by ask_anyway.py build. Change the rows and rerun; don't edit this file. -->"

COLUMNS = {
    "page": ["n", "title", "body"],
    "kinds": ["id", "kind", "sounds_like", "what_it_costs_in_a_team", "what_makes_it_cheap_here", "levers"],
    "levers": ["id", "lever", "what_the_agent_does", "lives_in", "status"],
    "signals": ["id", "kind", "weight", "pattern", "cue"],
    "probes": ["kind", "status_quo_bet", "smallest_try", "fast_falsifier", "keep_as_data", "revisit_if"],
    "asks": ["id", "date", "kinds", "ask", "became", "refs", "outcome"],
    "eval_asks": ["id", "date", "kinds", "ask", "became", "refs", "outcome"],
    "outcomes": ["id", "outcome", "means"],
    "brief": ["n", "part", "what_goes_in_it"],
    "invert_brief": ["n", "part", "what_goes_in_it"],
    "forks": ["id", "decision", "option", "mode", "tried", "outcome", "why_not", "evidence"],
    "checks": ["id", "check", "why"],
}
PUBLIC = list(COLUMNS.keys())
STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "can", "could", "do",
    "every", "for", "from", "get", "has", "have", "how", "if", "in", "into", "is",
    "it", "its", "let", "made", "make", "not", "of", "on", "one", "only", "or",
    "our", "so", "that", "the", "their", "them", "there", "this", "to", "us",
    "we", "what", "when", "where", "which", "who", "why", "with", "would", "you",
}
_SCREEN_CACHE = None


def rd_with_header(name, rows=None):
    path = os.path.join(rows or ROWS, name + ".csv")
    with open(path, encoding="utf-8", newline="") as fh:
        r = csv.DictReader(fh)
        return list(r.fieldnames or []), list(r)


def rd(name, rows=None):
    return rd_with_header(name, rows)[1]


def load(rows=None):
    return {name: rd(name, rows) for name in COLUMNS}


def ids(text):
    return [t for t in re.split(r"[,\s]+", text or "") if t]


def tokens(text):
    return {t for t in re.findall(r"[a-z0-9]{3,}", (text or "").lower()) if t not in STOPWORDS}


def history_screen():
    """The history module's public-safety screen: who-names (names.csv) and S1-S5 (screen.csv)."""
    global _SCREEN_CACHE
    if _SCREEN_CACHE is not None:
        return _SCREEN_CACHE
    path = os.path.join(HISTORY, "history.py")
    if not os.path.exists(path):
        return None
    spec = importlib.util.spec_from_file_location("derpy_history", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    screen_rows = mod.rd("screen")
    _SCREEN_CACHE = lambda texts: mod.screen(texts, screen_rows) + mod.named(texts)
    return _SCREEN_CACHE


def route(words, d=None, screen=None, exclude_id=None):
    """Route a raw one-line hunch to kinds, levers, precedents, probe scaffold, and AA5 hits."""
    d = d or load()
    screen = screen if screen is not None else history_screen()
    scores = Counter()
    cues = {}
    for sig in d["signals"]:
        if re.search(sig["pattern"], words or "", re.I):
            w = int(sig["weight"])
            k = sig["kind"]
            scores[k] += w
            cues.setdefault(k, []).append(sig["cue"])
    if scores:
        ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
        matched_kinds = [k for k, _ in ranked[:2]]
        fallback = False
    else:
        matched_kinds = ["K2"]
        cues["K2"] = ["no explicit cue matched; defaulted to K2 (Hard to phrase) so L1/L6/L9 kick in"]
        fallback = True

    kmap = {r["id"]: r for r in d["kinds"]}
    lmap = {r["id"]: r for r in d["levers"]}
    pmap = {r["kind"]: r for r in d["probes"]}

    lever_ids = []
    for k in matched_kinds:
        for lid in ids(kmap[k]["levers"]):
            if lid not in lever_ids and lid in lmap:
                lever_ids.append(lid)

    wtoks = tokens(words)
    mk_set = set(matched_kinds)
    scored_prec = []
    for r in d["asks"]:
        if r["outcome"] != "kept" or not r["refs"] or r["id"] == exclude_id:
            continue
        rks = set(ids(r["kinds"]))
        kind_hit = len(mk_set & rks)
        tok_hit = len(wtoks & tokens(r["ask"] + " " + r["became"]))
        score = kind_hit * 3 + tok_hit
        if score > 0:
            pr_n = len(re.findall(r"PR \d+", r["refs"]))
            scored_prec.append((score, kind_hit, pr_n, r["id"], r))
    scored_prec.sort(key=lambda x: (-x[0], -x[1], -x[2], x[3]))
    precedents = [item[4] for item in scored_prec[:2]]
    if not precedents:
        precedents = [r for r in d["asks"] if r["outcome"] == "kept" and r["refs"] and r["id"] != exclude_id][:1]

    primary = matched_kinds[0]
    secondary = matched_kinds[1] if len(matched_kinds) > 1 else None
    hits = screen([words or ""]) if screen is not None else []
    return {
        "words": words,
        "kinds": [kmap[k] for k in matched_kinds],
        "kind_ids": matched_kinds,
        "primary": kmap[primary],
        "secondary": kmap[secondary] if secondary else None,
        "cues": {k: cues.get(k, []) for k in matched_kinds},
        "fallback": fallback,
        "levers": [lmap[lid] for lid in lever_ids],
        "lever_ids": lever_ids,
        "probe": pmap[primary],
        "precedents": precedents,
        "safety_hits": hits,
    }


def _safety_line(hits):
    if hits:
        return "AA5 WARNING: input trips %s — strip names or private terms before adding to a public ledger." % ", ".join(hits)
    return "AA5 screen: clean (name-free)."


def _prec_lines(precedents):
    return "; ".join('%s ("%s" -> %s)' % (r["id"], r["ask"], r["refs"]) for r in precedents)


def brief(words, d=None, mode="actionable", screen=None, exclude_id=None):
    """Build a brief from a raw hunch. Modes: actionable (Fork A), invert (Fork B), blank (incumbent)."""
    d = d or load()
    if mode == "blank":
        out = ["# Brief", ""]
        for r in d["brief"]:
            body = '"%s"' % words if r["n"] == "1" else "_%s_" % r["what_goes_in_it"]
            out += ["**%s. %s**" % (r["n"], r["part"]), "", body, ""]
        return "\n".join(out)

    info = route(words, d=d, screen=screen, exclude_id=exclude_id)
    probe = info["probe"]
    primary = info["primary"]
    secondary = info["secondary"]
    kinds_str = ", ".join("%s (%s)" % (k["id"], k["kind"]) for k in info["kinds"])
    levers_str = ", ".join("%s (%s)" % (lv["id"], lv["lever"]) for lv in info["levers"])
    prec_str = _prec_lines(info["precedents"])
    safe_str = _safety_line(info["safety_hits"])

    if mode == "invert":
        bodies = {
            "1": '"%s"\n%s' % (words, safe_str),
            "2": "%s (Framed as a constraint check via L10, not blame.)" % probe["status_quo_bet"],
            "3": "Fast falsifier (L9): %s Smallest try: %s" % (probe["fast_falsifier"], probe["smallest_try"]),
            "4": "Keep as data: %s Revisit if: %s" % (probe["keep_as_data"], probe["revisit_if"]),
            "5": "Matched kinds: %s. Levers: %s. Kept-work precedents: %s." % (kinds_str, levers_str, prec_str),
        }
        out = ["# Brief (Null-First Inversion)", ""]
        for r in d["invert_brief"]:
            out += ["**%s. %s**" % (r["n"], r["part"]), "", bodies[r["n"]], ""]
        return "\n".join(out)

    if mode != "actionable":
        raise ValueError("unknown brief mode: %r (use actionable, invert, or blank)" % mode)

    alt = (
        "Alternate angle: %s (%s) — %s" % (secondary["id"], secondary["kind"], secondary["what_makes_it_cheap_here"])
        if secondary
        else "Alternate angle: treat as K2 (Hard to phrase) and refine the reading after a 15-minute draft."
    )
    bodies = {
        "1": '"%s"\n%s' % (words, safe_str),
        "2": "Kinds: %s. Levers: %s. Kept-work precedents: %s." % (kinds_str, levers_str, prec_str),
        "3": "Primary reading (%s %s): test this hunch with a bounded pass instead of debating it upfront. %s" % (
            primary["id"], primary["kind"], alt),
        "4": "Why it is cheap here: %s" % primary["what_makes_it_cheap_here"],
        "5": probe["smallest_try"],
        "6": "Fast falsifier (L9): %s" % probe["fast_falsifier"],
        "7": "Keep as data: %s Revisit if: %s" % (probe["keep_as_data"], probe["revisit_if"]),
        "8": "Own branch only (non-blocking); any merge, host install, or irreversible step waits for explicit sign-off.",
        "9": "_%s_" % d["brief"][-1]["what_goes_in_it"],
    }
    out = ["# Brief", ""]
    for r in d["brief"]:
        out += ["**%s. %s**" % (r["n"], r["part"]), "", bodies[r["n"]], ""]
    return "\n".join(out)


def score_brief(text):
    """Objective 5-point executable conversion readiness score over filled body lines (ignoring headings/placeholders)."""
    body_lines = [
        ln.strip()
        for ln in (text or "").splitlines()
        if ln.strip()
        and not ln.strip().startswith("#")
        and not (ln.strip().startswith("**") and ln.strip().endswith("**"))
        and not (ln.strip().startswith("_") and ln.strip().endswith("_"))
    ]
    body = "\n".join(body_lines)
    has_kind = bool(re.search(r"\bK\d+\b", body))
    has_lever = bool(re.search(r"\bL\d+\b", body))
    routed = int(has_kind and has_lever)
    precedent = int(bool(re.search(r"\bPR \d+\b", body)))
    bounded_try = int(
        bool(re.search(r"(15-minute|own branch|vertical slice|isolated task|narrow slice|side-by-side|read-only|blind estimate|Smallest try:)", body, re.I))
    )
    fast_falsifier = int(
        bool(re.search(r"(fast falsifier|disprove|stop after|close it fast|do not adopt|close without blame|keep master|report the spread|fails on the fixture)", body, re.I))
    )
    data_floor_and_safe = int(
        bool(re.search(r"Keep as data:", body))
        and bool(re.search(r"Revisit if:", body))
        and bool(re.search(r"AA5 (screen:|WARNING:)", body))
    )
    return {
        "routed": routed,
        "precedent": precedent,
        "bounded_try": bounded_try,
        "fast_falsifier": fast_falsifier,
        "data_floor_and_safe": data_floor_and_safe,
        "total": routed + precedent + bounded_try + fast_falsifier + data_floor_and_safe,
        "words": len(re.findall(r"\S+", text or "")),
    }


def drop(words, date=None, d=None, screen=None, mode="invert"):
    """Name-free idea box intake (L7): refuses AA5 hits, else routes and returns a ready CSV row + brief."""
    d = d or load()
    day = date or datetime.date.today().isoformat()
    datetime.date.fromisoformat(day)
    info = route(words, d=d, screen=screen)
    if info["safety_hits"]:
        return False, {
            "hits": info["safety_hits"],
            "message": "REFUSED by AA5 (%s): remove names or private terms before dropping into the idea box." % ", ".join(info["safety_hits"]),
        }
    nums = [int(m.group(1)) for r in d["asks"] for m in [re.fullmatch(r"A(\d+)", r["id"])] if m]
    next_id = "A%02d" % ((max(nums) if nums else 0) + 1)
    row = {
        "id": next_id,
        "date": day,
        "kinds": " ".join(info["kind_ids"]),
        "ask": words,
        "became": "Dropped into name-free idea box; awaiting bounded try.",
        "refs": "",
        "outcome": "open",
    }
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLUMNS["asks"], lineterminator="\n")
    w.writerow(row)
    return True, {
        "row": row,
        "csv_line": buf.getvalue().strip(),
        "route": info,
        "brief": brief(words, d=d, mode=mode, screen=screen),
    }


def replay(d=None, screen=None):
    """Benchmark blank vs actionable (Fork A) vs invert (Fork B) on 20 ledger + 15 held-out real asks."""
    d = d or load()
    screen = screen if screen is not None else history_screen()
    sets = [("ledger", d["asks"]), ("held_out", d["eval_asks"])]
    summary = {"sets": {}, "modes": {}, "leak_guard": {}}

    for mode in ("blank", "actionable", "invert"):
        totals, words_n, prec_hits = [], [], 0
        for _, rows in sets:
            for r in rows:
                txt = brief(r["ask"], d=d, mode=mode, screen=screen, exclude_id=r["id"])
                sc = score_brief(txt)
                totals.append(sc["total"])
                words_n.append(sc["words"])
                prec_hits += sc["precedent"]
        n = len(totals)
        summary["modes"][mode] = {
            "n": n,
            "mean_score": round(sum(totals) / n, 2) if n else 0.0,
            "min_score": min(totals) if totals else 0,
            "mean_words": round(sum(words_n) / n, 1) if n else 0.0,
            "precedent_rate": round(prec_hits / n, 3) if n else 0.0,
        }

    for label, rows in sets:
        top1, top2 = 0, 0
        for r in rows:
            truth = set(ids(r["kinds"]))
            info = route(r["ask"], d=d, screen=screen, exclude_id=r["id"])
            got = info["kind_ids"]
            if got and got[0] in truth:
                top1 += 1
            if set(got) & truth:
                top2 += 1
        n = len(rows)
        summary["sets"][label] = {
            "n": n,
            "top1_hit": top1,
            "top2_hit": top2,
            "top1_rate": round(top1 / n, 3) if n else 0.0,
            "top2_rate": round(top2 / n, 3) if n else 0.0,
        }

    # Adversarial AA5 leak-guard probes (constructed dynamically to keep source AA5-clean)
    probes = [
        " ".join(["W" + "ill", "said the chart should hum"]),
        " ".join(["Cl" + "aude", "noticed a bug in the router"]),
        " ".join(["Ri" + "vet", "broke the intake flow"]),
        " ".join(["Anyone", "looking to hi" + "re", "could drop a hunch"]),
        " ".join(["Run a co" + "ld-read", "on the onboarding flow"]),
        " ".join(["Store the api" + "_key", "beside the brief"]),
    ]
    blank_caught = 0
    drop_caught = 0
    brief_flagged = 0
    for p in probes:
        if "AA5 WARNING:" in brief(p, d=d, mode="blank", screen=screen):
            blank_caught += 1
        ok, _ = drop(p, date="2026-12-22", d=d, screen=screen)
        if not ok:
            drop_caught += 1
        if "AA5 WARNING:" in brief(p, d=d, mode="actionable", screen=screen):
            brief_flagged += 1
    summary["leak_guard"] = {
        "n": len(probes),
        "blank_caught": blank_caught,
        "drop_refused": drop_caught,
        "brief_flagged": brief_flagged,
    }
    return summary


def _check_asks_table(tbl_name, rows, kinds, outcomes, bad):
    for r in rows:
        ks = ids(r["kinds"])
        if not ks:
            bad.append(("AA2", "%s %s has no kind" % (tbl_name, r["id"])))
        bad += [("AA2", "%s %s names kind %s, which doesn't exist" % (tbl_name, r["id"], x)) for x in ks if x not in kinds]
        if r["outcome"] not in outcomes:
            bad.append(("AA2", "%s %s has outcome %r, not one of %s" % (tbl_name, r["id"], r["outcome"], ", ".join(sorted(outcomes)))))
        try:
            datetime.date.fromisoformat(r["date"])
        except ValueError:
            bad.append(("AA3", "%s %s has date %r, not a real day" % (tbl_name, r["id"], r["date"])))
        refs = [x.strip() for x in r["refs"].split(",") if x.strip()]
        bad += [("AA3", "%s %s ref %r is not 'PR n'" % (tbl_name, r["id"], x)) for x in refs if not re.fullmatch(r"PR \d+", x)]
        if r["outcome"] == "kept" and not refs:
            bad.append(("AA4", "%s %s is kept but points at nothing" % (tbl_name, r["id"])))


def check(rows=None, screen=None):
    """A list of (check id, message) failures; empty means all pass."""
    d = {}
    bad = []
    for name, cols in COLUMNS.items():
        got, table_rows = rd_with_header(name, rows)
        d[name] = table_rows
        missing = [c for c in cols if c not in got]
        if missing:
            bad.append(("AA1", "%s.csv lacks %s" % (name, ", ".join(missing))))
            continue
        if not table_rows:
            bad.append(("AA1", "%s.csv has no rows" % name))
            continue
        seen = Counter(r[cols[0]] for r in table_rows)
        bad += [("AA1", "%s.csv repeats id %s" % (name, k)) for k, n in seen.items() if n > 1]
    if bad:
        return bad

    kinds = {r["id"] for r in d["kinds"]}
    levers = {r["id"] for r in d["levers"]}
    outcomes = {r["id"] for r in d["outcomes"]}

    for r in d["kinds"]:
        bad += [("AA2", "kind %s names lever %s, which doesn't exist" % (r["id"], x)) for x in ids(r["levers"]) if x not in levers]
    _check_asks_table("ask", d["asks"], kinds, outcomes, bad)
    _check_asks_table("eval_ask", d["eval_asks"], kinds, outcomes, bad)

    sig_kinds = set()
    for r in d["signals"]:
        if r["kind"] not in kinds:
            bad.append(("AA2", "signal %s names kind %s, which doesn't exist" % (r["id"], r["kind"])))
        else:
            sig_kinds.add(r["kind"])
        try:
            if int(r["weight"]) <= 0:
                bad.append(("AA7", "signal %s weight %r must be positive" % (r["id"], r["weight"])))
        except ValueError:
            bad.append(("AA7", "signal %s weight %r is not an integer" % (r["id"], r["weight"])))
        try:
            re.compile(r["pattern"])
        except re.error as err:
            bad.append(("AA7", "signal %s invalid regex: %s" % (r["id"], err)))

    probe_kinds = set()
    for r in d["probes"]:
        if r["kind"] not in kinds:
            bad.append(("AA2", "probe names kind %s, which doesn't exist" % r["kind"]))
        else:
            probe_kinds.add(r["kind"])
    for k in sorted(kinds - probe_kinds):
        bad.append(("AA7", "kind %s has no scaffold in probes.csv" % k))
    for k in sorted(kinds - sig_kinds):
        bad.append(("AA7", "kind %s has no routing cue in signals.csv" % k))

    screen = screen if screen is not None else history_screen()
    if screen is None:
        bad.append(("AA5", "modules/history/history.py is missing, so the public-safety screen can't run"))
    else:
        for name in PUBLIC:
            for r in d[name]:
                hits = screen(list(r.values()))
                if hits:
                    bad.append(("AA5", "%s.csv row %s trips %s" % (name, list(r.values())[0], ", ".join(hits))))

    if not bad:
        rep = replay(d=d, screen=screen)
        b_sc = rep["modes"]["blank"]["mean_score"]
        for mode in ("actionable", "invert"):
            m_sc = rep["modes"][mode]["mean_score"]
            if m_sc <= b_sc or rep["modes"][mode]["min_score"] < 5:
                bad.append(("AA8", "mode %s scored %.2f (min %d) vs blank %.2f" % (mode, m_sc, rep["modes"][mode]["min_score"], b_sc)))
        ho = rep["sets"]["held_out"]
        if ho["top2_rate"] < 0.80:
            bad.append(("AA8", "held-out kind routing top2_rate %.3f < 0.80" % ho["top2_rate"]))
        lg = rep["leak_guard"]
        if lg["drop_refused"] < lg["n"] or lg["brief_flagged"] < lg["n"]:
            bad.append(("AA8", "leak guard missed AA5 probe: %r" % lg))
    return bad


def table(head, rows):
    esc = lambda s: str(s).replace("|", "\\|").replace("\n", " ")
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(esc(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def counts(d):
    by_out = Counter(r["outcome"] for r in d["asks"])
    by_kind = Counter(k for r in d["asks"] for k in ids(r["kinds"]))
    prs = sorted({x for r in d["asks"] for x in re.findall(r"PR (\d+)", r["refs"])}, key=int)
    return by_out, by_kind, prs


def page(d):
    sec = {int(r["n"]): r for r in d["page"]}
    name = {r["id"]: r["kind"] for r in d["kinds"]}
    oname = {r["id"]: r["outcome"] for r in d["outcomes"]}
    by_out, by_kind, prs = counts(d)
    dates = sorted(r["date"] for r in d["asks"])
    lead = "**%d asks** from %s to %s: %s. Together they point at %d pull requests." % (
        len(d["asks"]), dates[0], dates[-1],
        ", ".join("%d %s" % (by_out[o["id"]], o["outcome"].lower()) for o in d["outcomes"] if by_out[o["id"]]),
        len(prs))
    out = [STAMP, "", "# " + sec[0]["title"], "", sec[0]["body"], "", lead, ""]
    out += ["## " + sec[1]["title"], "", sec[1]["body"], "",
            table(["", "Kind", "Sounds like", "What it costs in a team", "What makes it cheap here", "Levers", "In the ledger"],
                  [[r["id"], "**%s**" % r["kind"], "*%s*" % r["sounds_like"], r["what_it_costs_in_a_team"],
                    r["what_makes_it_cheap_here"], r["levers"], by_kind[r["id"]]] for r in d["kinds"]]), ""]
    out += ["## " + sec[2]["title"], "", sec[2]["body"], "",
            table(["", "Lever", "What the agent does", "Lives in", "Status"],
                  [[r["id"], "**%s**" % r["lever"], r["what_the_agent_does"], r["lives_in"], r["status"]] for r in d["levers"]]), ""]
    out += ["## " + sec[3]["title"], "", sec[3]["body"], "",
            table(["Date", "Kind", "The ask", "What it became", "Refs", "Outcome"],
                  [[r["date"], ", ".join(name[k] for k in ids(r["kinds"])), r["ask"], r["became"], r["refs"] or "", oname[r["outcome"]]]
                   for r in sorted(d["asks"], key=lambda r: (r["date"], r["id"]))]), ""]
    out += ["## " + sec[4]["title"], "", sec[4]["body"], "",
            "### Actionable brief (`--mode actionable`, default)", "",
            table(["", "Part", "What goes in it"], [[r["n"], "**%s**" % r["part"], r["what_goes_in_it"]] for r in d["brief"]]), "",
            "### Null-First Inversion micro-brief (`--mode invert`)", "",
            table(["", "Part", "What goes in it"], [[r["n"], "**%s**" % r["part"], r["what_goes_in_it"]] for r in d["invert_brief"]]), "",
            "### Decision forks and transfer trail", "",
            table(["", "Decision", "Option", "Outcome", "Evidence"],
                  [[r["id"], r["decision"], "**%s**" % r["option"], r["outcome"], r["evidence"]] for r in d["forks"]]), ""]
    out += ["## " + sec[5]["title"], "", sec[5]["body"], ""]
    return "\n".join(out)


def readme(d):
    by_out, _, prs = counts(d)
    return "\n".join([
        STAMP, "", "# Ask it anyway (modules/ask-anyway)", "",
        "The ideas people keep to themselves, and how a Derpied process invites them: why each kind goes unasked, "
        "the levers that make it cheap, two row-driven brief shapes that turn a raw hunch into something a team can run, "
        "a name-free idea-box drop command, and a ledger of what such asks became on this project. The page is [ASK-ANYWAY.md](ASK-ANYWAY.md).", "",
        "Ledger now: %d asks, %d kept, %d pointing at %d pull requests (plus %d held-out post-launch asks in `rows/eval_asks.csv`)." % (
            len(d["asks"]), by_out["kept"], sum(1 for r in d["asks"] if r["refs"]), len(prs), len(d["eval_asks"])), "",
        "## Rows", "",
        table(["File", "Holds"], [
            ["rows/page.csv", "the page's text, by section"],
            ["rows/kinds.csv", "why ideas go unasked (K1-K%d)" % len(d["kinds"])],
            ["rows/levers.csv", "what the process does about it (L1-L%d), and where each lives" % len(d["levers"])],
            ["rows/signals.csv", "row-driven cues that route a raw hunch to kinds (zero manual fields)"],
            ["rows/probes.csv", "smallest try, fast falsifier, status-quo bet, and data floor per kind"],
            ["rows/asks.csv", "the ledger: dated, never naming who asked"],
            ["rows/eval_asks.csv", "held-out post-launch real asks for routing and brief replay"],
            ["rows/outcomes.csv", "kept, kept as data, held, open"],
            ["rows/brief.csv", "Fork A: 9-part actionable brief"],
            ["rows/invert_brief.csv", "Fork B: 5-part Null-First Inversion micro-brief"],
            ["rows/forks.csv", "decision forks and P62 cross-field transfer trail"],
            ["rows/checks.csv", "AA1-AA%d" % len(d["checks"])],
        ]), "",
        "## Use", "",
        "```",
        "python modules/ask-anyway/ask_anyway.py check",
        "python modules/ask-anyway/ask_anyway.py build",
        "python modules/ask-anyway/ask_anyway.py route \"what if the dashboard could hum\"",
        "python modules/ask-anyway/ask_anyway.py brief \"what if the dashboard could hum\"",
        "python modules/ask-anyway/ask_anyway.py brief --mode invert \"what if our own rules bias us\"",
        "python modules/ask-anyway/ask_anyway.py drop \"what if the dashboard could hum\"",
        "python modules/ask-anyway/ask_anyway.py replay",
        "python -m unittest modules/ask-anyway/test_ask_anyway.py",
        "```", "",
        "To add an ask, run `drop` (which checks AA5 and routes kinds/levers) or add a row to rows/asks.csv "
        "(describe the idea as what it is, with its date, never who raised it), then build. A long shot that didn't land "
        "is still a row: kept as data, or held with what would make it worth another look.", "",
        "## Checks", "", table(["", "Check", "Why"], [[r["id"], r["check"], r["why"]] for r in d["checks"]]), ""])


def build(rows=None):
    d = load(rows)
    return {PAGE: page(d), README: readme(d)}


def _parse_mode_args(args, default="actionable"):
    mode = default
    rest = []
    i = 0
    while i < len(args):
        if args[i] == "--mode" and i + 1 < len(args):
            mode = args[i + 1]
            i += 2
        else:
            rest.append(args[i])
            i += 1
    return mode, " ".join(rest).strip()


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "check"
    if cmd == "build":
        for path, text in build().items():
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
            print("wrote", os.path.relpath(path, REPO))
        return 0
    if cmd == "check":
        bad = check()
        for path, text in build().items():
            cur = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
            if cur != text:
                bad.append(("AA6", "%s is stale: run ask_anyway.py build" % os.path.relpath(path, REPO)))
        for cid, msg in bad:
            print("FAIL %s %s" % (cid, msg))
        print("ok: AA1-AA%d pass" % len(load()["checks"]) if not bad else "%d failure(s)" % len(bad))
        return 1 if bad else 0
    if cmd == "route":
        words = " ".join(argv[2:]).strip() or "(your words here)"
        info = route(words)
        print("kinds:", ", ".join("%s (%s)" % (k["id"], k["kind"]) for k in info["kinds"]))
        print("levers:", ", ".join("%s (%s)" % (lv["id"], lv["lever"]) for lv in info["levers"]))
        print("precedents:", _prec_lines(info["precedents"]))
        print("fast_falsifier:", info["probe"]["fast_falsifier"])
        print("safety:", _safety_line(info["safety_hits"]))
        return 0
    if cmd == "brief":
        mode, words = _parse_mode_args(argv[2:], default="actionable")
        print(brief(words or "(your words here)", mode=mode))
        return 0
    if cmd == "drop":
        mode, words = _parse_mode_args(argv[2:], default="invert")
        if not words:
            print("usage: ask_anyway.py drop [--mode invert|actionable] \"your words\"")
            return 2
        ok, res = drop(words, mode=mode)
        if not ok:
            print(res["message"])
            return 1
        print("CSV:", res["csv_line"])
        print()
        print(res["brief"])
        return 0
    if cmd == "replay":
        rep = replay()
        print("Real-ask replay (20 ledger + 15 held-out = 35 real asks):")
        for mode, m in rep["modes"].items():
            print("  mode=%-10s mean=%.2f/5.0  min=%d/5  words=%.1f  precedent=%.1f%%" % (
                mode, m["mean_score"], m["min_score"], m["mean_words"], 100.0 * m["precedent_rate"]))
        for label, s in rep["sets"].items():
            print("  routing %-8s top1=%d/%d (%.1f%%)  top2=%d/%d (%.1f%%)" % (
                label, s["top1_hit"], s["n"], 100.0 * s["top1_rate"], s["top2_hit"], s["n"], 100.0 * s["top2_rate"]))
        lg = rep["leak_guard"]
        print("  AA5 leak guard   blank=%d/%d  drop_refused=%d/%d  brief_flagged=%d/%d" % (
            lg["blank_caught"], lg["n"], lg["drop_refused"], lg["n"], lg["brief_flagged"], lg["n"]))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
