"""Preview words for the Derpish fork: the 13 core words the walk found, plus the literal forms Python writes inline.

These are NOT Derpish words yet: the Derpish thread owns the word list and is building the real ones (post-walk core
batch). They let the fork say more of the repo now, so the break-hunt can start; each says its family (rows/
preview_words.csv) so the real word can replace it. When the real word lands, its row here goes.
"""
import builtins
import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import derpish  # noqa: E402

KINDS = {"text": str, "number": (int, float), "whole number": int, "list": list, "row": dict, "yes or no": bool}


def _held_or(make, *xs):
    """The first hold among xs (a hold is falsy, so no `or` here), else make()."""
    h = next((x for x in xs if isinstance(x, derpish.Held)), None)
    return h if h is not None else make()


def _exactly(x, n):
    """Python's a, b = x: exactly n parts, with Python's own words when not."""
    xs = tuple(x)
    if len(xs) > n:
        raise ValueError("too many values to unpack (expected %d)" % n)
    if len(xs) < n:
        raise ValueError("not enough values to unpack (expected %d, got %d)" % (n, len(xs)))
    return xs


def _kind(name):
    return KINDS.get(name) or getattr(builtins, name)


OPS = {
    # A hold is never written into text: the text holds instead (blind round, held notes inside TMDL lines)
    "says": lambda r, pat, row: _held_or(lambda: pat.format_map(row), row, *(row.values() if isinstance(row, dict) else ())),
    "as_text": lambda r, x: x if isinstance(x, derpish.Held) else str(x),
    "trimmed": lambda r, t: t.strip(),
    "trimmed_left": lambda r, t: t.lstrip(),
    "trimmed_right": lambda r, t: t.rstrip(),
    "lower_case": lambda r, t: t.lower(),
    "upper_case": lambda r, t: t.upper(),
    "split_up": lambda r, t: t.split(),
    "split_by": lambda r, t, s: t.split(s),
    "joined_by": lambda r, s, xs: _held_or(lambda: s.join(xs), s, xs, *(xs if isinstance(xs, (list, tuple)) else ())),
    "swapped": lambda r, t, a, b: t.replace(a, b),
    "starts_with": lambda r, t, s: t.startswith(s),
    "ends_with": lambda r, t, s: t.endswith(s),
    "is_missing": lambda r, x: x is None,
    "nothing": lambda r: None,
    "is_of_kind": lambda r, x, ks: isinstance(x, tuple(_kind(k) for k in ks)),
    "item_at": lambda r, x, i: x[i],
    "part_of": lambda r, x, a, b: x[a:b],
    "count_from": lambda r, a, b: list(range(a, b)),
    "remainder_of": lambda r, a, b: a % b,
    "whole_part_of": lambda r, a, b: a // b,
    "list_of": lambda r, *xs: list(xs),
    "fixed_list_of": lambda r, *xs: tuple(xs),
    "in_order": lambda r, xs: sorted(xs),
    "in_order_by": lambda r, xs, p: sorted(xs, key=lambda x: r.one(p, x)),
    "field_or_nothing": lambda r, x, k: x.get(k),
    "keys_in_order": lambda r, x: list(x.keys()),
    "values_in_order": lambda r, x: list(x.values()),
    "as_whole_number": lambda r, x: int(x),
    "as_number": lambda r, x: float(x),
    "as_list": lambda r, x: list(x),
    "size_of": lambda r, x: abs(x),
    "smallest_of": lambda r, xs: min(xs),
    "largest_of": lambda r, xs: max(xs),
    "rounded_to_places": lambda r, x, n: round(x, n),
    "rounded": lambda r, x: round(x),
    "fold": lambda r, xs, start, p: _fold(r, xs, start, p),
    "empty_row": lambda r: {},
    "filled_in": lambda r, pat, v: _held_or(lambda: pat % v, pat, v, *(v if isinstance(v, tuple) else ())),  # a list stays one blank; a tuple (fixed list of) fills several (blind round)
    "exactly_this_many": lambda r, x, n: _exactly(x, n),
    "any_one_where": lambda r, xs, p: any(r.one(p, x) for x in xs),
    "every_one_where": lambda r, xs, p: all(r.one(p, x) for x in xs),
    "field_or": lambda r, x, k, d: x.get(k, d),
    "as_set": lambda r, x: set(x),
    "as_yes_or_no": lambda r, x: bool(x),
    "count_up_to": lambda r, n: list(range(n)),
    "pattern_swapped": lambda r, pat, rep, t: re.sub(pat, rep, t),
    "pattern_finds": lambda r, pat, t: re.findall(pat, t),
    "pattern_escaped": lambda r, t: re.escape(t),
    "pattern_matches": lambda r, pat, t: re.match(pat, t),
    "pattern_found": lambda r, pat, t: re.search(pat, t),
    "pattern_fits": lambda r, pat, t: re.fullmatch(pat, t),
    "split_by_at_most": lambda r, t, s, n: t.split(s, n),
    "cut_at": lambda r, t, s: list(t.partition(s)),
    "added_to": lambda r, xs, x: xs + [x],
    "with_item": lambda r, d, k, v: _with_item(d, k, v),
    "numbered": lambda r, xs: [[i, x] for i, x in enumerate(xs)],
    "pairs_of": lambda r, d: [[k, v] for k, v in d.items()],
}


def _fold(r, xs, start, p):
    acc = start
    for x in xs:
        acc = r.one(p, {"acc": acc, "it": x})
    return acc


def _with_item(d, k, v):
    out = list(d) if isinstance(d, list) else dict(d)
    out[k] = v
    return out


def rows():
    with open(os.path.join(HERE, "rows", "preview_words.csv"), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def register(T):
    """Add the preview words to a Language for this run only (never to modules/derpish/rows)."""
    for r in rows():
        T.words[r["word"]] = {"word": r["word"], "op": r["op"], "takes": r["takes"], "gives": r["gives"],
                              "says": r["says"], "example": "", "why": "preview (fork-repo): " + r["family"]}
        derpish.OPS[r["op"]] = OPS[r["op"]]
    return T
