"""Refine a loose code idea into compiled Derpish, one recorded step at a time.

Will, 2026-12-23: "Are we able to have a code concept that isn't overly precise and refine it?" and "the whole code
base should be in Derpish, but some of it may be never run as we have better compiled code... if a new language comes
along we can use that Derpish to compile new code as well."

A sketch is a folder of rows (sketches/<name>/):
  sketch.csv   line,text          the idea as it came, one line per thought
  about.csv    key,value          scope (where it lands), program (its name), size (rows it runs on), in database
  answers.csv  round,question,answer,by   what a person or model said when the rules ran out (kept, so the next
                                  run needs no one); round lets a run stop at an earlier round to show the climb
  samples.csv  case,input         JSON inputs, used to witness every built form against the interpreter

The moves are rows (rows/moves.csv) applied stage by stage (rows/stages.csv). Every move writes one trail row:
stage, move, what it saw, what it made, by (rule, person or model) and whether it was deterministic. With the same
rows and the same answers, the trail is the same, byte for byte. When a move needs someone, the run stops at that
stage with the open questions as 'unsure as' rows, and the next run picks up from the answers.

Run: python refine.py <sketch> [--round N] [--write]   (--write puts the trail and the source rows in out/<sketch>/)
"""
import argparse
import csv
import hashlib
import io
import json
import os
import re
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DERPISH = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, DERPISH)
import derpish as dl  # noqa: E402
import compile as cc  # noqa: E402

ROWS = os.path.join(HERE, "rows")
SKETCHES = os.path.join(HERE, "sketches")
ARTICLES = re.compile(r"^(all the|all of the|all|the|a|an)\s+", re.I)
PRONOUNS = {"that", "it", "those", "them", "this"}


def rows(name, d=ROWS):
    p = os.path.join(d, name)
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def moves():
    return {r["move"]: r for r in rows("moves.csv")}


class Stuck(Exception):
    """A move needs a person or a model; the questions are in the refiner's open list."""


