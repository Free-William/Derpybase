#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Load Gearwell's monthly drops in delivery order, timing every stage: land, stage, gate, conform, admit, analytic,
risk, layer (stages.csv). What each stage does is rows in this folder; this file only interprets them.

  checks.csv   the gate: one test per row, as a SQL condition over a feed's raw columns (hold | note | file)
  conform.csv  ordered SQL/py steps that build the conformed c_* tables, incrementally per drop
  tables.csv   the work tables and their indexes
  attrs.csv    which conformed columns go through the DERPYBase kernel gate, with their dictionary meaning
  fields.csv   semantic layer fields (dimensions, attributes, measures, role-playing transforms)
  edges.csv    semantic layer relationships (claim -> member join)
  witness.csv  the checks against the answer key, run once at the end

Run:  python run.py --staging DIR [--answer DIR] [--meta DIR] [--work DIR] [--drops N] [--box NAME] [--no-admit]
Writes WORK/timing.csv, WORK/receipts.csv, WORK/holds.csv, WORK/witness.csv, WORK/semantic_layer.csv and WORK/hardware.csv."""
import argparse
import calendar
import csv
import datetime as dt
import gzip
import hashlib
import json
import os
import platform
import re
import sqlite3
import sys
import time
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
GW = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(GW, "..", "..", "..", "kernel"))
sys.path.insert(0, GW)


def rows(name):
    p = os.path.join(HERE, name)
    if not os.path.exists(p):
        return []
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


# ------------------------------------------------------------------ SQL helpers (registered as functions)
PLACEHOLDER = {"9999-12-31", "1900-01-01", "0001-01-01"}


def nd(x):
    """Any date form the feeds use, as YYYY-MM-DD; placeholders and blanks are NULL."""
    x = (x or "").strip()
    if not x:
        return None
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}.*", x):
        d = x[:10]
    elif re.fullmatch(r"\d{1,2}/\d{1,2}/\d{4}", x):
        m, dd, y = x.split("/")
        d = "%s-%02d-%02d" % (y, int(m), int(dd))
    elif re.fullmatch(r"\d{8}(\d{4,6})?", x):
        d = "%s-%s-%s" % (x[:4], x[4:6], x[6:8])
    else:
        return None
    if d in PLACEHOLDER:
        return None
    try:
        dt.date(int(d[:4]), int(d[5:7]), int(d[8:10]))
    except ValueError:
        return None
    return d


def nx(x):
    return (x or "").replace(".", "").strip().upper()


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def lpad(x, n):
    x = (x or "").strip()
    return x.zfill(int(n)) if x and x.isdigit() else x


def npi_ok(npi):
    s = (npi or "").strip()
    if not re.fullmatch(r"\d{10}", s):
        return 0
    digits = [int(c) for c in "80840" + s[:9]]
    total = 0
    for i, d in enumerate(reversed(digits)):
        if i % 2 == 0:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return int((10 - total % 10) % 10 == int(s[9]))


def statements(sql):
    out, depth, quote, cur = [], 0, False, ""
    for ch in sql:
        if ch == "'":
            quote = not quote
        if not quote:
            depth += ch == "("
            depth -= ch == ")"
            if ch == ";" and depth == 0:
                out.append(cur.strip())
                cur = ""
                continue
        cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


def ym_diff(ym_a, ym_b):
    """Whole months between YYYY-MM strings (ym_a - ym_b)."""
    return (int(ym_a[:4]) - int(ym_b[:4])) * 12 + (int(ym_a[5:7]) - int(ym_b[5:7]))


# ------------------------------------------------------------------ the run
class Run:
    def __init__(self, a):
        self.a = a
        os.makedirs(a.work, exist_ok=True)
        path = os.path.join(a.work, "work.db")
        for p in (path, path + "-wal", path + "-shm",
                  os.path.join(a.work, "store.db"),
                  os.path.join(a.work, "store.db-wal"),
                  os.path.join(a.work, "store.db-shm")):
            if os.path.exists(p) and not (a.finish or a.resume):
                os.remove(p)
        self.db = sqlite3.connect(path, isolation_level=None)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=OFF")
        self.db.execute("PRAGMA cache_size=-400000")
        for name, fn, n in (("nd", nd, 1), ("nx", nx, 1), ("num", num, 1), ("lpad", lpad, 2), ("npi_ok", npi_ok, 1)):
            self.db.create_function(name, n, fn, deterministic=True)
        if a.finish:
            self.checks, self.hcc, self.store = {}, None, None
            return
        if a.resume:
            self.setup(a)
            self.reload()
            return
        self.fresh = True
        self.setup(a)

    def setup(self, a):
        self.fresh = getattr(self, "fresh", False)
        if self.fresh:
            for t in rows("tables.csv"):
                self.db.execute("CREATE TABLE %s (%s)" % (t["table"], t["columns"]))
                for i, cols in enumerate(c for c in t["index"].split("|") if c):
                    self.db.execute("CREATE INDEX ix_%s_%d ON %s (%s)" % (t["table"], i, t["table"], cols))
            self.db.execute("CREATE TABLE months (ym PRIMARY KEY, first, last)")
        self.checks = defaultdict(list)
        for c in rows("checks.csv"):
            self.checks[c["feed"]].append(c)
        self.conform = rows("conform.csv")
        self.attrs = rows("attrs.csv")
        self.fields = rows("fields.csv")
        self.edges = rows("edges.csv")
        self.feeds = {r["feed"]: r for r in csv.DictReader(open(os.path.join(GW, "spec", "feeds.csv"), encoding="utf-8"))}
        self.manifest = defaultdict(list)
        for r in csv.DictReader(open(os.path.join(a.staging, "MANIFEST.csv"), encoding="utf-8")):
            self.manifest[r["delivery_month"]].append(r)
        self.bodies = {}
        self.raw_cols = {}
        self.fac_kind = {}
        self.b_seen_ver = set()
        self.b_active = defaultdict(list)    # (src, member, from_dt, thru_dt, npi, hcpcs) -> [[chain, ver, paid]]
        self.b_pending = defaultdict(list)   # (src, member, from_dt, thru_dt, npi, hcpcs) -> [chain]
        self.store = None
        self.seconds = 0
        self.dirty, self.status, self.status_new, self.risk_scored = set(), {}, set(), set()
        self.sem_verdicts = []
        if not a.no_admit:
            import derpybase_mini as k
            import semantic_layer as sl
            self.k, self.sl = k, sl
            self.store = k.connect(os.path.join(a.work, "store.db"))
            # WAL + 200 MB page cache while keeping D1 synchronous=FULL durability intact.
            self.store.execute("PRAGMA journal_mode=WAL")
            self.store.execute("PRAGMA cache_size=-200000")
        if a.meta:
            import score
            self.hcc = score.HCC(score.Meta(a.meta))
        else:
            self.hcc = None

    def reload(self):
        """Pick up a saved load (WORK/work.db + store.db) where it stopped, so the last drops can be loaded live."""
        for (t,) in self.db.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name GLOB 'raw_*'").fetchall():
            self.raw_cols[t[4:]] = [r[1] for r in self.db.execute("PRAGMA table_info(%s)" % t) if not r[1].startswith("_")]
        self.bodies = {(f, b): n for f, b, n in self.db.execute("SELECT feed, body, file FROM bodies")}
        for ccn, kind in self.db.execute("SELECT ccn, facility_type FROM raw_FAC_ROSTER ORDER BY _drop"):
            self.fac_kind[lpad(ccn, 6)] = kind
        for r in self.db.execute("SELECT mbi, payment_month, sex, dob, medicaid, dual_status_code, orec, lti, raf_part_c, run_month "
                                 "FROM raw_CMS_RISK WHERE _held IS NULL ORDER BY run_month"):
            self.status[(r[0], r[1])] = r
        self.dirty = {(m, int(y)) for m, y in self.db.execute("SELECT member, dx_year FROM risk_dirty")}
        self.risk_scored = {(m, int(y)) for m, y in self.db.execute("SELECT member, dx_year FROM a_risk")}
        self.seconds = self.db.execute("SELECT count(*) FROM timing WHERE stage = 'admit'").fetchone()[0] + 1
        self.done = {d for (d,) in self.db.execute("SELECT DISTINCT drop_month FROM timing WHERE stage = 'layer'")}
        # Rebuild Part B/D active chain index from c_ver + c_claim so resumed drops chain cleanly.
        for src, ver in self.db.execute("SELECT src, ver FROM c_ver WHERE src IN ('B', 'D')"):
            self.b_seen_ver.add((src, ver))
        mbi_map = dict(self.db.execute("SELECT mbi, member FROM c_mbi").fetchall())
        for src, tbl, npi_col in (("B", "raw_CCLF5", "rndrg_prvdr_npi_num"), ("D", "raw_CCLF6", "payto_prvdr_npi_num")):
            if tbl[4:] not in self.raw_cols:
                continue
            by_ver = {r[0]: (r[1], r[2]) for r in self.db.execute(
                "SELECT cur_clm_uniq_id, %s, clm_line_hcpcs_cd FROM %s WHERE _held IS NULL" % (npi_col, tbl))}
            for ch, ver, mbi, fdt, tdt, paid in self.db.execute(
                    "SELECT chain, ver, mbi, from_dt, thru_dt, paid FROM c_claim WHERE src = ?", (src,)):
                npi, hcpcs = by_ver.get(ver, ("", ""))
                mem = mbi_map.get(mbi, "mbi:" + mbi)
                self.b_active[(src, mem, fdt or "", tdt or "", npi, hcpcs)].append([ch, ver, paid or 0.0])
        if self.store is not None:
            self.admitted = {(e, a_): v for e, a_, v in self.store.execute(
                "SELECT entity, attr, value FROM current WHERE NOT entity GLOB 'term:*' AND admitted_in GLOB 'gw-2*'")}

    # -------------------------------------------------- bookkeeping
    def time(self, drop, stage, t0, n=0):
        self.db.execute("INSERT INTO timing VALUES (?,?,?,?)", (drop, stage, round(time.time() - t0, 3), n))

    def receipt(self, drop, stage, feed, file, n, status, detail=""):
        self.db.execute("INSERT INTO receipts VALUES (?,?,?,?,?,?,?)", (drop, stage, feed, file, n, status, detail))

    def learned(self, drop):
        self.seconds += 1
        return "%s-08T00:%02d:%02dZ" % (drop, (self.seconds // 60) % 60, self.seconds % 60)

    # -------------------------------------------------- 1 land
    def land(self, drop):
        t0 = time.time()
        landed = []
        got = set()
        manifest_files = set()
        landed_counts = {}
        cclf0_path = None
        self.db.execute("BEGIN")
        for m in self.manifest[drop]:
            p = os.path.join(self.a.staging, drop, m["file"])
            got.add(m["feed"])
            manifest_files.add(m["file"])
            if not os.path.exists(p):
                self.receipt(drop, "land", m["feed"], m["file"], 0, "held", "file named in the manifest is missing")
                continue
            data = open(p, "rb").read()
            n = max(0, data.count(b"\n") - 1)
            exp_rows = int(m["rows"])
            problems = []
            if len(data) != int(m["bytes"]):
                problems.append("bytes %d, manifest says %s" % (len(data), m["bytes"]))
            if hashlib.sha256(data).hexdigest() != m["sha256"]:
                problems.append("sha256 differs from the manifest")
            if n < exp_rows:
                problems.append("rows %d fewer than manifest %d" % (n, exp_rows))
            if problems:
                self.receipt(drop, "land", m["feed"], m["file"], n, "held", "; ".join(problems))
                continue
            body = hashlib.sha256(data.split(b"\n", 1)[-1]).hexdigest()
            if n > 0 and (m["feed"], body) in self.bodies:
                first = self.bodies[(m["feed"], body)]
                same_drop = any(x["file"] == first for x in self.manifest[drop])
                self.receipt(drop, "land", m["feed"], m["file"], n, "resend" if same_drop else "unchanged",
                             "same rows as %s; not staged again" % first)
                landed_counts[m["file"]] = exp_rows
                continue
            self.bodies[(m["feed"], body)] = m["file"]
            self.db.execute("INSERT INTO bodies VALUES (?,?,?)", (m["feed"], body, m["file"]))
            detail = "empty file" if n <= 0 else (
                "line count %d > manifest rows %d (verify repeated headers in stage)" % (n, exp_rows) if n > exp_rows else "")
            self.receipt(drop, "land", m["feed"], m["file"], n, "landed", detail)
            landed.append((m["feed"], m["file"], p, exp_rows))
            landed_counts[m["file"]] = exp_rows
            if m["feed"] == "CCLF0":
                cclf0_path = p
        # Flag any unmanifested files sitting in the drop folder
        drop_dir = os.path.join(self.a.staging, drop)
        if os.path.isdir(drop_dir):
            for fn in sorted(os.listdir(drop_dir)):
                if fn not in manifest_files and os.path.isfile(os.path.join(drop_dir, fn)):
                    self.receipt(drop, "land", "UNKNOWN", fn, 0, "unmanifested",
                                 "file present in drop folder but absent from MANIFEST.csv; not staged")
        # Cross-check CCLF0 control counts against landed CCLF1-9 files (D20 control reconciliation)
        if cclf0_path:
            with open(cclf0_path, newline="", encoding="utf-8-sig") as f:
                for row in csv.DictReader(f):
                    fn = (row.get("file_name") or "").strip()
                    rc_s = (row.get("record_count") or "").strip()
                    if fn and rc_s.isdigit() and fn in landed_counts and landed_counts[fn] != int(rc_s):
                        self.receipt(drop, "land", row.get("file_type", "CCLF0"), fn, landed_counts[fn],
                                     "cclf0-mismatch", "CCLF0 says %s records, file has %d" % (rc_s, landed_counts[fn]))
        for feed, f in self.feeds.items():
            if f["cadence"] == "monthly" and feed not in got:
                self.receipt(drop, "land", feed, "", 0, "missing", "no file this month")
        self.time(drop, "land", t0, len(landed))
        self.db.execute("COMMIT")
        return landed

    # -------------------------------------------------- 2 stage
    def stage(self, drop, landed):
        t0 = time.time()
        total = 0
        self.db.execute("BEGIN")
        for feed, name, p, exp_rows in landed:
            with open(p, newline="", encoding="utf-8-sig") as f:
                rd = csv.reader(f)
                head = next(rd, None)
                if not head:
                    continue
                head = [h.strip().lstrip("\ufeff") for h in head]
                h0 = head[0]
                hlen = len(head)
                t = "raw_" + feed
                have = self.raw_cols.get(feed)
                if have is None:
                    self.db.execute('CREATE TABLE %s (%s, _drop, _file, _line INTEGER, _held)' % (t, ", ".join('"%s"' % h for h in head)))
                    self.db.execute("CREATE INDEX ix_%s_drop ON %s (_drop)" % (t, t))
                    if feed == "MCD_ROSTER":
                        self.db.execute("CREATE INDEX ix_roster_mid ON raw_MCD_ROSTER (medicaid_id, _drop)")
                        self.db.execute("CREATE INDEX ix_roster_mt ON raw_MCD_ROSTER (maintenance_type, medicaid_id, _drop)")
                        self.db.execute("CREATE INDEX ix_roster_mbi ON raw_MCD_ROSTER (mbi)")
                    elif feed == "CCLF9":
                        self.db.execute("CREATE INDEX ix_cclf9_prvs ON raw_CCLF9 (prvs_num)")
                        self.db.execute("CREATE INDEX ix_cclf9_crnt ON raw_CCLF9 (crnt_num)")
                    elif feed == "CAP_820":
                        self.db.execute("CREATE INDEX ix_cap_cov ON raw_CAP_820 (coverage_month)")
                    have = self.raw_cols[feed] = list(head)
                added = [h for h in head if h not in have]
                for h in added:
                    self.db.execute('ALTER TABLE %s ADD COLUMN "%s"' % (t, h))
                    have.append(h)
                cols = head + ["_drop", "_file", "_line"]
                sql = "INSERT INTO %s (%s) VALUES (%s)" % (t, ", ".join('"%s"' % c for c in cols), ", ".join("?" * len(cols)))
                batch, repeats, wide_rows = [], 0, 0
                for i, r in enumerate(rd, start=2):
                    # Fast path: only run strip/lstrip list comparison when first cell matches header[0].
                    if r and (r[0] == h0 or r[0].strip().lstrip("\ufeff") == h0):
                        if [x.strip().lstrip("\ufeff") for x in r] == head:
                            repeats += 1
                            continue
                    rlen = len(r)
                    if rlen < hlen:
                        r = r + [""] * (hlen - rlen)
                    elif rlen > hlen:
                        wide_rows += 1
                        r = r[:hlen]
                    r.append(drop)
                    r.append(name)
                    r.append(i)
                    batch.append(r)
                self.db.executemany(sql, batch)
                total += len(batch)
                detail = []
                if repeats:
                    detail.append("%d repeated header line(s) skipped" % repeats)
                if added:
                    detail.append("new column(s): " + ", ".join(added))
                if wide_rows:
                    detail.append("%d row(s) had extra columns beyond header" % wide_rows)
                if exp_rows is not None and len(batch) != exp_rows:
                    detail.append("staged %d rows vs manifest %d" % (len(batch), exp_rows))
                self.receipt(drop, "stage", feed, name, len(batch), "staged", "; ".join(detail))
        self.time(drop, "stage", t0, total)
        self.db.execute("COMMIT")

    # -------------------------------------------------- 3 gate
    def gate(self, drop, landed):
        t0 = time.time()
        self.ensure_raw()
        y, m = int(drop[:4]), int(drop[5:7])
        params = {"drop": drop, "drop_end": "%s-%02d" % (drop, calendar.monthrange(y, m)[1])}
        held = 0
        self.db.execute("BEGIN")
        for feed in sorted({f for f, _, _, _ in landed}):
            t = "raw_" + feed
            for c in self.checks.get(feed, []):
                if c["level"] == "file":
                    hit = self.db.execute("SELECT " + c["test"], params).fetchone()[0]
                    if hit:
                        cur = self.db.execute("UPDATE %s SET _held = :code WHERE _drop = :drop AND _held IS NULL" % t,
                                              dict(params, code=c["code"]))
                        self.db.execute("INSERT INTO holds VALUES (?,?,?,?,?,?,?,?)",
                                        (feed, drop, "*", 0, c["check"], c["code"], c["reason"], "file"))
                        held += cur.rowcount
                    continue
                where = "_drop = :drop AND (%s)" % c["test"]
                self.db.execute("INSERT INTO holds SELECT :feed, _drop, _file, _line, :check, :code, :reason, :level FROM %s "
                                "WHERE %s AND _held IS NULL" % (t, where),
                                dict(params, feed=feed, check=c["check"], code=c["code"], reason=c["reason"], level=c["level"]))
                if c["level"] == "hold":
                    held += self.db.execute("UPDATE %s SET _held = :code WHERE %s AND _held IS NULL" % (t, where),
                                            dict(params, code=c["code"])).rowcount
        self.time(drop, "gate", t0, held)
        self.db.execute("COMMIT")

    # -------------------------------------------------- 4 conform
    def months(self, drop):
        self.db.execute("DELETE FROM months")
        y, m = 2022, 1
        out = []
        while "%d-%02d" % (y, m) <= drop:
            out.append(("%d-%02d" % (y, m), "%d-%02d-01" % (y, m),
                        "%d-%02d-%02d" % (y, m, calendar.monthrange(y, m)[1])))
            y, m = (y + 1, 1) if m == 12 else (y, m + 1)
        self.db.executemany("INSERT INTO months VALUES (?,?,?)", out)

    def ensure_raw(self):
        """A feed that has not arrived yet still needs an empty raw table for gate/conform SQL to read."""
        need = {"CCLF1": "cur_clm_uniq_id,prvdr_oscar_num,bene_mbi_id,clm_type_cd,clm_from_dt,clm_thru_dt,clm_bill_fac_type_cd,clm_bill_clsfctn_cd,clm_bill_freq_cd,bene_ptnt_stus_cd,prncpl_dgns_cd,clm_pmt_amt,clm_adjsmt_type_cd,clm_cntl_num,clm_org_cntl_num,clm_admsn_type_cd,clm_nch_prmry_pyr_cd",
                "CCLF2": "cur_clm_uniq_id,clm_line_prod_rev_ctr_cd", "CCLF4": "cur_clm_uniq_id,clm_dgns_cd,clm_from_dt",
                "CCLF5": "cur_clm_uniq_id,clm_line_num,bene_mbi_id,clm_type_cd,clm_from_dt,clm_thru_dt,rndrg_prvdr_npi_num,clm_line_hcpcs_cd,hcpcs_1_mdfr_cd,clm_adjsmt_type_cd,clm_line_cvrd_pd_amt,clm_fed_type_srvc_cd,clm_dgns_1_cd,clm_dgns_2_cd,clm_dgns_3_cd,clm_dgns_4_cd",
                "CCLF6": "cur_clm_uniq_id,clm_line_num,bene_mbi_id,clm_type_cd,clm_from_dt,clm_thru_dt,payto_prvdr_npi_num,clm_line_hcpcs_cd,clm_adjsmt_type_cd,clm_line_cvrd_pd_amt",
                "CCLF7": "cur_clm_uniq_id,bene_mbi_id,clm_line_ndc_cd,clm_line_from_dt,prvdr_srvc_id_qlfyr_cd,clm_srvc_prvdr_gnrc_id_num,clm_line_days_suply_qty,clm_line_bene_pmt_amt,clm_adjsmt_type_cd,clm_line_rx_srvc_rfrnc_num,clm_line_rx_fill_num",
                "CCLF8": "bene_mbi_id,bene_sex_cd", "CCLF9": "crnt_num,prvs_num",
                "MCD_CLAIMS": "claim_id,line_no,original_claim_id,claim_status,adjustment_type,medicaid_id,claim_category,service_from,service_to,facility_ccn,dx1,paid_amount,allowed_amount",
                "MCD_ROSTER": "maintenance_type,maintenance_reason,medicaid_id,mbi,first_name,last_name,dob,sex,rate_cell,eligibility_start,eligibility_end,death_date,county_fips,dual_code,ltc_flag",
                "FAC_ROSTER": "facility_id,ccn,npi,tin,name,facility_type",
                "CLIN_ROSTER": "npi,last_name,first_name",
                "CMS_RISK": "run_month,payment_month,mbi,sex,dob,medicaid,dual_status_code,orec,lti,raf_part_c",
                "CAP_820": "coverage_month,medicaid_id,rate_cell,capitation_amount",
                "FIN": "facility_id,ccn,quarter,report_date,revenue_medicare,revenue_medicaid,revenue_plan,revenue_other,restated",
                "MDS": "assessment_id,facility_ccn,resident_mbi,resident_medicaid_id,A2300,J1800,M0300_highest_stage,submission_date"}
        for feed, cols in need.items():
            if feed not in self.raw_cols:
                head = cols.split(",")
                self.db.execute('CREATE TABLE raw_%s (%s, _drop, _file, _line INTEGER, _held)' % (feed, ", ".join('"%s"' % h for h in head)))
                self.raw_cols[feed] = head

    def conform_part_b(self, drop):
        """Conform CCLF5 (Part B) and CCLF6 (DME) versions without collapsing distinct adj=0 claims (CB22/D17)."""
        mbi_map = dict(self.db.execute("SELECT mbi, member FROM c_mbi").fetchall())
        ins = []
        for src, sql in (
            ("B", "SELECT cur_clm_uniq_id, clm_adjsmt_type_cd, bene_mbi_id, clm_type_cd, clm_from_dt, clm_thru_dt,"
                  " rndrg_prvdr_npi_num, clm_line_hcpcs_cd, clm_dgns_1_cd, clm_line_cvrd_pd_amt, clm_fed_type_srvc_cd"
                  " FROM raw_CCLF5 WHERE _drop = ? AND _held IS NULL ORDER BY cur_clm_uniq_id, rowid"),
            ("D", "SELECT cur_clm_uniq_id, clm_adjsmt_type_cd, bene_mbi_id, clm_type_cd, clm_from_dt, clm_thru_dt,"
                  " payto_prvdr_npi_num, clm_line_hcpcs_cd, '', clm_line_cvrd_pd_amt, ''"
                  " FROM raw_CCLF6 WHERE _drop = ? AND _held IS NULL ORDER BY cur_clm_uniq_id, rowid"),
        ):
            for ver, adj, mbi, ty, fdt_raw, tdt_raw, npi, hcpcs, dx1, paid_raw, svc in self.db.execute(sql, (drop,)):
                if (src, ver) in self.b_seen_ver:
                    continue   # exact cur_clm_uniq_id resend (B03)
                self.b_seen_ver.add((src, ver))
                fdt, tdt = nd(fdt_raw) or "", nd(tdt_raw) or ""
                paid = num(paid_raw)
                paid_val = 0.0 if paid is None else paid
                mem = mbi_map.get(mbi, "mbi:" + mbi)
                nat = (src, mem, fdt, tdt, npi or "", hcpcs or "")
                if adj == "0":
                    chain = "%s|%s" % (src, ver)
                    self.b_active[nat].append([chain, ver, paid_val])
                elif adj == "1":
                    # Match the cancel to the active chain with the same natural key and matching paid amount.
                    cands = self.b_active.get(nat, [])
                    idx = None
                    for i, (_, _, cp) in enumerate(cands):
                        if abs(cp - paid_val) < 0.01:
                            idx = i
                            break
                    if idx is None and cands:
                        idx = 0
                    if idx is not None:
                        chain = cands.pop(idx)[0]
                        self.b_pending[nat].append(chain)
                    else:
                        chain = "%s|%s" % (src, ver)
                elif adj == "2":
                    pend = self.b_pending.get(nat)
                    if pend:
                        chain = pend.pop(0)
                    else:
                        cands = self.b_active.get(nat, [])
                        chain = cands.pop(0)[0] if cands else "%s|%s" % (src, ver)
                    self.b_active[nat].append([chain, ver, paid_val])
                else:
                    chain = "%s|%s" % (src, ver)
                    self.b_active[nat].append([chain, ver, paid_val])
                ins.append((src, chain, ver, adj, mbi, "", ty, fdt or None, tdt or None,
                            "", "", "", nx(dx1), paid, drop, svc or "", ""))
        if ins:
            self.db.executemany(
                "INSERT INTO c_ver VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", ins)

    def conform_drop(self, drop, landed_feeds=None):
        t0 = time.time()
        y, m = int(drop[:4]), int(drop[5:7])
        params = {"drop": drop, "drop_end": "%s-%02d" % (drop, calendar.monthrange(y, m)[1])}
        self.months(drop)
        self.ensure_raw()
        lf = landed_feeds if landed_feeds is not None else set(self.feeds)
        feed_gate = {"fin": "FIN", "rx": "CCLF7", "mds": "MDS", "facility": "FAC_ROSTER"}
        self.db.execute("BEGIN")
        for step in self.conform:
            req_feed = feed_gate.get(step["step"])
            if req_feed and req_feed not in lf:
                continue
            if step["kind"] == "py":
                if step["step"] == "versions_b":
                    self.conform_part_b(drop)
                continue
            for s in statements(step["sql"]):
                self.db.execute(s, {k: v for k, v in params.items() if ":" + k in s})
        n = self.db.execute("SELECT count(*) FROM touched").fetchone()[0]
        for r in self.db.execute("SELECT ccn, facility_type FROM raw_FAC_ROSTER WHERE _drop = ?", (drop,)):
            self.fac_kind[lpad(r[0], 6)] = r[1]
        self.time(drop, "conform", t0, n)
        self.db.execute("COMMIT")

    # -------------------------------------------------- 5 admit (DERPYBase kernel gate)
    def dictionary(self):
        terms = []
        seen_terms = set()
        for a in self.attrs:
            e = "term:" + a["attr"]
            seen_terms.add(a["attr"])
            terms += [(e, "meaning", a["meaning"]), (e, "type", a["type"]), (e, "owner", "Gearwell pipeline (invented plan)")]
            terms.append((e, "blank_meaning", "not sent"))
        for f in self.fields:
            fn = f["field"]
            if fn not in seen_terms:
                e = "term:" + fn
                seen_terms.add(fn)
                terms += [(e, "meaning", f["meaning"]), (e, "type", f["type"]),
                          (e, "owner", "Gearwell semantic layer (invented plan)"), (e, "blank_meaning", "not sent")]
                for extra in ("unit", "grain", "period_anchor"):
                    ev = (f.get(extra) or "").strip()
                    if ev:
                        terms.append((e, extra, ev))
        self.sl.install(self.store, "2022-01-01T00:00:00Z")
        self.sl.admit_rows(self.store, "gw-dictionary", terms, "2022-01-01T00:00:01Z")
        # Admit semantic layer fields, relationships, and honesty caveat notes (stages.csv layer contract).
        sem_rows = []
        for f in self.fields:
            fe = "field:" + f["field"]
            for col in ("label", "role", "entity_kind", "source_attr", "transform",
                        "aggregation", "additivity", "role_play", "sensitivity", "source_family"):
                v = (f.get(col) or "").strip()
                if v:
                    sem_rows.append((fe, col, v))
        for ed in self.edges:
            ee = ed["edge"]
            sem_rows += [
                (ee, "from", ed["from_entity"]),
                (ee, "kind", ed["kind"]),
                (ee, "to", ed["to_entity"]),
                (ee, "rule", ed["rule"]),
                (ee, "join_from", ed["join_from"]),
                (ee, "cardinality", ed["cardinality"]),
            ]
        sem_rows += [
            ("note:gw-b40-cents", "subject", "field:gw_paid_total"),
            ("note:gw-b40-cents", "note_kind", "caveat"),
            ("note:gw-b40-cents", "note_text",
             "B40: one drop of MCD_CLAIMS arrived in cents (100x history) and is held whole by gate K09 until a person approves rescaling."),
            ("note:gw-b01-ibnr", "subject", "field:gw_paid_total"),
            ("note:gw-b01-ibnr", "note_kind", "caveat"),
            ("note:gw-b01-ibnr", "note_text",
             "B01: recent service months have an undelivered lag tail past runout; see a_ibnr and a_cost_recon for completion-factor estimates."),
        ]
        if sem_rows:
            self.sl.admit_rows(self.store, "gw-semantic-model", sem_rows, "2022-01-01T00:00:02Z")
        self.admitted = {}

    def admit(self, drop):
        if self.store is None:
            return
        t0 = time.time()
        staged = []
        by_kind = defaultdict(list)
        for a in self.attrs:
            by_kind[a["kind"]].append(a)
        cols = [a["column"] for a in by_kind["member"]]
        for r in self.db.execute("SELECT medicaid_id, %s FROM c_member" % ", ".join(cols)):
            ent = "member:" + r[0]
            for a, v in zip(by_kind["member"], r[1:]):
                if v in (None, ""):
                    continue
                if self.admitted.get((ent, a["attr"])) != v:
                    staged.append((ent, a["attr"], v))
        q = ("SELECT c.chain, c.src, CASE WHEN c.member LIKE 'mbi:%' THEN c.member ELSE 'member:' || c.member END,"
             " c.type_cd, c.from_dt, c.thru_dt, c.ccn, c.pdx, printf('%.2f', c.paid), c.ver FROM c_claim c"
             " WHERE c.chain IN (SELECT chain FROM touched)")
        alive = set()
        for r in self.db.execute(q):
            ent = "claim:" + r[0]
            alive.add(r[0])
            for attr, v in zip(("gw_claim_source", "gw_claim_member", "gw_claim_type", "gw_service_from", "gw_service_thru",
                                "gw_facility_ccn", "gw_principal_dx", "gw_paid", "gw_claim_version"), r[1:]):
                if v in (None, ""):
                    continue
                if self.admitted.get((ent, attr)) != v:
                    staged.append((ent, attr, v))
        for (ch,) in self.db.execute("SELECT chain FROM touched").fetchall():
            if ch not in alive and ("claim:" + ch, "gw_paid") in self.admitted:
                staged += [("claim:" + ch, "gw_paid", "0.00"), ("claim:" + ch, "gw_claim_version", "cancelled")]
        if staged:
            self.sl.admit_rows(self.store, "gw-" + drop, staged, self.learned(drop), origin="observed", source="gearwell-" + drop)
            for e, at, v in staged:
                self.admitted[(e, at)] = v
        self.time(drop, "admit", t0, len(staged))

    # -------------------------------------------------- 6 analytic
    def analytic(self, drop):
        t0 = time.time()
        db = self.db
        db.execute("BEGIN")
        # Incremental a_cost_month: only recompute members whose claims changed in this drop.
        touched_all_members = [r[0] for r in db.execute(
            "SELECT DISTINCT member FROM c_claim WHERE chain IN (SELECT chain FROM touched)")]
        db.execute("CREATE TEMP TABLE IF NOT EXISTS tcm (member PRIMARY KEY)")
        db.execute("DELETE FROM tcm")
        if touched_all_members:
            db.executemany("INSERT OR IGNORE INTO tcm VALUES (?)", [(x,) for x in touched_all_members])
            db.execute("DELETE FROM a_cost_month WHERE member IN (SELECT member FROM tcm)")
            db.execute("INSERT INTO a_cost_month SELECT c.member, substr(c.from_dt, 1, 7), c.src, sum(c.paid)"
                       " FROM c_claim c WHERE c.member IN (SELECT member FROM tcm) GROUP BY 1, 2, 3")
        # Incremental a_cap_month and a_cap_cell: upsert only this drop's CAP_820 deltas (O(drop_rows), zero full scan!).
        db.execute("""
            INSERT INTO a_cap_month (member, ym, cap)
            SELECT coalesce(a.canonical_id, r.medicaid_id), r.coverage_month, sum(num(r.capitation_amount))
            FROM raw_CAP_820 r LEFT JOIN c_member_alias a ON a.medicaid_id = r.medicaid_id
            WHERE r._drop = ? AND r._held IS NULL
            GROUP BY 1, 2
            ON CONFLICT(member, ym) DO UPDATE SET cap = cap + excluded.cap
        """, (drop,))
        db.execute("""
            INSERT INTO a_cap_cell (member, ym, rate_cell, cap)
            SELECT coalesce(a.canonical_id, r.medicaid_id), r.coverage_month, coalesce(r.rate_cell, ''), sum(num(r.capitation_amount))
            FROM raw_CAP_820 r LEFT JOIN c_member_alias a ON a.medicaid_id = r.medicaid_id
            WHERE r._drop = ? AND r._held IS NULL
            GROUP BY 1, 2, 3
            ON CONFLICT(member, ym, rate_cell) DO UPDATE SET cap = cap + excluded.cap
        """, (drop,))
        # Stays and ED visits, rebuilt incrementally for members touched by Part A claims in this drop.
        members = [r[0] for r in db.execute(
            "SELECT DISTINCT c.member FROM c_claim c WHERE c.src = 'A' AND c.chain IN (SELECT chain FROM touched)")]
        db.execute("CREATE TEMP TABLE IF NOT EXISTS tm (member PRIMARY KEY)")
        db.execute("DELETE FROM tm")
        db.executemany("INSERT OR IGNORE INTO tm VALUES (?)", [(x,) for x in members])
        db.execute("DELETE FROM a_stay WHERE member IN (SELECT member FROM tm)")
        db.execute("DELETE FROM a_ed WHERE member IN (SELECT member FROM tm)")
        claims = defaultdict(list)
        # Deterministic ordering on same-day transfers (CB14/D11): transferring claim (status='02') sorts before receiving claim.
        for r in db.execute(
                "SELECT c.member, c.type_cd, c.from_dt, c.thru_dt, c.ccn, c.status, c.paid, c.ed, c.obs, c.chain, c.adm_type"
                " FROM tm JOIN c_claim c ON c.member = tm.member AND c.src = 'A'"
                " ORDER BY c.from_dt, c.thru_dt, CASE WHEN c.status = '02' THEN 0 ELSE 1 END, c.ver"):
            claims[r[0]].append(r)
        stays, eds = [], []
        for mem, cl in claims.items():
            inst = [c for c in cl if c[1] in ("60", "20", "50") and c[2] and c[3]]
            cur = None
            for c in inst:
                kind = {"20": "SNF", "50": "HOSPICE"}.get(c[1]) or {"IRF": "IRF", "LTCH": "LTCH"}.get(self.fac_kind.get(c[4]), "IP")
                d0, d1 = dt.date.fromisoformat(c[2]), dt.date.fromisoformat(c[3])
                if cur and cur["kind"] == kind and d0 <= cur["d1"] + dt.timedelta(days=1) and (
                        c[4] == cur["fac"][-1] or (kind == "IP" and cur["status"] == "02")):
                    if c[4] != cur["fac"][-1]:
                        cur["fac"].append(c[4])
                        cur["transfers"] += 1
                    cur["d1"] = max(cur["d1"], d1)
                    cur["claims"] += 1
                    cur["paid"] += c[6] or 0
                    cur["status"] = c[5]
                    continue
                if cur:
                    stays.append(cur)
                adm_t = c[10] or ""
                cur = {"member": mem, "kind": kind, "d0": d0, "d1": d1, "fac": [c[4]], "claims": 1, "transfers": 0,
                       "status": c[5], "paid": c[6] or 0, "adm_type": adm_t, "planned": 1 if (kind == "IP" and adm_t == "3") else 0}
            if cur:
                stays.append(cur)
            ip_days = {s["d0"] for s in stays if s["member"] == mem and s["kind"] == "IP"}
            for c in cl:
                if c[1] == "40" and c[7] and not c[8] and c[2]:
                    d0 = dt.date.fromisoformat(c[2])
                    if d0 in ip_days or d0 + dt.timedelta(days=1) in ip_days:
                        continue
                    eds.append((mem, c[2], c[4], c[6]))
        for s in stays:
            s["via_ed"] = 0
        db.executemany("INSERT INTO a_stay VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                       [(s["member"], s["kind"], s["d0"].isoformat(), s["d1"].isoformat(), " ".join(s["fac"]), s["claims"],
                         s["transfers"], s["status"], round(s["paid"], 2), s["via_ed"], s["adm_type"], s["planned"]) for s in stays])
        db.executemany("INSERT INTO a_ed VALUES (?,?,?,?)", eds)
        self.time(drop, "analytic", t0, len(stays) + len(eds))
        db.execute("COMMIT")
        return members

    def finalize_analytics(self, last_drop):
        """Post-load analytical tables computed strictly from staging data (zero answer-key peeking):
        - a_stay_flags: B27 interior overlaps vs CB13/D12 boundary transitions vs B39 hospice-curative overlaps
        - a_ibnr: B01 completion-factor lag triangle from observed (drop_month - service_month) lags
        - a_cost_recon: full dollar reconciliation (observed, B10 crossover split, B40 held cents disclosure, B01 IBNR)
        - c_recon_flags: B28 CHOW, B30 roster/CCLF8 gaps, B31 twins, B35 sex mismatch, CB24 cap rate-cell mismatch."""
        t0 = time.time()
        db = self.db
        db.execute("BEGIN")
        # 1. Stay overlap classification (B27 vs CB13/D12 vs B39)
        db.execute("DELETE FROM a_stay_flags")
        db.execute("""
            INSERT INTO a_stay_flags
            SELECT a.member,
                   CASE
                     WHEN a.kind = 'HOSPICE' OR b.kind = 'HOSPICE' THEN 'B39-HOSPICE-STAY-OVERLAP'
                     WHEN a.discharge = b.admit OR b.discharge = a.admit THEN 'CB13-BOUNDARY-DAY-TRANSITION'
                     ELSE 'B27-INTERIOR-OVERLAP'
                   END,
                   a.kind || ':' || a.admit || '..' || a.discharge || '@' || a.facilities,
                   b.kind || ':' || b.admit || '..' || b.discharge || '@' || b.facilities,
                   'different facilities overlapping on calendar days'
            FROM a_stay a JOIN a_stay b
              ON a.member = b.member AND a.rowid < b.rowid
             AND a.admit <= b.discharge AND b.admit <= a.discharge
             AND a.facilities <> b.facilities
        """)
        db.execute("""
            INSERT INTO a_stay_flags
            SELECT DISTINCT h.member, 'B39-HOSPICE-CURATIVE-CLAIM',
                   'HOSPICE:' || h.admit || '..' || h.discharge,
                   c.type_cd || ':' || c.from_dt || '..' || c.thru_dt || '@' || c.chain,
                   'curative Part A IP/OP claim overlaps hospice stay'
            FROM a_stay h
            JOIN c_claim c ON c.member = h.member AND c.src = 'A' AND c.type_cd IN ('60', '40')
            WHERE h.kind = 'HOSPICE' AND c.from_dt <= h.discharge AND c.thru_dt >= h.admit
        """)
        # 2. B01 IBNR completion-factor lag triangle (observed delivery lags strictly from c_claim)
        db.execute("DELETE FROM a_ibnr")
        max_cov = db.execute("SELECT max(coverage_month) FROM raw_CAP_820 WHERE _held IS NULL AND coverage_month <> ''").fetchone()[0] or last_drop
        # Build empirical lag distribution from mature service months (at least 24 months before last_drop)
        lag_paid = defaultdict(lambda: defaultdict(float))   # src -> lag_months -> paid
        svc_paid = defaultdict(lambda: defaultdict(float))   # src -> service_ym -> paid
        for src, fdt, dm, paid in db.execute(
                "SELECT src, substr(from_dt, 1, 7), drop_month, paid FROM c_claim WHERE src IN ('A','B','D','M') AND from_dt IS NOT NULL"):
            if not fdt or fdt > max_cov:
                continue
            p = paid or 0.0
            svc_paid[src][fdt] += p
            age_at_end = ym_diff(last_drop, fdt)
            if age_at_end >= 24:
                lag = max(0, ym_diff(dm, fdt))
                lag_paid[src][min(lag, 24)] += p
        ibnr_rows = []
        total_ibnr = 0.0
        for src in ("A", "B", "D", "M"):
            tot_mature = sum(lag_paid[src].values())
            cum = {}
            run_s = 0.0
            for k_lag in range(25):
                run_s += lag_paid[src].get(k_lag, 0.0)
                cum[k_lag] = (run_s / tot_mature) if tot_mature > 0 else 1.0
            for ym, obs in sorted(svc_paid[src].items()):
                max_obs_lag = max(0, ym_diff(last_drop, ym))
                cf = cum.get(min(max_obs_lag, 24), 1.0)
                cf = max(cf, 0.10)   # floor to avoid unstable blowup if a month has zero mature basis
                est_ult = obs / cf
                ibnr = max(0.0, est_ult - obs)
                total_ibnr += ibnr
                ibnr_rows.append((src, ym, round(obs, 2), round(cf, 5), round(est_ult, 2), round(ibnr, 2)))
        db.executemany("INSERT INTO a_ibnr VALUES (?,?,?,?,?,?)", ibnr_rows)
        # 3. Dollar reconciliation table (observed + B10 crossover split + B40 held cents disclosure + B01 IBNR)
        db.execute("DELETE FROM a_cost_recon")
        obs_paid = db.execute("SELECT coalesce(sum(paid), 0) FROM c_claim WHERE src IN ('A','B','D','M')").fetchone()[0]
        mcd_xover = db.execute("SELECT coalesce(sum(paid), 0) FROM c_claim WHERE src = 'M' AND upper(type_cd) LIKE '%CROSSOVER%'").fetchone()[0]
        mcd_prim = db.execute("SELECT coalesce(sum(paid), 0) FROM c_claim WHERE src = 'M' AND upper(type_cd) NOT LIKE '%CROSSOVER%'").fetchone()[0]
        # Disclose held-units (B40 cents) estimated dollar equivalent WITHOUT admitting/altering the held file!
        held_units_raw = db.execute(
            "SELECT coalesce(sum(CASE WHEN claim_status='D' THEN 0 ELSE num(paid_amount) END), 0)"
            " FROM raw_MCD_CLAIMS WHERE _held = 'HOLD-UNITS'").fetchone()[0]
        held_units_est_dollars = held_units_raw / 100.0 if held_units_raw else 0.0
        est_ult_with_held = obs_paid + held_units_est_dollars + total_ibnr
        db.executemany("INSERT INTO a_cost_recon VALUES (?,?,?)", [
            ("observed_conformed_paid", round(obs_paid, 2), "sum of current conformed Medicare A/B/DME + Medicaid claims (excludes held files and Part D)"),
            ("medicaid_primary_paid", round(mcd_prim, 2), "B10 split: Medicaid primary claims (LTSS, NF, transport)"),
            ("medicaid_crossover_paid", round(mcd_xover, 2), "B10 split: Medicaid Medicare-crossover cost-sharing claims"),
            ("b40_held_units_disclosed_est_dollars", round(held_units_est_dollars, 2),
             "B40 disclosure: HOLD-UNITS file remains held awaiting approval; raw paid / 100 shown for reconciliation only"),
            ("b01_ibnr_lag_estimate", round(total_ibnr, 2), "B01 completion-factor estimate for undelivered lag tail past runout"),
            ("estimated_ultimate_with_held_disclosure", round(est_ult_with_held, 2),
             "observed_conformed_paid + b40_held_units_disclosed_est_dollars + b01_ibnr_lag_estimate"),
        ])
        # 4. Cross-feed reconciliation flags (B28, B30, B31, B35, CB24)
        db.execute("DELETE FROM c_recon_flags")
        db.execute("""
            INSERT INTO c_recon_flags
            SELECT 'B28-CHOW', 'facility', ccn, '', 'new CCN ' || ccn || ' linked to prior CCN ' || chow_from_ccn || ' via NPI ' || npi
            FROM c_facility WHERE chow_from_ccn <> ''
        """)
        db.execute("""
            INSERT INTO c_recon_flags
            SELECT 'B31-TWIN-MERGED', 'member', medicaid_id, '', 'merged into canonical ' || canonical_id || ' (' || reason || ')'
            FROM c_member_alias
        """)
        db.execute("""
            INSERT INTO c_recon_flags
            SELECT 'B30-ROSTER-NOT-CCLF8', 'member', medicaid_id, '', 'active Medicaid roster MBI ' || mbi || ' absent from CCLF8'
            FROM c_member WHERE mbi <> '' AND mbi NOT IN (SELECT bene_mbi_id FROM raw_CCLF8 WHERE _held IS NULL)
        """)
        db.execute("""
            INSERT INTO c_recon_flags
            SELECT 'B30-CCLF8-NOT-ROSTER', 'member', bene_mbi_id, '', 'CCLF8 MBI absent from Medicaid roster'
            FROM (SELECT DISTINCT bene_mbi_id FROM raw_CCLF8 WHERE _held IS NULL AND bene_mbi_id <> '')
            WHERE bene_mbi_id NOT IN (SELECT mbi FROM c_mbi WHERE member NOT LIKE 'mbi:%')
        """)
        db.execute("""
            INSERT INTO c_recon_flags
            SELECT DISTINCT 'B35-SEX-DISAGREE', 'member', m.medicaid_id, '',
                   'MCD_ROSTER sex=' || m.sex || ' vs CCLF8 sex=' || c.bene_sex_cd
            FROM c_member m JOIN c_mbi x ON x.member = m.medicaid_id
            JOIN raw_CCLF8 c ON c.bene_mbi_id = x.mbi AND c._held IS NULL
            WHERE m.sex IN ('1','2') AND c.bene_sex_cd IN ('1','2') AND m.sex <> c.bene_sex_cd
        """)
        db.execute("DROP TABLE IF EXISTS temp._roster_cells")
        db.execute("CREATE TEMP TABLE _roster_cells (member, rate_cell, PRIMARY KEY (member, rate_cell))")
        db.execute("""
            INSERT OR IGNORE INTO _roster_cells
            SELECT coalesce(al.canonical_id, r.medicaid_id), r.rate_cell
            FROM c_roster_norm r LEFT JOIN c_member_alias al ON al.medicaid_id = r.medicaid_id
            WHERE r.rate_cell <> ''
        """)
        db.execute("""
            INSERT INTO c_recon_flags
            SELECT 'CB24-CAP-CELL-MISMATCH', 'capitation', a.member || '|' || a.ym, '',
                   'CAP_820 net positive in rate_cell=' || a.rate_cell || ' never appeared on roster for this member'
            FROM a_cap_cell a
            LEFT JOIN _roster_cells rc ON rc.member = a.member AND rc.rate_cell = a.rate_cell
            WHERE a.rate_cell <> '' AND a.cap > 0.01 AND rc.member IS NULL
        """)
        db.execute("""
            INSERT INTO a_stay_flags
            SELECT s.member, 'B08-PLANNED-30D-READMIT',
                   'INDEX:' || s.admit || '..' || s.discharge,
                   'PLANNED_NEXT:' || t.admit || '..' || t.discharge,
                   '30-day readmission excluded as planned (adm_type=3)'
            FROM a_stay s JOIN a_stay t
              ON t.member = s.member AND s.kind = 'IP' AND t.kind = 'IP'
             AND s.status NOT IN ('20','07','02') AND t.planned = 1
             AND t.admit > s.discharge AND julianday(t.admit) - julianday(s.discharge) <= 30
        """)
        self.time("end", "recon", t0, db.execute("SELECT count(*) FROM a_stay_flags").fetchone()[0]
                  + db.execute("SELECT count(*) FROM c_recon_flags").fetchone()[0])
        db.execute("COMMIT")

    # -------------------------------------------------- 7 risk
    def risk(self, drop):
        """Score each member-year whose diagnoses changed, once CMS has sent the member's status for the payment year
        (or latest status in the diagnosis year when the member died or left before January of the payment year)."""
        if not self.hcc:
            return
        t0 = time.time()
        db = self.db
        for (mem, y) in db.execute(
                "SELECT DISTINCT c.member, substr(c.thru_dt, 1, 4) FROM c_claim c"
                " WHERE c.chain IN (SELECT chain FROM touched) AND c.thru_dt IS NOT NULL AND c.src IN ('A', 'B')"):
            if mem and y and int(y) + 1 in self.hcc.adj:
                self.dirty.add((mem, int(y)))
        for r in db.execute("SELECT mbi, payment_month, sex, dob, medicaid, dual_status_code, orec, lti, raf_part_c, run_month "
                            "FROM raw_CMS_RISK WHERE _drop = ? AND _held IS NULL ORDER BY run_month", (drop,)):
            prev = self.status.get((r[0], r[1]))
            self.status[(r[0], r[1])] = r
            pm = r[1] or ""
            if len(pm) >= 7:
                py_m = int(pm[:4])
                if pm.endswith("-01") and py_m in self.hcc.adj:
                    if prev is None or prev[:9] != r[:9]:
                        self.status_new.add((r[0], py_m - 1, True))
                elif (py_m + 1) in self.hcc.adj and prev is None:
                    # Only score once if never scored yet (catches mid-year deaths without 12x rescoring!).
                    self.status_new.add((r[0], py_m, False))
        mbis = defaultdict(set)
        member_of = {}
        for mbi, mem in db.execute("SELECT mbi, member FROM c_mbi"):
            mbis[mem].add(mbi)
            member_of[mbi] = mem
        for mbi, y, is_jan in self.status_new:
            if mbi in member_of:
                mem = member_of[mbi]
                if is_jan or (mem, y) not in self.risk_scored:
                    self.dirty.add((mem, y))
        self.status_new = set()

        def status_for(mem, y):
            if drop < "%d-12" % y:
                return None
            ids = mbis.get(mem) or ({mem[4:]} if mem.startswith("mbi:") else set())
            # Prefer payment-year Jan status, else fall back to latest CMS_RISK month in diagnosis year y (fixes mid-year death bias!).
            for pm in ("%d-01" % (y + 1),) + tuple("%d-%02d" % (y, m_) for m_ in range(12, 0, -1)):
                for mbi in ids:
                    row = self.status.get((mbi, pm))
                    if row is not None:
                        return row
            return None

        ready = defaultdict(set)
        for mem, y in self.dirty:
            if status_for(mem, y):
                ready[mem].add(y)
        db.execute("CREATE TEMP TABLE IF NOT EXISTS rm (member PRIMARY KEY)")
        db.execute("DELETE FROM rm")
        db.executemany("INSERT INTO rm VALUES (?)", [(m_,) for m_ in ready])
        dx = defaultdict(lambda: defaultdict(set))
        for mem, ty, code, src, svc, d in db.execute(
                "SELECT c.member, c.type_cd, x.dx, c.src, c.svc, substr(c.thru_dt, 1, 4)"
                " FROM rm JOIN c_claim c ON c.member = rm.member AND c.src IN ('A', 'B')"
                " JOIN c_dx x ON x.ver = c.ver"):
            if (src == "A" and ty in ("40", "60")) or (src == "B" and ty == "71" and svc == "1"):
                dx[mem][int(d)].add(code)
        db.execute("BEGIN")
        n = 0
        for mem, years in ready.items():
            for y in years:
                py = y + 1
                st_row = status_for(mem, y)
                dob = nd(st_row[3])
                if not dob:
                    continue
                age = py - int(dob[:4]) - ((2, 1) < (int(dob[5:7]), int(dob[8:10])))
                inst = st_row[7] == "Y"
                st = {"enrollment_status": "Institutional" if inst else "Continuing", "medicaid_status": "Yes",
                      "dual_status": "Full" if st_row[5] in ("02", "04", "08") else "Partial",
                      "orec": "Aged" if age >= 65 else "Disabled", "institutional_status": "Yes" if inst else "No",
                      "gender": "Female" if st_row[2] == "2" else "Male", "age": age,
                      "orig_disabled": st_row[6] == "1" and age >= 65}
                if inst:
                    st["medicaid_status"], st["dual_status"], st["orec"] = "", "", ""
                ps, lists = self.hcc.payment_score(py, st, dx[mem][y])
                db.execute("DELETE FROM a_risk WHERE member = ? AND py = ?", (mem, py))
                db.execute("INSERT INTO a_risk VALUES (?,?,?,?,?,?,?,?)",
                           (mem, py, y, ps["risk_score"], ps.get("raw_v24"), ps.get("raw_v28"),
                            " ".join(sorted({h for v in lists.values() for h in v[0]})), num(st_row[8])))
                self.dirty.discard((mem, y))
                self.risk_scored.add((mem, y))
                n += 1
        db.execute("DELETE FROM risk_dirty")
        db.executemany("INSERT INTO risk_dirty VALUES (?,?)", sorted(self.dirty))
        self.time(drop, "risk", t0, n)
        db.execute("COMMIT")

    # -------------------------------------------------- 8 layer + semantic surfaces + witnesses
    def layer(self, drop):
        """The drop is done: mark it, so a saved load can be picked up after it (--resume)."""
        t0 = time.time()
        self.time(drop, "layer", t0, 0)

    def build_semantic_surfaces(self, last_drop):
        """Build and S0-witness real semantic_layer.py surfaces (S1..S4) in store.db, and verify live sl.plan() queries."""
        if self.store is None or getattr(self.a, "skip_surfaces", False):
            return
        t0 = time.time()
        # Generate surfaces at a timestamp strictly after the final drop's admission.
        at_build = self.learned(last_drop)
        self.sl.build_surfaces(
            self.store, "claim", "member",
            ("paid_by_source_month", "gw_paid_total", ["gw_claim_source", "gw_service_month"]),
            at_build, audience="internal",
        )
        # Witness requests covering single-table aggregates, role-playing transforms, and claim->member joins.
        at_q = self.learned(last_drop)
        reqs = [
            {"measures": ["gw_paid_total"], "dimensions": ["gw_claim_source"], "known_at": at_q, "audience": "internal"},
            {"measures": ["gw_paid_total"], "dimensions": ["gw_claim_source", "gw_service_month"], "known_at": at_q, "audience": "internal"},
            {"measures": ["gw_paid_total"], "dimensions": ["gw_rate_cell"], "known_at": at_q, "audience": "internal"},
            {"measures": ["gw_claim_count"], "dimensions": ["gw_claim_source"], "known_at": at_q, "audience": "internal"},
        ]
        verdicts = []
        for surf in ("surface:tall_by_kind", "surface:wide_view", "surface:wide_table", "surface:paid_by_source_month"):
            at_w = self.learned(last_drop)
            bad = self.sl.witness(self.store, surf, reqs, at_w)
            row = self.store.execute("SELECT tier, form, witness, witness_of FROM sem_surfaces WHERE entity = ?", (surf,)).fetchone()
            verdicts.append({"surface": surf, "tier": row[0], "form": row[1], "witness": row[2],
                             "witness_of": row[3] or "", "mismatches": len(bad)})
        # Run a live planned query (with kernel receipt!) and check parity against work.db c_claim total.
        at_plan = self.learned(last_drop)
        planned = self.sl.plan(self.store, {"measures": ["gw_paid_total"], "dimensions": ["gw_claim_source"],
                                            "known_at": at_plan, "audience": "internal"}, record=True)
        sem_sum = round(sum(r["gw_paid_total"] for r in planned.get("rows", [])), 2)
        work_sum = round(self.db.execute("SELECT coalesce(sum(paid), 0) FROM c_claim WHERE src IN ('A','B','D','M')").fetchone()[0], 2)
        verdicts.append({"surface": "plan:gw_paid_total_by_source", "tier": "PLAN",
                         "form": planned.get("surface", ""), "witness": planned.get("status", ""),
                         "witness_of": "sem=%.2f|work=%.2f|diff=%.2f" % (sem_sum, work_sum, round(sem_sum - work_sum, 2)),
                         "mismatches": 0 if abs(sem_sum - work_sum) < 1.0 else 1})
        self.sem_verdicts = verdicts
        self.time("end", "layer", t0, len(verdicts))

    @staticmethod
    def _has(conn, name):
        return conn.execute("SELECT 1 FROM sqlite_master WHERE name = ?", (name,)).fetchone() is not None

    def witnesses(self):
        if not self.a.answer:
            return []
        t0 = time.time()
        key = {"member_month": "k_member_month", "discharges": "k_discharges", "episodes": "k_episodes",
               "ed_visits": "k_ed_visits", "member_year": "k_member_year", "members": "k_members",
               "facilities": "k_facilities"}
        self.db.execute("BEGIN")
        for f, t in key.items():
            p = os.path.join(self.a.answer, f + ".csv.gz")
            if not os.path.exists(p):
                continue
            with gzip.open(p, "rt", newline="", encoding="utf-8") as fh:
                rd = csv.reader(fh)
                head = next(rd)
                self.db.execute("CREATE TABLE %s (%s)" % (t, ", ".join('"%s"' % h for h in head)))
                self.db.executemany("INSERT INTO %s VALUES (%s)" % (t, ",".join("?" * len(head))), rd)
        self.db.execute("COMMIT")
        out = []
        for w in rows("witness.csv"):
            try:
                p = self.db.execute(w["pipeline_sql"]).fetchone()[0] or 0
                k = self.db.execute(w["answer_sql"]).fetchone()[0] or 0
            except sqlite3.OperationalError:
                continue
            gap = (p - k) / k if k else 0
            out.append({"witness": w["witness"], "what": w["what"], "pipeline": p, "answer_key": k,
                        "gap": round(gap, 4), "within": int(abs(gap) <= float(w["tolerance"]))})
        self.time("end", "witness", t0, len(out))
        return out

    # -------------------------------------------------- driver
    def go(self):
        if self.a.finish:
            for t in ("k_member_month", "k_discharges", "k_episodes", "k_ed_visits",
                      "k_member_year", "k_members", "k_facilities", "k_claims"):
                self.db.execute("DROP TABLE IF EXISTS " + t)
            self.dump(self.witnesses())
            return
        drops = sorted(d for d in os.listdir(self.a.staging) if re.fullmatch(r"\d{4}-\d{2}", d))
        if self.a.drops:
            drops = drops[:self.a.drops]
        done = getattr(self, "done", set())
        drops = [d for d in drops if d not in done]
        if self.a.last:
            drops = drops[:self.a.last]
        if self.store is not None and not self.a.resume:
            t0 = time.time()
            self.dictionary()
            self.time("start", "layer", t0, len(self.attrs) + len(self.fields))
        for d in drops:
            t0 = time.time()
            landed = self.land(d)
            self.stage(d, landed)
            self.gate(d, landed)
            self.conform_drop(d, {f for f, _, _, _ in landed})
            self.admit(d)
            self.analytic(d)
            self.risk(d)
            self.layer(d)
            if not self.a.quiet:
                print("%s  %6.1f s" % (d, time.time() - t0), file=sys.stderr, flush=True)
        if drops:
            self.finalize_analytics(drops[-1])
            self.build_semantic_surfaces(drops[-1])
        wit = self.witnesses()
        self.dump(wit)

    def dump(self, wit):
        w = self.a.work

        def save(name, cur):
            with open(os.path.join(w, name), "w", newline="", encoding="utf-8") as f:
                out = csv.writer(f, lineterminator="\n")
                out.writerow([c[0] for c in cur.description])
                out.writerows(cur)
        save("timing.csv", self.db.execute("SELECT * FROM timing"))
        save("receipts.csv", self.db.execute("SELECT * FROM receipts WHERE status <> 'landed' OR detail <> '' OR stage <> 'land'"))
        save("holds.csv", self.db.execute("SELECT feed, check_id, code, level, reason, count(*) n, min(drop_month), max(drop_month) "
                                          "FROM holds GROUP BY 1, 2, 3, 4, 5 ORDER BY n DESC"))
        if self._has(self.db, "a_cost_recon"):
            save("cost_recon.csv", self.db.execute("SELECT * FROM a_cost_recon"))
        if self._has(self.db, "c_recon_flags"):
            save("recon_flags.csv", self.db.execute("SELECT flag_code, entity_type, count(*) n FROM c_recon_flags GROUP BY 1, 2 ORDER BY 1"))
        if self._has(self.db, "a_stay_flags"):
            save("stay_flags.csv", self.db.execute("SELECT flag_code, count(*) n FROM a_stay_flags GROUP BY 1 ORDER BY 1"))
        if self.sem_verdicts:
            with open(os.path.join(w, "semantic_layer.csv"), "w", newline="", encoding="utf-8") as f:
                out = csv.DictWriter(f, list(self.sem_verdicts[0]), lineterminator="\n")
                out.writeheader()
                out.writerows(self.sem_verdicts)
        if wit:
            with open(os.path.join(w, "witness.csv"), "w", newline="", encoding="utf-8") as f:
                out = csv.DictWriter(f, list(wit[0]), lineterminator="\n")
                out.writeheader()
                out.writerows(wit)
        hw = {"box": self.a.box, "os": platform.platform(), "python": platform.python_version(),
              "sqlite": sqlite3.sqlite_version, "cpus": os.cpu_count(), "cpu": cpu_name(), "memory_gb": memory_gb(),
              "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        with open(os.path.join(w, "hardware.csv"), "w", newline="", encoding="utf-8") as f:
            out = csv.writer(f, lineterminator="\n")
            out.writerow(["box", "key", "value"])
            for kk, v in hw.items():
                out.writerow([self.a.box, kk, v])


def cpu_name():
    try:
        for line in open("/proc/cpuinfo"):
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or platform.machine()


def memory_gb():
    try:
        for line in open("/proc/meminfo"):
            if line.startswith("MemTotal"):
                return round(int(line.split()[1]) / 1048576, 1)
    except OSError:
        pass
    try:
        import ctypes

        class M(ctypes.Structure):
            _fields_ = [("l", ctypes.c_ulong), ("p", ctypes.c_ulong), ("t", ctypes.c_ulonglong)] + [("x%d" % i, ctypes.c_ulonglong) for i in range(6)]
        m = M()
        m.l = ctypes.sizeof(M)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return round(m.t / 2 ** 30, 1)
    except Exception:
        return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--staging", required=True)
    ap.add_argument("--answer")
    ap.add_argument("--meta", help="metadata folder from fetch_metadata.py (enables the risk stage)")
    ap.add_argument("--work", default=os.path.join(HERE, "out"))
    ap.add_argument("--drops", type=int, default=0)
    ap.add_argument("--box", default=platform.node())
    ap.add_argument("--no-admit", action="store_true", help="skip the kernel gate (the plain ETL route)")
    ap.add_argument("--skip-surfaces", action="store_true", help="skip building S1..S4 semantic surfaces at the end")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--resume", action="store_true", help="carry on from a saved load in WORK: load the drops it hasn't")
    ap.add_argument("--last", type=int, default=0, help="with --resume: load only this many more drops")
    ap.add_argument("--finish", action="store_true", help="reopen WORK/work.db from a finished load and only run the witnesses and outputs")
    a = ap.parse_args()
    t0 = time.time()
    Run(a).go()
    print(json.dumps({"seconds": round(time.time() - t0, 1)}))


if __name__ == "__main__":
    main()
