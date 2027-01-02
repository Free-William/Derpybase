#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The engine room's one build step: rows/*.csv and engines.c -> engines_data.js (window.DERPY_ENGINE_ROWS and
window.DERPY_ENGINE_WASM, both builds of the WebAssembly module as base64). Studio's suite and the Tableau and Power BI
plugins load engines_data.js and engines.js; nothing else is generated.

  python build.py           build
  python build.py --check   exit 1 if engines_data.js is stale (CI)

Needs clang with the wasm32 target and wasm-ld (no emscripten, no libc)."""
import base64
import hashlib
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "pagekit"))
import pagekit  # noqa: E402

CFLAGS = ["--target=wasm32", "-O3", "-mbulk-memory", "-nostdlib", "-ffreestanding", "-Wall", "-Wextra", "-Werror",
          "-Wl,--no-entry", "-Wl,--initial-memory=1048576", "-Wl,--max-memory=4294967296"]
BUILDS = {"simd": ["-msimd128"], "plain": []}


def rows():
    return pagekit.folder(os.path.join(HERE, "rows"))


def check_rows(R):
    """The rows refuse what would break a page: every engine's needs name a capability, every job ends in an engine
    that needs nothing (the fallback that is always there), and the tiers rise."""
    caps = {c["id"] for c in R["caps"]}
    bad = []
    for e in R["engines"]:
        for n in filter(None, e["needs"].split("|")):
            if n not in caps:
                bad.append("engine %s:%s needs unknown capability %s" % (e["job"], e["engine"], n))
    for job in sorted({e["job"] for e in R["engines"]}):
        last = sorted((e for e in R["engines"] if e["job"] == job), key=lambda e: int(e["rank"]))[-1]
        if last["needs"]:
            bad.append("job %s has no fallback that needs nothing (last is %s)" % (job, last["engine"]))
    t = [(float(r["min_memory_gb"]), int(r["max_rows"])) for r in R["tiers"]]
    if t != sorted(t):
        bad.append("tiers must rise in memory and rows")
    looks = {r["look"] for r in R.get("looks", [])}
    valid_marks = {"bar", "line", "area", "bubble", "flow", "bigdots"}
    seen_fx = set()
    for fx in R.get("effects", []):
        if fx["look"] not in looks:
            bad.append("effect %s:%s uses unknown look %s" % (fx["look"], fx["mark"], fx["look"]))
        if fx["mark"] not in valid_marks:
            bad.append("effect %s:%s uses unknown mark %s" % (fx["look"], fx["mark"], fx["mark"]))
        key = (fx["look"], fx["mark"])
        if key in seen_fx:
            bad.append("duplicate effect row %s:%s" % key)
        seen_fx.add(key)
        if fx["calm_mode"] not in ("static", "off"):
            bad.append("effect %s:%s invalid calm_mode %s" % (fx["look"], fx["mark"], fx["calm_mode"]))
        for k, lo, hi in (
            ("bloom", 0, 1), ("bevel", 0, 1), ("glass_alpha", 0, 1), ("pulse_amp", 0, 0.25), ("hover_swell", 1, 1.5),
            ("press_dip", 0.85, 1.0), ("rebound_kick", 0, 12), ("wake_decay", 0, 10), ("cursor_sheen", 0, 1),
            ("focus_ring", 0, 1), ("series_sympathy", 0, 0.5), ("neighbor_kick", 0, 0.6),
            ("align_guide", 0, 0.5), ("pulse_stagger", 0, 1),
        ):
            v = float(fx[k])
            if v < lo or v > hi:
                bad.append("effect %s:%s %s=%s outside [%s,%s]" % (fx["look"], fx["mark"], k, v, lo, hi))
    seen_share = set()
    for sh in R.get("share", []):
        mode = (sh.get("mode") or "").strip()
        if not mode:
            bad.append("share row has empty mode")
        elif mode in seen_share:
            bad.append("duplicate share mode %s" % mode)
        seen_share.add(mode)
        for cap in filter(None, (sh.get("set_aside") or "").split("|")):
            if cap not in caps:
                bad.append("share %s sets aside unknown capability %s" % (mode, cap))
        if sh.get("power_preference") not in ("high-performance", "low-power"):
            bad.append("share %s invalid power_preference %s" % (mode, sh.get("power_preference")))
        if sh.get("gpu_light") not in ("on", "off"):
            bad.append("share %s invalid gpu_light %s" % (mode, sh.get("gpu_light")))
        if not (sh.get("label") or "").strip() or not (sh.get("why") or "").strip():
            bad.append("share %s missing label or why" % mode)
    modes_csv = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "modules", "gpu-share", "rows", "modes.csv")
    if seen_share and os.path.exists(modes_csv):
        import csv as _csv
        with open(modes_csv, newline="", encoding="utf-8") as fh:
            gpu_modes = {r["id"] for r in _csv.DictReader(fh)}
        if seen_share != gpu_modes:
            bad.append("share.csv modes %s != modules/gpu-share/rows/modes.csv %s" % (sorted(seen_share), sorted(gpu_modes)))
    bad += check_guards(R)
    if bad:
        raise SystemExit("\n".join(bad))


def settle_ms(stiff, damp, x0, v0, target=1.0):
    """How long the light's spring (the one engines.js runs per mark) takes to stop swinging more than 10% of the way:
    the last moment it is more than 0.1 from where it is going, stepped at 1 ms for two seconds."""
    x, v, last, dt = x0, v0, 0.0, 0.001
    for i in range(2000):
        v += (-stiff * (x - target) - damp * v) * dt
        x += v * dt
        if abs(x - target) > 0.1:
            last = (i + 1) * dt
    return last * 1000


def check_guards(R):
    """rows/guards.csv: the feel library's guards (semantic-layer/ux/feel/library/rows/guards.csv) that a row of
    rows/effects.csv can break on its own, checked before anything is built."""
    bad = []
    for g in R.get("guards", []):
        cols, lim = g["columns"].split("|"), g["limit"]
        for fx in R.get("effects", []):
            where = "%s %s:%s" % (g["id"], fx["look"], fx["mark"])
            val = {c: float(fx[c]) for c in cols if c in fx and fx[c] != "" and c != "calm_mode"}
            if g["kind"] == "max":
                if val[cols[0]] > float(lim):
                    bad.append("%s %s=%s is over %s (%s)" % (where, cols[0], val[cols[0]], lim, g["why"]))
            elif g["kind"] in ("between", "not_between"):
                lo, hi = (float(x) for x in lim.split("-"))
                inside = lo <= val[cols[0]] <= hi
                if (g["kind"] == "between") != inside and not (g["kind"] == "not_between" and val[cols[0]] == 0):
                    bad.append("%s %s=%s (%s %s) (%s)" % (where, cols[0], val[cols[0]], "must be in" if g["kind"] == "between" else "must not be in", lim, g["why"]))
            elif g["kind"] == "loops_calm_off":
                if any(val[c] > 0 for c in cols) and fx["calm_mode"] != "off":
                    bad.append("%s loops but calm_mode is %s (%s)" % (where, fx["calm_mode"], g["why"]))
            elif g["kind"] == "settle_ms":
                k, c, kick = val[cols[0]], val[cols[1]], val.get(cols[2], 0)
                t = max(settle_ms(k, c, 0.0, 0.0), settle_ms(k, c, 1.0, kick))
                if t > float(lim):
                    bad.append("%s settles in %.0f ms, over %s (%s)" % (where, t, lim, g["why"]))
            else:
                bad.append("guard %s has unknown kind %s" % (g["id"], g["kind"]))
    return bad


def compile_wasm():
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        for name, extra in BUILDS.items():
            path = os.path.join(tmp, name + ".wasm")
            subprocess.run(["clang", *CFLAGS, *extra, "-o", path, os.path.join(HERE, "engines.c")], check=True)
            with open(path, "rb") as fh:
                out[name] = fh.read()
    return out


def render(rows_only=False):
    R = rows()
    check_rows(R)
    path = os.path.join(HERE, "engines_data.js")
    if rows_only and os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            old_lines = fh.read().splitlines()
        head = old_lines[0] if old_lines else "/* Generated by build.py from rows/*.csv and engines.c. */"
        wasm_line = next((ln for ln in old_lines if ln.startswith("window.DERPY_ENGINE_WASM=")), "")
        if not wasm_line:
            raise SystemExit("engines_data.js has no DERPY_ENGINE_WASM line; run full build with clang")
        return head + "\nwindow.DERPY_ENGINE_ROWS=" + pagekit.js(R, separators=(",", ":"), ensure_ascii=False) + ";\n" + wasm_line + "\n"
    W = compile_wasm()
    digest = hashlib.sha256(b"".join(W[k] for k in sorted(W))).hexdigest()[:12]
    text = "/* Generated by build.py from rows/*.csv and engines.c (wasm %s). Change those and rebuild; don't edit this file. */\n" % digest
    text += "window.DERPY_ENGINE_ROWS=" + pagekit.js(R, separators=(",", ":"), ensure_ascii=False) + ";\n"
    text += "window.DERPY_ENGINE_WASM=" + pagekit.js({k: base64.b64encode(v).decode() for k, v in W.items()}, separators=(",", ":")) + ";\n"
    return text


def main():
    rows_only = "--rows-only" in sys.argv
    text = render(rows_only=rows_only)
    path = os.path.join(HERE, "engines_data.js")
    if "--check" in sys.argv:
        # the rows must match exactly; the WebAssembly is compared only as "present", since another clang version
        # writes different (equally valid) bytes. CI rebuilds before it tests, so the tests always run fresh bytes.
        with open(path, encoding="utf-8") as fh:
            old = fh.read()
        rows_line = lambda t: next((ln for ln in t.splitlines() if ln.startswith("window.DERPY_ENGINE_ROWS=")), "")
        if rows_line(old) != rows_line(text) or "window.DERPY_ENGINE_WASM=" not in old:
            raise SystemExit("engines_data.js is stale: run python semantic-layer/ux/engines/build.py")
        print("engines_data.js is current")
        return
    pagekit.write(path, text)
    print("engines_data.js", len(text), "bytes")


if __name__ == "__main__":
    main()
