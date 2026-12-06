# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Deliberate breaks: each mutation changes one thing in ossie_bridge.py, and the test suite must fail for every one.

Run: python modules/ossie/mutate.py
"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))

MUTATIONS = [
    ("trust a declared one-to-one", "            if dup:\n                card = \"ManyToOne\"", "            if False:\n                card = \"ManyToOne\""),
    ("never declare the unique key", "                fd.setdefault(\"unique_keys\", []).append([fcol])", "                pass"),
    ("compare ignores cardinality", "        if (x.get(\"cardinality\") or \"ManyToOne\") != (y.get(\"cardinality\") or \"ManyToOne\"):", "        if False:"),
    ("roundtrip writes an own file anyway", "        if not docs and (_ours(load(a.file)) or {}).get(\"generated_from\"):", "        if False:"),
    ("compare key columns as a set", "        px = list(zip(x.get(\"from_columns\") or [], x.get(\"to_columns\") or []))\n        py = list(zip(y.get(\"from_columns\") or [], y.get(\"to_columns\") or []))",
     "        px = sorted(x.get(\"to_columns\") or [])\n        py = sorted(y.get(\"to_columns\") or [])"),
    ("drop the attribute filter on tall", "FILTER (WHERE attr = %s AND kind = %s)\" % (sql, _q(src), _q(kind))",
     "FILTER (WHERE kind = %s)\" % (sql, _q(kind))"),
    ("count versions, not claims", "\"COUNT(DISTINCT source.%s)\" % src", "\"COUNT(source.%s)\" % src"),
    ("forget the month transform", "TRANSFORM = {\"month\": 7, \"year\": 4, \"left3\": 3}", "TRANSFORM = {\"year\": 4, \"left3\": 3}"),
    ("ignore the audience", "withheld = {f for f, a in fields.items() if a.get(\"sensitivity\") not in AUDIENCE or AUDIENCE[a[\"sensitivity\"]] > lvl}",
     "withheld = set()"),
    ("let a field with no sensitivity through", "if a.get(\"sensitivity\") not in AUDIENCE or AUDIENCE[a[\"sensitivity\"]] > lvl}",
     "if AUDIENCE.get(a.get(\"sensitivity\") or \"internal\", 1) > lvl}"),
    ("tall shows every attribute", "    if not by:\n        return \"1 = 0\"\n    return", "    return \"1 = 1\"\n    return"),
    ("keep dictionary entries nobody may read", "        if r[0].startswith(\"term:\") and r[0][5:] not in kept and r[0][5:] not in readable_attrs:\n            continue",
     "        pass"),
    ("tall forgets superseded facts", "AND (superseded_at IS NULL OR superseded_at > %s)) AS s WHERE %s\" % (_q(known_at), _q(known_at), _pairs_sql(readable)))",
     "AND superseded_at IS NULL) AS s WHERE %s\" % (_q(known_at), _pairs_sql(readable)))"),
    ("use surfaces built after the cutoff", "        elif s[\"built_at\"] != rev_k:", "        elif False:"),
    ("use surfaces built for a narrower audience", "        elif AUDIENCE[audience] > AUDIENCE.get(s[\"audience\"], -1):", "        elif False:"),
    ("a field named source on tall", "origin, source AS source_name, learned_at FROM", "origin, source AS source, learned_at FROM"),
    ("map source.x through the fields", "        if (qual or \"\").lower() == \"source.\":\n            return name", "        if False:\n            return name"),
    ("SUM(DISTINCT x) as a sum", "if hit and ((is_sum and not hit.group(2)) or (not is_sum and hit.group(2))):", "if hit and (is_sum or hit.group(2)):"),
    ("forget fields added elsewhere", "            added = [n for n in have if n not in d[\"objects\"]]", "            added = []"),
    ("offer proposed definitions", "        if f in proposed:\n", "        if False:\n"),
    ("offer the stitched ratio as a join", "        if a.get(\"aggregation\") == \"ratio\":", "        if False:"),
    ("use a stale or failed surface", "        if s[\"witness\"] != \"passed\" or of != s[\"built_at\"]:", "        if False:"),
    ("treat a dated kind as undated", "elif not _dated(conn, kind) and", "elif True and"),
    ("skip the object digest check", "            if listed.get(key) != digest(rs):", "            if False:"),
    ("overwrite instead of proposing", "        proposals = _edits(doc, rows, at)\n", "        proposals = []\n"),
    ("approve what's imported", "policy = {\"name\": \"ossie-import-v1 (nothing auto-approved)\", \"auto_approve\": ()}",
     "policy = {\"name\": \"ossie-import-v1 (nothing auto-approved)\", \"auto_approve\": (\"supplied\", \"observed\", \"inferred\")}"),
    ("holds read with no cutoff", "FROM holds WHERE held_at <= %s AND (released_at IS NULL OR released_at > %s)) \"",
     "FROM holds WHERE released_at IS NULL OR %s = %s) \""),
    ("lose the held note", "        hs = held_by_attr.get(a.get(\"source_attr\"), [])", "        hs = []"),
    ("lose hierarchies", "        if a.get(\"hierarchy_parent\"):\n            lines.append(", "        if False:\n            lines.append("),
    ("lose nested folder paths", "        if paths:\n            em[\"group_labels\"] = paths", "        if paths:\n            em[\"group_labels\"] = [p.split(\"/\")[0] for p in paths]"),
    ("drop other vendors' extensions", "        if foreign:\n            row(e, P_OSSIE + \"extensions\", foreign)", "        if False:\n            row(e, P_OSSIE + \"extensions\", foreign)"),
    ("let a bad relationship through", "        if len(r.get(\"from_columns\") or []) != len(r.get(\"to_columns\") or []):", "        if False:"),
    ("lose the verbatim object", "        row(e, P_OSSIE + \"object\", _core(obj))", "        row(e, P_OSSIE + \"object\", {kk: v for kk, v in _core(obj).items() if kk != 'description'})"),
    ("let DERPYBase edits stay home", "                if lbl and lbl != (o.get(\"display_name\") or o[\"name\"]):", "                if False:"),
    ("join the star on the natural key", "            fcol, tcol, how = \"dim_sk\", \"dim_sk\",", "            fcol, tcol, how = a.get(\"join_from\"), \"entity\","),
]


def main():
    only = sys.argv[1:]
    src = open(os.path.join(HERE, "ossie_bridge.py")).read()
    caught, missed = 0, []
    chosen = [m for m in MUTATIONS if not only or m[0] in only]
    for name, old, new in chosen:
        if src.count(old) != 1:
            print("BAD MUTATION (not found exactly once): %s" % name)
            missed.append(name)
            continue
        with tempfile.TemporaryDirectory() as t:
            mod = os.path.join(t, "modules", "ossie")
            shutil.copytree(HERE, mod, ignore=shutil.ignore_patterns("__pycache__"))
            os.symlink(os.path.join(ROOT, "kernel"), os.path.join(t, "kernel"))
            os.symlink(os.path.join(ROOT, "data"), os.path.join(t, "data"))
            with open(os.path.join(mod, "ossie_bridge.py"), "w") as f:
                f.write(src.replace(old, new))
            r = subprocess.run([sys.executable, "-W", "ignore", os.path.join(mod, "test_ossie_bridge.py")], capture_output=True,
                               text=True, timeout=900)
        ok = r.returncode != 0
        caught += ok
        print("%-8s %s" % ("caught" if ok else "MISSED", name))
        if not ok:
            missed.append(name)
    print("\n%d of %d mutations caught" % (caught, len(chosen)))
    sys.exit(1 if missed else 0)


if __name__ == "__main__":
    main()
