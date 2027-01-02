#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""bring_in (DRAFT): data in, from whatever a team already has, through the kernel's one gate.

  python bring_in.py plan SOURCE OUT                 OUT/mapping.csv + OUT/review.md (nothing is loaded)
  python bring_in.py approve OUT/mapping.csv TARGET [--attr A] [--meaning M] [--type T] [--allowed a|b]
                     [--blank-meaning B] [--role R] [--by NAME]     TARGET = stream.column, stream, or "declared"
  python bring_in.py reject OUT/mapping.csv TARGET [--by NAME]
  python bring_in.py load SOURCE OUT/mapping.csv STORE [--learned-at T]    stage + admit; OUT/receipt-<stream>.json
  python bring_in.py view OUT/mapping.csv STREAM [--left-out | --all]      read the recorded delivery, no staging
  python bring_in.py promote OUT/mapping.csv STREAM.COLUMN STORE [approve options] [--field ROLE]
                                                  approve a left-out column and admit it from the recorded delivery

Virtual staging (spec C1 companion rule, accepted for merge 6; docs/11-notes-from-the-old-school.md section 3): every
load records the delivery it read in OUT/deliveries.csv (source, digest, columns, batch). Nothing unapproved is staged:
a left-out column stays in the delivery, where `view` reads it through the column metadata. `promote` turns "I need
that" into one approval: the column is approved, admitted from the recorded delivery (checked against its digest, so
a delivery that changed is refused rather than read), and, with --field, given its field: row in the semantic layer.

SOURCE is anything readers.open_source() reads: a CSV, JSON lines, Parquet, Arrow or Excel file, a folder of them, a
read-only database URL, a Singer tap's output (singer:file or singer:- for a pipe), an Airbyte source's output
(airbyte:file), or what a dlt pipeline landed (dlt_bridge.landing()).

The pipeline (spec 15.1); each check has a known-bad input in test_data_io.py:
  1. read     the source becomes streams          check: header, no nested records, Singer SCHEMA before RECORD
  2. plan     one mapping row per column          check: what the source declared is approved under P-SOURCE-DECLARED;
                                                  everything inferred starts proposed and is never loaded
  3. approve  a person (or an LLM a person runs)  check: the row a person approves is complete (role, type, meaning)
  4. load     approved columns become tall rows   check: every record has a key; the kernel's gate does the rest
              (entity, attr, value, source, origin, valid time) and go through stage() and admit(): types, domains,
              blanks, conflicts, one meaning per key. Holds are kept with their evidence, never dropped
