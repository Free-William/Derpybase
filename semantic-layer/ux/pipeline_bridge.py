#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Run the stage-A input files through the reference kernel's real gate, and draw the whole road in Studio's style
(DRAFT).

Studio (studio.html) shows the semantic layer: the output side. This bridge feeds the other half of the road, from
intake to the wiki, through kernel/derpybase_mini.py, and records what actually happened:

  intake    every input file, column by column: how each column maps to a dictionary key, blanks, top values
  gate      every admission attempt with its numbered receipt; holds with their codes; refusals, kept
  store     rows with both clocks (valid time from the source, recorded time from load_manifest.csv), supersession,
            and the links (claim versions, crosswalk) as rows
  views     documents generated from the store, each with its own receipt
  wiki      the kernel's wiki_pages() output, plus a page per key

Nothing here is the flagship build. It is a simplified load of the frozen stage-A inputs (claim headers, lines and
eligibility) for display: it does not fold claim chains, settle amounts or apply precedence. It never opens
data/stage-a/planted/. The "decision" rows it records are scripted rules quoted from docs/04 and the stage-A
decisions, never a person's approval.

Run from this folder:   python pipeline_bridge.py      (writes pipeline.json and pipeline.html)
Python 3.9+, standard library only.
"""
import csv
import glob
import hashlib
import json
import os
import re
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
INPUTS = os.path.join(ROOT, "data", "stage-a", "inputs")
sys.path.insert(0, os.path.join(ROOT, "kernel"))
import derpybase_mini as k  # noqa: E402

POLICY = {"name": "pipeline-demo-v1 (approves supplied rows; inferred rows stay proposed)", "auto_approve": ("supplied",)}
SCRIPT = "pipeline_bridge.py (a scripted rule, not a person)"
DICT_AT = "2023-12-31T00:00:00Z"
PAYER = {"BB": "Bluebonnet Mutual", "HW": "Heronwood Advantage", "EC": "East Calder Medicaid"}


def domains():
    d = defaultdict(list)
    for r in csv.DictReader(open(os.path.join(INPUTS, "status_domains.csv"))):
        d[(r["source"], r["field"])].append(r["value"])
    return d


DOM = domains()


def allowed(src, field):
    return "|".join(v for v in DOM[(src, field)] if v != "")


# ------------------------------------------------------------------------------------------------ the dictionary
# key: (meaning, type, unit, allowed, blank_meaning, grain)
TERMS = {
    "payer": ("The payer that sent the row", "code", "", "BB|HW|EC", "", "row"),
    "member_id": ("The payer's own member identifier, as sent", "text", "", "", "", "row"),
    "claim_form": ("Claim form: professional or institutional", "code", "", allowed("ALL", "claim_form"), "", "claim version"),
    "bill_kind": ("Kind of bill (office, ED, inpatient, ...)", "code", "", allowed("ALL", "bill_kind"), "", "claim version"),
    "frequency_kind": ("Institutional frequency kind", "code", "", allowed("ALL", "frequency_kind"), "", "claim version"),
    "billing_npi": ("Billing provider number (invented; starts with 9)", "text", "", "", "", "claim version"),
    "billing_name": ("Billing provider name, as sent", "text", "", "", "", "claim version"),
    "admit_date": ("Admission date of an inpatient stay", "date", "", "", "not an inpatient stay", "claim version"),
    "discharge_date": ("Discharge date of an inpatient stay", "date", "", "", "not discharged, or not an inpatient stay", "claim version"),
    "svc_from": ("First billed day on the claim header", "date", "", "", "", "claim version"),
    "svc_to": ("Last billed day on the claim header (F-C4)", "date", "", "", "", "claim version"),
    "received_date": ("Day the payer received the claim", "date", "", "", "", "claim version"),
    "processed_date": ("Day the payer adjudicated the claim", "date", "", "", "", "claim version"),
    "paid_date": ("Day the payer paid (or zero-paid) this version", "date", "", "", "", "claim version"),
    # Two meanings, two keys (C8): Bluebonnet and East Calder send totals per version, Heronwood sends deltas.
    "billed_total": ("Billed amount of this version, as a full total", "decimal", "USD", "", "", "claim version"),
    "paid_total": ("Paid amount of this version, as a full total (not settled; F-A5)", "decimal", "USD", "", "", "claim version"),
    "billed_delta": ("Change in billed amount this adjustment makes", "decimal", "USD", "", "", "claim adjustment"),
    "paid_delta": ("Change in paid amount this adjustment makes (not settled; F-A5)", "decimal", "USD", "", "", "claim adjustment"),
    "bb_freq": ("Bluebonnet frequency code on a version", "code", "", allowed("BB", "freq"), "", "claim version"),
    "bb_other_coverage": ("Bluebonnet other-coverage flag", "code", "", allowed("BB", "other_coverage"), "", "claim version"),
    "hw_adj_type": ("Heronwood adjustment type", "code", "", allowed("HW", "adj_type"), "", "claim adjustment"),
    "hw_encounter_flag": ("Heronwood fee-for-service or encounter", "code", "", allowed("HW", "encounter_flag"), "", "claim adjustment"),
    "ec_icn_type": ("East Calder claim kind: original, void or rebill", "code", "", allowed("EC", "icn_type"), "", "claim version"),
    "ec_crossover": ("East Calder Medicare crossover flag", "code", "", allowed("EC", "crossover"), "", "claim version"),
    "line_code": ("Procedure or charge code on a line, as sent (R-CODE-CLEAN not applied)", "text", "", "", "", "claim line"),
    "line_svc_from": ("First billed day on a line (F-C4)", "date", "", "", "", "claim line"),
    "dx1": ("First diagnosis code on a line", "text", "", "", "no diagnosis on this line", "claim line"),
    "line_paid_total": ("Paid amount on a line, full total", "decimal", "USD", "", "", "claim line"),
    "line_paid_delta": ("Change in paid amount on a line", "decimal", "USD", "", "", "claim line"),
    "bb_line_status": ("Bluebonnet line status", "code", "", allowed("BB", "line_status"), "", "claim line"),
    "hw_line_status": ("Heronwood line status", "code", "", allowed("HW", "line_status"), "", "claim line"),
    "ec_status": ("East Calder line status", "code", "", allowed("EC", "status"), "", "claim line"),
    "dob": ("Date of birth, as the payer has it", "date", "", "", "", "member"),
    "dod": ("Date of death, as the payer has it", "date", "", "", "no death reported", "member"),
    "sex": ("Sex, as the payer has it", "code", "", "M|F", "", "member"),
    "zip": ("Five-digit ZIP code, as sent", "text", "", "", "", "member"),
    "coverage": ("Plan or aid category of a coverage span (valid time = the span)", "text", "", "", "", "coverage span"),
    "ec_aid_category": ("East Calder aid category (status_domains lists only its five kinds of blank, so no closed domain)", "code", "", "", "", "coverage span"),
    "ec_elig_status": ("East Calder eligibility status", "code", "", allowed("EC", "eligibility.status"), "", "coverage span"),
    "relationship": ("Bluebonnet relationship to subscriber", "text", "", "", "", "member"),
}


# ------------------------------------------------------------------------------------------------ adjustments
# Curation choices a person could make in the middle of the road. Each one is a would-be decision row; the page lets
# people try them in any combination (its own gate, checked against these kernel runs), and nothing here records one.
ADJUSTMENTS = {
    "no_ec_format": dict(kind="intake", title="Undo D-PIPE-01: no declared East Calder date format",
                         what="East Calder's MM/DD/YYYY dates and $ amounts reach the gate as sent."),
    "sex_u": dict(kind="dictionary", title="Add U to the sex domain",
                  what="term:sex allowed = M|F|U. The row adds the code; a meaning for U would be a separate row."),
    "ec_status_alias": dict(kind="intake", title="Read East Calder 'Approved' as 'Approve'",
                            what="An intake recode, raw value kept. The domain stays Approve|Deny."),
    "aid_blank": dict(kind="dictionary", title="Declare what a blank aid category means",
                      what="blank_meaning 'not supplied by the feed' on ec_aid_category and coverage, quoting status_domains.csv."),
    "zip_pad": dict(kind="intake", title="Pad four-digit ZIP codes with a leading zero",
                    what="An intake transform for ZIPs that lost their leading zero, raw value kept."),
    "bb_susp": dict(kind="dictionary", title="Add SUSP-RVW to Bluebonnet's line statuses",
                    what="term:bb_line_status allowed gains SUSP-RVW. What it means waits on Bluebonnet; the row adds the code only."),
    "strict_policy": dict(kind="policy", title="Strict data policy: approve nothing automatically",
                          what="Admitted data rows stay proposed until a person approves them. The dictionary keeps its policy."),
}
FIXES = ("sex_u", "ec_status_alias", "aid_blank", "zip_pad", "bb_susp")


def term_spec(adj=frozenset()):
    t = dict(TERMS)
    if "sex_u" in adj:
        t["sex"] = t["sex"][:3] + ("M|F|U",) + t["sex"][4:]
    if "bb_susp" in adj:
        t["bb_line_status"] = t["bb_line_status"][:3] + (t["bb_line_status"][3] + "|SUSP-RVW",) + t["bb_line_status"][4:]
    if "aid_blank" in adj:
        for key in ("ec_aid_category", "coverage"):
            t[key] = t[key][:4] + ("not supplied by the feed (status_domains.csv)",) + t[key][5:]
    return t


def dictionary_rows(adj=frozenset()):
    rows = []
    for key, (meaning, typ, unit, allow, blank, grain) in term_spec(adj).items():
        t = "term:" + key
        for a, v in (("meaning", meaning), ("type", typ), ("unit", unit), ("allowed", allow), ("blank_meaning", blank),
                     ("grain", grain), ("owner", "pipeline draft (stage-A intake)")):
            if v:
                rows.append({"source_row": "%s.%s" % (key, a), "entity": t, "attr": a, "value": v,
                             "source": "pipeline_bridge.py dictionary", "origin": "supplied"})
    return rows


# ------------------------------------------------------------------------------------------------ declared formats
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")
MDY = re.compile(r"^(\d{2})/(\d{2})/(\d{4})$")
MONEY = re.compile(r"^-?\d+(\.\d{1,2})?$")
OPEN_END = {"", "9999-12-31", "12/31/2099"}


def fmt_date(src, v, declared):
    """Parse a date by the source's declared format. Returns (value, problem)."""
    v = (v or "").strip()
    if not v:
        return "", None
    if declared and src == "EC":
        m = MDY.match(v)
        return ("%s-%s-%s" % (m.group(3), m.group(1), m.group(2)), None) if m else (None, "not MM/DD/YYYY")
    if ISO.match(v) or (not declared and src == "EC"):   # only East Calder's format can be undeclared (D-PIPE-01)
        return v, None
    return None, "not YYYY-MM-DD"


