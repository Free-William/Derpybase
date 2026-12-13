# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""dbt-side: work beside a team's dbt project. Read it as rows, write back what we learned, prove it in real dbt.

  python dbt_side.py read TARGET OUT [--store STORE]   dbt's artifacts (TARGET/manifest.json, catalog.json,
                                                       run_results.json) -> OUT/rows.csv + OUT/coverage.csv; with
                                                       --store, admitted through the kernel's gate
  python dbt_side.py write PROJECT OUT                 PROJECT copied to OUT with the approved rows written back:
                                                       descriptions and meta in the team's own YAML (comments kept),
                                                       our checks as dbt tests, proposals beside it, OUT/DERPY-RECEIPT.md
  python dbt_side.py lineage EVENTS.jsonl OUT.csv       OpenLineage events (Airflow, Dagster, Spark, dbt-ol...) -> rows:
                                                       jobs, datasets, reads/writes edges, column fed_by edges
  python dbt_side.py osi OSI_JSON OUT_JSON             dbt's own target/osi_document.json (OSI 0.1.1) -> Apache Ossie's
                                                       current shape, for modules/ossie to import as proposed rows
  python dbt_side.py prove OUT                         run the real dbt on OUT: build, read every written row back
                                                       from dbt's own manifest, and show each check catch its break