"""
import argparse
import contextlib
import csv
import hashlib
import re
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import io_core as ioc  # noqa: E402
import readers  # noqa: E402

k = ioc.k
DECLARED = "approved under P-SOURCE-DECLARED (what the source's owners declared)"
OWN_TABLES = ("derpy_dictionary", "derpy_tall")
VALID_NAMES = {"valid_from": ("valid_from", "effective_from", "effective_date"), "valid_to": ("valid_to", "effective_to")}


# ------------------------------------------------------------------------------------------------ plan

def _propose_key(stream):
    name = ioc.snake(stream.name)
    for cand in ("id", name + "_id", name.rstrip("s") + "_id"):
        c = stream.col(cand)
        if c:
            vals = [r.get(cand) for r in stream.rows]
            if all(v not in (None, "") for v in vals) and len(set(vals)) == len(vals):
                return cand
    return None


def _store_kinds(conn):
    out = {}
    for (ent,) in conn.execute("SELECT DISTINCT entity FROM current WHERE entity NOT LIKE 'term:%' AND entity NOT LIKE 'edge:%'"):
        if ":" in ent:
            kd, ident = ent.split(":", 1)
            out.setdefault(kd, set()).add(ident)
    return out


def _ordered_key_items(items):
    """Order (column, row) key pairs by explicit key_order when set, preserving relative order otherwise."""
    return [(c, r) for _i, (c, r) in sorted(enumerate(items), key=lambda p: (
        0 if ioc.parse_key_order(p[1][1].get("key_order")) is not None else 1,
        ioc.parse_key_order(p[1][1].get("key_order")) or 0,
        p[0],
    ))]


def plan(streams, store=None, learned_at=ioc.NOW, previous=None):
    """Mapping rows for every column of every stream. A column the source declares with the store's own meaning lands
    on that key; a column that only shares a name gets its own key until a person merges them (C8). `previous` (an
    earlier mapping.csv, read) keeps every decision already made for a known feed: the next delivery needs no one."""
    previous = previous or {}
    known = ioc.dictionary(store) if store is not None else {}
    # a column name shared by several streams with one type lands on one key; with two types, each stream gets its own
    seen = {}
    for s in streams:
        for c in s.columns:
            seen.setdefault(ioc.snake(c["name"]), set()).add(ioc.KERNEL_TYPE[c["type"]])
    kinds = _store_kinds(store) if store is not None else {}
    rows = []
    for s in streams:
        prev_key_items = _ordered_key_items([(c, r) for (sn, c), r in previous.items()
                                             if sn == s.name and r["role"] in ("key", "entity_id")])
        prev_decided = any(sn == s.name and r["status"] in ("approved", "rejected")
                           for (sn, _c), r in previous.items())
        declared_eid = getattr(s, "entity_id", None)
        declared_keys = list(s.key) if s.key else ([declared_eid] if declared_eid else [])
        if len(set(declared_keys)) != len(declared_keys):
            raise ioc.IORefused("%s: declared key repeats a column: %s" % (s.name, declared_keys))
        stream_cols = {c["name"] for c in s.columns}
        missing_declared = [c for c in declared_keys if c not in stream_cols]
        if missing_declared:
            raise ioc.IORefused("%s: declared key names columns absent from the stream: %s"
                                % (s.name, ", ".join(missing_declared)))
        proposed_key = None if declared_keys else _propose_key(s)
        key_cols = declared_keys or ([proposed_key] if proposed_key else [])
        kind, kind_note = ioc.snake(s.name), ""
        if not key_cols and kinds:
            # no key declared or named like one: a unique, never-blank column whose values are ids the store already has
            for c in s.columns:
                vals = [r.get(c["name"]) for r in s.rows]
                if vals and all(v not in (None, "") for v in vals) and len(set(vals)) == len(vals) \
                        and any(len({key_id([v]) for v in vals} & ids) * 2 >= len(vals) for ids in kinds.values()):
                    key_cols = [c["name"]]
                    break
        match_keys = key_cols
        match_entity_id = bool(declared_eid) and key_cols == [declared_eid]
        if prev_key_items:
            prev_cols = [c for c, _r in prev_key_items]
            prev_roles = {r["role"] for _c, r in prev_key_items}
            if all(s.col(c) for c in prev_cols):
                if prev_roles == {"entity_id"} and len(prev_cols) == 1:
                    match_keys, match_entity_id = prev_cols, True
                elif prev_roles == {"key"} and (
                    len(prev_key_items) == 1 or all(ioc.parse_key_order(r.get("key_order")) is not None for _c, r in prev_key_items)
                ):
                    match_keys, match_entity_id = prev_cols, False
        if match_keys and kinds:
            if match_entity_id:
                ids = {str(r.get(match_keys[0])) for r in s.rows if r.get(match_keys[0]) not in (None, "")}
            else:
                ids = {key_id([r.get(c) for c in match_keys]) for r in s.rows}
            best = max(kinds, key=lambda kd: len(ids & kinds[kd]))
            hit = len(ids & kinds[best])
            if best != kind and hit and hit * 2 >= len(ids):
                kind, kind_note = best, "; %d of %d ids are already %s entities in the store, so records join them" % (hit, len(ids), best)
        ambig_note = ""
        if not declared_eid and len(key_cols) == 1 and kinds.get(kind):
            col_k = key_cols[0]
            raw_vals = [str(r.get(col_k)) for r in s.rows if r.get(col_k) not in (None, "")]
            if any(v != key_id([v]) and v in kinds[kind] for v in raw_vals):
                ambig_note = ("; values contain '|' or '\\' and match existing %s entity ids without entity_id provenance; "
                              "approve with --role key for raw values or --role entity_id for exported entity ids" % kind)
        if s.name in OWN_TABLES:
            # DERPYBase's own dictionary and tall export describe a store; restoring one isn't a plain import
            rows += [{"stream": s.name, "column": c["name"], "attr": "", "type": "", "role": "skip", "meaning": "", "allowed": "",
                      "blank_meaning": "", "status": "approved", "origin": "declared", "learned_at": learned_at, "key_order": "",
                      "requires_entity_id": "",
                      "source_declaration": "", "note": "send_out's %s table: the store it came from already holds this, so it isn't data" % s.name}
                     for c in s.columns]
            continue
        key_pos = {c: str(i + 1) for i, c in enumerate(key_cols)}
        extra_prev = ("; earlier mapping already defines a key, so review identity before approving" if prev_key_items
                      else "; earlier mapping had no key, so review identity before approving" if prev_decided else "")
        for c in s.columns:
            old = previous.get((s.name, c["name"]))
            drift = "source declaration changed; review type, meaning and key"
            said = (c.get("comment") or "").strip()
            boolean = c["type"] == "boolean"
            incoming = "code" if boolean else ioc.KERNEL_TYPE[c["type"]]
            # A reviewed meaning or code list is not evidence of the vendor's declaration.
            declaration = json.dumps([said, c["type"] if c.get("declared_type") else None])
            if old and old["role"] == "value":
                baseline = old.get("source_declaration")
                # Old exports carried approved code domains over a string wire.
                code_wire = old["type"] == "code" and c["type"] == "string" and bool(said)
                changed = (baseline != declaration if baseline else
                           old["origin"] == "declared" and (said != old["meaning"].strip() or (incoming != old["type"] and not code_wire)))
                if ((old["status"] == "proposed" and old["note"] == drift) or
                        (old["status"] == "approved" and (changed or c["name"] in declared_keys))):
                    rows.append(dict(old, status="proposed", origin="inferred", learned_at=learned_at,
                                     type=incoming, meaning=said, allowed="false|true" if boolean else "",
                                     blank_meaning="", source_declaration=declaration, note=drift))
                    continue
            if old and old["status"] in ("approved", "rejected") and old["origin"] in ("person", "store", "declared"):
                old = dict(old, source_declaration=declaration)
                rows.append(dict(old, note=old["note"] if old["note"].startswith("kept from") else
                                 "kept from the earlier mapping (%s %s)" % (old["status"], old["learned_at"]), learned_at=old["learned_at"]))
                continue
            r = {"stream": s.name, "column": c["name"], "learned_at": learned_at, "allowed": "", "blank_meaning": "",
                 "meaning": "", "attr": "", "type": "", "key_order": "", "requires_entity_id": ""}
            if declared_eid and c["name"] == declared_eid:
                r["requires_entity_id"] = "yes"
                if not kind_note and not prev_decided:
                    r.update(role="entity_id", attr=kind, key_order="", status="approved", origin="declared",
                             note="exported entity id declared by the source; " + DECLARED)
                else:
                    r.update(role="entity_id", attr=kind, key_order="", status="proposed", origin="inferred",
                             note="exported entity id declared by the source" + kind_note + extra_prev)
            elif c["name"] in declared_keys and not kind_note and not prev_decided and not ambig_note:
                r.update(role="key", attr=kind, key_order=key_pos[c["name"]], status="approved", origin="declared",
                         note="key declared by the source; " + DECLARED)
            elif c["name"] in key_cols:
                r.update(role="key", attr=kind, key_order="" if prev_decided else key_pos[c["name"]],
                         status="proposed", origin="inferred",
                         note=("key declared by the source" if c["name"] in declared_keys else "unique and never blank in this read")
                              + kind_note + ambig_note + extra_prev)
            elif c["name"] == "derpy_status":
                r.update(role="skip", status="approved", origin="declared",
                         note="send_out's flags column: the store already holds those holds and proposals, so it isn't data")
            elif any(c["name"].lower() in names for names in VALID_NAMES.values()):
                role = [rl for rl, names in VALID_NAMES.items() if c["name"].lower() in names][0]
                r.update(role=role, status="proposed", origin="inferred", note="named like valid time")
            else:
                base = ioc.snake(c["name"])
                attr = base if len(seen[base]) == 1 else "%s_%s" % (ioc.snake(s.name), base)
                ktype = ioc.KERNEL_TYPE[c["type"]]
                # Only a declared domain can constrain a later delivery.
                allowed = ""
                if c["type"] == "boolean":
                    ktype, allowed = "code", "false|true"
                r.update(role="value", attr=attr, type=ktype, allowed=allowed)
                term = known.get(attr)
                own = "%s_%s" % (ioc.snake(s.name), base)
                said = (c.get("comment") or "").strip()
                mine_term = known.get(own)
                # Reuse an approved code definition on a self-describing round trip.
                for existing in (mine_term, term):
                    if (said and existing and existing["approval"] == "approved"
                            and existing["type"] == "code" and c["type"] == "string"
                            and said == (existing["meaning"] or "").strip()):
                        ktype = r["type"] = "code"
                        break
                if said and mine_term and mine_term["approval"] == "approved" and mine_term["type"] == ktype \
                        and said == (mine_term["meaning"] or "").strip():
                    r.update(attr=own, meaning=said, allowed=mine_term["allowed"] or r["allowed"],
                             blank_meaning=mine_term["blank_meaning"] or "", status="approved", origin="declared",
                             note="the source declares the store's own meaning for '%s'; %s" % (own, DECLARED))
                elif term and term["approval"] == "approved" and term["type"] == ktype and said == (term["meaning"] or "").strip():
                    # the source declares exactly what the store means (our own export, read back, does this)
                    r.update(meaning=term["meaning"], allowed=term["allowed"] or r["allowed"], blank_meaning=term["blank_meaning"] or "",
                             status="approved", origin="declared", note="the source declares the store's own meaning for '%s'; %s" % (attr, DECLARED))
                elif term and term["type"] == ktype:
                    # same name, same type, but nothing says it means the same: a new key by default (C8), a merge is a person's call
                    r.update(attr=own, meaning=said or "%s, as delivered in %s.%s" % (base.replace("_", " "), s.name, c["name"]),
                             status="proposed", origin="inferred",
                             note="the store's '%s' means \"%s\"%s. Kept apart by default; to merge, approve with --attr %s --meaning \"%s\""
                                  % (attr, term["meaning"], ("; this source says \"%s\"" % said) if said else "", attr, term["meaning"]))
                elif term:
                    r.update(attr=own, meaning=said or "%s, as delivered in %s.%s" % (base.replace("_", " "), s.name, c["name"]),
                             status="proposed", origin="inferred",
                             note="the store's '%s' is a %s; this one is a %s, so it gets its own key" % (base, term["type"], ktype))
                elif said:
                    r.update(meaning=said, status="approved", origin="declared", note="meaning declared by the source; " + DECLARED)
                else:
                    r.update(meaning="%s, as delivered in %s.%s" % (base.replace("_", " "), s.name, c["name"]),
                             status="proposed", origin="inferred",
                             note="meaning drafted from the column name; write a better one before approving" +
                                  ("; datetime kept as ISO text" if c["type"] == "datetime" else ""))
            rows.append(dict(r, source_declaration=declaration))
    return rows


def review_md(streams, rows, source):
    import dbconnect as dbc
    source = dbc.safe_url(source)     # never a password in a file people pass around
    by = {(r["stream"], r["column"]): r for r in rows}
    out = ["# Bring in: review", "", "Source: `%s`. Nothing is loaded until a column is approved: "
           "`python bring_in.py approve mapping.csv STREAM.COLUMN` (or `STREAM`, or `declared`)." % source, ""]
    for s in streams:
        keys = [c for c, _r in _ordered_key_items([(r["column"], r) for r in rows
                                                   if r["stream"] == s.name and r["role"] in ("key", "entity_id")])]
        out += ["## %s (%d rows)" % (s.name, len(s.rows)), "",
                "Key: %s" % (", ".join("`%s` (%s%s)" % (c, "entity_id, " if by[(s.name, c)]["role"] == "entity_id" else "",
                                                        by[(s.name, c)]["status"]) for c in keys) if keys else
                             "none declared or found: records are keyed by a hash of their content, so a changed row "
                             "arrives as a new record. Declare a key if the source has one."), "",
                "| Column | Lands on | Type | Role | Status | Blanks | Note |", "|---|---|---|---|---|---|---|"]
        for c in s.columns:
            r = by[(s.name, c["name"])]
            blanks = sum(1 for x in s.rows if x.get(c["name"]) in (None, ""))
            out.append("| `%s` | %s | %s%s | %s | %s | %s | %s |" % (
                c["name"], "`%s`" % r["attr"] if r["attr"] else "", r["type"],
                (" (" + r["allowed"].replace("|", ", ") + ")") if r["allowed"] else "", r["role"], r["status"],
                blanks if blanks else "", r["note"] + ("; blanks are held unless a blank meaning is declared"
                                                       if blanks and r["role"] == "value" and not r["blank_meaning"] else "")))
        out.append("")
    return "\n".join(out) + "\n"


# ------------------------------------------------------------------------------------------------ approve

def _target(mapping, target):
    matches = [key for key in mapping if ".".join(key) == target]
    if len(matches) > 1 or (matches and any(name == target for name, _ in mapping)):
        raise ioc.IORefused("ambiguous stream.column %r" % target)
    return matches[0] if matches else None


def approve_codes(path, target, rows, **changes):
    """Approve one value column from explicit code rows, never from the delivery."""
    mapping = ioc.read_mapping(path)
    if mapping.get(_target(mapping, target), {}).get("role") != "value":
        raise ioc.IORefused("select one column for the code list")
    codes = []
    for row in rows:
        code = row.get("code")
        if not isinstance(code, str) or not code or "|" in code or code.strip() != code:
            raise ioc.IORefused("unrepresentable code %r: check pipes and surrounding whitespace" % code)
        codes.append(code)
    if not codes:
        raise ioc.IORefused("empty code list")
    return approve(path, target, type="code", allowed="|".join(codes), **changes)


def _approval_rows(path, target, by="a person", status="approved", learned_at=ioc.NOW, **changes):
    latest = ioc.read_mapping(path)
    if target == "declared":
        hits = [r for r in latest.values() if r["origin"] == "declared"]
    elif (key := _target(latest, target)):
        hits = [latest[key]]
    else:
        hits = [r for (s, _c), r in latest.items() if s == target]
    if not hits:
        raise ioc.IORefused("nothing in %s matches %r" % (path, target))
    next_ord, key_counts, unnumbered_keys, key_attr = {}, Counter(), Counter(), {}
    for (s, _c), r in latest.items():
        if r["role"] in ("key", "entity_id"):
            if r["attr"] and s not in key_attr:
                key_attr[s] = r["attr"]
        if r["role"] == "key":
            key_counts[s] += 1
            n = ioc.parse_key_order(r.get("key_order"))
            if n is not None:
                next_ord[s] = max(next_ord.get(s, 0), n)
            else:
                unnumbered_keys[s] += 1
    out = []
    for r in hits:
        n = dict(r)
        for kk, v in changes.items():
            if v is not None:
                n[kk] = str(v).strip() if kk in ("key_order", "requires_entity_id") else v
        # A blank on a continuing entity_id inherits the marker, just as read_mapping does.
        if (n["role"] == r["role"] == "entity_id" and not n["requires_entity_id"].strip()
                and r["requires_entity_id"].strip() == "yes"):
            n["requires_entity_id"] = "yes"
        if n["role"] != "key" and changes.get("key_order") is None:
            n["key_order"] = ""
        if n["role"] != "entity_id" and changes.get("requires_entity_id") is None:
            n["requires_entity_id"] = ""
        if n["role"] == "entity_id":
            if r["role"] not in ("key", "entity_id") and changes.get("attr") is None:
                n["attr"] = key_attr.get(n["stream"], ioc.snake(n["stream"]))
        elif n["role"] == "key":
            if r["role"] not in ("key", "entity_id") and changes.get("attr") is None:
                n["attr"] = key_attr.get(n["stream"], ioc.snake(n["stream"]))
            if status == "approved" and not (n.get("key_order") or "").strip():
                # Assign the next ordinal when promoting a column to key, approving a single-key stream,
                # or approving the sole unnumbered key column; never guess order on a legacy multi-key mapping.
                other_unnumbered = unnumbered_keys[n["stream"]] - (1 if r["role"] == "key" and not (r.get("key_order") or "").strip() else 0)
                if r["role"] != "key" or key_counts[n["stream"]] <= 1 or other_unnumbered == 0:
                    next_ord[n["stream"]] = next_ord.get(n["stream"], 0) + 1
                    n["key_order"] = str(next_ord[n["stream"]])
        n.update(status=status, origin="person", learned_at=learned_at,
                 note="%s by %s" % (status, by) + ("; changed %s" % ", ".join(kk for kk, v in changes.items() if v is not None)
                                                    if any(v is not None for v in changes.values()) else ""))
        bad = ioc.check_mapping_row(n) if status == "approved" else []
        if bad:
            raise ioc.IORefused("%s.%s can't be approved: %s" % (r["stream"], r["column"], "; ".join(bad)))
        out.append(n)
    return out


def approve(path, target, by="a person", status="approved", learned_at=ioc.NOW, **changes):
    out = _approval_rows(path, target, by, status, learned_at, **changes)
    ioc.append_mapping(path, out)
    return out


# ------------------------------------------------------------------------------------------------ load

KIND = re.compile(r"^[a-z][a-z0-9_]{0,62}$")
RESERVED_KINDS = ("term", "edge")     # plus anything starting derpy_ (our own tables)


def kind_problem(kind):
    if not KIND.match(kind or ""):
        return "entity kind %r must be lower-case letters, digits and _ (starting with a letter)" % kind
    if kind in RESERVED_KINDS or kind.startswith("derpy_"):
        return "entity kind %r is reserved for DERPYBase's own rows" % kind
    return None


def key_id(parts):
    """A composite key's parts joined by '|', with '\\' and '|' escaped, so ('a|b', 'c') and ('a', 'b|c') differ."""
    return "|".join(str(p).replace("\\", "\\\\").replace("|", "\\|") for p in parts)