def fmt_money(src, v, declared=True):
    v = (v or "").strip()
    if src == "EC" and declared:
        v = v.replace("$", "").replace(",", "")
    return (v, None) if MONEY.match(v) else (None, "malformed amount (F-A6)")


# ------------------------------------------------------------------------------------------------ intake adapters
HDR = {  # payer -> {source column: key}; None = not loaded in this draft (shown on the intake page)
    "BB": {"claim_id": None, "version_no": None, "freq": "bb_freq", "payer_member_id": "member_id", "claim_form": "claim_form",
           "bill_kind": "bill_kind", "frequency_kind": "frequency_kind", "billing_npi": "billing_npi", "billing_tin": None,
           "billing_name": "billing_name", "rendering_npi": None, "admit_date": "admit_date", "discharge_date": "discharge_date",
           "statement_from": "svc_from", "statement_to": "svc_to", "received_date": "received_date", "processed_date": "processed_date",
           "paid_date": "paid_date", "total_billed": "billed_total", "total_paid": "paid_total", "other_coverage": "bb_other_coverage"},
    "HW": {"hw_claim_id": None, "adj_seq": None, "adj_type": "hw_adj_type", "prior_adj_seq": None, "hw_member_id": "member_id",
           "claim_form": "claim_form", "bill_kind": "bill_kind", "frequency_kind": "frequency_kind", "billing_npi": "billing_npi",
           "billing_tin": None, "billing_name": "billing_name", "rendering_npi": None, "admit_dt": "admit_date",
           "discharge_dt": "discharge_date", "from_dt": "svc_from", "thru_dt": "svc_to", "recv_dt": "received_date",
           "proc_dt": "processed_date", "paid_dt": "paid_date", "billed_delta": "billed_delta", "paid_delta": "paid_delta",
           "encounter_flag": "hw_encounter_flag"},
    "EC": {"icn": None, "icn_type": "ec_icn_type", "related_icn": None, "recipient_id": "member_id", "claim_form": "claim_form",
           "bill_kind": "bill_kind", "frequency_kind": "frequency_kind", "billing_npi": "billing_npi", "billing_tin": None,
           "billing_name": "billing_name", "rendering_npi": None, "admit": "admit_date", "discharge": "discharge_date",
           "svc_from": "svc_from", "svc_to": "svc_to", "received": "received_date", "adjudicated": "processed_date",
           "paid": "paid_date", "billed": "billed_total", "paid_amt": "paid_total", "crossover": "ec_crossover"},
}
LINE = {
    "BB": {"code": "line_code", "service_from": "line_svc_from", "dx1": "dx1", "paid_amt": "line_paid_total",
           "paid_amount": "line_paid_total", "line_status": "bb_line_status"},   # renamed from 2025Q1 (schema drift)
    "HW": {"code": "line_code", "from_dt": "line_svc_from", "dx1": "dx1", "paid_delta": "line_paid_delta", "line_status": "hw_line_status"},
    "EC": {"code": "line_code", "svc_from": "line_svc_from", "dx1": "dx1", "paid": "line_paid_total", "status": "ec_status"},
}
ELIG = {
    "BB": {"payer_member_id": "member_id", "relationship": "relationship", "dob": "dob", "sex": "sex", "zip": "zip", "plan_code": "coverage"},
    "HW": {"hw_member_id": "member_id", "dob": "dob", "sex": "sex", "zip": "zip", "plan_code": "coverage"},
    "EC": {"recipient_id": "member_id", "aid_category": "ec_aid_category", "status": "ec_elig_status", "dob": "dob", "dod": "dod",
           "sex": "sex", "zip": "zip"},
}
DATE_KEYS = {"admit_date", "discharge_date", "svc_from", "svc_to", "received_date", "processed_date", "paid_date", "line_svc_from", "dob", "dod"}
MONEY_KEYS = {"billed_total", "paid_total", "billed_delta", "paid_delta", "line_paid_total", "line_paid_delta"}
# Span-valued keys: their valid time is the coverage span, not the service date.
SPAN_KEYS = {"coverage", "ec_aid_category", "ec_elig_status"}


