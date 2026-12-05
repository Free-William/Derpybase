#!/usr/bin/env python3
"""Load CMS's "Medicare Inpatient Hospitals - by Provider and Service" public use files into Postgres as a team's
warehouse would hold them: one fact table and three dimensions, with the keys declared.

    load_cms.py DIR_WITH_CSVS postgresql://user@host:port/db [--schema cms]

Reads every Medicare_Inpatient_Hospital_by_Provider_and_Service_<YEAR>.csv in DIR exactly as CMS publishes it
(UTF-8 with a byte-order mark, money as "$126,083.19", counts as "1,154", provider and DRG codes with leading zeros). Nothing is
invented: every number in the fact table is a CMS number or the product of two CMS numbers on the same line.
Prints the sha256 of each file read, so a run can be matched to SOURCE.md.
"""
import argparse, codecs, csv, glob, hashlib, io, os, re, subprocess, sys, urllib.parse

COLS = ["Rndrng_Prvdr_CCN", "Rndrng_Prvdr_Org_Name", "Rndrng_Prvdr_City", "Rndrng_Prvdr_St", "Rndrng_Prvdr_State_FIPS",
        "Rndrng_Prvdr_Zip5", "Rndrng_Prvdr_State_Abrvtn", "Rndrng_Prvdr_RUCA", "Rndrng_Prvdr_RUCA_Desc", "DRG_Cd",
        "DRG_Desc", "Tot_Dschrgs", "Avg_Submtd_Cvrd_Chrg", "Avg_Tot_Pymt_Amt", "Avg_Mdcr_Pymt_Amt"]
NUMS = ("Tot_Dschrgs", "Avg_Submtd_Cvrd_Chrg", "Avg_Tot_Pymt_Amt", "Avg_Mdcr_Pymt_Amt")

DDL = """
drop schema if exists {s} cascade;
create schema {s};
set search_path to {s};
create table stg (data_year int, ccn text, hospital_name text, city text, street text, state_fips text, zip5 text, state text,
                  ruca_code text, ruca_desc text, drg_code text, drg_desc text, total_discharges int,
                  avg_covered_charge numeric(14,2), avg_total_payment numeric(14,2), avg_medicare_payment numeric(14,2));
"""

# A hospital's name (628 of them) and its rural-urban code (37) change between years: the dimension keeps the most
# recent year's, and the fact table keeps neither. In these five files no hospital changes state and no DRG code
# changes its wording, so that rule decides nothing for State or DRG.
MODEL = """
set search_path to {s};
create table dim_year (data_year int primary key);
insert into dim_year select distinct data_year from stg;
create table dim_hospital (ccn text primary key, hospital_name text not null, city text, state text, zip5 text,
                           ruca_code text, ruca_desc text);
insert into dim_hospital
  select distinct on (ccn) ccn, hospital_name, city, state, zip5, ruca_code, ruca_desc from stg order by ccn, data_year desc;
create table dim_drg (drg_code text primary key, drg_desc text not null);
insert into dim_drg select distinct on (drg_code) drg_code, drg_desc from stg order by drg_code, data_year desc;
create table fct_inpatient (
  ccn text not null references dim_hospital, drg_code text not null references dim_drg,
  data_year int not null references dim_year,
  total_discharges int not null,
  avg_covered_charge numeric(14,2) not null, avg_total_payment numeric(14,2) not null, avg_medicare_payment numeric(14,2) not null,
  covered_charges numeric(18,2) not null, total_payments numeric(18,2) not null, medicare_payments numeric(18,2) not null,
  primary key (ccn, drg_code, data_year));
insert into fct_inpatient
  select ccn, drg_code, data_year, total_discharges, avg_covered_charge, avg_total_payment, avg_medicare_payment,
         round(avg_covered_charge * total_discharges, 2), round(avg_total_payment * total_discharges, 2),
         round(avg_medicare_payment * total_discharges, 2) from stg;
drop table stg;
comment on table fct_inpatient is 'CMS Medicare Inpatient Hospitals by Provider and Service: one row per hospital, MS-DRG and year. Original Medicare (fee-for-service) only. CMS leaves out any hospital and DRG with fewer than 11 discharges.';
comment on column fct_inpatient.avg_covered_charge is 'CMS Avg_Submtd_Cvrd_Chrg: the hospital''s average charge for the DRG. A list price, not what was paid.';
comment on column fct_inpatient.avg_total_payment is 'CMS Avg_Tot_Pymt_Amt: average paid to the hospital from all payers, patient share included.';
comment on column fct_inpatient.avg_medicare_payment is 'CMS Avg_Mdcr_Pymt_Amt: average Medicare paid.';
comment on column fct_inpatient.total_discharges is 'CMS Tot_Dschrgs.';
comment on column fct_inpatient.covered_charges is 'Avg_Submtd_Cvrd_Chrg x Tot_Dschrgs on the same line, so averages can be weighted by discharges.';
comment on column fct_inpatient.total_payments is 'Avg_Tot_Pymt_Amt x Tot_Dschrgs on the same line.';
comment on column fct_inpatient.medicare_payments is 'Avg_Mdcr_Pymt_Amt x Tot_Dschrgs on the same line.';
comment on column dim_hospital.ccn is 'CMS Certification Number, six characters, leading zeros kept.';
comment on column dim_hospital.ruca_code is 'Rural-Urban Commuting Area code of the hospital''s ZIP.';
analyze;
"""


