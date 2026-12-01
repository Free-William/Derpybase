"""Two light-hearted figures for the front page, drawn from scratch as plain SVG.

They nod to two well-known internet jokes in their own original drawings: the astronauts looking at a planet
("Wait... it's all rows?" / "Always has been."), and a learner who suddenly knows everything once a cartridge is
plugged in. No meme image, film still or character likeness is copied; the people here are simple, original
astronauts and a small round assistant.

The joke is kept true to the design: the store isn't literally one table. Facts, definitions and links are rows
in one tall store; holds, decisions and receipts are rows beside it. Hence "it's all rows".

Standard library only. The team runs it inside its sandbox, one figure at a time.
"""
import math
from xml.sax.saxutils import escape

FONT = "Inter, 'Segoe UI', Helvetica, Arial, sans-serif"
HAND = "'Comic Neue', 'Comic Sans MS', 'Segoe Print', 'Chalkboard SE', " + FONT
MONO = "'JetBrains Mono', Consolas, 'Courier New', monospace"
RESULTS = {}


class Svg:
    def __init__(self, w, h, title, desc, bg):
        self.p = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" '
                  'aria-labelledby="t d" font-family="%s">' % (w, h, w, h, FONT),
                  "<title id=\"t\">%s</title>" % escape(title), "<desc id=\"d\">%s</desc>" % escape(desc),
                  '<defs><filter id="crayon" x="-5%" y="-5%" width="110%" height="110%">'
                  '<feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="2" seed="7" result="n"/>'
                  '<feDisplacementMap in="SourceGraphic" in2="n" scale="2.6"/></filter>'
                  '<clipPath id="planet"><circle cx="300" cy="300" r="175"/></clipPath></defs>',
                  '<rect width="%d" height="%d" fill="%s"/>' % (w, h, bg)]

    def add(self, s):
        self.p.append(s)

    def text(self, x, y, s, size=16, fill="#1f2430", bold=False, anchor="start", font=None, italic=False):
        a = 'x="%g" y="%g" font-size="%g" fill="%s"' % (x, y, size, fill)
        if bold:
            a += ' font-weight="700"'
        if anchor != "start":
            a += ' text-anchor="%s"' % anchor
        if font:
            a += " font-family=\"%s\"" % font
        if italic:
            a += ' font-style="italic"'
        self.add("<text %s>%s</text>" % (a, escape(s)))

    def bubble(self, x, y, w, h, tail_x, tail_y, lines, size=22):
        """A hand-drawn speech bubble with its tail pointing at (tail_x, tail_y)."""
        cx = x + w / 2
        self.add('<g filter="url(#crayon)"><rect x="%g" y="%g" width="%g" height="%g" rx="22" fill="#ffffff" stroke="#1f2430" stroke-width="3"/>'
                 '<path d="M%g,%g L%g,%g L%g,%g" fill="#ffffff" stroke="#1f2430" stroke-width="3" stroke-linejoin="round"/>'
                 '<path d="M%g,%g L%g,%g" stroke="#ffffff" stroke-width="5"/></g>'
                 % (x, y, w, h, cx - 18, y + h - 1, tail_x, tail_y, cx + 18, y + h - 1, cx - 15, y + h - 1, cx + 15, y + h - 1))
        for i, l in enumerate(lines):
            self.text(cx, y + 36 + i * (size + 8), l, size, "#1f2430", True, "middle", HAND)

    def astronaut(self, x, y, scale=1.0, facing=-1, holding=None):
        """An original, round, friendly astronaut. (x, y) is the helmet centre."""
        s, f = scale, facing
        g = ['<g filter="url(#crayon)" transform="translate(%g,%g) scale(%g)">' % (x, y, s)]
        g.append('<rect x="%g" y="20" width="34" height="62" rx="9" fill="#d9dde6" stroke="#1f2430" stroke-width="3"/>' % (-f * 34 - 17))
        g.append('<rect x="-38" y="32" width="76" height="92" rx="30" fill="#f4f6fa" stroke="#1f2430" stroke-width="3"/>')
        g.append('<rect x="-30" y="118" width="24" height="44" rx="10" fill="#f4f6fa" stroke="#1f2430" stroke-width="3"/>')
        g.append('<rect x="6" y="118" width="24" height="44" rx="10" fill="#f4f6fa" stroke="#1f2430" stroke-width="3"/>')
        g.append('<rect x="-16" y="56" width="32" height="22" rx="5" fill="#4f46e5" stroke="#1f2430" stroke-width="2.5"/>')
        g.append('<circle cx="-7" cy="67" r="3" fill="#f5c542"/><circle cx="4" cy="67" r="3" fill="#13a37a"/>')
        g.append('<path d="M%g,58 q%g,26 %g,44" fill="none" stroke="#1f2430" stroke-width="13" stroke-linecap="round"/>' % (f * 34, f * 28, f * 18))
        g.append('<path d="M%g,58 q%g,26 %g,44" fill="none" stroke="#f4f6fa" stroke-width="8" stroke-linecap="round"/>' % (f * 34, f * 28, f * 18))
        g.append('<circle cx="0" cy="0" r="46" fill="#f4f6fa" stroke="#1f2430" stroke-width="3"/>')
        g.append('<ellipse cx="%g" cy="2" rx="31" ry="25" fill="#1e2a52" stroke="#1f2430" stroke-width="2.5"/>' % (f * 6))
        g.append('<ellipse cx="%g" cy="-8" rx="10" ry="6" fill="#ffffff" opacity="0.75"/>' % (f * 15))
        if holding:
            g.append('<g transform="translate(%g,82) rotate(%g)"><rect x="-26" y="-34" width="52" height="64" rx="5" fill="#fffaf0" stroke="#1f2430" stroke-width="2.5"/>'
                     '<rect x="-10" y="-40" width="20" height="10" rx="3" fill="#c98a06" stroke="#1f2430" stroke-width="2"/>'
                     '<line x1="-17" y1="-14" x2="17" y2="-14" stroke="#98a2b3" stroke-width="2.5"/>'
                     '<line x1="-17" y1="-2" x2="17" y2="-2" stroke="#98a2b3" stroke-width="2.5"/>'
                     '<line x1="-17" y1="10" x2="8" y2="10" stroke="#98a2b3" stroke-width="2.5"/>'
                     '<text x="0" y="24" font-size="10" font-weight="700" fill="#1f2430" text-anchor="middle" font-family="%s">%s</text></g>'
                     % (f * 52, f * -8, MONO, escape(holding)))
        g.append("</g>")
        self.add("".join(g))

    def save(self, name):
        self.add("</svg>")
        RESULTS[name] = "\n".join(self.p) + "\n"


