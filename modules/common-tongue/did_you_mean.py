# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Did you mean this? Reading people's own words, asking when a word could mean two things, and looking back
(EXPERIMENT, part of Common Tongue).

People use words their own way, and that is fine. When a word in a request could mean two different things here,
we ask once, with a real example from the data that shows where the two readings part ways. The answer is kept as
a row, so:

  - the same person isn't asked again (their dialect);
  - earlier requests that used the word are read again, and any that now read differently are offered back
    (looking back);
  - answers from many people become proposals to refine the shared language: a term everyone reads the same way is
    proposed for the scope, and one people read differently stays personal.

Rows (all in rows/):
  phrases.csv   scope, phrase, concept, source   what a phrase can mean, per scope (the planners' word lists)
  concepts.csv  concept, says                    each meaning in plain words
  examples.csv  concept_a, concept_b, table, field_a, field_b   where to find a real case that tells two apart
  same.csv      concept, same_as, why            two planners' names for one meaning (not a collision)
  said.csv      at, person, scope, text          what people asked (append-only)
  asks.csv      at, person, scope, phrase, options, picked, said   every "did you mean?" and its answer (append-only)

  python did_you_mean.py read "paid by clinic last month" --person will --scope studio
  python did_you_mean.py answer clinic practice --person will --scope studio --said "paid by clinic last month"
  python did_you_mean.py look-back --person will
  python did_you_mean.py refine
  python did_you_mean.py conflicts --scope studio
"""
import argparse
import csv
import datetime as dt
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROWS = os.path.join(HERE, "rows")
INPUTS = os.path.join(os.path.dirname(os.path.dirname(HERE)), "data", "stage-a", "inputs")
LOGS = {"said.csv": ["at", "person", "scope", "text"],
        "asks.csv": ["at", "person", "scope", "phrase", "options", "picked", "said"]}


def _csv(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Words:
    def __init__(self, rows=ROWS, inputs=INPUTS):
        self.rows, self.inputs = rows, inputs
        self.phrases = _csv(os.path.join(rows, "phrases.csv"))
        self.concepts = {r["concept"]: r for r in _csv(os.path.join(rows, "concepts.csv"))}
        self.examples = _csv(os.path.join(rows, "examples.csv"))
        self.same = {r["concept"]: r["same_as"] for r in _csv(os.path.join(rows, "same.csv"))}

    def log(self, name):
        return _csv(os.path.join(self.rows, name))

    def append(self, name, row):
        """Logs only grow: a later answer sits beside an earlier one, it never replaces it."""
        path = os.path.join(self.rows, name)
        new = not os.path.exists(path)
        with open(path, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=LOGS[name], lineterminator="\n")
            if new:
                w.writeheader()
            w.writerow(row)

    # ---- what a phrase can mean at a scope
    @staticmethod
    def sees(scope, phrase_scope):
        """A scope sees its own phrases, those of scopes above it, and, when it is shared (studio), those of every
        scope below it: one vocabulary for all of them, which is where words collide."""
        return (phrase_scope == scope or scope.startswith(phrase_scope + "/") or phrase_scope.startswith(scope + "/")
                or phrase_scope == "")

    def meanings(self, phrase, scope):
        return sorted({self.same.get(r["concept"], r["concept"]) for r in self.phrases
                       if r["phrase"] == phrase and self.sees(scope, r["scope"])})

    def conflicts(self, scope):
        by = {}
        for r in self.phrases:
            if self.sees(scope, r["scope"]):
                by.setdefault(r["phrase"], set()).add(self.same.get(r["concept"], r["concept"]))
        return {p: sorted(c) for p, c in sorted(by.items()) if len(c) > 1}

    # ---- a person's own words
    def dialect(self, person, phrase, scope, at=None):
        """The meaning this person last picked for this phrase, as of `at` (everything, if None)."""
        pick = None
        for r in self.log("asks.csv"):
            if r["person"] == person and r["phrase"] == phrase and r["picked"] and self.sees(scope, r["scope"]) \
                    and (at is None or r["at"] <= at):
                pick = r["picked"]
        return pick

    def read(self, text, person, scope, at=None):
        """Each known phrase in the text, longest first, with how it was read: by its only meaning, by the person's
        own earlier answer, or still open (then with a question)."""
        t = " " + re.sub(r"[^a-z0-9 ]+", " ", text.lower()) + " "
        known = sorted({r["phrase"] for r in self.phrases if self.sees(scope, r["scope"])}, key=lambda p: (-len(p), p))
        out, taken = [], []
        for p in known:
            for m in re.finditer(r"(?<= )%s(?= )" % re.escape(p), t):
                span = (m.start(), m.end())
                if any(a < span[1] and span[0] < b for a, b in taken):
                    continue
                taken.append(span)
                means = self.meanings(p, scope)
                mine = self.dialect(person, p, scope, at)
                if len(means) == 1:
                    out.append({"phrase": p, "read_as": means[0], "how": "only meaning", "at": span[0]})
                elif mine in means:
                    out.append({"phrase": p, "read_as": mine, "how": "your earlier answer", "at": span[0]})
                else:
                    out.append({"phrase": p, "read_as": None, "how": "open", "options": means, "at": span[0],
                                "question": self.question(p, means)})
        return sorted(out, key=lambda r: r["at"])

    # ---- the question, with a real case
    def case(self, a, b):
        """Two rows from the data that agree on one meaning and differ on the other: the smallest real case that
        shows the two readings part ways. None if the rows name no table for this pair."""
        for e in self.examples:
            if {e["concept_a"], e["concept_b"]} != {a, b}:
                continue
            rows = _csv(os.path.join(self.inputs, e["table"]))
            if e.get("program"):
                # a count that one row turns into many: work it out with the Common Tongue program itself
                import common_tongue as ct
                T = ct.Tongue()
                for r in rows:
                    got = ct.run(T, e["program"], e["scope"], {"rows": [r]})
                    n = len(got["months touched"]) if isinstance(got, dict) and "months touched" in got else got
                    if isinstance(n, int) and n > 1:
                        return {"one": r[e["field_a"]], "many": n, "table": e["table"], "a": e["concept_a"], "b": e["concept_b"]}
                continue
            fa, fb = e["field_a"], e["field_b"]
            val = lambda r, f: f[1:-1] if f.startswith('"') else r.get(f, "")
            seen = {}
            for r in rows:
                va, vb = val(r, fa), val(r, fb)
                if va in seen and seen[va] != vb:
                    first = {e["concept_a"]: va, e["concept_b"]: seen[va]}
                    second = {e["concept_a"]: va, e["concept_b"]: vb}
                    return {"same": e["concept_a"], "differ": e["concept_b"], "rows": [first, second],
                            "table": e["table"]}
                seen.setdefault(va, vb)
        return None

    def question(self, phrase, means):
        says = lambda c: self.concepts.get(c, {}).get("says", c)
        lines = ['By "%s", did you mean:' % phrase]
        lines += ["  %d. %s" % (i, says(c)) for i, c in enumerate(means, 1)]
        if len(means) == 2:
            ex = self.case(*means)
            if ex and "one" in ex:
                lines.append('For example, in %s, %s is 1 as %s but %d as %s.' % (
                    ex["table"], ex["one"], says(ex["a"]).split(":")[0], ex["many"], says(ex["b"]).split(":")[0]))
            elif ex:
                same, differ = ex["same"], ex["differ"]
                v = ex["rows"][0][same]
                b1, b2 = ex["rows"][0][differ], ex["rows"][1][differ]
                lines.append('For example, in %s, %s and %s are both under %s. Read as the %s, "%s" counts them '
                             'together as one; read as the %s, it counts them apart.' % (ex["table"], b1, b2, v, same, phrase, differ))
        lines.append("  Or tell me what you meant in your own words.")
        return "\n".join(lines)

    # ---- answers, looking back, refining
    def answer(self, person, phrase, picked, scope, said="", at=None):
        means = self.meanings(phrase, scope)
        if picked not in means:
            raise ValueError("%r is not a meaning of %r here (%s); add it as a phrase row first" % (picked, phrase, ", ".join(means)))
        self.append("asks.csv", {"at": at or now(), "person": person, "scope": scope, "phrase": phrase,
                                 "options": "|".join(means), "picked": picked, "said": said})

    def say(self, person, text, scope, at=None):
        at = at or now()
        self.append("said.csv", {"at": at, "person": person, "scope": scope, "text": text})
        return self.read(text, person, scope, at)

    def look_back(self, person, at=None):
        """Earlier requests by this person that read differently now than when they were made. Each comes back as an
        offer to re-run, never as a silent change."""
        out = []
        for s in self.log("said.csv"):
            if s["person"] != person:
                continue
            then = {(r["phrase"], r["at"]): r for r in self.read(s["text"], person, s["scope"], s["at"])}
            later = {(r["phrase"], r["at"]): r for r in self.read(s["text"], person, s["scope"], at)}
            changed = [(k[0], then[k]["read_as"], later[k]["read_as"]) for k in then if then[k]["read_as"] != later[k]["read_as"]]
            if changed:
                out.append({"at": s["at"], "text": s["text"], "scope": s["scope"], "changed": changed})
        return out

    def refine(self):
        """Proposals from the answers: per phrase and scope, the latest pick of each person who answered."""
        latest = {}
        for r in self.log("asks.csv"):
            latest[(r["scope"], r["phrase"], r["person"])] = r["picked"]
        by = {}
        for (scope, phrase, person), picked in latest.items():
            by.setdefault((scope, phrase), {})[person] = picked
        out = []
        for (scope, phrase), picks in sorted(by.items()):
            vals = set(picks.values())
            if len(picks) >= 2 and len(vals) == 1:
                kind = "shared"
                says = 'Everyone who answered (%d) reads "%s" as %s: propose it as the meaning at %s.' % (len(picks), phrase, next(iter(vals)), scope)
            elif len(vals) > 1:
                kind = "personal"
                says = 'People read "%s" differently (%s): keep each person\'s own meaning, and ask anyone new.' % (
                    phrase, ", ".join("%s: %s" % (p, v) for p, v in sorted(picks.items())))
            else:
                kind = "one voice"
                says = 'Only %s has answered for "%s" (%s): keep it as theirs until someone else answers.' % (
                    next(iter(picks)), phrase, next(iter(vals)))
            out.append({"scope": scope, "phrase": phrase, "kind": kind, "says": says, "picks": picks})
        return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("read"); r.add_argument("text"); r.add_argument("--person", required=True); r.add_argument("--scope", default="studio")
    r.add_argument("--keep", action="store_true", help="also log what was said")
    a = sub.add_parser("answer"); a.add_argument("phrase"); a.add_argument("picked"); a.add_argument("--person", required=True)
    a.add_argument("--scope", default="studio"); a.add_argument("--said", default="")
    lb = sub.add_parser("look-back"); lb.add_argument("--person", required=True)
    sub.add_parser("refine")
    c = sub.add_parser("conflicts"); c.add_argument("--scope", default="studio")
    x = ap.parse_args(argv)
    W = Words()
    if x.cmd == "read":
        res = W.say(x.person, x.text, x.scope) if x.keep else W.read(x.text, x.person, x.scope)
        for p in res:
            print('"%s": %s' % (p["phrase"], p["question"] if p["how"] == "open" else "%s (%s)" % (p["read_as"], p["how"])))
    elif x.cmd == "answer":
        W.answer(x.person, x.phrase, x.picked, x.scope, x.said)
        print("kept")
    elif x.cmd == "look-back":
        for o in W.look_back(x.person):
            print('%s "%s": %s. Run it again?' % (o["at"], o["text"], "; ".join('I read "%s" as %s then, and would read it as %s now' % c for c in o["changed"])))
    elif x.cmd == "refine":
        for o in W.refine():
            print("%-9s %s" % (o["kind"], o["says"]))
    elif x.cmd == "conflicts":
        for p, c in W.conflicts(x.scope).items():
            print('"%s": %s' % (p, ", ".join(c)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
