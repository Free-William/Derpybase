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
  python modules/swatch/swatch.py gate
  python modules/swatch/swatch.py report --format md
"""
import argparse
import csv
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
MIN_DE = 12.0   # CIE76 distance below which two marks are easy to confuse at chart sizes
HEX_RE = re.compile(r"#[0-9a-fA-F]{6}\b")
PALETTE_COLS = ("id", "group", "name", "source", "extract", "bg", "min_contrast", "min_de", "colours", "notes")
BASELINE_COLS = ("palette", "check", "colours", "vision", "value", "reason")
FINDING_COLS = ("palette", "group", "source", "bg", "check", "colours", "vision", "value", "why")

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


def norm_hex(hex_):
    h = hex_.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    parse("#" + h)
    return "#" + h.lower()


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
    items = [(c, parse(c)) for c in colours]
    out = []
    seen_contrast = set()
    for c, v in items:
        key = norm_hex(c)
        if key in seen_contrast:
            continue
        seen_contrast.add(key)
        r = contrast(v, bg)
        if r < min_text:
            out.append(("contrast", c, "typical", round(r, 2), "below %.1f:1 against %s" % (min_text, on)))
    for kind in SIM:
        labs = [lab(simulate(v, kind)) for _, v in items]
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                d = delta_e(labs[i], labs[j])
                if d < min_de:
                    a, b = items[i][0], items[j][0]
                    out.append(("tell-apart", "%s|%s" % (a, b), kind, round(d, 1),
                                "only %.1f apart for %s vision (needs %.0f)" % (d, kind, min_de)))
    return out


def _read_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        return reader.fieldnames or [], list(reader)


def _balanced_literal(text, start):
    """Return the first balanced [...] or {...} slice starting at or after start."""
    i = start
    while i < len(text) and text[i] not in "[{":
        if text[i] == "\n":
            return None
        i += 1
    if i >= len(text):
        return None
    open_ch = text[i]
    close_ch = "]" if open_ch == "[" else "}"
    depth = 0
    quote = None
    esc = False
    for j in range(i, len(text)):
        ch = text[j]
        if quote:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == quote:
                quote = None
            continue
        if ch in ("'", '"', "`"):
            quote = ch
        elif ch == open_ch:
            depth += 1
        elif ch == close_ch:
            depth -= 1
            if depth == 0:
                return text[i:j + 1]
    return None


def extract_colours(root, source, extract):
    """Extract hex colours from a palette's live source file, or None if extract == 'manual'."""
    if extract == "manual":
        return None
    path = os.path.join(root, *source.split("/"))
    if not os.path.isfile(path):
        raise FileNotFoundError("source not found: %s" % source)
    if extract.startswith("csv:"):
        col = extract[4:]
        fields, rows = _read_csv(path)
        if col not in fields:
            raise ValueError("%s: column %r not found" % (source, col))
        return [r[col].strip() for r in rows if (r.get(col) or "").strip()]
    if extract.startswith("js:") or extract.startswith("js-unique:"):
        unique = extract.startswith("js-unique:")
        token = extract.split(":", 1)[1]
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        pos = text.find(token)
        if pos < 0:
            raise ValueError("%s: token %r not found" % (source, token))
        block = _balanced_literal(text, pos + len(token))
        if block is None:
            raise ValueError("%s: no [...] or {...} literal after %r" % (source, token))
        cols = HEX_RE.findall(block)
        if unique:
            seen = set()
            dedup = []
            for c in cols:
                k = c.lower()
                if k not in seen:
                    seen.add(k)
                    dedup.append(c)
            cols = dedup
        return cols
    raise ValueError("unknown extract mode: %r" % extract)


def load_palettes(path):
    """Load and validate palettes.csv rows."""
    fields, rows = _read_csv(path)
    missing = [c for c in PALETTE_COLS if c not in fields]
    if missing:
        raise ValueError("palettes.csv missing columns: %s" % ", ".join(missing))
    seen_ids = set()
    out = []
    for idx, r in enumerate(rows, 2):
        pid = (r.get("id") or "").strip()
        if not pid:
            raise ValueError("palettes.csv:%d: blank id" % idx)
        if pid in seen_ids:
            raise ValueError("palettes.csv:%d: duplicate id %r" % (idx, pid))
        seen_ids.add(pid)
        for req in ("group", "name", "source", "extract", "bg", "colours"):
            if not (r.get(req) or "").strip():
                raise ValueError("palettes.csv:%d (%s): blank %s" % (idx, pid, req))
        parse(r["bg"])
        cols = [c.strip() for c in r["colours"].split("|") if c.strip()]
        if not cols:
            raise ValueError("palettes.csv:%d (%s): no colours" % (idx, pid))
        for c in cols:
            parse(c)
        min_c = float(r["min_contrast"])
        min_d = float(r["min_de"])
        if not (math.isfinite(min_c) and min_c > 0):
            raise ValueError("palettes.csv:%d (%s): min_contrast must be > 0" % (idx, pid))
        if not (math.isfinite(min_d) and min_d > 0):
            raise ValueError("palettes.csv:%d (%s): min_de must be > 0" % (idx, pid))
        out.append({
            "id": pid,
            "group": r["group"].strip(),
            "name": r["name"].strip(),
            "source": r["source"].strip(),
            "extract": r["extract"].strip(),
            "bg": r["bg"].strip(),
            "min_contrast": min_c,
            "min_de": min_d,
            "colours": cols,
            "notes": (r.get("notes") or "").strip(),
        })
    return out


