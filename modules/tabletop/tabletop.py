#!/usr/bin/env python3
"""Tabletop campaigns made of rows: checks and the in-world paper.

Everything a campaign knows lives in rows/*.csv. This file only does what
rows can't: evaluate the check rows, and draw a paper from its section rows.

  python modules/tabletop/tabletop.py check            run rows/checks.csv
  python modules/tabletop/tabletop.py build            write gazette.html
  python modules/tabletop/tabletop.py mutants          every planted break must be caught
"""
import csv
import hashlib
import html
import os
import re
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "semantic-layer", "ux", "pagekit"))
import pagekit  # noqa: E402  (JSON that is safe inside <script>)
ROWS = os.path.join(HERE, "rows")


def load(rows=ROWS):
    t = {}
    for name in sorted(os.listdir(rows)):
        if name.endswith(".csv"):
            with open(os.path.join(rows, name), newline="", encoding="utf-8") as f:
                t[name[:-4]] = list(csv.DictReader(f))
    return t


def _where(row, cond):
    if not cond:
        return True
    return all(row.get(k) == v for k, v in (c.split("=", 1) for c in cond.split("&")))


# --- checks: one small evaluator per kind; the checks themselves are rows ---

def _unique(t, c):
    n = Counter(r[c["column"]] for r in t[c["table"]])
    return [f"{k} appears {v} times" for k, v in sorted(n.items()) if v > 1]


def _ref(t, c):
    tab, col = c["target"].split(".")
    ok = {r[col] for r in t[tab]}
    return [f"{r[c['column']]!r} not in {c['target']}" for r in t[c["table"]] if r[c["column"]] not in ok]


def _required(t, c):
    out = []
    for r in t[c["table"]]:
        for col in c["column"].split("|"):
            if not (r.get(col) or "").strip():
                out.append(f"{col} empty in {next(iter(r.values()))}")
    return out


def _order(t, c):
    cols = c["column"].split("|")
    return [f"{r.get('campaign')} turn {r.get('turn')}: {' <= '.join(r[x] for x in cols)} is out of order"
            for r in t[c["table"]] if [r[x] for x in cols] != sorted(r[x] for x in cols)]


def _house_if_no_ref(t, c):
    return [f"{r.get('ruling')} has no rule reference and isn't labeled house"
            for r in t[c["table"]] if not r[c["column"]].strip() and r[c["target"]] != c["value"]]


def _min_count(t, c):
    rows = t[c["table"]]
    keys = sorted({r[c["column"]] for r in rows})
    n = Counter(r[c["column"]] for r in rows if _where(r, c["target"]))
    need = int(c["value"])
    return [f"{k} has {n[k]} (needs {need}{' ' + c['target'] if c['target'] else ''})" for k in keys if n[k] < need]


def _equals(t, c):
    return [f"{c['column']} is {r[c['column']]!r}, must be {c['value']!r}"
            for r in t[c["table"]] if _where(r, c["target"]) and r[c["column"]] != c["value"]]


def _same(t, c):
    tab, col = c["target"].split(".")
    key = c["value"]
    other = {r[key]: r[col] for r in t[tab]}
    return [f"{r[key]}: {r[c['column']]!r} printed in a {other.get(r[key])!r} section"
            for r in t[c["table"]] if other.get(r[key]) != r[c["column"]]]


def _fitd_build(t, c):
    rules = {r["rule"]: int(r["value"]) for r in t["build_rules"] if r["system"] == "fitd"}
    world = {r["character"]: r["world"] for r in t["characters"]}
    fitd = {w["world"] for w in t["worlds"] if w["system"] == "fitd"}
    by = defaultdict(list)
    for r in t[c["table"]]:
        if world.get(r["character"]) in fitd:
            by[r["character"]].append(r)
    out = []
    for ch, rows in sorted(by.items()):
        dots = [r for r in rows if r["stat"].startswith("action:")]
        rating = Counter()
        for r in dots:
            rating[r["stat"]] += int(r["value"])
        src = Counter()
        for r in dots:
            src[r["source"]] += int(r["value"])
        if src["playbook"] != rules["playbook_dots"]:
            out.append(f"{ch}: {src['playbook']} playbook dots, needs {rules['playbook_dots']}")
        added = sum(v for k, v in src.items() if k != "playbook")
        if added != rules["added_dots"]:
            out.append(f"{ch}: {added} added dots, needs {rules['added_dots']}")
        for a, v in sorted(rating.items()):
            if v > rules["max_rating_at_creation"]:
                out.append(f"{ch}: {a} at {v}, max {rules['max_rating_at_creation']} at creation")
        for need in ("heritage", "background"):
            if src[need] < rules[f"needs_{need}_dot"]:
                out.append(f"{ch}: no {need} dot")
        known = {r["action"] for r in t["actions"]}
        for a in rating:
            if a.split(":", 1)[1] not in known:
                out.append(f"{ch}: {a} is not an action")
    return out


