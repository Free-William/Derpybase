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
import math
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


def _owner_final_call(t, c):
    c_tab, c_col = c["target"].split(".")
    w_tab, w_col = c["value"].split(".")
    camp_world = {r["campaign"]: r[c_col] for r in t[c_tab]}
    world_owner = {r["world"]: r[w_col] for r in t[w_tab]}
    out = []
    for r in t[c["table"]]:
        w = camp_world.get(r["campaign"], "")
        want = world_owner.get(w, "")
        got = (r.get(c["column"]) or "").strip()
        if got != want:
            out.append(f"{r.get('ruling')}: ruled by {got!r}, but world {w!r} is owned by {want!r}")
    return out


def _clock_bounds(t, c):
    f_col, s_col = c["column"].split("|")
    allowed = {int(v) for v in c["value"].split("|")}
    out = []
    for r in t.get(c["table"], []):
        try:
            filled, segs = int(r[f_col]), int(r[s_col])
        except ValueError:
            out.append(f"{r.get('clock')}: non-integer clock bounds")
            continue
        if segs not in allowed or not (0 <= filled <= segs):
            out.append(f"{r.get('clock')}: {filled}/{segs} out of bounds (segments in {sorted(allowed)})")
    return out


def _docket_and_hooks(t, c):
    r_tab, r_col = c["target"].split(".")
    rulings_by_key = {(r["campaign"], r[r_col]): r for r in t[r_tab]}
    allowed = set(c["value"].split("|"))
    out = []
    for r in t.get(c["table"], []):
        dk_id = r.get("docket", "")
        ek = (r.get("entry_kind") or "").strip()
        mk = (r.get("maker") or "").strip()
        fb = (r.get("filed_by") or "").strip()
        if ek not in {"example", "live"}:
            out.append(f"{dk_id}: entry_kind {ek!r} must be 'example' or 'live'")
        if not mk:
            out.append(f"{dk_id}: maker is required")
        if ek == "example" and fb:
            out.append(f"{dk_id}: example motion must leave filed_by blank so real seats stay open (got {fb!r})")
        elif ek == "live" and not fb:
            out.append(f"{dk_id}: live motion must name filed_by")
        st = r.get(c["column"], "")
        ref = (r.get("owner_ruling") or "").strip()
        if st not in allowed:
            out.append(f"{dk_id}: status {st!r} must be one of {sorted(allowed)}")
        elif st == "docketed" and ref:
            out.append(f"{dk_id}: docketed motion cannot pre-fill owner_ruling {ref!r}")
        elif st == "ruled":
            linked = rulings_by_key.get((r.get("campaign", ""), ref))
            if not linked:
                out.append(f"{dk_id}: ruled motion cites unknown owner ruling {ref!r}")
            elif (linked.get("answers_docket") or "").strip() != dk_id:
                out.append(f"{dk_id}: ruled motion cites {ref!r}, which does not answer docket {dk_id!r} (answers_docket={linked.get('answers_docket', '')!r})")
    claims = {r["claim"] for r in t.get("claims", [])}
    clocks = {r["clock"] for r in t.get("clocks", [])}
    chars = {r["character"] for r in t.get("characters", [])}
    for h in t.get("hooks", []):
        if h.get("cite_claim") not in claims:
            out.append(f"{h.get('hook')}: cites unknown claim {h.get('cite_claim')!r}")
        if h.get("cite_clock") not in clocks:
            out.append(f"{h.get('hook')}: cites unknown clock {h.get('cite_clock')!r}")
        if h.get("lead_character") not in chars:
            out.append(f"{h.get('hook')}: cites unknown character {h.get('lead_character')!r}")
    return out


def _example_seat_boundary(t, c):
    allowed = set(c["value"].split("|"))
    p_col = c["target"]
    out = []
    for r in t.get(c["table"], []):
        tag = f"{r.get('campaign')}:T{r.get('turn')}:{r.get('character')}:{r.get('kind')}"
        st = (r.get(c["column"]) or "").strip()
        mk = (r.get("maker") or "").strip()
        pl = (r.get(p_col) or "").strip()
        if st not in allowed:
            out.append(f"{tag}: status {st!r} must be one of {sorted(allowed)}")
        if not mk:
            out.append(f"{tag}: maker is required")
        if st == "example" and pl:
            out.append(f"{tag}: example entry must leave {p_col} blank so real seats stay open (got {pl!r})")
        elif st == "live" and not pl:
            out.append(f"{tag}: live entry must name its signed {p_col}")
    return out