What happens is decided by rows (rows/*.csv): artifact_map (which parts of dbt's artifacts become which rows),
enrich (descriptions and meta, each with origin, status and basis), checks (dbt tests, each with the requirement it
serves and a known-bad row it must catch), proposals (model changes we suggest, never applied to the team's files).
Only `approved` enrich rows are written. The team's SQL is never edited: a change to a model is a proposal.
dbt itself is run as a separate program (dbt Core is Apache-2.0); set DBT to its path, or have `dbt` on PATH.
"""
import ast
import csv
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.environ.get("DBT_SIDE_ROWS") or os.path.join(HERE, "rows")   # a copy, for mutation runs
sys.path.insert(0, os.path.join(HERE, "..", "..", "kernel"))


class Refused(Exception):
    pass


def rows(name, base=None):
    with open(os.path.join(base or ROWS, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def dig(obj, path):
    for part in path.split("."):
        if not isinstance(obj, dict):
            return None
        obj = obj.get(part)
    return obj


# ---------------------------------------------------------------- read

def read_artifacts(target):
    found = {}
    for name in ("manifest.json", "catalog.json", "run_results.json"):
        p = os.path.join(target, name)
        if os.path.exists(p):
            with open(p) as f:
                found[name] = json.load(f)
    if "manifest.json" not in found:
        raise Refused("%s has no manifest.json: run `dbt parse` (or build) first" % target)
    return found


def to_rows(art):
    """Tall rows (entity, attr, value, source, origin) from dbt's artifacts, as artifact_map.csv says."""
    out, seen = [], set()
    version = dig(art["manifest.json"], "metadata.dbt_version") or "?"

    def add(ent, attr, value, source):
        if value is None or value == "" or value == []:
            return
        key = (ent, attr)
        if key in seen:
            return
        seen.add(key)
        out.append({"entity": ent, "attr": attr, "value": str(value), "source": source, "origin": "observed"})

    for m in rows("artifact_map.csv"):
        doc = art.get(m["artifact"])
        if doc is None:
            continue
        src = "dbt %s %s" % (version, m["artifact"])
        coll = doc.get(m["collection"]) or {}
        items = coll.items() if isinstance(coll, dict) else ((r.get("unique_id"), r) for r in coll)
        for uid, item in items:
            ent = "dbt:" + uid
            if m["scope"] in ("node", "result"):
                add(ent, m["attr"], dig(item, m["path"]), src)
            elif m["scope"] == "column":
                for cname, col in (item.get("columns") or {}).items():
                    add("%s#%s" % (ent, cname.lower()), m["attr"], dig(col, m["path"]), src)
            elif m["scope"] == "edge":
                for other in dig(item, m["path"]) or []:
                    e = "edge:%s->%s" % (ent, "dbt:" + other)
                    add(e, "from", "dbt:" + other, src)
                    add(e, "kind", m["attr"], src)
                    add(e, "to", ent, src)
    return out


def coverage(art):
    """Per model column: described? tested? typed in the warehouse? The view dbt's docs site doesn't give."""
    man, cat = art["manifest.json"], art.get("catalog.json") or {}
    tested = {}
    for n in man["nodes"].values():
        if n["resource_type"] == "test" and n.get("attached_node"):
            tested.setdefault((n["attached_node"], (n.get("column_name") or "").lower()), []).append(
                (n.get("test_metadata") or {}).get("name") or n["name"])
    out = []
    for uid, n in sorted(man["nodes"].items()):
        if n["resource_type"] != "model":
            continue
        wh = {k.lower(): v for k, v in ((cat.get("nodes") or {}).get(uid, {}).get("columns") or {}).items()}
        names = list(wh) or [c.lower() for c in n.get("columns") or {}]
        doc = {k.lower(): v for k, v in (n.get("columns") or {}).items()}
        for c in names:
            out.append({"model": n["name"], "column": c, "warehouse_type": (wh.get(c) or {}).get("type", ""),
                        "described": "yes" if (doc.get(c) or {}).get("description") else "no",
                        "tests": "|".join(sorted(tested.get((uid, c), []))) or "",
                        "model_described": "yes" if n.get("description") else "no"})
    return out


def write_csv(path, recs, fields=None):
    fields = fields or (list(recs[0]) if recs else ["empty"])
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(recs)


def admit(store, recs, learned_at):
    """Through the kernel's one door: dictionary terms first, then the rows, one admission unit each."""
    import derpybase_mini as k
    conn = k.connect(store)
    terms = {}
    for m in rows("artifact_map.csv"):
        if m["scope"] != "edge":
            terms.setdefault(m["attr"], (m["meaning"], m["type"]))
    have = {r[0] for r in conn.execute("SELECT attr FROM dictionary")}
    staged = []
    for attr, (meaning, typ) in sorted(terms.items()):
        if attr in have:
            continue
        for a, v in (("meaning", meaning), ("type", "text" if typ == "code" else typ)):
            staged.append({"source_row": "term:" + attr, "entity": "term:" + attr, "attr": a, "value": v,
                           "source": "modules/dbt-side/rows/artifact_map.csv", "origin": "supplied"})
    if staged:
        k.stage(conn, "dbt-side:terms", staged)
        k.admit(conn, "dbt-side:terms", learned_at)
    body = [dict(r, source_row="%s|%s" % (r["entity"], r["attr"])) for r in recs]
    batch = "dbt-side:" + hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:12]
    k.stage(conn, batch, body)
    result = k.admit(conn, batch, learned_at)
    conn.close()
    return result


# ---------------------------------------------------------------- write

class _CommentMap(dict):
    """Order-preserving dict with insert() and leading comment preservation for the PyYAML fallback."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._header_comments = []
        self._flow_lists = set()

    def insert(self, index, key, value):
        items = [(k, v) for k, v in self.items() if k != key]
        items.insert(index, (key, value))
        self.clear()
        self.update(items)


class _PyYamlRT:
    """Fallback YAML loader/dumper using PyYAML when ruamel.yaml is not installed."""
    def load(self, stream):
        import yaml
        text = stream.read() if hasattr(stream, "read") else str(stream)
        headers = []
        for line in text.splitlines():
            s = line.strip()
            if not s or s.startswith("#"):
                if s.startswith("#"):
                    headers.append(line)
            elif not s.startswith("version:"):
                break
        flow_keys = set(re.findall(r"^\s*(data_tests|tests):\s*\[([^\]]+)\]\s*$", text, re.M))
        raw = yaml.safe_load(text)
        if isinstance(raw, dict):
            cm = _to_cm(raw)
            cm._header_comments = headers
            cm._flow_lists = {k for k, _ in flow_keys}
            return cm
        return raw

    def dump(self, doc, stream):
        import yaml

        def _plain(x):
            if isinstance(x, dict):
                return {k: _plain(v) for k, v in x.items()}
            if isinstance(x, list):
                return [_plain(v) for v in x]
            return x

        body = yaml.safe_dump(_plain(doc), sort_keys=False, default_flow_style=False, width=4096, allow_unicode=True)
        headers = getattr(doc, "_header_comments", [])
        if headers:
            lines = body.splitlines()
            if lines and lines[0].startswith("version:"):
                body = lines[0] + "\n\n" + "\n".join(headers) + "\n\n" + "\n".join(lines[1:]) + "\n"
            else:
                body = "\n".join(headers) + "\n\n" + body
        if getattr(doc, "_flow_lists", None):
            for fk in doc._flow_lists:
                body = re.sub(
                    r"^(\s*" + re.escape(fk) + r":)\n((?:\s+-\s+[A-Za-z_][A-Za-z0-9_]*\n)+)(?!\s*-\s)",
                    lambda m: "%s [%s]\n" % (m.group(1), ", ".join(x.strip()[2:].strip() for x in m.group(2).strip().splitlines())),
                    body,
                    flags=re.M,
                )
        stream.write(body)


def _to_cm(x):
    if isinstance(x, dict):
        m = _CommentMap()
        for k, v in x.items():
            m[k] = _to_cm(v)
        return m
    if isinstance(x, list):
        return [_to_cm(v) for v in x]
    return x


def _new_map(**kwargs):
    try:
        from ruamel.yaml.comments import CommentedMap
        return CommentedMap(**kwargs)
    except ImportError:
        return _CommentMap(**kwargs)


def yaml_rt():
    try:
        from ruamel.yaml import YAML   # MIT; round-trip mode keeps the team's comments, order and quoting
        y = YAML()
        y.preserve_quotes = True
        y.indent(mapping=2, sequence=4, offset=2)
        y.width = 4096
        return y
    except ImportError:
        return _PyYamlRT()


def node_entry(doc, kind, name):
    for e in doc.get(kind) or []:
        if e.get("name") == name:
            return e
    return None


def column_entry(entry, cname):
    cols = entry.setdefault("columns", [])
    for c in cols:
        if str(c.get("name", "")).lower() == cname:
            return c
    c = _new_map(name=cname)
    cols.append(c)
    return c


def set_field(target, field, value):
    if field == "description":   # right under the name, where a person writing it by hand would put it
        if "description" in target or not hasattr(target, "insert"):
            target["description"] = value
        else:
            target.insert(1 if "name" in target else 0, "description", value)
        return
    if not field.startswith("meta."):
        raise Refused("enrich field %r: only description and meta.* are written back" % field)
    cur = target.setdefault("config", _new_map()).setdefault("meta", _new_map())   # dbt 1.10+: meta lives under config
    parts = field.split(".")[1:]
    for p in parts[:-1]:
        cur = cur.setdefault(p, _new_map())
    cur[parts[-1]] = value.split("|") if "|" in value else value


def _pop_gap(m, skip_last=False):
    """Take a blank-line comment off a map (or, inside it, off its last key's value)."""
    if not hasattr(m, "ca") or not len(m):
        return None
    keys = list(range(len(m))) if isinstance(m, list) else list(m.keys())
    for k in keys[:-1] if skip_last else keys:
        it = m.ca.items.get(k)
        tok = it and (it[0] if isinstance(m, list) else it[2])
        if tok is not None and tok.value.strip() == "":
            m.ca.items.pop(k)
            return tok
    return _pop_gap(m[keys[-1]]) if hasattr(m[keys[-1]], "ca") else None


def _put_gap(m, tok):
    node, key = m, (len(m) - 1 if isinstance(m, list) else list(m.keys())[-1])
    while hasattr(node[key], "ca") and len(node[key]):
        node = node[key]
        key = len(node) - 1 if isinstance(node, list) else list(node.keys())[-1]
    node.ca.items[key] = [tok, None] if isinstance(node, list) else [None, None, tok, None]


def keep_gap_last(m):
    """ruamel keeps a blank line after an entry as a comment on that entry's last line; after we add keys or list
    items, move it to the new last line so the team's spacing between entries stays where it was."""
    if not hasattr(m, "ca") or not len(m):
        return
    children = m if isinstance(m, list) else list(m.values())
    for v in children:
        keep_gap_last(v)
    if isinstance(m, list):
        for x in m[:-1]:
            tok = _pop_gap(x)
            if tok is not None:
                _put_gap(m, tok)
    else:
        tok = _pop_gap(m, skip_last=True)
        if tok is not None:
            _put_gap(m, tok)


def generic_test(spec, check_id, severity):
    name, _, arg = spec.partition(":")
    name, arg = name.strip(), arg.strip()
    cfg = {"severity": severity, "meta": {"derpy_check": check_id}}
    if name == "not_null" or name == "unique":
        return {name: {"config": cfg}}
    if name == "accepted_values":
        return {name: {"arguments": {"values": arg.split("|")}, "config": cfg}}
    if name == "relationships":
        model, _, field = arg.partition(".")
        return {name: {"arguments": {"to": "ref('%s')" % model, "field": field}, "config": cfg}}
    raise Refused("check %s: generic test %r isn't one this module writes" % (check_id, name))


def _col_test_key(col):
    """Respect legacy `tests:` on columns that already use it so dbt never sees both `tests` and `data_tests`."""
    return "tests" if ("tests" in col and "data_tests" not in col) else "data_tests"


def _existing_test_names(col):
    names = set()
    for key in ("data_tests", "tests"):
        for item in col.get(key) or []:
            if isinstance(item, str):
                names.add(item.strip())
            elif isinstance(item, dict) and item:
                names.add(next(iter(item.keys())))
    return names


def write(project, out, manifest, enrich_rows=None, check_rows=None, proposal_rows=None, sql_tests=None):
    """Copy PROJECT to OUT and write the approved rows back. Returns the receipt lines."""
    if os.path.exists(out):
        raise Refused("%s exists; write goes to a new folder so the team's project is never touched" % out)
    shutil.copytree(project, out, ignore=shutil.ignore_patterns("target", "logs", "dbt_packages", "*.duckdb", ".user.yml"))
    y = yaml_rt()
    nodes = manifest["nodes"]
    docs, receipt = {}, []
    enrich_rows = rows("enrich.csv") if enrich_rows is None else enrich_rows
    check_rows = rows("checks.csv") if check_rows is None else check_rows
    proposal_rows = rows("proposals.csv") if proposal_rows is None else proposal_rows

    def props(uid):
        n = nodes.get(uid)
        if n is None:
            raise Refused("%s is not in the project's manifest" % uid)
        rel = (n.get("patch_path") or "").split("://", 1)[-1]
        if not rel:   # no properties entry yet: our own file beside the model, which nothing else describes
            rel = os.path.join(os.path.dirname(n["original_file_path"]), "_derpy_%s.yml" % n["name"])
        if rel not in docs:
            p = os.path.join(out, rel)
            if os.path.exists(p):
                with open(p, encoding="utf-8") as f:
                    docs[rel] = y.load(f)
            else:
                docs[rel] = _new_map(version=2, models=[])
        doc = docs[rel]
        kind = {"model": "models", "seed": "seeds", "snapshot": "snapshots"}[n["resource_type"]]
        entry = node_entry(doc, kind, n["name"])
        if entry is None:
            entry = _new_map(name=n["name"])
            doc.setdefault(kind, []).append(entry)
        return rel, entry

    for r in enrich_rows:
        if r["status"] != "approved":
            receipt.append(("enrich", r["node"], r["column"], r["field"], "withheld: %s" % r["status"]))
            continue
        rel, entry = props(r["node"])
        target = column_entry(entry, r["column"].lower()) if r["column"] else entry
        set_field(target, r["field"], r["value"])
        receipt.append(("enrich", r["node"], r["column"], r["field"], "written to " + rel))

    tests_dir = os.path.join(out, "tests", "derpy")
    for c in check_rows:
        if c["kind"] == "generic":
            rel, entry = props(c["node"])
            col = column_entry(entry, c["column"].lower())
            tname = c["test"].partition(":")[0].strip()
            if tname in _existing_test_names(col):
                receipt.append(("check", c["node"], c["column"], c["id"], "already covered in " + rel))
                continue
            tkey = _col_test_key(col)
            col.setdefault(tkey, []).append(generic_test(c["test"], c["id"], c["severity"]))
            receipt.append(("check", c["node"], c["column"], c["id"], "generic test written to %s (%s)" % (rel, tkey)))
        else:
            os.makedirs(tests_dir, exist_ok=True)
            if sql_tests and c["test"] in sql_tests:
                body = sql_tests[c["test"]]
            else:
                with open(os.path.join(ROWS, "tests", c["test"] + ".sql"), encoding="utf-8") as f:
                    body = f.read()
            head = "{{ config(severity='%s', meta={'derpy_check': '%s', 'requirement': '%s'}) }}\n" % (
                c["severity"], c["id"], c["requirement"])
            with open(os.path.join(tests_dir, c["test"] + ".sql"), "w", encoding="utf-8") as f:
                f.write(head + body.rstrip() + "\n")
            receipt.append(("check", c["node"], c["column"], c["id"], "singular test tests/derpy/%s.sql" % c["test"]))

    for rel, doc in docs.items():
        for kind in ("models", "seeds", "snapshots"):
            for e in doc.get(kind) or []:
                keep_gap_last(e)
        p = os.path.join(out, rel)
        buf = io.StringIO()
        y.dump(doc, buf)
        with open(p, "w", encoding="utf-8") as f:
            f.write(buf.getvalue())

    if proposal_rows:
        pdir = os.path.join(out, "derpy_proposals")
        os.makedirs(pdir, exist_ok=True)
        for p in proposal_rows:
            shutil.copy(os.path.join(ROWS, p["file"]), os.path.join(pdir, os.path.basename(p["file"])))
            receipt.append(("proposal", p["node"], "", p["id"], "derpy_proposals/%s (replaces %s; not applied)"
                            % (os.path.basename(p["file"]), p["replaces"])))
    lines = ["# DERPYBase receipt", "", "Written beside your dbt project from DERPYBase rows. Your SQL is unchanged;",
             "model changes are proposals in `derpy_proposals/`. Every line names the row it came from.", "",
             "| what | node | column | row | where |", "|---|---|---|---|---|"]
    lines += ["| %s |" % " | ".join(x) for x in receipt]
    with open(os.path.join(out, "DERPY-RECEIPT.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return receipt


# ---------------------------------------------------------------- OpenLineage: Airflow, Dagster, Spark, dbt-ol

def lineage_rows(events):
    """OpenLineage run events (one JSON object per line) -> tall rows, as rows/openlineage_map.csv says. The same
    reader serves every tool that emits OpenLineage; the dbt twin's events come from `dbt-ol build`."""
    latest = {}
    for e in events:   # the newest event per job decides its state; order of lines doesn't
        j = e["job"]["namespace"] + "/" + e["job"]["name"]
        if j not in latest or e["eventTime"] >= latest[j]["eventTime"]:
            latest[j] = e
    out, seen = [], set()

    def add(ent, attr, value, src):
        if value in (None, "", []) or (ent, attr) in seen:
            return
        seen.add((ent, attr))
        out.append({"entity": ent, "attr": attr, "value": str(value), "source": src, "origin": "observed"})

    def edge(a, kind, b, src):
        e = "edge:%s-%s->%s" % (a, kind, b)
        add(e, "from", a, src)
        add(e, "kind", kind, src)
        add(e, "to", b, src)

    m = rows("openlineage_map.csv")
    for key, e in sorted(latest.items()):
        job, src = "ol:job:" + key, "openlineage %s" % e.get("producer", "?")
        for r in m:
            if r["scope"] == "job":
                add(job, r["attr"], dig(e, r["path"]), src)
        for r in m:
            if r["scope"] != "edge":
                continue
            for d in e.get(r["path"]) or []:
                ds = "ol:dataset:%s/%s" % (d["namespace"], d["name"])
                edge(job, r["attr"], ds, src) if r["path"] == "outputs" else edge(ds, r["attr"], job, src)
                for rr in m:
                    if rr["scope"] == "dataset":
                        add(ds, rr["attr"], dig(d, rr["path"]), src)
                    elif rr["scope"] == "column_edge" and r["path"] == "outputs":
                        for col, f in (dig(d, rr["path"]) or {}).items():
                            for i in f.get("inputFields") or []:
                                edge("ol:column:%s/%s#%s" % (i["namespace"], i["name"], i["field"]), rr["attr"],
                                     "%s#%s" % (ds.replace("ol:dataset:", "ol:column:"), col), src)
    return out


# ---------------------------------------------------------------- dbt's own OSI document -> Apache Ossie

def osi_upgrade(doc):
    """dbt Core 1.12's target/osi_document.json (OSI 0.1.1) in the shape Apache Ossie's main spec reads, by the moves
    in rows/osi_versions.csv. Returns (document, notes); anything without a home is named in the notes, not dropped."""
    moves = [m for m in rows("osi_versions.csv") if m["from_version"] == doc.get("version")]
    if not moves:
        raise Refused("OSI version %r: no rows in osi_versions.csv say how to read it" % doc.get("version"))
    models = doc.get("semantic_model") or []
    if len(models) != 1:
        raise Refused("%d semantic models in one document; Ossie %s holds one" % (len(models), moves[0]["to_version"]))
    sm, notes = models[0], []
    out = {"version": moves[0]["to_version"], "name": sm.get("name")}

    def expr(e):
        ds = (e or {}).get("dialects") or []
        ansi = [d["expression"] for d in ds if d.get("dialect") == "ANSI_SQL"]
        other = [{"dialect": d["dialect"], "sql": d["expression"]} for d in ds if d.get("dialect") != "ANSI_SQL"]
        new = {"sql": ansi[0]} if ansi else {}
        if other:
            new["nonportable_dialects"] = other
        return new

    def walk(x):
        if isinstance(x, dict):
            return {k: (expr(v) if k == "expression" else walk(v)) for k, v in x.items()}
        if isinstance(x, list):
            return [walk(v) for v in x]
        return x

    for m in moves:
        if m["rule"] == "copy" and sm.get(m["to_path"]) is not None:
            out[m["to_path"]] = walk(sm[m["to_path"]])
        elif m["rule"] == "drop" and doc.get(m["from_path"]):
            notes.append("%s %s: %s" % (m["from_path"], doc[m["from_path"]], m["why"]))
    return out, notes


# ---------------------------------------------------------------- prove

def dbt(project, *args, db=None):
    exe = os.environ.get("DBT") or shutil.which("dbt")
    if not exe:
        raise Refused("dbt isn't installed: pip install dbt-core dbt-duckdb, or set DBT")
    env = dict(os.environ, DO_NOT_TRACK="1", DBT_SEND_ANONYMOUS_USAGE_STATS="false",
               ALDER_DB=db or os.path.join(project, "derpy_prove.duckdb"))
    r = subprocess.run([exe, *args, "--project-dir", project, "--profiles-dir", project], env=env,
                       capture_output=True, text=True)
    res = {}
    rr = os.path.join(project, "target", "run_results.json")
    if os.path.exists(rr) and args[0] in ("build", "test", "run", "seed"):
        with open(rr) as f:
            for x in json.load(f)["results"]:
                res[x["unique_id"]] = (x["status"], x.get("failures"))
    return r.returncode, res, r.stdout + r.stderr


def test_ids(manifest):
    """derpy check id -> the test node dbt made from it."""
    out = {}
    for uid, n in manifest["nodes"].items():
        cid = dig(n, "config.meta.derpy_check")
        if n["resource_type"] == "test" and cid:
            out[cid] = uid
    return out


def apply_proposals(project):
    """In a scratch copy only: swap each proposed model in and its unit test for ours."""
    y = yaml_rt()
    for p in rows("proposals.csv"):
        shutil.copy(os.path.join(ROWS, p["file"]), os.path.join(project, p["replaces"]))
        for dirpath, _, files in os.walk(os.path.join(project, "models")):
            for fn in files:
                if not fn.endswith(".yml"):
                    continue
                fp = os.path.join(dirpath, fn)
                with open(fp) as f:
                    doc = y.load(f)
                uts = (doc or {}).get("unit_tests") or []
                keep = [u for u in uts if u.get("name") != p["supersedes_unit_test"]]
                if len(keep) != len(uts):
                    model = p["node"].rsplit(".", 1)[-1]
                    keep.append({"name": "derpy_%s_policy" % p["id"].lower(), "model": model,
                                 "given": [{"input": "ref('%s')" % k.strip(), "rows": y.load(v)}
                                           for k, v in (part.split(":", 1) for part in p["unit_test_given"].split("; "))],
                                 "expect": {"rows": y.load(p["unit_test_expect"])}})
                    doc["unit_tests"] = keep
                    with open(fp, "w") as f:
                        y.dump(doc, f)


def append_row(project, seed, row):
    p = os.path.join(project, "seeds", seed + ".csv")
    with open(p, "rb") as fb:
        raw = fb.read()
    lt = "\r\n" if b"\r\n" in raw else "\n"
    needs_nl = bool(raw) and not raw.endswith((b"\n", b"\r"))
    with open(p, newline="", encoding="utf-8") as f:
        head = next(csv.reader(f))
    with open(p, "a", newline="", encoding="utf-8") as f:
        if needs_nl:
            f.write(lt)
        csv.DictWriter(f, fieldnames=head, lineterminator=lt).writerow(row)


def scratch(src, tag):
    d = src.rstrip("/") + ".scratch-" + tag
    if os.path.exists(d):
        shutil.rmtree(d)
    shutil.copytree(src, d, ignore=shutil.ignore_patterns("target", "logs", "*.duckdb"))
    return d


def prove(out, keep=False):
    """Each step names what it read, what it checked and its result; stops at the first failed step."""
    steps = []

    def step(name, ok, detail):
        steps.append({"step": name, "result": "pass" if ok else "FAIL", "detail": detail})
        print("%-4s %-46s %s" % ("ok" if ok else "FAIL", name, detail))
        if not ok:
            raise Refused("%s: %s" % (name, detail))

    code, res, log = dbt(out, "build")
    failed = [u for u, (s, _) in res.items() if s in ("fail", "error")]
    step("1 dbt build on the written project", code == 0 and not failed,
         "%d nodes, %d failed%s" % (len(res), len(failed), (": " + ", ".join(failed)) if failed else ""))
    with open(os.path.join(out, "target", "manifest.json")) as f:
        man = json.load(f)

    missing = []
    for r in rows("enrich.csv"):
        n = man["nodes"].get(r["node"]) or {}
        tgt = (n.get("columns") or {}).get(r["column"].lower(), {}) if r["column"] else n
        got = tgt.get("description") if r["field"] == "description" else dig(tgt, "config." + r["field"])
        want = r["value"] if r["field"] == "description" or "|" not in r["value"] else r["value"].split("|")
        if (r["status"] == "approved") != (got == want):
            missing.append("%s %s %s" % (r["node"].rsplit(".", 1)[-1], r["column"], r["field"]))
    step("2 every approved row read back from dbt", not missing,
         "all enrich rows as dbt holds them; proposed rows absent" if not missing else "; ".join(missing))

    ids = test_ids(man)
    checks = rows("checks.csv")
    gone = [c["id"] for c in checks if c["id"] not in ids]
    step("3 every check is a dbt test", not gone, "%d checks -> %d tests" % (len(checks), len(checks) - len(gone)))

    warned = {c["id"]: res.get(ids[c["id"]]) for c in checks}
    theirs_ok = all((s == "pass") == (c["on_theirs"] == "pass") for c in checks for s, _ in [warned[c["id"]]])
    step("4 on the team's models, checks say what rows say", theirs_ok,
         "; ".join("%s %s%s" % (c, s, " (%s rows)" % n if n else "") for c, (s, n) in sorted(warned.items())))

    prop = scratch(out, "proposal")
    apply_proposals(prop)
    code, res2, log2 = dbt(prop, "build")
    bad = [u for u, (s, _) in res2.items() if s not in ("pass", "success", "no-op")]
    step("5 with the proposals swapped in, everything passes", code == 0 and not bad,
         "%d nodes; %s" % (len(res2), "all pass" if not bad else "not passing: " + ", ".join(bad)))
    if not keep:
        shutil.rmtree(prop)

    caught = []
    for c in checks:
        if not c["break_seed"]:
            caught.append("%s: its break is the team's model (step 4)" % c["id"])
            continue
        b = scratch(out, c["id"].lower())
        append_row(b, c["break_seed"], json.loads(c["break_row"]))
        code, res3, _ = dbt(b, "build")
        s = res3.get(ids[c["id"]], ("not run", None))
        if not keep:
            shutil.rmtree(b)
        if s[0] not in ("fail", "warn"):
            step("6 every check catches its known-bad row", False, "%s did not catch its break (%s)" % (c["id"], s[0]))
        caught.append("%s %s %s row(s)" % (c["id"], s[0], s[1]))
    step("6 every check catches its known-bad row", True, "; ".join(caught))
    with open(os.path.join(out, "DERPY-PROVE.json"), "w", encoding="utf-8") as f:
        json.dump({"dbt_version": dig(man, "metadata.dbt_version"), "steps": steps}, f, indent=1)
    return steps


# ---------------------------------------------------------------- native parse, DuckDB build & row-driven inference

REF_RE = re.compile(r"\{\{-?\s*ref\(\s*(['\"])([^'\"]+)\1(?:\s*,\s*(['\"])([^'\"]+)\3)?\s*\)\s*-?\}\}")
SRC_RE = re.compile(r"\{\{-?\s*source\(\s*(['\"])([^'\"]+)\1\s*,\s*(['\"])([^'\"]+)\3\s*\)\s*-?\}\}")
CFG_RE = re.compile(r"\{\{-?\s*config\(([\s\S]*?)\)\s*-?\}\}")
SET_RE = re.compile(r"\{%-?\s*set\s+(\w+)\s*=\s*([\s\S]*?)-?%\}")
FOR_RE = re.compile(r"\{%-?\s*for\s+(\w+)\s+in\s+(\w+)\s*-?%\}([\s\S]*?)\{%-?\s*endfor\s*-?%\}")
CENTS_MACRO_RE = re.compile(r"\{\{-?\s*cents_to_dollars\(\s*['\"]?([^'\")]+?)['\"]?\s*\)\s*-?\}\}")
DTRUNC_MACRO_RE = re.compile(r"\{\{-?\s*dbt\.date_trunc\(\s*(['\"])([^'\"]+)\1\s*,\s*['\"]?([^'\")]+?)['\"]?\s*\)\s*-?\}\}")


def _parse_cfg_block(raw_sql):
    cfg = {}
    for m in CFG_RE.finditer(raw_sql):
        body = m.group(1)
        ms = re.search(r"severity\s*=\s*['\"]([^'\"]+)['\"]", body)
        if ms:
            cfg["severity"] = ms.group(1)
        mm = re.search(r"materialized\s*=\s*['\"]([^'\"]+)['\"]", body)
        if mm:
            cfg["materialized"] = mm.group(1)
        mmeta = re.search(r"meta\s*=\s*(\{[^}]*\})", body)
        if mmeta:
            try:
                cfg["meta"] = ast.literal_eval(mmeta.group(1))
            except (ValueError, SyntaxError):
                pass
    return cfg


def render_dbt_sql(raw_sql, proj_name, seed_names, sources_map):
    """Compile standard dbt Jinja (`config`, comments, `set`, `for`, `cents_to_dollars`, `dbt.date_trunc`, `ref`, `source`)
    into executable DuckDB SQL while returning `(compiled_sql, depends_on_uids, parsed_config)`."""
    cfg = _parse_cfg_block(raw_sql)
    sql = re.sub(r"\{#[\s\S]*?#\}", "", raw_sql)
    sql = CFG_RE.sub("", sql)
    env = {}
    for m in SET_RE.finditer(sql):
        try:
            env[m.group(1)] = ast.literal_eval(m.group(2).strip())
        except (ValueError, SyntaxError):
            env[m.group(1)] = []
    sql = SET_RE.sub("", sql)

    def _expand_for(m):
        var, seq_name, body = m.group(1), m.group(2), m.group(3)
        items = env.get(seq_name, [])
        rendered = []
        for idx, val in enumerate(items):
            chunk = re.sub(r"\{%-?\s*if\s+not\s+loop\.last\s*-?%\}([\s\S]*?)\{%-?\s*endif\s*-?%\}",
                           r"\1" if idx < len(items) - 1 else "", body)
            chunk = re.sub(r"\{\{-?\s*" + re.escape(var) + r"\s*-?\}\}", str(val), chunk)
            rendered.append(chunk)
        return "".join(rendered)

    sql = FOR_RE.sub(_expand_for, sql)
    sql = CENTS_MACRO_RE.sub(lambda m: "CAST((%s) / 100.0 AS DECIMAL(16, 4))" % m.group(1).strip(), sql)
    sql = DTRUNC_MACRO_RE.sub(lambda m: "DATE_TRUNC('%s', CAST(%s AS TIMESTAMP))" % (m.group(2), m.group(3).strip()), sql)
    deps = []

    def _sub_ref(m):
        tname = (m.group(4) or m.group(2)).strip()
        uid = ("seed.%s.%s" if tname in seed_names else "model.%s.%s") % (proj_name, tname)
        if uid not in deps:
            deps.append(uid)
        return '"%s"' % tname

    def _sub_src(m):
        sname, tname = m.group(2).strip(), m.group(4).strip()
        uid = "source.%s.%s.%s" % (proj_name, sname, tname)
        if uid not in deps:
            deps.append(uid)
        ident = (sources_map.get((sname, tname)) or {}).get("identifier") or tname
        return '"%s"' % ident

    sql = REF_RE.sub(_sub_ref, sql)
    sql = SRC_RE.sub(_sub_src, sql)
    return sql.strip().rstrip(";"), deps, cfg


def _extract_yaml_tests(proj_name, attached_uid, rel_name, col_name, items, sources_map, seed_names, out_nodes):
    for idx, item in enumerate(items or []):
        if isinstance(item, str):
            tname, body = item.strip(), {}
        elif isinstance(item, dict) and item:
            tname = next(iter(item.keys()))
            body = item[tname] or {}
        else:
            continue
        args = dict(body.get("arguments") or {})
        for k in ("values", "to", "field", "expression"):
            if k in body and k not in args:
                args[k] = body[k]
        tcfg = dict(body.get("config") or {})
        sev = tcfg.get("severity") or body.get("severity") or "ERROR"
        meta = dict(tcfg.get("meta") or body.get("meta") or {})
        slug = re.sub(r"[^a-zA-Z0-9_]+", "_", "%s_%s_%s_%d" % (tname, rel_name, col_name or "tbl", idx)).strip("_")
        tuid = "test.%s.%s" % (proj_name, slug)
        deps = [attached_uid]
        if tname == "relationships" and args.get("to"):
            _, extra_deps, _ = render_dbt_sql("{{ %s }}" % args["to"], proj_name, seed_names, sources_map)
            for d in extra_deps:
                if d not in deps:
                    deps.append(d)
        out_nodes[tuid] = {
            "unique_id": tuid,
            "name": slug,
            "resource_type": "test",
            "attached_node": attached_uid,
            "relation_name": rel_name,
            "column_name": col_name or "",
            "test_metadata": {"name": tname, "kwargs": args},
            "config": {"severity": sev, "materialized": "test", "meta": meta},
            "depends_on": {"nodes": deps},
        }


def parse_project(project_dir):
    """Parse a real dbt project (dbt_project.yml, seeds, sources, v2 `data_tests:` & legacy `tests:`, SQL `ref()`/`source()`)
    into a standard dbt-shaped manifest dictionary without needing the dbt CLI installed."""
    import yaml
    pfile = os.path.join(project_dir, "dbt_project.yml")
    if not os.path.exists(pfile):
        raise Refused("%s has no dbt_project.yml" % project_dir)
    with open(pfile, encoding="utf-8") as f:
        pdoc = yaml.safe_load(f) or {}
    proj = pdoc.get("name") or "dbt_project"
    model_paths = pdoc.get("model-paths") or pdoc.get("source-paths") or ["models"]
    seed_paths = pdoc.get("seed-paths") or pdoc.get("data-paths") or ["seeds"]
    test_paths = pdoc.get("test-paths") or ["tests", "data-tests"]
    if "data-tests" not in test_paths and os.path.isdir(os.path.join(project_dir, "data-tests")):
        test_paths = list(test_paths) + ["data-tests"]

    nodes, sources, exposures, unit_tests = {}, {}, {}, {}
    seed_files, sources_map = {}, {}
    for sp in seed_paths:
        sroot = os.path.join(project_dir, sp)
        if not os.path.isdir(sroot):
            continue
        for d, _, fs in os.walk(sroot):
            for fn in sorted(fs):
                if fn.endswith(".csv"):
                    sname = fn[:-4]
                    full = os.path.join(d, fn)
                    rel = os.path.relpath(full, project_dir).replace("\\", "/")
                    uid = "seed.%s.%s" % (proj, sname)
                    seed_files[sname] = full
                    with open(full, "rb") as fb:
                        seed_sha = hashlib.sha256(fb.read()).hexdigest()
                    nodes[uid] = {
                        "unique_id": uid, "name": sname, "resource_type": "seed", "description": "",
                        "original_file_path": rel, "patch_path": "", "columns": {},
                        "config": {"materialized": "seed", "meta": {}},
                        "checksum": {"name": "sha256", "checksum": seed_sha},
                        "depends_on": {"nodes": []},
                    }

    yaml_props = {}
    pending_yaml_tests = []
    for root_rel in list(model_paths) + list(seed_paths):
        rdir = os.path.join(project_dir, root_rel)
        if not os.path.isdir(rdir):
            continue
        for d, _, fs in os.walk(rdir):
            for fn in sorted(fs):
                if not (fn.endswith(".yml") or fn.endswith(".yaml")):
                    continue
                full = os.path.join(d, fn)
                rel = os.path.relpath(full, project_dir).replace("\\", "/")
                with open(full, encoding="utf-8") as f:
                    ydoc = yaml.safe_load(f) or {}
                if not isinstance(ydoc, dict):
                    continue
                for sgrp in ydoc.get("sources") or []:
                    sname = sgrp.get("name")
                    for tbl in sgrp.get("tables") or []:
                        tname = tbl.get("name")
                        ident = tbl.get("identifier") or tname
                        suid = "source.%s.%s.%s" % (proj, sname, tname)
                        scols = {}
                        for c in tbl.get("columns") or []:
                            cn = str(c.get("name", ""))
                            scols[cn.lower()] = {"name": cn, "description": c.get("description") or "",
                                                 "data_type": c.get("data_type") or "", "config": c.get("config") or {}}
                            pending_yaml_tests.append((suid, ident, cn, (c.get("data_tests") or []) + (c.get("tests") or [])))
                        loaded = tbl.get("loaded_at_field") or dig(tbl, "config.loaded_at_field") or sgrp.get("loaded_at_field") or ""
                        info = {"unique_id": suid, "name": tname, "source_name": sname, "identifier": ident,
                                "schema": sgrp.get("schema") or "", "resource_type": "source",
                                "description": tbl.get("description") or sgrp.get("description") or "",
                                "loaded_at_field": loaded, "original_file_path": rel, "columns": scols}
                        sources[suid] = info
                        sources_map[(sname, tname)] = info
                for sec, rtype in (("models", "model"), ("seeds", "seed")):
                    for entry in ydoc.get(sec) or []:
                        ename = entry.get("name")
                        if not ename:
                            continue
                        uid = "%s.%s.%s" % (rtype, proj, ename)
                        ecols = {}
                        for c in entry.get("columns") or []:
                            cn = str(c.get("name", ""))
                            ecols[cn.lower()] = {"name": cn, "description": c.get("description") or "",
                                                 "data_type": c.get("data_type") or "", "config": c.get("config") or {}}
                            pending_yaml_tests.append((uid, ename, cn, (c.get("data_tests") or []) + (c.get("tests") or [])))
                        pending_yaml_tests.append((uid, ename, "", (entry.get("data_tests") or []) + (entry.get("tests") or [])))
                        yaml_props[uid] = {"description": entry.get("description") or "",
                                           "patch_path": "%s://%s" % (proj, rel),
                                           "columns": ecols, "config": entry.get("config") or {}}
                for ex in ydoc.get("exposures") or []:
                    exname = ex.get("name")
                    if exname:
                        exuid = "exposure.%s.%s" % (proj, exname)
                        edeps = []
                        for raw_dep in ex.get("depends_on") or []:
                            _, ds_dep, _ = render_dbt_sql("{{ %s }}" % raw_dep, proj, set(seed_files), sources_map)
                            edeps.extend(x for x in ds_dep if x not in edeps)
                        exposures[exuid] = {"unique_id": exuid, "name": exname, "type": ex.get("type") or "dashboard",
                                            "description": ex.get("description") or "", "depends_on": {"nodes": edeps}}
                for ut in ydoc.get("unit_tests") or []:
                    utname = ut.get("name")
                    if utname:
                        utuid = "unit_test.%s.%s" % (proj, utname)
                        unit_tests[utuid] = {"unique_id": utuid, "name": utname, "model": ut.get("model") or ""}

    for suid, snode in list(nodes.items()):
        if suid in yaml_props:
            snode.update(yaml_props[suid])

    for mp in model_paths:
        mroot = os.path.join(project_dir, mp)
        if not os.path.isdir(mroot):
            continue
        for d, _, fs in os.walk(mroot):
            for fn in sorted(fs):
                if not fn.endswith(".sql"):
                    continue
                mname = fn[:-4]
                full = os.path.join(d, fn)
                rel = os.path.relpath(full, project_dir).replace("\\", "/")
                with open(full, encoding="utf-8") as fsql:
                    raw_sql = fsql.read()
                comp_sql, deps, scfg = render_dbt_sql(raw_sql, proj, set(seed_files), sources_map)
                uid = "model.%s.%s" % (proj, mname)
                yp = yaml_props.get(uid) or {}
                mcfg = {"materialized": scfg.get("materialized") or "table", "meta": {}}
                if isinstance(yp.get("config"), dict):
                    mcfg.update(yp["config"])
                nodes[uid] = {
                    "unique_id": uid, "name": mname, "resource_type": "model",
                    "description": yp.get("description") or "",
                    "original_file_path": rel, "patch_path": yp.get("patch_path") or "",
                    "columns": yp.get("columns") or {}, "config": mcfg,
                    "raw_code": raw_sql, "compiled_code": comp_sql,
                    "checksum": {"name": "sha256", "checksum": hashlib.sha256(raw_sql.encode("utf-8")).hexdigest()},
                    "depends_on": {"nodes": deps},
                }

    for attached_uid, rel_name, col_name, items in pending_yaml_tests:
        _extract_yaml_tests(proj, attached_uid, rel_name, col_name, items, sources_map, set(seed_files), nodes)

    for tp in test_paths:
        troot = os.path.join(project_dir, tp)
        if not os.path.isdir(troot):
            continue
        for d, _, fs in os.walk(troot):
            for fn in sorted(fs):
                if not fn.endswith(".sql"):
                    continue
                tname = fn[:-4]
                full = os.path.join(d, fn)
                rel = os.path.relpath(full, project_dir).replace("\\", "/")
                with open(full, encoding="utf-8") as fsql:
                    raw_sql = fsql.read()
                comp_sql, deps, scfg = render_dbt_sql(raw_sql, proj, set(seed_files), sources_map)
                tuid = "test.%s.%s" % (proj, tname)
                nodes[tuid] = {
                    "unique_id": tuid, "name": tname, "resource_type": "test",
                    "attached_node": deps[0] if deps else "",
                    "column_name": "",
                    "original_file_path": rel, "patch_path": "",
                    "raw_code": raw_sql, "compiled_code": comp_sql,
                    "config": {"severity": scfg.get("severity") or "ERROR", "materialized": "test",
                               "meta": scfg.get("meta") or {}},
                    "checksum": {"name": "sha256", "checksum": hashlib.sha256(raw_sql.encode("utf-8")).hexdigest()},
                    "depends_on": {"nodes": deps},
                }

    return {
        "metadata": {"dbt_version": "2.0.0-derpy-duckdb", "generated_at": "2026-12-13T05:50:00Z", "project_name": proj},
        "nodes": nodes, "sources": sources, "exposures": exposures, "unit_tests": unit_tests,
    }


def _generic_test_sql(tnode, manifest):
    meta = tnode.get("test_metadata") or {}
    tname, kw = meta.get("name"), meta.get("kwargs") or {}
    rel = tnode.get("relation_name")
    if not rel:
        att = manifest["nodes"].get(tnode.get("attached_node")) or manifest["sources"].get(tnode.get("attached_node")) or {}
        rel = att.get("identifier") or att.get("name")
    col = tnode.get("column_name")
    if tname == "not_null":
        return 'SELECT * FROM "%s" WHERE "%s" IS NULL' % (rel, col)
    if tname == "unique":
        return 'SELECT "%s", COUNT(*) AS n FROM "%s" WHERE "%s" IS NOT NULL GROUP BY "%s" HAVING COUNT(*) > 1' % (col, rel, col, col)
    if tname == "accepted_values":
        vals = ", ".join("'%s'" % str(v).replace("'", "''") for v in (kw.get("values") or []))
        return 'SELECT * FROM "%s" WHERE "%s" NOT IN (%s)' % (rel, col, vals or "''")
    if tname == "relationships":
        to_raw = str(kw.get("to") or "")
        m_ref = re.search(r"ref\(\s*['\"]([^'\"]+)['\"]\s*\)", to_raw)
        m_src = re.search(r"source\(\s*['\"]([^'\"]+)['\"]\s*,\s*['\"]([^'\"]+)['\"]\s*\)", to_raw)
        if m_ref:
            tgt = m_ref.group(1)
        elif m_src:
            sinfo = next((s for s in manifest["sources"].values()
                          if s["source_name"] == m_src.group(1) and s["name"] == m_src.group(2)), None)
            tgt = (sinfo or {}).get("identifier") or m_src.group(2)
        else:
            tgt = to_raw.strip("'\"")
        fld = kw.get("field") or col
        return ('SELECT a."%s" FROM "%s" a LEFT JOIN "%s" b ON a."%s" = b."%s" '
                'WHERE a."%s" IS NOT NULL AND b."%s" IS NULL') % (col, rel, tgt, col, fld, col, fld)
    if tname in ("dbt_utils.expression_is_true", "expression_is_true"):
        return 'SELECT * FROM "%s" WHERE NOT (%s)' % (rel, kw.get("expression") or "TRUE")
    raise Refused("unsupported generic test %r on %s.%s" % (tname, rel, col))


def duckdb_build(project_dir, db_path=None, keep_conn=False, write_target=True):
    """Execute seeds, models (in topological order) and all generic & singular tests in real DuckDB, writing
    target/manifest.json, target/catalog.json and target/run_results.json when write_target=True."""
    import duckdb
    man = parse_project(project_dir)
    con = duckdb.connect(db_path or ":memory:")
    csv_index = {}
    for d, _, fs in os.walk(project_dir):
        if os.path.basename(d) in ("target", "logs"):
            continue
        for fn in fs:
            if fn.endswith(".csv") and fn != "UPSTREAM.csv":
                csv_index.setdefault(fn[:-4], os.path.join(d, fn))

    loaded_tables = set()
    for uid, n in sorted(man["nodes"].items()):
        if n["resource_type"] == "seed":
            cpath = os.path.join(project_dir, n["original_file_path"]).replace("\\", "/")
            con.execute('CREATE OR REPLACE TABLE "%s" AS SELECT * FROM read_csv(\'%s\', delim=\',\', header=true, nullstr=\'\', auto_detect=true)'
                        % (n["name"], cpath))
            loaded_tables.add(n["name"])
    for suid, s in sorted(man["sources"].items()):
        ident = s["identifier"]
        if ident not in loaded_tables and ident in csv_index:
            cpath = csv_index[ident].replace("\\", "/")
            con.execute('CREATE OR REPLACE TABLE "%s" AS SELECT * FROM read_csv(\'%s\', delim=\',\', header=true, nullstr=\'\', auto_detect=true)'
                        % (ident, cpath))
            loaded_tables.add(ident)

    models = {u: n for u, n in man["nodes"].items() if n["resource_type"] == "model"}
    order, visited, temp = [], set(), set()

    def _visit(u):
        if u in visited or u not in models:
            return
        if u in temp:
            raise Refused("dependency cycle involving %s" % u)
        temp.add(u)
        for dep in models[u]["depends_on"]["nodes"]:
            _visit(dep)
        temp.remove(u)
        visited.add(u)
        order.append(u)

    for u in sorted(models):
        _visit(u)

    results, cat_nodes = [], {}
    for u in order:
        n = models[u]
        mat = "VIEW" if (n.get("config") or {}).get("materialized") == "view" else "TABLE"
        con.execute('CREATE OR REPLACE %s "%s" AS %s' % (mat, n["name"], n["compiled_code"]))
        results.append({"unique_id": u, "status": "success", "failures": None})
        cols_meta = {}
        for idx, row in enumerate(con.execute('DESCRIBE "%s"' % n["name"]).fetchall()):
            cols_meta[row[0]] = {"name": row[0], "type": row[1], "index": idx + 1}
        cat_nodes[u] = {"metadata": {"type": "VIEW" if mat == "VIEW" else "BASE TABLE", "name": n["name"]},
                        "columns": cols_meta}

    for u, n in sorted(man["nodes"].items()):
        if n["resource_type"] != "test":
            continue
        tsql = _generic_test_sql(n, man) if n.get("test_metadata") else n["compiled_code"]
        cnt = con.execute("SELECT COUNT(*) FROM (%s) _derpy_test_q" % tsql).fetchone()[0]
        sev = str(dig(n, "config.severity") or "error").lower()
        status = "pass" if cnt == 0 else ("warn" if sev == "warn" else "fail")
        results.append({"unique_id": u, "status": status, "failures": int(cnt)})

    cat = {"metadata": man["metadata"], "nodes": cat_nodes}
    rres = {"metadata": man["metadata"], "results": results}
    if write_target:
        tdir = os.path.join(project_dir, "target")
        os.makedirs(tdir, exist_ok=True)
        with open(os.path.join(tdir, "manifest.json"), "w", encoding="utf-8") as f:
            json.dump(man, f, indent=1)
        with open(os.path.join(tdir, "catalog.json"), "w", encoding="utf-8") as f:
            json.dump(cat, f, indent=1)
        with open(os.path.join(tdir, "run_results.json"), "w", encoding="utf-8") as f:
            json.dump(rres, f, indent=1)
    if keep_conn:
        return man, cat, rres, con
    con.close()
    return man, cat, rres


def infer_project(project_dir):
    """Apply declarative rows/infer_rules.csv to a real dbt project + DuckDB profile to infer grain, foreign-key,
    NULL-status, unit-scale, non-negative, temporal, return-state, pivot-reconciliation, YAML-drift, and U9 Fanout
    Firewall checks & documented assumptions."""
    man, cat, _rres, con = duckdb_build(project_dir, keep_conn=True, write_target=False)
    rules = {r["id"]: r for r in rows("infer_rules.csv")}
    models = {u: n for u, n in sorted(man["nodes"].items()) if n["resource_type"] == "model"}

    existing_tests = {}
    for n in man["nodes"].values():
        if n["resource_type"] == "test" and n.get("test_metadata") and n.get("attached_node"):
            key = (n["attached_node"], (n.get("column_name") or "").lower())
            existing_tests.setdefault(key, {})[n["test_metadata"]["name"]] = n["test_metadata"].get("kwargs") or {}

    profiles, pks = {}, {}
    for u, n in models.items():
        mname = n["name"]
        rcnt = con.execute('SELECT COUNT(*) FROM "%s"' % mname).fetchone()[0]
        cmeta = (cat["nodes"].get(u) or {}).get("columns") or {}
        cprof = {}
        for cname, ci in cmeta.items():
            cl = cname.lower()
            wtype = ci["type"].upper()
            nnull, ndist = con.execute('SELECT COUNT(*) FILTER (WHERE "%s" IS NULL), COUNT(DISTINCT "%s") FROM "%s"'
                                       % (cname, cname, mname)).fetchone()
            is_num = any(k in wtype for k in ("INT", "DEC", "NUM", "DOUBLE", "FLOAT", "REAL", "HUGEINT"))
            is_date = any(k in wtype for k in ("DATE", "TIME"))
            mn = mx = sm = None
            if is_num or is_date:
                mn, mx = con.execute('SELECT MIN("%s"), MAX("%s") FROM "%s"' % (cname, cname, mname)).fetchone()
            if is_num:
                sm = con.execute('SELECT COALESCE(SUM(CAST("%s" AS DOUBLE)), 0.0) FROM "%s"' % (cname, mname)).fetchone()[0]
            cprof[cl] = {"name": cname, "type": wtype, "rows": rcnt, "nulls": nnull, "distinct": ndist,
                         "is_num": is_num, "is_date": is_date, "min": mn, "max": mx, "sum": sm}
            stem = re.sub(r"^stg_", "", mname).rstrip("s")
            if rcnt > 0 and nnull == 0 and ndist == rcnt and cl in (stem + "_id", mname + "_id", "id"):
                pks.setdefault(cl, []).append((1 if mname.startswith("stg_") else 2, mname, u, cname))
        profiles[u] = cprof

    assumptions, checks, enrich, sql_tests = [], [], [], {}
    a_seq, c_seq = 0, 0

    def _add_check(kind, u, col, test_spec, rule_id, sev, why, sql_body=None):
        nonlocal c_seq
        c_seq += 1
        cid = "DC%02d" % c_seq
        checks.append({"id": cid, "kind": kind, "node": u, "column": col, "test": test_spec, "requirement": rule_id,
                       "severity": sev, "on_theirs": "pass", "on_proposal": "pass", "break_seed": "", "break_row": "",
                       "why": why})
        if sql_body is not None:
            sql_tests[test_spec] = sql_body
        return cid

    def _add_assumption(u, col, stmt, found_in, verdict, cid=""):
        nonlocal a_seq
        a_seq += 1
        aid = "DA%02d" % a_seq
        assumptions.append({"id": aid, "node": u, "column": col, "statement": stmt, "found_in": found_in,
                            "origin": "inferred", "against": "", "verdict": verdict, "check": cid})
        return aid

    for u, n in models.items():
        mname, cprof = n["name"], profiles[u]
        rel_ref = "{{ ref('%s') }}" % mname
        sql_low = (n.get("compiled_code") or "").lower()
        raw_low = (n.get("raw_code") or "").lower()
        col_assumps = {}

        # IR11: YAML-to-SQL schema drift detection
        if "IR11" in rules:
            actual_set = set(cprof.keys())
            for ycol in sorted(n.get("columns") or {}):
                if ycol not in actual_set:
                    stmt = rules["IR11"]["assumption_template"].format(
                        model=mname, col=ycol, actual_cols=", ".join(sorted(actual_set)))
                    _add_assumption(u, ycol, stmt, n.get("patch_path") or n["original_file_path"], "conflicts")

        # IR01, IR02, IR03, IR05, IR06 across profiled columns
        for cl, cp in sorted(cprof.items()):
            have = existing_tests.get((u, cl), {})
            # IR01: grain PK
            if "IR01" in rules and cp["rows"] > 0 and cp["nulls"] == 0 and cp["distinct"] == cp["rows"]:
                stem = re.sub(r"^stg_", "", mname).rstrip("s")
                if cl in (stem + "_id", mname + "_id", "id"):
                    cids = []
                    if "unique" not in have:
                        cids.append(_add_check("generic", u, cl, "unique", "IR01", rules["IR01"]["severity"], "grain uniqueness"))
                    if "not_null" not in have:
                        cids.append(_add_check("generic", u, cl, "not_null", "IR01", rules["IR01"]["severity"], "grain non-null"))
                    if cids:
                        aid = _add_assumption(u, cl, rules["IR01"]["assumption_template"].format(
                            model=mname, col=cl, distinct_count=cp["distinct"]), n["original_file_path"], "agrees", "|".join(cids))
                        col_assumps.setdefault(cl, []).append(aid)

            # IR02: accepted_values without not_null
            if "IR02" in rules and "accepted_values" in have and "not_null" not in have and cp["nulls"] == 0:
                r02 = rules["IR02"]
                stmt = r02["assumption_template"].format(model=mname, col=cl)
                cid = _add_check("generic", u, cl, "not_null", "IR02", r02["severity"], stmt)
                aid = _add_assumption(u, cl, stmt, n.get("patch_path") or n["original_file_path"], "agrees", cid)
                col_assumps.setdefault(cl, []).append(aid)

            # IR03: foreign key relationships
            if "IR03" in rules and re.search(rules["IR03"]["match_col"], cl) and "relationships" not in have and cl in pks:
                cands = [cand for cand in sorted(pks[cl]) if cand[1] != mname]
                for _prio, tgt_model, _tuid, tgt_col in cands:
                    miss = con.execute('SELECT COUNT(*) FROM "%s" a LEFT JOIN "%s" b ON a."%s" = b."%s" '
                                       'WHERE a."%s" IS NOT NULL AND b."%s" IS NULL'
                                       % (mname, tgt_model, cp["name"], tgt_col, cp["name"], tgt_col)).fetchone()[0]
                    if miss == 0 and (cp["rows"] - cp["nulls"]) > 0:
                        r03 = rules["IR03"]
                        stmt = r03["assumption_template"].format(model=mname, col=cl, target_model=tgt_model, target_col=tgt_col.lower())
                        cid = _add_check("generic", u, cl, "relationships: %s.%s" % (tgt_model, tgt_col.lower()),
                                         "IR03", r03["severity"], stmt)
                        if "not_null" not in have and cp["nulls"] == 0:
                            _add_check("generic", u, cl, "not_null", "IR03", r03["severity"], "FK non-null")
                        aid = _add_assumption(u, cl, stmt, n["original_file_path"], "agrees", cid)
                        col_assumps.setdefault(cl, []).append(aid)
                        break

            # IR05: non-negative measure
            if "IR05" in rules and cp["is_num"] and not cl.endswith("_id") and cl != "id":
                if re.search(rules["IR05"]["match_col"], cl) and cp["min"] is not None and float(cp["min"]) >= 0:
                    r05 = rules["IR05"]
                    tname = "non_negative_%s_%s" % (mname, cl)
                    stmt = r05["assumption_template"].format(model=mname, col=cl, min_val=cp["min"])
                    sbody = r05["test_spec"].format(rel=rel_ref, col=cp["name"])
                    cid = _add_check("singular", u, cl, tname, "IR05", r05["severity"], stmt, sbody)
                    aid = _add_assumption(u, cl, stmt, n["original_file_path"], "agrees", cid)
                    col_assumps.setdefault(cl, []).append(aid)

            # IR06: temporal bounds
            if "IR06" in rules and cp["is_date"] and re.search(rules["IR06"]["match_col"], cl) and cp["min"] is not None:
                bad_dt = con.execute('SELECT COUNT(*) FROM "%s" WHERE "%s" > CURRENT_DATE OR "%s" < DATE \'1970-01-01\''
                                     % (mname, cp["name"], cp["name"])).fetchone()[0]
                if bad_dt == 0:
                    r06 = rules["IR06"]
                    null_clause = ('"%s" IS NULL OR ' % cp["name"]) if cp["nulls"] == 0 else ""
                    null_note = " (non-null)" if cp["nulls"] == 0 else " (nullable when no events exist)"
                    tname = "temporal_bounds_%s_%s" % (mname, cl)
                    stmt = r06["assumption_template"].format(model=mname, col=cl, null_note=null_note)
                    sbody = r06["test_spec"].format(rel=rel_ref, col='"%s"' % cp["name"], null_clause=null_clause)
                    cid = _add_check("singular", u, cl, tname, "IR06", r06["severity"], stmt, sbody)
                    aid = _add_assumption(u, cl, stmt, n["original_file_path"], "agrees", cid)
                    col_assumps.setdefault(cl, []).append(aid)

        # IR04: cents / 100 unit-scale check
        if "IR04" in rules:
            r04 = rules["IR04"]
            for m in re.finditer(r04["match_sql"], raw_low):
                alias = (m.group(1) or m.group(3) or "").lower()
                if alias in cprof and cprof[alias]["is_num"]:
                    bad_c = con.execute('SELECT COUNT(*) FROM "%s" WHERE "%s" IS NOT NULL '
                                        'AND ABS(ROUND("%s" * 100, 6) - ROUND("%s" * 100, 0)) > 1e-6'
                                        % (mname, alias, alias, alias)).fetchone()[0]
                    if bad_c == 0:
                        tname = "cents_scale_%s_%s" % (mname, alias)
                        stmt = r04["assumption_template"].format(model=mname, col=alias)
                        sbody = r04["test_spec"].format(rel=rel_ref, col=alias)
                        cid = _add_check("singular", u, alias, tname, "IR04", r04["severity"], stmt, sbody)
                        aid = _add_assumption(u, alias, stmt, n["original_file_path"], "agrees", cid)
                        col_assumps.setdefault(alias, []).append(aid)

        # IR07: min/max temporal ordering pair
        if "IR07" in rules:
            r07 = rules["IR07"]
            for m in re.finditer(r07["match_sql"], sql_low):
                c1, c2 = m.group(2).lower(), m.group(3).lower()
                if c1 in cprof and c2 in cprof:
                    tname = "temporal_order_%s_%s_%s" % (mname, c1, c2)
                    stmt = r07["assumption_template"].format(model=mname, first_col=c1, last_col=c2)
                    sbody = r07["test_spec"].format(rel=rel_ref, first_col=c1, last_col=c2)
                    cid = _add_check("singular", u, c1, tname, "IR07", r07["severity"], stmt, sbody)
                    aid = _add_assumption(u, c1, stmt, n["original_file_path"], "agrees", cid)
                    col_assumps.setdefault(c1, []).append(aid)

        # IR08: returned / return_pending state requires positive original amount
        if "IR08" in rules and "status" in cprof:
            amt_cols = [c for c in ("amount", "order_total", "total_amount") if c in cprof and cprof[c]["is_num"]]
            if amt_cols:
                acol = amt_cols[0]
                ret_cnt, bad_ret = con.execute(
                    'SELECT COUNT(*) FILTER (WHERE status IN (\'returned\', \'return_pending\')), '
                    'COUNT(*) FILTER (WHERE status IN (\'returned\', \'return_pending\') AND COALESCE("%s", 0) <= 0) '
                    'FROM "%s"' % (acol, mname)).fetchone()
                if ret_cnt > 0 and bad_ret == 0:
                    r08 = rules["IR08"]
                    tname = "return_state_%s_%s" % (mname, acol)
                    stmt = r08["assumption_template"].format(model=mname, amount_col=acol)
                    sbody = r08["test_spec"].format(rel=rel_ref, amount_col=acol)
                    cid = _add_check("singular", u, acol, tname, "IR08", r08["severity"], stmt, sbody)
                    aid = _add_assumption(u, acol, stmt, n["original_file_path"], "agrees", cid)
                    col_assumps.setdefault(acol, []).append(aid)

        # IR09: pivoted CASE WHEN category columns sum to total column
        if "IR09" in rules:
            r09 = rules["IR09"]
            piv = re.findall(r09["match_sql"], sql_low)
            if len(piv) >= 2:
                comp_cols = [alias for _, alias in piv if alias in cprof]
                tot_cands = [c for c in ("amount", "total_amount", "order_total") if c in cprof and c not in comp_cols]
                if len(comp_cols) >= 2 and tot_cands:
                    tcol = tot_cands[0]
                    csum = " + ".join("COALESCE(%s, 0)" % c for c in comp_cols)
                    bad_p = con.execute('SELECT COUNT(*) FROM "%s" WHERE ABS((%s) - COALESCE(%s, 0)) > 0.01'
                                        % (mname, csum, tcol)).fetchone()[0]
                    if bad_p == 0:
                        tname = "pivot_reconcile_%s_%s" % (mname, tcol)
                        stmt = r09["assumption_template"].format(
                            model=mname, components_label=" + ".join(comp_cols), total_col=tcol)
                        sbody = r09["test_spec"].format(rel=rel_ref, component_sum=csum, total_col=tcol)
                        cid = _add_check("singular", u, tcol, tname, "IR09", r09["severity"], stmt, sbody)
                        aid = _add_assumption(u, tcol, stmt, n["original_file_path"], "agrees", cid)
                        col_assumps.setdefault(tcol, []).append(aid)

        # IR10 (U9 Unconventional Fork): Fanout Firewall Check across multi-table JOIN models!
        deps = n["depends_on"]["nodes"]
        if "IR10" in rules and len(deps) >= 2 and re.search(rules["IR10"]["match_sql"], sql_low):
            r10 = rules["IR10"]
            for cl, cp in sorted(cprof.items()):
                if not cp["is_num"] or cl.endswith("_id") or cl == "id" or not cp["sum"] or cp["sum"] <= 0:
                    continue
                if not re.search(r"(amount|total|price|cost|value|number_of_|count_)", cl):
                    continue
                matched_up = None
                for duid in deps:
                    if duid in models:
                        up_name = models[duid]["name"]
                        up_ref = "{{ ref('%s') }}" % up_name
                        for ucl, ucp in sorted(profiles[duid].items()):
                            if ucp["is_num"] and not ucl.endswith("_id") and ucl != "id" and ucp["sum"] and abs(cp["sum"] - ucp["sum"]) <= 1e-4:
                                matched_up = (up_name, up_ref, ucp["name"])
                                break
                        if not matched_up and ("count" in cl or "number_of_" in cl) and abs(cp["sum"] - con.execute('SELECT COUNT(*) FROM "%s"' % up_name).fetchone()[0]) <= 1e-4:
                            matched_up = (up_name, up_ref, "1")
                    elif duid in man["sources"]:
                        sinfo = man["sources"][duid]
                        up_name = sinfo["identifier"]
                        up_ref = "{{ source('%s', '%s') }}" % (sinfo["source_name"], sinfo["name"])
                    if matched_up:
                        break
                if matched_up:
                    up_name, up_ref, up_expr = matched_up
                    tname = "fanout_firewall_%s_%s" % (mname, cl)
                    stmt = r10["assumption_template"].format(model=mname, col=cl, up_expr=up_expr, up_model=up_name)
                    sbody = r10["test_spec"].format(rel=rel_ref, col=cp["name"], up_rel=up_ref, up_expr=up_expr)
                    cid = _add_check("singular", u, cl, tname, "IR10", r10["severity"], stmt, sbody)
                    aid = _add_assumption(u, cl, stmt, n["original_file_path"], "agrees", cid)
                    col_assumps.setdefault(cl, []).append(aid)

        # Enrich undocumented columns that received inferred assumptions, plus attach meta.derpy.assumptions
        ydoc_cols = n.get("columns") or {}
        for cl, aids in sorted(col_assumps.items()):
            enrich.append({"node": u, "column": cl, "field": "meta.derpy.assumptions", "value": "|".join(aids),
                           "origin": "inferred", "status": "approved", "basis": "|".join(aids)})
            if not (ydoc_cols.get(cl) or {}).get("description"):
                summary = " ".join(a["statement"] for a in assumptions if a["id"] in aids)
                enrich.append({"node": u, "column": cl, "field": "description", "value": summary,
                               "origin": "inferred", "status": "approved", "basis": "|".join(aids)})

    con.close()
    return {"manifest": man, "assumptions": assumptions, "checks": checks, "enrich": enrich, "sql_tests": sql_tests}


def write_inferred(project_dir, out_dir):
    """Infer assumptions, generic tests, singular checks and Fanout Firewall checks from rows/infer_rules.csv + DuckDB,
    write them back beside a clean copy of PROJECT_DIR (never touching SQL), and persist the inferred row tables."""
    inf = infer_project(project_dir)
    rec = write(project_dir, out_dir, inf["manifest"], enrich_rows=inf["enrich"], check_rows=inf["checks"],
                proposal_rows=[], sql_tests=inf["sql_tests"])
    write_csv(os.path.join(out_dir, "DERPY-ASSUMPTIONS.csv"), inf["assumptions"])
    write_csv(os.path.join(out_dir, "DERPY-CHECKS.csv"), inf["checks"])
    return inf, rec


def main(argv):
    if len(argv) < 2 or argv[0] not in ("read", "write", "prove", "osi", "lineage", "infer", "build-duckdb"):
        print(__doc__)
        return 2
    try:
        if argv[0] == "infer":
            inf, rec = write_inferred(argv[1], argv[2])
            print("%d assumptions, %d checks (%d written actions) -> %s" % (
                len(inf["assumptions"]), len(inf["checks"]), len(rec), argv[2]))
            return 0
        if argv[0] == "build-duckdb":
            man, _cat, rres = duckdb_build(argv[1])
            fails = [r for r in rres["results"] if r["status"] in ("fail", "error")]
            print("%d nodes built/tested in DuckDB (%d failed)" % (len(rres["results"]), len(fails)))
            return 1 if fails else 0
        if argv[0] == "read":
            art = read_artifacts(argv[1])
            out = argv[2]
            os.makedirs(out, exist_ok=True)
            recs = to_rows(art)
            write_csv(os.path.join(out, "rows.csv"), recs)
            cov = coverage(art)
            write_csv(os.path.join(out, "coverage.csv"), cov)
            print("%d rows, %d model columns (%d described, %d tested)" % (
                len(recs), len(cov), sum(c["described"] == "yes" for c in cov), sum(bool(c["tests"]) for c in cov)))
            if "--store" in argv:
                at = (dig(art["manifest.json"], "metadata.generated_at") or "")[:19] + "Z"
                r = admit(argv[argv.index("--store") + 1], recs, at)
                print("store: %d admitted, %d held" % (r["admitted"], r["held"]))
        elif argv[0] == "write":
            project, out = argv[1], argv[2]
            code, _, log = dbt(project, "parse", db=os.path.join(project, "derpy_parse.duckdb"))
            if code:
                raise Refused("dbt parse failed on the team's project:\n" + log[-2000:])
            with open(os.path.join(project, "target", "manifest.json")) as f:
                man = json.load(f)
            rec = write(project, out, man)
            print("%d rows written beside %s; receipt %s" % (len(rec), project, os.path.join(out, "DERPY-RECEIPT.md")))
        elif argv[0] == "lineage":
            with open(argv[1]) as f:
                recs = lineage_rows(json.loads(l) for l in f if l.strip())
            write_csv(argv[2], recs)
            kinds = {}
            for r in recs:
                if r["attr"] == "kind":
                    kinds[r["value"]] = kinds.get(r["value"], 0) + 1
            print("%d rows; edges: %s" % (len(recs), ", ".join("%s %d" % kv for kv in sorted(kinds.items()))))
        elif argv[0] == "osi":
            with open(argv[1]) as f:
                doc, notes = osi_upgrade(json.load(f))
            with open(argv[2], "w") as f:
                json.dump(doc, f, indent=1)
            print("Ossie %s document: %d datasets, %d metrics%s" % (doc["version"], len(doc.get("datasets") or []),
                  len(doc.get("metrics") or []), "".join("\n  note: " + n for n in notes)))
        else:
            prove(argv[1], keep="--keep" in argv)
    except Refused as e:
        print("refused: %s" % e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
