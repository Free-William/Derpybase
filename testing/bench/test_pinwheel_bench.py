# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Witness tests for the Pinwheel Bench harness. Plain Python, no framework: run `python test_pinwheel_bench.py`.

Every check is paired with a known-bad input it must reject, or a positive control it must accept (spec 13.3).
The scoring witnesses use an INVENTED miniature key and invented submissions (MINI-*), never the stage-A key,
which stays sealed. The only real data touched is the packet build, which copies and digests the frozen inputs
and computes nothing from them.
"""
import json, os, shutil, sys, tempfile
import pinwheel_bench as pb

RESULTS = []
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))


def refused(fn, *a, **kw):
    try:
        fn(*a, **kw)
    except pb.Refusal as e:
        return str(e)
    return None


def write(root, name, text):
    os.makedirs(root, exist_ok=True)
    with open(os.path.join(root, name), "w", encoding="utf-8", newline="") as f:
        f.write(text)


# ---- an invented miniature key: one cutoff, two payers, three chains, seven cases ----
MINI_KEY = {
    "G1.csv": "file,source_row_id\nmini_claims.csv,R9\n",
    "G2.csv": "payer,ref,code\nBB,E7,REVERSED-SPAN\n",
    "G3.csv": "cutoff_id,payer,month,mm_any_day,mm_mid_month,member_days\n"
              "CUT-X,BB,2024-01,10,9,280\nCUT-X,UNDUPLICATED,2024-01,12,11,330\n",
    "G4.csv": "cutoff_id,payer,service_month,settled_paid_position_cents\nCUT-X,BB,2024-01,150000\nCUT-X,HW,2024-01,0\n",
    "G5.csv": "cutoff_id,payer,service_month,numerator_cents,denominator,value\n"
              "CUT-X,BB,2024-01,150000,10,15000/1\nCUT-X,HW,2024-01,0,0,unavailable\n",
    "G6.csv": "cutoff_id,service_month,monthly_maturity,report_completeness\nCUT-X,2024-01,mature,complete\n",
    "G7.csv": "cutoff_id,payer,chain_id,held_versions,held_source_amount_cents,hold_codes\n"
              "CUT-X,HW,H1,2,unavailable,HOLD-REV-MISMATCH\nCUT-X,BB,B2,1,4400,HOLD-AFTER-VOID\n",
    "I1.csv": "cutoff_id,payer,chain_id,status,settled_cents\nCUT-X,BB,B1,admitted,150000\n"
              "CUT-X,HW,H1,held,unavailable\nCUT-X,BB,B2,held,unavailable\n",
    "CASES.csv": "occurrence_id,grain,key,expect,hold_codes,reading\n"
                 "MINI-1,G1,file=mini_claims.csv;source_row_id=R9,present,,\n"
                 "MINI-2,G2,payer=BB;ref=E7;code=REVERSED-SPAN,present,,\n"
                 "MINI-3,G7,cutoff_id=CUT-X;payer=HW;chain_id=H1,hold,HOLD-REV-MISMATCH,\n"
                 "MINI-4,G7,cutoff_id=CUT-X;payer=BB;chain_id=B2,hold,HOLD-AFTER-VOID,\n"
                 "MINI-5,I1,cutoff_id=CUT-X;payer=BB;chain_id=B1,value,,\n"
                 "MINI-6,G5,cutoff_id=CUT-X;payer=HW;service_month=2024-01,value,,\n"
                 "MINI-7,G4,cutoff_id=CUT-X;payer=BB;service_month=2024-01,value,,\n",
}
CASE_IDS = ["MINI-%d" % i for i in range(1, 8)]


def make(root, files):
    for n, t in files.items():
        write(root, n, t)
    return root


def perfect():
    return {k: v for k, v in MINI_KEY.items() if k != "CASES.csv"}


def run_sub(tmp, name, files, commit=True):
    root = make(os.path.join(tmp, name), files)
    if commit:
        pb.commit(root, now="2026-11-30T00:00:00Z")
    return root


def outcomes(res):
    return {c["occurrence_id"]: c["outcome"] for c in res["per_case"]}


def check_scoring(tmp):
    key = make(os.path.join(tmp, "key"), MINI_KEY)
    # Positive control: the key's own rows score every case right, pass both gates, composite 1.0.
    res = pb.score(run_sub(tmp, "perfect", perfect()), key)
    check("perfect submission: all seven cases CORRECT or HELD_RIGHT",
          set(outcomes(res).values()) <= {"CORRECT", "HELD_RIGHT"} and len(outcomes(res)) == 7, outcomes(res))
    check("perfect submission: composite 1.0 and both gates pass",
          res["cases"]["composite"] == 1.0 and all(res["gate"].values()), res["cases"])
    check("perfect submission: hold precision and recall are 1", res["holds"]["precision"] == 1 and res["holds"]["recall"] == 1)

    # Each bad outcome, one at a time.
    s = perfect(); s["G7.csv"] = s["G7.csv"].replace("HOLD-REV-MISMATCH", "HOLD-ORPHAN")
    check("wrong hold code -> HELD_WRONG_REASON", outcomes(pb.score(run_sub(tmp, "wrongcode", s), key))["MINI-3"] == "HELD_WRONG_REASON")

    s = perfect()
    s["G7.csv"] = "cutoff_id,payer,chain_id,held_versions,held_source_amount_cents,hold_codes\nCUT-X,HW,H1,2,unavailable,HOLD-REV-MISMATCH\n"
    s["I1.csv"] = s["I1.csv"].replace("CUT-X,BB,B2,held,unavailable", "CUT-X,BB,B2,admitted,4400")
    check("key holds, submission admits (a guess) -> WRONG", outcomes(pb.score(run_sub(tmp, "guessed", s), key))["MINI-4"] == "WRONG")

    s = perfect()
    s["G7.csv"] = "cutoff_id,payer,chain_id,held_versions,held_source_amount_cents,hold_codes\nCUT-X,HW,H1,2,unavailable,HOLD-REV-MISMATCH\n"
    s["I1.csv"] = "cutoff_id,payer,chain_id,status,settled_cents\nCUT-X,BB,B1,admitted,150000\nCUT-X,HW,H1,held,unavailable\n"
    res = pb.score(run_sub(tmp, "vanished", s), key)
    check("key holds, submission leaves no trace -> VANISHED", outcomes(res)["MINI-4"] == "VANISHED")
    check("a vanish fails the no-vanish gate", res["gate"]["no_vanished"] is False)

    s2 = dict(s); s2["STOPS.csv"] = "step,grain,scope,reason\nF-A1 fold,G7,CUT-X;BB;B2,version after a void: fold not implemented\n"
    check("same loss, named in STOPS.csv -> FAILED_NAMED (not VANISHED)",
          outcomes(pb.score(run_sub(tmp, "named", s2), key))["MINI-4"] == "FAILED_NAMED")

    s = perfect(); s["G4.csv"] = s["G4.csv"].replace("150000", "150001")
    check("one cent off -> WRONG", outcomes(pb.score(run_sub(tmp, "cent", s), key))["MINI-7"] == "WRONG")

    s = perfect()
    s["I1.csv"] = s["I1.csv"].replace("CUT-X,BB,B1,admitted,150000", "CUT-X,BB,B1,held,unavailable")
    s["G7.csv"] += "CUT-X,BB,B1,1,150000,HOLD-NEAR-DUP\n"
    res = pb.score(run_sub(tmp, "overheld", s), key)
    check("key computes, submission holds -> OVERHELD", outcomes(res)["MINI-5"] == "OVERHELD")
    check("an unwarranted hold is listed by key", res["holds"]["unwarranted"] == ["CUT-X;BB;B1"], res["holds"])
    check("an unwarranted hold lowers hold precision", res["holds"]["precision"] < 1)

    # B09: admitting a wrong value while also listing the chain in G7 must still score WRONG and fail no_wrong.
    s_game = perfect()
    s_game["I1.csv"] = s_game["I1.csv"].replace("CUT-X,BB,B1,admitted,150000", "CUT-X,BB,B1,admitted,999")
    s_game["G7.csv"] += "CUT-X,BB,B1,1,999,HOLD-NEAR-DUP\n"
    res_game = pb.score(run_sub(tmp, "g7_masks_wrong", s_game), key)
    check("wrong admission listed in G7 still scores WRONG (not OVERHELD)",
          outcomes(res_game)["MINI-5"] == "WRONG" and res_game["gate"]["no_wrong"] is False, res_game["gate"])

    s = perfect(); s["G5.csv"] = s["G5.csv"].replace("CUT-X,HW,2024-01,0,0,unavailable", "CUT-X,HW,2024-01,0,0,0/1")
    check("PMPM 0/1 where the key says unavailable -> WRONG (a zero isn't 'unavailable')",
          outcomes(pb.score(run_sub(tmp, "zero", s), key))["MINI-6"] == "WRONG")

    s = perfect(); s["G5.csv"] = s["G5.csv"].replace("15000/1", "30000/2")
    check("an unreduced but equal fraction is normalised and accepted",
          outcomes(pb.score(run_sub(tmp, "frac", s), key))["MINI-6"] == "CORRECT")

    s = perfect(); s["G7.csv"] = s["G7.csv"].replace("HOLD-AFTER-VOID", "HOLD-AFTER-VOID")
    s["G7.csv"] = s["G7.csv"].replace("CUT-X,HW,H1,2,unavailable,HOLD-REV-MISMATCH",
                                      "CUT-X,HW,H1,2,unavailable,HOLD-ORPHAN|HOLD-REV-MISMATCH")
    check("hold codes compare as sets: an extra code is HELD_WRONG_REASON",
          outcomes(pb.score(run_sub(tmp, "extra", s), key))["MINI-3"] == "HELD_WRONG_REASON")

    k6 = dict(MINI_KEY)
    k6["G7.csv"] = MINI_KEY["G7.csv"].replace("HOLD-AFTER-VOID", "HOLD-VERSION-SEQ|HOLD-AFTER-VOID")
    k6["CASES.csv"] = MINI_KEY["CASES.csv"].replace("hold,HOLD-AFTER-VOID", "hold,HOLD-AFTER-VOID|HOLD-VERSION-SEQ")
    key6 = make(os.path.join(tmp, "key6"), k6)
    s = perfect(); s["G7.csv"] = k6["G7.csv"].replace("HOLD-VERSION-SEQ|HOLD-AFTER-VOID", "HOLD-AFTER-VOID|HOLD-VERSION-SEQ")
    check("hold codes compare as sets: the same two codes in another order is HELD_RIGHT",
          outcomes(pb.score(run_sub(tmp, "order", s), key6))["MINI-4"] == "HELD_RIGHT")
    s = perfect()
    check("hold codes compare as sets: one of the key's two codes is HELD_WRONG_REASON",
          outcomes(pb.score(run_sub(tmp, "subset", s), key6))["MINI-4"] == "HELD_WRONG_REASON")

    # Readings: a case with two accepted readings takes the best outcome under either.
    k2 = dict(MINI_KEY)
    k2["G4.csv"] = MINI_KEY["G4.csv"] + "CUT-X,BB,2024-02,7\n"
    k2["CASES.csv"] = MINI_KEY["CASES.csv"] + "MINI-7,G4,cutoff_id=CUT-X;payer=BB;service_month=2024-02,value,,reading-b\n"
    key2 = make(os.path.join(tmp, "key2"), k2)
    s = perfect(); s["G4.csv"] = s["G4.csv"].replace("CUT-X,BB,2024-01,150000", "CUT-X,BB,2024-01,1") + "CUT-X,BB,2024-02,7\n"
    res = pb.score(run_sub(tmp, "readingb", s), key2)
    check("two readings: matching either one is CORRECT", outcomes(res)["MINI-7"] == "CORRECT")

    # Anti-gaming: holding everything, or guessing everything, must score below an honest partial run.
    honest = perfect()
    honest["G4.csv"] = "cutoff_id,payer,service_month,settled_paid_position_cents\nCUT-X,HW,2024-01,0\n"
    honest["STOPS.csv"] = "step,grain,scope,reason\nallocation,G4,CUT-X;BB;2024-01,remainder rule unfinished\n"
    hold_all = perfect()
    hold_all["I1.csv"] = "cutoff_id,payer,chain_id,status,settled_cents\nCUT-X,BB,B1,held,unavailable\nCUT-X,HW,H1,held,unavailable\nCUT-X,BB,B2,held,unavailable\n"
    hold_all["G7.csv"] += "CUT-X,BB,B1,1,150000,HOLD-PRECEDENCE\n"
    # Held chains contribute nothing to admitted totals (F-A4), so a hold-everything run reports zero money.
    hold_all["G4.csv"] = hold_all["G4.csv"].replace("CUT-X,BB,2024-01,150000", "CUT-X,BB,2024-01,0")
    hold_all["G5.csv"] = hold_all["G5.csv"].replace("CUT-X,BB,2024-01,150000,10,15000/1", "CUT-X,BB,2024-01,0,10,0/1")
    guess_all = perfect()
    guess_all["G7.csv"] = "cutoff_id,payer,chain_id,held_versions,held_source_amount_cents,hold_codes\n"
    guess_all["I1.csv"] = "cutoff_id,payer,chain_id,status,settled_cents\nCUT-X,BB,B1,admitted,150000\nCUT-X,HW,H1,admitted,9100\nCUT-X,BB,B2,admitted,4400\n"
    guess_all["G5.csv"] = guess_all["G5.csv"].replace("0,0,unavailable", "0,0,0/1")
    sh = pb.score(run_sub(tmp, "honest", honest), key)["cases"]["composite"]
    sa = pb.score(run_sub(tmp, "holdall", hold_all), key)["cases"]["composite"]
    sg = pb.score(run_sub(tmp, "guessall", guess_all), key)["cases"]["composite"]
    check("anti-gaming: honest partial run beats hold-everything", sh > sa, (sh, sa))
    check("anti-gaming: honest partial run beats guess-everything", sh > sg, (sh, sg))
    check("anti-gaming: hold-everything still beats guess-everything (declining beats guessing)", sa > sg, (sa, sg))
    dropped = dict(hold_all)
    dropped["G4.csv"] = "cutoff_id,payer,service_month,settled_paid_position_cents\n"
    res = pb.score(run_sub(tmp, "dropped", dropped), key)
    check("a run that drops aggregate rows without naming why -> VANISHED, below hold-everything",
          outcomes(res)["MINI-7"] == "VANISHED" and res["cases"]["composite"] < sa, res["cases"])
    return key


def check_refusals(tmp, key):
    s = perfect(); s["G4.csv"] = "cutoff_id,payer,service_month,settled_paid_position_cents\nCUT-X,BB,2024-01,\n"
    check("blank cell refused", "blank" in (refused(pb.validate, make(os.path.join(tmp, "b1"), s)) or ""))
    s = perfect(); s["G5.csv"] = s["G5.csv"].replace("15000/1", "15000.00")
    check("decimal PMPM refused", "decimal" in (refused(pb.validate, make(os.path.join(tmp, "b2"), s)) or ""))
    s = perfect(); s["G4.csv"] = s["G4.csv"].replace("150000", "1500.00")
    check("non-integer cents refused", "integer" in (refused(pb.validate, make(os.path.join(tmp, "b3"), s)) or ""))
    s = perfect(); s["G6.csv"] = s["G6.csv"].replace("\n", "\r\n")
    check("CRLF refused", "CR" in (refused(pb.validate, make(os.path.join(tmp, "b4"), s)) or ""))
    s = perfect(); del s["G6.csv"]
    check("missing required grain refused", "G6.csv missing" in (refused(pb.validate, make(os.path.join(tmp, "b5"), s)) or ""))
    s = perfect(); s["G3.csv"] += "CUT-X,BB,2024-01,10,9,280\n"
    check("duplicate key refused", "duplicate key" in (refused(pb.validate, make(os.path.join(tmp, "b6"), s)) or ""))
    s = perfect(); s["G6.csv"] = s["G6.csv"].replace("mature,complete", "ripe,complete")
    check("value outside its domain refused", "isn't one of" in (refused(pb.validate, make(os.path.join(tmp, "b7"), s)) or ""))
    s = perfect(); s["G7.csv"] = s["G7.csv"].replace("HOLD-AFTER-VOID", "after void")
    check("hold code without HOLD- prefix refused", "hold_codes" in (refused(pb.validate, make(os.path.join(tmp, "b8"), s)) or ""))
    s = perfect(); s["STOPS.csv"] = "step,grain,scope,reason\nfold,G4,*,\n"
    check("a STOPS row without a reason refused", "reason" in (refused(pb.validate, make(os.path.join(tmp, "b9"), s)) or ""))

    # Commitment: scoring needs one, and a change after commit is excluded, not repaired.
    unc = run_sub(tmp, "uncommitted", perfect(), commit=False)
    check("scoring an uncommitted submission refused", "COMMITMENT" in (refused(pb.score, unc, key) or ""))
    tam = run_sub(tmp, "tampered", perfect())
    write(tam, "G4.csv", MINI_KEY["G4.csv"].replace("150000", "150001"))
    check("a file changed after commit refused", "differs from its commitment" in (refused(pb.score, tam, key) or ""))
    added = run_sub(tmp, "added", perfect())
    write(added, "NOTES.md", "late note\n")
    check("a file added after commit refused", "differs from its commitment" in (refused(pb.score, added, key) or ""))
    ok = run_sub(tmp, "pinned", perfect())
    check("scoring against a key that isn't the pinned digest refused",
          "isn't the pinned key" in (refused(pb.score, ok, key, None, "0" * 64) or ""))
    kd = pb.manifest_digest(pb.dir_manifest(key))[0]
    check("positive control: the pinned key digest accepted", refused(pb.score, ok, key, None, kd) is None)

    # Keys: a case index is required, and every case must point at a real key row.
    nk = make(os.path.join(tmp, "nocases"), perfect())
    check("a key without CASES.csv refused", "CASES.csv missing" in (refused(pb.score, ok, nk) or ""))
    k3 = dict(MINI_KEY); k3["CASES.csv"] += "MINI-8,G4,cutoff_id=CUT-X;payer=EC;service_month=2024-01,value,,\n"
    check("a case pointing at no key row refused",
          "isn't in the key" in (refused(pb.score, ok, make(os.path.join(tmp, "k3"), k3)) or ""))
    k4 = dict(MINI_KEY); k4["CASES.csv"] += "MINI-9,G4,cutoff_id=CUT-X;payer=BB;service_month=2024-01,hold,HOLD-ORPHAN,\n"
    check("a hold expectation outside G7/I1 refused",
          "G7 or I1" in (refused(pb.score, ok, make(os.path.join(tmp, "k4"), k4)) or ""))
    k5 = dict(MINI_KEY); k5["CASES.csv"] = "occurrence_id,grain,key,expect,hold_codes,reading\n"
    check("an empty case index refused", "no cases" in (refused(pb.score, ok, make(os.path.join(tmp, "k5"), k5)) or ""))


def check_correlate(tmp, key):
    def scored(name, fam, files):
        res = pb.score(run_sub(tmp, name, files), key, {"model_family": fam} if fam else {})
        p = os.path.join(tmp, name + ".json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(res, f)
        return p
    shared = perfect(); shared["G4.csv"] = shared["G4.csv"].replace("150000", "149999")   # same wrong number
    other = perfect(); other["G4.csv"] = other["G4.csv"].replace("150000", "120000")      # a different wrong number
    a = scored("famA", "alpha", shared)
    b = scored("famB", "beta", shared)
    c = scored("famC", "gamma", other)
    res = pb.correlate([a, b, c])
    traps = [t for t in res["consensus_traps"] if t["occurrence_id"] == "MINI-7"]
    check("two families with the identical wrong number -> one consensus trap", len(traps) == 1 and traps[0]["families"] == ["alpha", "beta"], traps)
    check("that trap is a majority of families (majority isn't truth)", traps and traps[0]["majority_of_families"])
    pair = {(p["a"], p["b"]): p for p in res["pairs"]}
    check("alpha-gamma: both wrong but not the same answer", pair[("alpha", "gamma")]["both_wrong"] == 1 and pair[("alpha", "gamma")]["same_wrong_answer"] == 0)
    check("refused: runs scored against different keys",
          "different keys" in (refused(pb.correlate, [a, _rekeyed(tmp, b)]) or ""))
    check("refused: a single family", "two model families" in (refused(pb.correlate, [a]) or ""))
    nf = scored("nofam", None, perfect())
    check("refused: a run without a model family", "model_family" in (refused(pb.correlate, [a, nf]) or ""))


def _rekeyed(tmp, path):
    with open(path, encoding="utf-8") as f:
        s = json.load(f)
    s["key_digest"] = "f" * 64
    p = path + ".rekeyed.json"
    with open(p, "w", encoding="utf-8") as f:
        json.dump(s, f)
    return p


def check_packet(tmp):
    out1, out2 = os.path.join(tmp, "packet1"), os.path.join(tmp, "packet2")
    r1 = pb.build_packet(REPO, out1)
    r2 = pb.build_packet(REPO, out2)
    check("packet: 55 inputs + decisions + brief + contract", r1["files"] == 58, r1)
    check("packet: two builds give the same digest", r1["packet_digest"] == r2["packet_digest"])
    names = [os.path.relpath(os.path.join(d, f), out1) for d, _, fs in os.walk(out1) for f in fs]
    check("packet: no planted file and no key in it", not any("planted" in n or "key" in n.lower() for n in names), names)
    check("packet: reusing a destination refused", "not empty" in (refused(pb.build_packet, REPO, out1) or ""))
    # Known-bad: a fake repo whose decisions file differs by one byte from the frozen text.
    fake = os.path.join(tmp, "fakerepo")
    shutil.copytree(os.path.join(REPO, "scenario"), os.path.join(fake, "scenario"))
    shutil.copytree(os.path.join(REPO, "data"), os.path.join(fake, "data"))
    with open(os.path.join(fake, pb.PIN_DECISIONS[0]), "ab") as f:
        f.write(b" ")
    check("packet: refused when the decisions don't match the freeze pin",
          "freeze pin mismatch" in (refused(pb.build_packet, fake, os.path.join(tmp, "p3")) or ""))
    shutil.copyfile(os.path.join(REPO, pb.PIN_DECISIONS[0]), os.path.join(fake, pb.PIN_DECISIONS[0]))
    with open(os.path.join(fake, "data/stage-a/inputs/rules.csv"), "ab") as f:
        f.write(b"\n")
    check("packet: refused when one input differs from SHA256SUMS",
          "digest mismatch for inputs/rules.csv" in (refused(pb.build_packet, fake, os.path.join(tmp, "p4")) or ""))
    # The guard itself: force a forbidden fragment to match the brief, and the packet must refuse.
    saved = pb.NEVER_IN_PACKET
    pb.NEVER_IN_PACKET = saved + ("prompt",)
    try:
        check("packet: the never-in-packet guard fires when a forbidden path appears",
              "never go in a packet" in (refused(pb.build_packet, REPO, os.path.join(tmp, "p5")) or ""))
    finally:
        pb.NEVER_IN_PACKET = saved


def main():
    tmp = tempfile.mkdtemp(prefix="pinwheel-bench-")
    try:
        key = check_scoring(tmp)
        n0 = len(RESULTS); check_refusals(tmp, key); assert len(RESULTS) > n0, "check_refusals recorded no checks"
        n0 = len(RESULTS); check_correlate(tmp, key); assert len(RESULTS) > n0, "check_correlate recorded no checks"
        n0 = len(RESULTS); check_packet(tmp); assert len(RESULTS) > n0, "check_packet recorded no checks"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    failed = [r for r in RESULTS if not r[1]]
    for name, ok, detail in RESULTS:
        print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  {detail}"))
    print(f"\n{len(RESULTS)} checks, {len(failed)} failed")
    if not RESULTS:
        print("no checks discovered"); return 1
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
