#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Gearwell monthly close: row-driven pipeline from staging drop to rowapp tracker, rights audit, and semantic PMPM.

Usage:
    python modules/enterprise/enterprise.py --demo --out /tmp/gw-close
    python modules/enterprise/enterprise.py --staging path/to/gw/staging --month 2026-11 --out /tmp/gw-close
"""
import argparse
import csv
import datetime as dt
import hashlib
import html
import io
import json
import os
import re
import shutil
import sys
from decimal import Decimal, InvalidOperation

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
ROWS = os.path.join(HERE, "rows")
PACK = os.path.join(HERE, "pack")

for p in (os.path.join(REPO, "kernel"), os.path.join(REPO, "modules", "rights"), os.path.join(REPO, "apps", "rowapp"), HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import derpybase_mini as k  # noqa: E402
import rights as rt  # noqa: E402
import rowapp as ra  # noqa: E402
import runner as rn  # noqa: E402
import semantic_layer as sl  # noqa: E402

ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
VALID_RATE_CELLS = {
    "EBD-AGED-COMM", "EBD-AGED-HCBS", "EBD-DIS-COMM", "EBD-DIS-HCBS",
    "EBD-NF", "EBD-BLIND", "EBD-DUAL-NF", "EBD-DUAL-COMM", "EBD-DUAL-HCBS",
}
CARE_MANAGERS = ("user:cm01", "user:cm02", "user:cm03", "user:cm04")
DATA_HOLD_KINDS = {"bad_date_b31", "bad_id_b42", "bad_amount", "missing_rate_cell"}
ISSUE_PRIORITY = {
    "orphan_820": "P1",
    "bad_amount": "P1",
    "rate_cell_mismatch": "P2",
    "missing_820": "P2",
    "negative_recoupment": "P2",
    "late_death_b12": "P2",
    "bad_date_b31": "P2",
    "bad_id_b42": "P2",
    "missing_rate_cell": "P2",
    "duplicate_834": "P3",
    "retro_adjustment": "P3",
}


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _month_bounds(ym):
    year, month = map(int, ym.split("-"))
    start = dt.date(year, month, 1)
    nxt = dt.date(year + (month == 12), 1 if month == 12 else month + 1, 1)
    end = nxt - dt.timedelta(days=1)
    return start.isoformat(), end.isoformat()


def _is_iso_date(val):
    if not val or not ISO_DATE_RE.fullmatch(val):
        return False
    try:
        dt.date.fromisoformat(val)
        return True
    except ValueError:
        return False


def _assign_cm(medicaid_id, cm_map):
    if medicaid_id in cm_map:
        return cm_map[medicaid_id]
    digest = hashlib.sha256((medicaid_id or "unknown").encode("utf-8")).digest()
    return CARE_MANAGERS[digest[0] % len(CARE_MANAGERS)]


def install_enterprise_terms(conn, at):
    """Admit enterprise dictionary terms (ticket.*, close_step.*) and strict hold terms into the kernel store."""
    rows = []
    for t in rn.read_csv("terms.csv", ROWS):
        e = "term:" + t["attr"]
        rows += [
            {"entity": e, "attr": "meaning", "value": t["meaning"]},
            {"entity": e, "attr": "type", "value": t["type"]},
            {"entity": e, "attr": "owner", "value": "enterprise module"},
        ]
        if t.get("allowed"):
            rows.append({"entity": e, "attr": "allowed", "value": t["allowed"]})
        if t.get("blank_meaning"):
            rows.append({"entity": e, "attr": "blank_meaning", "value": t["blank_meaning"]})
    # Typed staging terms used so malformed 834/820 fields genuinely trigger kernel holds (HOLD-TYPE / HOLD-DOMAIN)
    rows += [
        {"entity": "term:stage.date_check", "attr": "meaning", "value": "ISO calendar date from 834 roster"},
        {"entity": "term:stage.date_check", "attr": "type", "value": "date"},
        {"entity": "term:stage.date_check", "attr": "owner", "value": "enterprise module"},
        {"entity": "term:stage.amount_check", "attr": "meaning", "value": "Decimal capitation amount from 820 remittance"},
        {"entity": "term:stage.amount_check", "attr": "type", "value": "decimal"},
        {"entity": "term:stage.amount_check", "attr": "owner", "value": "enterprise module"},
        {"entity": "term:stage.rate_cell_check", "attr": "meaning", "value": "Approved Gearwell rate cell code"},
        {"entity": "term:stage.rate_cell_check", "attr": "type", "value": "code"},
        {"entity": "term:stage.rate_cell_check", "attr": "allowed", "value": "|".join(sorted(VALID_RATE_CELLS))},
        {"entity": "term:stage.rate_cell_check", "attr": "owner", "value": "enterprise module"},
        {"entity": "term:stage.medicaid_id_check", "attr": "meaning", "value": "12-digit Medicaid identifier"},
        {"entity": "term:stage.medicaid_id_check", "attr": "type", "value": "integer"},
        {"entity": "term:stage.medicaid_id_check", "attr": "owner", "value": "enterprise module"},
    ]
    staged = [{"source_row": "ent-dict-%d" % i, "entity": r["entity"], "attr": r["attr"], "value": r["value"],
               "source": "enterprise module", "origin": "supplied"} for i, r in enumerate(rows)]
    k.stage(conn, "enterprise-dictionary", staged)
    k.admit(conn, "enterprise-dictionary", at, policy=rt.SCHEMA_POLICY)


def _add_anomaly(ctx, kind, member, medicaid_id, care_manager, rate_cell, amount_delta, reason, raw_bad_value=None):
    anomalies = ctx.setdefault("anomalies", [])
    aid = "ANOM-%s-%04d" % (ctx["close_month"].replace("-", ""), len(anomalies) + 1)
    anomalies.append({
        "anomaly_id": aid,
        "issue_kind": kind,
        "member": member or "Unknown Robot",
        "medicaid_id": medicaid_id or "",
        "care_manager": care_manager or CARE_MANAGERS[0],
        "rate_cell": rate_cell or "",
        "amount_delta": str(amount_delta),
        "priority": ISSUE_PRIORITY.get(kind, "P3"),
        "reason": reason,
        "needs_hold": kind in DATA_HOLD_KINDS,
        "raw_bad_value": raw_bad_value,
    })
    return aid


# ----------------------------------------------------------------- Step 1: receive_manifest
def receive_manifest(ctx):
    staging = ctx["staging_dir"]
    manifest_path = os.path.join(staging, "MANIFEST.csv")
    if not os.path.exists(manifest_path):
        ctx.setdefault("step_failures", []).append({"step": "receive_manifest", "reason": "MANIFEST.csv missing"})
        return False, "MANIFEST.csv missing in %s" % staging
    with open(manifest_path, newline="", encoding="utf-8-sig") as f:
        all_rows = list(csv.DictReader(f))
    ym = ctx["close_month"]
    month_rows = [r for r in all_rows if r.get("delivery_month") == ym]
    if not month_rows:
        ctx.setdefault("step_failures", []).append({"step": "receive_manifest", "reason": "no manifest entries for %s" % ym})
        return False, "no MANIFEST.csv entries for delivery_month %s" % ym

    feeds = {}
    for r in month_rows:
        fname = r["file"]
        fpath = os.path.join(staging, ym, fname)
        if not os.path.exists(fpath):
            msg = "missing staged file %s/%s (feed %s)" % (ym, fname, r["feed"])
            ctx.setdefault("step_failures", []).append({"step": "receive_manifest", "reason": msg})
            return False, msg
        actual_bytes = os.path.getsize(fpath)
        expected_bytes = int(r["bytes"])
        if actual_bytes != expected_bytes:
            msg = "byte-size mismatch on %s: expected %d, got %d" % (fname, expected_bytes, actual_bytes)
            ctx.setdefault("step_failures", []).append({"step": "receive_manifest", "reason": msg})
            return False, msg
        actual_sha = _sha256_file(fpath)
        if actual_sha != r["sha256"]:
            msg = "sha256 mismatch on %s: expected %s, got %s" % (fname, r["sha256"][:12], actual_sha[:12])
            ctx.setdefault("step_failures", []).append({"step": "receive_manifest", "reason": msg})
            return False, msg
        feeds[r["feed"]] = fpath

    for req_feed in ("MCD_ROSTER", "CAP_820"):
        if req_feed not in feeds:
            msg = "required feed %s missing from manifest for %s" % (req_feed, ym)
            ctx.setdefault("step_failures", []).append({"step": "receive_manifest", "reason": msg})
            return False, msg

    ctx["manifest_files"] = feeds
    ctx["manifest_count"] = len(month_rows)
    return True, "verified %d files and sha256 digests for %s" % (len(month_rows), ym)


# ----------------------------------------------------------------- Step 2: load_834_roster
def load_834_roster(ctx):
    feeds = ctx.get("manifest_files") or {}
    roster_path = feeds.get("MCD_ROSTER")
    if not roster_path or not os.path.exists(roster_path):
        ctx.setdefault("step_failures", []).append({"step": "load_834_roster", "reason": "MCD_ROSTER path missing"})
        return False, "MCD_ROSTER file unavailable"

    # Load care-manager assignments from CARE_MGMT feed when present
    cm_map = {}
    cm_path = feeds.get("CARE_MGMT")
    if cm_path and os.path.exists(cm_path):
        with open(cm_path, newline="", encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                mid = (r.get("member_medicaid_id") or "").strip()
                cm = (r.get("care_manager_id") or "").strip().lower()
                if mid and cm:
                    p = "user:" + cm
                    if p in CARE_MANAGERS:
                        cm_map[mid] = p
    ctx["cm_map"] = cm_map

    # Detect UTF-8 BOM (B42 tell)
    with open(roster_path, "rb") as fb:
        has_bom = fb.read(3) == b"\xef\xbb\xbf"
    ctx["roster_had_bom"] = has_bom

    m_start, m_end = _month_bounds(ctx["close_month"])
    roster = {}
    seen_ids = set()
    rows_read = 0
    with open(roster_path, newline="", encoding="utf-8-sig") as f:
        for idx, r in enumerate(csv.DictReader(f), 1):
            rows_read += 1
            raw_id = (r.get("medicaid_id") or "").strip()
            name = ("%s %s" % ((r.get("first_name") or "").strip(), (r.get("last_name") or "").strip())).strip() or "Robot #%d" % idx
            cm = _assign_cm(raw_id, cm_map)
            rc = (r.get("rate_cell") or "").strip()
            elig_start = (r.get("eligibility_start") or "").strip()
            elig_end = (r.get("eligibility_end") or "").strip()
            dob = (r.get("dob") or "").strip()
            death = (r.get("death_date") or "").strip()

            row_blocked = False
            if not raw_id.isdigit() or len(raw_id) != 12:
                _add_anomaly(ctx, "bad_id_b42", name, raw_id, cm, rc, "0.00",
                             "834 row %d has invalid or stripped-zero medicaid_id %r" % (idx, raw_id),
                             raw_bad_value=raw_id or "MISSING")
                row_blocked = True

            for label, dval in (("dob", dob), ("eligibility_start", elig_start), ("eligibility_end", elig_end), ("death_date", death)):
                if not dval:
                    continue
                if label == "eligibility_end" and dval == "9999-12-31":
                    continue
                if not _is_iso_date(dval):
                    _add_anomaly(ctx, "bad_date_b31", name, raw_id, cm, rc, "0.00",
                                 "834 row %d has non-ISO %s=%r (B31 date shift)" % (idx, label, dval),
                                 raw_bad_value=dval)
                    row_blocked = True

            if not rc or rc not in VALID_RATE_CELLS:
                _add_anomaly(ctx, "missing_rate_cell", name, raw_id, cm, rc, "0.00",
                             "834 row %d has missing or unknown rate_cell %r" % (idx, rc),
                             raw_bad_value=rc or "BLANK")
                row_blocked = True

            if raw_id and raw_id in seen_ids:
                _add_anomaly(ctx, "duplicate_834", name, raw_id, cm, rc, "0.00",
                             "duplicate medicaid_id %s on 834 full roster (row %d)" % (raw_id, idx))
                continue
            if raw_id:
                seen_ids.add(raw_id)

            if death and _is_iso_date(death) and death <= m_end and (not elig_end or elig_end >= m_start):
                _add_anomaly(ctx, "late_death_b12", name, raw_id, cm, rc, "0.00",
                             "active 834 row carries death_date=%s on or before %s (B12)" % (death, m_end))

            if row_blocked:
                continue

            active = (elig_start <= m_end) and (not elig_end or elig_end >= m_start)
            roster[raw_id] = {
                "medicaid_id": raw_id,
                "member": name,
                "rate_cell": rc,
                "care_manager": cm,
                "eligibility_start": elig_start,
                "eligibility_end": elig_end,
                "death_date": death,
                "active": active,
            }

    ctx["roster"] = roster
    ctx["roster_rows_read"] = rows_read
    active_count = sum(1 for v in roster.values() if v["active"])
    return True, "loaded %d roster rows (%d active, %d anomalies so far)" % (rows_read, active_count, len(ctx.get("anomalies", [])))


# ----------------------------------------------------------------- Step 3: reconcile_820
def reconcile_820(ctx):
    feeds = ctx.get("manifest_files") or {}
    cap_path = feeds.get("CAP_820")
    if not cap_path or not os.path.exists(cap_path):
        ctx.setdefault("step_failures", []).append({"step": "reconcile_820", "reason": "CAP_820 path missing"})
        return False, "CAP_820 file unavailable"

    ym = ctx["close_month"]
    m_start, _ = _month_bounds(ym)
    roster = ctx.get("roster") or {}
    cm_map = ctx.get("cm_map") or {}

    reconciled_caps = []
    paid_current_members = set()
    rows_read = 0
    with open(cap_path, newline="", encoding="utf-8-sig") as f:
        for idx, r in enumerate(csv.DictReader(f), 1):
            rows_read += 1
            rem_id = (r.get("remittance_id") or ("REM%06d" % idx)).strip()
            mid = (r.get("medicaid_id") or "").strip()
            rc = (r.get("rate_cell") or "").strip()
            cov_mo = (r.get("coverage_month") or "").strip()
            pay_mo = (r.get("payment_month") or ym).strip()
            tx_date = (r.get("transaction_date") or (ym + "-05")).strip()
            adj_reason = (r.get("adjustment_reason") or "").strip()
            raw_amt = (r.get("capitation_amount") or "").strip()

            m_rec = roster.get(mid)
            member_label = m_rec["member"] if m_rec else ("Robot %s" % mid if mid else "Unknown Robot")
            cm = m_rec["care_manager"] if m_rec else _assign_cm(mid, cm_map)

            try:
                amt = Decimal(raw_amt)
                if not amt.is_finite():
                    raise InvalidOperation
            except (InvalidOperation, ValueError):
                _add_anomaly(ctx, "bad_amount", member_label, mid, cm, rc, "0.00",
                             "820 remittance %s has non-numeric capitation_amount %r" % (rem_id, raw_amt),
                             raw_bad_value=raw_amt or "BLANK")
                continue

            if amt == 0:
                _add_anomaly(ctx, "bad_amount", member_label, mid, cm, rc, "0.00",
                             "820 remittance %s has zero capitation_amount" % rem_id,
                             raw_bad_value="0")
                continue

            if amt < 0:
                _add_anomaly(ctx, "negative_recoupment", member_label, mid, cm, rc, str(amt),
                             "820 remittance %s is a negative recoupment (%s) for coverage %s (%s)" % (
                                 rem_id, amt, cov_mo, adj_reason or "no reason code"))
                continue

            if m_rec is None or not m_rec["active"]:
                _add_anomaly(ctx, "orphan_820", member_label, mid, cm, rc, str(amt),
                             "820 remittance %s paid $%s for medicaid_id %s not active on %s 834 roster" % (rem_id, amt, mid, ym))
                continue

            if cov_mo != ym or adj_reason:
                _add_anomaly(ctx, "retro_adjustment", member_label, mid, cm, rc, str(amt),
                             "820 remittance %s is a retro adjustment for coverage_month %s (paid in %s; %s)" % (
                                 rem_id, cov_mo, pay_mo, adj_reason or "prior period"))
                continue

            if rc != m_rec["rate_cell"]:
                _add_anomaly(ctx, "rate_cell_mismatch", member_label, mid, cm, rc, str(amt),
                             "820 rate_cell %s disagrees with 834 roster rate_cell %s on %s" % (rc, m_rec["rate_cell"], rem_id))
                continue

            paid_current_members.add(mid)
            reconciled_caps.append({
                "remittance_id": rem_id,
                "medicaid_id": mid,
                "member": member_label,
                "rate_cell": rc,
                "coverage_month": cov_mo,
                "transaction_date": tx_date if _is_iso_date(tx_date) else (ym + "-05"),
                "capitation_amount": amt,
                "care_manager": cm,
            })

    # Active roster members with no current-month 820 capitation
    for mid, m_rec in sorted(roster.items()):
        if not m_rec["active"]:
            continue
        if m_rec["death_date"] and _is_iso_date(m_rec["death_date"]) and m_rec["death_date"] < m_start:
            continue
        if mid not in paid_current_members:
            _add_anomaly(ctx, "missing_820", m_rec["member"], mid, m_rec["care_manager"], m_rec["rate_cell"], "0.00",
                         "active 834 member %s (%s) has no %s 820 capitation remittance" % (m_rec["member"], mid, ym))

    ctx["reconciled_caps"] = reconciled_caps
    ctx["cap_rows_read"] = rows_read
    return True, "reconciled %d 820 rows (%d clean current-month payments, %d total anomalies)" % (
        rows_read, len(reconciled_caps), len(ctx.get("anomalies", [])))


# ----------------------------------------------------------------- Step 4: emit_exceptions
def emit_exceptions(ctx):
    conn = ctx["conn"]
    at = ctx["at"]
    ym = ctx["close_month"]
    anomalies = ctx.get("anomalies", [])

    ticket_rows = []
    ticket_ids = set()
    hold_ids = set()
    hold_stage = []

    for a in anomalies:
        aid = a["anomaly_id"]
        ent = "ticket:" + aid.lower()
        status = "Held" if a["needs_hold"] else "New"
        for attr, val in (
            ("ticket.close_month", ym),
            ("ticket.issue_kind", a["issue_kind"]),
            ("ticket.member", a["member"]),
            ("ticket.medicaid_id", a["medicaid_id"] or "missing"),
            ("ticket.care_manager", a["care_manager"]),
            ("ticket.rate_cell", a["rate_cell"] or "none"),
            ("ticket.amount_delta", a["amount_delta"]),
            ("ticket.status", status),
            ("ticket.priority", a["priority"]),
            ("ticket.reason", a["reason"]),
            ("ticket.anomaly_id", aid),
        ):
            ticket_rows.append({"entity": ent, "attr": attr, "value": val})
        ticket_ids.add(aid)

        if a["needs_hold"]:
            bad_val = a.get("raw_bad_value") or "INVALID"
            if a["issue_kind"] == "bad_date_b31":
                h_attr, h_code = "stage.date_check", "HOLD-BAD-DATE-B31"
            elif a["issue_kind"] == "bad_amount":
                h_attr, h_code = "stage.amount_check", "HOLD-BAD-AMOUNT"
            elif a["issue_kind"] == "missing_rate_cell":
                h_attr, h_code = "stage.rate_cell_check", "HOLD-UNKNOWN-RATE-CELL"
            else:
                h_attr, h_code = "stage.medicaid_id_check", "HOLD-BAD-ID-B42"
            hold_stage.append({
                "source_row": "hold-" + aid,
                "entity": "hold:" + aid.lower(),
                "attr": h_attr,
                "value": bad_val,
                "source": "gearwell-close-%s" % ym,
                "origin": "observed",
                "code": h_code,
                "reason": a["reason"],
            })
            hold_ids.add(aid)

    if ticket_rows:
        rt.load_data(conn, "close-tickets-" + ym, ticket_rows, at, source="gearwell-reconcile")

    holds_opened = 0
    if hold_stage:
        res = k.admit(conn, "close-holds-" + ym, at, engine_holds=hold_stage)
        holds_opened = res.get("held", 0)
        if holds_opened < len(hold_stage):
            return False, "expected %d kernel holds for data-integrity busters, got %d" % (len(hold_stage), holds_opened)

    # Zero-vanish accounting check (explicit hook allows known-bad test to prove vanished anomalies fail)
    drop_hook = ctx.get("_drop_anomaly_ids") or set()
    accounted = (ticket_ids | hold_ids) - set(drop_hook)
    expected = {a["anomaly_id"] for a in anomalies}
    vanished = sorted(expected - accounted)
    ctx["ledger"] = {
        "anomalies": len(anomalies),
        "tickets": len(ticket_ids - set(drop_hook)),
        "kernel_holds": holds_opened,
        "step_failures": len(ctx.get("step_failures", [])),
        "vanished": vanished,
    }
    if vanished:
        return False, "%d anomalies vanished without ticket, hold, or failure: %s" % (len(vanished), ", ".join(vanished[:5]))

    ctx["ticket_entities"] = sorted({"ticket:" + a["anomaly_id"].lower() for a in anomalies})
    return True, "0 vanished: %d tickets admitted, %d kernel holds opened" % (len(ticket_ids), holds_opened)


# ----------------------------------------------------------------- Step 5: enforce_rights
def verify_rights_zero_leaks(conn, at, on, anomalies, tamper_fn=None):
    """Exhaustively verify every principal against rights.Rights and rights.read. Returns (leaks_list, summary_dict)."""
    snap = rt.Rights(conn, known_at=at, on=on)
    by_ent = {"ticket:" + a["anomaly_id"].lower(): a for a in anomalies}
    all_ents = set(by_ent)
    leaks = []
    summary = {}

    principals = [
        ("user:clara_gear", "all_unmasked"),
        ("user:owen_latch", "all_unmasked"),
        ("user:cm01", "own_unmasked"),
        ("user:cm02", "own_unmasked"),
        ("user:cm03", "own_unmasked"),
        ("user:cm04", "own_unmasked"),
        ("user:kestrel", "all_masked"),
        ("agent:triage_bot", "all_masked"),
        ("user:piston_admin", "none"),
        ("user:rust_outsider", "none"),
    ]

    for p, mode in principals:
        vis = {e for e, d in snap.visible(p, "ticket").items() if d["visible"]}
        res = rt.read(conn, p, "ticket", "tickets", at, on=on)
        rows = res["rows"]
        if tamper_fn:
            rows = tamper_fn(p, rows)
        read_ids = {r["entity"] for r in rows}
        if read_ids != vis:
            leaks.append("%s: read() ids (%d) != Rights.visible() (%d)" % (p, len(read_ids), len(vis)))

        if mode == "none":
            if vis or rows:
                leaks.append("%s must see 0 tickets, saw %d" % (p, len(rows)))
        elif mode == "own_unmasked":
            want = {e for e, a in by_ent.items() if a["care_manager"] == p}
            if vis != want:
                leaks.append("%s saw wrong ticket set (got %d, want %d)" % (p, len(vis), len(want)))
            for r in rows:
                if r.get("ticket.care_manager") != p:
                    leaks.append("%s leaked ticket %s belonging to %s" % (p, r["entity"], r.get("ticket.care_manager")))
                if str(r.get("ticket.member") or "").startswith("•••"):
                    leaks.append("%s saw masked member on own ticket %s" % (p, r["entity"]))
        elif mode == "all_masked":
            if vis != all_ents:
                leaks.append("%s expected %d masked tickets, saw %d" % (p, len(all_ents), len(vis)))
            col_member = snap.column(p, "ticket", "ticket.member")["treatment"]
            col_mid = snap.column(p, "ticket", "ticket.medicaid_id")["treatment"]
            if col_member != "mask" or col_mid != "mask":
                leaks.append("%s column treatment not mask (member=%s, medicaid_id=%s)" % (p, col_member, col_mid))
            for r in rows:
                orig = by_ent.get(r["entity"], {})
                want_m = rt._mask(orig.get("member"))
                want_id = rt._mask(orig.get("medicaid_id") or "missing")
                if r.get("ticket.member") != want_m:
                    leaks.append("%s leaked unmasked member on %s: %r (want %r)" % (p, r["entity"], r.get("ticket.member"), want_m))
                if orig.get("member") and orig["member"] == r.get("ticket.member"):
                    leaks.append("%s saw raw member name on %s" % (p, r["entity"]))
                if r.get("ticket.medicaid_id") != want_id:
                    leaks.append("%s leaked unmasked medicaid_id on %s: %r (want %r)" % (p, r["entity"], r.get("ticket.medicaid_id"), want_id))
        elif mode == "all_unmasked":
            if vis != all_ents:
                leaks.append("%s expected %d tickets, saw %d" % (p, len(all_ents), len(vis)))
            for r in rows:
                if str(r.get("ticket.member") or "").startswith("•••"):
                    leaks.append("%s saw masked member on %s" % (p, r["entity"]))

        summary[p] = {"mode": mode, "visible": len(rows),
                      "member_treatment": snap.column(p, "ticket", "ticket.member")["treatment"],
                      "medicaid_id_treatment": snap.column(p, "ticket", "ticket.medicaid_id")["treatment"]}

    return leaks, summary


def enforce_rights(ctx):
    conn = ctx["conn"]
    at = ctx["at"]
    on = ctx["close_month"] + "-10"
    rights_rows = rn.read_csv("rights.csv", ROWS)

    # First admit and approve piston_admin's set_rights grant using bootstrap user:sam (four-eyes),
    # then Owen Latch proposes all remaining Gearwell rights rows and Piston Root approves them (four-eyes).
    piston_rows = [r for r in rights_rows if r["entity"] in ("user:piston_admin", "grp:admins", "edge:gw-piston-admin", "grant:gw-piston-rights")]
    other_rows = [r for r in rights_rows if r not in piston_rows]

    rt.propose_and_approve(conn, "gw-rights-admin", piston_rows, at, "user:owen_latch", "user:sam", at)
    rt.propose_and_approve(conn, "gw-rights-close", other_rows, at, "user:owen_latch", "user:piston_admin", at)

    leaks, summary = verify_rights_zero_leaks(conn, at, on, ctx.get("anomalies", []), tamper_fn=ctx.get("_tamper_read"))
    ctx["rights_summary"] = summary
    ctx["rights_leaks"] = leaks
    if leaks:
        return False, "%d rights leaks detected: %s" % (len(leaks), "; ".join(leaks[:3]))
    return True, "0 leaks across %d principals (care managers isolated; contractors masked; admin sees 0)" % len(summary)


# ----------------------------------------------------------------- Step 6: refresh_pmpm + rowapp build
def _build_semantic_pmpm(ctx):
    ym = ctx["close_month"]
    at = ctx["at"]
    caps = ctx.get("reconciled_caps") or []
    roster = ctx.get("roster") or {}
    m_start, _ = _month_bounds(ym)
    active_roster = [v for v in roster.values()
                     if v["active"] and not (v["death_date"] and _is_iso_date(v["death_date"]) and v["death_date"] < m_start)]

    sconn = k.connect(":memory:")
    sl.install(sconn, at)
    model_rows = [
        # Core terms
        ("term:cap_amount", "meaning", "Reconciled 820 capitation paid in USD"),
        ("term:cap_amount", "type", "decimal"), ("term:cap_amount", "unit", "USD"), ("term:cap_amount", "owner", "gearwell"),
        ("term:rate_cell_key", "meaning", "Foreign key to conformed rate_cell entity"),
        ("term:rate_cell_key", "type", "text"), ("term:rate_cell_key", "owner", "gearwell"),
        ("term:rate_cell_code", "meaning", "Gearwell Medicaid rate cell code"),
        ("term:rate_cell_code", "type", "text"), ("term:rate_cell_code", "owner", "gearwell"),
        ("term:pay_date", "meaning", "820 coverage anchor date"),
        ("term:pay_date", "type", "date"), ("term:pay_date", "owner", "gearwell"),
        ("term:elig_date", "meaning", "Active enrollment anchor date"),
        ("term:elig_date", "type", "date"), ("term:elig_date", "owner", "gearwell"),
        ("term:mm_key", "meaning", "Active member-month identifier"),
        ("term:mm_key", "type", "text"), ("term:mm_key", "owner", "gearwell"),
        # Measure terms
        ("term:capitation_paid", "meaning", "Total reconciled 820 capitation paid"),
        ("term:capitation_paid", "type", "decimal"), ("term:capitation_paid", "unit", "USD"),
        ("term:capitation_paid", "grain", "remittance"), ("term:capitation_paid", "period_anchor", "pay_date"),
        ("term:capitation_paid", "owner", "gearwell"),
        ("term:member_months", "meaning", "Count of distinct active 834 member-months"),
        ("term:member_months", "type", "integer"), ("term:member_months", "unit", "member-months"),
        ("term:member_months", "grain", "member-month"), ("term:member_months", "period_anchor", "elig_date"),
        ("term:member_months", "owner", "gearwell"),
        ("term:pmpm", "meaning", "Reconciled capitation paid per active member-month"),
        ("term:pmpm", "type", "decimal"), ("term:pmpm", "unit", "USD/member-month"),
        ("term:pmpm", "grain", "rate cell and month"), ("term:pmpm", "period_anchor", "pay_date"),
        ("term:pmpm", "owner", "gearwell"),
        # Conformed dimension & role-playing month terms
        ("term:rate_cell", "meaning", "Conformed Gearwell rate cell dimension"),
        ("term:rate_cell", "type", "text"), ("term:rate_cell", "owner", "gearwell"),
        ("term:cap_month", "meaning", "Capitation coverage month"),
        ("term:cap_month", "type", "text"), ("term:cap_month", "owner", "gearwell"),
        ("term:elig_month", "meaning", "Roster coverage month"),
        ("term:elig_month", "type", "text"), ("term:elig_month", "owner", "gearwell"),
        # Join edges from both fact kinds to conformed kind:rcdim
        ("edge:join-cap-rcdim", "from", "kind:gw_cap"), ("edge:join-cap-rcdim", "kind", sl.P + "joins"),
        ("edge:join-cap-rcdim", "to", "kind:rcdim"), ("edge:join-cap-rcdim", "join_from", "rate_cell_key"),
        ("edge:join-cap-rcdim", "cardinality", "many_to_one"), ("edge:join-cap-rcdim", "rule", "capitation to rate cell"),
        ("edge:join-elig-rcdim", "from", "kind:gw_elig"), ("edge:join-elig-rcdim", "kind", sl.P + "joins"),
        ("edge:join-elig-rcdim", "to", "kind:rcdim"), ("edge:join-elig-rcdim", "join_from", "rate_cell_key"),
        ("edge:join-elig-rcdim", "cardinality", "many_to_one"), ("edge:join-elig-rcdim", "rule", "enrollment to rate cell"),
        # Semantic fields
        ("field:capitation_paid", "label", "Capitation paid"), ("field:capitation_paid", "role", "measure"),
        ("field:capitation_paid", "entity_kind", "gw_cap"), ("field:capitation_paid", "source_attr", "cap_amount"),
        ("field:capitation_paid", "transform", "none"), ("field:capitation_paid", "aggregation", "sum"),
        ("field:capitation_paid", "additivity", "additive"), ("field:capitation_paid", "sensitivity", "internal"),
        ("field:member_months", "label", "Member months"), ("field:member_months", "role", "measure"),
        ("field:member_months", "entity_kind", "gw_elig"), ("field:member_months", "source_attr", "mm_key"),
        ("field:member_months", "transform", "none"), ("field:member_months", "aggregation", "count_distinct"),
        ("field:member_months", "additivity", "additive"), ("field:member_months", "sensitivity", "internal"),
        ("field:pmpm", "label", "PMPM"), ("field:pmpm", "role", "measure"),
        ("field:pmpm", "entity_kind", "gw_cap"), ("field:pmpm", "source_attr", "cap_amount"),
        ("field:pmpm", "transform", "none"), ("field:pmpm", "aggregation", "ratio"),
        ("field:pmpm", "ratio_of", "capitation_paid|member_months"),
        ("field:pmpm", "additivity", "non_additive"), ("field:pmpm", "sensitivity", "internal"),
        ("field:rate_cell", "label", "Rate cell"), ("field:rate_cell", "role", "dimension"),
        ("field:rate_cell", "entity_kind", "rcdim"), ("field:rate_cell", "source_attr", "rate_cell_code"),
        ("field:rate_cell", "transform", "none"), ("field:rate_cell", "sensitivity", "internal"),
        ("field:cap_month", "label", "Capitation month"), ("field:cap_month", "role", "dimension"),
        ("field:cap_month", "entity_kind", "gw_cap"), ("field:cap_month", "source_attr", "pay_date"),
        ("field:cap_month", "transform", "month"), ("field:cap_month", "role_play", "coverage_month"),
        ("field:cap_month", "sensitivity", "internal"),
        ("field:elig_month", "label", "Roster month"), ("field:elig_month", "role", "dimension"),
        ("field:elig_month", "entity_kind", "gw_elig"), ("field:elig_month", "source_attr", "elig_date"),
        ("field:elig_month", "transform", "month"), ("field:elig_month", "role_play", "coverage_month"),
        ("field:elig_month", "sensitivity", "internal"),
        # S0 tall surface contract
        ("surface:tall", "tier", "S0"), ("surface:tall", "form", "tall"), ("surface:tall", "sql_object", "store"),
        ("surface:tall", "covers", "*"), ("surface:tall", "covers_kinds", "*"), ("surface:tall", "built_at", "live"),
        ("surface:tall", "clocks", "both"), ("surface:tall", "approval_filter", "approved"),
        ("surface:tall", "keeps_holds", "yes"), ("surface:tall", "audience", "restricted"),
        ("surface:tall", "assumes", ""), ("surface:tall", "witness", "passed"),
    ]
    sl.admit_rows(sconn, "gw-sem-model", model_rows, at)

    fact_rows = []
    seen_rc = set()
    for c in caps:
        rc = c["rate_cell"]
        rc_ent = "rcdim:" + rc
        if rc not in seen_rc:
            seen_rc.add(rc)
            fact_rows.append((rc_ent, "rate_cell_code", rc))
        e = "gw_cap:%s" % c["remittance_id"]
        fact_rows += [
            (e, "cap_amount", str(c["capitation_amount"])),
            (e, "rate_cell_key", rc_ent),
            (e, "pay_date", m_start),
        ]
    for m in active_roster:
        rc = m["rate_cell"]
        rc_ent = "rcdim:" + rc
        if rc not in seen_rc:
            seen_rc.add(rc)
            fact_rows.append((rc_ent, "rate_cell_code", rc))
        e = "gw_elig:%s_%s" % (m["medicaid_id"], ym)
        fact_rows += [
            (e, "mm_key", "%s|%s" % (m["medicaid_id"], ym)),
            (e, "rate_cell_key", rc_ent),
            (e, "elig_date", m_start),
        ]
    if fact_rows:
        sl.admit_rows(sconn, "gw-sem-facts", fact_rows, at, origin="observed", source="gearwell-close")

    by_rc = sl.plan(sconn, {"measures": ["pmpm"], "dimensions": ["rate_cell"], "filters": {"coverage_month": ym}})
    overall = sl.plan(sconn, {"measures": ["pmpm"], "dimensions": [], "filters": {"coverage_month": ym}})
    return sconn, by_rc, overall


def _render_pmpm_html(ym, by_rc, overall, ledger, rights_summary):
    rows_html = []
    for r in sorted(by_rc.get("rows", []), key=lambda x: -(x.get("capitation_paid") or 0)):
        rc = html.escape(str(r.get("rate_cell", "")))
        cap = r.get("capitation_paid") or 0
        mm = r.get("member_months") or 0
        pmpm = r.get("pmpm") or 0
        rows_html.append(
            "<tr><td>{}</td><td class='n'>{:,d}</td><td class='n'>${:,.2f}</td><td class='n'>${:,.2f}</td></tr>".format(
                rc, int(mm), float(cap), float(pmpm))
        )
    tot = (overall.get("rows") or [{}])[0]
    tot_mm = tot.get("member_months") or 0
    tot_cap = tot.get("capitation_paid") or 0
    tot_pmpm = tot.get("pmpm") or 0
    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Gearwell PMPM View · {ym}</title>
<style>
body{{font-family:system-ui,sans-serif;background:#0f172a;color:#e2e8f0;margin:0;padding:24px}}
.wrap{{max-width:920px;margin:0 auto}}
h1{{margin:0 0 6px;font-size:24px;color:#5eead4}}
.sub{{color:#94a3b8;font-size:13px;margin-bottom:20px}}
.cards{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:20px}}
.card{{background:#1e293b;border:1px solid #334155;border-radius:10px;padding:14px}}
.k{{font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:#94a3b8}}
.v{{font-size:22px;font-weight:700;margin-top:4px;color:#f8fafc}}
table{{width:100%;border-collapse:collapse;background:#1e293b;border-radius:10px;overflow:hidden}}
th,td{{padding:10px 14px;border-bottom:1px solid #334155;font-size:14px;text-align:left}}
th{{background:#0f172a;color:#94a3b8;font-size:12px;text-transform:uppercase}}
td.n,th.n{{text-align:right;font-variant-numeric:tabular-nums}}
.foot{{margin-top:16px;font-size:12px;color:#94a3b8}}
</style></head><body><div class="wrap">
<h1>Gearwell Integrated Care · PMPM View ({ym})</h1>
<div class="sub">Answered by <code>kernel/semantic_layer.plan()</code> stitched ratio (<code>capitation_paid / member_months</code>) · Receipt <code>{receipt}</code> · Invented robot health plan</div>
<div class="cards">
  <div class="card"><div class="k">Overall PMPM</div><div class="v">${tot_pmpm:,.2f}</div></div>
  <div class="card"><div class="k">Reconciled Capitation</div><div class="v">${tot_cap:,.2f}</div></div>
  <div class="card"><div class="k">Active Member-Months</div><div class="v">{tot_mm:,}</div></div>
  <div class="card"><div class="k">Vanished Anomalies / Leaks</div><div class="v">{vanished} / {leaks}</div></div>
</div>
<table><thead><tr><th>Rate Cell</th><th class="n">Member-Months</th><th class="n">Capitation Paid</th><th class="n">PMPM</th></tr></thead>
<tbody>{rows}</tbody></table>
<div class="foot">Zero-vanish ledger: {anomalies} anomalies -> {tickets} tracker tickets, {holds} kernel holds, {vanished} vanished. Rights audited across {principals} principals with 0 leaks.</div>
</div></body></html>
""".format(
        ym=html.escape(ym),
        receipt=html.escape(str(by_rc.get("receipt", ""))),
        tot_pmpm=tot_pmpm,
        tot_cap=tot_cap,
        tot_mm=tot_mm,
        vanished=len(ledger.get("vanished", [])),
        leaks=0,
        rows="\n".join(rows_html),
        anomalies=ledger.get("anomalies", 0),
        tickets=ledger.get("tickets", 0),
        holds=ledger.get("kernel_holds", 0),
        principals=len(rights_summary),
    )


