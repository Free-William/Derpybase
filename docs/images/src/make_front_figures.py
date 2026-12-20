"""Generates the README's front-page figures as plain SVG, in DERPYBase Studio's visual language.

Every value in these figures comes from the invented five-row sample in starters/two-meanings.md
(rows R1 to R14) and from the reference kernel's test 5 (Dune's contract_end, learned 2026-03-01,
superseded 2026-06-01). They are illustrations of the idea, drawn by hand from those rows, not
screenshots of a built tool.

Usage: python make_front_figures.py   (writes ../same-total.svg, ../pipeline.svg, ../two-clocks.svg)
No dependencies beyond the Python standard library. The team runs it inside its sandbox: a host harness asks for one
figure at a time and only writes the bytes that come back.
"""
import os
from xml.sax.saxutils import escape

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
FONT = "Inter, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "'JetBrains Mono', Consolas, 'Courier New', monospace"

BG, BAR, CARD, EDGE = "#f6f4ef", "#17171c", "#ffffff", "#e4dfd5"
INK, MUTED, FAINT = "#1f2430", "#667085", "#98a2b3"
INDIGO, INDIGO_BG = "#4f46e5", "#eef0ff"
GREEN, GREEN_BG = "#0f9f6e", "#e7f6ef"
BLUE, BLUE_BG = "#1f6fb2", "#e8f1fa"
AMBER, AMBER_BG = "#c98a06", "#fdf4e1"
RED, RED_BG = "#c2412d", "#fdecea"
GREY_BG = "#f1efea"
RESULTS = {}   # file name -> SVG text


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("w()", "code/fork/docs/images/src/make_front_figures")
def w(text, size, bold=False):
    """Rough text width, used to size chips."""
    return len(text) * size * (0.61 if bold else 0.57)


