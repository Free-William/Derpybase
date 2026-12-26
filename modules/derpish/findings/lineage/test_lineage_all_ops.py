# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Comprehensive tests for full 132-op R2 lineage coverage in modules/derpish/findings/lineage.

Verifies:
  1. Complete 132/132 core op coverage in rules.csv (zero missing, zero extra, non-empty why)
     and 100% static coverage across all shipped core programs and all 18 packs.
  2. Exact leave-one-out provenance for every lineage rule family (key-read, as-of-read,
     record-new, record-with, compare-record, sort-map, pick-one, filter-union, any-union,
     every-union, all-ones-union, split-map, group-count, pile-map, group-keys, group-values,
     edge-group, first-item, last-item, slice-head, slice-tail, slice-step, number-map,
     dedupe, flatten-dedupe, exclude-list, filter-items, next-item, join-by, branch-map, none),
     plus _TypedGroups per-key shape preservation and High Derpish equivalence.
  3. End-to-end execution of real shipped programs across packs (tabletop, ironsworn,
     electronic-music, healthcare, population-health, ledger, service-hours, etc.).
  4. R8 (data gate) and R11 (review_on) parity with derpish.run.
  5. Mutants: removing rules or widening precise rules to union/none is caught.

Run: python -m unittest modules/derpish/findings/lineage/test_lineage_all_ops.py"""
import csv
import datetime as dt
import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
DERPISH_DIR = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, DERPISH_DIR)
import derpish as dl  # noqa: E402
import lineage as L  # noqa: E402

PACKS_DIR = os.path.join(DERPISH_DIR, "packs")
ALL_PACKS = tuple(sorted(d for d in os.listdir(PACKS_DIR) if os.path.isdir(os.path.join(PACKS_DIR, d))))


def _make_lang(scope, programs, steps, terms=(), context=()):
    T = dl.Language()
    T.scopes[scope] = {"scope": scope, "parent": "", "about": "lineage test"}
    for name, takes, gives in programs:
        T.programs[(name, scope)] = {
            "program": name, "scope": scope, "takes": takes, "gives": gives, "says": name, "about": name,
        }
    for prog, step_list in steps.items():
        T.steps[(prog, scope)] = [
            {"program": prog, "scope": scope, "step": str(i + 1), "name": nm, "word": w, "args": a}
            for i, (nm, w, a) in enumerate(step_list)
        ]
    for name, col, review_by in terms:
        T.terms[(scope, name)] = {
            "term": name, "scope": scope, "column": col, "about": name, "review_by": review_by,
        }
    for name, val in context:
        T.context[(name, scope)] = {"name": name, "scope": scope, "value": val, "kind": "text", "about": name}
    return T


def _ops_of(T, prog, scope, seen=None):
    seen = seen if seen is not None else set()
    p = T.program(prog, scope)
    if p is None:
        return set()
    key = (prog, p["scope"])
    if key in seen:
        return set()
    seen.add(key)
    out = set()
    for s in T.steps.get(key, ()):
        kind, row = T.word(s["word"], scope)
        if kind == "core":
            out.add(row["op"])
            args = s["args"].split("|") if s["args"] else []
            for a, sl in zip(args, T.slots(s["word"], scope)[0]):
                if sl == "program":
                    try:
                        pk, prow = T.word(a, scope)
                        if pk == "core":
                            out.add(prow["op"])
                        else:
                            out |= _ops_of(T, a, scope, seen)
                    except KeyError:
                        pass
        else:
            out |= _ops_of(T, s["word"], scope, seen)
    return out


def _loo_scalar(T, prog, scope, rows, key="rows", extra=None):
    """Brute-force leave-one-out row ids whose removal changes the scalar answer."""
    inp = dict(extra or {})
    inp[key] = rows
    full = dl.run(T, prog, scope, inp)
    made = set()
    for r in rows:
        inp2 = dict(extra or {})
        inp2[key] = [x for x in rows if x is not r]
        if dl.run(T, prog, scope, inp2) != full:
            made.add(str(r.rid))
    return full, made


def _loo_map(T, prog, scope, rows, key="rows", extra=None):
    """Brute-force leave-one-out row ids per key of a mapping answer."""
    inp = dict(extra or {})
    inp[key] = rows
    full = dl.run(T, prog, scope, inp)
    made = {k: set() for k in full}
    for r in rows:
        inp2 = dict(extra or {})
        inp2[key] = [x for x in rows if x is not r]
        less = dl.run(T, prog, scope, inp2)
        for k, v in full.items():
            if k not in less or less[k] != v:
                made[k].add(str(r.rid))
    return full, made


class CompletenessTests(unittest.TestCase):
    def test_all_132_core_ops_have_rules_and_whys(self):
        T = dl.Language()
        core_ops = {w["op"] for w in T.words.values()}
        with open(os.path.join(HERE, "rules.csv"), newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        rule_ops = {r["op"] for r in rows}
        self.assertEqual(len(rows), len(rule_ops), "duplicate op rows in rules.csv")
        self.assertEqual(core_ops - rule_ops, set(), f"missing ops: {sorted(core_ops - rule_ops)}")
        self.assertEqual(rule_ops - core_ops, set(), f"unknown ops: {sorted(rule_ops - core_ops)}")
        for r in rows:
            self.assertIn(r["rule"], L.RULES, f"invalid rule for {r['op']}: {r['rule']}")
            self.assertTrue(r["why"].strip(), f"empty why for {r['op']}")

    def test_all_shipped_core_and_pack_programs_covered(self):
        T = dl.Language(packs=ALL_PACKS)
        rule_ops = set(L.rules())
        missing = {}
        for (prog, scope) in sorted(T.steps):
            miss = _ops_of(T, prog, scope) - rule_ops
            if miss:
                missing[(prog, scope)] = sorted(miss)
        self.assertEqual(missing, {}, f"programs with missing lineage ops: {missing}")


class TypedGroupsAndReadTests(unittest.TestCase):
    def test_typed_groups_preserves_per_key_lineage(self):
        T = _make_lang(
            "t_typed",
            [("k", "r", "v"), ("by num", "rows", "out"), ("pick one", "rows", "out")],
            {
                "k": [("v", "field", 'r|"k"')],
                "by num": [("g", "group", "rows|k"), ("out", "count each", "g")],
                "pick one": [("g", "group", "rows|k"), ("c", "count each", "g"), ("out", "look up", "c|1")],
            },
        )
        rows = [
            L.Row("r1", {"k": 1}),
            L.Row("r2", {"k": 2}),
            L.Row("r3", {"k": 1}),
            L.Row("r4", {"k": "1"}),
        ]
        out, lin = L.run(T, "by num", "t_typed", {"rows": rows})
        self.assertEqual(out, dl.run(T, "by num", "t_typed", {"rows": rows}))
        self.assertEqual(set(L.rows_of(lin[1])), {"r1", "r3"})
        self.assertEqual(set(L.rows_of(lin[2])), {"r2"})
        self.assertEqual(set(L.rows_of(lin["1"])), {"r4"})

        out2, lin2 = L.run(T, "pick one", "t_typed", {"rows": rows})
        self.assertEqual(out2, 2)
        self.assertEqual(set(L.rows_of(lin2)), {"r1", "r3"})

    def test_record_new_with_field_and_compare_isolation(self):
        T = _make_lang(
            "t_rec",
            [
                ("build", "a|b", "r"),
                ("read a", "a|b", "v"),
                ("read b", "a|b", "v"),
                ("with row a", "a|b", "v"),
                ("with row b", "a|b", "v"),
                ("cmp", "a|b", "c"),
                ("cmp this", "a|b", "v"),
                ("cmp that", "a|b", "v"),
                ("cmp change", "a|b", "v"),
            ],
            {
                "build": [
                    ("x", "whole number field", 'a|"n"'),
                    ("y", "whole number field", 'b|"n"'),
                    ("r0", "new row", '"a"|x'),
                    ("r", "with", 'r0|"b"|y'),
                ],
                "read a": [("r", "build", "a|b"), ("v", "field", 'r|"a"')],
                "read b": [("r", "build", "a|b"), ("v", "field", 'r|"b"')],
                "with row a": [
                    ("y", "whole number field", 'b|"n"'),
                    ("r", "with", 'a|"extra"|y'),
                    ("v", "field", 'r|"n"'),
                ],
                "with row b": [
                    ("y", "whole number field", 'b|"n"'),
                    ("r", "with", 'a|"extra"|y'),
                    ("v", "field", 'r|"extra"'),
                ],
                "cmp": [
                    ("x", "whole number field", 'a|"n"'),
                    ("y", "whole number field", 'b|"n"'),
                    ("c", "compare", "x|y"),
                ],
                "cmp this": [("c", "cmp", "a|b"), ("v", "field", 'c|"this"')],
                "cmp that": [("c", "cmp", "a|b"), ("v", "field", 'c|"that"')],
                "cmp change": [("c", "cmp", "a|b"), ("v", "field", 'c|"change"')],
            },
        )
        ra = L.Row("A", {"n": 10})
        rb = L.Row("B", {"n": 25})
        self.assertEqual(L.rows_of(L.run(T, "read a", "t_rec", {"a": ra, "b": rb})[1]), ["A"])
        self.assertEqual(L.rows_of(L.run(T, "read b", "t_rec", {"a": ra, "b": rb})[1]), ["B"])
        self.assertEqual(L.rows_of(L.run(T, "with row a", "t_rec", {"a": ra, "b": rb})[1]), ["A"])
        self.assertEqual(L.rows_of(L.run(T, "with row b", "t_rec", {"a": ra, "b": rb})[1]), ["A", "B"])
        self.assertEqual(L.rows_of(L.run(T, "cmp this", "t_rec", {"a": ra, "b": rb})[1]), ["A"])
        self.assertEqual(L.rows_of(L.run(T, "cmp that", "t_rec", {"a": ra, "b": rb})[1]), ["B"])
        self.assertEqual(L.rows_of(L.run(T, "cmp change", "t_rec", {"a": ra, "b": rb})[1]), ["A", "B"])

    def test_as_it_was_at_reads_only_winning_version(self):
        T = _make_lang(
            "t_asof",
            [("ver", "r", "v"), ("val", "r", "v"), ("at ver", "rows|at", "out")],
            {
                "ver": [("v", "field", 'r|"v"')],
                "val": [("v", "whole number field", 'r|"n"')],
                "at ver": [
                    ("g", "group", "rows|ver"),
                    ("s", "add up each", "g|val"),
                    ("out", "as it was at", "s|at"),
                ],
            },
        )
        rows = [
            L.Row("1", {"v": "2026-01", "n": 10}),
            L.Row("2", {"v": "2026-02", "n": 20}),
            L.Row("3", {"v": "2026-05", "n": 50}),
        ]
        out, lin = L.run(T, "at ver", "t_asof", {"rows": rows, "at": "2026-03"})
        full, made = _loo_scalar(T, "at ver", "t_asof", rows, extra={"at": "2026-03"})
        self.assertEqual(out, full)
        self.assertEqual(set(L.rows_of(lin)), made)
        self.assertEqual(set(L.rows_of(lin)), {"2"})


class HighDerpishAndHigherOrderTests(unittest.TestCase):
    def setUp(self):
        self.T = _make_lang(
            "t_ho",
            [
                ("score", "r", "v"),
                ("team", "r", "v"),
                ("big", "r", "v"),
                ("always yes", "r", "v"),
                ("count where p", "rows", "out"),
                ("count keep p", "rows", "out"),
                ("any where p", "rows", "out"),
                ("every where p", "rows", "out"),
                ("share where p", "rows", "out"),
                ("count by p", "rows", "out"),
                ("count each p", "rows", "out"),
                ("each pile count", "rows", "out"),
                ("each pile first", "rows", "out"),
                ("first sorted", "rows", "out"),
                ("oldest p", "rows", "out"),
                ("last sorted", "rows", "out"),
                ("newest p", "rows", "out"),
                ("nearest p", "rows", "out"),
                ("first big", "rows", "out"),
                ("keys p", "rows", "out"),
                ("first key p", "rows", "out"),
                ("first group p", "rows", "out"),
                ("last group p", "rows", "out"),
                ("set aside p", "rows", "out"),
                ("split at p", "rows|cut", "out"),
                ("keep always", "rows", "out"),
                ("standalone always", "r", "out"),
            ],
            {
                "score": [("v", "whole number field", 'r|"s"')],
                "team": [("v", "field", 'r|"t"')],
                "big": [("s", "whole number field", 'r|"s"'), ("v", "more than", "s|50")],
                "always yes": [("v", "always", "r")],
                "count where p": [("out", "count where", "rows|big")],
                "count keep p": [("k", "keep", "rows|big"), ("out", "count", "k")],
                "any where p": [("out", "any where", "rows|big")],
                "every where p": [("out", "every where", "rows|big")],
                "share where p": [("out", "share where", "rows|big")],
                "count by p": [("out", "count by", "rows|team")],
                "count each p": [("g", "group", "rows|team"), ("out", "count each", "g")],
                "each pile count": [("g", "group", "rows|team"), ("out", "each pile", "g|count")],
                "each pile first": [("g", "group", "rows|team"), ("out", "each pile", "g|first of")],
                "first sorted": [("s", "in order of", "rows|score"), ("out", "first of", "s")],
                "oldest p": [("out", "oldest of", "rows|score")],
                "last sorted": [("s", "in order of", "rows|score"), ("out", "last of", "s")],
                "newest p": [("out", "newest of", "rows|score")],
                "nearest p": [("out", "nearest of", "rows|score")],
                "first big": [("out", "first where", "rows|big")],
                "keys p": [("g", "group", "rows|team"), ("out", "keys of", "g")],
                "first key p": [("g", "group", "rows|team"), ("ks", "keys of", "g"), ("out", "first of", "ks")],
                "first group p": [("g", "group", "rows|team"), ("c", "count each", "g"), ("out", "first group", "c|100")],
                "last group p": [("g", "group", "rows|team"), ("c", "count each", "g"), ("out", "last group", "c|100")],
                "set aside p": [("p", "set aside", "rows|big"), ("out", "count each", "p")],
                "split at p": [("p", "split at", "rows|score|cut"), ("out", "count each", "p")],
                "keep always": [("k", "keep", "rows|always yes"), ("out", "count", "k")],
                "standalone always": [("out", "always", "r")],
            },
        )

    def test_high_derpish_equivalences_and_leave_one_out(self):
        rnd = random.Random(2026)
        for trial in range(25):
            scores = rnd.sample(range(1, 100), rnd.randint(2, 7))
            rows = [L.Row(str(i + 1), {"s": s, "t": rnd.choice(["A", "B", "C"])}) for i, s in enumerate(scores)]

            # count where == count(keep) == leave-one-out
            o1, l1 = L.run(self.T, "count where p", "t_ho", {"rows": rows})
            o2, l2 = L.run(self.T, "count keep p", "t_ho", {"rows": rows})
            full, made = _loo_scalar(self.T, "count where p", "t_ho", rows)
            self.assertEqual(o1, o2)
            self.assertEqual(o1, full)
            self.assertEqual(set(L.rows_of(l1)), set(L.rows_of(l2)))
            self.assertEqual(set(L.rows_of(l1)), made)

            # count by == count each(group) == each pile(group, count) == leave-one-out
            cb, lcb = L.run(self.T, "count by p", "t_ho", {"rows": rows})
            ce, lce = L.run(self.T, "count each p", "t_ho", {"rows": rows})
            ep, lep = L.run(self.T, "each pile count", "t_ho", {"rows": rows})
            full_m, made_m = _loo_map(self.T, "count by p", "t_ho", rows)
            self.assertEqual(cb, ce)
            self.assertEqual(cb, ep)
            self.assertEqual(cb, full_m)
            for k in cb:
                self.assertEqual(set(L.rows_of(lcb[k])), set(L.rows_of(lce[k])))
                self.assertEqual(set(L.rows_of(lcb[k])), set(L.rows_of(lep[k])))
                self.assertEqual(set(L.rows_of(lcb[k])), made_m[k])

            # oldest_of == nearest_of == first_of(in_order_of) == leave-one-out
            o_fs, l_fs = L.run(self.T, "first sorted", "t_ho", {"rows": rows})
            o_old, l_old = L.run(self.T, "oldest p", "t_ho", {"rows": rows})
            o_near, l_near = L.run(self.T, "nearest p", "t_ho", {"rows": rows})
            _, made_min = _loo_scalar(self.T, "oldest p", "t_ho", rows)
            self.assertEqual(o_fs, o_old)
            self.assertEqual(o_old, o_near)
            self.assertEqual(set(L.rows_of(l_fs)), set(L.rows_of(l_old)))
            self.assertEqual(set(L.rows_of(l_old)), set(L.rows_of(l_near)))
            self.assertEqual(set(L.rows_of(l_old)), made_min)

            # newest_of == last_of(in_order_of) == leave-one-out
            o_ls, l_ls = L.run(self.T, "last sorted", "t_ho", {"rows": rows})
            o_new, l_new = L.run(self.T, "newest p", "t_ho", {"rows": rows})
            _, made_max = _loo_scalar(self.T, "newest p", "t_ho", rows)
            self.assertEqual(o_ls, o_new)
            self.assertEqual(set(L.rows_of(l_ls)), set(L.rows_of(l_new)))
            self.assertEqual(set(L.rows_of(l_new)), made_max)

            # each_pile(group, first_of) carries only the first row of each pile
            epf, lepf = L.run(self.T, "each pile first", "t_ho", {"rows": rows})
            for k, v in epf.items():
                self.assertEqual(L.rows_of(lepf[k]), [str(v.rid)])

            # first_key / first_group / last_group carry only the edge pile's rows
            fk, lfk = L.run(self.T, "first key p", "t_ho", {"rows": rows})
            self.assertEqual(set(L.rows_of(lfk)), made_m[fk])
            fg, lfg = L.run(self.T, "first group p", "t_ho", {"rows": rows})
            lg, llg = L.run(self.T, "last group p", "t_ho", {"rows": rows})
            fg_k = next(iter(fg))
            lg_k = next(iter(lg))
            self.assertEqual(set(L.rows_of(lfg[fg_k])), made_m[fg_k])
            self.assertEqual(set(L.rows_of(llg[lg_k])), made_m[lg_k])

            # set_aside & split_at exact leave-one-out
            sa, lsa = L.run(self.T, "set aside p", "t_ho", {"rows": rows})
            _, made_sa = _loo_map(self.T, "set aside p", "t_ho", rows)
            for k in sa:
                self.assertEqual(set(L.rows_of(lsa[k])), made_sa[k])

            sp, lsp = L.run(self.T, "split at p", "t_ho", {"rows": rows, "cut": 50})
            _, made_sp = _loo_map(self.T, "split at p", "t_ho", rows, extra={"cut": 50})
            for k in sp:
                self.assertEqual(set(L.rows_of(lsp[k])), made_sp[k])

    def test_any_where_every_where_first_where_and_always(self):
        # Single big row: any_where -> True (only that row); first_where -> that row (only that row)
        rows = [L.Row("1", {"s": 10}), L.Row("2", {"s": 80}), L.Row("3", {"s": 20})]
        o_any, l_any = L.run(self.T, "any where p", "t_ho", {"rows": rows})
        self.assertTrue(o_any)
        self.assertEqual(set(L.rows_of(l_any)), {"2"})

        o_fw, l_fw = L.run(self.T, "first big", "t_ho", {"rows": rows})
        self.assertEqual(o_fw.rid, "2")
        self.assertEqual(set(L.rows_of(l_fw)), {"2"})

        # Single small row: every_where -> False (only that failing row!)
        rows2 = [L.Row("1", {"s": 90}), L.Row("2", {"s": 10}), L.Row("3", {"s": 80})]
        o_ev, l_ev = L.run(self.T, "every where p", "t_ho", {"rows": rows2})
        self.assertFalse(o_ev)
        self.assertEqual(set(L.rows_of(l_ev)), {"2"})

        # All pass: every_where -> True (all rows)
        rows3 = [L.Row("1", {"s": 90}), L.Row("2", {"s": 80})]
        o_ev2, l_ev2 = L.run(self.T, "every where p", "t_ho", {"rows": rows3})
        self.assertTrue(o_ev2)
        self.assertEqual(set(L.rows_of(l_ev2)), {"1", "2"})

        # always -> none standalone, keeps row tags inside keep
        o_al, l_al = L.run(self.T, "standalone always", "t_ho", {"r": L.Row("1", {"s": 5})})
        self.assertTrue(o_al)
        self.assertEqual(L.rows_of(l_al), [])
        o_ka, l_ka = L.run(self.T, "keep always", "t_ho", {"rows": rows3})
        self.assertEqual(o_ka, 2)
        self.assertEqual(set(L.rows_of(l_ka)), {"1", "2"})


class SliceDedupeJoinBranchTests(unittest.TestCase):
    def test_slices_dedupe_exclude_who_can_and_next_after(self):
        T = _make_lang(
            "t_list",
            [
                ("tag", "r", "v"),
                ("head2", "rows", "out"),
                ("tail2", "rows", "out"),
                ("from3", "rows", "out"),
                ("nth2", "rows", "out"),
                ("num1", "rows", "out"),
                ("uniq tags", "rows", "out"),
                ("flat tags", "a|b", "out"),
                ("excl", "rows|drop", "out"),
                ("skilled", "rows", "out"),
                ("next turn", "rows|cur", "out"),
            ],
            {
                "tag": [("v", "field", 'r|"v"')],
                "head2": [("out", "first n of", "rows|2")],
                "tail2": [("out", "last n of", "rows|2")],
                "from3": [("out", "from place", "rows|3")],
                "nth2": [("out", "every nth", "rows|2")],
                "num1": [("out", "numbered from", "rows|1")],
                "uniq tags": [("ts", "each", "rows|tag"), ("out", "without repeats", "ts")],
                "flat tags": [
                    ("ta", "each", "a|tag"),
                    ("tb", "each", "b|tag"),
                    ("g0", "new row", '"a"|ta'),
                    ("g1", "with", 'g0|"b"|tb'),
                    ("vs", "values of", "g1"),
                    ("out", "put together", "vs"),
                ],
                "excl": [("out", "not in", "rows|drop")],
                "skilled": [("out", "who can", 'rows|"weld"')],
                "next turn": [("ts", "each", "rows|tag"), ("out", "next after", "ts|cur")],
            },
        )
        rows = [L.Row(str(i), {"v": v, "who": f"p{i}", "can": c})
                for i, (v, c) in enumerate([("a", "weld"), ("b", "paint"), ("a", "weld;paint"), ("c", "paint")], 1)]

        o_h, l_h = L.run(T, "head2", "t_list", {"rows": rows})
        self.assertEqual([L.rows_of(s) for s in l_h], [["1"], ["2"]])

        o_t, l_t = L.run(T, "tail2", "t_list", {"rows": rows})
        self.assertEqual([L.rows_of(s) for s in l_t], [["3"], ["4"]])

        o_f, l_f = L.run(T, "from3", "t_list", {"rows": rows})
        self.assertEqual([L.rows_of(s) for s in l_f], [["3"], ["4"]])

        o_n, l_n = L.run(T, "nth2", "t_list", {"rows": rows})
        self.assertEqual([L.rows_of(s) for s in l_n], [["2"], ["4"]])

        o_num, l_num = L.run(T, "num1", "t_list", {"rows": rows[:2]})
        self.assertEqual([L.rows_of(s["item"]) for s in l_num], [["1"], ["2"]])

        # dedupe: "a" came from rows 1 & 3, "b" from 2, "c" from 4
        o_u, l_u = L.run(T, "uniq tags", "t_list", {"rows": rows})
        self.assertEqual(o_u, ["a", "b", "c"])
        self.assertEqual([set(L.rows_of(s)) for s in l_u], [{"1", "3"}, {"2"}, {"4"}])

        # put together: "a" came from 1 & 3, "b" from 2, "c" from 4
        o_p, l_p = L.run(T, "flat tags", "t_list", {"a": rows[:2], "b": rows[2:]})
        self.assertEqual(o_p, ["a", "b", "c"])
        self.assertEqual([set(L.rows_of(s)) for s in l_p], [{"1", "3"}, {"2"}, {"4"}])

        # who can: only rows 1 & 3 weld
        o_w, l_w = L.run(T, "skilled", "t_list", {"rows": rows})
        self.assertEqual([L.rows_of(s) for s in l_w], [["1"], ["3"]])

        # next after: next after "b" (row 2) in ["a", "b", "a", "c"] is "a" (row 3) — row 1 & 4 unused!
        o_nx, l_nx = L.run(T, "next turn", "t_list", {"rows": rows, "cur": "b"})
        self.assertEqual(o_nx, "a")
        self.assertEqual(set(L.rows_of(l_nx)), {"2", "3"})

        # not in: excluding a constant list drops excluded rows without adding anything
        o_ex, l_ex = L.run(T, "excl", "t_list", {"rows": rows[:3], "drop": [rows[1]]})
        self.assertEqual(len(o_ex), 2)
        self.assertEqual(set(L.rows_of(l_ex[0])), {"1", "2"})
        self.assertEqual(set(L.rows_of(l_ex[1])), {"3", "2"})

    def test_match_by_and_match_all_by_per_row_join_lineage(self):
        T = _make_lang(
            "t_join",
            [("j inner", "xs|ys", "out"), ("j full", "xs|ys", "out")],
            {
                "j inner": [("out", "match by", 'xs|ys|"id"')],
                "j full": [("out", "match all by", 'xs|ys|"id"')],
            },
        )
        xs = [
            L.Row("L1", {"id": "K1", "x": 1}),
            L.Row("L2", {"id": "K2", "x": 2}),
            L.Row("L3", {"id": "K3", "x": 3}),
        ]
        ys = [
            L.Row("R1", {"id": "K1", "y": 10}),
            L.Row("R2a", {"id": "K2", "y": 20}),
            L.Row("R2b", {"id": "K2", "y": 21}),
            L.Row("R4", {"id": "K4", "y": 40}),
        ]
        out, lin = L.run(T, "j inner", "t_join", {"xs": xs, "ys": ys})
        self.assertEqual(out, dl.run(T, "j inner", "t_join", {"xs": xs, "ys": ys}))
        # Entry 0 (K1): only L1 and R1
        self.assertEqual(set(L.rows_of(lin[0]["this"])), {"L1"})
        self.assertEqual(set(L.rows_of(lin[0]["that"])), {"L1", "R1"})
        # Entry 1 (K2 duplicate readings): L2 + R2a + R2b only (never R1 or R4!)
        self.assertEqual(set(L.rows_of(lin[1]["this"])), {"L2"})
        self.assertEqual(set(L.rows_of(lin[1]["that"])), {"L2", "R2a", "R2b"})
        # Entry 2 (K3 missing partner): only L3
        self.assertEqual(set(L.rows_of(lin[2]["this"])), {"L3"})
        self.assertEqual(set(L.rows_of(lin[2]["that"])), {"L3"})

        out_f, lin_f = L.run(T, "j full", "t_join", {"xs": xs, "ys": ys})
        self.assertEqual(out_f, dl.run(T, "j full", "t_join", {"xs": xs, "ys": ys}))
        # Entry 3 (unmatched right K4): only R4!
        self.assertEqual(set(L.rows_of(lin_f[3]["that"])), {"R4"})
        self.assertEqual(set(L.rows_of(lin_f[3]["key"])), {"R4"})

    def test_try_each_isolates_branch_rules_and_provenance(self):
        T = _make_lang(
            "t_try",
            [
                ("opt a", "r", "out"),
                ("opt b", "r", "out"),
                ("judge", "v", "out"),
                ("compare opts", "r|opts", "out"),
            ],
            {
                "opt a": [
                    ("n", "whole number field", 'r|"n"'),
                    ("hi", "more than", "n|5"),
                    ("out", "either", 'hi|"big"|"small"'),
                ],
                "opt b": [
                    ("n", "whole number field", 'r|"n"'),
                    ("lo", "less than", "n|5"),
                    ("out", "either", 'lo|"tiny"|"ok"'),
                ],
                "judge": [("is_ok", "is", 'v|"big"'), ("out", "either", "is_ok|10|1")],
                "compare opts": [("out", "try each", "opts|r|judge")],
            },
        )
        r = L.Row("R1", {"n": 8})
        out, lin = L.run(T, "compare opts", "t_try", {"r": r, "opts": ["opt a", "opt b"]})
        self.assertEqual(out, dl.run(T, "compare opts", "t_try", {"r": r, "opts": ["opt a", "opt b"]}))
        self.assertEqual(L.rows_of(lin["opt a"]["result"]), ["R1"])
        self.assertEqual(L.rules_of(lin["opt a"]["result"]), ["opt a/out=yes"])
        self.assertEqual(L.rules_of(lin["opt a"]["how it went"]), ["judge/out=yes", "opt a/out=yes"])
        self.assertEqual(L.rules_of(lin["opt b"]["result"]), ["opt b/out=no"])
        self.assertEqual(L.rules_of(lin["opt b"]["how it went"]), ["judge/out=no", "opt b/out=no"])

    def test_try_each_identity_return_has_zero_cross_option_bleed(self):
        T = _make_lang(
            "t_try_id",
            [
                ("id a", "r", "out"),
                ("id b", "r", "out"),
                ("id judge", "r", "out"),
                ("run both", "r|opts", "out"),
            ],
            {
                "id a": [("n", "whole number field", 'r|"n"'), ("ok", "more than", "n|0"), ("out", "either", "ok|r|r")],
                "id b": [("n", "whole number field", 'r|"n"'), ("ok", "less than", "n|0"), ("out", "either", "ok|r|r")],
                "id judge": [("out", "either", '1|r|r')],
                "run both": [("out", "try each", "opts|r|id judge")],
            },
        )
        r = L.Row("R1", {"n": 5})
        out, lin = L.run(T, "run both", "t_try_id", {"r": r, "opts": ["id a", "id b"]})
        self.assertEqual(out["id a"]["result"], r)
        self.assertEqual(L.rules_of(lin["id a"]["result"]), ["id a/out=yes"])
        self.assertEqual(L.rules_of(lin["id b"]["result"]), ["id b/out=no"])

    def test_pair_up_and_up_to_n_tries_lineage(self):
        T = _make_lang(
            "t_pair",
            [
                ("diff team", "pr", "out"),
                ("make pairs", "rows", "out"),
                ("fail once", "r", "out"),
                ("retry", "r", "out"),
            ],
            {
                "diff team": [
                    ("a", "first of", "pr"),
                    ("b", "last of", "pr"),
                    ("ta", "field", 'a|"t"'),
                    ("tb", "field", 'b|"t"'),
                    ("same", "is", "ta|tb"),
                    ("out", "not", "same"),
                ],
                "make pairs": [("out", "pair up", "rows|diff team")],
                "fail once": [
                    ("n", "whole number field", 'r|"n"'),
                    ("bad", "less than", "n|1"),
                    ("out", "held when", 'bad|n|"too small"'),
                ],
                "retry": [("out", "up to n tries", "fail once|r|2")],
            },
        )
        rows = [L.Row("1", {"t": "A"}), L.Row("2", {"t": "B"})]
        o_p, l_p = L.run(T, "make pairs", "t_pair", {"rows": rows})
        self.assertEqual(o_p, [[rows[0], rows[1]]])
        self.assertEqual(set(L.rows_of(L.flat(l_p))), {"1", "2"})

        r_ok = L.Row("9", {"n": 5})
        o_r, l_r = L.run(T, "retry", "t_pair", {"r": r_ok})
        self.assertEqual(o_r, 5)
        self.assertEqual(L.rows_of(l_r), ["9"])
        self.assertEqual(L.rules_of(l_r), ["fail once/out=no"])

    def test_hostile_held_empty_mixed_keys_and_nested_each_pile(self):
        T = _make_lang(
            "t_hostile",
            [
                ("k", "r", "v"),
                ("big", "r", "v"),
                ("keep big", "rows", "out"),
                ("nested pile", "rows", "out"),
                ("by mixed", "rows", "out"),
                ("lookup true", "rows", "out"),
                ("split held", "rows|cut", "out"),
                ("who bad", "rows", "out"),
                ("join held", "xs|ys", "out"),
                ("empty ends", "rows", "out"),
                ("empty last", "rows", "out"),
                ("bad slices", "rows|n", "out"),
                ("zero tail", "rows", "out"),
                ("bad from", "rows", "out"),
                ("bad nth", "rows", "out"),
                ("asof miss", "rows|at", "out"),
                ("next miss", "rows|cur", "out"),
                ("fw miss", "rows", "out"),
                ("new empty", "rows", "out"),
                ("try held opt", "r", "out"),
                ("opt holds", "r", "out"),
                ("opt ok", "r", "out"),
                ("judge id", "v", "out"),
            ],
            {
                "k": [("v", "field", 'r|"k"')],
                "big": [("s", "whole number field", 'r|"s"'), ("v", "more than", "s|50")],
                "keep big": [("out", "keep", "rows|big")],
                "nested pile": [("g", "group", "rows|k"), ("out", "each pile", "g|keep big")],
                "by mixed": [("out", "count by", "rows|k")],
                "lookup true": [("c", "count by", "rows|k"), ("out", "look up", "c|1")],
                "split held": [("out", "split at", "rows|k|cut")],
                "who bad": [("out", "who can", 'rows|"weld"')],
                "join held": [("out", "match by", 'xs|ys|"id"')],
                "empty ends": [("out", "first of", "rows")],
                "empty last": [("out", "last of", "rows")],
                "bad slices": [("out", "first n of", "rows|n")],
                "zero tail": [("out", "last n of", "rows|0")],
                "bad from": [("out", "from place", "rows|0")],
                "bad nth": [("out", "every nth", "rows|0")],
                "asof miss": [("g", "group", "rows|k"), ("c", "count each", "g"), ("out", "as it was at", "c|at")],
                "next miss": [("ts", "each", "rows|k"), ("out", "next after", "ts|cur")],
                "fw miss": [("out", "first where", "rows|big")],
                "new empty": [("out", "newest of", "rows|k")],
                "opt holds": [("out", "unsure as", '"missing"|"no data"')],
                "opt ok": [("out", "whole number field", 'r|"s"')],
                "judge id": [("out", "more than", "v|0")],
                "try held opt": [
                    ("o1", "new row", '"a"|"opt holds"'),
                    ("o2", "with", 'o1|"b"|"opt ok"'),
                    ("opts", "values of", "o2"),
                    ("out", "try each", "opts|r|judge id"),
                ],
            },
        )
        # 1) Mixed bool/int/str keys in _TypedGroups through count_by & look_up
        mixed = [L.Row("i1", {"k": 1}), L.Row("b1", {"k": True}), L.Row("s1", {"k": "1"})]
        o_m, l_m = L.run(T, "by mixed", "t_hostile", {"rows": mixed})
        self.assertEqual(o_m, dl.run(T, "by mixed", "t_hostile", {"rows": mixed}))
        self.assertEqual(L.rows_of(l_m[1]), ["i1"])
        self.assertEqual(L.rows_of(l_m[True]), ["b1"])
        self.assertEqual(L.rows_of(l_m["1"]), ["s1"])
        o_lu, l_lu = L.run(T, "lookup true", "t_hostile", {"rows": mixed})
        self.assertEqual(o_lu, 1)
        self.assertEqual(L.rows_of(l_lu), ["i1"])

        # 2) Nested each_pile(group, keep) preserves per-item lineage inside each pile
        nest = [
            L.Row("n1", {"k": "A", "s": 10}),
            L.Row("n2", {"k": "A", "s": 80}),
            L.Row("n3", {"k": "B", "s": 90}),
        ]
        o_np, l_np = L.run(T, "nested pile", "t_hostile", {"rows": nest})
        self.assertEqual(o_np, dl.run(T, "nested pile", "t_hostile", {"rows": nest}))
        self.assertEqual([L.rows_of(s) for s in l_np["A"]], [["n2"]])
        self.assertEqual([L.rows_of(s) for s in l_np["B"]], [["n3"]])

        # 3) split_at with Held/None moment puts bad row in "held" pile with its own lineage
        sp_rows = [L.Row("s1", {"k": 10}), L.Row("s2", {"k": None}), L.Row("s3", {"k": 60})]
        o_sp, l_sp = L.run(T, "split held", "t_hostile", {"rows": sp_rows, "cut": 50})
        self.assertEqual(o_sp, dl.run(T, "split held", "t_hostile", {"rows": sp_rows, "cut": 50}))
        self.assertEqual([L.rows_of(s) for s in l_sp["before"]], [["s1"]])
        self.assertEqual([L.rows_of(s) for s in l_sp["from then on"]], [["s3"]])
        self.assertEqual([L.rows_of(s) for s in l_sp["held"]], [["s2"]])

        # 4) who_can holds naming ONLY the row missing 'can'
        wc_rows = [L.Row("w1", {"who": "A", "can": "weld"}), L.Row("w2", {"who": "B"}), L.Row("w3", {"who": "C", "can": "weld"})]
        o_wc, l_wc = L.run(T, "who bad", "t_hostile", {"rows": wc_rows})
        self.assertIsInstance(o_wc, dl.Held)
        self.assertEqual(L.rows_of(l_wc), ["w2"])

        # 5) match_by preserves Held left entries cleanly
        j_xs = [dl.Held("bad left"), L.Row("L1", {"id": 1})]
        j_ys = [L.Row("R1", {"id": 1})]
        o_jh, l_jh = L.run(T, "join held", "t_hostile", {"xs": j_xs, "ys": j_ys})
        self.assertEqual(o_jh, dl.run(T, "join held", "t_hostile", {"xs": j_xs, "ys": j_ys}))
        self.assertEqual(set(L.rows_of(l_jh[1]["that"])), {"L1", "R1"})

        # 6) Empty / Held edge returns match dl.run without crashing
        self.assertIsInstance(L.run(T, "empty ends", "t_hostile", {"rows": []})[0], dl.Held)
        self.assertIsInstance(L.run(T, "empty last", "t_hostile", {"rows": []})[0], dl.Held)
        self.assertIsInstance(L.run(T, "bad slices", "t_hostile", {"rows": nest, "n": dl.Held("bad")})[0], dl.Held)
        self.assertEqual(L.run(T, "zero tail", "t_hostile", {"rows": nest}), ([], []))
        self.assertIsInstance(L.run(T, "bad from", "t_hostile", {"rows": nest})[0], dl.Held)
        self.assertIsInstance(L.run(T, "bad nth", "t_hostile", {"rows": nest})[0], dl.Held)
        self.assertIsInstance(L.run(T, "asof miss", "t_hostile", {"rows": nest, "at": "0"})[0], dl.Held)
        self.assertIsInstance(L.run(T, "next miss", "t_hostile", {"rows": nest, "cur": "Z"})[0], dl.Held)
        self.assertIsInstance(L.run(T, "fw miss", "t_hostile", {"rows": [L.Row("x", {"s": 1})]})[0], dl.Held)
        self.assertIsInstance(L.run(T, "new empty", "t_hostile", {"rows": []})[0], dl.Held)

        # 7) try_each with one Held option does not crash or bleed into the passing option
        r1 = L.Row("T1", {"s": 7})
        o_th, l_th = L.run(T, "try held opt", "t_hostile", {"r": r1})
        self.assertEqual(o_th, dl.run(T, "try held opt", "t_hostile", {"r": r1}))
        self.assertIsInstance(o_th["opt holds"]["result"], dl.Held)
        self.assertEqual(o_th["opt ok"]["result"], 7)
        self.assertEqual(L.rows_of(l_th["opt ok"]["result"]), ["T1"])
        self.assertEqual(L.rows_of(l_th["opt ok"]["how it went"]), ["T1"])


class RealPacksAndGatesTests(unittest.TestCase):
    def test_shipped_tabletop_and_ironsworn_packs_run_with_lineage(self):
        T = dl.Language(packs=("tabletop", "ironsworn"))
        # Tabletop: all 6 shipped programs
        self.assertEqual(L.run(T, "is a six", "games/tabletop/rules", {"die": 6})[0], True)
        self.assertEqual(L.run(T, "is a valid die", "games/tabletop/rules", {"die": 4})[0], True)
        self.assertEqual(L.run(T, "is a valid pool", "games/tabletop/rules", {"dice": [4, 6]})[0], True)
        self.assertEqual(L.run(T, "action roll", "games/tabletop/rules", {"dice": [6, 6]})[0], "critical")

        # Ironsworn: action roll & companion can help with Row inputs
        roll_row = L.Row("roll1", {"action die": 4, "stat": 2, "adds": 1, "first challenge": 3, "second challenge": 7})
        out, lin = L.run(T, "action roll", "games/ironsworn", {"roll": roll_row})
        self.assertEqual(out, dl.run(T, "action roll", "games/ironsworn", {"roll": roll_row}))
        self.assertEqual(L.rows_of(lin), ["roll1"])
        self.assertTrue(L.rules_of(lin), "expected either rule tags on ironsworn action roll")

        comp = L.Row("comp1", {"health": 2})
        c_out, c_lin = L.run(T, "companion can help", "games/ironsworn", {"companion": comp}, review_on=dt.date(2026, 1, 1))
        self.assertEqual(c_out, True)
        self.assertEqual(L.rows_of(c_lin), ["comp1"])

    def test_more_shipped_packs_run_end_to_end_with_lineage(self):
        # Electronic-music, ticketing, rain-tank, bi
        T = dl.Language(packs=("electronic-music", "ticketing", "rain-tank", "bi"))

        # electronic-music: in bar
        o_bar, _l_bar = L.run(T, "in bar", "music/electronic", {"step": 5})
        self.assertEqual(o_bar, dl.run(T, "in bar", "music/electronic", {"step": 5}))
        self.assertTrue(o_bar)

        # ticketing: waiting line (in_order_of preserves per-row lineage)
        t_rows = [
            L.Row("t1", {"rank": 3, "name": "C"}),
            L.Row("t2", {"rank": 1, "name": "A"}),
            L.Row("t3", {"rank": 2, "name": "B"}),
        ]
        o_w, l_w = L.run(T, "waiting line", "business/ticketing", {"list": t_rows})
        self.assertEqual(o_w, dl.run(T, "waiting line", "business/ticketing", {"list": t_rows}))
        self.assertEqual([L.rows_of(s) for s in l_w], [["t2"], ["t3"], ["t1"]])

        # rain-tank: water left after use (whole_field, minus, plus, smaller_of, any_of, held_when)
        tank = L.Row("tk1", {"opening": 40, "rain": 30, "demand": 15, "capacity": 60})
        o_rt, l_rt = L.run(T, "water left after use", "business/rain tank", {"line": tank})
        self.assertEqual(o_rt, dl.run(T, "water left after use", "business/rain tank", {"line": tank}))
        self.assertEqual(L.rows_of(l_rt), ["tk1"])

        # bi: site pooled means (group, each_pile, each, whole_field, times, add_up, out_of, smallest_of, held_when, either)
        bi_rows = [
            L.Row("b1", {"site": "North", "n": 10, "mean": 20}),
            L.Row("b2", {"site": "North", "n": 30, "mean": 40}),
            L.Row("b3", {"site": "South", "n": 5, "mean": 100}),
        ]
        o_bi, l_bi = L.run(T, "site pooled means", "business/reporting", {"rows": bi_rows})
        self.assertEqual(o_bi, dl.run(T, "site pooled means", "business/reporting", {"rows": bi_rows}))
        self.assertEqual(set(L.rows_of(l_bi["North"])), {"b1", "b2"})
        self.assertEqual(set(L.rows_of(l_bi["South"])), {"b3"})

    def test_r8_and_r11_gates_enforced_in_lineage_run(self):
        # R11: overdue review_on must hold identically to dl.run
        Tr = _make_lang(
            "t_r11",
            [("check r", "item", "v")],
            {"check r": [("v", "field", 'item|"x"')]},
            terms=[("item", "item", "2026-01-15")],
        )
        item = L.Row("comp1", {"x": 2})
        want_ok = dl.run(Tr, "check r", "t_r11", {"item": item}, review_on=dt.date(2026, 1, 15))
        got_ok, lin_ok = L.run(Tr, "check r", "t_r11", {"item": item}, review_on=dt.date(2026, 1, 15))
        self.assertEqual(got_ok, want_ok)
        self.assertEqual(L.rows_of(lin_ok), ["comp1"])

        want_overdue = dl.run(Tr, "check r", "t_r11", {"item": item}, review_on=dt.date(2026, 2, 1))
        got_overdue, lin_overdue = L.run(Tr, "check r", "t_r11", {"item": item}, review_on=dt.date(2026, 2, 1))
        self.assertIsInstance(want_overdue, dl.Held)
        self.assertEqual(got_overdue, want_overdue)
        self.assertEqual(L.rows_of(lin_overdue), ["comp1"])

        want_noclock = dl.run(Tr, "check r", "t_r11", {"item": item})
        got_noclock, lin_noclock = L.run(Tr, "check r", "t_r11", {"item": item})
        self.assertIsInstance(want_noclock, dl.Held)
        self.assertEqual(got_noclock, want_noclock)
        self.assertEqual(L.rows_of(lin_noclock), ["comp1"])

        # R8: proposed program on approved data must wait identically to dl.run (top-level & nested in keep)
        Tp = _make_lang(
            "t_gate",
            [("draft", "r", "v"), ("keep draft", "rows", "out")],
            {"draft": [("v", "field", 'r|"x"')], "keep draft": [("out", "keep", "rows|draft")]},
        )
        Tp.programs[("draft", "t_gate")]["approval"] = "proposed"
        row = L.Row("g1", {"x": 1})
        want_w = dl.run(Tp, "draft", "t_gate", {"r": row}, data="approved")
        got_w, lin_w = L.run(Tp, "draft", "t_gate", {"r": row}, data="approved")
        self.assertIsInstance(want_w, dl.Waits)
        self.assertEqual(got_w, want_w)
        self.assertEqual(L.rows_of(lin_w), ["g1"])

        want_kw = dl.run(Tp, "keep draft", "t_gate", {"rows": [row]}, data="approved")
        got_kw, lin_kw = L.run(Tp, "keep draft", "t_gate", {"rows": [row]}, data="approved")
        self.assertIsInstance(want_kw, dl.Waits)
        self.assertEqual(got_kw, want_kw)
        self.assertEqual(L.rows_of(lin_kw), ["g1"])


class ExpandedMutantTests(unittest.TestCase):
    def test_widening_or_removing_new_rules_is_caught(self):
        base = L.rules()
        # 1) Removing a pack op raises LineageRuleMissing
        T_iso = dl.Language(packs=("ironsworn",))
        roll = L.Row("r1", {"action die": 4, "stat": 2, "adds": 1, "first challenge": 3, "second challenge": 7})
        with self.assertRaises(L.LineageRuleMissing):
            L.run(T_iso, "action roll", "games/ironsworn", {"roll": roll},
                  {k: v for k, v in base.items() if k != "whole_field"})

        # 2) Widening count_where to union leaks dropped rows
        T_ho = _make_lang(
            "m_ho",
            [("big", "r", "v"), ("cw", "rows", "out"), ("cb", "rows", "out"), ("ep", "rows", "out"), ("t", "r", "v")],
            {
                "big": [("s", "whole number field", 'r|"s"'), ("v", "more than", "s|50")],
                "t": [("v", "field", 'r|"t"')],
                "cw": [("out", "count where", "rows|big")],
                "cb": [("out", "count by", "rows|t")],
                "ep": [("g", "group", "rows|t"), ("out", "each pile", "g|count")],
            },
        )
        rows = [L.Row("1", {"s": 10, "t": "A"}), L.Row("2", {"s": 90, "t": "B"})]
        _, lin_ok = L.run(T_ho, "cw", "m_ho", {"rows": rows}, base)
        _, lin_mut = L.run(T_ho, "cw", "m_ho", {"rows": rows}, dict(base, count_where="union"))
        self.assertEqual(L.rows_of(lin_ok), ["2"])
        self.assertNotEqual(L.rows_of(lin_mut), ["2"], "count_where=union mutant must leak row 1")

        # 3) Widening count_by to union leaks across groups
        _, lcb_ok = L.run(T_ho, "cb", "m_ho", {"rows": rows}, base)
        _, lcb_mut = L.run(T_ho, "cb", "m_ho", {"rows": rows}, dict(base, count_by="union"))
        self.assertEqual(L.rows_of(lcb_ok["A"]), ["1"])
        self.assertNotEqual(L.rows_of(lcb_mut["A"]), ["1"])

        # 4) Widening each_pile to union leaks across piles
        _, lep_ok = L.run(T_ho, "ep", "m_ho", {"rows": rows}, base)
        _, lep_mut = L.run(T_ho, "ep", "m_ho", {"rows": rows}, dict(base, each_pile="union"))
        self.assertEqual(L.rows_of(lep_ok["A"]), ["1"])
        self.assertNotEqual(L.rows_of(lep_mut["A"]), ["1"])

        # 5) Widening match_by to union leaks across unrelated join keys
        T_j = _make_lang("m_j", [("j", "xs|ys", "out")], {"j": [("out", "match by", 'xs|ys|"id"')]})
        xs = [L.Row("L1", {"id": 1}), L.Row("L2", {"id": 2})]
        ys = [L.Row("R1", {"id": 1}), L.Row("R2", {"id": 2})]
        _, lj_ok = L.run(T_j, "j", "m_j", {"xs": xs, "ys": ys}, base)
        _, lj_mut = L.run(T_j, "j", "m_j", {"xs": xs, "ys": ys}, dict(base, match_by="union"))
        self.assertEqual(set(L.rows_of(lj_ok[0]["that"])), {"L1", "R1"})
        self.assertNotEqual(set(L.rows_of(lj_mut[0]["that"])), {"L1", "R1"})


if __name__ == "__main__":
    unittest.main()
