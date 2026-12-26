# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Lineage per value for Derpish (standard R2, "the timeline where curation won"): every answer can say which rows
and which rule made it.

Each input row is a Row (a plain dict with a row id, and for R1 its origin and learned_at). The lineage run works
out the same values as derpish.run, and beside every value it carries a set of tags:

  row:<id>                         an input row that made the value
  rule:<program>/<step>=<arm>      an either (or held when) and the arm it took, so the rule that made it

How a word passes tags on is a row in rules.csv (op, rule, why), never code per word. A program that uses an op
with no rule row is refused by name (LineageRuleMissing), so no word is guessed.

  python lineage.py      the lineage of 'count by month' on a few rows, answer by answer"""
import collections
import collections.abc
import csv
import datetime as dt
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))
import derpish as dl  # noqa: E402

EMPTY = frozenset()
RULES = (
    "union",
    "none",
    "pick-arm",
    "key-read",
    "as-of-read",
    "record-new",
    "record-with",
    "compare-record",
    "filter",
    "sort-map",
    "map",
    "pick-one",
    "filter-union",
    "any-union",
    "every-union",
    "all-ones-union",
    "group-map",
    "split-map",
    "group-count",
    "group-union",
    "pile-map",
    "keywise-union",
    "group-keys",
    "group-values",
    "edge-group",
    "first-item",
    "last-item",
    "slice-head",
    "slice-tail",
    "slice-step",
    "number-map",
    "dedupe",
    "flatten-dedupe",
    "exclude-list",
    "filter-items",
    "next-item",
    "join-by",
    "branch-map",
)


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
# mapping of shapes that follows the value's own shape (a pile keeps one set per item, a count one set per key)
def _is_map(v):
    return isinstance(v, collections.abc.Mapping) and not isinstance(v, (dl.Counted, Row))


def _map_like(out, pairs):
    return dl._pile_map(pairs) if getattr(out, "_typed_groups", False) else dict(pairs)


def _map_get(m, k, default=EMPTY):
    return m[k] if isinstance(m, collections.abc.Mapping) and k in m else default


def of_value(v):
    if isinstance(v, Row):
        return v.tags
    if isinstance(v, list):
        return [of_value(x) for x in v]
    if _is_map(v):
        return _map_like(v, ((k, of_value(x)) for k, x in v.items()))
    return EMPTY


def flat(s):
    if isinstance(s, frozenset):
        return s
    if isinstance(s, list):
        return frozenset().union(*map(flat, s)) if s else EMPTY
    if isinstance(s, collections.abc.Mapping):
        return frozenset().union(*map(flat, s.values())) if s else EMPTY
    return EMPTY


def fill(v, tags):
    """A shape like value v with every leaf set to tags."""
    if isinstance(v, list):
        return [fill(x, tags) for x in v]
    if _is_map(v):
        return _map_like(v, ((k, fill(x, tags)) for k, x in v.items()))
    return tags


def add(tags, s):
    """tags added to every leaf of shape s."""
    if not tags:
        return s
    if isinstance(s, list):
        return [add(tags, x) for x in s]
    if isinstance(s, collections.abc.Mapping):
        return _map_like(s, ((k, add(tags, x)) for k, x in s.items()))
    return s | tags


def _elem_shapes(v, s):
    if not isinstance(v, list):
        return []
    if isinstance(s, list) and len(s) == len(v):
        return s
    return [flat(s)] * len(v)


def _items(v, s):
    """(item, its shape) for a list, or for each pile of a groups mapping, in the order the words walk them."""
    if isinstance(v, list):
        return list(zip(v, _elem_shapes(v, s)))
    if _is_map(v):
        out = []
        for k in dl.group_keys(v):
            xs = v[k]
            sk = _map_get(s, k, flat(s)) if isinstance(s, collections.abc.Mapping) else flat(s)
            if isinstance(xs, list):
                out += list(zip(xs, _elem_shapes(xs, sk)))
        return out
    return []


class LRun(dl.Run):
    """derpish.Run that carries lineage: same values, and env.lin[name] beside env.values[name]."""

    def __init__(self, T, scope, rule_rows=None, trace=None, data="unstated"):
        super().__init__(T, scope, trace, data)
        self.rules = rules() if rule_rows is None else rule_rows
        self.out_lin = EMPTY
        self._queue = None        # (item, its shape) for the program a higher-order word hands each item to
        self._ones = None         # (item, item shape, answer shape, answer) for each item handed on
        self._val_shapes = None   # fallback id(v) -> shape for non-queue higher-order calls (pair_up, retries)
        self._branch_input = None # (input_shape, pending_judge_shape) for branch-map (try_each)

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
        return self.apply(op, vals, ins, slots)

    def apply(self, op, vals, ins, slots=()):
        r = self.rule(op)
        waits = [v for v in vals if isinstance(v, dl.Waits)]
        if waits:
            return waits[0], frozenset().union(*map(flat, ins)) if ins else EMPTY
        saved = self._queue, self._ones, self._val_shapes, self._branch_input
        self._ones = []
        self._branch_input = None
        if r == "pile-map" and vals and _is_map(vals[0]):
            gs = ins[0]
            pairs = [(vals[0][k], _map_get(gs, k, flat(gs))) for k in dl.group_keys(vals[0])]
            self._queue = collections.deque(pairs)
            self._val_shapes = {id(v): s for v, s in pairs}
        elif r == "branch-map" and len(vals) >= 2:
            self._queue = None
            self._val_shapes = {}
            self._branch_input = [ins[1], None]
        else:
            list_arg = next((i for i, v in enumerate(vals) if isinstance(v, list) or _is_map(v)), None)
            if list_arg is not None:
                items = _items(vals[list_arg], ins[list_arg])
                self._queue = collections.deque(items)
                self._val_shapes = {id(it): s for it, s in items} if r == "all-ones-union" else None
            else:
                self._queue = None
                self._val_shapes = None
            if r == "all-ones-union" and len(vals) >= 2 and isinstance(vals[0], str):
                self._val_shapes = {id(vals[1]): ins[1]}
        has_prog = "program" in slots
        if has_prog:
            self.waiting.append([])
        try:
            out = dl.OPS[op](self, *vals)
            ones = self._ones
        finally:
            self._queue, self._ones, self._val_shapes, self._branch_input = saved
            got_waits = self.waiting.pop() if has_prog else []
        if got_waits:
            tags = frozenset().union(*(map(flat, ins)), *(flat(ys) for _x, _xs, ys, _v in ones))
            return got_waits[0], tags
        return out, self.pass_on(r, out, vals, ins, ones)

    def pass_on(self, r, out, vals, ins, ones):
        if r == "none":
            return fill(out, EMPTY)
        if r == "union":
            return fill(out, frozenset().union(*map(flat, ins)) if ins else EMPTY)
        if r == "key-read":
            m, ms, k, ks = vals[0], ins[0], vals[1], flat(ins[1])
            if isinstance(ms, collections.abc.Mapping) and k in ms:
                return add(ks, ms[k])
            return fill(out, flat(ms) | ks)
        if r == "as-of-read":
            m, ms, at, ats = vals[0], ins[0], vals[1], flat(ins[1])
            if isinstance(m, collections.abc.Mapping) and not isinstance(at, dl.Held) and not isinstance(out, dl.Held):
                keys = dl.held_last([k for k in m if not isinstance(k, dl.Held) and k <= at])
                if keys and isinstance(ms, collections.abc.Mapping) and keys[-1] in ms:
                    return add(ats, ms[keys[-1]])
            return fill(out, flat(ms) | ats)
        if r == "record-new":
            return {vals[0]: add(flat(ins[0]), ins[1])}
        if r == "record-with":
            base, bs, k, ks, vs = vals[0], ins[0], vals[1], flat(ins[1]), ins[2]
            if isinstance(base, collections.abc.Mapping):
                if isinstance(bs, collections.abc.Mapping):
                    res = dict(bs)
                else:
                    res = {fk: flat(bs) for fk in base}
                own = base.tags if isinstance(base, Row) else EMPTY
                res[k] = add(own | ks, vs)
                return res
            return fill(out, flat(bs) | ks | flat(vs))
        if r == "compare-record":
            return {"this": ins[0], "that": ins[1], "change": flat(ins[0]) | flat(ins[1])}
        if r == "first-item":
            if isinstance(out, dl.Held):
                return flat(ins[0])
            es = _elem_shapes(vals[0], ins[0])
            return es[0] if es else flat(ins[0])
        if r == "last-item":
            if isinstance(out, dl.Held):
                return flat(ins[0])
            es = _elem_shapes(vals[0], ins[0])
            return es[-1] if es else flat(ins[0])
        if r == "slice-head":
            if isinstance(out, dl.Held):
                return flat(ins[0]) | flat(ins[1])
            k = flat(ins[1])
            return [add(k, s) for s in _elem_shapes(vals[0], ins[0])[:len(out)]]
        if r == "slice-tail":
            if isinstance(out, dl.Held):
                return flat(ins[0]) | flat(ins[1])
            if not out:
                return []
            k = flat(ins[1])
            return [add(k, s) for s in _elem_shapes(vals[0], ins[0])[-len(out):]]
        if r == "slice-step":
            if isinstance(out, dl.Held):
                return flat(ins[0]) | flat(ins[1])
            step = dl._count(vals[1], "every nth")
            k = flat(ins[1])
            return [add(k, s) for s in _elem_shapes(vals[0], ins[0])[step - 1::step]]
        if r == "number-map":
            if isinstance(out, dl.Held):
                return flat(ins[0]) | flat(ins[1])
            k = flat(ins[1])
            return [{"n": flat(s) | k, "item": add(k, s)} for s in _elem_shapes(vals[0], ins[0])]
        if r == "dedupe":
            by_val = {}
            for x, s in zip(vals[0], _elem_shapes(vals[0], ins[0])):
                tk = (type(x), x)
                by_val[tk] = by_val.get(tk, EMPTY) | flat(s)
            return [by_val.get((type(y), y), flat(ins[0])) for y in out]
        if r == "flatten-dedupe":
            by_val = {}
            for sub, sub_s in zip(vals[0], _elem_shapes(vals[0], ins[0])):
                for x, s in zip(sub, _elem_shapes(sub, sub_s)):
                    tk = (type(x), x)
                    by_val[tk] = by_val.get(tk, EMPTY) | flat(s)
            return [by_val.get((type(y), y), flat(ins[0])) for y in out]
        if r == "exclude-list":
            ex = flat(ins[1])
            by_id = {}
            for x, s in zip(vals[0], _elem_shapes(vals[0], ins[0])):
                by_id.setdefault(id(x), []).append(s)
            return [add(ex, by_id[id(y)].pop(0) if by_id.get(id(y)) else flat(ins[0])) for y in out]
        if r == "filter-items":
            sk = flat(ins[1])
            pairs = list(zip(vals[0], _elem_shapes(vals[0], ins[0])))
            if isinstance(out, dl.Held):
                for row, s in pairs:
                    if isinstance(row, dl.Held) or not isinstance(row, dict) or row.get("can") is None:
                        return flat(s) | sk
                return flat(ins[0]) | sk
            by_id = {}
            for x, s in pairs:
                by_id.setdefault(id(x), []).append(s)
            return [add(sk, by_id[id(y)].pop(0) if by_id.get(id(y)) else flat(ins[0])) for y in out]
        if r == "next-item":
            if isinstance(out, dl.Held):
                return flat(ins[0]) | flat(ins[1])
            xs = list(vals[0])
            es = _elem_shapes(xs, ins[0])
            idx = xs.index(vals[1])
            nxt = (idx + 1) % len(xs)
            return flat(es[idx]) | flat(es[nxt]) | flat(ins[1])
        if r == "group-keys":
            gs = ins[0]
            if isinstance(gs, collections.abc.Mapping):
                return [flat(gs[k]) for k in out]
            return [flat(gs)] * len(out)
        if r == "group-values":
            gs = ins[0]
            if isinstance(gs, collections.abc.Mapping):
                return [gs[k] for k in dl.group_keys(vals[0])]
            return [flat(gs)] * len(out)
        if r == "edge-group":
            gs, amt = ins[0], flat(ins[1])
            return _map_like(out, ((k, flat(_map_get(gs, k, flat(gs))) | amt) for k in out))
        if r == "join-by":
            left_pairs = list(zip(vals[0], _elem_shapes(vals[0], ins[0])))
            right_pairs = list(zip(vals[1], _elem_shapes(vals[1], ins[1])))
            left_q = {}
            for x, s in left_pairs:
                left_q.setdefault(id(x), []).append(s)
            right_s = {id(y): s for y, s in right_pairs}
            key_name, sk = vals[2], flat(ins[2])
            res = []
            for entry in out:
                if not isinstance(entry, dict):
                    q = left_q.get(id(entry))
                    res.append(add(sk, q.pop(0) if q else flat(ins[0])))
                    continue
                x, right, k = entry["this"], entry["that"], entry["key"]
                q = left_q.get(id(x)) if x is not None else None
                sx = q.pop(0) if q else EMPTY
                if right is not None and not isinstance(right, dl.Held) and id(right) in right_s:
                    sy = right_s[id(right)]
                elif isinstance(right, dl.Held) and right.kind == "readings":
                    sy = frozenset().union(*(flat(s) for y, s in right_pairs if isinstance(y, dict) and y.get(key_name) == k))
                else:
                    sy = EMPTY
                if x is None:
                    res.append({"key": flat(sy) | sk, "this": flat(sy) | sk, "that": add(sk, sy)})
                elif right is None or isinstance(right, dl.Held):
                    res.append({"key": flat(sx) | sk, "this": add(sk, sx), "that": flat(sx) | flat(sy) | sk})
                else:
                    res.append({"key": flat(sx) | sk, "this": add(sk, sx), "that": add(flat(sx) | sk, sy)})
            return res
        if r == "branch-map":
            options = vals[0]
            opt_shapes = _elem_shapes(options, ins[0])
            res, idx = {}, 0
            for o, opt_s in zip(options, opt_shapes):
                _x, _xs, ys_o, got = ones[idx]
                idx += 1
                if isinstance(got, dl.Held):
                    ys_j = ys_o
                else:
                    _gx, _gxs, ys_j, _gv = ones[idx]
                    idx += 1
                ot = flat(opt_s)
                res[o] = {"result": add(ot, ys_o), "how it went": add(ot, ys_j)}
            return res

        by_item = {}   # a plain list per item: a deque each costs several hundred bytes per row
        for x, xs, ys, _v in ones:
            by_item.setdefault(id(x), []).append((xs, ys))

        def took(x):   # the next record for item x, in walk order
            q = by_item.get(id(x))
            return q.pop(0) if q else (EMPTY, EMPTY)

        if r in ("filter", "sort-map"):
            return [add(flat(ys), xs) for xs, ys in (took(x) for x in out)]
        if r == "map":   # each hands every item on once, in order
            return [add(flat(xs), ys) for _x, xs, ys, _v in ones]
        if r == "pick-one":
            if isinstance(out, dl.Held):
                extra = frozenset().union(*(flat(ys) for _x, _xs, ys, _v in ones)) if ones else EMPTY
                return flat(ins[0]) | extra
            xs, ys = took(out)
            return add(flat(ys), xs)
        if r == "filter-union":
            tags = [flat(xs) | flat(ys) for _x, xs, ys, v in ones if v]
            return frozenset().union(*tags) if tags else EMPTY
        if r == "any-union":
            picked = [flat(xs) | flat(ys) for _x, xs, ys, v in ones if (v if out else True)]
            return frozenset().union(*picked) if picked else flat(ins[0])
        if r == "every-union":
            if isinstance(out, dl.Held):
                return flat(ins[0])
            picked = [flat(xs) | flat(ys) for _x, xs, ys, v in ones if (True if out else not v)]
            return frozenset().union(*picked) if picked else flat(ins[0])
        if r == "all-ones-union":
            tags = list(map(flat, ins)) + [flat(ys) for _x, _xs, ys, _v in ones]
            return fill(out, frozenset().union(*tags) if tags else EMPTY)
        if r == "group-map":
            return _map_like(out, ((k, [add(flat(ys), xs) for xs, ys in (took(x) for x in xs_)]) for k, xs_ in out.items()))
        if r == "split-map":
            cut = flat(ins[2])
            res = {}
            for k, xs_ in out.items():
                if k == "held":
                    at_bad = isinstance(vals[2], dl.Held) or vals[2] is None
                    res[k] = [flat(xs) | flat(ys) | cut for _x, xs, ys, v in ones
                              if at_bad or isinstance(v, dl.Held) or v is None]
                else:
                    res[k] = [add(flat(ys) | cut, xs) for xs, ys in (took(x) for x in xs_)]
            return res
        if r == "group-count":
            acc = {}
            for _x, xs, ys, v in ones:
                tk = (type(v), v)
                acc[tk] = acc.get(tk, EMPTY) | flat(xs) | flat(ys)
            return _map_like(out, ((k, acc.get((type(k), k), EMPTY)) for k in out))
        if r == "pile-map":
            if not _is_map(out):
                return flat(ins[0])
            keys = list(dl.group_keys(vals[0]))
            return _map_like(out, ((k, ones[i][2]) for i, k in enumerate(keys)))
        if r == "group-union":
            g, gs = vals[0], ins[0]
            if not _is_map(out):
                return flat(gs)
            pairs = []
            for k in out:
                t = flat(_map_get(gs, k, EMPTY)) if isinstance(gs, collections.abc.Mapping) else flat(gs)
                pile = g[k] if isinstance(g, collections.abc.Mapping) and k in g else []
                for x in (pile or []) if isinstance(pile, list) else []:
                    _xs, ys = took(x)
                    t |= flat(ys)
                pairs.append((k, t))
            return _map_like(out, pairs)
        if r == "keywise-union":
            a, b = ins[0], ins[1]

            def side(s, k):
                return flat(_map_get(s, k, EMPTY)) if isinstance(s, collections.abc.Mapping) else flat(s)
            if not _is_map(out):
                return flat(a) | flat(b)
            return _map_like(out, ((k, side(a, k) | side(b, k)) for k in out))
        raise ValueError(r)

    # ---- programs
    def lcall(self, name, vals, ins, parent=None):
        p = self.T.program(name, self.scope)
        if p is None:   # a core word handed on by name, such as 'month of' to group
            return self.apply(self.T.words[name]["op"], vals, ins, self.T.slots(name, self.scope)[0])
        waits = self.T.gate(p, self.data)
        if waits is not None:
            return waits, frozenset().union(*map(flat, ins)) if ins else EMPTY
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
        """An item handed on by keep, each, group, each pile, try each, ...: its shape comes from the walk queue."""
        xs = None
        is_judge = False
        if self._branch_input is not None:
            if self._branch_input[1] is not None:
                xs = self._branch_input[1]
                self._branch_input[1] = None
                is_judge = True
            else:
                xs = self._branch_input[0]
        else:
            q = self._queue
            while q:
                it, s = q.popleft()
                if it is x:
                    xs = s
                    break
            if xs is None and self._val_shapes and id(x) in self._val_shapes:
                xs = self._val_shapes[id(x)]
            if xs is None and isinstance(x, list) and self._val_shapes and any(id(el) in self._val_shapes for el in x):
                xs = [self._val_shapes.get(id(el), of_value(el)) for el in x]
        if xs is None:
            xs = of_value(x)
        out, ys = self.lcall(prog, [x], [xs], self.cur)
        if isinstance(out, dl.Waits) and self.waiting:
            self.waiting[-1].append(out)
        if self._branch_input is not None and not is_judge and not isinstance(out, dl.Held):
            self._branch_input[1] = ys
        if self._ones is not None:
            self._ones.append((x, xs, ys, out))
        return out


def run(T, program, scope, inputs, rule_rows=None, trace=None, data="unstated", *, review_on=None):
    """(answer, lineage): the same answer as derpish.run, and a lineage shape beside it."""
    p = T.program(program, scope)
    takes = p["takes"].split("|")
    vals = [inputs[t] for t in takes]
    in_shapes = [of_value(v) for v in vals]
    holds = []
    for name in takes:
        term = T.term(name, scope)
        deadline = (term or {}).get("review_by")
        if not deadline:
            continue
        try:
            due = dt.date.fromisoformat(deadline)
            if due.isoformat() != deadline:
                raise ValueError
        except ValueError:
            reason = "invalid review_by date"
        else:
            if type(review_on) is dt.date and review_on <= due:
                continue
            reason = "review overdue" if type(review_on) is dt.date else "review date required"
        holds.append(dl.Held("%s: %s (review by %s)" % (name, reason, deadline), "cannot judge"))
    if holds:
        return dl.Held.join(holds), frozenset().union(*map(flat, in_shapes)) if in_shapes else EMPTY
    R = LRun(T, scope, rule_rows, trace, data)
    out, lin = R.lcall(program, vals, in_shapes)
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