def read(name):
    return list(csv.DictReader(open(os.path.join(INPUTS, name), newline="")))


def claim_entity(src, r):
    if src == "BB":
        return "clm:BB:%s#v%s" % (r["claim_id"], r["version_no"])
    if src == "HW":
        return "clm:HW:%s#a%s" % (r["hw_claim_id"], r["adj_seq"])
    return "clm:EC:%s@%s#%s" % (r["icn"], r["batch_id"], r["source_seq"])


class Intake:
    def __init__(self, adj=frozenset()):
        self.adj = adj
        self.declared = "no_ec_format" not in adj
        self.pre_holds = []        # held by the adapter before the gate, with a declared code where one exists
        self.links = []            # (edge id, from, kind, to, rule, origin)
        self.raw = {}              # source_row_id -> raw CSV row (headers and eligibility), for lineage
        self.ec_latest = {}        # icn -> latest EC claim entity (for VOID and REBILL links)
        self.ec_voided = []        # (entity, recipient, npi, svc_from, svc_to, lines) of voided originals
        self.entity_of = {}        # (batch, source_seq) -> entity, for lines
        self.raw_by_ent = {}       # claim entity -> raw header row

    def hold(self, batch, srow, ent, key, value, code, reason):
        self.pre_holds.append(dict(batch=batch, source_row=srow, entity=ent, attr=key, value=value, code=code, reason=reason))

    def stage_value(self, out, batch, srow, src, ent, key, raw, declared, vf=None, vt=None, origin="supplied"):
        value = raw
        if key in DATE_KEYS:
            value, problem = fmt_date(src, raw, declared)
            if problem:
                self.hold(batch, srow, ent, key, raw, "HOLD-UNPARSED-DATE", "%s; held at intake (no stage-A hold code covers this; proposed)" % problem)
                return
        elif key in MONEY_KEYS:
            value, problem = fmt_money(src, raw, declared)
            if problem:
                self.hold(batch, srow, ent, key, raw, "HOLD-MONEY-FORMAT", problem)
                return
        if key == "zip" and "zip_pad" in self.adj and value and value.isdigit() and len(value) < 5:
            value = value.zfill(5)
        if key == "ec_status" and "ec_status_alias" in self.adj and value == "Approved":
            value = "Approve"
        out.append({"source_row": srow, "entity": ent, "attr": key, "value": value, "source": "%s %s" % (src, batch),
                    "origin": origin, "valid_from": vf, "valid_to": vt, "raw": raw})

    def eligibility(self, src, batch, declared=None):
        declared = self.declared if declared is None else declared
        out = []
        for r in read("%s_eligibility.csv" % src.lower()):
            srow = r["source_row_id"]
            self.raw[srow] = r
            pmid = r[[c for c in ELIG[src] if ELIG[src][c] == "member_id"][0]]
            ent = "mbr:%s:%s" % (src, pmid)
            start, sp = fmt_date(src, r["span_start"], declared)
            end_raw = r.get("span_end", r.get("span_end_exclusive", ""))
            end, ep = (None, None) if end_raw in OPEN_END else fmt_date(src, end_raw, declared)
            # a span whose start or end doesn't parse is held at intake, never admitted as an open-ended span
            span_problem = ("span start %r: %s" % (r["span_start"], sp)) if sp else ("span end %r: %s" % (end_raw, ep)) if ep else None
            if src == "HW" and end:   # Heronwood's end is exclusive: the store keeps inclusive valid_to
                from datetime import date, timedelta
                end = (date.fromisoformat(end) - timedelta(days=1)).isoformat()
            self.stage_value(out, batch, srow, src, ent, "payer", src, declared)
            for col, key in ELIG[src].items():
                if key == "member_id":
                    self.stage_value(out, batch, srow, src, ent, key, r[col], declared)
                elif key in SPAN_KEYS:
                    if span_problem:
                        self.hold(batch, srow, ent, key, r[col], "HOLD-UNPARSED-DATE", "%s; held at intake (no stage-A hold code covers this; proposed)" % span_problem)
                    else:
                        self.stage_value(out, batch, srow, src, ent, key, r[col], declared, vf=start, vt=end)
                else:
                    self.stage_value(out, batch, srow, src, ent, key, r[col], declared)
            if src == "EC":
                if span_problem:
                    self.hold(batch, srow, ent, "coverage", r["aid_category"], "HOLD-UNPARSED-DATE", "%s; held at intake (proposed code)" % span_problem)
                else:
                    self.stage_value(out, batch, srow, src, ent, "coverage", r["aid_category"], declared, vf=start, vt=end)
        return out

    def claims(self, src, batch, hfile, lfile):
        out = []
        hdr = read(hfile)
        nlines = Counter()
        lines = read(lfile)
        key_of = (lambda r: (r["claim_id"], r["version_no"])) if src == "BB" else \
                 (lambda r: (r["hw_claim_id"], r["adj_seq"])) if src == "HW" else (lambda r: (r["batch_id"], r["source_seq"], r["icn"]))
        for ln in lines:
            nlines[key_of(ln)] += 1
        for r in hdr:
            srow, ent = r["source_row_id"], claim_entity(src, r)
            self.raw[srow] = r
            self.raw_by_ent[ent] = r
            self.entity_of[key_of(r)] = ent
            svc, _ = fmt_date(src, r[{"BB": "statement_from", "HW": "from_dt", "EC": "svc_from"}[src]], self.declared)
            self.stage_value(out, batch, srow, src, ent, "payer", src, self.declared, vf=svc)
            for col, key in HDR[src].items():
                if key:
                    self.stage_value(out, batch, srow, src, ent, key, r[col], self.declared, vf=svc)
            # links are rows (C5): each version points at the one it changes
            if src == "BB" and int(r["version_no"]) > 1:
                self.links.append(("edge:ver-" + ent[4:], ent, "replaces", "clm:BB:%s#v%d" % (r["claim_id"], int(r["version_no"]) - 1),
                                   "F-A1 version_no order", "supplied"))
            elif src == "HW" and r["prior_adj_seq"]:
                self.links.append(("edge:ver-" + ent[4:], ent, "adjusts", "clm:HW:%s#a%s" % (r["hw_claim_id"], r["prior_adj_seq"]),
                                   "F-A2 prior_adj_seq", "supplied"))
            elif src == "EC":
                t = r["icn_type"]
                if t == "VOID" and r["icn"] in self.ec_latest:
                    target = self.ec_latest[r["icn"]]
                    self.links.append(("edge:ver-" + ent[4:], ent, "voids", target, "F-A3 same icn", "supplied"))
                    o = self.raw_of(target)
                    if o:
                        self.ec_voided.append((target, o["recipient_id"], o["billing_npi"], o["svc_from"], o["svc_to"],
                                               nlines[(o["batch_id"], o["source_seq"], o["icn"])]))
                elif t == "REBILL" and r["related_icn"]:
                    target = self.ec_latest.get(r["related_icn"])
                    if target:
                        self.links.append(("edge:ver-" + ent[4:], ent, "rebills", target, "F-A3 related_icn", "supplied"))
                elif t == "REBILL":
                    # F-A3: match an unlinked rebill to voided originals; exactly one candidate -> PROPOSED edge
                    sig = (r["recipient_id"], r["billing_npi"], r["svc_from"], r["svc_to"], nlines[key_of(r)])
                    cands = [v[0] for v in self.ec_voided if v[1:] == sig]
                    if len(cands) == 1:
                        self.links.append(("edge:ver-" + ent[4:], ent, "rebills", cands[0], "R-REBILL-LINK (one candidate)", "inferred"))
                    else:
                        self.hold(batch, srow, ent, "edge", "", "HOLD-REBILL-LINK",
                                  "unlinked rebill with %d candidate originals (F-A3)" % len(cands))
                if t != "VOID":
                    self.ec_latest[r["icn"]] = ent
        for ln in lines:
            ent_c = self.entity_of.get(key_of(ln))
            if not ent_c:
                continue
            ent = "line:%s:%s" % (ent_c[4:], ln["line_no"])
            svc, _ = fmt_date(src, ln[{"BB": "service_from", "HW": "from_dt", "EC": "svc_from"}[src]], self.declared)
            for col, key in LINE[src].items():
                if col not in ln:
                    continue
                self.stage_value(out, batch, ln["source_row_id"], src, ent, key, ln[col], self.declared, vf=svc)
        return out

    def raw_of(self, ent):
        return self.raw_by_ent.get(ent)


