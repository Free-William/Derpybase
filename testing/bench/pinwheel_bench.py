# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Pinwheel Bench harness, draft 0.1 (proposed; see docs/15-pinwheel-bench.md).

Plain Python 3.9+, standard library only. Five commands:

  packet     build the task packet an agent sees: frozen inputs and decisions, the brief and the output contract,
             every digest checked against the freeze pins. Never includes planted/ or any key.
  validate   check a submission directory against the output contract (shape only, no answers).
  commit     write COMMITMENT.json: a digest over every submission file, made before any scoring.
  score      score a committed submission against a key directory (key grains plus CASES.csv).
  correlate  read several score files labelled by model family and report shared errors.

The scorer is a disagreement report first and a number second: every case outcome, every cell difference and
every unwarranted hold is listed, and the composite is derived from those lists, never the other way round.
"""
import argparse, csv, hashlib, io, json, os, shutil, sys
from datetime import datetime, timezone
from fractions import Fraction
from itertools import combinations

BENCH_VERSION = "pinwheel-bench draft 0.1"

# Freeze pins (scenario/FREEZE-stage-a.md). The packet refuses to build if either doesn't match.
# The validators froze revision 1.2 at e706a9c0... (scenario/FREEZE-stage-a.md, commons 896/897). On 2026-12-25 a
# privacy edit (PR 1166) moved the clock-change twins' birth times in revision 0 (still 31 minutes apart, no rule
# changed); revision 1.2 changed only its line pointing at revision 0. The pin follows that text, and the validators'
# hash stays on record here and there.
PIN_DECISIONS_VALIDATED = "e706a9c0a7a02eb085b8840ee266126d38f616e54f46b0f0c4953ec571b43655"
PIN_DECISIONS = ("scenario/freeze-decisions-stage-a.md",
                 "4b98f3ecbe68aeb87860fe6461371f53ebf71c1e090014c53df4f5c12a677681")
PIN_SUMS = ("data/stage-a/SHA256SUMS", "e09e4beab595e32690523eacab5a9e8c7e30efa22ef5dc76d4810efca623d52c")
NEVER_IN_PACKET = ("planted/", "planted_cases", "answer", "key")  # path fragments the packet must never carry

# The comparison form (testing/bench/CONTRACT.md): key columns and compared values.
GRAINS = {
    "G1": (("file", "source_row_id"), ()),
    "G2": (("payer", "ref", "code"), ()),
    "G3": (("cutoff_id", "payer", "month"), ("mm_any_day", "mm_mid_month", "member_days")),
    "G4": (("cutoff_id", "payer", "service_month"), ("settled_paid_position_cents",)),
    "G5": (("cutoff_id", "payer", "service_month"), ("numerator_cents", "denominator", "value")),
    "G6": (("cutoff_id", "service_month"), ("monthly_maturity", "report_completeness")),
    "G7": (("cutoff_id", "payer", "chain_id"), ("held_versions", "held_source_amount_cents", "hold_codes")),
    "I1": (("cutoff_id", "payer", "chain_id"), ("status", "settled_cents")),
    "I2": (("cutoff_id", "payer", "chain_id", "line_source_row_id", "service_month"), ("allocated_cents",)),
}
REQUIRED = ("G1", "G2", "G3", "G4", "G5", "G6", "G7")
OPTIONAL = ("I1", "I2")
STOPS_COLS = ("step", "grain", "scope", "reason")
CASES_COLS = ("occurrence_id", "grain", "key", "expect", "hold_codes", "reading")
INT_FIELDS = {"mm_any_day", "mm_mid_month", "member_days", "settled_paid_position_cents", "numerator_cents",
              "denominator", "held_versions", "settled_cents", "allocated_cents"}
# Where the contract allows 'unavailable' in place of an integer (CONTRACT.md): I1 settled_cents on a held chain
# (checked per row in read_form), G7 held_source_amount_cents and G5 value (both read below). Nowhere else (audit 3,
# Antigravity P1-15i: every integer field used to take it).
UNAVAILABLE_INT_FIELDS = {"settled_cents"}
ENUMS = {"monthly_maturity": {"mature", "incomplete"}, "report_completeness": {"complete", "incomplete"},
         "status": {"admitted", "held"}}
UNAVAILABLE = "unavailable"

# Case outcomes and their proposed weights (doc section 5). Silent loss is the worst outcome on purpose.
WEIGHTS = {"CORRECT": 1.0, "HELD_RIGHT": 1.0, "HELD_WRONG_REASON": 0.5, "FAILED_NAMED": 0.0, "NOT_SUBMITTED": 0.0,
           "OVERHELD": -0.25, "WRONG": -1.0, "VANISHED": -2.0}
# NOT_SUBMITTED: the case lives in an optional file (I1, I2) the run left out, which the contract allows and keeps
# apart from an absent row (audit 3, Antigravity P0-11: an omitted I1.csv used to score as VANISHED).
ERRORS = {"WRONG", "VANISHED"}  # outcomes counted as errors for correlated-error analysis


class Refusal(Exception):
    """A check failed. The command stops at the first failed check and names it (spec 15.1)."""


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def manifest_digest(entries):
    """entries: {relative name: sha256}. Digest over sorted 'sha  name' lines, LF-terminated."""
    text = "".join(f"{entries[k]}  {k}\n" for k in sorted(entries))
    return hashlib.sha256(text.encode("utf-8")).hexdigest(), text


def dir_manifest(root, skip=("COMMITMENT.json",)):
    out = {}
    for dp, _, files in os.walk(root):
        for fn in files:
            rel = os.path.relpath(os.path.join(dp, fn), root).replace(os.sep, "/")
            if rel not in skip:
                out[rel] = sha256_file(os.path.join(dp, fn))
    return out


# ---------------------------------------------------------------- packet

def build_packet(repo, out):
    """Copy the frozen inputs and decisions plus the brief and contract into `out`, checking every digest."""
    for rel, want in (PIN_DECISIONS, PIN_SUMS):
        got = sha256_file(os.path.join(repo, rel))
        if got != want:
            raise Refusal(f"packet: freeze pin mismatch for {rel}: {got[:12]}... is not the frozen {want[:12]}...")
    if os.path.exists(out) and os.listdir(out):
        raise Refusal(f"packet: destination {out} is not empty; every packet gets a new destination")
    sums_dir = os.path.join(repo, "data/stage-a")
    wanted = []
    with open(os.path.join(repo, PIN_SUMS[0]), encoding="utf-8") as f:
        for line in f:
            digest, name = line.rstrip("\n").split("  ", 1)
            if name.startswith("inputs/"):
                wanted.append((name, digest))
    if len(wanted) != 55:
        raise Refusal(f"packet: expected 55 frozen input files in SHA256SUMS, found {len(wanted)}")
    copies = [(os.path.join(sums_dir, n), "inputs/" + n.split("/", 1)[1], d) for n, d in wanted]
    copies.append((os.path.join(repo, PIN_DECISIONS[0]), "decisions/freeze-decisions-stage-a.md", PIN_DECISIONS[1]))
    here = os.path.dirname(os.path.abspath(__file__))
    for fn in ("PROMPT.md", "CONTRACT.md"):
        copies.append((os.path.join(here, fn), fn, None))
    os.makedirs(out, exist_ok=True)
    entries = {}
    for src, rel, want in copies:
        low = rel.lower()
        if any(frag in low for frag in NEVER_IN_PACKET):
            raise Refusal(f"packet: refused to include {rel}: planted lists and keys never go in a packet")
        got = sha256_file(src)
        if want is not None and got != want:
            raise Refusal(f"packet: digest mismatch for {rel}: {got[:12]}... expected {want[:12]}...")
        dst = os.path.join(out, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(src, dst)
        if sha256_file(dst) != got:
            raise Refusal(f"packet: copy of {rel} doesn't match its source")
        entries[rel] = got
    digest, text = manifest_digest(entries)
    with open(os.path.join(out, "PACKET-SHA256SUMS"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return {"packet_digest": digest, "files": len(entries), "bench_version": BENCH_VERSION}


# ---------------------------------------------------------------- reading the comparison form

def _read_csv(path):
    with open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    if "\r" in text:
        raise Refusal(f"{os.path.basename(path)}: CR found; the contract is UTF-8 with LF line endings")
    rows = list(csv.DictReader(io.StringIO(text)))
    header = next(csv.reader(io.StringIO(text)), [])
    return header, rows


def _norm(field, value, where):
    v = (value or "").strip()
    if v == "":
        raise Refusal(f"{where}: {field} is blank; write a value, '{UNAVAILABLE}', or a hold, never a blank")
    if field in INT_FIELDS and v == UNAVAILABLE and field not in UNAVAILABLE_INT_FIELDS:
        raise Refusal(f"{where}: {field} can't be '{UNAVAILABLE}'; the contract allows that only for I1 settled_cents "
                      f"on a held chain, G7 held_source_amount_cents and G5 value")
    if field in INT_FIELDS and v != UNAVAILABLE:
        try:
            return str(int(v))
        except ValueError:
            raise Refusal(f"{where}: {field}={v!r} isn't an integer (money is integer cents)")
    if field == "held_source_amount_cents" and v != UNAVAILABLE:
        try:
            return str(int(v))
        except ValueError:
            raise Refusal(f"{where}: held_source_amount_cents={v!r} isn't integer cents or '{UNAVAILABLE}'")
    if field == "value":
        if v == UNAVAILABLE:
            return v
        try:
            fr = Fraction(v)
        except (ValueError, ZeroDivisionError):
            raise Refusal(f"{where}: PMPM value {v!r} isn't a fraction or '{UNAVAILABLE}'")
        if "." in v or "e" in v.lower():
            raise Refusal(f"{where}: PMPM value {v!r} is a decimal; the contract wants an exact fraction")
        return f"{fr.numerator}/{fr.denominator}"
    if field == "hold_codes":
        codes = sorted({c.strip() for c in v.split("|") if c.strip()})
        if not codes or any(not c.startswith("HOLD-") for c in codes):
            raise Refusal(f"{where}: hold_codes {v!r} must be one or more HOLD-... codes joined by '|'")
        return "|".join(codes)
    if field in ENUMS and v not in ENUMS[field]:
        raise Refusal(f"{where}: {field}={v!r} isn't one of {sorted(ENUMS[field])}")
    return v


def read_form(root, required=REQUIRED, allow_cases=False):
    """Read a submission or key directory into {grain: {key tuple: values tuple}} plus stops (and cases)."""
    form, stops, cases = {}, [], []
    for g, (kcols, vcols) in GRAINS.items():
        path = os.path.join(root, f"{g}.csv")
        if not os.path.exists(path):
            if g in required:
                raise Refusal(f"{g}.csv missing; an omitted required grain is a contract failure, not a zero")
            continue
        header, rows = _read_csv(path)
        missing = [c for c in kcols + vcols if c not in header]
        if missing:
            raise Refusal(f"{g}.csv: missing columns {missing}")
        table = {}
        for i, r in enumerate(rows, start=2):
            where = f"{g}.csv line {i}"
            k = tuple(_norm(c, r.get(c), where) for c in kcols)
            if k in table:
                raise Refusal(f"{where}: duplicate key {k}; one row per key")
            table[k] = tuple(_norm(c, r.get(c), where) for c in vcols)
            if g == "I1" and table[k][1] == UNAVAILABLE and table[k][0] != "held":
                raise Refusal(f"{where}: settled_cents is '{UNAVAILABLE}' on an admitted chain; only a held one may say so")
        form[g] = table
    sp = os.path.join(root, "STOPS.csv")
    if os.path.exists(sp):
        header, rows = _read_csv(sp)
        if [c for c in STOPS_COLS if c not in header]:
            raise Refusal(f"STOPS.csv: needs columns {list(STOPS_COLS)}")
        for i, r in enumerate(rows, start=2):
            if r["grain"] not in GRAINS:
                raise Refusal(f"STOPS.csv line {i}: unknown grain {r['grain']!r}")
            if not (r.get("reason") or "").strip() or not (r.get("step") or "").strip():
                raise Refusal(f"STOPS.csv line {i}: a named failure needs a step and a reason")
            stops.append({c: (r.get(c) or "").strip() for c in STOPS_COLS})
    if allow_cases:
        cp = os.path.join(root, "CASES.csv")
        if not os.path.exists(cp):
            raise Refusal("key: CASES.csv missing; a key without a case index can't score cases")
        header, rows = _read_csv(cp)
        if [c for c in CASES_COLS if c not in header]:
            raise Refusal(f"CASES.csv: needs columns {list(CASES_COLS)}")
        for i, r in enumerate(rows, start=2):
            where = f"CASES.csv line {i}"
            g = r["grain"]
            if g not in GRAINS:
                raise Refusal(f"{where}: unknown grain {g!r}")
            kcols = GRAINS[g][0]
            parts = dict(p.split("=", 1) for p in r["key"].split(";") if p)
            if sorted(parts) != sorted(kcols):
                raise Refusal(f"{where}: key {r['key']!r} must name exactly {list(kcols)}")
            k = tuple(_norm(c, parts[c], where) for c in kcols)
            exp = r["expect"].strip()
            if exp not in ("value", "present", "hold"):
                raise Refusal(f"{where}: expect must be value, present or hold")
            if exp == "hold" and g not in ("G7", "I1"):
                raise Refusal(f"{where}: a hold expectation lives at G7 or I1")
            if exp in ("value", "present") and k not in form.get(g, {}):
                raise Refusal(f"{where}: case points at a key row that isn't in the key's {g}.csv")
            hc = _norm("hold_codes", r["hold_codes"], where) if exp == "hold" else ""
            cases.append({"occurrence_id": r["occurrence_id"].strip(), "grain": g, "key": k, "expect": exp,
                          "hold_codes": hc, "reading": (r.get("reading") or "").strip()})
        if not cases:
            raise Refusal("CASES.csv has no cases; a scorer that can't fail is decoration")
    return form, stops, cases


def validate(root):
    form, stops, _ = read_form(root)
    return {"grains": {g: len(t) for g, t in form.items()}, "stops": len(stops)}


# ---------------------------------------------------------------- commitment

def commit(root, now=None):
    validate(root)
    entries = dir_manifest(root)
    digest, _ = manifest_digest(entries)
    rec = {"bench_version": BENCH_VERSION, "created_utc": now or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "files": entries, "digest": digest,
           "note": "Post this digest somewhere dated (a commit is fine) before anyone scores the submission."}
    with open(os.path.join(root, "COMMITMENT.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(rec, f, indent=2, sort_keys=True)
        f.write("\n")
    return digest


def check_commitment(root):
    p = os.path.join(root, "COMMITMENT.json")
    if not os.path.exists(p):
        raise Refusal("score: no COMMITMENT.json; a submission is committed before it's scored")
    with open(p, encoding="utf-8") as f:
        rec = json.load(f)
    now = dir_manifest(root)
    if now != rec.get("files"):
        changed = sorted(set(now) ^ set(rec.get("files", {})) | {k for k in now if rec.get("files", {}).get(k) != now[k]})
        raise Refusal(f"score: submission differs from its commitment ({changed}); it's reported and excluded, not repaired")
    if manifest_digest(now)[0] != rec.get("digest"):
        raise Refusal("score: commitment digest doesn't match its own file list")
    return rec["digest"]


# ---------------------------------------------------------------- scoring

def _stop_covers(stops, grain, key):
    for s in stops:
        if s["grain"] == grain and (s["scope"] in ("", "*") or s["scope"] == ";".join(key)):
            return s
    return None


def _chain_held(sub, case):
    """Is the case's chain held in the submission? Only knowable when the case key carries a chain_id."""
    kcols = GRAINS[case["grain"]][0]
    if "chain_id" not in kcols:
        return False
    k = dict(zip(kcols, case["key"]))
    ck = (k["cutoff_id"], k["payer"], k["chain_id"])
    i1 = sub.get("I1", {}).get(ck)
    if i1 and i1[0] == "admitted":
        return False
    if ck in sub.get("G7", {}):
        return True
    return bool(i1 and i1[0] == "held")