def _entity(stream, keys, rec, kind, seen=None, entity_id_mode=False):
    if keys:
        parts = [rec.get(c) for c in keys]
        if any(p in (None, "") for p in parts):
            return None
        if entity_id_mode:
            if len(parts) != 1:
                raise ioc.IORefused("%s: entity_id requires one column, got %s" % (stream.name, keys))
            return "%s:%s" % (kind, str(parts[0]))
        return "%s:%s" % (kind, key_id(parts))
    # no key: the record's content names it; an identical record later in the same read is another occurrence, not
    # the same record (a source can send two identical rows on purpose), so it gets its own id
    blob = json.dumps([rec.get(c["name"]) for c in stream.columns], default=str)
    n = 0
    if seen is not None:
        n = seen.get(blob, 0)
        seen[blob] = n + 1
    if n:
        blob += "#%d" % n
    return "%s:h%s" % (kind, hashlib.sha256(blob.encode()).hexdigest()[:12])


def _batch_id(stream_name, rows):
    digest = hashlib.sha256(json.dumps([sorted(x.items()) for x in rows], default=str).encode()).hexdigest()[:12]
    return "in:%s:%s" % (stream_name, digest)


def _legacy_terms_match(conn, mapped_terms, legacy_rowid, legacy_learned_at):
    """True when every mapped term attribute was already authoritative in the store before `legacy` ran."""
    for term in mapped_terms:
        row = conn.execute(
            "SELECT a.value, a.learned_at, b.rowid "
            "FROM authoritative a LEFT JOIN admitted_batches b ON b.batch_id = a.admitted_in "
            "WHERE a.entity = ? AND a.attr = ?",
            (term["entity"], term["attr"]),
        ).fetchone()
        if not row or row[0] != term["value"]:
            return False
        t_at, t_rowid = row[1], row[2]
        if t_at > legacy_learned_at:
            return False
        if t_at == legacy_learned_at and (t_rowid is None or t_rowid >= legacy_rowid):
            return False
    return True