# ------------------------------------------------------------------------------------------------ the run
POLICY_STRICT = {"name": "pipeline-strict-v1 (approves nothing; a person approves)", "auto_approve": ()}


def run(adj=frozenset(), fast=True):
    conn = k.connect()
    if fast:
        # Speed only (about 40 s down to 1.5 s a run): an index the kernel's lookups can use. Every entity this bridge
        # writes is lower case, so a case-sensitive LIKE 'term:%' finds the same rows. A witness test runs once
        # without either change and compares the results.
        conn.execute("PRAGMA case_sensitive_like = ON")
        conn.execute("CREATE INDEX store_entity ON store (entity, attr, superseded_at)")
    log = []      # what happened, in order, for the replay
    staged = []   # every staged value, in order, for the page's own gate
    data_policy = POLICY_STRICT if "strict_policy" in adj else POLICY

    def admit(batch, rows, at, note, kind, src):
        k.stage(conn, batch, rows)
        seen = set()   # stage() keeps one copy of an identical row (a source file can repeat one); so does the export
        for r in rows:
            key = (r["source_row"], r["entity"], r["attr"])
            if key not in seen:
                seen.add(key)
                staged.append((batch, r))
        try:
            res = k.admit(conn, batch, at, policy=POLICY if kind == "dictionary" else data_policy)
            log.append(dict(batch=batch, at=at, ok=True, admitted=res["admitted"], held=res["held"], note=note, kind=kind, src=src,
                            rows=len(rows)))
        except k.Refusal as e:
            log.append(dict(batch=batch, at=at, ok=False, admitted=0, held=0, note=note, kind=kind, src=src, rows=len(rows),
                            reasons=e.reasons[:6], n_reasons=len(e.reasons)))

    admit("DICT-PIPELINE", dictionary_rows(adj), DICT_AT, "the dictionary is data too (C3): %d keys" % len(TERMS), "dictionary", "ALL")
    it = Intake(adj)
    manifest = read("load_manifest.csv")
    at_of = {m["batch_id"]: m["learned_at_utc"] for m in manifest}
    # Eligibility. East Calder first arrives without a declared date format: the gate refuses the whole unit (C7).
    admit("ELIG-A-BB", it.eligibility("BB", "ELIG-A-BB"), at_of["ELIG-A-BB"], "Bluebonnet eligibility", "eligibility", "BB")
    admit("ELIG-A-HW", it.eligibility("HW", "ELIG-A-HW"), at_of["ELIG-A-HW"], "Heronwood eligibility (exclusive ends made inclusive)", "eligibility", "HW")
    admit("ELIG-A-EC", it.eligibility("EC", "ELIG-A-EC", declared=False), at_of["ELIG-A-EC"],
          "East Calder eligibility, staged before its date format was declared", "eligibility", "EC")
    if "no_ec_format" not in adj:
      k.decide(conn, "D-PIPE-01", "intake:EC dates", "parse East Calder dates as MM/DD/YYYY; keep the raw value in intake",
             "docs/04-reading-the-data.md and F-A6: each source's declared format", SCRIPT, at_of["ELIG-A-EC"])
      admit("ELIG-A-EC.r2", it.eligibility("EC", "ELIG-A-EC.r2"), at_of["ELIG-A-EC"],
            "East Calder eligibility again, under D-PIPE-01 (a new batch: a retry may not change its input)", "eligibility", "EC")
    # Crosswalk links: a reference table, loaded as edge rows.
    xw = read("member_crosswalk.csv")
    rows = []
    for i, r in enumerate(xw):
        e = "edge:xw-%03d" % i
        for a, v in (("from", "mbr:%s:%s" % (r["source"], r["payer_member_id"])), ("kind", "same_person_as"),
                     ("to", "person:" + r["member_key"]), ("rule", "member_crosswalk.csv (stage A: identity given)")):
            rows.append({"source_row": "XW-%03d" % i, "entity": e, "attr": a, "value": v, "source": "REF-A-MEMBER-CROSSWALK",
                         "origin": "supplied", "valid_from": r["valid_from"] or None, "valid_to": r["valid_to"] or None})
    admit("REF-A-MEMBER-CROSSWALK", rows, at_of["REF-A-MEMBER-CROSSWALK"], "member crosswalk as link rows (C5)", "reference", "ALL")
    # Claims, in the order they were learned.
    for m in sorted((m for m in manifest if m["kind"] == "claims"), key=lambda m: (m["learned_at_utc"], m["batch_id"])):
        h, l = m["files"].split(";")
        rows = it.claims(m["source"], m["batch_id"], h, l)
        batch_links = [x for x in it.links if x[1] in {r["entity"] for r in rows}]
        for (e, f, kind, to, rule, origin) in batch_links:
            for a, v in (("from", f), ("kind", kind), ("to", to), ("rule", rule)):
                rows.append({"source_row": e, "entity": e, "attr": a, "value": v, "source": "%s %s" % (m["source"], m["batch_id"]),
                             "origin": origin})
        admit(m["batch_id"], rows, m["learned_at_utc"], "%s claims, %s header and %s line rows" % (PAYER[m["source"]], m["header_rows"], m["line_rows"]),
              "claims", m["source"])
    run.staged = staged
    return conn, it, log, manifest


