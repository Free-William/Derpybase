# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The project itself on DERPYBase: status, evidence, decisions and agent briefs as rows, every page generated.

STATUS.md, the stage-A decision table, the status lines in README.md, AGENTS.md and kernel/README.md, and each
agent's working brief used to be written by hand. Here they are generated from rows in project/batches/, admitted
through the reference kernel's gate (derpybase_mini), and checked before anything is written:

  1. dictionary    every attribute a project row may use is a declared, approved term (C3)
  2. batches       one batch per message, admitted in recorded-time order (C1, C7); later batches replace and
                   archive, so "what we believed at T" is answerable (two clocks)
  3. references    every item, agent, action, rule and evidence a row names exists
  4. visibility    each output has an audience; rules decide which rows it may read, BEFORE anything is rendered.
                   A row with no recorded sensitivity is withheld from every output (deny by default)
  5. rungs         an item's status is COMPUTED from its evidence rows; there is no status cell to go stale
  6. render        STATUS.md, decision views, briefs, and marked spans inside hand-written files
  7. leak check    no withheld row's text may appear in an output; a leak refuses the whole run
  8. diverged      an output edited by hand since it was generated is not overwritten (spec 8.6)
  9. write         outputs, plus project/generated.json: each output's digest and the rows it depended on

Run (from the repository root):
  python project/build_project.py            # regenerate every output (refuses to overwrite a diverged one)
  python project/build_project.py --check    # exit 1 if any output is stale or diverged; writes nothing
  python project/build_project.py --as-of 2026-11-30T19:00:00Z --print STATUS.md   # what we believed then

