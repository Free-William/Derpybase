# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Checks for dbt-side. The ones marked [dbt] run the real dbt Core (set DBT, or have dbt on PATH); the rest run
anywhere. Every check has a known-bad input it must reject (spec 15.1), and mutate() runs each one.

python test_dbt_side.py            all checks, then the mutations
"""
import csv
import datetime
import filecmp
import hashlib
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TWIN = os.path.join(HERE, "twin", "alder_valley")
sys.path.insert(0, HERE)
import dbt_side as ds  # noqa: E402

PASSED = []


def check(name, cond, detail=""):
    if not cond:
        raise AssertionError("%s %s" % (name, detail))
    PASSED.append(name)
    print("ok  " + name)


def seeds():
    out = {}
    for n in ("raw_attendance", "raw_enrollments", "raw_calendar"):
        with open(os.path.join(TWIN, "seeds", n + ".csv"), newline="") as f:
            out[n] = list(csv.DictReader(f))
    return out


def oracle(s, policy=True):
    """Chronic absence counted in plain Python from the seeds, not from any of the SQL: the policy way and the
    team's way. Independent of dbt, so the numbers the rows quote (30 and 12) are checked by a second method."""
    days = {}
    for c in s["raw_calendar"]:
        days.setdefault(c["school_id"], []).append(c["calendar_date"])
    missed = {}
    for a in s["raw_attendance"]:
        if a["status"] != "posted":
            continue
        w = {"A": 1, "E": 1, "H": 0.5}.get(a["attendance_code"], 0) if policy else (a["attendance_code"] == "A")
        missed[a["student_id"]] = missed.get(a["student_id"], 0) + w
    n = 0
    for e in s["raw_enrollments"]:
        sd = days[e["school_id"]]
        denom = len([d for d in sd if d >= e["entry_date"] and (not e["exit_date"] or d <= e["exit_date"])]) if policy else len(sd)
        n += missed.get(e["student_id"], 0) / denom >= 0.10
    return n


def test_oracle():
    s = seeds()
    check("oracle: policy AP-4 counts 30, the team's model 12", (oracle(s), oracle(s, False)) == (30, 12),
          (oracle(s), oracle(s, False)))
    enrich = {r["column"]: r["value"] for r in ds.rows("enrich.csv") if r["field"] == "description"}
    check("oracle: the rows quote the same two numbers", "counts 30" in enrich["is_chronically_absent"]
          and "flags 12" in enrich["is_chronically_absent"])


def test_seeds_repeat():
    d = tempfile.mkdtemp()
    subprocess.run([sys.executable, os.path.join(HERE, "twin", "make_seeds.py"), d], check=True, capture_output=True)
    same = all(filecmp.cmp(os.path.join(d, f), os.path.join(TWIN, "seeds", f), shallow=False) for f in os.listdir(d))
    check("twin: make_seeds.py writes the committed seeds byte for byte", same)
    shutil.rmtree(d)


def test_lineage():
    with open(os.path.join(HERE, "fixtures", "openlineage-dbt-ol-build.jsonl")) as f:
        lines = [json.loads(l) for l in f if l.strip()]
    recs = ds.lineage_rows(lines)
    random.Random(7).shuffle(lines)
    check("lineage: line order doesn't change the rows", sorted(map(json.dumps, recs)) == sorted(map(json.dumps, ds.lineage_rows(lines))))
    ends = {}
    for r in recs:
        if "-fed_by->" in r["entity"] and r["attr"] in ("from", "to"):
            ends.setdefault(r["entity"], {})[r["attr"]] = r["value"].split("#")[-1]
    fed = {(e["from"], e["to"]) for e in ends.values()}
    check("lineage: is_absent feeds is_chronically_absent (assumption A1 reaches the dashboard column)",
          ("is_absent", "is_chronically_absent") in fed)
    docs = [r for r in recs if r["attr"] == "ol_description" and "attendance exception" in r["value"]]
    check("lineage: our written-back description travels in OpenLineage's documentation facet", bool(docs))
    stale = dict(lines[0], eventType="START", eventTime="2000-01-01T00:00:00Z")
    after = {r["entity"]: r["value"] for r in ds.lineage_rows(lines + [stale]) if r["attr"] == "ol_last_state"}
    check("lineage: an older START never overrides a newer COMPLETE", set(after.values()) == {"COMPLETE"})


