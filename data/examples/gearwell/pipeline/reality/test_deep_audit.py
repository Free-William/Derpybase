#!/usr/bin/env python3
"""C84 deep audit (Antigravity, 12-26): sixteen findings, each now a case that must come out right.

The scenarios are Antigravity's own reproducer (Drive Discussions, 2026-12-26-c84-reality-deep-audit-antigravity-derpy.py),
kept as written: hand-made feed files go through the real pipeline (run.py land/stage/gate/conform/analytic), then
reality.py run/trace, export.py and, when node is here, the Studio suite's owndata.js. Only the expectations changed:
the reproducer asserted each bug was there; this test asserts each is gone and its control still behaves.

Written by the Claude thread that fixed the same findings in parallel (PR 1243, closed in favour of PR 1240).

Standard library only:  python test_deep_audit.py"""

import contextlib
import csv
import hashlib
import io
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import zipfile
from types import SimpleNamespace


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def load_layouts(gw_dir: str) -> dict[str, list[str]]:
    cols: dict[str, list[str]] = {}
    with open(os.path.join(gw_dir, "spec", "layouts.csv"), newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            cols.setdefault(r["feed"], []).append(r["column"])
    return cols


def write_drop(staging: str, manifest_rows: list[dict], layouts: dict[str, list[str]],
               drop: str, feed_rows: dict[str, list[dict]]) -> None:
    ddir = os.path.join(staging, drop)
    os.makedirs(ddir, exist_ok=True)
    for feed, recs in feed_rows.items():
        cols = layouts[feed]
        fn = f"{feed}_{drop}.csv"
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(cols)
        for rec in recs:
            w.writerow([rec.get(c, "") for c in cols])
        data = buf.getvalue().encode("utf-8")
        with open(os.path.join(ddir, fn), "wb") as fh:
            fh.write(data)
        manifest_rows.append({
            "delivery_month": drop,
            "feed": feed,
            "file": fn,
            "bytes": str(len(data)),
            "sha256": sha256_bytes(data),
        })


def finish_manifest(staging: str, manifest_rows: list[dict]) -> None:
    with open(os.path.join(staging, "MANIFEST.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["delivery_month", "feed", "file", "bytes", "sha256"], lineterminator="\n")
        w.writeheader()
        w.writerows(manifest_rows)


def run_pipeline(repo: str, drops_spec: list[tuple[str, dict[str, list[dict]]]],
                 run_mod, reality_mod, layouts: dict[str, list[str]]):
    tmp = tempfile.mkdtemp(prefix="c84_r2_")
    staging = os.path.join(tmp, "staging")
    work = os.path.join(tmp, "work")
    os.makedirs(staging, exist_ok=True)
    mrows: list[dict] = []
    for drop, feeds in drops_spec:
        write_drop(staging, mrows, layouts, drop, feeds)
    finish_manifest(staging, mrows)
    args = SimpleNamespace(staging=staging, work=work, answer=None, meta=None,
                           drops=len(drops_spec), box="test", no_admit=True,
                           finish=False, resume=False)
    r = run_mod.Run(args)
    for drop, _ in drops_spec:
        landed = r.land(drop)
        r.stage(drop, landed)
        r.gate(drop, landed)
        r.conform_drop(drop)
        r.analytic(drop)
    counts = reality_mod.run(r.db, "audit")
    return tmp, work, r.db, counts


def member_flags(db: sqlite3.Connection, member: str) -> list[tuple[str, str, str, str, str]]:
    return db.execute(
        "SELECT rule, kind, a_chain, b_chain, detail FROM r_flag WHERE member = ? ORDER BY rule, a_chain, b_chain",
        (member,),
    ).fetchall()


def roster_row(mid: str, mbi: str, dob: str, sex: str, start: str = "2025-01-01",
               end: str = "", death: str = "") -> dict:
    return {
        "medicaid_id": mid,
        "mbi": mbi,
        "dob": dob,
        "sex": sex,
        "rate_cell": "ADULT",
        "eligibility_start": start,
        "eligibility_end": end,
        "death_date": death,
        "county_fips": "39049",
    }


def cclf1_row(uid: str, mbi: str, f: str, t: str, typ: str = "60", ccn: str = "360001",
              pdx: str = "I10", admtg: str = "", status: str = "01", paid: str = "1000.00",
              adj: str = "0", org: str = "") -> dict:
    return {
        "cur_clm_uniq_id": uid,
        "prvdr_oscar_num": ccn,
        "bene_mbi_id": mbi,
        "clm_type_cd": typ,
        "clm_from_dt": f,
        "clm_thru_dt": t,
        "clm_bill_fac_type_cd": "1",
        "clm_bill_clsfctn_cd": "1",
        "clm_bill_freq_cd": "1",
        "bene_ptnt_stus_cd": status,
        "prncpl_dgns_cd": pdx,
        "admtg_dgns_cd": admtg,
        "clm_pmt_amt": paid,
        "clm_adjsmt_type_cd": adj,
        "clm_cntl_num": uid,
        "clm_org_cntl_num": org or uid,
    }


def cclf3_row(uid: str, mbi: str, px: str, day: str, seq: str = "1") -> dict:
    return {
        "cur_clm_uniq_id": uid,
        "bene_mbi_id": mbi,
        "clm_type_cd": "60",
        "clm_val_sqnc_num": seq,
        "clm_prcdr_cd": px,
        "clm_prcdr_prfrm_dt": day,
    }


def cclf4_row(uid: str, mbi: str, dx: str, seq: str = "1") -> dict:
    return {
        "cur_clm_uniq_id": uid,
        "bene_mbi_id": mbi,
        "clm_type_cd": "60",
        "clm_val_sqnc_num": seq,
        "clm_dgns_cd": dx,
    }


def cclf5_row(uid: str, mbi: str, f: str, t: str, hcpcs: str = "99213", pos: str = "11",
              dx1: str = "I10", dx2: str = "", line_dx: str = "", paid: str = "120.00",
              adj: str = "0", npi: str = "1234567893", line_num: str = "1",
              line_from: str | None = None, mdfr: str = "") -> dict:
    return {
        "cur_clm_uniq_id": uid,
        "clm_line_num": line_num,
        "bene_mbi_id": mbi,
        "clm_type_cd": "71",
        "clm_from_dt": f,
        "clm_thru_dt": t,
        "clm_pos_cd": pos,
        "clm_line_from_dt": f if line_from is None else line_from,
        "clm_line_thru_dt": t,
        "clm_line_hcpcs_cd": hcpcs,
        "clm_line_cvrd_pd_amt": paid,
        "clm_line_dgns_cd": line_dx,
        "rndrg_prvdr_npi_num": npi,
        "clm_adjsmt_type_cd": adj,
        "hcpcs_1_mdfr_cd": mdfr,
        "clm_dgns_1_cd": dx1,
        "clm_dgns_2_cd": dx2,
    }


def mcd_claim_row(cid: str, mid: str, f: str, t: str, paid: str = "400.00", dx1: str = "I10",
                  dx2: str = "", cat: str = "OP", status: str = "P", adj: str = "0",
                  org: str = "", line_no: str = "1", ccn: str = "") -> dict:
    return {
        "claim_id": cid,
        "line_no": line_no,
        "original_claim_id": org or cid,
        "claim_status": status,
        "adjustment_type": adj,
        "medicaid_id": mid,
        "facility_ccn": ccn,
        "claim_category": cat,
        "service_from": f,
        "service_to": t,
        "allowed_amount": paid,
        "paid_amount": paid,
        "dx1": dx1,
        "dx2": dx2,
    }


def cclf8_row(mbi: str, dob: str, sex: str, death: str = "") -> dict:
    return {
        "bene_mbi_id": mbi,
        "bene_dob": dob,
        "bene_sex_cd": sex,
        "bene_death_dt": death,
    }


def run_node_owndata_version_check(repo: str, dsx_path: str) -> tuple[bool, str]:
    owndata = os.path.join(repo, "semantic-layer", "ux", "suite", "owndata.js")
    node_code = r"""
const fs = require('fs');
const path = require('path');
const toasts = [];
global.localStorage = { _d: {}, getItem(k){ return this._d[k] || null; }, setItem(k,v){ this._d[k] = String(v); } };
global.document = {
  addEventListener() {},
  getElementById() { return null; },
  body: {},
};
global.window = {
  addEventListener() {},
  SUITE: {
    R: { datasets: [], fields: [], own_hints: [], own_units: [], agg_rules: [] },
    D: {},
    rule: (k, d) => d,
    kit: { minmax: (a) => [Math.min(...a), Math.max(...a)] },
    fits: () => [{ id: 'table' }],
    byId: (tbl, id) => global.window.SUITE.R[tbl].find(x => x.id === id),
    fieldsOf: (id) => global.window.SUITE.R.fields.filter(f => f.dataset === id),
  },
  SUITE_APP: {
    pickDataset(id) { this.picked = id; },
    toast(msg) { toasts.push(msg); },
  },
  SUITE_ACTIONS: {},
};
let dropHandler = null;
global.document.addEventListener = (ev, fn) => { if (ev === 'drop') dropHandler = fn; };
require(process.argv[1]);
const buf = fs.readFileSync(process.argv[2]);
const file = {
  name: path.basename(process.argv[2]),
  arrayBuffer: async () => buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength),
};
(async () => {
  await dropHandler({
    preventDefault() {},
    dataTransfer: { types: ['Files'], files: [file] },
  });
  await new Promise(r => setTimeout(r, 150));
  console.log(JSON.stringify({ picked: global.window.SUITE_APP.picked || null, toasts }));
})();
"""
    proc = subprocess.run(
        ["node", "-e", node_code, owndata, dsx_path],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"node failed ({proc.returncode}): {proc.stderr}")
    res = json.loads(proc.stdout.strip().splitlines()[-1])
    opened = res["picked"] is not None
    toast = " | ".join(res["toasts"])
    return opened, toast


bad = 0


def ok(cond, what):
    global bad
    if not cond:
        bad += 1
    print(("ok   " if cond else "FAIL ") + what)


def rules_of(db, member, rule):
    return [f for f in member_flags(db, member) if f[0] == rule]


def main() -> int:
    repo = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
    gw = os.path.join(repo, "data", "examples", "gearwell")
    pipe = os.path.join(gw, "pipeline")
    sys.path.insert(0, pipe)
    sys.path.insert(0, os.path.join(pipe, "reality"))
    import run as run_mod  # noqa: E402
    import reality as reality_mod  # noqa: E402
    import export as export_mod  # noqa: E402
    layouts = load_layouts(gw)
    # ------------------------------------------------------------------
    # Batch 1: Core reality-check findings G1-G9 in one realistic 2-drop pipeline run
    # ------------------------------------------------------------------
    drop1_roster = [
        roster_row("M_G1_HELD", "MBIG1H", "1960-01-01", "M"),
        roster_row("M_G1_CTRL", "MBIG1C", "1960-01-01", "M"),
        roster_row("M_G2A_REP", "MBIG2A", "1965-01-01", "F"),
        roster_row("M_G2A_CTL", "MBIG2AC", "1965-01-01", "F"),
        roster_row("M_G2B_PD",  "MBIG2B", "1965-01-01", "F"),
        roster_row("M_G2B_CTL", "MBIG2BC", "1965-01-01", "F"),
        roster_row("M_G3A_NUL", "MBIG3A", "1950-01-01", "M", death="2025-03-01"),
        roster_row("M_G3A_CTL", "MBIG3AC", "1950-01-01", "M", death="2025-03-01"),
        roster_row("M_G3B_EXP", "MBIG3B", "1950-01-01", "M"),
        roster_row("M_G4_SNF",  "MBIG4S", "1945-01-01", "F"),
        roster_row("M_G4_CTL",  "MBIG4C", "1945-01-01", "F"),
        roster_row("M_G5_DAY0", "MBIG50", "1992-01-01", "F"),
        roster_row("M_G5_SAME", "MBIG5S", "1992-01-01", "F"),
        roster_row("M_G5_BACK", "MBIG5B", "1992-01-01", "F"),
        roster_row("M_G5_FWD",  "MBIG5F", "1992-01-01", "F"),
        roster_row("M_G5_CTL_BAD", "MBIG5CB", "1992-01-01", "F"),
        roster_row("M_G5_CTL_OK",  "MBIG5CO", "1992-01-01", "F"),
        roster_row("M_G6_M_O82", "MBIG6M1", "1985-01-01", "M"),
        roster_row("M_G6_M_Z37", "MBIG6M2", "1985-01-01", "M"),
        roster_row("M_G6_M_CTL", "MBIG6MC", "1985-01-01", "M"),
        roster_row("M_G6_R_O82", "MBIG6R1", "1990-01-01", "F"),
        roster_row("M_G6_R_Z37", "MBIG6R2", "1990-01-01", "F"),
        roster_row("M_G6_R_CTL", "MBIG6RC", "1990-01-01", "F"),
        roster_row("M_G7_NET0", "MBIG7N", "1975-01-01", "F", start="2025-03-01", end="2025-12-31"),
        roster_row("M_G7_SPAN", "MBIG7S", "1975-01-01", "F", start="2025-01-01", end="2025-01-31"),
        roster_row("M_G7_PREB", "MBIG7P", "2025-05-01", "M", start="2025-05-01", end="2025-12-31"),
        roster_row("M_G8_DUAL", "MBIG8D", "1955-01-01", "M", death=""),
        roster_row("M_G8_ADMT", "MBIG8A", "1955-01-01", "M"),
        roster_row("M_G9_COL",  "MBIG9C", "1968-01-01", "F"),
        roster_row("M_G11_WLD", "MBIG11W", "1960-01-01", "M"),
        roster_row("M_G11_PX",  "MBIG11P", "1990-01-01", "F"),
        roster_row("M_G11_MCD", "MBIG11M", "1960-01-01", "F"),
    ]

    drop1_cclf1 = [
        # G1: IP hip fracture 2025-01-10
        cclf1_row("G1H_IP", "MBIG1H", "2025-01-10", "2025-01-14", pdx="S72001A"),
        cclf1_row("G1C_IP", "MBIG1C", "2025-01-10", "2025-01-14", pdx="S72001A"),
        # G2a: repeat kidney transplant carrying T8612 on transplant claim itself vs control without T8612
        cclf1_row("G2A_TX", "MBIG2A", "2025-01-01", "2025-01-06", pdx="T8612"),
        cclf1_row("G2A_DL", "MBIG2A", "2025-05-05", "2025-05-05", typ="40", pdx="Z992"),
        cclf1_row("G2AC_TX", "MBIG2AC", "2025-01-01", "2025-01-06", pdx="N186"),
        cclf1_row("G2AC_DL", "MBIG2AC", "2025-05-05", "2025-05-05", typ="40", pdx="Z992"),
        # G2b: long IP admission 2025-01-01..2025-02-25, transplant performed 2025-02-15, dialysis 2025-03-05 (18d post-tx)
        cclf1_row("G2B_TX", "MBIG2B", "2025-01-01", "2025-02-25", pdx="N186"),
        cclf1_row("G2B_DL", "MBIG2B", "2025-03-05", "2025-03-05", typ="40", pdx="Z992"),
        cclf1_row("G2BC_TX", "MBIG2BC", "2025-02-15", "2025-02-25", pdx="N186"),
        cclf1_row("G2BC_DL", "MBIG2BC", "2025-03-05", "2025-03-05", typ="40", pdx="Z992"),
        # G3a: died 2025-03-01 (and expired discharge 2025-03-01), then claim 2025-06-01 with placeholder thru_dt 9999-12-31
        cclf1_row("G3A_EX", "MBIG3A", "2025-02-25", "2025-03-01", status="20", pdx="I509"),
        cclf1_row("G3A_AF", "MBIG3A", "2025-06-01", "9999-12-31", paid="5000.00", pdx="J189"),
        cclf1_row("G3AC_EX", "MBIG3AC", "2025-02-25", "2025-03-01", status="20", pdx="I509"),
        cclf1_row("G3AC_AF", "MBIG3AC", "2025-06-01", "2025-06-05", paid="5000.00", pdx="J189"),
        # G3b: expired discharge 2025-03-01, then 3 later claims ($50, $12000, $8000)
        cclf1_row("G3B_EX", "MBIG3B", "2025-02-25", "2025-03-01", status="20", pdx="I509"),
        cclf1_row("G3B_L1", "MBIG3B", "2025-03-05", "2025-03-06", typ="40", paid="50.00", pdx="I10"),
        cclf1_row("G3B_L2", "MBIG3B", "2025-04-10", "2025-04-15", typ="60", paid="12000.00", pdx="J189"),
        cclf1_row("G3B_L3", "MBIG3B", "2025-05-10", "2025-05-12", typ="60", paid="8000.00", pdx="J189"),
        # G4: simultaneous SNF (20) + SNF (20) at two CCNs vs IP (60) + SNF (20)
        cclf1_row("G4S_1", "MBIG4S", "2025-03-01", "2025-03-20", typ="20", ccn="365001"),
        cclf1_row("G4S_2", "MBIG4S", "2025-03-03", "2025-03-18", typ="20", ccn="365002"),
        cclf1_row("G4C_1", "MBIG4C", "2025-03-01", "2025-03-20", typ="60", ccn="360001"),
        cclf1_row("G4C_2", "MBIG4C", "2025-03-03", "2025-03-18", typ="20", ccn="365002"),
        # G6: male O82 / Z370 vs O80 control
        cclf1_row("G6M1", "MBIG6M1", "2025-04-01", "2025-04-03", pdx="O82"),
        cclf1_row("G6M2", "MBIG6M2", "2025-04-01", "2025-04-03", pdx="Z370"),
        cclf1_row("G6MC", "MBIG6MC", "2025-04-01", "2025-04-03", pdx="O80"),
        # G8: Medicare-only CCLF8 member care after death & before birth; dual member CMS-only death; CCLF1 admtg_dgns_cd
        cclf1_row("G8O_AF", "MBIG8ONLY", "2025-05-10", "2025-05-12", pdx="I10"),
        cclf1_row("G8O_PB", "MBIG8ONLY", "1940-01-01", "1940-01-02", pdx="I10"),
        cclf1_row("G8D_AF", "MBIG8D", "2025-05-10", "2025-05-12", pdx="I10"),
        cclf1_row("G8A_1",  "MBIG8A", "2025-04-01", "2025-04-03", pdx="I10", admtg="O80"),
        # G11: wildcard bodymap (S92??2 after Z89512) + PCS-only R09 (10D00Z)
        cclf1_row("G11W_1", "MBIG11W", "2025-01-05", "2025-01-08", pdx="Z89512"),
        cclf1_row("G11W_2", "MBIG11W", "2025-03-10", "2025-03-12", pdx="S92002A"),
        cclf1_row("G11P_1", "MBIG11P", "2025-01-05", "2025-01-08", pdx="I10"),
        cclf1_row("G11P_2", "MBIG11P", "2025-02-20", "2025-02-23", pdx="I10"),
    ]

    drop1_cclf3 = [
        cclf3_row("G2A_TX",  "MBIG2A",  "0TY00Z0", "2025-01-01"),
        cclf3_row("G2AC_TX", "MBIG2AC", "0TY00Z0", "2025-01-01"),
        cclf3_row("G2B_TX",  "MBIG2B",  "0TY00Z0", "2025-02-15"),
        cclf3_row("G2BC_TX", "MBIG2BC", "0TY00Z0", "2025-02-15"),
        cclf3_row("G11P_1",  "MBIG11P", "10D00Z0", "2025-01-05"),
        cclf3_row("G11P_2",  "MBIG11P", "10D00Z0", "2025-02-20"),
    ]

    drop1_cclf5 = [
        # G1: ER visit (POS 23) sharing cur_clm_uniq_id with a K06-held (negative paid) POS 11 line!
        cclf5_row("G1H_P", "MBIG1H", "2025-06-01", "2025-06-01", hcpcs="99284", pos="23",
                  dx1="S72001A", paid="250.00", line_num="1"),
        cclf5_row("G1H_P", "MBIG1H", "2025-06-01", "2025-06-01", hcpcs="99213", pos="11",
                  dx1="I10", paid="-50.00", line_num="2"),  # K06 HOLD-NEGATIVE-PAID!
        # G1 control: same ER visit (POS 23) without the held POS 11 line
        cclf5_row("G1C_P", "MBIG1C", "2025-06-01", "2025-06-01", hcpcs="99284", pos="23",
                  dx1="S72001A", paid="250.00", line_num="1"),
        # G5: R10 blind spots
        # (i) Same-day two claims 28 weeks apart
        cclf5_row("G50_1", "MBIG50", "2025-04-10", "2025-04-10", hcpcs="99213", dx1="Z3A10", npi="1111111112"),
        cclf5_row("G50_2", "MBIG50", "2025-04-10", "2025-04-10", hcpcs="99214", dx1="Z3A38", npi="2222222226"),
        # (ii) Same claim carrying both Z3A10 and Z3A38
        cclf5_row("G5S_1", "MBIG5S", "2025-04-10", "2025-04-10", hcpcs="99213", dx1="Z3A10", dx2="Z3A38"),
        # (iii) Impossible 39-day backwards drop (Z3A34 -> Z3A22 in 39d = 5.6w)
        cclf5_row("G5B_1", "MBIG5B", "2025-06-01", "2025-06-01", hcpcs="99213", dx1="Z3A34"),
        cclf5_row("G5B_2", "MBIG5B", "2025-07-10", "2025-07-10", hcpcs="99213", dx1="Z3A22"),
        # (iv) Impossible 40-day forward jump (Z3A10 -> Z3A38 in 40d = +28w in 5.7w)
        cclf5_row("G5F_1", "MBIG5F", "2025-01-01", "2025-01-01", hcpcs="99213", dx1="Z3A10"),
        cclf5_row("G5F_2", "MBIG5F", "2025-02-10", "2025-02-10", hcpcs="99213", dx1="Z3A38"),
        # G5 controls: 1-day jump (caught) and 92-day valid new pregnancy (clean)
        cclf5_row("G5CB_1", "MBIG5CB", "2025-01-01", "2025-01-01", hcpcs="99213", dx1="Z3A12"),
        cclf5_row("G5CB_2", "MBIG5CB", "2025-01-02", "2025-01-02", hcpcs="99213", dx1="Z3A34"),
        cclf5_row("G5CO_1", "MBIG5CO", "2025-06-01", "2025-06-01", hcpcs="99213", dx1="Z3A34"),
        cclf5_row("G5CO_2", "MBIG5CO", "2025-09-01", "2025-09-01", hcpcs="99213", dx1="Z3A12"),
        # G6: Repeat O82 & Z370 35 days apart on Part B vs O80 control
        cclf5_row("G6R1_1", "MBIG6R1", "2025-01-05", "2025-01-05", hcpcs="59510", dx1="O82"),
        cclf5_row("G6R1_2", "MBIG6R1", "2025-02-09", "2025-02-09", hcpcs="59510", dx1="O82"),
        cclf5_row("G6R2_1", "MBIG6R2", "2025-01-05", "2025-01-05", hcpcs="59400", dx1="Z370"),
        cclf5_row("G6R2_2", "MBIG6R2", "2025-02-09", "2025-02-09", hcpcs="59400", dx1="Z370"),
        cclf5_row("G6RC_1", "MBIG6RC", "2025-01-05", "2025-01-05", hcpcs="59400", dx1="O80"),
        cclf5_row("G6RC_2", "MBIG6RC", "2025-02-09", "2025-02-09", hcpcs="59400", dx1="O80"),
        # G9: two colliding same-day adj='0' originals with different blood types (ver1=Z6741, ver2=Z6730)
        cclf5_row("G9_V1", "MBIG9C", "2025-04-01", "2025-04-01", hcpcs="86900", dx1="Z6741", adj="0"),
        cclf5_row("G9_V2", "MBIG9C", "2025-04-01", "2025-04-01", hcpcs="86900", dx1="Z6730", adj="0"),
    ]

    drop1_mcd = [
        # G7a: net-$0 uncovered Medicaid month (+400 paid, -400 recoupment)
        mcd_claim_row("G7N_1", "M_G7_NET0", "2025-02-10", "2025-02-10", paid="400.00"),
        mcd_claim_row("G7N_2", "M_G7_NET0", "2025-02-10", "2025-02-10", paid="-400.00", adj="2"),
        # G7b: multi-month inpatient Medicaid stay (enrolled Jan only, thru Feb 20)
        mcd_claim_row("G7S_1", "M_G7_SPAN", "2025-01-25", "2025-02-20", paid="12000.00", cat="IP"),
        # G7c: pre-birth Medicaid claim (fires R14 AND redundant R07)
        mcd_claim_row("G7P_1", "M_G7_PREB", "2025-01-15", "2025-01-15", paid="300.00"),
        # G11c: Medicaid claim with contradiction ONLY in dx2 (Z3800 on 65yo -> R06 fires, but gw_diagnoses misses it)
        mcd_claim_row("G11M_1", "M_G11_MCD", "2025-04-01", "2025-04-01", paid="100.00", dx1="I10", dx2="Z3800"),
    ]

    drop1_cclf8 = [
        cclf8_row("MBIG8ONLY", "1950-01-01", "1", death="2025-03-01"),
        cclf8_row("MBIG8D",    "1955-01-01", "1", death="2025-03-01"),
    ]

    drop1_fac = [
        {"facility_id": "F1", "ccn": "360001", "name": "General Hospital", "facility_type": "IP"},
        {"facility_id": "F2", "ccn": "365001", "name": "Oak Nursing", "facility_type": "SNF"},
        {"facility_id": "F3", "ccn": "365002", "name": "Pine Nursing", "facility_type": "SNF"},
    ]

    # Drop 2: adj='2' payment adjustment on G9_V2 (still Z6730) — should NOT erase colliding original G9_V1 (Z6741)!
    drop2_cclf5 = [
        cclf5_row("G9_V3", "MBIG9C", "2025-04-01", "2025-04-01", hcpcs="86900", dx1="Z6730", paid="130.00", adj="2"),
    ]

    # Run Drop 1 alone first so we can capture G9 BEFORE drop 2!
    tmp_d1, _w1, db_d1, _c1 = run_pipeline(
        repo,
        [("2025-09", {
            "FAC_ROSTER": drop1_fac,
            "MCD_ROSTER": drop1_roster,
            "CCLF1": drop1_cclf1,
            "CCLF3": drop1_cclf3,
            "CCLF5": drop1_cclf5,
            "MCD_CLAIMS": drop1_mcd,
            "CCLF8": drop1_cclf8,
        })],
        run_mod, reality_mod, layouts,
    )
    g9_before = [f for f in member_flags(db_d1, "M_G9_COL") if f[0] == "R13"]
    db_d1.close()
    shutil.rmtree(tmp_d1, ignore_errors=True)

    # Now run Drops 1 + 2 together
    tmp, work, db, counts = run_pipeline(
        repo,
        [
            ("2025-09", {
                "FAC_ROSTER": drop1_fac,
                "MCD_ROSTER": drop1_roster,
                "CCLF1": drop1_cclf1,
                "CCLF3": drop1_cclf3,
                "CCLF5": drop1_cclf5,
                "MCD_CLAIMS": drop1_mcd,
                "CCLF8": drop1_cclf8,
            }),
            ("2025-10", {
                "CCLF5": drop2_cclf5,
            }),
        ],
        run_mod, reality_mod, layouts,
    )
    try:
        g1_holds = db.execute("SELECT count(*) FROM holds WHERE feed='CCLF5' AND code='HOLD-NEGATIVE-PAID'").fetchone()[0]
        ok(g1_holds == 1 and not rules_of(db, "M_G1_HELD", "R11") and not rules_of(db, "M_G1_CTRL", "R11"),
           "G1 R11: a held office line on an emergency visit is not read as an office visit (holds=%d)" % g1_holds)
        ok(len(rules_of(db, "M_G2A_REP", "R12")) == 1 and len(rules_of(db, "M_G2A_CTL", "R12")) == 1,
           "G2a R12: the old graft's failure code on the new transplant claim does not excuse later dialysis")
        ok(not rules_of(db, "M_G2B_PD", "R12") and not rules_of(db, "M_G2B_CTL", "R12"),
           "G2b R12: counted from the day of the transplant, not the day of admission (%s)" % rules_of(db, "M_G2B_PD", "R12"))
        g3a = {f[0] for f in member_flags(db, "M_G3A_NUL")}
        g3ac = {f[0] for f in member_flags(db, "M_G3A_CTL")}
        ok({"R03", "R04"} <= g3a and {"R03", "R04"} <= g3ac,
           "G3a R03/R04: a claim with a placeholder through date (9999-12-31) is still care after death (%s)" % sorted(g3a))
        g3b = rules_of(db, "M_G3B_EXP", "R04")
        ok(len(g3b) == 1 and "3 later claims run past it" in g3b[0][4] and "paid 20050.00" in g3b[0][4],
           "G3b R04: one flag per expired discharge (one mistake, one decision) that counts every later claim and its money (%s)"
           % [f[4] for f in g3b])
        ok(len(rules_of(db, "M_G4_SNF", "R08")) == 1 and len(rules_of(db, "M_G4_CTL", "R08")) == 1,
           "G4 R08: two nursing facilities at once, as well as hospital and nursing facility")
        g5 = {m: len(rules_of(db, m, "R10")) for m in ("M_G5_DAY0", "M_G5_SAME", "M_G5_BACK", "M_G5_FWD", "M_G5_CTL_BAD", "M_G5_CTL_OK")}
        ok(g5 == {"M_G5_DAY0": 1, "M_G5_SAME": 1, "M_G5_BACK": 1, "M_G5_FWD": 1, "M_G5_CTL_BAD": 1, "M_G5_CTL_OK": 0},
           "G5 R10: same day, same claim and changes past 28 days are read; a new pregnancy stays clean (%s)" % g5)
        g6 = {m: len(rules_of(db, m, r)) for m, r in (("M_G6_M_O82", "R02"), ("M_G6_M_Z37", "R02"), ("M_G6_M_CTL", "R02"),
                                                      ("M_G6_R_O82", "R09"), ("M_G6_R_Z37", "R09"), ("M_G6_R_CTL", "R09"))}
        ok(set(g6.values()) == {1}, "G6 R02/R09: caesarean O82 and outcome-of-delivery Z37 count as deliveries (%s)" % g6)
        g7p = {f[0] for f in member_flags(db, "M_G7_PREB")}
        ok(not rules_of(db, "M_G7_NET0", "R07") and len(rules_of(db, "M_G7_SPAN", "R07")) == 1 and "R14" in g7p and "R07" not in g7p,
           "G7 R07: a month that nets to zero is clean, a stay running into an uncovered month is caught, care before birth is R14 only (%s)"
           % sorted(g7p))
        g8o = {f[0] for f in member_flags(db, "mbi:MBIG8ONLY")}
        ok({"R03", "R14"} <= g8o, "G8: a Medicare-only robot's birth and death come from CCLF8 (%s)" % sorted(g8o))
        ok(len(rules_of(db, "M_G8_DUAL", "R03")) == 1, "G8: a death only CMS sent still counts for a dual robot")
        ok(len(rules_of(db, "M_G8_ADMT", "R02")) == 1, "G8: the admitting diagnosis is read")
        ok(len(g9_before) == 1 and len(rules_of(db, "M_G9_COL", "R13")) == 1,
           "G9 R13: an adjustment to one of two colliding originals does not hide the other")

        tr = reality_mod.trace(db, per_rule=200)
        wld = db.execute("SELECT flag FROM r_flag WHERE member='M_G11_WLD' AND rule='R01'").fetchone()[0]
        step = [s for s in tr["traces"][wld]["steps"] if s["side"] == "rows"][0]["rows"]
        codes = [row[1] for row in step if row[0] == "code"]
        ok("dx Z89512" in codes and any(c.startswith("dx S92") for c in codes),
           "G11a trace: a wildcard body-part row (S92??2) shows in the knowledge step (%s)" % codes)
        pxf = db.execute("SELECT flag FROM r_flag WHERE member='M_G11_PX' AND rule='R09'").fetchone()[0]
        f1 = dict([fx for fx in tr["traces"][pxf]["fixes"] if fx["fix"] == "F1"][0]["rows"])
        ok(f1.get("event claims for this robot") == 2, "G11b fix preview: procedure-only deliveries are counted (%s)" % f1)

        exp_dir = os.path.join(tmp, "export")
        rjson = os.path.join(tmp, "reality.json")
        with open(rjson, "w", encoding="utf-8") as fh:
            json.dump(tr, fh)
        with contextlib.redirect_stdout(io.StringIO()):
            export_mod.main(["write", "--work", work, "--reality", rjson, "--out", exp_dir, "--formats", "csv"])
        with open(os.path.join(exp_dir, "tables", "csv", "gw_diagnoses.csv"), newline="", encoding="utf-8") as fh:
            mcd = {r["dx"] for r in csv.DictReader(fh) if r["ver"] == "G11M_1"}
        ok(mcd == {"I10", "Z3800"}, "G11c export: the diagnoses table carries the Medicaid codes the checks read (%s)" % sorted(mcd))

        dsx = os.path.join(tmp, "v99.dsx")
        export_mod.extract(dsx, {
            "semantic/rows/datasets.csv": "id,title,blurb,grain,licence,credit,source_url,best_for,file,kind,holds\n"
                                          "t1,Test Set,b,g,Apache-2.0,c,,table,data/t1.csv,synthetic,0\n",
            "semantic/rows/fields.csv": "dataset,field,kind,label,unit,about,source_field,synthetic,agg\n"
                                        "t1,k,dimension,K,,a,k,1,\nt1,v,measure,V,,a,v,1,sum\n",
            "semantic/data/t1.csv": "k,v\nA,1\n"}, "Future Version Test")
        with zipfile.ZipFile(dsx, "r") as zin:
            items = [(i.filename, zin.read(i.filename)) for i in zin.infolist()]
        h = json.loads(items[0][1])
        h["version"] = "99"
        items[0] = ("extract.json", json.dumps(h, indent=1).encode("utf-8"))
        with zipfile.ZipFile(dsx, "w", zipfile.ZIP_STORED) as zout:
            for name, payload in items:
                zi = zipfile.ZipInfo(name, export_mod.STAMP)
                zout.writestr(zi, payload)
        if shutil.which("node"):
            opened, toast = run_node_owndata_version_check(repo, dsx)
            ok(not opened, "G11d Studio: an extract of a version it does not know is refused (%s)" % toast)
        else:
            print("skip G11d: no node here")
    finally:
        db.close()
        shutil.rmtree(tmp, ignore_errors=True)

    tmp10 = tempfile.mkdtemp(prefix="c84_g10_")
    try:
        st10, wk10 = os.path.join(tmp10, "staging"), os.path.join(tmp10, "work")
        os.makedirs(st10, exist_ok=True)
        mr10: list[dict] = []
        write_drop(st10, mr10, layouts, "2025-01", {
            "FAC_ROSTER": drop1_fac,
            "MCD_ROSTER": [roster_row("M10", "MBI10", "1960-01-01", "M")],
            "CCLF1": [cclf1_row("C10", "MBI10", "2025-01-05", "2025-01-06")]})
        finish_manifest(st10, mr10)
        r10 = run_mod.Run(SimpleNamespace(staging=st10, work=wk10, answer=None, meta=None, drops=1, box="test",
                                          no_admit=True, finish=False, resume=False))
        landed = r10.land("2025-01")
        r10.stage("2025-01", landed)
        r10.gate("2025-01", landed)
        err = ""
        try:
            r10.conform_drop("2025-01")
        except sqlite3.OperationalError as exc:
            err = str(exc)
        r10.db.close()
        ok(err == "", "G10 run.py: a first drop with no Part B file still conforms (%s)" % err)
    finally:
        shutil.rmtree(tmp10, ignore_errors=True)

    print("%d failed" % bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