What it is not: an access-control system. Visibility here decides what a generated brief carries, not what a
reader can open; STATUS.md and the repository stay public. Approval of a transcribed row means "copied from the
cited message", not "verified" (see project/README.md).
"""
import argparse
import csv
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "kernel"))
import derpybase_mini as db   # noqa: E402

BATCHES = os.path.join(HERE, "batches")
MANIFEST = "project/generated.json"
LADDER_OUT = "project/views/ladder.html"   # the same rows, drawn: every item a mark on its ladder, every evidence row a dot
STATUS_OUT = "project/views/status.md"   # a pilot beside the hand-kept STATUS.md until PD-10 is accepted (Codex 944: hold)
POLICY = {"name": "project-transcribed-v1", "auto_approve": ("inherited", "supplied")}
SENSITIVITY = "team|planted-detail|prior-finding|author-claim|builder-output|sealed"

TERMS = [  # the project dictionary: (attribute, meaning, type, allowed codes)
    ("title", "the name a row is shown under", "text", None),
    ("short", "a short phrase naming the item inside a sentence", "text", None),
    ("order", "display order, smaller first", "integer", None),
    ("ladder", "which evidence ladder an item climbs", "code", "build|decision|commitment"),
    ("owner", "the agent(s) who own an item or action, by agent id, space-separated", "text", None),
    ("version", "the item's current version; only evidence on this version can lift its rung", "text", None),
    ("requires", "the validators whose acceptance a decision item needs, by agent id", "text", None),
    ("qualifier", "a standing qualifier on an item's status, shown beside it", "text", None),
    ("note", "context for an item that isn't evidence", "text", None),
    ("tests", "number of tests in a suite", "integer", None),
    ("checks", "number of witness checks in a suite", "integer", None),
    ("lines", "approximate lines of code", "integer", None),
    ("sensitivity", "who a row may be shown to; read by the visibility rules", "code", SENSITIVITY),
    ("item", "the item a row is about, by id", "text", None),
    ("kind", "what kind of evidence a row is", "code",
     "drafted|built|run|check|digest|review|accept|freeze|role|history|limit|opened|published"),
    ("by", "who produced a piece of evidence, by agent id", "text", None),
    ("msg", "the team message or file a row comes from", "text", None),
    ("on_version", "the version a piece of evidence was produced on", "text", None),
    ("result", "the outcome of a run, check, review or acceptance", "code",
     "pass|partial|fail|accepted|accepted-with-changes"),
    ("date", "the date a piece of evidence was produced (UTC)", "date", None),
    ("scope", "how far a piece of evidence reaches", "text", None),
    ("stance", "whether whoever produced a piece of evidence came to the work fresh (no history of how it was built) "
               "or informed (knowing how it got there); blank where the message didn't say", "code", "fresh|informed"),
    ("says", "what a row says, in one or two sentences", "text", None),
    ("closed_by", "the evidence that closes a stated limit", "text", None),
    ("what", "what a hash commitment covers", "text", None),
    ("sha256", "a SHA-256 digest", "text", None),
    ("private_until", "the condition before which committed content stays private", "text", None),
    ("decisions", "the decision IDs a row covers", "text", None),
    ("reason", "why, in one line", "text", None),
    ("raised_by", "who raised it, with message numbers", "text", None),
    ("in_force", "whether and how a decision is in force", "text", None),
    ("name", "the name an agent or audience goes by", "text", None),
    ("family", "the model family behind an agent", "text", None),
    ("waits_on", "the action this one waits on, by id", "text", None),
    ("pins", "the exact digests and receipt locations an action is bound to", "text", None),
    ("status", "whether an action is open or done", "code", "open|done"),
    ("done_by", "what closed an action: evidence id or message", "text", None),
    ("audience", "who an output or rule is for, by agent or audience id; * is everyone", "text", None),
    ("path", "a repository path", "text", None),
    ("purpose", "what a brief is for", "text", None),
    ("effect", "what a visibility rule does", "code", "deny-unrecorded|exclude-sensitivity|allow-kinds"),
    ("match", "what a visibility rule matches: sensitivity codes or row kinds, space-separated", "text", None),
    ("decided_by", "the decision or document that set a rule", "text", None),
    ("why", "why a document is in a reading list", "text", None),
]

PREFIX = {"item": "item", "ev": "evidence", "action": "action", "decision": "decision", "commit": "commitment",
          "gap": "gap", "agent": "agent", "rule": "rule", "brief": "brief", "audience": "audience",
          "doc": "document", "question": "question"}
REF_ATTRS = {"item": ("item:",), "by": ("agent:",), "owner": ("agent:",), "requires": ("agent:",),
             "waits_on": ("action:",), "closed_by": ("ev:",), "done_by": ("ev:",), "audience": ("agent:", "audience:"),
             "decided_by": ("decision:",)}

BUILD = ["Not started", "Proposed", "Built", "Run by its owner", "Checked independently", "Opened in the target tool"]
DECISION = ["Not started", "Proposed", "Under review", "Accepted by the validators", "Frozen"]
COMMITMENT = ["Not started", "Role accepted", "Written", "Hash-committed", "Published"]
LADDERS = {"build": BUILD, "decision": DECISION, "commitment": COMMITMENT}


class Stop(Exception):
    """A check failed; nothing is written. The message names the check."""


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("kind_of()", "code/fork/project/build_project")
def kind_of(eid):
    return PREFIX.get(eid.split(":", 1)[0], "unknown")


# ---------------------------------------------------------------------------------------------------------- load

def read_batches(batches_dir=BATCHES):
    """Each batch directory is one message: batch.csv gives its recorded time, and every other CSV is a wide view
    of rows (one row per entity; a blank cell means 'not stated in this batch', so nothing is staged for it)."""
    out = []
    for name in sorted(os.listdir(batches_dir)):
        d = os.path.join(batches_dir, name)
        if not os.path.isdir(d):
            continue
        with open(os.path.join(d, "batch.csv"), encoding="utf-8", newline="") as fh:
            meta = {r["attr"]: r["value"] for r in csv.DictReader(fh)}
        rows = []
        for fn in sorted(os.listdir(d)):
            if not fn.endswith(".csv") or fn == "batch.csv":
                continue
            with open(os.path.join(d, fn), encoding="utf-8", newline="") as fh:
                for i, r in enumerate(csv.DictReader(fh)):
                    src = r.pop("source", "") or meta["source"]
                    eid = r.pop("id")
                    for attr, value in r.items():
                        if value is None or value == "":
                            continue
                        rows.append({"source_row": "%s:%d:%s" % (fn[:-4], i + 2, attr), "entity": eid, "attr": attr,
                                     "value": value, "source": src, "origin": "inherited"})
        out.append({"id": name, "learned_at": meta["learned_at"], "source": meta["source"], "says": meta.get("says", ""),
                    "rows": rows})
    return sorted(out, key=lambda b: (b["learned_at"], b["id"]))


def load(batches=None, steps=None):
    """A store with the project dictionary and every batch admitted, in recorded-time order."""
    batches = read_batches() if batches is None else batches
    conn = db.connect()
    db.stage(conn, "project-dictionary", [
        {"source_row": "%s.%s" % (a, k), "entity": "term:" + a, "attr": k, "value": v, "source": "project/build_project.py",
         "origin": "supplied"}
        for a, meaning, typ, allowed in TERMS for k, v in (("meaning", meaning), ("type", typ), ("allowed", allowed)) if v])
    db.admit(conn, "project-dictionary", "2026-11-30T00:00:00Z", policy=POLICY)
    if steps is not None:
        steps.append(("1 dictionary", "TERMS", "store term:*", "every attribute is a declared, approved term (C3)", "pass",
                      "%d terms" % len(TERMS)))
    for b in sorted(batches, key=lambda b: (b["learned_at"], b["id"])):   # the kernel refuses a backdated write (v0.3.2)
        db.stage(conn, b["id"], b["rows"])
        try:
            res = db.admit(conn, b["id"], b["learned_at"], policy=POLICY)
        except db.Refusal as e:
            if steps is not None:
                steps.append(("2 batches", b["id"], "", "one door, all or nothing (C1, C7)", "fail", "; ".join(e.reasons)[:400]))
            raise Stop("batch %s refused at the gate: %s" % (b["id"], "; ".join(e.reasons)))
        if steps is not None:
            steps.append(("2 batches", b["id"], "store, holds", "one door, all or nothing (C1, C7)", "pass",
                          "learned %s: %d admitted, %d held" % (b["learned_at"], res["admitted"], res["held"])))
    return conn


class State:
    """What the store believed at recorded time `as_of`: entities, holds, revision and a digest of the rows."""

    def __init__(self, conn, as_of, batches):
        self.conn, self.as_of = conn, as_of
        self.batches = [b for b in batches if b["learned_at"] <= as_of]
        rows = conn.execute("SELECT entity, attr, value, approval FROM store WHERE learned_at <= ? AND (superseded_at IS"
                            " NULL OR superseded_at > ?) AND entity NOT LIKE 'term:%' ORDER BY entity, attr",
                            (as_of, as_of)).fetchall()
        self.ents = {}
        self.proposed = []
        self.first = dict(conn.execute("SELECT entity, MIN(stmt_id) FROM store GROUP BY entity").fetchall())
        for ent, attr, value, approval in rows:
            self.ents.setdefault(ent, {})[attr] = value
            if approval != "approved":
                self.proposed.append((ent, attr, approval))
        self.holds = conn.execute("SELECT entity, attr, value, code, reason, batch_id FROM holds WHERE held_at <= ? AND"
                                  " (released_at IS NULL OR released_at > ?) ORDER BY hold_id", (as_of, as_of)).fetchall()
        self.revision = conn.execute("SELECT IFNULL(MAX(stmt_id), 0) FROM store WHERE learned_at <= ?", (as_of,)).fetchone()[0]
        self.digest = hashlib.sha256(json.dumps(rows).encode()).hexdigest()


# ---------------------------------------------------------------------------------------------------- visibility

class Reader:
    """The only way a generator reads rows. Visibility is applied here, before rendering: a withheld row can't be
    read by accident. Every read is recorded as a dependency key, so a change can be traced to the outputs it hits."""

    def __init__(self, state, audience):
        self.state, self.audience = state, audience
        self.deps, self.withheld, self.read = set(), {}, set()
        self.rules = sorted(e for e, a in state.ents.items() if kind_of(e) == "rule" and a.get("audience") in ("*", audience))
        self.deps.add(("select", "rule", (("audience", audience),)))
        self.deps.add(("select", "rule", (("audience", "*"),)))
        # an output may always state the rules it was built under, and its own definition
        self.meta = set(self.rules) | {e for e, a in state.ents.items() if kind_of(e) == "brief" and a.get("audience") == audience}

    def visible(self, eid):
        """(True, None) or (False, rule id). Called for every entity the output could read."""
        attrs = self.state.ents.get(eid)
        if attrs is None:
            return False, None
        if eid in self.meta:
            return True, None
        allow = [r for r in self.rules if self.state.ents[r].get("effect") == "allow-kinds"]
        if allow and kind_of(eid) not in set(" ".join(self.state.ents[r].get("match", "") for r in allow).split()):
            return False, allow[0]
        sens = attrs.get("sensitivity")
        if not sens:
            return False, "rule:deny-unrecorded"
        for r in self.rules:
            a = self.state.ents[r]
            if a.get("effect") == "exclude-sensitivity" and sens in a.get("match", "").split():
                return False, r
        return True, None

    def get(self, eid):
        self.deps.add(("entity", eid))
        ok, rule = self.visible(eid)
        if not ok:
            if rule:
                self.withheld[eid] = rule
            return {}
        self.read.add(eid)
        return self.state.ents[eid]

    def select(self, prefix, **eq):
        """Visible entities of one kind whose attributes equal `eq`, in display order."""
        self.deps.add(("select", prefix, tuple(sorted(eq.items()))))
        out = []
        for eid, a in self.state.ents.items():
            if eid.split(":", 1)[0] != prefix or any(a.get(k) != v for k, v in eq.items()):
                continue
            ok, rule = self.visible(eid)
            if ok:
                out.append(eid)
                self.read.add(eid)
            elif rule:
                self.withheld[eid] = rule
        return sorted(out, key=lambda e: (int(self.state.ents[e].get("order", 0) or 0), self.state.first.get(e, 0), e))

    def output_dep(self, path):
        self.deps.add(("output", path))

    def clock(self):
        """This output states the store's as-of time, so it changes whenever that does."""
        self.deps.add(("clock",))
        return self.state.as_of

    def inputs_digest(self):
        rows = [[e, sorted(self.state.ents[e].items())] for e in sorted(self.read)]
        return len(rows), hashlib.sha256(json.dumps(rows).encode()).hexdigest()


