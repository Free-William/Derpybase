"""Check the shared matrix and optionally compare a fresh batch with its rows."""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
ALIASES = {"Tableau Hyper SQL": "Tableau Hyper API", "Power BI/Fabric": "Power BI Desktop"}
RAN = {"Great Expectations", "Tableau Hyper API", "dbt Core + DuckDB"}
TOOLS = RAN | {"Power BI Desktop", "Tableau Desktop", "Looker", "Monte Carlo",
               "SAP BusinessObjects", "Informatica IDMC"}


def read(path):
    rows = {}
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        assert next(reader) == "catch tool version default_result with_check_result evidence_path verified_by".split()
        for row in reader:
            case, tool, version, default, check, evidence, verifier = row
            key = case, ALIASES.get(tool, tool)
            assert key not in rows, key
            assert default and check
            ran = key[1] in RAN
            assert bool(version) == ran, key
            assert default.startswith("unrun") == check.startswith("unrun") == (not ran), key
            assert ran or not verifier, key
            name, _, anchor = evidence.partition("#")
            source = ROOT / name
            assert source.is_file(), source
            if anchor:
                assert case == anchor and anchor in json.loads(source.read_text(encoding="utf-8"))
            rows[key] = row[:-1]
    return rows


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without Python optimization")
    matrix = read(HERE / "results.csv")
    assert matrix.keys() == {(f"K{i:02}", tool) for i in range(1, 19) for tool in TOOLS}
    print("162 unique results, 54 executed and 108 unrun")
    for arg in sys.argv[1:]:
        replay = read(Path(arg))
        assert any(replay.keys() == {(f"K{i:02}", tool) for i in range(start, start + 9)
                                     for tool in TOOLS} for start in (1, 10))
        for key, row in replay.items():
            assert matrix[key] == row, (key, matrix[key], row)
        print(f"{arg} matches all 81 rows except verification attribution")