# --- persona builds in Fate-family systems; the creation rules are build_rules rows ---

def _rules(t, system):
    return {r["rule"]: r["value"] for r in t["build_rules"] if r["system"] == system}


def _by_system(t, c):
    """Stats of every character whose world plays the check's target system."""
    sysof = {w["world"]: w["system"] for w in t["worlds"]}
    world = {r["character"]: r["world"] for r in t["characters"]}
    by = defaultdict(list)
    for r in t[c["table"]]:
        if sysof.get(world.get(r["character"])) == c["target"]:
            by[r["character"]].append(r)
    return by


def _aspects(rows):
    return [r for r in rows if r["stat"] == "aspect" or r["stat"].startswith("aspect:")]


def _fate_build(t, c):
    rules, out = _rules(t, c["target"]), []
    for ch, rows in sorted(_by_system(t, c).items()):
        got = Counter(int(r["value"]) for r in rows if r["stat"].startswith("skill:"))
        for n in (4, 3, 2, 1):
            if got[n] != int(rules[f"skills_at_{n}"]):
                out.append(f"{ch}: {got[n]} skills at +{n}, needs {rules[f'skills_at_{n}']}")
        if len(_aspects(rows)) != int(rules["aspects"]):
            out.append(f"{ch}: {len(_aspects(rows))} aspects, needs {rules['aspects']}")
        for need in ("aspect:high_concept", "aspect:trouble", "drawback", "collateral"):
            if not any(r["stat"] == need for r in rows):
                out.append(f"{ch}: no {need}")
        if sum(r["stat"] == "stunt" for r in rows) > int(rules["free_stunts_max"]):
            out.append(f"{ch}: more free stunts than {rules['free_stunts_max']}")
        if sum(r["stat"].startswith("power_part:") for r in rows) > int(rules["power_stunts_max"]):
            out.append(f"{ch}: power costs more than {rules['power_stunts_max']} bonus stunts")
        if sum(r["stat"] == "power" for r in rows) > int(rules["powers_max"]):
            out.append(f"{ch}: more than {rules['powers_max']} powers")
        if [r["value"] for r in rows if r["stat"] == "refresh"] != [rules["refresh"]]:
            out.append(f"{ch}: refresh is not {rules['refresh']}")
    return out


def _gm_build(t, c):
    rules, out = _rules(t, c["target"]), []
    want = sorted(int(v) for v in rules["approach_ratings"].split("|"))
    pairs = [p.split("~") for p in rules["approach_pairs"].split("|")]
    for ch, rows in sorted(_by_system(t, c).items()):
        appr = {r["stat"].split(":", 1)[1]: int(r["value"]) for r in rows if r["stat"].startswith("approach:")}
        if sorted(appr.values()) != want:
            out.append(f"{ch}: approaches {sorted(appr.values())}, needs {want}")
        mantle = {r["stat"].split(":", 1)[1]: r["value"] for r in rows if r["stat"].startswith("mantle:")}
        aspects = {r["value"] for r in _aspects(rows)}
        for a, b in pairs:
            asc = a if appr.get(a, 0) >= appr.get(b, 0) else b
            if asc not in mantle:
                out.append(f"{ch}: ascendant {asc} has no mantle aspect")
        for k, v in mantle.items():
            if v not in aspects:
                out.append(f"{ch}: mantle {k} names an aspect the god doesn't have")
        if len(set(mantle.values())) != len(mantle):
            out.append(f"{ch}: one aspect carries two mantles")
        if len(aspects) != int(rules["aspects"]):
            out.append(f"{ch}: {len(aspects)} aspects, needs {rules['aspects']}")
        for st in rules["stations"].split("|"):
            if not any(r["stat"] == f"station:{st}" for r in rows):
                out.append(f"{ch}: no {st} station")
        for need in ("boon", "geas"):
            if sum(r["stat"] == need for r in rows) != 1:
                out.append(f"{ch}: needs exactly one {need}")
        if sum(r["stat"] == "stunt" for r in rows) != int(rules["free_stunts"]):
            out.append(f"{ch}: needs {rules['free_stunts']} stunts")
    return out


