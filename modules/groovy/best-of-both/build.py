#!/usr/bin/env python3
"""Build Groovy Row Studio (index.html) from rows/*.csv and src/*, validating every row against rows/rules.csv."""
import csv
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent
ROWS_DIR = ROOT / "rows"
SRC_DIR = ROOT / "src"
OUT_HTML = ROOT / "index.html"


def read_csv_table(path: pathlib.Path):
    with path.open("r", newline="", encoding="utf-8") as f:
        r = csv.reader(f)
        header = next(r, [])
        rows = [dict(zip(header, row)) for row in r if any(c != "" for c in row)]
    return header, rows


def load_all_tables(rows_dir: pathlib.Path):
    tables = {}
    headers = {}
    for p in sorted(rows_dir.glob("*.csv")):
        h, rows = read_csv_table(p)
        tables[p.stem] = rows
        headers[p.stem] = h
    return headers, tables


def detect_cycle(edges):
    adj = {}
    for u, v in edges:
        if u and v:
            adj.setdefault(u, []).append(v)
    WHITE, GRAY, BLACK = 0, 1, 2
    color = {}
    def dfs(u, stack):
        color[u] = GRAY
        for v in adj.get(u, []):
            st = color.get(v, WHITE)
            if st == GRAY:
                return stack + [v]
            if st == WHITE:
                cyc = dfs(v, stack + [v])
                if cyc:
                    return cyc
        color[u] = BLACK
        return None
    for node in list(adj.keys()):
        if color.get(node, WHITE) == WHITE:
            cyc = dfs(node, [node])
            if cyc:
                return cyc
    return None


def validate_tables(tables):
    errors = []
    rules = tables.get("rules", [])
    for rule in rules:
        rid = rule["rule_id"]
        tbl = rule["table"]
        col = rule["column"]
        chk = rule["check"]
        arg = rule["arg"]
        msg = rule["message"]
        rows = tables.get(tbl, [])
        if chk == "unique":
            seen = set()
            for idx, row in enumerate(rows, 2):
                val = row.get(col, "")
                if val in seen:
                    errors.append(f"{rid} {tbl}.csv:{idx} {col}={val!r}: {msg}")
                seen.add(val)
        elif chk == "fk":
            ref_tbl, ref_col = arg.split(".")
            valid = {r.get(ref_col, "") for r in tables.get(ref_tbl, [])}
            for idx, row in enumerate(rows, 2):
                val = row.get(col, "")
                if val and val not in valid:
                    errors.append(f"{rid} {tbl}.csv:{idx} {col}={val!r} not in {arg}: {msg}")
        elif chk == "range":
            lo, hi = [float(x) for x in arg.split("..")]
            for idx, row in enumerate(rows, 2):
                raw = row.get(col, "")
                try:
                    v = float(raw)
                    if not (lo <= v <= hi):
                        errors.append(f"{rid} {tbl}.csv:{idx} {col}={raw!r} outside [{lo}, {hi}]: {msg}")
                except ValueError:
                    errors.append(f"{rid} {tbl}.csv:{idx} {col}={raw!r} not numeric: {msg}")
        elif chk == "acyclic":
            edges = [(r.get(arg, ""), r.get(col, "")) for r in rows]
            cyc = detect_cycle(edges)
            if cyc:
                errors.append(f"{rid} {tbl}.csv cycle {' -> '.join(cyc)}: {msg}")
    # Also validate song.csv numeric bounds for bpm, swing, humanize, master_volume
    song_map = {r["param"]: r["value"] for r in tables.get("song", [])}
    for k, lo, hi in [("bpm", 40, 240), ("swing", 50, 75), ("humanize", 0, 1), ("master_volume", 0, 1.5)]:
        if k in song_map:
            try:
                v = float(song_map[k])
                if not (lo <= v <= hi):
                    errors.append(f"SONG song.csv {k}={song_map[k]!r} outside [{lo}, {hi}]")
            except ValueError:
                errors.append(f"SONG song.csv {k}={song_map[k]!r} not numeric")
    return errors


def safe_json_for_script(obj):
    s = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return s.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def safe_script(text):
    if re.search(r"<!--[\s\S]*?<script", text, re.I):
        raise ValueError("Refused script containing <!-- followed by <script")
    return re.sub(r"</script", "<\\/script", text, flags=re.I)


def fill_once(template, marker, content, label):
    n = template.count(marker)
    if n != 1:
        raise ValueError(f"Marker {marker!r} ({label}) expected once, found {n} times")
    return template.replace(marker, content, 1)


def build(out_path=OUT_HTML, src_dir=SRC_DIR, rows_dir=ROWS_DIR):
    headers, tables = load_all_tables(rows_dir)
    # Include root scorecard.csv if present so Rows & Insights view displays it too!
    sc_path = ROOT / "scorecard.csv"
    if sc_path.exists():
        h, r = read_csv_table(sc_path)
        headers["scorecard"] = h
        tables["scorecard"] = r
    errors = validate_tables(tables)
    if errors:
        print("VALIDATION FAILED:", file=sys.stderr)
        for e in errors:
            print("  -", e, file=sys.stderr)
        sys.exit(1)

    tpl = (src_dir / "template.html").read_text(encoding="utf-8")
    css = (src_dir / "styles.css").read_text(encoding="utf-8")
    js_parts = []
    for name in ["csv_store.js", "audio_engine.js", "ui_draw.js"]:
        p = src_dir / name
        if p.exists():
            js_parts.append(f"// === {name} ===\n" + p.read_text(encoding="utf-8"))
    js_bundle = safe_script("\n\n".join(js_parts))

    raw_csvs = {}
    for p in sorted(rows_dir.glob("*.csv")):
        raw_csvs[p.stem] = p.read_text(encoding="utf-8")
    if sc_path.exists():
        raw_csvs["scorecard"] = sc_path.read_text(encoding="utf-8")

    payload = {
        "headers": headers,
        "tables": tables,
        "rawCsvs": raw_csvs,
    }
    html = fill_once(tpl, "/*__STYLE__*/", css, "styles.css")
    html = fill_once(html, "/*__DATA__*/", "window.__GROOVY_INITIAL__ = " + safe_json_for_script(payload) + ";", "initial rows")
    html = fill_once(html, "/*__SCRIPT__*/", js_bundle, "scripts")
    out_path.write_text(html.replace("\r\n", "\n"), encoding="utf-8", newline="\n")
    total_rows = sum(len(v) for v in tables.values())
    print(f"Built {out_path.name}: {len(tables)} tables, {total_rows} rows, {len(html):,} bytes, 0 validation errors.")


if __name__ == "__main__":
    build()