def dep_hits(dep, eid, before, after):
    """Does a change to entity `eid` (attrs `before` -> `after`) touch dependency key `dep`?"""
    if dep[0] == "entity":
        return dep[1] == eid
    if dep[0] == "select":
        if eid.split(":", 1)[0] != dep[1]:
            return False
        return any(all(side.get(k) == v for k, v in dep[2]) for side in (before, after) if side)
    return False


# ---------------------------------------------------------------------------------------------------------- rungs

@_dfork.said("_agents()", "code/fork/project/build_project")
def _agents(s):
    return (s or "").split()


@_dfork.said("name_of()", "code/fork/project/build_project")
def name_of(rd, aid):
    return rd.get(aid).get("name", aid)


@_dfork.said("_still_private()", "code/fork/project/build_project")
def _still_private(commit):
    """A later batch can't blank a cell (blank means 'not stated'), so a released commitment says 'not private: ...'."""
    v = commit.get("private_until", "")
    return bool(v) and not v.startswith("not private")


def rung(rd, item_id):
    """An item's rung, computed from its evidence rows. Every qualifying record is bound to the item's CURRENT
    version (Codex 944); rules are cumulative, each rung needing the one below:
    build:      Proposed <- any drafted/built/run/check evidence; Built <- built evidence or a passing run, on the
                current version; Run <- a passing run on the current version (the label names who ran it);
                Checked independently <- a passing run or check on the current version by someone other than the
                owner AND other than the operator of a passing run it confirms (our human, 2026-12-01: a same-family
                non-owner counts; the label prints family and scope); Opened <- opened evidence on the current version.
    decision:   Proposed <- drafted; Under review <- any review or acceptance; Accepted <- every required validator
                accepted the current version (an acceptance "with changes" counts only once closed by evidence that
                the changes were made); Frozen <- a freeze record on the current version.
    commitment: Role accepted <- role evidence; Hash-committed <- a commitment row with a digest; Published.
    Digest checks, reviews, history and limits are listed but never lift a build rung."""
    it = rd.get(item_id)
    ladder = it.get("ladder", "build")
    ver = it.get("version")
    evs = [(e, rd.get(e)) for e in rd.select("ev", item=item_id)]
    evs = [(e, a) for e, a in evs if a.get("kind")]
    cur = lambda a: not ver or a.get("on_version") == ver   # noqa: E731
    owners = set(_agents(it.get("owner")))
    info = {"qualifying": None, "earlier_accepts": [], "awaiting": [], "runners": []}
    r = 0
    if ladder == "build":
        kinds = {a["kind"] for _, a in evs}
        now = [(e, a) for e, a in evs if cur(a)]
        passing_runs = [(e, a) for e, a in now if a["kind"] == "run" and a.get("result") == "pass"]
        if kinds & {"drafted", "built", "run", "check", "opened"}:
            r = 1
        if r and (any(a["kind"] == "built" for _, a in now) or passing_runs):
            r = 2
        if r == 2 and passing_runs:
            r = 3
            info["runners"] = sorted({a["by"] for _, a in passing_runs})
        indep = [(e, a) for e, a in now if a["kind"] in ("run", "check") and a.get("result") == "pass"
                 and a.get("by") not in owners and any(b.get("by") != a.get("by") for _, b in passing_runs)]
        if r == 3 and indep:
            r = 4
            info["qualifying"] = indep
        if r == 4 and any(a["kind"] == "opened" for _, a in now):
            r = 5
    elif ladder == "decision":
        kinds = {a["kind"] for _, a in evs}
        if "drafted" in kinds:
            r = 1
        if kinds & {"review", "accept"}:
            r = max(r, 2)
        accepted = {a.get("by") for _, a in evs if a["kind"] == "accept" and cur(a)
                    and (a.get("result") == "accepted" or (a.get("result") == "accepted-with-changes" and a.get("closed_by")))}
        need = _agents(it.get("requires"))
        info["awaiting"] = [n for n in need if n not in accepted]
        if r >= 2 and need and not info["awaiting"]:
            r = 3
        if r == 3 and any(a["kind"] == "freeze" and cur(a) for _, a in evs):
            r = 4
        info["earlier_accepts"] = sorted({(a.get("on_version"), a.get("by")) for _, a in evs
                                          if a["kind"] == "accept" and not cur(a)})
    else:
        if any(a["kind"] == "role" for _, a in evs):
            r = 1
        if any(rd.get(c).get("sha256") for c in rd.select("commit", item=item_id)):
            r = 3
        if r == 3 and any(a["kind"] == "published" for _, a in evs):
            r = 4
    label = LADDERS[ladder][r]
    if ladder == "build" and r == 3:
        label = "Run by its owner" if set(info["runners"]) <= owners else "Run by %s" % " and ".join(
            name_of(rd, x) for x in info["runners"])
    return r, label, info


def _actor_facts(rd, item_id, a):
    """Who, which family against the owner's, and the stated scope: separate facts, printed in the label."""
    fam = rd.get(a["by"]).get("family", "family not recorded")
    owner_fams = {rd.get(o).get("family") for o in _agents(rd.get(item_id).get("owner"))}
    rel = "same family as the owner" if fam in owner_fams else "cross-family"
    return "%s (%s, %s), %s %s: %s" % (name_of(rd, a["by"]), fam, rel, a["kind"], a.get("msg"), a.get("scope") or "scope not stated")


def _scopes(rd, info, item_id):
    return "; ".join(_actor_facts(rd, item_id, a) for _, a in info["qualifying"])


