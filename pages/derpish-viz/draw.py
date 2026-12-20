# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Draws the Derpish page's two vizzes, each as a pair of heavily varied takes, from rows.

  rows/ladder.csv   one step of "is a fair roll" at every rung, from Pip's voice down to chip instructions
  rows/rolls.csv    six dice rolls, two with a missing die

The bit planes in the second viz are computed here from the program's own step rows
(modules/derpish/packs/ironsworn/steps.csv), with the lowering rules for the three words it uses
(field, at least, either: yes plane and known plane), and every roll with no missing die is checked
against the Derpish interpreter before anything is drawn.

    python3 pages/derpish-viz/draw.py           # writes the four SVGs
    python3 pages/derpish-viz/draw.py --check   # fails if any SVG is out of date
"""
import csv
import os
import sys
from html import escape

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
PROGRAM, SCOPE = "is a fair roll", "games/ironsworn/workshop"
STEPS_CSV = os.path.join(ROOT, "modules", "derpish", "packs", "ironsworn", "steps.csv")
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
SANS = "system-ui,-apple-system,Segoe UI,Roboto,sans-serif"


def rows(name):
    with open(os.path.join(HERE, "rows", name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


# ------------------------------------------------------------------ the planes, from the program's own rows

def program_steps():
    with open(STEPS_CSV, newline="", encoding="utf-8") as f:
        got = [r for r in csv.DictReader(f) if r["program"] == PROGRAM and r["scope"] == SCOPE]
    return sorted(got, key=lambda r: int(r["step"]))


def planes(rolls):
    """{step name: (yes bits, known bits)} over the rolls, lane i = roll i. Unknown words are refused."""
    vals, out = {}, {}
    def arg(a, i):
        if a.lstrip("-").isdigit():
            return int(a), True
        v = vals[a][i]
        return v, v is not None
    for st in program_steps():
        name, word, args = st["name"], st["word"], st["args"].split("|")
        ys, ks = [], []
        for i, roll in enumerate(rolls):
            if word == "field":
                v = roll[args[1].strip('"')]
                vals.setdefault(name, []).append(int(v) if v != "" else None)
                ys.append(None)
                ks.append(v != "")
            elif word == "at least":
                (a, ka), (b, kb) = arg(args[0], i), arg(args[1], i)
                k = ka and kb
                ys.append(bool(k and a >= b))
                ks.append(k)
            elif word == "either":           # args: c | then | else, i.e. "then when c, and if not, else"
                cy, ck = out[args[0]][0][i], out[args[0]][1][i]
                ty, tk = out[args[1]][0][i], out[args[1]][1][i]
                ey, ek = out[args[2]][0][i], out[args[2]][1][i]
                ks.append(bool((cy and tk) or ((not cy) and ck and ek)))
                ys.append(bool((cy and ty) or ((not cy) and ck and ey)))
            else:
                raise SystemExit("no lowering here for %r" % word)
        out[name] = (ys, ks)
    return out


def check_against_interpreter(rolls, pl):
    sys.path.insert(0, os.path.join(ROOT, "modules", "derpish"))
    import derpish as d
    T = d.Language(packs=["ironsworn"])
    for i, r in enumerate(rolls):
        if "" in (r["action die"], r["challenge one"], r["challenge two"]):
            continue
        got = d.run(T, PROGRAM, SCOPE, {"roll": {k: int(r[k]) for k in ("action die", "challenge one", "challenge two")}})
        y, k = pl["answer"][0][i], pl["answer"][1][i]
        if not k or bool(got) != y:
            raise SystemExit("roll %s: planes say %s, the interpreter says %s" % (r["roll"], y if k else "held", got))


# ------------------------------------------------------------------ shared bits

def svg(w, h, title, desc, body, style, bg):
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" '
            'aria-labelledby="t d">\n<title id="t">%s</title>\n<desc id="d">%s</desc>\n<style>\n%s\n'
            '@media (prefers-reduced-motion: reduce) { * { animation: none !important; opacity: 1 !important; '
            'transform: none !important; } .motion-only { display: none; } }\n</style>\n'
            '<rect width="%d" height="%d" rx="18" fill="%s"/>\n%s\n</svg>\n'
            % (w, h, w, h, escape(title), escape(desc), style, w, h, bg, body))


def text(x, y, s, size=14, fill="#222", family=SANS, weight="400", anchor="start", cls="", extra=""):
    return ('<text x="%s" y="%s" font-size="%s" fill="%s" font-family="%s" font-weight="%s" text-anchor="%s"%s%s>%s</text>'
            % (x, y, size, fill, family, weight, anchor, (' class="%s"' % cls) if cls else "", extra, escape(s)))


def pip(x, y, r=26, body="#7bc67b", line="#2f5d2f"):
    """Pip, a small critter from the Green: a round blob with two eyes, two little horns and a smile."""
    return ('<g transform="translate(%s %s)">'
            '<path d="M%s %s l6 -14 l6 14 M%s %s l6 -14 l6 14" fill="%s" stroke="%s" stroke-width="2" stroke-linejoin="round"/>'
            '<circle r="%s" fill="%s" stroke="%s" stroke-width="2.5"/>'
            '<circle cx="-9" cy="-5" r="4.5" fill="#fff" stroke="%s" stroke-width="1.5"/><circle cx="-8" cy="-4" r="2" fill="%s"/>'
            '<circle cx="9" cy="-5" r="4.5" fill="#fff" stroke="%s" stroke-width="1.5"/><circle cx="10" cy="-4" r="2" fill="%s"/>'
            '<path d="M-8 8 q8 7 16 0" fill="none" stroke="%s" stroke-width="2.5" stroke-linecap="round"/>'
            '<circle cx="-15" cy="5" r="3" fill="#f6a5a5" opacity=".7"/><circle cx="15" cy="5" r="3" fill="#f6a5a5" opacity=".7"/>'
            '</g>' % (x, y, -r * .55, -r * .7, r * .1, -r * .7, body, line, r, body, line, line, line, line, line, line))


TIER_COLOUR = {"voice": "#e07a5f", "words": "#3d7dd8", "rows": "#6a4c93", "code": "#2a9d8f", "planes": "#b5838d", "chips": "#555b6e"}


# ------------------------------------------------------------------ viz 1, take A: the elevator (light, vertical)

def ladder_elevator(lad):
    w, top, step_h = 960, 96, 52
    h = top + step_h * len(lad) + 40
    cyc = 1.4 * len(lad) + 3
    style = [".rung { opacity: .35; animation: lit %.1fs infinite; }" % cyc,
             ".car { animation: ride %.1fs infinite; }" % cyc]
    frames = []
    for i in range(len(lad)):
        a, b = 100 * (1.4 * i) / cyc, 100 * (1.4 * i + 1.4) / cyc
        style.append(".r%d { animation-name: lit%d; }" % (i, i))
        style.append("@keyframes lit%d { 0%%, %.1f%% { opacity: .35 } %.1f%%, %.1f%% { opacity: 1 } %.1f%%, 100%% { opacity: %s } }"
                     % (i, a, a + 1, 100 - 100 * 2.5 / cyc, 100 - 100 * 2 / cyc, ".35"))
        frames.append("%.1f%% { transform: translateY(%dpx) }" % (a + 1, top + step_h * i))
    frames.append("%.1f%% { transform: translateY(%dpx) }" % (100 - 100 * 2.5 / cyc, top + step_h * (len(lad) - 1)))
    frames.append("%.1f%%, 100%% { transform: translateY(%dpx) }" % (100 - 100 * 1 / cyc, top))
    style.append("@keyframes ride { 0%% { transform: translateY(%dpx) } %s }" % (top, " ".join(frames)))
    body = [text(32, 44, "One step, every rung: “is a fair roll”, step 4", 22, "#1d2433", weight="700"),
            text(32, 70, "The same row, said by Pip, read as Derpish, stored, written as code, packed into bits, run on chips.", 14, "#566")]
    body.append('<line x1="64" y1="%d" x2="64" y2="%d" stroke="#d6dbe4" stroke-width="6" stroke-linecap="round"/>' % (top + 6, top + step_h * (len(lad) - 1) + 30))
    for i, r in enumerate(lad):
        y = top + step_h * i
        c = TIER_COLOUR[r["tier"]]
        body.append('<g class="rung r%d">' % i)
        body.append('<rect x="96" y="%d" width="832" height="%d" rx="10" fill="#fff" stroke="%s" stroke-width="2"/>' % (y, step_h - 10, c))
        body.append('<rect x="96" y="%d" width="170" height="%d" rx="10" fill="%s"/>' % (y, step_h - 10, c))
        body.append(text(110, y + 26, r["rung"], 14, "#fff", weight="700"))
        body.append(text(282, y + 19, r["text"], 15, "#1d2433", MONO, "600"))
        body.append(text(282, y + 35, r["what_it_says"] + "  ·  " + r["source"], 11, "#6b7280"))
        body.append('</g>')
    body.append('<g class="car motion-only"><circle cx="64" cy="21" r="14" fill="#f4a261" stroke="#9c4a12" stroke-width="2"/>'
                '<text x="64" y="26" font-size="13" text-anchor="middle" font-family="%s" font-weight="700" fill="#5a2a07">≥1</text></g>' % MONO)
    body.append(pip(900, 46, 22))
    return svg(w, h, "One Derpish step at every rung, from Pip's voice down to chip instructions",
               "The step 'die up: yes if die is 1 or more' of the program 'is a fair roll', shown as Pip says it, as Derpish, as the stored row, "
               "as Python and SQL, as bit planes, and as C, Rust, WebAssembly, ARM NEON, ARM SVE2 and 6502 code. A marker rides down the rungs.",
               "\n".join(body), "\n".join(style), "#f7f8fb")


# ------------------------------------------------------------------ viz 1, take B: the carousel (dark, one card at a time)

def ladder_carousel(lad):
    w, h, n = 960, 360, len(lad)
    per = 2.2
    cyc = per * n
    style = [".card { opacity: 0; animation: show %.1fs infinite; }" % cyc,
             ".dot { fill: #2b3350; animation: dot %.1fs infinite; }" % cyc,
             "@keyframes show { 0%% { opacity: 0; transform: translateX(40px) } %.2f%% { opacity: 1; transform: none } "
             "%.2f%% { opacity: 1; transform: none } %.2f%% { opacity: 0; transform: translateX(-40px) } 100%% { opacity: 0 } }"
             % (100 * .3 / cyc, 100 * (per - .3) / cyc, 100 * per / cyc),
             "@keyframes dot { 0%%, %.2f%% { fill: #ffd166 } %.2f%%, 100%% { fill: #2b3350 } }" % (100 * (per - .1) / cyc, 100 * per / cyc)]
    for i in range(n):
        style.append(".c%d, .d%d { animation-delay: %.1fs; }" % (i, i, per * i))
    body = ['<defs><linearGradient id="glow" x1="0" x2="1"><stop offset="0" stop-color="#7b2ff7"/><stop offset="1" stop-color="#00c2a8"/></linearGradient></defs>',
            text(36, 46, "DERPISH ▸ DOWN THE LADDER", 13, "#9aa4c7", MONO, "700", extra=' letter-spacing="3"'),
            text(850, 46, "is a fair roll · step 4", 13, "#9aa4c7", MONO, anchor="end")]
    body.append('<rect x="36" y="70" width="888" height="190" rx="16" fill="#151a2e" stroke="url(#glow)" stroke-width="2"/>')
    # the reduced-motion fallback shows the first and the last rung side by side in the card
    for i, r in enumerate(lad):
        c = TIER_COLOUR[r["tier"]]
        body.append('<g class="card c%d">' % i)
        body.append('<rect x="60" y="92" width="%d" height="26" rx="13" fill="%s"/>' % (14 + 8.2 * len(r["rung"]), c))
        body.append(text(68, 110, r["rung"].upper(), 13, "#fff", MONO, "700"))
        body.append(text(480, 178, r["text"], 26 if len(r["text"]) < 44 else 20, "#f1f3ff", MONO, "700", "middle"))
        body.append(text(480, 214, r["what_it_says"], 15, "#c3c9e6", anchor="middle"))
        body.append(text(480, 240, r["source"], 12, "#7b84a8", MONO, anchor="middle"))
        body.append('</g>')
    gap = 888 / n
    for i, r in enumerate(lad):
        cx = 36 + gap * i + gap / 2
        body.append('<circle class="dot d%d" cx="%.1f" cy="292" r="7"/>' % (i, cx))
        body.append(text(cx, 318, r["short"], 11, "#7b84a8", anchor="middle"))
    body.append(pip(900, 40, 16, "#9be59b", "#1d3b1d"))
    st = ("@media (prefers-reduced-motion: reduce) { .card { display: none } .c0 { display: inline } }")
    return svg(w, h, "One Derpish step, shown one rung at a time",
               "A dark carousel: each card shows the same step of 'is a fair roll' at one rung, from Pip's voice to 6502 machine code; "
               "dots along the bottom track the rung.", "\n".join(body), "\n".join(style) + "\n" + st, "#0d1020")


# ------------------------------------------------------------------ viz 2, take A: the dice tray (light)

SHOW_STEPS = ["die up", "die down", "first up", "first down", "second up", "second down", "die ok", "dice ok", "answer"]


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("cell_kind()", "code/fork/pages/derpish-viz/draw")
def cell_kind(pl, name, i):
    y, k = pl[name][0][i], pl[name][1][i]
    return "held" if not k else ("yes" if y else "no")


def wrap(s, width):
    out, cur = [], ""
    for word in s.split():
        if cur and len(cur) + 1 + len(word) > width:
            out.append(cur)
            cur = word
        else:
            cur = (cur + " " + word).strip()
    return out + ([cur] if cur else [])


def dice_tray(rolls, pl):
    n = len(rolls)
    w, left, colw, top = 960, 210, 118, 210
    rowh = 34
    h = top + rowh * len(SHOW_STEPS) + 110
    cyc = .7 * len(SHOW_STEPS) + 4
    style = [".row { opacity: 0; animation: in %.1fs infinite; }" % cyc,
             "@keyframes in { 0%% { opacity: 0 } %.1f%%, 100%% { opacity: 1 } }" % (100 * .5 / cyc),
             ".yes { fill: #57cc99 } .no { fill: #fff; stroke: #e76f51; stroke-width: 2 } .held { fill: url(#hatch); stroke: #9aa0a6; stroke-width: 1.5 }",
             ".say { opacity: 0; animation: in %.1fs infinite; animation-delay: %.1fs }" % (cyc, .7 * len(SHOW_STEPS))]
    for j in range(len(SHOW_STEPS)):
        style.append(".s%d { animation-delay: %.1fs }" % (j, .7 * j))
    body = ['<defs><pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
            '<rect width="6" height="6" fill="#eef0f2"/><line x1="0" y1="0" x2="0" y2="6" stroke="#b9bec5" stroke-width="3"/></pattern></defs>',
            text(32, 42, "Held stays held, all the way down", 22, "#1d2433", weight="700"),
            text(32, 66, "Six rolls checked at once. Each step has a yes plane and a known plane; a missing die is never read as yes or no.", 14, "#566")]
    for i, r in enumerate(rolls):
        cx = left + colw * i + colw / 2
        body.append(text(cx, 98, "roll " + r["roll"], 13, "#566", anchor="middle", weight="700"))
        for j, (k, sides) in enumerate((("action die", 6), ("challenge one", 10), ("challenge two", 10))):
            x, y = cx - 51 + 35 * j, 108
            v = r[k]
            bad = v != "" and not (1 <= int(v) <= sides)
            fill = "#fff" if v != "" else "url(#hatch)"
            stroke = "#e76f51" if bad else ("#264653" if sides == 6 else "#6a4c93")
            if sides == 6:
                body.append('<rect x="%s" y="%s" width="30" height="30" rx="6" fill="%s" stroke="%s" stroke-width="2"/>' % (x, y, fill, stroke))
            else:
                body.append('<path d="M%s %s l15 -4 l15 4 l0 22 l-15 8 l-15 -8 z" fill="%s" stroke="%s" stroke-width="2"/>' % (x, y + 4, fill, stroke))
            body.append(text(x + 15, y + 21, v if v != "" else "?", 13, "#1d2433", MONO, "700", "middle"))
        for k, ln in enumerate(wrap(r["note"], 22)[:3]):
            body.append(text(cx, 164 + 13 * k, ln, 10, "#6b7280", anchor="middle"))
    for j, name in enumerate(SHOW_STEPS):
        y = top + rowh * j
        big = name in ("answer",)
        body.append('<g class="row s%d">' % j)
        body.append(text(left - 14, y + 20, name, 14 if not big else 16, "#1d2433", MONO, "700" if big else "500", "end"))
        for i in range(n):
            kind = cell_kind(pl, name, i)
            cx = left + colw * i + colw / 2
            body.append('<rect class="%s" x="%s" y="%s" width="64" height="24" rx="12"/>' % (kind, cx - 32, y + 4))
            body.append(text(cx, y + 21, {"yes": "yes", "no": "no", "held": "held"}[kind], 12, "#1d2433" if kind != "no" else "#b23a1f", MONO, "700", "middle"))
        body.append('</g>')
    ans = [cell_kind(pl, "answer", i) for i in range(n)]
    held = [rolls[i]["roll"] for i in range(n) if ans[i] == "held"]
    line = "Pip: %d fair, %d not, %d held (roll %s). Pip waits! ~" % (ans.count("yes"), ans.count("no"), len(held), " and ".join(held) or "none")
    yb = top + rowh * len(SHOW_STEPS) + 20
    body.append('<g class="say">%s<rect x="84" y="%d" width="560" height="44" rx="22" fill="#fff" stroke="#7bc67b" stroke-width="2"/>%s'
                '%s</g>' % (pip(46, yb + 22, 22), yb, text(104, yb + 28, line, 15, "#1d2433", weight="600"),
                            text(104, yb + 66, "Roll E is missing a die too, but a 9 on a six-sided die settles it: a known no.", 12, "#566")))
    return svg(w, h, "Held stays held: six dice rolls through the bit planes of 'is a fair roll'",
               "A grid with six rolls as columns and the program's steps as rows. Cells are yes, no or held. Roll C has a missing die and "
               "its answer stays held; roll E is missing a die too but its action die shows 9, so the answer is no anyway.",
               "\n".join(body), "\n".join(style), "#f7f8fb")


# ------------------------------------------------------------------ viz 2, take B: the circuit (dark, bit strings and gates)

def circuit(rolls, pl):
    n = len(rolls)
    w, h = 960, 430
    def bits(name, which):
        v = pl[name][0 if which == "y" else 1]
        return "".join("1" if b else "0" for b in v)
    chain = [("first up", "first down", "first ok"), ("first ok", "second ok", "dice ok"), ("die ok", "dice ok", "answer")]
    style = [".pulse { stroke-dasharray: 6 10; animation: flow 1.2s linear infinite } @keyframes flow { to { stroke-dashoffset: -32 } }",
             ".blk { opacity: 0; animation: on 9s infinite } @keyframes on { 0% { opacity: 0 } 8%, 100% { opacity: 1 } }",
             ".b1 { animation-delay: 0s } .b2 { animation-delay: 2s } .b3 { animation-delay: 4s } .b4 { animation-delay: 6s }",
             ".lane { font-family: %s; font-size: 22px; font-weight: 700; letter-spacing: 6px }" % MONO]
    body = [text(36, 44, "THE TWO PLANES", 13, "#8be9fd", MONO, "700", extra=' letter-spacing="3"'),
            text(36, 70, "One bit per roll (A to F). yes = the answer; known = whether there is one. AND and OR keep them honest.", 14, "#c3c9e6")]
    names = "".join(r["roll"] for r in rolls)
    def block(x, y, name, cls):
        out = ['<g class="blk %s">' % cls,
               '<rect x="%d" y="%d" width="250" height="112" rx="12" fill="#121a2b" stroke="#3b4a6b" stroke-width="1.5"/>' % (x, y),
               text(x + 14, y + 24, name, 14, "#ffd166", MONO, "700"),
               '<text x="%d" y="%d" class="lane" fill="#6b7aa1" font-size="13" style="font-size:22px;opacity:.55">%s</text>' % (x + 58, y + 46, names)]
        yb, kb = bits(name, "y"), bits(name, "k")
        out.append(text(x + 14, y + 70, "yes", 11, "#57cc99", MONO))
        out.append('<text x="%d" y="%d" class="lane" fill="#57cc99">%s</text>' % (x + 58, y + 72, yb))
        out.append(text(x + 14, y + 98, "known", 11, "#8be9fd", MONO))
        out.append('<text x="%d" y="%d" class="lane" fill="#8be9fd">%s</text>' % (x + 58, y + 100, kb))
        out.append('</g>')
        return "\n".join(out)
    xs, y0 = [36, 356, 676], 100
    body.append(block(xs[0], y0, "first ok", "b1"))
    body.append(block(xs[0], y0 + 140, "second ok", "b1"))
    body.append(block(xs[1], y0, "die ok", "b1"))
    body.append(block(xs[1], y0 + 140, "dice ok", "b2"))
    body.append(block(xs[2], y0 + 70, "answer", "b3"))
    wire = '<path class="pulse" d="%s" fill="none" stroke="#ffd166" stroke-width="2.5"/>'
    body.append(wire % "M286 %d L320 %d L320 %d L356 %d" % (y0 + 56, y0 + 56, y0 + 180, y0 + 180))
    body.append(wire % "M286 %d L356 %d" % (y0 + 210, y0 + 210))
    body.append(wire % "M606 %d L640 %d L640 %d L676 %d" % (y0 + 56, y0 + 56, y0 + 110, y0 + 110))
    body.append(wire % "M606 %d L640 %d L640 %d L676 %d" % (y0 + 196, y0 + 196, y0 + 150, y0 + 150))
    body.append(text(321, y0 + 128, "either", 11, "#ffd166", MONO, anchor="middle"))
    body.append(text(641, y0 + 128, "either", 11, "#ffd166", MONO, anchor="middle"))
    eq = "known = (c.yes AND then.known) OR (NOT c.yes AND c.known AND else.known)"
    body.append('<g class="blk b4">%s%s</g>' % (text(36, 392, "either, lowered:  " + eq, 13, "#c3c9e6", MONO),
                text(36, 414, "Roll C's known bit is 0 all the way to the answer. Roll E's comes back: a 9 on a d6 is a known no.", 13, "#8be9fd")))
    return svg(w, h, "The two bit planes of 'is a fair roll' flowing through AND and OR",
               "A dark circuit view: boxes for die ok, first ok, second ok, dice ok and answer, each with a yes bit string and a known bit "
               "string over rolls A to F, joined by animated wires. Roll C stays unknown to the answer; roll E becomes a known no.",
               "\n".join(body), "\n".join(style), "#0b0f1a")


OUT = {"ladder-elevator.svg": lambda L, R, P: ladder_elevator(L), "ladder-carousel.svg": lambda L, R, P: ladder_carousel(L),
       "held-dice-tray.svg": lambda L, R, P: dice_tray(R, P), "held-circuit.svg": lambda L, R, P: circuit(R, P)}


def main(argv):
    lad = sorted(rows("ladder.csv"), key=lambda r: int(r["order"]))
    rolls = rows("rolls.csv")
    pl = planes(rolls)
    check_against_interpreter(rolls, pl)
    stale = []
    for name, f in OUT.items():
        new = f(lad, rolls, pl)
        path = os.path.join(HERE, name)
        old = open(path, encoding="utf-8").read() if os.path.exists(path) else None
        if old != new:
            if "--check" in argv:
                stale.append(name)
            else:
                with open(path, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(new)
    if stale:
        print("out of date: " + ", ".join(stale) + " (run python3 pages/derpish-viz/draw.py)")
        return 1
    print("derpish vizzes: 4 drawn, planes match the interpreter on every complete roll")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