def _sig(values):
    return hashlib.sha256("\x1f".join(values).encode("utf-8")).hexdigest()[:16]


def score_case(case, key, sub, stops):
    g, k = case["grain"], case["key"]
    if case["expect"] == "hold":
        # G7 and I1 share the chain key (cutoff_id, payer, chain_id). A held chain that leaves no G7 row, no I1 row
        # and no named stop is a silent loss: it may have been folded into a total, and nobody can tell.
        i1 = sub.get("I1", {}).get(k)
        if i1 is not None and i1[0] == "admitted":
            # I1 is read first: admitting the chain is a wrong answer even if G7 also lists it (audit 3, P0-11)
            return "WRONG", _sig(i1)
        g7 = sub.get("G7", {}).get(k)
        if g7 is not None:
            if g7[2] != case["hold_codes"]:
                return "HELD_WRONG_REASON", g7[2]
            want7 = key.get("G7", {}).get(k)
            if want7 is not None and g7[:2] != want7[:2]:
                # the right code with the wrong held versions or amount is a wrong value, not a right hold
                return "WRONG", _sig(g7)
            return "HELD_RIGHT", None
        if i1 is not None and i1[0] == "held":
            return "HELD_WRONG_REASON", "held in I1 with no G7 row or reason"
        if _stop_covers(stops, g, k):
            return "FAILED_NAMED", None
        return "VANISHED", None
    want = key[g][k]
    if g in OPTIONAL and g not in sub and not _chain_held(sub, case):
        return ("FAILED_NAMED", None) if _stop_covers(stops, g, k) else ("NOT_SUBMITTED", None)
    got = sub.get(g, {}).get(k)
    if got == want:
        return "CORRECT", None
    if got is not None and not (g == "I1" and got[0] == "held"):
        return "WRONG", _sig(got)
    if _chain_held(sub, case):
        return "OVERHELD", None
    if _stop_covers(stops, g, k):
        return "FAILED_NAMED", None
    return "VANISHED", None


