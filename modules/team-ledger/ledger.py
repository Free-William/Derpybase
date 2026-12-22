#!/usr/bin/env python3
"""Team ledger: one roster, who did what on every task, and usage for the three cloud AIs. All rules are rows.

    python3 modules/team-ledger/ledger.py fetch --out PULLS.json          # GitHub pull requests (gh api)
    python3 modules/team-ledger/ledger.py build --team TEAM_FOLDER [--pulls PULLS.json] --out DIR
    python3 modules/team-ledger/ledger.py sample                            # rebuild the synthetic sample views
    python3 modules/team-ledger/ledger.py check DIR                         # L1-L9 on built views

The roster folds every box and surface into its member: Codex on BEAST, Codex on DERPY and the web chat are all
ChatGPT; Antigravity is Gemini; Claude Code on either box and the project threads are Claude. A box is where a
contribution happened, never who made it. Real views name who did what, so they are built into the team folder
(private) and never committed: the repository carries only the synthetic sample (sample/, docs/33).
"""
import argparse, csv, glob, json, os, re, subprocess, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ROWS = os.path.join(HERE, "rows")
KINDS = ("human", "cloud-ai", "machine", "community", "local-model", "tool", "code")
BY_ITSELF = ("human", "cloud-ai", "machine")  # who a contribution is credited to; everyone else counts as the machine it ran on


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows, cols):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow(r)


def rows(name):
    return read_csv(os.path.join(ROWS, name))


# ---------------------------------------------------------------- roster
def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def roster(root=ROOT):
    """members.csv plus the imports (homes, local models, companions), and the alias table, cloud personas folded in."""
    members = {m["member"]: dict(m) for m in rows("members.csv")}
    aliases = {a["alias"]: dict(a) for a in rows("aliases.csv")}
    fams = rows("families.csv")
    for imp in rows("imports.csv"):
        path = os.path.join(root, imp["source"])
        if not os.path.exists(path):
            continue
        ents = defaultdict(dict)
        for r in read_csv(path):
            if r["entity"].startswith(imp["entity_prefix"]):
                ents[r["entity"]].setdefault(r["attr"], r["value"])
        for ent, a in sorted(ents.items()):
            if a.get("kind") != imp["kind_in"]:
                continue
            key = ent.split(":", 1)[1]
            if imp["kind_out"] == "alias":
                fam = next((f for f in fams if re.search(f["match"], a.get("small_print", ""))), None)
                if fam and key not in aliases:
                    aliases[key] = {"alias": key, "member": fam["member"], "box": "", "surface": a.get("name", key)}
                continue
            if imp["kind_out"] == "community":
                mid = slug(a.get("name", key))
                members.setdefault(mid, {"member": mid, "kind": "community", "family": "",
                                         "name": a.get("name", key), "line": a.get("line", "")})
                aliases.setdefault(key, {"alias": key, "member": mid, "box": "", "surface": "home"})
                continue
            mid = slug(a.get("short") or key)
            if mid in members:
                mid = key
            members.setdefault(mid, {"member": mid, "kind": imp["kind_out"], "family": "",
                                     "name": a.get("short") or a.get("name", key),
                                     "line": (a.get("small_print", "") + ": " + a.get("line", "")).strip(": ")})
            if key != mid:
                aliases.setdefault(key, {"alias": key, "member": mid, "box": "", "surface": ""})
            tag = a.get("small_print", "")
            if imp["kind_out"] == "local-model" and re.fullmatch(r"[\w.\-]+:[\w.\-]+", tag):
                aliases.setdefault(tag.lower(), {"alias": tag.lower(), "member": mid, "box": "", "surface": "local"})
    for r in rows("machines.csv"):
        members.setdefault(r["machine"], {"member": r["machine"], "kind": "machine", "family": "", "name": r["name"],
                                          "line": r["line"]})
    for m in members.values():
        aliases.setdefault(m["member"], {"alias": m["member"], "member": m["member"], "box": "", "surface": ""})
    return members, aliases