def _prepare_stream(conn, stream, mapping, connector, pending_terms=None, *, terms_only=False):
    """Validate one stream and build its staged rows without writing to the store.
    Returns either ("receipt", receipt_dict) for a no-op/skipped stream or ("stage", plan_dict) for admission."""
    mine = {c["name"]: mapping.get((stream.name, c["name"])) for c in stream.columns}
    missing = [c for c, r in mine.items() if r is None]
    if missing:
        raise ioc.IORefused("%s: columns not in mapping.csv (run plan again): %s" % (stream.name, ", ".join(missing)))
    # A delivery may reorder or omit columns. Check the entire saved key in explicit key_order before projecting it.
    mapped_keys = [c for c, _r in _ordered_key_items([(c, r) for (name, c), r in mapping.items()
                                                      if name == stream.name and r["role"] == "key"])]
    mapped_eids = [c for (name, c), r in mapping.items()
                   if name == stream.name and r["role"] == "entity_id"]
    if mapped_keys and mapped_eids:
        raise ioc.IORefused("%s: mapping cannot mix role 'key' and role 'entity_id'" % stream.name)
    if len(mapped_eids) > 1:
        raise ioc.IORefused("%s: mapping has multiple entity_id columns: %s" % (stream.name, ", ".join(mapped_eids)))
    values = {c: r for c, r in mine.items() if r["role"] == "value" and r["status"] == "approved"}
    if stream.name in OWN_TABLES and bool(mine) and not mapped_keys and not mapped_eids and not values \
            and all(r["role"] == "skip" and r["status"] == "approved" for r in mine.values()):
        if terms_only:
            return []
        left_out = {c: r["status"] for c, r in mine.items()}
        return ("receipt", {"stream": stream.name, "kind": ioc.snake(stream.name), "batch": None, "connector": connector,
                            "source": stream.source, "records": len(stream.rows), "keyed_by": "skipped",
                            "tall_rows_staged": 0, "admitted": 0, "held": 0, "holds_by_code": {},
                            "left_out": left_out, "note": "not loaded: DERPYBase metadata table skipped", "receipt": []})
    entity_id_mode = bool(mapped_eids)
    mapped = mapped_eids if entity_id_mode else mapped_keys
    absent = [c for c in mapped if c not in mine]
    if absent:
        raise ioc.IORefused("%s: mapped key columns absent: %s" % (stream.name, ", ".join(absent)))
    approved = [(c, mine[c]) for c in mapped if mine[c]["status"] == "approved"]
    if approved and len(approved) != len(mapped):
        raise ioc.IORefused("%s: only part of the mapped key is approved" % stream.name)
    if entity_id_mode:
        if approved:
            c, r = approved[0]
            if (r.get("key_order") or "").strip():
                raise ioc.IORefused("%s: key_order is not allowed on entity_id column %s" % (stream.name, c))
            req_eid = (r.get("requires_entity_id") or "").strip()
            if req_eid not in ("", "yes"):
                raise ioc.IORefused("%s: invalid requires_entity_id %r on entity_id column %s" % (stream.name, req_eid, c))
            keys = [c]
        else:
            keys = []
    elif len(approved) == 1:
        c, r = approved[0]
        if (r.get("requires_entity_id") or "").strip():
            raise ioc.IORefused("%s: requires_entity_id is only allowed on entity_id column, not key column %s" % (stream.name, c))
        raw_ord = (r.get("key_order") or "").strip()
        if raw_ord and ioc.parse_key_order(raw_ord) != 1:
            raise ioc.IORefused("%s: invalid key_order %r on key column %s" % (stream.name, raw_ord, c))
        keys = [c]
    elif len(approved) > 1:
        parsed, unnumbered = [], []
        for c, r in approved:
            if (r.get("requires_entity_id") or "").strip():
                raise ioc.IORefused("%s: requires_entity_id is only allowed on entity_id column, not key column %s" % (stream.name, c))
            raw_ord = (r.get("key_order") or "").strip()
            if not raw_ord:
                unnumbered.append(c)
            else:
                n = ioc.parse_key_order(raw_ord)
                if n is None:
                    raise ioc.IORefused("%s: invalid key_order %r on key column %s" % (stream.name, raw_ord, c))
                parsed.append((n, c))
        if unnumbered:
            raise ioc.IORefused("%s: composite key (%s) has no saved key_order; verify prior receipt keyed_by and "
                                "set explicit key_order before loading" % (stream.name, ", ".join(unnumbered)))
        if sorted(n for n, _c in parsed) != list(range(1, len(approved) + 1)):
            raise ioc.IORefused("%s: composite key_order must be 1..%d without duplicates or gaps" % (stream.name, len(approved)))
        keys = [c for _n, c in sorted(parsed)]
    else:
        keys = []
    key_kinds = {mine[c]["attr"] for c in keys if mine[c]["attr"]}
    if len(key_kinds) > 1:
        raise ioc.IORefused("%s: key columns disagree on entity kind: %s" % (stream.name, ", ".join(sorted(key_kinds))))
    kind = next(iter(key_kinds), ioc.snake(stream.name))
    if kind_problem(kind):
        raise ioc.IORefused("%s: %s" % (stream.name, kind_problem(kind)))
    declared_eid = getattr(stream, "entity_id", None)
    declared_key = list(stream.key) if stream.key else ([declared_eid] if declared_eid else [])
    if declared_key and (keys or not mapped) and keys != declared_key:
        raise ioc.IORefused("%s: mapped key %s disagrees with declared key %s; review identity before loading"
                            % (stream.name, keys, declared_key))
    if keys and declared_eid and not entity_id_mode:
        raise ioc.IORefused("%s: source declares %r as an exported entity_id, but mapping uses role 'key'; review identity before loading"
                            % (stream.name, declared_eid))
    if keys and entity_id_mode and not declared_eid and (
            (mine[keys[0]].get("requires_entity_id") or "").strip() == "yes"
            or mine[keys[0]].get("origin") == "declared"):
        raise ioc.IORefused("%s: mapping expects exported entity_id %r, but source has no entity_id provenance; review identity before loading"
                            % (stream.name, keys[0]))
    pending_key = [c for c in mapped if mine[c]["status"] != "approved"]
    if pending_key and not keys:
        raise ioc.IORefused("%s: its key (%s) isn't approved yet; load would key records by content instead"
                            % (stream.name, ", ".join(pending_key)))
    for role in ("valid_from", "valid_to"):
        if sum(r["role"] == role and r["status"] == "approved" for r in mine.values()) > 1:
            raise ioc.IORefused("%s: multiple approved %s columns" % (stream.name, role))
    vf = next((c for c, r in mine.items() if r["role"] == "valid_from" and r["status"] == "approved"), None)
    vt = next((c for c, r in mine.items() if r["role"] == "valid_to" and r["status"] == "approved"), None)
    left_out = {c: r["status"] for c, r in mine.items() if r["status"] != "approved" or r["role"] == "skip"}
    for c, r in values.items():
        bad = ioc.check_mapping_row(r)
        if bad:
            raise ioc.IORefused("%s.%s: %s" % (stream.name, c, "; ".join(bad)))
    if not values and terms_only:
        return []
    if not values:
        return ("receipt", {"stream": stream.name, "kind": kind, "batch": None, "connector": connector, "source": stream.source,
                            "records": len(stream.rows), "keyed_by": keys or "content hash", "tall_rows_staged": 0, "admitted": 0,
                            "held": 0, "holds_by_code": {}, "left_out": left_out, "note": "not loaded: no approved value column", "receipt": []})
    src = "%s:%s" % (connector, stream.source or stream.name)
    staged = []
    # dictionary rows: only what the store (and earlier streams in this load) doesn't already say,
    # so a re-import doesn't re-supersede its own terms
    known = ioc.dictionary(conn)
    term_updates = {}
    mapped_terms = []
    for c, r in values.items():
        have = dict(known.get(r["attr"]) or {})
        if pending_terms and r["attr"] in pending_terms:
            have.update(pending_terms[r["attr"]])
        if have.get("type") and r["type"] and have["type"] != r["type"]:
            raise ioc.IORefused("%s.%s: the store's %r is %s; this mapping says %s. A load doesn't change a term's type: "
                                "map the column to a new key, or change the term on its own" % (stream.name, c, r["attr"], have["type"], r["type"]))
        old_dom, new_dom = set(filter(None, (have.get("allowed") or "").split("|"))), set(filter(None, (r["allowed"] or "").split("|")))
        if old_dom and new_dom and not new_dom >= old_dom:
            raise ioc.IORefused("%s.%s: this mapping drops allowed values of %r (%s); a load may add codes, not take them away"
                                % (stream.name, c, r["attr"], ", ".join(sorted(old_dom - new_dom))))
        for attr in ("meaning", "type", "allowed", "blank_meaning"):
            v = r[attr]
            if v:
                term = {"source_row": "term:%s" % r["attr"], "entity": "term:%s" % r["attr"], "attr": attr,
                        "value": v, "source": "mapping.csv %s.%s" % (stream.name, c), "origin": "supplied"}
                mapped_terms.append(term)
                if (have.get(attr) or "") != v:
                    staged.append(term)
        if pending_terms is not None:
            merged = dict(have)
            for attr in ("meaning", "type", "allowed", "blank_meaning"):
                if r[attr]:
                    merged[attr] = r[attr]
            term_updates[r["attr"]] = merged
    if terms_only:
        return staged
    if conn.approval == "person" and (staged or any(known.get(r["attr"], {}).get("approval") != "approved"
                                                  for r in values.values())):
        raise ioc.IORefused("stage and review dictionary terms separately before loading into a person-approval store")
    term_count = len(staged)
    blank_keys, seen = [], {}
    for i, rec in enumerate(stream.rows):
        ent = _entity(stream, keys, rec, kind, seen, entity_id_mode=entity_id_mode)
        if ent is None:
            blank_keys.append(i + 1)
            continue
        vfrom = ioc.kernel_value(rec.get(vf), "date") if vf else None
        vto = ioc.kernel_value(rec.get(vt), "date") if vt else None
        for c, r in values.items():
            staged.append({"source_row": "%s:%d" % (stream.name, i + 1), "entity": ent, "attr": r["attr"],
                           "value": rec.get(c), "source": src, "origin": "supplied",
                           "valid_from": vfrom or None, "valid_to": vto or None})
    if blank_keys:
        raise ioc.IORefused("%s: %d record(s) have a blank key (rows %s); a record without a key can't be admitted"
                            % (stream.name, len(blank_keys), ", ".join(map(str, blank_keys[:8]))))
    if pending_terms is not None:
        pending_terms.update(term_updates)
    # Identify the approved input independently of which terms this store already has.
    # Stage only the delta, so unchanged definitions are never superseded on a new delivery.
    batch = _batch_id(stream.name, mapped_terms + staged[term_count:])
    if mapped_terms and not term_count:
        # Earlier versions hashed facts alone when the dictionary was already populated.
        # Prefer the full identity if both exist, and reuse the legacy ID only when every
        # mapped term definition was already authoritative before that legacy batch ran.
        legacy = _batch_id(stream.name, staged)
        prior = conn.execute("SELECT rowid, learned_at FROM admitted_batches WHERE batch_id = ?", (legacy,)).fetchone()
        if prior and not conn.execute("SELECT 1 FROM admitted_batches WHERE batch_id = ?", (batch,)).fetchone():
            if _legacy_terms_match(conn, mapped_terms, prior[0], prior[1]):
                batch = legacy
    return ("stage", {"stream": stream, "kind": kind, "batch": batch, "connector": connector,
                      "keys": keys, "staged": staged, "left_out": left_out})


