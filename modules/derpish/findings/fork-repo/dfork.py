"""The Derpish fork's switch: a function wearing @said runs as Derpish rows instead of Python.

make_fork.py puts `@_dfork.said("<program>", "<scope>")` over every function it could say in Derpish. When the
function is called, the Derpish program runs on the same inputs and its answer is what the caller gets. The Python
original runs beside it too (it is pure: the translator only takes functions with no host calls), and any
disagreement is written as a row to the breaks log, so a break is data even when no test notices it.

    DERPISH_FORK=derpish   (default) answer with Derpish, log disagreements
    DERPISH_FORK=python    answer with Python, still log (a baseline: the same tests, the same log, no swap)
    DERPISH_FORK_LOG=path  where the breaks go (default: $TMPDIR/derpish-fork-breaks.csv)
"""
import csv
import functools
import inspect
import json
import math
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("DERPISH_FORK_HOME", HERE)  # so a copy of a forked file made by a child process still finds the switch
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import derpish  # noqa: E402
import preview  # noqa: E402

PACK = os.path.join(HERE, "pack")
MODE = os.environ.get("DERPISH_FORK", "derpish")
LOG = os.environ.get("DERPISH_FORK_LOG", os.path.join(tempfile.gettempdir(), "derpish-fork-breaks.csv"))
CAPTURE = os.environ.get("DERPISH_FORK_CAPTURE", os.path.join(HERE, "out", "inputs.jsonl"))
_T = []
_SEEN = set()
_CAUGHT = {}


def capture(program, scope, inputs, answer):
    """Keep a few real calls per program (inputs and Python's answer) for the chip runs: inputs the repo's own tests
    gave, not made-up ones."""
    n = _CAUGHT.get((program, scope), 0)
    if n >= 50:
        return
    try:
        line = json.dumps({"program": program, "scope": scope, "inputs": inputs, "answer": answer}, sort_keys=True)
    except (TypeError, ValueError):
        return
    _CAUGHT[(program, scope)] = n + 1
    with open(CAPTURE, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def language():
    if not _T:
        _T.append(preview.register(derpish.Language(packs=(PACK,))))
    return _T[0]


def _outcome(f):
    try:
        return "value", f()
    except RecursionError:
        return "raised", "RecursionError"
    except Exception as e:  # noqa: BLE001 - any refusal is an outcome to compare
        return "raised", "%s: %s" % (type(e).__name__, str(e)[:120])


def has_held(v):
    """A hold anywhere inside an answer: in a list, a tuple, a row's keys or values (blind round: holds leaked into
    TMDL text and polygon tuples)."""
    if isinstance(v, derpish.Held):
        return True
    if isinstance(v, (list, tuple, set, frozenset)):
        return any(has_held(x) for x in v)
    if isinstance(v, dict):
        return any(has_held(k) or has_held(x) for k, x in v.items())
    return False


def _same_value(va, vb):
    if isinstance(vb, derpish.Held):
        return False
    if isinstance(va, float) or isinstance(vb, float):
        try:
            return math.isclose(float(va), float(vb), rel_tol=1e-9, abs_tol=1e-12) or (va != va and vb != vb)
        except (TypeError, ValueError):
            return False
    if isinstance(va, (list, tuple)) and type(va) is type(vb):  # nested NaN counts as the same NaN (blind round)
        return len(va) == len(vb) and all(_same_value(x, y) for x, y in zip(va, vb))
    if isinstance(va, dict) and isinstance(vb, dict):
        return va.keys() == vb.keys() and all(_same_value(va[k], vb[k]) for k in va)
    return type(va) is type(vb) and va == vb or (isinstance(va, bool) is isinstance(vb, bool) and va == vb)


def same(a, b):
    (ka, va), (kb, vb) = a, b
    if ka == "raised" or kb == "raised":
        return ka == kb and va.split(":")[0] == vb.split(":")[0]
    return _same_value(va, vb)


def kind_of_break(py, dp):
    (kp, vp), (kd, vd) = py, dp
    if kd == "value" and has_held(vd):
        return "held where Python %s" % ("raised" if kp == "raised" else "answered")
    if kp == "raised" and kd == "value":
        return "answered where Python raised"
    if kd == "raised" and kp == "value":
        return "raised where Python answered"
    if kd == "raised":
        return "raised differently"
    if vp == vd:
        return "same value, other type (%s vs %s)" % (type(vp).__name__, type(vd).__name__)
    return "other value"


def log(program, scope, py, dp):
    """One row per program and kind of break (the first example kept), so a hot function doesn't flood the log."""
    key = (program, scope, kind_of_break(py, dp))  # programs share names across files (blind round)
    if key in _SEEN:
        return
    _SEEN.add(key)
    new = not os.path.exists(LOG)
    with open(LOG, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["program", "scope", "break", "python", "derpish", "detail"])
        w.writerow([program, scope, key[2], repr(py[1])[:80], repr(dp[1])[:80], dp[1] if dp[0] == "raised" else ""])


def said(program, scope):
    def wrap(fn):
        sig = inspect.signature(fn)

        @functools.wraps(fn)
        def run(*args, **kwargs):
            b = sig.bind(*args, **kwargs)
            b.apply_defaults()
            inputs = dict(b.arguments)
            py = _outcome(lambda: fn(*args, **kwargs))
            dp = _outcome(lambda: derpish.run(language(), program, scope, inputs))
            if py[0] == "value":
                capture(program, scope, inputs, py[1])
            if not same(py, dp):
                log(program, scope, py, dp)
            kind, v = py if MODE == "python" else dp
            if kind == "value" and has_held(v):
                # A hold never leaves the switch into Python code, which has no word for it: the caller gets Python's
                # own answer or error (breaks.csv rows 13 and 15; a Derpish caller would see the hold).
                if py[0] == "raised":
                    return fn(*args, **kwargs)
                return py[1]
            if kind == "raised":
                if py[0] == "raised":
                    return fn(*args, **kwargs)   # both refused: let the caller see Python's own error
                raise RuntimeError("Derpish %s at %s raised %s" % (program, scope, v))
            return v
        run.__derpish__ = (program, scope)
        return run
    return wrap
