# SPDX-License-Identifier: Apache-2.0
# DERPYbase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Witness tests for the project-on-DERPYbase generator. Plain Python, no framework: `python project/test_project.py`.

Every check is paired with a known-bad input it must reject or a positive control it must accept (spec 13.3). Where a
check guards an output, it's forced to fail once (a mutation) to show the guard can fire. The runner fails if it
discovers no checks, or if any test records none. Nothing here writes to the repository.
"""
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_project as bp   # noqa: E402
import demo_propagation as demo   # noqa: E402

RESULTS = []
T_BEFORE_416, T_AFTER_416 = "2026-11-30T19:40:00Z", "2026-11-30T19:50:00Z"


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))


def with_batch(rows, learned_at="2026-11-30T21:00:00Z", bid="99-test"):
    """The real batches plus one synthetic batch. rows: (entity, attr, value) triples."""
    b = bp.read_batches()
    b.append({"id": bid, "learned_at": learned_at, "source": "test", "says": "", "rows": [
        {"source_row": "t%d" % i, "entity": e, "attr": a, "value": v, "source": "test", "origin": "inherited"}
        for i, (e, a, v) in enumerate(rows)]})
    return b


def stopped(fn, *a, **k):
    try:
        fn(*a, **k)
    except bp.Stop as e:
        return str(e)
    return None


def label(as_of, item, batches=None):
    state, _, _ = bp.build(as_of, batches)
    return bp.rung(bp.Reader(state, "audience:public"), item)[1]


def test_01_gate():
    bad = stopped(bp.build, None, with_batch([("item:x", "colour", "red"), ("item:x", "sensitivity", "team")]))
    check("a row with an undeclared attribute refuses its whole batch at the kernel's gate", bad and "colour" in bad, str(bad))
    ok = stopped(bp.build, None, with_batch([("item:x", "title", "A test item"), ("item:x", "short", "the test item"), ("item:x", "sensitivity", "team")]))
    check("positive control: the same row with a declared attribute is admitted", ok is None, str(ok))


def test_02_status_is_computed_from_evidence():
    check("before Habitat 416, the kernel is run by its owner", label(T_BEFORE_416, "item:kernel") == "Run by its owner")
    check("after Habitat 416 (a non-owner's passing run on v0.3.1), it is checked independently",
          label(T_AFTER_416, "item:kernel") == "Checked independently")
    b = with_batch([("ev:t-fail", "item", "item:kernel"), ("ev:t-fail", "kind", "run"), ("ev:t-fail", "by", "agent:codex"),
                    ("ev:t-fail", "on_version", "v0.3.1"), ("ev:t-fail", "result", "fail"), ("ev:t-fail", "says", "A failing run"), ("ev:t-fail", "msg", "test"),
                    ("ev:t-fail", "sensitivity", "team")], learned_at="2026-11-30T19:41:00Z")
    check("a non-owner's FAILED run doesn't lift the rung", label("2026-11-30T19:42:00Z", "item:kernel", b) == "Run by its owner")
    check("an owner's own check (the steward's mutations) never counts as independent: Web ChatGPT's run was on an older "
          "version, so before 416 nothing qualifies", label(T_BEFORE_416, "item:kernel") != "Checked independently")


def test_03_a_new_version_starts_again():
    b = with_batch([("item:kernel", "version", "v0.3.2")])
    check("a new kernel version with no runs on it drops to built: old evidence doesn't carry over",
          label(None, "item:kernel", b) == "Built", label(None, "item:kernel", b))
    check("positive control: on v0.3.1 it stays checked independently", label(None, "item:kernel") == "Checked independently")


def test_04_decision_ladder():
    check("the reconciliation format is under review: acceptances of draft 0.1 don't carry to draft 0.2",
          label(None, "item:recon-format") == "Under review")

    def accept(who):
        return [("ev:t-acc-" + who, "item", "item:recon-format"), ("ev:t-acc-" + who, "kind", "accept"),
                ("ev:t-acc-" + who, "by", "agent:" + who), ("ev:t-acc-" + who, "on_version", "draft 0.2"),
                ("ev:t-acc-" + who, "result", "accepted"), ("ev:t-acc-" + who, "says", "Accepted draft 0.2 as worded"),
                ("ev:t-acc-" + who, "msg", "test"), ("ev:t-acc-" + who, "sensitivity", "team")]
    one = with_batch(accept("argon"))
    state, outs, _ = bp.build(None, one)
    check("one validator's acceptance isn't enough", label(None, "item:recon-format", one) == "Under review")
    check("and STATUS names who is still awaited", "awaiting acceptance of draft 0.2 from Codex" in outs["STATUS.md"])
    check("both validators accepting draft 0.2 makes it accepted",
          label(None, "item:recon-format", with_batch(accept("argon") + accept("codex"))) == "Accepted by the validators")


def test_05_visibility_rules_bite():
    state, outs, man = bp.build()
    planted = state.ents["gap:planted-members"]["says"]
    check("a planted-detail row is absent from Codex's brief", planted not in outs["project/briefs/codex.md"])
    check("positive control: it is in Argon's brief and in public STATUS.md",
          planted in outs["project/briefs/argon.md"] and planted in outs["STATUS.md"])
    check("the manifest counts what Codex's brief withheld, by rule",
          man["outputs"]["project/briefs/codex.md"]["withheld_by_rule"].get("rule:codex-planted", 0) >= 4,
          str(man["outputs"]["project/briefs/codex.md"]["withheld_by_rule"]))
    b = with_batch([("rule:codex-planted", "match", "nothing-matches-this")])
    state2, outs2, _ = bp.build(None, b)
    check("changing the rule row changes the brief: rules are data too", planted in outs2["project/briefs/codex.md"])


def test_06_leak_check_can_fire():
    real = bp.render_brief

    def leaky(state, brief_id, outputs):
        text, rd = real(state, brief_id, outputs)
        if brief_id == "brief:codex":
            text += "\n" + state.ents["gap:not-exercised"]["says"]
        return text, rd
    bp.render_brief = leaky
    try:
        bad = stopped(bp.build)
    finally:
        bp.render_brief = real
    check("a brief that carries a withheld row is refused, and nothing is written", bad and "leak check" in bad, str(bad))
    check("positive control: the unmutated build passes the leak check", stopped(bp.build) is None)


def test_07_deny_by_default():
    b = with_batch([("gap:t-odd", "title", "An oddly labelled gap"), ("gap:t-odd", "says", "This sentence must appear nowhere at all."),
                    ("gap:t-odd", "sensitivity", "top-secret"),
                    ("gap:t-none", "title", "An unlabelled gap"), ("gap:t-none", "says", "Nor may this one, it has no label.")])
    state, outs, _ = bp.build(None, b)
    check("an unknown sensitivity code is held by the kernel, not guessed",
          any(h[0] == "gap:t-odd" and h[3] == "HOLD-UNKNOWN-CODE" for h in state.holds), str(state.holds))
    check("STATUS lists the hold", "`gap:t-odd`.sensitivity is held (HOLD-UNKNOWN-CODE)" in outs["STATUS.md"])
    check("the held row's text appears in no output",
          not any("must appear nowhere" in t for t in outs.values()))
    check("a row with no sensitivity at all appears in no output", not any("Nor may this one" in t for t in outs.values()))


def test_08_references_resolve():
    bad = stopped(bp.build, None, with_batch([("ev:t-ref", "item", "item:nope"), ("ev:t-ref", "kind", "run"),
                                              ("ev:t-ref", "sensitivity", "team")]))
    check("evidence naming an item that doesn't exist stops the run, naming it", bad and "item:nope" in bad, str(bad))
    bad = stopped(bp.build, None, with_batch([("action:t", "owner", "agent:ghost"), ("action:t", "sensitivity", "team")]))
    check("an action owned by an unknown agent stops the run", bad and "agent:ghost" in bad, str(bad))
    bad = stopped(bp.build, None, with_batch([("ev:t-nomsg", "item", "item:kernel"), ("ev:t-nomsg", "kind", "run"),
                                              ("ev:t-nomsg", "by", "agent:codex"), ("ev:t-nomsg", "says", "Uncited"),
                                              ("ev:t-nomsg", "sensitivity", "team")]))
    check("evidence that cites no message stops the run: every claim names where it came from",
          bad and "ev:t-nomsg is missing msg" in bad, str(bad))


def test_09_one_fact_propagates():
    res = demo.run(verbose=False)
    expected = {"STATUS.md", "README.md#readme-status", "AGENTS.md#agents-kernel", "kernel/README.md#kernel-status",
                "project/briefs/codex.md", "project/briefs/argon.md", "project/briefs/blind-reviewer.md"}
    check("Habitat 416 changes exactly the outputs that depend on the kernel's evidence", set(res["actual"]) == expected,
          str(sorted(res["actual"])))
    check("and the dependency index predicted every one of them", not res["hidden"], str(res["hidden"]))
    check("outputs that don't read the kernel's evidence are byte-identical",
          {"project/views/decisions.md", "decision-trail/README.md#stage-a-decisions", "AGENTS.md#agents-flagship",
           "README.md#kernel-checks"} <= set(res["unchanged"]), str(res["unchanged"]))
    check("the blind brief changed only in pinned document digests, with none of the fact's text",
          res["only_digests"] and not res["leaked"])
    real = bp.Reader.select

    def forgetful(self, prefix, **eq):   # mutation: a select that records no dependency
        before = set(self.deps)
        out = real(self, prefix, **eq)
        self.deps = before
        return out
    bp.Reader.select = forgetful
    try:
        mutated = demo.run(verbose=False)
    finally:
        bp.Reader.select = real
    check("mutation: if reads aren't recorded, the propagation check reports a hidden dependency", mutated["hidden"],
          str(mutated["hidden"]))


def test_10_stale_and_diverged():
    tmp = tempfile.mkdtemp()
    try:
        for f in bp.HOSTS:
            os.makedirs(os.path.dirname(os.path.join(tmp, f)) or tmp, exist_ok=True)
            shutil.copy(os.path.join(bp.ROOT, f), os.path.join(tmp, f))
        state, outs, man = bp.build(T_BEFORE_416, root=tmp)
        for p, t in outs.items():
            if "#" not in p:
                os.makedirs(os.path.dirname(os.path.join(tmp, p)) or tmp, exist_ok=True)
                open(os.path.join(tmp, p), "w", encoding="utf-8", newline="").write(t)
        check("freshly written outputs compare as current", set(bp.compare(outs, man, tmp).values()) == {"current"})
        state2, outs2, man2 = bp.build(T_AFTER_416, root=tmp)
        res = bp.compare(outs2, man, tmp)
        check("after a new fact, an untouched output that depends on it is stale, not diverged",
              res["STATUS.md"] == "stale" and res["kernel/README.md#kernel-status"] == "stale", str(res))
        check("an output the fact doesn't touch stays current", res["project/views/decisions.md"] == "current")
        with open(os.path.join(tmp, "STATUS.md"), "a", encoding="utf-8") as fh:
            fh.write("\nA hand edit.\n")
        res = bp.compare(outs2, man, tmp)
        check("a hand-edited output is diverged, and the writer won't overwrite it", res["STATUS.md"] == "diverged", str(res))
        host = os.path.join(tmp, "README.md")
        text = open(host, encoding="utf-8", newline="").read()
        open(host, "w", encoding="utf-8", newline="").write(text.replace("The front door", "The front door, edited") + "\nprose\n")
        res = bp.compare(outs2, man, tmp)
        check("hand edits OUTSIDE a span are the author's: the span is judged on its own",
              res["README.md#kernel-checks"] == "current", str(res))
    finally:
        shutil.rmtree(tmp)


def test_11_two_clocks_and_reproducibility():
    _, a, ma = bp.build(T_AFTER_416)
    _, b, mb = bp.build(T_AFTER_416)
    check("two builds at the same recorded time are byte-identical", a == b and ma == mb)
    _, early, _ = bp.build("2026-11-30T18:56:00Z")
    check("as believed at 18:56, STATUS knows nothing of 412, 416 or 937",
          not any(s in early["STATUS.md"] for s in ("Habitat 416", "Habitat 412", "commons 937")))
    check("positive control: as believed at 19:50 it cites all three",
          all(s in a["STATUS.md"] for s in ("Habitat 416", "Habitat 412", "commons 937")))
    check("as believed at 18:56, Codex's intake fix is an open action in its brief",
          "Fix the input-name check" in early["project/briefs/codex.md"]
          and "Fix the input-name check" not in a["project/briefs/codex.md"])


def test_12_blind_brief_is_an_allow_list():
    state, outs, man = bp.build()
    blind = outs["project/briefs/blind-reviewer.md"]
    evidence_text = [a["says"] for e, a in state.ents.items() if e.startswith("ev:") and len(a.get("says", "")) >= 24]
    check("the blind brief carries no evidence text", not any(t in blind for t in evidence_text))
    check("and no team message numbers", "commons 9" not in blind and "Habitat 4" not in blind)
    check("positive control: it carries every question and pins every document",
          all(state.ents[q]["says"] in blind for q in state.ents if q.startswith("question:"))
          and all("`%s`" % state.ents[d]["path"] in blind for d in state.ents if d.startswith("doc:")))


def test_13_reader_and_clock():
    state, _, _ = bp.build()
    blind = bp.Reader(state, "audience:blind-reviewer")
    check("a generator that asks the blind reviewer's reader for evidence gets nothing, and the refusal is recorded",
          blind.get("ev:kernel-416") == {} and blind.withheld.get("ev:kernel-416") == "rule:blind-allow")
    check("positive control: Argon's reader returns the same row", bp.Reader(state, "agent:argon").get("ev:kernel-416") != {})
    b = with_batch([("agent:t-visitor", "name", "a visitor"), ("agent:t-visitor", "sensitivity", "team")],
                   learned_at="2026-11-30T19:55:00Z")
    sa, oa, ma = bp.build(T_AFTER_416, b)
    sb, ob, mb = bp.build("2026-11-30T19:56:00Z", b)
    _, hit = bp.impact(ma, sa, sb)
    actual = [p for p in ma["outputs"] if oa[p] != ob[p]]
    check("a fact no output reads changes only the outputs that state the time (and the blind brief, which pins their "
          "digests), and those were predicted",
          set(actual) == {"STATUS.md", "README.md#readme-status", "project/briefs/blind-reviewer.md"} and set(actual) <= set(hit),
          "%s / %s" % (actual, hit))


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        n = len(RESULTS)
        try:
            t()
        except Exception as e:   # a crash is a failure, never a skip
            check(t.__name__ + " crashed", False, repr(e))
        if len(RESULTS) == n:
            check(t.__name__ + " recorded no checks", False)
    if not RESULTS:
        check("the runner discovered no checks", False)
    failed = [r for r in RESULTS if not r[1]]
    for name, ok, detail in RESULTS:
        print(("PASS " if ok else "FAIL ") + name + ("" if ok else "  -- " + detail[:300]))
    print("%d tests, %d checks, %d failed" % (len(tests), len(RESULTS), len(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