def test_osi():
    with open(os.path.join(HERE, "fixtures", "dbt-1.12-osi_document.json")) as f:
        doc = json.load(f)
    new, notes = ds.osi_upgrade(doc)
    check("osi: dbt's OSI 0.1.1 comes out as one Ossie model", new["name"] == "semantic_model" and len(new["datasets"]) == 1)
    exprs = [x["expression"] for d in new["datasets"] for x in d["fields"]] + [m["expression"] for m in new["metrics"]]
    check("osi: every expression becomes Ossie's one sql string", all(set(e) == {"sql"} for e in exprs))
    check("osi: what has no home is named, not dropped silently", any("dialects" in n for n in notes))
    try:
        import jsonschema
        with open(os.path.join(HERE, "..", "ossie", "schema", "ossie-schema.json")) as f:
            jsonschema.validate(new, json.load(f))
        check("osi: valid against Apache Ossie's schema (vendored in modules/ossie)", True)
    except ImportError:
        print("skip osi schema (no jsonschema)")
    for bad, why in ((dict(doc, version="9.9"), "unknown version"),
                     (dict(doc, semantic_model=doc["semantic_model"] * 2), "two models")):
        try:
            ds.osi_upgrade(bad)
            check("osi: refuses " + why, False)
        except ds.Refused:
            check("osi: refuses " + why, True)


def test_writer_refusals():
    for spec in ("dbt_utils.expression_is_true: x", "custom: y"):
        try:
            ds.generic_test(spec, "CX", "error")
            check("write: refuses a test it doesn't write (%s)" % spec, False)
        except ds.Refused:
            check("write: refuses a test it doesn't write (%s)" % spec.split(":")[0], True)
    try:
        ds.set_field({}, "name", "x")
        check("write: refuses to rename (only description and meta.*)", False)
    except ds.Refused:
        check("write: refuses to rename (only description and meta.*)", True)


def have_dbt():
    return bool(os.environ.get("DBT") or shutil.which("dbt"))


def test_with_dbt(work):
    out = os.path.join(work, "out")
    code, _, log = ds.dbt(TWIN, "parse", db=os.path.join(work, "parse.duckdb"))
    check("[dbt] the team's project parses", code == 0, log[-800:])
    with open(os.path.join(TWIN, "target", "manifest.json")) as f:
        man = json.load(f)
    shutil.rmtree(os.path.join(TWIN, "target"), ignore_errors=True)
    shutil.rmtree(os.path.join(TWIN, "logs"), ignore_errors=True)
    before = {p: hashlib.sha256(open(os.path.join(TWIN, p), "rb").read()).hexdigest()
              for p in (os.path.relpath(os.path.join(d, f), TWIN) for d, _, fs in os.walk(TWIN) for f in fs)}
    ds.write(TWIN, out, man)
    after = {p: hashlib.sha256(open(os.path.join(TWIN, p), "rb").read()).hexdigest() for p in before}
    check("[dbt] write never touches the team's folder", before == after)
    sql_same = all(filecmp.cmp(os.path.join(TWIN, p), os.path.join(out, p), shallow=False) for p in before if p.endswith(".sql"))
    check("[dbt] the team's SQL is byte for byte unchanged in the written copy", sql_same)
    with open(os.path.join(out, "models", "marts", "_marts.yml")) as f:
        text = f.read()
    check("[dbt] the team's YAML comments are kept", "# Marts feed the board's dashboards" in text)
    check("[dbt] the team's flow style is kept", "data_tests: [unique, not_null]" in text)
    try:
        ds.write(TWIN, out, man)
        check("[dbt] write refuses an existing folder", False)
    except ds.Refused:
        check("[dbt] write refuses an existing folder", True)
    steps = ds.prove(out)
    check("[dbt] prove: all six steps pass in real dbt", len(steps) == 6 and all(s["result"] == "pass" for s in steps))
    code, _, _ = ds.dbt(out, "docs", "generate")
    art = ds.read_artifacts(os.path.join(out, "target"))
    recs = ds.to_rows(art)
    store = os.path.join(work, "store.db")
    r = ds.admit(store, recs, "2026-12-12T06:00:00Z")
    check("[dbt] read: every row passes the kernel's gate, none held", r["admitted"] == len(recs) and r["held"] == 0,
          r)
    r2 = ds.admit(store, recs, "2026-12-12T06:00:00Z")
    check("[dbt] read: the same artifacts again change nothing", r2["admitted"] == 0)
    cov = {(c["model"], c["column"]): c for c in ds.coverage(art)}
    check("[dbt] coverage: a column we described reads back described",
          cov[("fct_student_attendance", "is_chronically_absent")]["described"] == "yes")
    check("[dbt] coverage: a column nobody described says so",
          cov[("stg_calendar", "calendar_date")]["described"] == "no")
    return out