class Refiner:
    def __init__(self, sketch, upto_round=None, T=None):
        self.dir = sketch if os.path.isdir(sketch) else os.path.join(SKETCHES, sketch)
        self.name = os.path.basename(self.dir.rstrip("/"))
        self.T = T or dl.Language()
        self.about = {r["key"]: r["value"] for r in rows("about.csv", self.dir)}
        self.scope = self.about.get("scope", "")
        self.program = self.about.get("program", self.name)
        self.answers = {}
        for r in rows("answers.csv", self.dir):
            if upto_round is None or int(r["round"]) <= upto_round:
                self.answers[r["question"]] = r
        self.moves = moves()
        self.trail, self.open, self.made = [], [], {}   # made: program name -> (program row, [step rows])
        self.choices = {}   # a step left open: several ways, any of which would do (Will, 2026-12-23)
        for r in rows("choices.csv", self.dir):
            self.choices.setdefault(r["choice"], []).append(r)
        self.picks = {}
        for r in rows("picks.csv", self.dir):
            if upto_round is None or int(r["round"]) <= upto_round:
                self.picks[r["choice"]] = r   # a later round's pick replaces an earlier one: that is a repick
        self.forced, self.picked, self.decided = {}, {}, {}
        self.stage = "loose"

    # ---- the trail
    def log(self, move, saw, made, by=None):
        m = self.moves[move]
        self.trail.append(dict(n=len(self.trail) + 1, stage=m["stage"], move=move, saw=saw, made=made,
                               by=by or ("rule" if m["deterministic"] == "yes" else m["by"]),
                               deterministic=m["deterministic"]))

    def ask(self, move, question, about):
        """The answer row if someone gave one; otherwise an open 'unsure as' row and None."""
        a = self.answers.get(question)
        if a:
            self.log(move, "%s -> asked: %s" % (about, question), "answered: %s" % a["answer"], by=a["by"])
            return a["answer"]
        self.open.append(dict(stage=self.moves[move]["stage"], move=move, question=question,
                              unsure=repr(dl.unsure_as("readings", question))))
        return None

    # ---- stage 1: pieces
    def pieces(self):
        marks = [r["mark"] for r in rows("splits.csv")]
        out = []
        for r in rows("sketch.csv", self.dir):
            parts = [r["text"].strip().rstrip(".")]
            for mk in marks:
                parts = [p.strip() for x in parts for p in x.split(mk) if p.strip()]
            if len(parts) > 1:
                self.log("split", r["text"], " | ".join(parts))
            out += parts
        return out

    # ---- stage 2: read
    def read(self, text, out):
        """Steps (High words allowed) for one piece, the last named `out`; raises Stuck on an open question."""
        for lp in rows("loops.csv"):
            m = re.fullmatch(re.sub(r"\\\{(\w+)\\\}", r"(?P<\1>.+?)", re.escape(lp["pattern"])), text, re.I)
            if m:
                return self.loop(lp, m.groupdict(), text, out)
        p = dl.pathway(self.T, text)
        if len(p["reading"]) != 1:
            again = self.ask("ask which", "Which do you mean by '%s'? (%s)" % (text, p["unclear"][0]), text)
            if again is None:
                raise Stuck
            return self.read(again, out)
        word = p["reading"][0][0]
        if p["unclear"]:
            for q in p["unclear"]:
                ok = self.ask("settle", "%s (in '%s')" % (q, text), text)
                if ok is None:
                    raise Stuck
                if ok.lower() not in ("yes", "y"):
                    return self.read(ok, out)
        high = [dict(s) for s in p["high"]]
        names = {s["name"]: (out if s["name"] == "answer" else "%s: %s" % (out, s["name"])) for s in high}
        for s in high:
            s["name"] = names[s["name"]]
            s["args"] = "|".join(names.get(a, a) for a in s["args"].split("|"))
        self.log("meet", text, "; ".join("%s = %s(%s)" % (s["name"], s["word"], s["args"]) for s in high))
        return high

    def loop(self, lp, parts, text, out):
        if lp["becomes"] == "gap":
            self.log("hold gap", text, "held: needs '%s' (post-freeze batch)" % lp["loop"], by="rule")
            self.open.append(dict(stage="read", move="hold gap", question="'%s' needs a word the frozen core lacks: %s"
                                  % (text, lp["loop"]), unsure=repr(dl.unsure_as("cannot judge", lp["why"]))))
            raise Stuck
        inner = parts.get("inner") or parts.get("test")
        self.log("loop shape", text, "%s: '%s' becomes its own program%s" % (
            lp["loop"], inner, ", done to every pile by '%s'" % parts["key"] if parts.get("key") else ""))
        sub = self.subprogram(inner)
        prog, steps = self.made[sub]
        takes = prog["takes"].split("|")
        if lp["becomes"] == "piles":
            if len(takes) != 1:
                ans = self.ask("ask which", "Which input of '%s' is split into piles by %s?" % (inner, parts["key"]), text)
                if ans is None:
                    raise Stuck
                takes = [ans]
            key = self.keyprogram(parts["key"], takes[0])
            made = [dict(name="%s: piles" % out, word="group", args="%s|%s" % (takes[0], key)),
                    dict(name=out, word="each pile", args="%s: piles|%s" % (out, sub))]
        elif lp["becomes"] == "each":
            made = [dict(name=out, word="each", args="%s|%s" % (self.strip(parts["list"]), sub))]
        elif lp["becomes"] == "keep":
            made = [dict(name=out, word="keep", args="%s|%s" % (self.strip(parts["list"]), sub))]
        else:   # tries
            made = [dict(name=out, word="up to n tries", args="%s|%s|%s" % (sub, self.strip(parts["list"]), parts["n"]))]
        return made

    def subprogram(self, text):
        """A piece refined as its own small program (a loop's inner part), landing at the sketch's scope."""
        name = self.strip(text)
        if name in self.made or self.T.program(name, self.scope):
            return name
        high = self.read(text, "answer")
        steps = dl.open_steps(self.T, high)
        if steps != high:
            self.log("open", "; ".join("%s(%s)" % (s["word"], s["args"]) for s in high),
                     "; ".join("%s = %s(%s)" % (s["name"], s["word"], s["args"]) for s in steps))
        steps = self.bind(steps, name)
        self.land(name, steps)
        return name

    def keyprogram(self, key, of):
        key = self.strip(key)
        name = "%s of one" % key
        if name in self.made or self.T.program(name, self.scope):
            return name
        yes = self.ask("field", "Is '%s' a field of each one of %s?" % (key, of), key)
        if yes is None:
            raise Stuck
        if yes.lower() not in ("yes", "y"):
            return self.define(key, of, yes)
        self.land(name, [dict(name="answer", word="field", args='one|"%s"' % key)], takes=["one"])
        return name

    # ---- stage 4: bound (organization)
    def strip(self, name):
        return ARTICLES.sub("", name.strip())

    def bind(self, steps, prog):
        given = {s["name"] for s in steps}
        inputs, out = [], []
        for s in steps:
            slots, _ = self.T.slots(s["word"], self.scope) if s["word"] not in self.made else (["thing"] * 9, "")
            args = []
            for a, slot in zip(s["args"].split("|"), slots):
                k = dl.arg_kind(a)
                if k != "name" or a in given:
                    args.append(a)
                    continue
                b = self.strip(a)
                if b != a:
                    self.log("strip", a, b)
                if b in given or b in inputs:
                    args.append(b)
                elif slot == "program":
                    args.append(self.program_for(b, s, steps))
                elif b.lower() in PRONOUNS and self.prev:
                    self.log("name a step", "%s in %s" % (b, prog), self.prev)
                    args.append(self.prev)
                else:
                    inputs.append(b)
                    self.log("make an input", "%s in %s" % (b, prog), "%s takes %s" % (prog, b))
                    args.append(b)
            out.append(dict(s, args="|".join(args)))
        self.inputs_of[prog] = inputs
        return out

    def program_for(self, name, step, steps):
        for cand in (name, "is " + name):
            if cand in self.made or self.T.program(cand, self.scope) or cand in self.T.words:
                self.log("use a program", name, "%s (%s)" % (cand, "made by this sketch above" if cand in self.made
                                                             else "already in reach at %s" % (self.scope or "everywhere")))
                return cand
        lst = step["args"].split("|")[0]
        return self.define(name, lst, None)

    def define(self, name, of, answer):
        q = "What makes one of %s %s? (say it as Derpish steps)" % (of, name)
        opts = self.choices.get(name)
        if opts and not answer:
            pick = self.forced.get(name) or opts[0]["option"]
            row = [o for o in opts if o["option"] == pick][0]
            self.picked[name] = pick
            self.log("weigh", "%s: %d ways left open (%s)" % (name, len(opts), ", ".join(o["option"] for o in opts)),
                     "this run takes '%s'" % pick)
            answer = row["steps"]
            d = self.decided.get(name)
            if d:
                self.log("pick" if d["by"] == "rule" else "repick" if d.get("repick") else "pick",
                         "; ".join("%s: %s" % kv for kv in d["how"]), "'%s' (%s)" % (pick, d["why"]), by=d["by"])
        answer = answer or self.ask("define", q, name)
        if answer is None:
            raise Stuck
        parts = [p.strip() for p in answer.split(";") if p.strip()]
        takes = parts[0][len("takes "):].split(",") if parts[0].startswith("takes ") else ["one"]
        steps = []
        for p in parts[1 if parts[0].startswith("takes ") else 0:]:
            nm, rest = [x.strip() for x in p.split("=", 1)]
            word, args = [x.strip() for x in rest.split(":", 1)]
            steps.append(dict(name=nm, word=word, args="|".join(x.strip() for x in args.split("|"))))
        for s in steps:   # the answer is checked like any rows: every word must be in the language
            self.T.word(s["word"], self.scope) if s["word"] not in self.made else None
        self.land(name, steps, takes=[t.strip() for t in takes])
        return name

    def land(self, name, steps, takes=None):
        takes = takes if takes is not None else self.inputs_of.get(name, [])
        prog = dict(program=name, scope=self.scope, takes="|".join(takes), gives="answer",
                    says="%s of %s" % (name, " and ".join("{%d}" % (i + 1) for i in range(len(takes)))),
                    about="Refined from sketch %s" % self.name, source="refine %s" % self.name)
        rows_ = [dict(program=name, scope=self.scope, step=str(i + 1), **s) for i, s in enumerate(steps)]
        self.made[name] = (prog, rows_)
        self.T.programs[(name, self.scope)] = prog
        self.T.steps[(name, self.scope)] = rows_
        if name == self.program:
            self.log("land", name, "lands at %s: takes %s; %d steps" % (self.scope or "everywhere",
                                                                       prog["takes"] or "nothing", len(steps)))

    # ---- stage 5: tight (optimization)
    def tighten(self, steps):
        seen, rename, out = {}, {}, []
        for s in steps:
            s = dict(s, args="|".join(rename.get(a, a) for a in s["args"].split("|")))
            key = (s["word"], s["args"])
            if key in seen and s["name"] != "answer":
                rename[s["name"]] = seen[key]
                self.log("merge same", "%s = %s(%s)" % (s["name"], s["word"], s["args"]), "uses %s" % seen[key])
                continue
            seen[key] = s["name"]
            out.append(s)
        need, todo = set(), ["answer"]
        by = {s["name"]: s for s in out}
        while todo:
            n = todo.pop()
            if n in need or n not in by:
                continue
            need.add(n)
            todo += by[n]["args"].split("|")
        for s in out:
            if s["name"] not in need:
                self.log("drop unused", "%s = %s(%s)" % (s["name"], s["word"], s["args"]), "dropped: the answer never reaches it")
        return [s for s in out if s["name"] in need]

    def shape(self, steps, takes):
        idx = {t: "in%d" % i for i, t in enumerate(takes)}
        idx.update({s["name"]: "s%d" % i for i, s in enumerate(steps)})
        return tuple((s["word"], tuple(idx.get(a, a) for a in s["args"].split("|"))) for s in steps)

    def twin(self, steps, takes):
        mine = self.shape(steps, takes)
        for (name, scope), prog in sorted(self.T.programs.items()):
            if prog.get("source", "").startswith("refine "):
                continue
            if scope not in self.T.chain(self.scope):
                continue
            theirs = self.T.steps.get((name, scope), [])
            if len(theirs) == len(steps) and self.shape(theirs, prog["takes"].split("|")) == mine:
                return name, scope
        return None

    # ---- stage 6-7: built, chosen
    def build(self):
        forms = {r["form"]: r for r in rows("forms.csv")}
        out, samples = [], rows("samples.csv", self.dir)
        cases = [json.loads(r["input"]) for r in samples]
        want = [dl.run(self.T, self.program, self.scope, c) for c in cases]
        for form in forms:
            r = dict(form=form, built="yes", agrees="", reason="")
            try:
                if form == "interpret":
                    got = want
                elif form == "python":
                    code = cc.to_python(self.T, self.program, self.scope)
                    fn = cc.load_python(self.T, self.program, self.scope)
                    takes = self.T.programs[(self.program, self.scope)]["takes"].split("|")
                    got = [fn(*[c[t] for t in takes]) for c in cases]
                    r["code"] = code
                else:
                    r["code"] = cc.to_sql(self.T, self.program, self.scope, "rows")
                    got = self.run_sql(cases)
            except cc.NoSQL as e:
                r.update(built="no", reason="no SQL template yet: %s" % e)
                got = None
            except Exception as e:   # a refusal is a finding, kept with its reason
                r.update(built="no", reason="%s: %s" % (type(e).__name__, e))
                got = None
            if got is not None:
                r["agrees"] = "not run here" if got == "skip" else ("yes" if got == want else "no")
            self.log("build", form, "built" if r["built"] == "yes" else "refused: %s" % r["reason"])
            if r["built"] == "yes" and r["agrees"] != "not run here":
                self.log("agree", "%s on %d samples" % (form, len(cases)), "agrees" if r["agrees"] == "yes" else "BARRED: differs")
            out.append(r)
        return out, want

    def run_sql(self, cases):
        takes = self.T.programs[(self.program, self.scope)]["takes"].split("|")
        if len(takes) != 1 or cc.sql_kind(self.T, self.program, self.scope) != "table":
            return "skip"
        cols = cc.sql_fields(self.T, self.program, self.scope)
        got = []
        for c in cases:
            con = sqlite3.connect(":memory:")
            con.execute("CREATE TABLE rows(%s)" % ", ".join('"%s"' % x for x in cols))
            con.executemany("INSERT INTO rows VALUES (%s)" % ",".join("?" * len(cols)),
                            [[r.get(x) for x in cols] for r in c[takes[0]]])
            got.append(cc.run_sql_table(con, "rows", self.T, self.program, self.scope)[0][0])
            con.close()
        return got

    def choose(self, built):
        ok = {b["form"] for b in built if b["built"] == "yes" and b["agrees"] in ("yes",)}
        size = int(self.about.get("size", "0") or 0)
        indb = self.about.get("in database", "no") == "yes"
        for r in rows("choose.csv"):
            if r["form"] == "sql" and indb and "sql" in ok or r["form"] == "python" and size >= 2000 and "python" in ok \
                    or r["form"] == "interpret":
                self.log("choose", "size %d, in database %s, agreed: %s" % (size, "yes" if indb else "no",
                                                                           ", ".join(sorted(ok)) or "none"),
                         "%s (rule %s: %s)" % (r["form"], r["order"], r["when"]))
                return r["form"]

    # ---- the whole climb
    def refine(self):
        self.inputs_of, self.prev = {}, None
        try:
            ps = self.pieces()
            self.stage = "pieces"
            plain = []
            for i, p in enumerate(ps):
                out = "answer" if i == len(ps) - 1 else "piece %d" % (i + 1)
                high = self.read(p, out)
                self.stage = "read"
                opened = dl.open_steps(self.T, high)
                if opened != high:
                    self.log("open", "; ".join("%s(%s)" % (s["word"], s["args"]) for s in high),
                             "; ".join("%s = %s(%s)" % (s["name"], s["word"], s["args"]) for s in opened))
                plain += opened
                self.prev = out
            self.stage = "plain"
            self.prev = None
            plain = self.bind(plain, self.program)
            self.stage = "bound"
        except Stuck:
            return self.result(None)
        before = len(plain)
        plain = self.tighten(plain)
        takes = self.inputs_of[self.program]
        tw = self.twin(plain, takes)
        if tw:
            self.log("already have", self.program, "same steps as '%s' at %s: use it, no twin" % tw)
        short = dl.raise_steps(self.T, plain)
        self.log("raise", "%d plain steps (from %d)" % (len(plain), before),
                 "; ".join("%s = %s(%s)" % (s["name"], s["word"], s["args"]) for s in short))
        self.land(self.program, plain, takes=takes)
        self.stage = "tight"
        built, want = self.build()
        self.stage = "built"
        form = self.choose(built)
        self.stage = "chosen"
        return self.result(dict(built=built, runs=form, answers=[dl.show(w) for w in want], twin=tw, short=short))

    def result(self, done):
        return dict(sketch=self.name, stage=self.stage, trail=self.trail, open=self.open, done=done,
                    source=self.source(), digest=self.digest())

    def source(self):
        """The Derpish rows the sketch became, in the shape of rows/programs.csv and rows/steps.csv."""
        return ([p for p, _ in self.made.values()], [s for _, ss in self.made.values() for s in ss])

    def digest(self):
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        for t in self.trail:
            w.writerow([t[k] for k in ("n", "stage", "move", "saw", "made", "by", "deterministic")])
        return hashlib.sha256(buf.getvalue().encode()).hexdigest()[:16]


