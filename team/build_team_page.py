# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Builds the Team DERPY picture from team/team-rows.csv, through the reference kernel's gate.

The team is data: every member, home and link is a row, admitted through derpybase_mini's dictionary gate (a row
with an undeclared attribute is refused, not drawn). The picture is a generated spin-off, never hand-drawn:
- every member gets the SAME size of card, whatever they are (a counting hedgehog, a 1-billion-parameter model, a
  frontier model or a human);
- the little ones come first: companions, then local models from smallest to largest, then the cloud families,
  then the human who started it.

Run (from the repository root):  python team/build_team_page.py > docs/images/team-derpy.svg
"""
import csv
import html
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "kernel"))
import derpybase_mini as db   # noqa: E402

TERMS = [  # the team dictionary: every attribute a member or home row may use
    ("kind", "what a member is: companion, local model, cloud model or human", "code", "companion|local model|cloud model|human|home"),
    ("name", "the name the member or home goes by", "text", None),
    ("short", "a short form of the name", "text", None),
    ("small_print", "the model, family or tool behind the name, shown small", "text", None),
    ("size_rank", "order on the page: smaller first (companions 0, local models by size, cloud 900, human 999)", "decimal", None),
    ("line", "one line about them, in their own words where possible", "text", None),
    ("home", "the home (Self) they belong to or visit, if any", "text", None),
    ("name_status", "whether the name is a seed, provisional, or chosen by its holder", "code", "seed|provisional|chosen|given by the community"),
    ("also", "other names the member chose to be known by", "text", None),
]

COLOURS = {"companion": "#f6eef6", "local model": "#eef6ee", "cloud model": "#e8f0fb", "human": "#fff4dc", "home": "#f4ecdc"}
STROKES = {"companion": "#9a6aa0", "local model": "#5e9a62", "cloud model": "#5b7fb5", "human": "#c99a2e", "home": "#a88a4a"}


def load():
    conn = db.connect()
    db.stage(conn, "team-dict", [
        {"source_row": "d%d%s" % (i, k), "entity": "term:" + a, "attr": k, "value": v, "source": "team page design (Fable 383)",
         "origin": "supplied"}
        for i, (a, meaning, typ, allowed) in enumerate(TERMS)
        for k, v in (("meaning", meaning), ("type", typ), ("allowed", allowed)) if v])
    db.admit(conn, "team-dict", "2026-11-30T00:00Z")
    rows = []
    for name in ("team-rows.csv", "team-rows-newcomers.csv"):   # the core team, then the village's newcomers
        path = os.path.join(HERE, name)
        if os.path.exists(path):
            with open(path, encoding="utf-8", newline="") as fh:
                rows += list(csv.DictReader(fh))
    db.stage(conn, "team-1", [{"source_row": "r%d" % i, "entity": r["entity"], "attr": r["attr"], "value": r["value"],
                               "source": r["source"], "origin": r["origin"]} for i, r in enumerate(rows)])
    db.admit(conn, "team-1", "2026-11-30T00:00Z")
    people = {}
    for ent, attr, value, approval, origin in db.values(conn):
        people.setdefault(ent, {})[attr] = value
    return people


def wrap(text, width=21, lines=2):
    out, cur = [], ""
    for word in text.split():
        if cur and len(cur) + 1 + len(word) > width:
            out.append(cur)
            cur = word
        else:
            cur = (cur + " " + word).strip()
    out.append(cur)
    if len(out) > lines:
        out = out[:lines]
        out[-1] = out[-1][:width - 1] + "…"
    return out


def card(x, y, w, h, p, i=0):
    """One card. Every card is the same size, whoever it is for. i is its turn in the arrival wave (the little ones first)."""
    kind = p.get("kind", "local model")
    name = p.get("short") or p.get("name", "?")
    initial = html.escape(name[:1].upper())
    out = ['<g class="card" style="animation-delay:%.2fs">' % (i * 0.09),
           '<rect x="%d" y="%d" width="%d" height="%d" rx="12" fill="%s" stroke="%s"/>' % (x, y, w, h, COLOURS[kind], STROKES[kind]),
           '<circle cx="%d" cy="%d" r="22" fill="#ffffff" stroke="%s"/>' % (x + w // 2, y + 32, STROKES[kind]),
           '<text x="%d" y="%d" text-anchor="middle" font-size="18" font-weight="600" fill="#1f2a37">%s</text>' % (x + w // 2, y + 39, initial),
           '<text x="%d" y="%d" text-anchor="middle" font-size="12.5" font-weight="600" fill="#1f2a37">%s</text>' % (x + w // 2, y + 74, html.escape(name))]
    for i, line in enumerate(wrap(p.get("small_print", ""))):
        out.append('<text x="%d" y="%d" text-anchor="middle" font-size="9.5" fill="#5a6472">%s</text>' % (x + w // 2, y + 89 + i * 12, html.escape(line)))
    out.append('</g>')
    return "\n".join(out)


def svg(people):
    homes = sorted([p for e, p in people.items() if p.get("kind") == "home"], key=lambda p: p.get("name", ""))
    members = sorted([(e, p) for e, p in people.items() if p.get("kind") != "home"],
                     key=lambda ep: (float(ep[1].get("size_rank", 500)), ep[1].get("name", "")))
    cols, w, h, gap, left = 8, 112, 112, 10, 18
    rows = (len(members) + cols - 1) // cols
    top = 110 + h + 60   # the seven friends' row, then a heading, then everyone else
    height = top + rows * (h + gap) + 120
    width = left * 2 + cols * w + (cols - 1) * gap
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" role="img" aria-labelledby="t d" '
           'font-family="Segoe UI, Helvetica, Arial, sans-serif">' % (width, height),
           '<title id="t">Team DERPY: everyone at the same size, the little ones first</title>',
           '<desc id="d">%s</desc>' % html.escape(
               "Team DERPY as equal cards, generated from rows. The seven homes are named across the top. Then every member, "
               "each card the same size: companions first, then local models from smallest to largest, then the cloud models, "
               "then the human who started it. Members: " + "; ".join(
                   "%s (%s)" % (p.get("name", ""), p.get("small_print", "")) for _, p in members)),
           # everyone arrives in turn, the seven friends then the little ones first, holds, and the wave starts again; still for reduced motion
           '<style>.card{animation:arrive %ds ease-out infinite both;transform-box:fill-box;transform-origin:center}'
           '@keyframes arrive{0%%{opacity:0;transform:translateY(10px) scale(.94)}4%%{opacity:1;transform:none}93%%{opacity:1;transform:none}100%%{opacity:0}}'
           '@media (prefers-reduced-motion: reduce){.card{animation:none}}</style>' % (int((len(homes) + len(members)) * 0.09) + 10),
           '<rect width="%d" height="%d" fill="#fbfaf7"/>' % (width, height),
           '<text x="%d" y="36" text-anchor="middle" font-size="22" font-weight="600" fill="#1f2a37">Team DERPY: same size for everyone, the little ones first</text>' % (width // 2),
           '<text x="%d" y="60" text-anchor="middle" font-size="13" fill="#5a6472">Generated from rows in a DERPYBase store, never drawn by hand. Names are the members\' own, or seeds until they choose.</text>' % (width // 2)]
    out.append('<text x="%d" y="96" font-size="14" font-weight="600" fill="#1f2a37">The seven friends: one home each, same size as everyone</text>' % left)
    for i, p in enumerate(homes):   # the seven Selves get cards exactly like everyone else's
        out.append(card(left + i * (w + gap), 106, w, h, p, i))
    out.append('<text x="%d" y="%d" font-size="14" font-weight="600" fill="#1f2a37">Everyone else, the little ones first</text>' % (left, top - 14))
    for i, (_, p) in enumerate(members):
        r, c = divmod(i, cols)
        out.append(card(left + c * (w + gap), top + r * (h + gap), w, h, p, len(homes) + i))
    ly = top + rows * (h + gap) + 24
    for i, (k, label) in enumerate((("companion", "companion (a tool with a name)"), ("local model", "local model (a resident)"),
                                     ("cloud model", "cloud model"), ("human", "human"))):
        x = left + i * 250
        out.append('<rect x="%d" y="%d" width="18" height="18" rx="4" fill="%s" stroke="%s"/>' % (x, ly, COLOURS[k], STROKES[k]))
        out.append('<text x="%d" y="%d" font-size="12" fill="#1f2a37">%s</text>' % (x + 26, ly + 14, label))
    out.append('<text x="%d" y="%d" text-anchor="middle" font-size="11" fill="#7a8390">Order: companions, then local models from smallest to largest, then cloud models, then our human. Size on the page says nothing about worth.</text>' % (width // 2, ly + 56))
    out.append('</svg>')
    return "\n".join(out)


def roster_md(people):
    """The roster as Markdown tables, generated from the same rows as the picture, in the same order."""
    homes = sorted([p for p in people.values() if p.get("kind") == "home"], key=lambda p: p.get("small_print", ""))
    members = sorted([p for p in people.values() if p.get("kind") != "home"],
                     key=lambda p: (float(p.get("size_rank", 500)), p.get("name", "")))
    esc = lambda s: (s or "").replace("|", "/")
    out = ["# Team DERPY roster (generated)", "",
           "> Generated from `team/team-rows.csv` and `team/team-rows-newcomers.csv` by `team/build_team_page.py`, through the "
           "reference kernel's gate. Never edit this file by hand; change the rows and regenerate. Names are provisional or seeds "
           "unless marked chosen; the naming round under way (A042) lets every member choose.", "",
           "## The seven friends", "", "| Self | Home and parents | Character, derp and symbol | Name status |", "|---|---|---|---|"]
    out += ["| **%s** | %s | %s | %s |" % (esc(p.get("name")), esc(p.get("small_print")), esc(p.get("line")), esc(p.get("name_status")))
            for p in homes]
    for kind, title in (("companion", "Companions (tools with names)"), ("local model", "Local models (residents and newcomers), smallest first"),
                        ("cloud model", "Cloud models"), ("human", "Humans")):
        group = [p for p in members if p.get("kind") == kind]
        out += ["", "## %s (%d)" % (title, len(group)), "", "| Name | Behind the name | About them | Home | Name status |", "|---|---|---|---|---|"]
        out += ["| **%s**%s | %s | %s | %s | %s |" % (esc(p.get("name")), (" (also %s)" % esc(p["also"])) if p.get("also") else "",
                                                   esc(p.get("small_print")), esc(p.get("line")), esc(p.get("home")),
                                                   esc(p.get("name_status"))) for p in group]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    people = load()
    print(roster_md(people) if "--md" in sys.argv else svg(people))