def _commit_stream(conn, prepared, learned_at=ioc.NOW):
    mode, payload = prepared
    if mode == "receipt":
        return payload
    stream = payload["stream"]
    batch, staged = payload["batch"], payload["staged"]
    already = conn.execute("SELECT 1 FROM admitted_batches WHERE batch_id = ?", (batch,)).fetchone()
    if not already:
        conn.execute("BEGIN IMMEDIATE")
        try:
            k.stage(conn, batch, staged)
            conn.execute("COMMIT")
        except Exception:
            conn.execute("ROLLBACK")
            raise
    result = k.admit(conn, batch, learned_at)
    holds = Counter(r[0] for r in conn.execute("SELECT code FROM holds WHERE batch_id = ?", (batch,)))
    return {"stream": stream.name, "kind": payload["kind"], "batch": batch, "connector": payload["connector"],
            "source": stream.source, "records": len(stream.rows), "keyed_by": payload["keys"] or "content hash",
            "tall_rows_staged": len(staged), "admitted": result["admitted"], "held": result["held"],
            "holds_by_code": dict(holds), "left_out": payload["left_out"], "note": result.get("note", ""),
            "receipt": [list(r) for r in k.receipts(conn, result["run_id"])]}


def propose_terms(conn, stream, mapping, connector, learned_at=ioc.NOW):
    """Submit dictionary proposals only. The caller reviews them before a separate load."""
    if conn.approval != "person":
        raise ioc.IORefused("term proposals require a person-approval store")
    terms = _prepare_stream(conn, stream, mapping, connector, terms_only=True)
    if not terms:
        return None
    batch = _batch_id(stream.name, terms)
    with k._writer(conn):
        if not conn.execute("SELECT 1 FROM admitted_batches WHERE batch_id=?", (batch,)).fetchone():
            k.stage(conn, batch, terms)
        return k.admit(conn, batch, learned_at)


