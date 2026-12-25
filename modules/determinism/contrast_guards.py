# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""W08: deterministic contrast and visual-effect guard checks over theme and guard rows (T20, T21, G12).

Replaces recurring model guard audits (T21) with direct checks over the shipped theme, palette, engine, and feel-library
rows, and gates optional model legibility notes (T20/G12) so no model is asked until every deterministic ratio and guard
passes.

  python modules/determinism/contrast_guards.py              run every rule in rows/contrast_guards.csv
  python modules/determinism/contrast_guards.py --json       machine-readable report
  python modules/determinism/contrast_guards.py --no-node    skip optional Node feel-library build.js --check

Stdlib only (reuses modules/swatch/swatch.py and semantic-layer/ux/engines/build.py).
"""
import argparse
import csv
import importlib.util
import json
import math
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
RULES_CSV = os.path.join(HERE, "rows", "contrast_guards.csv")
_CACHE = {}


def _load_module(name, path):
    key = (name, os.path.abspath(path))
    if key in _CACHE:
        return _CACHE[key]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    _CACHE[key] = mod
    return mod


def _swatch(repo=REPO):
    path = os.path.join(repo, "modules", "swatch", "swatch.py")
    if not os.path.exists(path):
        path = os.path.join(REPO, "modules", "swatch", "swatch.py")
    return _load_module("_w08_swatch", path)


def _engines_build(repo=REPO):
    path = os.path.join(repo, "semantic-layer", "ux", "engines", "build.py")
    if not os.path.exists(path):
        path = os.path.join(REPO, "semantic-layer", "ux", "engines", "build.py")
    return _load_module("_w08_engines_build", path)


def _resolve(path, repo=REPO):
    return path if os.path.isabs(path) else os.path.join(repo, *path.split("/"))


def _read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_rules(path=RULES_CSV):
    return _read_csv(path)


def _parse_css_vars(raw):
    out = {}
    for item in (raw or "").split(";"):
        if ":" not in item:
            continue
        k, v = item.split(":", 1)
        out[k.strip()] = v.strip()
    return out


def _pairs(rule):
    fg = [x.strip() for x in (rule.get("fg") or "").split("|") if x.strip()]
    bg = [x.strip() for x in (rule.get("bg") or "").split("|") if x.strip()]
    if bg:
        return [(f, b) for f in fg for b in bg]
    out = []
    for item in fg:
        if ":" not in item:
            raise ValueError("rule %s pair %r missing ':'" % (rule.get("id"), item))
        f, b = item.split(":", 1)
        out.append((f.strip(), b.strip()))
    return out


def _fail(rule, look, pair, ratio, need, detail):
    return {
        "rule_id": rule["id"],
        "scope": rule.get("scope", ""),
        "look": look,
        "pair": pair,
        "ratio": ratio,
        "min_ratio": need,
        "detail": detail,
    }


def _check_pair(swatch, rule, look, fg_name, fg_hex, bg_name, bg_hex, need):
    pair = "%s on %s" % (fg_name, bg_name)
    if not fg_hex or not bg_hex:
        return _fail(rule, look, pair, 0.0, need, "missing colour (%r on %r)" % (fg_hex, bg_hex))
    try:
        r = swatch.contrast(swatch.parse(fg_hex), swatch.parse(bg_hex))
    except ValueError as exc:
        return _fail(rule, look, pair, 0.0, need, "invalid colour: %s" % exc)
    if r < need:
        return _fail(rule, look, pair, round(r, 2), need,
                     "%s (%s on %s) is %.2f:1, below %.1f:1" % (pair, fg_hex, bg_hex, r, need))
    return None


def _check_css_vars(rule, repo, swatch):
    rows = _read_csv(_resolve(rule["source"], repo))
    look_col = rule["look_col"]
    need = float(rule["min_ratio"])
    pairs = _pairs(rule)
    checks, fails = 0, []
    for row in rows:
        look = row.get(look_col, "")
        vs = _parse_css_vars(row.get("vars", ""))
        for fg_k, bg_k in pairs:
            checks += 1
            err = _check_pair(swatch, rule, look, fg_k, vs.get(fg_k, ""), bg_k, vs.get(bg_k, ""), need)
            if err:
                fails.append(err)
    if checks == 0:
        fails.append(_fail(rule, "", "rows", 0.0, need, "no colour pairs checked in %s" % rule["source"]))
    return checks, fails


def _check_palette_on_look(rule, repo, swatch):
    parts = [p.strip() for p in rule["source"].split("|") if p.strip()]
    if len(parts) != 2:
        raise ValueError("palette_on_look requires 'palettes.csv|looks.csv'")
    pal_rows = _read_csv(_resolve(parts[0], repo))
    look_rows = _read_csv(_resolve(parts[1], repo))
    looks = {}
    for lr in look_rows:
        lid = lr.get("id") or lr.get("look") or ""
        looks[lid] = _parse_css_vars(lr.get("vars", "")) if "vars" in lr else dict(lr)
    want_role = rule["fg"].strip()
    bg_keys = [x.strip() for x in rule["bg"].split("|") if x.strip()]
    need = float(rule["min_ratio"])
    look_col = rule["look_col"]
    checks, fails = 0, []
    for pr in pal_rows:
        if want_role and pr.get("role", "").strip() != want_role:
            continue
        look = pr.get(look_col, "")
        vs = looks.get(look)
        colors = [c.strip() for c in pr.get("colors", "").split("|") if c.strip()]
        if not colors:
            checks += 1
            fails.append(_fail(rule, look, want_role or "color", 0.0, need, "palette row has no colours"))
            continue
        for bg_k in bg_keys:
            bg_hex = vs.get(bg_k, "") if vs else ""
            for idx, col in enumerate(colors):
                checks += 1
                err = _check_pair(swatch, rule, look, "%s[%d] %s" % (want_role or "color", idx, col), col, bg_k, bg_hex, need)
                if err:
                    fails.append(err)
    if checks == 0:
        fails.append(_fail(rule, "", want_role or "palette", 0.0, need, "no palette pairs checked in %s" % rule["source"]))
    return checks, fails


def _check_kv_table(rule, repo, swatch):
    rows = _read_csv(_resolve(rule["source"], repo))
    look_col = rule["look_col"]
    need = float(rule["min_ratio"])
    pairs = _pairs(rule)
    by_look = {}
    for row in rows:
        var = (row.get("var") or "").strip()
        if not var:
            continue
        by_look.setdefault(row.get(look_col, ""), {})[var] = (row.get("value") or "").strip()
    checks, fails = 0, []
    for look, vs in by_look.items():
        for fg_k, bg_k in pairs:
            checks += 1
            err = _check_pair(swatch, rule, look, fg_k, vs.get(fg_k, ""), bg_k, vs.get(bg_k, ""), need)
            if err:
                fails.append(err)
    if checks == 0:
        fails.append(_fail(rule, "", "rows", 0.0, need, "no colour pairs checked in %s" % rule["source"]))
    return checks, fails


def _check_wide_table(rule, repo, swatch):
    rows = _read_csv(_resolve(rule["source"], repo))
    look_col = rule["look_col"]
    need = float(rule["min_ratio"])
    pairs = _pairs(rule)
    checks, fails = 0, []
    for row in rows:
        look = row.get(look_col, "")
        for fg_k, bg_k in pairs:
            checks += 1
            err = _check_pair(swatch, rule, look, fg_k, (row.get(fg_k) or "").strip(),
                              bg_k, (row.get(bg_k) or "").strip(), need)
            if err:
                fails.append(err)
    if checks == 0:
        fails.append(_fail(rule, "", "rows", 0.0, need, "no colour pairs checked in %s" % rule["source"]))
    return checks, fails


REQUIRED_ENGINE_GUARDS = (
    ("G01", "max", ("pulse_hz",), "3"),
    ("G02", "not_between", ("pulse_hz",), "0.15-0.3"),
    ("G01trail", "max", ("trail_speed",), "3"),
    ("G02trail", "not_between", ("trail_speed",), "0.15-0.3"),
    ("G06", "settle_ms", ("rebound_stiff", "rebound_damp", "rebound_kick"), "250"),
    ("G09a", "max", ("bloom",), "0.6"),
    ("G09b", "between", ("hover_swell",), "1-1.25"),
    ("G09c", "between", ("press_dip",), "0.85-1"),
)
_DEFAULT_ENGINE_GUARD_MAP = {gid: (kind, cols, bound) for gid, kind, cols, bound in REQUIRED_ENGINE_GUARDS}


def _parse_finite_float(raw):
    text = ("" if raw is None else str(raw)).strip()
    if not text:
        return None
    try:
        val = float(text)
    except ValueError:
        return None
    return val if math.isfinite(val) else None


def _parse_guard_limit(kind, raw):
    text = ("" if raw is None else str(raw)).strip()
    if kind in ("max", "settle_ms"):
        val = _parse_finite_float(text)
        if val is None:
            return None, "limit %r is not a finite number" % raw
        return val, None
    if kind in ("between", "not_between"):
        parts = [p.strip() for p in text.split("-")]
        if len(parts) != 2:
            return None, "limit %r must be a finite 'lo-hi' range" % raw
        lo = _parse_finite_float(parts[0])
        hi = _parse_finite_float(parts[1])
        if lo is None or hi is None:
            return None, "limit %r contains a nonfinite bound" % raw
        if lo > hi:
            return None, "limit %r has inverted bounds (%s > %s)" % (raw, lo, hi)
        return (lo, hi), None
    if kind == "loops_calm_off":
        return text, None
    return None, "unknown guard kind %r" % kind


def _check_guard_limit_bound(gid, kind, got_raw, got_parsed, bound_raw, source_path):
    bound_parsed, err = _parse_guard_limit(kind, bound_raw)
    if err:
        raise ValueError("invalid audit bound %r for %s (%s): %s" % (bound_raw, gid, kind, err))
    if kind in ("max", "settle_ms"):
        if got_parsed > bound_parsed:
            return "%s limit %s exceeds maximum permitted ceiling %s in %s" % (gid, got_raw, bound_raw, source_path)
    elif kind == "not_between":
        got_lo, got_hi = got_parsed
        req_lo, req_hi = bound_parsed
        if got_lo > req_lo or got_hi < req_hi:
            return "%s forbidden band %s does not cover required %s in %s" % (gid, got_raw, bound_raw, source_path)
    elif kind == "between":
        got_lo, got_hi = got_parsed
        req_lo, req_hi = bound_parsed
        if got_lo < req_lo or got_hi > req_hi:
            return "%s allowed band %s widens permitted %s in %s" % (gid, got_raw, bound_raw, source_path)
    return None


def _parse_engine_guard_specs(spec):
    items = [x.strip() for x in (spec or "").split("|") if x.strip()]
    if not items:
        return list(REQUIRED_ENGINE_GUARDS)
    out = []
    for item in items:
        if ":" in item:
            parts = [p.strip() for p in item.split(":")]
            if len(parts) not in (3, 4) or not all(parts):
                raise ValueError("invalid engine guard binding %r (expected id:kind:col1+col2[:bound])" % item)
            gid, kind, cols_raw = parts[0], parts[1], parts[2]
            bound = parts[3] if len(parts) == 4 else None
            cols = tuple(c.strip() for c in cols_raw.split("+") if c.strip())
            if not cols:
                raise ValueError("invalid engine guard binding %r (no columns)" % item)
            out.append((gid, kind, cols, bound))
        else:
            kind, cols, bound = _DEFAULT_ENGINE_GUARD_MAP.get(item, (None, None, None))
            out.append((item, kind, cols, bound))
    return out


def _check_engines_guards(rule, repo):
    parts = [p.strip() for p in rule["source"].split("|") if p.strip()]
    if len(parts) != 2:
        raise ValueError("engines_guards requires 'guards.csv|effects.csv'")
    guards = _read_csv(_resolve(parts[0], repo))
    effects = _read_csv(_resolve(parts[1], repo))
    fails = []
    checks = 0
    if not guards:
        checks += 1
        fails.append(_fail(rule, "engines", "guards", 0.0, 0.0, "guards table is empty in %s" % parts[0]))
    if not effects:
        checks += 1
        fails.append(_fail(rule, "engines", "effects", 0.0, 0.0, "effects table is empty in %s" % parts[1]))
    have_guards = {}
    parsed_limits = {}
    covered_cols = set()
    effect_cols = set(effects[0].keys()) if effects else set()
    valid_guards = []
    for g in guards:
        gid = (g.get("id") or "").strip()
        g_kind = (g.get("kind") or "").strip()
        g_lim = (g.get("limit") or "").strip()
        g_cols = tuple(col.strip() for col in (g.get("columns") or "").split("|") if col.strip())
        if gid:
            if gid in have_guards:
                checks += 1
                fails.append(_fail(rule, gid, "guard_row", 0.0, 0.0,
                                   "duplicate guard id %s in %s" % (gid, parts[0])))
            else:
                have_guards[gid] = g
        for col in g_cols:
            covered_cols.add(col)
        checks += 1
        lim_parsed, lim_err = _parse_guard_limit(g_kind, g_lim)
        if lim_err:
            fails.append(_fail(rule, gid or "guard", "guard_limit", 0.0, 0.0,
                               "%s %s in %s" % (gid or "guard", lim_err, parts[0])))
        elif gid and gid not in parsed_limits:
            parsed_limits[gid] = lim_parsed
        cols_ok = bool(effects and g_cols and all(c in effect_cols for c in g_cols))
        if effects and g_cols and not cols_ok:
            checks += 1
            missing = [c for c in g_cols if c not in effect_cols]
            fails.append(_fail(rule, gid or "guard", "guard_columns", 0.0, 0.0,
                               "%s references unknown effect column(s) %s in %s"
                               % (gid or "guard", ",".join(missing), parts[0])))
        if cols_ok and not lim_err:
            valid_guards.append(g)
    req_guards = _parse_engine_guard_specs(rule.get("bg"))
    for gid, exp_kind, exp_cols, exp_bound in req_guards:
        checks += 1
        g = have_guards.get(gid)
        if not g or not all((g.get(k) or "").strip() for k in ("kind", "columns", "limit", "why")):
            fails.append(_fail(rule, gid, "guard_row", 0.0, 0.0,
                               "%s missing or incomplete in %s" % (gid, parts[0])))
            continue
        got_kind = (g.get("kind") or "").strip()
        got_cols = tuple(col.strip() for col in (g.get("columns") or "").split("|") if col.strip())
        if exp_kind is not None:
            checks += 1
            if got_kind != exp_kind:
                fails.append(_fail(rule, gid, "guard_binding", 0.0, 0.0,
                                   "%s must have kind %s (got %s) in %s" % (gid, exp_kind, got_kind, parts[0])))
        if exp_cols is not None:
            checks += 1
            if got_cols != exp_cols:
                fails.append(_fail(rule, gid, "guard_binding", 0.0, 0.0,
                                   "%s must bind columns %s (got %s) in %s"
                                   % (gid, "|".join(exp_cols), "|".join(got_cols), parts[0])))
        if exp_bound is not None and (exp_kind is None or got_kind == exp_kind) and gid in parsed_limits:
            checks += 1
            bound_err = _check_guard_limit_bound(
                gid, got_kind, (g.get("limit") or "").strip(), parsed_limits[gid], exp_bound, parts[0]
            )
            if bound_err:
                fails.append(_fail(rule, gid, "guard_limit", 0.0, 0.0, bound_err))
    req_cols = [x.strip() for x in (rule.get("fg") or "").split("|") if x.strip() and x.strip() != "calm_mode"]
    for col in req_cols:
        checks += 1
        if col not in covered_cols:
            fails.append(_fail(rule, col, "guard_coverage", 0.0, 0.0,
                               "column %s has no guard row in %s" % (col, parts[0])))
    numeric_cols = sorted((covered_cols | set(req_cols) | {"pulse_hz"}) & effect_cols - {"calm_mode"})
    valid_effects = []
    for fx in effects:
        where = "%s:%s" % (fx.get("look", ""), fx.get("mark", ""))
        row_ok = True
        for col in numeric_cols:
            raw_val = fx.get(col)
            if (raw_val or "").strip() == "":
                continue
            checks += 1
            if _parse_finite_float(raw_val) is None:
                row_ok = False
                fails.append(_fail(rule, where, "effect_value", 0.0, 0.0,
                                   "%s %s=%r is not a finite number in %s" % (where, col, raw_val, parts[1])))
        if row_ok:
            valid_effects.append(fx)
    build = _engines_build(repo)
    bad = build.check_guards({"guards": valid_guards, "effects": valid_effects})
    checks += len(valid_guards) * len(valid_effects) + len(valid_effects)
    fails.extend(_fail(rule, "engines", "guard", 0.0, 0.0, msg) for msg in bad)
    # Reduced-motion / calm safety: any looping pulse must stop under Calm (calm_mode == off).
    for fx in valid_effects:
        calm = (fx.get("calm_mode") or "").strip()
        where = "%s:%s" % (fx.get("look", ""), fx.get("mark", ""))
        if calm not in ("static", "off"):
            fails.append(_fail(rule, where, "calm_mode", 0.0, 0.0,
                               "G03-calm %s has invalid calm_mode %r" % (where, calm)))
        elif float(fx.get("pulse_hz") or 0) > 0 and calm != "off":
            fails.append(_fail(rule, where, "calm_mode", 0.0, 0.0,
                               "G03-calm %s loops at pulse_hz=%s but calm_mode=%s (must be off)"
                               % (where, fx.get("pulse_hz"), calm)))
    return checks, fails


def _channel_tokens(spec):
    out = []
    for tok in (spec or "").split():
        name = tok.split("=", 1)[0].strip()
        if name:
            out.append(name)
    return out


def _check_feel_library_guards(rule, repo, run_node=True):
    parts = [p.strip() for p in rule["source"].split("|") if p.strip()]
    guards_path = _resolve(parts[0], repo)
    patterns_path = _resolve(parts[1], repo) if len(parts) > 1 else os.path.join(os.path.dirname(guards_path), "patterns.csv")
    rows_dir = os.path.dirname(guards_path)
    guards = _read_csv(guards_path)
    patterns = _read_csv(patterns_path)
    elements = _read_csv(os.path.join(rows_dir, "elements.csv"))
    channels = {r["channel"]: r for r in _read_csv(os.path.join(rows_dir, "channels.csv"))}
    checks, fails = 0, []

    # 1. Every guard G01..G16 is declared in rows/guards.csv.
    have_guards = {r.get("guard", "").strip(): r for r in guards}
    for i in range(1, 17):
        gid = "G%02d" % i
        checks += 1
        g = have_guards.get(gid)
        if not g or not (g.get("rule") or "").strip() or not (g.get("why") or "").strip():
            fails.append(_fail(rule, gid, "guard_row", 0.0, 0.0, "%s missing or incomplete in guards.csv" % gid))

    # 2. G08: labels forbid light and motion.
    el_by = {r["element"]: r for r in elements}
    label = el_by.get("label")
    checks += 1
    if not label:
        fails.append(_fail(rule, "label", "G08", 0.0, 0.0, "G08 elements.csv has no label row"))
    else:
        forbid = set((label.get("never") or "").split())
        for ch in ("glow", "blur", "scale", "lift", "shake", "opacity"):
            checks += 1
            if ch not in forbid:
                fails.append(_fail(rule, "label", "G08", 0.0, 0.0,
                                   "G08 elements.csv label must forbid %r" % ch))

    # 3. G01/G02 (loop frequency), G03 (loop calm=off), G04 (reduced moves nothing), G08 (no pattern on labels).
    for pat in patterns:
        pid = pat.get("pattern", "")
        refused = pat.get("status") == "refused"
        checks += 1
        if "label" in (pat.get("applies_to") or "").split() and not refused:
            fails.append(_fail(rule, pid, "G08", 0.0, 0.0, "G08 %s applies to label" % pid))
        rep = (pat.get("repeat") or "").strip()
        checks += 1
        if rep.startswith("loop") and pat.get("calm") != "off":
            fails.append(_fail(rule, pid, "G03", 0.0, 0.0,
                               "G03 %s loops (%s) with calm=%s (must be off)" % (pid, rep, pat.get("calm"))))
        if rep and not refused:
            m_hz = re.search(r"([\d.]+)\s*hz\b", rep, re.I)
            if m_hz:
                hz = float(m_hz.group(1))
                checks += 1
                if hz > 3.0:
                    fails.append(_fail(rule, pid, "G01", 0.0, 0.0, "G01 %s repeats at %s Hz (> 3 Hz)" % (pid, hz)))
                elif 0.15 <= hz <= 0.3:
                    fails.append(_fail(rule, pid, "G02", 0.0, 0.0, "G02 %s loops at %s Hz (in 0.15-0.3 Hz sway band)" % (pid, hz)))
        for ch in _channel_tokens(pat.get("reduced")):
            checks += 1
            info = channels.get(ch)
            if not info:
                fails.append(_fail(rule, pid, "G16", 0.0, 0.0, "G16 %s reduced uses unknown channel %r" % (pid, ch)))
            elif info.get("moves") == "1":
                fails.append(_fail(rule, pid, "G04", 0.0, 0.0,
                                   "G04 %s reduced form moves via channel %r" % (pid, ch)))

    # 4. Run feel/library/build.js --check when Node and build.js are available.
    build_js = os.path.join(os.path.dirname(rows_dir), "build.js")
    node = shutil.which("node") if run_node else None
    if node and os.path.isfile(build_js):
        checks += 1
        proc = subprocess.run([node, build_js, "--check"], capture_output=True, text=True, timeout=60)
        if proc.returncode != 0:
            msg = (proc.stdout + "\n" + proc.stderr).strip() or "build.js --check failed"
            fails.append(_fail(rule, "build.js", "G01..G16", 0.0, 0.0, msg))
    return checks, fails


def check_rule(rule, repo=REPO, run_node=True):
    kind = rule.get("kind", "")
    fmt = rule.get("format", "")
    if kind == "contrast":
        swatch = _swatch(repo)
        if fmt == "css_vars":
            return _check_css_vars(rule, repo, swatch)
        if fmt == "palette_on_look":
            return _check_palette_on_look(rule, repo, swatch)
        if fmt == "kv_table":
            return _check_kv_table(rule, repo, swatch)
        if fmt == "wide_table":
            return _check_wide_table(rule, repo, swatch)
        raise ValueError("unknown contrast format %r" % fmt)
    if kind == "engine_guards":
        return _check_engines_guards(rule, repo)
    if kind == "feel_guards":
        return _check_feel_library_guards(rule, repo, run_node=run_node)
    raise ValueError("unknown rule kind %r" % kind)


def audit_policy(ok, failure_count):
    """T20/T21/G12 policy: never wake a model for guard audits; allow an optional legibility note only when all checks pass."""
    return {
        "model_guard_audit": False,
        "model_legibility_note": "optional" if ok else "blocked_until_pass",
        "failure_count": failure_count,
    }


def run_all(rules_path=RULES_CSV, repo=REPO, run_node=True):
    rules = load_rules(rules_path)
    total_checks = 0
    failures = []
    by_rule = []
    for rule in rules:
        n, bad = check_rule(rule, repo=repo, run_node=run_node)
        total_checks += n
        failures.extend(bad)
        by_rule.append({
            "id": rule["id"],
            "scope": rule.get("scope", ""),
            "checks": n,
            "failures": len(bad),
            "replaces_audit": rule.get("replaces_audit", ""),
        })
    ok = not failures
    return {
        "ok": ok,
        "rules": len(rules),
        "checks_run": total_checks,
        "failures": failures,
        "by_rule": by_rule,
        "policy": audit_policy(ok, len(failures)),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--rules", default=RULES_CSV)
    ap.add_argument("--repo", default=REPO)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--no-node", action="store_true")
    args = ap.parse_args(argv)
    report = run_all(rules_path=args.rules, repo=args.repo, run_node=not args.no_node)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        for row in report["by_rule"]:
            status = "PASS" if row["failures"] == 0 else "FAIL(%d)" % row["failures"]
            print("%-5s %-20s %4d checks  %-8s  replaces: %s" % (
                row["id"], row["scope"], row["checks"], status, row["replaces_audit"]))
        for f in report["failures"]:
            print("FAIL %s [%s %s]: %s" % (f["rule_id"], f["scope"], f["look"], f["detail"]))
        pol = report["policy"]
        print("W08 total: %d checks, %d failures | model_guard_audit=%s | model_legibility_note=%s" % (
            report["checks_run"], len(report["failures"]), pol["model_guard_audit"], pol["model_legibility_note"]))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