class Svg:
    def __init__(self, width, height, title, desc):
        self.width, self.height = width, height
        self.parts = [
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" '
            'aria-labelledby="t d" font-family="%s">' % (width, height, width, height, FONT),
            "<title id=\"t\">%s</title>" % escape(title),
            "<desc id=\"d\">%s</desc>" % escape(desc),
            "<defs><filter id=\"sh\" x=\"-5%%\" y=\"-5%%\" width=\"110%%\" height=\"115%%\">"
            "<feDropShadow dx=\"0\" dy=\"3\" stdDeviation=\"5\" flood-color=\"#1f2430\" flood-opacity=\"0.16\"/></filter>"
            "<pattern id=\"hatch\" width=\"7\" height=\"7\" patternUnits=\"userSpaceOnUse\" patternTransform=\"rotate(45)\">"
            "<rect width=\"7\" height=\"7\" fill=\"%s\"/><line x1=\"0\" y1=\"0\" x2=\"0\" y2=\"7\" stroke=\"%s\" stroke-width=\"3\"/></pattern>"
            "<marker id=\"arr\" viewBox=\"0 0 10 10\" refX=\"8\" refY=\"5\" markerWidth=\"7\" markerHeight=\"7\" orient=\"auto\">"
            "<path d=\"M0,0 L10,5 L0,10 z\" fill=\"%s\"/></marker></defs>" % ("#c9c4f7", INDIGO, FAINT),
            '<rect width="%d" height="%d" fill="%s"/>' % (width, height, BG),
        ]

    def add(self, s):
        self.parts.append(s)

    def text(self, x, y, s, size=13, fill=INK, bold=False, anchor="start", mono=False, italic=False, spacing=None):
        attrs = 'x="%g" y="%g" font-size="%g" fill="%s"' % (x, y, size, fill)
        if bold:
            attrs += ' font-weight="600"'
        if anchor != "start":
            attrs += ' text-anchor="%s"' % anchor
        if mono:
            attrs += ' font-family="%s"' % MONO
        if italic:
            attrs += ' font-style="italic"'
        if spacing:
            attrs += ' letter-spacing="%g"' % spacing
        self.add("<text %s>%s</text>" % (attrs, escape(s)))

    def label(self, x, y, s):
        """A small uppercase section label, as Studio uses."""
        self.text(x, y, s.upper(), 11, MUTED, bold=True, spacing=0.8)

    def rect(self, x, y, wd, ht, fill=CARD, stroke=EDGE, r=10, sw=1, dash=None, shadow=False, opacity=None):
        a = 'x="%g" y="%g" width="%g" height="%g" rx="%g" fill="%s"' % (x, y, wd, ht, r, fill)
        if stroke:
            a += ' stroke="%s" stroke-width="%g"' % (stroke, sw)
        if dash:
            a += ' stroke-dasharray="%s"' % dash
        if shadow:
            a += ' filter="url(#sh)"'
        if opacity is not None:
            a += ' opacity="%g"' % opacity
        self.add("<rect %s/>" % a)

    def card(self, x, y, wd, ht, edge=None, shadow=False, fill=CARD, dash=None):
        self.rect(x, y, wd, ht, fill=fill, shadow=shadow, dash=dash)
        if edge:
            self.rect(x, y + 8, 4, ht - 16, fill=edge, stroke=None, r=2)

    def chip(self, x, y, s, fg=MUTED, bg=GREY_BG, size=11.5, bold=False, border=None):
        wd = w(s, size, bold) + 16
        self.rect(x, y - size - 3, wd, size + 9, fill=bg, stroke=border, r=(size + 9) / 2)
        self.text(x + 8, y + 1, s, size, fg, bold)
        return x + wd + 6

    def line(self, x1, y1, x2, y2, stroke=FAINT, sw=1.4, dash=None, arrow=False):
        a = 'x1="%g" y1="%g" x2="%g" y2="%g" stroke="%s" stroke-width="%g"' % (x1, y1, x2, y2, stroke, sw)
        if dash:
            a += ' stroke-dasharray="%s"' % dash
        if arrow:
            a += ' marker-end="url(#arr)"'
        self.add("<line %s/>" % a)

    def path(self, d, stroke=FAINT, sw=1.4, fill="none", dash=None, arrow=False):
        a = 'd="%s" stroke="%s" stroke-width="%g" fill="%s"' % (d, stroke, sw, fill)
        if dash:
            a += ' stroke-dasharray="%s"' % dash
        if arrow:
            a += ' marker-end="url(#arr)"'
        self.add("<path %s/>" % a)

    def mark(self, cx, cy, ok, held=False):
        """A round yes/no mark, like Studio's cell states."""
        if held:
            self.add('<circle cx="%g" cy="%g" r="10" fill="%s" stroke="%s"/>' % (cx, cy, AMBER_BG, AMBER))
            self.text(cx, cy + 4.5, "?", 13, AMBER, True, "middle")
        elif ok:
            self.add('<circle cx="%g" cy="%g" r="10" fill="%s"/>' % (cx, cy, GREEN))
            self.path("M%g,%g l3.6,3.8 l7,-7.4" % (cx - 5.4, cy + 0.2), stroke="#fff", sw=2.4)
        else:
            self.add('<circle cx="%g" cy="%g" r="10" fill="%s" stroke="%s"/>' % (cx, cy, GREY_BG, "#d6d1c7"))
            self.path("M%g,%g l7,7 M%g,%g l-7,7" % (cx - 3.5, cy - 3.5, cx + 3.5, cy - 3.5), stroke=FAINT, sw=2)

    def topbar(self, crumb, tag="ILLUSTRATION"):
        self.rect(0, 0, self.width, 46, fill=BAR, stroke=None, r=0)
        self.text(20, 29, "DERPYBase", 16, "#ffffff", True)
        self.text(112, 29, crumb, 13, "#a3a8b8")
        x = 112 + w(crumb, 13) + 14
        self.rect(x, 14, w(tag, 11, True) + 18, 20, fill="#f5c542", stroke=None, r=5)
        self.text(x + 9, 28.5, tag, 11, "#3b2f00", True)

    def footer(self, s):
        self.text(20, self.height - 16, s, 11.5, MUTED)

    def save(self, name):
        self.add("</svg>")
        RESULTS[name] = "\n".join(self.parts) + "\n"