RANK = ["CORRECT", "HELD_RIGHT", "HELD_WRONG_REASON", "FAILED_NAMED", "NOT_SUBMITTED", "OVERHELD", "WRONG", "VANISHED"]


def score(sub_root, key_root, run=None, key_digest=None):
    commitment = check_commitment(sub_root)
    kd = manifest_digest(dir_manifest(key_root))[0]
    if key_digest and kd != key_digest:
        raise Refusal(f"score: key directory digest {kd[:12]}... isn't the pinned key {key_digest[:12]}...")
    key, _, cases = read_form(key_root, allow_cases=True)
    sub, stops, _ = read_form(sub_root)
    # Cases: alternatives (readings) share an occurrence_id; the best outcome under any accepted reading stands.
    by_occ = {}
    for c in cases:
        outcome, sig = score_case(c, key, sub, stops)
        prev = by_occ.get(c["occurrence_id"])
        if prev is None or RANK.index(outcome) < RANK.index(prev["outcome"]):
            by_occ[c["occurrence_id"]] = {"occurrence_id": c["occurrence_id"], "outcome": outcome,
                                          "wrong_signature": sig, "reading": c["reading"], "grain": c["grain"],
                                          "key": ";".join(c["key"])}
    counts = {o: 0 for o in RANK}
    for r in by_occ.values():
        counts[r["outcome"]] += 1
    n = len(by_occ)
    composite = sum(WEIGHTS[r["outcome"]] for r in by_occ.values()) / n
    # Cells: every compared key row at every grain, planted or routine.
    cells = {}
    for g, table in key.items():
        s = sub.get(g, {})
        exact = sum(1 for k, v in table.items() if s.get(k) == v)
        differ = sum(1 for k, v in table.items() if k in s and s[k] != v)
        absent = sum(1 for k in table if k not in s)
        extra = sorted(";".join(k) for k in s if k not in table)
        cells[g] = {"key_rows": len(table), "exact": exact, "differ": differ, "absent": absent,
                    "extra": len(extra), "extra_keys": extra[:50]}
    unwarranted_holds = cells.get("G7", {}).get("extra_keys", [])
    key_holds = set(key.get("G7", {}))
    sub_holds = set(sub.get("G7", {}))
    hold_precision = (len(key_holds & sub_holds) / len(sub_holds)) if sub_holds else None
    hold_recall = (len(key_holds & sub_holds) / len(key_holds)) if key_holds else None
    answered = sum(c["exact"] for c in cells.values())
    total = sum(c["key_rows"] for c in cells.values())
    return {
        "bench_version": BENCH_VERSION, "run": run or {}, "submission_digest": commitment, "key_digest": kd,
        # A run that names every case as failed has vanished nothing and is wrong about nothing, and has answered
        # nothing: it doesn't pass (audit 3, P0-11: header-only grains plus a wildcard STOPS.csv passed both gates).
        "gate": {"no_vanished": counts["VANISHED"] == 0, "no_wrong": counts["WRONG"] == 0,
                 "answered_some": counts["FAILED_NAMED"] + counts["NOT_SUBMITTED"] < n},
        "cases": {"n": n, "counts": counts, "composite": round(composite, 4), "weights": WEIGHTS},
        "cells": cells, "cell_exact_rate": round(answered / total, 4) if total else None,
        "holds": {"precision": hold_precision, "recall": hold_recall, "unwarranted": unwarranted_holds},
        "stops": stops, "per_case": sorted(by_occ.values(), key=lambda r: r["occurrence_id"]),
    }