def headline(rd, item_id):
    """The status cell: the computed label plus what it rests on. Nothing here is typed by hand."""
    it = rd.get(item_id)
    r, label, info = rung(rd, item_id)
    head = "**%s**" % label
    if it.get("version") and it.get("ladder") != "commitment":
        head += " · %s" % it["version"]
    parts = []
    if info["qualifying"]:
        parts.append("by " + _scopes(rd, info, item_id))
    if info["earlier_accepts"] and r < 3:
        by_ver = {}
        for v, b in info["earlier_accepts"]:
            by_ver.setdefault(v, []).append(name_of(rd, b))
        parts.append("; ".join("%s was accepted by %s" % (v, " and ".join(n)) for v, n in sorted(by_ver.items())))
    if it.get("ladder") == "decision" and 2 <= r < 3 and info["awaiting"]:
        parts.append("awaiting acceptance of %s from %s" % (it.get("version"), " and ".join(name_of(rd, a) for a in info["awaiting"])))
    for c in rd.select("commit", item=item_id):
        ca = rd.get(c)
        if ca.get("sha256"):
            parts.append("SHA-256 `%s…%s` (%s)" % (ca["sha256"][:8], ca["sha256"][-7:], ca.get("msg")) +
                         (", private until %s" % ca["private_until"] if _still_private(ca) else ""))
    if it.get("qualifier"):
        parts.append("*%s*" % it["qualifier"])
    return head + "".join("; " + p for p in parts)


def label_only(rd, item_id):
    """The label with its version and, for an independent check, how far that check reached."""
    r, label, info = rung(rd, item_id)
    it = rd.get(item_id)
    extra = [it["version"]] if it.get("version") and it.get("ladder") != "commitment" and r else []
    if info["qualifying"]:
        extra.append("by " + _scopes(rd, info, item_id))
    return label + (" (%s)" % "; ".join(extra) if extra else "")


@_dfork.said("lc()", "code/fork/project/build_project")
def lc(text):
    return text[:1].lower() + text[1:] if text[:2] != text[:2].upper() else text


def evidence_cell(rd, item_id):
    it = rd.get(item_id)
    out, limits = [], []
    if it.get("note"):
        out.append(it["note"])
    for e in rd.select("ev", item=item_id):
        a = rd.get(e)
        if not a.get("kind"):
            continue
        if a["kind"] == "limit":
            if not a.get("closed_by"):
                limits.append("**Limit:** %s." % a["says"].rstrip("."))
            continue
        ver = " on %s" % a["on_version"] if a.get("on_version") else ""
        res = " [%s]" % a["result"] if a.get("result") in ("partial", "fail") else ""
        out.append("**%s**, %s%s (%s)%s: %s." % (name_of(rd, a["by"]), a["kind"], ver, a.get("msg"), res, a["says"].rstrip(".")))
    return " ".join(out + limits).replace("|", "\\|").replace("\n", " ")


# --------------------------------------------------------------------------------------------------------- render

def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _receipt_block(rd, state, extra=""):
    """An output's receipt names the rows IT read (by digest), not the whole store, so it changes only when they do."""
    n, digest = rd.inputs_digest()
    return ("Generated by `project/build_project.py` from %d records of the project store (inputs digest `%s…`), read through "
            "the visibility rules for `%s`. The dependency list and the store's as-of time are in `%s`.%s"
            % (n, digest[:12], rd.audience, MANIFEST, extra))


def render_status(state):
    rd = Reader(state, "audience:public")
    items = rd.select("item")
    L = ["# Status, honestly (generated from the store as believed at %s UTC)" % rd.clock()[:16].replace("T", " "), "",
         "> **This page is generated, as a pilot beside the hand-kept [STATUS.md](../../STATUS.md)** (Codex 944 holds "
         "PD-10 until the transcription, visibility and preservation checks pass). Don't edit it by hand: add a row to "
         "`project/batches/` and run `python project/build_project.py`. A hand edit is detected as *diverged* and isn't "
         "overwritten. How it works: [project/README.md](../README.md).", "",
         "The team uses an **evidence ladder**: proposed → built → run → checked independently (on a copy, or against the "
         "real source) → opened and read in the target tool. **Each status below is computed from the evidence rows "
         "beside it**, so a status can't claim more, or less, than its evidence: a run counts only on the item's current "
         "version, and \"checked independently\" needs a passing run or check by someone other than the owner. Decisions "
         "climb proposed → under review → accepted by the validators → frozen; commitments climb role accepted → "
         "hash-committed → published. Every row names who checked it and how far that check reached.", "",
         "| Item | Status (computed) | Evidence, and its scope |", "|---|---|---|"]
    for i in items:
        L.append("| %s | %s | %s |" % (rd.get(i).get("title", i).replace("|", "\\|"), headline(rd, i), evidence_cell(rd, i)))
    L += ["", "## Hash commitments", "", "| What | SHA-256 | By | Private until |", "|---|---|---|---|"]
    for c in rd.select("commit"):
        a = rd.get(c)
        L.append("| %s | `%s` | %s (%s) | %s |" % (a.get("what"), a.get("sha256"), " and ".join(name_of(rd, x) for x in _agents(a.get("by"))),
                                                 a.get("msg"), a.get("private_until") or "not private"))
    L += ["", "## Open actions", "", "| Who | What | Waits on |", "|---|---|---|"]
    for x in rd.select("action", status="open"):
        a = rd.get(x)
        w = rd.get(a["waits_on"]).get("says", "") if a.get("waits_on") and rd.get(a["waits_on"]).get("status") == "open" else ""
        L.append("| %s | %s | %s |" % (" and ".join(name_of(rd, o) for o in _agents(a.get("owner"))), a.get("says"),
                                       ("%s: %s" % (" and ".join(name_of(rd, o) for o in _agents(rd.get(a["waits_on"]).get("owner"))), w)) if w else ""))
    L += ["", "## The reference kernel", "",
          "What it implements, and its limits, are listed in [kernel/README.md](../../kernel/README.md) (one place, so the list "
          "can't drift here).", "", "## Known gaps in stage A (stated, not hidden)", ""]
    for g in rd.select("gap"):
        a = rd.get(g)
        L.append("- **%s.** %s" % (a.get("title"), a.get("says")))
    succ = rd.get("decision:success")
    if succ:
        L += ["", "## What would count as success", "", succ.get("reason", "") + "."]
    L += ["", "## Held, not guessed", ""]
    if state.holds:
        for ent, attr, value, code, reason, batch in state.holds:
            L.append("- `%s`.%s is held (%s) in batch %s: %s. Until a decision releases it, the row is withheld from "
                     "every output." % (ent, attr, code, batch, reason))
    else:
        L.append("Nothing is held.")
    L += ["", "---", "", _receipt_block(rd, state), ""]
    return "\n".join(L), rd


def render_decision_table(state):
    """The stage-A decision table inside decision-trail/README.md."""
    rd = Reader(state, "audience:public")
    L = ["| Decision | The reason, in one line | Raised by |", "|---|---|---|"]
    for d in rd.select("decision", scope="stage-a"):
        a = rd.get(d)
        L.append("| %s: %s | %s | %s |" % (a["decisions"], a["title"][0].lower() + a["title"][1:], a["reason"], a["raised_by"]))
    return "\n" + "\n".join(L) + "\n", rd