def load_stream(conn, stream, mapping, connector, learned_at=ioc.NOW):
    """Stage and admit one stream. Returns a receipt dict; raises IORefused (or the kernel's Refusal) on a failed check."""
    return _commit_stream(conn, _prepare_stream(conn, stream, mapping, connector), learned_at)


def _raise_with_summary(exc, summary):
    if isinstance(exc, k.Refusal):
        raise k.Refusal(list(exc.reasons) + [summary]) from exc
    raise ioc.IORefused("%s (%s)" % (exc, summary)) from exc


def load(source, mapping_path, store_path, learned_at=ioc.NOW, out_dir=None):
    used, streams = readers.open_source(source)
    mapping = ioc.read_mapping(mapping_path)
    if out_dir:
        seen = set()
        for stream in streams:
            name = stream.name
            if not name or re.search(r'[\\/:*?"<>|\x00-\x1f]', name) or name.casefold() in seen:
                raise ioc.IORefused("invalid or duplicate receipt name %r" % name)
            seen.add(name.casefold())
            if os.path.islink(os.path.join(out_dir, "receipt-%s.json" % name)):
                raise ioc.IORefused("receipt destination is a link")
    with contextlib.closing(ioc.open_store(store_path)) as conn:
        return _load_streams(conn, used, streams, mapping, source, mapping_path, learned_at, out_dir)


def _load_streams(conn, used, streams, mapping, source, mapping_path, learned_at, out_dir):
    # Validate and prepare every stream before writing any stream, so a later stream's pre-flight
    # refusal never leaves earlier streams half-committed in the store.
    prepared, pending_terms = [], {}
    for s in streams:
        connector = used[0] if len(used) == 1 else _connector_for(s, used)
        prepared.append((s, _prepare_stream(conn, s, mapping, connector, pending_terms=pending_terms)))
    out = []
    for idx, (s, prep) in enumerate(prepared):
        try:
            rec = _commit_stream(conn, prep, learned_at)
            out.append(rec)
            step = "recording delivery"
            try:
                record_delivery(mapping_path, source, s, rec, learned_at)
                if out_dir:
                    step = "writing receipt"
                    ioc.write_json(os.path.join(out_dir, "receipt-%s.json" % s.name), rec)
            except (OSError, csv.Error, UnicodeError, ioc.IORefused) as exc:
                raise ioc.IORefused("error %s for stream %r: %s" % (step, s.name, exc)) from exc
        except (ioc.IORefused, k.Refusal) as exc:
            committed = [r for r in out if r.get("batch")]
            if committed:
                done = ", ".join("%s (batch %s)" % (r["stream"], r["batch"]) for r in committed)
                remaining = ", ".join(st.name for st, _ in prepared[idx + 1:]) or "none"
                summary = "partial load: stream %r failed; already committed: %s; not started: %s" % (s.name, done, remaining)
                if len(out) > idx:
                    summary = "already committed: %s; not started: %s" % (done, remaining)
                _raise_with_summary(exc, summary)
            raise
    return out


# ------------------------------------------------------------------------------------------------ virtual staging

DELIVERY_FIELDS = ["stream", "source", "digest", "replay", "columns", "batch", "learned_at"]


def deliveries_path(mapping_path):
    return os.path.join(os.path.dirname(os.path.abspath(mapping_path)), "deliveries.csv")


def source_digest(source):
    """The source's revision as evidence: a file's or a folder's SHA-256. A database, a pipe or a protocol stream can
    change or vanish under us, so it has none: such a delivery can't be read again virtually (replay unavailable)."""
    if os.path.isfile(source):
        digest = ioc.sha256_file(source)
        side = os.fspath(source) + "-metadata.json"
        if os.path.isfile(side):
            return hashlib.sha256((digest + ":csvw:" + ioc.sha256_file(side)).encode()).hexdigest()
        return digest
    if os.path.isdir(source):
        h = hashlib.sha256()
        for root, _dirs, files in sorted(os.walk(source)):
            for f in sorted(files):
                full = os.path.join(root, f)
                h.update(os.path.relpath(full, source).encode() + b"\0" + ioc.sha256_file(full).encode())
        return h.hexdigest()
    return ""


def record_delivery(mapping_path, source, stream, rec, learned_at):
    """One row per stream per distinct delivery: what was read, its digest, and every column it had (left out or not)."""
    path = deliveries_path(mapping_path)
    src = os.path.abspath(source) if os.path.exists(source) else ioc.redact(source)
    digest = source_digest(source)
    row = {"stream": stream.name, "source": src, "digest": digest, "replay": "file" if digest else "unavailable",
           "columns": "|".join(c["name"] for c in stream.columns), "batch": rec.get("batch") or "", "learned_at": learned_at}
    fields, have = _delivery_table(mapping_path)
    if any((d["stream"], d["source"], d["digest"]) == (row["stream"], row["source"], row["digest"]) and d["digest"] for d in have):
        return
    new = not os.path.exists(path) or os.path.getsize(path) == 0
    needs_separator = not new and ioc.needs_newline(path)
    with open(path, "a", newline="", encoding="utf-8") as f:
        if needs_separator:
            f.write("\n")
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        if new:
            w.writeheader()
        w.writerow(row)


def read_deliveries(mapping_path):
    return _delivery_table(mapping_path)[1]


def _delivery_table(mapping_path):
    path = deliveries_path(mapping_path)
    if not os.path.exists(path):
        return DELIVERY_FIELDS, []
    try:
        with open(path, newline="", encoding="utf-8") as f:
            return _delivery_rows(path, f)
    except (csv.Error, UnicodeError) as exc:
        raise ioc.IORefused("%s has invalid delivery CSV: %s" % (path, exc)) from exc


def _delivery_rows(path, f):
    rd = csv.DictReader(f, strict=True)
    if rd.fieldnames is not None and not set(DELIVERY_FIELDS).issubset(rd.fieldnames):
        raise ioc.IORefused("%s has invalid header %s" % (path, rd.fieldnames))
    fields = rd.fieldnames or DELIVERY_FIELDS
    if len(set(fields)) != len(fields):
        raise ioc.IORefused("%s has duplicate delivery columns" % path)
    rows = []
    for row in rd:
        if None in row or None in row.values():
            raise ioc.IORefused("%s has a malformed delivery at line %d" % (path, rd.line_num))
        rows.append(row)
    return fields, rows


def _open_recorded(d):
    if d["replay"] != "file":
        raise ioc.IORefused("%s: the delivery from %s can't be read again (replay unavailable); load its next delivery instead"
                            % (d["stream"], d["learned_at"]))
    if not os.path.exists(d["source"]) or source_digest(d["source"]) != d["digest"]:
        raise ioc.IORefused("%s: %s changed or is gone since it was recorded at %s; load it again so a person sees what changed"
                            % (d["stream"], d["source"], d["learned_at"]))
    _used, streams = readers.open_source(d["source"])
    got = [s for s in streams if s.name == d["stream"]]
    if not got:
        raise ioc.IORefused("%s: no such stream in %s" % (d["stream"], d["source"]))
    return _used, got[0]