# ---------------------------------------------------------------------------------------------
# Figure 1: same total, different people (the five-row example, shown rather than told)
# ---------------------------------------------------------------------------------------------
def same_total():
    s = Svg(1200, 790, "Same total, different people",
            "Two dashboard tiles both say 3 active customers. Sales counts Aster, Cobalt and Elm, who ordered on or after "
            "1 April 2026. Support counts Aster, Birch and Elm, whose contracts run past the 30 June report date. A table "
            "shows each of the five invented customers with both marks and the reason for each. A tooltip for Cobalt shows "
            "the rows behind its Support mark: its blank contract end, and the approved rule R2 that declares what a blank "
            "means; without that rule the blank would be held, not guessed. A decision card, D-1, asks the owners to adopt "
            "one definition or rename one measure; until then both measures stay separate.")
    s.topbar("active customers  ·  the five-row sample")
    s.text(20, 84, "Same total, different people", 24, INK, True)
    s.text(20, 108, "Two dashboards both say 3 active customers. Open the tiles and the store shows who is behind each number, and why.", 14, MUTED)

    # KPI tiles
    for i, (who, rule, names, colour) in enumerate([("Sales", "R1", "Aster  ·  Cobalt  ·  Elm", BLUE),
                                                    ("Support", "R2", "Aster  ·  Birch  ·  Elm", GREEN)]):
        x = 20 + i * 262
        s.card(x, 128, 250, 128, edge=colour)
        s.label(x + 18, 152, "Active customers · " + who)
        s.text(x + 18, 200, "3", 44, INK, True)
        s.text(x + 52, 198, "as of 30 June 2026", 12.5, MUTED)
        cx = s.chip(x + 18, 226, "approved", GREEN, GREEN_BG)
        cx = s.chip(cx, 226, "owner: " + who)
        s.chip(cx, 226, rule, INDIGO, INDIGO_BG, bold=True)
        s.text(x + 18, 246, names, 12.5, INK)
    # the warning callout
    s.card(544, 128, 636, 128, edge=AMBER, fill="#fffaf0")
    s.label(564, 152, "What matching captions hide")
    s.text(564, 180, "Same caption, same number, different customers.", 16, INK, True)
    s.text(564, 204, "Birch counts only for Support, and Cobalt only for Sales. A dashboard that just said", 13.5, INK)
    s.text(564, 223, "“3” would hide both. DERPYBase keeps the two measures apart, each naming its", 13.5, INK)
    s.text(564, 242, "definition, until their owners decide (D-1, below).", 13.5, INK)

    # the table of customers
    s.card(20, 274, 690, 364)
    s.label(40, 300, "Who counts, and why  ·  report date 30 June 2026")
    cols = [(40, "Customer"), (238, "last_order"), (350, "contract_end"), (476, "Sales  (R1)"), (600, "Support  (R2)")]
    for x, h in cols:
        s.text(x, 328, h, 12, MUTED, True, mono=(h in ("last_order", "contract_end")))
    s.line(36, 338, 694, 338, EDGE, 1)
    rows = [
        ("Aster Bakery", "2026-06-12", "2026-12-31", True, "ordered 12 Jun", True, "runs to Dec", False),
        ("Birch & Co", "2026-02-03", "2027-01-31", False, "last order 3 Feb", True, "runs to Jan", True),
        ("Cobalt Studio", "2026-05-20", "(blank)", True, "ordered 20 May", False, "blank = none (R2)", True),
        ("Dune Outfitters", "2025-11-01", "2026-03-31", False, "last order Nov", False, "ended 31 Mar", False),
        ("Elm Street Florist", "2026-04-15", "2026-09-30", True, "ordered 15 Apr", True, "runs to Sep", False),
    ]
    y = 344
    for name, lo, ce, sa, sar, su, sur, differs in rows:
        if differs:
            s.rect(30, y + 2, 670, 48, fill=INDIGO_BG, stroke=None, r=7)
        s.text(40, y + 31, name, 13.5, INK, differs)
        if differs:
            s.chip(40 + w(name, 13.5, True) + 10, y + 31, "differs", INDIGO, "#ffffff", 10.5, True, INDIGO)
        s.text(238, y + 31, lo, 12.5, INK, mono=True)
        s.text(350, y + 31, ce, 12.5, MUTED if ce == "(blank)" else INK, mono=True, italic=(ce == "(blank)"))
        s.mark(486, y + 19, sa)
        s.text(502, y + 23.5, "yes" if sa else "no", 12.5, INK if sa else MUTED, sa)
        s.text(476, y + 42, sar, 11, MUTED)
        s.mark(610, y + 19, su)
        s.text(626, y + 23.5, "yes" if su else "no", 12.5, INK if su else MUTED, su)
        s.text(600, y + 42, sur, 11, MUTED)
        y += 52
    s.text(40, 626, "Totals:  Sales 3  ·  Support 3.   Rows R4–R13 in the saved store.", 12, MUTED)

    # the tooltip for Cobalt
    tx, ty, tw, th = 730, 274, 450, 364
    s.path("M%g,%g L%g,%g L%g,%g z" % (tx, 466, tx - 12, 476, tx, 486), stroke=EDGE, fill=CARD)
    s.card(tx, ty, tw, th, shadow=True)
    s.text(tx + 18, ty + 30, "Cobalt Studio  ·  Support", 16, INK, True)
    cx = s.chip(tx + 18, ty + 56, "not active", RED, RED_BG, bold=True)
    cx = s.chip(cx, ty + 56, "rule R2 approved", GREEN, GREEN_BG)
    s.chip(cx, ty + 56, "source: sample row 3", BLUE, BLUE_BG)
    s.text(tx + 18, ty + 84, "Support counts a contract that hasn't ended by the report date.", 13, INK)
    s.text(tx + 18, ty + 102, "Cobalt's contract_end is blank, and R2 says a blank means no", 13, INK)
    s.text(tx + 18, ty + 120, "recorded contract. A declared meaning isn't a guess.", 13, INK)
    s.label(tx + 18, ty + 148, "Rows behind it")
    ry = ty + 158
    for rid, thing, attr, val in [("R8", "cust:cobalt", "last_order", "2026-05-20"),
                                  ("R9", "cust:cobalt", "contract_end", "(blank)"),
                                  ("R2", "term:support", "meaning", "blank = none")]:
        s.rect(tx + 18, ry, tw - 36, 26, fill="#faf9f6", stroke=EDGE, r=5)
        s.text(tx + 26, ry + 17.5, rid, 11.5, INDIGO, True, mono=True)
        s.text(tx + 56, ry + 17.5, thing, 11.5, INK, mono=True)
        s.text(tx + 214, ry + 17.5, attr, 11.5, MUTED, mono=True)
        s.text(tx + 316, ry + 17.5, val, 11.5, INK, mono=True)
        ry += 30
    s.rect(tx + 18, ry + 6, tw - 36, 50, fill=AMBER_BG, stroke=None, r=6)
    s.rect(tx + 18, ry + 6, 3, 50, fill=AMBER, stroke=None, r=1)
    s.text(tx + 30, ry + 26, "Without R2, R9 would be held, not guessed: a blank could also", 12.5, INK)
    s.text(tx + 30, ry + 45, "mean “no end date”, which would make Support 4.", 12.5, INK)
    bx = tx + 18
    for b in ("Field page", "Rows behind it", "Decision D-1"):
        bw = w(b, 12.5) + 22
        s.rect(bx, ty + th - 40, bw, 26, fill=CARD, stroke=EDGE, r=6)
        s.text(bx + 11, ty + th - 22, b, 12.5, INK)
        bx += bw + 8

    # the decision card
    s.card(20, 656, 1160, 96, edge=INDIGO)
    cx = s.chip(40, 684, "D-1  ·  open", INDIGO, INDIGO_BG, bold=True)
    s.text(cx + 4, 684, "proposed by the assistant, for the Sales and Support owners:  adopt one definition, or rename one measure?", 13.5, INK, True)
    opts = [("A", "Adopt Sales's rule", "Support tile becomes Aster, Cobalt, Elm"),
            ("B", "Adopt Support's rule", "Sales tile becomes Aster, Birch, Elm"),
            ("C", "Keep both, renamed", "“Ordering” and “Contracted” customers")]
    ox = 40
    for k, head, sub in opts:
        s.rect(ox, 698, 362, 42, fill="#faf9f6", stroke=EDGE, r=7)
        s.text(ox + 12, 724, k, 14, INDIGO, True)
        s.text(ox + 32, 716, head, 12.5, INK, True)
        s.text(ox + 32, 732, sub, 11.5, MUTED)
        ox += 372
    s.footer("Invented data, from starters/two-meanings.md (rows R1–R14). An illustration of the idea, drawn from those rows; not a screenshot of a built tool.")
    s.save("same-total.svg")