def summary(conn, log):
    """What a configuration did, in the terms the page's own gate reports, for the in-page witness."""
    holds = Counter(c for (c,) in conn.execute("SELECT code FROM holds"))
    appr = Counter(a for (a,) in conn.execute("SELECT approval FROM current WHERE entity NOT LIKE 'term:%'"))
    return {"batches": {x["batch"]: [1 if x["ok"] else 0, x["admitted"], x["held"]] for x in log},
            "holds": dict(holds), "approved": appr.get("approved", 0), "proposed": appr.get("proposed", 0)}


def truth_runs():
    """The real kernel, once per single adjustment and once with every fix: the page's gate must agree with each."""
    out = {}
    for name in list(ADJUSTMENTS) + ["all_fixes"]:
        adj = frozenset(FIXES) if name == "all_fixes" else frozenset([name])
        conn, _it, log, _m = run(adj)
        out[name] = summary(conn, log)
    return out


# ------------------------------------------------------------------------------------------------ the page's data
def shape_of(vals):
    """What a column's values look like, for the staging page's mapping suggestions: share of each shape, and the
    spread of the numbers (sorted, so a median and quartiles can be read off without the raw rows)."""
    vs = [v.strip() for v in vals if v.strip()]
    n = max(1, len(vs))
    nums = sorted(float(v.replace("$", "").replace(",", "")) for v in vs if MONEY.match(v.replace("$", "").replace(",", "")))
    q = lambda f: round(nums[min(len(nums) - 1, int(f * len(nums)))], 2) if nums else None  # noqa: E731
    return {"iso": round(sum(1 for v in vs if ISO.match(v)) / n, 3), "mdy": round(sum(1 for v in vs if MDY.match(v)) / n, 3),
            "num": round(len(nums) / n, 3), "dollar": round(sum(1 for v in vs if v.startswith("$")) / n, 3),
            "q": [q(0), q(.25), q(.5), q(.75), q(.999)] if nums else None,
            "len": round(sum(len(v) for v in vs) / n, 1)}