def finding_key(palette, kind, colours, vision):
    return (palette, kind, colours.lower(), vision)


def load_baseline(path):
    """Load baseline.csv (known pre-gate palette findings)."""
    if not path or not os.path.isfile(path):
        return {}
    fields, rows = _read_csv(path)
    missing = [c for c in BASELINE_COLS if c not in fields]
    if missing:
        raise ValueError("baseline.csv missing columns: %s" % ", ".join(missing))
    out = {}
    for idx, r in enumerate(rows, 2):
        key = finding_key(r["palette"].strip(), r["check"].strip(), r["colours"].strip(), r["vision"].strip())
        if not all(key):
            raise ValueError("baseline.csv:%d: blank key column" % idx)
        if key in out:
            raise ValueError("baseline.csv:%d: duplicate baseline row %r" % (idx, key))
        out[key] = r
    return out


def _palette_stats(colours, bg):
    bg_rgb = parse(bg)
    items = [(c, parse(c)) for c in colours]
    worst_c = min((contrast(v, bg_rgb) for _, v in items), default=0.0)
    worst_d = None
    worst_v = ""
    if len(items) >= 2:
        for kind in SIM:
            labs = [lab(simulate(v, kind)) for _, v in items]
            for i in range(len(items)):
                for j in range(i + 1, len(items)):
                    d = delta_e(labs[i], labs[j])
                    if worst_d is None or d < worst_d:
                        worst_d = d
                        worst_v = kind
    return round(worst_c, 2), (round(worst_d, 1) if worst_d is not None else None), worst_v


def gate(root=REPO, palettes_path=None, baseline_path=None, strict=False):
    """Audit every palette in palettes.csv against its live source and Swatch's rules."""
    pal_path = palettes_path or os.path.join(root, "modules", "swatch", "palettes.csv")
    base_path = baseline_path if baseline_path is not None else os.path.join(root, "modules", "swatch", "baseline.csv")
    palettes = load_palettes(pal_path)
    baseline = {} if strict else load_baseline(base_path)

    summaries = []
    all_findings = []
    new_findings = []
    seen_baseline = set()

    for p in palettes:
        pid = p["id"]
        sync_error = ""
        try:
            live = extract_colours(root, p["source"], p["extract"])
            if live is not None and [norm_hex(c) for c in live] != [norm_hex(c) for c in p["colours"]]:
                sync_error = "source colours (%s) differ from palettes.csv (%s)" % (
                    "|".join(live), "|".join(p["colours"]))
        except (OSError, ValueError) as exc:
            sync_error = str(exc)

        raw = check(p["colours"], on=p["bg"], min_text=p["min_contrast"], min_de=p["min_de"])
        worst_c, worst_d, worst_v = _palette_stats(p["colours"], p["bg"])
        c_n = sum(1 for x in raw if x[0] == "contrast")
        t_n = sum(1 for x in raw if x[0] == "tell-apart")
        p_new = 0

        if sync_error:
            row = {
                "palette": pid, "group": p["group"], "source": p["source"], "bg": p["bg"],
                "check": "sync", "colours": p["source"], "vision": "source", "value": 0, "why": sync_error,
            }
            all_findings.append(row)
            new_findings.append(row)
            p_new += 1

        for kind, cols, vision, val, why in raw:
            row = {
                "palette": pid, "group": p["group"], "source": p["source"], "bg": p["bg"],
                "check": kind, "colours": cols, "vision": vision, "value": val, "why": why,
            }
            all_findings.append(row)
            key = finding_key(pid, kind, cols, vision)
            if key in baseline:
                seen_baseline.add(key)
            else:
                new_findings.append(row)
                p_new += 1

        status = "fail" if p_new else ("pass" if not raw else "baseline")
        summaries.append({
            "id": pid, "group": p["group"], "name": p["name"], "source": p["source"], "bg": p["bg"],
            "count": len(p["colours"]), "min_contrast": p["min_contrast"], "min_de": p["min_de"],
            "worst_contrast": worst_c, "worst_de": worst_d, "worst_vision": worst_v,
            "contrast_findings": c_n, "tell_apart_findings": t_n, "new_findings": p_new,
            "sync_error": sync_error, "status": status,
        })

    stale = [dict(row) for key, row in baseline.items() if key not in seen_baseline]
    return {
        "palettes": summaries,
        "findings": all_findings,
        "new_findings": new_findings,
        "stale_baseline": stale,
        "ok": len(new_findings) == 0,
    }


