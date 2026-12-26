# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Standard R9 (why-hard, the timeline where curation won): every decision chain is checked complete and
non-overlapping when it is written. This generalises why-hard/tries/lut (which did it for the kernel gate only) to
every Derpish program in the repo.

A chain is a tree of `either` (and `held when`) steps: a branch that names another either step continues the chain,
anything else is an arm (an answer). The tests are opened up through not / both / any of / either (rules.csv,
kind logic) down to plain tests, which become yes/no inputs. Every combination of those inputs is tried, minus the
ones that can't happen (guarantees.csv, plus the implied rules in rules.csv), and each chain gets:

  complete   every step has its parts and every name it uses is known (a step, an input, a context row or a
             written value), so every combination reaches an answer or an honest hold;
  dead       arms no possible combination reaches: a test already settled by an earlier one (first match wins, so
             a shadowed arm is the overlap a chain can have).

Rows only: chains.csv is written from the steps files, known.csv lists dead arms kept on purpose (with a why),
stops.csv lists chains not checked (with a why). The check fails on a new dead arm, an incomplete chain, or a chain
too big to check that isn't in stops.csv, and on a known or stops row that is no longer true.

Run: python3 chains.py          (check; exit 1 on any problem)
     python3 chains.py write    (rewrite chains.csv, then check)"""
import csv
import itertools
import os
import re
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from derpish import arg_kind as kind  # noqa: E402  one shared copy of how an argument is read

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
HEAD = ["program", "scope", "step", "name", "word", "args"]
SKIP_DIRS = {".git", "node_modules", "__pycache__"}


def rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def rules():
    r = rows(os.path.join(HERE, "rules.csv"))
    return {"cap": int(next(x["value"] for x in r if x["rule"] == "cap")),
            "logic": {x["word"] for x in r if x["kind"] == "logic"},
            "nodes": {x["word"] for x in r if x["kind"] == "node"},
            "one value": {x["word"] for x in r if x["rule"] == "one value"},
            "threshold": {x["word"] for x in r if x["rule"] == "threshold"}}


def step_files(root=ROOT):
    """Every CSV in the repo whose header starts like a Derpish steps file."""
    out = []
    for d, dirs, files in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS)
        for f in sorted(files):
            if f.endswith(".csv"):
                p = os.path.join(d, f)
                with open(p, newline="", encoding="utf-8") as fh:
                    head = next(csv.reader(fh), [])
                if head[:6] == HEAD:
                    out.append(p)
    return out


def programs_in(path):
    """{(program, scope): [step rows]} for one steps file. The kernel gate's chain is written from gate.csv by
    dkernel.chain_rows, so it is added here the same way the kernel adds it."""
    progs = {}
    for r in rows(path):
        progs.setdefault((r["program"], r["scope"]), []).append(r)
    if os.path.basename(os.path.dirname(path)) == "kernel" and ("gate", "kernel/gate") in progs:
        sys.path.insert(0, os.path.dirname(path))
        import dkernel
        hand = [r for r in progs[("gate", "kernel/gate")] if r.get("from") == "hand"]
        progs[("gate", "kernel/gate")] = hand + dkernel.chain_rows(len(hand) + 1)
    return progs


def takes_of(path):
    p = os.path.join(os.path.dirname(path), "programs.csv")
    if not os.path.exists(p):
        return {}
    return {(r["program"], r["scope"]): set(r.get("takes", "").split("|")) - {""} for r in rows(p)}


class Chain:
    """One program's decision chains, worked out symbolically from its step rows."""

    def __init__(self, steps, takes, R, guarantees=(), callable=()):
        self.R = R
        self.callable = set(callable)   # program and word names, which a step may hand on by name (each, keep)
        self.by = {s["name"]: s for s in steps}
        self.takes = takes
        self.guarantees = list(guarantees)
        self.unknown = set()

    # ---- what a name is
    def args(self, s):
        return s["args"].split("|") if s["args"] else []

    def is_node(self, a):
        return kind(a) == "name" and a in self.by and self.by[a]["word"] in self.R["nodes"]

    def key(self, a):
        """A stable key for a value, so the same test written twice is one input."""
        k = kind(a)
        if k != "name":
            return a
        s = self.by.get(a)
        if s is None:
            if a not in self.takes and a not in self.callable:
                self.unknown.add(a)
            return "input:" + a
        return "%s(%s)" % (s["word"], ",".join(self.key(x) for x in self.args(s)))

    # ---- a test as a formula over plain tests
    def formula(self, a, seen=()):
        k = kind(a)
        if k == "text":
            return ("const", a != '""')
        if k == "number":
            return ("const", int(a) != 0)
        s = self.by.get(a) if k == "name" else None
        if s is not None and a not in seen and s["word"] in self.R["logic"]:
            xs = [self.formula(x, seen + (a,)) for x in self.args(s)]
            w = s["word"]
            if w == "not" and len(xs) == 1:
                return ("not", xs[0])
            if w == "both" and len(xs) == 2:
                return ("and", xs[0], xs[1])
            if w == "any of" and len(xs) == 2:
                return ("or", xs[0], xs[1])
            if w == "either" and len(xs) == 3:
                return ("ite", xs[0], xs[1], xs[2])
        return ("atom", self.key(a))

    def atoms(self, f, out):
        if f[0] == "atom":
            if f[1] not in out:
                out.append(f[1])
        elif f[0] != "const":
            for x in f[1:]:
                self.atoms(x, out)
        return out

    @staticmethod
    def value(f, env):
        t = f[0]
        if t == "const":
            return f[1]
        if t == "atom":
            return env[f[1]]
        if t == "not":
            return not Chain.value(f[1], env)
        if t == "and":
            return Chain.value(f[1], env) and Chain.value(f[2], env)
        if t == "or":
            return Chain.value(f[1], env) or Chain.value(f[2], env)
        return Chain.value(f[2] if Chain.value(f[1], env) else f[3], env)

    # ---- the chains
    def roots(self):
        branch = set()
        for s in self.by.values():
            if s["word"] in self.R["nodes"]:
                for a in self.args(s)[1:2] + (self.args(s)[2:3] if s["word"] == "either" else []):
                    branch.add(a)
        return [n for n, s in self.by.items() if s["word"] in self.R["nodes"] and n not in branch]

    def tree(self, root):
        """[(node, test formula, [(side, branch)])] for every node under root, and problems found on the way."""
        nodes, problems, stack, seen = [], [], [root], set()
        while stack:
            n = stack.pop()
            if n in seen:
                continue
            seen.add(n)
            s = self.by[n]
            a = self.args(s)
            if len(a) != 3:
                problems.append("%s: %s takes 3 parts, has %d" % (n, s["word"], len(a)))
                continue
            sides = [("then", a[1]), ("else", a[2])] if s["word"] == "either" else [("held", None), ("else", a[1])]
            nodes.append((n, self.formula(a[0]), sides))
            if s["word"] != "either":
                self.key(a[2])   # held when's note is no branch, but a typo'd name in it is still unknown
            for _, b in sides:
                if b is not None and self.is_node(b):
                    stack.append(b)
                elif b is not None:
                    self.key(b)
        return nodes, problems

    def implied(self, atoms):
        """Pairs (a, b, neg) meaning: if a then b (neg: if a then not b), from guarantees.csv and rules.csv."""
        out = []
        for g in self.guarantees:
            neg = g["then"].startswith("not ")
            a, b = self.key(g["if"]), self.key(g["then"][4:] if neg else g["then"])
            if a in atoms and b in atoms:
                out.append((a, b, neg))
        parsed = {}
        for x in atoms:
            m = re.fullmatch(r"(.+?)\((.*)\)", x)
            if m and m.group(1) in self.R["one value"] | self.R["threshold"]:
                parts = top_split(m.group(2))
                if len(parts) == 2:
                    parsed[x] = (m.group(1), parts[0], parts[1])
        for x, y in itertools.permutations(parsed, 2):
            (wx, lx, rx), (wy, ly, ry) = parsed[x], parsed[y]
            if wx != wy or lx != ly or kind(rx) not in ("text", "number") or kind(ry) not in ("text", "number"):
                continue
            if wx in self.R["one value"] and rx != ry and kind(rx) == kind(ry):
                out.append((x, y, True))
            elif wx in self.R["threshold"] and kind(rx) == kind(ry) == "number":
                nx, ny = int(rx), int(ry)
                if (wx == "less than" and nx < ny) or (wx != "less than" and nx > ny):
                    out.append((x, y, False))
        return out

    def check(self, root):
        nodes, problems = self.tree(root)
        atoms = []
        for _, f, _ in nodes:
            self.atoms(f, atoms)
        res = {"chain": root, "nodes": len(nodes), "arms": sum(1 for _, _, sd in nodes for _, b in sd
                                                              if b is None or not self.is_node(b)),
               "tests": len(atoms), "tries": 0, "dead": [], "problems": problems}
        if len(atoms) > self.R["cap"]:
            res["status"] = "stop"
            return res
        imp = self.implied(set(atoms))
        by = {n: (f, sd) for n, f, sd in nodes}
        if root not in by:
            res["status"] = "incomplete"
            return res
        taken = {(n, side): False for n, _, sd in nodes for side, _ in sd}
        reached = set()
        for bits in itertools.product((False, True), repeat=len(atoms)):
            env = dict(zip(atoms, bits))
            if any(env[a] and env[b] == neg for a, b, neg in imp):
                continue
            res["tries"] += 1
            n = root
            while True:
                reached.add(n)
                f, sd = by[n]
                side, b = sd[0] if self.value(f, env) else sd[1]
                taken[(n, side)] = True
                if b is None or not self.is_node(b) or b not in by:
                    break
                n = b
        res["dead"] = sorted("%s.%s" % k for k, v in taken.items() if not v and k[0] in reached)
        res["status"] = "dead" if res["dead"] else "ok"
        return res


