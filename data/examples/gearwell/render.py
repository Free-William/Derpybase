# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Gearwell staging files: turn the true history into what actually arrives, month by month.

Each delivery month gets a folder of files in the layouts of spec/layouts.csv. Claims arrive after a lag (with a long
tail), get cancelled and replaced, are sometimes sent twice; rosters show deaths and terms late and then backdate
them; capitation and risk reports carry retro adjustments; one month's ADT is missing, one file is empty, one layout
gains a column, one feed changes its date format. Every planted algorithm buster is written to the answer key's
ledger (answer_key/busters_planted.csv) with the file and row it touched. spec/busters.csv says what each one breaks."""
import collections
import copy
import csv
import datetime as dt
import gzip
import hashlib
import io
import json
import math
import os
import random
import zlib

import sim

D = dt.date


def sh(x):
    """Stable hash (Python's sh() changes between runs)."""
    return zlib.crc32(repr(x).encode("utf-8"))


def money(x):
    return "%.2f" % x


def iso(d):
    return d.isoformat() if d else ""


class Render:
    def __init__(self, w, an, scorer, out, keep=None, log=print):
        self.w, self.an, self.hcc, self.out, self.log = w, an, scorer, out, log
        self.rng = random.Random(int(w.s["seed"]) + 7)
        self.keep = keep        # set of member ids to keep (the committed sample) or None for all
        self.layouts = collections.defaultdict(list)
        for r in sim.rows("layouts.csv"):
            self.layouts[r["feed"]].append(r)
        self.feeds = {r["feed"]: r for r in sim.rows("feeds.csv")}
        self.bust = {r["id"]: r for r in sim.rows("busters.csv")}
        runout = int(w.s["runout_months"])
        self.dms = list(w.months) + [sim.add_months(w.last, k) for k in range(1, runout + 1)]
        self.last_dm = self.dms[-1]
        self.files = collections.defaultdict(list)     # (dm, feed) -> rows
        self.ledger = []
        self.mem = {m["mid"]: m for m in w.members}
        self.fac = {f["fac_id"]: f for f in w.facilities}
        self.clin = {c["clin_id"]: c for c in w.clinicians}
        self.cver = []        # claim version index for the answer key
        self.cnum = 0
        self.id_base = 0      # where per-feed id counters start (story_pass starts high)

    # ------------------------------------------------------------ small helpers
    def plant(self, bid, feed, dm, key, detail):
        self.ledger.append({"buster": bid, "family": self.bust[bid]["family"], "feed": feed,
                            "delivery_month": sim.ym_str(dm) if dm else "", "key": key, "detail": detail})

    def put(self, dm, feed, row):
        if dm > self.last_dm:
            return False
        self.files[(dm, feed)].append(row)
        return True

    def kept(self, mid):
        return self.keep is None or mid in self.keep

    def mbi_on(self, m, day):
        ch = m.get("mbi_change")
        if ch and day < sim.month_start(ch[0]):
            return ch[1]
        return m["mbi"]

    def ccn_on(self, f, day):
        if not f:
            return ""
        ch = f.get("chow")
        if ch and day >= sim.month_start(ch["month"]):
            return ch["new_ccn"]
        return f["ccn"]

    def clin_npi(self, c):
        if not c:
            return ""
        if c.get("npi_shared_with"):
            return self.clin[c["npi_shared_with"]]["npi"]
        return c.get("npi_bad") or c["npi"]

    # story members (spec/stories.csv): what the feeds show before the state and CMS learn of a retro change. For
    # every other member these return the truth unchanged, with no random draw.
    def seg_shown(self, m, ym, dm):
        rs = m.get("seg_retro")
        if rs and dm < rs["known"] and ym >= rs["effective"]:
            return rs["old"]
        return self.w.seg_at(m, ym)

    def dual_shown(self, m, ym, dm):
        rs = m.get("seg_retro")
        if rs and dm < rs["known"]:
            return m["dual0"]
        return self.w.dual_at(m, ym)

    def mbi_shown(self, m, day, dm):
        if m.get("medicare_known") and dm < m.get("seg_retro", {}).get("known", m["medicare_known"]):
            return ""
        return self.mbi_on(m, day)

    def control(self):
        self.cnum += 1
        return "%014d" % (31000000000000 + self.cnum)

    def lag_days(self, kind):
        r = self.rng
        if r.random() < float(self.bust["B01"]["rate"]):
            return r.randint(366, 720)
        med = {"A": 38, "B": 24, "D": 6, "M": 18}[kind]
        return max(2, int(math.exp(r.gauss(math.log(med), 0.6))))

    def load_dm(self, day):
        return sim.ym_of(day)

    # ------------------------------------------------------------ claims (CCLF1-7) and Medicaid claims
    def claims(self):
        r = self.rng
        dupe_rate = float(self.bust["B03"]["rate"])
        adj_rate = float(self.bust["B02"]["rate"])
        for c in self.w.claims:
            if not self.kept(c["mid"]):
                continue
            m = self.mem[c["mid"]]
            if m.get("medicare_known") and c["from"] < m["medicare_start"]:
                continue        # before Medicare: the plan paid it as Medicaid primary (story_medicaid)
            part = "B" if c["type"] in ("PB", "DME") else "A"
            ld = c["thru"] + dt.timedelta(days=self.lag_days(part))
            if m.get("medicare_known"):
                # providers can bill Medicare only once CMS shows the entitlement (rebilled after Medicaid recoups)
                ld = max(ld, sim.month_start(m["medicare_known"]) + dt.timedelta(days=self.rng.randint(3, 40)))
            versions = [("0", ld, 1.0)]
            if r.random() < adj_rate:
                ld2 = ld + dt.timedelta(days=r.randint(25, 200))
                f0 = r.choice([0.7, 0.85, 1.12, 1.3, 0.0])
                versions = [("0", ld, f0), ("1", ld2, f0), ("2", ld2, 1.0)]
                if r.random() < 0.15:
                    ld3 = ld2 + dt.timedelta(days=r.randint(30, 120))
                    versions = [("0", ld, f0), ("1", ld2, f0), ("2", ld2, 1.07), ("1", ld3, 1.07), ("2", ld3, 1.0)]
            first_cntl = None
            for k, (adj, when, factor) in enumerate(versions):
                cid = self.control()
                first_cntl = first_cntl or cid
                dm = self.load_dm(when)
                delivered = dm <= self.last_dm
                self.cver.append({"claim_id": c["cid"], "member_id": c["mid"], "version": k, "cur_clm_uniq_id": cid,
                                  "clm_org_cntl_num": first_cntl, "adjustment_type": adj, "load_date": iso(when),
                                  "delivery_month": sim.ym_str(dm) if delivered else "not delivered by the end",
                                  "paid_factor": factor})
                if not delivered:
                    continue
                if adj in ("1", "2") and k == 1:
                    self.plant("B02", "CCLF", dm, c["cid"], "cancel/replace chain of %d versions" % len(versions))
                if part == "A":
                    self.part_a(c, m, cid, first_cntl, adj, when, factor, dm)
                else:
                    self.part_b(c, m, cid, first_cntl, adj, when, factor, dm)
                if len(versions) == 1 and r.random() < dupe_rate and part == "B":
                    dm2 = sim.add_months(dm, r.randint(1, 3))
                    if dm2 <= self.last_dm:
                        for row in [x for x in self.files[(dm, "CCLF5" if c["type"] == "PB" else "CCLF6")]
                                    if x["cur_clm_uniq_id"] == cid]:
                            self.put(dm2, "CCLF5" if c["type"] == "PB" else "CCLF6", dict(row))
                        self.plant("B03", "CCLF5", dm2, cid, "same row sent again %s after first delivery" %
                                   sim.ym_str(dm))
            # Medicaid crossover for this claim is written by mcd()
            c["_first_cntl"] = first_cntl

    def dx_out(self, code, dm):
        r = self.rng
        if r.random() < float(self.bust["B17"]["rate"]):
            v = r.choice(["dot", "lower", "space"])
            out = (code[:3] + "." + code[3:]) if (v == "dot" and len(code) > 3) else (
                code.lower() if v == "lower" else code + " ")
            self.plant("B17", "CCLF", dm, code, "diagnosis written as %r" % out)
            return out
        return code

    def part_a(self, c, m, cid, cntl, adj, when, factor, dm):
        r = self.rng
        f = self.fac.get(c["fac"])
        bt = c.get("bill_type", "131")
        ctype = {"IP": "60", "SNF": "20", "HH": "10", "HOSPICE": "50", "OP": "40"}[c["type"]]
        mbi = self.mbi_on(m, c["from"])
        paid = c["paid"] * factor
        if paid == 0 and c["paid"] > 0 and factor == 0.0:
            npmt = "B"
        else:
            npmt = ""
        msp = ""
        if not c.get("reality") and r.random() < float(self.bust["B45"]["rate"]) and adj == "0":
            msp = r.choice(["A", "D", "E"])
            paid *= 0.35
            self.plant("B45", "CCLF1", dm, cid, "Medicare secondary payer code %s" % msp)
        drg = c.get("drg", "")
        rev_strip = (dm == (2023, 6))
        if rev_strip and drg:
            drg = drg.lstrip("0")
        frm, thru = c["from"], c["thru"]
        if adj == "0" and not c.get("reality") and r.random() < float(self.bust["B25"]["rate"]):
            frm, thru = thru, frm
            self.plant("B25", "CCLF1", dm, cid, "through date before from date")
        dx = [self.dx_out(sim_code, dm) for sim_code in [x.replace(".", "") for x in c["dx"]]]
        att = self.clin_npi(self.clin.get(c.get("clin"))) if c.get("clin") else ""
        if not att and c["type"] in ("IP", "SNF"):
            att = self.clin_npi(self.w.clin_by_role["hospital" if c["type"] == "IP" else "pcp"][
                                    sh(c["cid"]) % len(self.w.clin_by_role["hospital" if c["type"] == "IP" else "pcp"])])
        ccn = self.ccn_on(f, c["from"])
        row = {"cur_clm_uniq_id": cid, "prvdr_oscar_num": ccn, "bene_mbi_id": mbi, "bene_hic_num": "",
               "clm_type_cd": ctype, "clm_from_dt": iso(frm), "clm_thru_dt": iso(thru),
               "clm_bill_fac_type_cd": bt[0], "clm_bill_clsfctn_cd": bt[1], "prncpl_dgns_cd": dx[0] if dx else "",
               "admtg_dgns_cd": dx[0] if c["type"] in ("IP", "SNF") else "", "clm_mdcr_npmt_rsn_cd": npmt,
               "clm_pmt_amt": money(paid), "clm_nch_prmry_pyr_cd": msp, "prvdr_fac_fips_st_cd": "39",
               "bene_ptnt_stus_cd": c.get("status", ""), "dgns_drg_cd": drg,
               "clm_op_srvc_type_cd": "", "fac_prvdr_npi_num": f["npi"] if f else "", "oprtg_prvdr_npi_num": "",
               "atndg_prvdr_npi_num": att, "othr_prvdr_npi_num": "", "clm_adjsmt_type_cd": adj,
               "clm_efctv_dt": iso(when), "clm_idr_ld_dt": iso(when), "bene_eqtbl_bic_hicn_num": "",
               "clm_admsn_type_cd": c.get("admit_type", ""), "clm_admsn_src_cd": c.get("admit_src", ""),
               "clm_bill_freq_cd": c.get("freq", bt[2]), "clm_query_cd": "3", "dgns_prcdr_icd_ind": "0",
               "clm_mdcr_instnl_tot_chrg_amt": money(c["allowed"] * 2.7 * factor),
               "clm_mdcr_ip_pps_cptl_ime_amt": "0.00", "clm_oprtnl_ime_amt": "0.00",
               "clm_mdcr_ip_pps_dsprprtnt_amt": "0.00", "clm_hipps_uncompd_care_amt": "0.00",
               "clm_oprtnl_dsprprtnt_amt": "0.00", "clm_blg_prvdr_oscar_num": ccn,
               "clm_blg_prvdr_npi_num": f["npi"] if f else "", "clm_oprtg_prvdr_npi_num": "",
               "clm_atndg_prvdr_npi_num": att, "clm_othr_prvdr_npi_num": "", "clm_cntl_num": cid,
               "clm_org_cntl_num": cntl if adj != "0" else "", "clm_cntrctr_num": "15201"}
        self.put(dm, "CCLF1", row)
        for i, (rev, day, units, amt) in enumerate(c["lines"], 1):
            rv = rev.lstrip("0") if rev_strip else rev
            hcpcs = c.get("hipps", "") if rev in ("0022", "0023") else ""
            self.put(dm, "CCLF2", {"cur_clm_uniq_id": cid, "clm_line_num": str(i), "bene_mbi_id": mbi,
                                   "bene_hic_num": "", "clm_type_cd": ctype, "clm_line_from_dt": iso(day),
                                   "clm_line_thru_dt": iso(day), "clm_line_prod_rev_ctr_cd": rv,
                                   "clm_line_instnl_rev_ctr_dt": iso(day), "clm_line_hcpcs_cd": hcpcs,
                                   "bene_eqtbl_bic_hicn_num": "", "prvdr_oscar_num": ccn, "clm_from_dt": iso(frm),
                                   "clm_thru_dt": iso(thru), "clm_line_srvc_unit_qty": str(units),
                                   "clm_line_cvrd_pd_amt": money(amt * factor), "clm_rev_apc_hipps_cd": hcpcs})
        if rev_strip and c["lines"]:
            self.plant("B19", "CCLF2", dm, cid, "revenue and DRG codes lost their leading zeros this month")
        for i, code in enumerate(dx, 1):
            poa = (r.choice("YYYYYNU") if c["type"] == "IP" else "")
            self.put(dm, "CCLF4", {"cur_clm_uniq_id": cid, "bene_mbi_id": mbi, "bene_hic_num": "",
                                   "clm_type_cd": ctype, "clm_prod_type_cd": "P" if i == 1 else "D",
                                   "clm_val_sqnc_num": str(i), "clm_dgns_cd": code, "bene_eqtbl_bic_hicn_num": "",
                                   "prvdr_oscar_num": ccn, "clm_from_dt": iso(frm), "clm_thru_dt": iso(thru),
                                   "clm_poa_ind": poa, "dgns_prcdr_icd_ind": "0"})
        if c["type"] == "IP" and c.get("reason") == "HIPFX":
            self.put(dm, "CCLF3", {"cur_clm_uniq_id": cid, "bene_mbi_id": mbi, "bene_hic_num": "",
                                   "clm_type_cd": ctype, "clm_val_sqnc_num": "1",
                                   "clm_prcdr_cd": "0QS604Z" if c["dx"][0].endswith("1A") else "0QS704Z",
                                   "clm_prcdr_prfrm_dt": iso(c["from"] + dt.timedelta(days=1)),
                                   "bene_eqtbl_bic_hicn_num": "", "prvdr_oscar_num": ccn, "clm_from_dt": iso(frm),
                                   "clm_thru_dt": iso(thru), "dgns_prcdr_icd_ind": "0"})
        for i, code in enumerate(c.get("px", []), 1):       # planted reality claims (B50-B54) carry their procedures
            self.put(dm, "CCLF3", {"cur_clm_uniq_id": cid, "bene_mbi_id": mbi, "bene_hic_num": "",
                                   "clm_type_cd": ctype, "clm_val_sqnc_num": str(i), "clm_prcdr_cd": code,
                                   "clm_prcdr_prfrm_dt": iso(c["from"] + dt.timedelta(days=min(1, c.get("days", 1)))),
                                   "bene_eqtbl_bic_hicn_num": "", "prvdr_oscar_num": ccn, "clm_from_dt": iso(frm),
                                   "clm_thru_dt": iso(thru), "dgns_prcdr_icd_ind": "0"})

    def part_b(self, c, m, cid, cntl, adj, when, factor, dm):
        r = self.rng
        mbi = self.mbi_on(m, c["from"])
        cl = self.clin.get(c.get("clin"))
        sup = self.fac.get(c.get("fac_ref")) if c.get("fac_ref") else None
        npi = self.clin_npi(cl) if cl else (sup["npi"] if sup else "")
        tin = self.fac[cl["group"]]["tin"] if cl else (sup["tin"] if sup else "")
        dx = [self.dx_out(x.replace(".", ""), dm) for x in c["dx"]][:12]
        paid = c["paid"] * factor
        allowed = c["allowed"] * factor
        frm, thru = c["from"], c["thru"]
        dnl = "1"
        if adj == "0" and not c.get("reality"):
            x = r.random()
            if x < float(self.bust["B26"]["rate"]):
                paid = -abs(paid) if paid else -12.34
                self.plant("B26", "CCLF5", dm, cid, "negative paid amount on an original claim")
            elif x < 0.022:
                paid, dnl = 0.0, "0"
            elif x < 0.022 + float(self.bust["B25"]["rate"]):
                frm, thru = thru + dt.timedelta(days=3), frm
                self.plant("B25", "CCLF5", dm, cid, "through date before from date")
        if c["type"] == "PB":
            row = {"cur_clm_uniq_id": cid, "clm_line_num": "1", "bene_mbi_id": mbi, "bene_hic_num": "",
                   "clm_type_cd": "71" if not c["svc"].startswith("AMB") else "72", "clm_from_dt": iso(frm),
                   "clm_thru_dt": iso(thru), "rndrg_prvdr_type_cd": "1" if cl else "3",
                   "rndrg_prvdr_fips_st_cd": "39", "clm_prvdr_spclty_cd": cl["spec_code"] if cl else "59",
                   "clm_fed_type_srvc_cd": "1" if not c["svc"].startswith("AMB") else "D", "clm_pos_cd": c["pos"],
                   "clm_line_from_dt": iso(frm), "clm_line_thru_dt": iso(thru), "clm_line_hcpcs_cd": c["code"],
                   "clm_line_cvrd_pd_amt": money(paid), "clm_line_prmry_pyr_cd": "", "clm_line_dgns_cd":
                   dx[0] if dx else "", "clm_rndrg_prvdr_tax_num": tin.replace("-", ""), "rndrg_prvdr_npi_num": npi,
                   "clm_carr_pmt_dnl_cd": dnl, "clm_prcsg_ind_cd": "A", "clm_adjsmt_type_cd": adj,
                   "clm_efctv_dt": iso(when), "clm_idr_ld_dt": iso(when), "clm_cntl_num": cid,
                   "bene_eqtbl_bic_hicn_num": "", "clm_line_alowd_chrg_amt": money(allowed),
                   "clm_line_srvc_unit_qty": str(c["units"]), "clm_disp_cd": "01", "dgns_prcdr_icd_ind": "0",
                   "hcpcs_betos_cd": ""}
            for i in range(12):
                row["clm_dgns_%d_cd" % (i + 1)] = dx[i] if i < len(dx) else ""
            self.put(dm, "CCLF5", row)
        else:
            self.put(dm, "CCLF6", {"cur_clm_uniq_id": cid, "clm_line_num": "1", "bene_mbi_id": mbi,
                                   "bene_hic_num": "", "clm_type_cd": "82", "clm_from_dt": iso(frm),
                                   "clm_thru_dt": iso(thru), "clm_fed_type_srvc_cd": "R", "clm_pos_cd": c["pos"],
                                   "clm_line_from_dt": iso(frm), "clm_line_thru_dt": iso(thru),
                                   "clm_line_hcpcs_cd": c["code"], "clm_line_cvrd_pd_amt": money(paid),
                                   "clm_prmry_pyr_cd": "", "payto_prvdr_npi_num": npi,
                                   "ordrg_prvdr_npi_num": self.clin_npi(m["pcp"]), "clm_carr_pmt_dnl_cd": dnl,
                                   "clm_prcsg_ind_cd": "A", "clm_adjsmt_type_cd": adj, "clm_efctv_dt": iso(when),
                                   "clm_idr_ld_dt": iso(when), "clm_cntl_num": cid, "bene_eqtbl_bic_hicn_num": "",
                                   "clm_line_alowd_chrg_amt": money(allowed), "clm_disp_cd": "01"})

    def part_d(self):
        r = self.rng
        n = self.id_base     # 0, or a high start for the story pass so ids never collide
        for x in self.w.rx:
            if not self.kept(x["mid"]):
                continue
            m = self.mem[x["mid"]]
            n += 1
            when = x["day"] + dt.timedelta(days=self.lag_days("D"))
            dm = self.load_dm(when)
            f = self.fac[x["pharmacy"]]
            base = {"bene_mbi_id": self.mbi_on(m, x["day"]), "bene_hic_num": "", "clm_line_ndc_cd": x["ndc"],
                    "clm_type_cd": "1", "clm_line_from_dt": iso(x["day"]), "prvdr_srvc_id_qlfyr_cd": "01",
                    "clm_srvc_prvdr_gnrc_id_num": f["npi"], "clm_dspnsng_stus_cd": "C",
                    "clm_daw_prod_slctn_cd": "0", "clm_line_srvc_unit_qty": str(x["qty"]),
                    "clm_line_days_suply_qty": str(x["days_supply"]), "prvdr_prsbng_id_qlfyr_cd": "01",
                    "clm_prsbng_prvdr_gnrc_id_num": self.clin_npi(self.clin[x["prescriber"]]),
                    "clm_line_bene_pmt_amt": "1.60" if x["cost"] < 100 else "4.90",
                    "clm_line_rx_srvc_rfrnc_num": "%012d" % n, "clm_line_rx_fill_num": str(r.randint(0, 11)),
                    "clm_phrmcy_srvc_type_cd": "05" if x["ltc"] else "01"}
            cid = self.control()
            self.put(dm, "CCLF7", dict(base, cur_clm_uniq_id=cid, clm_adjsmt_type_cd="0", clm_efctv_dt=iso(when),
                                       clm_idr_ld_dt=iso(when)))
            if r.random() < float(self.bust["B44"]["rate"]):
                cid2 = self.control()
                self.put(dm, "CCLF7", dict(base, cur_clm_uniq_id=cid2, clm_adjsmt_type_cd="1",
                                           clm_efctv_dt=iso(when), clm_idr_ld_dt=iso(when)))
                cid3 = self.control()
                self.put(dm, "CCLF7", dict(base, cur_clm_uniq_id=cid3, clm_adjsmt_type_cd="0",
                                           clm_line_rx_srvc_rfrnc_num="%012d" % (n + 9000000),
                                           clm_efctv_dt=iso(when), clm_idr_ld_dt=iso(when)))
                # All three rows share a delivery month. Keep draws and IDs stable past runout.
                if dm <= self.last_dm:
                    self.plant("B44", "CCLF7", dm, cid, "reversed then refilled the same day")
        # fills after a death the pharmacy did not know about, reversed once the death is reported (B12)
        for m in self.w.members:
            if not self.kept(m["mid"]) or not m["death"] or m["death_reported"] == sim.ym_of(m["death"]):
                continue
            cls = sorted({self.w.cond_by[c]["rx_class"] for c in m["conds"] if self.w.cond_by[c]["rx_class"]})[:2]
            ym = sim.add_months(sim.ym_of(m["death"]), 1)
            while ym < m["death_reported"] and ym <= self.last_dm:
                for k in cls:
                    d = self.w.drugs[k]
                    day = sim.month_start(ym) + dt.timedelta(days=r.randint(0, 20))
                    cid = self.control()
                    row = {"cur_clm_uniq_id": cid, "bene_mbi_id": m["mbi"], "bene_hic_num": "",
                           "clm_line_ndc_cd": d["ndc_stand_in"], "clm_type_cd": "1", "clm_line_from_dt": iso(day),
                           "prvdr_srvc_id_qlfyr_cd": "01",
                           "clm_srvc_prvdr_gnrc_id_num": self.w.supplier(m, "PHARM")["npi"],
                           "clm_dspnsng_stus_cd": "C", "clm_daw_prod_slctn_cd": "0", "clm_line_srvc_unit_qty": "30",
                           "clm_line_days_suply_qty": "30", "prvdr_prsbng_id_qlfyr_cd": "01",
                           "clm_prsbng_prvdr_gnrc_id_num": self.clin_npi(m["pcp"]),
                           "clm_line_bene_pmt_amt": "1.60", "clm_adjsmt_type_cd": "0", "clm_efctv_dt": iso(day),
                           "clm_idr_ld_dt": iso(day), "clm_line_rx_srvc_rfrnc_num": cid[-12:],
                           "clm_line_rx_fill_num": "1", "clm_phrmcy_srvc_type_cd": "01"}
                    self.put(ym, "CCLF7", row)
                    rdm = m["death_reported"]
                    if rdm <= self.last_dm:
                        self.put(rdm, "CCLF7", dict(row, cur_clm_uniq_id=self.control(), clm_adjsmt_type_cd="1",
                                                    clm_efctv_dt=iso(sim.month_start(rdm)),
                                                    clm_idr_ld_dt=iso(sim.month_start(rdm))))
                        note = "reversed " + sim.ym_str(rdm)
                    else:
                        note = "reversal %s outside the archive" % sim.ym_str(rdm)
                    self.plant("B12", "CCLF7", ym, m["mid"], "fill after death on %s, %s" % (
                        iso(m["death"]), note))
                ym = sim.add_months(ym, 1)

    # ------------------------------------------------------------ Medicaid claims
    def mcd(self):
        r = self.rng
        claims_by_cid = {c["cid"]: c for c in self.w.claims}
        cents_dm = (2024, 10)
        n = self.id_base     # 0, or a high start for the story pass so ids never collide
        for x in self.w.mcd:
            if not self.kept(x["mid"]):
                continue
            m = self.mem[x["mid"]]
            n += 1
            received = x["thru"] + dt.timedelta(days=self.lag_days("M"))
            paid_day = received + dt.timedelta(days=r.randint(5, 21))
            dm = self.load_dm(paid_day)
            f = self.fac.get(x["fac"])
            mc = claims_by_cid.get(x["medicare_cid"]) if x["medicare_cid"] else None
            if mc:
                f = self.fac.get(mc["fac"])
                received = mc["thru"] + dt.timedelta(days=self.lag_days("A") + 10)
                if m.get("medicare_known"):
                    received = max(received, sim.month_start(m["medicare_known"]) + dt.timedelta(days=45))
                paid_day = received + dt.timedelta(days=r.randint(5, 21))
                dm = self.load_dm(paid_day)
            cat = x["kind"]
            row = {"claim_id": "MC%09d" % n, "line_no": "1", "original_claim_id": "", "claim_status": "P",
                   "adjustment_type": "0", "denial_reason": "", "medicaid_id": m["medicaid_id"],
                   "billing_npi": f["npi"] if f else self.w.supplier(m, "AMB")["npi"] if cat == "TRANSPORT" else
                   self.clin_npi(m["pcp"]),
                   "rendering_npi": "", "facility_ccn": self.ccn_on(f, x["from"]) if f else "",
                   "claim_category": cat,
                   "crossover_medicare_claim_id": (mc or {}).get("_first_cntl", "") if mc else "",
                   "service_from": iso(x["from"]), "service_to": iso(x["thru"]), "procedure_code": x["code"],
                   "revenue_code": x["rev"], "units": str(x["units"]), "billed_amount": money(x["allowed"] * 1.4),
                   "allowed_amount": money(x["allowed"]), "paid_amount": money(x["paid"]),
                   "dx1": x["dx"][0].replace(".", "") if x["dx"] else "",
                   "dx2": x["dx"][1].replace(".", "") if len(x["dx"]) > 1 else "",
                   "received_date": iso(received), "paid_date": iso(paid_day),
                   "check_number": "EFT%07d" % (sh((x.get("fac"), sim.ym_str(dm))) % 10000000)}
            if cat == "CROSSOVER" and dm <= self.last_dm:
                self.plant("B10", "MCD_CLAIMS", dm, row["claim_id"], "pays %s on Medicare claim %s" % (
                    x["why"], row["crossover_medicare_claim_id"]))
            retro = m.get("retro_add")
            if retro and sim.month_start(retro[0]) <= x["from"] < sim.month_start(retro[1]):
                # first denied (no eligibility on file), then repaid once the roster catches up (B13)
                den = dict(row, claim_status="D", denial_reason="MEMBER NOT ELIGIBLE ON DATE OF SERVICE",
                           paid_amount="0.00")
                self.put(dm, "MCD_CLAIMS", den)
                rdm = max(retro[1], sim.add_months(dm, 1))
                n += 1
                self.put(rdm, "MCD_CLAIMS", dict(row, claim_id="MC%09d" % n, original_claim_id=row["claim_id"],
                                                 adjustment_type="2", paid_date=iso(sim.month_start(rdm) +
                                                                                    dt.timedelta(days=9))))
                if dm <= self.last_dm:
                    detail = ("denied, then repaid in " + sim.ym_str(rdm) if rdm <= self.last_dm else
                              "denied, repayment outside archive in " + sim.ym_str(rdm))
                    self.plant("B13", "MCD_CLAIMS", dm, row["claim_id"], detail)
                continue
            if dm == cents_dm:
                for k in ("billed_amount", "allowed_amount", "paid_amount"):
                    row[k] = str(int(round(float(row[k]) * 100)))
            self.put(dm, "MCD_CLAIMS", row)
        self.plant("B40", "MCD_CLAIMS", cents_dm, "*", "every amount this month is in cents")
        # payments after a death or a term the plan learned of late, recouped once it knows (B12, B14)
        for m in self.w.members:
            if not self.kept(m["mid"]):
                continue
            gaps = []
            if m["death"] and m["death_reported"] > sim.ym_of(m["death"]):
                gaps.append(("B12", sim.add_months(sim.ym_of(m["death"]), 1), m["death_reported"]))
            if m.get("late_term"):
                gaps.append(("B14",) + m["late_term"])
            for bid, a, b in gaps:
                if m["seg"] not in ("LTC_NF", "AGED_HCBS"):
                    continue
                ym = a
                while ym < b and ym <= self.last_dm:
                    n += 1
                    svc = "NF" if m["seg"] == "LTC_NF" else "PCS"
                    days = (sim.month_end(ym) - sim.month_start(ym)).days + 1
                    amt = days * float(self.w.s["nf_medicaid_per_diem"]) if svc == "NF" else 150 * 6.10
                    f = m["nf"] if svc == "NF" else None
                    row = {"claim_id": "MC%09d" % n, "line_no": "1", "original_claim_id": "", "claim_status": "P",
                           "adjustment_type": "0", "denial_reason": "", "medicaid_id": m["medicaid_id"],
                           "billing_npi": f["npi"] if f else self.clin_npi(m["pcp"]), "rendering_npi": "",
                           "facility_ccn": self.ccn_on(f, sim.month_start(ym)) if f else "",
                           "claim_category": "NF" if f else "LTSS", "crossover_medicare_claim_id": "",
                           "service_from": iso(sim.month_start(ym)), "service_to": iso(sim.month_end(ym)),
                           "procedure_code": "" if f else "T1019", "revenue_code": "0120" if f else "",
                           "units": str(days if f else 150), "billed_amount": money(amt * 1.4),
                           "allowed_amount": money(amt), "paid_amount": money(amt), "dx1": "", "dx2": "",
                           "received_date": iso(sim.month_end(ym) + dt.timedelta(days=12)),
                           "paid_date": iso(sim.month_end(ym) + dt.timedelta(days=25)), "check_number": "EFT0000000"}
                    pdm = sim.add_months(ym, 1)
                    self.put(pdm, "MCD_CLAIMS", row)
                    n += 1
                    rdm = max(b, sim.add_months(pdm, 1))
                    self.put(rdm, "MCD_CLAIMS", dict(
                        row, claim_id="MC%09d" % n, original_claim_id=row["claim_id"], adjustment_type="1",
                        claim_status="A", paid_amount=money(-amt), denial_reason="RECOUPMENT: NOT ELIGIBLE",
                        paid_date=iso(sim.month_start(rdm) + dt.timedelta(days=20))))
                    if pdm <= self.last_dm:
                        action = "recouped " if rdm <= self.last_dm else "recoupment outside archive in "
                        self.plant(bid, "MCD_CLAIMS", pdm, row["claim_id"],
                                   "paid for %s, %s%s" % (sim.ym_str(ym), action, sim.ym_str(rdm)))
                    ym = sim.add_months(ym, 1)

    # ------------------------------------------------------------ eligibility, demographics, capitation, risk
    def choose_quirks(self):
        r = self.rng
        for m in self.w.members:
            first = m["spans"][0][0]
            if m["new_member"] and r.random() < float(self.bust["B13"]["rate"]) and first > self.w.first:
                m["retro_add"] = (first, sim.add_months(first, r.choice([1, 2, 3])))
            if (not m["death"] and m["spans"][-1][1] and r.random() < float(self.bust["B14"]["rate"]) * 15
                    and m["spans"][-1][1] < self.w.last):
                end = m["spans"][-1][1]
                m["late_term"] = (sim.add_months(end, 1), sim.add_months(end, r.choice([2, 3])))
            if r.random() < float(self.bust["B35"]["rate"]):
                m["sex_mismatch"] = True
            if r.random() < float(self.bust["B30"]["rate"]):
                m["not_in_cclf8"] = True

    def roster_dm(self, m, dm, as_of=None):
        """Roster for month dm using reports received through as_of (default dm)."""
        as_of = as_of or dm
        w = self.w
        cur = None
        for a, b in m["spans"]:
            if a <= dm and (b is None or dm <= b):
                cur = (a, b)
        if m.get("retro_add") and m["spans"][0][0] <= dm <= as_of < m["retro_add"][1]:
            return None
        if cur is None:
            # late death report: still shows active until reported
            if m["death"] and sim.ym_of(m["death"]) < dm <= as_of < m["death_reported"]:
                return ("active", m["spans"][-1][0], None, "")
            lt = m.get("late_term")
            if lt and lt[0] <= dm <= as_of < lt[1]:
                return ("active", m["spans"][-1][0], None, "")
            return None
        return ("active", cur[0], cur[1], "")

    def eligibility(self):
        r = self.rng
        w = self.w
        for dm in self.dms:
            ym = min(dm, w.last)
            for m in w.members:
                if not self.kept(m["mid"]):
                    continue
                st = self.roster_dm(m, dm)
                seg = self.seg_shown(m, ym, dm)
                # terms that now show, backdated
                ended = None
                closed_start = m["spans"][-1][0]
                if m["death"] and dm == m["death_reported"]:
                    ended = ("024", "DEATH", m["death"])
                elif m.get("late_term") and dm == m["late_term"][1]:
                    ended = ("024", "TERMINATED (RETRO)", sim.month_end(sim.add_months(m["late_term"][0], -1)))
                    self.plant("B14", "MCD_ROSTER", dm, m["mid"], "term backdated to %s" % iso(ended[2]))
                elif not st:
                    # Death and B14 delay only the final closure. Earlier spans close independently.
                    spans = m["spans"][:-1] if m["death"] or m.get("late_term") else m["spans"]
                    prev = sim.add_months(dm, -1)
                    for start, end in spans:
                        if end == prev:
                            closed_start = start
                            ended = ("024", "TERMINATED", sim.month_end(prev))
                            break
                if not st and not ended:
                    continue
                span_start = sim.month_start(st[1]) if st else sim.month_start(closed_start)
                if st and m.get("retro_add") and dm == m["retro_add"][1]:
                    self.plant("B13", "MCD_ROSTER", dm, m["mid"], "first appears now with start %s" % iso(span_start))
                ren = st and (dm[1] == m["dob"].month) and dm > st[1]
                if ren and r.random() < float(self.bust["B42"]["rate"]):
                    span_start = sim.month_start(dm) + dt.timedelta(days=1)
                    self.plant("B42", "MCD_ROSTER", dm, m["mid"], "renewal span starts a day late")
                first, last = m["first"], m["last"]
                if m.get("roster_twin") and dm >= m["roster_twin"]:
                    pass
                row = {"maintenance_type": "030" if st else ended[0], "maintenance_reason": "" if st else ended[1],
                       "medicaid_id": m["medicaid_id"], "mbi": self.mbi_shown(m, sim.month_start(ym), dm),
                       "last_name": last, "first_name": first, "middle_name": m["model"], "dob": iso(m["dob"]),
                       "sex": ("M" if m["sex"] == "1" else "F") if not m.get("sex_mismatch") else
                       ("F" if m["sex"] == "1" else "M"), "race": m["race"], "county_fips": m["county"],
                       "zip": m["zip"], "rate_cell": w.segments[seg]["medicaid_rate_cell"],
                       "eligibility_start": iso(span_start),
                       "eligibility_end": "9999-12-31" if st else iso(ended[2]),
                       "dual_code": self.dual_shown(m, ym, dm), "waiver_flag": "Y" if seg == "AGED_HCBS" else "N",
                       "ltc_flag": "Y" if seg == "LTC_NF" else "N",
                       "nursing_facility_npi": m["nf"]["npi"] if (m["nf"] and seg == "LTC_NF") else "",
                       "pcp_npi": self.clin_npi(w.pcp_at(m, ym)), "death_date": iso(m["death"]) if ended and ended[1] ==
                       "DEATH" else "", "file_date": iso(sim.month_start(dm) + dt.timedelta(days=2))}
                rs = m.get("seg_retro")
                if rs and st and dm == rs["known"]:
                    row["maintenance_type"], row["maintenance_reason"] = "001", "AID CATEGORY CHANGE (RETRO TO %s)" % (
                        iso(sim.month_start(rs["effective"])))
                    self.plant("B55", "MCD_ROSTER", dm, m["mid"], "aid category %s -> %s back to %s" % (
                        w.segments[rs["old"]]["medicaid_rate_cell"], w.segments[seg]["medicaid_rate_cell"],
                        sim.ym_str(rs["effective"])))
                self.put(dm, "MCD_ROSTER", row)
                if m.get("sex_mismatch") and dm == self.dms[0]:
                    self.plant("B35", "MCD_ROSTER", dm, m["mid"], "sex differs from CCLF8")
                # CCLF8 demographics (Medicare side)
                if st and not m.get("not_in_cclf8") and dm >= m.get("medicare_known", dm):
                    self.cclf8_row(m, dm, ym)
                if ended and ended[1] == "DEATH" and m["death_reported"] > sim.ym_of(m["death"]):
                    self.plant("B12", "MCD_ROSTER", dm, m["mid"], "death on %s reported %d month(s) late" % (
                        iso(m["death"]), sim.months_between(sim.ym_of(m["death"]), dm)))
            # members still aligned to the ACO for a few months after Medicaid ends (other half of B30)
        for m in w.members:
            if self.kept(m["mid"]) and m.get("not_in_cclf8"):
                self.plant("B30", "CCLF8", None, m["mid"], "on the Medicaid roster, never in CCLF8")
        # name-variant twins on the roster (B31): one robot sent under a second Medicaid id
        twins = [m for m in w.members if self.kept(m["mid"]) and r.random() < float(self.bust["B31"]["rate"])]
        for m in twins:
            nid = "%012d" % r.randint(10 ** 10, 10 ** 12 - 1)
            for (dm, feed), rows in list(self.files.items()):
                if feed != "MCD_ROSTER":
                    continue
                for row in [x for x in rows if x["medicaid_id"] == m["medicaid_id"]][:1]:
                    if r.random() < 0.5:
                        continue
                    rows.append(dict(row, medicaid_id=nid, first_name=row["first_name"].upper(),
                                     middle_name=row["middle_name"].replace("-", ""),
                                     last_name=row["last_name"].upper()))
            self.plant("B31", "MCD_ROSTER", None, m["mid"], "also sent as %s with an upper-case name" % nid)

    def cclf8_row(self, m, dm, ym):
        w = self.w
        age = w.age_on(m, sim.month_start(ym))
        esrd = "ESRD" in m["conds"]
        stus = ("11" if esrd else "10") if m["orec"] == "0" else ("21" if esrd else "20")
        death = m["death"] if (m["death"] and dm >= m["death_reported"]) else None
        sex = m["sex"]
        self.put(dm, "CCLF8", {
            "bene_mbi_id": self.mbi_on(m, sim.month_start(ym)), "bene_hic_num": "", "bene_fips_state_cd": "39",
            "bene_fips_cnty_cd": m["county"][2:], "bene_zip_cd": m["zip"] + "0000"[: 9 - len(m["zip"])],
            "bene_dob": iso(m["dob"]), "bene_sex_cd": sex, "bene_race_cd": m["race"], "bene_age": str(age),
            "bene_mdcr_stus_cd": stus, "bene_dual_stus_cd": w.dual_at(m, ym), "bene_death_dt": iso(death),
            "bene_rng_bgn_dt": iso(sim.month_start(m["spans"][0][0])), "bene_rng_end_dt": "",
            "bene_1st_name": m["first"], "bene_midl_name": m["model"][:15], "bene_last_name": m["last"],
            "bene_orgnl_entlmt_rsn_cd": m["orec"], "bene_entlmt_buyin_ind": "C",
            "bene_part_a_enrlmt_bgn_dt": iso(m["medicare_start"]), "bene_part_b_enrlmt_bgn_dt": iso(m["medicare_start"]),
            "bene_line_1_adr": "Unit %d, Bay %s" % (int(m["mid"][2:]) % 400 + 1, "ABCDEFGH"[int(m["mid"][2:]) % 8]),
            "bene_line_2_adr": "%d %s Way" % (int(m["mid"][2:]) % 9000 + 100, self.w.names["place"][
                int(m["mid"][2:]) % len(self.w.names["place"])]),
            "bene_line_3_adr": "", "bene_line_4_adr": "", "bene_line_5_adr": "", "bene_line_6_adr": "",
            "geo_zip_plc_name": self.w.names["place"][int(m["county"][2:]) % len(self.w.names["place"])],
            "geo_usps_state_cd": "OH", "geo_zip5_cd": m["zip"], "geo_zip4_cd": ""})

    def xref(self):
        rows = []
        for m in self.w.members:
            if self.kept(m["mid"]) and m.get("mbi_change"):
                ym, old = m["mbi_change"]
                rows.append((ym, {"hicn_mbi_xref_ind": "M", "crnt_num": m["mbi"], "prvs_num": old,
                                  "prvs_id_efctv_dt": iso(sim.month_start(m["spans"][0][0])),
                                  "prvs_id_obslt_dt": iso(sim.month_start(ym) - dt.timedelta(days=1)),
                                  "bene_rrb_num": ""}))
                self.plant("B11", "CCLF9", ym, m["mid"], "MBI %s replaced by %s" % (old, m["mbi"]))
        for dm in self.dms:
            for ym, row in rows:
                if ym <= dm:
                    self.put(dm, "CCLF9", row)

    def capitation(self):
        """820 capitation from the state: current month plus retro adjustments when the roster changes."""
        w = self.w
        n = self.id_base     # 0, or a high start for the story pass so ids never collide
        for m in w.members:
            if not self.kept(m["mid"]):
                continue
            paid = {}
            for dm in self.dms:
                ym = min(dm, w.last)
                shown = self.roster_dm(m, dm)
                if shown and dm <= w.last:
                    paid[dm] = self.rate(m, dm, dm)
                    n += 1
                    self.put(dm, "CAP_820", {"remittance_id": "R%09d" % n, "transaction_date": iso(sim.month_start(
                        dm) + dt.timedelta(days=4)), "payment_month": sim.ym_str(dm), "coverage_month":
                        sim.ym_str(dm), "medicaid_id": m["medicaid_id"],
                        "rate_cell": w.segments[self.seg_shown(m, ym, dm)]["medicaid_rate_cell"],
                        "capitation_amount": money(paid[dm]), "adjustment_reason": ""})
                # retro: when the roster changes, pay or recoup earlier months
                if m.get("retro_add") and dm == m["retro_add"][1]:
                    for k in range(sim.months_between(m["retro_add"][0], dm)):
                        cm = sim.add_months(m["retro_add"][0], k)
                        # Honor known gaps and ends. Later reports must reverse retro pay too.
                        if cm > w.last or not self.roster_dm(m, cm, as_of=dm):
                            continue
                        paid[cm] = self.rate(m, cm)
                        n += 1
                        self.put(dm, "CAP_820", {"remittance_id": "R%09d" % n, "transaction_date": iso(
                            sim.month_start(dm) + dt.timedelta(days=4)), "payment_month": sim.ym_str(dm),
                            "coverage_month": sim.ym_str(cm), "medicaid_id": m["medicaid_id"],
                            "rate_cell": w.segments[w.seg_at(m, cm)]["medicaid_rate_cell"],
                            "capitation_amount": money(paid[cm]), "adjustment_reason": "RETRO ENROLLMENT"})
                rs = m.get("seg_retro")
                if rs and dm == rs["known"]:
                    # the state rewrites the aid category back to the effective month: take back the old rate, pay
                    # the new one, month by month
                    cm = rs["effective"]
                    while cm < dm:
                        if cm in paid:
                            new = self.rate(m, cm, dm)
                            for amt, cell in ((-paid[cm], w.segments[rs["old"]]["medicaid_rate_cell"]),
                                              (new, w.segments[w.seg_at(m, cm)]["medicaid_rate_cell"])):
                                n += 1
                                self.put(dm, "CAP_820", {"remittance_id": "R%09d" % n, "transaction_date": iso(
                                    sim.month_start(dm) + dt.timedelta(days=4)), "payment_month": sim.ym_str(dm),
                                    "coverage_month": sim.ym_str(cm), "medicaid_id": m["medicaid_id"],
                                    "rate_cell": cell, "capitation_amount": money(amt),
                                    "adjustment_reason": "RETRO AID CATEGORY CHANGE"})
                            paid[cm] = new
                        cm = sim.add_months(cm, 1)
                recoup_from = None
                if m["death"] and dm == m["death_reported"] and dm > sim.ym_of(m["death"]):
                    recoup_from, why = sim.add_months(sim.ym_of(m["death"]), 1), "DEATH"
                if m.get("late_term") and dm == m["late_term"][1]:
                    recoup_from, why = m["late_term"][0], "RETRO TERMINATION"
                if recoup_from:
                    cm = recoup_from
                    while cm < dm:
                        if cm in paid:
                            n += 1
                            self.put(dm, "CAP_820", {"remittance_id": "R%09d" % n, "transaction_date": iso(
                                sim.month_start(dm) + dt.timedelta(days=4)), "payment_month": sim.ym_str(dm),
                                "coverage_month": sim.ym_str(cm), "medicaid_id": m["medicaid_id"],
                                "rate_cell": "", "capitation_amount": money(-paid[cm]), "adjustment_reason": why})
                        cm = sim.add_months(cm, 1)

    def rate(self, m, ym, dm=None):
        rc = self.w.rate_cells[self.seg_shown(m, min(ym, self.w.last), dm) if dm else self.w.seg_at(m, min(ym, self.w.last))]
        yrs = ym[0] - 2022 + (ym[1] - 1) / 12
        return round(float(rc["medicaid_pmpm_2022"]) * (1 + float(rc["trend"])) ** yrs, 2)

    def risk_report(self):
        """Monthly CMS risk report: initial score in January, mid-year update in July with retro months, final
        reconciliation the next August with retro for the whole year (B36 model blend lives in the scores)."""
        w = self.w
        dxl = collections.defaultdict(list)
        for c in w.claims:
            if c["type"] in ("IP", "OP") or (c["type"] == "PB" and c.get("ra")):
                dxl[c["mid"]].append((c["thru"], {x.replace(".", "") for x in c["dx"]}, c["cid"]))
        fac = {f["fac_id"]: f for f in w.facilities}
        loaded = {}
        for v in self.cver:
            if v["version"] == 0:
                loaded[v["claim_id"]] = v["load_date"]

        supp = collections.Counter()

        def score(m, py, frm, to, cut=None, final=False):
            codes = set()
            for d, cs, cid in dxl[m["mid"]]:
                # a run only sees the claims loaded by its sweep date (late claims, B01, move the final score)
                if frm <= d <= to and (cut is None or loaded.get(cid, "9999") <= cut):
                    codes |= cs
            if final and codes:
                # the runout brings chart-review diagnoses for some members (the member's own known conditions) and
                # deletes an unsupported one for a few, so the final run moves away from the mid-year run
                roll = sh((m["mid"], py, "final")) % 100
                if roll < 18:
                    known = {m[k].replace(".", "") for k in m if k.startswith("code_")}
                    supp["added"] += bool(known - codes)
                    codes |= known
                elif roll < 21 and len(codes) > 1:
                    codes.discard(sorted(codes)[sh((m["mid"], py)) % len(codes)])
                    supp["deleted"] += 1
            age = w.age_on(m, D(py, 2, 1))
            ym = (py, 1) if (py, 1) <= w.last else w.last
            inst = w.institutional_at(m, ym)
            dual = w.dual_at(m, ym)
            st = {"enrollment_status": "Institutional" if inst else ("New" if m["medicare_start"] > D(py - 1, 1, 1)
                                                                     else "Continuing"),
                  "medicaid_status": "Yes", "dual_status": "Full" if dual in ("02", "04", "08") else "Partial",
                  "orec": "Aged" if age >= 65 else "Disabled", "institutional_status": "Yes" if inst else "No",
                  "gender": "Female" if m["sex"] == "2" else "Male", "age": age,
                  "orig_disabled": m["orec"] == "1" and age >= 65}
            if inst:
                st["medicaid_status"], st["dual_status"], st["orec"] = "", "", ""
            return self.hcc.payment_score(py, st, codes)[0]["risk_score"]

        for m in w.members:
            if not self.kept(m["mid"]):
                continue
            cache = {}
            mk = m.get("medicare_known")
            for dm in self.dms:
                ym = min(dm, w.last)
                if not w.active(m, ym) or dm > w.last:
                    continue
                if mk and (dm < mk or sim.month_start(ym) < m["medicare_start"]):
                    continue        # CMS pays from entitlement, and only once its files show it (story members)
                py = dm[0]
                if (py, "I") not in cache:
                    # sweep dates: initial run sees claims loaded by September of the year before, mid-year
                    # by March, final (next August) by the end of January, so late claims can move it
                    cache[(py, "I")] = score(m, py, D(py - 2, 7, 1), D(py - 1, 6, 30), "%d-09-30" % (py - 1))
                    cache[(py, "M")] = score(m, py, D(py - 1, 1, 1), D(py - 1, 12, 31), "%d-03-01" % py)
                raf = cache[(py, "M")] if dm[1] >= 7 else cache[(py, "I")]
                base = self.base_rate(dm)
                self.put(dm, "CMS_RISK", self.risk_row(m, dm, dm, raf, "M" if dm[1] >= 7 else "I", "", base))
                if mk and dm == mk:     # entitlement learned late: pay every month back to its start
                    cm = sim.ym_of(m["medicare_start"])
                    while cm < dm:
                        self.put(dm, "CMS_RISK", self.risk_row(m, dm, cm, raf, "I", "RETRO_ENTITLEMENT",
                                                               self.base_rate(cm), round(raf * self.base_rate(cm), 2)))
                        cm = sim.add_months(cm, 1)
                    self.plant("B55", "CMS_RISK", dm, m["mid"], "Medicare from %s first paid in %s" % (
                        iso(m["medicare_start"]), sim.ym_str(dm)))
                if dm[1] == 7:   # mid-year: retro Jan-Jun at the new score
                    for k in range(1, 7):
                        cm = (py, k)
                        if w.active(m, cm) and cache[(py, "M")] != cache[(py, "I")]:
                            delta = round((cache[(py, "M")] - cache[(py, "I")]) * self.base_rate(cm), 2)
                            self.put(dm, "CMS_RISK", self.risk_row(m, dm, cm, cache[(py, "M")], "M", "RAF_MIDYEAR",
                                                                   self.base_rate(cm), delta))
                if dm[1] == 8 and (py - 1, "M") in cache:   # final reconciliation for last year
                    fin = score(m, py - 1, D(py - 2, 1, 1), D(py - 2, 12, 31), "%d-01-31" % py, final=True)
                    for k in range(1, 13):
                        cm = (py - 1, k)
                        if w.active(m, cm) and abs(fin - cache[(py - 1, "M")]) > 0.0005:
                            delta = round((fin - cache[(py - 1, "M")]) * self.base_rate(cm), 2)
                            self.put(dm, "CMS_RISK", self.risk_row(m, dm, cm, fin, "F", "RAF_FINAL",
                                                                   self.base_rate(cm), delta))
                if m["death"] and dm == m["death_reported"] and dm > sim.ym_of(m["death"]):
                    cm = sim.add_months(sim.ym_of(m["death"]), 1)
                    while cm < dm:
                        self.put(dm, "CMS_RISK", self.risk_row(m, dm, cm, 0, "", "DEATH", self.base_rate(cm),
                                                               None, recoup=True))
                        cm = sim.add_months(cm, 1)
        self.plant("B36", "CMS_RISK", None, "*", "risk scores blend CMS-HCC V24 and V28 by payment year; the August "
                   "final run adds chart-review diagnoses (%d member-years) and deletes some (%d)" % (
                       supp["added"], supp["deleted"]))
        self.plant("B15", "CMS_RISK", None, "*", "dual status code changes month to month for %d members" % sum(
            1 for m in w.members if self.kept(m["mid"]) and m["dual_changes"]))
        self.plant("B16", "CMS_RISK", None, "*", "LTI flag turns on after 90 days in a nursing facility")

    def base_rate(self, ym):
        yrs = ym[0] - 2022 + (ym[1] - 1) / 12
        return round(1120 * 1.04 ** yrs, 2)

    def risk_row(self, m, dm, cm, raf, typ, reason, base, delta=None, recoup=False):
        w = self.w
        ym = min(cm, w.last)
        inst = w.institutional_at(m, ym)
        pay = round(raf * base, 2) if delta is None else delta
        if recoup:
            pay = -round(base * 1.5, 2)
        return {"run_month": sim.ym_str(dm), "payment_month": sim.ym_str(cm), "mbi": self.mbi_on(m, sim.month_start(
            ym)), "surname": m["last"][:12].upper(), "first_initial": m["first"][0], "sex": m["sex"],
            "dob": m["dob"].strftime("%Y%m%d"), "state_county": "36" + m["county"][2:], "part_a": "Y",
            "part_b": "Y", "hospice": "Y" if (m["hospice_from"] and m["hospice_from"] <= sim.month_end(ym)) else "",
            "esrd": "Y" if "ESRD" in m["conds"] else "", "lti": "Y" if inst else "", "medicaid": "Y",
            "dual_status_code": w.dual_at(m, ym), "orec": m["orec"],
            "segment": "INS" if inst else ("CFA" if w.dual_at(m, ym) in ("02", "08") else "CPA"),
            "raf_part_c": "%.3f" % raf, "raf_type": typ, "adjustment_months": "1" if reason else "",
            "adjustment_reason": reason, "adjustment_start": iso(sim.month_start(cm)) if reason else "",
            "adjustment_end": iso(sim.month_end(cm)) if reason else "", "risk_payment": money(pay),
            "total_payment": money(pay)}

    # ------------------------------------------------------------ events: ADT and MDS
    def adt(self):
        r = self.rng
        w = self.w
        miss = (2023, 8)
        fmt_change = (2024, 3)
        n = self.id_base     # 0, or a high start for the story pass so ids never collide
        rows_by_dm = collections.defaultdict(list)
        for e in w.adt:
            if not self.kept(e["mid"]):
                continue
            m = self.mem[e["mid"]]
            f = self.fac[e["fac"]]
            mrn = m["mrn"].setdefault(f["fac_id"], "%s%07d" % (f["fac_id"][1:], r.randint(0, 9999999)))
            sent = e["ts"] + dt.timedelta(minutes=r.randint(1, 240))
            dm = sim.ym_of(sent.date())
            n += 1
            row = {"message_id": "ADT%010d" % n, "_sent": sent, "_ts": e["ts"], "event_type": e["event"],
                   "sending_facility": f["name"], "facility_ccn": self.ccn_on(f, e["ts"].date()), "mrn": mrn,
                   "plan_member_id": m["medicaid_id"] if r.random() < 0.85 else "",
                   "patient_name": "%s^%s^%s" % (m["last"].upper(), m["first"].upper(), m["model"]),
                   "dob": m["dob"].strftime("%Y%m%d") if r.random() > 0.001 else "19000101", "sex":
                   "F" if m["sex"] == "2" else "M", "patient_class": e["cls"], "admit_reason": e.get("dx", ""),
                   "discharge_disposition": e.get("status", "") if e["event"] == "A03" else ""}
            if e["event"] == "A03" and r.random() < 0.04:
                self.plant("B37", "ADT", dm, row["message_id"], "discharge message never sent")
                continue
            rows_by_dm[dm].append(row)
            if r.random() < 0.03:
                rows_by_dm[dm].append(dict(row, message_id="ADT%010d" % (n + 50000000)))
                self.plant("B37", "ADT", dm, row["message_id"], "message duplicated with a new message id")
        # patients who left before being seen: ADT with no claim ever
        for m in w.members:
            if self.kept(m["mid"]) and r.random() < 0.03:
                ym = r.choice([ym for ym in w.months if w.active(m, ym)] or [w.first])
                day = sim.month_start(ym) + dt.timedelta(days=r.randint(0, 27))
                f = m["home_hosp"]
                n += 1
                ts = dt.datetime(day.year, day.month, day.day, r.randint(0, 23), r.randint(0, 59))
                rows_by_dm[ym].append({"message_id": "ADT%010d" % n, "_sent": ts, "_ts": ts, "event_type": "A04",
                                       "sending_facility": f["name"], "facility_ccn": f["ccn"],
                                       "mrn": m["mrn"].setdefault(f["fac_id"], "%s%07d" % (f["fac_id"][1:],
                                                                                           r.randint(0, 9999999))),
                                       "plan_member_id": m["medicaid_id"],
                                       "patient_name": "%s^%s^%s" % (m["last"].upper(), m["first"].upper(),
                                                                     m["model"]),
                                       "dob": m["dob"].strftime("%Y%m%d"), "sex": "F" if m["sex"] == "2" else "M",
                                       "patient_class": "E", "admit_reason": "R69",
                                       "discharge_disposition": ""})
                self.plant("B37", "ADT", ym, "ADT%010d" % n, "left without being seen: ADT with no claim")
        for dm, rows in rows_by_dm.items():
            out_dm = sim.add_months(dm, 1) if dm == miss else dm
            r.shuffle(rows)    # arrival order, not event order
            for row in rows:
                ts, sent = row.pop("_ts"), row.pop("_sent")
                if dm >= fmt_change:
                    row["event_datetime"], row["message_datetime"] = ts.isoformat(), sent.isoformat()
                else:
                    row["event_datetime"], row["message_datetime"] = ts.strftime("%Y%m%d%H%M"), sent.strftime(
                        "%Y%m%d%H%M")
                self.put(out_dm, "ADT", row)
        self.files.setdefault((miss, "ADT"), [])
        self.missing = {(miss, "ADT")}
        self.plant("B23", "ADT", miss, "*", "no file this month; its events arrive with the next month")
        self.plant("B20", "ADT", fmt_change, "*", "timestamps switch from HL7 YYYYMMDDHHMM to ISO")

    def mds_feed(self):
        r = self.rng
        w = self.w
        empty = (2025, 7)
        n = self.id_base     # 0, or a high start for the story pass so ids never collide
        for a in w.mds:
            if not self.kept(a["mid"]):
                continue
            m = self.mem[a["mid"]]
            f = self.fac[a["fac"]]
            sub = a["target"] + dt.timedelta(days=r.randint(3, 14))
            dm = sim.ym_of(sub)
            if dm == empty:
                dm = sim.add_months(dm, 1)
            n += 1
            self.put(dm, "MDS", {"assessment_id": "MDS%09d" % n, "facility_ccn": self.ccn_on(f, a["target"]),
                                 "resident_mbi": self.mbi_on(m, a["target"]), "resident_medicaid_id": m["medicaid_id"],
                                 "A0310A": a["a0310a"], "A0310B": a["a0310b"], "A0310F": a["a0310f"],
                                 "A2300": a["target"].strftime("%Y%m%d"), "C0500": str(a["bims"]),
                                 "D0300": str(a["phq"]), "GG0130_total": str(a["adl"]), "J1800": str(a["falls"]),
                                 "M0300_highest_stage": str(a["ulcer_stage"]), "K0300": str(a["wt_loss"]),
                                 "submission_date": iso(sub)})
        self.files.setdefault((empty, "MDS"), [])
        self.plant("B24", "MDS", empty, "*", "file arrives with a header and no rows; its assessments come next month")
        self.plant("B38", "MDS", None, "*", "quarterly assessments for custodial residents have no Medicare SNF claim")

    # ------------------------------------------------------------ provider data, attribution, money, care management
    def providers(self):
        r = self.rng
        w = self.w
        bom_dm = (2025, 2)
        for dm in self.dms:
            ym = min(dm, w.last)
            for f in w.facilities:
                if f.get("off_roster"):
                    continue
                ch = f.get("chow")
                after = ch and ym >= ch["month"]
                row = {"facility_id": f["fac_id"], "ccn": ch["new_ccn"] if after else f["ccn"], "npi": f["npi"],
                       "tin": f["tin"], "name": ch["new_name"] if after else f["name"], "facility_type": f["kind"],
                       "county_fips": f["county"], "zip": f["zip"], "beds": str(f["beds"]) if f["beds"] else "",
                       "ownership": f["ownership"], "network_status": "IN" if f["in_network"] else "OUT",
                       "star_rating": str(self.stars(f, ym)) if f["kind"] == "SNF" else "",
                       "effective_date": iso(sim.month_start(ch["month"])) if after else "2015-01-01",
                       "term_date": "", "medicaid_provider_id": "%010d" % (int(f["npi"]) % 10 ** 10)}
                self.put(dm, "FAC_ROSTER", row)
                if ch and dm == ch["month"]:
                    self.plant("B28", "FAC_ROSTER", dm, f["fac_id"], "change of ownership: CCN %s becomes %s, same NPI"
                               % (f["ccn"], ch["new_ccn"]))
            for c in w.clinicians:
                active = c["start"] <= ym and (c["end"] is None or ym <= sim.add_months(c["end"], 2))
                if not active:
                    continue
                g = self.fac[c["group"]]
                self.put(dm, "CLIN_ROSTER", {"npi": self.clin_npi(c), "last_name": c["last"],
                                             "first_name": c["first"], "credential": c["cred"],
                                             "specialty_code": c["spec_code"], "specialty": c["spec"],
                                             "taxonomy": c["taxonomy"], "group_facility_id": g["fac_id"],
                                             "group_name": g["name"], "group_tin": g["tin"],
                                             "network_status": "IN", "panel_open": "Y" if c["role"] == "pcp" else "",
                                             "start_date": iso(sim.month_start(c["start"])),
                                             "end_date": iso(sim.month_end(c["end"])) if c["end"] else ""})
            for m in w.members:
                if self.kept(m["mid"]) and w.active(m, ym) and dm <= w.last:
                    doc = w.pcp_at(m, ym)
                    self.put(dm, "ATTRIB", {"month": sim.ym_str(dm), "medicaid_id": m["medicaid_id"],
                                            "mbi": self.mbi_on(m, sim.month_start(ym)),
                                            "pcp_npi": self.clin_npi(doc), "pcp_group_facility_id":
                                            doc["group"], "method": "plurality of visits" if r.random() < 0.8
                                            else "member choice"})
        for c in w.clinicians:
            if c.get("npi_bad"):
                self.plant("B29", "CLIN_ROSTER", None, c["clin_id"], "NPI %s fails the check digit" % c["npi_bad"])
            if c.get("npi_shared_with"):
                self.plant("B29", "CLIN_ROSTER", None, c["clin_id"], "uses the NPI of %s" % c["npi_shared_with"])
        self.plant("B21", "FAC_ROSTER", (2024, 7), "*", "column medicaid_provider_id added")
        self.plant("B43", "FAC_ROSTER", bom_dm, "*", "byte-order mark and a repeated header row")
        self.plant("B41", "CCLF1", None, "F9901", "claims from Faraway Lakes Repair Hospital, never on the roster")
        self.plant("B32", "MCD_ROSTER", None, "*", "names with Å, é, apostrophes; addresses with commas")
        self.bom_dm = bom_dm

    def stars(self, f, ym):
        base = f["stars"] or 3
        wob = int(abs(sh((f["fac_id"], ym[0], (ym[1] - 1) // 3))) % 7)
        return max(1, min(5, base + (1 if wob == 0 else -1 if wob == 1 else 0)))

    def financials(self):
        r = self.rng
        w = self.w
        plan_paid = collections.defaultdict(float)
        for c in w.claims:
            if c["fac"] and c["type"] in ("IP", "SNF", "OP"):
                q = (c["from"].year, (c["from"].month - 1) // 3 + 1)
                plan_paid[(c["fac"], q)] += c["paid"]
        for x in w.mcd:
            if x.get("fac"):
                q = (x["from"].year, (x["from"].month - 1) // 3 + 1)
                plan_paid[(x["fac"], q)] += x["paid"]
        scale = 1.0 if self.keep is None else max(0.01, len(self.keep) / max(1, len(w.members)))
        for f in w.facilities:
            if f["kind"] not in ("SNF", "HOSP") or f.get("off_roster"):
                continue
            size = f["beds"] * (165000 if f["kind"] == "SNF" else 900000)
            for y in range(w.first[0], w.last[0] + 1):
                for q in range(1, 5):
                    qend = (y, q * 3)
                    dm = sim.add_months(qend, 1)
                    if qend > w.last or dm > self.last_dm:
                        continue
                    rev_total = size / 4 * r.uniform(0.85, 1.15)
                    labor = rev_total * r.uniform(0.55, 0.68)
                    agency = labor * (r.uniform(0.08, 0.22) if y <= 2023 else r.uniform(0.03, 0.12))
                    row = {"facility_id": f["fac_id"], "ccn": self.ccn_on(f, sim.month_end(qend)),
                           "quarter": "%dQ%d" % (y, q), "report_date": iso(sim.month_start(dm) + dt.timedelta(days=20)),
                           "revenue_medicare": money(rev_total * (0.22 if f["kind"] == "SNF" else 0.42)),
                           "revenue_medicaid": money(rev_total * (0.58 if f["kind"] == "SNF" else 0.18)),
                           "revenue_plan": money(plan_paid[(f["fac_id"], (y, q))] / scale * 0 +
                                                 plan_paid[(f["fac_id"], (y, q))]),
                           "revenue_other": money(rev_total * 0.2), "expense_labor": money(labor),
                           "expense_agency": money(agency), "expense_other": money(rev_total * r.uniform(0.25, 0.35)),
                           "occupancy_pct": "%.1f" % (r.uniform(68, 94) if f["kind"] == "SNF" else r.uniform(55, 85)),
                           "total_nurse_hprd": "%.2f" % r.uniform(3.1, 4.6) if f["kind"] == "SNF" else "",
                           "rn_hprd": "%.2f" % r.uniform(0.35, 0.9) if f["kind"] == "SNF" else "",
                           "staff_turnover_pct": "%.1f" % r.uniform(35, 75),
                           "days_cash_on_hand": str(int(r.uniform(8, 160))), "restated": ""}
                    self.put(dm, "FIN", row)
                    if r.random() < 0.06:     # restated two quarters later (retro)
                        dm2 = sim.add_months(dm, 6)
                        if dm2 <= self.last_dm:
                            self.put(dm2, "FIN", dict(row, expense_labor=money(labor * r.uniform(1.02, 1.09)),
                                                      report_date=iso(sim.month_start(dm2) + dt.timedelta(days=20)),
                                                      restated="Y"))

    def payments(self):
        w = self.w
        by = collections.defaultdict(lambda: [0.0, 0, ""])
        for (dm, feed), rows in self.files.items():
            if feed != "MCD_CLAIMS":
                continue
            for row in rows:
                try:
                    amt = float(row["paid_amount"])
                except ValueError:
                    continue
                if dm == (2024, 10):
                    amt /= 100
                batch = by[(dm, row["billing_npi"])]
                batch[0] += amt
                batch[1] += 1
                batch[2] = max(batch[2], row["received_date"])
        names = {f["npi"]: f for f in w.facilities}
        names.update({c["npi"]: c for c in w.clinicians})
        n = 0
        for (dm, npi), (amt, k, latest_receipt) in sorted(by.items()):
            n += 1
            f = names.get(npi, {})
            # ISO dates sort chronologically. Settle on the 25th or the first day all claims are in.
            settlement = max(iso(D(*dm, 25)), latest_receipt)
            self.put(dm, "PAYMENTS", {"payment_id": "P%08d" % n, "payment_date": settlement,
                                      "payee_npi": npi, "payee_tin": f.get("tin", ""),
                                      "payee_name": f.get("name") or ("%s %s" % (f.get("first", ""), f.get("last", ""))).strip(),
                                      "payment_type": "CLAIMS", "period": sim.ym_str(dm), "amount": money(amt),
                                      "claim_count": str(k)})
        # quarterly SNF quality incentive and monthly PCP care-coordination fees
        att = collections.Counter()
        for (dm, feed), rows in self.files.items():
            if feed == "ATTRIB":
                for row in rows:
                    att[(dm, row["pcp_group_facility_id"])] += 1
        for (dm, gid), k in sorted(att.items()):
            g = self.fac[gid]
            n += 1
            self.put(dm, "PAYMENTS", {"payment_id": "P%08d" % n, "payment_date": iso(sim.month_start(dm) +
                                                                                     dt.timedelta(days=10)),
                                      "payee_npi": g["npi"], "payee_tin": g["tin"], "payee_name": g["name"],
                                      "payment_type": "CARE COORDINATION PMPM", "period": sim.ym_str(dm),
                                      "amount": money(k * 18.0), "claim_count": ""})
        for f in w.fac_by_kind["SNF"]:
            for dm in self.dms:
                if dm[1] in (2, 5, 8, 11) and self.stars(f, dm) >= 4:
                    n += 1
                    self.put(dm, "PAYMENTS", {"payment_id": "P%08d" % n, "payment_date": iso(sim.month_start(dm) +
                                                                                             dt.timedelta(days=15)),
                                              "payee_npi": f["npi"], "payee_tin": f["tin"], "payee_name": f["name"],
                                              "payment_type": "QUALITY INCENTIVE", "period": "%dQ%d" % (
                                                  sim.add_months(dm, -2)[0], (sim.add_months(dm, -2)[1] - 1) // 3 + 1),
                                              "amount": money(f["beds"] * 55.0), "claim_count": ""})

    def care_mgmt(self):
        r = self.rng
        w = self.w
        tiers = {}
        for x in self.an["member_year"]:
            tiers[(x["member_id"], x["year"])] = x["risk_tier"]
        cms = [c for c in w.clinicians if c["role"] == "pcp"][:12]
        stays = collections.defaultdict(list)
        for s in w.stays:
            if s["kind"] == "IP" and s["part"] == s["parts"]:
                stays[s["mid"]].append(s["thru"])
        for m in w.members:
            if not self.kept(m["mid"]):
                continue
            for ym in w.months:
                if not w.active(m, ym):
                    continue
                # the plan's own tier uses last year's scores, so it lags (deliberately not the HCC answer)
                tier = tiers.get((m["mid"], ym[0] - 1)) or "unscored"
                p = {"4 top 5%": 0.7, "3 next 15%": 0.35, "2 middle 30%": 0.1}.get(tier, 0.04)
                tocs = [d for d in stays[m["mid"]] if sim.ym_of(d) == ym]
                for d in tocs:
                    self.put(sim.add_months(ym, 1) if d.day > 25 else ym, "CARE_MGMT", {
                        "member_medicaid_id": m["medicaid_id"], "program": "Transitions of care",
                        "contact_date": iso(d + dt.timedelta(days=r.randint(1, 7))), "contact_type":
                        r.choice(["phone", "phone", "home visit", "text"]),
                        "outcome": r.choice(["reached", "reached", "no answer", "declined"]),
                        "hra_completed": "", "care_plan_status": "updated", "plan_risk_tier": tier,
                        "care_manager_id": "CM%02d" % (sh(m["mid"]) % 12)})
                if r.random() < p:
                    self.put(ym, "CARE_MGMT", {
                        "member_medicaid_id": m["medicaid_id"],
                        "program": "Complex care management" if "SMI" not in m["conds"] else "Behavioral health",
                        "contact_date": iso(sim.month_start(ym) + dt.timedelta(days=r.randint(0, 27))),
                        "contact_type": r.choice(["phone", "phone", "home visit", "video", "text"]),
                        "outcome": r.choice(["reached", "reached", "reached", "no answer", "wrong number"]),
                        "hra_completed": "Y" if r.random() < 0.15 else "", "care_plan_status":
                        r.choice(["active", "active", "draft", "overdue"]), "plan_risk_tier": tier,
                        "care_manager_id": "CM%02d" % (sh(m["mid"]) % 12)})

    # ------------------------------------------------------------ supplemental data for quality measures
    def immuniz(self):
        """IMMUNIZ: the county registry reports flu shots a quarter after the quarter they were given (some much later),
        repeats about half the billed shots, sends a few twice, and often knows a member only by name and birth date
        (B47). The answer key gets every shot that never reached a claim (measure_events)."""
        r = random.Random(int(self.w.s["seed"]) * 7 + 3)
        self.measure_events = []
        tele2 = sum(1 for c in self.w.claims if c.get("svc") == "TELE2" and self.kept(c["mid"]))
        self.plant("B46", "CCLF5", None, "*", "%d telehealth visits carry the new code %s from %s" % (
            tele2, self.w.services["TELE2"]["code"], self.w.s["tele_new_code_from"]))
        shots = [(x["mid"], x["day"], x["site"], "registry only") for x in self.w.imm]
        copy = float(self.w.s["flu_registry_copy"])
        for c in self.w.claims:
            if c.get("svc") == "FLU" and r.random() < copy:
                shots.append((c["mid"], c["from"], "doctor office", "also billed"))
        shots.sort(key=lambda x: (x[1], x[0]))
        late = n = 0
        for mid, day, site, how in shots:
            if how == "registry only" and self.kept(mid):
                self.measure_events.append({"member_id": mid, "event": "FLU", "day": iso(day), "channel": "registry",
                                            "site": site})
            if not self.kept(mid):
                continue
            m = self.mem[mid]
            q_end = sim.add_months((day.year, day.month), 2 - (day.month - 1) % 3)
            dm = sim.add_months(q_end, 1)
            if r.random() < 0.08:
                dm = sim.add_months(dm, 3 * r.randint(1, 2))
                late += 1
            ids = r.random()
            row = {"registry_record_id": "IR%08d" % (abs(sh((mid, iso(day)))) % 10 ** 8),
                   "member_medicaid_id": m["medicaid_id"] if ids < 0.62 or site == "doctor office" else "",
                   "mbi": self.mbi_on(m, day) if site == "doctor office" or ids > 0.85 else "",
                   "last_name": m["last"].upper() if r.random() < 0.5 else m["last"], "first_name": m["first"],
                   "birth_date": iso(m["dob"]), "cvx_code": "150" if day.year < 2024 else "171",
                   "vaccine": "influenza, injectable, quadrivalent" if day.year < 2024 else "influenza, injectable, trivalent",
                   "admin_date": iso(day), "site_type": site, "reported_date": iso(sim.month_start(dm))}
            if self.put(dm, "IMMUNIZ", row):
                n += 1
                if r.random() < 0.02:
                    self.put(dm, "IMMUNIZ", dict(row, registry_record_id=row["registry_record_id"][:-1] + "X"))
        self.plant("B47", "IMMUNIZ", None, "*", "%d registry records, %d of them a quarter or more later than usual; "
                   "registry-only shots are in answer_key/measure_events.csv" % (n, late))
        for x in self.w.chart:
            if not self.kept(x["mid"]):
                continue
            self.measure_events.append({"member_id": x["mid"], "event": x["what"], "day": iso(x["day"]),
                                        "channel": "chart", "site": "doctor office"})
        self.plant("B48", "CHART_REVIEW", None, "*", "%d depression screenings written in the chart but never billed" % len(self.w.chart))

    def chart_review(self):
        """CHART_REVIEW: each May the quality team reviews charts for a random sample of last year's screening
        denominator. They draw the sample from an early member list (10+ months, before the year closed), so some
        sampled members later fail the 11-month rule (B49); the 5 percent oversample replaces them in order."""
        r = random.Random(int(self.w.s["seed"]) * 7 + 5)
        n = int(self.w.s["chart_sample"])
        over = n + (n * 5 + 99) // 100
        billed = collections.defaultdict(list)
        for c in self.w.claims:
            if c.get("svc") == "DEPSCR":
                billed[(c["mid"], c["from"].year)].append(c["from"])
        charted = collections.defaultdict(list)
        for x in self.w.chart:
            charted[(x["mid"], x["day"].year)].append(x["day"])
        self.chart_sample = []
        for year in range(self.w.first[0], self.w.last[0]):
            dm = (year + 1, 5)
            if dm > self.last_dm:
                continue
            pool = []
            for m in self.w.members:
                if not self.kept(m["mid"]):
                    continue
                k = sum(1 for mo in range(1, 13) if self.w.active(m, (year, mo)))
                if k >= 10 and not (m["death"] and m["death"].year <= year):
                    pool.append((m, k))
            pool.sort(key=lambda x: x[0]["mid"])
            picks = r.sample(pool, min(over, len(pool)))
            for seq, (m, k) in enumerate(picks, 1):
                b, ch = billed.get((m["mid"], year)), charted.get((m["mid"], year))
                lost = r.random() < 0.02
                finding = "chart not received" if lost else ("screening found" if (b or ch) else "no screening found")
                ev = "" if lost else (iso(min(b)) if b else (iso(min(ch)) if ch else ""))
                self.put(dm, "CHART_REVIEW", {
                    "measure": "GW-DEP", "measure_year": str(year), "sample_seq": str(seq),
                    "member_medicaid_id": m["medicaid_id"], "chart_finding": finding, "evidence_date": ev,
                    "evidence_source": "" if not ev else ("claim" if b else "progress note"),
                    "reviewer_id": "QR%02d" % (sh((m["mid"], year)) % 7)})
                self.chart_sample.append({"measure": "GW-DEP", "year": year, "seq": seq, "member_id": m["mid"],
                                          "months_enrolled": k, "finding": finding})
        short = sum(1 for x in self.chart_sample if x["months_enrolled"] < 11)
        self.plant("B49", "CHART_REVIEW", None, "*", "%d sampled members have only 10 months of enrollment and "
                   "fail the 11-month rule; answer_key/chart_sample.csv" % short)

    # ------------------------------------------------------------ truth-side ledger for stays
    def stay_ledger(self):
        w = self.w
        k = collections.Counter()
        for s in w.stays:
            if not self.kept(s["mid"]):
                continue
            if s["kind"] == "SNF" and s["parts"] > 1:
                k["B04"] += 1
            if s["kind"] == "IP" and s["parts"] > 1 and s["part"] == 1:
                k["B05"] += 1
            if s["kind"] == "OBS":
                k["B07"] += 1
            if s["kind"] == "SNF" and "no 3-day" in s["reason"]:
                k["B09"] += 1
        for c in w.claims:
            if self.kept(c["mid"]) and c["type"] == "OP" and c.get("status") == "02" and c.get("ed"):
                k["B06"] += 1
        hosp = {}
        for m in w.members:
            if m["hospice_from"] and self.kept(m["mid"]):
                hosp[m["mid"]] = (m["hospice_from"], m["death"])
        for c in w.claims:
            h = hosp.get(c["mid"])
            if h and c["type"] in ("IP", "OP", "PB") and h[0] <= c["from"] <= h[1]:
                k["B39"] += 1
        g35 = sum(1 for c in w.claims if self.kept(c["mid"]) and "G35" in c["dx"] and c["from"] >= D(2025, 10, 1))
        m545 = sum(1 for c in w.claims if self.kept(c["mid"]) and "M545" in c["dx"])
        notes = {"B04": "SNF stays billed on 2+ interim claims", "B05": "hospital stays split by a transfer",
                 "B06": "ED claim at one hospital, admitted at another the same day",
                 "B07": "observation visits (bill 13x + revenue 0762)", "B09": "SNF stays with no 3-day stay",
                 "B39": "claims during a hospice election"}
        for bid, n in k.items():
            self.plant(bid, "CCLF", None, "*", "%d %s" % (n, notes[bid]))
        self.plant("B18", "CCLF", None, "*", "%d claims coded G35 after it was split on 2025-10-01; %d claims coded "
                                             "M545 (retired 2021-10-01)" % (g35, m545))
        self.plant("B08", "CCLF", None, "*", "readmissions: see answer_key/discharges.csv readmit_30d")
        self.plant("B22", "CCLF5", (2024, 5), "*", "the month's file is sent twice with different timestamps")
        self.plant("B27", "CCLF1", None, "*", "overlapping stays come from transfers and readmissions from SNF; "
                                              "see answer_key/stays.csv")
        self.plant("B33", "MCD_ROSTER", None, "*", "open ends are 9999-12-31 on the roster and blank in CCLF8; a few "
                                                   "ADT birth dates are 19000101")
        self.plant("B34", "MCD_ROSTER", None, "*", "%d members born on 29 February" % sum(
            1 for m in w.members if self.kept(m["mid"]) and (m["dob"].month, m["dob"].day) == (2, 29)))

    def reality_claims(self):
        """The reality busters (B50-B54, reality_plant.py): one clean original version per claim, rendered last with
        their own random stream and control numbers after everyone else's, so no other row of any feed changes."""
        saved = self.rng
        self.rng = random.Random(int(self.w.s["seed"]) * 7 + 13)
        n = 0
        for c in getattr(self.w, "reality", []):
            if not self.kept(c["mid"]):
                continue
            m = self.mem[c["mid"]]
            part = "B" if c["type"] == "PB" else "A"
            when = c["thru"] + dt.timedelta(days=self.rng.randint(14, 50))
            dm = self.load_dm(when)
            cid = self.control()
            self.cver.append({"claim_id": c["cid"], "member_id": c["mid"], "version": 0, "cur_clm_uniq_id": cid,
                              "clm_org_cntl_num": cid, "adjustment_type": "0", "load_date": iso(when),
                              "delivery_month": sim.ym_str(dm) if dm <= self.last_dm else "not delivered by the end",
                              "paid_factor": 1.0})
            if dm > self.last_dm:
                continue
            (self.part_a if part == "A" else self.part_b)(c, m, cid, cid, "0", when, 1.0, dm)
            c["_first_cntl"] = cid
            self.plant(c["reality"], "CCLF1" if part == "A" else "CCLF5", dm, cid,
                       "planted reality claim %s for %s (%s)" % (c["cid"], c["mid"], ", ".join(c.get("px") or c["dx"][:1])))
            n += 1
        self.rng = saved
        return n

    def reality_blind_claims(self):
        """Blind second-family reality claims: rendered after reality_claims() with their own RNG stream and
        control numbers, leaving every pre-existing row byte-identical."""
        saved = self.rng
        self.rng = random.Random(int(self.w.s["seed"]) * 13 + 101)
        n = 0
        for c in getattr(self.w, "reality_blind", []):
            if not self.kept(c["mid"]):
                continue
            m = self.mem[c["mid"]]
            part = "B" if c["type"] == "PB" else "A"
            when = c["thru"] + dt.timedelta(days=self.rng.randint(14, 50))
            dm = self.load_dm(when)
            cid = self.control()
            self.cver.append({"claim_id": c["cid"], "member_id": c["mid"], "version": 0, "cur_clm_uniq_id": cid,
                              "clm_org_cntl_num": cid, "adjustment_type": "0", "load_date": iso(when),
                              "delivery_month": sim.ym_str(dm) if dm <= self.last_dm else "not delivered by the end",
                              "paid_factor": 1.0})
            if dm > self.last_dm:
                continue
            (self.part_a if part == "A" else self.part_b)(c, m, cid, cid, "0", when, 1.0, dm)
            c["_first_cntl"] = cid
            n += 1
        self.rng = saved
        return n

    # ------------------------------------------------------------ FHIR: the HIE's monthly bulk export (NDJSON)
    def fhir_hie(self, seed_offset=31):
        """The health information exchange's monthly FHIR bulk export (US Core style Patient, Encounter and
        Condition resources, one JSON object per line), from its first month (spec/feeds.csv cadence
        'monthly-from-YYYY-MM': the first file backfills the year before). Own random stream, so adding it moves no
        other row. Busters: a resource sent again with the same id and a newer meta.lastUpdated, an inpatient
        encounter first sent in-progress and later finished (B56); a Patient with no plan identifier, only the
        hospital's MRN, name and birth date (B57)."""
        r = random.Random(int(self.w.s["seed"]) + seed_offset)
        w = self.w
        start = sim.parse_ym(self.feeds["FHIR_HIE"]["cadence"].split("-from-")[1])
        back = sim.add_months(start, -12)
        by_cid = {c["cid"]: c for c in w.claims}
        sent_patient = {}
        cls = {"IP": ("IMP", "inpatient encounter"), "ED": ("EMER", "emergency"), "OBS": ("OBSENC", "observation encounter")}
        sys_icd = "http://hl7.org/fhir/sid/icd-10-cm"

        def ts(day, h=12):
            return "%sT%02d:%02d:00-05:00" % (day.isoformat(), h, r.randint(0, 59))

        def patient(m, f, dm):
            mrn = m["mrn"].setdefault(f["fac_id"], "%s%07d" % (f["fac_id"][1:], r.randint(0, 9999999)))
            pid = "pat-%s-%s" % (f["fac_id"][1:], mrn)
            if pid in sent_patient:
                return pid
            ident = [{"system": "urn:oid:2.16.840.1.113883.3.%s" % f["ccn"], "value": mrn,
                      "type": {"coding": [{"code": "MR"}]}}]
            if r.random() < 0.88:
                ident.append({"system": "urn:gearwell:medicaid-id", "value": m["medicaid_id"]})
            else:
                self.plant("B57", "FHIR_HIE", dm, pid, "Patient with no plan identifier: match on MRN, name and "
                           "birth date")
            sent_patient[pid] = dm
            self.put(dm, "FHIR_HIE", {"resourceType": "Patient", "id": pid,
                                      "meta": {"lastUpdated": ts(sim.month_start(dm), 2)},
                                      "identifier": ident,
                                      "name": [{"family": m["last"], "given": [m["first"], m["model"]]}],
                                      "gender": "female" if m["sex"] == "2" else "male",
                                      "birthDate": m["dob"].isoformat(),
                                      "address": [{"state": "OH", "postalCode": m["zip"]}]})
            return pid

        n = 0
        for x in sorted(w.stays, key=lambda x: (x["from"], x.get("stay_id") or "")):
            if x["kind"] not in cls or not self.kept(x["mid"]):
                continue
            dm = sim.ym_of(x["thru"] + dt.timedelta(days=r.randint(0, 9)))
            if dm < back or dm > self.last_dm:
                continue
            dm = max(dm, start)
            m, f = self.mem[x["mid"]], self.fac.get(x["fac"])
            if not f:
                continue
            pid = patient(m, f, dm)
            n += 1
            eid = "enc-%s-%07d" % (f["fac_id"][1:], n + self.id_base // 1000)
            code, display = cls[x["kind"]]
            enc = {"resourceType": "Encounter", "id": eid, "meta": {"lastUpdated": ts(x["thru"], 23)},
                   "status": "finished", "class": {"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode",
                                                   "code": code, "display": display},
                   "subject": {"reference": "Patient/" + pid},
                   "period": {"start": ts(x["from"], 8), "end": ts(x["thru"], 16)},
                   "serviceProvider": {"display": f["name"],
                                       "identifier": {"system": "urn:cms:ccn", "value": self.ccn_on(f, x["from"])}},
                   "hospitalization": {"dischargeDisposition": {"coding": [{"code": x["status"]}]}}}
            if x["kind"] == "IP" and sim.ym_of(x["from"]) < sim.ym_of(x["thru"]) and r.random() < 0.5:
                # first export catches the stay while it is still open
                first = sim.ym_of(x["from"])
                if first >= start:
                    early = dict(enc, status="in-progress", meta={"lastUpdated": ts(sim.month_end(first), 23)},
                                 period={"start": enc["period"]["start"]})
                    self.put(first, "FHIR_HIE", early)
                    self.plant("B56", "FHIR_HIE", dm, eid, "sent in-progress in %s, finished in %s" % (
                        sim.ym_str(first), sim.ym_str(dm)))
            self.put(dm, "FHIR_HIE", enc)
            if r.random() < 0.05 and sim.add_months(dm, 1) <= self.last_dm:
                self.put(sim.add_months(dm, 1), "FHIR_HIE", dict(enc, meta={"lastUpdated": ts(
                    sim.month_start(sim.add_months(dm, 1)), 3)}))
                self.plant("B56", "FHIR_HIE", sim.add_months(dm, 1), eid, "same Encounter sent again, newer lastUpdated")
            c = by_cid.get(x.get("cid"))
            for k, dx in enumerate((c["dx"] if c else [])[:3]):
                d = dx.replace(".", "")
                d = d[:3] + "." + d[3:] if len(d) > 3 else d
                self.put(dm, "FHIR_HIE", {
                    "resourceType": "Condition", "id": "%s-dx%d" % (eid, k + 1),
                    "meta": {"lastUpdated": enc["meta"]["lastUpdated"]},
                    "clinicalStatus": {"coding": [{"code": "active"}]},
                    "category": [{"coding": [{"code": "encounter-diagnosis"}]}],
                    "code": {"coding": [{"system": sys_icd, "code": d}]},
                    "subject": {"reference": "Patient/" + pid}, "encounter": {"reference": "Encounter/" + eid},
                    "recordedDate": x["thru"].isoformat()})
        self.plant("B56", "FHIR_HIE", start, "*", "the first export backfills a year; later exports resend updated "
                   "resources with the same id")

    # ------------------------------------------------------------ story members (spec/stories.csv)
    def story_medicaid(self):
        """Care a story member got before CMS showed their Medicare: the plan paid it as Medicaid primary. Care from
        the (retro) Medicare start is recouped once CMS's files show the entitlement, and the provider rebills
        Medicare (claims() holds those Medicare claims back until then)."""
        r = self.rng
        n = 0
        for c in self.w.claims:
            m = self.mem[c["mid"]]
            mk = m.get("medicare_known")
            if not mk or c["from"] >= sim.month_start(mk):
                continue
            received = c["thru"] + dt.timedelta(days=self.lag_days("M"))
            paid_day = received + dt.timedelta(days=r.randint(5, 21))
            dm = self.load_dm(paid_day)
            f = self.fac.get(c["fac"])
            n += 1
            row = {"claim_id": "MP%09d" % n, "line_no": "1", "original_claim_id": "", "claim_status": "P",
                   "adjustment_type": "0", "denial_reason": "", "medicaid_id": m["medicaid_id"],
                   "billing_npi": f["npi"] if f else self.clin_npi(self.clin.get(c.get("clin"))),
                   "rendering_npi": self.clin_npi(self.clin.get(c.get("clin"))) if f else "",
                   "facility_ccn": self.ccn_on(f, c["from"]) if f else "", "claim_category": "MEDICAL",
                   "crossover_medicare_claim_id": "", "service_from": iso(c["from"]), "service_to": iso(c["thru"]),
                   "procedure_code": c.get("code", ""), "revenue_code": "", "units": "1",
                   "billed_amount": money(c["allowed"] * 1.4), "allowed_amount": money(c["allowed"]),
                   "paid_amount": money(c["paid"]),
                   "dx1": c["dx"][0].replace(".", "") if c["dx"] else "",
                   "dx2": c["dx"][1].replace(".", "") if len(c["dx"]) > 1 else "",
                   "received_date": iso(received), "paid_date": iso(paid_day),
                   "check_number": "EFT%07d" % (sh((c.get("fac"), sim.ym_str(dm))) % 10000000)}
            if dm == (2024, 10):     # the cents month (B40) applies to every Medicaid claim
                for k in ("billed_amount", "allowed_amount", "paid_amount"):
                    row[k] = str(int(round(float(row[k]) * 100)))
            self.put(dm, "MCD_CLAIMS", row)
            if c["from"] >= m["medicare_start"]:
                rdm = max(mk, sim.add_months(dm, 1))
                n += 1
                self.put(rdm, "MCD_CLAIMS", dict(
                    row, claim_id="MP%09d" % n, original_claim_id=row["claim_id"], adjustment_type="1",
                    claim_status="A", paid_amount=money(-c["paid"]), allowed_amount=money(c["allowed"]),
                    billed_amount=money(c["allowed"] * 1.4),
                    denial_reason="RECOUPMENT: MEDICARE PRIMARY (RETRO ENTITLEMENT)",
                    paid_date=iso(sim.month_start(rdm) + dt.timedelta(days=20))))
                self.plant("B55", "MCD_CLAIMS", rdm, row["claim_id"], "paid as primary for %s, recouped %s: Medicare "
                           "was retro to %s" % (iso(c["from"]), sim.ym_str(rdm), iso(m["medicare_start"])))

    def story_pass(self):
        """Render the story members (sim.World.simulate_stories) after everyone else, with their own random stream,
        into the same files, ledger and claim versions. Every other member's rows are already written and do not
        move; summary ledger rows ('*') from this pass are dropped (the main pass wrote them)."""
        story = getattr(self.w, "story", None)
        if not story or not story["members"]:
            return
        wv = copy.copy(self.w)
        for k, v in story.items():
            setattr(wv, k, v)
        sub = Render(wv, self.an, self.hcc, self.out, keep=None, log=lambda *a: None)
        sub.rng = random.Random(int(self.w.s["seed"]) + 29)
        sub.id_base = 900000000
        sub.files, sub.cver, sub.cnum = self.files, self.cver, self.cnum
        sub.bom_dm = getattr(self, "bom_dm", None)
        sub.missing = getattr(self, "missing", set())
        n0 = len(self.ledger)
        sub.ledger = self.ledger
        sub.claims()
        sub.part_d()
        sub.mcd()
        sub.story_medicaid()
        sub.eligibility()
        sub.xref()
        sub.capitation()
        sub.risk_report()
        sub.adt()
        sub.mds_feed()
        sub.fhir_hie(seed_offset=37)
        self.cnum = sub.cnum
        self.ledger[n0:] = [x for x in self.ledger[n0:] if x["key"] != "*"]
        self.story_members = story["members"]

    # ------------------------------------------------------------ write
    def run(self):
        self.choose_quirks()
        self.log("  rendering claims")
        self.claims()
        thru = {c["cid"]: c["thru"] for c in self.w.claims}
        late = sum(1 for v in self.cver if v["version"] == 0 and v["claim_id"] in thru
                   and (D.fromisoformat(v["load_date"]) - thru[v["claim_id"]]).days > 365)
        self.plant("B01", "CCLF", None, "*", "%d claims first arrive more than a year after service; "
                   "answer_key/claim_versions.csv has each one's load date" % late)
        self.part_d()
        self.mcd()
        self.log("  rendering eligibility, capitation, risk")
        self.eligibility()
        self.xref()
        self.capitation()
        self.risk_report()
        self.log("  rendering events, providers, money, care management")
        self.adt()
        self.mds_feed()
        self.providers()
        self.financials()
        self.payments()
        self.care_mgmt()
        self.log("  rendering immunization registry and chart review")
        self.immuniz()
        self.chart_review()
        self.reality_claims()
        self.reality_blind_claims()
        self.fhir_hie()
        self.story_pass()
        self.stay_ledger()
        return self.write()

    def file_name(self, feed, dm, resend=False):
        f = self.feeds[feed]
        run = sim.month_start(sim.add_months(dm, 1)) + dt.timedelta(days=7 if not resend else 12)
        return f["file_pattern"].format(yy="%02d" % (dm[0] % 100), d=run.strftime("%y%m%d"),
                                        t="T%07d" % (abs(sh((feed, dm, resend))) % 10 ** 7) if False else
                                        ("%07d" % (2310000 + (4517 if resend else 0) + dm[1] * 37)),
                                        ym="%04d%02d" % dm)

    def write(self):
        man = []
        for dm in self.dms:
            folder = os.path.join(self.out, "staging", sim.ym_str(dm))
            os.makedirs(folder, exist_ok=True)
            counts = {}
            for feed in self.feeds:
                if (dm, feed) in getattr(self, "missing", set()):
                    continue
                cad = self.feeds[feed]["cadence"]
                if cad.startswith("monthly-from-") and dm < sim.parse_ym(cad.split("-from-")[1]):
                    continue
                if self.feeds[feed]["cadence"] == "quarterly" and dm[1] not in (1, 4, 7, 10):
                    continue
                if self.feeds[feed]["cadence"].startswith("annual-") and dm[1] != int(self.feeds[feed]["cadence"][7:]):
                    continue
                rows = self.files.get((dm, feed), [])
                if feed == "CCLF0":
                    continue
                cols = [c["column"] for c in self.layouts[feed] if not c["from_month"] or sim.parse_ym(
                    c["from_month"]) <= dm]
                name = self.file_name(feed, dm)
                if name.endswith(".ndjson"):
                    data = "".join(json.dumps(x, separators=(",", ":")) + "\n" for x in rows).encode("utf-8")
                else:
                    data = self.csv_bytes(cols, rows, bom=(feed == "FAC_ROSTER" and dm == self.bom_dm))
                self.save(folder, name, data)
                counts[feed] = (name, len(rows))
                man.append({"delivery_month": sim.ym_str(dm), "feed": feed, "file": name, "rows": len(rows),
                            "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
                if feed == "CCLF5" and dm == (2024, 5):
                    name2 = self.file_name(feed, dm, resend=True)
                    self.save(folder, name2, data)
                    man.append({"delivery_month": sim.ym_str(dm), "feed": feed, "file": name2, "rows": len(rows),
                                "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
            cols = [c["column"] for c in self.layouts["CCLF0"]]
            run = iso(sim.month_start(sim.add_months(dm, 1)) + dt.timedelta(days=7))
            rows = [{"file_type": k, "file_name": v[0], "record_count": str(v[1]), "record_length": "",
                     "run_date": run} for k, v in counts.items() if k.startswith("CCLF")]
            name = self.file_name("CCLF0", dm)
            data = self.csv_bytes(cols, rows)
            self.save(folder, name, data)
            man.append({"delivery_month": sim.ym_str(dm), "feed": "CCLF0", "file": name, "rows": len(rows),
                        "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
        return man

    def csv_bytes(self, cols, rows, bom=False):
        buf = io.StringIO()
        wr = csv.DictWriter(buf, cols, extrasaction="ignore", lineterminator="\r\n" if bom else "\n")
        wr.writeheader()
        for i, row in enumerate(rows):
            wr.writerow(row)
            if bom and i == len(rows) // 2:
                buf.write(",".join(cols) + "\r\n")
        data = buf.getvalue().encode("utf-8")
        return (b"\xef\xbb\xbf" + data) if bom else data

    def save(self, folder, name, data):
        with open(os.path.join(folder, name), "wb") as f:
            f.write(data)
