# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Witness tests for the project-on-DERPYBase generator. Plain Python, no framework: `python team/project/test_project.py`.

Every check is paired with a known-bad input it must reject or a positive control it must accept (spec 13.3). Where a
check guards an output, it's forced to fail once (a mutation) to show the guard can fire. The runner fails if it
discovers no checks, or if any test records none. Nothing here writes to the repository.
"""
import datetime
import json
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
# after every real batch, so a synthetic batch here is the latest word; one minute after the last real one,
# because the kernel refuses a recorded time far ahead of this machine's clock
T_LATER = (datetime.datetime.strptime(max(b["learned_at"] for b in bp.read_batches()), "%Y-%m-%dT%H:%M:%SZ")
           + datetime.timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ")


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))


def with_batch(rows, learned_at="2026-11-30T21:00:00Z", bid="99-test"):
    """The real batches plus one synthetic batch. rows: (entity, attr, value) triples. The build admits batches in
    recorded-time order, so a synthetic batch dated among the real ones is admitted in its place, not backdated."""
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
    b = with_batch([("item:kernel", "version", "v0.3.3")], learned_at=T_LATER)
    check("a new kernel version with no evidence on it drops to proposed: old builds and runs don't carry over (Codex 944)",
          label(None, "item:kernel", b) == "Proposed", label(None, "item:kernel", b))
    old_open = with_batch([("ev:t-open", "item", "item:kernel"), ("ev:t-open", "kind", "opened"), ("ev:t-open", "by", "agent:codex"),
                           ("ev:t-open", "on_version", "v0.2"), ("ev:t-open", "msg", "test"), ("ev:t-open", "says", "Opened an old one"),
                           ("ev:t-open", "sensitivity", "team")])
    check("an 'opened' record on an older version doesn't lift the current one",
          label("2026-11-30T21:00:00Z", "item:kernel", old_open) == "Checked independently")
    check("the label prints who checked, their family against the owner's, and the scope",
          "BEAST-Claude (Claude, same family as the owner)" in bp.build(T_AFTER_416)[1][bp.STATUS_OUT])
    check("positive control: on v0.3.1 it stays checked independently", label(T_AFTER_416, "item:kernel") == "Checked independently")
    check("and once v0.3.2 is recorded, v0.3.1's independent run no longer counts for it",
          label(None, "item:kernel") == "Run by DERPY-Claude (cloud session)", label(None, "item:kernel"))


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
    check("and STATUS names who is still awaited", "awaiting acceptance of draft 0.2 from Codex" in outs[bp.STATUS_OUT])
    wc = [(e, a, v.replace("accepted", "accepted-with-changes") if a == "result" else v) for e, a, v in accept("argon") + accept("codex")]
    check("an acceptance 'with changes' that nothing has closed doesn't count as accepted (Codex 944)",
          label(None, "item:recon-format", with_batch(wc)) == "Under review")
    check("both validators accepting draft 0.2 makes it accepted",
          label(None, "item:recon-format", with_batch(accept("argon") + accept("codex"))) == "Accepted by the validators")


def test_05_visibility_rules_bite():
    state, outs, man = bp.build()
    planted = state.ents["gap:planted-members"]["says"]
    check("a planted-detail row is absent from Codex's brief", planted not in outs["team/project/briefs/codex.md"])
    check("positive control: it is in Argon's brief and in public STATUS.md",
          planted in outs["team/project/briefs/argon.md"] and planted in outs[bp.STATUS_OUT])
    check("the manifest counts what Codex's brief withheld, by rule",
          man["_private"]["withheld_by_rule"]["team/project/briefs/codex.md"].get("rule:codex-planted", 0) >= 3,
          str(man["_private"]))
    pub = bp._public_manifest(man)
    check("the committed index carries no withheld counts, no store revision and no ids the audience can't see (Codex 944)",
          "withheld" not in pub and "store_revision" not in pub
          and "gap:planted-members" not in str(man["outputs"]["team/project/briefs/codex.md"]["depends_on"]))
    b = with_batch([("rule:codex-planted", "match", "nothing-matches-this")])
    state2, outs2, _ = bp.build(None, b)
    check("changing the rule row changes the brief: rules are data too", planted in outs2["team/project/briefs/codex.md"])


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
    real_span = bp.render_decision_table

    def leaky_span(state):
        text, rd = real_span(state)
        return text + " " + state.ents["gap:planted-members"]["says"], rd
    b = with_batch([("rule:public-planted", "audience", "audience:public"), ("rule:public-planted", "effect", "exclude-sensitivity"),
                    ("rule:public-planted", "match", "planted-detail"), ("rule:public-planted", "reason", "Test rule"),
                    ("rule:public-planted", "sensitivity", "team")])
    i = [i for i, sp in enumerate(bp.SPANS) if sp[1] == "stage-a-decisions"][0]
    bp.SPANS[i] = ("team/decision-trail/README.md", "stage-a-decisions", leaky_span)
    try:
        bad = stopped(bp.build, None, b)
    finally:
        bp.SPANS[i] = ("team/decision-trail/README.md", "stage-a-decisions", real_span)
    check("a generated span inside a hand-written file is leak-checked too (Codex 944)", bad and "stage-a-decisions" in bad, str(bad))


def test_07_deny_by_default():
    b = with_batch([("gap:t-odd", "title", "An oddly labelled gap"), ("gap:t-odd", "says", "This sentence must appear nowhere at all."),
                    ("gap:t-odd", "sensitivity", "top-secret"),
                    ("gap:t-none", "title", "An unlabelled gap"), ("gap:t-none", "says", "Nor may this one, it has no label.")])
    state, outs, _ = bp.build(None, b)
    check("an unknown sensitivity code is held by the kernel, not guessed",
          any(h[0] == "gap:t-odd" and h[3] == "HOLD-UNKNOWN-CODE" for h in state.holds), str(state.holds))
    check("STATUS lists the hold", "`gap:t-odd`.sensitivity is held (HOLD-UNKNOWN-CODE)" in outs[bp.STATUS_OUT])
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
    expected = {bp.STATUS_OUT, bp.LADDER_OUT, "team/project/briefs/codex.md"}
    check("Habitat 416 changes exactly the outputs that depend on the kernel's evidence", set(res["actual"]) == expected,
          str(sorted(res["actual"])))
    check("and the dependency index predicted every one of them", not res["hidden"], str(res["hidden"]))
    check("outputs that don't read the kernel's evidence are byte-identical",
          {"team/project/views/decisions.md", "team/decision-trail/README.md#stage-a-decisions",
           "team/project/briefs/argon.md", "team/project/briefs/blind-reviewer.md"} <= set(res["unchanged"]), str(res["unchanged"]))
    check("the blind brief changed at most in pinned document digests, with none of the fact's text",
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
              res[bp.STATUS_OUT] == "stale", str(res))
        check("an output the fact doesn't touch stays current", res["team/project/views/decisions.md"] == "current")
        with open(os.path.join(tmp, bp.STATUS_OUT), "a", encoding="utf-8") as fh:
            fh.write("\nA hand edit.\n")
        res = bp.compare(outs2, man, tmp)
        check("a hand-edited output is diverged, and the writer won't overwrite it", res[bp.STATUS_OUT] == "diverged", str(res))
        host = os.path.join(tmp, "team/decision-trail/README.md")
        text = open(host, encoding="utf-8", newline="").read()
        open(host, "w", encoding="utf-8", newline="").write("Edited by hand.\n" + text + "\nprose\n")
        res = bp.compare(outs2, man, tmp)
        check("hand edits OUTSIDE a span are the author's: the span is judged on its own",
              res["team/decision-trail/README.md#stage-a-decisions"] == "current", str(res))
        res = bp.compare(outs2, None, tmp)
        check("with no prior index, an existing page that differs is untracked, and isn't overwritten without a decision",
              res[bp.STATUS_OUT] == "untracked", str(res))
    finally:
        shutil.rmtree(tmp)


def test_11_two_clocks_and_reproducibility():
    _, a, ma = bp.build(T_AFTER_416)
    _, b, mb = bp.build(T_AFTER_416)
    check("two builds at the same recorded time are byte-identical", a == b and ma == mb)
    _, early, _ = bp.build("2026-11-30T18:56:00Z")
    check("as believed at 18:56, STATUS knows nothing of 412, 416 or 937",
          not any(s in early[bp.STATUS_OUT] for s in ("Habitat 416", "Habitat 412", "commons 937")))
    check("positive control: as believed at 19:50 it cites all three",
          all(s in a[bp.STATUS_OUT] for s in ("Habitat 416", "Habitat 412", "commons 937")))
    check("as believed at 18:56, Codex's intake fix is an open action in its brief",
          "Fix the input-name check" in early["team/project/briefs/codex.md"]
          and "Fix the input-name check" not in a["team/project/briefs/codex.md"])


def test_12_blind_brief_is_an_allow_list():
    state, outs, man = bp.build()
    blind = outs["team/project/briefs/blind-reviewer.md"]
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
    check("a fact no output reads changes only the outputs that state the time, and that was predicted",
          set(actual) == {bp.STATUS_OUT, bp.LADDER_OUT} and set(actual) <= set(hit),
          "%s / %s" % (actual, hit))


def test_14_actor_version_and_index():
    base = [("item:t", "title", "A test item"), ("item:t", "short", "the test item"), ("item:t", "owner", "agent:argon"),
            ("item:t", "version", "v2"), ("item:t", "sensitivity", "team")]

    def ev(i, kind, by, ver, result="pass"):
        e = "ev:t-%d" % i
        return [(e, "item", "item:t"), (e, "kind", kind), (e, "by", by), (e, "on_version", ver), (e, "result", result),
                (e, "msg", "test"), (e, "says", "Test evidence %d" % i), (e, "sensitivity", "team")]
    check("a build on an older version doesn't make the new version built",
          label(None, "item:t", with_batch(base + ev(1, "built", "agent:argon", "v1"))) == "Proposed")
    b = with_batch(base + ev(2, "run", "agent:codex", "v2") + ev(3, "check", "agent:argon", "v2"))
    check("a non-owner's run is labelled with its runner, not as the owner's", label(None, "item:t", b) == "Run by Codex",
          label(None, "item:t", b))
    check("the owner's own check of someone else's run is never 'independent'", label(None, "item:t", b) != "Checked independently")
    b2 = with_batch(base + ev(2, "run", "agent:codex", "v2") + ev(3, "check", "agent:steward", "v2"))
    check("positive control: a third party's check of that run is", label(None, "item:t", b2) == "Checked independently")
    state, _, _ = bp.build()
    rd = bp.Reader(state, "agent:codex")
    rd.get("gap:planted-members")
    m = bp.manifest_for(state, {"x": "text"}, {"x": rd}, {"x": "agent:codex"})
    check("the index never lists an id the output's audience can't see, even if the generator asked for it",
          "gap:planted-members" not in str(m["outputs"]["x"]["depends_on"]), str(m["outputs"]["x"]["depends_on"]))


def _ladder_data(text):
    a = text.index("const DATA=") + 11
    return json.loads(text[a:text.index(";\n", a)])


def test_15_the_ladder_draws_what_the_rows_say():
    """The drawn page (views/ladder.html) places marks; it decides nothing. Each snapshot must equal a build as of then."""
    state, outs, man = bp.build()
    data = _ladder_data(outs[bp.LADDER_OUT])
    rd = bp.Reader(state, "audience:public")
    last = data["snaps"][-1]
    check("the ladder's latest snapshot is the store's as-of time", last["t"] == state.as_of == data["as_of"])
    check("every visible item is drawn with the rung rung() computes",
          [(i["id"], i["rung"], i["label"]) for i in last["items"]] == [(i,) + bp.rung(rd, i)[:2] for i in rd.select("item")])
    evs = sorted(e for i in rd.select("item") for e in rd.select("ev", item=i) if rd.get(e).get("kind"))
    commits = sorted(c for i in rd.select("item") for c in rd.select("commit", item=i) if rd.get(c).get("sha256"))
    check("every visible evidence row and hash commitment is one mark, and nothing else is",
          sorted(m["id"] for m in last["marks"]) == sorted(evs + commits), "%d marks" % len(last["marks"]))
    lanes = {i["id"]: i for i in last["items"]}
    high = [m["id"] for m in last["marks"] if m["counts"] and m["lane"] > lanes[m["item"]]["rung"]]
    check("no filled mark sits above its item's rung", not high, str(high[:3]))
    empty = [i["id"] for i in last["items"] if i["rung"] and i["ladder"] == "build"
             and not any(m["item"] == i["id"] and m["counts"] and m["lane"] == i["rung"] for m in last["marks"])]
    check("every built thing's rung is held by at least one filled mark at that rung", not empty, str(empty))
    early = [s for s in data["snaps"] if s["t"] <= T_BEFORE_416][-1]
    st2, _, _ = bp.build(T_BEFORE_416)
    rd2 = bp.Reader(st2, "audience:public")
    check("an earlier snapshot equals a build as of that time (two clocks)",
          [(i["id"], i["rung"]) for i in early["items"]] == [(i, bp.rung(rd2, i)[0]) for i in rd2.select("item")])
    check("and it differs from now, so the clock moves the picture", [i["rung"] for i in early["items"]] != [i["rung"] for i in last["items"]][:len(early["items"])])
    check("the page is tracked like every other output", bp.LADDER_OUT in man["outputs"]
          and "select|item|" in man["outputs"][bp.LADDER_OUT]["depends_on"])
    b = bp.read_batches() + [{"id": "zz-ladder", "learned_at": "2026-12-09T00:00:00Z", "source": "test", "says": "",
         "rows": [{"source_row": "r%d" % n, "entity": e, "attr": a, "value": v, "source": "test", "origin": "inherited"}
                  for n, (e, a, v) in enumerate([
                      ("ev:zz-sealed", "item", "item:kernel"), ("ev:zz-sealed", "kind", "check"), ("ev:zz-sealed", "by", "agent:codex"),
                      ("ev:zz-sealed", "msg", "test"), ("ev:zz-sealed", "says", "A sealed row that the public ladder must not draw <script>window.PWN=1</script>"),
                      ("ev:zz-sealed", "sensitivity", "sealed"),
                      ("ev:zz-open", "item", "item:kernel"), ("ev:zz-open", "kind", "review"), ("ev:zz-open", "by", "agent:codex"),
                      ("ev:zz-open", "msg", "test"), ("ev:zz-open", "says", "A public row </script><script>window.PWN=1</script>"),
                      ("ev:zz-open", "sensitivity", "team")])]}]
    _, outs2, _ = bp.build(None, b)
    d2 = _ladder_data(outs2[bp.LADDER_OUT])["snaps"][-1]
    ids = {m["id"] for m in d2["marks"]}
    check("known-bad: a sealed evidence row is not drawn on the public ladder, and a public one is",
          "ev:zz-sealed" not in ids and "ev:zz-open" in ids and "must not draw" not in outs2[bp.LADDER_OUT])
    check("known-bad: row text can't open or close a tag in the page", outs2[bp.LADDER_OUT].count("</script>") == 1
          and "<script>window.PWN" not in outs2[bp.LADDER_OUT])
    want = {e: rd.get(e).get("stance", "") for e in rd.select("ev")}
    check("fresh or informed is drawn only where a row records it (%d rows do)" % sum(1 for v in want.values() if v),
          all(m["stance"] == want[m["id"]] for m in last["marks"] if m["id"] in want) and any(want.values()))
    bad = b + [{"id": "zz-stance", "learned_at": "2026-12-10T00:00:00Z", "source": "test", "says": "",
         "rows": [{"source_row": "s%d" % n, "entity": e, "attr": a, "value": v, "source": "test", "origin": "inherited"}
                  for n, (e, a, v) in enumerate([
                      ("ev:zz-st", "item", "item:kernel"), ("ev:zz-st", "kind", "check"), ("ev:zz-st", "by", "agent:codex"),
                      ("ev:zz-st", "msg", "test"), ("ev:zz-st", "says", "x"), ("ev:zz-st", "stance", "sort of fresh"),
                      ("ev:zz-st", "sensitivity", "team")])]}]
    st3, outs3, _ = bp.build(None, bad)
    check("known-bad: a stance outside fresh|informed is held, not drawn",
          "ev:zz-st" not in {m["id"] for m in _ladder_data(outs3[bp.LADDER_OUT])["snaps"][-1]["marks"] if m["stance"]})
    # the review's findings, each as a check
    built = {i["id"] for i in last["items"]}
    comm = [m for m in last["marks"] if m["kind"] == "hash-committed"]
    check("a hash commitment keeps every agent that signed it, and is the owner's only if one of them owns the item",
          all(sorted([m["by"]] + m["with"]) == sorted(bp._agents(rd.get(m["id"]).get("by"))) for m in comm)
          and all(m["own"] == any(a in bp._agents(rd.get(m["item"]).get("owner")) for a in [m["by"]] + m["with"]) for m in comm))
    ladders = {i["id"]: i["ladder"] for i in last["items"]}
    check("a hash commitment lifts only a commitment's ladder; elsewhere it is on record, holding no rung",
          all((m["lane"] == 3) == (ladders[m["item"]] == "commitment") and (m["counts"] <= (ladders[m["item"]] == "commitment")) for m in comm))
    empty_any = [i["id"] for i in last["items"] if i["rung"]
                 and not any(m["item"] == i["id"] and m["counts"] and m["lane"] == i["rung"] for m in last["marks"])]
    check("on every ladder, an item's rung is held by a filled mark at that rung", not empty_any, str(empty_any))
    blank = [m["id"] for s in data["snaps"] for m in s["marks"] if m["counts"] and m["kind"] in ("run", "check", "opened") and m["result"] != "pass"
             and ladders.get(m["item"]) == "build"]
    check("in every snapshot, a run or check is filled only if it passed", not blank, str(blank[:3]))
    seal = b + [{"id": "zz-seal-later", "learned_at": "2026-12-11T00:00:00Z", "source": "test", "says": "",
         "rows": [{"source_row": "k0", "entity": "ev:zz-open", "attr": "sensitivity", "value": "sealed", "source": "test", "origin": "inherited"}]}]
    _, outs4, _ = bp.build(None, seal)
    d4 = _ladder_data(outs4[bp.LADDER_OUT])
    check("known-bad: a row sealed later vanishes from every earlier snapshot too",
          all(m["id"] != "ev:zz-open" for s in d4["snaps"] for m in s["marks"]))
    stance_batches = {b0["id"] for b0 in bp.read_batches() for r in b0["rows"] if r["attr"] == "stance"}
    check("stance was stated in a batch of its own, not written back into the batches that recorded the evidence",
          stance_batches == {"11-stance"}, str(sorted(stance_batches)))



def test_16_short_withheld_prose_is_caught():
    """Blind review run 2, finding 14: withheld text under 24 characters was never checked for leaks."""
    check("short withheld prose is caught as whole words", bp._appears("fire the vendor", "Note: fire the vendor today."))
    check("but not inside a longer word", not bp._appears("fire the vendor", "Note: fire the vendors today."))
    check("a short single token (a file name) is a pointer, not prose", not bp._appears("STATUS.md", "see STATUS.md"))
    check("long text still matches anywhere", bp._appears("x" * 30, "a" + "x" * 30 + "b"))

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