def view(mapping_path, stream, which="approved"):
    """The virtual staging view: the latest recorded delivery of a stream, read where it sits, with the columns the
    metadata selects. which: approved (what the store holds), left_out (everything else), or all. Stages nothing."""
    ds = [d for d in read_deliveries(mapping_path) if d["stream"] == stream]
    if not ds:
        raise ioc.IORefused("%s: no recorded delivery; load it once first" % stream)
    _used, s = _open_recorded(ds[-1])
    mapping = ioc.read_mapping(mapping_path)
    def kept(c):
        r = mapping.get((stream, c)) or {}
        return r.get("status") == "approved" and r.get("role") != "skip"
    cols = [c["name"] for c in s.columns if which == "all" or kept(c["name"]) == (which == "approved")]
    return cols, [{c: rec.get(c) for c in cols} for rec in s.rows]


FIELD_ROLES = ("dimension", "attribute", "measure")


def promote(mapping_path, target, store_path, by="a person", learned_at=ioc.NOW, field=None, aggregation=None,
            sensitivity="restricted", grain=None, period_anchor=None, additivity=None, **changes):
    """"I need that": approve one left-out column and admit it from every recorded delivery of its stream, alone (the
    key and valid-time columns come along to place it; nothing already admitted is restated). With field=ROLE, the
    column also gets its field: row, so the semantic layer can answer with it. One call, one person's approval."""
    stream, column = _target(ioc.read_mapping(mapping_path), target) or ("", "")
    if not column:
        raise ioc.IORefused("promote takes STREAM.COLUMN in mapping.csv, no match for %r" % target)
    if field and field not in FIELD_ROLES:
        raise ioc.IORefused("field role %r is not one of %s" % (field, ", ".join(FIELD_ROLES)))
    if field == "measure" and aggregation not in ("sum", "count_distinct"):
        raise ioc.IORefused("a measure needs --aggregation sum or count_distinct")
    if field and sensitivity not in ("public", "internal", "restricted"):
        raise ioc.IORefused("unknown field sensitivity")
    if field == "measure" and (not (grain or "").strip() or not (period_anchor or "").strip()
                               or additivity not in ("additive", "non_additive")):
        raise ioc.IORefused("a measure needs --grain, --period-anchor and --additivity")
    ds = [d for d in read_deliveries(mapping_path) if d["stream"] == stream]
    if not ds:
        raise ioc.IORefused("%s: no recorded delivery to promote from; load it once first" % stream)
    opened = [_open_recorded(d) for d in ds]          # every delivery checked before anything is approved or admitted
    mine, = _approval_rows(mapping_path, target, by=by, learned_at=learned_at, **changes)
    mapping = ioc.read_mapping(mapping_path)
    mapping[stream, column] = mine
    if mine["role"] != "value":
        raise ioc.IORefused("%s is approved as %s, not a value column, so there's nothing to promote" % (target, mine["role"]))
    only = {}
    for key, r in mapping.items():
        if key[0] == stream and r["role"] == "value" and key[1] != column:
            r = dict(r, role="skip")
        only[key] = r
    with contextlib.closing(ioc.open_store(store_path)) as conn:
        for used, s in opened:
            _prepare_stream(conn, s, only, used[0] if len(used) == 1 else _connector_for(s, used))
        out = _promote_deliveries(conn, opened, ds, only, learned_at, mapping_path, mine, column)
        if field:
            try:
                out.append(_field_row(conn, out[0]["kind"], mine, field, aggregation, learned_at, by,
                                      sensitivity, grain, period_anchor, additivity))
            except (ioc.IORefused, k.Refusal) as exc:
                done = ", ".join("%s from %s (batch %s)" % (r["stream"], r["from_delivery"], r["batch"])
                                 for r in out if r.get("batch"))
                if done:
                    _raise_with_summary(exc, "partial promote: field row failed; already committed: %s" % done)
                raise
    return out


def _promote_deliveries(conn, opened, ds, only, learned_at, mapping_path, mine, column):
    out = []
    for idx, ((used, s), d) in enumerate(zip(opened, ds)):
        try:
            rec = load_stream(conn, s, only, used[0] if len(used) == 1 else _connector_for(s, used), learned_at)
        except (ioc.IORefused, k.Refusal) as exc:
            committed = [r for r in out if r.get("batch")]
            if committed:
                done = ", ".join("%s from %s (batch %s)" % (r["stream"], r["from_delivery"], r["batch"]) for r in committed)
                remaining = ", ".join(dd["learned_at"] for dd in ds[idx + 1:]) or "none"
                _raise_with_summary(exc, "partial promote: delivery %s failed; already committed: %s; not started: %s"
                                    % (d["learned_at"], done, remaining))
            raise
        if not out:
            try:
                ioc.append_mapping(mapping_path, [mine])
            except OSError as exc:
                raise ioc.IORefused("promotion batch %s committed but mapping append failed: %s" %
                                    (rec.get("batch"), exc)) from exc
        rec["promoted"], rec["from_delivery"] = column, d["learned_at"]
        out.append(rec)
    return out


def read_levels(path=None):
    """The priority levels a column can sit at (levels.csv): rows, so a team can add one (a surface, a partition)."""
    with open(path or os.path.join(HERE, "levels.csv"), newline="", encoding="utf-8") as f:
        return sorted(csv.DictReader(f), key=lambda r: int(r["order"]))


def column_levels(mapping_path, store_path=None, levels_path=None):
    """Each recorded column's current level, read from the data: virtual (in a recorded delivery), loaded (approved and
    in the store; an approved key or valid-time column places the rows, so it counts as loaded), field (with a field:
    row). [(stream, column, level)], in delivery order."""
    mapping = ioc.read_mapping(mapping_path)
    levels = [r["level"] for r in read_levels(levels_path)]
    required = ["virtual", "loaded", "field"]
    if len(set(levels)) != len(levels) or [v for v in levels if v in required] != required:
        raise ioc.IORefused("levels.csv must define virtual, loaded and field once each in that order")
    attrs, fields = set(), set()
    kinds = {s: r["attr"] for (s, _), r in mapping.items() if r["role"] in ("key", "entity_id") and r["attr"]}
    if store_path:
        with contextlib.closing(ioc.open_store(store_path)) as conn:
            attrs = {(e.split(":", 1)[0], a) for e, a in conn.execute(
                "SELECT DISTINCT entity, attr FROM current WHERE approval='approved'")
                if ":" in e and not e.startswith(("term:", "edge:"))}
            fields = set(conn.execute("SELECT k.value, a.value FROM current k JOIN current a ON k.entity=a.entity "
                                      "WHERE k.attr='local.sem.entity_kind' AND a.attr='local.sem.source_attr' "
                                      "AND k.approval='approved' AND a.approval='approved'"))
    out, seen = [], set()
    for d in read_deliveries(mapping_path):
        for c in d["columns"].split("|"):
            if (d["stream"], c) in seen:
                continue
            seen.add((d["stream"], c))
            r = mapping.get((d["stream"], c)) or {}
            approved = r.get("status") == "approved" and r.get("role") == "value"
            lvl = "loaded" if r.get("status") == "approved" and r.get("role") in ("key", "entity_id", "valid_from", "valid_to") else "virtual"
            pair = (kinds.get(d["stream"], ioc.snake(d["stream"])), r.get("attr"))
            if approved and pair in attrs:
                lvl = "field" if pair in fields else "loaded"
            out.append((d["stream"], c, lvl))
    return out


