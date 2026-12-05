# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Swatch Hartley, the colour-blind chameleon: checks a palette before anyone paints with it.

Two checks, standard library only:
  contrast   WCAG 2 contrast ratio of each colour against a background (4.5 for body text, 3 for large text
             and for marks such as chart lines and icons);
  tell-apart whether every pair of colours stays distinguishable for typical, protan, deutan and tritan vision
             (Machado, Oliveira and Fernandes 2009 matrices at full severity), measured as CIE76 distance in Lab.
             Below MIN_DE a pair is flagged.

  python modules/swatch/swatch.py check "#ea580c,#0ea5e9,#d97706" --on "#ffffff"
"""
import argparse
import json
import math
import sys

MIN_DE = 12.0   # CIE76 distance below which two marks are easy to confuse at chart sizes
SIM = {  # linear-RGB matrices, Machado et al. 2009, severity 1.0
    "typical": ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
    "protan": ((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216), (-0.003882, -0.048116, 1.051998)),
    "deutan": ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413), (-0.011820, 0.042940, 0.968881)),
    "tritan": ((1.255528, -0.076749, -0.178779), (-0.078411, 0.930809, 0.147602), (0.004733, 0.691367, 0.303900)),
}


def parse(hex_):
    h = hex_.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) != 6 or any(c not in "0123456789abcdefABCDEF" for c in h):
        raise ValueError("not a colour: %r" % hex_)
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def luminance(rgb):
    r, g, b = (lin(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def simulate(rgb, kind):
    v = [lin(c) for c in rgb]
    m = SIM[kind]
    return tuple(min(1.0, max(0.0, sum(m[i][j] * v[j] for j in range(3)))) for i in range(3))   # stays linear


def lab(linear):
    r, g, b = linear
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883
    f = [t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116 for t in (x, y, z)]
    return (116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2]))


def delta_e(a, b):
    return math.dist(a, b)


def check(colours, on="#ffffff", min_text=3.0, min_de=MIN_DE):
    """Problems with a palette, as rows: (check, colours, vision, value, why). An empty list passes."""
    bg = parse(on)
    rgb = {c: parse(c) for c in colours}
    out = []
    for c, v in rgb.items():
        r = contrast(v, bg)
        if r < min_text:
            out.append(("contrast", c, "typical", round(r, 2), "below %.1f:1 against %s" % (min_text, on)))
    names = list(rgb)
    for kind in SIM:
        labs = {c: lab(simulate(rgb[c], kind)) for c in names}
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                d = delta_e(labs[a], labs[b])
                if d < min_de:
                    out.append(("tell-apart", "%s|%s" % (a, b), kind, round(d, 1),
                                "only %.1f apart for %s vision (needs %.0f)" % (d, kind, min_de)))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="check a palette")
    c.add_argument("colours", help="comma-separated hex colours")
    c.add_argument("--on", default="#ffffff", help="background colour")
    c.add_argument("--min-text", type=float, default=3.0, help="least contrast ratio (4.5 for body text)")
    a = ap.parse_args(argv)
    found = check([x for x in a.colours.split(",") if x.strip()], a.on, a.min_text)
    print(json.dumps([dict(zip(("check", "colours", "vision", "value", "why"), f)) for f in found], indent=1))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
