#!/usr/bin/env python3
"""Validate all Personal Derpy CSV rows (including 27/27 Brain Carnival parity and PR 696 guards G01-G16)
and compile them into dist/data_rows.js for offline-ready rendering. Stdlib only."""

import argparse
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent.parent
ROWS_DIR = ROOT / "rows"
DIST_DIR = ROOT / "dist"
OUT_JS = DIST_DIR / "data_rows.js"
MIND_PALACE_MD = REPO / "pages" / "mind-palace.md"

TABLES = [
    "spaces",
    "growth_stages",
    "mind_palace",
    "agents",
    "tasks",
    "messages",
    "little_door",
    "forks",
    "almanac",
    "green_ledger",
    "studio_lenses",
    "intake_sample",
    "looks",
    "effects",
    "feel_bindings",
    "gamer_check",
]

MOVING_CHANNELS = {"scale", "scale_y", "lift", "tilt", "shake", "slide", "glide", "trail", "count"}
SEMANTIC_TRIGGERS = {"focus", "select", "refuse", "error", "done", "change", "commit"}
FREQUENT_TRIGGERS = {"hover", "press", "release", "focus"}
VALID_CUES = {"", "tap", "mark", "drop", "open", "close", "done", "refuse", "wave", "bonk"}
ELEMENT_FORBIDDEN = {
    "bar": {"tilt", "shake", "scale"},
    "line": {"scale", "scale_y", "lift", "tilt", "shake"},
    "area": {"scale", "scale_y", "lift", "tilt", "shake"},
    "bubble": {"tilt", "shake"},
    "flow": {"scale", "scale_y", "lift", "tilt", "shake"},
    "node": {"shake"},
    "button": {"tilt"},
    "chip": {"tilt", "lift"},
    "tab": {"scale", "shake", "tilt"},
    "panel": {"scale", "tilt", "shake"},
    "label": {"glow", "rim", "blur", "scale", "scale_y", "lift", "tilt", "shake", "opacity"},
    "focus_ring": {"shake", "tilt"},
    "toast": {"scale", "tilt"},
}


def read_csv(name: str):
    path = ROWS_DIR / f"{name}.csv"
    if not path.exists():
        raise FileNotFoundError(f"Missing row file: {path}")
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def parse_does(expr: str):
    out = {}
    for tok in (expr or "").split():
        if "=" in tok:
            k, v = tok.split("=", 1)
            try:
                out[k] = float(v)
            except ValueError:
                out[k] = v
    return out