def robo_skills(t, ch, rows):
    """Final skill ratings for an Atomic Robo build: mode ratings, reinforcement, then improvements."""
    modes = {(m["mode"]): m for m in t["modes"] if m["system"] == "atomic-robo" and m["owner"] in ("", ch)}
    sciences = [r["stat"].split(":", 1)[1] for r in rows if r["stat"].startswith("science:")]
    rating, home, seen = {}, {}, Counter()
    for r in sorted((r for r in rows if r["stat"].startswith("mode:")), key=lambda r: -int(r["value"])):
        m = r["stat"].split(":", 1)[1]
        for s in modes[m]["skills"].split("|"):
            for sk in (sciences if s == "+science" else [s]):
                seen[sk] += 1
                if sk not in home:
                    home[sk], rating[sk] = int(r["value"]), int(r["value"])
    steps = {sk: min(seen[sk] - 1, 2) for sk in rating}
    return home, steps


def robo_final(t, ch, rows):
    home, steps = robo_skills(t, ch, rows)
    for x in rows:
        sk = x["stat"][8:]
        if x["stat"].startswith("improve:") and sk in steps:
            steps[sk] += 2 if x["value"] == "specialize-from-trained" else 1
    return {sk: home[sk] + min(steps[sk], 2) for sk in home}


def _modes_build(t, c):
    rules, out = _rules(t, c["target"]), []
    for ch, rows in sorted(_by_system(t, c).items()):
        ratings = sorted(int(r["value"]) for r in rows if r["stat"].startswith("mode:"))
        want = sorted(int(v) for v in rules["mode_ratings"].split("|"))
        if ratings != want:
            out.append(f"{ch}: modes {ratings}, needs {want}")
            continue
        try:
            home, steps = robo_skills(t, ch, rows)
        except KeyError as e:
            out.append(f"{ch}: mode {e} has no modes row")
            continue
        spent = 0
        for r in (r for r in rows if r["stat"].startswith("improve:")):
            sk = r["stat"].split(":", 1)[1]
            if sk not in home:
                out.append(f"{ch}: improves {sk}, which none of its modes has")
                continue
            start = {"focus": 0, "specialize": 1, "specialize-from-trained": 0}[r["value"]]
            if steps[sk] != start:
                out.append(f"{ch}: {r['value']} on {sk}, which is {('trained', 'focused', 'specialized')[min(steps[sk], 2)]}")
            spent += int(rules[f"cost:{r['value']}"])
            steps[sk] += 2 if r["value"] == "specialize-from-trained" else 1
        if spent != int(rules["improvement_points"]):
            out.append(f"{ch}: spends {spent} improvement points, needs {rules['improvement_points']}")
        for sk, n in sorted(steps.items()):
            if n > int(rules["max_steps_above_mode"]):
                out.append(f"{ch}: {sk} is {n} steps above its mode")
    return out


def signature(t, ch, rows, system):
    """What makes a build itself: its top skill, top actions or ascendant set."""
    if system == "fitd":
        r = Counter()
        for x in rows:
            if x["stat"].startswith("action:"):
                r[x["stat"][7:]] += int(x["value"])
        return "|".join(sorted(a for a, v in r.items() if v == max(r.values())))
    if system == "gods-monsters":
        return "|".join(sorted(x["stat"][7:] for x in rows if x["stat"].startswith("mantle:")))
    if system == "atomic-robo":
        final = robo_final(t, ch, rows)
        top = max(final.values())
        return "|".join(sorted(sk for sk, v in final.items() if v == top))
    skills = {x["stat"][6:]: int(x["value"]) for x in rows if x["stat"].startswith("skill:")}
    return max(skills, key=skills.get) if skills else ""


