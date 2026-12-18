#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Blind rebuild of Groovy from its rows using today's Studio pieces (B38).

Ingests modules/groovy/loft/rows/objects.csv + every recipe: intake table from
modules/groovy/rows/*.csv through Studio Suite's objects_lib.py (gate + real
kernel admission + readback), checks every rule: row AND every declarative
cross-row invariant row (rows/invariants.csv) against every spinoff table,
bundles Feel rows + credited songs + cross/wild/learn/room rows, and assembles
one self-contained portable HTML file via semantic-layer/ux/pagekit (pure LF).

Supports REBUILD_ROWS and REBUILD_OUT env vars (and --table NAME) for drop-in
table replacement testing. Standard library only.
"""
import csv
import glob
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

VALID_RULE_KINDS = ("key", "ref", "range", "in", "acyclic", "no_overlap", "send_target", "control_range", "order_lt", "exact_one")


def read_csv_rows(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return [{k: (v or "").strip() for k, v in row.items()} for row in csv.DictReader(f)]


def load_objects_with_recipes(rows_dir=None):
    """Load objects.csv + loose replacement CSVs (if any) + every intake recipe: row."""
    rdir = rows_dir or os.path.join(GROOVY, "loft", "rows")
    obj_path = os.path.join(rdir, "objects.csv")
    own = OLIB.read_tall(obj_path)
    base_O = OLIB.Objects(own)
    sps = OLIB.spinoffs(base_O)
    res = OLIB.resolver(set(base_O.order))

    # Optional drop-in replacement CSVs beside objects.csv (for build refusal testing / overrides)
    loose = {}
    for p in sorted(glob.glob(os.path.join(rdir, "*.csv"))):
        if os.path.basename(p) == "objects.csv":
            continue
        tname = os.path.basename(p)[:-4]
        if tname not in sps:
            raise SystemExit(f"rows: {tname} is not a known spinoff table")
        loose[tname] = read_csv_rows(p)

    if loose:
        drop = {e for e in base_O.order for n in loose if sps[n].matches(base_O, e)}
        own = [r for r in own if r[0] not in drop] + [
            r for n in loose for r in sps[n].transpose(loose[n], "supplied", res)
        ]

    extra = []
    seen = {(r[0], r[1], r[2]) for r in own}
    recipes_run = []
    for e in base_O.order:
        if not e.startswith("recipe:"):
            continue
        rel_file = base_O.one(e, "file")
        through = base_O.one(e, "through")
        sp_name = through.split(":", 1)[1] if ":" in through else through
        if sp_name not in sps:
            raise SystemExit(f"recipe {e}: unknown spinoff {through!r}")
        if sp_name in loose:
            continue
        src_path = os.path.join(ROOT, rel_file)
        wide = read_csv_rows(src_path)
        transposed = sps[sp_name].transpose(wide, "observed", res)
        added = 0
        for r in transposed:
            k = (r[0], r[1], r[2])
            if k not in seen:
                seen.add(k)
                extra.append(r)
                added += 1
        recipes_run.append({"recipe": e, "file": rel_file, "wide_rows": len(wide), "tall_added": added})

    meta = [r for r in own if r[0].split(":")[0] in ("pack", "kind", "rel", "spinoff", "recipe", "term")]
    rest = [r for r in own if r[0].split(":")[0] not in ("pack", "kind", "rel", "spinoff", "recipe", "term")]
    O = OLIB.Objects(meta + extra + rest)
    return O, sps, loose, recipes_run


def check_rules(tables, rule_rows):
    """Execute Groovy's declarative rule: rows (key, ref, range, in) against projected spinoff tables."""
    errors = []
    for r in rule_rows:
        tbl = r.get("table", "")
        col = r.get("col", "")
        kind = r.get("rule", "")
        arg = r.get("arg", "")
        says = r.get("says", "")
        if kind not in VALID_RULE_KINDS:
            errors.append(f"rules: {kind!r} is not a kind of rule ({', '.join(VALID_RULE_KINDS)})")
            continue
        rows = tables.get(tbl)
        if rows is None:
            errors.append(f"rules: unknown table {tbl!r}")
            continue
        if kind == "key":
            cols = [c for c in col.split("|") if c]
            seen = set()
            for idx, row in enumerate(rows):
                k = tuple(row.get(c, "") for c in cols)
                if k in seen:
                    errors.append(f"{tbl} row {idx + 2}: {' + '.join(cols)} {'|'.join(k)} appears twice (duplicate key): {says}")
                seen.add(k)
        elif kind == "ref":
            ref_tbl, _, ref_col = arg.partition(".")
            valid = {row.get(ref_col, "") for row in tables.get(ref_tbl, [])}
            for idx, row in enumerate(rows):
                v = row.get(col, "")
                if v not in valid:
                    errors.append(f"{tbl} row {idx + 2}: {says} ({v!r} is not in {arg})")
        elif kind == "in":
            allowed = set(arg.split("|")) if arg else set()
            for idx, row in enumerate(rows):
                v = row.get(col, "")
                if v not in allowed:
                    errors.append(f"{tbl} row {idx + 2}: {says} ({v!r} not in {arg})")
        elif kind == "range":
            parts = arg.split("|")
            lo = float(parts[0])
            hi = float(parts[1])
            whole = len(parts) > 2 and parts[2] == "whole"
            for idx, row in enumerate(rows):
                v = row.get(col, "")
                if v == "":
                    errors.append(f"{tbl} row {idx + 2}: {says} (blank)")
                    continue
                try:
                    num = float(v)
                except ValueError:
                    errors.append(f"{tbl} row {idx + 2}: {says} ({v!r} not a number)")
                    continue
                if num < lo or num > hi or (whole and num != int(num)):
                    errors.append(f"{tbl} row {idx + 2}: {says} ({v!r} out of [{lo}, {hi}])")
    return errors


def check_invariants(tables, inv_rows):
    """Execute declarative cross-row invariants from rows/invariants.csv."""
    errors = []
    for inv in inv_rows:
        kind = inv.get("kind", "")
        says = inv.get("says", inv.get("invariant", "invariant failed"))
        if kind == "acyclic":
            adj = {}
            for r in tables.get("routes", []):
                adj.setdefault(r.get("from", ""), []).append(r.get("to", ""))
            state = {}
            found = False

            def dfs(u):
                nonlocal found
                state[u] = 1
                for v in adj.get(u, ()):
                    if state.get(v) == 1:
                        found = True
                        return
                    if not state.get(v):
                        dfs(v)
                state[u] = 2

            for node in list(adj.keys()):
                if not state.get(node):
                    dfs(node)
            if found:
                errors.append(f"routes: {says}")
        elif kind == "no_overlap":
            by_track = {}
            for c in tables.get("clips", []):
                by_track.setdefault(c.get("track", ""), []).append(c)
            for trk, clist in by_track.items():
                spans = sorted((int(float(c.get("bar", 1))), int(float(c.get("bar", 1))) + int(float(c.get("bars", 1))), c.get("clip", "")) for c in clist)
                for i in range(len(spans) - 1):
                    if spans[i][1] > spans[i + 1][0]:
                        errors.append(f"clips ({trk}): {spans[i][2]} and {spans[i + 1][2]}: {says}")
        elif kind == "send_target":
            strip_kind = {s.get("strip", ""): s.get("kind", "") for s in tables.get("strips", [])}
            for r in tables.get("routes", []):
                if r.get("kind") == "send" and strip_kind.get(r.get("to", "")) != "send":
                    errors.append(f"routes {r.get('from')}->{r.get('to')}: {says}")
        elif kind == "control_range":
            ctl_map = {}
            for c in tables.get("controls", []):
                ctl_map[(c.get("panel", ""), c.get("param", ""))] = c
            inst_set = {i.get("instrument", "") for i in tables.get("instruments", [])}
            ins_unit = {f"{i.get('strip', '')}#{i.get('slot', '')}": i.get("unit", "") for i in tables.get("inserts", [])}
            for p in tables.get("params", []):
                owner, par, val = p.get("owner", ""), p.get("param", ""), p.get("value", "")
                panel = "song" if owner == "song" else ("sampler" if owner in inst_set else ins_unit.get(owner, ""))
                c = ctl_map.get((panel, par))
                if c and c.get("lo", "") != "" and c.get("hi", "") != "":
                    try:
                        nv, lo, hi = float(val), float(c["lo"]), float(c["hi"])
                    except ValueError:
                        errors.append(f"params {owner}/{par}={val!r}: not a number")
                        continue
                    if nv < lo or nv > hi:
                        errors.append(f"params {owner}/{par}={val!r}: {says.replace('{lo}', c['lo']).replace('{hi}', c['hi'])}")
        elif kind == "order_lt":
            for z in tables.get("zones", []):
                try:
                    if float(z.get("start", 0)) >= float(z.get("end", 1)):
                        errors.append(f"zones {z.get('instrument')}/{z.get('zone')}: {says}")
                except ValueError:
                    pass
        elif kind == "exact_one":
            masters = [s for s in tables.get("strips", []) if s.get("kind") == "master"]
            if len(masters) != 1:
                errors.append(f"strips: {says} (found {len(masters)})")
    return errors


def load_feel_rows():
    feel_dir = os.path.join(UX, "feel")
    names = ["themes", "looks", "sound_packs", "motion_sets", "tricks", "cues", "surfaces", "work_styles"]
    return {n: read_csv_rows(os.path.join(feel_dir, f"{n}.csv")) for n in names if os.path.exists(os.path.join(feel_dir, f"{n}.csv"))}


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
        out[song_id] = {
            "id": song_id,
            "credit": credits[song_id],
            "facts": facts_by.get(song_id, []),
            "by_ear": by_ear.get(song_id, {}),
            "tables": {t: read_csv_rows(os.path.join(sdir, f"{t}.csv")) for t in table_names},
        }
    return out


def compact_codes(readback_rows):
    codes, rev, packed = {}, {}, []
    for e, a, v, o, ap in readback_rows:
        pair = (o or "supplied", ap or "approved")
        if pair not in rev:
            code = f"c{len(codes)}"
            rev[pair] = code
            codes[code] = [pair[0], pair[1]]
        packed.append([e, a, "" if v is None else v, rev[pair]])
    return packed, codes


def build(verify_only=False):
    rows_dir = os.environ.get("REBUILD_ROWS") or None
    out_path = os.environ.get("REBUILD_OUT") or os.path.join(HERE, "groovy-rebuild.html")
    O, sps, loose, recipes_run = load_objects_with_recipes(rows_dir)

    tables = {name: sp.project(O) for name, sp in sps.items()}
    for name, rows in loose.items():
        tables[name] = rows

    invariants = read_csv_rows(os.path.join(HERE, "rows", "invariants.csv"))
    rule_errors = check_rules(tables, tables.get("rules", [])) + check_invariants(tables, invariants)
    if rule_errors:
        raise SystemExit("Groovy rebuild rule gate FAILED:\n  " + "\n  ".join(rule_errors[:20]))

    gate_errors = OLIB.gate(O)
    if gate_errors:
        raise SystemExit("objects_lib.gate FAILED:\n  " + "\n  ".join(gate_errors[:20]))

    conn, k_receipt = OLIB.kernel_admit(O)
    rb = OLIB.readback(conn, O)
    conn.close()

    packed_rows, codes = compact_codes(rb)
    suite_objects = {
        "rows": packed_rows,
        "codes": codes,
        "receipt": {
            "objects": len(O.order),
            "rows": len(rb),
            "recipes": recipes_run,
            "rules_checked": len(tables.get("rules", [])),
            "invariants_checked": len(invariants),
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
        "invariants": invariants,
        "songs": load_songs() if not rows_dir else {},
    }

    feel_rows = load_feel_rows()

    def payload_js(_page):
        return (
            "window.SUITE_OBJECTS=" + pagekit.js(suite_objects, separators=(",", ":")) + ";\n"
            + "window.FEEL_ROWS=" + pagekit.js(feel_rows, separators=(",", ":")) + ";\n"
            + "window.GROOVY_DATA=" + pagekit.js(extra_data, separators=(",", ":")) + ";\n"
        )

    if not verify_only:
        page = pagekit.build(
            os.path.join(HERE, "shell.html"),
            os.path.join(HERE, "rows", "slots.csv"),
            fns={"payload_js": payload_js},
            name=os.path.basename(out_path),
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
        "invariants_checked": len(invariants),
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
    if "--table" in sys.argv:
        tname = sys.argv[sys.argv.index("--table") + 1]
        O, sps, loose, _ = load_objects_with_recipes(os.environ.get("REBUILD_ROWS") or None)
        sp = sps[tname]
        w = csv.DictWriter(sys.stdout, [d["col"] for d in sp.cols], lineterminator="\n")
        w.writeheader()
        w.writerows(sp.project(O))
        sys.exit(0)
    build(verify_only="--verify-only" in sys.argv)