class Who:
    """Resolve a writer string ('codex-derpy', 'antigravity on derpy', 'codex on beast (judge)') to member + box."""

    SUFFIX_KINDS = ("cloud-ai", "human")

    def __init__(self, aliases, members=None):
        self.aliases = aliases
        kinds = {k: m["kind"] for k, m in (members or {}).items()}
        # file-name endings are matched only against people and the cloud AIs: a post ending "-patch" is a patch, not
        # Mend's Patch, and one ending "-derpy" names a box, not a writer
        self.by_len = sorted((al for al, a in aliases.items() if a["box"] or kinds.get(a["member"]) in self.SUFFIX_KINDS)
                             if members else aliases, key=len, reverse=True)
        self.by_len = [al for al in self.by_len if not members or kinds.get(aliases[al]["member"]) in self.SUFFIX_KINDS]

    def exact(self, s):
        s = slug(s)
        a = self.aliases.get(s)
        return (a["member"], a["box"], a["surface"]) if a else None

    def phrase(self, s):
        m = re.match(r"\s*([a-z][a-z0-9.\-]*) on ([a-z]+)\b", s, re.I)
        if m:
            hit = self.exact(m.group(1) + "-" + m.group(2)) or self.exact(m.group(1))
            if hit:
                return hit[0], m.group(2).lower(), hit[2]
        return self.exact(s)

    def suffix(self, name):
        """The writer at the end of a team-folder file name (longest alias that ends it)."""
        n = slug(name)
        for al in self.by_len:
            if n == al or n.endswith("-" + al):
                a = self.aliases[al]
                return a["member"], a["box"], a["surface"], al
        return None


# ---------------------------------------------------------------- tasks and roles
TASK_RULES = None


def task_rules():
    global TASK_RULES
    if TASK_RULES is None:
        TASK_RULES = [(r["kind"], re.compile(r["pattern"]), r["task"]) for r in rows("task_ids.csv")]
    return TASK_RULES


def tasks_in(text):
    out = []
    for kind, rx, fmt in task_rules():
        for m in rx.finditer(text or ""):
            g = next(x for x in m.groups() if x)
            t = fmt.format(g.upper() if kind in ("challenge", "bounty", "process") else str(int(g)) if g.isdigit() else g)
            if t not in out:
                out.append(t)
    return out


ROLE_RULES = None


def role_of(text):
    global ROLE_RULES
    if ROLE_RULES is None:
        ROLE_RULES = [(r["role"], re.compile(r["pattern"])) for r in sorted(rows("roles.csv"), key=lambda r: int(r["order"]))]
    for role, rx in ROLE_RULES:
        if rx.search(text or ""):
            return role
    return "reported"


# ---------------------------------------------------------------- sources
def from_pulls(pulls, who):
    out, titles, links = [], {}, []
    for p in pulls:
        n = p["number"]
        task = "PR %d" % n
        body = p.get("body") or ""
        ref = (p.get("head") or {}).get("ref", "")
        titles[task] = p.get("title", "")
        m = re.search(r"Published by ([a-z0-9-]+) on ([a-z0-9-]+)", body)
        hit = None
        if m:
            hit = who.exact(m.group(1) + "-" + m.group(2)) or who.exact(m.group(1))
            hit = hit and (hit[0], m.group(2), hit[2])
        if not hit and ref.startswith("box/"):
            hit = who.exact(ref.split("/")[1])
        if not hit and (ref.startswith("claude/") or "claude-projects-attribution" in body or "Claude Code" in body):
            hit = ("claude", "cloud", "project thread")
        if not hit:
            hit = ("claude", "cloud", "project thread") if "claude.ai/code" in body else ("unknown", "", "")
        state = "merged" if p.get("merged_at") else p.get("state", "")
        out.append({"at": p.get("created_at", ""), "member": hit[0], "box": hit[1], "surface": hit[2], "task": task,
                    "role": "built", "what": p.get("title", "")[:200], "source": "pulls", "ref": p.get("html_url", ""),
                    "bytes": "", "state": state})
        if p.get("merged_at"):
            out.append({"at": p["merged_at"], "member": "ci", "box": "github", "surface": "Actions", "task": task,
                        "role": "tested", "what": "checks ran before the merge", "source": "pulls",
                        "ref": p.get("html_url", ""), "bytes": "", "state": "merged"})
        for t in tasks_in(p.get("title", "")):
            if t != task:
                links.append({"task": task, "part_of": t, "source": "pulls"})
    return out, titles, links