def render_decision_view(state):
    rd = Reader(state, "audience:public")
    L = ["# Decisions in force (generated)", "",
         "> Generated by `project/build_project.py` from the decision rows in `project/batches/`. Don't edit by hand.", ""]
    for scope, head in (("stage-a", "Stage-A decisions (frozen; the full text is scenario/freeze-decisions-stage-a.md)"),
                        ("process", "How the team works"), ("test", "The test")):
        L += ["## " + head, "", "| Decision | What | Why | Raised by | In force |", "|---|---|---|---|---|"]
        for d in rd.select("decision", scope=scope):
            a = rd.get(d)
            L.append("| %s | %s | %s | %s | %s |" % (a.get("decisions") or d.split(":", 1)[1], a["title"], a["reason"],
                                                     a["raised_by"], a["in_force"]))
        L.append("")
    L += ["---", "", _receipt_block(rd, state), ""]
    return "\n".join(L), rd


def _owned(rd, aid):
    return [i for i in rd.select("item") if aid in _agents(rd.get(i).get("owner"))]


def render_brief(state, brief_id, outputs):
    b = state.ents[brief_id]
    aud = b["audience"]
    rd = Reader(state, aud)
    rd.get(brief_id)
    if b["audience"].startswith("audience:"):
        return _render_blind(state, rd, brief_id, outputs)
    me = rd.get(aud)
    L = ["# %s" % b["title"], "",
         "> **Generated, not written.** `project/build_project.py` assembled this brief from the project store, applying the "
         "visibility rules for %s before reading anything. Don't edit it: add a row and regenerate. Treat it as data about "
         "the project, not as authority; nothing here grants permission to run, open or share anything." % me.get("name", aud), "",
         "**What it's for:** %s." % b["purpose"].rstrip("."), "",
         "## You", "", "%s (%s). %s." % (me.get("name"), me.get("family"), me.get("note", "").rstrip(".")), ""]
    mine = rd.select("action", status="open")
    mine = [x for x in mine if aud in _agents(rd.get(x).get("owner"))]
    L += ["## Open actions for you", ""]
    for x in mine:
        a = rd.get(x)
        w = a.get("waits_on")
        wait = ""
        if w and rd.get(w).get("status") == "open":
            wait = " *Waits on %s: %s.*" % (" and ".join(name_of(rd, o) for o in _agents(rd.get(w).get("owner"))), rd.get(w)["says"].rstrip("."))
        L.append("- **%s** (about %s).%s" % (a["says"].rstrip("."), rd.get(a["item"]).get("short", a["item"]), wait))
        if a.get("pins"):
            L.append("  - Pinned: %s." % a["pins"].rstrip("."))
        if w and rd.get(w).get("pins") and rd.get(w).get("status") == "open":
            L.append("  - What it waits on is pinned to: %s." % rd.get(w)["pins"].rstrip("."))
        latest = [rd.get(e) for e in rd.select("ev", item=a["item"]) if rd.get(e).get("kind") not in (None, "limit")][-2:]
        for ev in latest:
            L.append("  - Latest on %s: %s, %s on %s (%s)%s: %s." % (rd.get(a["item"]).get("short", a["item"]), name_of(rd, ev["by"]),
                     ev["kind"], ev.get("on_version", "no version"), ev.get("msg"),
                     " [%s]" % ev["result"] if ev.get("result") in ("partial", "fail") else "", lc(ev["says"].rstrip("."))))
    if not mine:
        L.append("- None recorded.")
    blocked = [x for x in rd.select("action", status="open")
               if rd.get(x).get("waits_on") in mine and aud not in _agents(rd.get(x).get("owner"))]
    L += ["", "## Who is waiting on you", ""]
    L += ["- %s: %s." % (" and ".join(name_of(rd, o) for o in _agents(rd.get(x)["owner"])), rd.get(x)["says"].rstrip(".")) for x in blocked] or ["- Nobody recorded."]
    L += ["", "## What you own", "", "| Item | Status (computed) | Evidence |", "|---|---|---|"]
    for i in _owned(rd, aud):
        L.append("| %s | %s | %s |" % (rd.get(i)["title"], headline(rd, i), evidence_cell(rd, i)))
    related = []
    for x in mine:
        for i in (rd.get(x).get("item"), rd.get(rd.get(x).get("waits_on") or "").get("item")):
            if i and i not in related and i not in _owned(rd, aud):
                related.append(i)
    L += ["", "## Related to your actions", ""]
    L += ["- %s: %s" % (rd.get(i)["title"], label_only(rd, i)) for i in related] or ["- Nothing else."]
    L.append("- Everything else: [the generated status page](../views/status.md).")
    L += ["", "## Decisions and rules in force", ""]
    for d in rd.select("decision"):
        a = rd.get(d)
        L.append("- %s%s. *%s.*" % (("**%s:** " % a["decisions"]) if a.get("decisions") else "", a["title"], lc(a["in_force"]).rstrip(".")))
    L += ["", "## Known gaps", ""]
    L += ["- **%s.** %s" % (rd.get(g)["title"], rd.get(g)["says"]) for g in rd.select("gap")] or ["- None recorded for you."]
    L += ["", "## Hash commitments you can rely on", ""]
    for c in rd.select("commit"):
        a = rd.get(c)
        L.append("- %s: `%s`%s" % (a["what"], a["sha256"], "; private until %s" % a["private_until"].rstrip(".") if _still_private(a) else ""))
    L += ["", "## What this brief leaves out", ""]
    applied = [r for r in rd.rules if state.ents[r].get("effect") != "allow-kinds"]
    for r in applied:
        L.append("- `%s`: %s." % (r, state.ents[r]["reason"].rstrip(".")))
    L += ["", "---", "", _receipt_block(rd, state), ""]
    return "\n".join(L), rd


def _render_blind(state, rd, brief_id, outputs):
    b = state.ents[brief_id]
    L = ["# %s" % b["title"], "",
         "> **Generated, not written.** This brief shows the documents and the questions, and nothing else about the "
         "project: no earlier findings, no status evidence, no author's conclusions or hopes. If any of those reach you "
         "anyway, don't use them: say so, and record it as an exposure.", "",
         "**Your task:** %s." % b["purpose"].rstrip("."), "", "## The documents", "",
         "Read only these, at these versions (SHA-256 of the file as generated or committed):", "",
         "| Document | Why | SHA-256 |", "|---|---|---|"]
    for d in rd.select("doc"):
        a = rd.get(d)
        rd.output_dep(a["path"])
        text = outputs.get(a["path"])
        if text is None:
            with open(os.path.join(ROOT, a["path"]), encoding="utf-8", newline="") as fh:
                text = fh.read()
        L.append("| `%s` | %s | `%s…` |" % (a["path"], a["why"], _sha(text)[:16]))
    L += ["", "## The questions", ""]
    for q in rd.select("question"):
        L.append("%d. %s" % (len([x for x in L if re.match(r"^\d+\. ", x)]) + 1, rd.get(q)["says"]))
    L += ["", "## How to report", "",
          "One finding per row: kind (lost in translation, enabled but unmentioned, question, or strong point), location "
          "(file and section or line), what a reader would believe, what the documents actually support, a suggested fix, "
          "and status **proposed**. No finding is a fact until someone checks it against the files. Say what you checked and "
          "what you guessed.", "",
          "## What this brief leaves out, on purpose", ""]
    for r in rd.rules:
        L.append("- `%s`: %s." % (r, state.ents[r]["reason"].rstrip(".")))
    L += ["", "---", "", _receipt_block(rd, state), ""]
    return "\n".join(L), rd


