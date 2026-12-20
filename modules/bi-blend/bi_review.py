# SPDX-License-Identifier: Apache-2.0
"""Shared fill and approval steps for the Tableau and Power BI metadata adapters."""
import csv
from pathlib import Path

import blend


def groups(attributes, path=Path(__file__).with_name("review_groups.csv")):
    """Group only the adapter's supported attributes. Hiding always needs an explicit request."""
    kinds = {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        for line, row in enumerate(csv.DictReader(f), 2):
            attr, kind = row.get("attr"), row.get("kind")
            if not attr or attr in kinds or None in row or kind not in ("captions", "descriptions", "pane", "formats", "hides"):
                raise ValueError(f"{path}:{line}: missing or duplicate attribute, or unknown group: {row}")
            if (attr == "hidden") != (kind == "hides"):
                raise ValueError(f"{path}:{line}: hidden must be alone in hides")
            kinds[attr] = kind
    missing = set(attributes) - kinds.keys()
    if missing:
        raise ValueError(f"{path}: no review group for {sorted(missing)}")
    selected = {a: k for a, k in kinds.items() if a in attributes}
    defaults = tuple(dict.fromkeys(k for k in selected.values() if k != "hides"))
    return selected, defaults


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("hidden()", "code/fork/modules/bi-blend/bi_review")
def hidden(v):
    if v in (True, False):
        return v, None
    if str(v).lower() in ("true", "false"):
        return str(v).lower() == "true", None
    return None, "hidden takes true or false, not %r" % v


def accept(fill_path, rows_path, who, writable, check_value):
    """Ignore blanks and report unsupported attributes and invalid values. Fills are always proposals."""
    new, skipped = [], []
    with open(fill_path, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            v = (r.get("value") or "").strip()
            if not v:
                continue
            if r["attr"] not in writable:
                skipped.append("%s %s: not a writable attribute" % (r["subject"], r["attr"]))
                continue
            v, why = check_value(r["attr"], v)
            if why:
                skipped.append("%s %s: %s" % (r["subject"], r["attr"], why))
                continue
            new.append(blend.row(r["subject"], r["attr"], v, who, "proposed", "written in fill.csv"))
    blend.write_rows(new, rows_path, append=True)
    return new, skipped


def approve_all(rows_path, origin, who, kinds, groups):
    """Append a decision for each current proposal of a requested kind and origin."""
    cur = blend.current(blend.read_rows(rows_path))
    new = []
    for attrs in cur.values():
        for a, r in attrs.items():
            if r["status"] == "proposed" and (origin is None or r["origin"] == origin) and groups.get(a) in kinds:
                new.append(dict(r, status="approved", origin=who, note="approved by %s" % who, learned_at=blend.now()))
    blend.write_rows(new, rows_path, append=True)
    return new
