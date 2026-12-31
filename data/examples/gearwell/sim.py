# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Gearwell Integrated Care (invented): simulate the true history of the plan from the rows in spec/.

Everything that happens is decided here, once, as truth: who is enrolled each month, what care they get, every claim
in its final form. render.py turns the truth into the monthly staging files (with lags, adjustments, retro changes
and the planted algorithm busters); score.py computes the analytic and risk tables from the truth. The code only
interprets the rows: change a row, rerun, and the history changes."""
import calendar
import csv
import datetime as dt
import math
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = os.path.join(HERE, "spec")
D = dt.date


def rows(name):
    with open(os.path.join(SPEC, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def settings():
    return {r["name"]: r["value"] for r in rows("settings.csv")}


def month_start(ym):
    y, m = ym
    return D(y, m, 1)


def month_end(ym):
    y, m = ym
    return D(y, m, calendar.monthrange(y, m)[1])


def add_months(ym, k):
    y, m = ym
    n = y * 12 + (m - 1) + k
    return (n // 12, n % 12 + 1)


def ym_of(d):
    return (d.year, d.month)


def ym_str(ym):
    return "%04d-%02d" % ym


def parse_ym(s):
    y, m = s.split("-")
    return (int(y), int(m))


def months_between(a, b):
    return (b[0] - a[0]) * 12 + (b[1] - a[1])


# ---------------------------------------------------------------- identifiers
MBI_ALPHA = "ACDEFGHJKMNPQRTUVWXY"   # CMS MBI letters (no S L O I B Z)
MBI_ALNUM = MBI_ALPHA + "0123456789"


def make_mbi(rng):
    p = [rng.choice("123456789"), rng.choice(MBI_ALPHA), rng.choice(MBI_ALNUM), rng.choice("0123456789"),
         rng.choice(MBI_ALPHA), rng.choice(MBI_ALNUM), rng.choice("0123456789"), rng.choice(MBI_ALPHA),
         rng.choice(MBI_ALPHA), rng.choice("0123456789"), rng.choice("0123456789")]
    return "".join(p)


def npi_check_digit(nine):
    s = "80840" + nine
    tot = 0
    for i, ch in enumerate(reversed(s)):
        v = int(ch)
        if i % 2 == 0:
            v *= 2
            if v > 9:
                v -= 9
        tot += v
    return str((10 - tot % 10) % 10)


def make_npi(rng, kind_digit):
    nine = kind_digit + "".join(rng.choice("0123456789") for _ in range(8))
    return nine + npi_check_digit(nine)


def npi_valid(npi):
    return len(npi) == 10 and npi.isdigit() and npi_check_digit(npi[:9]) == npi[9]


def poisson(rng, lam):
    if lam <= 0:
        return 0
    if lam > 30:
        return max(0, int(round(rng.gauss(lam, math.sqrt(lam)))))
    L, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= L:
            return k
        k += 1


def lognorm_days(rng, mean, sd_log=0.55, lo=1, hi=None):
    mu = math.log(max(mean, 0.5)) - sd_log * sd_log / 2
    v = int(round(math.exp(rng.gauss(mu, sd_log))))
    v = max(lo, v)
    return min(v, hi) if hi else v


def wchoice(rng, items, weights):
    t = sum(weights)
    x = rng.random() * t
    for it, w in zip(items, weights):
        x -= w
        if x <= 0:
            return it
    return items[-1]


# ---------------------------------------------------------------- the world
class World:
    def __init__(self, active_target=None, seed=None):
        s = settings()
        self.s = s
        self.rng = random.Random(int(seed if seed is not None else s["seed"]))
        self.active_target = int(active_target or s["active_target"])
        self.first = parse_ym(s["first_month"])
        self.last = parse_ym(s["last_month"])
        self.n_months = months_between(self.first, self.last) + 1
        self.months = [add_months(self.first, k) for k in range(self.n_months)]
        self.segments = {r["segment"]: r for r in rows("segments.csv")}
        self.conds = rows("conditions.csv")
        self.cond_by = {c["cond"]: c for c in self.conds}
        self.acute = rows("acute.csv")
        self.ed_reasons = rows("ed_reasons.csv")
        self.fac_kinds = rows("facility_kinds.csv")
        self.names = {}
        for r in rows("names.csv"):
            self.names.setdefault(r["slot"], []).append(r["word"])
        self.specs = rows("specialties.csv")
        self.services = {r["service"]: r for r in rows("services.csv")}
        self.drugs = {r["rx_class"]: r for r in rows("drugs.csv")}
        self.counties = rows("counties.csv")
        self.cost_sharing = {int(r["year"]): r for r in rows("cost_sharing.csv")}
        self.rate_cells = {r["segment"]: r for r in rows("rate_cells.csv")}
        self.members = []
        self.facilities = []
        self.clinicians = []
        self.claims = []        # institutional + professional + DME claims (dicts)
        self.rx = []            # Part D fills (dicts, small)
        self.mcd = []           # Medicaid-paid claims (LTSS, NF custodial, crossovers, transport)
        self.adt = []
        self.mds = []
        self.stays = []         # true episodes (the answer key for stitching)
        self.events = []        # notable truth events (deaths, id changes, status changes)
        # measure care that never reaches a claim (B47 registry-only flu shots, B48 chart-only screenings). It draws
        # from its own random stream so adding it leaves every other value as it was.
        self.mrng = random.Random(int(seed if seed is not None else s["seed"]) * 7 + 2)
        self.imm = []           # flu shots outside claims: {"mid", "day", "site"}
        self.chart = []         # screenings written in the chart but not billed: {"mid", "day", "what"}
        self.tele_new = D.fromisoformat(s["tele_new_code_from"])
        self.seq = 0

    def next_id(self, prefix):
        self.seq += 1
        return "%s%09d" % (prefix, self.seq)

    # ------------------------------------------------------------ providers
    def build_providers(self):
        rng = self.rng
        used_names = set()
        n = 0
        for k in self.fac_kinds:
            lo, hi = int(k["ccn_lo"]), int(k["ccn_hi"])
            pats = k["name_pattern"].split("|")
            ccns = rng.sample(range(lo, hi + 1), int(k["count"])) if hi else [None] * int(k["count"])
            for ccn in ccns:
                for _ in range(50):
                    name = rng.choice(pats).format(place=rng.choice(self.names["place"]),
                                                   saint=rng.choice(self.names["saint"]),
                                                   gentle=rng.choice(self.names["gentle"]))
                    if name not in used_names:
                        break
                used_names.add(name)
                n += 1
                cty = wchoice(rng, self.counties, [float(c["share"]) for c in self.counties])
                beds_lo, beds_hi = int(k["beds_lo"]), int(k["beds_hi"])
                f = {"fac_id": "F%04d" % n, "kind": k["kind"], "name": name, "ccn": "36%04d" % ccn if ccn is not None else "",
                     "npi": make_npi(rng, "1"), "tin": "%02d-%07d" % (rng.randint(10, 99), rng.randint(0, 9999999)),
                     "county": cty["fips"], "zip": cty["zip3"] + "%02d" % rng.randint(1, 99),
                     "beds": rng.randint(beds_lo, beds_hi) if beds_hi else 0,
                     "ownership": wchoice(rng, ["For profit", "Nonprofit", "Government"], [0.62, 0.30, 0.08]),
                     "in_network": rng.random() < float(k["in_network"]), "bill_type": k["bill_type"],
                     "stars": rng.choice([1, 2, 2, 3, 3, 3, 4, 4, 5]) if k["kind"] == "SNF" else "",
                     "open_from": self.first, "chow": None}
                self.facilities.append(f)
        # out-of-area hospital that never appears on the roster (buster B41)
        self.facilities.append({"fac_id": "F9901", "kind": "HOSP", "name": "Faraway Lakes Repair Hospital",
                                "ccn": "520123", "npi": make_npi(rng, "1"), "tin": "39-1234567", "county": "55079",
                                "zip": "53201", "beds": 300, "ownership": "Nonprofit", "in_network": False,
                                "bill_type": "111", "stars": "", "open_from": self.first, "chow": None,
                                "off_roster": True})
        # change of ownership for two SNFs and one hospital (buster B28): new CCN from a month on, same NPI
        for f in rng.sample([f for f in self.facilities if f["kind"] == "SNF"], 2) + \
                rng.sample([f for f in self.facilities if f["kind"] == "HOSP"], 1):
            k = rng.randint(14, self.n_months - 10)
            f["chow"] = {"month": self.months[k], "new_ccn": f["ccn"][:2] + "%04d" % (int(f["ccn"][2:]) + 1 if
                                                                                        f["kind"] == "HOSP" else
                                                                                        int(f["ccn"][2:]) + 500),
                         "new_name": f["name"].replace("Center", "Centre").replace("Hospital", "Hospital (new owner)")}
        self.fac_by_kind = {}
        for f in self.facilities:
            if not f.get("off_roster"):
                self.fac_by_kind.setdefault(f["kind"], []).append(f)
        # clinicians
        for sp in self.specs:
            for _ in range(int(sp["count"])):
                n += 1
                fn, ln = rng.choice(self.names["first"]), rng.choice(self.names["last"])
                c = {"clin_id": "C%05d" % n, "npi": make_npi(rng, "1"), "first": fn, "last": ln,
                     "cred": {"50": "NP", "97": "PA", "65": "PT"}.get(sp["spec_code"], rng.choice(["MD", "DO", "MD"])),
                     "spec_code": sp["spec_code"], "spec": sp["label"], "taxonomy": sp["taxonomy"],
                     "role": sp["role"], "visit_weight": float(sp["visit_weight"]),
                     "group": None, "start": self.months[rng.randint(0, 6) if rng.random() < 0.8 else
                                                         rng.randint(0, self.n_months - 6)],
                     "end": None}
                if rng.random() < 0.12:
                    # Keep the seeded draw and valid spans stable. An early exit
                    # becomes a one-month contract, inclusive of the start month.
                    end = self.months[rng.randint(12, self.n_months - 1)]
                    c["end"] = max(c["start"], end)
                self.clinicians.append(c)
        clinics = self.fac_by_kind["CLINIC"]
        for c in self.clinicians:
            c["group"] = rng.choice(clinics)["fac_id"]
        # buster B29: a few NPIs that fail the check digit, and one NPI under two names
        bad = rng.sample(self.clinicians, max(2, len(self.clinicians) // 100))
        for c in bad:
            c["npi_bad"] = c["npi"][:9] + str((int(c["npi"][9]) + 3) % 10)
        twin = rng.sample(self.clinicians, 2)
        twin[1]["npi_shared_with"] = twin[0]["clin_id"]
        self.clin_by_role = {}
        for c in self.clinicians:
            self.clin_by_role.setdefault(c["role"], []).append(c)
        self.clin_by_spec = {}
        for c in self.clinicians:
            self.clin_by_spec.setdefault(c["spec_code"], []).append(c)

    def active_clins(self, role, ym):
        out = [c for c in self.clin_by_role.get(role, []) if c["start"] <= ym and (c["end"] is None or ym <= c["end"])]
        if role == "pcp" and not out:
            raise ValueError("No active PCP for %s" % ym_str(ym))
        return out or self.clin_by_role.get(role, [])

    # ------------------------------------------------------------ members
    def robot_name(self):
        rng = self.rng
        model = "%s%s-%d" % (rng.choice("ABCDEGHJKMNPRTVXZ"), rng.choice("ABCDEGHJKMNPRTVXZ0123456789"),
                             rng.randint(1, 999))
        return rng.choice(self.names["first"]), model, rng.choice(self.names["last"])

    def new_member(self, ym, initial, seg=None):
        rng = self.rng
        seg = seg or wchoice(rng, list(self.segments), [float(v["share"]) for v in self.segments.values()])
        sg = self.segments[seg]
        lo, hi = int(sg["age_lo"]), int(sg["age_hi"])
        if lo >= 60:
            age = min(hi, lo + int(rng.expovariate(1 / 11.0)))
        else:
            age = rng.randint(lo, hi)
        start = month_start(ym)
        yob = start.year - age
        if rng.random() < 0.004:      # leap-day birthdays (buster B34)
            yob = yob - (yob % 4)
            dob = D(yob if yob % 100 else yob - 4, 2, 29)
        else:
            dob = D(yob, rng.randint(1, 12), rng.randint(1, 28))
        first, model, last = self.robot_name()
        cty = wchoice(rng, self.counties, [float(c["share"]) for c in self.counties])
        z = rng.gauss(0, 1)
        conds = {}
        for c in self.conds:
            p = float(c[seg]) * math.exp(0.45 * z - 0.1)
            if rng.random() < min(0.97, p):
                conds[c["cond"]] = ym if not initial else self.first
        if "ESRD" in conds:
            conds.pop("CKD", None)
        m = {"mid": "GW%06d" % (len(self.members) + 1), "mbi": make_mbi(rng),
             "medicaid_id": "%012d" % rng.randint(10 ** 10, 10 ** 12 - 1),
             "first": first, "model": model, "last": last, "dob": dob,
             "sex": "2" if rng.random() < (0.62 if seg != "DIS_COMM" else 0.48) else "1",
             "race": wchoice(rng, ["1", "2", "5", "4", "3", "6", "0"], [0.62, 0.24, 0.06, 0.03, 0.02, 0.01, 0.02]),
             "county": cty["fips"], "zip": cty["zip3"] + "%02d" % rng.randint(1, 99),
             "seg": seg, "orec": sg["orec"], "dual": sg["dual_code"], "dual0": sg["dual_code"], "conds": conds, "frail": z,
             "spans": [[ym, None]], "death": None, "death_reported": None, "hospice_from": None,
             "home_hosp": rng.choice(self.fac_by_kind["HOSP"]), "home_snf": rng.choice(self.fac_by_kind["SNF"]),
             "nf": rng.choice(self.fac_by_kind["SNF"]) if seg == "LTC_NF" else None,
             "pcp": rng.choice(self.active_clins("pcp", ym)), "status_changes": [], "mbi_change": None,
             "dual_changes": [], "busy_until": start - dt.timedelta(days=1), "last_dc": None,
             "nf_since": start - dt.timedelta(days=rng.randint(30, 900)) if seg == "LTC_NF" else None,
             "medicare_start": D(max(dob.year + 65, 2000), dob.month, 1) if sg["orec"] == "0" else
             D(rng.randint(2006, start.year), rng.randint(1, 12), 1), "new_member": not initial}
        if m["medicare_start"] > start:
            m["medicare_start"] = D(start.year, start.month, 1)
        m["pcp_changes"] = []
        m["mrn"] = {}
        self.members.append(m)
        return m

    def risk(self, m, field):
        r = float(self.segments[m["seg"]][{"ip_rr": "ip_mult", "ed_rr": "ed_mult", "snf_rr": "snf_mult",
                                            "death_rr": "ip_mult"}[field]]) if field != "death_rr" else 1.0
        for c in m["conds"]:
            r *= float(self.cond_by[c][field])
        return r

    def calibrate(self):
        """Mean risk per segment, so segment rates in segments.csv stay the population averages."""
        self.norm = {}
        for f in ("ip_rr", "ed_rr", "snf_rr", "death_rr"):
            for seg in self.segments:
                ms = [m for m in self.members if m["seg"] == seg]
                raw = [1.0] + [math.prod(float(self.cond_by[c][f]) for c in m["conds"]) for m in ms]
                self.norm[(f, seg)] = sum(raw) / len(raw)

    def rr(self, m, f):
        return math.prod(float(self.cond_by[c][f]) for c in m["conds"]) / self.norm[(f, m["seg"])]

    def active(self, m, ym):
        for a, b in m["spans"]:
            if a <= ym and (b is None or ym <= b):
                return True
        return False

    # ------------------------------------------------------------ claims helpers
    def claim(self, m, ctype, fac, frm, thru, dx, **kw):
        c = {"cid": self.next_id("C"), "mid": m["mid"], "type": ctype, "fac": fac["fac_id"] if fac else None,
             "from": frm, "thru": thru, "dx": dx, "lines": [], "paid": 0.0, "allowed": 0.0}
        c.update(kw)
        self.claims.append(c)
        return c

    def prof(self, m, clin, svc, day, dx, units=1, fac=None, ra=True, place=None):
        if svc == "TELE" and day >= self.tele_new:
            svc = "TELE2"       # B46: telehealth gets its own code mid-year
        s = self.services[svc]
        amt = round(float(s["allowed"]) * units * self.rng.uniform(0.92, 1.08), 2)
        if fac is None and svc.startswith("AMB"):
            fac = self.supplier(m, "AMB")
        elif fac is None and svc in ("O2", "BED", "CHAIR", "MATT"):
            fac = self.supplier(m, "DMESUP")
        c = self.claim(m, "PB" if svc not in ("O2", "BED", "CHAIR", "MATT") else "DME", None, day, day, dx,
                       clin=clin["clin_id"] if clin else None, svc=svc, code=s["code"],
                       pos=place or s["pos"], units=units, ra=ra, fac_ref=fac["fac_id"] if fac else None)
        c["allowed"] = amt
        c["paid"] = round(amt * 0.8, 2)
        return c

    def supplier(self, m, kind):
        key = "sup_" + kind
        if key not in m:
            m[key] = self.rng.choice(self.fac_by_kind[kind])
        return m[key]

    def chronic_dx(self, m, k=4):
        out = []
        for c in m["conds"]:
            codes = self.cond_by[c]["icd10"].split("|")
            out.append(self.ms_code(m, c, codes))
        self.rng.shuffle(out)
        return out[:k] or ["R5381"]

    def ms_code(self, m, cond, codes):
        """Stable code per member and condition; MS moves to the new G35 codes on 2025-10-01 (buster B18)."""
        key = "code_" + cond
        if key not in m:
            m[key] = self.rng.choice(codes)
        return m[key]

    def dx_for_date(self, codes, day):
        out = []
        for c in codes:
            if c == "G35" and day >= D(2025, 10, 1):
                c = "G35A" if self.rng.random() < 0.9 else "G35"   # most coders switch; some keep the retired code
            elif c in ("G35A", "G35D") and day < D(2025, 10, 1):
                c = "G35"
            out.append(c)
        return out

    # ------------------------------------------------------------ care pathways
    def ip_admission(self, m, day, depth=0, reason=None, die=False, from_snf=None):
        rng = self.rng
        hosp = m["home_hosp"] if rng.random() < 0.72 else rng.choice(self.fac_by_kind["HOSP"])
        if rng.random() < 0.015:
            hosp = [f for f in self.facilities if f.get("off_roster")][0]
        if reason is None:
            w = [float(a["share"]) * (1.0 if not a["cond"] or a["cond"] in m["conds"] else 0.15) for a in self.acute]
            reason = wchoice(rng, self.acute, w)
        mcc = rng.random() < float(reason["mcc_prob"])
        los = lognorm_days(rng, float(reason["los_mean"]) * (1.25 if mcc else 1.0), hi=60)
        if reason["reason"] == "PSYCH":
            hosp = rng.choice(self.fac_by_kind["PSY"]) if rng.random() < 0.6 else hosp
        via_ed = rng.random() < float(reason["via_ed"])
        stay_id = self.next_id("S")
        pdx = rng.choice(reason["dx"].split("|"))
        dx = self.dx_for_date([pdx] + self.chronic_dx(m, 6), day)
        if day.year >= 2022 and rng.random() < 0.004:   # odd code formats (buster B17) are applied at render
            pass
        admit = day
        ed_elsewhere = via_ed and rng.random() < 0.05 and hosp["kind"] == "HOSP"
        if ed_elsewhere:      # ED at one hospital, admitted at another the same day (B06)
            other = rng.choice([h for h in self.fac_by_kind["HOSP"] if h is not hosp])
            self.ed_visit(m, day, reason_dx=pdx, fac=other, then_transfer=True, stay_id=stay_id)
        transfer = depth == 0 and hosp["kind"] == "HOSP" and rng.random() < 0.04 and los >= 2
        parts = []
        if transfer:
            k = rng.randint(1, max(1, los - 1))
            dest = rng.choice([h for h in self.fac_by_kind["HOSP"] if h is not hosp])
            parts = [(hosp, admit, admit + dt.timedelta(days=k), "02"),
                     (dest, admit + dt.timedelta(days=k), admit + dt.timedelta(days=los + rng.randint(0, 3)), None)]
        else:
            parts = [(hosp, admit, admit + dt.timedelta(days=los), None)]
        dc_day = parts[-1][2]
        # where next
        if die:
            status = "20"
        elif m.get("death") and m["death"] <= dc_day:
            status = "20"
            dc_day = m["death"]
            parts[-1] = (parts[-1][0], parts[-1][1], dc_day, None)
        elif m.get("hospice_from") and m["hospice_from"] <= dc_day + dt.timedelta(days=3):
            status = "51"
        else:
            snf_p = float(reason["snf_after"]) * float(self.segments[m["seg"]]["snf_mult"]) * self.rr(m, "snf_rr")
            if m["seg"] == "LTC_NF":
                snf_p = 0.55
            x = rng.random()
            if los >= 3 and x < min(0.9, snf_p):
                status = "03"
            elif x < min(0.9, snf_p) + 0.015:
                status = "62"
            elif x < min(0.9, snf_p) + 0.025:
                status = "63"
            elif m["seg"] == "LTC_NF":
                status = "04"
            elif x < min(0.9, snf_p) + 0.30:
                status = "06"
            elif x < min(0.9, snf_p) + 0.32:
                status = "07"
            else:
                status = "01"
            if los < 3 and rng.random() < 0.04 and status == "01":
                status = "03"     # SNF without a 3-day stay (waiver, buster B09)
        for i, (h, a, b, st) in enumerate(parts):
            st = st or status
            weight = float(reason["drg_mcc_weight" if mcc else "drg_weight"])
            drg = reason["drg_mcc" if mcc else "drg"]
            if reason["reason"] == "PSYCH" and h["kind"] == "PSY":
                drg = "885"
            days = max(1, (b - a).days)
            amt = round(weight * float(self.s["medicare_ip_base_rate"]) * rng.uniform(0.9, 1.15)
                        * (0.6 if st == "02" else 1.0), 2)
            c = self.claim(m, "IP", h, a, b, dx if i == 0 else self.dx_for_date([pdx] + self.chronic_dx(m, 5), a),
                           drg=drg, status=st, admit_type="1" if via_ed else "3",
                           admit_src="1" if (via_ed and not from_snf) else ("5" if from_snf else ("4" if i else "1")),
                           stay_id=stay_id, bill_type=h["bill_type"][:2] + "1", reason=reason["reason"],
                           pqi=reason["pqi"], icu=rng.random() < float(reason["icu"]), days=days,
                           via_ed=via_ed and i == 0 and not ed_elsewhere)
            c["allowed"] = amt
            c["paid"] = amt
            c["lines"] = self.ip_lines(c)
            ded = self.part_a_deductible(m, a)
            if ded:
                c["paid"] = round(max(0.0, amt - ded), 2)
                self.crossover(m, c, ded, "Part A deductible")
            self.stays.append({"stay_id": stay_id, "mid": m["mid"], "kind": "IP", "fac": h["fac_id"], "from": a,
                               "thru": b, "status": st, "part": i + 1, "parts": len(parts), "cid": c["cid"],
                               "reason": reason["reason"], "via_ed": via_ed, "pqi": reason["pqi"]})
            self.adt_stay(m, h, a, b, st, via_ed and i == 0, transfer_in=i > 0)
            # hospitalist visits each day, a consult sometimes
            hosp_doc = rng.choice(self.active_clins("hospital", ym_of(a)))
            self.prof(m, hosp_doc, "HOSPADM", a, dx[:4], fac=h)
            for k in range(1, days):
                if rng.random() < 0.85:
                    self.prof(m, hosp_doc, "HOSPDAY", a + dt.timedelta(days=k), dx[:3], fac=h)
            if rng.random() < 0.35:
                spec = rng.choice(self.active_clins("specialist", ym_of(a)))
                self.prof(m, spec, "HOSPDAY", a + dt.timedelta(days=min(1, days - 1)), dx[:2], fac=h)
            if i == 0 and via_ed and not ed_elsewhere:
                self.prof(m, rng.choice(self.active_clins("ed", ym_of(a))), "EDDOC", a, dx[:3], fac=h)
                if rng.random() < (0.9 if m["seg"] == "LTC_NF" else 0.6):
                    self.ambulance(m, a, dx[:1])
            if i > 0:
                self.ambulance(m, a, dx[:1], transfer=True)
        m["busy_until"] = dc_day
        m["last_dc"] = dc_day
        # after the hospital
        if status == "03":
            snf = m["nf"] if m["seg"] == "LTC_NF" else (m["home_snf"] if rng.random() < 0.6 else
                                                        rng.choice(self.fac_by_kind["SNF"]))
            self.snf_stay(m, snf, dc_day, depth, qualifying=(dc_day - admit).days >= 3)
        elif status == "62":
            self.post_acute_ip(m, "IRF", dc_day)
        elif status == "63":
            self.post_acute_ip(m, "LTCH", dc_day)
        elif status == "06":
            self.home_health(m, dc_day)
        elif status == "51" and not m.get("hospice_from"):
            m["hospice_from"] = dc_day
        return dc_day

    def ip_lines(self, c):
        rng = self.rng
        lines = []
        days = c["days"]
        if c.get("via_ed"):
            lines.append(("0450", c["from"], 1, round(c["allowed"] * 0.06, 2)))
        icu = min(days, rng.randint(1, 3)) if c.get("icu") else 0
        room_amount = round(c["allowed"] * 0.35, 2)
        if icu:
            amount = round(c["allowed"] * 0.25, 2)
            if icu == days:
                # Keep both rounded payment shares on the only bed line.
                amount = round(amount + room_amount, 2)
            lines.append(("0200", c["from"], icu, amount))
        if days > icu:
            room = "0114" if c.get("reason") == "PSYCH" else "0120"
            lines.append((room, c["from"], days - icu, room_amount))
        lines.append(("0250", c["from"], 1, round(c["allowed"] * 0.12, 2)))
        lines.append(("0300", c["from"], 1, round(c["allowed"] * 0.08, 2)))
        if rng.random() < 0.5:
            lines.append(("0320", c["from"], 1, round(c["allowed"] * 0.05, 2)))
        if rng.random() < 0.6:
            lines.append(("0420", c["from"] + dt.timedelta(days=min(1, days)), 1, round(c["allowed"] * 0.03, 2)))
        return lines

    def cs(self, year):
        return self.cost_sharing[min(max(year, min(self.cost_sharing)), max(self.cost_sharing))]

    def part_a_deductible(self, m, day):
        """One Part A deductible per benefit period; approximated as the first admission after 60 days out."""
        last = m.get("last_benefit_period")
        if last is None or (day - last).days > 60:
            m["last_benefit_period"] = day
            return float(self.cs(day.year)["part_a_deductible"])
        m["last_benefit_period"] = day
        return 0.0

    def crossover(self, m, c, amount, why):
        rec = {"mcid": self.next_id("M"), "mid": m["mid"], "kind": "CROSSOVER", "from": c["from"], "thru": c["thru"],
               "fac": c.get("fac"), "clin": c.get("clin"), "code": "", "rev": "", "units": 1,
               "allowed": round(amount, 2), "paid": round(amount, 2), "medicare_cid": c["cid"], "why": why,
               "dx": c["dx"][:2]}
        self.mcd.append(rec)
        return rec

    def snf_stay(self, m, snf, day, depth, qualifying=True):
        rng = self.rng
        los = lognorm_days(rng, 26 if m["seg"] != "LTC_NF" else 22, sd_log=0.6, hi=100)
        end = day + dt.timedelta(days=los)
        readmit = rng.random() < 0.17 * self.rr(m, "ip_rr") ** 0.5 and depth < 3
        if readmit:
            end = day + dt.timedelta(days=rng.randint(2, max(2, min(los, 28))))
        if m.get("death") and m["death"] <= end:
            end = m["death"]
        if m.get("hospice_from") and m["hospice_from"] <= end:
            end = max(day + dt.timedelta(days=1), m["hospice_from"])
        stay_id = self.next_id("S")
        # interim bills: one claim per calendar month (frequency 2, 3, 4; or 1 if it fits in one month)
        segs = []
        a = day
        while a < end:
            me = month_end(ym_of(a))
            b = min(end, me + dt.timedelta(days=1)) if end > me else end
            segs.append((a, min(b, end)))
            a = me + dt.timedelta(days=1)
        if not segs:
            segs = [(day, end)]
        dx = self.dx_for_date(self.chronic_dx(m, 6), day)
        status = "20" if (m.get("death") and m["death"] == end) else ("02" if readmit else (
            "04" if m["seg"] == "LTC_NF" else rng.choice(["01", "06", "06", "01"])))
        day_n = 0
        for i, (a, b) in enumerate(segs):
            freq = "1" if len(segs) == 1 else ("2" if i == 0 else ("4" if i == len(segs) - 1 else "3"))
            days = max(1, (b - a).days + (1 if i < len(segs) - 1 else 0))
            amt = round(days * float(self.s["snf_per_diem"]) * rng.uniform(0.85, 1.25), 2)
            coins_days = max(0, min(day_n + days, 100) - max(day_n, 20))
            coins = coins_days * float(self.cs(a.year)["snf_coinsurance_day"])
            c = self.claim(m, "SNF", snf, a, b, dx, status=status if freq in ("1", "4") else "30", freq=freq,
                           stay_id=stay_id, bill_type="21" + freq, admit_dt=day, days=days,
                           qualifying=qualifying, hipps=rng.choice(["NAAA1", "NBCD1", "NCDE1", "NDEF1", "NEFG1"]))
            c["allowed"] = amt
            c["paid"] = round(max(0.0, amt - coins), 2)
            c["lines"] = [("0022", a, days, round(amt, 2)), ("0120", a, days, 0.0)]
            if coins:
                self.crossover(m, c, coins, "SNF coinsurance days 21-100")
            day_n += days
        self.stays.append({"stay_id": stay_id, "mid": m["mid"], "kind": "SNF", "fac": snf["fac_id"], "from": day,
                           "thru": end, "status": status, "part": 1, "parts": len(segs), "cid": "",
                           "reason": "post-acute" if qualifying else "post-acute (no 3-day stay)", "via_ed": False,
                           "pqi": ""})
        self.mds_stay(m, snf, day, end, status)
        if rng.random() < 0.7:
            self.adt_stay(m, snf, day, end, status, False, snf=True)
        doc = rng.choice(self.active_clins("pcp", ym_of(day)))
        k = day + dt.timedelta(days=2)
        while k < end:
            self.prof(m, doc, "SNFVISIT", k, dx[:3], fac=snf)
            k += dt.timedelta(days=rng.randint(6, 10))
        m["busy_until"] = end
        if readmit and not (m.get("death") and m["death"] <= end):
            self.ip_admission(m, end, depth + 1, from_snf=snf)
        elif status in ("06",):
            self.home_health(m, end)

    def post_acute_ip(self, m, kind, day):
        rng = self.rng
        fac = rng.choice(self.fac_by_kind[kind])
        los = lognorm_days(rng, 13 if kind == "IRF" else 26, hi=60)
        end = day + dt.timedelta(days=los)
        if m.get("death") and m["death"] <= end:
            end = m["death"]
        stay_id = self.next_id("S")
        dx = self.dx_for_date(self.chronic_dx(m, 5), day)
        amt = round((19000 if kind == "IRF" else 42000) * rng.uniform(0.7, 1.4), 2)
        c = self.claim(m, "IP", fac, day, end, dx, drg="945" if kind == "IRF" else "207", status="06",
                       admit_type="3", admit_src="4", stay_id=stay_id, bill_type="111", reason=kind, pqi="",
                       icu=False, days=max(1, (end - day).days), via_ed=False)
        c["allowed"] = amt
        c["paid"] = amt
        c["lines"] = [("0128" if kind == "IRF" else "0120", day, c["days"], amt)]
        self.stays.append({"stay_id": stay_id, "mid": m["mid"], "kind": kind, "fac": fac["fac_id"], "from": day,
                           "thru": end, "status": "06", "part": 1, "parts": 1, "cid": c["cid"], "reason": kind,
                           "via_ed": False, "pqi": ""})
        m["busy_until"] = end
        self.home_health(m, end)

    def home_health(self, m, day):
        rng = self.rng
        hha = rng.choice(self.fac_by_kind["HHA"])
        periods = 1 if rng.random() < 0.6 else 2
        a = day + dt.timedelta(days=rng.randint(1, 4))
        for _ in range(periods):
            b = a + dt.timedelta(days=29)
            if m.get("death") and m["death"] <= b:
                b = m["death"]
            amt = round(2050 * rng.uniform(0.7, 1.4), 2)
            dx = self.dx_for_date(self.chronic_dx(m, 4), a)
            c = self.claim(m, "HH", hha, a, b, dx, bill_type="329", status="01", hipps="1" +
                           rng.choice("ABCDEFG") + rng.choice("ABC") + rng.choice("123") + "1")
            nv = rng.randint(4, 12)
            c["lines"] = [("0023", a, 1, amt)] + [("0551" if k % 2 else "0421", a + dt.timedelta(days=2 + k * 2),
                                                  1, 0.0) for k in range(nv)]
            c["allowed"] = amt
            c["paid"] = amt
            if rng.random() < 0.4:
                self.prof(m, m["pcp"], "HHCERT", a, dx[:2])
            a = b + dt.timedelta(days=1)

    def ed_visit(self, m, day, reason_dx=None, fac=None, then_transfer=False, stay_id=None):
        rng = self.rng
        fac = fac or (m["home_hosp"] if rng.random() < 0.7 else rng.choice(self.fac_by_kind["HOSP"]))
        if reason_dx:
            dx = [reason_dx]
            r = None
        else:
            r = wchoice(rng, self.ed_reasons, [float(x["share"]) for x in self.ed_reasons])
            dx = [rng.choice(r["dx"].split("|"))]
        dx = self.dx_for_date(dx + self.chronic_dx(m, 3), day)
        obs = (not then_transfer) and rng.random() < 0.10
        end = day + dt.timedelta(days=1 if obs and rng.random() < 0.6 else 0)
        amt = round((1150 if not obs else 2900) * rng.uniform(0.6, 1.6), 2)
        c = self.claim(m, "OP", fac, day, end, dx, bill_type="131", status="02" if then_transfer else "01",
                       ed=True, obs=obs, stay_id=stay_id, ed_reason=r["reason"] if r else "ADMITTED_ELSEWHERE")
        c["lines"] = [("0450", day, 1, round(amt * 0.6, 2)), ("0300", day, 1, round(amt * 0.15, 2)),
                      ("0250", day, 1, round(amt * 0.1, 2))]
        if obs:
            c["lines"].append(("0762", day, rng.randint(18, 40), round(amt * 0.5, 2)))
        if rng.random() < 0.4:
            c["lines"].append(("0320", day, 1, round(amt * 0.15, 2)))
        c["allowed"] = amt
        c["paid"] = round(amt * 0.8, 2)
        self.prof(m, rng.choice(self.active_clins("ed", ym_of(day))), "EDDOC", day, dx[:3], fac=fac)
        if rng.random() < (0.85 if m["seg"] == "LTC_NF" else 0.45):
            self.ambulance(m, day, dx[:1])
        self.adt.append({"mid": m["mid"], "fac": fac["fac_id"], "event": "A04", "ts": dt.datetime(
            day.year, day.month, day.day, rng.randint(0, 23), rng.randint(0, 59)), "cls": "E", "dx": dx[0]})
        if not then_transfer:
            self.adt.append({"mid": m["mid"], "fac": fac["fac_id"], "event": "A03", "ts": dt.datetime(
                end.year, end.month, end.day, rng.randint(0, 23), rng.randint(0, 59)), "cls": "E", "dx": dx[0]})
            self.stays.append({"stay_id": self.next_id("S"), "mid": m["mid"], "kind": "OBS" if obs else "ED",
                               "fac": fac["fac_id"], "from": day, "thru": end, "status": "01", "part": 1,
                               "parts": 1, "cid": c["cid"], "reason": r["reason"] if r else "", "via_ed": True,
                               "pqi": ""})
        m["busy_until"] = max(m["busy_until"], end)
        return c

    def ambulance(self, m, day, dx, transfer=False):
        rng = self.rng
        miles = rng.randint(2, 22) if not transfer else rng.randint(8, 60)
        self.prof(m, None, "AMB_ALS" if not transfer and rng.random() < 0.7 else "AMB_BLS", day, dx, ra=False)
        self.prof(m, None, "AMB_MILE", day, dx, units=miles, ra=False)

    def adt_stay(self, m, fac, a, b, status, via_ed, transfer_in=False, snf=False):
        rng = self.rng

        def ts(d):
            return dt.datetime(d.year, d.month, d.day, rng.randint(0, 23), rng.randint(0, 59))
        cls = "S" if snf else "I"
        if via_ed:
            self.adt.append({"mid": m["mid"], "fac": fac["fac_id"], "event": "A04", "ts": ts(a), "cls": "E", "dx": ""})
        self.adt.append({"mid": m["mid"], "fac": fac["fac_id"], "event": "A01" if not transfer_in else "A02",
                         "ts": ts(a), "cls": cls, "dx": ""})
        self.adt.append({"mid": m["mid"], "fac": fac["fac_id"], "event": "A03", "ts": ts(b), "cls": cls,
                         "dx": "", "status": status})

    def mds_stay(self, m, snf, a, b, status):
        rng = self.rng
        base = {"mid": m["mid"], "fac": snf["fac_id"]}
        adl = min(28, max(0, int(rng.gauss(17 + 3 * (m["frail"] > 0), 5))))
        bims = min(15, max(0, int(rng.gauss(6 if "DEM" in m["conds"] else 12, 3))))
        self.mds.append(dict(base, a0310a="99", a0310b="01", a0310f="99", target=min(b, a + dt.timedelta(days=4)),
                             adl=adl, bims=bims, phq=rng.randint(0, 18), falls=int(rng.random() < 0.2),
                             ulcer_stage=rng.choice([0, 0, 0, 0, 2, 3, 4]) if "ULCER" in m["conds"] else 0,
                             wt_loss=int("MALN" in m["conds"] and rng.random() < 0.6)))
        self.mds.append(dict(base, a0310a="99", a0310b="99", a0310f="10" if status != "20" else "12",
                             target=b, adl=max(0, adl - rng.randint(0, 6)), bims=bims, phq=rng.randint(0, 18),
                             falls=int(rng.random() < 0.15), ulcer_stage=0, wt_loss=0))

    # ------------------------------------------------------------ month loop
    def simulate(self, log=print):
        rng = self.rng
        self.build_providers()
        for _ in range(self.active_target):
            self.new_member(self.first, True)
        self.calibrate()
        for k, ym in enumerate(self.months):
            ms, me = month_start(ym), month_end(ym)
            active = [m for m in self.members if self.active(m, ym)]
            # top up to the target (entrants replace exits)
            short = self.active_target - len(active)
            for _ in range(max(0, short + rng.randint(-15, 15))):
                m = self.new_member(ym, False)
                active.append(m)
            for m in active:
                self.member_month(m, ym, ms, me, k)
            if k % 12 == 11:
                log("  simulated %s: %d members so far, %d claims, %d fills" % (
                    ym_str(ym), len(self.members), len(self.claims), len(self.rx)))
        self.finish()

    def member_month(self, m, ym, ms, me, k):
        rng = self.rng
        sg = self.segments[m["seg"]]
        if m["death"]:
            return
        # A10: end months are inclusive. Renew even without a visit or after a gap.
        if m["pcp"]["end"] and m["pcp"]["end"] < ym:
            m["pcp_changes"].append((ym, m["pcp"]))
            m["pcp"] = rng.choice(self.active_clins("pcp", ym))
        # exits: death, disenrollment
        p_death = float(sg["death_month"]) * self.rr(m, "death_rr")
        dies = rng.random() < p_death
        if dies:
            dday = ms + dt.timedelta(days=rng.randint(0, (me - ms).days))
            m["death"] = dday
            if rng.random() < 0.45:
                m["hospice_from"] = max(m["spans"][-1][0] and month_start(m["spans"][-1][0]),
                                        dday - dt.timedelta(days=lognorm_days(rng, 25, sd_log=0.9, hi=180)))
            lag = 0 if rng.random() < 0.55 else rng.choice([1, 1, 2, 2, 3, 4, 6])
            m["death_reported"] = add_months(ym, lag)
            m["spans"][-1][1] = ym
            self.events.append({"mid": m["mid"], "event": "death", "date": dday, "reported": ym_str(add_months(ym, lag))})
            if rng.random() < 0.25 and not m["hospice_from"]:
                self.ip_admission(m, max(ms, dday - dt.timedelta(days=rng.randint(1, 6))), die=True)
            if m["hospice_from"]:
                self.hospice(m)
        elif rng.random() < float(sg["disenroll_month"]):
            m["spans"][-1][1] = ym
            if rng.random() < 0.35 and k < self.n_months - 4:       # comes back later
                back = add_months(ym, rng.randint(2, 8))
                if back <= self.last:
                    m["spans"].append([back, None])
                    if rng.random() < 0.15:     # one-day gap at renewal (B42) recorded as a span quirk
                        m["one_day_gap"] = back
            self.events.append({"mid": m["mid"], "event": "disenroll", "date": me, "reported": ym_str(ym)})
        # status changes: dual status flip (B15), segment move to a nursing facility, MBI change (B11)
        if rng.random() < 0.0035 and m["seg"] != "LTC_NF":
            m["dual_changes"].append((ym, "03" if m["dual"] in ("02", "08") else "02"))
            m["dual"] = m["dual_changes"][-1][1]
        if m["seg"] in ("AGED_HCBS", "AGED_COMM") and rng.random() < 0.004:
            m["status_changes"].append((ym, m["seg"], "LTC_NF"))
            m["seg"] = "LTC_NF"
            m["nf"] = rng.choice(self.fac_by_kind["SNF"])
            m["nf_since"] = ms
        if not m["mbi_change"] and rng.random() < 0.0006:
            m["mbi_change"] = (ym, m["mbi"])
            m["mbi"] = make_mbi(rng)
        # new conditions
        for c in self.conds:
            if c["cond"] not in m["conds"] and rng.random() < float(c[m["seg"]]) / 150:
                m["conds"][c["cond"]] = ym
        post = 1.0
        if m["last_dc"] and (ms - m["last_dc"]).days < 30:
            post = 2.6
        lam_ip = 0.62 / 12 * float(sg["ip_mult"]) * self.rr(m, "ip_rr") * post
        lam_ed = 1.55 / 12 * float(sg["ed_mult"]) * self.rr(m, "ed_rr") * (1.3 if post > 1 else 1.0)
        in_hospice = m["hospice_from"] and m["hospice_from"] <= me
        if in_hospice:
            lam_ip *= 0.15
            lam_ed *= 0.3
        events = [("IP", None) for _ in range(min(2, poisson(rng, lam_ip)))] + \
                 [("ED", None) for _ in range(min(4, poisson(rng, lam_ed)))]
        rng.shuffle(events)
        for kind, _ in events:
            start = max(ms, m["busy_until"] + dt.timedelta(days=1))
            if start > me:
                break
            day = start + dt.timedelta(days=rng.randint(0, max(0, min(20, (me - start).days))))
            if m["death"] and day >= m["death"]:
                break
            if kind == "IP":
                self.ip_admission(m, day)
            else:
                self.ed_visit(m, day)
        self.routine_month(m, ym, ms, me)

    # ------------------------------------------------------------ story members (spec/stories.csv)
    STORY_LISTS = ("members", "claims", "rx", "mcd", "adt", "mds", "stays", "events", "imm", "chart")

    def simulate_stories(self, log=print):
        """Scripted members whose history is rewritten long after the fact (spec/stories.csv), such as a childless
        adult whom SSA later finds disabled. Run after simulate(): each story draws from its own random stream and
        fills its own lists (self.story[...]), so every other member's rows stay exactly as they were. The renderer
        and the answer key add them back in."""
        saved = {k: getattr(self, k) for k in self.STORY_LISTS + ("rng", "mrng", "dropped_in_stays")}
        self.story = {k: [] for k in self.STORY_LISTS}
        for st in rows("stories.csv"):
            r = random.Random(int(self.s["seed"]) * 7 + 23 + int(st["seed"]))
            self.rng = self.mrng = r
            for k in self.STORY_LISTS:
                setattr(self, k, [])
            start = parse_ym(st["enrol_month"])
            m = self.new_member(start, False, seg=st["start_segment"])
            m.update({"mid": st["member_id"], "first": st["first"], "model": st["model"], "last": st["last"],
                      "dob": D.fromisoformat(st["dob"]), "sex": st["sex"], "county": st["county_fips"],
                      "medicaid_id": st["medicaid_id"], "orec": "1", "dual": "00", "dual0": "00",
                      "medicare_start": D.fromisoformat(st["medicare_start"]), "new_member": True,
                      "conds": {c: start for c in st["conditions"].split()}, "story": st["story"],
                      "seg_retro": {"effective": parse_ym(st["effective_month"]), "known": parse_ym(st["known_month"]),
                                    "old": st["start_segment"]},
                      "medicare_known": parse_ym(st["medicare_known"])})
            m["zip"] = next(c["zip3"] for c in self.counties if c["fips"] == m["county"]) + "%02d" % r.randint(1, 99)
            eff, med = parse_ym(st["effective_month"]), ym_of(m["medicare_start"])
            for k, ym in enumerate(self.months):
                if ym < start:
                    continue
                if ym == eff:
                    m["status_changes"].append((ym, m["seg"], st["segment_after"]))
                    m["seg"] = st["segment_after"]
                if ym == med:
                    m["dual_changes"].append((ym, st["dual_after"]))
                    m["dual"] = st["dual_after"]
                if self.active(m, ym):
                    self.member_month(m, ym, month_start(ym), month_end(ym), k)
            self.finish()
            # no Medicare yet: what the simulator bills as Medicare before entitlement is the Medicaid plan's to pay
            # (render writes it to MCD_CLAIMS), so it carries no crossover and no Part D
            self.mcd = [x for x in self.mcd if not (x.get("kind") == "CROSSOVER" and x["from"] < m["medicare_start"])]
            self.rx = [x for x in self.rx if x["day"] >= m["medicare_start"]]
            for k in self.STORY_LISTS:
                self.story[k].extend(getattr(self, k))
            log("  story %s: %s, %d claims, %d Medicaid lines, died %s" % (
                st["story"], m["mid"], len(self.claims), len(self.mcd), m["death"]))
        for k, v in saved.items():
            setattr(self, k, v)

    def free_days(self, m, ms, me):
        return [ms + dt.timedelta(days=i) for i in range((me - ms).days + 1)]

    def routine_month(self, m, ym, ms, me):
        rng = self.rng
        end = min(me, m["death"]) if m["death"] else me
        dx = self.chronic_dx(m, 4)
        dx = self.dx_for_date(dx, ms)
        seg = m["seg"]
        # primary care and specialists
        visits = poisson(rng, {"LTC_NF": 1.1, "AGED_HCBS": 0.9, "AGED_COMM": 0.75, "DIS_COMM": 0.8,
                               "BLIND": 0.6, "EXP_ADULT": 0.7}[seg])
        for _ in range(visits):
            day = ms + dt.timedelta(days=rng.randint(0, max(0, (end - ms).days)))
            if day <= m["busy_until"] and day >= ms and rng.random() < 0.8:
                continue
            svc = "NFVISIT" if seg == "LTC_NF" else ("HOMEV" if seg == "AGED_HCBS" and rng.random() < 0.4 else
                                                      ("TELE" if rng.random() < 0.12 else "OFFICE"))
            pcp = m["pcp"] if rng.random() < 0.8 else rng.choice(self.active_clins("pcp", ym))
            self.prof(m, pcp, svc, day, self.dx_for_date(self.chronic_dx(m, 4), day))
        for c in list(m["conds"]):
            spec = {"CHF": "06", "AFIB": "06", "CKD": "39", "ESRD": "39", "COPD": "29", "SMI": "26", "MDD": "26",
                    "PARK": "13", "MS": "13", "EPIL": "13", "ULCER": "02", "AMP": "48", "DM": "48"}.get(c)
            if spec and rng.random() < 0.18:
                doc = rng.choice(self.clin_by_spec[spec])
                day = ms + dt.timedelta(days=rng.randint(0, max(0, (end - ms).days)))
                self.prof(m, doc, "OFFICE", day, self.dx_for_date([self.ms_code(m, c, self.cond_by[c]["icd10"].split(
                    "|"))] + self.chronic_dx(m, 2), day))
        if len(m["conds"]) >= 2 and rng.random() < 0.35:
            self.prof(m, m["pcp"], "CCM", end, dx[:2])
        if ym[1] == 3 and rng.random() < 0.45:
            self.prof(m, m["pcp"], "AWV", ms + dt.timedelta(days=rng.randint(0, 27)), dx[:3])
            if rng.random() < 0.7:
                self.prof(m, m["pcp"], "DEPSCR", ms + dt.timedelta(days=rng.randint(0, 27)), ["Z1331"])
            elif self.mrng.random() < float(self.s["depscr_chart_only"]):
                self.chart.append({"mid": m["mid"], "what": "DEPSCR",
                                   "day": ms + dt.timedelta(days=self.mrng.randint(0, max(0, min(27, (end - ms).days))))})
        if ym[1] in (10, 11) and rng.random() < 0.35:
            self.prof(m, m["pcp"], "FLU", ms + dt.timedelta(days=rng.randint(0, 27)), ["Z23"], ra=False)
            m["flu_billed"] = ym
        elif ym[1] == 11 and m.get("flu_billed") != (ym[0], 10) and self.mrng.random() < float(self.s["flu_clinic_share"]):
            self.imm.append({"mid": m["mid"], "site": self.mrng.choice(["county clinic", "county clinic", "pharmacy"]),
                             "day": ms + dt.timedelta(days=self.mrng.randint(0, max(0, (end - ms).days)))})
        if seg != "LTC_NF" and rng.random() < 0.06:
            self.prof(m, rng.choice(self.clin_by_role["therapy"]), "PT", ms + dt.timedelta(days=rng.randint(0, 27)),
                      dx[:2], ra=False, place="11")
        # DME rentals
        dmes = {self.cond_by[c]["dme"] for c in m["conds"] if self.cond_by[c]["dme"]}
        svc_by_code = {"E1390": "O2", "E0260": "BED", "E1130": "CHAIR", "E0277": "MATT"}
        for code in sorted(dmes):
            if seg != "LTC_NF" and rng.random() < 0.8:
                self.prof(m, None, svc_by_code[code], ms, dx[:2], ra=False)
        # dialysis
        if "ESRD" in m["conds"]:
            dial = m.setdefault("dial", rng.choice(self.fac_by_kind["DIAL"]))
            sessions = [ms + dt.timedelta(days=d) for d in range(0, (end - ms).days + 1, 2)]
            sessions = [d for d in sessions if not (m["busy_until"] >= d >= ms and d <= m["busy_until"])][:13]
            if sessions:
                c = self.claim(m, "OP", dial, sessions[0], sessions[-1], self.dx_for_date(["N186", "Z992"] +
                                                                                     self.chronic_dx(m, 2), ms),
                               bill_type="721", status="30", dialysis=True)
                c["lines"] = [("0821", d, 1, 295.0) for d in sessions]
                c["allowed"] = c["paid"] = round(295.0 * len(sessions), 2)
                self.prof(m, rng.choice(self.clin_by_spec["39"]), "OFFICE", sessions[0], ["N186", "Z992"])
                for d in sessions[: rng.randint(0, len(sessions))]:
                    self.mcd_line(m, "NEMT", d, 2, dx=["N186"])
        # Part D
        for cls in sorted({self.cond_by[c]["rx_class"] for c in m["conds"] if self.cond_by[c]["rx_class"]}):
            d = self.drugs[cls]
            if rng.random() > float(d["adherence"]):
                continue
            day = ms + dt.timedelta(days=rng.randint(0, 27))
            if m["death"] and day > m["death"]:
                continue
            cost = round(float(d["cost_30d"]) * rng.uniform(0.85, 1.2), 2)
            self.rx.append({"rxid": self.next_id("D"), "mid": m["mid"], "day": day, "cls": cls,
                            "ndc": d["ndc_stand_in"], "days_supply": 30, "qty": 30, "cost": cost,
                            "ltc": seg == "LTC_NF", "prescriber": m["pcp"]["clin_id"],
                            "pharmacy": self.supplier(m, "PHARM")["fac_id"]})
        # Medicaid services
        if seg == "LTC_NF":
            self.nf_custodial(m, ym, ms, end)
        if seg == "AGED_HCBS":
            self.mcd_line(m, "PCS", ms, max(20, int(rng.gauss(150, 45))), span_to=end)
            if rng.random() < 0.5:
                self.mcd_line(m, "ATTEND", ms, max(10, int(rng.gauss(60, 20))), span_to=end)
            if rng.random() < 0.3:
                self.mcd_line(m, "ADULTDAY", ms, rng.randint(4, 16), span_to=end)
            if rng.random() < 0.4:
                self.mcd_line(m, "MEALS", ms, rng.randint(10, 30), span_to=end)
        if seg in ("DIS_COMM", "BLIND", "AGED_COMM") and rng.random() < 0.12:
            self.mcd_line(m, "PCS", ms, max(8, int(rng.gauss(60, 25))), span_to=end)
        if rng.random() < 0.25 and seg != "LTC_NF":
            self.mcd_line(m, "NEMT", ms + dt.timedelta(days=rng.randint(0, 27)), rng.randint(1, 4))
        # hospice months already handled at death

    def mcd_line(self, m, svc, day, units, span_to=None, dx=None):
        s = self.services[svc]
        amt = round(float(s["allowed"]) * units, 2)
        self.mcd.append({"mcid": self.next_id("M"), "mid": m["mid"], "kind": "LTSS" if svc != "NEMT" else "TRANSPORT",
                         "from": day, "thru": span_to or day, "fac": None, "clin": None, "code": s["code"], "rev": "",
                         "units": units, "allowed": amt, "paid": amt, "medicare_cid": "", "why": s["label"],
                         "dx": dx or self.chronic_dx(m, 1)})

    def nf_custodial(self, m, ym, ms, end):
        """Medicaid room-and-board days in the resident's own facility; bed-hold days while away."""
        nf = m["nf"]
        days = (end - ms).days + 1
        away = 0
        for st in self.stays:
            pass
        rec = {"mcid": self.next_id("M"), "mid": m["mid"], "kind": "NF", "from": ms, "thru": end,
               "fac": nf["fac_id"], "clin": None, "code": "", "rev": "0120", "units": days,
               "allowed": round(days * float(self.s["nf_medicaid_per_diem"]), 2), "medicare_cid": "", "why":
               "custodial nursing facility days", "dx": self.chronic_dx(m, 3)}
        rec["paid"] = rec["allowed"]
        self.mcd.append(rec)
        if ym[1] in (1, 4, 7, 10):     # quarterly MDS for long-stay residents (MDS with no Medicare claim, B38)
            self.mds.append({"mid": m["mid"], "fac": nf["fac_id"], "a0310a": "02" if ym[1] != 1 else "03",
                             "a0310b": "99", "a0310f": "99", "target": ms + dt.timedelta(days=self.rng.randint(3, 20)),
                             "adl": min(28, max(0, int(self.rng.gauss(20, 5)))),
                             "bims": min(15, max(0, int(self.rng.gauss(6 if "DEM" in m["conds"] else 11, 3)))),
                             "phq": self.rng.randint(0, 15), "falls": int(self.rng.random() < 0.12),
                             "ulcer_stage": 0, "wt_loss": 0})

    def hospice(self, m):
        rng = self.rng
        hosp = rng.choice(self.fac_by_kind["HOSPICE"])
        a = m["hospice_from"]
        end = m["death"]
        first = True
        while a <= end:
            me = month_end(ym_of(a))
            b = min(me, end)
            days = (b - a).days + 1
            c = self.claim(m, "HOSPICE", hosp, a, b, self.dx_for_date(self.chronic_dx(m, 3), a),
                           bill_type="81" + ("1" if first and b == end else ("2" if first else ("4" if b == end
                                                                                                else "3"))),
                           status="40" if b == end else "30")
            c["lines"] = [("0651", a, days, round(days * 218 * rng.uniform(0.95, 1.1), 2))]
            c["allowed"] = c["paid"] = c["lines"][0][3]
            first = False
            a = me + dt.timedelta(days=1)
        self.stays.append({"stay_id": self.next_id("S"), "mid": m["mid"], "kind": "HOSPICE", "fac": hosp["fac_id"],
                           "from": m["hospice_from"], "thru": end, "status": "40", "part": 1, "parts": 1, "cid": "",
                           "reason": "hospice", "via_ed": False, "pqi": ""})

    # ------------------------------------------------------------ member state by month (shared with score/render)
    def pcp_at(self, m, ym):
        doc = m["pcp"]
        for when, previous in reversed(m.get("pcp_changes", ())):
            if when <= ym:
                break
            doc = previous
        return doc

    def seg_at(self, m, ym):
        seg = m["seg"]
        for (when, old, new) in reversed(m["status_changes"]):
            if ym < when:
                seg = old
        return seg

    def dual_at(self, m, ym):
        code = m["dual0"]
        for when, new in m["dual_changes"]:
            if when <= ym:
                code = new
        return code

    def institutional_at(self, m, ym):
        """Long-term institutional: a nursing facility stay of 90+ days by the start of the month."""
        if self.seg_at(m, ym) != "LTC_NF" or not m["nf_since"]:
            return False
        return (month_start(ym) - m["nf_since"]).days >= 90

    def age_on(self, m, day):
        return day.year - m["dob"].year - ((day.month, day.day) < (m["dob"].month, m["dob"].day))

    def inpatient_spans(self):
        """Each member's inpatient, rehab and long-term acute stays, with transfers and overlaps merged."""
        by = {}
        for x in sorted(self.stays, key=lambda x: (x["mid"], x["from"])):
            if x["kind"] not in ("IP", "IRF", "LTCH"):
                continue
            spans = by.setdefault(x["mid"], [])
            if spans and x["from"] <= spans[-1][1]:
                spans[-1][1] = max(spans[-1][1], x["thru"])
            else:
                spans.append([x["from"], x["thru"]])
        return by

    def outside_visits_in_stays(self):
        """Claims and records for care given outside the hospital that fall strictly inside a stay: impossible, so
        finish() drops them. Done after the simulation so no random draw moves."""
        outside = set(self.s["visits_not_during_stays"].split())
        spans = self.inpatient_spans()

        def inside(mid, day):
            return any(a < day < b for a, b in spans.get(mid, ()))
        claims = {c["cid"] for c in self.claims if c.get("svc") in outside and inside(c["mid"], c["from"])}
        # the same visit twice on one day from one doctor would be denied as a duplicate: keep the first
        seen = set()
        for c in sorted(self.claims, key=lambda c: c["cid"]):
            if c.get("svc") not in outside or c["cid"] in claims:
                continue
            k = (c["mid"], c["from"], c["thru"], c.get("clin"), c.get("code"))
            if k in seen:
                claims.add(c["cid"])
            seen.add(k)
        imm = [i for i, r in enumerate(self.imm) if inside(r["mid"], r["day"])]
        chart = [i for i, r in enumerate(self.chart) if inside(r["mid"], r["day"])]
        return claims, imm, chart

    def finish(self):
        """Drop anything after a death and any outside visit inside a hospital stay; NF bed-hold handled at render;
        sort."""
        claims, imm, chart = self.outside_visits_in_stays()
        self.dropped_in_stays = {"claims": len(claims), "registry": len(imm), "chart": len(chart)}
        self.claims = [c for c in self.claims if c["cid"] not in claims]
        imm, chart = set(imm), set(chart)
        self.imm = [r for i, r in enumerate(self.imm) if i not in imm]
        self.chart = [r for i, r in enumerate(self.chart) if i not in chart]
        dead = {m["mid"]: m["death"] for m in self.members if m["death"]}
        keep = []
        for c in self.claims:
            d = dead.get(c["mid"])
            if d and c["from"] > d:
                continue
            if d and c["thru"] > d:
                c["thru"] = d
            keep.append(c)
        self.claims = keep
        cids = {c["cid"] for c in keep}
        self.stays = [x for x in self.stays if (not x["cid"] or x["cid"] in cids) and not (
            dead.get(x["mid"]) and x["from"] > dead[x["mid"]])]
        for x in self.stays:
            d = dead.get(x["mid"])
            if d and x["thru"] > d:
                x["thru"] = d
        self.adt = [e for e in self.adt if not (dead.get(e["mid"]) and e["ts"].date() > dead[e["mid"]])]
        self.mds = [e for e in self.mds if not (dead.get(e["mid"]) and e["target"] > dead[e["mid"]])]
        self.rx = [r for r in self.rx if not (dead.get(r["mid"]) and r["day"] > dead[r["mid"]])]
        self.mcd = [r for r in self.mcd if not (dead.get(r["mid"]) and r["from"] > dead[r["mid"]])]
        # a Medicaid crossover follows its Medicare claim: gone when the claim is gone, same dates (clipped at death),
        # and only in a month the member has Medicaid
        by_cid = {c["cid"]: c for c in self.claims}
        by_mid = {m["mid"]: m for m in self.members}
        self.mcd = [r for r in self.mcd if r.get("kind") != "CROSSOVER" or (
            r["medicare_cid"] in by_cid and self.active(by_mid[r["mid"]], ym_of(by_cid[r["medicare_cid"]]["from"])))]
        for r in self.mcd:
            if r.get("kind") == "CROSSOVER":
                r["from"], r["thru"] = by_cid[r["medicare_cid"]]["from"], by_cid[r["medicare_cid"]]["thru"]
        self.imm = [r for r in self.imm if not (dead.get(r["mid"]) and r["day"] > dead[r["mid"]])]
        self.chart = [r for r in self.chart if not (dead.get(r["mid"]) and r["day"] > dead[r["mid"]])]
        self.claims.sort(key=lambda c: (c["from"], c["cid"]))