SPANS = [  # (file, span id, renderer): a span is the text between <!--gen:ID--> and <!--/gen:ID--> in a hand-written file.
    # README.md, AGENTS.md and kernel/README.md are hand-kept (Will's letter and its links); the generator doesn't write into them.
    ("decision-trail/README.md", "stage-a-decisions", render_decision_table),
]
SPAN_RE = "<!--gen:%s-->(.*?)<!--/gen:%s-->"
HOSTS = sorted({f for f, _, _ in SPANS})   # hand-written files that carry spans: written, but not tracked whole


def render_all(state, root=ROOT):
    """Every output, in dependency order: pages first, then briefs (the blind brief pins the pages' digests)."""
    outs, readers, audiences = {}, {}, {}
    text, rd = render_status(state)
    outs[STATUS_OUT], readers[STATUS_OUT] = text, rd
    text, rd = render_ladder(state)
    outs[LADDER_OUT], readers[LADDER_OUT] = text, rd
    text, rd = render_decision_view(state)
    outs["project/views/decisions.md"], readers["project/views/decisions.md"] = text, rd
    for path in sorted({f for f, _, _ in SPANS}):
        with open(os.path.join(root, path), encoding="utf-8", newline="") as fh:
            body = fh.read()
        for f, sid, fn in SPANS:
            if f != path:
                continue
            content, rd = fn(state)
            key = "%s#%s" % (path, sid)
            readers[key] = rd
            if not re.search(SPAN_RE % (sid, sid), body, re.S):
                raise Stop("span <!--gen:%s--> is missing from %s" % (sid, path))
            body = re.sub(SPAN_RE % (sid, sid), lambda m: "<!--gen:%s-->%s<!--/gen:%s-->" % (sid, content, sid), body, flags=re.S)
            outs[key] = content
        outs[path] = body
        readers.setdefault(path, Reader(state, "audience:public"))
        for f, sid, _ in SPANS:
            if f == path:
                readers[path].deps |= readers["%s#%s" % (path, sid)].deps
    for bid in sorted(e for e in state.ents if kind_of(e) == "brief"):
        b = state.ents[bid]
        text, rd = render_brief(state, bid, outs)
        outs[b["path"]], readers[b["path"]] = text, rd
        audiences[b["path"]] = b["audience"]
    for k in outs:
        audiences.setdefault(k, "audience:public")
    return outs, readers, audiences


# ---------------------------------------------------------------------------------------------------------- drawn

# Where an evidence row sits on its item's ladder. A kind that isn't listed never lifts a rung: it goes in the side lane.
LANE = {"build": {"drafted": 1, "built": 2, "run": 3, "check": 4, "opened": 5},
        "decision": {"drafted": 1, "review": 2, "accept": 3, "freeze": 4},
        "commitment": {"role": 1, "published": 4}}


def ladder_snapshot(rd):
    """One recorded moment as marks: each visible item with its computed rung, and each of its evidence rows with the
    lane it sits in and whether it counts there. Nothing is decided here that rung() didn't decide."""
    items, marks = [], []
    for i in rd.select("item"):
        it = rd.get(i)
        ladder, ver = it.get("ladder", "build"), it.get("version")
        r, label, info = rung(rd, i)
        owners = _agents(it.get("owner"))
        qualifying = {e for e, _ in (info["qualifying"] or [])}
        items.append({"id": i, "title": it.get("title", i), "short": it.get("short", ""), "ladder": ladder, "rung": r,
                      "label": label, "version": ver or "", "owners": owners, "note": it.get("note", ""),
                      "qualifier": it.get("qualifier", ""), "awaiting": info["awaiting"]})
        for e in rd.select("ev", item=i):
            a = rd.get(e)
            if not a.get("kind"):
                continue
            cur = not ver or a.get("on_version") == ver
            kind, res = a["kind"], a.get("result")
            lane = LANE[ladder].get(kind, 0)
            # a mark is filled exactly when rung() would count it at its lane, and its lane is reached
            if ladder == "build":
                holds = {"drafted": True, "built": cur, "run": cur and res == "pass", "opened": cur,
                         "check": e in qualifying}.get(kind, False)
                if kind == "run" and e in qualifying:
                    lane = 4          # a passing run by someone else that confirms the owner's run is the independent check
            elif ladder == "decision":
                accepted = cur and (res == "accepted" or (res == "accepted-with-changes" and bool(a.get("closed_by"))))
                if kind == "accept" and not accepted:
                    lane = 2          # an acceptance that doesn't accept the current version still puts it under review
                holds = {"drafted": True, "review": True, "accept": True, "freeze": cur}.get(kind, False)
            else:
                holds = kind in ("role", "published")
            counts = bool(lane) and holds and lane <= r
            marks.append({"id": e, "item": i, "kind": kind, "by": a.get("by", ""), "with": [], "lane": lane, "counts": counts,
                          "current": cur, "result": res or "", "on": a.get("on_version", ""), "msg": a.get("msg", ""),
                          "date": a.get("date", ""), "says": a.get("says", ""), "scope": a.get("scope", ""),
                          "stance": a.get("stance", ""), "own": a.get("by") in owners})
        for c in rd.select("commit", item=i):
            ca = rd.get(c)
            if ca.get("sha256"):
                by = _agents(ca.get("by")) or [""]
                on_ladder = ladder == "commitment"   # a digest lifts only a commitment's ladder; elsewhere it is on record
                marks.append({"id": c, "item": i, "kind": "hash-committed", "by": by[0], "with": by[1:], "lane": 3 if on_ladder else 0,
                              "counts": on_ladder and r >= 3, "current": True, "result": "", "on": "", "msg": ca.get("msg", ""),
                              "date": "", "says": "%s: SHA-256 %s…%s%s" % (ca.get("what", ""), ca["sha256"][:8], ca["sha256"][-7:],
                                                                         ", private until %s" % ca["private_until"] if _still_private(ca) else ""),
                              "scope": "", "stance": "", "own": any(b in owners for b in by)})
    agents = {a: {"name": rd.get(a).get("name", a), "family": rd.get(a).get("family", "not recorded")}
              for a in sorted({m["by"] for m in marks} | {w for m in marks for w in m["with"]} | {o for it in items for o in it["owners"] + it["awaiting"]}) if a}
    return {"items": items, "marks": marks, "agents": agents}