def _distinct(t, c):
    sysof = {w["world"]: w["system"] for w in t["worlds"]}
    stats = defaultdict(list)
    for r in t["character_stats"]:
        stats[r["character"]].append(r)
    groups = defaultdict(lambda: defaultdict(list))
    for ch in t["characters"]:
        if ch["role"] == "persona-pc":
            sig = signature(t, ch["character"], stats[ch["character"]], sysof[ch["world"]])
            groups[ch[c["column"]]][sig].append(ch["character"])
    return [f"{camp}: {' and '.join(chs)} share the signature {sig!r}"
            for camp, sigs in sorted(groups.items()) for sig, chs in sorted(sigs.items()) if len(chs) > 1]


TITLES = {"dr", "dr.", "prof", "prof.", "sgt", "sgt.", "mr", "mr.", "mrs", "mrs.", "ms", "ms.", "the", "of", "our", "lady", "old", "judge", "constable", "sergeant", "professor", "mlle", "mlle."}


def _name_parts(name):
    words = [w.strip("'\"(),").lower() for w in name.split()]
    words = [w for w in words if w and w not in TITLES]
    return (words[0], words[-1]) if len(words) > 1 else (words[0], "") if words else ("", "")


def _name_clash(t, c):
    names = [(r["character"], r["name"]) for r in t["characters"]]
    for src in t.get("name_sources", []):
        path = os.path.join(HERE, "rows", src["path"])
        if os.path.exists(path):
            with open(path, newline="", encoding="utf-8") as f:
                names += [("agent:" + r[src["column"]], r[src["column"]]) for r in csv.DictReader(f)]
    mine = [(k, n) for k, n in names if not k.startswith("agent:") and
            any(ch["character"] == k and ch["role"] == "persona-pc" for ch in t["characters"])]
    out = []
    for k, n in mine:
        f1, l1 = _name_parts(n)
        for k2, n2 in names:
            if k2 == k:
                continue
            f2, l2 = _name_parts(n2)
            if f1 and f1 == f2:
                out.append(f"{k}: first name {f1!r} also on {n2!r}")
            elif l1 and l2 and l1[:4] == l2[:4]:
                out.append(f"{k}: surname {l1!r} sounds like {n2!r}")
    return sorted(set(out))


KINDS = {"unique": _unique, "ref": _ref, "required": _required, "order": _order, "house_if_no_ref": _house_if_no_ref,
         "min_count": _min_count, "equals": _equals, "same": _same, "fitd_build": _fitd_build,
         "fate_build": _fate_build, "gm_build": _gm_build, "modes_build": _modes_build, "distinct": _distinct,
         "name_clash": _name_clash}


def check(t):
    """Return {check id: [problems]} for every check row."""
    return {c["check"]: KINDS[c["kind"]](t, c) for c in t["checks"]}


# --- the paper ---

def _hash(*parts):
    return int(hashlib.sha256("|".join(parts).encode()).hexdigest()[:8], 16)


def _names(t):
    base = {r["character"]: r["name"] for r in t["characters"]}
    themes = {}
    for th in sorted(t["themes"], key=lambda r: r["theme"]):
        names = dict(base)
        flav = {}
        for r in sorted(t["theme_names"], key=lambda r: (r["theme"], r["character"])):
            if r["theme"] == th["theme"]:
                names[r["character"]] = r["name"]
                flav[r["character"]] = r["flavor"]
        themes[th["theme"]] = {"title": th["title"], "flavor": th["flavor"], "names": names, "about": flav}
    return base, themes


def _text(s, base):
    """Escape text; {character} tokens become live, re-themable names."""
    out = html.escape(s)
    return re.sub(r"\{([a-z0-9-]+)\}",
                  lambda m: f'<span class="ch" data-ch="{m.group(1)}">{html.escape(base.get(m.group(1), m.group(1)))}</span>',
                  out)


def _ch(cid, base):
    return f'<span class="ch" data-ch="{cid}">{html.escape(base.get(cid, cid))}</span>'