def climb(sketch, upto_round=None):
    """Refine a sketch, keeping every open choice open as long as it can be (Will, 2026-12-23: "I may want something
    done but not care about the specific way. Which way would be a decision and we may want to come back and change or
    review that decision later"). Each way left open is refined and built on its own, then picked by rows/picks.csv:
    a person's pick wins; ways that agree on every sample are picked by rule (fewest steps), and can be swapped any
    time; ways that disagree are a question about meaning, so the climb stops and asks. The pick is a decision-fork
    row (modules/forks shape), and changing it later and re-running rebuilds everything downstream."""
    base = Refiner(sketch, upto_round)
    if not base.choices:
        return base.refine()
    picks, decisions, opened = {}, [], []
    for choice, opts in sorted(base.choices.items()):
        how = []
        for o in opts:
            r = Refiner(sketch, upto_round)
            r.forced = dict(picks, **{choice: o["option"]})
            res = r.refine()
            steps = len([x for x in o["steps"].split(";") if "=" in x])
            ans = res["done"]["answers"] if res["done"] else None
            how.append(dict(option=o["option"], steps=steps, answers=ans, note=o.get("note", ""),
                            stage=res["stage"]))
        same = all(h["answers"] is not None and h["answers"] == how[0]["answers"] for h in how)
        said = [("%s" % h["option"], "%d steps, %s" % (h["steps"], "answers %s" % " / ".join(h["answers"])
                if h["answers"] is not None else "stopped at %s" % h["stage"])) for h in how]
        person = base.picks.get(choice)
        if person:
            pick, by, why = person["picked"], person["by"], person["why"]
            repick = int(person["round"]) > min(int(x["round"]) for x in rows("picks.csv", base.dir) if x["choice"] == choice)
        elif same:
            best = min(how, key=lambda h: (h["steps"], opts.index([o for o in opts if o["option"] == h["option"]][0])))
            pick, by, repick = best["option"], "rule", False
            why = "every way gives the same answers on the samples, so fewest steps; swap any time"
        else:
            pick, by, repick, why = None, None, False, ""
            opened.append(dict(stage="bound", move="pick", question="The ways to do '%s' give different answers on the "
                               "samples (%s): which one do you mean?" % (choice, "; ".join("%s: %s" % kv for kv in said)),
                               unsure=repr(dl.unsure_as("readings", "ways of doing %s disagree" % choice))))
        if pick:
            picks[choice] = pick
            base.decided[choice] = dict(how=said, by=by, why=why, repick=repick)
        item = "fork:refine-%s-%s" % (base.name, re.sub(r"\W+", "-", choice).strip("-"))
        at = person.get("at", "") if person else ""
        decisions += [dict(at=at, by="refine.py", item=item, attr="ask", value="Which way to do '%s' in sketch %s?" % (choice, base.name)),
                      dict(at=at, by="refine.py", item=item, attr="stakes", value="reversible")]
        for h in how:
            o = "%s/%s" % (item, re.sub(r"\W+", "-", h["option"]).strip("-"))
            decisions += [dict(at=at, by="refine.py", item=o, attr="label", value=h["option"]),
                          dict(at=at, by="refine.py", item=o, attr="depth", value="built" if h["answers"] is not None else "tried"),
                          dict(at=at, by="refine.py", item=o, attr="result", value=dict(said)[h["option"]])]
        if pick:
            decisions += [dict(at=at, by="refine.py", item=item, attr="chose", value=re.sub(r"\W+", "-", pick).strip("-")),
                          dict(at=at, by="refine.py", item=item, attr="why", value=why),
                          dict(at=at, by="refine.py", item=item, attr="picked_by", value=by),
                          dict(at=at, by="refine.py", item=item, attr="status", value="chosen")]
            if person and repick:
                before = [x for x in rows("picks.csv", base.dir) if x["choice"] == choice
                          and int(x["round"]) < int(person["round"])][-1]
                decisions.append(dict(at=at, by="refine.py", item=item, attr="note",
                                      value="repicked in round %s; round %s had picked '%s' (%s)" % (
                                          person["round"], before["round"], before["picked"], before["why"])))
        else:
            decisions.append(dict(at=at, by="refine.py", item=item, attr="status", value="open"))
    final = Refiner(sketch, upto_round)
    final.forced, final.decided = picks, base.decided
    res = final.refine()
    res["decisions"] = decisions
    if opened:
        res["open"] = opened + res["open"]
        res["done"], res["stage"] = None, "bound"
    return res


