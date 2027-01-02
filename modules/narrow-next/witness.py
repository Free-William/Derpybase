"""Exercise only an in-memory synthetic Cedar Valley layer. Run with the generated tables directory."""
import csv
import gzip
import io
import math
import sqlite3
import sys
from collections import Counter
from pathlib import Path

import narrow_next as nn

sys.path.insert(0, str(nn.HERE.parents[1] / "data/examples/cedar-valley/layer"))
import load


def raw(root, name):
    path = root / (name + ".csv.gz")
    # Cedar's generator writes CSV. Make a gzip stream for the same independent reader.
    stream = path.open("rb") if path.exists() else io.BytesIO(gzip.compress(path.with_suffix("").read_bytes()))
    with stream, gzip.open(stream, "rt", newline="", encoding="utf8") as f:
        return list(csv.DictReader(f))


def reference(root):
    episodes = raw(root, "fact_eligibility_status")
    months = {(r["member_id"], r["month"]): r for r in raw(root, "fact_eligibility")}
    rare = {r["condition"] for r in raw(root, "dim_condition") if r["tier"] == "rare"}
    people = {r["member_id"]: r["sex"] for r in raw(root, "dim_member")}
    cohorts = {"complex_eligibility": set(), "retro_period": set(),
               "rare_condition": {r["member_id"] for r in raw(root, "fact_member_condition") if r["condition"] in rare}}
    for e in episodes:
        k = e["member_id"]
        if any(mid == k and e["start_month"] <= month <= e["end_month"] for mid, month in months):
            if e["complex"] == "1":
                cohorts["complex_eligibility"].add(k)
            if e["attr"] == "retro_status" and e["value"] == "retro":
                cohorts["retro_period"].add(k)
    claims = []
    for r in raw(root, "fact_claim"):
        k = r["member_id"]
        m = r["from_date"][:7]
        if (k, m) not in months:
            continue
        dim = months[k, m]
        claims.append(dict(claimants="member:"+k, service_month=m, paid_amount=r["paid"],
                           allowed_amount=r["allowed"], stay_days=r["los_days"], service=r["service"],
                           claim_type=r["claim_type"], product=dim["product"], sex=people[k],
                           county_key="county:"+dim["county"], service_year=m[:4]))
    return cohorts, claims


def percentile(vs, p):
    values = sorted(map(float, vs))
    x = (len(values)-1)*p
    left = int(x)
    return values[left] + (values[math.ceil(x)] - values[left])*(x-left)


def verify_numbers(profile, claims, keys):
    sample = [x for x in claims if x["claimants"] in keys]
    for p in profile:
        sig, name = p["signal"], p["field"]
        if sig == "size":
            assert p["n"] == len(keys)
            continue
        x = [r[name] for r in sample if r[name]]
        y = [r[name] for r in claims if r[name]]
        if sig == "rare_field":
            expected = dict(cov_set=len(x)/len(sample), cov_all=len(y)/len(claims), distinct=len(set(x)),
                            keys=len({r["claimants"] for r in sample if r[name]}))
        elif sig == "time_span":
            index = sorted(int(m[:4])*12 + int(m[-2:]) for m in x)
            expected = dict(span=index[-1]-index[0])
        elif sig == "time_shift":
            def month(v):
                return int(v[:4])*12+int(v[5:])
            stop = month(max(y))
            last = math.ceil((stop-month(min(y))+1)/3)
            expected = dict(share_set=sum(stop-month(v)<last for v in x)/len(x),
                            share_all=sum(stop-month(v)<last for v in y)/len(y))
        elif sig == "measure_shift":
            expected = dict(set_med=percentile(x, .5), all_med=percentile(y, .5),
                            iqr=percentile(y, .75)-percentile(y, .25))
        elif sig == "hierarchy":
            expected = dict(n=len(p["levels"]))
        elif sig == "geo_spread":
            top = sorted(Counter(x).values(), reverse=True)[:3]
            expected = dict(n_places=len(top), share=sum(top)/len(x), spread=len(set(x))/len(set(y)),
                            baseline=sum(n*n for n in Counter(y).values())/len(y)**2,
                            hhi=sum(n*n for n in Counter(x).values())/len(x)**2)
        elif sig == "gone_value":
            assert p["value"] not in x
            expected = dict(share_all=y.count(p["value"])/len(y))
        else:
            names = [name] if sig == "over_value" else [name, p["other"]]
            target = (p["value"],) if sig == "over_value" else (p["a"], p["b"])
            def cells(source):
                return [(tuple(r[f] for f in names), r["claimants"]) for r in source if all(r[f] for f in names)]
            a, b = cells(sample), cells(claims)
            hits = [k for v, k in a if v == target]
            expected = dict(lift=len(hits)*len(b)/(len(a)*sum(v == target for v, k in b)), support=len(set(hits)))
        for key, value in expected.items():
            assert math.isclose(value, p[key], abs_tol=1e-9), (sig, name, key, value, p[key])


