# SPDX-License-Identifier: Apache-2.0
"""Skin rules for the looks, made from Studio's own CSS so they never fall behind it.

Studio's style sheets set most colours as literals (#fff, #e4e2dc ...). A look needs those surfaces to follow its
--f-* variables. skin(css) returns a second sheet: every rule that sets a colour, in the same order and (through
:where) with the same specificity, under [data-feel-look]. A neutral (grey) colour becomes the look's variable. A
saturated colour (payer, status and layer colours) is data or meaning and is repeated as it was, so the order the
original rules won in is the order these win in. The original sheets are not touched.
Run by embed.py; tested by feel/test_feel.py.
"""
import colorsys
import re

HEX = re.compile(r'#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})\b')
NAMED = {'white': '#ffffff', 'black': '#000000'}


def _rgb(h):
    h = h.lstrip('#')
    if len(h) == 3:
        h = ''.join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _ls(h):
    r, g, b = _rgb(h)
    hh, l, s = colorsys.rgb_to_hls(r, g, b)
    return l, (max(r, g, b) - min(r, g, b))


def neutral(h):
    l, chroma = _ls(h)
    return chroma < 0.075


def bg_var(h):
    l, _ = _ls(h)
    if l >= 0.955:
        return 'var(--f-panel)'
    if l >= 0.6:
        return 'var(--f-panel2)'
    return 'var(--f-hbg)' if l < 0.14 else 'var(--f-hbg2,var(--f-hbg))'


def fg_var(h):
    l, _ = _ls(h)
    if l < 0.22:
        return 'var(--f-ink)'
    if l < 0.42:
        return 'var(--f-ink2)'
    if l < 0.72:
        return 'var(--f-muted)'
    return 'var(--f-hmut)' if l < 0.9 else 'var(--f-hink)'


def line_var(h):
    l, _ = _ls(h)
    return 'var(--f-line2)' if l >= 0.92 else 'var(--f-line)'


# Studio's accent and its soft tint, written as literals in places. Layer colours share the accent's hex, and those
# rules (selectors with lyr or l-fin, l-care, l-both) are meaning, so they are left alone.
ACCENT = {'#4b3fd1': 'var(--f-accent)', '#eeecff': 'var(--f-accent-soft)', '#f3f2fd': 'var(--f-accent-soft)'}
LAYER_SEL = re.compile(r'lyr|l-fin|l-care|l-both|layer')


def _first_colour(value):
    v = value.strip().lower()
    for n, h in NAMED.items():
        if re.fullmatch(n + r'(\s*!important)?', v):
            return h
    m = HEX.search(value)
    return '#' + m.group(1) if m else None


def _rules(css):
    """(selector, body) for style rules and ('@media ...', [rules]) for @media and @supports, in order."""
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    out, i, n = [], 0, len(css)
    while i < n:
        j = css.find('{', i)
        if j < 0:
            break
        sel = css[i:j].strip()
        depth, k = 1, j + 1
        while k < n and depth:
            depth += css[k] == '{'
            depth -= css[k] == '}'
            k += 1
        if sel.startswith('@media') or sel.startswith('@supports'):
            out.append((sel, _rules(css[j + 1:k - 1])))
        elif sel and not sel.startswith('@'):
            out.append((sel, css[j + 1:k - 1]))
        i = k
    return out


def _split(sel):
    parts, depth, cur = [], 0, ''
    for c in sel:
        depth += c in '(['
        depth -= c in ')]'
        if c == ',' and depth == 0:
            parts.append(cur.strip())
            cur = ''
        else:
            cur += c
    parts.append(cur.strip())
    return [p for p in parts if p]


W = ':where([data-feel-look])'
DARK = ':where([data-feel-dark])'


NOT_LIGHT = ':not(:where([data-feel-light],[data-feel-light] *))'


def _scope(s, w=W):
    """The same selector, only under a look. :where() adds no specificity, so the cascade keeps its order."""
    if re.match(r'(:root|html)\b', s) or s in ('body', '*') or 'data-feel-look' in s or s.startswith('.feel-') or s.startswith('#feel'):
        return []
    tail = NOT_LIGHT if w != W else ''
    pseudo = re.search(r'::[\w-]+$', s)
    if pseudo and tail:
        s, tail = s[:pseudo.start()], tail + pseudo.group(0)
    if s.startswith('body'):
        m = re.match(r'body([^\s>+~]*)(.*)', s, flags=re.S)
        return ['body%s%s%s%s' % (w, m.group(1), m.group(2), tail)] if m.group(2).strip() else []
    out = [w + ' ' + s + tail]
    if s.startswith('.tile') and not s.startswith('.tile-'):
        out.append('.tile' + w + s[5:])
    return out


def lighten(h):
    """A saturated dark colour made light enough to read on a dark panel, same hue."""
    r, g, b = _rgb(h)
    hh, l, sat = colorsys.rgb_to_hls(r, g, b)
    r, g, b = colorsys.hls_to_rgb(hh, max(l, 0.8), min(sat, 0.9))
    return '#%02x%02x%02x' % (round(r * 255), round(g * 255), round(b * 255))