def _field_row(conn, kind, mine, role, aggregation, learned_at, by,
               sensitivity, grain, period_anchor, additivity):
    """Give a promoted column its field: row (role, entity_kind, source_attr, label[, aggregation]) through the gate."""
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'sem_fields'").fetchone():
        return {"field": None, "note": "no semantic layer in this store yet; the column is loaded, its field row waits"}
    name = mine["attr"]
    ent, p = "field:" + name, "local.sem."
    rows = [(p + "role", role), (p + "entity_kind", kind), (p + "source_attr", name), (p + "label", mine["column"])]
    rows.append((p + "sensitivity", sensitivity))
    rows = [(ent, at, value) for at, value in rows]
    if role == "measure":
        rows.extend([(ent, p + "aggregation", aggregation), (ent, p + "additivity", additivity),
                     ("term:" + name, "grain", grain), ("term:" + name, "period_anchor", period_anchor)])
    batch = "field:%s:%s" % (name, hashlib.sha256(json.dumps(rows).encode()).hexdigest()[:12])
    if not conn.execute("SELECT 1 FROM admitted_batches WHERE batch_id = ?", (batch,)).fetchone():
        conn.execute("BEGIN IMMEDIATE")
        try:
            k.stage(conn, batch, [{"source_row": "%s-%d" % (batch, i), "entity": ent, "attr": at, "value": v,
                                   "source": "promote by %s" % by, "origin": "supplied"} for i, (ent, at, v) in enumerate(rows)])
            conn.execute("COMMIT")
        except Exception:
            conn.execute("ROLLBACK")
            raise
    result = k.admit(conn, batch, learned_at)
    return {"field": name, "role": role, "admitted": result["admitted"], "held": result["held"]}


def _connector_for(stream, used):
    src = stream.source or ""
    for cid, hint in (("singer-protocol", "singer:"), ("airbyte-protocol", "airbyte:")):
        if src.startswith(hint) and cid in used:
            return cid
    ext = os.path.splitext(src.split("!")[0])[1].lower()
    want = {".csv": "csv-stdlib", ".tsv": "csv-stdlib", ".jsonl": "jsonl-stdlib", ".ndjson": "jsonl-stdlib",
            ".xlsx": "xlsx-openpyxl"}.get(ext)
    if want in used:
        return want
    return next((u for u in used if u.startswith(("arrow", "duckdb"))), used[0])


# ------------------------------------------------------------------------------------------------ CLI

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    p.add_argument("source")
    p.add_argument("out")
    p.add_argument("--store", help="a store whose dictionary the plan should reuse")
    for name in ("approve", "reject"):
        a = sub.add_parser(name)
        a.add_argument("mapping")
        a.add_argument("target")
        a.add_argument("--by", default="a person")
        if name == "approve":
            for opt in ("attr", "meaning", "type", "allowed", "blank-meaning", "role", "key-order"):
                a.add_argument("--" + opt)
    vw = sub.add_parser("view")
    vw.add_argument("mapping")
    vw.add_argument("stream")
    g = vw.add_mutually_exclusive_group()
    g.add_argument("--left-out", action="store_true")
    g.add_argument("--all", action="store_true")
    vw.add_argument("--limit", type=int, default=20)
    pr = sub.add_parser("promote")
    pr.add_argument("mapping")
    pr.add_argument("target")
    pr.add_argument("store")
    pr.add_argument("--by", default="a person")
    pr.add_argument("--learned-at", default=ioc.NOW)
    pr.add_argument("--field", choices=FIELD_ROLES)
    pr.add_argument("--sensitivity", choices=("public", "internal", "restricted"), default="restricted")
    pr.add_argument("--grain")
    pr.add_argument("--period-anchor")
    pr.add_argument("--additivity", choices=("additive", "non_additive"))
    pr.add_argument("--aggregation", choices=("sum", "count_distinct"))
    for opt in ("attr", "meaning", "type", "allowed", "blank-meaning"):
        pr.add_argument("--" + opt)
    lv = sub.add_parser("levels")
    lv.add_argument("mapping")
    lv.add_argument("--store")
    lo = sub.add_parser("load")
    lo.add_argument("source")
    lo.add_argument("mapping")
    lo.add_argument("store")
    lo.add_argument("--learned-at", default=ioc.NOW)
    args = ap.parse_args(argv)
    try:
        if args.cmd == "plan":
            os.makedirs(args.out, exist_ok=True)
            _used, streams = readers.open_source(args.source)
            path = os.path.join(args.out, "mapping.csv")
            previous = ioc.read_mapping(path)
            with contextlib.ExitStack() as stack:
                store = stack.enter_context(contextlib.closing(ioc.open_store(args.store))) if args.store else None
                rows = plan(streams, store, previous=previous)
            ioc.append_mapping(path, [r for r in rows if previous.get((r["stream"], r["column"])) != r])
            with open(os.path.join(args.out, "review.md"), "w", encoding="utf-8") as f:
                f.write(review_md(streams, rows, args.source))
            st = Counter(r["status"] for r in rows)
            print("planned %d columns in %d streams: %d approved (declared), %d proposed -> %s"
                  % (len(rows), len(streams), st["approved"], st["proposed"], path))
        elif args.cmd in ("approve", "reject"):
            ch = {} if args.cmd == "reject" else {"attr": args.attr, "meaning": args.meaning, "type": args.type,
                                                  "allowed": args.allowed, "blank_meaning": args.blank_meaning, "role": args.role,
                                                  "key_order": args.key_order}
            got = approve(args.mapping, args.target, by=args.by, status="approved" if args.cmd == "approve" else "rejected", **ch)
            print("%s %d column(s)" % (args.cmd + "d", len(got)))
        elif args.cmd == "view":
            cols, rows = view(args.mapping, args.stream, "all" if args.all else "left_out" if args.left_out else "approved")
            w = csv.writer(sys.stdout, lineterminator="\n")
            w.writerow(cols)
            for r in rows[:args.limit]:
                w.writerow([r[c] for c in cols])
        elif args.cmd == "promote":
            ch = {"attr": args.attr, "meaning": args.meaning, "type": args.type, "allowed": args.allowed,
                  "blank_meaning": args.blank_meaning}
            for r in promote(args.mapping, args.target, args.store, by=args.by, learned_at=args.learned_at,
                             field=args.field, aggregation=args.aggregation, sensitivity=args.sensitivity,
                             grain=args.grain, period_anchor=args.period_anchor, additivity=args.additivity, **ch):
                if "stream" in r:
                    print("%-24s %6d admitted  %4d held  from the delivery of %s" % (r["stream"], r["admitted"], r["held"], r["from_delivery"]))
                else:
                    print("field row: %s" % (r.get("note") or "%s (%s), %d admitted" % (r["field"], r["role"], r["admitted"])))
        elif args.cmd == "levels":
            for st, c, lvl in column_levels(args.mapping, args.store):
                print("%-24s %-28s %s" % (st, c, lvl))
        else:
            out = load(args.source, args.mapping, args.store, args.learned_at, out_dir=os.path.dirname(os.path.abspath(args.mapping)))
            for r in out:
                print("%-24s %5d records  %6d admitted  %4d held  %s" % (r["stream"], r["records"], r["admitted"], r["held"],
                                                                         ("left out: " + ", ".join(r["left_out"])) if r["left_out"] else ""))
    except (ioc.IORefused, k.Refusal) as e:
        print("refused: %s" % e, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
