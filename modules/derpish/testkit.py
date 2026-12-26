"""Small helpers shared by the Derpish test files, kept in one place so copies don't drift (tools/dup-scan)."""
import csv
import os
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))


def norm_held(v):
    """Compare values across engines: a Held becomes ("Held", kind, note), recursing through lists and dicts."""
    if type(v).__name__ == "Held" and hasattr(v, "note") and hasattr(v, "kind"):
        return ("Held", v.kind, v.note)
    if isinstance(v, list):
        return [norm_held(x) for x in v]
    if isinstance(v, dict):
        return {norm_held(k): norm_held(val) for k, val in v.items()}
    return v


def all_packs():
    """Every Dialect pack folder under modules/derpish/packs, sorted."""
    packs_dir = os.path.join(HERE, "packs")
    return sorted(
        os.path.join(packs_dir, d)
        for d in os.listdir(packs_dir)
        if os.path.isdir(os.path.join(packs_dir, d))
    )


def json_exact_equal(a, b):
    """Equal as JSON values with types kept: True is not 1, 1 is not 1.0."""
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(json_exact_equal(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(json_exact_equal(x, y) for x, y in zip(a, b))
    return type(a) is type(b) and a == b


def expected_lowering():
    """Keep the shipped baseline and independent pack additions under test by name."""
    root = Path(HERE) / "findings" / "metal" / "expected-lowering"
    expected = set()
    for path in sorted(root.glob("*.csv")):
        with path.open(encoding="utf-8", newline="") as stream:
            for row in csv.DictReader(stream):
                key = row["program"], row["scope"]
                if key in expected:
                    raise ValueError(f"Duplicate lowering expectation {key} in {path}")
                expected.add(key)
    return expected
