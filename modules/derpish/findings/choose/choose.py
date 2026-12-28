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
import os
import platform
import shutil
import statistics
import time

HERE = os.path.dirname(os.path.abspath(__file__))
# One shape for every chooser's measurements, shared with the semantic layer planner and modules/layout (thread
# "Drive indexing and partitioning from metadata", 2026-12-19): chooser is gate | etl_step | surface | layout.
FIELDS = ["chooser", "subject", "option", "profile", "size", "ms", "runs", "measured_at", "answers", "receipt"]
BIG = 1000      # a timed run this big or bigger sets ms per row; smaller ones set the call cost (rules.csv, 'cheapest')
SAMPLE = 2000   # rows a new rung must agree on before it is trusted on this machine (rules.csv, 'agrees here')


def rows(name):
    return list(csv.DictReader(open(os.path.join(HERE, name), encoding="utf-8")))


def machine():
    """A short id for this machine: host, architecture and CPU model, so receipts never cross boxes."""
    cpu = platform.processor()
    try:
        for ln in open("/proc/cpuinfo"):
            if ln.lower().startswith(("model name", "cpu part", "hardware")):
                cpu = ln.split(":", 1)[1].strip()
                break
    except OSError:
        pass
    return "%s/%s/%s" % (platform.node(), platform.machine(), hashlib.sha256(cpu.encode()).hexdigest()[:8])


def needs_met(need):
    """A rung's needs, separated by spaces: every one must be met (C53 audit KERN-3: the c and duckdb runners
    import numpy and pandas too, and a rung chosen without them crashed)."""
    parts = need.split()
    if len(parts) > 1:
        return all(needs_met(n) for n in parts)
    kind, _, what = need.partition(":")
    if kind == "python":
        return True
    if kind == "cmd":
        return shutil.which(what) is not None
    if kind == "py":
        return importlib.util.find_spec(what) is not None
    return False   # browser:* and anything new: not from a Python process


def valid_size(row):
    try:
        return int(row["size"]) >= 0
    except (TypeError, ValueError):
        return False


def same(a, b):
    """Keep Python's numeric coercions out of nested answers, including mapping keys."""
    if type(a) is not type(b):
        return False
    if type(a) in (list, tuple):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    if type(a) is dict:
        return len(a) == len(b) and all(
            any(same(k, key) and same(v, value) for key, value in b.items()) for k, v in a.items())
    if type(a) in (set, frozenset):
        return len(a) == len(b) and all(any(same(x, y) for y in b) for x in a)
    return a == b


