"""Run the semantic-layer suite under one audience_scope mode and write per-test results as rows.

python3 scope_trial.py off|on|only out.csv [test-name-prefix ...]
Each row: test, checks, failed (count), error (an exception's type and first line), first_failed (check name).
"""
import csv
import sys
import time
import traceback

import audience_scope


def main(mode, out, prefixes):
    audience_scope.install(mode)
    import test_semantic_layer as T
    tests = [(kk, v) for kk, v in sorted(vars(T).items()) if kk.startswith("t") and kk[1:2].isdigit() and callable(v)]
    if prefixes:
        tests = [(kk, v) for kk, v in tests if any(kk.startswith(p) for p in prefixes)]
    rows = []
    for name, fn in tests:
        n0, f0 = T.CHECKS["n"], len(T.CHECKS["failed"])
        err, t0 = "", time.time()
        try:
            fn()
        except Exception as e:   # noqa: BLE001 - recorded as a row
            err = "%s: %s" % (type(e).__name__, str(e).splitlines()[0][:160] if str(e) else "")
            if mode != "off" and "--tb" in sys.argv:
                traceback.print_exc()
        failed = T.CHECKS["failed"][f0:]
        rows.append({"test": name, "checks": T.CHECKS["n"] - n0, "failed": len(failed), "error": err,
                     "first_failed": (str(failed[0])[:160] if failed else ""), "seconds": round(time.time() - t0, 2)})
        print("%-70s %s" % (name[:70], "ok" if not failed and not err else "FAIL %d %s" % (len(failed), err[:60])), flush=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    bad = sum(1 for r in rows if r["failed"] or r["error"])
    print("%s: %d tests, %d with failures or errors" % (mode, len(rows), bad))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], [a for a in sys.argv[3:] if not a.startswith("--")])
