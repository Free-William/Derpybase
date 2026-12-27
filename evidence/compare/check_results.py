"""Check the shared matrix, outcome semantics, doc lockstep, and optional replay CSVs."""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
ALIASES = {"Tableau Hyper SQL": "Tableau Hyper API", "Power BI/Fabric": "Power BI Desktop"}
RAN = {"Great Expectations", "Tableau Hyper API", "dbt Core + DuckDB"}
TOOLS = RAN | {"Power BI Desktop", "Tableau Desktop", "Looker", "Monte Carlo",
               "SAP BusinessObjects", "Informatica IDMC"}
CATCH_TOOLS = ("dbt", "informatica", "montecarlo", "powerbi", "tableau", "bo", "looker")
CELL_CODE = {"built in": "y", "if written": "c", "—": "n"}


def load_rules(path=None):
    rules = {}
    with (path or (HERE / "outcome-rules.csv")).open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            rules[(row["batch"], row["tool"])] = row
    return rules


def load_fixture_counts(path=None):
    counts = {}
    with (path or (HERE / "fixture-counts.csv")).open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            case = row["case"]
            planted = int(row["expected_planted"])
            repaired = int(row["expected_repaired"])
            fixture = ROOT / row["fixture"]
            assert planted >= 1 and repaired == 0, row
            assert fixture.is_file(), fixture
            counts[case] = {"expected_planted": planted, "expected_repaired": repaired, "fixture": row["fixture"]}
    return counts


def _rule_for(rules, case, tool):
    if (case, tool) in rules:
        return rules[(case, tool)]
    num = int(case[1:])
    batch = "K01-K09" if num <= 9 else "K10-K18"
    return rules[(batch, tool)]