def top_split(t):
    """Split a key's parts on the commas that are not inside brackets or quotes."""
    parts, depth, quote, cur = [], 0, False, ""
    for ch in t:
        if ch == '"':
            quote = not quote
        elif not quote and ch == "(":
            depth += 1
        elif not quote and ch == ")":
            depth -= 1
        if ch == "," and depth == 0 and not quote:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    return parts + [cur]


def rel(p):
    return os.path.relpath(p, ROOT).replace(os.sep, "/")


def callables(root=ROOT):
    """Names a step may hand on by name: every program in a programs.csv and every word in words.csv."""
    out = {r["word"] for r in rows(os.path.join(ROOT, "modules", "derpish", "rows", "words.csv"))}
    for d, dirs, files in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS)
        if "programs.csv" in files:
            out |= {r.get("program", "") for r in rows(os.path.join(d, "programs.csv"))}
    return out


def caller_names(progs, prog):
    """A program sees its caller's names too (derpish.Env: inputs, steps, then the caller's), so the step names of
    every program in the same file that calls it, by its word or by handing it on by name, count as known."""
    out = set()
    for (p, _), steps in progs.items():
        if p != prog and any(s["word"] == prog or prog in (s["args"] or "").split("|") for s in steps):
            out |= {s["name"] for s in steps}
    return out