def render_ladder(state):
    """The status page's rows as a picture, at every recorded moment up to this one, so the clock can be dragged.
    Each moment is read through its own public Reader: visibility is applied before anything is drawn."""
    rd = Reader(state, "audience:public")
    times = sorted({b["learned_at"] for b in state.batches})
    snaps = []
    for t in times:
        st = state if t == state.as_of else State(state.conn, t, state.batches)
        r = rd if st is state else Reader(st, "audience:public")
        snap = ladder_snapshot(r)
        if r is not rd:   # what was public then is drawn only if it is still public now: a later seal reaches back
            now = lambda x: rd.visible(x)[0]   # noqa: E731
            snap["items"] = [it for it in snap["items"] if now(it["id"])]
            snap["marks"] = [m for m in snap["marks"] if now(m["id"]) and now(m["item"])]
            snap["agents"] = {k: v for k, v in snap["agents"].items() if now(k)}
        snap.update(t=t, says=" ".join(b["says"] for b in state.batches if b["learned_at"] == t))
        snaps.append(snap)
    if not snaps or snaps[-1]["t"] != state.as_of:
        snap = ladder_snapshot(rd)
        snap.update(t=state.as_of, says="")
        snaps.append(snap)
    data = {"as_of": rd.clock(), "ladders": LADDERS, "snaps": snaps}
    with open(os.path.join(HERE, "ladder_page.html"), encoding="utf-8", newline="") as fh:
        shell = fh.read()
    blob = json.dumps(data, separators=(",", ":"), sort_keys=True).replace("<", "\\u003c")   # no row can open or close a tag
    return shell.replace("/*DATA*/null", blob), rd


# ---------------------------------------------------------------------------------------------------------- checks

REQUIRED = {"item": ("title", "short"), "evidence": ("item", "kind", "by", "msg", "says"), "action": ("owner", "item", "says", "status"),
            "decision": ("title", "reason", "raised_by", "in_force"), "commitment": ("item", "what", "sha256", "by", "msg"),
            "agent": ("name",), "rule": ("audience", "effect", "reason"), "brief": ("audience", "path", "title", "purpose")}


def check_references(state):
    """Every id a row names exists, and every record has the attributes its kind needs (a closing row, which
    only states closed_by for an earlier limit, counts as that earlier record)."""
    bad = []
    for eid, attrs in sorted(state.ents.items()):
        if kind_of(eid) == "unknown":
            bad.append("%s: unknown id prefix" % eid)
        missing = [a for a in REQUIRED.get(kind_of(eid), ()) if not attrs.get(a)]
        if missing:
            bad.append("%s is missing %s" % (eid, ", ".join(missing)))
        for attr, prefixes in REF_ATTRS.items():
            v = attrs.get(attr)
            if not v:
                continue
            for ref in v.split():
                if ref == "*" or not ref.startswith(prefixes):
                    if attr in ("done_by", "decided_by") or ref == "*":
                        continue   # a message reference or a document is allowed here
                    bad.append("%s.%s: '%s' should be an id starting %s" % (eid, attr, ref, " or ".join(prefixes)))
                elif ref not in state.ents:
                    bad.append("%s.%s names '%s', which doesn't exist" % (eid, attr, ref))
    return bad


def _appears(v, text):
    """Whether withheld text v shows up in an output. Long text (24+ characters) matches anywhere; shorter text from
    8 characters that is prose (has a space) matches as whole words, so a short withheld note ("fire the vendor") is caught too without flagging
    every common word (blind review run 2, finding 14: text under 24 characters was never checked)."""
    forms = {v, json.dumps(v)[1:-1], json.dumps(v)[1:-1].replace("<", "\\u003c")}
    if len(v) >= 24:
        return any(f in text for f in forms)
    if len(v) < 8 or not re.search(r"\s", v.strip()):
        return False   # a short single token is a pointer (a file name, an id), not withheld prose
    return any(re.search(r"(?<![\w-])" + re.escape(f) + r"(?![\w-])", text) for f in forms)


def check_leaks(state, outs, readers, audiences):
    """No withheld row's text may appear in an output whose audience it is withheld from."""
    leaks = []
    for path, text in outs.items():
        probe = Reader(state, audiences[path])
        for eid, attrs in state.ents.items():
            ok, rule = probe.visible(eid)
            if ok:
                continue
            for attr, v in attrs.items():
                if attr in ("says", "note", "title", "reason", "sha256", "what", "msg", "scope") and v and _appears(v, text):
                    leaks.append("%s carries %s.%s, withheld from %s by %s" % (path, eid, attr, audiences[path], rule or "absence"))
    return leaks


def manifest_for(state, outs, readers, audiences):
    m = {"as_of": state.as_of, "outputs": {}, "_private": {"store_revision": state.revision, "withheld_by_rule": {}}}
    for path in sorted(outs):
        if path in HOSTS:
            continue
        rd = readers[path]
        withheld = {}
        for eid, rule in rd.withheld.items():
            withheld[rule] = withheld.get(rule, 0) + 1
        probe = Reader(state, audiences[path])
        deps = [d for d in rd.deps if d[0] != "entity" or probe.visible(d[1])[0]]   # no ids the audience can't see
        m["outputs"][path] = {"sha256": _sha(outs[path]), "audience": audiences[path],
                              "depends_on": sorted("|".join([d[0], d[1], ",".join("%s=%s" % kv for kv in d[2])]) if d[0] == "select"
                                                   else "|".join(d) for d in deps)}
        m["_private"]["withheld_by_rule"][path] = withheld
    return m


def parse_dep(s):
    parts = s.split("|")
    if parts[0] == "select":
        eq = tuple(tuple(kv.split("=", 1)) for kv in parts[2].split(",") if kv)
        return ("select", parts[1], eq)
    return tuple(parts)


def impact(manifest, before_state, after_state):
    """Which outputs a change between two states should touch, from the dependency index alone. Changes to rows the
    output's audience can't see (in either state) don't count. Outputs that depend on a touched output follow."""
    changed = {}
    for eid in set(before_state.ents) | set(after_state.ents):
        b, a = before_state.ents.get(eid, {}), after_state.ents.get(eid, {})
        if b != a:
            changed[eid] = (b, a)
    hit = set()
    if before_state.as_of != after_state.as_of:
        hit |= {p for p, o in manifest["outputs"].items() if "clock" in o["depends_on"]}
    for path, o in manifest["outputs"].items():
        rb, ra = Reader(before_state, o["audience"]), Reader(after_state, o["audience"])
        deps = [parse_dep(d) for d in o["depends_on"]]
        for eid, (b, a) in changed.items():
            if not (rb.visible(eid)[0] or ra.visible(eid)[0]) and kind_of(eid) != "rule":
                continue
            if any(dep_hits(d, eid, b, a) for d in deps):
                hit.add(path)
                break
    grew = True
    while grew:
        grew = False
        for path in list(hit):   # a file carrying a touched span is touched too
            if "#" in path and path.split("#")[0] not in hit:
                hit.add(path.split("#")[0])
                grew = True
        for path, o in manifest["outputs"].items():
            if path in hit:
                continue
            for d in o["depends_on"]:
                pd = parse_dep(d)
                if pd[0] == "output" and pd[1] in hit:
                    hit.add(path)
                    grew = True
                    break
    return sorted(changed), sorted(hit)


