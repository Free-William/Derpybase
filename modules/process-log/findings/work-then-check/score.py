"""Score one attempt at a work-then-check task.

  python score.py runs/A4.py 4            hidden tests: passed/total and the failing requirements
  python score.py runs/A4.py 4 --fuzz 3000 --seed 2
                                           random inputs diffed against ref/t<task>.py
  python score.py runs/A4.py 4 --fuzz 3000 --seeds 1,2,3 --json

Stdlib only. The hidden tests have one test per requirement (test_R1 ...), so a score says which rules a variant
missed, not only how many.
"""
import argparse
import importlib.machinery
import importlib.util
import json
import os
import random
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_TIMEOUT = 10.0

TASK_META = {
    1: ("t1.py", "parse_duration"),
    2: ("t2.py", "format_table"),
    3: ("t3.py", "compare_versions"),
    4: ("t4.py", "tidy"),
}

TOKENS = ["the", "The", "i", "i'm", "e.g.", "Mr.", "etc.", "word", "pi", "that's", "a", "x", "3:30", "1,000", " ", "  ",
          "\t", ",", ".", "...", "....", "..", "!", "?", ";", ":", "--", "---", "-", '"', "(", "[", "`", "``", "```",
          "\n", "\n\n", "\n\n\n", "hello", "go", "Go", "x,y", "a--b"]


def load(path):
    """Load a Python module from path, including non-.py snapshots such as .py.txt."""
    name = "m%d" % abs(hash(os.path.abspath(path)))
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        loader = importlib.machinery.SourceFileLoader(name, path)
        spec = importlib.util.spec_from_loader(name, loader)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _gen_cases(task, n, seed):
    rnd = random.Random(seed)
    if task == 4:
        return [
            ("".join(rnd.choice(TOKENS) + rnd.choice(["", " "]) for _ in range(rnd.randint(3, 25))),)
            for _ in range(n)
        ]
    if task == 1:
        units = ["d", "h", "m", "s", "D", "H", "M", "S"]
        cases = []
        for _ in range(n):
            k = rnd.randint(0, 4)
            if k == 0:
                cases.append((rnd.choice(["", "   ", "90", "0.6", "-5s", "1h30", "abc", "1..5h"]),))
            else:
                parts = []
                chosen = rnd.sample(units, k) if rnd.random() < 0.8 else [rnd.choice(units) for _ in range(k)]
                for u in chosen:
                    num = str(rnd.randint(0, 12)) if rnd.random() < 0.7 else "%.2f" % (rnd.randint(1, 50) / 10.0)
                    parts.append(num + u)
                sep = rnd.choice(["", " ", "  ", "\t"])
                cases.append((rnd.choice(["", " "]) + sep.join(parts) + rnd.choice(["", " "]),))
        return cases
    if task == 2:
        vals = [None, True, False, 0, 5, -12, 123, 1.5, -0.25, 0.0, "a", "xyz", "long val", ""]
        cases = []
        for _ in range(n):
            ncols = rnd.randint(1, 4)
            headers = [rnd.choice(["a", "bb", "name", "n", "flag", "score"]) for _ in range(ncols)]
            nrows = rnd.randint(0, 4)
            rows = []
            for _ in range(nrows):
                rlen = ncols if rnd.random() < 0.75 else rnd.randint(0, ncols + 1)
                rows.append([rnd.choice(vals) for _ in range(rlen)])
            cases.append((headers, rows))
        return cases
    if task == 3:
        pool = [
            "0.0.0", "1.0.0", "1.2.3", "1.9.0", "1.10.0", "2.0.0",
            "1.0.0-alpha", "1.0.0-alpha.1", "1.0.0-alpha.2", "1.0.0-alpha.10",
            "1.0.0-alpha.beta", "1.0.0-1", "1.0.0-0a", "1.0.0-x-y", "1.0.0-x-y-z.--",
            "1.0.0+a", "1.0.0+001", "1.0.0-rc.1+exp.sha.5114f85",
            "1.0", "01.0.0", "1.0.0-01", "1.0.0-", "1.0.0+", "1.0.0-al_pha", " 1.0.0", "1.0.0\n",
        ]
        return [(rnd.choice(pool), rnd.choice(pool)) for _ in range(n)]
    raise ValueError(f"unsupported task: {task}")