def read(path, rules=None, fixture_counts=None):
    rules = load_rules() if rules is None else rules
    fixture_counts = load_fixture_counts() if fixture_counts is None else fixture_counts
    rows = {}
    paired_counts = {}
    with Path(path).open(encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        assert next(reader) == "catch tool version default_result with_check_result evidence_path verified_by".split()
        for row in reader:
            case, tool, version, default, check, evidence, verifier = row
            key = case, ALIASES.get(tool, tool)
            assert key not in rows, key
            assert re.fullmatch(r"K(?:0[1-9]|1[0-8])", case), key
            assert key[1] in TOOLS, key
            assert default and check, key
            ran = key[1] in RAN
            assert bool(version) == ran, key
            assert ran or not verifier, key
            if ran:
                rule = _rule_for(rules, case, key[1])
                assert default == rule["default_exact"], (key, default, rule["default_exact"])
                if rule["check_mode"] == "exact":
                    assert check == rule["check_pattern"], (key, check, rule["check_pattern"])
                elif rule["check_mode"] == "paired_counts":
                    m = re.fullmatch(rule["check_pattern"], check)
                    assert m, (key, check)
                    planted = int(m.group(1))
                    assert case in fixture_counts, f"missing fixture-counts.csv row for {case}"
                    want = fixture_counts[case]["expected_planted"]
                    assert planted == want, (key, planted, want)
                    paired_counts.setdefault(case, set()).add(planted)
                else:
                    raise AssertionError(f"unknown check_mode: {rule['check_mode']}")
            else:
                assert default.startswith("unrun: ") and len(default) > len("unrun: "), (key, default)
                assert check == "unrun" or (check.startswith("unrun: ") and len(check) > len("unrun: ")), (key, check)
            name, _, anchor = evidence.partition("#")
            source = ROOT / name
            assert source.is_file(), source
            if anchor:
                assert case == anchor and anchor in json.loads(source.read_text(encoding="utf-8"))
            rows[key] = row[:-1]
    for case, counts in paired_counts.items():
        assert len(counts) == 1, (case, counts)
    return rows


def tool_default_counts(matrix, rules=None):
    """Derive per-tool out-of-the-box accepted, rejected, and read-rejected totals directly from validated matrix rows."""
    rules = load_rules() if rules is None else rules
    kind_by_text = {}
    for (_batch, tool), rule in rules.items():
        kind_by_text.setdefault(tool, {})[rule["default_exact"]] = rule["default_kind"]
    totals = {tool: {"accepted": 0, "rejected": 0, "read_rejected": 0} for tool in RAN}
    for (_case, tool), row in matrix.items():
        if tool not in RAN:
            continue
        default_text, check_text = row[3], row[4]
        kind = kind_by_text[tool][default_text]
        totals[tool][kind] += 1
        if check_text == "query rejected timestamp on read":
            totals[tool]["read_rejected"] += 1
    return totals


def check_docs(readme_text=None, catches_path=None, results_path=None, derpy_readme_text=None):
    """Verify catches.csv record paths, README.md tables/real-run claims/versions, and derpy/README.md match data."""
    with (catches_path or (HERE / "catches.csv")).open(encoding="utf-8", newline="") as f:
        catches = list(csv.DictReader(f))
    assert [r["id"] for r in catches] == [f"K{i:02}" for i in range(1, 19)]
    for r in catches:
        assert (ROOT / r["record"]).is_file(), (r["id"], r["record"])
        for t in CATCH_TOOLS:
            assert r[t] in ("y", "c", "n"), (r["id"], t, r[t])

    text = (HERE / "README.md").read_text(encoding="utf-8") if readme_text is None else readme_text
    # 1. Count table lockstep
    expected_counts = {
        "Built in": [sum(r[t] == "y" for r in catches) for t in CATCH_TOOLS],
        "If someone writes it": [sum(r[t] == "c" for r in catches) for t in CATCH_TOOLS],
        "No built-in way": [sum(r[t] == "n" for r in catches) for t in CATCH_TOOLS],
    }
    for label, want in expected_counts.items():
        m = re.search(rf"^\|\s*{re.escape(label)}\s*\|(.+)\|$", text, flags=re.M)
        assert m, f"missing count row: {label}"
        got = [int(c.strip()) for c in m.group(1).split("|")]
        assert got == want, (label, got, want)

    # 2. Catch table lockstep
    by_id = {r["id"]: r for r in catches}
    seen_ids = set()
    for m in re.finditer(r"^\|\s*(K\d\d)\s*\|(.+)\|$", text, flags=re.M):
        cid = m.group(1)
        cols = [c.strip() for c in m.group(2).split("|")]
        assert len(cols) == 2 + len(CATCH_TOOLS), (cid, cols)
        got_codes = [CELL_CODE[c] for c in cols[2:]]
        want_codes = [by_id[cid][t] for t in CATCH_TOOLS]
        assert got_codes == want_codes, (cid, got_codes, want_codes)
        seen_ids.add(cid)
    assert seen_ids == set(by_id), sorted(set(by_id) - seen_ids)

    # 2b. Summary counts ("For N of the 18, none ... The other M can be caught ...")
    none_all = sum(all(r[t] == "n" for t in CATCH_TOOLS) for r in catches)
    written_only = sum(
        any(r[t] == "c" for t in CATCH_TOOLS) and not any(r[t] == "y" for t in CATCH_TOOLS)
        for r in catches
    )
    msum = re.search(
        r"For (\d+) of the 18, none of the seven tools has any built-in way to look\. "
        r"The other (\d+) can be caught",
        text,
    )
    assert msum, "missing summary sentence in README.md"
    assert (int(msum.group(1)), int(msum.group(2))) == (none_all, written_only), (
        (int(msum.group(1)), int(msum.group(2))),
        (none_all, written_only),
    )

    # 3. Per-tool real-run counts & versions derived directly from results.csv
    rules = load_rules()
    fixture_counts = load_fixture_counts()
    matrix = read(results_path or (HERE / "results.csv"), rules=rules, fixture_counts=fixture_counts)
    total_cases = len({case for case, _ in matrix})
    executed_rows = sum(tool in RAN for _, tool in matrix)
    unrun_rows = sum(tool not in RAN for _, tool in matrix)
    counts = tool_default_counts(matrix, rules=rules)

    m_exec = re.search(r"reproduced all (\d+) runs", text)
    assert m_exec and int(m_exec.group(1)) == executed_rows, (m_exec, executed_rows)
    m_unrun = re.search(r"\*\*(\d+) rows are unrun", text)
    assert m_unrun and int(m_unrun.group(1)) == unrun_rows, (m_unrun, unrun_rows)

    m_hyper = re.search(
        r"Tableau's Hyper API accepted (\d+) of the (\d+) planted cases without a word and rejected (\d+) \(K07\) during timestamp conversion",
        text,
    )
    assert m_hyper, "missing Hyper API default summary in README.md"
    assert tuple(int(g) for g in m_hyper.groups()) == (
        counts["Tableau Hyper API"]["accepted"],
        total_cases,
        counts["Tableau Hyper API"]["rejected"],
    ), (m_hyper.groups(), counts["Tableau Hyper API"])

    m_dbt = re.search(
        r"dbt Core with DuckDB created (\d+) of the (\d+) models/views cleanly during `dbt run`/`dbt build`[^.\n]*?and rejected (\d+) \(K07\) on read",
        text,
    )
    assert m_dbt, "missing dbt Core + DuckDB default/read summary in README.md"
    assert tuple(int(g) for g in m_dbt.groups()) == (
        counts["dbt Core + DuckDB"]["accepted"],
        total_cases,
        counts["dbt Core + DuckDB"]["read_rejected"],
    ), (m_dbt.groups(), counts["dbt Core + DuckDB"])

    m_gx = re.search(
        r"Great Expectations accepted (\d+) of the (\d+) batches out of the box \(K07 arrived as text, (\d+) rejected without expectations\)",
        text,
    )
    assert m_gx, "missing Great Expectations default summary in README.md"
    assert tuple(int(g) for g in m_gx.groups()) == (
        counts["Great Expectations"]["accepted"],
        total_cases,
        counts["Great Expectations"]["rejected"],
    ), (m_gx.groups(), counts["Great Expectations"])

    assert not re.search(r"\ball three\b[^.\n]*\baccepted\s+17\b", text, re.I), (
        "README misstates K07 default acceptance across all three tools"
    )

    recorded_versions = sorted({
        re.search(r"\d+\.\d+\.\d+", row[2]).group(0)
        for (_case, tool), row in matrix.items()
        if tool in RAN
    })
    for ver in recorded_versions:
        assert ver in text, f"README.md omits recorded replay version {ver}"

    # 4. derpy/README.md K10-K18 fixture mismatch table lockstep with fixture-counts.csv
    dtext = (HERE / "derpy" / "README.md").read_text(encoding="utf-8") if derpy_readme_text is None else derpy_readme_text
    seen_derpy = set()
    for m in re.finditer(r"^\|\s*(K1\d)\s*\|[^|]+\|\s*(\d+)\s*\|$", dtext, flags=re.M):
        cid, got_n = m.group(1), int(m.group(2))
        assert cid in fixture_counts and got_n == fixture_counts[cid]["expected_planted"], (cid, got_n, fixture_counts.get(cid))
        seen_derpy.add(cid)
    assert seen_derpy == set(fixture_counts), sorted(set(fixture_counts) - seen_derpy)
    m_dtot = re.search(r"found (\d+) mismatched rows across nine cases", dtext)
    want_total = sum(v["expected_planted"] for v in fixture_counts.values())
    assert m_dtot and int(m_dtot.group(1)) == want_total, (m_dtot, want_total)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without Python optimization")
    matrix = read(HERE / "results.csv")
    assert matrix.keys() == {(f"K{i:02}", tool) for i in range(1, 19) for tool in TOOLS}
    check_docs()
    print("162 unique results, 54 executed and 108 unrun")
    for arg in sys.argv[1:]:
        replay = read(Path(arg))
        assert any(replay.keys() == {(f"K{i:02}", tool) for i in range(start, start + 9)
                                     for tool in TOOLS} for start in (1, 10))
        for key, row in replay.items():
            assert matrix[key] == row, (key, matrix[key], row)
        print(f"{arg} matches all 81 rows except verification attribution")