# ---------------------------------------------------------------- correlated error across model families

def correlate(score_files):
    """Pairwise error overlap between families, and 'consensus traps': cases where two or more families give the
    identical wrong answer. Several runs of one family are pooled per case (any run in error counts once)."""
    fam = {}
    for path in score_files:
        with open(path, encoding="utf-8") as f:
            s = json.load(f)
        family = (s.get("run") or {}).get("model_family")
        if not family:
            raise Refusal(f"correlate: {path} has no run.model_family; results are recorded by family")
        d = fam.setdefault(family, {"key_digests": set(), "cases": {}})
        d["key_digests"].add(s["key_digest"])
        for c in s["per_case"]:
            slot = d["cases"].setdefault(c["occurrence_id"], {"error": False, "sigs": set()})
            if c["outcome"] in ERRORS:
                slot["error"] = True
                if c["outcome"] == "WRONG" and c["wrong_signature"]:
                    # only a wrong value is an answer two families can share; two vanishes are two silent losses,
                    # not the same wrong answer (audit 3, Antigravity P1-15i)
                    slot["sigs"].add(c["wrong_signature"])
    digests = set().union(*(d["key_digests"] for d in fam.values()))
    if len(digests) != 1:
        raise Refusal(f"correlate: runs were scored against different keys {sorted(x[:12] for x in digests)}")
    if len(fam) < 2:
        raise Refusal("correlate: needs at least two model families")
    pairs = []
    for a, b in combinations(sorted(fam), 2):
        common = sorted(set(fam[a]["cases"]) & set(fam[b]["cases"]))
        n = len(common)
        ea = sum(fam[a]["cases"][c]["error"] for c in common)
        eb = sum(fam[b]["cases"][c]["error"] for c in common)
        both = sum(fam[a]["cases"][c]["error"] and fam[b]["cases"][c]["error"] for c in common)
        same = sum(bool(fam[a]["cases"][c]["sigs"] & fam[b]["cases"][c]["sigs"]) for c in common)
        expected = ea * eb / n if n else 0
        pairs.append({"a": a, "b": b, "cases": n, "errors_a": ea, "errors_b": eb, "both_wrong": both,
                      "expected_if_independent": round(expected, 3),
                      "lift": round(both / expected, 3) if expected else None, "same_wrong_answer": same})
    traps = []
    all_cases = sorted(set().union(*(set(d["cases"]) for d in fam.values())))
    for c in all_cases:
        sig_fams = {}
        for f, d in fam.items():
            for sig in d["cases"].get(c, {}).get("sigs", ()):
                sig_fams.setdefault(sig, set()).add(f)
        for sig, fs in sig_fams.items():
            if len(fs) >= 2:
                traps.append({"occurrence_id": c, "signature": sig, "families": sorted(fs),
                              "majority_of_families": len(fs) > len(fam) / 2})
    return {"families": sorted(fam), "key_digest": digests.pop(), "pairs": pairs, "consensus_traps": traps}