def survey(files=None, guarantees_path=None, root=ROOT):
    R = rules()
    names = callables(root)
    gpath = guarantees_path or os.path.join(HERE, "guarantees.csv")
    G = rows(gpath)
    out = []
    for path in (files if files is not None else step_files(root)):
        takes = takes_of(path)
        progs = programs_in(path)
        for (prog, scope), steps in progs.items():
            g = [x for x in G if (x["program"], x["scope"]) == (prog, scope)]
            C = Chain(steps, takes.get((prog, scope), set()) | caller_names(progs, prog), R, g, names)
            for root_name in C.roots():
                res = C.check(root_name)
                for name in sorted(C.unknown):
                    res["problems"].append("names %r, which is no step, input, context row or value here" % name)
                C.unknown = set()
                res.update(file=rel(path), program=prog, scope=scope)
                out.append(res)
    return out


COLS = ["file", "program", "scope", "chain", "nodes", "arms", "tests", "tries", "complete", "dead", "status"]


def as_row(r):
    return {"file": r["file"], "program": r["program"], "scope": r["scope"], "chain": r["chain"],
            "nodes": r["nodes"], "arms": r["arms"], "tests": r["tests"], "tries": r["tries"],
            "complete": "no: " + "; ".join(r["problems"]) if r["problems"] else "yes",
            "dead": "|".join(r["dead"]), "status": r["status"]}


def write(results, path=os.path.join(HERE, "chains.csv")):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, COLS, lineterminator="\n")
        w.writeheader()
        for r in results:
            w.writerow(as_row(r))


def problems(results, known=None, stops=None):
    """What fails the check: dead arms not in known.csv, incomplete chains, stops not in stops.csv, stale rows."""
    known = rows(os.path.join(HERE, "known.csv")) if known is None else known
    stops = rows(os.path.join(HERE, "stops.csv")) if stops is None else stops
    kset = {(k["file"], k["program"], k["scope"], k["arm"]) for k in known}
    sset = {(s["file"], s["program"], s["scope"], s["chain"]) for s in stops}
    bad, seen_k, seen_s = [], set(), set()
    for r in results:
        where = "%s: %s (%s) chain %r" % (r["file"], r["program"], r["scope"], r["chain"])
        if r["problems"]:
            bad.append("%s is not complete: %s" % (where, "; ".join(r["problems"])))
        for arm in r["dead"]:
            k = (r["file"], r["program"], r["scope"], arm)
            seen_k.add(k)
            if k not in kset:
                bad.append("%s has a dead arm %s: no possible combination of its tests reaches it" % (where, arm))
        if r["status"] == "stop":
            k = (r["file"], r["program"], r["scope"], r["chain"])
            seen_s.add(k)
            if k not in sset:
                bad.append("%s has %d tests, over the cap; add it to stops.csv with why, or split it" % (where, r["tests"]))
    for k in sorted(kset - seen_k):
        bad.append("known.csv row %s is no longer a dead arm; take it out" % "/".join(k))
    for k in sorted(sset - seen_s):
        bad.append("stops.csv row %s is checked now (or gone); take it out" % "/".join(k))
    for k in known + stops:
        if not k.get("why", "").strip():
            bad.append("a known.csv or stops.csv row has no why: %s" % dict(k))
    return bad


def main(argv):
    results = survey()
    if argv[1:2] == ["write"]:
        write(results)
    current = list(csv.DictReader(open(os.path.join(HERE, "chains.csv"), encoding="utf-8")))
    bad = problems(results)
    want = [{k: str(v) for k, v in as_row(r).items()} for r in results]
    if current != want:
        bad.append("chains.csv is out of date: run python3 chains.py write")
    n_ok = sum(r["status"] == "ok" for r in results)
    print("%d chains in %d programs: %d ok, %d with dead arms, %d stopped, %d tries in all"
          % (len(results), len({(r["file"], r["program"], r["scope"]) for r in results}), n_ok,
             sum(r["status"] == "dead" for r in results), sum(r["status"] == "stop" for r in results),
             sum(r["tries"] for r in results)))
    for b in bad:
        print("FAIL", b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