def hidden(path, task, timeout=DEFAULT_TIMEOUT):
    test = os.path.join(HERE, "tests", "test_task%d.py" % task)
    try:
        proc = subprocess.run(
            [sys.executable, test, path],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return "0/? (timeout after %.1fs)" % timeout
    out = proc.stderr
    ran = [l for l in out.splitlines() if l.startswith("Ran ")]
    if not ran:
        return "0/? (did not load)"
    total = int(ran[0].split()[1])
    failed = sorted({l.split()[1] for l in out.splitlines() if l.startswith(("FAIL:", "ERROR:"))})
    return "%d/%d%s" % (
        total - len(failed),
        total,
        ("  missed: " + " ".join(f.replace("test_", "") for f in failed)) if failed else "",
    )


def _fuzz_worker(path, task, n, seeds, ref_name):
    ref_file, fn_name = TASK_META[task]
    if ref_name:
        ref_file = ref_name
    want = getattr(load(os.path.join(HERE, "ref", ref_file)), fn_name)
    try:
        mod = load(path)
        got = getattr(mod, fn_name)
    except Exception as exc:
        return {"loaded": False, "error": f"{type(exc).__name__}: {exc}", "ok": 0, "total": n * len(seeds), "errors": 0}

    ok = 0
    errors = 0
    total = 0
    for seed in seeds:
        for args in _gen_cases(task, n, seed):
            total += 1
            want_err = None
            try:
                want_val = want(*args)
            except Exception as exc:
                want_err = type(exc)
                want_val = None
            try:
                got_val = got(*args)
                if want_err is None and got_val == want_val:
                    ok += 1
            except Exception as exc:
                if want_err is not None and isinstance(exc, want_err):
                    ok += 1
                else:
                    errors += 1
    return {"loaded": True, "ok": ok, "total": total, "errors": errors}


def fuzz(path, n, seed=2, ref=None, task=4, seeds=None, timeout=DEFAULT_TIMEOUT):
    seed_list = tuple(seeds) if seeds is not None else (seed,)
    if type(n) is not int or n <= 0:
        raise ValueError("fuzz requires a positive number of cases per seed")
    if not seed_list or any(type(s) is not int for s in seed_list):
        raise ValueError("fuzz requires one or more integer seeds")
    total_n = n * len(seed_list)
    cmd = [
        sys.executable,
        os.path.abspath(__file__),
        "--_fuzz-worker",
        os.path.abspath(path),
        str(task),
        str(n),
        ",".join(str(s) for s in seed_list),
        ref or "",
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return "0/%d (timeout after %.1fs)" % (total_n, timeout)
    lines = [l for l in proc.stdout.splitlines() if l.startswith("SCORE_JSON:")]
    if proc.returncode != 0 or not lines:
        return "0/%d (did not load)" % total_n
    data = json.loads(lines[-1][len("SCORE_JSON:"):])
    if not data.get("loaded"):
        return "0/%d (did not load)" % total_n
    base = "%d/%d" % (data["ok"], data["total"])
    if data["errors"]:
        return "%s  (errors: %d)" % (base, data["errors"])
    return base


def parse_seeds(value):
    try:
        return tuple(map(int, value.split(",")))
    except ValueError:
        raise argparse.ArgumentTypeError("expected a comma-separated list of integers") from None


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--_fuzz-worker":
        _, _, wpath, wtask, wn, wseeds, wref = sys.argv[:7]
        res = _fuzz_worker(wpath, int(wtask), int(wn), [int(x) for x in wseeds.split(",")], wref or None)
        print("SCORE_JSON:" + json.dumps(res))
        sys.exit(0)

    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("file")
    ap.add_argument("task", type=int, choices=(1, 2, 3, 4))
    ap.add_argument("--fuzz", type=int, default=0)
    ap.add_argument("--seed", type=int, default=2)
    ap.add_argument("--seeds", type=parse_seeds, help="comma-separated seed list (overrides --seed)")
    ap.add_argument("--ref", default="", help="override reference file name in ref/")
    ap.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)
    ap.add_argument("--json", action="store_true", dest="as_json")
    a = ap.parse_args()

    if a.fuzz < 0:
        ap.error("--fuzz must be nonnegative (0 disables fuzzing)")
    seed_tuple = a.seeds if a.seeds is not None else (a.seed,)
    hid = hidden(os.path.abspath(a.file), a.task, timeout=a.timeout)
    fz = fuzz(os.path.abspath(a.file), a.fuzz, seeds=seed_tuple, ref=a.ref or None, task=a.task, timeout=a.timeout) if a.fuzz else ""
    if a.as_json:
        print(json.dumps({"file": a.file, "task": a.task, "seeds": list(seed_tuple), "hidden": hid, "fuzz": fz}))
    else:
        print("hidden", hid)
        if a.fuzz:
            print("fuzz  ", fz)