def _doodle(t, art):
    style = {r["style"]: r for r in t["art_styles"]}[art["style"]]
    j = int(style["jitter"])
    paths = []
    for s in sorted((r for r in t["art_strokes"] if r["art"] == art["art"]), key=lambda r: int(r["n"])):
        pts = []
        for i, p in enumerate(s["points"].split()):
            x, y = (int(v) for v in p.split(","))
            h = _hash(art["art"], s["n"], str(i))
            pts.append(f"{x + h % (2 * j + 1) - j},{y + (h >> 8) % (2 * j + 1) - j}")
        paths.append(f'<polyline points="{" ".join(pts)}" stroke="{html.escape(s["color"])}" '
                     f'stroke-width="{int(s["width"])}"/>')
    return (f'<svg viewBox="0 0 250 220" role="img" aria-label="{html.escape(art["alt"])}" class="doodle">'
            f'<g fill="none" stroke-linecap="round" stroke-linejoin="round" filter="url(#wax)">{"".join(paths)}</g></svg>')


def _bar(rows, meta):
    rows = sorted(rows, key=lambda r: int(r["x"]))
    top = max(int(r["y"]) for r in rows)
    w, h, pad = 360, 170, 26
    bw = (w - pad) / len(rows)
    out = []
    for i, r in enumerate(rows):
        bh = (h - 40) * int(r["y"]) / top
        x = pad + i * bw + 6
        out.append(f'<g class="mark" tabindex="0"><title>{html.escape(r["label"])}: {r["y"]} {html.escape(r["unit"])}</title>'
                   f'<rect x="{x:.1f}" y="{h - 22 - bh:.1f}" width="{bw - 12:.1f}" height="{bh:.1f}" rx="3"/>'
                   f'<text x="{x + (bw - 12) / 2:.1f}" y="{h - 26 - bh:.1f}" class="v">{r["y"]}</text>'
                   f'<text x="{x + (bw - 12) / 2:.1f}" y="{h - 6}" class="l">{html.escape(r["label"])}</text></g>')
    return f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{html.escape(meta["title"])}" class="chart">{"".join(out)}</svg>'