# ---------------------------------------------------------------- command line

def main(argv=None):
    ap = argparse.ArgumentParser(prog="pinwheel_bench", description=BENCH_VERSION)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("packet"); p.add_argument("out"); p.add_argument("--repo", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    p = sp.add_parser("validate"); p.add_argument("submission")
    p = sp.add_parser("commit"); p.add_argument("submission")
    p = sp.add_parser("score"); p.add_argument("submission"); p.add_argument("key"); p.add_argument("--run", help="run receipt JSON")
    p.add_argument("--key-digest"); p.add_argument("--out")
    p = sp.add_parser("correlate"); p.add_argument("scores", nargs="+")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "packet":
            res = build_packet(a.repo, a.out)
        elif a.cmd == "validate":
            res = validate(a.submission)
        elif a.cmd == "commit":
            res = {"commitment_digest": commit(a.submission)}
        elif a.cmd == "score":
            run = json.load(open(a.run, encoding="utf-8")) if a.run else None
            res = score(a.submission, a.key, run, a.key_digest)
            if a.out:
                with open(a.out, "w", encoding="utf-8", newline="\n") as f:
                    json.dump(res, f, indent=2, sort_keys=True); f.write("\n")
                res = {"wrote": a.out, "gate": res["gate"], "cases": res["cases"]["counts"]}
        else:
            res = correlate(a.scores)
    except Refusal as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    print(json.dumps(res, indent=2, sort_keys=True, default=list))
    return 0


if __name__ == "__main__":
    sys.exit(main())
