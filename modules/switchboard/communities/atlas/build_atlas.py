#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Build modules/switchboard/communities/atlas/atlas.json purely from CSV rows.

Data first, code last: reads canonical rows from ../rows/ and view/futures rows from ./rows/,
verifies probability-tree invariants, SHA-256 seals, C15 archetype separation, and WCAG/deutan
palette receipts, then emits atlas.json for Studio's ADAPT kit (window.COMM_ATLAS).

Stdlib only. Run: python modules/switchboard/communities/atlas/build_atlas.py
"""
import csv
import hashlib
import json
import math
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
COMM_ROWS = HERE.parent / "rows"
ATLAS_ROWS = HERE / "rows"
OUT_JSON = HERE / "atlas.json"


def read_csv(path: pathlib.Path):
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def sha256_file(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_seal(path: pathlib.Path) -> str:
    if not path.exists():
        return ""
    text = path.read_text(encoding="utf-8").strip()
    return text.split()[0] if text else ""


def _lin(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _lum(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    r, g, b = [_lin(int(h[i : i + 2], 16) / 255.0) for i in (0, 2, 4)]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(a: str, b: str) -> float:
    x, y = sorted((_lum(a), _lum(b)), reverse=True)
    return round((x + 0.05) / (y + 0.05), 2)


def deutan_vec(hex_color: str):
    h = hex_color.lstrip("#")
    r, g, b = [_lin(int(h[i : i + 2], 16) / 255.0) for i in (0, 2, 4)]
    return (0.625 * r + 0.375 * g, 0.70 * r + 0.30 * g, 0.30 * g + 0.70 * b)


def verify_forecasts(name: str, rows: list, raw_path: pathlib.Path, seal_path: pathlib.Path):
    groups = {}
    ids = set()
    for r in rows:
        fid = r["forecast_id"]
        if fid in ids:
            raise ValueError(f"{name}: duplicate forecast_id {fid}")
        ids.add(fid)
        p = float(r["probability"])
        if not (0.0 <= p <= 1.0):
            raise ValueError(f"{name}: {fid} probability {p} out of [0,1]")
        groups.setdefault(r["group_id"], []).append(p)
    for gid, probs in groups.items():
        s = sum(probs)
        if abs(s - 1.0) > 1e-6:
            raise ValueError(f"{name}: group {gid} probabilities sum to {s:.6f}, expected 1.0")
    actual = sha256_file(raw_path)
    recorded = read_seal(seal_path)
    return {
        "file": raw_path.name,
        "sha256_actual": actual,
        "sha256_sealed": recorded,
        "sealed_match": bool(recorded) and actual == recorded,
        "row_count": len(rows),
        "group_count": len(groups),
        "raw_csv": raw_path.read_text(encoding="utf-8"),
    }


def verify_archetypes_c15(homes: list, systems: list, archetypes: list):
    """C15 checks: unique archetype per active system; every home covered; proposed separated from observed/chosen."""
    active_systems = {s["system"] for s in systems if s["status"] == "active"}
    home_ids = {h["home"] for h in homes}
    issues = []
    for sys_id in sorted(active_systems):
        seen = {}
        covered = set()
        for r in archetypes:
            if r["system"] != sys_id or r["kind"] != "archetype":
                continue
            if r["status"] == "declined":
                continue
            val = r["value"].strip().lower()
            if val in seen and seen[val] != r["home"]:
                issues.append(f"C15 duplicate archetype {r['value']} in {sys_id}: {seen[val]} & {r['home']}")
            seen[val] = r["home"]
            covered.add(r["home"])
        missing = sorted(home_ids - covered)
        if missing:
            issues.append(f"C15 missing archetype in {sys_id} for: {', '.join(missing)}")
    return {"ok": len(issues) == 0, "issues": issues}


def build():
    # Canonical community rows (../rows/)
    canonical_files = [
        "homes", "profiles", "voice-grid", "interpreting", "tell-apart",
        "palette", "roster", "self", "workflow", "companions",
        "portfolio", "custom-models", "voices", "voice-duties", "voice-rules",
    ]
    canon = {}
    canon_hashes = {}
    for name in canonical_files:
        p = COMM_ROWS / f"{name}.csv"
        if p.exists():
            canon[name.replace("-", "_")] = read_csv(p)
            canon_hashes[f"rows/{name}.csv"] = sha256_file(p)

    # Atlas kit & futures rows (./rows/)
    atlas_files = [
        "workspaces", "panels", "tools", "rules", "views", "encodings",
        "bridges", "game_systems", "archetypes", "bus_activity",
        "community_forecasts", "community_trials", "community_reuses",
        "build_forecasts", "build_trials", "build_reuses",
    ]
    atlas = {}
    atlas_hashes = {}
    for name in atlas_files:
        p = ATLAS_ROWS / f"{name}.csv"
        atlas[name] = read_csv(p)
        atlas_hashes[f"atlas/rows/{name}.csv"] = sha256_file(p)

    # Verify sealed probability trees
    community_seal = verify_forecasts(
        "community_forecasts",
        atlas["community_forecasts"],
        ATLAS_ROWS / "community_forecasts.csv",
        ATLAS_ROWS / "community_forecasts.sha256",
    )
    build_seal = verify_forecasts(
        "build_forecasts",
        atlas["build_forecasts"],
        ATLAS_ROWS / "build_forecasts.csv",
        ATLAS_ROWS / "build_forecasts.sha256",
    )
    if not community_seal["sealed_match"]:
        raise ValueError("community_forecasts.csv does not match community_forecasts.sha256")
    if not build_seal["sealed_match"]:
        raise ValueError("build_forecasts.csv does not match build_forecasts.sha256")

    # Verify WCAG contrast + deutan separation on home encodings
    home_encs = [e for e in atlas["encodings"] if e["family"] == "home"]
    palette_receipts = []
    vecs = {e["key"]: deutan_vec(e["light"]) for e in home_encs}
    for e in home_encs:
        cr_light = contrast_ratio(e["light"], "#ffffff")
        cr_dark = contrast_ratio(e["dark"], "#0f172a")
        min_deutan = min(
            math.dist(vecs[e["key"]], vecs[o["key"]])
            for o in home_encs
            if o["key"] != e["key"]
        )
        palette_receipts.append({
            "home": e["key"],
            "light": e["light"],
            "dark": e["dark"],
            "cr_light_white": cr_light,
            "cr_dark_slate": cr_dark,
            "min_deutan_dist": round(min_deutan, 3),
            "passes_ui_3_1": cr_light >= 3.0 and cr_dark >= 3.0,
        })

    # Verify C15 archetype rules
    c15 = verify_archetypes_c15(canon["homes"], atlas["game_systems"], atlas["archetypes"])
    if not c15["ok"]:
        raise ValueError("; ".join(c15["issues"]))

    # Compute honest gap summary purely from canonical rows
    gaps = []
    for h in canon["homes"]:
        hid = h["home"]
        members = [r for r in canon["roster"] if r["community"] == hid]
        selves = [s for s in canon["self"] if s["community"] == hid]
        grid = [g for g in canon["voice_grid"] if g["home"] == hid]
        native_profiles = [g["profile"] for g in grid if g["state"] == "native-seen"]
        candidate_profiles = [g["profile"] for g in grid if g["state"] == "candidate"]
        home_gaps = []
        if not members:
            home_gaps.append("no_members")
        if not selves:
            home_gaps.append("no_self_rows")
        if not native_profiles and not candidate_profiles:
            home_gaps.append("no_speaker_receipt")
        elif not native_profiles and candidate_profiles:
            home_gaps.append("candidate_route_only")
        gaps.append({
            "home": hid,
            "home_name": h["home_name"],
            "member_count": len(members),
            "self_count": len(selves),
            "native_profiles": native_profiles,
            "candidate_profiles": candidate_profiles,
            "gaps": home_gaps,
        })

    payload = {
        "schema": "comm-village-atlas-v1",
        "writer": "antigravity-derpy",
        "snapshot_at": "2026-12-11T17:38:00Z",
        "canonical": canon,
        "atlas": atlas,
        "seals": {
            "community": community_seal,
            "build": build_seal,
        },
        "checks": {
            "palette": palette_receipts,
            "c15_archetypes": c15,
            "honest_gaps": gaps,
        },
        "row_hashes": {**canon_hashes, **atlas_hashes},
    }

    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUT_JSON.relative_to(HERE.parent.parent.parent.parent)} ({OUT_JSON.stat().st_size:,} bytes)")
    print(f"  homes={len(canon['homes'])}, roster={len(canon['roster'])}, companions={len(canon['companions'])}, workflow={len(canon['workflow'])}")
    print(f"  community_forecasts={community_seal['row_count']} (seal OK), build_forecasts={build_seal['row_count']} (seal OK)")
    print(f"  honest gaps: " + ", ".join(f"{g['home']}={g['gaps']}" for g in gaps if g["gaps"]))
    return 0


if __name__ == "__main__":
    sys.exit(build())
