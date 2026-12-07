# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""door: the one way a person's own rows change, shared by every pack that keeps a store in a folder.

A pack's script (the dossier, Paper Trail, ...) says what its commands mean; this file is the part they all need:
one save at a time, a batch appended and rebuilt through the gate in a scratch folder, and rows.csv replaced only if
the gate accepted the batch. Nothing here knows what any pack is about, and nothing here talks to a network."""
import csv
import datetime as dt
import os
import re
import shutil
import tempfile
import time

import rowapp

COLS = ["batch", "learned_at", "entity", "attr", "value", "source", "origin", "valid_from"]
ENTITY = re.compile(r"[a-z]+:[A-Za-z0-9_.:\- ]{1,160}")


def read(d):
    return rowapp.read_csv(os.path.join(d, "rows.csv"), required=False)


class Lock:
    """One save at a time per folder, across processes (Derpy Home and a terminal, or a double click)."""
    def __init__(self, d):
        self.path = os.path.join(d, ".saving")

    def __enter__(self):
        for _ in range(300):
            try:
                os.close(os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
                return self
            except FileExistsError:
                try:
                    if time.time() - os.path.getmtime(self.path) > 120:   # left by a save that died
                        os.remove(self.path)
                        continue
                except OSError:
                    pass
                time.sleep(0.1)
        raise ValueError("another save to this folder is still running; try again in a moment")

    def __exit__(self, *exc):
        try:
            os.remove(self.path)
        except OSError:
            pass


def save(pack, d, facts, source="typed by me", origin="supplied", friendly=str, what="store", now=None, limit=4000):
    """The one door. facts: (entity, attr, value) triples. Appends them as one batch, rebuilds, and returns
    (page, the holds this batch earned). A held row stays in rows.csv as a record; it never reached the store.
    The new store is built in a scratch folder first. Only if the gate accepts the batch (holds are fine, a refusal
    isn't) does rows.csv change, in one atomic replace; a crash at any point leaves the old file or the new one.
    now: the recorded time to stamp (YYYY-MM-DDTHH:MM), for a sample that must rebuild the same; default the clock."""
    facts = [(str(e), str(a), str(v)) for e, a, v in facts]
    bad = [f for f in facts if not ENTITY.fullmatch(f[0]) or not re.fullmatch(r"[a-z_]{1,40}", f[1]) or len(f[2]) > limit]
    if bad or not facts or len(facts) > 2000:
        raise ValueError("can't save: %s" % ("nothing to save" if not facts else "too many rows" if not bad
                                             else "not a row this %s understands: %r" % (what, bad[0][:2])))
    os.makedirs(d, exist_ok=True)
    with Lock(d):
        old = read(d)
        latest = max((r["learned_at"] for r in old), default="")
        now = max(now or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M"), latest.rstrip("Z"))
        batch = "%04d-%s" % (len({r["batch"] for r in old}) + 1, re.sub(r"[^a-z0-9]+", "-", source.lower()).strip("-"))
        scratch = tempfile.mkdtemp(prefix=".save-", dir=d)
        try:
            with open(os.path.join(scratch, "rows.csv"), "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(COLS)
                w.writerows([r[c] for c in COLS] for r in old)
                w.writerows([batch, now, e, a, v, source, origin, ""] for e, a, v in facts)
            if os.path.exists(os.path.join(d, "app.csv")):
                shutil.copy(os.path.join(d, "app.csv"), scratch)
            try:
                _, data = rowapp.build(pack, scratch)
            except rowapp.k.Refusal as e:
                raise ValueError("refused, nothing saved: " + "; ".join(friendly(x) for x in e.reasons))
            page = rowapp.write_page(pack, data, os.path.join(scratch, "out"))
            os.replace(os.path.join(scratch, "rows.csv"), os.path.join(d, "rows.csv"))   # the moment it's saved
            os.makedirs(os.path.join(d, "out"), exist_ok=True)
            for name in os.listdir(os.path.dirname(page)):
                os.replace(os.path.join(os.path.dirname(page), name), os.path.join(d, "out", name))
        finally:
            shutil.rmtree(scratch, ignore_errors=True)
    return os.path.join(d, "out", "app.html"), [h for h in data["holds"] if h["batch"] == batch]


def link_facts(frm, kind, to, why="typed by me"):
    """A link is rows too: from, kind, to, and the rule or person that made it."""
    return [("edge:%s:%s:%s" % (frm, kind, to), a, v) for a, v in (("from", frm), ("kind", kind), ("to", to), ("rule", "set by " + why))]


def facts_from_csv(path, why):
    """Rows of entity,attr,value from a file. A row whose attr is written `->kind` is a link from the entity to the
    value, so a person or an assistant writes one line for a link and the door spells out its four rows."""
    out = []
    for r in rowapp.read_csv(path):
        e, a = (r.get("entity") or "").strip(), (r.get("attr") or "").strip()
        if not e:
            continue
        out += link_facts(e, a[2:].strip(), r["value"].strip(), why) if a.startswith("->") else [(e, a, r["value"])]
    return out


def proposed(data, entity):
    """What is still only proposed about an entity: its values, and the links from it."""
    cur = [r for r in data["store"] if not r["superseded_at"] and r["approval"] == "proposed"]
    mine = {r["entity"] for r in cur if r["attr"] == "from" and r["value"] == entity}
    return [(r["entity"], r["attr"], r["value"]) for r in cur if r["entity"] == entity or r["entity"] in mine]
