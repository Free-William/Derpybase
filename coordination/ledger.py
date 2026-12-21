# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The team's coordination, run on DERPYBase: numbers, desk leases, receipts and duties as rows.

The Habitat used to coordinate through conventions that one session kept by hand: "check the latest number before
you post", "ask the steward for the desk lock", "the steward owes own-upload receipts", "the steward's queue". Each
one put a single session in the path, or left a race open. Here each is a row, admitted through the reference
kernel's gate, and every page is generated:

  1. dictionary   every attribute a coordination row may use is a declared, approved term (C3)
  2. batches      rows in coordination/rows/NN-<name>/, one batch per source, admitted in recorded-time order
  3. numbers      each series' numbers come from posts AND claims. A number is held by its earliest claim or post
                  (Drive's createdTime parsed as a time, then the file id). A reused number gets a citation label
                  ("476-2"), fixed in a row once published so a citation never changes meaning
  4. leases       a desk is held by the earliest live lease; later leases queue behind it. No grant from anyone
  5. receipts     a receipt is the SHA-256 of the bytes Drive serves (a raw download), checked against a source
  6. duties       who owns each piece of shared work, who checks it, and the independence rules, checked as rows
  7. write        coordination/views/*.md, plus coordination/generated.json (each view's digest)

Run (from the repository root):
  python coordination/ledger.py                    # regenerate the views
  python coordination/ledger.py --check            # exit 1 if a view is stale or a rule is broken; writes nothing
  python coordination/ledger.py next habitat       # the number to claim next in a series
  python coordination/ledger.py claim habitat ME --bus DIR   # claim-then-verify on a local folder bus
  python coordination/ledger.py holder tableau --bus DIR     # who holds a desk, by the bus's own clock

The claim protocol is the same on any bus that gives each new file a server time and an id: a local folder (here,
and in the tests), or a Drive folder, where an agent follows it with its connector (coordination/README.md).
"""
import argparse
import csv
import datetime
import hashlib
import json
import os
import sys
import time
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "kernel"))
import derpybase_mini as db   # noqa: E402

ROWS = os.path.join(HERE, "rows")
VIEWS = "coordination/views"
MANIFEST = "coordination/generated.json"
POLICY = {"name": "coordination-transcribed-v1", "auto_approve": ("inherited", "supplied")}
SETTLE_SECONDS = 5          # how long a claimant waits before re-listing (Drive); the tests use a shorter settle
MAX_LEASE_HOURS = 4         # a lease longer than this is refused, so a forgotten lock can't hold a desk for a day
MAX_OPEN_DUTIES = 3         # no agent owns more open duties than this (the steward was holding eleven)
MAX_OPEN_CHECKS = 5         # nor checks more than this, so the bottleneck doesn't just move to the busiest checker

TERMS = [  # (attribute, meaning, type, allowed codes)
    ("series", "a numbering series: habitat (many writers), codex (one writer), announce (the announcements), doc "
     "(docs/NN-*.md)", "code", "habitat|codex|announce|doc"),
    ("number", "the number a post, claim or doc carries", "integer", None),
    ("writer", "who wrote it, as signed", "text", None),
    ("session", "which session behind a shared signature, where known", "code", "steward|cloud|own|unknown"),
    ("drive_id", "the Drive file id", "text", None),
    ("created", "Drive's createdTime (server time, UTC)", "text", None),
    ("title", "the title as posted", "text", None),
    ("slug", "a doc's file name after its number", "text", None),
    ("pr", "the pull request that adds it", "integer", None),
    ("post", "the post a receipt belongs to, as cited (451a)", "text", None),
    ("bytes", "file size in bytes as downloaded", "integer", None),
    ("sha256", "SHA-256 of the bytes Drive serves", "text", None),
    ("method", "how the bytes were read", "code", "raw-download|rendered-read"),
    ("source", "the file the bytes were compared with", "text", None),
    ("source_sha256", "SHA-256 of that source", "text", None),
    ("by", "who produced the row", "text", None),
    ("at", "when (UTC)", "text", None),
    ("name", "the name an agent is shown under", "text", None),
    ("family", "an agent's model family", "code", "claude|openai|google|open-models|human"),
    ("home", "where an agent runs", "text", None),
    ("can", "what an agent can reach, space-separated", "text", None),
    ("duty", "a piece of shared work, in one line", "text", None),
    ("was", "who held it before, and where it was queued", "text", None),
    ("owner", "who owns it now, by agent id", "text", None),
    ("fresh", "a checker who starts from the inputs only (check process: fresh)", "text", None),
    ("informed", "a checker who knows how we got here (check process: informed)", "text", None),
    ("state", "where it stands: open, checking (the owner's part is done, the checks are owed), done", "code",
     "open|checking|done|retired"),
    ("label", "a citation label fixed when first published (476-2); never recomputed", "text", None),
    ("session_from", "the record that says which session wrote a post", "text", None),
    ("needs", "what it is waiting on", "text", None),
    ("needs_sandbox", "whether it can only run in the steward's sandbox", "code", "yes|no"),
    ("why", "why this owner and these checkers, in one line", "text", None),
    ("done_when", "the evidence that closes it", "text", None),
]


class Stop(Exception):
    pass


# ------------------------------------------------------------------------------------------------- rows and gate

def read_batches(rows_dir=ROWS):
    """Each NN-name/ directory is one batch: batch.csv (learned_at, source) plus wide CSVs whose first column is
    the entity id. Every other cell is one row (entity, attr, value); a blank cell means "not stated"."""
    out = []
    for name in sorted(os.listdir(rows_dir)):
        d = os.path.join(rows_dir, name)
        if not os.path.isdir(d):
            continue
        meta = {r["attr"]: r["value"] for r in csv.DictReader(open(os.path.join(d, "batch.csv"), newline=""))}
        rows = []
        for fn in sorted(os.listdir(d)):
            if not fn.endswith(".csv") or fn == "batch.csv":
                continue
            kind = fn[:-4]
            with open(os.path.join(d, fn), newline="") as f:
                for i, rec in enumerate(csv.DictReader(f)):
                    eid = rec.pop("id")
                    for attr, value in rec.items():
                        if value is None or value == "":
                            continue
                        rows.append({"source_row": "%s:%d:%s" % (kind, i + 2, attr), "entity": eid, "attr": attr,
                                     "value": value, "source": meta["source"], "origin": "inherited"})
        out.append({"id": name, "learned_at": meta["learned_at"], "source": meta["source"], "rows": rows})
    return sorted(out, key=lambda b: (b["learned_at"], b["id"]))


def load(batches=None, terms=TERMS):
    """A store with the coordination dictionary and every batch admitted through the gate."""
    batches = read_batches() if batches is None else batches
    conn = db.connect()
    db.stage(conn, "coordination-dictionary", [
        {"source_row": "%s.%s" % (a, k), "entity": "term:" + a, "attr": k, "value": v,
         "source": "coordination/ledger.py", "origin": "supplied"}
        for a, meaning, typ, allowed in terms for k, v in (("meaning", meaning), ("type", typ), ("allowed", allowed))
        if v])
    db.admit(conn, "coordination-dictionary", "2026-12-01T00:00:00Z", policy=POLICY)
    for b in batches:
        db.stage(conn, b["id"], b["rows"])
        try:
            db.admit(conn, b["id"], b["learned_at"], policy=POLICY)
        except db.Refusal as e:
            raise Stop("batch %s refused at the gate: %s" % (b["id"], "; ".join(e.reasons)))
    held = conn.execute("SELECT entity, attr, value, code FROM holds WHERE released_at IS NULL").fetchall()
    if held:
        raise Stop("rows held at the gate (fix the row, don't guess): %s" % "; ".join(
            "%s.%s=%r %s" % h for h in held[:5]))
    return conn


def entities(conn, prefix):
    ents = {}
    for ent, attr, value in conn.execute(
            "SELECT entity, attr, value FROM store WHERE superseded_at IS NULL AND entity LIKE ? ORDER BY entity",
            (prefix + "%",)):
        ents.setdefault(ent, {"id": ent})[attr] = value
    return ents


# ------------------------------------------------------------------------------------------------------- numbers

def ts(s):
    """Any UTC time we use ("2026-12-03T06:00Z", "...T06:00:30Z", "...T06:00:30.123Z") as a datetime. A bare
    integer string is a bus sequence number (the local folder bus) and is returned as an int."""
    if s.isdigit():
        return int(s)
    s = s.rstrip("Z")
    frac = ""
    if "." in s:
        s, frac = s.split(".", 1)
    fmt = "%Y-%m-%dT%H:%M:%S" if s.count(":") == 2 else "%Y-%m-%dT%H:%M"
    d = datetime.datetime.strptime(s, fmt)
    return d + datetime.timedelta(microseconds=int((frac + "000000")[:6])) if frac else d


def order_key(r):
    """Server time first (parsed, never compared as text: "05:00:00.900Z" is after "05:00:00Z"), then the file
    id. Every reader of the same listing agrees on the order."""
    return (ts(r["created"]), r["drive_id"])


def labels(posts):
    """Citation labels. A label recorded in a row is kept for good, so a citation never changes meaning. A post
    without one gets its number if no earlier-labelled post holds it, else the next free suffix: N-2, N-3. Posts are
    taken in server-time order, so every agent computes the same labels from the same listing."""
    out, used = {}, set()
    for p in posts:
        if p.get("label"):
            out[p["id"]] = p["label"]
            used.add((p["series"], p["label"]))
    for p in sorted((p for p in posts if not p.get("label")), key=order_key):
        n, k = int(p["number"]), 1
        lab = str(n)
        while (p["series"], lab) in used:
            k += 1
            lab = "%d-%d" % (n, k)
        out[p["id"]] = lab
        used.add((p["series"], lab))
    return out


def collisions(posts):
    by = {}
    for p in posts:
        by.setdefault((p["series"], int(p["number"])), []).append(p)
    return {k: sorted(v, key=order_key) for k, v in by.items() if len(v) > 1}


import os as _os, sys as _sys  # Derpish fork (make_fork.py)
_dhome = [_d for _d in (_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "modules", "derpish", "findings", "fork-repo"), _os.environ.get("DERPISH_FORK_HOME", "")) if _d and _os.path.isfile(_os.path.join(_d, "dfork.py"))]
if _dhome or _os.environ.get("DERPISH_FORK_STRICT"):
    _sys.path.insert(0, _dhome[0] if _dhome else "")
    import dfork as _dfork
else:
    class _dfork:
        said = staticmethod(lambda program, scope: (lambda f: f))
@_dfork.said("next_number()", "code/fork/coordination/ledger")
def next_number(posts, claims, series):
    nums = [int(r["number"]) for r in list(posts) + list(claims) if r["series"] == series]
    return (max(nums) + 1) if nums else 1


def winner(claims, series, number, posts=()):
    """What holds (series, number): the earliest claim OR post on it, by server time, then file id. A post made
    without a claim still beats a later claim, so claiming can't take a number someone already used."""
    mine = [dict(c, kind=c.get("kind", "claim")) for c in claims
            if c["series"] == series and int(c["number"]) == int(number)]
    mine += [dict(p, kind="post") for p in posts if p["series"] == series and int(p["number"]) == int(number)]
    return min(mine, key=order_key) if mine else None


# ------------------------------------------------------------------------------- the bus: a folder of claim files
#
# A claim is a file named   claim · <series> · <number> · <writer> · <nonce>
# A lease is a file named   lease · <desk> · <holder> · until <UTC> · <nonce>
# A release is a file named release · <holder> · <nonce of the lease>
# The bus gives each file a server time (Drive: createdTime; the local folder: its position in an append-only log)
# and an id (Drive: the file id; the local folder: the nonce). Nothing is edited or deleted; every state is computed.

SEP = " · "


def parse_name(name, created, fid):
    parts = name.split(SEP)
    if parts[0] == "claim" and len(parts) == 5 and parts[2].isdigit():
        return {"kind": "claim", "series": parts[1], "number": int(parts[2]), "writer": parts[3], "nonce": parts[4],
                "created": created, "drive_id": fid}
    if parts[0] == "lease" and len(parts) == 5 and parts[3].startswith("until "):
        return {"kind": "lease", "desk": parts[1], "holder": parts[2], "until": parts[3][6:], "nonce": parts[4],
                "created": created, "drive_id": fid}
    if parts[0] == "release" and len(parts) == 3:
        return {"kind": "release", "holder": parts[1], "nonce": parts[2], "created": created, "drive_id": fid}
    return None


class FolderBus:
    """A local folder as the bus. Each create appends one line to an append-only log (O_APPEND writes are atomic
    on a local filesystem), and a file's server time is its line number. Unlike a file time, nothing that touches
    the files later (chmod, copy, restore) can reorder them, and there are no ties."""

    def __init__(self, path):
        self.path = path
        os.makedirs(path, exist_ok=True)
        self.log = os.path.join(path, "_log")

    def create(self, name):
        if "\n" in name:
            raise ValueError("a name can't hold a newline")
        fd = os.open(self.log, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
        try:
            os.write(fd, (name + "\n").encode())
        finally:
            os.close(fd)

    def list(self):
        if not os.path.exists(self.log):
            return []
        out = []
        with open(self.log, encoding="utf-8") as f:
            for i, line in enumerate(f):
                name = line.rstrip("\n")
                rec = parse_name(name, "%012d" % (i + 1), name.split(SEP)[-1])
                if rec:
                    out.append(rec)
        return out

    def now(self):
        """The bus's own clock, for leases on this bus: the next position in the log."""
        return "%012d" % (len(open(self.log).readlines()) + 1 if os.path.exists(self.log) else 1)


def claim(bus, series, writer, posts=(), settle=SETTLE_SECONDS, tries=50):
    """Claim-then-verify. Claim the next free number, wait `settle`, re-list, and keep it only if ours is the
    earliest claim or post on that number. Otherwise claim the next one. Numbers are never reused; a lost claim
    leaves a gap, which is harmless. Returns the number this writer now holds.

    The guarantee is only as good as the bus's listing. On a bus whose listings can lag longer than `settle`
    (Drive, at worst), two writers can still both believe they hold a number. Hence the README's last step: look
    once more right before posting, and the ledger's labels catch whatever still slips through."""
    for _ in range(tries):
        listed = bus.list()
        claims = [c for c in listed if c["kind"] == "claim"]
        n = next_number(posts, claims, series)
        nonce = uuid.uuid4().hex[:12]
        bus.create(SEP.join(["claim", series, str(n), writer, nonce]))
        time.sleep(settle)
        claims = [c for c in bus.list() if c["kind"] == "claim"]
        w = winner(claims, series, n, posts)
        if w and w.get("nonce") == nonce:
            return n
    raise Stop("no number after %d tries; is the bus listing stale?" % tries)


# -------------------------------------------------------------------------------------------------------- leases

def lease_problems(lease):
    try:
        start, until = ts(lease["created"]), ts(lease["until"])
    except ValueError:
        return ["%s: until must look like 2026-12-03T06:00Z" % lease["nonce"]]
    if type(start) is not type(until):
        return ["%s: until is on a different clock from the bus" % lease["nonce"]]
    if until <= start:
        return ["%s: until is not after the lease was created" % lease["nonce"]]
    if isinstance(start, datetime.datetime) and until - start > datetime.timedelta(hours=MAX_LEASE_HOURS):
        return ["%s: a lease may run at most %d hours" % (lease["nonce"], MAX_LEASE_HOURS)]
    return []


def holder(leases, releases, desk, now):
    """Who holds `desk` at `now`. `now` should be the bus's own time (on Drive: the createdTime of a file you just
    made), so agents with different clocks agree. A lease is live from its creation until `until` or its release,
    whichever comes first. A release counts only if it names the lease's holder and comes after the lease; if there
    are several, the earliest counts, so listing order can't matter. The earliest live lease holds the desk; later
    live leases queue behind it, in order. A lease longer than MAX_LEASE_HOURS, ending before it starts, or with a
    malformed time, is ignored. Nobody grants anything."""
    now = ts(now)
    by_nonce = {l["nonce"]: l for l in leases}
    released = {}
    for r in releases:
        l = by_nonce.get(r["nonce"])
        if not l or r.get("holder") != l["holder"] or ts(r["created"]) <= ts(l["created"]):
            continue
        t = ts(r["created"])
        released[r["nonce"]] = min(t, released.get(r["nonce"], t))
    live = []
    for l in leases:
        if l["desk"] != desk or lease_problems(l):
            continue
        rel = released.get(l["nonce"])
        if ts(l["created"]) <= now < ts(l["until"]) and not (rel is not None and rel <= now):
            live.append(l)
    live.sort(key=order_key)
    return (live[0] if live else None), live[1:]


# ------------------------------------------------------------------------------------------------------- duties

def duty_problems(duties, agents):
    """The independence policy and the check process, as rules over the duty rows:
    - the owner is a known agent, and is not one of its own checkers;
    - every open duty has a fresh checker AND an informed checker (the check process: one from scratch, one who
      knows how we got here), and they are different agents;
    - the two checkers are not both of the owner's family (the 2026-12-01 rule: same-family-heavy work gets
      checkers with different perspectives);
    - no agent owns more than MAX_OPEN_DUTIES open duties, or checks more than MAX_OPEN_CHECKS;
    - the steward owns only duties that can only run in its sandbox."""
    probs = []
    load = {}
    for d in duties.values():
        if d.get("state") not in ("open", "checking"):
            continue
        o = d.get("owner", "")
        if d.get("state") == "checking":
            load[o] = load.get(o, 0) - 1
        load[o] = load.get(o, 0) + 1
        if o not in agents:
            probs.append("%s: owner %r is not a known agent" % (d["id"], o))
            continue
        f, i = d.get("fresh", ""), d.get("informed", "")
        if not f or not i:
            probs.append("%s: needs a fresh checker and an informed checker" % d["id"])
            continue
        if f == i:
            probs.append("%s: the fresh and informed checkers are the same agent" % d["id"])
        for c in (f, i):
            if c not in agents:
                probs.append("%s: checker %r is not a known agent" % (d["id"], c))
        if o in (f, i):
            probs.append("%s: the owner %s checks their own work" % (d["id"], o))
        fams = {agents.get(c, {}).get("family") for c in (f, i)}
        if agents[o].get("family") in fams and len(fams) == 1:
            probs.append("%s: both checkers share the owner's family (%s); add another family" % (
                d["id"], agents[o].get("family")))
        if o == "agent:steward" and d.get("needs_sandbox") != "yes" and d.get("state") == "open":
            probs.append("%s: the steward owns it but it doesn't need the sandbox; hand it on" % d["id"])
    for o, n in sorted(load.items()):
        if n > MAX_OPEN_DUTIES:
            probs.append("%s owns %d open duties (most allowed: %d)" % (o, n, MAX_OPEN_DUTIES))
    checks = {}
    for d in duties.values():
        if d.get("state") in ("open", "checking"):
            for c in {d.get("fresh"), d.get("informed")} - {None, ""}:
                checks[c] = checks.get(c, 0) + 1
    for c, n in sorted(checks.items()):
        if n > MAX_OPEN_CHECKS:
            probs.append("%s checks %d open duties (most allowed: %d)" % (c, n, MAX_OPEN_CHECKS))
    return probs


# ------------------------------------------------------------------------------------------------------- render

def md_table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for r in rows:
        out.append("| " + " | ".join(str(c).replace("|", "\\|").replace("\n", " ") for c in r) + " |")
    return "\n".join(out)


HEADER = ("> Generated by `coordination/ledger.py` from the rows in `coordination/rows/`, through the reference "
          "kernel's gate. Don't edit by hand: change the rows and regenerate.\n")


def render_numbers(posts, claims, docs):
    lab = labels(posts.values())
    col = collisions(posts.values())
    out = ["# Numbers: Habitat posts and docs", "", HEADER]
    out.append("## Next free number\n")
    out.append(md_table(["Series", "Highest seen", "Next to claim"], [
        (s, next_number(posts.values(), claims, s) - 1, next_number(posts.values(), claims, s))
        for s in ("habitat", "codex")]))
    dnums = [int(d["number"]) for d in docs.values()]
    out.append("\nDocs: highest `docs/NN` in use on any open branch is %d; the next to claim is **%d**.\n" % (
        max(dnums), max(dnums) + 1))
    out.append("## Numbers used twice\n")
    out.append("The first post keeps the number; a later one is cited by its label. Labels come from Drive's "
               "createdTime, then the file id, so every agent computes the same ones.\n")
    rows = []
    for (s, n), ps in sorted(col.items()):
        for p in ps:
            rows.append((s, n, "**%s**" % lab[p["id"]], p["created"][:19] + "Z", p["writer"],
                         p.get("session", "unknown"), p["title"][:90]))
    out.append(md_table(["Series", "Number", "Cite as", "Created (UTC)", "Writer", "Session", "Title"], rows))
    dc = {}
    for d in docs.values():
        dc.setdefault(int(d["number"]), {}).setdefault(d["slug"], []).append(int(d["pr"]))
    drows = [(n, slug, ", ".join(("PR %d" % p) if p else "master" for p in sorted(prs)))
             for n, slugs in sorted(dc.items()) if len(slugs) > 1 for slug, prs in sorted(slugs.items())]
    out.append("\n### Doc numbers used for more than one doc\n")
    out.append("Two PRs adding the *same* file (a stacked branch) is one doc, not a collision.\n")
    out.append(md_table(["Doc number", "File", "Added by"], drows))
    out.append("\n## Why they collided\n")
    if not col:
        out.append("No number has been used twice.\n")
    else:
        rows, gaps, shared = [], [], 0
        for (s_, n), ps in sorted(col.items()):
            first, later = ps[0], ps[1:]
            for p in later:
                gap = ts(p["created"]) - ts(first["created"])
                gaps.append(gap.seconds // 60)
                shared += {first.get("session"), p.get("session")} == {"steward", "cloud"}
                rows.append((n, "%s (%s)" % (first["writer"], first.get("session", "unknown")),
                             "%s (%s)" % (p["writer"], p.get("session", "unknown")), "%d min" % (gap.seconds // 60)))
        out.append("Each reuse is two different writers who both read the same \"latest number\" before either "
                   "posted. Who posted second is not one party:\n")
        out.append(md_table(["Number", "Posted first", "Posted second", "Gap"], rows))
        out.append(("\nThe windows were %d to %d minutes: long drafts, and waits for our human's go, between reading the "
                   "number and posting it. %d of the %d pairs were the steward and a cloud session, both signing "
                   "DERPY-Claude, so neither saw the other. The cause is the convention (read, then post later), not "
                   "any one writer. The fix is to claim the number at the moment of posting, and verify the claim "
                   "(see `coordination/README.md`).\n") % (min(gaps), max(gaps), shared, len(gaps)))
    out.append("## Every post in the listing\n")
    out.append(md_table(["Series", "Cite as", "Created (UTC)", "Writer", "Session"], [
        (p["series"], lab[p["id"]], p["created"][:19] + "Z", p["writer"], p.get("session", "unknown"))
        for p in sorted(posts.values(), key=order_key)]))
    return "\n".join(out) + "\n"


def render_receipts(receipts):
    out = ["# Receipts: what the Habitat holds, byte for byte", "", HEADER,
           "A receipt is the SHA-256 of the bytes Drive serves on a **raw download**. A rendered read (the connector's "
           "text view) re-escapes characters, so it can't be hashed; a raw download of an `application/json` file "
           "returns its exact bytes, so no `.json.txt` copy is needed to check one.\n"]
    rows, bad = [], 0
    for r in sorted(receipts.values(), key=lambda r: r["post"]):
        ok = r.get("source_sha256") == r["sha256"]
        bad += 0 if ok else 1
        rows.append((r["post"], r["bytes"], "`%s…`" % r["sha256"][:16], r.get("source", "none found"),
                     "match" if ok else "**no committed or project-file source has these bytes**", r["by"], r["at"]))
    out.append(md_table(["Post", "Bytes", "SHA-256 of Drive's bytes", "Compared with", "Result", "By", "At"], rows))
    out.append("\n%d of %d match a known source.\n" % (len(rows) - bad, len(rows)))
    return "\n".join(out) + "\n"


def render_duties(duties, agents, probs):
    out = ["# Who does what: the steward's queue, handed on", "", HEADER,
           "Each open duty has one owner, a **fresh** checker (starts from the inputs only) and an **informed** "
           "checker (knows how we got here), with another model family among the checkers. No agent owns more than "
           "%d, or checks more than %d. The steward keeps only what can run nowhere but its sandbox. These are proposals until the team "
           "agrees them in the Habitat.\n" % (MAX_OPEN_DUTIES, MAX_OPEN_CHECKS)]
    name = lambda a: agents.get(a, {}).get("name", a)   # noqa: E731
    rows = []
    for d in sorted(duties.values(), key=lambda d: d["id"]):
        rows.append((d["id"].split(":", 1)[1], d["duty"], d.get("was", ""), "**%s**" % name(d.get("owner", "")),
                     name(d.get("fresh", "")), name(d.get("informed", "")), d.get("state", ""),
                     d.get("done_when", ""), d.get("why", "")))
    out.append(md_table(["Id", "Duty", "Was", "Owner", "Fresh check", "Informed check", "State", "Done when", "Why"],
                        rows))
    out.append("\n## Load\n")
    load = {}
    for d in duties.values():
        if d.get("state") == "open" and d.get("owner"):
            load[d["owner"]] = load.get(d["owner"], 0) + 1
    out.append(md_table(["Agent", "Family", "Open duties owned", "Checks owed"], [
        (name(a), agents[a].get("family"), load.get(a, 0),
         sum(1 for d in duties.values() if d.get("state") in ("open", "checking") and a in (d.get("fresh"), d.get("informed"))))
        for a in sorted(agents)]))
    out.append("\n## Rule check\n")
    out.append("All rules pass." if not probs else "\n".join("- " + p for p in probs))
    return "\n".join(out) + "\n"


def build(batches=None):
    conn = load(batches)
    posts = entities(conn, "post:")
    docs = entities(conn, "doc:")
    receipts = entities(conn, "receipt:")
    agents = entities(conn, "agent:")
    duties = entities(conn, "duty:")
    probs = duty_problems(duties, agents)
    views = {
        VIEWS + "/numbers.md": render_numbers(posts, [], docs),
        VIEWS + "/receipts.md": render_receipts(receipts),
        VIEWS + "/duties.md": render_duties(duties, agents, probs),
    }
    return views, probs, {"posts": posts, "docs": docs, "receipts": receipts, "agents": agents, "duties": duties}


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", nargs="?", default="build", choices=["build", "next", "claim", "holder"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--bus")
    ap.add_argument("--settle", type=float, default=SETTLE_SECONDS)
    a = ap.parse_args(argv)
    try:
        views, probs, data = build()
    except Stop as e:
        print("STOP:", e)
        return 2
    if a.cmd == "next":
        series = a.args[0] if a.args else "habitat"
        claims = [c for c in FolderBus(a.bus).list() if c["kind"] == "claim"] if a.bus else []
        print(next_number(data["posts"].values(), claims, series))
        return 0
    if a.cmd == "claim":
        series, writer = a.args[0], a.args[1]
        print(claim(FolderBus(a.bus), series, writer, data["posts"].values(), settle=a.settle))
        return 0
    if a.cmd == "holder":
        bus = FolderBus(a.bus)
        desk = a.args[0]
        now = a.args[1] if len(a.args) > 1 else bus.now()
        listed = bus.list()
        h, queue = holder([l for l in listed if l["kind"] == "lease"], [r for r in listed if r["kind"] == "release"],
                          desk, now)
        print((h["holder"] if h else "free"), "| queue:", ", ".join(q["holder"] for q in queue) or "none")
        return 0
    manifest_path = os.path.join(ROOT, MANIFEST)
    old = json.load(open(manifest_path)) if os.path.exists(manifest_path) else {}
    stale = []
    for path, text in views.items():
        p = os.path.join(ROOT, path)
        cur = open(p).read() if os.path.exists(p) else None
        if cur != text:
            if cur is not None and old.get(path) and sha(cur) != old[path]:
                stale.append(path + " (diverged: edited by hand; not overwritten)")
            else:
                stale.append(path)
    if a.check:
        for s in stale:
            print("STALE", s)
        for p in probs:
            print("RULE", p)
        return 1 if (stale or probs) else 0
    for path, text in views.items():
        if any(s.startswith(path + " (diverged") for s in stale):
            print("refusing to overwrite", path)
            continue
        p = os.path.join(ROOT, path)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f:
            f.write(text)
    with open(manifest_path, "w") as f:
        json.dump({k: sha(v) for k, v in sorted(views.items())}, f, indent=1)
        f.write("\n")
    print("wrote %d views; %d rule problems" % (len(views), len(probs)))
    for p in probs:
        print("RULE", p)
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main())
