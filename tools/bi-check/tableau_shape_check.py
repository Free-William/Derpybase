#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Check a .twb or .tds against what Tableau Desktop itself enforces on open, as far as the team has seen it.

Why this exists: Tableau's published XSD isn't the gate. Workbooks Desktop saved itself (2024.3, 2025.1) fail it, and
files that passed it were refused by Desktop 2026.2 and 2026.3 (Habitat 434, 441). The rules below come from those
refusals and from Desktop-saved files (Habitat 442, 444). This file is written separately from the exporter
(it never imports bi_roundtrip), so it's a second reader, not the writer checking itself.

Rules:
  R1  file-format version: version (and original-version, when present) is 18.1, never a product version like 26.3.
  R2  features: an object-model element written bare (object-graph, folders-common, table-description) needs its feature in the
      document-format-change-manifest; a flagged element '_.fcp.F.true...x' needs F declared too.
  R3  no elements newer than the file-format version asks for: explain-data, worksheet-number.
  R4  column names: in collection order, Desktop names each CSV column after its header, and a later duplicate
      becomes 'header (relation name)'. Every metadata record, <cols> map and relationship must use those names.
  R5  ownership: each column record's parent-name is its relation and its object-id is the object holding that
      relation (BEAST-Claude 444).
  R6  data: a textscan connection names a directory, and every relation's file is listed in a <columns> block.
  R7  worksheets: every column a sheet's calculations read is listed in its datasource-dependencies.
  R8  pairing: after the first (root) relation, the collection's relations come in the same order as the
      object-graph's objects. Desktop pairs them by position, not by object-id: out of order, each table shows
      another table's fields and its sheets fail (BEAST-Claude 447, five tables; a two-table file can't show it).

