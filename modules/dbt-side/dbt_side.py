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
import csv
import re
from datetime import datetime
from pathlib import Path, PureWindowsPath
import hashlib
import io
import json
import os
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
            with open(p, encoding="utf-8") as f:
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
            if not uid:
                continue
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
    with open(path, "w", newline="", encoding="utf-8") as f:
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

def yaml_rt():
    from ruamel.yaml import YAML   # MIT; round-trip mode keeps the team's comments, order and quoting
    y = YAML()
    y.preserve_quotes = True
    y.indent(mapping=2, sequence=4, offset=2)
    y.width = 4096
    return y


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
    from ruamel.yaml.comments import CommentedMap
    c = CommentedMap(name=cname)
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
    from ruamel.yaml.comments import CommentedMap as CM
    cur = target.setdefault("config", CM()).setdefault("meta", CM())   # dbt 1.10+: meta lives under config
    parts = field.split(".")[1:]
    for p in parts[:-1]:
        cur = cur.setdefault(p, CM())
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


def confined(root, rel):
    base = Path(root).resolve()
    win = PureWindowsPath(rel)
    target = (base / rel).resolve()
    if win.anchor or ".." in win.parts or base not in target.parents:
        raise Refused("expected a path inside the project")
    return str(target)


def identifier(name):
    if not re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_]*", name):
        raise Refused("expected an identifier")
    return name


def check_config(check_id, severity):
    identifier(check_id)
    if severity not in ("warn", "error"):
        raise Refused("unsupported severity")


def generic_test(spec, check_id, severity):
    name, _, arg = spec.partition(":")
    name, arg = name.strip(), arg.strip()
    check_config(check_id, severity)
    cfg = {"severity": severity, "meta": {"derpy_check": check_id}}
    if name == "not_null" or name == "unique":
        return {name: {"config": cfg}}
    if name == "accepted_values":
        if any(not v.strip() or "{" in v or "}" in v for v in arg.split("|")):
            raise Refused("expected nonempty literal values")
        return {name: {"arguments": {"values": arg.split("|")}, "config": cfg}}
    if name == "relationships":
        model, _, field = arg.partition(".")
        identifier(model)
        identifier(field)
        return {name: {"arguments": {"to": "ref('%s')" % model, "field": field}, "config": cfg}}
    raise Refused("check %s: generic test %r isn't one this module writes" % (check_id, name))