def profile_files(manifest):
    files = []
    learned = {}
    for m in manifest:
        for f in m["files"].split(";"):
            learned[f] = (m["batch_id"], m["learned_at_utc"], m["kind"], m["source"])
    for path in sorted(glob.glob(os.path.join(INPUTS, "*.csv"))):
        name = os.path.basename(path)
        rows = read(name)
        src = name[:2].upper() if name[:3] in ("bb_", "hw_", "ec_") else "ALL"
        kind = learned.get(name, ("", "", "reference", "ALL"))[2]
        mapping = HDR.get(src, {}) if "header" in name else LINE.get(src, {}) if "lines" in name else ELIG.get(src, {}) if "elig" in name else {}
        cols = []
        for c in (rows[0].keys() if rows else []):
            vals = [r[c] for r in rows]
            cnt = Counter(v for v in vals if v.strip())
            cols.append(dict(name=c, key=mapping.get(c), loaded=c in mapping and mapping.get(c) is not None,
                             blank=sum(1 for v in vals if not v.strip()), distinct=len(cnt), top=cnt.most_common(6), shape=shape_of(vals)))
        files.append(dict(file=name, src=src, kind=kind, batch=learned.get(name, ("",))[0], learned_at=learned.get(name, ("", ""))[1],
                          rows=len(rows), cols=cols, sha=hashlib.sha256(open(path, "rb").read()).hexdigest()[:12],
                          loaded=bool(mapping)))
    return files