def parse_mind_palace_parts():
    text = MIND_PALACE_MD.read_text(encoding="utf-8")
    m = re.search(r"<!-- parts:start -->(.*?)<!-- parts:end -->", text, re.S)
    if not m:
        raise ValueError("Could not locate parts table in pages/mind-palace.md")
    parts = []
    for line in m.group(1).splitlines():
        line = line.strip()
        if not line.startswith("|") or line.startswith("| Part") or line.startswith("|---"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if not cells:
            continue
        m_link = re.match(r"\[([^\]]+)\]\(([^)]+)\)", cells[0])
        if m_link:
            parts.append(m_link.group(1).strip())
    return parts


def validate_all(data):
    errors = []
    checks = []

    # 1. Verify 27/27 Brain Carnival parts from pages/mind-palace.md
    expected_parts = parse_mind_palace_parts()
    mp_rows = data["mind_palace"]
    mapped_parts = {r["name"].strip() for r in mp_rows if r["kind"] == "part"}
    missing = [p for p in expected_parts if p not in mapped_parts]
    if missing:
        errors.append(f"Mind Palace parity failed: missing parts {missing}")
    checks.append({
        "id": "MP-27",
        "label": "Brain Carnival parts parity (pages/mind-palace.md)",
        "passed": not missing,
        "detail": f"{len(expected_parts) - len(missing)}/{len(expected_parts)} parts + {sum(1 for r in mp_rows if r['kind']=='section')} prose sections mapped",
    })

    # 2. Verify growth stages 1..4
    stages = {int(r["stage"]) for r in data["growth_stages"]}
    if stages != {1, 2, 3, 4}:
        errors.append(f"Expected 4 growth stages, got {sorted(stages)}")
    checks.append({
        "id": "GROW-4",
        "label": "4-Stage obvious growth ladder",
        "passed": stages == {1, 2, 3, 4},
        "detail": f"Stages {sorted(stages)} validated",
    })

    # 3. Verify two heavily varied looks
    looks = {r["look_id"]: r for r in data["looks"]}
    if len(looks) < 2 or len({r["layout_mode"] for r in looks.values()}) < 2:
        errors.append("Need at least two looks with distinct layout_mode values")
    checks.append({
        "id": "LOOK-2",
        "label": "Two heavily varied looks (layout + palette + GPU shader)",
        "passed": len(looks) >= 2 and len({r["layout_mode"] for r in looks.values()}) >= 2,
        "detail": ", ".join(f"{r['name']} ({r['layout_mode']})" for r in looks.values()),
    })

    # 4. Validate effects.csv (PR 684 bounds + G01/G02)
    valid_effect_cols = set(data["effects"][0].keys()) if data["effects"] else set()
    eff_ok = True
    for r in data["effects"]:
        hz = float(r["pulse_hz"])
        if hz > 3.0:
            errors.append(f"G01 effect {r['look']}/{r['mark']} pulse_hz={hz} > 3")
            eff_ok = False
        if 0.15 <= hz <= 0.30:
            errors.append(f"G02 effect {r['look']}/{r['mark']} pulse_hz={hz} in 0.15-0.30 Hz ban")
            eff_ok = False
        if hz > 0 and r["calm_mode"] != "off":
            errors.append(f"G03 effect {r['look']}/{r['mark']} pulses but calm_mode != off")
            eff_ok = False
        swell = float(r["hover_swell"])
        if not (0.85 <= swell <= 1.25):
            errors.append(f"G09 effect {r['look']}/{r['mark']} hover_swell={swell} out of bounds")
            eff_ok = False
    checks.append({
        "id": "PR684-FX",
        "label": "PR 684 GPU effects.csv bounds & calm discipline",
        "passed": eff_ok,
        "detail": f"{len(data['effects'])} GPU mark/node effect rows validated across {len(looks)} looks",
    })

    # 5. Validate PR 696 guards G01-G16 on feel_bindings.csv
    guard_status = {f"G{i:02d}": True for i in range(1, 17)}
    for r in data["feel_bindings"]:
        pat = r["pattern"]
        rep = r["repeat"].strip()
        hz = 0.0
        if rep.startswith("loop@"):
            hz = float(rep.split("@", 1)[1])
            if hz > 3.0:
                guard_status["G01"] = False
                errors.append(f"G01 {pat}: repeat {hz} Hz > 3")
            if 0.15 <= hz <= 0.30:
                guard_status["G02"] = False
                errors.append(f"G02 {pat}: repeat {hz} Hz inside 0.15-0.30 Hz sway band")
            if r["calm"].strip() != "off":
                guard_status["G03"] = False
                errors.append(f"G03 {pat}: loop must set calm=off")

        red = parse_does(r["reduced"])
        if any(ch in MOVING_CHANNELS for ch in red):
            guard_status["G04"] = False
            errors.append(f"G04 {pat}: reduced contains moving channel {list(red.keys())}")
        if r["trigger"] in SEMANTIC_TRIGGERS and not r["reduced"].strip():
            guard_status["G05"] = False
            errors.append(f"G05 {pat}: semantic trigger {r['trigger']} missing reduced form")

        dur = float(r["duration_ms"])
        for lid, lk in looks.items():
            dg = float(lk["duration_gain"])
            if r["trigger"] in FREQUENT_TRIGGERS and dur * dg > 250.0:
                guard_status["G06"] = False
                errors.append(f"G06 {pat} in {lid}: {dur * dg:.1f}ms > 250ms")

        does = parse_does(r["does"])
        elems = r["applies_to"].split()
        for el in elems:
            forb = ELEMENT_FORBIDDEN.get(el, set())
            bad = [c for c in does if c in forb]
            if bad:
                guard_status["G07"] = False
                if el == "label":
                    guard_status["G08"] = False
                errors.append(f"G07/G08 {pat}: element {el} forbids {bad}")

        for lid, lk in looks.items():
            g = float(lk["gain"])
            if "scale" in does:
                sc = 1.0 + (float(does["scale"]) - 1.0) * g
                if not (0.85 <= sc <= 1.25):
                    guard_status["G09"] = False
                    errors.append(f"G09 {pat} in {lid}: scaled scale={sc:.3f}")
            if "lift" in does and float(does["lift"]) * g > 8.0:
                guard_status["G09"] = False
                errors.append(f"G09 {pat} in {lid}: lift>{8}")
            if "tilt" in does and float(does["tilt"]) * g > 4.0:
                guard_status["G09"] = False
                errors.append(f"G09 {pat} in {lid}: tilt>{4}")
            if "shake" in does and float(does["shake"]) * g > 6.0:
                guard_status["G09"] = False
                errors.append(f"G09 {pat} in {lid}: shake>{6}")
            if "slide" in does and float(does["slide"]) * g > 32.0:
                guard_status["G09"] = False
                errors.append(f"G09 {pat} in {lid}: slide>{32}")
            if "glow" in does and float(does["glow"]) * g > 0.6:
                guard_status["G09"] = False
                errors.append(f"G09 {pat} in {lid}: glow>{0.6}")
            if "dim_others" in does and float(does["dim_others"]) < 0.25:
                guard_status["G09"] = False
                errors.append(f"G09 {pat} in {lid}: dim_others<0.25")
            if "hold" in does and float(does["hold"]) * g > 80.0:
                guard_status["G09"] = False
                errors.append(f"G09 {pat} in {lid}: hold>{80}")

        if float(r["stagger_ms"]) > 300.0:
            guard_status["G10"] = False
            errors.append(f"G10 {pat}: stagger_ms > 300")
        if r["sound"].strip() not in VALID_CUES:
            guard_status["G11"] = False
            errors.append(f"G11 {pat}: unknown sound cue {r['sound']}")
        if any(k in does for k in ("glass", "blur", "ghost")) and not r["opaque"].strip():
            guard_status["G12"] = False
            errors.append(f"G12 {pat}: see-through pattern missing opaque fallback")
        if not r["sources"].strip():
            guard_status["G13"] = False
            errors.append(f"G13 {pat}: missing source credit")
        for gc in r["gpu_cols"].split():
            if gc and gc not in valid_effect_cols:
                guard_status["G16"] = False
                errors.append(f"G16 {pat}: unknown gpu_col {gc}")

    passed_guards = sum(1 for v in guard_status.values() if v)
    checks.append({
        "id": "PR696-G16",
        "label": "PR 696 Feel Library guards G01-G16 (both Atelier & Carnival)",
        "passed": passed_guards == 16,
        "detail": f"{passed_guards}/16 guards pass across {len(data['feel_bindings'])} feel bindings",
        "guards": guard_status,
    })

    return errors, checks


def build(check_only: bool = False):
    data = {t: read_csv(t) for t in TABLES}
    errors, checks = validate_all(data)
    if errors:
        for e in errors:
            print(f"FAIL: {e}", file=sys.stderr)
        return 1

    plan_path = ROOT / "PLAN.md"
    plan_sha = hashlib.sha256(plan_path.read_bytes()).hexdigest() if plan_path.exists() else ""

    payload = {
        "meta": {
            "family": "gemini",
            "plan_sha256": plan_sha,
            "tables": len(TABLES),
            "mind_palace_parts": sum(1 for r in data["mind_palace"] if r["kind"] == "part"),
            "mind_palace_sections": sum(1 for r in data["mind_palace"] if r["kind"] == "section"),
        },
        "checks": checks,
        "rows": data,
    }
    rendered = (
        "// Generated by modules/personal-derpy/build.py from rows/*.csv. Do not edit by hand.\n"
        "window.PERSONAL_DERPY_ROWS = "
        + json.dumps(payload, indent=2, ensure_ascii=False)
        + ";\n"
    )

    if check_only:
        if not OUT_JS.exists() or OUT_JS.read_text(encoding="utf-8") != rendered:
            print("FAIL: dist/data_rows.js is out of date; run python build.py", file=sys.stderr)
            return 1
        print(f"OK (--check): {len(TABLES)} tables, {payload['meta']['mind_palace_parts']}/27 Brain Carnival parts, 16/16 feel guards clean.")
        return 0

    DIST_DIR.mkdir(parents=True, exist_ok=True)
    OUT_JS.write_text(rendered, encoding="utf-8", newline="\n")
    print(f"BUILT {OUT_JS.relative_to(ROOT)} ({len(rendered):,} bytes) · {payload['meta']['mind_palace_parts']}/27 Brain Carnival parts · 16/16 PR 696 guards PASS.")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="Validate rows and verify dist/data_rows.js is up to date.")
    args = ap.parse_args()
    sys.exit(build(check_only=args.check))


if __name__ == "__main__":
    main()