def write(project, out, manifest):
    """Copy PROJECT to OUT and write the approved rows back. Returns the receipt lines."""
    if os.path.exists(out):
        raise Refused("%s exists; write goes to a new folder so the team's project is never touched" % out)
    shutil.copytree(project, out, ignore=shutil.ignore_patterns("target", "logs", "dbt_packages", "*.duckdb", ".user.yml"))
    y = yaml_rt()
    nodes = manifest["nodes"]
    docs, receipt = {}, []

    def props(uid):
        n = nodes.get(uid)
        if n is None:
            raise Refused("%s is not in the project's manifest" % uid)
        rel = (n.get("patch_path") or "").split("://", 1)[-1]
        identifier(n["name"])
        if n.get("original_file_path"):
            confined(out, n["original_file_path"])
        if not rel:   # no properties entry yet: our own file beside the model, which nothing else describes
            rel = os.path.join(os.path.dirname(n["original_file_path"]), "_derpy_%s.yml" % n["name"])
        if rel not in docs:
            p = confined(out, rel)
            if os.path.exists(p):
                with open(p, encoding="utf-8") as f:
                    docs[rel] = y.load(f)
            else:
                docs[rel] = {"version": 2, "models": []}
        doc = docs[rel]
        kind = {"model": "models", "seed": "seeds", "snapshot": "snapshots"}[n["resource_type"]]
        entry = node_entry(doc, kind, n["name"])
        if entry is None:
            from ruamel.yaml.comments import CommentedMap
            entry = CommentedMap(name=n["name"])
            doc.setdefault(kind, []).append(entry)
        return rel, entry

    for r in rows("enrich.csv"):
        if r["status"] != "approved":
            receipt.append(("enrich", r["node"], r["column"], r["field"], "withheld: %s" % r["status"]))
            continue
        rel, entry = props(r["node"])
        target = column_entry(entry, r["column"].lower()) if r["column"] else entry
        set_field(target, r["field"], r["value"])
        receipt.append(("enrich", r["node"], r["column"], r["field"], "written to " + rel))

    tests_dir = os.path.join(out, "tests", "derpy")
    for c in rows("checks.csv"):
        if c["kind"] == "generic":
            rel, entry = props(c["node"])
            col = column_entry(entry, c["column"].lower())
            col.setdefault("data_tests", []).append(generic_test(c["test"], c["id"], c["severity"]))
            receipt.append(("check", c["node"], c["column"], c["id"], "generic test written to " + rel))
        else:
            identifier(c["test"])
            check_config(c["id"], c["severity"])
            os.makedirs(tests_dir, exist_ok=True)
            with open(os.path.join(ROWS, "tests", c["test"] + ".sql"), encoding="utf-8") as f:
                body = f.read()
            meta = json.dumps({"derpy_check": c["id"], "requirement": c["requirement"]})
            head = "{{ config(severity=%s, meta=%s) }}\n" % (json.dumps(c["severity"]), meta)
            with open(confined(out, os.path.join("tests", "derpy", c["test"] + ".sql")), "w", encoding="utf-8") as f:
                f.write(head + body)
            receipt.append(("check", c["node"], c["column"], c["id"], "singular test tests/derpy/%s.sql" % c["test"]))

    for rel, doc in docs.items():
        for kind in ("models", "seeds", "snapshots"):
            for e in doc.get(kind) or []:
                keep_gap_last(e)
        p = confined(out, rel)
        buf = io.StringIO()
        y.dump(doc, buf)
        with open(p, "w", encoding="utf-8") as f:
            f.write(buf.getvalue())

    pdir = os.path.join(out, "derpy_proposals")
    os.makedirs(pdir, exist_ok=True)
    for p in rows("proposals.csv"):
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
    def event_key(e):
        stamp = datetime.fromisoformat(e["eventTime"].replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            raise Refused("eventTime needs a time zone")
        rank = {"START": 0, "RUNNING": 1, "COMPLETE": 2, "FAIL": 2, "ABORT": 2}
        return stamp, rank.get(e.get("eventType"), -1), json.dumps(e, sort_keys=True)

    latest = {}
    for e in sorted(events, key=event_key, reverse=True):
        j = e["job"]["namespace"] + "/" + e["job"]["name"]
        run_id = dig(e, "run.runId")
        if j not in latest:
            latest[j] = dict(e)
        elif isinstance(run_id, str) and run_id.strip() and run_id == dig(latest[j], "run.runId"):
            # Newer attributes win in add(), while earlier events can supply missing facets.
            for side in ("inputs", "outputs"):
                latest[j][side] = (latest[j].get(side) or []) + (e.get(side) or [])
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
        if not isinstance(e, dict) or "dialects" not in e:
            return e
        ds = e["dialects"] or []
        for key in sorted(set(e) - {"dialects"}):
            notes.append("unmapped expression." + key)
        ansi = [d["expression"] for d in ds if d.get("dialect") == "ANSI_SQL"]
        other = [{"dialect": d["dialect"], "sql": d["expression"]} for d in ds if d.get("dialect") != "ANSI_SQL"]
        if len(ansi) > 1:
            raise Refused("multiple ANSI_SQL expressions")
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
    for key in sorted(set(doc) - {"semantic_model", "version"} - {m["from_path"] for m in moves if m["rule"] == "drop"}):
        notes.append("unmapped " + key)
    for key in sorted(set(sm) - {"name"} - {m["to_path"] for m in moves if m["rule"] == "copy"}):
        notes.append("unmapped semantic_model." + key)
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
        with open(rr, encoding="utf-8") as f:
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
        shutil.copyfile(confined(ROWS, p["file"]), confined(project, p["replaces"]))
        for dirpath, _, files in os.walk(os.path.join(project, "models")):
            for fn in files:
                if not fn.endswith(".yml"):
                    continue
                fp = confined(project, os.path.relpath(os.path.join(dirpath, fn), project))
                with open(fp, encoding="utf-8") as f:
                    doc = y.load(f)
                uts = (doc or {}).get("unit_tests") or []
                keep = [u for u in uts if u.get("name") != p["supersedes_unit_test"]]
                if len(keep) != len(uts):
                    model = p["node"].rsplit(".", 1)[-1]
                    keep.append({"name": "derpy_%s_policy" % p["id"].lower(), "model": model,
                                 "given": [{"input": "ref('%s')" % identifier(k.strip()), "rows": y.load(v)}
                                           for k, v in (part.split(":", 1) for part in p["unit_test_given"].split("; "))],
                                 "expect": {"rows": y.load(p["unit_test_expect"])}})
                    doc["unit_tests"] = keep
                    with open(fp, "w", encoding="utf-8") as f:
                        y.dump(doc, f)


def append_row(project, seed, row):
    p = confined(project, os.path.join("seeds", identifier(seed) + ".csv"))
    with open(p, newline="", encoding="utf-8") as f:
        head = next(csv.reader(f))
    with open(p, "a", newline="", encoding="utf-8") as f:
        csv.DictWriter(f, fieldnames=head, lineterminator="\n").writerow(row)


def scratch(src, tag):
    d = os.path.normpath(src) + ".scratch-" + identifier(tag)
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
    with open(os.path.join(out, "target", "manifest.json"), encoding="utf-8") as f:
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


def main(argv):
    if len(argv) < 2 or argv[0] not in ("read", "write", "prove", "osi", "lineage"):
        print(__doc__)
        return 2
    try:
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
            with open(os.path.join(project, "target", "manifest.json"), encoding="utf-8") as f:
                man = json.load(f)
            rec = write(project, out, man)
            print("%d rows written beside %s; receipt %s" % (len(rec), project, os.path.join(out, "DERPY-RECEIPT.md")))
        elif argv[0] == "lineage":
            with open(argv[1], encoding="utf-8") as f:
                recs = lineage_rows(json.loads(l) for l in f if l.strip())
            write_csv(argv[2], recs)
            kinds = {}
            for r in recs:
                if r["attr"] == "kind":
                    kinds[r["value"]] = kinds.get(r["value"], 0) + 1
            print("%d rows; edges: %s" % (len(recs), ", ".join("%s %d" % kv for kv in sorted(kinds.items()))))
        elif argv[0] == "osi":
            with open(argv[1], encoding="utf-8") as f:
                doc, notes = osi_upgrade(json.load(f))
            with open(argv[2], "w", encoding="utf-8") as f:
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
