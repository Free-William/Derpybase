# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Checks for the savant experiment, each with the known-bad input it must reject (spec 15.1).

  python test_savant.py
"""
import copy
import csv
import os
import random
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bridge  # noqa: E402
import evaluate  # noqa: E402
import features as F  # noqa: E402
import make_corpus  # noqa: E402
import rules  # noqa: E402
import savant  # noqa: E402

TMP = tempfile.mkdtemp(prefix="savant-test-")
SV = savant.Savant(HERE)
VOCAB, STYLES = make_corpus.load("vocab.csv"), make_corpus.load("styles.csv")


def wh(domain="library", seed=3):
    return make_corpus.warehouse(VOCAB, STYLES, domain, random.Random(seed), "t")


def test_every_proposal_is_a_proposal():
    rows = SV.propose(wh())
    assert rows and all(r["origin"] == "savant" and r["status"] == "proposed" for r in rows)
    assert all(r["note"].startswith("confidence ") for r in rows), "every row says how sure it is and why"


def test_truth_never_reaches_the_savant():
    w = wh()
    a = SV.propose(w)
    w2 = copy.deepcopy(w)
    w2["truth"] = [{"subject": "column:x.y", "attr": "role", "value": "measure"}]   # known-bad: poisoned answers
    b = SV.propose(w2)
    strip = lambda rs: [(r["subject"], r["attr"], r["value"]) for r in rs]           # noqa: E731
    assert strip(a) == strip(b), "the savant must not read truth rows"


def test_no_link_into_the_same_table_or_from_a_measure():
    w = wh("food_bank", 5)
    rows = SV.propose(w)
    roles = {r["subject"].split(":", 1)[1]: r["value"] for r in rows if r["attr"] == "role"}
    for r in rows:
        if r["subject"].startswith("relationship:"):
            a, b = r["subject"].split(":", 1)[1].split("->")
            assert a.split(".")[0] != b.split(".")[0], r["subject"]
            assert roles[a] not in ("measure", "technical"), r["subject"]


class _Always:
    """A stand-in model that says 'yes, link' and 'measure' to everything: the guards must still hold."""
    def __init__(self, labels, pick):
        self.labels, self.pick = labels, pick

    def proba(self, row):
        return [1.0 if x == self.pick else 0.0 for x in self.labels]

    def predict(self, row):
        return self.pick, 1.0

    def why(self, row, label, n=3):
        return "stand-in"


def test_guards_hold_even_when_the_link_model_says_yes_to_everything():
    sv = savant.Savant(HERE)
    sv.m["link"] = _Always(["yes", "no"], "yes")
    rows = sv.propose(wh("food_bank", 5))
    roles = {r["subject"].split(":", 1)[1]: r["value"] for r in rows if r["attr"] == "role"}
    rels = [r["subject"].split(":", 1)[1].split("->") for r in rows if r["subject"].startswith("relationship:")]
    assert rels
    for a, b in rels:
        assert a.split(".")[0] != b.split(".")[0], (a, b)          # never into its own table
        assert roles[a] not in ("measure", "technical"), (a, roles[a])
    sv.m["role"] = _Always(savant.ROLES, "measure")
    rows = sv.propose(wh("food_bank", 5))
    assert not any(r["subject"].startswith("relationship:") for r in rows), "a measure never links"


def test_measures_never_get_links_even_when_values_overlap():
    # known-bad: a money column whose values happen to sit inside a key column's values
    w = {"tables": [
        {"name": "dim_band", "rows": 5, "columns": [
            {"name": "band_code", "type": "text", "pk": True, "fk": None, "values": ["1.00", "2.00", "3.00", "4.00"]}]},
        {"name": "fct_pay", "rows": 6, "columns": [
            {"name": "pay_id", "type": "text", "pk": True, "fk": None, "values": ["P1", "P2", "P3", "P4"]},
            {"name": "fee_amt", "type": "numeric(12,2)", "pk": False, "fk": None,
             "values": ["1.00", "2.00", "3.00", "1.00"]}]}]}
    rows = SV.propose(w)
    assert not any(r["subject"].startswith("relationship:fct_pay.fee_amt") for r in rows)


def test_weights_are_rows_and_a_broken_one_is_named():
    rows = savant.read_csv(os.path.join(HERE, "weights.csv"))
    assert {r["model"] for r in rows} == {"role", "summarize", "link", "hierarchy"}
    d = os.path.join(TMP, "bad")
    os.makedirs(d, exist_ok=True)
    shutil.copy(os.path.join(HERE, "words.csv"), d)
    rows[0]["weight"] = "lots"                      # known-bad: a weight that isn't a number
    savant.write_csv(os.path.join(d, "weights.csv"), rows, ["model", "feature", "label", "weight"])
    try:
        savant.Savant(d)
    except ValueError as e:
        assert "lots" in str(e)
    else:
        raise AssertionError("a non-numeric weight must stop loading")


def test_training_is_deterministic():
    corpus = [make_corpus.warehouse(VOCAB, STYLES, d, random.Random(i), str(i))
              for i, d in enumerate(["school", "retail", "hr", "parks"] * 3)]
    a, b = os.path.join(TMP, "a"), os.path.join(TMP, "b")
    savant.train(corpus, a)
    savant.train(corpus, b)
    assert open(os.path.join(a, "weights.csv")).read() == open(os.path.join(b, "weights.csv")).read()


def test_tokens_split_every_naming_style():
    known = SV.known
    assert F.tokens("GiftAmt", known) == ["gift", "amt"]
    assert F.tokens("GIFT_AMT", known) == ["gift", "amt"]
    assert F.tokens("giftAmt", known) == ["gift", "amt"]
    assert F.tokens("patronid", known) == ["patron", "id"], F.tokens("patronid", known)
    assert F.entity("FactSales") == ["sales"] and F.entity("tblPatron") == ["patron"]
    assert F.entity("sales") == ["sales"], "a one-word table is never stripped to nothing"
    assert F.entity("raw") == ["raw"] and F.entity("Fact") == ["fact"], "not even when its name is a prefix"


def test_captions_drop_id_words_and_keep_unknown_words():
    assert savant.caption(["gift", "amt"], SV.words) == "Gift amount"
    assert savant.caption(["student", "id"], SV.words) == "Student"
    assert savant.caption(["zorbleflux"], SV.words) == "Zorbleflux", "an unseen word stays as written"
    assert savant.caption(["gift", "zorbleflux"], SV.words) == "Gift zorbleflux"


def test_freshly_learned_word_table_drops_id_words():
    corpus = [make_corpus.warehouse(VOCAB, STYLES, d, random.Random(i), str(i))
              for i, d in enumerate(["school", "retail", "hr", "parks", "transit"] * 4)]
    words, _ = savant.learn_words(corpus)
    for t in ("id", "key", "sk", "dim"):
        if t in words:
            assert words[t][0] == "", (t, words[t])
    assert words["amt"][0] == "amount"


def test_score_counts_a_wrong_answer_as_wrong():
    w = wh("sports", 2)
    perfect = lambda x: [dict(r, origin="t", status="proposed") for r in x["truth"]]  # noqa: E731
    s, _ = evaluate.score([w], perfect)
    assert s["role"] == 1.0 and s["relationship F1"] == 1.0
    def flipped(x):
        out = perfect(x)
        for r in out:
            if r["attr"] == "role":
                r["value"] = "dimension" if r["value"] != "dimension" else "measure"
        return out
    s, _ = evaluate.score([w], flipped)                # known-bad: every role wrong
    assert s["role"] == 0.0


def test_rules_baseline_shape():
    rows = rules.propose(wh())
    assert rows and all(r["origin"] == "rules" for r in rows)


def test_bridge_takes_only_savant_proposals_and_only_fills_gaps():
    bi = [{"subject": "field:paid_amt", "attr": "_exists", "value": "column", "origin": "tableau",
           "status": "approved", "note": "fct.paid_amt", "learned_at": ""},
          {"subject": "field:paid_amt", "attr": "caption", "value": "02 Paid Amount", "origin": "tableau",
           "status": "approved", "note": "", "learned_at": ""},
          {"subject": "field:svc_month", "attr": "_exists", "value": "column", "origin": "tableau",
           "status": "approved", "note": "fct.svc_month", "learned_at": ""}]
    sav = [{"subject": "column:fct.paid_amt", "attr": "caption", "value": "Paid amount", "origin": "savant",
            "status": "proposed", "note": "confidence 1.00; x"},
           {"subject": "column:fct.svc_month", "attr": "caption", "value": "Service month", "origin": "savant",
            "status": "proposed", "note": "confidence 1.00; x"},
           {"subject": "column:fct.svc_month", "attr": "folder", "value": "Time", "origin": "savant",
            "status": "approved", "note": "confidence 1.00; x"}]         # known-bad: the savant 'approving'
    fill, refused = bridge.to_fill(sav, bi)
    assert [(f["subject"], f["attr"]) for f in fill] == [("field:svc_month", "caption")]
    assert any("only savant proposals" in r for r in refused)
    assert any("already" in r for r in refused)


def test_bridge_end_to_end_through_bi_improve():
    import subprocess
    tds = os.path.join(TMP, "team.tds")
    subprocess.run([sys.executable, os.path.join(HERE, "..", "bi-improve", "team_source.py"), tds], check=True,
                   stdout=subprocess.DEVNULL)
    hw = os.path.join(TMP, "hw")
    subprocess.run([sys.executable, os.path.join(HERE, "heronwood.py"), hw], check=True, stdout=subprocess.DEVNULL)
    props = os.path.join(TMP, "props.csv")
    savant.write_csv(props, SV.propose(savant.from_sqlite(os.path.join(hw, "heronwood.db"))), savant.ROW_FIELDS)
    out = bridge.tableau(tds, props, os.path.join(TMP, "br"))
    assert out["proposed"] > 0 and not out["skipped"]
    rows = list(csv.DictReader(open(os.path.join(TMP, "br", "rows.csv"), encoding="utf-8")))
    assert any(r["origin"] == "savant" and r["status"] == "proposed" for r in rows)
    assert not any(r["origin"] == "savant" and r["status"] == "approved" for r in rows)


def test_sqlite_sample_keeps_rows_aligned_read_only_and_quotes_names():
    import sqlite3
    path = os.path.join(TMP, "nulls.db")
    con = sqlite3.connect(path)
    con.execute('create table "dim ""odd"" region" (city text, region text)')
    data = [("Ames", "Midwest"), ("Boise", "West"), ("Akron", "Midwest"), ("Tulsa", "South")] * 10
    rows = [(None, r) if i % 3 == 0 else (c, None) if i % 3 == 1 else (c, r) for i, (c, r) in enumerate(data)]
    con.executemany('insert into "dim ""odd"" region" values (?, ?)', rows)
    con.commit()
    con.close()
    before = open(path, "rb").read()
    wh = savant.from_sqlite(path)
    assert open(path, "rb").read() == before
    t = wh["tables"][0]
    assert t["name"] == 'dim "odd" region'
    city, region = (c["values"] for c in t["columns"])
    assert len(city) == len(region) == 40 and city[0] is None and region[1] is None   # same rows, NULLs in place
    for c, r in zip(city, region):
        if c is not None and r is not None:
            assert dict(data)[c] == r
    ctx = F.warehouse_context(wh, {})
    f = savant.hier_features(ctx, t["name"], "region", "city", {})
    assert f["fd=1"] == 1.0, f       # misaligned samples used to show clashes here



def test_audit3_bench_loads_its_helpers_by_path():
    """CW-P2-13: bench.py's `import serve` took whatever answered to the bare name first; the repo has two
    serve.py files (sandbox-mcp's too). Its helpers now load from their own files."""
    import importlib.util
    import types
    names = ("serve", "questions", "layers", "faithful")
    saved = {n: sys.modules.get(n) for n in names}
    sys.modules.update({n: types.ModuleType(n) for n in names})
    try:
        spec = importlib.util.spec_from_file_location("bench_fresh", os.path.join(HERE, "fallback", "bench.py"))
        b = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(b)
        for name, rel in (("serve", ("fallback", "serve.py")), ("questions", ("questions", "questions.py")),
                          ("layers", ("fallback", "layers.py")), ("faithful", ("explain", "faithful.py"))):
            got = os.path.realpath(b.helper(name).__file__)
            assert got == os.path.realpath(os.path.join(HERE, *rel)), (name, got)
        assert b.layers is b.helper("layers")
    finally:
        for n, m in saved.items():
            if m is None:
                sys.modules.pop(n, None)
            else:
                sys.modules[n] = m

if __name__ == "__main__":
    tests = [(k, v) for k, v in sorted(globals().items()) if k.startswith("test_")]
    bad = 0
    for k, fn in tests:
        try:
            fn()
            print("ok   " + k)
        except Exception as e:      # report every failure, then exit non-zero
            bad += 1
            print("FAIL %s: %r" % (k, e))
    print("%d/%d passed" % (len(tests) - bad, len(tests)))
    shutil.rmtree(TMP, ignore_errors=True)
    sys.exit(1 if bad else 0)
