# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Deliberate breaks (DRAFT): each one must make test_data_io fail. Run with DERPY_PG_URL set to include the
Postgres checks.   python mutate.py"""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
M = [
    # licences
    ("io_core.py", '"copyleft": ("protocol", "land-and-read"),', '"copyleft": ("import", "protocol", "land-and-read"),'),
    ("io_core.py", '"source-available": ("protocol", "land-and-read"),', '"source-available": ("vendor", "import", "protocol", "land-and-read"),'),
    ("io_core.py", 'return LICENSE_CLASS.get((spdx or "").strip(), "unknown")', 'return LICENSE_CLASS.get((spdx or "").strip(), "permissive")'),
    ("io_core.py", '        elif not license_ok(r["license"], r["use"]):', '        elif False:'),
    # readers
    ("readers.py", 'if len(set(names)) != len(names):', 'if False:'),
    ("readers.py", '        if None in r:', '        if False:'),
    ("readers.py", '        elif isinstance(v, list):\n            raise', '        elif False:\n            raise'),
    ("readers.py", '                raise IORefused("%s line %d: RECORD for %r before its SCHEMA', '                continue\n                raise IORefused("%s line %d: RECORD for %r before its SCHEMA'),
    ("readers.py", 'yield i + 1, json.loads(line, parse_float=decimal.Decimal)', 'yield i + 1, json.loads(line)'),
    ("readers.py", 'obj = json.loads(line, parse_float=decimal.Decimal)', 'obj = json.loads(line)'),
    ("readers.py", 'key = [p[0] if isinstance(p, list) else p for p in pk]', 'key = []'),
    ("io_core.py", 'if all(_INT.match(v) and not (len(v) > 1 and v.lstrip("-").startswith("0")) for v in vals):', 'if all(_INT.match(v) for v in vals):'),
    # plan, approve, load
    ("bring_in.py", '                    r.update(meaning=said, status="approved", origin="declared"', '                    r.update(meaning=said, status="approved", origin="inferred"'),
    ("bring_in.py", "    values = {c: r for c, r in mine.items() if r[\"role\"] == \"value\" and r[\"status\"] == \"approved\"}",
     "    values = {c: r for c, r in mine.items() if r[\"role\"] == \"value\"}"),
    ("bring_in.py", '    if pending_key and not keys:', '    if False:'),
    ("bring_in.py", '        bad = ioc.check_mapping_row(n) if status == "approved" else []', '        bad = []'),
    ("bring_in.py", '    if blank_keys:', '    if False:'),
    ("bring_in.py", '                elif term and term["type"] == ktype:\n                    # same name', '                elif False:\n                    # same name'),
    ("bring_in.py", '            if old and old["status"] in ("approved", "rejected")', '            if False and old and old["status"] in ("approved", "rejected")'),
    ("bring_in.py", '            if best != s.name and hit and hit * 2 >= len(ids):', '            if False:'),
    ("bring_in.py", '            if v and (have.get(attr) or "") != v:', '            if v:'),
    # send out
    ("send_out.py", '                if f not in flags:\n                    flags.append(f)', '                pass'),
    ("send_out.py", '    if approved_only:', '    if False:'),
    ("send_out.py", '        ok = ok and match is not False', '        ok = True'),
    ("send_out.py", "    if not schema or schema.lower() in (\"public\",", "    if not schema or schema.lower() in (\"nothing\","),
    ("send_out.py", '    psql(["-1", "-f", "-"], stdin=', '    psql(["-f", "-"], stdin='),
    ("send_out.py", "  IF have AND mark <> %(m)s THEN", "  IF false THEN"),
    ("send_out.py", "    IF bad IS NOT NULL THEN", "    IF false THEN"),
    ("dlt_bridge.py", "        if have and not ours:", "        if False:"),
    ("dlt_bridge.py", "    if not re.fullmatch(r\"[a-z_][a-z0-9_]{0,62}\", dataset) or dataset in RESERVED:", "    if False:"),
    ("dlt_bridge.py", '                        client.execute_sql("COMMENT ON COLUMN', '                        (lambda *a: None)("COMMENT ON COLUMN'),
    ("bring_in.py", "        if s.name in OWN_TABLES:", "        if False:"),
    ("readers.py", "                notes[str(cell.value)] = cell.comment.text", "                pass"),
    ("send_out.py", '                sql.append("COMMENT ON COLUMN %s.%s IS %s;" % (rel, _qi(c), _lit(m)))', '                pass'),
    ("send_out.py", '    ioc.write_json(p + "-metadata.json", meta)', '    pass'),
    ("send_out.py", 'fields = [pa.field(c, typ(c, it), metadata={"derpybase.meaning": t.meanings.get(c) or ""}) for c, it in t.columns]',
     'fields = [pa.field(c, typ(c, it)) for c, it in t.columns]'),
    ("send_out.py", '    for h in _open_holds(conn, as_of):\n        base.append(', '    for h in []:\n        base.append('),
    ("send_out.py", '        return [dict(zip(("entity", "attr", "value", "approval", "origin", "valid_from", "valid_to", "learned_at"), r))\n                for r in k.believed(conn, as_of)]',
     '        pass'),
    # code review fixes: exact decimals, names, kinds, keys, passwords, drift, licences at run time
    ("send_out.py", 'a["digest"] == b.get("digest") and', ''),
    ("send_out.py", "    if whole + scale > 38:", "    if False:"),
    ("send_out.py", "EXACT = decimal.Context(prec=100)", "EXACT = decimal.Context(prec=28)"),
    ("send_out.py", 'return f if decimal.Decimal(repr(f)) == v else format(v, "f")', "return f"),
    ("send_out.py", '"decimal": "DECIMAL_TEXT",', '"decimal": "NUMERIC",'),
    ("send_out.py", '    if bad:\n        raise ioc.IORefused("table names', '    if False:\n        raise ioc.IORefused("table names'),
    ("send_out.py", '        base = [r for r in base if r["entity"].split(":", 1)[0] in kinds]', '        pass'),
    ("send_out.py", 'if any(a.lower() in ("sslpassword", "sslkey", "sslcert")', 'if False and any(a.lower() in ("sslpassword", "sslkey", "sslcert")'),
    ("io_core.py", "super().__init__(redact(str(msg)))", "super().__init__(str(msg))"),
    ("bring_in.py", "    source = dbc.safe_url(source)", "    pass"),
    ("bring_in.py", '    if kind in RESERVED_KINDS or kind.startswith("derpy_"):', "    if False:"),
    ("bring_in.py", '    if not KIND.match(kind or ""):', "    if False:"),
    ("bring_in.py", '"|".join(str(p).replace("\\\\", "\\\\\\\\").replace("|", "\\\\|") for p in parts)', '"|".join(str(p) for p in parts)'),
    ("bring_in.py", '    if n:\n        blob += "#%d" % n', '    if False:\n        blob += "#%d" % n'),
    ("bring_in.py", 'if have.get("type") and r["type"] and have["type"] != r["type"]:', "if False:"),
    ("bring_in.py", "if old_dom and new_dom and not new_dom >= old_dom:", "if False:"),
    ("bring_in.py", 'kind, kind_note = ioc.snake(s.name), ""', 'kind, kind_note = s.name, ""'),
    ("readers.py", "    if not extra:\n        return cols", "    if True:\n        return cols"),
    ("readers.py", '"decimal" if (c.get("native") or "").upper() == "DECIMAL_TEXT" else c["datatype"]', 'c["datatype"]'),
    # exports that look like what came in
    ("send_out.py", "        attrs[kind].sort(key=lambda a: attr_at[a])", "        attrs[kind].sort()"),
    ("send_out.py", "for ident in sorted(idents, key=lambda i: (first_ent.get(\"%s:%s\" % (kind, i), far), i)):", "for ident in sorted(idents):"),
    ("send_out.py", "cols = (values + [(idc, \"string\")]) if keyless else ([(idc, \"string\")] + values)", "cols = [(idc, \"string\")] + values"),
    ("send_out.py", "idc = RECORD_ID if keyless else \"id\"", "idc = \"id\""),
    ("send_out.py", "stem = wide[0] if len(wide) == 1 else", "stem = \"export\" if len(wide) == 1 else"),
    ("dlt_bridge.py", "if written.get(name) != tuple(sorted(cols)):", "if name not in written:"),
    ("dlt_bridge.py", "    destination_allowed(dest)\n", ""),
    ("dlt_bridge.py", '    if not ioc.license_ok(rows[row_id]["license"], "import"):', "    if False:"),
    ("dlt_bridge.py", '                     **(dict(zip(("precision", "scale"), _shape([r.get(c) for r in t.rows]))) if it == "decimal" else {}),\n', ""),
    ("send_out.py", '            con.executemany("INSERT INTO _derpy_comments VALUES (?,?,?)",', '            (lambda *a: None)("",'),
    ("dlt_bridge.py", '                key = [c for c, spec in cols.items() if spec.get("primary_key")]', '                key = []'),
]


def main():
    env = dict(os.environ)
    caught = 0
    for f, old, new in M:
        path = os.path.join(HERE, f)
        src = open(path).read()
        assert src.count(old) == 1, (f, old[:80], src.count(old))
        shutil.copy(path, path + ".bak")
        open(path, "w").write(src.replace(old, new))
        try:
            r = subprocess.run([sys.executable, "-m", "unittest", "test_data_io"], cwd=HERE, capture_output=True, text=True, env=env)
        finally:
            shutil.move(path + ".bak", path)
        ok = r.returncode != 0
        caught += ok
        print("CAUGHT " if ok else "MISSED ", f, old.splitlines()[0][:80])
    print("%d of %d mutations caught" % (caught, len(M)))
    return 0 if caught == len(M) else 1


if __name__ == "__main__":
    sys.exit(main())