def always_has_been():
    s = Svg(1000, 560, "Wait... it's all rows? Always has been.",
            "An original cartoon. Two friendly astronauts float in space beside a planet whose surface is made of "
            "table rows: a customer's last order, a rule saying what a blank means, a link from a ticket to an incident, "
            "an open decision and a hold with its reason. The nearer astronaut asks, \"Wait... it's all rows?\" The one "
            "behind, holding a clipboard marked with a gate receipt, answers, \"Always has been.\" A caption says the "
            "facts, definitions and links live in one tall store, with holds, decisions and receipts as rows beside it.",
            "#0e1230")
    # background dots for space, deterministic
    for i in range(70):
        x, y = (i * 137.5) % 1000, (i * 61.3 + (i % 7) * 23) % 520
        r = 0.8 + (i % 3) * 0.6
        s.add('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#ffffff" opacity="%.2f"/>' % (x, y, r, 0.35 + (i % 4) * 0.15))
    # the planet made of rows
    s.add('<g clip-path="url(#planet)">')
    rows = [("cust:aster", "last_order", "2026-06-12", "approved"), ("term:support", "meaning", "blank = none", "R2"),
            ("ticket:417", "part_of", "incident:9", "link"), ("decision:D-1", "status", "open", "proposed"),
            ("cust:cobalt", "contract_end", "(blank)", "R9"), ("hold:R9", "reason", "two meanings", "held"),
            ("cust:dune", "contract_end", "2026-03-31", "learned 1 Jun"), ("receipt:G-1", "admitted", "13 rows", "gate"),
            ("rule:R1", "window", "from 1 Apr", "approved"), ("cust:birch", "last_order", "2026-02-03", "approved"),
            ("link:L-4", "rule", "R-REBILL-LINK", "v2"), ("cust:elm", "contract_end", "2026-09-30", "approved"),
            ("decision:D-2", "decided_by", "Support owner", "approved"), ("view:tile", "reads", "R2", "generated")]
    colours = ["#2d6cdf", "#2a5fc4", "#13a37a", "#118f6b", "#4f46e5", "#4339c6", "#c98a06"]
    for i, (a, b, c, d) in enumerate(rows):
        y = 125 + i * 26
        s.add('<rect x="120" y="%d" width="360" height="26" fill="%s"/>' % (y, colours[i % len(colours)]))
        s.text(132, y + 18, "%-13s %-12s %-14s %s" % (a, b, c, d), 12, "#ffffff", font=MONO)
    s.add("</g>")
    s.add('<g filter="url(#crayon)"><circle cx="300" cy="300" r="175" fill="none" stroke="#1f2430" stroke-width="4"/>'
          '<circle cx="300" cy="300" r="181" fill="none" stroke="#9fb7ff" stroke-width="2" opacity="0.5"/></g>')
    s.add('<ellipse cx="240" cy="200" rx="70" ry="30" fill="#ffffff" opacity="0.13" transform="rotate(-25 240 200)"/>')
    # astronauts
    s.astronaut(615, 262, 1.3, facing=-1)
    s.astronaut(862, 214, 1.42, facing=-1, holding="G-1")
    s.bubble(492, 36, 250, 104, 596, 194, ["Wait…", "it's all rows?"], 26)
    s.bubble(762, 18, 226, 70, 846, 142, ["Always has been."], 24)
    s.text(500, 518, "Facts, definitions and links: rows in one tall store. Holds, decisions and receipts: rows beside it.", 15, "#d6dcff", False, "middle")
    s.text(500, 541, "Rules are rows too. That's why any number can be traced back to the cells it came from.", 13, "#9aa3c7", False, "middle", italic=True)
    s.save("always-has-been.svg")


