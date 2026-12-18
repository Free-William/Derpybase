#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Blind rebuild of Groovy from its rows using today's Studio pieces (B38).

Ingests modules/groovy/loft/rows/objects.csv + every recipe: intake table from
modules/groovy/rows/*.csv through Studio Suite's objects_lib.py (gate + real
kernel admission + readback), checks every rule: row against every spinoff
table, bundles Feel rows + credited songs + cross/wild/learn/room rows, and
assembles one self-contained portable HTML file via semantic-layer/ux/pagekit.

Standard library only.
"""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GROOVY = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(GROOVY, "..", ".."))
UX = os.path.join(ROOT, "semantic-layer", "ux")

sys.path.insert(0, os.path.join(UX, "suite"))
sys.path.insert(0, os.path.join(UX, "pagekit"))

import objects_lib as OLIB  # noqa: E402
import pagekit  # noqa: E402


def read_csv_rows(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_objects_with_recipes():
    """Load loft/rows/objects.csv and transpose every intake recipe: row into the unified Objects store."""
    obj_path = os.path.join(GROOVY, "loft", "rows", "objects.csv")
    base_rows = OLIB.read_tall(obj_path)
    base_O = OLIB.Objects(base_rows)
    sps = OLIB.spinoffs(base_O)
    res = OLIB.resolver(set(base_O.order))

    extra = []
    seen = {(r[0], r[1], r[2]) for r in base_rows}
    recipes_run = []
    for e in base_O.order:
        if not e.startswith("recipe:"):
            continue
        rel_file = base_O.one(e, "file")
        through = base_O.one(e, "through")
        sp_name = through.split(":", 1)[1] if ":" in through else through
        if sp_name not in sps:
            raise SystemExit(f"recipe {e}: unknown spinoff {through!r}")
        src_path = os.path.join(ROOT, rel_file)
        wide = read_csv_rows(src_path)
        transposed = sps[sp_name].transpose(wide, "supplied", res)
        added = 0
        for r in transposed:
            k = (r[0], r[1], r[2])
            if k not in seen:
                seen.add(k)
                extra.append(r)
                added += 1
        recipes_run.append({"recipe": e, "file": rel_file, "wide_rows": len(wide), "tall_added": added})

    combined = base_rows + extra
    O = OLIB.Objects(combined)
    return O, recipes_run


def check_rules(tables, rule_rows):
    """Execute Groovy's declarative rule: rows (key, ref, range, in) against projected spinoff tables."""
    errors = []
    for r in rule_rows:
        tbl = r.get("table", "")
        col = r.get("col", "")
        kind = r.get("rule", "")
        arg = r.get("arg", "")
        says = r.get("says", "")
        rows = tables.get(tbl, [])
        if kind == "key":
            cols = [c for c in col.split("|") if c]
            seen = set()
            for idx, row in enumerate(rows):
                k = tuple(row.get(c, "") for c in cols)
                if k in seen:
                    errors.append(f"{tbl}[{idx}] duplicate key {col}={k!r}: {says}")
                seen.add(k)
        elif kind == "ref":
            ref_tbl, _, ref_col = arg.partition(".")
            valid = {row.get(ref_col, "") for row in tables.get(ref_tbl, [])}
            for idx, row in enumerate(rows):
                v = row.get(col, "")
                if v != "" and v not in valid:
                    errors.append(f"{tbl}[{idx}].{col}={v!r} missing in {arg}: {says}")
        elif kind == "in":
            allowed = set(arg.split("|")) if arg else set()
            for idx, row in enumerate(rows):
                v = row.get(col, "")
                if v != "" and v not in allowed:
                    errors.append(f"{tbl}[{idx}].{col}={v!r} not in {arg}: {says}")
        elif kind == "range":
            parts = arg.split("|")
            lo = float(parts[0])
            hi = float(parts[1])
            whole = len(parts) > 2 and parts[2] == "whole"
            for idx, row in enumerate(rows):
                v = row.get(col, "")
                if v == "":
                    continue
                try:
                    num = float(v)
                except ValueError:
                    errors.append(f"{tbl}[{idx}].{col}={v!r} not a number: {says}")
                    continue
                if num < lo or num > hi:
                    errors.append(f"{tbl}[{idx}].{col}={v!r} out of [{lo}, {hi}]: {says}")
                if whole and num != int(num):
                    errors.append(f"{tbl}[{idx}].{col}={v!r} must be whole: {says}")
    return errors


def load_feel_rows():
    feel_dir = os.path.join(UX, "feel")
    names = ["themes", "looks", "sound_packs", "motion_sets", "tricks", "cues", "surfaces", "work_styles"]
    out = {}
    for n in names:
        p = os.path.join(feel_dir, f"{n}.csv")
        if os.path.exists(p):
            out[n] = read_csv_rows(p)
    return out


def load_songs():
    songs_dir = os.path.join(GROOVY, "loft", "songs")
    credits = {r["song"]: r for r in read_csv_rows(os.path.join(songs_dir, "credits.csv"))}
    facts_by = {}
    for r in read_csv_rows(os.path.join(songs_dir, "facts.csv")):
        facts_by.setdefault(r["song"], []).append(r)
    by_ear = {r["song"]: r for r in read_csv_rows(os.path.join(songs_dir, "by_ear.csv"))}

    table_names = [
        "channels", "tones", "patterns", "notes", "tracks", "clips",
        "strips", "routes", "inserts", "instruments", "samples",
        "partials", "zones", "params", "automation", "held",
    ]
    out = {}
    for song_id in sorted(credits.keys()):
        sdir = os.path.join(songs_dir, song_id)
        if not os.path.isdir(sdir):
            continue
        tables = {t: read_csv_rows(os.path.join(sdir, f"{t}.csv")) for t in table_names}
        out[song_id] = {
            "id": song_id,
            "credit": credits[song_id],
            "facts": facts_by.get(song_id, []),
            "by_ear": by_ear.get(song_id, {}),
            "tables": tables,
        }
    return out


def compact_codes(readback_rows):
    """Compact [origin, approval] pairs into 2-char codes matching Studio suite's SUITE_OBJECTS format."""
    codes = {}
    rev = {}
    packed = []
    for e, a, v, o, ap in readback_rows:
        pair = (o or "supplied", ap or "approved")
        if pair not in rev:
            code = f"c{len(codes)}"
            rev[pair] = code
            codes[code] = [pair[0], pair[1]]
        packed.append([e, a, "" if v is None else v, rev[pair]])
    return packed, codes


def build(verify_only=False):
    O, recipes_run = load_objects_with_recipes()
    gate_errors = OLIB.gate(O)
    if gate_errors:
        raise SystemExit("objects_lib.gate FAILED:\n  " + "\n  ".join(gate_errors[:20]))

    conn, k_receipt = OLIB.kernel_admit(O)
    rb = OLIB.readback(conn, O)
    conn.close()

    sps = OLIB.spinoffs(O)
    tables = {name: sp.project(O) for name, sp in sps.items()}
    rule_errors = check_rules(tables, tables.get("rules", []))
    if rule_errors:
        raise SystemExit("Groovy rule: gate FAILED:\n  " + "\n  ".join(rule_errors[:20]))

    packed_rows, codes = compact_codes(rb)
    suite_objects = {
        "rows": packed_rows,
        "codes": codes,
        "receipt": {
            "objects": len(O.order),
            "rows": len(rb),
            "recipes": recipes_run,
            "rules_checked": len(tables.get("rules", [])),
            "gate": [],
            "kernel": k_receipt,
        },
    }

    extra_data = {
        "cross": read_csv_rows(os.path.join(GROOVY, "loft", "cross", "cross.csv")),
        "wild": read_csv_rows(os.path.join(GROOVY, "loft", "wild", "wild.csv")),
        "learn": {
            "pack": read_csv_rows(os.path.join(GROOVY, "loft", "learn", "pack.csv")),
            "kits": read_csv_rows(os.path.join(GROOVY, "loft", "learn", "kits.csv")),
            "lexicon": read_csv_rows(os.path.join(GROOVY, "loft", "learn", "lexicon.csv")),
        },
        "toy_song": read_csv_rows(os.path.join(GROOVY, "rows", "song.csv")),
        "toy_effects": read_csv_rows(os.path.join(GROOVY, "rows", "effects.csv")),
        "toy_mixer": read_csv_rows(os.path.join(GROOVY, "rows", "mixer.csv")),
        "rooms": read_csv_rows(os.path.join(HERE, "rows", "rooms.csv")),
        "shortcuts": read_csv_rows(os.path.join(HERE, "rows", "shortcuts.csv")),
        "charts": read_csv_rows(os.path.join(HERE, "rows", "charts.csv")),
        "songs": load_songs(),
    }

    feel_rows = load_feel_rows()

    def payload_js(_page):
        return (
            "window.SUITE_OBJECTS=" + pagekit.js(suite_objects, separators=(",", ":")) + ";\n"
            + "window.FEEL_ROWS=" + pagekit.js(feel_rows, separators=(",", ":")) + ";\n"
            + "window.GROOVY_DATA=" + pagekit.js(extra_data, separators=(",", ":")) + ";\n"
        )

    out_path = os.path.join(HERE, "groovy-rebuild.html")
    if not verify_only:
        page = pagekit.build(
            os.path.join(HERE, "shell.html"),
            os.path.join(HERE, "rows", "slots.csv"),
            fns={"payload_js": payload_js},
            name="groovy-rebuild.html",
            base=HERE,
        )
        pagekit.write(out_path, page)
        size = os.path.getsize(out_path)
    else:
        size = 0

    summary = {
        "ok": True,
        "entities": len(O.order),
        "rows": len(rb),
        "spinoffs": len(tables),
        "rules_checked": len(tables.get("rules", [])),
        "gate_errors": 0,
        "rule_errors": 0,
        "recipes": len(recipes_run),
        "songs_bundled": sorted(extra_data["songs"].keys()),
        "output": out_path if not verify_only else None,
        "bytes": size,
    }
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    build(verify_only="--verify-only" in sys.argv)