def from_files(listing, who):
    """listing rows: folder, name, bytes, mtime, head (ledger.py list makes it, or read the folder directly)."""
    out = []
    for r in listing:
        stem = re.sub(r"\.(md|csv|py|json|zip|png|txt|js|html)$", "", r["name"], flags=re.I)
        stem = re.sub(r"\.(cases|steps|programs|seal|replay|rows)$", "", stem)
        when = r.get("at") or ""
        if not when and r.get("mtime"):
            import datetime
            when = datetime.datetime.fromtimestamp(int(r["mtime"]), datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        mm = re.match(r"(\d{4}-\d{2}-\d{2})-(.*)", stem)
        body = mm.group(2) if mm else stem
        text = body.replace("-", " ") + " " + (r.get("head") or "")
        tasks = tasks_in(text) or ["post: " + body[:60]]
        m2 = re.match(r"(.+?)-to-([a-z0-9]+(?:-(?:beast|derpy|cloud))?)(?:-|$)", body)
        writer = None
        if m2:
            writer = who.suffix(m2.group(1)) or who.exact(m2.group(1).split("-")[0])
        writer = writer or who.suffix(body)
        if not writer:
            continue
        role = role_of(text)
        if m2 and role == "reported":
            role = "handed off"
        for t in tasks[:3]:
            out.append({"at": when, "member": writer[0], "box": writer[1], "surface": writer[2], "task": t, "role": role,
                        "what": (r.get("head") or body)[:200], "source": "files", "ref": r["folder"] + "/" + r["name"],
                        "bytes": r.get("bytes", ""), "state": ""})
        if m2:
            to = who.exact(m2.group(2)) or who.exact(m2.group(2).split("-")[0])
            if to and to[0] != writer[0]:
                for t in tasks[:3]:
                    out.append({"at": when, "member": to[0], "box": to[1], "surface": to[2], "task": t,
                                "role": "received", "what": (r.get("head") or body)[:200], "source": "files",
                                "ref": r["folder"] + "/" + r["name"], "bytes": "", "state": ""})
    return out


def from_bus(text, who):
    out = []
    for m in re.finditer(r"^- (\d{4}-\d{2}-\d{2}) (\d{2}:\d{2})\s+(.+?)(?=^- \d{4}-|\Z)", text, re.M | re.S):
        day, hm, body = m.groups()
        head, _, rest = body.partition(":")
        w = who.phrase(head)
        if not w:
            continue
        if w[0] == "team-sync" and "new in the team folder" in rest:
            continue  # the post itself is counted from the folder; the notice is plain code relaying it
        tasks = tasks_in(rest)
        if not tasks:
            continue
        role = role_of(rest.strip())
        for t in tasks[:4]:
            out.append({"at": "%sT%s:00Z" % (day, hm), "member": w[0], "box": w[1], "surface": w[2], "task": t,
                        "role": role, "what": " ".join(rest.split())[:200], "source": "bus", "ref": "Process/BUS.md",
                        "bytes": str(len(body.encode("utf-8"))), "state": ""})
    return out


def from_challenges(chal, who):
    out, titles = [], {}
    for c in chal:
        task = c["id"]
        titles[task] = c.get("target", "")
        for b in re.split(r"[|;,]", c.get("built_by", "")):
            w = who.phrase(b.strip()) if b.strip() else None
            if w:
                out.append({"at": "", "member": w[0], "box": w[1], "surface": w[2], "task": task, "role": "built",
                            "what": c.get("target", "")[:200], "source": "challenges", "ref": "Process/CHALLENGES.csv",
                            "bytes": "", "state": c.get("status", "")})
        for part in re.split(r";", c.get("taken_by", "")):
            part = part.strip()
            if not part:
                continue
            w = who.phrase(part)
            if not w:
                continue
            rm = re.search(r"\(([^)]+)\)", part)
            label = (rm.group(1) if rm else "challenger").lower()
            role = "judged" if "judge" in label else "challenged" if "challeng" in label else role_of(label)
            out.append({"at": "", "member": w[0], "box": w[1], "surface": w[2], "task": task, "role": role,
                        "what": label, "source": "challenges", "ref": "Process/CHALLENGES.csv", "bytes": "",
                        "state": c.get("status", "")})
    return out, titles


def from_status(texts, who):
    """status-<writer>.md at the team folder's root: each member's own note, naming the tasks it is on."""
    out = []
    for name, text in texts:
        w = who.exact(name)
        if not w:
            continue
        for t in tasks_in(text)[:12]:
            out.append({"at": "", "member": w[0], "box": w[1], "surface": w[2], "task": t, "role": "reported",
                        "what": "named in its status note", "source": "status", "ref": "status-%s.md" % name,
                        "bytes": "", "state": ""})
    return out


def usage_from_wakes(wake_rows, members):
    meters = {m["app"]: m for m in rows("meters.csv")}
    agg = defaultdict(lambda: {"runs": 0, "tokens": 0, "seconds": 0})
    for r in wake_rows:
        if r.get("event") != "done" or r.get("app") not in meters:
            continue
        k = (r["at"][:10], meters[r["app"]]["member"], r.get("box", ""), r["app"])
        a = agg[k]
        a["runs"] += 1
        if r.get("usage_unit") == "tokens" and r.get("usage", "").isdigit():
            a["tokens"] += int(r["usage"])
        if (r.get("seconds") or "").isdigit():
            a["seconds"] += int(r["seconds"])
    return [{"day": d, "member": m, "box": b, "surface": app, "runs": a["runs"], "tokens": a["tokens"],
             "seconds": a["seconds"], "bytes": 0} for (d, m, b, app), a in sorted(agg.items())]


def spend_by_task(wake_rows, contribs):
    """Each box run's tokens and seconds, shared out over the tasks that member touched on that box during the run.
    A run ends at its done row and began `seconds` earlier; work it posted up to WINDOW_AFTER seconds later (a publish,
    a synced post) still counts. A run that touched no task stays as spend with no task, never guessed onto one."""
    import datetime
    meters = {m["app"]: m for m in rows("meters.csv")}
    win = {r["key"]: int(r["value"]) for r in rows("spend.csv")}

    def ts(at):
        try:
            return datetime.datetime.strptime(at[:19], "%Y-%m-%dT%H:%M:%S").timestamp()
        except ValueError:
            return None
    mine = defaultdict(list)
    for c in contribs:
        t = ts(c["at"]) if c.get("at") else None
        if t is not None and c["source"] in ("pulls", "files", "bus") and c["role"] != "received":
            mine[(c["member"], c["box"])].append((t, c["task"]))
    agg = defaultdict(lambda: {"runs": 0.0, "tokens": 0.0, "seconds": 0.0})
    for r in wake_rows:
        if r.get("event") != "done" or r.get("app") not in meters:
            continue
        end = ts(r["at"])
        if end is None:
            continue
        sec = int(r["seconds"]) if (r.get("seconds") or "").isdigit() else 0
        tok = int(r["usage"]) if r.get("usage_unit") == "tokens" and (r.get("usage") or "").isdigit() else 0
        member, box = meters[r["app"]]["member"], r.get("box", "")
        lo, hi = end - sec - win["before_start"], end + win["after_done"]
        tasks = sorted({t for at, t in mine.get((member, box), []) if lo <= at <= hi})
        for t in tasks or [""]:
            a = agg[(t, member, box)]
            a["runs"] += 1.0 / max(1, len(tasks))
            a["tokens"] += tok / max(1, len(tasks))
            a["seconds"] += sec / max(1, len(tasks))
    return [{"task": t, "member": m, "box": b, "runs": round(a["runs"], 2), "tokens": int(round(a["tokens"])),
             "seconds": int(round(a["seconds"]))} for (t, m, b), a in sorted(agg.items())]


def nest(contribs, titles, links):
    """Which big task each little one sits under, from rows/nesting.csv: when a text names a task and a task of a kind
    that holds it (a pull request titled "B90: ...", a bus line "C70 lands as PR 912"), the little one gets a vote for that
    parent. Its own title votes three times; each contribution's words once. The earliest nesting row wins between kinds,
    then the most votes. Kinds only nest one way, so a parent is never inside its own child."""
    order = [(r["parent_kind"], r["child_kind"]) for r in rows("nesting.csv")]
    votes = defaultdict(Counter)
    texts = [(k, v, 3) for k, v in titles.items()] + [(c["task"], c.get("what", ""), 1) for c in contribs]
    for task, text, w in texts:
        ck = task_kind(task)
        for t in tasks_in(text):
            if t != task and (task_kind(t), ck) in order:
                votes[task][t] += w
    for l in links:
        if (task_kind(l["part_of"]), task_kind(l["task"])) in order:
            votes[l["task"]][l["part_of"]] += 3
    out = []
    for task, v in sorted(votes.items()):
        ck = task_kind(task)
        best = min(v, key=lambda t: (order.index((task_kind(t), ck)), -v[t], t))
        out.append({"task": task, "part_of": best, "source": "nesting"})
    return out


def to_machines(contribs, members):
    """On the non-cloud side the machine is the unit of work (Will 12-22): a community voice, local model, tool or script
    is credited to the machine it ran on, and named in `via`. The machine comes from rows/runs_on.csv, then from the box
    the source names; with neither, it is 'unplaced', never guessed."""
    fixed = {r["member"]: r["machine"] for r in rows("runs_on.csv")}
    by_box = {}
    for r in rows("machines.csv"):
        for b in filter(None, r["boxes"].split("|")):
            by_box[b] = r["machine"]
    for c in contribs:
        c.setdefault("via", "")
        kind = members.get(c["member"], {}).get("kind")
        if kind is None or kind in BY_ITSELF:
            continue
        c["via"], c["member"] = c["member"], fixed.get(c["member"]) or by_box.get(c["box"]) or "unplaced"
    return contribs


# ---------------------------------------------------------------- views
CONTRIB_COLS = ["at", "member", "via", "box", "surface", "task", "role", "what", "source", "ref", "bytes", "state"]


def views(members, contribs, titles, links, usage, spend=()):
    known = set(members)
    for c in contribs:
        if c["member"] not in known:
            c["held"] = "unknown member"
    contribs = sorted(contribs, key=lambda c: (c["task"], c["at"], c["member"]))
    # bandwidth: bytes each cloud AI wrote to the team folder and the bus, per day
    bw = defaultdict(int)
    for c in contribs:
        if c.get("bytes", "").isdigit() and members.get(c["member"], {}).get("kind") == "cloud-ai":
            bw[(c["at"][:10], c["member"], c["box"])] += int(c["bytes"])
    use = {(u["day"], u["member"], u["box"]): u for u in usage}
    for (d, m, b), n in bw.items():
        if not d:
            continue
        u = use.setdefault((d, m, b), {"day": d, "member": m, "box": b, "surface": "", "runs": 0, "tokens": 0,
                                       "seconds": 0, "bytes": 0})
        u["bytes"] = int(u.get("bytes") or 0) + n
    usage = sorted(use.values(), key=lambda u: (u["day"], u["member"], u["box"]))
    parent = {l["task"]: l["part_of"] for l in links}
    tasks = defaultdict(lambda: {"members": set(), "roles": Counter(), "first": "", "last": "", "n": 0})
    for c in contribs:
        t = tasks[c["task"]]
        t["members"].add(c["member"])
        t["roles"][c["role"]] += 1
        t["n"] += 1
        if c["at"]:
            t["first"] = min(t["first"] or c["at"], c["at"])
            t["last"] = max(t["last"], c["at"])
    first_what = {}
    for c in contribs:
        if c["source"] not in ("bus", "status"):
            first_what.setdefault(c["task"], c["what"])
    task_rows = [{"task": k, "title": titles.get(k) or first_what.get(k, ""), "part_of": parent.get(k, ""), "kind": task_kind(k),
                  "members": "|".join(sorted(v["members"])), "n_members": len(v["members"]), "contributions": v["n"],
                  "roles": "|".join("%s:%d" % kv for kv in sorted(v["roles"].items())),
                  "first": v["first"], "last": v["last"]} for k, v in sorted(tasks.items())]
    sp = defaultdict(lambda: [0, 0])
    for x in spend:
        sp[x["task"]][0] += x["tokens"]
        sp[x["task"]][1] += x["seconds"]
    for r in task_rows:
        r["tokens"], r["seconds"] = sp[r["task"]] if r["task"] in sp else (0, 0)
    kids = defaultdict(set)
    for k, p in parent.items():
        kids[p].add(k)

    def below(t, seen=()):
        for k in kids.get(t, ()):
            if k not in seen:
                yield k
                yield from below(k, seen + (k,))
    by = {r["task"]: r for r in task_rows}
    for p in kids:  # a big task named only by its parts still gets a row, so its parts have somewhere to sit
        if p not in by:
            by[p] = {"task": p, "title": titles.get(p, ""), "part_of": parent.get(p, ""), "kind": task_kind(p),
                     "members": "", "n_members": 0, "contributions": 0, "roles": "", "first": "", "last": "",
                     "tokens": 0, "seconds": 0}
            task_rows.append(by[p])
    task_rows.sort(key=lambda r: r["task"])
    for r in task_rows:  # who was involved and what it cost, counting the task's parts all the way down
        sub = list(below(r["task"]))
        r["with_parts"] = "|".join(sorted(tasks[r["task"]]["members"].union(
            *[tasks[k]["members"] for k in sub if k in tasks])))
        r["parts"] = len(kids.get(r["task"], ()))
        r["tokens_all"] = r["tokens"] + sum(by[k]["tokens"] for k in sub if k in by)
        r["seconds_all"] = r["seconds"] + sum(by[k]["seconds"] for k in sub if k in by)
        d, x = 0, r["task"]
        while parent.get(x) and d < 9:
            d, x = d + 1, parent[x]
        r["depth"] = d
    mem = defaultdict(lambda: {"tasks": set(), "roles": Counter(), "boxes": Counter(), "last": ""})
    for c in contribs:
        x = mem[c.get("via") or c["member"]]
        x["tasks"].add(c["task"])
        x["roles"][c["role"]] += 1
        if c["box"]:
            x["boxes"][c["box"]] += 1
        x["last"] = max(x["last"], c["at"])
        if c.get("via"):  # the machine counts it too
            y = mem[c["member"]]
            y["tasks"].add(c["task"]); y["roles"][c["role"]] += 1; y["last"] = max(y["last"], c["at"])
            if c["box"]:
                y["boxes"][c["box"]] += 1
    member_rows = []
    for k, m in sorted(members.items(), key=lambda kv: (KINDS.index(kv[1]["kind"]), kv[0])):
        x = mem.get(k)
        member_rows.append({"member": k, "kind": m["kind"], "family": m.get("family", ""), "name": m["name"],
                            "line": m.get("line", ""), "tasks": len(x["tasks"]) if x else 0,
                            "roles": "|".join("%s:%d" % kv for kv in sorted(x["roles"].items())) if x else "",
                            "boxes": "|".join("%s:%d" % kv for kv in sorted(x["boxes"].items())) if x else "",
                            "last": x["last"] if x else ""})
    return member_rows, contribs, task_rows, usage


def task_kind(t):
    for kind, rx, _ in task_rules():
        if rx.fullmatch(t) or rx.match(t):
            return kind
    return "post" if t.startswith("post: ") else "other"


def write_views(out, member_rows, contribs, task_rows, usage, aliases, meta, spend=()):
    os.makedirs(out, exist_ok=True)
    write_csv(os.path.join(out, "members.csv"), member_rows,
              ["member", "kind", "family", "name", "line", "tasks", "roles", "boxes", "last"])
    write_csv(os.path.join(out, "contributions.csv"), contribs, CONTRIB_COLS + ["held"])
    write_csv(os.path.join(out, "tasks.csv"), task_rows,
              ["task", "title", "part_of", "kind", "members", "n_members", "with_parts", "contributions", "roles", "first",
               "last", "tokens", "seconds", "parts", "depth", "tokens_all", "seconds_all"])
    write_csv(os.path.join(out, "usage.csv"), usage, ["day", "member", "box", "surface", "runs", "tokens", "seconds", "bytes"])
    write_csv(os.path.join(out, "spend.csv"), spend, ["task", "member", "box", "runs", "tokens", "seconds"])
    al = sorted(aliases.values(), key=lambda a: (a["member"], a["alias"]))
    write_csv(os.path.join(out, "aliases.csv"), al, ["alias", "member", "box", "surface"])
    data = {"meta": meta, "members": member_rows, "contributions": contribs, "tasks": task_rows, "usage": usage,
            "aliases": al, "families": rows("families.csv"), "roles": rows("roles.csv"), "spend": list(spend),
            "limits": rows("limits.csv")}
    with open(os.path.join(out, "ledger_data.js"), "w", encoding="utf-8") as f:
        f.write("// Built by modules/team-ledger/ledger.py from rows. Don't edit by hand.\n")
        f.write("window.LEDGER = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n")


# ---------------------------------------------------------------- checks (rows: checks.csv)
def check(out):
    members = {m["member"]: m for m in read_csv(os.path.join(out, "members.csv"))}
    contribs = read_csv(os.path.join(out, "contributions.csv"))
    usage = read_csv(os.path.join(out, "usage.csv"))
    tasks = {t["task"]: t for t in read_csv(os.path.join(out, "tasks.csv"))}
    aliases = read_csv(os.path.join(out, "aliases.csv"))
    fails = []
    clouds = [m for m in members.values() if m["kind"] == "cloud-ai"]
    if sorted(m["member"] for m in clouds) != ["chatgpt", "claude", "gemini"]:
        fails.append("L1 exactly three cloud AIs: %s" % sorted(m["member"] for m in clouds))
    bad = [m["member"] for m in members.values() if m["kind"] not in KINDS]
    if bad:
        fails.append("L2 every member has a known kind: %s" % bad)
    seen = {}
    for a in aliases:
        if seen.setdefault(a["alias"], a["member"]) != a["member"]:
            fails.append("L3 alias %s points at two members" % a["alias"])
    if any(m["member"] in ("codex-beast", "codex-derpy", "claude-beast", "claude-derpy", "antigravity-derpy")
           for m in members.values()):
        fails.append("L4 no member is a box: boxes are where, not who")
    if any(members.get(c["member"], {}).get("kind") not in (None,) + BY_ITSELF for c in contribs):
        fails.append("L12 off the cloud, work is credited to the machine it ran on (the rest is named in via)")
    held = [c for c in contribs if c.get("held") or c["member"] not in members]
    if held and len(held) > max(3, len(contribs) // 50):
        fails.append("L5 contributions with no known member: %d of %d" % (len(held), len(contribs)))
    if any(members.get(u["member"], {}).get("kind") != "cloud-ai" for u in usage):
        fails.append("L6 usage is kept for the three cloud AIs only")
    for t, row in tasks.items():
        got = {c["member"] for c in contribs if c["task"] == t}
        if got != set(filter(None, row["members"].split("|"))):
            fails.append("L7 task %s members don't match its contributions" % t)
            break
    for m in members.values():
        n = len({c["task"] for c in contribs if m["member"] in (c["member"], c.get("via"))})
        if n != int(m["tasks"] or 0):
            fails.append("L8 member %s task count %s != %d" % (m["member"], m["tasks"], n))
            break
    if any(not c["role"] for c in contribs):
        fails.append("L9 every contribution says what was done (role)")
    pairs = {(r["parent_kind"], r["child_kind"]) for r in rows("nesting.csv")}
    kind_of = {t["task"]: t["kind"] for t in tasks.values()}
    for t in tasks.values():
        if t["part_of"] and (kind_of.get(t["part_of"]), t["kind"]) not in pairs:
            fails.append("L11 %s sits under %s, which rows/nesting.csv doesn't allow" % (t["task"], t["part_of"]))
            break
    sp_path = os.path.join(out, "spend.csv")
    if os.path.exists(sp_path):
        spend = read_csv(sp_path)
        for unit in ("tokens", "seconds"):
            a = sum(int(x[unit]) for x in spend)
            b = sum(int(u[unit]) for u in usage)
            if abs(a - b) > max(2, len(spend)):
                fails.append("L10 spend by task adds back up to usage (%s %d vs %d)" % (unit, a, b))
    return fails


# ---------------------------------------------------------------- commands
def fetch(out):
    prs, page = [], 1
    while True:
        r = subprocess.run(["gh", "api", "repos/Free-William/Derpybase/pulls?state=all&per_page=100&page=%d" % page],
                           capture_output=True, text=True, check=True)
        got = json.loads(r.stdout)
        prs += [{k: p.get(k) for k in ("number", "title", "body", "created_at", "merged_at", "state", "html_url")} |
                {"head": {"ref": p["head"]["ref"]}} for p in got]
        if len(got) < 100:
            break
        page += 1
    with open(out, "w", encoding="utf-8") as f:
        json.dump(prs, f)
    return len(prs)


def list_folder(team):
    import datetime
    out = []
    for folder in ("Discussions", "Process/handoffs"):
        d = os.path.join(team, folder)
        if not os.path.isdir(d):
            continue
        for n in sorted(os.listdir(d)):
            p = os.path.join(d, n)
            if not os.path.isfile(p) or n.startswith(".") or n == "desktop.ini":
                continue
            head = ""
            if n.endswith(".md"):
                with open(p, encoding="utf-8", errors="replace") as f:
                    for line in f:
                        line = line.strip().lstrip("#").strip()
                        if line:
                            head = line[:160]
                            break
            st = os.stat(p)
            out.append({"folder": folder, "name": n, "bytes": str(st.st_size), "mtime": str(int(st.st_mtime)),
                        "head": head})
    return out


def build(team=None, pulls=None, listing=None, bus=None, challenges=None, wakes=(), out=None, meta=None, status=()):
    members, aliases = roster()
    who = Who(aliases, members)
    contribs, titles, links = [], {}, []
    if pulls:
        c, t, l = from_pulls(pulls, who)
        contribs += c; titles.update(t); links += l
    if listing:
        contribs += from_files(listing, who)
    if bus:
        contribs += from_bus(bus, who)
    if challenges:
        c, t = from_challenges(challenges, who)
        contribs += c; titles.update(t)
    contribs += from_status(status, who)
    contribs = to_machines(contribs, members)
    wakes = list(wakes)
    usage = usage_from_wakes(wakes, members)
    spend = spend_by_task(wakes, contribs)
    links = nest(contribs, titles, links)
    member_rows, contribs, task_rows, usage = views(members, contribs, titles, links, usage, spend)
    write_views(out, member_rows, contribs, task_rows, usage, aliases, meta or {}, spend)
    return member_rows, contribs, task_rows, usage


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch"); f.add_argument("--out", required=True)
    b = sub.add_parser("build"); b.add_argument("--team"); b.add_argument("--pulls"); b.add_argument("--listing")
    b.add_argument("--out", required=True)
    sub.add_parser("sample")
    c = sub.add_parser("check"); c.add_argument("dir")
    a = ap.parse_args(argv)
    if a.cmd == "fetch":
        print("%d pull requests" % fetch(a.out))
    elif a.cmd == "build":
        if os.path.abspath(a.out).startswith(ROOT + os.sep) and "sample" not in a.out:
            sys.exit("real views name who did what: build them into the team folder, not the repository")
        team = a.team
        pulls = json.load(open(a.pulls, encoding="utf-8")) if a.pulls else None
        listing = read_csv(a.listing) if a.listing else (list_folder(team) if team else None)
        bus = open(os.path.join(team, "Process", "BUS.md"), encoding="utf-8").read() if team and \
            os.path.exists(os.path.join(team, "Process", "BUS.md")) else None
        chal = read_csv(os.path.join(team, "Process", "CHALLENGES.csv")) if team and \
            os.path.exists(os.path.join(team, "Process", "CHALLENGES.csv")) else None
        wakes = []
        for p in sorted(glob.glob(os.path.join(team or "", "Process", "wakes", "wakes-*.csv"))):
            if os.path.getsize(p):
                wakes += read_csv(p)
        status = []
        for p in sorted(glob.glob(os.path.join(team or "", "status-*.md"))):
            status.append((os.path.basename(p)[7:-3], open(p, encoding="utf-8", errors="replace").read()))
        m, c_, t, u = build(team, pulls, listing, bus, chal, wakes, a.out, {"synthetic": 0, "built_from": "team folder"},
                            status)
        print("%d members, %d contributions, %d tasks, %d usage rows -> %s" % (len(m), len(c_), len(t), len(u), a.out))
        fails = check(a.out)
        print("\n".join(fails) or "L1-L12 pass")
    elif a.cmd == "sample":
        sys.path.insert(0, HERE)
        import make_sample
        make_sample.main()
    elif a.cmd == "check":
        fails = check(a.dir)
        print("\n".join(fails) or "L1-L12 pass")
        sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