def mutate(work, out):
    """Known-bad rows: each must make prove() stop at the step that should catch it."""
    cases = [
        ("a check whose break row is harmless", "checks.csv", "C3",
         lambda r: r.update(break_row=json.dumps({"enrollment_id": "E9997", "student_id": "S0001", "school_id": "AV-E1",
                                                  "entry_date": "2026-08-24", "exit_date": ""})), "6 "),
        ("a check that claims the team's model passes", "checks.csv", "C1", lambda r: r.update(on_theirs="pass"), "4 "),
        ("a proposal that breaks the policy", "proposals.csv", "P1",
         lambda r: r.update(file="proposals/broken.sql"), "5 "),
        ("an approved row the writer did not write", "enrich.csv", "school_days", None, "2 "),
        ("a proposed row that got written anyway", "enrich.csv", "stg_enrollments", None, "2 "),
    ]
    caught = 0
    for name, table, key, change, want in cases:
        rows_dir = os.path.join(work, "rows-" + str(caught))
        shutil.copytree(ds.ROWS, rows_dir)
        with open(os.path.join(ds.ROWS, "proposals", "fct_student_attendance.sql")) as f:
            body = f.read().replace("when 'E' then 1", "when 'E' then 0")
        with open(os.path.join(rows_dir, "proposals", "broken.sql"), "w") as f:
            f.write(body)
        target = os.path.join(work, "m-" + str(caught))
        shutil.copytree(out, target, ignore=shutil.ignore_patterns("target", "*.duckdb"))
        p = os.path.join(rows_dir, table)
        if change:
            with open(p, newline="") as f:
                rs = list(csv.DictReader(f))
            for r in rs:
                if r["id"] == key:
                    change(r)
            ds.write_csv(p, rs)
        elif key == "school_days":   # drop it from the written YAML
            y = os.path.join(target, "models", "marts", "_marts.yml")
            with open(y) as f:
                t = f.read()
            with open(y, "w") as f:
                f.write("\n".join(l for l in t.split("\n") if "Instructional days at the student" not in l))
        else:                         # write the proposed row into the YAML as if it were approved
            y = os.path.join(target, "models", "staging", "_derpy_stg_enrollments.yml")
            with open(y) as f:
                t = f.read()
            with open(y, "w") as f:
                f.write(t.replace("  - name: stg_enrollments\n", "  - name: stg_enrollments\n    description: 'One row per"
                                  " enrolment at a school: the days a student could have attended.'\n"))
        old = ds.ROWS
        ds.ROWS = rows_dir
        try:
            ds.prove(target)
            print("MISSED " + name)
        except ds.Refused as e:
            ok = str(e).startswith(want)
            print("%s %s -> %s" % ("caught" if ok else "WRONG STEP", name, str(e)[:90]))
            caught += ok
        finally:
            ds.ROWS = old
    check("mutations: %d of %d known-bad rows caught at the right step" % (caught, len(cases)), caught == len(cases))


