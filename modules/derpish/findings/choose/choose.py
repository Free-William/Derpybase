# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Pick the rung on the fly (Will, 2026-12-19 03:10Z: "do we have it so we can just dynamically choose between the
best one on the fly?").

The choice is rows: rungs.csv lists every rung (what it needs, where it runs, a seed for its costs, the check that
says it agrees with the interpreter) and rules.csv lists the rules in the order they apply (filters, then a score,
then a tie rule). This file only probes the machine, keeps receipts, and applies the rules the rows name, in the
rows' order. Every choice returns its reasons, one line per rule, so "why C?" always has an answer.

Measurements (one row per run, in the shared shape FIELDS) are kept outside the repo, by default in
~/.cache/derpish/measured.csv (DERPISH_RECEIPTS to move it). A profile's own measurements replace the seeds: the
nearest measured size decides. Only rows whose answers are witnessed_equal may vouch for a rung."""
import csv
import hashlib
import importlib.util
import math
import os
import platform
import shutil
import statistics
import time

HERE = os.path.dirname(os.path.abspath(__file__))
# One shape for every chooser's measurements, shared with the semantic layer planner and modules/layout (thread
# "Drive indexing and partitioning from metadata", 2026-12-19): chooser is gate | etl_step | surface | layout.
FIELDS = ["chooser", "subject", "option", "profile", "size", "ms", "runs", "measured_at", "answers", "receipt"]
BIG = 1000         # a timed run this big or bigger sets ms per row; smaller ones set the call cost (rules.csv, 'cheapest')
SAMPLE = 2000      # rows a new rung compares against the interpreter per shadow run (rules.csv, 'agrees here')
TRUST_MIN = 64     # minimum cumulative witnessed_equal rows before a rung skips shadow verification (C66)
AMORT_CAP = 8      # maximum call horizon for Fork B 'amortized cheapest' (rules_amortized.csv)


def rows(name):
    path = name if os.path.isabs(name) else os.path.join(HERE, name)
    with open(path, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def machine():
    """A short id for this machine: host, architecture and CPU model, so receipts never cross boxes."""
    cpu = platform.processor()
    try:
        with open("/proc/cpuinfo", encoding="utf-8", errors="ignore") as fh:
            for ln in fh:
                if ln.lower().startswith(("model name", "cpu part", "hardware")):
                    cpu = ln.split(":", 1)[1].strip()
                    break
    except OSError:
        pass
    return "%s/%s/%s" % (platform.node(), platform.machine(), hashlib.sha256(cpu.encode()).hexdigest()[:8])


def needs_met(need):
    kind, _, what = need.partition(":")
    if kind == "python":
        return True
    if kind == "cmd":
        return shutil.which(what) is not None
    if kind == "py":
        return importlib.util.find_spec(what) is not None
    return False   # browser:* and anything new: not from a Python process


def _exact_match(got, want):
    """Strict sequence equality: exact length plus per-element type and value match (so True != 1 and extra rows fail)."""
    try:
        n_got = len(got)
    except TypeError:
        return False, -1, -1
    n_want = len(want)
    ok = sum(type(a) is type(b) and a == b for a, b in zip(got, want))
    if n_got != n_want:
        return False, ok, n_got
    return ok == n_want, ok, n_got


class Chooser:
    def __init__(self, runners, can_lower, receipts=None, chooser="gate",
                 rungs_file="rungs.csv", rules_file="rules.csv"):
        """runners: {runner name: fn(cols) -> answers}; can_lower: fn(rung) -> True or a reason it can't."""
        self.rungs = rows(rungs_file)
        self.rules = sorted(rows(rules_file), key=lambda r: float(r["order"]))
        self.runners, self.can_lower = runners, can_lower
        self.path = receipts or os.environ.get("DERPISH_RECEIPTS") or os.path.expanduser("~/.cache/derpish/measured.csv")
        self.machine, self.kind = machine(), chooser
        self.built = set()   # rungs built in this process (build cost already paid)
        self._needs = {}
        self._lower_cache = {}
        self._cache_sig = None
        self._cache_by_subject = {}   # {subject: {"rows": [...], "stats": {opt: {...}}, "calls": int}}

    # ---- receipts (indexed in-memory cache invalidated automatically by path/machine/kind/mtime/size)
    def _file_sig(self):
        try:
            st = os.stat(self.path)
            return (self.path, self.machine, self.kind, st.st_mtime_ns, st.st_size)
        except OSError:
            return (self.path, self.machine, self.kind, None, None)

    def _index_row(self, r):
        subj = r["subject"]
        entry = self._cache_by_subject.get(subj)
        if entry is None:
            entry = {"rows": [], "stats": {}, "calls": 0}
            self._cache_by_subject[subj] = entry
        entry["rows"].append(r)
        opt = r["option"]
        st = entry["stats"].get(opt)
        if st is None:
            st = {"barred": False, "witnessed": 0, "small": [], "big": {}, "call_med": None, "per_cache": {}}
            entry["stats"][opt] = st
        ans = r["answers"]
        sz = int(r["size"]) if r.get("size") else 0
        if ans != "not_checked":
            if ans != "witnessed_equal":
                st["barred"] = True
            elif sz > 0:
                st["witnessed"] += sz
        else:
            entry["calls"] += 1
            if r.get("ms"):
                ms = float(r["ms"])
                if sz < BIG:
                    st["small"].append(ms)
                    st["call_med"] = None
                    st["per_cache"].clear()
                else:
                    st["big"].setdefault(sz, []).append(ms)
                    st["per_cache"].pop(sz, None)
                    st["per_cache"].pop("__slope__", None)

    def _ensure_cache(self):
        sig = self._file_sig()
        if sig == self._cache_sig:
            return
        self._cache_by_subject = {}
        if sig[3] is not None:
            with open(self.path, encoding="utf-8") as fh:
                for r in csv.DictReader(fh):
                    if r["profile"] == self.machine and r["chooser"] == self.kind:
                        self._index_row(r)
        self._cache_sig = sig

    def receipts(self, program):
        self._ensure_cache()
        entry = self._cache_by_subject.get(program)
        return list(entry["rows"]) if entry else []

    def _subject_entry(self, program):
        self._ensure_cache()
        return self._cache_by_subject.get(program) or {"rows": [], "stats": {}, "calls": 0}

    def keep(self, **r):
        os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        self._ensure_cache()
        new = not os.path.exists(self.path)
        at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        row = dict({"chooser": self.kind, "profile": self.machine, "runs": 1, "measured_at": at,
                    "receipt": "%s:%s:%s" % (self.kind, r["option"], at)}, **r)
        with open(self.path, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, FIELDS, lineterminator="\n")
            if new:
                w.writeheader()
            w.writerow(row)
        str_row = {k: str(row.get(k, "")) for k in FIELDS}
        if str_row["profile"] == self.machine and str_row["chooser"] == self.kind:
            self._index_row(str_row)
        self._cache_sig = self._file_sig()

    # ---- the rules, by the names rules.csv gives them
    def _has_a_runner(self, g, ctx):
        return bool(g["runner"]) and g["runner"] in self.runners, "no runner in the kernel yet"

    def _needs_met(self, g, ctx):
        if g["needs"] not in self._needs:
            self._needs[g["needs"]] = needs_met(g["needs"])
        return self._needs[g["needs"]], "needs %s" % g["needs"]

    def _can_lower(self, g, ctx):
        rung = g["rung"]
        if rung not in self._lower_cache:
            self._lower_cache[rung] = self.can_lower(rung)
        ok = self._lower_cache[rung]
        return ok is True, ok if ok is not True else ""

    def _agrees_here(self, g, ctx):
        if g["rung"] == "interpret":
            return True, ""
        st = ctx["entry"]["stats"].get(g["rung"])
        if st and st["barred"]:
            return False, "disagreed with the interpreter on this machine once: barred"
        if st and st["witnessed"] >= TRUST_MIN:
            return True, ""
        ctx.setdefault("to_earn", []).append(g)   # may still be chosen: it earns trust by a shadow run first
        seen = st["witnessed"] if st else 0
        if seen:
            return True, "checked %d/%d rows here (shadow run continues)" % (seen, TRUST_MIN)
        return True, "not yet checked here (a shadow run of up to %d rows comes first)" % SAMPLE

    def _cost_parts(self, g, ctx, amortize=False):
        """Return (total_ms, build_part, call_ms, per_m_ms, source_note).
        Call ms comes from timed runs < BIG; per-row rate comes from positive marginal slopes at the nearest big
        size (log scale), falling back to multi-size slope or seed when call noise hides the slope."""
        st = ctx["entry"]["stats"].get(g["rung"])
        small = st["small"] if st else []
        big = st["big"] if st else {}
        if small:
            if st["call_med"] is None:
                st["call_med"] = statistics.median(small)
            call = st["call_med"]
            src = ["call measured (%d runs)" % len(small)]
        else:
            call = float(g["call ms"])
            src = ["call seed"]
        per = None
        if big:
            log_n = math.log(max(ctx["n"], 1))
            near_sz = min(big, key=lambda sz: abs(math.log(sz) - log_n))
            cached = st["per_cache"].get(near_sz)
            if cached is None:
                pos = [(ms - call) / near_sz * 1e6 for ms in big[near_sz] if ms > call]
                cached = (statistics.median(pos), len(pos)) if pos else (None, 0)
                st["per_cache"][near_sz] = cached
            if cached[0] is not None:
                per = cached[0]
                src.append("per row measured at %s rows (%d runs)" % (near_sz, cached[1]))
            elif len(big) >= 2:
                sc = st["per_cache"].get("__slope__")
                if sc is None:
                    meds = sorted((sz, statistics.median(vals)) for sz, vals in big.items())
                    slopes = [(m2 - m1) / (s2 - s1) * 1e6 for (s1, m1), (s2, m2) in zip(meds, meds[1:]) if m2 > m1]
                    sc = (statistics.median(slopes), len(meds)) if slopes else (None, 0)
                    st["per_cache"]["__slope__"] = sc
                if sc[0] is not None:
                    per = sc[0]
                    src.append("per row multi-size slope (%d sizes)" % sc[1])
        if per is None:
            per = float(g["ms per million rows"])
            src.append("per row seed (noise floor)" if big else "per row seed")
        raw_build = 0.0 if g["rung"] in self.built else float(g["build ms"])
        if amortize and raw_build > 0.0:
            horizon = max(1, min(AMORT_CAP, 1 + ctx["entry"]["calls"]))
            build = raw_build / horizon
            if horizon > 1:
                src.append("build / %d calls" % horizon)
        else:
            build = raw_build
        total = build + call + ctx["n"] * per / 1e6
        return total, build, call, per, ", ".join(src)

    def _cost(self, g, ctx):
        total, _b, _c, _p, note = self._cost_parts(g, ctx, amortize=False)
        return total, note

    def choose(self, program, n):
        """(rung row, reasons, ctx): the rules in rules.csv order. Filters drop rungs; the score picks the cheapest;
        ties keep rungs.csv order."""
        entry = self._subject_entry(program)
        ctx = {"n": n, "program": program, "entry": entry}
        live, why = list(self.rungs), []
        for rule in self.rules:
            if rule["kind"] == "filter":
                fn = getattr(self, "_" + rule["rule"].replace(" ", "_"))
                keep = []
                for g in live:
                    ok, because = fn(g, ctx)
                    (keep if ok else []).append(g)
                    if not ok:
                        why.append("%s: out (%s: %s)" % (g["rung"], rule["rule"], because))
                live = keep
            elif rule["kind"] == "score":
                if not live:
                    raise RuntimeError("no rung available for %s: %s" % (program, "; ".join(why)))
                amortize = rule["rule"] == "amortized cheapest"
                parts = {g["rung"]: self._cost_parts(g, ctx, amortize=amortize) for g in live}
                ctx["parts"] = parts
                for g in live:
                    tot, _b, _c, _p, note = parts[g["rung"]]
                    why.append("%s: predicted %.1f ms (%s)" % (g["rung"], tot, note))
                best = min(parts[g["rung"]][0] for g in live)
                live = [g for g in live if parts[g["rung"]][0] <= best * 1.05]   # within 5%: a tie
            elif rule["kind"] == "tie":
                live = live[:1]
        if not live:
            raise RuntimeError("no rung available for %s: %s" % (program, "; ".join(why)))
        pick = live[0]
        why.append("chose %s" % pick["rung"])
        return pick, why, ctx

    def counter_receipt(self, program, n):
        """Audit counter-receipt: for every live rung with a faster steady-state per-row slope than the chosen rung,
        explain why it was not chosen and the exact break-even row count where it would win."""
        pick, why, ctx = self.choose(program, n)
        parts = ctx.get("parts") or {}
        if pick["rung"] not in parts:
            return []
        p_tot, p_b, p_c, p_per, _ = parts[pick["rung"]]
        out = []
        for rname, (tot, b, c, per, note) in parts.items():
            if rname == pick["rung"]:
                continue
            be = None
            if per < p_per:
                num = (b + c) - (p_b + p_c)
                be = max(0, int(math.ceil(num / ((p_per - per) / 1e6)))) if num > 0 else 0
            out.append({"chosen": pick["rung"], "chosen_ms": round(p_tot, 3), "alternative": rname,
                        "alternative_ms": round(tot, 3), "gap_ms": round(tot - p_tot, 3),
                        "break_even_rows": be, "why_not": note})
        return out

    def _spec_rung(self):
        return next((g for g in self.rungs if g["rung"] == "interpret"), self.rungs[0])

    def run(self, program, cols, interpret):
        """Choose, earn trust if needed, run, keep a receipt. interpret: fn(cols) -> answers (the spec)."""
        n = len(next(iter(cols.values()))) if cols else 0
        if n == 0:
            return [], "interpret", ["empty batch: 0 rows; skipped shadow and timed runs"]
        all_why = []
        for _ in range(max(len(self.rungs), 1)):
            pick, why, ctx = self.choose(program, n)
            all_why.extend(why)
            r = pick["rung"]
            if pick in ctx.get("to_earn", []):
                k = min(SAMPLE, n)
                sub = {c: v[:k] for c, v in cols.items()}
                want = interpret(sub)
                was_built = r in self.built
                t = time.perf_counter()
                try:
                    got = self.runners[pick["runner"]](sub)
                except Exception as exc:
                    ms = (time.perf_counter() - t) * 1000
                    self.keep(subject=program, option=r, size=k, ms="%.3f" % ms, answers="witnessed_different")
                    all_why.append("%s crashed in shadow run (%s): barred; re-choosing" % (r, type(exc).__name__))
                    continue
                ms = (time.perf_counter() - t) * 1000
                passed, ok, n_got = _exact_match(got, want)
                self.keep(subject=program, option=r, size=k, ms="%.3f" % ms,
                          answers="witnessed_equal" if passed else "witnessed_different")
                if not passed:
                    all_why.append("%s disagreed (%d/%d, len %d vs %d): barred; re-choosing" % (r, ok, k, n_got, k))
                    continue
                self.built.add(r)
                all_why.append("%s earned trust here: %d/%d agree" % (r, ok, k))
                if k == n:
                    if was_built:
                        self.keep(subject=program, option=r, size=n, ms="%.3f" % ms, answers="not_checked")
                    return got, r, all_why
            t = time.perf_counter()
            if r == "interpret":
                out = interpret(cols)
                ms = (time.perf_counter() - t) * 1000
                self.built.add(r)
                self.keep(subject=program, option=r, size=n, ms="%.3f" % ms, answers="not_checked")
                return out, r, all_why
            try:
                out = self.runners[pick["runner"]](cols)
            except Exception as exc:
                ms = (time.perf_counter() - t) * 1000
                self.keep(subject=program, option=r, size=n, ms="%.3f" % ms, answers="witnessed_different")
                all_why.append("%s crashed on full run (%s): barred; re-choosing" % (r, type(exc).__name__))
                continue
            ms = (time.perf_counter() - t) * 1000
            self.built.add(r)
            self.keep(subject=program, option=r, size=n, ms="%.3f" % ms, answers="not_checked")
            return out, r, all_why
        # Safety net: if every candidate failed, always answer from the spec.
        t = time.perf_counter()
        out = interpret(cols)
        ms = (time.perf_counter() - t) * 1000
        self.keep(subject=program, option="interpret", size=n, ms="%.3f" % ms, answers="not_checked")
        all_why.append("fell back to interpret (spec)")
        return out, "interpret", all_why
