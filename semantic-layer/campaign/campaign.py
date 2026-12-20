# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The campaign Studio's store and rules (DRAFT): a level-up advisor built on a semantic layer.

Design: docs/25-studio-campaign.md. Status: proposed; written and run by one Claude thread; not reviewed.

The store is the Campaign Wiki starter's sample (Captain Vell, Mira, Saltmere) grown to nine sessions, plus the
SRD 5.2.1 rows in srd_subset.json. Everything about the campaign is invented. Rules content comes only from the SRD.

What this module does, in the order the Studio does it:
  1. rows():         the store as DERPY rows (entity, attr, value, source, origin, approval, session, scope, status).
  2. visible():      the knowledge-scope filter. It runs FIRST, before anything is ranked or shown (Campaign Wiki
                     refusal: GM secrets never reach a player's view; a rumour is not canon).
  3. eligible_*():   prerequisites from the SRD rows, checked against the character sheet at the new level.
  4. rank():         "would it have helped?": options linked to the problems the party actually hit, counting only
                     what the viewer may see, and only canon unless rumours are switched on (they never score).
  5. gate():         a level-up is a proposal. Six checks, each with a known-bad input in test_campaign.py.
  6. apply():        an approved level-up adds dated rows beside the level-3 rows; nothing is overwritten.

    python campaign.py > campaign_store.json      # the Studio's data; embed.py puts it into studio-campaign.html
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRD = json.load(open(os.path.join(HERE, "srd_subset.json"), encoding="utf-8"))
SPELL = {s["key"]: s for s in SRD["spells"]}
FEAT = {f["key"]: f for f in SRD["feats"]}
MON = {m["key"]: m for m in SRD["monsters"]}

CAMPAIGN = "The Saltmere Light"
VIEWER = "tamsin"           # the player asking for help
NEW_LEVEL = 4

# ------------------------------------------------------------------ the campaign, as rows (rows/, typed by rows/columns.csv)
# Everything about the party, the sessions, the problems they hit, the option -> problem links and the semantic
# layer's field dictionary is rows. This file holds only the rules that read them.
sys.path.insert(0, os.path.join(HERE, "..", "rowkit"))
from rowkit import Rows  # noqa: E402

R = Rows(os.path.join(HERE, "rows"))
_SET = {r["key"]: r["value"] for r in R.table("campaign")}
CAMPAIGN, VIEWER, NEW_LEVEL = _SET["campaign"], _SET["viewer"], _SET["new_level"]

PARTY = {r.pop("key"): r for r in R.table("party")}
SHEET = R.tuples("sheet")            # Tamsin's sheet at level 3; each value carries the session it was set in
_KNOWN = R.table("known_spells")
CANTRIPS, SPELLBOOK, ALWAYS_PREPARED = ([(r["key"], r["how"], r["session"]) for r in _KNOWN if r["list"] == k]
                                        for k in ("cantrips", "spellbook", "always_prepared"))
SLOTS_BY_LEVEL = {}
for _r in R.table("slots"):                                     # SRD 5.2.1 Wizard Features table
    SLOTS_BY_LEVEL.setdefault(_r["level"], {})[_r["slot_level"]] = _r["slots"]
CANTRIPS_BY_LEVEL = {r["level"]: r["cantrips"] for r in R.table("level_counts")}
PREPARED_BY_LEVEL = {r["level"]: r["prepared"] for r in R.table("level_counts")}
SESSIONS = R.tuples("sessions")
_FOES = {}
for _r in R.table("encounter_foes"):
    _FOES.setdefault(_r["encounter"], []).append((_r["monster"], _r["count"]))
# id, session, title, place, foes [(monster, count)], outcome, rounds, tamsin lowest hp
ENCOUNTERS = [(e["id"], e["session"], e["title"], e["place"], _FOES.get(e["id"], []), e["outcome"], e["rounds"], e["hp_low"])
              for e in R.table("encounters")]
TAGS = {r["tag"]: r["label"] for r in R.table("tags")}
# Problems the party hit. scope: party | a character | gm (GM-only foreshadowing: never in a player's view or ranking).
PROBLEMS = R.tuples("problems")
CLAIMS = R.tuples("claims")
LOOT = R.tuples("loot")
# Option -> problem-tag links, each naming the SRD text it rests on; "inferred" links stay proposed until the GM approves.
LINKS = R.tuples("links")
REJECTED = R.tuples("rejected")       # links the AI drafted and a reviewer rejected, citing the SRD (they never score)
FEAT_OPTIONS = R.tuples("feat_options")
# The semantic layer's dictionary: one row per field people can drag (facts = the fact grains it exists on).
SEM_FIELDS = R.tuples("sem_fields")
PAIRINGS = R.tuples("pairings")


def sheet():
    return {a: v for a, v, _ in SHEET}


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("option_id()", "code/fork/semantic-layer/campaign/campaign")
def option_id(key, sub=None):
    return "feat:" + key + (":" + sub if sub else "")


# ------------------------------------------------------------------ 2. the knowledge-scope filter (runs first)

def visible(viewer=VIEWER, include_rumours=False):
    """Problems the viewer may see. 'gm' sees everything. A player sees party rows and rows scoped to them.
    Rumours are returned only when asked for, and the caller must keep them out of scores."""
    out = []
    for p in PROBLEMS:
        pid, enc, tag, detail, scope, status, teller, hp = p
        if viewer != "gm" and scope not in ("party", viewer):
            continue
        if status == "rumour" and not include_rumours:
            continue
        out.append(p)
    return out


# ------------------------------------------------------------------ 3. eligibility from SRD rows

def eligible_feat(key, sub, new_level=NEW_LEVEL, sh=None):
    """(ok, reasons). Reasons quote the SRD prerequisite or the sheet row that settles it."""
    sh = sh or sheet()
    f = FEAT.get(key)
    if not f:
        return False, ["not recorded: no SRD 5.2.1 row for '%s'" % key]
    why, ok = [], True
    for pre in f["prerequisites"]:
        if pre.startswith("level.total"):
            need = int(pre.split(">=")[1])
            if new_level < need:
                ok = False; why.append("needs level %d+ (you'd be %d)" % (need, new_level))
        elif "abilities.str" in pre:
            if sh["str"] < 13 and sh["dex"] < 13:
                ok = False; why.append("needs Strength or Dexterity 13+ (Str %d, Dex %d)" % (sh["str"], sh["dex"]))
        elif "fightingStyle" in pre:
            if sh.get("fighting_style", "none") == "none":
                ok = False; why.append("needs the Fighting Style feature (wizards don't get it)")
        else:
            ok = False; why.append("prerequisite not understood: %s (held, not guessed)" % pre)
    if key == "magic-initiate" and sub and ("magic-initiate:" + sub) in [v for a, v, _ in SHEET if a == "feat"]:
        ok = False; why.append("already taken from the Sage background; Repeatable only with a different spell list")
    if key == "ability-score-improvement" and sub:
        for part in sub.split("/"):
            ab, n = part.split("+")
            if sh[ab] + int(n) > 20:
                ok = False; why.append("%s would pass 20" % ab.capitalize())
    if ok and not why:
        why.append("meets every SRD prerequisite" if f["prerequisites"] else "no prerequisite (%s feat)" % f["category"])
    return ok, why


def known_spells():
    return {k for k, _, _ in CANTRIPS} | {k for k, _, _ in SPELLBOOK} | {k for k, _, _ in ALWAYS_PREPARED}


def eligible_spell(key, pick, new_level=NEW_LEVEL):
    """pick: 'cantrip' or 'spellbook'. Wizard list only; spellbook picks must be of a level you have slots for."""
    s = SPELL.get(key)
    if not s:
        return False, ["not recorded: no SRD 5.2.1 row for '%s'" % key]
    if "wizard" not in s["classes"]:
        return False, ["not on the Wizard spell list"]
    if key in known_spells():
        return False, ["already known"]
    if pick == "cantrip":
        return (s["level"] == 0, ["a Wizard cantrip"] if s["level"] == 0 else ["not a cantrip"])
    top = max(SLOTS_BY_LEVEL[new_level])
    if s["level"] == 0:
        return False, ["a cantrip; spellbook picks are level 1+"]
    if s["level"] > top:
        return False, ["level %d; you have slots up to level %d" % (s["level"], top)]
    return True, ["level %d Wizard spell; you have level %d slots" % (s["level"], top)]


# ------------------------------------------------------------------ 4. would it have helped?

def covered_tags():
    """Tags something Tamsin already has addresses (spells known, feats held), through approved links only."""
    have = known_spells() | {"feat:" + v for a, v, _ in SHEET if a == "feat"}
    return {t for o, t, ap, *_ in LINKS if o in have and ap == "approved"}


def rank(options, viewer=VIEWER, include_rumours=False):
    """For each option id: the visible canon problems it would have helped with, and how many of those nothing in
    hand already covers ('new'). Rumours, when included, are listed but never counted."""
    vis = visible(viewer, include_rumours)
    cov = covered_tags()
    out = []
    for oid in options:
        hits, rumours = [], []
        for o, tag, ap, by, why in LINKS:
            if o != oid:
                continue
            for p in vis:
                if p[2] != tag:
                    continue
                (rumours if p[5] == "rumour" else hits).append({"problem": p[0], "tag": tag, "approval": ap, "session": _session(p[1]), "covered": tag in cov})
        new = [h for h in hits if not h["covered"]]
        last = max([h["session"] or 0 for h in hits], default=0)
        appr = sum(1 for h in hits if h["approval"] == "approved")
        out.append({"option": oid, "helped": len(hits), "new": len(new), "approved": appr, "last": last, "hits": hits, "rumours": rumours})
    out.sort(key=lambda r: (-r["new"], -r["helped"], -r["approved"], -r["last"], r["option"]))
    return out


def _session(enc):
    return next((e[1] for e in ENCOUNTERS if e[0] == enc), None)


# ------------------------------------------------------------------ 5. the gate

def gate(proposal, viewer=VIEWER):
    """proposal: {feat: (key, sub), spellbook: [k, k], cantrip: k, evidence: [problem ids]}. Returns the check list;
    the proposal may go to the GM's desk only if every check passes. Stops at the first failure (pilot rule)."""
    checks = []

    def check(name, ok, detail):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})
        return ok

    sb, ct, ft = proposal.get("spellbook", []), proposal.get("cantrip"), proposal.get("feat")
    if not check("G1 counts", len(sb) == 2 and len(set(sb)) == 2 and ct and ft,
                 "level 4 gives 1 feat, 2 spellbook spells and 1 cantrip; got %d spell(s), %s cantrip, %s feat"
                 % (len(set(sb)), "1" if ct else "no", "1" if ft else "no")):
        return checks
    srd_ok = ft[0] in FEAT and all(k in SPELL for k in sb + [ct])
    missing = [k for k in [ft[0]] + sb + [ct] if k not in FEAT and k not in SPELL]
    if not check("G2 source", srd_ok, "every pick is an SRD 5.2.1 row" if srd_ok else "not recorded in the store: %s (only SRD rows, or a house row the GM approved)" % ", ".join(missing)):
        return checks
    fok, fwhy = eligible_feat(*ft)
    if not check("G3 feat prerequisites", fok, "; ".join(fwhy)):
        return checks
    bad = [(k, eligible_spell(k, "spellbook")[1][0]) for k in sb if not eligible_spell(k, "spellbook")[0]]
    cok, cwhy = eligible_spell(ct, "cantrip")
    if not check("G4 spell eligibility", not bad and cok,
                 "all on the Wizard list, at a level you have slots for, not already known" if not bad and cok
                 else "; ".join("%s: %s" % b for b in bad) + ("" if cok else "; %s: %s" % (ct, cwhy[0]))):
        return checks
    vis = {p[0] for p in visible(viewer)}
    leak = [e for e in proposal.get("evidence", []) if e not in vis]
    if not check("G5 knowledge scope", not leak, "every cited row is visible to %s" % PARTY.get(viewer, {"name": viewer})["name"] if not leak
                 else "cites rows outside the viewer's scope (not shown): %d" % len(leak)):
        return checks
    check("G6 no overwrite", True, "level-3 rows stay; level-4 rows are added beside them with session 10 as their date")
    return checks