def export(conn, it, log, manifest):
    q = lambda sql, a=(): conn.execute(sql, a).fetchall()  # noqa: E731
    runs = []
    for run_id, attempt in q("SELECT DISTINCT run_id, attempt FROM receipts ORDER BY rowid"):
        steps = q("SELECT step, name, read, wrote, check_name, result, detail FROM receipts WHERE run_id=? AND attempt=? ORDER BY step",
                  (run_id, attempt))
        runs.append(dict(run_id=run_id, attempt=attempt, steps=[list(s[:6]) + [(s[6] or "")[:600]] for s in steps]))
    outcomes = [list(r) for r in q("SELECT batch_id, attr, outcome, COUNT(*) FROM outcomes GROUP BY 1,2,3")]
    holds = [list(r) for r in q("SELECT hold_id, batch_id, source_row, entity, attr, value, code, reason, held_at, released_by FROM holds")]
    decisions = [list(r) for r in q("SELECT * FROM decisions")]
    terms = [list(r) for r in q("SELECT attr, meaning, type, unit, allowed, blank_meaning, owner, grain, approval FROM dictionary ORDER BY attr")]
    # Store rows, compact: string tables plus integer references.
    S = {}

    def s(x):
        if x is None:
            return -1
        if x not in S:
            S[x] = len(S)
        return S[x]
    store = [[r[0], s(r[1]), s(r[2]), s(r[3]), s(r[4]), s(r[5]), s(r[6]), s(r[7]), s(r[8]), s(r[9]), s(r[10]), r[11] or 0, s(r[12])]
             for r in q("SELECT stmt_id, entity, attr, value, source, origin, approval, valid_from, valid_to, learned_at, superseded_at,"
                        " superseded_by, admitted_in FROM store ORDER BY stmt_id")]
    src_rows = defaultdict(set)
    for b, sr, e in q("SELECT batch_id, source_row, entity FROM outcomes WHERE entity NOT LIKE 'term:%' AND entity NOT LIKE 'edge:%'"):
        if not e.startswith("line:"):
            src_rows[e].add(sr)
    cutoffs = read("report_cutoffs.csv")
    # Two clocks, through the kernel's own believed(): claim versions known per service month at each cutoff.
    known = {}
    for c in cutoffs:
        per = Counter()
        for (ent, attr, value, *_rest) in k.believed(conn, c["as_of_utc"]):
            if ent.startswith("clm:") and attr == "svc_from" and value:
                per[value[:7]] += 1
        known[c["cutoff_id"]] = dict(per)
    wiki = k.wiki_pages(conn)
    # Every staged value, compact, so the page can run its own gate on any mix of adjustments.
    batches = [x["batch"] for x in log]
    intake = [[batches.index(b), s(r["source_row"]), s(r["entity"]), s(r["attr"]), s(r.get("value")), s(r.get("valid_from")),
               s(r.get("origin")), s(r["raw"]) if "raw" in r and r["raw"] != r.get("value") else -1, s(r.get("valid_to")), s(r.get("source"))]
              for b, r in run.staged if not r["entity"].startswith("term:")]
    base = term_spec()
    patches = {}
    for name in ADJUSTMENTS:
        t = term_spec(frozenset([name]))
        diff = {key: {"allowed": t[key][3], "blank": t[key][4]} for key in t if t[key] != base[key]}
        if diff:
            patches[name] = diff
    data = dict(
        generated={"by": "semantic-layer/ux/pipeline_bridge.py", "kernel": "derpybase_mini v0.3", "policy": POLICY["name"],
                   "store_rows": len(store), "data_revision": conn.execute("SELECT MAX(stmt_id) FROM store").fetchone()[0],
                   "note": "Generated from a real kernel run on the frozen stage-A inputs. Never edit by hand. Not the flagship build."},
        payers=PAYER, files=profile_files(manifest), log=log, runs=runs, outcomes=outcomes, holds=holds, pre_holds=it.pre_holds,
        decisions=decisions, terms=terms, strings=list(S), store=store, cutoffs=cutoffs, known=known,
        src_rows={e: sorted(v) for e, v in src_rows.items()}, raw=it.raw, wiki=wiki,
        mappings={"header": HDR, "lines": LINE, "eligibility": ELIG}, intake=intake, intake_batches=batches,
        gate_terms={key: {"type": v[1], "allowed": v[3], "blank": v[4]} for key, v in base.items()}, term_patches=patches,
        adjustments=ADJUSTMENTS, fixes=list(FIXES), truth=getattr(export, "truth", {}), date_keys=sorted(DATE_KEYS), money_keys=sorted(MONEY_KEYS),
    )
    return data


