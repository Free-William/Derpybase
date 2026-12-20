# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Communities: each Self's roster, workflow, craft and companions, as rows, checked, and turned into a
switchboard batch our human can publish.

rows/roster.csv      who works in each community: local residents, cloud free agents, and what each is best at
rows/workflow.csv    each community's craft, step by step, with the check each step must pass and its known-bad case
rows/self.csv        the parts of each Self that lean into its specialty: rubric, house memory, and its bar
rows/companions.csv  the non-LLM companions. A companion with a module is that module, carried in its Self
rows/voices.csv      who speaks for each community on the link, and its model at each size of computer (voices.py)
rows/voice-duties.csv  when each voice takes part in the work (voices.py)

  python communities.py check            the rules below; exits 1 on any problem
  python communities.py space            each companion's size against its Self's space, and how it travels
  python communities.py batch OUT.csv    the switchboard rows for our human to publish (as will) on the bus
  python communities.py page OUT.html    the guild board
Standard library only.
"""
import argparse
import csv
import datetime as dt
import html
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ROWS = os.path.join(HERE, "rows")
COMMUNITIES = ("hearth", "kite", "lantern", "orchard", "workshop", "green")
RESIDENT_CAP = 80             # our human's ceiling (2026-12-05); companions have no cap but their Self's space
SELF_START, SELF_YEAR = 10 * 2 ** 20, 100 * 2 ** 20   # a Self's space grows like a member's store
JOINED = "2026-12-04"
MIN_MAKERS = 3                # distinct makers among a representative community's residents
SHIP_OK = {"Apache-2.0", "MIT", "Gemma terms", "Llama 3.3 Community", "Llama 3.2 Community", "Llama 3.1 Community",
           "Llama 2 Community",
           "CC-BY-SA-4.0", "MiniCPM Model License"}   # licences whose outputs may ship; anything else stays in play


def read(name, root=ROWS):
    with open(os.path.join(root, name), newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def load(root=ROWS):
    d = {n: read(n + ".csv", root) for n in ("roster", "workflow", "self", "companions", "palette", "custom-models")}
    d["voices"], d["duties"] = read("voices.csv", root), read("voice-duties.csv", root)
    d["rules"] = read("voice-rules.csv", root)
    d["homes"], d["profiles"] = read("homes.csv", root), read("profiles.csv", root)
    d["interpreting"], d["grid"] = read("interpreting.csv", root), read("voice-grid.csv", root)
    d["tellapart"] = read("tell-apart.csv", root)
    d["systems"], d["archetypes"] = read("game-systems.csv", root), read("archetypes.csv", root)
    return d


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("residents()", "code/fork/modules/switchboard/communities/communities")
def residents(d):
    return [r for r in d["roster"] if r["kind"] == "resident"]


BOX_MODELS = 59   # local models on BEAST today (team/ROSTER.md, "Local models ... (59)")
# A companion's module is named only in rows (companions.csv), never in this code: naming a module in code reads,
# to the core-line checker, as depending on it, and a Self carrying a companion doesn't depend on it (see README).


def newcomers(d):
    """Local models on the box that no community has hired: they stay newcomers, and count against the cap."""
    return BOX_MODELS - len({r["id"] for r in residents(d) if r["status"] in ("on-box", "resting")})


def doers(d, c, stage):
    """Who does a step: roster members with that stage, and companions (local, no tokens) with it."""
    return [r for r in d["roster"] if r["community"] == c and r["stage"] == stage] + \
        [dict(x, tier="local") for x in d["companions"] if x["community"] == c and x.get("stage") == stage]


def check(d):
    """Problems, as (rule, where, why)."""
    out = []
    seen = {}
    for r in d["roster"]:
        key = (r["community"], r["id"])
        if key in seen:
            out.append(("C1", r["id"], "listed twice in %s" % r["community"]))
        seen[key] = r
        if r["community"] not in COMMUNITIES:
            out.append(("C1", r["id"], "unknown community %r" % r["community"]))
    homes = {}
    for r in residents(d):
        if r["id"] in homes:
            out.append(("C1", r["id"], "a resident has one home, not %s and %s" % (homes[r["id"]], r["community"])))
        homes[r["id"]] = r["community"]
    total = len(homes) + newcomers(d)
    if total > RESIDENT_CAP:
        out.append(("C2", "village", "%d residents is over the cap of %d" % (total, RESIDENT_CAP)))
    for c in COMMUNITIES:
        mine = [r for r in residents(d) if r["community"] == c]
        makers = {r["maker"] for r in mine}
        if c != "green" and len(makers) < MIN_MAKERS:
            out.append(("C3", c, "residents come from %d makers; needs %d so no one maker's habit is the Self's"
                        % (len(makers), MIN_MAKERS)))
        stages = [w for w in d["workflow"] if w["community"] == c]
        for w in stages:
            leads = doers(d, c, w["stage"])
            if not leads:
                out.append(("C4", "%s/%s" % (c, w["stage"]), "no one does this step"))
            elif not any(r["tier"] in ("local", "local-first") for r in leads):
                out.append(("C5", "%s/%s" % (c, w["stage"]), "only premium agents do this step: local first"))
            if not w["check"].strip() or not w["known_bad"].strip():
                out.append(("C6", "%s/%s" % (c, w["stage"]), "every step has a check and a known-bad case"))
        selfs = {s["key"] for s in d["self"] if s["community"] == c}
        for need in ("rubric", "the-bar"):
            if need not in selfs:
                out.append(("C7", c, "the Self keeps no %s" % need))
    for r in d["roster"]:
        if r["kind"] == "resident":
            if r["lane"] == "ship" and r["licence"] not in SHIP_OK:
                out.append(("C8", r["id"], "licence %r doesn't let its output ship; mark it play" % r["licence"]))
            if r["lane"] not in ("ship", "play"):
                out.append(("C8", r["id"], "lane is ship or play"))
            if r["family"] != "open-models":
                out.append(("C9", r["id"], "a resident runs on the box: family open-models"))
        if r["change"] in ("new", "moved", "woken", "swapped") and not r["why"].strip():
            out.append(("C10", r["id"], "a change says why"))
    ids = {r["id"] for r in d["roster"]}
    for m in d["custom-models"]:
        for k in ("gap", "method", "data", "provenance", "bar", "explains_by"):
            if not m[k].strip():
                out.append(("C12", m["id"], "a custom model states its %s" % k))
        if m["base"] not in ids:
            out.append(("C12", m["id"], "its base %r isn't on the roster" % m["base"]))
        if not any(s["community"] == m["community"] and s["key"] == "the-bar" for s in d["self"]):
            out.append(("C12", m["id"], "its community has no bar to beat"))
    for comp in d["companions"]:
        if comp["module"] and not os.path.exists(os.path.join(ROOT, comp["module"], "module.csv")) \
                and not comp.get("manifest_in"):
            out.append(("C11", comp["id"], "%s has no module.csv" % comp["module"]))
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import voices   # C13 and C14: one voice per community, on the strongest computer, with a part in the work
    out += voices.check(d)
    import interpret   # C15: Hearth interprets for homes with no speaker; every home on every profile, with receipts
    out += interpret.check(d)
    for v in d["voices"]:
        if v["lane"] == "ship" and v["licence"] not in SHIP_OK:
            out.append(("C13", "%s/%s" % (v["community"], v["model"]),
                        "licence %r doesn't let its words ship" % v["licence"]))
    return out


def self_space(days=0):
    """A Self's space after this many days: 10 MB growing evenly to 100 MB over its first year."""
    return int(SELF_START + (SELF_YEAR - SELF_START) * min(1.0, days / 365.0))