def exercise(c, root):
    cohorts, claims = reference(root)
    flags = {r["flag"]: r["expr"] for r in load.rows("flags.csv")}
    for bad in (["member:M0000001", "claim:bad"], ["member:missing"]):
        try:
            nn.save_flag(c, "member", keys=bad, label="bad", made_by="test", from_view="marks")
        except ValueError:
            pass
        else:
            raise AssertionError("accepted invalid keys")
    tiny = nn.save_flag(c, "member", keys=["member:M0000001"]*2, label="small", made_by="test", from_view="marks")
    assert [r["rule"] for r in nn.picks(nn.profile(c, tiny))] == ["P0"]
    inactive = sorted({"member:"+r["member_id"] for r in raw(root, "dim_member")} -
                      {r["claimants"] for r in claims})
    assert len(inactive) >= nn.LIMIT["min_keys"]
    # Many claims by one person must still count as just one claimant.
    active = [k for k, _ in Counter(r["claimants"] for r in claims).most_common()]
    floor = int(nn.LIMIT["min_keys"])
    assert len(active) >= floor and sum(r["claimants"] == active[0] for r in claims) >= floor
    for count in range(floor + 1):
        mixed = nn.save_flag(c, "member", keys=inactive + active[:count],
                             label="mixed-%d" % count, made_by="test", from_view="marks")
        result = nn.profile(c, mixed)
        if count == floor:
            assert not result[0]["fired"] and len(result) > 1
            assert nn.make_mart(c, mixed, result)
            continue
        assert len(result) == 1 and result[0]["fired"], count
        proposals = nn.picks(result)
        assert [r["rule"] for r in proposals] == ["P0"]
        assert "claims" in proposals[0]["why"]
        try:
            nn.make_mart(c, mixed, result)
        except ValueError as exc:
            assert "current profile" in str(exc)
        else:
            raise AssertionError("below-floor set built a mart")
    for name, members in cohorts.items():
        expr = flags[name]
        flag = nn.save_flag(c, "member", expr, name, "test", "Cedar")
        keys = {"member:"+k for k in members}
        assert keys == {r[0] for r in c.execute(nn.SIZE, (flag,))}
        p = nn.profile(c, flag)
        verify_numbers(p, claims, keys)
        proposals = nn.picks(p)
        assert proposals and all("{" not in r["why"] for r in proposals)
        mart = nn.make_mart(c, flag, p)
        assert not nn.sl.mart(c, mart)
        props = dict(c.execute("SELECT attr,value FROM nn_marts WHERE mart=?", (mart,)))
        assert "birth_year" not in str(p) and "birth_year" not in props["mart_fields"]
        assert c.execute("SELECT 1 FROM nn_notes WHERE mart=? AND field='' AND rule='M6'", (mart,)).fetchone()
        # Test-only approval on this disposable synthetic connection, never in the proposal API.
        nn.sl.admit_rows(c, "test-"+name, [(mart, a, v) for a, v in props.items()], "2026-04-03T00:00:00Z")
        fields = set(props["mart_fields"].split("|"))
        measures = sorted(fields & {"paid_amount", "allowed_amount", "claimants", "stay_days"})
        dims = sorted(fields - set(measures))
        assert "claimants" in measures and "service_month" in dims
        for dim in [None] + dims:
            q = dict(measures=measures, dimensions=[dim] if dim else [])
            if dim:
                q["keyset"] = dict(kind="member", expr="via(~claim_member/from_date) >= 2025-01-01")
            combined = f"({expr}) and (via(~claim_member/from_date) >= 2025-01-01)" if dim else expr
            narrow = nn.sl.plan(c, dict(q, mart=mart), record=False)
            wide = nn.sl.plan(c, dict(q, keyset=dict(kind="member", expr=combined)), record=False)
            assert narrow["status"] == wide["status"] == "answered", (q, narrow["status"], wide["status"])
            assert narrow["rows"] and narrow["rows"] == wide["rows"], (name, dim)
        bad = nn.sl.plan(c, dict(mart=mart, measures=["claimants"], dimensions=["dx1"]), record=False)
        assert "refused" in bad["status"] and "dx1" in str(bad), bad["status"]
        print(name, len(keys), len(p), len(proposals), len(dims)+1, "questions passed", flush=True)

    # Marks-only governed key-list witness on the same synthetic Cedar Valley cohorts (Q1c + Q5b + staleness).
    marks_marts = []
    for idx, (name, members) in enumerate(cohorts.items()):
        expr = flags[name]
        keys = {"member:" + k for k in members}
        mflag = nn.save_flag(c, "member", keys=sorted(keys), label=name + " marks", made_by="test", from_view="Cedar marks")
        assert keys == {r[0] for r in c.execute(nn.SIZE, (mflag,))}
        mp = nn.profile(c, mflag)
        verify_numbers(mp, claims, keys)
        mprop = nn.picks(mp)
        assert mprop and all("{" not in r["why"] for r in mprop)
        mmart = nn.make_mart(c, mflag, mp)
        mprops = dict(c.execute("SELECT attr,value FROM nn_marts WHERE mart=?", (mmart,)))
        assert mprops["mart_scope"] == mflag
        # Test-only approval on this disposable synthetic copy, never in the proposal API.
        rev_before = nn.sl.data_revision(c)
        t_mart = "2026-04-04T00:0%d:00Z" % (idx * 3)
        t_prop = "2026-04-04T00:0%d:00Z" % (idx * 3 + 1)
        t_appr = "2026-04-04T00:0%d:00Z" % (idx * 3 + 2)
        nn.sl.admit_rows(c, "test-marks-mart-" + name, [(mmart, a, v) for a, v in mprops.items()], t_mart)
        # 1. Before flag is admitted: marks-only mart MUST fail closed at Q5b.
        unres = nn.sl.plan(c, dict(mart=mmart, measures=["claimants"], dimensions=[]), record=False)
        # NB63 round 8: a mart whose scope flag the audience can't read (missing or proposed reads as restricted) is unknown to it
        assert unres["status"] == "refused: unknown mart", unres["status"]
        # 2. Admitted as proposed (inferred, not yet approved): MUST STILL fail closed and stay hidden on object_page.
        nn.sl.admit_rows(c, "test-marks-flag-" + name, nn.flag_rows(c, mflag), t_prop, origin="inferred")
        prop_only = nn.sl.plan(c, dict(mart=mmart, measures=["claimants"], dimensions=[]), record=False)
        assert prop_only["status"] == "refused: unknown mart", prop_only["status"]
        assert "not readable by 'internal'" in nn.sl.object_page(c, mflag)
        # 3. Approve governed key-list flag via recorded decision; NON_DATA keeps data_revision & star fresh!
        nn.sl.k.approve(c, mflag, "witness-steward", "dec-marks-" + name, t_appr)
        assert nn.sl.data_revision(c) == rev_before
        fields = set(mprops["mart_fields"].split("|"))
        measures = sorted(fields & {"paid_amount", "allowed_amount", "claimants", "stay_days"})
        dims = sorted(fields - set(measures))
        assert "claimants" in measures and "service_month" in dims
        for dim in [None] + dims:
            q = dict(measures=measures, dimensions=[dim] if dim else [])
            if dim:
                q["keyset"] = dict(kind="member", expr="via(~claim_member/from_date) >= 2025-01-01")
            combined = f"({expr}) and (via(~claim_member/from_date) >= 2025-01-01)" if dim else expr
            narrow = nn.sl.plan(c, dict(q, mart=mmart), record=False)
            wide = nn.sl.plan(c, dict(q, keyset=dict(kind="member", expr=combined)), record=False)
            assert narrow["status"] == wide["status"] == "answered", (q, narrow["status"], wide["status"])
            assert narrow["served_by"]["surface"] == "surface:star", narrow["served_by"]
            assert narrow["rows"] and narrow["rows"] == wide["rows"], (name, dim)
            if dim is None:
                tall = nn.sl.plan(c, dict(q, force_surface="surface:tall",
                                          keyset=dict(kind="member", expr=mflag)), record=False)
                assert tall["status"] == "answered" and tall["rows"] == narrow["rows"], (name, "tall")
        mbad = nn.sl.plan(c, dict(mart=mmart, measures=["claimants"], dimensions=["dx1"]), record=False)
        assert "refused" in mbad["status"] and "dx1" in str(mbad), mbad["status"]
        fpage = nn.sl.object_page(c, mflag)
        assert mmart in fpage and "Marts scoped by it:" in fpage and "flag_kind | member" in fpage
        marks_marts.append((name, mflag, mmart, t_appr, measures))
        print(name + " (marks)", len(keys), len(mp), len(mprop), len(dims)+1, "questions passed", flush=True)

    # 4. Data revision change invalidates bound marks-only flags at current time, while historical known_at stays reproducible.
    name0, mflag0, mmart0, t_appr0, meas0 = marks_marts[0]
    ref_hist = nn.sl.plan(c, dict(measures=meas0, dimensions=[], force_surface="surface:tall",
                                  keyset=dict(kind="member", expr=mflag0), known_at=t_appr0), record=False)
    nn.sl.admit_rows(c, "test-marks-rev-bump", [("member:M_REV_BUMP", "sex", "F")], "2026-04-05T00:00:00Z", origin="observed")
    stale = nn.sl.plan(c, dict(mart=mmart0, measures=meas0, dimensions=[]), record=False)
    assert "refused" in stale["status"] and "refresh the flag" in stale["status"], stale["status"]
    hist_ok = nn.sl.plan(c, dict(measures=meas0, dimensions=[], force_surface="surface:tall",
                                 keyset=dict(kind="member", expr=mflag0), known_at=t_appr0), record=False)
    assert hist_ok["status"] == "answered" and hist_ok["rows"] == ref_hist["rows"]
    before_flag = nn.sl.plan(c, dict(measures=meas0, dimensions=[], force_surface="surface:tall",
                                     keyset=dict(kind="member", expr=mflag0), known_at="2026-04-03T00:00:00Z"), record=False)
    assert "refused" in before_flag["status"] and "no approved key flag" in before_flag["status"], before_flag["status"]
    print("marks staleness & historical replay passed", flush=True)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    layer = load.Layer(str(root))
    if len(sys.argv) == 3:
        with sqlite3.connect(Path(sys.argv[2]).resolve().as_uri()+"?mode=ro", uri=True) as source:
            source.backup(layer.conn)
    else:
        layer.dictionary()
        layer.load()
        layer.model()
        layer.derive()
        layer.surfaces()
    exercise(layer.conn, root)
