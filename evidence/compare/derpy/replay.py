"""Rebuild the K10–K18 trial in an isolated temporary project."""
if not __debug__:
    raise SystemExit("Run without Python optimization")

import csv
import json
import os
import re
import subprocess
import tempfile
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if __name__ == "__main__":
    if (ROOT / "replay.csv").exists():
        raise SystemExit("Move the existing replay.csv before running again")

os.environ.update(DBT_SEND_ANONYMOUS_USAGE_STATS="false", GX_ANALYTICS_ENABLED="false",
                  GE_USAGE_STATS="false", TQDM_DISABLE="1")
import duckdb
import great_expectations as gx
from tableauhyperapi import Connection, HyperProcess, Telemetry

parts = re.split(r"^-- (K\d+) .*\n", (ROOT / "plants.sql").read_text(), flags=re.M)
cases = dict(zip(parts[1::2], parts[2::2]))
assert list(cases) == [f"K{i}" for i in range(10, 19)]
rows = []


def record(k, tool, packages, default, failures, clean):
    assert failures > 0 and clean == 0, (k, tool, failures, clean)
    versions = " + ".join(f"{p} {version(p)}" for p in packages)
    rows.append([k, tool, versions, default, f"mismatches planted={failures} repaired={clean}",
                 "evidence/compare/derpy/plants.sql", ""])


def run_dbt(project):
    (project / "dbt_project.yml").write_text("name: trial\nversion: '1.0'\nprofile: trial\n")
    (project / "profiles.yml").write_text(
        "trial:\n  target: local\n  outputs:\n    local:\n"
        "      type: duckdb\n      path: trial.duckdb\n      threads: 1\n")
    for folder in ("models", "tests"):
        (project / folder).mkdir()
    for k, sql in cases.items():
        (project / f"models/{k}.sql").write_text(sql)
    def run(action, code):
        result = subprocess.run(["dbt", action, "--profiles-dir", "."], cwd=project)
        assert result.returncode == code
        entries = json.loads((project / "target/run_results.json").read_text())["results"]
        return {e["unique_id"].split(".")[-1]: e for e in entries}
    built = run("build", 0)
    assert set(built) == set(cases) and all(e["status"] == "success" for e in built.values())
    for k in cases:
        for field in ("actual", "repaired"):
            (project / f"tests/{k}_{field}.sql").write_text(
                "select * from {{ ref('" + k + "') }} where wanted is distinct from " + field)
    tests = run("test", 1)
    assert len(tests) == 18
    for k in cases:
        bad, good = (tests[f"{k}_{f}"] for f in ("actual", "repaired"))
        assert (bad["status"], good["status"]) == ("fail", "pass")
        record(k, "dbt Core + DuckDB", ["dbt-core", "dbt-duckdb", "duckdb"],
               "build succeeded", bad["failures"], good["failures"])


def run_gx():
    context = gx.get_context(mode="ephemeral")
    source = context.data_sources.add_pandas(name="trial")
    asset = source.add_dataframe_asset(name="pairs")
    definition = asset.add_batch_definition_whole_dataframe("rows")
    for k, sql in cases.items():
        frame = duckdb.sql(sql).df()
        batch = definition.get_batch(batch_parameters={"dataframe": frame})
        counts = []
        for field in ("actual", "repaired"):
            result = batch.validate(gx.expectations.ExpectColumnPairValuesToBeEqual(
                column_A="wanted", column_B=field, ignore_row_if="neither"))
            counts.append(result.result["unexpected_count"])
        record(k, "Great Expectations", ["great-expectations", "pandas"],
               "batch loaded without expectations", *counts)


def run_hyper():
    params = {"log_config": "", "hard_concurrent_query_thread_limit": "2",
              "soft_concurrent_query_thread_limit": "1"}
    with HyperProcess(Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU, parameters=params) as hp:
        with Connection(hp.endpoint) as conn:
            for k, sql in cases.items():
                assert conn.execute_list_query(sql)
                counts = [conn.execute_scalar_query(
                    f"select count(*) from ({sql}) t where wanted is distinct from {field}")
                    for field in ("actual", "repaired")]
                record(k, "Tableau Hyper SQL", ["tableauhyperapi"], "query succeeded", *counts)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        run_dbt(Path(tmp))
        run_gx()
        run_hyper()
    for k in cases:
        assert len({r[4] for r in rows if r[0] == k}) == 1
        for name in ("Power BI/Fabric", "Tableau Desktop", "Informatica IDMC",
                     "Monte Carlo", "SAP BusinessObjects", "Looker"):
            reason = "needs desktop GUI" if name in ("Power BI/Fabric", "Tableau Desktop") else "no provisioned service"
            rows.append([k, name, "", "unrun: " + reason, "unrun: " + reason,
                         "evidence/compare/derpy/README.md", ""])
    with (ROOT / "replay.csv").open("x", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow("catch tool version default_result with_check_result evidence_path verified_by".split())
        writer.writerows(sorted(rows))
