# SPDX-License-Identifier: Apache-2.0
"""Audit 3 (2026-12-26, Antigravity P0-11 and P1-15i): the three scoring gaps and the two loose reads in
pinwheel_bench.py, each as a known-bad input the harness must now reject. Same invented MINI key as
test_pinwheel_bench.py; run `python test_audit3_pinwheel.py`."""
import json, os, shutil, sys, tempfile
import pinwheel_bench as pb
from test_pinwheel_bench import MINI_KEY, check, make, outcomes, perfect, refused, run_sub, RESULTS


def main():
    tmp = tempfile.mkdtemp(prefix="pinwheel-a3-")
    try:
        key = make(os.path.join(tmp, "key"), MINI_KEY)

        # P0-11.1: a G7 row must not mask an I1 that admits the held chain, and G7's own values are compared.
        s = perfect()
        s["I1.csv"] = s["I1.csv"].replace("CUT-X,BB,B2,held,unavailable", "CUT-X,BB,B2,admitted,999999")
        res = pb.score(run_sub(tmp, "i1_admits", s), key)
        check("hold case: I1 admits while G7 holds -> WRONG", outcomes(res)["MINI-4"] == "WRONG", outcomes(res))
        check("hold case: that contradiction fails the no-wrong gate", res["gate"]["no_wrong"] is False)
        s = perfect()
        s["G7.csv"] = s["G7.csv"].replace("CUT-X,BB,B2,1,4400,HOLD-AFTER-VOID", "CUT-X,BB,B2,99,999999,HOLD-AFTER-VOID")
        res = pb.score(run_sub(tmp, "g7_values", s), key)
        check("hold case: right code but wrong held versions and amount -> WRONG", outcomes(res)["MINI-4"] == "WRONG", outcomes(res))
        check("positive control: the key's own G7 row is HELD_RIGHT",
              outcomes(pb.score(run_sub(tmp, "g7_ok", perfect()), key))["MINI-4"] == "HELD_RIGHT")

        # P0-11.2: an omitted optional file is not a vanish.
        s = perfect(); del s["I1.csv"]
        res = pb.score(run_sub(tmp, "no_i1", s), key)
        check("omitted optional I1.csv -> not VANISHED", outcomes(res)["MINI-5"] != "VANISHED", outcomes(res))
        check("omitted optional I1.csv passes the no-vanish gate", res["gate"]["no_vanished"] is True, res["gate"])
        s = perfect(); s["I1.csv"] = "cutoff_id,payer,chain_id,status,settled_cents\nCUT-X,HW,H1,held,unavailable\n"
        check("an I1.csv that is there but lacks the row -> still VANISHED",
              outcomes(pb.score(run_sub(tmp, "i1_row_gone", s), key))["MINI-5"] == "VANISHED")

        # P0-11.3: header-only grains plus a wildcard STOPS.csv must not pass the gates.
        empty = {g + ".csv": MINI_KEY[g + ".csv"].split("\n", 1)[0] + "\n" for g in pb.REQUIRED}
        empty["STOPS.csv"] = "step,grain,scope,reason\n" + "".join(
            "everything,%s,*,did not try\n" % g for g in pb.REQUIRED + ("I1",))
        res = pb.score(run_sub(tmp, "all_stopped", empty), key)
        check("everything named as failed: all cases FAILED_NAMED", set(outcomes(res).values()) == {"FAILED_NAMED"}, outcomes(res))
        check("everything named as failed does not pass the gates", not all(res["gate"].values()), res["gate"])
        check("positive control: a perfect run passes every gate",
              all(pb.score(run_sub(tmp, "perfect_gates", perfect()), key)["gate"].values()))

        # P1-15i: 'unavailable' only where the contract allows it.
        s = perfect(); s["G4.csv"] = s["G4.csv"].replace("150000", "unavailable")
        check("unavailable in an integer cents field outside the contract refused",
              "unavailable" in (refused(pb.validate, make(os.path.join(tmp, "u1"), s)) or ""))
        s = perfect(); s["G3.csv"] = s["G3.csv"].replace("10,9,280", "unavailable,9,280")
        check("unavailable member months refused", "unavailable" in (refused(pb.validate, make(os.path.join(tmp, "u2"), s)) or ""))
        s = perfect(); s["I1.csv"] = s["I1.csv"].replace("CUT-X,BB,B1,admitted,150000", "CUT-X,BB,B1,admitted,unavailable")
        check("unavailable settled_cents on an admitted chain refused",
              "unavailable" in (refused(pb.validate, make(os.path.join(tmp, "u3"), s)) or ""))
        check("positive control: unavailable settled_cents on a held chain accepted",
              refused(pb.validate, make(os.path.join(tmp, "u4"), perfect())) is None)

        # P1-15i: two families that both vanish a case have not given the same wrong answer.
        def scored(name, fam, files):
            r = pb.score(run_sub(tmp, name, files), key, {"model_family": fam})
            p = os.path.join(tmp, name + ".json")
            with open(p, "w", encoding="utf-8") as f:
                json.dump(r, f)
            return p
        gone = perfect(); gone["G4.csv"] = "cutoff_id,payer,service_month,settled_paid_position_cents\nCUT-X,HW,2024-01,0\n"
        res = pb.correlate([scored("va", "alpha", gone), scored("vb", "beta", gone)])
        pair = res["pairs"][0]
        check("both vanished: counted as both wrong", pair["both_wrong"] == 1, pair)
        check("both vanished: not the same wrong answer", pair["same_wrong_answer"] == 0, pair)
        check("both vanished: no consensus trap", not [t for t in res["consensus_traps"] if t["occurrence_id"] == "MINI-7"], res["consensus_traps"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    failed = [r for r in RESULTS if not r[1]]
    for name, ok, detail in RESULTS:
        print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  {detail}"))
    print(f"\n{len(RESULTS)} checks, {len(failed)} failed")
    return 1 if failed or not RESULTS else 0


if __name__ == "__main__":
    sys.exit(main())
