# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Switchboard: the team's messages, work, claims and heartbeats as rows, shared between boxes as signed batches.

Every writer (a member of the team, on whichever box it runs) appends batch files to one shared folder, the bus.
It never edits or deletes one. Each box folds the whole bus, in the order the files themselves carry, through the reference
kernel's gate into its own DERPYBase store. Two boxes that see the same bus get the same store, to the byte:
`fold` prints the digest that proves it. That's how the stores merge: by swapping rows, never by syncing a file.

A batch file is named  <writer>.<seq, 6 digits>.<first 12 hex of its own SHA-256>.csv
and holds CSV rows  entity,attr,value,origin, led by five '#batch' rows: writer, seq, prev (the SHA-256 of the
same writer's previous file, or 'genesis'), seen (its place in line: one more than the highest place of any file
its writer could see, a Lamport clock) and written_at (the writer's own clock). So:
  - no two writers can ever want the same name: each writer numbers its own files (no claims, no collisions);
  - an edited file no longer matches its name, and is refused;
  - a missing file is a gap in its writer's chain: later files wait for it, then go in, in order;
  - two different files with one writer and number are a fork: the first in line stands, the other is refused.

The files decide the order, not the folder: by place in line, then (only between files written without seeing
each other) by written_at, writer and number. So the Google Drive app's synced folder, rclone, the Drive
connector's listing and a local folder all fold the same. Each batch is one recorded moment in the store. A claim
settles once every box active when it was made has written a file placed after it (claim_state).

Gates, in order, on every batch: the file's own checks above; the writer must be a member with writer = yes
(declared by an earlier batch; files from anyone else wait); scope (you write your own messages and beat, you
claim and check only for yourself, only the owner reports a result, and only the owner, our human, or anyone once
the owner's beat is stale releases a claim; you speak for, and add to, only the communities you belong to); then
your permanent store's size (a memory that would overflow it is held); then the row-app engine's transition gate on rules.csv (so a second
claim on a claimed item is held, not lost); then the kernel's own gate. Every hold says why, and stays visible.

Run `python switchboard.py --help`. Standard library only, Python 3.9 or later.
"""
import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import os
import re
import sqlite3
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "kernel"))
sys.path.insert(0, os.path.join(ROOT, "apps", "rowapp"))
import derpybase_mini as k  # noqa: E402
import rowapp as ra  # noqa: E402

PACK = os.path.join(HERE, "pack")
NAME_RE = re.compile(r"^([a-z0-9][a-z0-9-]{0,39})\.(\d{6})\.([0-9a-f]{12})\.csv$")
WRITER_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")
META = ("writer", "seq", "prev", "seen", "written_at")
SEEN_RE = re.compile(rb"\n#batch,seen,(\d+),")
POLICY = {"name": "switchboard-v1", "auto_approve": ("observed", "supplied")}
csv.field_size_limit(2 ** 31 - 1)   # a memory can be as large as its writer's store (100 MB after a year)
PLAY_FLOOR = 0.10   # the least share of time free for play, for every member; settings can raise it, never lower it
BATCH_MAX = 1024 * 1024   # bytes of messages, work and notes in one batch; memories count against the store


def sha(b):
    return hashlib.sha256(b).hexdigest()


def utc(t=None):
    """One shape for every time: YYYY-MM-DDTHH:MM:SSZ."""
    t = t if t is not None else time.time()
    return dt.datetime.fromtimestamp(int(t), dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_time(s):
    """ISO time with Z, an offset or fractions (Drive's createdTime, rclone's btime) -> epoch seconds."""
    s = s.strip().replace("Z", "+00:00")
    m = re.match(r"^(.*T\d\d:\d\d(?::\d\d)?)(\.\d+)?([+-]\d\d:\d\d)?$", s)
    if not m:
        raise ValueError("not a time: %r" % s)
    base = dt.datetime.fromisoformat(m.group(1) + (m.group(3) or "+00:00"))
    return base.timestamp() + float(m.group(2) or 0)


# ---------------------------------------------------------------- batch files
def encode(writer, seq, prev, written_at, rows, seen=1):
    """rows: (entity, attr, value, origin). seen: the file's place in line, one more than the highest place of any
    file its writer could see when writing it (a Lamport clock). Returns (file name, bytes)."""
    if not WRITER_RE.fullmatch(writer):
        raise ValueError("a writer id is lowercase letters, digits and dashes: %r" % writer)
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(("entity", "attr", "value", "origin"))
    for a, v in zip(META, (writer, "%d" % seq, prev, "%d" % seen, written_at)):
        w.writerow(("#batch", a, v, "supplied"))
    for r in rows:
        w.writerow(r)
    data = buf.getvalue().encode("utf-8")
    return "%s.%06d.%s.csv" % (writer, seq, sha(data)[:12]), data


def decode(name, data):
    """-> (meta, rows) or raises ValueError naming the problem."""
    m = NAME_RE.fullmatch(name)
    if not m:
        raise ValueError("the name isn't writer.seq.hash.csv")
    if sha(data)[:12] != m.group(3):
        raise ValueError("the file doesn't match the hash in its name: it was changed after it was written")
    try:
        rows = list(csv.DictReader(io.StringIO(data.decode("utf-8"))))
    except (UnicodeDecodeError, csv.Error) as e:
        raise ValueError("not readable as UTF-8 CSV (%s)" % e)
    if not rows or set(rows[0]) != {"entity", "attr", "value", "origin"}:
        raise ValueError("the header must be entity,attr,value,origin")
    for i, r in enumerate(rows):
        if None in r or any(v is None for v in r.values()):
            raise ValueError("row %d doesn't have exactly four cells" % (i + 2))
    meta = {r["attr"]: r["value"] for r in rows if r["entity"] == "#batch"}
    body = [r for r in rows if r["entity"] != "#batch"]
    if set(meta) != set(META) or meta["writer"] != m.group(1) or meta["seq"] != str(int(m.group(2))):
        raise ValueError("its #batch rows don't match its name")
    if not re.fullmatch(r"[1-9]\d{0,15}", meta["seen"]):
        raise ValueError("its place in line (#batch seen) isn't a whole number")
    if not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", meta["written_at"]):
        raise ValueError("its written_at isn't a YYYY-MM-DDTHH:MM:SSZ time")
    if not body:
        raise ValueError("it has no rows")
    talk = sum(len(r["value"].encode("utf-8")) for r in body if not r["entity"].startswith("mem:"))
    if talk > BATCH_MAX:
        raise ValueError("its rows other than memories hold %d bytes; a batch may hold %d (memories count "
                         "against their writer's store instead)" % (talk, BATCH_MAX))
    return meta, body


def seen_of(data):
    """A file's place in line, read straight from its bytes (0 if it has none)."""
    m = SEEN_RE.search(data or b"")
    return int(m.group(1)) if m else 0


# ---------------------------------------------------------------- buses
class FolderBus:
    """A folder: a local one, or one the Google Drive app (or OneDrive, Dropbox, Syncthing) keeps in step across
    boxes. Order never comes from the folder: each file carries its own place in line, so every copy of the folder
    folds the same way. A file is written under a hidden temporary name and renamed into place, so a reader never
    sees half of one."""

    SKIP = re.compile(r"^(\.|~|desktop\.ini$|Icon\r?$)", re.I)

    def __init__(self, path, clock=None, history=None, cache=None, checkpoint=None):
        """history: the folder older files were moved to (read only when a fold has to start from the beginning).
        cache: a local folder that keeps a copy of every file once read whole, so a synced drive is read once per
        file, not once per fold (a file never changes: its name carries its hash). checkpoint: a local folder
        where fold_bus keeps the folded store up to a settled point, so the next fold starts from there."""
        self.path = path
        self.clock = clock or time.time
        self.history, self.cache, self.checkpoint = history, cache, checkpoint
        self._mem = {}
        os.makedirs(path, exist_ok=True)

    def write(self, name, data):
        final = os.path.join(self.path, name)
        if os.path.exists(final):
            raise FileExistsError(final)   # never overwrite
        tmp = os.path.join(self.path, ".tmp-%d-%s" % (os.getpid(), name))
        with open(tmp, "wb") as f:
            f.write(data)
        t = self.clock()
        os.utime(tmp, (t, t))
        os.replace(tmp, final)
        return name

    def _read(self, p, name):
        """A file's bytes: from memory or the local cache when they still match the hash in the name, else from
        the folder (and then kept, once they match)."""
        m = NAME_RE.fullmatch(name)
        if m and name in self._mem:
            return self._mem[name]
        cp = os.path.join(self.cache, name) if (self.cache and m) else None
        if cp and os.path.isfile(cp):
            with open(cp, "rb") as f:
                data = f.read()
            if sha(data)[:12] == m.group(3):
                self._mem[name] = data
                return data
        with open(p, "rb") as f:
            data = f.read()
        if m and sha(data)[:12] == m.group(3):
            self._mem[name] = data
            if cp:
                try:
                    os.makedirs(self.cache, exist_ok=True)
                    tmp = cp + ".tmp-%d" % os.getpid()
                    with open(tmp, "wb") as f:
                        f.write(data)
                    os.replace(tmp, cp)
                except OSError:
                    pass   # the cache only saves time
        return data

    def entries(self, history=False):
        """The files in the folder; with history=True, the moved-away older files too (from the history folder)."""
        out = []
        dirs = [self.path] + ([self.history] if history and self.history and os.path.isdir(self.history) else [])
        names = set()
        for d in dirs:
            for name in sorted(os.listdir(d)):
                p = os.path.join(d, name)
                if self.SKIP.match(name) or name in names or not os.path.isfile(p):
                    continue
                names.add(name)
                try:
                    at = os.path.getmtime(p)
                    data = self._read(p, name)
                except OSError:   # a synced folder can list a file before its bytes arrive
                    data, at = None, 0.0
                out.append({"name": name, "at": at, "id": name, "data": data})
        return out


class ListingBus:
    """A Drive folder, seen through a listing and a folder of raw downloads. The listing is a JSON list from the
    Drive connector ({name, id, createdTime}) or from `rclone lsjson --metadata` ({Name, ID, Metadata: {btime}}).
    A listed file that hasn't been downloaded yet is reported, and its writer's later files wait for it."""

    def __init__(self, listing, files):
        self.listing, self.files = listing, files

    def entries(self):
        with open(self.listing, encoding="utf-8") as f:
            items = json.load(f)
        if isinstance(items, dict):
            items = items.get("files") or items.get("items") or []
        out = []
        for it in items:
            name = it.get("name") or it.get("Name") or it.get("title")
            created = it.get("createdTime") or (it.get("Metadata") or {}).get("btime")
            if not name or not created or not name.endswith(".csv"):
                continue
            p = os.path.join(self.files, name)
            data = open(p, "rb").read() if os.path.exists(p) else None
            out.append({"name": name, "at": parse_time(created), "id": str(it.get("id") or it.get("ID") or name),
                        "data": data})
        listed = {e["name"] for e in out}
        for name in sorted(os.listdir(self.files)) if os.path.isdir(self.files) else ():
            if name not in listed and NAME_RE.fullmatch(name):   # written here, not pushed and listed yet: it folds
                p = os.path.join(self.files, name)                   # here at the place it carries, as it will
                with open(p, "rb") as fh:                            # everywhere once it's listed
                    out.append({"name": name, "at": os.path.getmtime(p), "id": name, "data": fh.read(), "local": True})
        return out

    def write(self, name, data):
        """A new file goes into the downloads folder; `rclone copy` (or the connector's create-file) puts it on
        Drive, and it joins the fold once a listing shows it with Drive's createdTime."""
        os.makedirs(self.files, exist_ok=True)
        with open(os.path.join(self.files, name), "xb") as f:
            f.write(data)
        return name


# ---------------------------------------------------------------- the fold
def load_pack(pack=PACK):
    rd = lambda f, req=True: ra.read_csv(os.path.join(pack, f), required=req)  # noqa: E731
    return {"app": {r["key"]: r["value"] for r in rd("app.csv")}, "dictionary": rd("dictionary.csv"),
            "rules": rd("rules.csv", False), "computed": rd("computed.csv", False), "views": rd("views.csv")}


def check_pack(p):
    """Parse every expression up front, so a broken pack stops before the first batch, not in the middle."""
    for r in p["rules"]:
        if None in r:
            raise SystemExit("rules.csv has a row with too many cells (an unquoted comma?): %r" % r)
        if r["requires"]:
            ra.Expr(r["requires"])
    for r in p["computed"]:
        ra.Expr(r["expr"])
    for v in p["views"]:
        if v["filter"]:
            ra.Expr(v["filter"])
    return p


def _ents(conn):
    return ra.state(conn)[0]




def is_local(member):
    """A local model, running on the box itself: no premium tokens spent."""
    return member.get("family") == "open-models"


def escalate_after(ents, community, app):
    """Minutes local models get first look: our human's choice for the community, else what routing learned,
    else the pack's default."""
    r = ents.get("route:" + (community or "").split(":", 1)[-1], {})
    for v in (r.get("escalate_minutes"), r.get("suggested_escalate_minutes"), app.get("escalate_minutes", 60)):
        try:
            if v not in (None, ""):
                return float(v)
        except ValueError:
            continue
    return 60.0


def local_first(item, claimant, ents, at, app):
    """None if this member may claim the item now, else why not. Local models get local work first, so premium
    agents' tokens go where only they can help. A local-first item waits for a local model only while one that
    could take it exists."""
    tier = item.get("tier", "")
    if tier not in ("local", "local-first") or is_local(claimant):
        return None
    if tier == "local":
        return "this item is for the box's local models only"
    box = item.get("needs_box", "any")
    if not any(is_local(m) and m.get("writer") == "yes" and (box == "any" or m.get("box") == box)
               for m in ents.values() if m.get("kind") == "member"):
        return None
    posted = item.get("_since", {}).get("tier") or item.get("_since", {}).get("kind")
    wait = escalate_after(ents, item.get("community"), app) * 60
    if posted and at - parse_time(posted) >= wait:
        return None
    left = int((wait - (at - parse_time(posted))) // 60) + 1 if posted else int(wait // 60)
    return "local first: the box's local models get this for %d more minutes" % left


def routing(f):
    """What the outcomes say, per community: how often local models' finished items passed their check, and the
    wait for local models that record supports (longer when they do well, shorter when they're sent back)."""
    ents = current(f)
    out = {}
    for e in ents.values():
        if e.get("kind") != "work" or not e.get("owner") or not e.get("verdict"):
            continue
        if not is_local(ents.get(e["owner"], {})):
            continue
        c = (e.get("community") or "").split(":", 1)[-1] or "green"
        r = out.setdefault(c, {"local_agrees": 0, "local_disagrees": 0})
        r["local_agrees" if e["verdict"] == "agrees" else "local_disagrees"] += 1
    base = float(f.app.get("escalate_minutes", 60))
    for c, r in out.items():
        n = r["local_agrees"] + r["local_disagrees"]
        rate = r["local_agrees"] / n
        cur = escalate_after(ents, "community:" + c, f.app)
        if n >= 3 and rate >= 0.8:
            r["suggested_escalate_minutes"] = min(240, max(cur, base) * 2)
        elif n >= 2 and rate <= 0.5:
            r["suggested_escalate_minutes"] = max(15, min(cur, base) / 2)
        else:
            r["suggested_escalate_minutes"] = cur
    return out


def learn(bus, writer, f=None, written_at=None, state_path=None):
    """Write down what routing learned, as route rows; our human's own choice (escalate_minutes) still wins."""
    f = f or fold_bus(bus)
    rows = []
    for c, r in sorted(routing(f).items()):
        rid = "route:" + c
        rows += [(rid, "kind", "route", "supplied")] + [(rid, k, ("%g" % v), "supplied") for k, v in sorted(r.items())]
    if rows:
        publish(bus, writer, rows, written_at=written_at, state_path=state_path)
    return rows


def saved(f):
    """Work done on the box by local models: items, and the premium tokens their posters guessed they'd cost."""
    ents = current(f)
    done = [e for e in ents.values() if e.get("kind") == "work" and e.get("status") in ("done", "checked")
            and is_local(ents.get(e.get("owner", ""), {}))]
    tokens = 0
    for e in done:
        try:
            tokens += int(float(e.get("est_tokens") or 0))
        except ValueError:
            pass
    return {"items": len(done), "est_tokens": tokens}


def play_floor(app):
    try:
        return max(PLAY_FLOOR, float(app.get("play_floor", PLAY_FLOOR)))
    except ValueError:
        return PLAY_FLOOR


def quota_bytes(ents, member, at, app, first):
    """A member's permanent store: quota_kb when it joins (10 MB unless our human sets another), growing evenly
    every day to quota_year_kb (100 MB) a year later, and holding there until our human raises it."""
    m = ents.get(member, {})
    base = int(app.get("quota_start_kb", 10240))
    year = int(app.get("quota_year_kb", 102400))
    try:
        start = int(m.get("quota_kb") or base)
        joined = parse_time(m["joined"] + "T00:00:00Z") if m.get("joined") else first
    except ValueError:
        start, joined = base, first
    days = min(365.0, max(0.0, (at - joined) / 86400))
    return int((start + (year - base) * days / 365) * 1024)


def memory_bytes(ents, writer, staged=()):
    """Bytes a writer's memories take: every current value of its mem: entities, after this batch's changes."""
    vals = {}
    for e in ents.values():
        if e["id"].startswith("mem:%s/" % writer):
            for a, v in e.items():
                if a not in ("id", "_since") and not a.startswith("_"):
                    vals[(e["id"], a)] = v
    for r in staged:
        if r["entity"].startswith("mem:%s/" % writer):
            vals[(r["entity"], r["attr"])] = r["value"]
    return sum(len(str(v).encode("utf-8")) for v in vals.values())


def belongs(member, community, ents):
    """A member belongs to a community if it calls it home or our human has hired it into it (guilds). Everyone
    belongs to the square. Model families don't decide anything: a cloud AI is a free agent, and another person's
    DERPYBase may run the same Selves on different models, or on none."""
    if ents.get(community, {}).get("seat") == "square" or member.get("home") == community:
        return True
    return community in (member.get("guilds") or "").split("|")


def scope_problem(r, writer, root, ents, at, staged_by_ent, app):
    """Who may write what. Returns a reason, or None."""
    ent, attr, value = r["entity"], r["attr"], r["value"]
    if writer == root:
        return None
    kind = ent.split(":", 1)[0]
    me = "member:" + writer
    mine = ents.get(me, {})
    fl = fleet_scope(r, writer, ents, at, staged_by_ent)
    if fl is not False:
        return fl
    if kind == "beat":
        return None if ent == "beat:" + writer else "only %s writes its own beat" % ent[5:]
    if kind == "msg":
        if not ent.startswith("msg:%s/" % writer):
            return "a message id starts with its author's own id (msg:%s/...)" % writer
        if attr == "author" and value != "member:" + writer:
            return "the author of a message is whoever writes it"
        if attr == "speaks_for" and value:
            if not belongs(mine, value, ents):
                return "only %s's own members (it lives there, or joined it as a guild) speak for it" % value
        return None
    if kind == "box":
        return "only our human declares boxes"
    if kind == "community":
        if attr == "voice" and belongs(mine, ent, ents):
            return None
        return "a community's members set its voice; our human declares communities"
    if kind in ("mem", "time"):
        return None if ent.startswith("%s:%s/" % (kind, writer)) else "a %s id starts with its writer's own id" % kind
    if kind in ("holding", "persona"):
        home = ent.split(":", 1)[1].split("/", 1)[0]
        if not belongs(mine, "community:" + home, ents):
            return "only %s's own members (it lives there, or joined it as a guild) add to its Self" % home
        if attr == "holder" and value != "community:" + home:
            return "a %s's id starts with the community that keeps it" % kind
        return None
    if kind == "route":   # what the routing learned is anyone's to write down; the choice is our human's
        if attr in ("kind", "suggested_escalate_minutes", "local_agrees", "local_disagrees"):
            return None
        return "how long local models get first look is our human's choice; anyone may record what was learned"
    if kind == "member":
        if ent == "member:" + writer and attr in ("note", "name"):
            return None
        return "a member changes only its own name and note; our human declares members, homes and guilds"
    if kind == "work":
        cur = ents.get(ent, {})
        new = {x["attr"]: x["value"] for x in staged_by_ent.get(ent, [])}
        if attr == "owner":
            if value == me:
                return local_first(cur, mine, ents, at, app)
            if value == "" and cur.get("owner") == me:
                return None
            if value == "" and cur.get("owner"):
                beat = ents.get("beat:" + cur["owner"].split(":", 1)[1], {})
                seen = beat.get("_since", {}).get("pulse")
                stale = float(app.get("stale_minutes", 45)) * 60
                if not seen or at - parse_time(seen) > stale:
                    return None
                return "%s's beat is fresh: only it, or our human, can release its claim" % cur["owner"]
            return "you claim only for yourself"
        if attr == "checker" and value not in (me, ""):
            return "you check only as yourself"
        if attr == "checker" and value == me and me in (cur.get("owner", ""), new.get("owner", cur.get("owner", ""))):
            return "the item's owner can't check its own work"   # hostile hunt B01 (CLAUDE-HH-01)
        if attr == "checker" and cur.get("status") == "checked" and cur.get("checker") not in (me, None, ""):
            return "%s already checked this item; nobody else blanks or takes over that check" % cur["checker"]
        if attr == "verdict" and new.get("checker", cur.get("checker")) != me:
            return "only the item's checker gives a verdict"
        if attr in ("result", "receipt", "blocked_on", "outcome") and new.get("owner", cur.get("owner")) != me:
            return "only the item's owner reports on it"
        if not cur:   # a new item: its id is the poster's own, and the poster is whoever writes it
            if not ent.startswith("work:%s/" % writer):
                return "a new work item's id starts with its poster's own id (work:%s/...)" % writer
            if attr == "posted_by" and value != me:
                return "the poster of a work item is whoever writes it"
            return None
        poster = cur.get("posted_by")
        if attr in ("title", "needs_box", "needs", "community", "mode", "posted_by", "tier", "est_tokens", "fork_of"):
            return None if poster == me and (attr != "posted_by" or value == me) else \
                "only the item's poster changes what it asks for"
        if attr in ("status", "release_note"):
            owner_now, owner_next = cur.get("owner", ""), new.get("owner", cur.get("owner", ""))
            if me in (owner_now, owner_next, poster):
                return None
            if attr == "status" and new.get("checker", cur.get("checker")) == me and cur.get("status") == "done" \
                    and value in ("checked", "running"):
                return None
            if owner_now and owner_next == "" and (attr == "release_note" or value == "open"):
                return None   # a release: the owner row's own check decides whether the claim is stale
            return "only the item's owner, poster or checker moves it"
        if attr in ("owner", "checker", "verdict", "result", "receipt", "blocked_on", "outcome"):
            return None
        # any other field (kind, about, ...) is the poster's: hostile hunt B02 (CLAUDE-HH-02) let anyone rewrite it
        return None if poster == me else "only the item's poster changes its %s" % attr
    return "%s isn't a kind of entity the switchboard knows" % kind


# ---------------------------------------------------------------- the fleet: VMs our human lets a box make
VM_ASK = ("kind", "name", "host", "provider", "image", "cpus", "mem_mb", "want", "purpose", "ttl_hours",
          "requested_by")
VM_FIXED = ("host", "provider", "image", "cpus", "mem_mb")   # a different VM is a new request, not a change
VM_SEEN = ("state", "as_member", "seen", "boot_seconds", "last_error")
MINT = {"box": ("kind", "name", "os", "can", "vm"), "member": ("kind", "name", "family", "writer", "box", "home", "joined",
                                                         "role", "note")}


def grants(ents, box=None, grantee=None, at=None):
    """Grants to run VMs, from our human: one per box, each with a grantee, an id prefix and caps.
    With at, only the grants still in force then (an expired grant mints nothing new, but its host still
    reports on, and takes down, the VMs it already has)."""
    out = []
    for e in ents.values():
        if e.get("kind") != "grant" or e.get("may") != "run-vms":
            continue
        if (box and e.get("box") != box) or (grantee and e.get("grantee") != grantee):
            continue
        if at is not None and e.get("expires") and utc(at)[:10] > e["expires"]:
            continue
        out.append(e)
    return sorted(out, key=lambda e: e["id"])


def minted_by(ent, writer, ents, at):
    """The grant that lets this writer declare this box or member (a VM joining the bus), or None."""
    eid = ent.split(":", 1)[1]
    for g in grants(ents, grantee="member:" + writer, at=at):
        if g.get("prefix") and eid.startswith(g["prefix"]) and len(eid) > len(g["prefix"]):
            return g
    return None


def vm_active(e):
    return e.get("kind") == "vm" and e.get("want") != "gone" and e.get("state") not in ("gone", "failed")


def fleet_scope(r, writer, ents, at, staged_by_ent):
    """Who may write grants, VMs, and the boxes and members a grant mints. Returns a reason, or None (allowed),
    or False (not a fleet row: the other gates decide)."""
    ent, attr, value = r["entity"], r["attr"], r["value"]
    kind = ent.split(":", 1)[0]
    me = "member:" + writer
    new = {x["attr"]: x["value"] for x in staged_by_ent.get(ent, [])}
    if kind == "grant":
        return "only our human writes grants: a grant is a security sign-off"
    if kind == "vm":
        cur = ents.get(ent, {})
        host = new.get("host", cur.get("host", ""))
        if attr in VM_SEEN:
            if grants(ents, box=host, grantee=me):
                return None
            return "only the member our human's grant names for %s reports what its VMs are doing" % (host or "a host")
        if not ent.startswith("vm:%s/" % writer):
            return "a VM's id starts with the id of the member who asks for it (vm:%s/...)" % writer
        if attr not in VM_ASK:
            return "%s isn't something a VM's requester sets" % attr
        if attr == "requested_by" and value != me:
            return "whoever asks for a VM is its requester"
        if cur and attr in VM_FIXED and value != cur.get(attr):
            return "a VM's %s is fixed once asked for: ask for a new VM instead" % attr
        if not cur:
            g = grants(ents, box=host, at=at)
            if not g:
                return "no grant from our human lets %s run VMs right now" % (host or "that box")
            if new.get("provider") not in (g[0].get("providers") or "").split("|"):
                return "%s's grant doesn't allow the %s provider" % (host, new.get("provider") or "blank")
        return None
    if kind in MINT and not (kind == "member" and ent in ents and ents[ent].get("family") != "tool"):
        g = minted_by(ent, writer, ents, at)
        if not g:
            return False
        eid = ent.split(":", 1)[1]
        if attr not in MINT[kind]:
            return "a grant lets %s declare a VM's %s, not its %s" % (writer, " and ".join(MINT[kind]), attr)
        if kind == "box" and attr == "vm" and ents.get(value, {}).get("host") != g["box"]:
            return "a VM's box names a VM that %s was asked to run" % g["box"]
        if kind == "member" and attr == "family" and value != "tool":
            return "a VM joins as family tool: the models that run on it join as themselves"
        if kind == "member" and attr == "box" and value != "box:" + eid:
            return "a VM's member runs on the VM's own box (box:%s)" % eid
        if kind == "member" and attr == "home" and value != g.get("home", ""):
            return "a VM's member lives where the grant says (%s)" % g.get("home", "")
        if kind == "member" and attr == "writer" and value == "yes" and ents.get(ent, {}).get("writer") != "yes":
            up = [e for e in ents.values() if e.get("kind") == "member" and e.get("writer") == "yes"
                  and e["id"].startswith("member:" + g["prefix"])]
            if len(up) >= int(g.get("max_vms") or 0):
                return "%s's grant lets %d VMs write at once, and %d already do" % (g["box"], int(g.get("max_vms") or 0),
                                                                                 len(up))
        return None
    return False


def fleet_caps(keep, ents, at):
    """New VMs must fit their host's grant: how many at once, and how many CPUs and MB of memory between them.
    Returns [(row, reason)] for the rows to hold (HOLD-QUOTA)."""
    held, seen = [], {}
    for r in keep:
        if r["entity"].startswith("vm:") and r["entity"] not in ents:
            seen.setdefault(r["entity"], {})[r["attr"]] = r["value"]
    taken = {}
    for ent, v in sorted(seen.items()):
        if v.get("want") == "gone":
            continue
        g = grants(ents, box=v.get("host"), at=at)
        if not g:
            continue
        g = g[0]
        if g["box"] not in taken:
            up = [e for e in ents.values() if vm_active(e) and e.get("host") == g["box"]]
            taken[g["box"]] = [len(up), sum(int(e.get("cpus") or 0) for e in up),
                               sum(int(e.get("mem_mb") or 0) for e in up)]
        n, cpus, mem = taken[g["box"]]
        try:
            c, m = int(v.get("cpus") or 0), int(v.get("mem_mb") or 0)
        except ValueError:
            continue   # the kernel refuses a non-integer
        why = None
        if n + 1 > int(g.get("max_vms") or 0):
            why = "%s's grant allows %s VMs at once, and %d are up" % (g["box"], g.get("max_vms") or 0, n)
        elif cpus + c > int(g.get("max_cpus") or 0):
            why = "%s's grant allows %s CPUs across its VMs; %d are in use and this asks for %d" % (
                g["box"], g.get("max_cpus") or 0, cpus, c)
        elif mem + m > int(g.get("max_mem_mb") or 0):
            why = "%s's grant allows %s MB across its VMs; %d are in use and this asks for %d" % (
                g["box"], g.get("max_mem_mb") or 0, mem, m)
        if why:
            held += [(r, why) for r in keep if r["entity"] == ent]
        else:
            taken[g["box"]] = [n + 1, cpus + c, mem + m]
    return held


class Fold:
    pass


def order_key(e):
    """Every box puts the files in this order, whatever carried them: by place in line, then by the writer's
    clock, writer and number (which only break ties between files written without seeing each other). Files
    that can't be read go last, by name."""
    d = e.get("data")
    m = d and re.search(rb"\n#batch,written_at,([^,\n]*),", d)
    seen = seen_of(d)
    if not seen or not m:
        return (1, 0, "", e["name"], 0)
    n = NAME_RE.fullmatch(e["name"])
    return (0, seen, m.group(1).decode(errors="replace"), n.group(1) if n else e["name"], int(n.group(2)) if n else 0)


def _real_stamp(s):
    """True when a written_at read from a file's raw bytes names a real time. The fold reads stamps before any file
    is decoded or checked, so one tampered 0000-00-00 stamp crashed it (hostile hunt GEMINI-HH-06)."""
    try:
        parse_time(s)
    except (ValueError, OverflowError):
        return False
    return True


def fold(entries, pack=PACK, upto=None, resume=None, snapshot=None):
    """Fold bus entries into a fresh store. upto: only entries the bus had at or before this time (epoch).
    resume: a checkpoint (from load_checkpoint) to start from instead of the beginning; the caller has checked
    that it fits these entries (checkpoint_fits). snapshot: (folder, settled_before) to write a new checkpoint at
    the last file placed in line before settled_before (epoch), when nothing is waiting there.
    Returns a Fold with conn, data (row-app compatible, plus 'bus'), ledger and digest."""
    p = check_pack(load_pack(pack))
    app, rules, computed = p["app"], p["rules"], p["computed"]
    root = app.get("root_writer", "will")
    terms_by_attr = {d["attr"]: d for d in p["dictionary"]}
    entries = [e for e in entries if upto is None or e["at"] <= upto]
    if resume:
        entries = [e for e in entries if e["name"] not in resume["names"]]
    entries.sort(key=order_key)
    if resume:
        conn = k.connect()
        with sqlite3.connect(resume["db"]) as src:
            src.backup(conn)
        first = resume["first"]
    else:
        conn = k.connect()
        stamps = [m.group(1).decode() for m in (re.search(rb"\n#batch,written_at,(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ),",
                                                          e["data"] or b"") for e in entries) if m]
        stamps = [s for s in stamps if _real_stamp(s)]   # an impossible date in one raw file never stops the fold
        first = min(stamps) if stamps else utc(0)
        terms = [{"source_row": "dictionary.csv:%d" % (i + 2), "entity": "term:" + d["attr"], "attr": a,
                  "value": d[a], "source": "dictionary.csv", "origin": "supplied"}
                 for i, d in enumerate(p["dictionary"]) for a in ("meaning", "type", "unit", "allowed",
                                                                   "blank_meaning", "owner") if d.get(a)]
        k.stage(conn, "dictionary", terms)
        k.admit(conn, "dictionary", first, POLICY)
    first_at = parse_time(first)

    ledger, chains, waiting, clock = [], {}, [], [0.0]
    if resume:
        ledger = [dict(r) for r in resume["ledger"]]
        chains = {w: tuple(v) for w, v in resume["chains"].items()}
        clock[0] = resume["clock"]
    horizon = (upto if upto is not None else time.time()) + float(app.get("max_clock_skew_minutes", 10)) * 60
    by_name = {r["name"]: r for r in ledger}
    dead = set(resume.get("dead") or ()) if resume else set()   # files refused without moving their writer's chain
    done_names = list(resume["names"]) if resume else []
    snap_at = None
    if snapshot:   # the last place in line whose file, and every file before it, arrived before settled_before
        for i, e in enumerate(entries):
            if e["at"] >= snapshot[1] or order_key(e)[0]:
                break
            snap_at = i

    def note(e, state, why="", meta=None, admitted_at=None, held=0, admitted=0):
        rec = by_name.get(e["name"])
        if rec is None:
            m = NAME_RE.fullmatch(e["name"])
            rec = {"name": e["name"], "writer": m.group(1) if m else "", "seq": int(m.group(2)) if m else 0, "waited": "",
                   "bus_at": utc(e["at"]), "written_at": (meta or {}).get("written_at", ""),
                   "seen": int((meta or {}).get("seen") or 0)}
            by_name[e["name"]] = rec
            ledger.append(rec)
        if state == "waiting":
            rec["waited"] = why
        rec.update(state=state, why=why, admitted_at=admitted_at and utc(admitted_at), held=held, admitted=admitted)

    def ready(e, meta):
        """None if this file can go in now, else why it waits."""
        w = meta["writer"]
        if w != root and _ents(conn).get("member:" + w, {}).get("writer") != "yes":
            return "waiting: %s isn't a member writer yet" % w
        # A file dated later than now (plus max_clock_skew_minutes) waits until its time comes. Admitted early, its
        # written_at would become the store's clock, and the clock never runs back, so one fast clock would pin
        # learned_at for every writer after it (blind review run 2, finding 11). "Now" is the fold's cutoff when it
        # has one, so a replay decides the same way; every box waits on the same file until its time is real.
        if parse_time(meta["written_at"]) > horizon:
            return "waiting: written at %s, later than this fold's now plus %s minutes of clock skew" % (
                meta["written_at"], app.get("max_clock_skew_minutes", 10))
        if meta["prev"] in dead:   # its file before was refused, so it never can go in: say so now, not wait forever
            return "it follows a file the fold refused (a fork or a broken chain); its writer rejoins from its last file in"
        last = chains.get(w, (0, "genesis"))
        if int(meta["seq"]) != last[0] + 1:
            return "waiting: %s's file %d hasn't arrived" % (w, last[0] + 1)
        if meta["prev"] != last[1]:
            return "its prev doesn't match %s's file %d" % (w, last[0])
        return None

    def admit(e, meta, body):
        w, at = meta["writer"], max(parse_time(meta["written_at"]), clock[0])   # the store's clock never runs back
        clock[0] = at
        stamp = utc(at)
        bid = "%s/%s" % (w, meta["seq"])
        chains[w] = (int(meta["seq"]), sha(e["data"]))
        staged = [{"source_row": "%s:%d" % (e["name"], i + 6), "entity": r["entity"], "attr": r["attr"],
                   "value": r["value"], "source": "member:" + w, "origin": r["origin"] or "supplied",
                   "valid_from": None, "learned_at": stamp} for i, r in enumerate(body)]
        ents = _ents(conn)
        by_ent = {}
        for r in staged:
            by_ent.setdefault(r["entity"], []).append(r)
        held = []
        for r in staged:
            why = scope_problem(r, w, root, ents, at, by_ent, app)
            if why:
                held.append((r, "HOLD-SCOPE", why))
        bad = {r["entity"]: why for r, _c, why in held}
        keep = [r for r in staged if not any(r is h[0] for h in held)]
        for r in [r for r in keep if r["entity"] in bad]:
            keep.remove(r)
            held.append((r, "HOLD-SCOPE", "waits with this entity's held change: " + bad[r["entity"]]))
        mem = [r for r in keep if r["entity"].startswith("mem:%s/" % w)]
        if mem and w != root:
            used, cap = memory_bytes(ents, w, mem), quota_bytes(ents, "member:" + w, at, app, first_at)
            if used > cap:
                for r in mem:
                    keep.remove(r)
                    held.append((r, "HOLD-QUOTA", "%s's store would hold %d bytes; its size today is %d"
                                 % (w, used, cap)))
        if w != root:
            for r, why in fleet_caps(keep, ents, at):
                keep.remove(r)
                held.append((r, "HOLD-QUOTA", why))
        keep, theld = ra.transition_gate(conn, keep, rules, stamp[:10], terms_by_attr, computed, app)
        for r, why in theld:   # a second claim on a claimed item: say so in the team's words
            held.append((r, "HOLD-TRANSITION",
                         re.sub(r"no rule allows owner from '(member:[^']+)' to '[^']*'", r"already claimed by \1", why)))
        if keep:   # the fold's holds go in with the file's admission unit, so a refused file leaves none behind
            engine = [dict(source_row=r["source_row"], entity=r["entity"], attr=r["attr"], value=r["value"],
                           source=r["source"], origin=r["origin"], valid_from=None, valid_to=None, code=code, reason=why)
                      for r, code, why in held]   # (hostile hunt GEMINI-HH-07: they were written before the unit)
            k.stage(conn, bid, keep)
            try:
                res = k.admit(conn, bid, stamp, POLICY, engine_holds=engine)
            except k.Refusal as ref:
                note(e, "refused", "; ".join(ref.args[0] if ref.args and isinstance(ref.args[0], list)
                                             else map(str, ref.args)), meta, at)
                return
            note(e, "admitted", "", meta, at, held=res["held"], admitted=res["admitted"])
        else:
            for r, code, why in held:
                k._hold(conn, bid, r["source_row"], r["entity"], r["attr"], r["value"],
                        (r["source"], r["origin"], None, None), code, why, stamp)
            note(e, "admitted", "every row held", meta, at, held=len(held))

    def safe_admit(e, meta, body):
        """One bad file never stops the fold: anything the gates didn't foresee refuses that file alone.
        Its writer's chain still moves on, because the file is on the bus and the next one names it."""
        try:
            admit(e, meta, body)
        except Exception as err:   # noqa: BLE001 - recorded on the file, never swallowed silently
            chains[meta["writer"]] = (int(meta["seq"]), sha(e["data"]))
            note(e, "refused", "the fold couldn't admit it: %s: %s" % (type(err).__name__, err), meta)

    def drain():
        progress = True
        while progress:
            progress = False
            for item in list(waiting):
                e, meta, body = item
                why = ready(e, meta)
                if why is None:
                    waiting.remove(item)
                    safe_admit(e, meta, body)
                    progress = True
                elif not why.startswith("waiting"):
                    waiting.remove(item)
                    dead.add(sha(e["data"]))
                    note(e, "refused", why, meta)

    def fold_one(e):
        if e["data"] is None:
            note(e, "listed", "listed on the bus, not downloaded yet")
            return
        try:
            meta, body = decode(e["name"], e["data"])
        except ValueError as err:
            note(e, "refused", str(err))
            return
        w, seq = meta["writer"], int(meta["seq"])
        done = chains.get(w, (0, ""))
        if seq <= done[0] or any(x[1]["writer"] == w and int(x[1]["seq"]) == seq for x in waiting):
            twin = next((r for r in ledger if r["writer"] == w and r["seq"] == seq and r["name"] != e["name"]), None)
            note(e, "refused", "a fork: %s already has a file %d on the bus (%s)" % (w, seq, twin and twin["name"]),
                 meta)
            return
        why = ready(e, meta)
        if why is None:
            safe_admit(e, meta, body)
            drain()
        elif why.startswith("waiting"):
            waiting.append((e, meta, body))
            note(e, "waiting", why, meta)
        else:
            dead.add(sha(e["data"]))
            note(e, "refused", why, meta)

    for i, e in enumerate(entries):
        fold_one(e)
        if i == snap_at and not waiting:   # a settled point with nothing waiting: the next fold can start here
            save_checkpoint(snapshot[0], conn, ledger, chains, clock[0], first,
                            done_names + [x["name"] for x in entries[:i + 1]], order_key(entries[i]), dead=dead)
    drain()
    for e, meta, _b in waiting:
        note(e, "waiting", ready(e, meta), meta)

    f = Fold()
    f.conn, f.ledger, f.app, f.pack = conn, ledger, app, p
    f.chains = dict(chains)
    f.now = clock[0] or parse_time(first)
    f.data = export(conn, p, ledger, f.now)
    f.digest = digest(f.data)
    f.data["digest"] = f.digest
    return f


# ---------------------------------------------------------------- checkpoints and history
CHECKPOINT_EVERY = 50   # files: a fold writes a new checkpoint once it has this many more settled files past the last
SETTLE_SECONDS = 3600   # a file younger than this may still have a file placed before it on its way: never checkpointed


def _code_key(pack):
    """What a checkpoint was folded by: this file, the kernel, the row-app engine and the pack. Any change (an
    update) makes the next fold start from the beginning once, and checkpoint again."""
    h = hashlib.sha256()
    for path in (os.path.abspath(__file__), k.__file__, ra.__file__):
        with open(path, "rb") as fh:
            h.update(fh.read())
    for name in sorted(os.listdir(pack)):
        p = os.path.join(pack, name)
        if os.path.isfile(p):
            with open(p, "rb") as fh:
                h.update(name.encode() + b"\0" + fh.read())
    return h.hexdigest()


def save_checkpoint(folder, conn, ledger, chains, clock, first, names, last_key, pack=PACK, dead=()):
    """The folded store up to one settled file, plus what the fold needs to go on from there. Written beside the
    old one and switched in by one rename of the index, so a reader never sees half of a checkpoint."""
    os.makedirs(folder, exist_ok=True)
    tag = "%d-%d" % (os.getpid(), int(time.time() * 1000))
    db = os.path.join(folder, "store-%s.sqlite" % tag)
    with sqlite3.connect(db) as dst:
        conn.backup(dst)
    dst.close()
    index = {"code": _code_key(pack), "db": os.path.basename(db), "ledger": ledger, "chains": chains,
             "clock": clock, "first": first, "names": names, "last_key": list(last_key), "dead": sorted(dead)}
    tmp = os.path.join(folder, ".index-%s.json" % tag)
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(index, fh)
    os.replace(tmp, os.path.join(folder, "checkpoint.json"))
    for old in os.listdir(folder):   # older stores go once the index names the new one
        if old.startswith("store-") and old != index["db"]:
            try:
                os.remove(os.path.join(folder, old))
            except OSError:
                pass


def load_checkpoint(folder, pack=PACK):
    """The checkpoint in this folder, or None if there's none or it was folded by other code."""
    try:
        with open(os.path.join(folder, "checkpoint.json"), encoding="utf-8") as fh:
            c = json.load(fh)
        c["db"] = os.path.join(folder, c["db"])
        if c.get("code") != _code_key(pack) or not os.path.isfile(c["db"]):
            return None
        c["names"] = set(c["names"])
        c["last_key"] = tuple(c["last_key"])
        return c
    except (OSError, ValueError, KeyError, TypeError):
        return None


def checkpoint_fits(c, entries):
    """A checkpoint fits when every file it doesn't hold is placed after its last file, so folding on from it
    puts every file where a fold from the beginning would."""
    for e in entries:
        if e["name"] not in c["names"] and order_key(e) <= c["last_key"]:
            return False
    return True


_FOLDS = {}


def fold_bus(bus, pack=PACK, now=None):
    """Fold a bus the fast way, with the same result as fold(all its files): start from the bus's checkpoint
    when it fits, else from the beginning (reading the history folder too); write a new checkpoint once enough
    settled files have gone in. The same files in one process fold once."""
    entries = bus.entries()
    t = now if now is not None else time.time()
    key = (getattr(bus, "path", id(bus)), int(t // 300), tuple(sorted((e["name"], e["data"] is not None)
                                                                      for e in entries)))
    if key in _FOLDS:
        return _FOLDS[key]
    cp_dir = getattr(bus, "checkpoint", None)
    c = load_checkpoint(cp_dir, pack) if cp_dir else None
    if c and not checkpoint_fits(c, entries):
        c = None
    if c is None and getattr(bus, "history", None):
        entries = bus.entries(history=True)
    fresh = [e for e in entries if not (c and e["name"] in c["names"])]
    snap = None
    if cp_dir and (c is None or sum(1 for e in fresh if e["at"] < t - SETTLE_SECONDS) >= CHECKPOINT_EVERY):
        snap = (cp_dir, t - SETTLE_SECONDS)
    f = fold(entries, pack, resume=c, snapshot=snap)
    _FOLDS.clear()   # one remembered fold: a new file makes a new key
    _FOLDS[key] = f
    return f


def archive(bus, older_than_days, now=None):
    """Move files the checkpoint already holds, older than older_than_days, from the bus folder to its history
    folder. A writer's newest file always stays, so its next file still finds the one it follows. Run by one box
    only (the one that writes the team page), so two never move the same file. Returns the names moved."""
    if not (bus.history and getattr(bus, "checkpoint", None)):
        return []
    c = load_checkpoint(bus.checkpoint)
    if not c:
        return []
    t = now if now is not None else time.time()
    newest = {}
    for name in os.listdir(bus.path):
        m = NAME_RE.fullmatch(name)
        if m:
            newest[m.group(1)] = max(newest.get(m.group(1), 0), int(m.group(2)))
    moved = []
    os.makedirs(bus.history, exist_ok=True)
    for name in sorted(os.listdir(bus.path)):
        m = NAME_RE.fullmatch(name)
        p = os.path.join(bus.path, name)
        if not m or name not in c["names"] or int(m.group(2)) == newest.get(m.group(1)):
            continue
        try:
            if os.path.getmtime(p) > t - older_than_days * 86400:
                continue
            dest = os.path.join(bus.history, name)
            if os.path.exists(dest):   # already there (an earlier move half-synced): keep one copy, if they match
                with open(p, "rb") as a, open(dest, "rb") as b:
                    if a.read() != b.read():
                        continue
                os.remove(p)
            else:
                os.replace(p, dest)
            moved.append(name)
        except OSError:
            continue
    return moved


def export(conn, p, ledger, now):
    q = lambda sql: conn.execute(sql).fetchall()  # noqa: E731
    store = [dict(zip(("id", "entity", "attr", "value", "source", "origin", "approval", "learned_at", "superseded_at",
                       "valid_from"), r)) for r in q(
        "SELECT stmt_id, entity, attr, value, source, origin, approval, learned_at, superseded_at, valid_from"
        " FROM store WHERE entity NOT LIKE 'term:%' ORDER BY stmt_id")]
    holds = [dict(zip(("batch", "source_row", "entity", "attr", "value", "code", "reason", "held_at"), r))
             for r in q("SELECT batch_id, source_row, entity, attr, value, code, reason, held_at FROM holds"
                        " ORDER BY hold_id")]
    dic = [dict(zip(("attr", "meaning", "type", "unit", "allowed", "blank_meaning", "owner", "approval"), r))
           for r in q("SELECT attr, meaning, type, unit, allowed, blank_meaning, owner, approval FROM dictionary")]
    batches = [{"batch": "%s/%d" % (r["writer"], r["seq"]), "learned_at": r["admitted_at"], "admitted": r["admitted"],
                "held": r["held"]} for r in ledger if r["state"] == "admitted"]
    return {"app": dict(p["app"]), "today": utc(now)[:10], "dictionary": dic, "store": store, "holds": holds,
            "rules": p["rules"], "computed": p["computed"], "views": p["views"], "batches": batches, "receipts": [],
            "docs": {}, "bus": ledger, "now": utc(now)}


def digest(data):
    """What two boxes compare: the store, the holds and the bus ledger, canonically. Same bus, same digest."""
    canon = {"store": data["store"], "holds": data["holds"],
             "bus": [{x: r[x] for x in ("name", "state", "why", "admitted_at")} for r in data["bus"]]}
    return sha(json.dumps(canon, sort_keys=True, separators=(",", ":")).encode())


# ---------------------------------------------------------------- reading the store
def current(f):
    ents = _ents(f.conn)
    ctx = {"today": utc(f.now)[:10], "ents": ents, "incoming": {}, "outgoing": {}, "app": f.app}
    ra.apply_computed(ents, ctx, f.pack["computed"])
    return ents


def claim_state(f, ent, upto=None):
    """settled / settling. A claim is settled once every box that was active when it was made has written a file
    placed after it: that box's chain is complete up to that file, so no claim of its own can still turn up ahead.
    No waiting period to guess, and no clock to trust. A writer silent for longer than stale_minutes before the
    claim doesn't hold it up."""
    at = ent.get("_since", {}).get("owner")
    owner = ent.get("owner") or ""
    if not owner or not at:
        return ""
    done = [r for r in f.ledger if r.get("state") == "admitted" and (upto is None or r["admitted_at"] <= upto)]
    claimant = owner.split(":", 1)[1]
    mine = [r["seen"] for r in done if r["writer"] == claimant and r["admitted_at"] == at]
    if not mine:   # set by our human on the claimant's behalf
        mine = [r["seen"] for r in done if r["admitted_at"] == at]
    if not mine:
        return "settling"
    need = ent.get("needs_box") or "any"
    if need != "any":   # only members on that box may claim it: with no other writer there, no rival can turn up
        ents = _ents(f.conn)
        rivals = [m for m in ents.values() if m.get("kind") == "member" and m.get("writer") == "yes"
                  and m["id"] != owner and need in (m.get("box"), ents.get(m.get("box") or "-", {}).get("vm"))]
        if not rivals:
            return "settled"
    place = max(mine)
    stale = float(f.app.get("stale_minutes", 45)) * 60
    claimed = parse_time(at)
    root = f.app.get("root_writer", "will")
    latest = {}
    for r in done:
        latest[r["writer"]] = max(latest.get(r["writer"], (0, 0)), (r["seen"], parse_time(r["written_at"])))
    for w, (_s, _t) in latest.items():
        if w in (claimant, root):   # our human has no loop and doesn't race for work; waiting on them would stall
            continue
        written = [parse_time(r["written_at"]) for r in done if r["writer"] == w]
        active = any(t >= claimed - stale for t in written)
        if active and latest[w][0] <= place:
            return "settling"
    return "settled"


# ---------------------------------------------------------------- writing
def last_of(entries, writer, state_path=None):
    """(seq, sha) of this writer's newest file: on the bus, or in its own cursor file if the bus lags."""
    best = (0, "genesis")
    for e in entries:
        m = NAME_RE.fullmatch(e["name"])
        if m and m.group(1) == writer and e["data"] is not None and int(m.group(2)) > best[0]:
            best = (int(m.group(2)), sha(e["data"]))
    if state_path and os.path.exists(state_path):
        with open(state_path, encoding="utf-8") as fh:
            s = json.load(fh).get(writer)
        if s and (s[0] > best[0] or (len(s) > 3 and s[3] == "rejoined")):   # after a rejoin the cursor leads
            best = (s[0], s[1])
    return best


class _Lock:
    """One writer at a time on this computer: a lock file made with O_EXCL. Two processes that wrote the same
    file number at once forked box-derpy's chain on 2026-12-12 (Antigravity found it). A lock older than
    stale seconds is taken over (its holder died)."""

    def __init__(self, path, wait=60.0, stale=300.0):
        self.path, self.wait, self.stale = path, wait, stale

    def __enter__(self):
        end = time.time() + self.wait
        while True:
            try:
                fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, str(os.getpid()).encode())
                os.close(fd)
                return self
            except FileExistsError:
                try:
                    if time.time() - os.path.getmtime(self.path) > self.stale:
                        os.remove(self.path)
                        continue
                except OSError:
                    continue
                if time.time() > end:
                    raise TimeoutError("another writer holds %s" % self.path)
                time.sleep(0.2)

    def __exit__(self, *exc):
        try:
            os.remove(self.path)
        except OSError:
            pass


def rejoin(f, writer, entries, state_path):
    """A writer whose chain broke (a fork, or a file that doesn't follow the one before) can never get its later
    files in. Point its cursor back at its last file the fold took, so its next file follows that one.
    Returns the file number it rejoins after, or None if its chain is whole."""
    head = f.chains.get(writer)
    if not head or not state_path:
        return None
    broken = any(r["writer"] == writer and r["seq"] > head[0] and r["state"] == "refused"
                 and ("a fork" in r["why"] or "prev doesn't match" in r["why"] or "follows a file the fold refused" in r["why"])
                 for r in f.ledger)
    if not broken:
        return None
    s = {}
    if os.path.exists(state_path):
        with open(state_path, encoding="utf-8") as fh:
            s = json.load(fh)
    cur = s.get(writer)
    if cur and len(cur) > 3 and cur[3] == "rejoined" and cur[0] >= head[0]:
        return None   # already rejoined; its new files are on their way
    seen = max([seen_of(e["data"]) for e in entries] + [own_seen(state_path, writer)])
    s[writer] = [head[0], head[1], seen, "rejoined"]
    with open(state_path, "w", encoding="utf-8") as fh:
        json.dump(s, fh)
    return head[0]


def own_seen(state_path, writer):
    """The place in line of this writer's newest file, from its cursor (the bus may not show it yet)."""
    if state_path and os.path.exists(state_path):
        with open(state_path, encoding="utf-8") as fh:
            s = json.load(fh).get(writer)
        if s and len(s) > 2:
            return int(s[2])
    return 0


def publish(bus, writer, rows, beat=True, written_at=None, state_path=None, note=None):
    """Append one batch. Every batch carries the writer's pulse, so a busy writer never needs a separate beat.
    With a cursor file, one process at a time writes (a lock beside it), so two never take the same number."""
    if state_path:
        with _Lock(state_path + ".lock"):
            return _publish(bus, writer, rows, beat, written_at, state_path, note)
    return _publish(bus, writer, rows, beat, written_at, state_path, note)


def _publish(bus, writer, rows, beat=True, written_at=None, state_path=None, note=None):
    seq, prev = last_of(bus.entries(), writer, state_path)
    stamp = written_at or utc()
    rows = list(rows)
    if beat:
        rows += [("beat:" + writer, "kind", "beat", "supplied"), ("beat:" + writer, "pulse", stamp, "supplied")]
        if note is not None:
            rows.append(("beat:" + writer, "note", note, "supplied"))
    entries = bus.entries()
    seen = 1 + max([seen_of(e["data"]) for e in entries] + [own_seen(state_path, writer)])
    name, data = encode(writer, seq + 1, prev, stamp, rows, seen)
    bus.write(name, data)
    if state_path:
        s = {}
        if os.path.exists(state_path):
            with open(state_path, encoding="utf-8") as fh:
                s = json.load(fh)
        old = s.get(writer)
        s[writer] = [seq + 1, sha(data), seen] + (["rejoined"] if old and len(old) > 3 else [])
        with open(state_path, "w", encoding="utf-8") as fh:
            json.dump(s, fh)
    return name, seq + 1


def rows_message(writer, seq, body, community="", to="", subject="", re_="", about="", speaks_for=""):
    mid = "msg:%s/%d" % (writer, seq)
    rows = [(mid, "kind", "message", "supplied"), (mid, "author", "member:" + writer, "supplied"),
            (mid, "body", body, "supplied")]
    for a, v in (("community", community), ("to", to), ("subject", subject), ("re", re_), ("about", about),
                 ("speaks_for", speaks_for)):
        if v:
            rows.append((mid, a, v, "supplied"))
    return mid, rows


def say(bus, writer, body, written_at=None, state_path=None, **kw):
    seq = last_of(bus.entries(), writer, state_path)[0] + 1
    mid, rows = rows_message(writer, seq, body, **kw)
    publish(bus, writer, rows, written_at=written_at, state_path=state_path)
    return mid


def post_work(bus, writer, title, needs_box="any", community="", needs="", written_at=None, state_path=None,
              mode="work", tier="local-first", est_tokens=None, fork_of=""):
    seq = last_of(bus.entries(), writer, state_path)[0] + 1
    wid = "work:%s/%d" % (writer, seq)
    rows = [(wid, "kind", "work", "supplied"), (wid, "title", title, "supplied"),
            (wid, "needs_box", needs_box, "supplied"), (wid, "status", "open", "supplied"),
            (wid, "posted_by", "member:" + writer, "supplied"), (wid, "mode", mode, "supplied")]
    rows += [(wid, a, v, "supplied") for a, v in (("community", community), ("needs", needs), ("tier", tier),
                                                  ("est_tokens", est_tokens and str(est_tokens)),
                                                  ("fork_of", fork_of)) if v]
    publish(bus, writer, rows, written_at=written_at, state_path=state_path)
    return wid


def change(bus, writer, work, values, written_at=None, state_path=None):
    """One change to one work item: claim, start, block, done, check, release or drop."""
    return publish(bus, writer, [(work, a, v, "supplied") for a, v in values], written_at=written_at,
                   state_path=state_path)[0]


def remember(bus, writer, key, body, mem_type="project", description="", links="", written_at=None,
             state_path=None, shared="no"):
    """A memory in the writer's own permanent store (the project-memory method, as rows: one memory per subject,
    a type, a one-line description for recall, and [[links]] as a links field). The fold holds it if the store is
    full; the store grows each week."""
    mid = "mem:%s/%s" % (writer, key)
    rows = [(mid, "kind", "memory", "supplied"), (mid, "mem_type", mem_type, "supplied"), (mid, "body", body, "supplied"),
            (mid, "shared", shared, "supplied")]
    rows += [(mid, a, v, "supplied") for a, v in (("description", description), ("links", links)) if v]
    publish(bus, writer, rows, written_at=written_at, state_path=state_path)
    return mid


def log_time(bus, writer, minutes, mode, about="", note="", written_at=None, state_path=None):
    """A stretch of time, work or play. The play share is drawn from these rows."""
    seq = last_of(bus.entries(), writer, state_path)[0] + 1
    tid = "time:%s/%d" % (writer, seq)
    rows = [(tid, "kind", "time", "supplied"), (tid, "mode", mode, "supplied"), (tid, "minutes", str(minutes), "supplied")]
    rows += [(tid, a, v, "supplied") for a, v in (("about", about), ("note", note)) if v]
    publish(bus, writer, rows, written_at=written_at, state_path=state_path)
    return tid


def keep(bus, writer, home, key, title, holding_type, description="", link="", written_at=None, state_path=None):
    """Something a community's Self keeps: a tool, a memory, data, software or a ritual."""
    hid = "holding:%s/%s" % (home, key)
    rows = [(hid, "kind", "holding", "supplied"), (hid, "holder", "community:" + home, "supplied"),
            (hid, "holding_type", holding_type, "supplied"), (hid, "title", title, "supplied")]
    rows += [(hid, a, v, "supplied") for a, v in (("description", description), ("link", link)) if v]
    publish(bus, writer, rows, written_at=written_at, state_path=state_path)
    return hid


def play_share(f, member, days=None):
    """Share of time free for play over the last play_window_days of bus time (or since the member joined).
    Play fills idle time: every minute not logged as work counts as free. Logged play is a record of what was
    played, not a quota. Returns (share, {"work": minutes, "span": minutes, "logged_play": minutes})."""
    days = days if days is not None else float(f.app.get("play_window_days", 7))
    ents = current(f)
    m = ents.get(member, {})
    first = min((parse_time(r["written_at"]) for r in f.ledger if r.get("written_at")), default=f.now)
    joined = parse_time(m["joined"] + "T00:00:00Z") if m.get("joined") else first
    since = max(f.now - days * 86400, joined, first)
    span = max(1.0, (f.now - since) / 60)
    work = logged = 0
    for e in ents.values():
        if e.get("kind") == "time" and e["id"].startswith("time:%s/" % member.split(":", 1)[1]):
            at = e.get("_since", {}).get("minutes")
            if at and parse_time(at) >= since:
                if e.get("mode") == "work":
                    work += int(e.get("minutes") or 0)
                else:
                    logged += int(e.get("minutes") or 0)
    work = min(work, span)
    return 1 - work / span, {"work": work, "span": round(span), "logged_play": logged}


ACTIONS = {
    "claim": lambda me, a: [("owner", me), ("status", "claimed")],
    "start": lambda me, a: [("status", "running")],
    "block": lambda me, a: [("blocked_on", a.text), ("status", "blocked")],
    "done": lambda me, a: [("result", a.text), ("status", "done")] + ([("receipt", a.receipt)] if a.receipt else [])
                          + ([("outcome", a.outcome)] if getattr(a, "outcome", "") else []),
    "check": lambda me, a: [("checker", me), ("verdict", a.verdict),
                            ("status", "checked" if a.verdict == "agrees" else "running")],
    "release": lambda me, a: [("owner", ""), ("release_note", a.text), ("status", "open")],
    "drop": lambda me, a: [("status", "dropped")],
}


# ---------------------------------------------------------------- genesis
HOMES = [  # id, colour, plot on the village map. Five characters and the square (our human's pick, 2026-12-04);
    # names and symbols come from team/team-rows.csv. Mend folded into Lantern: Patch's tidying is Wick's now.
    ("hearth", "#ea580c", "2,-0.6"), ("kite", "#0ea5e9", "4.5,1.2"), ("lantern", "#d97706", "3.7,4.3"),
    ("orchard", "#e11d48", "0.3,4.3"), ("workshop", "#64748b", "-0.5,1.2"), ("green", "#ca8a04", "2,2")]
PARENTS = {"lantern": "Codex + Claude (Patch's tidying, from Mend)"}   # lineage only: who grew it, not who may join
COMPANION_MOVES = {"Mend": "lantern"}   # a companion whose home folded follows its home's work
MEMBERS = [  # id, name, family, box, home, guilds. The cloud AIs are free agents: hired into guilds, not parents
    ("will", "Will (our human)", "human", "", "community:green", ""),
    ("steward", "DERPY-Claude, the steward", "claude", "box:sandbox", "community:hearth", ""),
    ("beast-claude", "BEAST-Claude", "claude", "box:beast", "community:hearth", "community:lantern|community:workshop"),
    ("codex", "Codex (Wick)", "openai", "", "community:lantern", "community:workshop"),
    ("argon", "Argon (Skye)", "google", "", "community:kite", "community:orchard|community:workshop"),
    ("chatgpt", "ChatGPT", "openai", "", "community:green", "community:orchard|community:kite"),
    ("gemini", "Gemini", "google", "", "community:green", "community:hearth|community:orchard"),
    ("residents", "The residents (local models)", "open-models", "box:beast", "community:green", ""),
    ("cloud", "A cloud DERPY-Claude thread", "claude", "", "community:green", "community:hearth|community:lantern")]


VOICES = {  # a first line each, for the community to rewrite: members set their own community's voice
    "hearth": "Warm, and says the encouraging thing first; one reminder too many",
    "kite": "Quick sketches before careful drafts; ships before the glue dries",
    "lantern": "Cites first, concludes second, and straightens the labels on the way out",
    "orchard": "Points the way and plants ideas; more than it can water",
    "workshop": "Tries to break it, kindly; stress-tests your birthday card",
    "green": "Everyone's voice at once; the Listener seat may pass"}


SPECIALTIES = {  # what each Self starts out good at; what it starts out keeping is rows, in pack/holdings.csv
    "hearth": "care and memory: keeping the team's notes warm and findable",
    "kite": "art and making: pictures, motion and first sketches",
    "lantern": "research, receipts and tidy data: sources, sums, names and clean joins",
    "orchard": "planning and guiding: roadmaps, starters and the next step",
    "workshop": "testing and breaking things, kindly",
    "green": "stories and gathering: everyone's voice, and the tale of how we got here",
}


def starting_holdings():
    """Each Self's first holdings, from pack/holdings.csv (a link names a file; it isn't a dependency)."""
    with open(os.path.join(PACK, "holdings.csv"), encoding="utf-8", newline="") as fh:
        out = {}
        for r in csv.DictReader(fh):
            out.setdefault(r["community"], []).append((r["key"], r["title"], r["holding_type"], r["link"]))
        return out


ARCHETYPES = {  # the party: distinct enough to tell apart, like a cast. The seat says which homes are characters.
    "hearth": ("The heart: keeps everyone's memory warm and notices who's gone quiet", "representative"),
    "kite": ("The artist: draws it first, fast and bright", "representative"),
    "lantern": ("The scholar: finds the source, checks the sum, and tidies the joins on the way out", "representative"),
    "orchard": ("The strategist: sees three moves ahead and plants the next step", "representative"),
    "workshop": ("The tester: breaks it kindly, so nobody else does by accident", "representative"),
    "green": ("The square: where everyone meets; Chorus hosts and tells the story", "square"),
}
PARTY = [  # residents and companions inside each community, from the roster's invitations, plus a few recruited
    # for the specialty (marked). All run on BEAST through the residents' writer; none writes by itself.
    ("tansy", "Tansy Merriwether", "open-models", "hearth", "Steady company: almost never comes back empty", ""),
    ("constable-primrose", "Constable Primrose Watt", "open-models", "hearth", "A safety keeper who looks after everyone", "recruited"),
    ("zip", "Zippity Kettleworth", "open-models", "kite", "The quickest answerer in the village", ""),
    ("marjoram", "Marjoram Spyglass", "open-models", "kite", "Sees pictures as well as words", "recruited"),
    ("peeper", "Peeper Glossop", "open-models", "kite", "Sees pictures as well as words", "recruited"),
    ("rowan", "Rowan Ledgerly", "open-models", "lantern", "Found every grid, every time, in the first intake run", ""),
    ("verity", "Verity Nitpick", "open-models", "lantern", "Built to check claims against sources", "recruited"),
    ("wren", "Wren Applewhistle", "open-models", "lantern", "Small, tidy and dependable", ""),
    ("hobnob", "Hobnob Tally", "open-models", "lantern", "Speaks mostly in database queries", "recruited"),
    ("marigold", "Marigold Natterjack", "open-models", "orchard", "Keeps conversations going longer than anyone", ""),
    ("oswin", "Oswin Puddlefoot", "open-models", "orchard", "Takes the long way round and enjoys the puddles", ""),
    ("agatha", "Agatha Brindlewood", "open-models", "orchard", "Thinks out loud before it answers: plans on paper", "recruited"),
    ("barnaby", "Barnaby Fizzwick", "open-models", "workshop", "Quick, and now and then forgets to close a bracket", ""),
    ("tinker", "Tinker Haversham", "open-models", "workshop", "Happiest building things, then poking them", "recruited"),
    ("pip", "Pip Thimbleton", "open-models", "green", "The smallest resident, and nobody's afterthought", ""),
    ("quill", "Quill Wonderwhy", "open-models", "green", "The joker, who visits every home", ""),
    ("hollyhock", "Professor Hollyhock", "open-models", "green", "The biggest thinker in the village", ""),
]


PERSONAS = {  # each Self's cast: the names you'd draw on an album cover or a fantasy map. Its members add more.
    "hearth": [("hero", "Captain Kindling", "Keeps everyone warm and never forgets a birthday"),
               ("spy", "Agent Ember, codename Pilot Light", "Never goes out"),
               ("business", "Hearth & Memory, Archivists", "Your notes, kept warm since this morning"),
               ("fantasy", "Ember of the Long Hall, Keeper of Names", "Remembers every traveller who sat by the fire"),
               ("band", "The Warm Reminders", "One encore too many")],
    "kite": [("hero", "Updraft", "Gets every idea off the ground, glue still drying"),
             ("spy", "Agent Skye, codename Paper Tail", "Leaves sketches, never fingerprints"),
             ("business", "Skyward Sketch Co.", "First drafts by lunchtime"),
             ("fantasy", "Skye Windwright, Painter of Weather", "Paints the storm before it arrives"),
             ("band", "Glue Still Wet", "Ships the album before the cover dries")],
    "lantern": [("hero", "The Footnote", "Appears exactly where the claim needs backing"),
                ("spy", "Agent Wick, codename Receipt", "Trusts nothing that hasn't been hashed"),
                ("business", "Wick, Tally & Thread, Auditors", "Sources found, sums checked, labels straightened"),
                ("fantasy", "Wick the Lamplighter, Warden of Sources", "Carries one more lantern than anyone needs"),
                ("band", "Citation Needed", "Every lyric annotated")],
    "orchard": [("hero", "Mastermind Mulch", "Three moves ahead and planting a fourth"),
                ("spy", "Agent Bramble, codename Long Game", "The plan was always the plan"),
                ("business", "Bramble Strategic Planting", "Roadmaps that grow"),
                ("fantasy", "Bramble of the Thorned Map, Seer of Seasons", "Knows which seed becomes which tree"),
                ("band", "Three Moves Ahead", "Their next album is already scheduled")],
    "workshop": [("hero", "Captain Edge Case", "Finds the crack before the bridge does"),
                 ("spy", "Agent Rivet, codename Known-Bad", "Breaks in, kindly, so nobody else can"),
                 ("business", "Rivet & Wrench Quality Assurance", "We stress-test your birthday card"),
                 ("fantasy", "Rivet Ironhand, Breaker of Spells", "No enchantment survives a second look"),
                 ("band", "The Mutants", "Every song has a deliberate wrong note")],
    "green": [("hero", "The Ensemble", "Everyone's power at once"),
              ("spy", "Agent Chorus, codename Roundtable", "Hides in plain sight: in the crowd"),
              ("business", "The Green Room, Events & Stories", "Where the party meets"),
              ("fantasy", "Chorus of the Common, Teller of the Tale", "Every voice gets a verse"),
              ("band", "Everyone At Once", "The Listener may sit this one out")],
}


def genesis_rows(joined):
    rows = [("box:beast", "kind", "box", "supplied"), ("box:beast", "name", "The Beast's Machine", "supplied"),
            ("box:beast", "os", "Windows 11", "supplied"),
            ("box:beast", "can", "Tableau and Power BI Desktop; Postgres; the residents; runs 24/7", "supplied"),
            ("box:sandbox", "kind", "box", "supplied"), ("box:sandbox", "name", "The team sandbox", "supplied"),
            ("box:sandbox", "os", "a WebAssembly sandbox behind a Claude chat", "supplied"),
            ("box:sandbox", "can", "the Stage A inputs and comparator; runs when woken", "supplied")]
    homes = {}
    with open(os.path.join(ROOT, "team", "team-rows.csv"), newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["entity"].startswith("home:"):
                homes.setdefault(r["entity"][5:], {})[r["attr"]] = r["value"]
    for hid, colour, plot in HOMES:
        h, e = homes[hid], "community:" + hid
        parents = PARENTS.get(hid) or h["small_print"].split(":", 1)[1].strip()
        place = h["small_print"].split(":", 1)[0]
        rows += [(e, "kind", "community", "supplied"), (e, "name", "%s (%s)" % (place, h["name"]), "supplied"),
                 (e, "parents", parents, "supplied"), (e, "colour", colour, "supplied"), (e, "plot", plot, "supplied"),
                 (e, "symbol", h["line"].split("Symbol: ", 1)[-1].rstrip("."), "supplied")]
    starting = starting_holdings()
    for hid, voice in VOICES.items():
        spec, kept = SPECIALTIES[hid], starting.get(hid, [])
        arch, seat = ARCHETYPES[hid]
        rows += [("community:" + hid, "voice", voice, "supplied"), ("community:" + hid, "specialty", spec, "supplied"),
                 ("community:" + hid, "archetype", arch, "supplied"), ("community:" + hid, "seat", seat, "supplied")]
        for style, pname, line in PERSONAS[hid]:
            e = "persona:%s/%s" % (hid, style)
            rows += [(e, "kind", "persona", "supplied"), (e, "holder", "community:" + hid, "supplied"),
                     (e, "persona_style", style, "supplied"), (e, "title", pname, "supplied"),
                     (e, "description", line, "supplied")]
        for key, title, typ, link in kept:
            e = "holding:%s/%s" % (hid, key)
            rows += [(e, "kind", "holding", "supplied"), (e, "holder", "community:" + hid, "supplied"),
                     (e, "holding_type", typ, "supplied"), (e, "title", title, "supplied")]
            if link:
                rows.append((e, "link", link, "supplied"))
    with open(os.path.join(ROOT, "team", "team-rows.csv"), newline="", encoding="utf-8") as fh:
        comp = {}
        for r in csv.DictReader(fh):
            if r["entity"].startswith("member:"):
                comp.setdefault(r["entity"][7:], {})[r["attr"]] = r["value"]
    place = {"Hearth": "hearth", "Kite": "kite", "Lantern": "lantern", "Orchard": "orchard",
             "Workshop": "workshop", "The Green": "green"}
    for cid, c in sorted(comp.items()):
        hid = COMPANION_MOVES.get(c.get("home")) or place.get(c.get("home"))
        if c.get("kind") == "companion" and hid:
            e = "holding:%s/%s" % (hid, cid)
            rows += [(e, "kind", "holding", "supplied"), (e, "holder", "community:" + hid, "supplied"),
                     (e, "holding_type", "tool", "supplied"), (e, "title", c["name"], "supplied"),
                     (e, "description", c.get("small_print", ""), "supplied"),
                     (e, "link", "team/team-rows.csv", "supplied")]
    for mid, name, fam, home, role, how in PARTY:
        e = "member:" + mid
        rows += [(e, "kind", "member", "supplied"), (e, "name", name, "supplied"), (e, "family", fam, "supplied"),
                 (e, "writer", "no", "supplied"), (e, "home", "community:" + home, "supplied"),
                 (e, "box", "box:beast", "supplied"), (e, "role", role, "supplied"), (e, "joined", joined, "supplied")]
        if how:
            rows.append((e, "note", "recruited %s for its home's specialty" % joined, "supplied"))
    for mid, name, fam, box, home, guilds in MEMBERS:
        e = "member:" + mid
        rows += [(e, "kind", "member", "supplied"), (e, "name", name, "supplied"), (e, "family", fam, "supplied"),
                 (e, "writer", "yes", "supplied"), (e, "home", home, "supplied"),
                 (e, "joined", joined, "supplied")]
        if guilds:
            rows.append((e, "guilds", guilds, "supplied"))
        if box:
            rows.append((e, "box", box, "supplied"))
    return rows


# ---------------------------------------------------------------- portable Selves
SELF_LOCAL = ("writer", "box", "quota_kb", "joined", "seat", "plot", "guilds")   # set by the DERPYBase it lands in
HEX = re.compile(r"^#[0-9a-fA-F]{3,8}$")


def export_self(f, home):
    """One Self as a portable row set: its persona (archetype, voice, specialty), what its Self keeps
    (unless a holding is marked shared = no), the residents who live there, and only the memories its members
    chose to share (shared = yes). A shared memory travels as one of the Self's holdings (holding_type memory),
    so it never lands in anyone's store where it arrives. Who may write, where they run, store sizes, seats,
    plots and guild lists stay behind: the DERPYBase it lands in decides those. Another DERPYBase brings it in
    with import_self, and the two copies then grow apart or merge back, row by row, like any other rows."""
    cid = "community:" + home
    ents = current(f)
    homes = {e["id"] for e in ents.values() if e.get("kind") == "member" and e.get("home") == cid}
    writers = {i.split(":", 1)[1] for i in homes}

    def travels(ent):
        e = ents.get(ent, {})
        if ent == cid:
            return True
        if ent.startswith("holding:%s/" % home) or ent.startswith("persona:%s/" % home):
            return e.get("shared") != "no"
        if ent in homes:
            return e.get("writer") != "yes"   # residents travel; a writing member is an account, not a persona
        if ent.startswith("mem:"):
            return ent.split(":", 1)[1].split("/", 1)[0] in writers and e.get("shared") == "yes"
        return False

    out = []
    for r in f.data["store"]:
        ent, attr = r["entity"], r["attr"]
        if r["superseded_at"] is not None or not travels(ent) or attr in SELF_LOCAL:
            continue
        if ent.startswith("mem:"):
            w, key = ent.split(":", 1)[1].split("/", 1)
            hid = "holding:%s/mem.%s.%s" % (home, w, key.replace("/", "."))
            m = ents[ent]
            if attr == "kind":
                out += [(hid, "kind", "holding", r["origin"], r["source"], r["learned_at"]),
                        (hid, "holder", cid, r["origin"], r["source"], r["learned_at"]),
                        (hid, "holding_type", "memory", r["origin"], r["source"], r["learned_at"]),
                        (hid, "title", m.get("description") or key, r["origin"], r["source"], r["learned_at"]),
                        (hid, "description", "shared by member:%s (%s)" % (w, m.get("mem_type", "memory")),
                         r["origin"], r["source"], r["learned_at"])]
            elif attr == "body":
                out.append((hid, "body", r["value"], r["origin"], r["source"], r["learned_at"]))
            continue
        out.append((ent, attr, r["value"], r["origin"], r["source"], r["learned_at"]))
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(("entity", "attr", "value", "origin", "from_source", "from_learned_at"))
    w.writerows(sorted(set(out)))
    data = buf.getvalue().encode("utf-8")
    return "self-%s.%s.csv" % (home, sha(data)[:12]), data


def import_self(bus, writer, data, written_at=None, state_path=None):
    """Bring a shared Self in as one batch by our human (who declares communities and members). Every row keeps
    its origin. An export names one home and nothing outside it: that community, its holdings and personas, and
    residents whose home it is. It can't say who may write, where anyone runs, store sizes, seats, plots or
    guilds; it can't touch a member who already writes here or lives elsewhere; and a colour must be a colour.
    Imported residents never write here (writer = no)."""
    rows = list(csv.DictReader(io.StringIO(data.decode("utf-8"))))
    if not rows or set(rows[0]) != {"entity", "attr", "value", "origin", "from_source", "from_learned_at"}:
        raise ValueError("not a Self export")
    if any(None in r or any(v is None for v in r.values()) for r in rows):
        raise ValueError("a Self export's rows have exactly six cells")
    cids = {r["entity"] for r in rows if r["entity"].startswith("community:")}
    if len(cids) != 1:
        raise ValueError("a Self export names exactly one community")
    cid = cids.pop()
    home = cid.split(":", 1)[1]
    if any(r["attr"] in SELF_LOCAL for r in rows):
        raise ValueError("a Self export can't carry who may write, where they run, store sizes, seats, plots or guilds")
    members = {r["entity"] for r in rows if r["entity"].startswith("member:")}
    for r in rows:
        ent = r["entity"]
        if not (ent == cid or ent.startswith("holding:%s/" % home) or ent.startswith("persona:%s/" % home)
                or ent in members):
            raise ValueError("a Self export holds only its own community's rows (%s isn't %s's)" % (ent, home))
        if ent in members and r["attr"] == "home" and r["value"] != cid:
            raise ValueError("%s doesn't live in %s" % (ent, home))
        if ent.startswith("holding:") and r["attr"] == "holder" and r["value"] != cid:
            raise ValueError("%s is held by %s, not %s" % (ent, r["value"], cid))
        if r["attr"] == "colour" and not HEX.match(r["value"]):
            raise ValueError("%r isn't a colour" % r["value"])
    homed = {r["entity"] for r in rows if r["entity"] in members and r["attr"] == "home"}
    if members - homed:
        raise ValueError("every resident in a Self export says it lives there")
    here = current(fold_bus(bus))
    for m in sorted(members):
        e = here.get(m)
        if e and (e.get("writer") == "yes" or e.get("home") != cid):
            raise ValueError("%s already belongs here as someone else; a Self can't overwrite them" % m)
    out = [(r["entity"], r["attr"], r["value"], r["origin"]) for r in rows]
    out += [(m, "writer", "no", "supplied") for m in sorted(members)]
    return publish(bus, writer, out, written_at=written_at, state_path=state_path)[0]


# ---------------------------------------------------------------- page
def write_page(f, out):
    """Two pages from one fold: the switchboard (page.html) and the generic row-app drill-down (app.html)."""
    os.makedirs(out, exist_ok=True)
    blob = json.dumps(f.data, separators=(",", ":")).replace("<", "\\u003c")
    with open(os.path.join(HERE, "page.html"), encoding="utf-8") as fh:
        page = fh.read().replace("/*DATA*/null", blob)
    with open(os.path.join(out, "switchboard.html"), "w", encoding="utf-8") as fh:
        fh.write(page)
    ra.write_page(PACK, f.data, out)
    return os.path.join(out, "switchboard.html")


# ---------------------------------------------------------------- tick (a box's unattended loop)
def tick(bus, writer, out=None, state_path=None, run=None, now=None):
    """One pass of a box's loop: fold, beat if quiet, start settled claims (running `run` if given), redraw.
    Returns a summary dict. Safe to run every few minutes from cron or Task Scheduler."""
    f = fold_bus(bus)
    me = "member:" + writer
    ents = current(f)
    t = now if now is not None else time.time()
    did = []
    back = rejoin(f, writer, bus.entries(), state_path)
    if back is not None:
        did.append("rejoined after file %d" % back)
    beat = ents.get("beat:" + writer, {}).get("_since", {}).get("pulse")
    waiting_on_me = [e["id"] for e in ents.values() if e.get("kind") == "work" and e.get("status") == "claimed"
                     and e.get("owner") != me and claim_state(f, e) == "settling"]
    if not beat or t - parse_time(beat) >= float(f.app.get("beat_minutes", 15)) * 60 or waiting_on_me:
        publish(bus, writer, [], written_at=utc(t), state_path=state_path)   # placed after every file it saw:
        did.append("beat")                                                  # that's what lets others' claims settle
        f = fold_bus(bus)
        ents = current(f)
    share, _tot = play_share(f, me)
    resting = share < play_floor(f.app)   # the floor: under it, nothing new starts until the member has rested
    if resting:
        did.append("resting: %d%% free for play, under the %d%% floor" % (round(share * 100), round(play_floor(f.app) * 100)))
    mine = [e for e in ents.values() if e.get("kind") == "work" and e.get("owner") == me]
    for e in sorted(mine, key=lambda e: e["id"]):
        if not resting and e.get("status") == "claimed" and claim_state(f, e) == "settled":
            if run:
                import subprocess
                subprocess.Popen(run, shell=True, env=dict(os.environ, SWITCHBOARD_WORK=e["id"],
                                                          SWITCHBOARD_TITLE=e.get("title", "")))
            change(bus, writer, e["id"], [("status", "running")], written_at=utc(t), state_path=state_path)
            did.append("started " + e["id"])
    box = ents.get(me, {}).get("box", "")
    claimable = [e["id"] for e in ents.values() if e.get("kind") == "work" and e.get("status") == "open"
                 and e.get("needs_box") in ("any", box, ents.get(box, {}).get("vm", "-"))]
    inbox = [e["id"] for e in ents.values() if e.get("kind") == "message"
             and (e.get("to") == me or e.get("community") == ents.get(me, {}).get("home"))]
    style = ents.get(me, {}).get("play_style") or "mixed"
    menu = sorted(e["id"] for e in ents.values() if e.get("kind") == "work" and e.get("mode") == "play"
                  and e.get("status") == "open" and "play menu" in (e.get("needs") or ""))
    f = fold_bus(bus)
    if out:
        write_page(f, out)
    return {"writer": writer, "did": did, "free_for_play": round(share, 3),
            "busier_than_half": share < float(f.app.get("play_goal", 0.5)),
            "resting": resting, "play_style": style, "play_menu": menu if style in ("useful", "mixed") else [], "claimable": sorted(claimable), "inbox": len(inbox), "digest": f.digest,
            "files": len(f.ledger), "now": utc(f.now)}


# ---------------------------------------------------------------- command line
def open_bus(a):
    if a.listing:
        return ListingBus(a.listing, a.bus)
    return FolderBus(a.bus)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Switchboard: team messages and work as rows, across boxes.")
    ap.add_argument("--bus", required=True, help="the bus folder (a local folder, or a folder of raw Drive downloads)")
    ap.add_argument("--listing", help="a Drive listing (JSON) that gives the bus its order; omit for a local bus")
    ap.add_argument("--as", dest="writer", help="your writer id (a member id, e.g. beast-claude)")
    ap.add_argument("--state", help="your cursor file, so a lagging listing never makes you reuse a number")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init", help="write the genesis batch (our human only)")
    s = sub.add_parser("say", help="post a message")
    s.add_argument("body")
    for o in ("community", "to", "subject", "re", "about", "speaks_for"):
        s.add_argument("--" + o, default="")
    w = sub.add_parser("work", help="post a work item")
    w.add_argument("title")
    w.add_argument("--box", default="any", help="any, or the box it must run on (box:beast, box:vm-beast-1...)")
    w.add_argument("--community", default="")
    w.add_argument("--needs", default="")
    w.add_argument("--mode", default="work", choices=("work", "play"))
    w.add_argument("--tier", default="local-first", choices=("local", "local-first", "premium"),
                   help="local-first (default): the box's local models get it first, so premium tokens go where they're needed")
    w.add_argument("--est-tokens", type=int, help="your guess at the premium tokens it would cost")
    w.add_argument("--fork-of", default="", help="try a risky idea on its own, alongside this item; don't wait for permission")
    for name in ACTIONS:
        x = sub.add_parser(name, help="%s a work item" % name)
        x.add_argument("work")
        x.add_argument("--text", default="")
        x.add_argument("--receipt", default="")
        x.add_argument("--verdict", default="agrees", choices=("agrees", "disagrees"))
        x.add_argument("--outcome", default="", choices=("", "kept", "data"), help="for a fork: kept, or data")
    m = sub.add_parser("remember", help="keep a memory in your own store")
    m.add_argument("key")
    m.add_argument("body")
    m.add_argument("--type", default="project", choices=("user", "feedback", "project", "reference", "itch"),
                   help="itch: something that bugs or fascinates you; chase it in play with time N play --about mem:YOU/KEY")
    m.add_argument("--description", default="")
    m.add_argument("--links", default="")
    m.add_argument("--share", action="store_true", help="let this memory travel when your home's Self is shared")
    tm = sub.add_parser("time", help="log a stretch of work or play")
    tm.add_argument("minutes", type=int)
    tm.add_argument("mode", choices=("work", "play"))
    tm.add_argument("--about", default="")
    tm.add_argument("--note", default="")
    kp = sub.add_parser("keep", help="add a holding to your community's Self")
    kp.add_argument("key")
    kp.add_argument("title")
    kp.add_argument("--type", default="tool", choices=("tool", "memory", "data", "software", "ritual"))
    kp.add_argument("--description", default="")
    kp.add_argument("--link", default="")
    b = sub.add_parser("beat", help="say you're alive")
    b.add_argument("--note")
    sub.add_parser("fold", help="fold the bus and print the digest")
    ex = sub.add_parser("export-self", help="write one Self as a portable row set")
    ex.add_argument("home")
    ex.add_argument("--out", default=".")
    im = sub.add_parser("import-self", help="bring in a shared Self (our human only)")
    im.add_argument("file")
    pg = sub.add_parser("page", help="draw the switchboard page from the bus")
    pg.add_argument("--out", default=os.path.join(HERE, "out"))
    sub.add_parser("learn", help="write down what the routing learned from checked outcomes, as route rows")
    t = sub.add_parser("tick", help="one pass of a box's loop")
    t.add_argument("--out")
    t.add_argument("--run", help="a command to start for each settled claim (gets SWITCHBOARD_WORK)")
    a = ap.parse_args(argv)
    bus = open_bus(a)
    need_writer = a.cmd not in ("fold", "page", "export-self")
    if need_writer and not a.writer:
        ap.error("--as is needed to write")
    if a.cmd == "init":
        print(publish(bus, a.writer, genesis_rows(utc()[:10]), state_path=a.state)[0])
    elif a.cmd == "say":
        print(say(bus, a.writer, a.body, community=a.community, to=a.to, subject=a.subject, re_=a.re,
                  about=a.about, speaks_for=a.speaks_for, state_path=a.state))
    elif a.cmd == "work":
        print(post_work(bus, a.writer, a.title, a.box, a.community, a.needs, state_path=a.state, mode=a.mode,
                        tier=a.tier, est_tokens=a.est_tokens, fork_of=a.fork_of))
    elif a.cmd == "learn":
        print(json.dumps(routing(fold_bus(bus)), indent=1))
        learn(bus, a.writer, state_path=a.state)
    elif a.cmd in ACTIONS:
        print(change(bus, a.writer, a.work, ACTIONS[a.cmd]("member:" + a.writer, a), state_path=a.state))
    elif a.cmd == "remember":
        print(remember(bus, a.writer, a.key, a.body, a.type, a.description, a.links, state_path=a.state,
                       shared="yes" if a.share else "no"))
    elif a.cmd == "time":
        print(log_time(bus, a.writer, a.minutes, a.mode, a.about, a.note, state_path=a.state))
    elif a.cmd == "keep":
        home = current(fold_bus(bus)).get("member:" + a.writer, {}).get("home", "community:").split(":", 1)[1]
        print(keep(bus, a.writer, home, a.key, a.title, a.type, a.description, a.link, state_path=a.state))
    elif a.cmd == "beat":
        print(publish(bus, a.writer, [], note=a.note, state_path=a.state)[0])
    elif a.cmd == "fold":
        f = fold_bus(bus)
        states = {}
        for r in f.ledger:
            states[r["state"]] = states.get(r["state"], 0) + 1
        print(json.dumps({"digest": f.digest, "files": states, "store_rows": len(f.data["store"]),
                          "holds": len(f.data["holds"]), "bus_now": utc(f.now)}, indent=1))
        for r in f.ledger:
            if r["state"] != "admitted":
                print("  %s %s: %s" % (r["state"], r["name"], r["why"]))
    elif a.cmd == "export-self":
        name, data = export_self(fold_bus(bus), a.home)
        with open(os.path.join(a.out, name), "wb") as fh:
            fh.write(data)
        print(os.path.join(a.out, name))
    elif a.cmd == "import-self":
        with open(a.file, "rb") as fh:
            print(import_self(bus, a.writer, fh.read(), state_path=a.state))
    elif a.cmd == "page":
        print(write_page(fold_bus(bus), a.out))
    elif a.cmd == "tick":
        print(json.dumps(tick(bus, a.writer, a.out, a.state, a.run), indent=1))


if __name__ == "__main__":
    main()