def _write_and_build_rowapp(ctx, by_rc, overall):
    out_dir = ctx.get("out_dir")
    if not out_dir:
        return None
    pack_out = os.path.join(out_dir, "tracker_pack")
    os.makedirs(pack_out, exist_ok=True)
    for fname in ("app.csv", "dictionary.csv", "rules.csv", "computed.csv", "views.csv", "docs.csv"):
        shutil.copy2(os.path.join(PACK, fname), os.path.join(pack_out, fname))

    ym = ctx["close_month"]
    at = ctx["at"]
    t_stamp = at[:16]
    rows = []

    def add(batch, entity, attr, value, source="gearwell-close", origin="observed"):
        rows.append({
            "batch": batch, "learned_at": t_stamp, "entity": entity, "attr": attr,
            "value": str(value), "source": source, "origin": origin, "valid_from": "",
        })

    for p, hrs in (("P1", 8), ("P2", 24), ("P3", 72), ("P4", 120)):
        add("01-setup", "sla:" + p, "kind", "sla", "close policy", "supplied")
        add("01-setup", "sla:" + p, "name", p, "close policy", "supplied")
        add("01-setup", "sla:" + p, "target_hours", hrs, "close policy", "supplied")

    for cm, label in (("user:cm01", "Bolt Mercer (CM01)"), ("user:cm02", "Rivet Solis (CM02)"),
                      ("user:cm03", "Sprocket Vale (CM03)"), ("user:cm04", "Toggle Vance (CM04)")):
        aid = "agent:" + cm.split(":")[1]
        add("01-setup", aid, "kind", "agent", "gearwell roster", "supplied")
        add("01-setup", aid, "name", label, "gearwell roster", "supplied")
        add("01-setup", aid, "team", "Care Management", "gearwell roster", "supplied")

    tot = (overall.get("rows") or [{}])[0]
    ledger = ctx.get("ledger") or {}
    run_ent = "close_run:" + ym
    add("02-close", run_ent, "kind", "close_run")
    add("02-close", run_ent, "title", "Gearwell Monthly Close %s" % ym)
    add("02-close", run_ent, "close_month", ym)
    add("02-close", run_ent, "status", "Waiting Signoff")
    add("02-close", run_ent, "receipt", by_rc.get("receipt", ""))
    add("02-close", run_ent, "summary",
        "Verified %d staged files, loaded %d roster rows, reconciled %d capitation rows -> %d active member-months, $%s capitation, $%s PMPM. Zero-vanish ledger: %d anomalies -> %d tickets, %d kernel holds, 0 vanished. Rights audit: 0 leaks." % (
            ctx.get("manifest_count", 0), ctx.get("roster_rows_read", 0), ctx.get("cap_rows_read", 0),
            tot.get("member_months") or 0, tot.get("capitation_paid") or 0, tot.get("pmpm") or 0,
            ledger.get("anomalies", 0), ledger.get("tickets", 0), ledger.get("kernel_holds", 0)))

    for r in by_rc.get("rows", []):
        rc = str(r.get("rate_cell", "UNKNOWN"))
        ent = "rate_cell_summary:" + rc.lower().replace("-", "_")
        add("03-pmpm", ent, "kind", "rate_cell_summary", "semantic_layer")
        add("03-pmpm", ent, "name", rc, "semantic_layer")
        add("03-pmpm", ent, "member_months", r.get("member_months") or 0, "semantic_layer")
        add("03-pmpm", ent, "capitation_paid", r.get("capitation_paid") or 0, "semantic_layer")
        add("03-pmpm", ent, "pmpm", r.get("pmpm") or 0, "semantic_layer")
        add("03-pmpm", ent, "receipt", by_rc.get("receipt", ""), "semantic_layer")

    for a in ctx.get("anomalies", []):
        tid = "ticket:" + a["anomaly_id"].lower()
        cm_agent = "agent:" + a["care_manager"].split(":")[1]
        add("04-tickets", tid, "kind", "ticket")
        add("04-tickets", tid, "title", "%s · %s" % (a["issue_kind"], a["anomaly_id"]))
        add("04-tickets", tid, "status", "Held" if a["needs_hold"] else "New")
        add("04-tickets", tid, "priority", a["priority"])
        add("04-tickets", tid, "issue_kind", a["issue_kind"])
        add("04-tickets", tid, "member", a["member"])
        add("04-tickets", tid, "medicaid_id", a["medicaid_id"] or "missing")
        add("04-tickets", tid, "care_manager", a["care_manager"])
        add("04-tickets", tid, "rate_cell", a["rate_cell"] or "none")
        add("04-tickets", tid, "amount_delta", a["amount_delta"])
        add("04-tickets", tid, "reason", a["reason"])
        add("04-tickets", tid, "anomaly_id", a["anomaly_id"])
        add("04-tickets", tid, "assignee", cm_agent)
        add("04-tickets", tid, "opened", t_stamp)
        # Links for computed counts
        eid1 = "edge:in-close-" + a["anomaly_id"].lower()
        add("04-tickets", eid1, "from", tid)
        add("04-tickets", eid1, "kind", "in_close")
        add("04-tickets", eid1, "to", run_ent)
        eid2 = "edge:assigned-" + a["anomaly_id"].lower()
        add("04-tickets", eid2, "from", tid)
        add("04-tickets", eid2, "kind", "assigned_to")
        add("04-tickets", eid2, "to", cm_agent)

    with open(os.path.join(pack_out, "rows.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["batch", "learned_at", "entity", "attr", "value", "source", "origin", "valid_from"])
        w.writeheader()
        w.writerows(rows)

    conn_ra, data = ra.build(pack_out)
    try:
        app_html = ra.write_page(pack_out, data)
    finally:
        conn_ra.close()
    return {"app_html": app_html, "store_rows": len(data["store"]), "holds": len(data["holds"]),
            "docs": list((data.get("docs") or {}).keys())}


def refresh_pmpm(ctx):
    sconn, by_rc, overall = _build_semantic_pmpm(ctx)
    if by_rc.get("status") != "answered" or overall.get("status") != "answered":
        return False, "semantic_layer refused PMPM query: by_rc=%s overall=%s" % (by_rc.get("status"), overall.get("status"))
    ctx["pmpm"] = {
        "by_rate_cell": by_rc["rows"],
        "overall": overall["rows"],
        "receipt": by_rc["receipt"],
        "overall_receipt": overall["receipt"],
        "served_by": by_rc.get("served_by"),
    }
    ctx["semantic_conn"] = sconn
    out_dir = ctx.get("out_dir")
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
        pmpm_path = os.path.join(out_dir, "pmpm_view.html")
        with open(pmpm_path, "w", encoding="utf-8") as f:
            f.write(_render_pmpm_html(ctx["close_month"], by_rc, overall, ctx.get("ledger", {}), ctx.get("rights_summary", {})))
        ctx["pmpm_html"] = pmpm_path
        rowapp_res = _write_and_build_rowapp(ctx, by_rc, overall)
        ctx["rowapp_result"] = rowapp_res
    tot = (overall["rows"] or [{}])[0]
    return True, "PMPM=%s ($%s / %s MM) via semantic_layer receipt %s" % (
        tot.get("pmpm"), tot.get("capitation_paid"), tot.get("member_months"), by_rc["receipt"])


TOOLS = {
    "enterprise:receive_manifest": receive_manifest,
    "enterprise:load_834_roster": load_834_roster,
    "enterprise:reconcile_820": reconcile_820,
    "enterprise:emit_exceptions": emit_exceptions,
    "enterprise:enforce_rights": enforce_rights,
    "enterprise:refresh_pmpm": refresh_pmpm,
}


def run_monthly_close(staging_dir, close_month, out_dir=None, at="2026-11-10T09:00Z", handoffs=None, steps_rows=None, extra_ctx=None):
    """Run Gearwell monthly close from rows/steps.csv. Stops at person steps as a waiting row."""
    conn = k.connect(":memory:")
    rt.install(conn, at, owner="owner")
    install_enterprise_terms(conn, at)
    steps = rn.plan("gearwell_monthly_close", ROWS, handoffs=handoffs, steps_rows=steps_rows)
    ctx = {
        "conn": conn,
        "staging_dir": staging_dir,
        "close_month": close_month,
        "out_dir": out_dir,
        "at": at,
    }
    if extra_ctx:
        ctx.update(extra_ctx)
    state = {"run_id": "gw-" + close_month, "steps": steps, "ctx": ctx, "next": 0}
    return rn.run(state, TOOLS, conn=conn, at=at)


def sign_off_close(state, decided_by="user:clara_gear", approve=True, note="Verified 0 vanished anomalies and 0 leaks", at="2026-11-10T10:30Z"):
    """Person sign-off step for monthly close; enforces that decided_by holds approve on close."""
    def _do_signoff(ctx, **_kw):
        snap = rt.Rights(ctx["conn"], known_at=at, on=ctx["close_month"] + "-10")
        if not snap.can(decided_by, "approve", "close")["allowed"]:
            return False, "%s does not hold approve capability on close" % decided_by
        if not approve:
            return False, "close sign-off rejected by %s: %s" % (decided_by, note)
        return True, "signed off by %s: %s" % (decided_by, note)

    return rn.resume(state, TOOLS, conn=state["ctx"]["conn"], at=at, decided_by=decided_by, person_fn=_do_signoff)


def build_demo_staging(root_dir, close_month="2026-11"):
    """Build a small deterministic robot staging drop with clean rows AND every buster/mismatch class."""
    ym_dir = os.path.join(root_dir, close_month)
    os.makedirs(ym_dir, exist_ok=True)
    ym_nodash = close_month.replace("-", "")

    roster_cols = [
        "maintenance_type", "maintenance_reason", "medicaid_id", "mbi", "last_name", "first_name", "middle_name",
        "dob", "sex", "race", "county_fips", "zip", "rate_cell", "eligibility_start", "eligibility_end",
        "dual_code", "waiver_flag", "ltc_flag", "nursing_facility_npi", "pcp_npi", "death_date", "file_date",
    ]
    roster_rows = [
        # Clean active members across 4 care managers
        ("030", "", "896612861440", "2EV5NV8AX44", "Nickelby", "Relay", "Z3", "1946-06-02", "F", "2", "39061", "45247", "EBD-AGED-HCBS", "2022-01-01", "9999-12-31", "02", "Y", "N", "", "1979815218", "", "2026-11-03"),
        ("030", "", "678074340007", "9VP5DY7HV55", "Magnusson", "Cog", "XT", "1972-05-27", "M", "1", "39049", "43210", "EBD-DIS-COMM", "2022-01-01", "9999-12-31", "03", "N", "N", "", "1135243511", "", "2026-11-03"),
        ("030", "", "328801004788", "3H90GX0TQ94", "Rotorford", "Joule", "MR", "1967-11-20", "M", "1", "39113", "45438", "EBD-DIS-COMM", "2022-01-01", "9999-12-31", "08", "N", "N", "", "1277518407", "", "2026-11-03"),
        ("030", "", "980344181135", "6MN0FA8FT60", "Pistonberg", "Zinc", "HX", "1937-08-01", "M", "1", "39017", "45058", "EBD-NF", "2022-01-01", "9999-12-31", "02", "N", "Y", "1766194157", "1108311733", "", "2026-11-03"),
        # Active member whose 820 has wrong rate_cell
        ("030", "", "772702807994", "4KK1AA2BB33", "Copperton", "Volt", "V2", "1955-03-11", "F", "1", "39049", "43210", "EBD-AGED-COMM", "2022-01-01", "9999-12-31", "02", "N", "N", "", "1135243511", "", "2026-11-03"),
        # Active member missing 820 capitation
        ("030", "", "510478358241", "5PP2CC3DD44", "Boltzmann", "Spindle", "S1", "1949-09-14", "F", "2", "39061", "45247", "EBD-BLIND", "2022-01-01", "9999-12-31", "02", "N", "N", "", "1979815218", "", "2026-11-03"),
        # B12 late death on active span
        ("030", "", "178849055642", "6QQ3EE4FF55", "Ferro", "Gasket", "G9", "1935-01-19", "M", "1", "39113", "45438", "EBD-AGED-HCBS", "2022-01-01", "9999-12-31", "02", "Y", "N", "", "1277518407", "2026-11-02", "2026-11-03"),
        # B31 non-ISO date
        ("030", "", "381282850203", "7RR4GG5HH66", "Clank", "Bevel", "B4", "11/15/1950", "M", "1", "39017", "45058", "EBD-AGED-COMM", "2022-01-01", "9999-12-31", "02", "N", "N", "", "1108311733", "", "2026-11-03"),
        # B42 stripped leading zero (11 digits)
        ("030", "", "12082449344", "8SS5JJ6KK77", "Torque", "Pinion", "P7", "1961-07-04", "F", "2", "39049", "43210", "EBD-DIS-COMM", "2022-01-01", "9999-12-31", "03", "N", "N", "", "1135243511", "", "2026-11-03"),
        # Duplicate 834 row
        ("030", "", "896612861440", "2EV5NV8AX44", "Nickelby", "Relay", "Z3", "1946-06-02", "F", "2", "39061", "45247", "EBD-AGED-HCBS", "2022-01-01", "9999-12-31", "02", "Y", "N", "", "1979815218", "", "2026-11-03"),
    ]
    cap_cols = ["remittance_id", "transaction_date", "payment_month", "coverage_month", "medicaid_id", "rate_cell", "capitation_amount", "adjustment_reason"]
    cap_rows = [
        ("R000001", "2026-11-05", close_month, close_month, "896612861440", "EBD-AGED-HCBS", "4762.73", ""),
        ("R000002", "2026-11-05", close_month, close_month, "678074340007", "EBD-DIS-COMM", "2449.40", ""),
        ("R000003", "2026-11-05", close_month, close_month, "328801004788", "EBD-DIS-COMM", "2449.40", ""),
        ("R000004", "2026-11-05", close_month, close_month, "980344181135", "EBD-NF", "7793.56", ""),
        ("R000005", "2026-11-05", close_month, close_month, "178849055642", "EBD-AGED-HCBS", "4762.73", ""),
        # Rate-cell mismatch (820 says EBD-NF, 834 says EBD-AGED-COMM)
        ("R000006", "2026-11-05", close_month, close_month, "772702807994", "EBD-NF", "7793.56", ""),
        # Orphan 820 (member not on 834)
        ("R000007", "2026-11-05", close_month, close_month, "999999999999", "EBD-AGED-COMM", "1793.76", ""),
        # Negative recoupment
        ("R000008", "2026-11-05", close_month, "2026-09", "678074340007", "EBD-DIS-COMM", "-2449.40", "RETRO_TERM"),
        # Bad non-numeric capitation amount
        ("R000009", "2026-11-05", close_month, close_month, "328801004788", "EBD-DIS-COMM", "NOT_A_NUM", ""),
    ]
    cm_cols = ["member_medicaid_id", "program", "contact_date", "contact_type", "outcome", "hra_completed", "care_plan_status", "plan_risk_tier", "care_manager_id"]
    cm_rows = [
        ("896612861440", "Complex care", "2026-11-02", "phone", "reached", "Y", "active", "3", "CM01"),
        ("678074340007", "Complex care", "2026-11-02", "phone", "reached", "Y", "active", "2", "CM02"),
        ("328801004788", "Complex care", "2026-11-02", "phone", "reached", "Y", "active", "2", "CM03"),
        ("980344181135", "Transitions", "2026-11-02", "phone", "reached", "Y", "active", "1", "CM04"),
        ("772702807994", "Complex care", "2026-11-02", "phone", "reached", "Y", "active", "3", "CM01"),
        ("510478358241", "Complex care", "2026-11-02", "phone", "reached", "Y", "active", "2", "CM02"),
        ("178849055642", "Complex care", "2026-11-02", "phone", "reached", "Y", "active", "4", "CM03"),
        ("381282850203", "Complex care", "2026-11-02", "phone", "reached", "Y", "active", "1", "CM04"),
        ("12082449344", "Complex care", "2026-11-02", "phone", "reached", "Y", "active", "1", "CM01"),
        ("999999999999", "Complex care", "2026-11-02", "phone", "reached", "Y", "active", "1", "CM02"),
    ]

    files = [
        ("MCD_ROSTER", "GWIC_834_FULL_%s.csv" % ym_nodash, roster_cols, roster_rows),
        ("CAP_820", "GWIC_820_%s.csv" % ym_nodash, cap_cols, cap_rows),
        ("CARE_MGMT", "GWIC_CARE_MGMT_%s.csv" % ym_nodash, cm_cols, cm_rows),
    ]
    manifest = []
    for feed, fname, cols, data in files:
        fpath = os.path.join(ym_dir, fname)
        with open(fpath, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(cols)
            w.writerows(data)
        manifest.append({
            "delivery_month": close_month, "feed": feed, "file": fname,
            "rows": len(data), "bytes": os.path.getsize(fpath), "sha256": _sha256_file(fpath),
        })
    with open(os.path.join(root_dir, "MANIFEST.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["delivery_month", "feed", "file", "rows", "bytes", "sha256"])
        w.writeheader()
        w.writerows(manifest)
    return root_dir


def main(argv=None):
    ap = argparse.ArgumentParser(description="Gearwell Monthly Close row-driven pipeline")
    ap.add_argument("--staging", help="Path to Gearwell staging/ directory (containing MANIFEST.csv)")
    ap.add_argument("--month", default="2026-11", help="Close month YYYY-MM (default: 2026-11)")
    ap.add_argument("--out", default=os.path.join(HERE, "out"), help="Output folder for tracker HTML and PMPM view")
    ap.add_argument("--demo", action="store_true", help="Run on built-in deterministic robot demo drop")
    ap.add_argument("--sign-off", action="store_true", help="Also execute Close Lead sign-off after waiting row")
    a = ap.parse_args(argv)

    os.makedirs(a.out, exist_ok=True)
    staging = a.staging
    if a.demo or not staging:
        staging = build_demo_staging(os.path.join(a.out, "demo_staging"), a.month)

    state = run_monthly_close(staging, a.month, out_dir=a.out)
    print("after run: status=%s waiting_on=%s" % (state["status"], state.get("waiting_on")))
    if state["status"] == "failed":
        print("FAILED at %s: %s" % (state.get("failed_at"), state.get("why")), file=sys.stderr)
        return 1
    if a.sign_off and state["status"] == "waiting":
        state = sign_off_close(state)
        print("after sign_off: status=%s" % state["status"])
    ctx = state["ctx"]
    print("ledger:", json.dumps(ctx.get("ledger"), sort_keys=True))
    print("rights:", json.dumps({k_: v["visible"] for k_, v in sorted((ctx.get("rights_summary") or {}).items())}, sort_keys=True))
    print("pmpm overall:", json.dumps((ctx.get("pmpm") or {}).get("overall"), sort_keys=True))
    print("pmpm by rate_cell:", len((ctx.get("pmpm") or {}).get("by_rate_cell", [])), "rows; receipt:", (ctx.get("pmpm") or {}).get("receipt"))
    return 0 if state["status"] in ("waiting", "done") else 1


if __name__ == "__main__":
    sys.exit(main())
