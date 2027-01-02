"""Zero-LLM deterministic step-check sieve and monotonic rollback gate (C64 / P59).

Three tiers, zero hidden tests, stdlib only:
  Tier 0 (static):      AST parse, duplicate top-level def, top-level executable call,
                        static regex pattern & replacement template validation, Task 1 R8 stdlib-only check,
                        and truncation guard (--stop length).
  Tier 1 (spec smoke):  Row-driven spec examples from rows/examples.csv (filtered to R1..Rk via --max-rule),
                        run in an isolated, timeout-bounded subprocess.
  Tier 2 (metamorphic): Zero-oracle contract invariants (antisymmetry, reflexivity, non-ASCII rejection,
                        immutability, bounded-pass convergence) via --metamorphic.

Usage:
  python sieve.py FILE TASK [--prev PREV] [--max-rule K] [--stop stop|length] [--metamorphic] [--json]
  python sieve.py --check-rows
"""
import argparse
import ast
import csv
import importlib.machinery
import importlib.util
import json
import os
import re
import re._parser as re_parser
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS_CSV = os.path.join(HERE, "rows", "examples.csv")
DEFAULT_TIMEOUT = 5.0

FN_MAP = {
    1: "parse_duration",
    2: "format_table",
    3: "compare_versions",
    4: "tidy",
}

RE_FUNCS = {"compile", "sub", "subn", "search", "match", "fullmatch", "findall", "finditer", "split"}
STDLIB_NAMES = set(getattr(sys, "stdlib_module_names", set())) | set(sys.builtin_module_names)