class Chooser:
    def __init__(self, runners, can_lower, receipts=None, chooser="gate"):
        """runners: {runner name: fn(cols) -> answers}; can_lower: fn(rung) -> True or a reason it can't."""
        self.rungs = rows("rungs.csv")
        self.rules = sorted(rows("rules.csv"), key=lambda r: float(r["order"]))
        self.runners, self.can_lower = runners, can_lower
        self.path = receipts or os.environ.get("DERPISH_RECEIPTS") or os.path.expanduser("~/.cache/derpish/measured.csv")
        self.machine, self.kind = machine(), chooser
        self.built = set()   # rungs built in this process (build cost already paid)
        self._needs = {}

    # ---- receipts
    def receipts(self, program):
        if not os.path.exists(self.path):
            return []
        return [r for r in csv.DictReader(open(self.path, encoding="utf-8"))
                if r["profile"] == self.machine and r["subject"] == program and r["chooser"] == self.kind]

    def keep(self, **r):
        os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        new = not os.path.exists(self.path)
        with open(self.path, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, FIELDS, lineterminator="\n")
            if new:
                w.writeheader()
            at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            w.writerow(dict({"chooser": self.kind, "profile": self.machine, "runs": 1, "measured_at": at,
                             "receipt": "%s:%s:%s" % (self.kind, r["option"], at)}, **r))

    # ---- the rules, by the names rules.csv gives them
    def _has_a_runner(self, g, ctx):
        return bool(g["runner"]) and g["runner"] in self.runners, "no runner in the kernel yet"

    def _needs_met(self, g, ctx):
        if g["needs"] not in self._needs:
            self._needs[g["needs"]] = needs_met(g["needs"])
        return self._needs[g["needs"]], "needs %s" % g["needs"]

    def _can_lower(self, g, ctx):
        ok = self.can_lower(g["rung"])
        return ok is True, ok if ok is not True else ""

    def _agrees_here(self, g, ctx):
        if g["rung"] == "interpret":
            return True, ""
        mine = [r for r in ctx["receipts"] if r["option"] == g["rung"] and r["answers"] != "not_checked"]
        if any(r["answers"] != "witnessed_equal" for r in mine):
            return False, "disagreed with the interpreter on this machine once: barred"
        # Earlier versions could write equal receipts for an empty or partial sample.
        if any(valid_size(r) and int(r["size"]) >= SAMPLE for r in mine):
            return True, ""
        ctx.setdefault("to_earn", []).append(g)   # may still be chosen: it earns trust by a shadow run first
        return True, "not yet checked here (a shadow run of %d rows comes first)" % SAMPLE

    def _cost(self, g, ctx):
        """Two numbers, each measured when it can be: the call cost from small timed runs (under 1,000 rows, where
        the rows barely count), and ms per row from big ones (1,000 rows or more, nearest size on a log scale, call
        cost taken off). A tiny run never sets the per-row rate: 10 rows at 3 ms is not 300,000 ms per million.
        Shadow runs are not timings (they also paid the build)."""
        import math
        mine = [r for r in ctx["receipts"] if r["option"] == g["rung"] and valid_size(r) and r["ms"] and r["answers"] == "not_checked"]
        small = [float(r["ms"]) for r in mine if int(r["size"]) < BIG]
        big = [r for r in mine if int(r["size"]) >= BIG]
        call = statistics.median(small) if small else float(g["call ms"])
        src = ["call measured (%d runs)" % len(small) if small else "call seed"]
        if big:
            dist = lambda r: abs(math.log(int(r["size"])) - math.log(max(ctx["n"], 1)))
            near = min(dist(r) for r in big)
            at = [r for r in big if dist(r) == near]
            per = statistics.median(max(float(r["ms"]) - call, 0.0) / int(r["size"]) * 1e6 for r in at)
            src.append("per row measured at %s rows (%d runs)" % (at[0]["size"], len(at)))
        else:
            per = float(g["ms per million rows"])
            src.append("per row seed")
        build = 0.0 if g["rung"] in self.built else float(g["build ms"])
        return build + call + ctx["n"] * per / 1e6, ", ".join(src)

    def choose(self, program, n):
        """(rung row, reasons): the rules in rules.csv order. Filters drop rungs; the score picks the cheapest;
        ties keep rungs.csv order."""
        ctx = {"n": n, "receipts": self.receipts(program)}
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
                costs = {g["rung"]: self._cost(g, ctx) for g in live}
                for g in live:
                    why.append("%s: predicted %.1f ms (%s)" % (g["rung"], costs[g["rung"]][0], costs[g["rung"]][1]))
                best = min(costs[g["rung"]][0] for g in live)
                live = [g for g in live if costs[g["rung"]][0] <= best * 1.05]   # within 5%: a tie
            elif rule["kind"] == "tie":
                live = live[:1]
        pick = live[0]
        why.append("chose %s" % pick["rung"])
        return pick, why, ctx

    def run(self, program, cols, interpret):
        """Choose, earn trust if needed, run, keep a receipt. interpret: fn(cols) -> answers (the spec)."""
        n = len(next(iter(cols.values()))) if cols else 0
        pick, why, ctx = self.choose(program, n)
        r = pick["rung"]

        def hold(reason):
            why.append("%s Held: %s; the interpreter runs instead" % (r, reason))

        if any(len(v) != n for v in cols.values()):
            hold("unequal column lengths")
            return interpret(cols), "interpret", why

        def attempt(batch, size, want=None):
            start = time.perf_counter()
            try:
                result = self.runners[pick["runner"]](batch)
                if type(result) is not list:
                    reason = "runner returned %s, expected list" % type(result).__name__
                elif len(result) != size:
                    reason = "length mismatch (runner %d, expected %d)" % (len(result), size)
                elif want is not None and not same(result, want):
                    reason = "disagreed with the interpreter"
                else:
                    return result, (time.perf_counter() - start) * 1000
            except Exception as exc:
                hold("%s: %s" % (type(exc).__name__, exc))
                return None, None
            self.keep(subject=program, option=r, size=size, ms="%.3f" % ((time.perf_counter() - start) * 1000),
                      answers="witnessed_different")
            hold(reason + ": barred")
            return None, None

        if pick in ctx.get("to_earn", []):
            if n < SAMPLE:
                hold("too few rows to earn trust (%d of %d)" % (n, SAMPLE))
                r = "interpret"
            else:
                sub = {c: v[:SAMPLE] for c, v in cols.items()}
                want = interpret(sub)
                if type(want) is not list or len(want) != SAMPLE:
                    actual = len(want) if type(want) is list else type(want).__name__
                    hold("interpreter returned %s, expected a list of %d answers" % (actual, SAMPLE))
                    return interpret(cols), "interpret", why
                got, ms = attempt(sub, SAMPLE, want)
                if got is None:
                    r = "interpret"
                else:
                    self.built.add(r)
                    self.keep(subject=program, option=r, size=SAMPLE, ms="%.3f" % ms, answers="witnessed_equal")
                    why.append("%s earned trust here: %d/%d agree" % (r, SAMPLE, SAMPLE))
        if r != "interpret":
            # Isolate column replacement and list edits so fallback sees the original batch.
            out, ms = attempt({c: v[:] for c, v in cols.items()}, n)
            if out is None:
                r = "interpret"
        if r == "interpret":
            t = time.perf_counter()
            out = interpret(cols)
            ms = (time.perf_counter() - t) * 1000
        self.built.add(r)
        self.keep(subject=program, option=r, size=n, ms="%.3f" % ms, answers="not_checked")
        return out, r, why