# ---------------------------------------------------------------------------------------------
# Figure 2: one road, with every step on the record
# ---------------------------------------------------------------------------------------------
def pipeline():
    s = Svg(1200, 800, "One road, with every step on the record",
            "The five invented customer rows and two pasted definitions enter on the left. A gate checks each value against "
            "a small dictionary and writes a receipt: 13 rows admitted, none held, none refused; a dashed what-if card shows "
            "that without rule R2 the blank contract end would have been held. The store holds tall rows, each with its "
            "source, how it got there and its approval. Views come out on the right: two dashboard tiles that name their "
            "definitions, a glossary page, and an assistant's answer that cites its rows. A strip along the bottom traces the "
            "Sales tile's 3 back through its definition, its rows and the gate receipt to the source rows.")
    s.topbar("the road  ·  sources → gate → store → views")
    s.text(20, 84, "One road, with every step on the record", 24, INK, True)
    s.text(20, 108, "The same five invented customers, followed from the pasted rows to the answers. Every step says what it read, what it wrote and how it was checked.", 14, MUTED)

    colx = [20, 318, 606, 916]
    heads = [("1", "Sources", "what arrives, untouched"), ("2", "Gate", "admit · hold · refuse"),
             ("3", "Store", "tall rows, never overwritten"), ("4", "Views", "made from the store")]
    widths = [280, 270, 292, 264]
    for (n, h, sub), x, wd in zip(heads, colx, widths):
        s.add('<circle cx="%g" cy="%g" r="12" fill="%s"/>' % (x + 12, 140, INDIGO))
        s.text(x + 12, 144.5, n, 12.5, "#fff", True, "middle")
        s.text(x + 32, 145, h, 16, INK, True)
        s.text(x + 32 + w(h, 16, True) + 8, 145, sub, 12.5, MUTED)
    for x in (300, 588, 898):
        s.line(x, 140, x + 14, 140, FAINT, 1.6, arrow=True)

    # 1. sources
    x = colx[0]
    s.card(x, 162, 280, 196)
    s.label(x + 16, 186, "customers.csv  ·  pasted")
    csv = ["customer,last_order,contract_end", "Aster Bakery,2026-06-12,2026-12-31", "Birch & Co,2026-02-03,2027-01-31",
           "Cobalt Studio,2026-05-20,", "Dune Outfitters,2025-11-01,2026-03-31", "Elm Street Florist,2026-04-15,2026-09-30"]
    for i, l in enumerate(csv):
        s.text(x + 16, 212 + i * 22, l, 10.6, MUTED if i == 0 else INK, mono=True)
    s.rect(x + 16 + w("Cobalt Studio,2026-05-20,", 10.6) - 6, 212 + 3 * 22 - 13, 16, 17, fill="none", stroke=AMBER, r=3, sw=1.6)
    s.text(x + 16, 346, "a blank: what does it mean?", 11, AMBER, True)
    s.card(x, 372, 280, 128)
    s.label(x + 16, 396, "Two definitions  ·  pasted")
    s.text(x + 16, 420, "Sales: ordered on or after 1 April,", 12.5, INK)
    s.text(x + 16, 438, "up to the report date (30 June).", 12.5, INK)
    s.text(x + 16, 464, "Support: contract not ended by the", 12.5, INK)
    s.text(x + 16, 482, "report date; a blank means none.", 12.5, INK)

    # 2. gate
    x = colx[1]
    s.card(x, 162, 270, 196)
    s.label(x + 16, 186, "Dictionary v1  ·  checks")
    checks = [("customer", "a known name"), ("last_order", "a date"), ("contract_end", "a date, or a blank"),
              ("", "whose meaning is declared (R2)"), ("pipeline", "its own checks pass")]
    yy = 214
    for k, v in checks:
        if k:
            s.mark(x + 26, yy - 4, True)
            s.text(x + 44, yy, k, 11.5, INK, True, mono=True)
            s.text(x + 44 + w(k, 11.5) + 10, yy, v, 12, INK)
        else:
            s.text(x + 44, yy - 8, v, 12, INK)
            yy -= 8
        yy += 30
    s.card(x, 372, 270, 128, edge=GREEN)
    s.label(x + 18, 396, "Receipt G-1")
    s.text(x + 18, 428, "13", 26, INK, True)
    s.text(x + 56, 426, "rows admitted", 13, INK)
    for i in range(13):
        s.rect(x + 18 + i * 18.5, 440, 15, 14, fill=GREEN, stroke=None, r=3)
    s.text(x + 18, 476, "0 held  ·  0 refused  ·  dictionary v1", 12, MUTED)
    s.text(x + 18, 493, "rules R1, R2 approved by their owners", 12, MUTED)
    s.card(x, 514, 270, 106, fill="#fffdf7", dash="5 4")
    s.label(x + 16, 538, "What if R2 didn't exist?")
    s.mark(x + 26, 560, False, held=True)
    s.text(x + 44, 564, "R9 held:", 12.5, AMBER, True)
    s.text(x + 104, 564, "“blank could mean no", 12.5, INK)
    s.text(x + 44, 582, "contract, or no end date”. Nothing is", 12.5, INK)
    s.text(x + 44, 600, "guessed: Support shows 3, plus 1 held.", 12.5, INK)

    # 3. store
    x = colx[2]
    s.card(x, 162, 292, 458)
    s.label(x + 16, 186, "The store  ·  one fact per row")
    hdr = [(16, "id"), (48, "thing"), (132, "attribute"), (222, "value")]
    for dx, h in hdr:
        s.text(x + dx, 210, h, 10.5, MUTED, True, mono=True)
    s.line(x + 12, 217, x + 280, 217, EDGE, 1)
    store = [("R1", "term:sales", "meaning", "≥ 1 Apr"), ("R2", "term:support", "meaning", "not ended"),
             ("R4", "cust:aster", "last_order", "2026-06-12"), ("R5", "cust:aster", "contract_end", "2026-12-31"),
             ("R6", "cust:birch", "last_order", "2026-02-03"), ("R7", "cust:birch", "contract_end", "2027-01-31"),
             ("R8", "cust:cobalt", "last_order", "2026-05-20"), ("R9", "cust:cobalt", "contract_end", "(blank)"),
             ("…", "", "", ""), ("R14", "decision:D-1", "status", "open")]
    yy = 236
    for rid, th, at, va in store:
        if rid == "R9":
            s.rect(x + 8, yy - 15, 276, 21, fill=AMBER_BG, stroke=None, r=4)
        s.text(x + 16, yy, rid, 10.5, INDIGO, True, mono=True)
        s.text(x + 48, yy, th, 10.5, INK, mono=True)
        s.text(x + 132, yy, at, 10.5, MUTED, mono=True)
        s.text(x + 222, yy, va[:13], 10.5, INK, mono=True)
        yy += 25
    s.line(x + 12, yy - 10, x + 280, yy - 10, EDGE, 1)
    s.label(x + 16, yy + 12, "And on every row")
    tags = [("source", "sample row 3", BLUE, BLUE_BG), ("origin", "supplied", INK, GREY_BG),
            ("approval", "approved", GREEN, GREEN_BG), ("clocks", "true when · learned when", INDIGO, INDIGO_BG)]
    yy += 38
    for k, v, fg, bg in tags:
        s.text(x + 16, yy, k, 11.5, MUTED, mono=True)
        s.chip(x + 88, yy, v, fg, bg, 11)
        yy += 26
    s.text(x + 16, yy + 2, "Corrections sit beside the original.", 12, MUTED)

    # 4. views
    x = colx[3]
    s.card(x, 162, 264, 132)
    s.label(x + 16, 186, "Dashboard")
    for i, (who, rule, colour) in enumerate([("Sales", "R1", BLUE), ("Support", "R2", GREEN)]):
        bx = x + 16 + i * 120
        s.rect(bx, 198, 110, 82, fill="#faf9f6", stroke=EDGE, r=8)
        s.rect(bx, 206, 3, 66, fill=colour, stroke=None, r=1)
        s.text(bx + 12, 220, who, 11.5, MUTED, True)
        s.text(bx + 12, 254, "3", 28, INK, True)
        s.chip(bx + 34, 252, rule, INDIGO, INDIGO_BG, 10.5)
        s.text(bx + 12, 272, "names its rule", 10.5, MUTED)
    s.card(x, 308, 264, 140)
    s.label(x + 16, 332, "Glossary page")
    s.text(x + 16, 356, "Active customer (Support)", 13.5, INK, True)
    cx = s.chip(x + 16, 380, "approved", GREEN, GREEN_BG, 11)
    s.chip(cx, 380, "owner: Support", MUTED, GREY_BG, 11)
    s.text(x + 16, 404, "Contract not ended by the report", 12, INK)
    s.text(x + 16, 420, "date; a blank means none.  (R2)", 12, INK)
    s.text(x + 16, 438, "Used by: Support tile  ·  open: D-1", 11.5, MUTED)
    s.card(x, 462, 264, 158)
    s.label(x + 16, 486, "Assistant")
    s.rect(x + 60, 496, 190, 30, fill=INDIGO, stroke=None, r=12)
    s.text(x + 72, 516, "Why isn't Birch active for Sales?", 11.5, "#ffffff")
    s.rect(x + 14, 536, 236, 72, fill=GREY_BG, stroke=None, r=12)
    s.text(x + 26, 556, "Its last order was 3 February,", 12, INK)
    s.text(x + 26, 573, "before the 1 April window.", 12, INK)
    cx = s.chip(x + 26, 597, "R6", INDIGO, "#ffffff", 10.5, True, INDIGO)
    s.chip(cx, 597, "R1", INDIGO, "#ffffff", 10.5, True, INDIGO)

    # arrows between columns (data flow)
    for x1, x2, y in [(300, 318, 262), (300, 318, 436), (588, 606, 436), (588, 606, 262), (898, 916, 228), (898, 916, 378), (898, 916, 540)]:
        s.line(x1, y, x2 - 2, y, FAINT, 1.6, arrow=True)

    # lineage strip
    s.card(20, 640, 1160, 112, edge=INDIGO)
    s.label(40, 666, "Trace one number back to its source cells")
    steps = [("Sales tile", "3", INK), ("definition", "R1", INDIGO), ("rows", "R4 · R8 · R12", INDIGO),
             ("gate receipt", "G-1", GREEN), ("source", "sample rows 1, 3, 5", BLUE)]
    sx = 40
    for i, (k, v, colour) in enumerate(steps):
        bw = max(w(v, 15, True), w(k, 11.5)) + 34
        s.rect(sx, 680, bw, 54, fill="#faf9f6", stroke=EDGE, r=8)
        s.text(sx + 14, 700, k, 11.5, MUTED)
        s.text(sx + 14, 722, v, 15, colour, True)
        sx += bw
        if i < len(steps) - 1:
            s.line(sx + 6, 707, sx + 34, 707, INDIGO, 1.6, arrow=True)
            sx += 40
    s.text(sx + 24, 702, "Ask “where did this 3 come from?”", 13, INK, True)
    s.text(sx + 24, 722, "and every hop is a row you can read.", 13, INK)
    s.footer("Invented data, from starters/two-meanings.md. An illustration of the pattern (proposed); the reference kernel in kernel/ runs its gate, store and receipts in code.")
    s.save("pipeline.svg")