def folder_bytes(path):
    total = 0
    for base, dirs, files in os.walk(path):
        dirs[:] = [x for x in dirs if x not in ("__pycache__", "node_modules", ".git")]
        total += sum(os.path.getsize(os.path.join(base, f)) for f in files)
    return total


def manifest(path):
    p = os.path.join(ROOT, path, "module.csv")
    if not os.path.exists(p):
        return None
    with open(p, newline="", encoding="utf-8") as fh:
        return {r["key"]: r["value"] for r in csv.DictReader(fh)}


def space(d, days=0):
    """How each companion travels when its Self is shared. A companion that's a pack and fits in the Self's
    space travels whole (its files ride along as the Self's software). An adapter travels as a recipe: its
    manifest goes, and the DERPYBase it lands in shows what it needs before installing (core line CM-3, CM-7).
    A pack too big for what's left of the space also travels as a recipe."""
    out = []
    for c in COMMUNITIES:
        left = self_space(days)
        for comp in [x for x in d["companions"] if x["community"] == c]:
            m = manifest(comp["module"]) if comp["module"] else None
            size = folder_bytes(os.path.join(ROOT, comp["module"])) if m else 0
            kind = (m or {}).get("kind", "built-in" if not comp["module"] else "not on this branch")
            if not comp["module"]:
                how = "lives in the Self already (world tool)"
            elif m is None:
                how = "manifest in %s: travels as a recipe until it lands" % (comp.get("manifest_in") or "review")
            elif kind == "adapter":
                how = "travels as a recipe: needs %s" % (m.get("needs") or "something outside")
            elif m.get("audience") == "team":
                how = "travels to other teams only (a workshop tool)"
            elif size <= left:
                how = "travels whole"
                left -= size
            else:
                how = "too big for what's left of the space: travels as a recipe"
            out.append({"community": c, "id": comp["id"], "name": comp["name"], "module": comp["module"],
                        "kind": kind, "bytes": size, "travels": how, "space_left": left})
    return out


