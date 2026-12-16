# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Shared helpers for the real-data example sets in data/examples/ (standard library only).

Each set is a folder:
  raw/          the fetched file, gzipped, exactly as published (MANIFEST.csv: url, fetched, sha256, licence)
  build.py      raw -> tables/ + semantic/, deterministic; refuses a raw file whose sha256 doesn't match
  tables/       tidy CSVs: one fact (or several) and its dimensions, keys stated
  semantic/     the semantic layer as rows: dictionary.csv, relationships.csv, measures.csv, hierarchies.csv
  holds.csv     values that failed a check, with the reason; held, never guessed (the table keeps a blank)
  README.md     what it is, where it came from, its licence, what it's good for
"""
import csv
import gzip
import hashlib
import io
import os

DICT_COLS = ["table", "field", "meaning", "type", "unit", "allowed", "role", "blank_meaning", "source_field"]
REL_COLS = ["from_table", "from_field", "to_table", "to_field", "cardinality", "meaning"]
MEASURE_COLS = ["name", "label", "table", "expr", "unit", "meaning"]
HIER_COLS = ["hierarchy", "level", "table", "field"]
HOLD_COLS = ["table", "key", "field", "value", "code", "reason"]
TYPES = ("text", "integer", "decimal", "date", "code", "boolean", "month")


def read_raw(path, sha256):
    data = gzip.open(path, "rb").read()
    got = hashlib.sha256(data).hexdigest()
    if got != sha256:
        raise SystemExit("%s: sha256 %s, expected %s; the raw file isn't the one this set was built from" % (path, got, sha256))
    return list(csv.DictReader(io.StringIO(data.decode("utf-8"))))


def fetch_raw(path, url, sha256):
    """For a raw file too big to commit (MANIFEST keep=fetch): download it once to its raw/ path, gzipped, pinned
    to a commit URL, and refuse it if the sha256 of the uncompressed bytes isn't the pinned one."""
    if not os.path.exists(path):
        import urllib.request
        data = urllib.request.urlopen(url, timeout=300).read()
        if hashlib.sha256(data).hexdigest() != sha256:
            raise SystemExit("%s: what came back isn't the pinned file (sha256 differs)" % url)
        with gzip.GzipFile(path, "wb", mtime=0) as f:
            f.write(data)
    return read_raw(path, sha256)


def write(path, cols, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(cols)
        for r in rows:
            w.writerow([r.get(c, "") for c in cols] if isinstance(r, dict) else r)


class Holds:
    def __init__(self):
        self.rows = []

    def hold(self, table, key, field, value, code, reason):
        self.rows.append({"table": table, "key": key, "field": field, "value": value, "code": code, "reason": reason})
        return ""
