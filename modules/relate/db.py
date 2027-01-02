"""The one database Relate's SQL rows run on: DuckDB, the host engine (team rule: DuckDB unless it can't).

Every SQL row in rows/ (normalizers, checks, the engine steps, the decision steps) is written for it. Two macros
are made here from rows, so no row needs Python inside the database:

    shape(v)   translate(v, from, to) with the `shape` normalizer's character map (rows/normalizers.csv)
    as_day(v)  the day a value names, by its shape, with each format in rows/date-shapes.csv

Named parameters are written $name in the rows.
"""
import csv
import os
import tempfile

import duckdb

HERE = os.path.dirname(os.path.abspath(__file__))

# what counts as blank space around a value, in SQL: the same four characters as relate.WS
WS_SQL = "chr(32) || chr(9) || chr(10) || chr(13)"


def _rows(name):
    with open(os.path.join(HERE, "rows", name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _q(s):
    return "'" + s.replace("'", "''") + "'"


def macros():
    """The CREATE MACRO statements, built from the rows (returned so a receipt can show them)."""
    shape = {r["normalizer"]: r for r in _rows("normalizers.csv")}["shape"]
    out = ["CREATE OR REPLACE MACRO shape(v) AS translate(v, %s, %s)" % (_q(shape["from"]), _q(shape["to"]))]
    whens = " ".join("WHEN %s THEN strftime(try_strptime(v, %s), '%%Y-%%m-%%d')" % (_q(r["shape"]), _q(r["format"]))
                     for r in _rows("date-shapes.csv"))
    out.append("CREATE OR REPLACE MACRO as_day(v) AS CASE WHEN v IS NULL OR v = '' THEN NULL ELSE CASE shape(v) %s END END"
               % whens)
    return out


def connect(path=":memory:"):
    conn = duckdb.connect(path)
    for m in macros():
        conn.execute(m)
    return conn


def append(conn, name, cols, rows_):
    """Rows (lists of values, in cols order) into an existing table. They pass through a plain CSV that DuckDB reads
    with every field quoted and nothing read as NULL, so the values arrive exactly as given; no other library needed."""
    with tempfile.NamedTemporaryFile("w", suffix=".csv", newline="", encoding="utf-8", delete=False) as f:
        w = csv.writer(f, quoting=csv.QUOTE_ALL, lineterminator="\n")
        n = 0
        for r in rows_:
            w.writerow(["" if v is None else v for v in r])
            n += 1
    try:
        if n:
            conn.execute("INSERT INTO %s (%s) SELECT * FROM read_csv(%s, header = false, all_varchar = true, quote = '\"', "
                         "escape = '\"', delim = ',', new_line = '\\n', allow_quoted_nulls = false, "
                         "parallel = false, columns = {%s})" % (
                             name, ", ".join('"%s"' % c for c in cols), _q(f.name),
                             ", ".join("%s: 'VARCHAR'" % _q(c) for c in cols)))
    finally:
        os.remove(f.name)
    return n


def table(conn, name, rows_, cols):
    """A list of dicts as a table of text columns (blank, never NULL, for a missing value)."""
    conn.execute("CREATE OR REPLACE TABLE %s (%s)" % (name, ", ".join('"%s" VARCHAR' % c for c in cols)))
    append(conn, name, cols, ([r.get(c) for c in cols] for r in rows_))


def params(sql, values):
    """Only the $parameters a statement names (DuckDB refuses extra ones)."""
    import re
    names = set(re.findall(r"\$(\w+)", sql))
    return {k: v for k, v in values.items() if k in names}


def records(cur):
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]