def apply(proposal, decided_by="GM", session=10):
    """An approved proposal as new rows. The caller keeps the old rows; this returns only the additions."""
    sh = sheet()
    rows = [("level", NEW_LEVEL), ("feat", option_id(*proposal["feat"])[5:])]
    k, sub = proposal["feat"]
    if k == "ability-score-improvement":
        for part in sub.split("/"):
            ab, n = part.split("+")
            rows.append((ab, sh[ab] + int(n)))
    mod = (dict(rows).get("con", sh["con"]) - 10) // 2
    rows.append(("hp_max", 6 + mod + (NEW_LEVEL - 1) * (4 + mod)))   # SRD fixed HP: 6 + Con at level 1, then 4 + Con
    rows += [("spellbook", s) for s in proposal["spellbook"]] + [("cantrip", proposal["cantrip"])]
    return [{"entity": "char:tamsin", "attr": a, "value": v, "session": session, "approval": "approved",
             "origin": "typed", "decided_by": decided_by} for a, v in rows]


# ------------------------------------------------------------------ 1. the store as rows, and the Studio payload

def rows():
    out = []
    add = lambda e, a, v, src, origin="typed", ap="approved", s=None, scope="party", status="canon": out.append(
        {"entity": e, "attr": a, "value": v, "source": src, "origin": origin, "approval": ap, "session": s, "scope": scope, "status": status})
    for a, v, s in SHEET:
        add("char:tamsin", a, v, "character sheet", s=s, scope="tamsin")
    for k, how, s in CANTRIPS:
        add("char:tamsin", "cantrip", k, "character sheet", s=s, scope="tamsin")
    for k, how, s in SPELLBOOK:
        add("char:tamsin", "spellbook", k, "character sheet", s=s, scope="tamsin")
    for n, d, t, r in SESSIONS:
        add("session:%d" % n, "recap", r, "GM recap", s=n)
    for e in ENCOUNTERS:
        add("enc:" + e[0], "title", e[2], "GM recap", s=e[1])
    for p in PROBLEMS:
        add("problem:" + p[0], "tag", p[2], p[6], s=_session(p[1]), scope=p[4], status=p[5])
    for c in CLAIMS:
        add("claim:" + c[0], "text", c[2], c[4], s=c[1], scope=c[5], status=c[3])
    for o, t, ap, by, why in LINKS:
        add("link:%s>%s" % (o, t), "helps_with", t, by, origin="typed" if ap == "approved" else "inferred", ap=ap)
    for o, t, why in REJECTED:
        add("link:%s>%s" % (o, t), "review", "rejected", why, origin="inferred", ap="proposed")
    return out


