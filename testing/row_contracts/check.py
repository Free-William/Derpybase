"""Offline preflight. Run python3 testing/row_contracts/check.py from any checkout."""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def contracts():
    with (HERE / "contracts.csv").open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source, strict=True))


def checked(path, fields):
    """Validate before projecting into dictionaries. Preserve reordered fields and explicit blanks."""
    with path.open(encoding="utf-8", newline="") as source:
        reader = csv.reader(source, strict=True)
        header = next(reader, [])
        if not header or len(set(header)) != len(header) or set(header) != set(fields.split("|")):
            raise ValueError(f"{path}: expected unique columns {fields}, found {header!r}")
        rows = []
        for row in reader:
            if len(row) != len(header):
                raise ValueError(f"{path}:{reader.line_num}: expected {len(header)} fields, got {len(row)}")
            rows.append(dict(zip(header, row)))
        return rows


if __name__ == "__main__":
    for spec in contracts():
        print(spec["part"], len(checked(ROOT / spec["path"], spec["fields"])))