def studio_function(js, name):
    """The source of one top-level function in Studio's script. Studio keeps top-level functions at column 0 with
    indented bodies, so a function is its first line (if that line closes it) or runs to the next line that is '}'."""
    m = re.search(r"^(async )?function %s\(" % name, js, re.M)
    if not m:
        raise SystemExit("Studio function %s not found in app.html" % name)
    lines = js[m.start():].split("\n")
    if lines[0].rstrip().endswith("}") and lines[0].count("{") == lines[0].count("}"):
        return lines[0]
    for n, line in enumerate(lines[1:], 1):
        if line.rstrip() == "}":
            return "\n".join(lines[:n + 1])
        if re.match(r"^(async )?function |^const |^let ", line):
            raise SystemExit("could not find the end of Studio function %s" % name)
    raise SystemExit("could not find the end of Studio function %s" % name)


def studio_const(js, name):
    """A top-level `const NAME = {...};` or `let NAME = ...;` from Studio's script: one line, or up to a line that is '};'."""
    m = re.search(r"^(const|let) %s = " % name, js, re.M)
    if not m:
        raise SystemExit("Studio constant %s not found in app.html" % name)
    lines = js[m.start():].split("\n")
    if lines[0].rstrip().endswith(";"):
        return lines[0]
    for n, line in enumerate(lines[1:], 1):
        if line.rstrip() == "};":
            return "\n".join(lines[:n + 1])
    raise SystemExit("could not find the end of Studio constant %s" % name)


def build_page(data):
    """pipeline.html = Studio's own stylesheet and helpers (read from app.html, not copied) + the pipeline app."""
    app = open(os.path.join(HERE, "app.html"), encoding="utf-8").read()
    css = app[app.index("<style>") + 7: app.index("</style>")]
    css = re.sub(r"/\*[A-Z]+CSS\*/\n?", "", css)  # Studio's module-sheet placeholders are filled by studio_bridge only
    js = app[app.index("<script>", app.index('id="bi-export"')) + 8: app.rindex("</script>")]
    kit = []
    # Studio's own chart and helper functions, reused as written (not copied into this repo twice): the Sankey, the
    # time-layered Sankey and its layout, the heat ramp, the hash and the toast. pipeline_app.html supplies the few
    # names they expect (esc, fmt, lab, colorFor, state, FB, maturityOf).
    for name in ("heatCol", "hash8", "toast", "uniq", "vizSankey", "vizSankey3D", "s3dLayout", "s3dStep",
                 "s3armPaint", "s3dWake", "aiPoint"):
        kit.append(studio_function(js, name))
    # Studio's two semantic layers (colours, names) and the engage-to-scroll state, as written in app.html
    kit.append(studio_const(js, "LAYERS"))
    kit.append(studio_const(js, "S3ARM"))
    page = open(os.path.join(HERE, "pipeline_app.html"), encoding="utf-8").read()
    page = page.replace("/*STUDIO_CSS*/", css).replace("/*STUDIO_KIT*/", "\n".join(kit))
    # Snap pieces: Studio's own snap.css and the shared kit (snap/kit.js), so Curate's choices snap like Build's fields.
    rd = lambda *p: open(os.path.join(HERE, *p), encoding="utf-8").read()  # noqa: E731
    sys.path.insert(0, os.path.join(HERE, "pagekit"))
    import pagekit  # noqa: E402
    page = (page.replace("/*SNAPCSS*/", rd("snap", "snap.css")).replace("/*KITCSS*/", rd("snap", "kit.css"))
            .replace("<script>/*UICOREJS*/</script>", "<script>" + pagekit.ui_core() + "</script>")
            .replace("<script>/*KITJS*/</script>", "<script>" + pagekit.script(rd("snap", "kit.js")) + "</script>"))
    page = page.replace("/*PIPELINE*/", json.dumps(data, separators=(",", ":")).replace("</", "<\\/"))
    pagekit.write(os.path.join(HERE, "pipeline.html"), page)


def main():
    export.truth = truth_runs()
    conn, it, log, manifest = run()
    data = export(conn, it, log, manifest)
    json.dump({k2: v for k2, v in data.items() if k2 not in ("store", "strings", "raw", "intake")}, open(os.path.join(HERE, "pipeline.json"), "w"), indent=1)
    build_page(data)
    ok = sum(1 for x in log if x["ok"])
    print("%d admission attempts (%d admitted, %d refused); %d store rows; %d gate holds; %d intake holds; wrote pipeline.html"
          % (len(log), ok, len(log) - ok, len(data["store"]), len(data["holds"]), len(data["pre_holds"])))


if __name__ == "__main__":
    main()