def decode(raw):
    """The files are UTF-8, except that a few names carry a single Windows-1252 byte (0x96, an en dash). Read those
    bytes as Windows-1252 and count them, so nothing is dropped and nothing is guessed silently."""
    n = [0]

    def cp1252(e):
        n[0] += e.end - e.start
        try:
            return e.object[e.start:e.end].decode("cp1252"), e.end
        except UnicodeDecodeError:
            sys.exit("byte %r at %d is neither UTF-8 nor Windows-1252: not guessing" % (e.object[e.start:e.end], e.start))
    codecs.register_error("cp1252_stray", cp1252)
    return raw.decode("utf-8-sig", errors="cp1252_stray"), n[0]


def money(v):
    return re.sub(r"[$,]", "", v)


def psql(url, sql=None, stdin=None):
    u = urllib.parse.urlsplit(url)
    env = dict(os.environ)
    if u.password:
        env["PGPASSWORD"] = urllib.parse.unquote(u.password)
    cmd = ["psql", "-X", "-q", "-v", "ON_ERROR_STOP=1", "-h", u.hostname or "localhost", "-p", str(u.port or 5432),
           "-U", u.username or "postgres", "-d", u.path.lstrip("/")]
    r = subprocess.run(cmd + (["-c", sql] if stdin is not None else []), input=stdin if stdin is not None else sql,
                       text=True, capture_output=True, env=env)
    if r.returncode:
        sys.exit(r.stderr)
    return r.stdout


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("url")
    ap.add_argument("--schema", default="cms")
    a = ap.parse_args(argv)
    if not re.fullmatch(r"[a-z_][a-z0-9_]*", a.schema):
        sys.exit("schema: lower-case letters, digits and _ only")
    files = sorted(glob.glob(os.path.join(a.dir, "Medicare_Inpatient_Hospital_by_Provider_and_Service_*.csv")))
    if not files:
        sys.exit("no Medicare_Inpatient_Hospital_by_Provider_and_Service_<YEAR>.csv in " + a.dir)
    psql(a.url, DDL.format(s=a.schema))
    total = 0
    for path in files:
        year = int(re.search(r"_(\d{4})\.csv$", path).group(1))
        raw = open(path, "rb").read()
        print("%s  %s" % (hashlib.sha256(raw).hexdigest(), os.path.basename(path)))
        text, stray = decode(raw)
        if stray:
            print("   %d stray Windows-1252 bytes read as the characters they are (an en dash in a hospital's name)" % stray)
        rd = csv.DictReader(io.StringIO(text, newline=""))
        if rd.fieldnames != COLS:
            sys.exit("%s: columns differ from CMS's layout: %s" % (path, rd.fieldnames))
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        n = 0
        for r in rd:
            w.writerow([year] + [money(r[c]) if c in NUMS else r[c] for c in COLS])
            n += 1
        psql(a.url, "\\copy %s.stg from stdin with (format csv)" % a.schema, buf.getvalue())
        total += n
        print("   %d lines, year %d" % (n, year))
    psql(a.url, MODEL.format(s=a.schema))
    out = psql(a.url, "\\copy (select count(*) from %s.fct_inpatient) to stdout" % a.schema, "").strip()
    if int(out) != total:
        sys.exit("loaded %s rows but read %d lines" % (out, total))
    print("fct_inpatient: %d rows, every line of every file" % total)


if __name__ == "__main__":
    main()