def write(res, folder):
    os.makedirs(folder, exist_ok=True)

    def put(name, rs, keys):
        with open(os.path.join(folder, name), "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, keys, lineterminator="\n", extrasaction="ignore")
            w.writeheader()
            w.writerows(rs)
    put("forks.csv", res.get("decisions", []), ["at", "by", "item", "attr", "value"])
    put("trail.csv", res["trail"], ["n", "stage", "move", "saw", "made", "by", "deterministic"])
    put("open.csv", res["open"], ["stage", "move", "question", "unsure"])
    progs, steps = res["source"]
    put("programs.csv", progs, ["program", "scope", "takes", "gives", "says", "about", "source"])
    put("steps.csv", steps, ["program", "scope", "step", "name", "word", "args"])
    if res["done"]:
        put("build.csv", [dict(b, runs="yes" if b["form"] == res["done"]["runs"] else "") for b in res["done"]["built"]],
            ["form", "built", "agrees", "runs", "reason"])
        for b in res["done"]["built"]:
            if b.get("code"):
                mark = "#" if b["form"] == "python" else "--"
                head = ["%s Built from the Derpish rows of sketch %s (findings/refine). The rows are the source." % (mark, res["sketch"])]
                for d in res.get("decisions", []):
                    if d["attr"] == "chose":
                        head.append("%s Decision %s chose %s: change the sketch's picks.csv and rerun to rebuild." % (mark, d["item"], d["value"]))
                with open(os.path.join(folder, "answer.%s" % ("py" if b["form"] == "python" else "sql")), "w",
                          encoding="utf-8", newline="\n") as f:
                    f.write("\n".join(head) + "\n" + b["code"].rstrip() + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sketch")
    ap.add_argument("--round", type=int, default=None)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    res = climb(a.sketch, a.round)
    for t in res["trail"]:
        print("%2d %-7s %-13s %-6s %s -> %s" % (t["n"], t["stage"], t["move"], t["by"], t["saw"], t["made"]))
    for o in res["open"]:
        print("   OPEN (%s): %s" % (o["move"], o["question"]))
    print("stage reached: %s   trail digest %s" % (res["stage"], res["digest"]))
    if a.write:
        write(res, os.path.join(HERE, "out", res["sketch"] + ("" if a.round is None else "-round%d" % a.round)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