# ---------------------------------------------------------------------------------------------
# Figure 3: two clocks
# ---------------------------------------------------------------------------------------------
def two_clocks():
    s = Svg(1200, 760, "Two clocks: when it was true, and when we learned it",
            "Dune Outfitters' contract ended on 31 March, but the contract system only said so on 1 June. Before that, "
            "the store believed the contract ran to 31 December. Two bar charts of Support's active customers by month "
            "show the difference: as believed on 10 April, March and April had 4 (April still in progress, May and June "
            "not yet known); as believed now, March has 4 and April, May and June have 3, with a dashed outline where April "
            "used to be 4. The rows behind it show both versions of Dune's contract end: the old value, learned 1 March and "
            "superseded 1 June, kept; the new value, learned 1 June. A restatement card ties April's change from 4 to 3 to "
            "the 1 June update, and the April report stays as it was sent.")
    s.topbar("the store  ·  two clocks on every row")
    s.text(20, 84, "Two clocks: when it was true, and when we learned it", 24, INK, True)
    s.text(20, 108, "Dune Outfitters' contract ended on 31 March. The contract system only told us on 1 June. Nothing is overwritten, so both answers stay askable.", 14, MUTED)

    stats = [("4 → 3", "April's Support count, before and after"), ("1", "restatement, tied to its cause"),
             ("0", "rows overwritten"), ("2", "versions of Dune's contract_end, both kept")]
    sx = 20
    for big, small in stats:
        bw = max(w(small, 12.5) + 36, 150)
        s.card(sx, 128, bw, 76)
        s.text(sx + 18, 166, big, 26, INK, True)
        s.text(sx + 18, 190, small, 12.5, MUTED)
        sx += bw + 14

    def panel(x, y, title, chosen, bars, ghost=None):
        s.card(x, y, 570, 290)
        s.label(x + 20, y + 28, "Support's active customers by month")
        cx = s.text(x + 20, y + 60, "Believed at", 13.5, INK, True)
        bx = x + 112
        for c in ("10 April", "10 July", "now"):
            bw = w(c, 13) + 24
            sel = (c == chosen)
            s.rect(bx, y + 43, bw, 26, fill=INDIGO_BG if sel else CARD, stroke=INDIGO if sel else EDGE, r=6)
            s.text(bx + 12, y + 61, c, 13, INDIGO if sel else INK, sel)
            bx += bw + 8
        s.text(x + 550, y + 61, title, 12, MUTED, anchor="end")
        base, unit = y + 238, 30
        s.line(x + 24, base, x + 546, base, EDGE, 1)
        for i, (month, val, state) in enumerate(bars):
            bxx = x + 46 + i * 128
            if state == "unknown":
                s.rect(bxx, base - 4 * unit, 84, 4 * unit, fill="none", stroke="#cfcac0", r=4, dash="4 4")
                s.text(bxx + 42, base - 2 * unit + 4, "not yet", 12, FAINT, anchor="middle")
            else:
                fill = "url(#hatch)" if state == "open" else INDIGO
                s.rect(bxx, base - val * unit, 84, val * unit, fill=fill, stroke=None, r=4)
                top = max(val, (ghost or {}).get(month, 0))
                s.text(bxx + 42, base - top * unit - 8, str(val), 14, INK, True, "middle")
            if ghost and month in ghost:
                g = ghost[month]
                s.rect(bxx, base - g * unit, 84, g * unit, fill="none", stroke=RED, r=4, dash="5 4", sw=1.6)
                s.text(bxx + 90, base - g * unit + 14, "was " + str(g), 11.5, RED, True)
            s.text(bxx + 42, base + 20, month, 12.5, INK, anchor="middle")
        return None

    panel(20, 222, "the store on 10 April", "10 April",
          [("March", 4, "done"), ("April", 4, "open"), ("May", 0, "unknown"), ("June", 0, "unknown")])
    panel(610, 222, "the store today", "now",
          [("March", 4, "done"), ("April", 3, "done"), ("May", 3, "done"), ("June", 3, "done")], ghost={"April": 4})
    s.text(20, 530, "Solid: settled at that time.   Hatched: the month was still in progress.   Dashed red: what an earlier belief said.", 12, MUTED)

    # rows behind it
    s.card(20, 546, 700, 172)
    s.label(40, 572, "The rows behind it  ·  cust:dune  contract_end")
    cols = [(40, "value"), (160, "learned (recorded time)"), (350, "superseded"), (470, "batch"), (546, "status")]
    for x, h in cols:
        s.text(x, 598, h, 11.5, MUTED, True)
    s.line(36, 606, 704, 606, EDGE, 1)
    rows = [("2026-12-31", "2026-03-01", "2026-06-01", "b5", "kept, not deleted", MUTED, GREY_BG),
            ("2026-03-31", "2026-06-01", "—", "b6", "current", GREEN, GREEN_BG)]
    yy = 634
    for v, l, sup, b, st, fg, bg in rows:
        s.text(40, yy, v, 13, INK if st == "current" else MUTED, st == "current", mono=True)
        s.text(160, yy, l, 13, INK, mono=True)
        s.text(350, yy, sup, 13, INK, mono=True)
        s.text(470, yy, b, 13, INK, mono=True)
        s.chip(546, yy, st, fg, bg, 11.5, True)
        yy += 34
    s.text(40, 704, "Ask “what did we believe on 10 April?” and the store answers 2026-12-31, from the kept row.", 12.5, INK)

    # restatement card
    s.card(740, 546, 440, 172, edge=AMBER, fill="#fffaf0")
    cx = s.chip(760, 576, "Restatement S-1", AMBER, AMBER_BG, bold=True)
    s.text(760, 606, "April's Support count: 4 → 3", 16, INK, True)
    s.text(760, 630, "Cause: the 1 June contract update (batch b6).", 13, INK)
    s.text(760, 650, "Dune's contract had ended on 31 March.", 13, INK)
    s.text(760, 680, "The April report isn't wrong and isn't erased.", 13, INK, True)
    s.text(760, 700, "It was right about what we knew in April.", 13, INK)
    s.footer("Invented data. The two versions and their dates are the reference kernel's test 5 (kernel/test_derpybase_mini.py); believed(T, D) asks the two-clock question. Illustration, not a screenshot.")
    s.save("two-clocks.svg")


FIGURES = {"same-total.svg": same_total, "pipeline.svg": pipeline, "two-clocks.svg": two_clocks}

if __name__ == "__main__":
    for name, make in FIGURES.items():
        make()
        with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(RESULTS[name])
    print("wrote " + ", ".join(FIGURES))
