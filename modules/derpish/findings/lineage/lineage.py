# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Lineage per value for Derpish (standard R2, "the timeline where curation won"): every answer can say which rows
and which rule made it.

Each input row is a Row (a plain dict with a row id, and for R1 its origin and learned_at). The lineage run works
out the same values as derpish.run, and beside every value it carries a set of tags:

  row:<id>                         an input row that made the value
  rule:<program>/<step>=<arm>      an either (or held when) and the arm it took, so the rule that made it

How a word passes tags on is a row in rules.csv (op, rule, why), never code per word:

  union          every tag of every input goes to the answer
  pick-arm       the test's tags plus the arm taken; the arm left out adds nothing
  filter         a kept item keeps its own tags plus its test's; items left out drop out
  map            each item's answer has that item's tags plus what the program read for it
  group-map      an item in a pile keeps its own tags plus its key's
  group-union    a pile's answer has the tags of every item in that pile (and what was read for each)
  keywise-union  one key's answer has that key's tags on both sides
  none           nothing passes on

A program that uses an op with no rule row is refused by name (LineageRuleMissing), so no word is guessed.

  python lineage.py      the lineage of 'count by month' on a few rows, answer by answer"""
import collections
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))
import derpish as dl  # noqa: E402

EMPTY = frozenset()
RULES = ("union", "pick-arm", "filter", "map", "group-map", "group-union", "keywise-union", "none")


class LineageRuleMissing(KeyError):
    pass


class Row(dict):
    """An input row: its fields as a dict, plus where it came from. Words read it as any row."""
    __slots__ = ("rid", "origin", "learned_at", "tags")

    def __init__(self, rid, fields, origin=None, learned_at=None):
        super().__init__(fields)
        self.rid, self.origin, self.learned_at = rid, origin, learned_at
        self.tags = frozenset(("row:%s" % rid,))   # made once, shared by every value the row makes


def rules(path=os.path.join(HERE, "rules.csv")):
    with open(path, newline="", encoding="utf-8") as f:
        out = {r["op"]: r["rule"] for r in csv.DictReader(f)}
    bad = {o: r for o, r in out.items() if r not in RULES}
    if bad:
        raise ValueError("unknown lineage rules: %r" % bad)
    return out


# ---------------------------------------------------------------- lineage shapes: a frozenset leaf, or a list or
# dict of shapes that follows the value's own shape (a pile keeps one set per item, a count one set per key)
def of_value(v):
    if isinstance(v, Row):
        return v.tags
    if isinstance(v, list):
        return [of_value(x) for x in v]
    if isinstance(v, dict) and not isinstance(v, dl.Counted):
        return {k: of_value(x) for k, x in v.items()}
    return EMPTY


def flat(s):
    if isinstance(s, frozenset):
        return s
    if isinstance(s, list):
        return frozenset().union(*map(flat, s)) if s else EMPTY
    if isinstance(s, dict):
        return frozenset().union(*map(flat, s.values())) if s else EMPTY
    return EMPTY


def fill(v, tags):
    """A shape like value v with every leaf set to tags."""
    if isinstance(v, list):
        return [fill(x, tags) for x in v]
    if isinstance(v, dict) and not isinstance(v, (dl.Counted, Row)):
        return {k: fill(x, tags) for k, x in v.items()}
    return tags


def add(tags, s):
    """tags added to every leaf of shape s."""
    if not tags:
        return s
    if isinstance(s, list):
        return [add(tags, x) for x in s]
    if isinstance(s, dict):
        return {k: add(tags, x) for k, x in s.items()}
    return s | tags


def _items(v, s):
    """(item, its shape) for a list, or for each pile of a groups dict, in the order the words walk them."""
    if isinstance(v, list):
        return list(zip(v, s if isinstance(s, list) else [flat(s)] * len(v)))
    if isinstance(v, dict):
        out = []
        for k, xs in v.items():
            sk = s.get(k, EMPTY) if isinstance(s, dict) else flat(s)
            if isinstance(xs, list):
                out += list(zip(xs, sk if isinstance(sk, list) else [flat(sk)] * len(xs)))
        return out
    return []


class LRun(dl.Run):
    """derpish.Run that carries lineage: same values, and env.lin[name] beside env.values[name]."""

    def __init__(self, T, scope, rule_rows=None, trace=None):
        super().__init__(T, scope, trace)
        self.rules = rules() if rule_rows is None else rule_rows
        self.out_lin = EMPTY
        self._queue = None   # (item, its shape) for the program a higher-order word hands each item to
        self._ones = None    # (item, item shape, answer shape) for each item handed on

    def rule(self, op):
        if op not in self.rules:
            raise LineageRuleMissing("no lineage rule for op %r (add a row to rules.csv with its why)" % op)
        return self.rules[op]

    def lin(self, env, a, slot):
        if slot == "program" or dl.arg_kind(a) != "name":
            return EMPTY   # settings, texts and numbers are not data rows
        e = env
        while e is not None:
            if a in e.lin:
                return e.lin[a]
            if a in e.values:
                return of_value(e.values[a])
            e = e.parent
        return EMPTY

    def step(self, env, s):
        w = s["word"]
        args = s["args"].split("|") if s["args"] else []
        slots, _ = self.T.slots(w, self.scope)
        kind, row = self.T.word(w, self.scope)
        prev, self.cur = self.cur, env
        try:
            out, lin = self._lstep(env, s, w, args, slots, kind, row)
        finally:
            self.cur = prev
        env.lin[s["name"]] = lin
        if self.trace is not None:
            self.trace.append((env.prog["program"], s["name"], out))
        return out

    def _lstep(self, env, s, w, args, slots, kind, row):
        op = row["op"] if kind == "core" else None
        if op in dl.LAZY:
            r = self.rule(op)   # a lazy word still needs its row
            if r not in ("pick-arm", "none"):
                raise LineageRuleMissing("op %r works out one arm only, so its lineage rule must be pick-arm or none, not %r"
                                         % (op, r))
            test = self.value(env, args[0], slots[0])
            lt = flat(self.lin(env, args[0], slots[0]))
            tag = "rule:%s/%s=" % (env.prog["program"], s["name"])
            if isinstance(test, dl.Held):
                return test, lt | {tag + "held"}
            if op == "either":
                i = 1 if test else 2
                out = self.value(env, args[i], slots[1])
                arm = self.lin(env, args[i], slots[1])
            else:
                i = 2 if test else 1
                v = self.value(env, args[i], slots[i])
                out = dl.Held(v) if test else v
                arm = flat(self.lin(env, args[i], slots[i])) if test else self.lin(env, args[i], slots[i])
            if r == "none":
                return out, fill(out, EMPTY)
            return out, add(lt | {tag + ("yes" if test else "no")}, arm)
        vals = [self.value(env, a, sl) for a, sl in zip(args, slots)]
        ins = [self.lin(env, a, sl) for a, sl in zip(args, slots)]
        if kind != "core":
            return self.lcall(w, vals, ins, env)
        return self.apply(op, vals, ins)

    def apply(self, op, vals, ins):
        r = self.rule(op)
        list_arg = next((i for i, v in enumerate(vals) if isinstance(v, (list, dict)) and not isinstance(v, Row)), None)
        saved = self._queue, self._ones
        self._queue = collections.deque(_items(vals[list_arg], ins[list_arg])) if list_arg is not None else None
        self._ones = []
        try:
            out = dl.OPS[op](self, *vals)
            ones = self._ones
        finally:
            self._queue, self._ones = saved
        return out, self.pass_on(r, out, vals, ins, ones)

    def pass_on(self, r, out, vals, ins, ones):
        if r == "none":
            return fill(out, EMPTY)
        if r == "union":
            return fill(out, frozenset().union(*map(flat, ins)) if ins else EMPTY)
        by_item = {}   # a plain list per item: a deque each costs several hundred bytes per row
        for x, xs, ys in ones:
            by_item.setdefault(id(x), []).append((xs, ys))

        def took(x):   # the next record for item x, in walk order
            q = by_item.get(id(x))
            return q.pop(0) if q else (EMPTY, EMPTY)
        if r == "filter":
            return [flat(xs) | flat(ys) for xs, ys in (took(x) for x in out)]
        if r == "map":   # each hands every item on once, in order
            return [flat(xs) | flat(ys) for _x, xs, ys in ones]
        if r == "group-map":
            return {k: [flat(xs) | flat(ys) for xs, ys in (took(x) for x in xs_)] for k, xs_ in out.items()}
        if r == "group-union":
            g, gs = vals[0], ins[0]
            res = {}
            for k in out:
                t = flat(gs.get(k, EMPTY)) if isinstance(gs, dict) else flat(gs)
                for x in (g.get(k) or []) if isinstance(g, dict) else []:
                    xs, ys = took(x)
                    t |= flat(ys)
                res[k] = t
            return res if isinstance(out, dict) else flat(gs)
        if r == "keywise-union":
            a, b = ins[0], ins[1]

            def side(s, k):
                return flat(s.get(k, EMPTY)) if isinstance(s, dict) else flat(s)
            return {k: side(a, k) | side(b, k) for k in out} if isinstance(out, dict) else flat(a) | flat(b)
        raise ValueError(r)

    # ---- programs
    def lcall(self, name, vals, ins, parent=None):
        p = self.T.program(name, self.scope)
        if p is None:   # a core word handed on by name, such as 'month of' to group
            return self.apply(self.T.words[name]["op"], vals, ins)
        takes = p["takes"].split("|")
        env = dl.Env(self, p, self.scope, dict(zip(takes, vals)), parent)
        env.lin = dict(zip(takes, ins))
        gives = p["gives"].split("|")
        if len(gives) == 1:
            return env.get(gives[0]), self.lin(env, gives[0], "thing")
        out = {g: env.get(g) for g in gives}
        return out, {g: self.lin(env, g, "thing") for g in gives}

    def call(self, name, vals, parent=None):
        out, self.out_lin = self.lcall(name, vals, [of_value(v) for v in vals], parent)
        return out

    def one(self, prog, x):
        """An item handed on by keep, each, group or add up each: its shape comes from the walk queue."""
        xs = None
        q = self._queue
        while q:
            it, s = q.popleft()
            if it is x:
                xs = s
                break
        if xs is None:
            xs = of_value(x)
        out, ys = self.lcall(prog, [x], [xs], self.cur)
        if self._ones is not None:
            self._ones.append((x, xs, ys))
        return out


def run(T, program, scope, inputs, rule_rows=None):
    """(answer, lineage): the same answer as derpish.run, and a lineage shape beside it."""
    p = T.program(program, scope)
    R = LRun(T, scope, rule_rows)
    vals = [inputs[t] for t in p["takes"].split("|")]
    out, lin = R.lcall(program, vals, [of_value(v) for v in vals])
    return out, lin


def rows_of(tags):
    return sorted((t[4:] for t in tags if t.startswith("row:")), key=lambda x: (len(x), x))


def rules_of(tags):
    return sorted(t[5:] for t in tags if t.startswith("rule:"))


def origins(tags, by_id):
    """R1 by lookup: the origin and learned_at of every row that made an answer."""
    return sorted({(by_id[i].origin, by_id[i].learned_at) for i in rows_of(tags)})


def main():
    T = dl.Language()
    data = [Row(i, r, "demo", "2026-12-25") for i, r in enumerate([
        {"day": "2026-01-05", "amount": "10.00", "kind": "A"}, {"day": "2026-01-20", "amount": "2.50", "kind": "B"},
        {"day": "2026-02-01", "amount": "7.00", "kind": "A"}, {"day": "2025-12-31", "amount": "99.00", "kind": "A"}], 1)]
    for prog in ("count by month", "amount by month"):
        out, lin = run(T, prog, "tables", {"rows": data})
        print(prog)
        for k, v in out.items():
            print("  %s = %s   rows %s   rules %s" % (k, v, rows_of(lin[k]), rules_of(lin[k])))


if __name__ == "__main__":
    main()