def format_markdown(result):
    """Render a concise Markdown findings table for every audited palette."""
    lines = [
        "| Palette | Group | Source | Bg | Colours | Worst contrast | Worst delta-E | Contrast fails | Tell-apart fails | Status |",
        "|---|---|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for s in result["palettes"]:
        wd = "%s (%s)" % (s["worst_de"], s["worst_vision"]) if s["worst_de"] is not None else "-"
        lines.append("| `%s` | %s | `%s` | `%s` | %d | %.2f:1 | %s | %d | %d | %s |" % (
            s["id"], s["group"], s["source"], s["bg"], s["count"],
            s["worst_contrast"], wd, s["contrast_findings"], s["tell_apart_findings"], s["status"],
        ))
    return "\n".join(lines) + "\n"


def write_findings_csv(result, out_path):
    with open(out_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FINDING_COLS, lineterminator="\n")
        w.writeheader()
        for f in result["findings"]:
            w.writerow({k: f[k] for k in FINDING_COLS})


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("check", help="check a single comma-separated palette")
    c.add_argument("colours", help="comma-separated hex colours")
    c.add_argument("--on", default="#ffffff", help="background colour")
    c.add_argument("--min-text", type=float, default=3.0, help="least contrast ratio (4.5 for body text)")
    c.add_argument("--min-de", type=float, default=MIN_DE, help="least CIE76 Lab distance between any pair")

    g = sub.add_parser("gate", help="check every palette in palettes.csv against Swatch and its live source")
    g.add_argument("--root", default=REPO, help="repository root directory")
    g.add_argument("--palettes", default=None, help="path to palettes.csv")
    g.add_argument("--baseline", default=None, help="path to baseline.csv")
    g.add_argument("--strict", action="store_true", help="ignore baseline.csv (fail on any finding)")
    g.add_argument("--fail-on-stale", action="store_true", help="also fail if baseline.csv has fixed rows")
    g.add_argument("--json", action="store_true", help="print full JSON report")

    r = sub.add_parser("report", help="print the findings table across all palettes")
    r.add_argument("--root", default=REPO, help="repository root directory")
    r.add_argument("--palettes", default=None, help="path to palettes.csv")
    r.add_argument("--baseline", default=None, help="path to baseline.csv")
    r.add_argument("--strict", action="store_true", help="mark any finding as fail instead of baseline")
    r.add_argument("--format", choices=("md", "csv"), default="md", help="output format")
    r.add_argument("--out", default=None, help="write report to a file instead of stdout")

    a = ap.parse_args(argv)
    if a.cmd == "check":
        found = check([x for x in a.colours.split(",") if x.strip()], a.on, a.min_text, a.min_de)
        print(json.dumps([dict(zip(("check", "colours", "vision", "value", "why"), f)) for f in found], indent=1))
        return 1 if found else 0

    res = gate(root=a.root, palettes_path=a.palettes, baseline_path=a.baseline, strict=a.strict)
    if a.cmd == "report":
        if a.format == "csv":
            if a.out:
                write_findings_csv(res, a.out)
            else:
                w = csv.DictWriter(sys.stdout, fieldnames=FINDING_COLS, lineterminator="\n")
                w.writeheader()
                for f in res["findings"]:
                    w.writerow({k: f[k] for k in FINDING_COLS})
        else:
            md = format_markdown(res)
            if a.out:
                with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(md)
            else:
                sys.stdout.write(md)
        return 0

    if a.json:
        print(json.dumps(res, indent=1))
    else:
        n_pal = len(res["palettes"])
        n_pass = sum(1 for s in res["palettes"] if s["status"] == "pass")
        n_all = len(res["findings"])
        n_new = len(res["new_findings"])
        n_stale = len(res["stale_baseline"])
        print("palette gate: %d palettes (%d clean, %d total findings, %d new, %d stale baseline)" % (
            n_pal, n_pass, n_all, n_new, n_stale))
        for f in res["new_findings"]:
            print("  NEW  %-22s %-10s %-16s %-8s %s" % (
                f["palette"], f["check"], f["colours"], f["vision"], f["why"]))
        for s in res["stale_baseline"]:
            print("  FIXED %-21s %-10s %-16s %-8s (remove from baseline.csv)" % (
                s["palette"], s["check"], s["colours"], s["vision"]))
        if not res["new_findings"]:
            print("ok: every finding is in the baseline (%d), none new" % n_all)
    if res["new_findings"] or (a.fail_on_stale and res["stale_baseline"]):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