Run:  python tableau_shape_check.py FILE.twb|FILE.tds|FILE.twbx|FILE.tdsx [...]
A pass means "no known reason for Desktop to refuse it". It doesn't prove Desktop opens it: that's a native open.
"""
import sys
import zipfile
import xml.etree.ElementTree as ET

FLAGGED = {"object-graph": "ObjectModelEncapsulateLegacy", "folders-common": "SchemaViewerObjectModel",
           "table-description": "TableDescription"}   # 2026.2 still saves this one behind its flag


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("_plain()", "code/fork/tools/bi-check/tableau_shape_check")
def _plain(tag):
    return tag.split("...", 1)[1] if tag.startswith("_.fcp.") and ".true..." in tag else tag


def _find(el, tag):
    return [c for c in el if _plain(c.tag) == tag]


def _declared(root):
    out = set()
    for man in root.iter("document-format-change-manifest"):
        for f in man:
            out.add(_plain(f.tag) if f.tag.startswith("_.fcp.") else f.tag)
    return out


def check_root(root, label="file"):
    errs = []
    declared = _declared(root)
    # R1
    if root.tag == "workbook" or root.tag == "datasource":
        for attr in ("version", "original-version"):
            v = root.get(attr)
            if v is not None and v != "18.1":
                errs.append("R1 %s %s=%r: Desktop reads this as a schema version and applies the wrong rules" % (root.tag, attr, v))
    # R2, R3
    for el in root.iter():
        tag = el.tag
        if tag.startswith("_.fcp."):
            feat = tag[len("_.fcp."):].split(".", 1)[0]
            if ".true..." in tag and feat not in declared and _plain(tag) in FLAGGED:
                errs.append("R2 %s: feature %s isn't declared in the manifest" % (tag, feat))
        elif tag in FLAGGED and FLAGGED[tag] not in declared:
            errs.append("R2 <%s> written bare without %s in the manifest" % (tag, FLAGGED[tag]))
        if _plain(tag) in ("explain-data", "worksheet-number"):
            errs.append("R3 <%s>: not part of file format 18.1 as Desktop saves it" % _plain(tag))
    ds_cols = {}
    for ds in root.iter("datasource"):
        if ds.find("connection") is not None:
            ds_cols[ds.get("name")] = {c.get("name") for c in ds.findall("column")}
    for ws in root.iter("worksheet"):
        for dep in ws.iter("datasource-dependencies"):
            listed = {c.get("name") for c in dep.findall("column")}
            own = ds_cols.get(dep.get("datasource"), set())
            for c in dep.findall("column"):
                calc = c.find("calculation")
                for ref in __import__("re").findall(r"\[[^\]]+\]", calc.get("formula") or "") if calc is not None else []:
                    if ref not in listed and ref in own:
                        errs.append("R7 sheet %s: %s reads %s, which the sheet doesn't list" % (ws.get("name"), c.get("caption"), ref))
    for ds in root.iter("datasource"):
        conn = ds.find("connection")
        if conn is None:
            continue
        errs += ["%s: %s" % (ds.get("caption") or ds.get("name") or ds.get("formatted-name"), e) for e in _check_ds(ds, conn)]
    return errs


def _check_ds(ds, conn):
    errs = []
    coll = next((r for r in conn if r.tag == "relation" and r.get("type") == "collection"), None)
    rels = [r for r in coll if r.tag == "relation"] if coll is not None else [r for r in conn if r.tag == "relation"]
    textscan = any(c.get("class") == "textscan" for c in conn.iter("connection"))
    # R6
    if textscan:
        for c in conn.iter("connection"):
            if c.get("class") == "textscan" and not c.get("directory"):
                errs.append("R6 textscan connection has no directory")
    expect = {}       # (relation name, header) -> local name Desktop derives
    seen = set()
    for r in rels:
        if r.get("type") != "table":   # unions and custom SQL derive their own columns: they still take names first
            for rec in conn.iter("metadata-record"):
                pn = rec.find("parent-name")
                if rec.get("class") == "column" and pn is not None and pn.text == "[%s]" % r.get("name"):
                    seen.add((rec.find("remote-name").text or "").lower())
            continue
        cols = r.find("columns")
        if textscan and cols is None:
            errs.append("R6 relation %s has no <columns> list, so Desktop re-derives the columns itself" % r.get("name"))
            continue
        for c in (cols if cols is not None else []):
            h = c.get("name")
            local = h if h.lower() not in seen else "%s (%s)" % (h, r.get("name"))
            seen.add(h.lower())
            expect[(r.get("name"), h)] = local
    locals_ = set(expect.values()) | {(r.find("local-name").text or "").strip("[]") for r in conn.iter("metadata-record")
                                      if r.get("class") == "column" and r.find("local-name") is not None}
    # objects: relation name -> object id
    og = next((c for c in ds if _plain(c.tag) == "object-graph"), None)
    obj_of = {}
    if og is not None:
        for o in og.iter("object"):
            rel = o.find("properties/relation")
            if rel is not None:
                obj_of[rel.get("name")] = o.get("id")
    # R8: non-root relations in object order
    if og is not None and coll is not None:
        objs = [o.find("properties/relation").get("name") for o in og.iter("object") if o.find("properties/relation") is not None]
        names = [r.get("name") for r in rels]
        if len(names) == len(objs) and set(names) == set(objs) and names[1:] != [n for n in objs if n != names[0]]:
            errs.append("R8 relations after the root %s are in a different order from the objects %s: Desktop pairs them by position"
                        % (names[1:], [n for n in objs if n != names[0]]))
    # R4, R5 on metadata records
    for rec in conn.iter("metadata-record"):
        if rec.get("class") != "column":
            continue
        g = lambda t: (rec.find(t).text if rec.find(t) is not None else None)
        parent = (g("parent-name") or "").strip("[]")
        remote, local = g("remote-name"), (g("local-name") or "").strip("[]")
        want = expect.get((parent, remote))
        if want is None and any(rn == parent for rn, _h in expect):
            errs.append("R4 record %s.%s: not a column of its relation's <columns> list" % (parent, remote))
        elif want is not None and local != want:
            errs.append("R4 record %s.%s is named [%s]; Desktop will call it [%s]" % (parent, remote, local, want))
        oid = (g("object-id") or "").strip("[]")
        if oid and obj_of and parent in obj_of and obj_of[parent] != oid:
            errs.append("R5 record %s.%s: object-id [%s] isn't the object holding relation %s (%s)" % (parent, remote, oid, parent, obj_of.get(parent)))
    # R4 on the <cols> map
    for m in conn.iter("map"):
        k, v = m.get("key", "").strip("[]"), m.get("value", "")
        rel, _, col = v.partition("].[")
        want = expect.get((rel.strip("["), col.strip("]")))
        if want is not None and want != k:
            errs.append("R4 map [%s] -> %s: Desktop will call that column [%s]" % (k, v, want))
    # R4 on relationships
    if og is not None:
        for ex in og.iter("expression"):
            op = ex.get("op", "")
            if op.startswith("[") and locals_ and op.strip("[]") not in locals_:
                errs.append("R4 relationship names %s, which Desktop won't have" % op)
    return errs


def load(path):
    if path.endswith((".twbx", ".tdsx")):
        with zipfile.ZipFile(path) as z:
            inner = [n for n in z.namelist() if n.endswith((".twb", ".tds"))][0]
            return ET.fromstring(z.read(inner))
    return ET.parse(path).getroot()


def main(argv):
    bad = 0
    for p in argv:
        errs = check_root(load(p), p)
        print(("PASS " if not errs else "FAIL ") + p)
        for e in errs:
            print("    " + e)
        bad += bool(errs)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