COLOUR_PROPS = ('background', 'background-color', 'color', 'fill', 'stroke')


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("_is_colour_prop()", "code/fork/semantic-layer/ux/feel/skin")
def _is_colour_prop(k):
    return k in COLOUR_PROPS or (k.startswith('border') and not k.endswith(('radius', 'image', 'width', 'style', 'collapse', 'spacing')))


def _one(sel, body):
    decl = {}
    for d in body.split(';'):
        if ':' in d:
            k, v = d.split(':', 1)
            decl[k.strip().lower()] = v.strip()
    imp = lambda k: ' !important' if '!important' in decl.get(k, '') else ''
    bgk = next((k for k in ('background', 'background-color') if k in decl), None)
    plain = bgk and 'gradient' not in decl[bgk] and 'url(' not in decl[bgk]
    bg = _first_colour(decl[bgk]) if plain else None
    fg = _first_colour(decl['color']) if 'color' in decl else None
    light_tint = bool(bg) and not neutral(bg) and _ls(bg)[0] > 0.72
    layer = bool(LAYER_SEL.search(sel))
    new, dark, changed = [], [], False
    for k, v in decl.items():
        if not _is_colour_prop(k):
            continue
        c = _first_colour(v) if (HEX.search(v) or v.strip().lower().split()[0] in NAMED) and 'gradient' not in v and 'url(' not in v else None
        out = None
        if c and c.lower() in ACCENT and not layer:
            out = ACCENT[c.lower()]
        elif c and neutral(c):
            if k in ('background', 'background-color'):
                out = bg_var(c)
            elif k == 'color':
                dark_bg = bg and neutral(bg) and _ls(bg)[0] < 0.3
                out = None if light_tint else (fg_var(c) if not dark_bg else ('var(--f-hink)' if _ls(c)[0] > 0.85 else 'var(--f-hmut)'))
            elif k == 'fill':
                out = fg_var(c) if 0.02 < _ls(c)[0] < 0.985 else None
            elif k == 'stroke':
                out = (line_var(c) if _ls(c)[0] > 0.7 else fg_var(c)) if 0.02 < _ls(c)[0] < 0.985 else None
            else:
                out = line_var(c) if _ls(c)[0] > 0.3 else 'var(--f-line)'
        if out:
            changed = True
            if k.startswith('border') and not k.endswith('color'):
                new.append('%s:%s' % (k, v.replace('!important', '').strip()))   # the width and style as they were
                new.append('%s-color:%s%s' % (k, out, imp(k)))
            else:
                new.append('%s:%s%s' % (k, out, imp(k)))
        else:
            new.append('%s:%s' % (k, v))   # as it was, so the cascade keeps its order
    # text on the accent, or on a light tint that stays
    if bgk and not layer and ((bg and bg.lower() == '#4b3fd1') or re.match(r'var\(--accent\)', decl[bgk])):
        new.append('color:var(--f-on-accent)' + imp('color'))
        changed = True
    elif bg and bg.lower() in ACCENT and fg is None and not layer:
        new.append('color:var(--f-ink)')
    elif light_tint and fg is None:
        new.append('color:#1c1c21')
        changed = True
    # Dark looks: a light tinted box becomes a dark tint of the same hue, and saturated dark text is lightened.
    if light_tint and bg.lower() not in ACCENT:
        dark.append('background-color:color-mix(in srgb,%s 26%%,var(--f-panel))%s' % (bg, imp(bgk)))
        if fg is None or neutral(fg):
            dark.append('color:var(--f-ink)')
    if fg and not neutral(fg) and _ls(fg)[0] < 0.56 and fg.lower() not in ACCENT and (bg is None or light_tint or neutral(bg)):
        dark.append('color:%s%s' % (lighten(fg), imp('color')))
    c = _first_colour(decl['fill']) if 'fill' in decl and HEX.search(decl['fill']) else None
    if c and not neutral(c) and _ls(c)[0] < 0.4 and 'text' in sel:
        dark.append('fill:' + lighten(c))
    text = ''
    sels = [x for s in _split(sel) for x in _scope(s)]
    if sels and new:
        text += '%s{%s}' % (','.join(sels), ';'.join(new))
    dsels = [x for s in _split(sel) for x in _scope(s, DARK)]
    if dsels and dark:
        text += '%s{%s}' % (','.join(dsels), ';'.join(dark))
    return text


def skin(css):
    """The second sheet: css's colour rules under a look, in the same order."""
    out = []
    for sel, body in _rules(css):
        if isinstance(body, list):
            inner = [_one(s2, b2) for s2, b2 in body if not isinstance(b2, list)]
            inner = [x for x in inner if x]
            if inner:
                out.append('%s{%s}' % (sel, ''.join(inner)))
        else:
            t = _one(sel, body)
            if t:
                out.append(t)
    return '\n'.join(out)


if __name__ == '__main__':
    import sys
    print(skin(open(sys.argv[1], encoding='utf-8').read()))