def test_p71():
    import re
    import sqlite3
    from pathlib import Path
    with tempfile.TemporaryDirectory() as root:
        (Path(root) / "seeds").mkdir()
        for bad in ("../other", "C:/other", "sub/other"):
            try:
                ds.append_row(root, bad, {})
            except ds.Refused:
                continue
            raise AssertionError(bad)
    check("seed paths confined", True)
    for spec in ("relationships: student", "relationships: bad name.id", "accepted_values: ", "accepted_values: x||y"):
        try:
            ds.generic_test(spec, "C1", "error")
        except ds.Refused:
            continue
        raise AssertionError(spec)
    check("generic checks require complete arguments", True)
    start = dict(job=dict(namespace="n", name="j"), eventType="START", eventTime="2026-01-01T10:00:00+02:00",
                 inputs=[dict(namespace="n", name="source")])
    end = dict(start, eventType="COMPLETE", eventTime="2026-01-01T09:00:00.500Z", inputs=[])
    for run in ({}, {"runId": ""}, {"runId": " "}, {"runId": None}):
        anonymous = ds.lineage_rows([dict(start, run=run), dict(end, run=run)])
        check("no facet merge without a run ID " + repr(run), not any(r["value"] == "reads" for r in anonymous))
    start["run"] = end["run"] = {"runId": "same-run"}
    for stamp in (start["eventTime"], "2026-01-01T09:00:00Z", end["eventTime"]):
        first = dict(start, eventTime=stamp)
        result = ds.lineage_rows([end, first])
        check("lineage chronology and facets " + stamp, result == ds.lineage_rows([first, end])
              and any(r["value"] == "COMPLETE" for r in result) and any(r["value"] == "reads" for r in result))
    values = [{"expression": e} for e in ("literal", {"sql": "x"})]
    doc, notes = ds.osi_upgrade(dict(version="0.1.1", extra=True, semantic_model=[dict(name="s", metrics=values, relationships=[])]))
    check("OSI preserves plain expressions and names unknown keys", doc["metrics"] == values and len(notes) == 2)
    check("missing result id skipped", ds.to_rows({"manifest.json": {}, "run_results.json": {"results": [{}]}}) == [])

    def sql(name):
        return re.sub(r"\{\{ ref\('([a-z_]+)'\) \}\}", r"\1", (Path(ds.ROWS) / name).read_text(encoding="utf-8"))

    c = sqlite3.connect(":memory:")
    c.executescript("""
        create table stg_calendar(school_id,calendar_date);
        create table stg_enrollments(student_id,school_id,entry_date,exit_date);
        create table stg_attendance(student_id,school_id,calendar_date,attendance_code,status);
        insert into stg_enrollments values ('x','a',1,10),('x','b',11,20),('y','a',1,10);
        insert into stg_attendance values ('x','a',1,'A','posted'),('x','a',2,'H','posted'),
            ('y','a',1,'A','posted'),('y','a',2,'A','posted');
    """)
    c.executemany("insert into stg_calendar values (?,?)", [("a" if i <= 10 else "b", i) for i in range(1, 21)])
    c.execute("create table fct_student_attendance as " + sql("proposals/fct_student_attendance.sql"))
    query = sql("tests/chronic_absence_matches_policy.sql")
    check("district rates across transfers and whole days", c.execute(
        "select student_id,absence_rate from fct_student_attendance order by 1").fetchall() == [("x", .075), ("y", .2)])
    check("C1 accepts correct rows", not c.execute(query).fetchall())
    c.execute("delete from fct_student_attendance where student_id='x'")
    c.execute("update fct_student_attendance set is_chronically_absent=null")
    check("C1 reports missing and null", len(c.execute(query).fetchall()) == 2)
    c.close()


def main():
    test_p71()
    test_oracle()
    test_seeds_repeat()
    test_lineage()
    test_osi()
    test_writer_refusals()
    if have_dbt():
        work = tempfile.mkdtemp(prefix="dbt-side-")
        out = test_with_dbt(work)
        if "--no-mutations" not in sys.argv:
            mutate(work, out)
        shutil.rmtree(work)
    else:
        print("skip [dbt] checks: no dbt (pip install dbt-core dbt-duckdb, or set DBT)")
    print("%d checks pass (%s)" % (len(PASSED), datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%MZ")))


if __name__ == "__main__":
    main()