def batch_rows(d, joined=JOINED):
    """Rows for one batch, written by our human (membership changes are our human's), in the switchboard's
    entity,attr,value,origin shape. Only attrs the switchboard pack already knows, so no pack change."""
    rows = []
    add = rows.append
    for r in residents(d):
        e = "member:" + r["id"]
        if r["change"] != "kept":
            for a, v in (("kind", "member"), ("name", r["name"]), ("family", "open-models"), ("writer", "no"),
                         ("box", "box:beast"), ("joined", joined)):
                add((e, a, v, "supplied"))
            add((e, "note", "%s %s: %s" % (r["change"], joined, r["why"]), "supplied"))
        add((e, "home", "community:" + r["community"], "supplied"))
        add((e, "role", "%s (%s, %s; step: %s)" % (r["role"], r["behind"], r["maker"], r["stage"]), "supplied"))
    for c in COMMUNITIES:
        h = "holding:%s/" % c
        e = h + "roster"
        rows += [(e, "kind", "holding", "supplied"), (e, "holder", "community:" + c, "supplied"),
                 (e, "holding_type", "data", "supplied"),
                 (e, "title", "Who works here, and what each is best at", "supplied"),
                 (e, "link", "modules/switchboard/communities/rows/roster.csv", "supplied"),
                 (e, "shared", "yes", "supplied")]
        for w in [x for x in d["workflow"] if x["community"] == c]:
            e = h + "step-%s-%s" % (w["step"], w["stage"])
            rows += [(e, "kind", "holding", "supplied"), (e, "holder", "community:" + c, "supplied"),
                     (e, "holding_type", "ritual", "supplied"),
                     (e, "title", "Step %s, %s: %s" % (w["step"], w["stage"], w["what"]), "supplied"),
                     (e, "description", "Check: %s. Must refuse: %s" % (w["check"], w["known_bad"]), "supplied"),
                     (e, "shared", "yes", "supplied")]
        for s in [x for x in d["self"] if x["community"] == c]:
            e = h + s["key"]
            rows += [(e, "kind", "holding", "supplied"), (e, "holder", "community:" + c, "supplied"),
                     (e, "holding_type", s["holding_type"], "supplied"), (e, "title", s["title"], "supplied"),
                     (e, "description", s["description"], "supplied"), (e, "shared", s["shared"], "supplied")]
        for comp in [x for x in d["companions"] if x["community"] == c and x["change"] != "kept"]:
            e = h + comp["id"]
            rows += [(e, "kind", "holding", "supplied"), (e, "holder", "community:" + c, "supplied"),
                     (e, "holding_type", "software" if comp["module"] else "tool", "supplied"),
                     (e, "title", "%s, the %s" % (comp["name"], comp["creature"]), "supplied"),
                     (e, "description", comp["what"], "supplied"), (e, "shared", "yes", "supplied")]
            if comp["module"]:
                add((e, "link", comp["module"] + "/module.csv", "supplied"))
    # The colour-blind-safe palette (rows/palette.csv; Swatch's first catch). The bus keeps the light-page colour.
    for p in d["palette"]:
        if p["light"] != p["was"]:
            add(("community:" + p["community"], "colour", p["light"], "supplied"))
    # Thimble moved from the Orchard to the Green: the old holding stays, marked so it doesn't travel twice.
    rows += [("holding:orchard/thimble", "shared", "no", "supplied"),
             ("holding:orchard/thimble", "description", "Moved to the Green on %s" % joined, "supplied")]
    return rows