KINDS = {"unique": _unique, "ref": _ref, "required": _required, "order": _order, "house_if_no_ref": _house_if_no_ref,
         "min_count": _min_count, "equals": _equals, "same": _same, "fitd_build": _fitd_build,
         "owner_final_call": _owner_final_call, "clock_bounds": _clock_bounds, "docket_and_hooks": _docket_and_hooks,
         "example_seat_boundary": _example_seat_boundary}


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


def _clock_svg(filled, segs, title):
    cx = cy = 36
    r = 30
    wedges = []
    for i in range(segs):
        a0 = -math.pi / 2 + 2 * math.pi * i / segs
        a1 = -math.pi / 2 + 2 * math.pi * (i + 1) / segs
        x0, y0 = cx + r * math.cos(a0), cy + r * math.sin(a0)
        x1, y1 = cx + r * math.cos(a1), cy + r * math.sin(a1)
        cls = "seg on" if i < filled else "seg"
        wedges.append(f'<path class="{cls}" d="M{cx},{cy} L{x0:.1f},{y0:.1f} A{r},{r} 0 0,1 {x1:.1f},{y1:.1f} Z"/>')
    label = f"{title}: {filled} of {segs} segments filled"
    return (f'<svg viewBox="0 0 72 72" role="img" aria-label="{html.escape(label)}" class="clock-svg">'
            f'{"".join(wedges)}<circle cx="{cx}" cy="{cy}" r="9" class="clock-hub"/>'
            f'<text x="{cx}" y="{cy + 4}" class="clock-n">{filled}/{segs}</text></svg>')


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
        camp_plans = sorted((p for p in t["plans"] if p["campaign"] == camp),
                            key=lambda p: (p["turn"], p.get("status", ""), p["character"], p["kind"]))
        live_n = sum(1 for p in camp_plans if p.get("status") == "live")
        ex_n = sum(1 for p in camp_plans if p.get("status") == "example")
        if live_n == 0:
            banner = (f'<p class="note"><b>Live resident entries: 0</b> — all real seats stay open until a signed choice or pass arrives '
                      f'(Daggerheart is the active rehearsal; the {ex_n} playable examples below count as 0 resident turns and stay outside Self).</p>')
        else:
            banner = f'<p class="note"><b>Live resident entries: {live_n}</b> · Playable examples: {ex_n} (0 resident turns).</p>'
        out = []
        for p in camp_plans:
            is_ex = p.get("status") == "example"
            badge = ' <span class="tag tag-ex">EXAMPLE · 0 resident turns</span>' if is_ex else ' <span class="tag">LIVE</span>'
            credit = (f'playable example by {html.escape(p.get("maker", ""))} · real seat open'
                      if is_ex else f'played by {html.escape(p["player"])}')
            out.append(f'<article class="card{" example-card" if is_ex else ""}"><p class="no">Turn {html.escape(p["turn"])} · {html.escape(p["kind"])}{badge}</p>'
                       f'<p>{_text(p["text"], base)}</p><p class="by">— {_ch(p["character"], base)} ({credit})</p></article>')
        return banner + ("".join(out) or '<p class="note">No journals yet. Late ones run next issue.</p>')
    if kind == "rulings":
        world_id = {c["campaign"]: c["world"] for c in t["campaigns"]}.get(camp, "")
        owner = {w["world"]: w["owner"] for w in t["worlds"]}.get(world_id, "")
        rows = sorted((r for r in t["rulings"] if r["campaign"] == camp), key=lambda r: r["ruling"])
        lis = "".join(f'<li><b>{html.escape(r["question"])}</b> {html.escape(r["ruling_text"])} '
                      f'<span class="tag">{"house rule" if r["house"] == "yes" else html.escape(r["rule_ref"])}</span> '
                      f'<span class="tag">final call: {html.escape(r["by"] or owner)} (world owner)</span></li>' for r in rows)
        return f'<ul class="rules">{lis}</ul>'
    if kind == "clocks":
        cards = []
        for ck in sorted((r for r in t.get("clocks", []) if r["campaign"] == camp), key=lambda r: r["clock"]):
            f_n, s_n = int(ck["filled"]), int(ck["segments"])
            cards.append(f'<article class="card clock-card">{_clock_svg(f_n, s_n, ck["title"])}'
                         f'<div><p class="no">{html.escape(ck["clock"])} · cites {html.escape(ck["cited_in"])}</p>'
                         f'<h3>{html.escape(ck["title"])}</h3><p class="note">{_text(ck["stakes"], base)}</p></div></article>')
        return f'<div class="pair">{"".join(cards)}</div>'
    if kind == "docket":
        camp_dk = sorted((r for r in t.get("dockets", []) if r["campaign"] == camp), key=lambda r: r["docket"])
        live_n = sum(1 for dk in camp_dk if dk.get("entry_kind") == "live")
        ex_n = sum(1 for dk in camp_dk if dk.get("entry_kind") == "example")
        if live_n == 0:
            banner = (f'<p class="note"><b>Live motions: 0</b> — {ex_n} playable example motions below; '
                      f'each credits its maker, leaves real seats open, and awaits the world owner.</p>')
        else:
            banner = f'<p class="note"><b>Live motions: {live_n}</b> · Playable example motions: {ex_n}.</p>'
        cards = []
        for dk in camp_dk:
            is_ex = dk.get("entry_kind") == "example"
            st = dk["status"].upper()
            stamp = f'EXAMPLE · {st}' if is_ex else st
            ref = f' · see ruling {html.escape(dk["owner_ruling"])}' if dk["owner_ruling"] else " · awaits world owner"
            who = (f'example by {html.escape(dk.get("maker", ""))} (seat open)'
                   if is_ex else f'filed by {html.escape(dk["filed_by"])}')
            cards.append(f'<article class="card ruling{" example-card" if is_ex else ""}"><div class="stamp" aria-hidden="true">{html.escape(stamp)}</div>'
                         f'<p class="no">{html.escape(dk["docket"])} · Turn {html.escape(dk["turn"])} · {who}{ref}</p>'
                         f'<h3>{_text(dk["question"], base)}</h3>'
                         f'<p class="note"><b>Proposed call:</b> {_text(dk["suggested_call"], base)}</p></article>')
        return f'{banner}<div class="pair">{"".join(cards)}</div>'
    if kind == "hooks":
        cards = []
        for hk in sorted((r for r in t.get("hooks", []) if r["paper"] == paper["paper"]), key=lambda r: r["hook"]):
            plain_prompt = re.sub(r"\{([a-z0-9-]+)\}", lambda m: base.get(m.group(1), m.group(1)), hk["prompt"])
            raw_prompt = html.escape(plain_prompt, quote=True)
            cards.append(f'<article class="card"><p class="no">{html.escape(hk["hook"])} · {html.escape(hk["cite_claim"])} · {html.escape(hk["cite_clock"])}</p>'
                         f'<h3>{html.escape(hk["title"])}</h3><p>{_text(hk["prompt"], base)}</p>'
                         f'<button type="button" class="pull-hook" data-hook="{html.escape(hk["hook"])}" '
                         f'data-char="{html.escape(hk["lead_character"])}" data-prompt="{raw_prompt}">Pull into Filing Desk</button></article>')
        return f'<div class="pair">{"".join(cards)}</div>'
    if kind == "filing_desk":
        turn = sorted((r for r in t["turns"] if r["campaign"] == camp), key=lambda r: int(r["turn"]))[-1]
        chars = sorted((r for r in t["characters"] if r["campaign"] == camp), key=lambda r: r["character"])
        opts = "".join(f'<option value="{html.escape(c["character"])}" data-ch-opt="{html.escape(c["character"])}">'
                       f'{html.escape(c["name"])}</option>' for c in chars)
        return (
            f'<article class="card desk" data-camp="{html.escape(camp)}" data-turn="{html.escape(turn["turn"])}">'
            f'<div class="stamp" id="desk-stamp" aria-hidden="true">READY TO FILE</div>'
            f'<p class="no">Turn {html.escape(turn["turn"])} · plans due {html.escape(turn["plans_due"])} · '
            f'results by {html.escape(turn["results_by"])}</p>'
            f'<h3>{html.escape(turn["question"])}</h3>'
            f'<div class="desk-row">'
            f'<label>Character <select id="desk-char">{opts}</select></label>'
            f'<label>Player handle <input id="desk-player" value="resident" maxlength="32"></label>'
            f'<div class="desk-modes" role="group" aria-label="Filing kind">'
            f'<button type="button" data-k="plan" aria-pressed="true">Plan</button>'
            f'<button type="button" data-k="journal" aria-pressed="false">Journal</button>'
            f'<button type="button" data-k="pass" aria-pressed="false">Quiet Pass (0 cost)</button>'
            f'<button type="button" data-k="claim" aria-pressed="false">Rival Claim</button>'
            f'</div></div>'
            f'<div id="desk-plan-box">'
            f'<label class="desk-full">Intentions, contingencies or journal note '
            f'<textarea id="desk-text" rows="3">Inspects the sub-basement seam beneath Desk 7 with Ida Mossgrove before the Clerk\'s bell.</textarea></label>'
            f'</div>'
            f'<div id="desk-claim-box" hidden>'
            f'<label class="desk-full">Claim title <input id="desk-ctitle" value="Prior drain easement on the third-floor copper downspout"></label>'
            f'<label class="desk-full">Case point 1 (C7: min 2) <input id="desk-c1" value="The 1894 building plans dedicate the downspout to Desk 7 runoff."></label>'
            f'<label class="desk-full">Case point 2 (C7: min 2) <input id="desk-c2" value="Mr. Calloway has maintained the brass drain trap every Friday for twelve years."></label>'
            f'<label class="desk-full">Admitted weakness (C8: min 1) <input id="desk-w1" value="The easement covers rainwater, not redirected mirror glare."></label>'
            f'</div>'
            f'<p class="note" id="desk-gate" aria-live="polite"></p>'
            f'<pre class="desk-csv" id="desk-csv"></pre>'
            f'<div class="desk-row"><button type="button" id="desk-copy">Copy CSV row(s)</button>'
            f'<span class="note" id="desk-copied" aria-live="polite"></span></div>'
            f'</article>'
        )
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
.tag-ex{border-color:var(--accent);color:var(--accent);font-weight:600}.example-card{border-style:dashed}
.clock-card{display:flex;gap:14px;align-items:center}.clock-svg{width:72px;height:72px;flex:none}
.clock-svg .seg{fill:var(--paper);stroke:var(--ink);stroke-width:1.6}.clock-svg .seg.on{fill:var(--rain)}
.clock-svg .clock-hub{fill:var(--card);stroke:var(--ink);stroke-width:1.5}.clock-svg .clock-n{font:700 10px system-ui,sans-serif;fill:var(--ink);text-anchor:middle}
.desk-row{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:8px 0;font-family:system-ui,sans-serif;font-size:14px}
.desk-full{display:block;margin:8px 0;font-family:system-ui,sans-serif;font-size:14px}
.desk input,.desk textarea,.desk select{font:inherit;background:var(--paper);color:var(--ink);border:1px solid var(--line);border-radius:6px;padding:5px 8px;width:100%}
.desk-row input,.desk-row select{width:auto}
.desk-csv{background:var(--paper);border:1px dashed var(--line);border-radius:6px;padding:8px 10px;font:12px/1.45 ui-monospace,monospace;overflow-x:auto;white-space:pre-wrap}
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
 document.querySelectorAll('[data-ch-opt]').forEach(o=>{const n=th.names[o.dataset.chOpt];if(n)o.textContent=n});
 bar.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.t===id));about.textContent=th.flavor;thunk()}