def _load(path):
    name = "sieve_mod_%d" % abs(hash(os.path.abspath(path)))
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        loader = importlib.machinery.SourceFileLoader(name, path)
        spec = importlib.util.spec_from_loader(name, loader)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_example_rows(task=None, max_rule=None):
    rows = []
    with open(ROWS_CSV, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            t = int(r["task"])
            if task is not None and t != task:
                continue
            rnum = int(r["rule"].lstrip("Rr"))
            if max_rule is not None and rnum > max_rule:
                continue
            rows.append(r)
    return rows


def static_check(path, task, stop_reason="stop"):
    """Tier-0 zero-LLM static AST, regex, import, and truncation checks."""
    issues = []
    if stop_reason == "length":
        issues.append({"kind": "TruncatedOutput", "line": 0, "detail": "generation stopped at token limit"})
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            src = f.read()
    except OSError as exc:
        return [{"kind": "ReadError", "line": 0, "detail": str(exc)}]

    try:
        tree = ast.parse(src, filename=path)
    except SyntaxError as exc:
        issues.append({"kind": "SyntaxError", "line": exc.lineno or 0, "detail": str(exc.msg)})
        return issues

    seen_defs = {}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            if node.name in seen_defs:
                issues.append({
                    "kind": "DuplicateDef",
                    "line": node.lineno,
                    "detail": f"redefines {node.name} (first at L{seen_defs[node.name]})",
                })
            else:
                seen_defs[node.name] = node.lineno
        elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            issues.append({"kind": "TopLevelCall", "line": node.lineno, "detail": "top-level call runs at import"})

    if task == 1:
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    if top not in STDLIB_NAMES:
                        issues.append({"kind": "ThirdPartyImport", "line": node.lineno, "detail": top})
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                top = node.module.split(".")[0]
                if top not in STDLIB_NAMES:
                    issues.append({"kind": "ThirdPartyImport", "line": node.lineno, "detail": top})

    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if isinstance(node.func.value, ast.Name) and node.func.value.id == "re" and node.func.attr in RE_FUNCS:
                if node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                    pat = node.args[0].value
                    try:
                        compiled = re.compile(pat)
                    except re.error as exc:
                        issues.append({"kind": "RegexPatternError", "line": node.lineno, "detail": str(exc)})
                        continue
                    if node.func.attr in ("sub", "subn") and len(node.args) >= 2:
                        rep = node.args[1]
                        if isinstance(rep, ast.Constant) and isinstance(rep.value, str):
                            try:
                                re_parser.parse_template(rep.value, compiled)
                            except Exception as exc:
                                issues.append({"kind": "RegexTemplateError", "line": node.lineno, "detail": str(exc)})
    return issues


def _run_smoke_inproc(path, task, max_rule):
    rows = load_example_rows(task=task, max_rule=max_rule)
    if not rows:
        return {"loaded": False, "passed": 0, "total": 0, "passed_rules": [],
                "failures": ["no examples selected for this task and rule limit"]}
    fn_name = FN_MAP[task]
    try:
        mod = _load(path)
        fn = getattr(mod, fn_name)
    except Exception as exc:
        return {"loaded": False, "passed": 0, "total": len(rows), "passed_rules": [], "failures": [f"LOAD:{type(exc).__name__}: {exc}"]}

    passed = 0
    passed_rules = []
    failures = []
    for r in rows:
        args = json.loads(r["args_json"])
        kind = r["expect_kind"]
        cid = r["case_id"]
        rule = r["rule"]
        try:
            got = fn(*args)
            if kind == "raises":
                failures.append(f"{rule}/{cid}: expected {r['expect_value']} for {args!r}, got {got!r}")
            else:
                want = json.loads(r["expect_value"])
                if got == want:
                    passed += 1
                    passed_rules.append(cid)
                else:
                    failures.append(f"{rule}/{cid}: for {args!r} got {got!r} != {want!r}")
        except Exception as exc:
            if kind == "raises" and type(exc).__name__ == r["expect_value"]:
                passed += 1
                passed_rules.append(cid)
            else:
                failures.append(f"{rule}/{cid}: raised {type(exc).__name__}: {exc} for {args!r}")
    return {"loaded": True, "passed": passed, "total": len(rows), "passed_rules": passed_rules, "failures": failures}


def _run_metamorphic_inproc(path, task):
    fn_name = FN_MAP[task]
    try:
        mod = _load(path)
        fn = getattr(mod, fn_name)
    except Exception as exc:
        return {"loaded": False, "failures": [f"LOAD:{type(exc).__name__}: {exc}"]}

    fails = []
    if task == 1:
        try:
            if fn("1h30m") != fn("30m1h"):
                fails.append("M1_perm: 1h30m != 30m1h")
            if fn("1h30m") != fn("1H30M"):
                fails.append("M1_case: 1h30m != 1H30M")
        except Exception as exc:
            fails.append(f"M1_crash: {type(exc).__name__}: {exc}")
        for bad in ("\u0662h", "\u0665"):
            try:
                got = fn(bad)
                fails.append(f"M1_ascii: accepted {bad!r} -> {got!r}")
            except ValueError:
                pass
            except Exception as exc:
                fails.append(f"M1_ascii: wrong exc {type(exc).__name__}")
    elif task == 2:
        rows_in = [["x"], ["yy", 5]]
        snap = [list(r) for r in rows_in]
        try:
            out = fn(["a", "n"], rows_in)
            if rows_in != snap:
                fails.append("M2_immut: caller rows mutated")
            if out.endswith("\n") or any(line != line.rstrip() for line in out.split("\n")):
                fails.append("M2_ws: trailing whitespace or newline")
        except Exception as exc:
            fails.append(f"M2_crash: {type(exc).__name__}: {exc}")
    elif task == 3:
        valid = ["0.0.0", "1.0.0", "1.10.0", "1.0.0-alpha", "1.0.0-1", "1.0.0-0a", "1.0.0-x-y-z.--"]
        try:
            for v in valid:
                if fn(v, v) != 0:
                    fails.append(f"M3_refl: cmp({v!r},{v!r}) != 0")
                if fn(v + "+a", v + "+b") != 0:
                    fails.append(f"M3_build: build metadata affected precedence for {v!r}")
            for i in range(len(valid)):
                for j in range(i + 1, len(valid)):
                    ab, ba = fn(valid[i], valid[j]), fn(valid[j], valid[i])
                    if ab != -ba or ab not in (-1, 0, 1):
                        fails.append(f"M3_antisym: ({valid[i]},{valid[j]}) -> {ab}/{ba}")
        except Exception as exc:
            fails.append(f"M3_valid_crash: {type(exc).__name__}: {exc}")
        for bad in ("1.0.0\n", "1.1\u0662.0", "1.0.0-01"):
            for side, args in (("arg1", (bad, "1.0.0")), ("arg2", ("1.0.0", bad))):
                try:
                    got = fn(*args)
                    fails.append(f"M3_bad_{side}: accepted {bad!r} -> {got!r}")
                except ValueError:
                    pass
                except Exception as exc:
                    fails.append(f"M3_bad_{side}: wrong exc {type(exc).__name__}")
    elif task == 4:
        probes = [
            "```\n  keep  \n```\nnext",
            "use `a , b` now",
            "! etc. x",
            "the the cat. wait , what ?",
        ]
        try:
            for s in probes:
                y1 = fn(s)
                if y1.endswith("\n"):
                    fails.append(f"M4_nl: trailing newline on {s!r}")
                y2 = fn(y1)
                if y1 != y2:
                    fails.append(f"M4_idem: non-idempotent on {s!r}: {y1!r} -> {y2!r}")
        except Exception as exc:
            fails.append(f"M4_crash: {type(exc).__name__}: {exc}")
    return {"loaded": True, "failures": fails}


def _run_worker(mode, path, task, max_rule, timeout):
    cmd = [
        sys.executable,
        os.path.abspath(__file__),
        "--_worker",
        mode,
        os.path.abspath(path),
        str(task),
        "" if max_rule is None else str(max_rule),
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"loaded": False, "passed": 0, "total": 0, "passed_rules": [], "failures": [f"TIMEOUT after {timeout:.1f}s"]}
    lines = [l for l in proc.stdout.splitlines() if l.startswith("SIEVE_JSON:")]
    if proc.returncode != 0 or not lines:
        return {"loaded": False, "passed": 0, "total": 0, "passed_rules": [], "failures": ["WORKER_CRASH"]}
    return json.loads(lines[-1][len("SIEVE_JSON:"):])


def smoke_check(path, task, max_rule=None, timeout=DEFAULT_TIMEOUT):
    return _run_worker("smoke", path, task, max_rule, timeout)


def metamorphic_check(path, task, timeout=DEFAULT_TIMEOUT):
    return _run_worker("meta", path, task, None, timeout)


def gate_step(cand_path, task, prev_path=None, max_rule=None, stop_reason="stop", metamorphic=False, timeout=DEFAULT_TIMEOUT):
    """Evaluate a candidate step against Tier-0, Tier-1, optional Tier-2, and monotonic rollback."""
    t0 = static_check(cand_path, task, stop_reason=stop_reason)
    if t0:
        first = t0[0]
        return {
            "ok": False,
            "action": "rollback",
            "tier": "tier0",
            "cand_passed": 0,
            "prev_passed": None,
            "witness": f"{first['kind']}@L{first['line']}: {first['detail']}",
            "issues": t0,
        }

    cand = smoke_check(cand_path, task, max_rule=max_rule, timeout=timeout)
    prev_passed = None
    regressed = []
    if prev_path:
        prev = smoke_check(prev_path, task, max_rule=max_rule, timeout=timeout)
        prev_passed = prev["passed"]
        regressed = sorted(set(prev.get("passed_rules", [])) - set(cand.get("passed_rules", [])))

    if not cand["loaded"] or cand["failures"]:
        action = "rollback" if (prev_passed is not None and (cand["passed"] < prev_passed or regressed)) else "repair"
        return {
            "ok": False,
            "action": action,
            "tier": "tier1",
            "cand_passed": cand["passed"],
            "cand_total": cand["total"],
            "prev_passed": prev_passed,
            "regressed": regressed,
            "witness": cand["failures"][0],
        }

    if prev_passed is not None and (cand["passed"] < prev_passed or regressed):
        return {
            "ok": False,
            "action": "rollback",
            "tier": "tier1",
            "cand_passed": cand["passed"],
            "cand_total": cand["total"],
            "prev_passed": prev_passed,
            "regressed": regressed,
            "witness": f"regressed {regressed}",
        }

    if metamorphic:
        meta = metamorphic_check(cand_path, task, timeout=timeout)
        if not meta["loaded"] or meta["failures"]:
            return {
                "ok": False,
                "action": "repair",
                "tier": "tier2",
                "cand_passed": cand["passed"],
                "cand_total": cand["total"],
                "prev_passed": prev_passed,
                "witness": meta["failures"][0],
            }

    return {
        "ok": True,
        "action": "accept",
        "tier": "pass",
        "cand_passed": cand["passed"],
        "cand_total": cand["total"],
        "prev_passed": prev_passed,
        "witness": "",
    }


def check_rows():
    errors = []
    if not os.path.exists(ROWS_CSV):
        return ["missing rows/examples.csv"]
    seen = set()
    by_task = {1: 0, 2: 0, 3: 0, 4: 0}
    with open(ROWS_CSV, encoding="utf-8", newline="") as f:
        for idx, r in enumerate(csv.DictReader(f), 2):
            cid = r.get("case_id", "")
            if cid in seen:
                errors.append(f"L{idx}: duplicate case_id {cid}")
            seen.add(cid)
            try:
                t = int(r["task"])
                by_task[t] += 1
                json.loads(r["args_json"])
                if r["expect_kind"] == "eq":
                    json.loads(r["expect_value"])
                elif r["expect_kind"] != "raises":
                    errors.append(f"L{idx}: invalid expect_kind {r['expect_kind']!r}")
            except Exception as exc:
                errors.append(f"L{idx}: {exc}")
    for t, count in by_task.items():
        if count == 0:
            errors.append(f"task {t}: 0 example rows")
        ref_path = os.path.join(HERE, "ref", f"t{t}.py")
        res = gate_step(ref_path, t, metamorphic=True)
        if not res["ok"]:
            errors.append(f"ref/t{t}.py failed sieve: {res['witness']}")
    return errors


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--_worker":
        _, _, mode, wpath, wtask, wmax = sys.argv[:6]
        mr = int(wmax) if wmax else None
        out = _run_smoke_inproc(wpath, int(wtask), mr) if mode == "smoke" else _run_metamorphic_inproc(wpath, int(wtask))
        print("SIEVE_JSON:" + json.dumps(out))
        sys.exit(0)

    ap = argparse.ArgumentParser(description="Zero-LLM step-check sieve for C64 work-then-check")
    ap.add_argument("file", nargs="?")
    ap.add_argument("task", nargs="?", type=int, choices=(1, 2, 3, 4))
    ap.add_argument("--prev", default="", help="previous snapshot for monotonic rollback check")
    ap.add_argument("--max-rule", type=int, default=None)
    ap.add_argument("--stop", default="stop", help="generation stop reason (e.g. stop or length)")
    ap.add_argument("--metamorphic", action="store_true")
    ap.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)
    ap.add_argument("--json", action="store_true", dest="as_json")
    ap.add_argument("--check-rows", action="store_true")
    a = ap.parse_args()

    if a.check_rows:
        errs = check_rows()
        if errs:
            for e in errs:
                print("ERROR:", e, file=sys.stderr)
            sys.exit(1)
        print("OK: rows/examples.csv and ref/t1..t4 pass Tier-0/1/2")
        sys.exit(0)

    if not a.file or not a.task:
        ap.error("file and task are required unless --check-rows is set")

    res = gate_step(
        a.file,
        a.task,
        prev_path=a.prev or None,
        max_rule=a.max_rule,
        stop_reason=a.stop,
        metamorphic=a.metamorphic,
        timeout=a.timeout,
    )
    if a.as_json:
        print(json.dumps(res))
    else:
        print(f"{res['action'].upper()} ({res['tier']}): {res['witness'] or 'ok'}")
    sys.exit(0 if res["ok"] else 1)