CREST = {  # Skye's first finish-stage pieces: hand-drawn SVG in the house style (flat shapes, three values)
    "hearth": '<path d="M14 54h36v4H14z" fill="#7c2d12"/><path d="M18 54V30a14 14 0 0 1 28 0v24" fill="none" stroke="#7c2d12" stroke-width="4"/>'
              '<path d="M32 52c-8 0-10-7-6-13 1 4 3 5 4 5-2-6 2-11 6-14-1 5 2 7 4 10 2 4 1 12-8 12z" fill="#ea580c"/>'
              '<path d="M32 52c-4 0-5-3-3-6 1 2 2 2 3 2 0-3 1-5 3-6 0 3 2 4 2 6 0 2-1 4-5 4z" fill="#fed7aa"/>',
    "kite": '<path d="M32 8 48 28 32 46 16 28z" fill="#0ea5e9"/><path d="M32 8v38M16 28h32" stroke="#e0f2fe" stroke-width="2"/>'
            '<path d="M32 46c-3 4 3 6 0 9s3 5 0 8" fill="none" stroke="#0c4a6e" stroke-width="2"/>'
            '<path d="M29 52l-4-2 2 4zM35 58l4-2-2 4z" fill="#0c4a6e"/>',
    "lantern": '<path d="M26 10h12l-2 6h-8z" fill="#78350f"/><rect x="20" y="16" width="24" height="32" rx="6" fill="#78350f"/>'
               '<rect x="24" y="20" width="16" height="24" rx="4" fill="#fde68a"/><path d="M32 26c-3 3-3 8 0 10 3-2 3-7 0-10z" fill="#d97706"/>'
               '<path d="M22 48h20v4H22z" fill="#78350f"/><path d="M32 4v6" stroke="#78350f" stroke-width="3"/>',
    "orchard": '<path d="M32 18c-10-6-20 2-18 14 2 14 10 22 18 18 8 4 16-4 18-18 2-12-8-20-18-14z" fill="#e11d48"/>'
               '<path d="M32 18c0-5 1-8 4-11" fill="none" stroke="#4c0519" stroke-width="3"/><path d="M35 12c6-4 11-2 13 1-5 3-9 3-13-1z" fill="#16a34a"/>'
               '<path d="M22 28c0-4 3-6 6-6" fill="none" stroke="#ffe4e6" stroke-width="3" stroke-linecap="round"/>',
    "workshop": '<path d="M44 10a10 10 0 0 0-11 13L14 42a5 5 0 0 0 7 7l19-19a10 10 0 0 0 13-11l-6 6-6-2-2-6z" fill="#64748b"/>'
                '<circle cx="18" cy="45" r="2" fill="#e2e8f0"/><path d="M40 40l10 10" stroke="#1e293b" stroke-width="4" stroke-linecap="round"/>',
    "green": '<circle cx="24" cy="26" r="11" fill="none" stroke="#ca8a04" stroke-width="5"/><circle cx="40" cy="26" r="11" fill="none" stroke="#a16207" stroke-width="5"/>'
             '<circle cx="32" cy="40" r="11" fill="none" stroke="#eab308" stroke-width="5"/>',
}


def page_data(d):
    ss = {(x["community"], x["id"]): x for x in space(d)}
    pal = {p["community"]: p for p in d["palette"]}
    out = {"communities": [], "space": self_space(0)}
    for c in COMMUNITIES:
        out["communities"].append({
            "id": c, "crest": CREST[c], "light": pal[c]["light"], "dark": pal[c]["dark"],
            "roster": [r for r in d["roster"] if r["community"] == c],
            "workflow": [w for w in d["workflow"] if w["community"] == c],
            "self": [s for s in d["self"] if s["community"] == c],
            "companions": [dict(x, **ss[(c, x["id"])]) for x in d["companions"] if x["community"] == c]})
    return out


def write_page(d, out):
    sys.path.insert(0, os.path.join(ROOT, "semantic-layer", "ux", "pagekit"))
    import pagekit
    pagekit.write_data(os.path.join(HERE, "board.template.html"), out, page_data(d), separators=None, ensure_ascii=False)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    sp = sub.add_parser("space")
    sp.add_argument("--days", type=int, default=0)
    b = sub.add_parser("batch")
    b.add_argument("out")
    p = sub.add_parser("page")
    p.add_argument("out")
    a = ap.parse_args(argv)
    d = load()
    if a.cmd == "check":
        found = check(d)
        for f in found:
            print("%s %s: %s" % f)
        n = len({r["id"] for r in residents(d)})
        print("%d problems; %d residents hired into communities, %d newcomers: %d of %d"
              % (len(found), n, newcomers(d), n + newcomers(d), RESIDENT_CAP))
        return 1 if found else 0
    if a.cmd == "space":
        print(json.dumps(space(d, a.days), indent=1))
    if a.cmd == "batch":
        with open(a.out, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(("entity", "attr", "value", "origin"))
            w.writerows(batch_rows(d))
        print(a.out)
    if a.cmd == "page":
        print(write_page(d, a.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