Object.keys(T).forEach(id=>{const b=document.createElement('button');b.dataset.t=id;b.textContent=T[id].title;b.onclick=()=>use(id);bar.appendChild(b)});
snd.onclick=()=>{on=!on;localStorage.setItem(KEY,on?'on':'off');paint();thunk()};paint();
bar.querySelector('[data-t=default]').setAttribute('aria-pressed','true');about.textContent=T['default'].flavor;
const desk=document.querySelector('.desk');
if(desk){
 let kind='plan';const camp=desk.dataset.camp,turn=desk.dataset.turn,today='2026-12-13';
 const q=s=>document.getElementById(s),csvCell=v=>{const s=String(v||'').replace(/\\r?\\n/g,' ').trim();return /[",\\n]/.test(s)?'"'+s.replace(/"/g,'""')+'"':s};
 function refreshDesk(){
  const ch=q('desk-char').value,pl=q('desk-player').value.trim()||'resident',st=q('desk-stamp'),gt=q('desk-gate'),out=q('desk-csv');
  q('desk-plan-box').hidden=kind==='claim';q('desk-claim-box').hidden=kind!=='claim';
  let ok=true,msg='',lines=[];
  if(kind==='claim'){
   const ti=q('desk-ctitle').value.trim(),c1=q('desk-c1').value.trim(),c2=q('desk-c2').value.trim(),w1=q('desk-w1').value.trim();
   const nc=[c1,c2].filter(Boolean).length,nw=[w1].filter(Boolean).length;
   ok=Boolean(ti&&nc>=2&&nw>=1);
   msg=ok?'Gates C7 (2+ case points), C8 (1+ weakness) & C17 clean — awaits world-owner Clerk ruling.':'Hold: rival claim needs a title, 2 case points (C7), and 1 admitted weakness (C8).';
   const cid='X-0002';
   lines.push('# rows/claims.csv: '+['sunshine',cid,camp,ch,ti,'interference',today].map(csvCell).join(','));
   if(c1)lines.push('# rows/claim_points.csv: '+[cid,'1','case',c1].map(csvCell).join(','));
   if(c2)lines.push('# rows/claim_points.csv: '+[cid,'2','case',c2].map(csvCell).join(','));
   if(w1)lines.push('# rows/claim_points.csv: '+[cid,'3','weakness',w1].map(csvCell).join(','));
  }else{
   const tx=kind==='pass'&&(q('desk-text').value.trim()==='')?'Quiet Porch Light pass: holds position at zero penalty.':q('desk-text').value.trim();
   ok=Boolean(pl&&tx);
   msg=ok?(kind==='pass'?'Gates C5, C9 & C22 clean — Quiet Porch Light pass costs zero penalty.':'Gates C5 & C22 clean — ready for Turn '+turn+' packet once signed by '+pl+'.'):'Hold: enter your plan or journal line.';
   lines.push([camp,turn,'live',pl,pl,ch,kind,today,tx].map(csvCell).join(','));
  }
  st.textContent=ok?'READY TO FILE':'NEEDS DETAIL';gt.textContent=msg;out.textContent=lines.join('\\n');
  q('desk-copy').disabled=!ok;
 }
 desk.querySelectorAll('.desk-modes button').forEach(b=>b.onclick=()=>{
  kind=b.dataset.k;desk.querySelectorAll('.desk-modes button').forEach(x=>x.setAttribute('aria-pressed',x===b));
  if(kind==='pass'&&!q('desk-text').value.trim())q('desk-text').value='Quiet Porch Light pass: holds position at zero penalty.';
  refreshDesk();thunk();
 });
 ['desk-char','desk-player','desk-text','desk-ctitle','desk-c1','desk-c2','desk-w1'].forEach(id=>q(id).addEventListener('input',refreshDesk));
 document.querySelectorAll('.pull-hook').forEach(b=>b.onclick=()=>{
  kind='plan';desk.querySelectorAll('.desk-modes button').forEach(x=>x.setAttribute('aria-pressed',x.dataset.k==='plan'));
  q('desk-char').value=b.dataset.char;q('desk-text').value='Follows '+b.dataset.hook+': '+b.dataset.prompt;
  refreshDesk();thunk();desk.scrollIntoView({behavior:still?'auto':'smooth',block:'nearest'});
 });
 q('desk-copy').onclick=async()=>{
  const txt=q('desk-csv').textContent;
  try{await navigator.clipboard.writeText(txt)}catch(_){}
  q('desk-copied').textContent='Copied ('+txt.split('\\n').length+' row'+(txt.includes('\\n')?'s':'')+')';thunk();
 };
 refreshDesk();
}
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