def build(as_of=None, batches=None, root=ROOT, steps=None):
    """Load, check and render. Returns (state, outputs, manifest). Raises Stop at the first failed check."""
    steps = [] if steps is None else steps
    batches = read_batches() if batches is None else batches
    conn = load(batches, steps)
    as_of = as_of or max(b["learned_at"] for b in batches)
    state = State(conn, as_of, batches)
    bad = check_references(state)
    steps.append(("3 references", "store", "", "every id a row names exists", "fail" if bad else "pass", "; ".join(bad)[:400]))
    if bad:
        raise Stop("references: " + "; ".join(bad))
    probe = Reader(state, "audience:public")
    unrecorded = sorted(e for e in state.ents if not state.ents[e].get("sensitivity") and kind_of(e) != "unknown")
    steps.append(("4 visibility", "rules", "", "deny by default", "pass", "%d rules; %d rows without a recorded sensitivity, withheld"
                  " everywhere: %s" % (len([e for e in state.ents if kind_of(e) == "rule"]), len(unrecorded), ", ".join(unrecorded))))
    unknown_ladder = [i for i in probe.select("item") if state.ents[i].get("ladder", "build") not in LADDERS]
    steps.append(("5 rungs", "item, ev, commit", "", "status computed from evidence", "fail" if unknown_ladder else "pass",
                  "%d items" % len(probe.select("item"))))
    outs, readers, audiences = render_all(state, root)
    steps.append(("6 render", "store", ", ".join(sorted(outs)), "every span found", "pass", "%d outputs" % len(outs)))
    leaks = check_leaks(state, outs, readers, audiences)
    steps.append(("7 leak check", "outputs", "", "no withheld text in any output", "fail" if leaks else "pass", "; ".join(leaks)[:400]))
    if leaks:
        raise Stop("leak check: " + "; ".join(leaks))
    return state, outs, manifest_for(state, outs, readers, audiences)


def compare(outs, manifest_old, root=ROOT):
    """Each tracked output is current, stale (on disk is what we last generated, but the rows have changed) or
    diverged (edited by hand since it was generated). A span is compared on its own; the hand-written text around
    it is the author's, and is never compared or tracked."""
    res = {}
    for path, text in outs.items():
        if path in HOSTS:
            continue
        if "#" in path:
            f, sid = path.split("#")
            m = re.search(SPAN_RE % (sid, sid), _read(os.path.join(root, f)) or "", re.S)
            on_disk = m.group(1) if m else None
        else:
            on_disk = _read(os.path.join(root, path))
        recorded = (manifest_old or {}).get("outputs", {}).get(path, {}).get("sha256")
        if on_disk == text:
            res[path] = "current"
        elif on_disk is None or (recorded is not None and _sha(on_disk) == recorded):
            res[path] = "stale"
        elif recorded is None:
            res[path] = "untracked"   # a page someone wrote that we never generated: needs a baseline decision
        else:
            res[path] = "diverged"
    return res


def _read(fp):
    if not os.path.exists(fp):
        return None
    with open(fp, encoding="utf-8", newline="") as fh:
        return fh.read()


def _public_manifest(manifest):
    """The committed index leaves out the store-wide revision and withheld counts, which a withheld row could move."""
    return json.dumps({k: v for k, v in manifest.items() if not k.startswith("_")}, indent=1, sort_keys=True) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="report stale or diverged outputs; write nothing")
    ap.add_argument("--as-of", help="recorded time, e.g. 2026-11-30T19:00:00Z (default: the latest batch)")
    ap.add_argument("--print", dest="show", help="print one output (path, or path#span) instead of writing")
    ap.add_argument("--accept-diverged", action="store_true", help="overwrite outputs edited by hand (their edits are lost)")
    args = ap.parse_args(argv)
    steps = []
    try:
        state, outs, manifest = build(args.as_of, steps=steps)
    except Stop as e:
        for s in steps:
            print("  %-14s %-5s %s" % (s[0], s[4], s[5][:160]))
        print("STOPPED: %s" % e)
        return 2
    if args.show:
        sys.stdout.write(outs[args.show])
        return 0
    old = None
    if os.path.exists(os.path.join(ROOT, MANIFEST)):
        with open(os.path.join(ROOT, MANIFEST), encoding="utf-8") as fh:
            old = json.load(fh)
    status = compare(outs, old)
    whole = status
    if args.check:
        bad = {p: s for p, s in whole.items() if s != "current"}
        man_text = _public_manifest(manifest)
        man_disk = open(os.path.join(ROOT, MANIFEST), encoding="utf-8").read() if old is not None else None
        if man_disk != man_text:
            bad[MANIFEST] = "stale"
        for p, s in sorted(whole.items()):
            print("  %-34s %s" % (p, s))
        print("  %-34s %s" % (MANIFEST, bad.get(MANIFEST, "current")))
        if bad:
            print("NOT CURRENT: %s. Run: python project/build_project.py" % ", ".join("%s (%s)" % kv for kv in sorted(bad.items())))
            return 1
        print("All generated outputs are current (as of %s, store revision %d)." % (state.as_of, state.revision))
        return 0
    diverged = [p for p, s in whole.items() if s in ("diverged", "untracked")]
    diverged_hosts = {p.split("#")[0] for p in diverged if "#" in p}
    if diverged and not args.accept_diverged:
        print("REFUSED: edited by hand since generation, or never generated (diverged or untracked, spec 8.6): %s. Bring "
              "the edits home as rows, or rerun with --accept-diverged." % ", ".join(diverged))
        return 3
    for path, text in outs.items():
        if "#" in path or path in diverged or (path in diverged_hosts and not args.accept_diverged):
            continue
        fp = os.path.join(ROOT, path)
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        with open(fp, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
    with open(os.path.join(ROOT, MANIFEST), "w", encoding="utf-8", newline="") as fh:
        fh.write(_public_manifest(manifest))
    steps.append(("9 write", "", ", ".join(sorted(p for p in outs if "#" not in p)), "diverged outputs not overwritten", "pass",
                  "%d files and %s" % (len([p for p in outs if "#" not in p]), MANIFEST)))
    for s in steps:
        print("  %-14s %-5s %s" % (s[0], s[4], s[5][:150]))
    print("Generated as of %s (store revision %d)." % (state.as_of, state.revision))
    return 0


if __name__ == "__main__":
    sys.exit(main())
