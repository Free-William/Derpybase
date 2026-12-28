# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Read a folder of CSV rows with the types the folder itself declares. Standard library only.

A rows folder holds one CSV per table and a columns.csv (table, column, type, meaning) that says how to read every
column. The types are rows too (types.csv beside this file). A column missing from columns.csv, a column that the
CSV lacks, or a value its type refuses stops the load with the file, line and column named.
Use strict=True to also reject rows with missing or extra cells.

    from rowkit import Rows
    R = Rows("semantic-layer/campaign/rows")
    R.table("sessions")                 # [{"n": 1, "date": "2026-08-08", ...}, ...]
    R.tuples("links")                   # the same rows as tuples, in the CSV's column order
"""
import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def _types():
    with open(os.path.join(HERE, "types.csv"), encoding="utf-8", newline="") as f:
        return {r["type"] for r in csv.DictReader(f)}


TYPES = _types()


def _num(s):
    try:
        return int(s)
    except ValueError:
        return float(s)


def cast(value, typ):
    """One cell -> its value. Raises ValueError with the reason."""
    if typ == "text":
        return value
    if typ == "text?":
        return value if value != "" else None
    if typ in ("int", "int?"):
        if value == "" and typ == "int?":
            return None
        return int(value)
    if typ == "float":
        return float(value)
    if typ == "num|text":
        try:
            return _num(value)
        except ValueError:
            return value
    if typ == "list":
        return value.split("|") if value != "" else []
    if typ == "list|text":
        return [x for x in value.split("|") if x] if "|" in value else value
    if typ == "bool":
        v = value.strip().lower()
        if v in ("1", "true", "yes"):
            return True
        if v in ("", "0", "false", "no"):
            return False
        raise ValueError("not a yes/no value")
    raise ValueError("unknown type %r (see rowkit/types.csv)" % typ)


class Rows:
    def __init__(self, folder, *, strict=False):
        self.folder = folder
        self.strict = strict
        self.columns = {}
        with open(os.path.join(folder, "columns.csv"), encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            # DictReader keeps only the last value for a repeated header.
            header = reader.fieldnames or []
            for field in ("table", "column", "type"):
                if header.count(field) > 1:
                    raise ValueError(f"{folder}/columns.csv line 1: duplicate header {field!r}")
            for n, r in enumerate(reader, 2):
                if r["type"] not in TYPES:
                    raise ValueError("%s/columns.csv line %d: unknown type %r" % (folder, n, r["type"]))
                table, column, typ = r["table"], r["column"], r["type"]
                columns = self.columns.setdefault(table, {})
                if column in columns and columns[column] != typ:
                    raise ValueError(f"{folder}/columns.csv line {n}: conflicting types for "
                                     f"{table}.{column}: {columns[column]!r} and {typ!r}")
                columns[column] = typ
        self._cache = {}

    def table(self, name):
        if name in self._cache:
            return _rows_copy(self._cache[name])
        path = os.path.join(self.folder, name + ".csv")
        decl = self.columns.get(name)
        if decl is None:
            raise ValueError("%s: no columns declared for table %r in columns.csv" % (self.folder, name))
        with open(path, encoding="utf-8", newline="") as f:
            rd = csv.DictReader(f)
            head = rd.fieldnames or []
            if list(decl) != head:
                raise ValueError("%s: header %s does not match columns.csv %s" % (path, head, list(decl)))
            out = []
            for n, r in enumerate(rd, 2):
                if self.strict and (None in r or None in r.values()):
                    raise ValueError(f"{path} line {n}: wrong number of cells")
                row = {}
                for c in head:
                    try:
                        row[c] = cast(r[c] if r[c] is not None else "", decl[c])
                    except ValueError as e:
                        raise ValueError("%s line %d column %s: %r is not %s (%s)" % (path, n, c, r[c], decl[c], e))
                out.append(row)
        self._cache[name] = out
        return _rows_copy(out)

    def tuples(self, name):
        return [tuple(r.values()) for r in self.table(name)]


def _rows_copy(rows):
    """Copies of cached rows, list cells included, so a caller can't change the cache (audit3 AG-P2-2)."""
    return [{k: list(v) if isinstance(v, list) else v for k, v in r.items()} for r in rows]


# ------------------------------------------------------------------------------------------------ type maps
# Every translation between one system's types and another's (SQL databases, CSVW, OSI, Power BI, Tableau, the
# store's dictionary) is a row in typemaps.csv, and each map's systems, fallback and users are a row in
# typemap_index.csv. An empty from_type is the key for "no type given" as an empty string; a missing type (None)
# gets the map's fallback.
class TypeMap(dict):
    """A dict from one system's type to another's, plus the map's fallback for a type it doesn't list."""
    fallback = None


def _read(name):
    with open(os.path.join(HERE, name), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


_MAPS = None


def type_map(name):
    global _MAPS
    if _MAPS is None:
        idx = {r["map"]: r for r in _read("typemap_index.csv")}
        maps = {}
        for r in _read("typemaps.csv"):
            if r["map"] not in idx:
                raise ValueError("typemaps.csv: map %r has no row in typemap_index.csv" % r["map"])
            m = maps.setdefault(r["map"], TypeMap())
            m[r["from_type"]] = r["to_type"]
        for name_, r in idx.items():
            maps.setdefault(name_, TypeMap()).fallback = r["fallback"] or None
        _MAPS = maps  # Publish only after every row and fallback has loaded.
    if name not in _MAPS:
        raise KeyError("no type map %r in typemap_index.csv" % name)
    m = TypeMap(_MAPS[name])
    m.fallback = _MAPS[name].fallback
    return m