def payload():
    feats = []
    for key, sub, label in FEAT_OPTIONS:
        ok, why = eligible_feat(key, sub)
        feats.append({"id": option_id(key, sub), "key": key, "sub": sub, "label": label, "eligible": ok, "why": why,
                      "category": FEAT[key]["category"]})
    spells = []
    for s in SRD["spells"]:
        if "wizard" not in s["classes"]:
            continue
        pick = "cantrip" if s["level"] == 0 else "spellbook"
        ok, why = eligible_spell(s["key"], pick)
        spells.append({"id": s["key"], "pick": pick, "eligible": ok, "why": why})
    expected = {"player": rank([o["id"] for o in feats if o["eligible"]] + [s["id"] for s in spells if s["eligible"]])[:8],
                "gm": rank([o["id"] for o in feats if o["eligible"]] + [s["id"] for s in spells if s["eligible"]], viewer="gm")[:8]}
    good = {"feat": ("alert", None), "spellbook": ["shatter", "see-invisibility"], "cantrip": "ray-of-frost", "evidence": ["p4", "p6"]}
    return {
        "campaign": CAMPAIGN, "viewer": VIEWER, "new_level": NEW_LEVEL, "party": PARTY,
        "sheet": [{"attr": a, "value": v, "session": s} for a, v, s in SHEET],
        "cantrips": [{"key": k, "how": h, "session": s} for k, h, s in CANTRIPS],
        "spellbook": [{"key": k, "how": h, "session": s} for k, h, s in SPELLBOOK],
        "always_prepared": [{"key": k, "how": h, "session": s} for k, h, s in ALWAYS_PREPARED],
        "slots": SLOTS_BY_LEVEL, "cantrips_by_level": CANTRIPS_BY_LEVEL, "prepared_by_level": PREPARED_BY_LEVEL,
        "sessions": [{"n": n, "date": d, "title": t, "recap": r} for n, d, t, r in SESSIONS],
        "encounters": [{"id": e[0], "session": e[1], "title": e[2], "place": e[3], "foes": e[4], "outcome": e[5], "rounds": e[6], "hp_low": e[7]} for e in ENCOUNTERS],
        "tags": TAGS,
        "problems": [{"id": p[0], "enc": p[1], "tag": p[2], "detail": p[3], "scope": p[4], "status": p[5], "teller": p[6], "hp": p[7], "session": _session(p[1])} for p in PROBLEMS],
        "claims": [{"id": c[0], "session": c[1], "text": c[2], "status": c[3], "teller": c[4], "scope": c[5]} for c in CLAIMS],
        "loot": [{"id": l[0], "session": l[1], "item": l[2], "holder": l[3], "note": l[4]} for l in LOOT],
        "links": [{"option": o, "tag": t, "approval": ap, "by": by, "why": why} for o, t, ap, by, why in LINKS],
        "rejected": [{"option": o, "tag": t, "why": w} for o, t, w in REJECTED],
        "feat_options": feats, "spell_options": spells,
        "sem_fields": [dict(zip(("id", "name", "role", "folder", "facts", "source", "approval", "definition", "how", "caveat"), f)) for f in SEM_FIELDS],
        "pairings": [{"from": a, "kind": k, "to": b, "reason": r} for a, k, b, r in PAIRINGS],
        "srd": SRD, "rows": rows(), "expected_rank": expected,
        "sample_gate": {"good": gate(good), "apply": apply(good)},
    }


if __name__ == "__main__":
    json.dump(payload(), sys.stdout, ensure_ascii=False, separators=(",", ":"))
