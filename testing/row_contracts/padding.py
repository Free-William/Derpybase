"""Counterexample for inferring empty trailing cells from ragged CSV."""
import csv


def padded(record, width):
    cells = next(csv.reader([record]))
    if len(cells) > width:
        raise ValueError("extra fields")
    return cells + [""] * (width - len(cells))


if __name__ == "__main__":
    explicit, truncated = "slot,script,", "slot,script"
    assert next(csv.reader([explicit])) != next(csv.reader([truncated]))
    assert padded(explicit, 3) == padded(truncated, 3)
    print("Distinct inputs collapse to", padded(explicit, 3))