def _line(rows, meta):
    rows = sorted(rows, key=lambda r: int(r["x"]))
    top = max(int(r["y"]) for r in rows)
    w, h, pad = 360, 170, 26
    step = (w - 2 * pad) / (len(rows) - 1)
    pts = [(pad + i * step, h - 26 - (h - 50) * int(r["y"]) / top) for i, r in enumerate(rows)]
    path = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    dots = "".join(f'<g class="mark" tabindex="0"><title>{html.escape(r["label"])}: {r["y"]} {html.escape(r["unit"])}</title>'
                   f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5"/></g>' for (x, y), r in zip(pts, rows))
    ends = (f'<text x="{pad}" y="{h - 6}" class="l">{html.escape(rows[0]["label"])}</text>'
            f'<text x="{w - pad}" y="{h - 6}" class="l" text-anchor="end">{html.escape(rows[-1]["label"])}</text>')
    return (f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{html.escape(meta["title"])}" class="chart">'
            f'<polyline points="{path}" class="line"/>{dots}{ends}</svg>')


def _table(rows):
    body = "".join(f"<tr><td>{html.escape(r['label'])}</td><td>{r['y']}</td></tr>" for r in sorted(rows, key=lambda r: int(r["x"])))
    return f'<details><summary>The numbers</summary><table><tbody>{body}</tbody></table><p class="prov">{html.escape(rows[0]["provenance"])}</p></details>'


def section_html(t, paper, s, base):
    kind = s["kind"]
    camp = paper["campaign"]
    if kind == "claims":
        cards = []
        claims = sorted((c for c in t["claims"] if c["campaign"] == camp), key=lambda c: c["claim"])
        for c in claims:
            pts = sorted((p for p in t["claim_points"] if p["claim"] == c["claim"]), key=lambda p: int(p["n"]))
            case = "".join(f"<li>{_text(p['point'], base)}</li>" for p in pts if p["side"] == "case")
            weak = "".join(f"<li>{_text(p['point'], base)}</li>" for p in pts if p["side"] == "weakness")
            cards.append(f'<article class="card claim"><p class="no">{html.escape(c["claim"])} · {html.escape(c["kind"])}</p>'
                         f'<h3>{html.escape(c["title"])}</h3><p class="by">Filed by {_ch(c["filer"], base)}, {html.escape(c["filed"])}</p>'
                         f'<h4>The case</h4><ul>{case}</ul><h4>Admitted weakness</h4><ul>{weak}</ul></article>')
        return f'<div class="pair">{"".join(cards)}</div>'
    if kind == "ruling":
        crit = sorted((c for c in t["criteria"]), key=lambda c: int(c["n"]))
        lis = "".join(f"<li>{html.escape(c['criterion'])}</li>" for c in crit)
        return (f'<article class="card ruling"><div class="stamp" aria-hidden="true">PENDING</div>'
                f'<p>The Clerk rules when turn 1 results post. The Clerk will weigh:</p><ol>{lis}</ol></article>')
    if kind == "box_score":
        meta = {r["series"]: r for r in t["series_meta"]}
        out = []
        for sid in sorted({r["series"] for r in t["series"] if r["paper"] == paper["paper"]}):
            rows = [r for r in t["series"] if r["series"] == sid and r["paper"] == paper["paper"]]
            m = meta[sid]
            chart = _bar(rows, m) if m["chart"] == "bar" else _line(rows, m)
            out.append(f'<article class="card"><h3>{html.escape(m["title"])}</h3>{chart}'
                       f'<p class="note">{html.escape(m["note"])}</p>{_table(rows)}</article>')
        return f'<div class="pair">{"".join(out)}</div>'
    if kind == "art":
        out = []
        for a in sorted((a for a in t["art"] if a["paper"] == paper["paper"]), key=lambda a: a["art"]):
            out.append(f'<figure class="card art">{_doodle(t, a)}<figcaption><b>{html.escape(a["caption"])}</b> '
                       f'<span class="credit">Idea {html.escape(a["idea_by"])} · directed {html.escape(a["directed_by"])} · '
                       f'rendered {html.escape(a["rendered_by"])}{" · AI-made" if a["ai_made"] == "yes" else ""} · '
                       f'Derpy Doodles, {html.escape(a["style"])}</span></figcaption></figure>')
        return "".join(out)
    if kind == "column":
        out = []
        for i in sorted((i for i in t["items"] if i["paper"] == paper["paper"] and i["section"] == s["section"]), key=lambda i: i["title"]):
            out.append(f'<article class="card column"><h3>{html.escape(i["title"])}</h3><p>{_text(i["text"], base)}</p>'
                       f'<p class="by">— {html.escape(i["author"])}, world owner</p></article>')
        return "".join(out)
    if kind == "journal":
        out = []
        for p in sorted((p for p in t["plans"] if p["campaign"] == camp), key=lambda p: (p["turn"], p["character"], p["kind"])):
            out.append(f'<article class="card"><p class="no">Turn {html.escape(p["turn"])} · {html.escape(p["kind"])}</p>'
                       f'<p>{_text(p["text"], base)}</p><p class="by">— {_ch(p["character"], base)} '
                       f'(played by {html.escape(p["player"])})</p></article>')
        return "".join(out) or '<p class="note">No journals yet. Late ones run next issue.</p>'
    if kind == "rulings":
        rows = sorted((r for r in t["rulings"] if r["campaign"] == camp), key=lambda r: r["ruling"])
        lis = "".join(f'<li><b>{html.escape(r["question"])}</b> {html.escape(r["ruling_text"])} '
                      f'<span class="tag">{"house rule" if r["house"] == "yes" else html.escape(r["rule_ref"])}</span></li>' for r in rows)
        return f'<ul class="rules">{lis}</ul>'
    raise ValueError(kind)


CSS = """
:root{--ink:#1d1b16;--paper:#f6f1e3;--card:#fffdf6;--line:#d9cfb5;--accent:#b5541c;--sun:#e0a800;--rain:#2f6db3;--muted:#5d574a}
@media (prefers-color-scheme:dark){:root{--ink:#efe9da;--paper:#1c1a16;--card:#26231d;--line:#4a4436;--accent:#f08a4b;--sun:#f2c230;--rain:#7fb0ee;--muted:#b9b09b}}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.5 Georgia,'Iowan Old Style',serif}
header{text-align:center;padding:28px 16px 8px;border-bottom:3px double var(--ink)}
h1{font-size:clamp(26px,5vw,44px);margin:0;letter-spacing:.5px}.motto{font-style:italic;color:var(--muted);margin:4px 0}
.bar{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;align-items:center;padding:10px;border-bottom:1px solid var(--line);font-family:system-ui,sans-serif;font-size:14px}
button{font:inherit;border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:999px;padding:6px 14px;cursor:pointer;transition:transform .12s ease-out,box-shadow .12s}
button:hover{transform:translateY(-1px);box-shadow:0 2px 0 var(--line)}button:active{transform:translateY(1px);box-shadow:none}
button[aria-pressed=true]{background:var(--ink);color:var(--paper)}
:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
main{max-width:1100px;margin:0 auto;padding:16px;display:grid;gap:22px}
section>h2{font-size:15px;text-transform:uppercase;letter-spacing:2px;border-bottom:1px solid var(--ink);margin:0 0 10px;font-family:system-ui,sans-serif}
.sec-note{color:var(--muted);font-size:13px;margin:-6px 0 10px;font-family:system-ui,sans-serif}
.pair{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px;transition:transform .15s ease-out,box-shadow .15s;position:relative}
.card:hover{transform:translateY(-2px);box-shadow:0 6px 18px rgba(0,0,0,.08)}
.no{font-family:ui-monospace,monospace;font-size:12px;color:var(--muted);margin:0}h3{margin:4px 0 6px}h4{margin:10px 0 2px;font-size:14px}
.by{color:var(--muted);font-size:14px}.note,.prov{color:var(--muted);font-size:13px}
.ch{border-bottom:1px dotted var(--accent);transition:background .3s}.ch.flash{background:color-mix(in srgb,var(--sun) 35%,transparent)}
.chart{width:100%;height:auto}.chart rect{fill:var(--rain);transition:opacity .15s}.chart .mark:hover rect,.chart .mark:focus rect{opacity:.7}
.chart .line{fill:none;stroke:var(--sun);stroke-width:3}.chart circle{fill:var(--sun);stroke:var(--card);stroke-width:2;transition:r .15s}
.chart .mark:hover circle,.chart .mark:focus circle{r:7}
.chart text{fill:var(--ink);font:11px system-ui,sans-serif;text-anchor:middle}.chart .l{fill:var(--muted)}
.ruling .stamp{position:absolute;right:14px;top:10px;border:3px solid var(--accent);color:var(--accent);font:700 16px system-ui,sans-serif;padding:2px 8px;transform:rotate(-8deg);border-radius:4px;animation:stamp .5s cubic-bezier(.2,1.6,.4,1) both}
@keyframes stamp{from{transform:rotate(-8deg) scale(2.2);opacity:0}to{transform:rotate(-8deg) scale(1);opacity:1}}
.doodle{width:min(320px,100%);background:#fffef8;border-radius:6px}.art{display:flex;gap:16px;align-items:center;flex-wrap:wrap}
.credit{display:block;color:var(--muted);font-size:13px}.tag{font:12px system-ui,sans-serif;background:var(--paper);border:1px solid var(--line);border-radius:999px;padding:0 8px}
.rules li{margin:6px 0}table{border-collapse:collapse;font-size:13px}td{padding:2px 10px;border-bottom:1px solid var(--line)}
footer{max-width:1100px;margin:0 auto;padding:16px;color:var(--muted);font-size:12px;font-family:system-ui,sans-serif}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
"""

JS = """
const T=JSON.parse(document.getElementById('themes').textContent);
const KEY='tabletop-sound',bar=document.getElementById('themebar'),about=document.getElementById('about'),snd=document.getElementById('sound');
let on=localStorage.getItem(KEY)==='on';const still=matchMedia('(prefers-reduced-motion: reduce)').matches;
function paint(){snd.setAttribute('aria-pressed',on);snd.textContent=on?'Sound on':'Sound off'}
function thunk(){if(!on)return;const a=new (window.AudioContext||window.webkitAudioContext)(),o=a.createOscillator(),g=a.createGain();
o.type='triangle';o.frequency.setValueAtTime(180,a.currentTime);o.frequency.exponentialRampToValueAtTime(70,a.currentTime+.12);
g.gain.setValueAtTime(.18,a.currentTime);g.gain.exponentialRampToValueAtTime(.001,a.currentTime+.16);o.connect(g).connect(a.destination);o.start();o.stop(a.currentTime+.17)}
function use(id){const th=T[id];document.querySelectorAll('.ch').forEach(e=>{const n=th.names[e.dataset.ch];if(n&&e.textContent!==n){e.textContent=n;
 e.title=th.about[e.dataset.ch]||'';if(!still){e.classList.add('flash');setTimeout(()=>e.classList.remove('flash'),400)}}});
 bar.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.t===id));about.textContent=th.flavor;thunk()}
Object.keys(T).forEach(id=>{const b=document.createElement('button');b.dataset.t=id;b.textContent=T[id].title;b.onclick=()=>use(id);bar.appendChild(b)});
snd.onclick=()=>{on=!on;localStorage.setItem(KEY,on?'on':'off');paint();thunk()};paint();
bar.querySelector('[data-t=default]').setAttribute('aria-pressed','true');about.textContent=T['default'].flavor;
"""


def build(t, paper_id="gazette"):
    paper = {p["paper"]: p for p in t["papers"]}[paper_id]
    world = {w["world"]: w for w in t["worlds"]}[paper["world"]]
    system = {s["system"]: s for s in t["systems"]}[world["system"]]
    crew = [c for c in t["crews"] if c["campaign"] == paper["campaign"]]
    base, themes = _names(t)
    parts = []
    for s in sorted((s for s in t["sections"] if s["paper"] == paper_id), key=lambda s: int(s["order"])):
        note = f'<p class="sec-note">{html.escape(s["note"])}</p>' if s["note"] else ""
        parts.append(f'<section id="{s["section"]}"><h2>{html.escape(s["title"])}</h2>{note}{section_html(t, paper, s, base)}</section>')
    premise = f'<p class="motto">{html.escape(crew[0]["premise"])}</p>' if crew else ""
    data = pagekit.js(themes, sort_keys=True, ensure_ascii=False)
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(paper['masthead'])} · issue {html.escape(paper['issue'])}</title><style>{CSS}</style></head><body>
<svg width="0" height="0" style="position:absolute"><filter id="wax"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="1" seed="3"/><feDisplacementMap in="SourceGraphic" scale="2.5"/></filter></svg>
<header><p class="no">{html.escape(world['title'])} · issue {html.escape(paper['issue'])} · {html.escape(paper['dated'])}</p>
<h1>{html.escape(paper['masthead'])}</h1><p class="motto">{html.escape(paper['motto'])}</p>{premise}</header>
<nav class="bar" aria-label="Cast theme"><span>Cast:</span><span id="themebar"></span><button id="sound" aria-pressed="false">Sound off</button></nav>
<p class="sec-note" id="about" style="text-align:center"></p>
<main>{''.join(parts)}</main>
<footer>Drawn from modules/tabletop/rows; change the rows, not this page. Every number in this world is invented for play.
{html.escape(system['notice'])}</footer>
<script type="application/json" id="themes">{data}</script><script>{JS}</script></body></html>
"""


def mutants(rows=ROWS):
    """Plant each break from rows/mutants.csv; return the ones no check caught."""
    escaped = []
    for m in load(rows)["mutants"]:
        t = load(rows)
        hit = [r for r in t[m["table"]] if _where(r, m["match"])]
        assert hit, f"mutant {m['mutant']} matches nothing"
        for r in hit:
            r[m["column"]] = m["value"]
        if not check(t).get(m["caught_by"]):
            escaped.append(m["mutant"])
    return escaped


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "check"
    t = load()
    if cmd == "check":
        bad = {k: v for k, v in check(t).items() if v}
        for k, v in bad.items():
            for p in v:
                print(f"{k}: {p}")
        print(f"{len(t['checks']) - len(bad)}/{len(t['checks'])} checks clean")
        return 1 if bad else 0
    if cmd == "build":
        with open(os.path.join(HERE, "gazette.html"), "w", encoding="utf-8") as f:
            f.write(build(t))
        print("wrote gazette.html")
        return 0
    if cmd == "mutants":
        esc = mutants()
        print(f"{len(t['mutants']) - len(esc)}/{len(t['mutants'])} planted breaks caught" + (f"; escaped: {esc}" if esc else ""))
        return 1 if esc else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