def i_know_the_decisions():
    s = Svg(1000, 560, "I know the decisions.",
            "An original two-panel cartoon. In the first panel, a small round assistant sits in a big armchair while a "
            "cartridge labelled with a saved store (fourteen rows, decision D-1 open) slides into a slot on its head; its "
            "eyes go wide and it says, \"I know the decisions.\" In the second panel, a person with a mug says, "
            "\"Show me.\" The assistant answers from the rows: Birch isn't active for Sales because its last order was 3 "
            "February, before the 1 April window, citing rows R6 and R1, and decision D-1 is still open, row R14. A "
            "caption says any assistant can pick up a saved store and start from the same facts, decisions and open "
            "questions, knowing what is in the file and only that.",
            "#f6f4ef")
    # panel frames
    for x in (24, 512):
        s.add('<g filter="url(#crayon)"><rect x="%d" y="24" width="464" height="440" rx="16" fill="#ffffff" stroke="#1f2430" stroke-width="3.5"/></g>' % x)
    # panel 1: armchair, assistant, cartridge
    s.add('<g filter="url(#crayon)">'
          '<rect x="120" y="230" width="230" height="170" rx="30" fill="#7a4b9e" stroke="#1f2430" stroke-width="3"/>'
          '<rect x="96" y="290" width="50" height="130" rx="20" fill="#8e5bb5" stroke="#1f2430" stroke-width="3"/>'
          '<rect x="324" y="290" width="50" height="130" rx="20" fill="#8e5bb5" stroke="#1f2430" stroke-width="3"/>'
          '<rect x="130" y="370" width="210" height="50" rx="14" fill="#8e5bb5" stroke="#1f2430" stroke-width="3"/>'
          '<rect x="150" y="420" width="16" height="26" fill="#3b2a1a"/><rect x="304" y="420" width="16" height="26" fill="#3b2a1a"/>'
          # assistant body and head
          '<rect x="200" y="300" width="70" height="72" rx="24" fill="#e8ecf5" stroke="#1f2430" stroke-width="3"/>'
          '<circle cx="235" cy="262" r="50" fill="#e8ecf5" stroke="#1f2430" stroke-width="3"/>'
          '<rect x="213" y="205" width="44" height="16" rx="4" fill="#1f2430"/>'
          # big surprised eyes
          '<circle cx="216" cy="262" r="15" fill="#ffffff" stroke="#1f2430" stroke-width="3"/>'
          '<circle cx="254" cy="262" r="15" fill="#ffffff" stroke="#1f2430" stroke-width="3"/>'
          '<circle cx="216" cy="263" r="6" fill="#1f2430"/><circle cx="254" cy="263" r="6" fill="#1f2430"/>'
          '<ellipse cx="235" cy="292" rx="8" ry="9" fill="#1f2430"/>'
          # cartridge sliding in
          '<g transform="translate(200,146) rotate(-4)"><rect x="-70" y="-58" width="140" height="74" rx="8" fill="#f5c542" stroke="#1f2430" stroke-width="3"/>'
          '<rect x="-58" y="-48" width="116" height="40" rx="5" fill="#ffffff" stroke="#1f2430" stroke-width="2"/>'
          '<rect x="-36" y="16" width="72" height="16" fill="#c9a227" stroke="#1f2430" stroke-width="2"/></g>'
          '<path d="M118,120 l-18,-6 M118,140 l-22,0 M282,120 l18,-6 M282,140 l22,0" stroke="#1f2430" stroke-width="3" stroke-linecap="round"/>'
          '</g>')
    s.text(200, 116, "store.derpy", 14, "#1f2430", True, "middle", MONO)
    s.text(200, 132, "14 rows · D-1 open", 11, "#1f2430", False, "middle", MONO)
    s.bubble(292, 40, 180, 92, 262, 214, ["I know the", "decisions."], 22)
    # panel 2: person with mug, assistant answering with rows
    s.add('<g filter="url(#crayon)">'
          '<circle cx="610" cy="200" r="38" fill="#f1c9a5" stroke="#1f2430" stroke-width="3"/>'
          '<path d="M574,190 q36,-46 72,0" fill="#5b3a29" stroke="#1f2430" stroke-width="3"/>'
          '<circle cx="598" cy="205" r="4" fill="#1f2430"/><circle cx="622" cy="205" r="4" fill="#1f2430"/>'
          '<path d="M600,220 q10,6 20,0" fill="none" stroke="#1f2430" stroke-width="3" stroke-linecap="round"/>'
          '<rect x="572" y="240" width="76" height="120" rx="26" fill="#13a37a" stroke="#1f2430" stroke-width="3"/>'
          '<path d="M640,262 q22,14 14,30" fill="none" stroke="#1f2430" stroke-width="15" stroke-linecap="round"/>'
          '<path d="M640,262 q22,14 14,30" fill="none" stroke="#13a37a" stroke-width="9" stroke-linecap="round"/>'
          '<rect x="640" y="282" width="30" height="34" rx="6" fill="#ffffff" stroke="#1f2430" stroke-width="3"/>'
          '<path d="M670,290 q14,8 0,18" fill="none" stroke="#1f2430" stroke-width="3"/>'
          '<path d="M650,276 q4,-10 0,-18 M660,276 q4,-10 0,-18" fill="none" stroke="#98a2b3" stroke-width="2.5" stroke-linecap="round"/>'
          '<circle cx="860" cy="352" r="36" fill="#e8ecf5" stroke="#1f2430" stroke-width="3"/>'
          '<rect x="844" y="312" width="32" height="12" rx="3" fill="#f5c542" stroke="#1f2430" stroke-width="2"/>'
          '<circle cx="848" cy="350" r="8" fill="#ffffff" stroke="#1f2430" stroke-width="2.5"/><circle cx="872" cy="350" r="8" fill="#ffffff" stroke="#1f2430" stroke-width="2.5"/>'
          '<circle cx="849" cy="351" r="3.5" fill="#1f2430"/><circle cx="873" cy="351" r="3.5" fill="#1f2430"/>'
          '<path d="M850,370 q10,7 20,0" fill="none" stroke="#1f2430" stroke-width="3" stroke-linecap="round"/>'
          '<rect x="836" y="386" width="48" height="50" rx="16" fill="#e8ecf5" stroke="#1f2430" stroke-width="3"/>'
          '</g>')
    s.bubble(540, 60, 150, 70, 600, 160, ["Show me."], 22)
    s.add('<g filter="url(#crayon)"><rect x="700" y="60" width="270" height="212" rx="18" fill="#eef0ff" stroke="#1f2430" stroke-width="3"/>'
          '<path d="M822,271 L850,312 L862,271" fill="#eef0ff" stroke="#1f2430" stroke-width="3" stroke-linejoin="round"/>'
          '<path d="M825,271 L859,271" stroke="#eef0ff" stroke-width="5"/></g>')
    for y, l, b in [(92, "Birch isn't active for Sales.", True), (116, "Its last order was 3 Feb,", False),
                    (140, "before the 1 Apr window.", False), (208, "D-1 is still open.", True)]:
        s.text(716, y, l, 15.5, "#1f2430", b, font=HAND)
    for j, (x, y, t) in enumerate([(716, 172, "R6"), (756, 172, "R1"), (716, 244, "R14")]):
        s.add('<rect x="%d" y="%d" width="%d" height="22" rx="11" fill="#ffffff" stroke="#4f46e5" stroke-width="2"/>' % (x, y - 16, 30 if len(t) == 2 else 40))
        s.text(x + (15 if len(t) == 2 else 20), y, t, 12.5, "#4f46e5", True, "middle", MONO)
    s.text(500, 500, "Plug in a saved store and any assistant starts from the same facts, decisions and open questions.", 15.5, "#1f2430", False, "middle")
    s.text(500, 524, "It knows what's in the file, and only that. (In a chat, check what the file carries before relying on it.)", 13, "#667085", False, "middle", italic=True)
    s.save("i-know-the-decisions.svg")


FIGURES = {"always-has-been.svg": always_has_been, "i-know-the-decisions.svg": i_know_the_decisions}

if __name__ == "__main__":
    import os
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    for name, make in FIGURES.items():
        make()
        with open(os.path.join(out, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(RESULTS[name])
    print("wrote " + ", ".join(FIGURES))
