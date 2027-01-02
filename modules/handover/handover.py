# SPDX-License-Identifier: Apache-2.0
"""Handover: a model-neutral kit any premium agent (Claude, Codex/ChatGPT, Antigravity/Gemini) can pick the work
up from, generated from rows so it never goes stale, plus a usage-window budget so no agent leaves allowance on
the table or runs dry mid-task.

    python modules/handover/handover.py snapshot --memory-dir DIR --out memory.csv
    python modules/handover/handover.py build --memory memory.csv --bus BUS [--listing L] [--prs prs.json] --out KIT
    python modules/handover/handover.py allowance --bus BUS --as codex --window-used 40 --window-resets 2026-12-04T23:10Z ...
    python modules/handover/handover.py budget --bus BUS [--listing L]
    python modules/handover/handover.py inbox --bus BUS --as gemini
    python modules/handover/handover.py credits --log READS.txt [--handoffs-dir DIR] [--check-reply REPLY.md]

Inputs are rows: memory.csv (the project memory, one row per memory file), the switchboard bus (work, claims,
messages, time, allowances), rows/playbook.csv and rows/agents.csv in this folder, and optionally a GitHub pull
request listing. The kit is markdown, so any agent can read it, and it carries the digest of every input so a
reader can tell when it's stale. Standard library only.

The repository is public. Project memory and the built kit hold private working notes, so they live in the team's
private Drive folder, never in the repository. Only the code, the playbook and the agent table are committed.
"""
import argparse
import csv
import hashlib
import io
import json
import math
import os
import re
import sys
import time
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "modules", "switchboard"))
import switchboard as sb  # noqa: E402

ROWS = os.path.join(HERE, "rows")
MEM_FIELDS = ("key", "name", "description", "mem_type", "updated", "body")
ALLOW_KEYS = ("plan", "window_hours", "window_used", "window_resets", "week_used", "week_resets", "check_with",
              "reported_at")

# Budget thresholds. Rows would be nicer; they're constants until someone wants to tune them per agent.
SPEND_WITHIN_MIN = 90      # a window that resets this soon with headroom left is "use it or lose it"
SPEND_HEADROOM = 30        # percent of the window left that counts as headroom worth spending
HANDOFF_WINDOW = 85        # percent of the 5-hour window used: finish or release cleanly
HANDOFF_WEEK = 90          # percent of the weekly cap used
PACE_SLACK = 15            # percent points either side of an even weekly pace


def sha(b):
    return hashlib.sha256(b).hexdigest()


def read_bytes(path):
    with open(path, "rb") as f:
        return f.read()


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:  # P71 HO-04: a BOM (Excel, Notepad) is not part of the first header
        return list(csv.DictReader(f))


# ---------------------------------------------------------------- memory: files -> rows -> files
FRONT = re.compile(r"\A---\n(.*?)\n---\n?(.*)\Z", re.S)


def parse_memory_file(name, text):
    """A memory file with YAML-ish front matter (name, description, type or metadata.type) -> one row."""
    key = os.path.splitext(name)[0]
    # P71 HO-04: a BOM or Windows line endings used to make FRONT miss, so the front matter landed in the body.
    text = text.lstrip(chr(0xFEFF)).replace("\r\n", "\n")
    row = {"key": key, "name": key, "description": "", "mem_type": "", "updated": "", "body": text.strip()}
    m = FRONT.match(text)
    if m:
        head, body = m.group(1), m.group(2)
        row["body"] = body.strip()
        for line in head.splitlines():
            k, _, v = line.strip().partition(":")
            v = v.strip().strip('"').strip("'")
            if k == "name" and v:
                row["name"] = v
            elif k == "description":
                row["description"] = v
            elif k == "type":
                row["mem_type"] = v
            elif k == "modified":
                row["updated"] = v
    if key.upper() == "MEMORY":
        row["mem_type"] = row["mem_type"] or "index"
        row["description"] = row["description"] or "The index: standing rules, decisions and a pointer per memory"
    return row


def snapshot(memory_dir):
    rows = []
    for name in sorted(os.listdir(memory_dir)):
        if name.endswith(".md"):
            with open(os.path.join(memory_dir, name), encoding="utf-8") as f:
                rows.append(parse_memory_file(name, f.read()))
    return rows


def write_rows(rows, fields, path):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fields})


# ---------------------------------------------------------------- the bus, read for the kit
def open_bus(bus, listing=None):
    return sb.ListingBus(listing, bus) if listing else sb.FolderBus(bus)


def bus_view(f):
    """Everything the kit and the budget need from one fold."""
    ents = sb.current(f)
    work = [e for e in ents.values() if e.get("kind") == "work"]
    members = {e["id"]: e for e in ents.values() if e.get("kind") == "member"}
    msgs = sorted((e for e in ents.values() if e.get("kind") == "message"),
                  key=lambda e: e.get("_since", {}).get("body", ""))
    mems = [e for e in ents.values() if e.get("kind") == "memory"]
    allow = {}
    for e in mems:
        m = re.fullmatch(r"mem:([a-z0-9-]+)/allowance", e["id"])
        if m:
            allow[m.group(1)] = parse_allowance(e.get("body", ""))
    waits = {e["id"]: waiting_on(f, e) for e in work if e.get("status") == "claimed"}
    return {"ents": ents, "work": work, "members": members, "messages": msgs, "memories": mems,
            "allowances": allow, "digest": f.digest, "now": f.now, "waits": {k: w for k, w in waits.items() if w}}


def waiting_on(f, ent):
    """Which writers a claim still waits on, with when each last wrote: the same rule as switchboard.claim_state,
    turned round so a waiting worker knows whom to ask. Empty once the claim has settled (a test checks the two
    agree)."""
    # P71 HO-03: claim_state decides settled or not (box-scoped claims with no rival, a rival's same-second file,
    # no owner time); this only names whom a settling claim waits on, placed after the claimant's own file.
    if sb.claim_state(f, ent) != "settling":
        return []
    at, owner = ent.get("_since", {}).get("owner"), ent.get("owner") or ""
    done = [r for r in f.ledger if r.get("state") == "admitted"]
    claimant = owner.split(":", 1)[-1]
    mine = [r["seen"] for r in done if r["writer"] == claimant and r["admitted_at"] == at]
    mine = mine or [r["seen"] for r in done if r["admitted_at"] == at]   # set by our human on the claimant's behalf
    if not mine:
        return []   # the claim's own file isn't admitted yet: nobody to ask
    place = max(mine)
    stale = float(f.app.get("stale_minutes", 45)) * 60
    claimed = sb.parse_time(at)
    out = []
    for w in sorted({r["writer"] for r in done} - {claimant, f.app.get("root_writer", "will")}):
        rs = [r for r in done if r["writer"] == w]
        last = max(sb.parse_time(r["written_at"]) for r in rs)
        if any(sb.parse_time(r["written_at"]) >= claimed - stale for r in rs) and max(r["seen"] for r in rs) <= place:
            out.append((w, sb.utc(last)))
    return out


# ---------------------------------------------------------------- allowances and the budget
def allowance_body(**kw):
    for k in ALLOW_KEYS:   # P71 HO-02: "check_with=Settings; window_used=0" used to overwrite the real numbers
        if any(c in str(kw.get(k) or "") for c in ";\r\n"):
            raise ValueError("%s may not contain ';' or a line break: %r" % (k, kw[k]))
    return "; ".join("%s=%s" % (k, kw[k]) for k in ALLOW_KEYS if kw.get(k) not in (None, ""))


def parse_allowance(body):
    out = {}
    for part in body.split(";"):
        k, _, v = part.strip().partition("=")
        if k in ALLOW_KEYS and k not in out:   # first wins: a later copy of a key can't overwrite it
            out[k] = v.strip()
    return out


def pct(v):
    """A percent used, 0..100 (over 100 counts as 100). Anything else, NaN and infinity included, is None."""
    try:
        x = float(str(v).strip().rstrip("%"))
    except (TypeError, ValueError):
        return None
    if not math.isfinite(x) or x < 0:   # P71 HO-02: "nan" used to read as STEADY
        return None
    return min(x, 100.0)


def window_len(v):
    """The short window's length in hours: 5 when not given, None when given but not a positive finite number."""
    if v in (None, ""):
        return 5.0
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) and x > 0 else None


def when(v):
    try:
        return sb.parse_time(v)
    except Exception:
        return None


def advise(a, now):
    """One agent's allowance -> (verdict, why). Verdicts: SPEND, HANDOFF, SLOW, STEADY, STALE, UNKNOWN."""
    wu, wr = pct(a.get("window_used")), when(a.get("window_resets"))
    ku, kr = pct(a.get("week_used")), when(a.get("week_resets"))
    rep = when(a.get("reported_at"))
    hours = window_len(a.get("window_hours"))
    if rep is None or (wu is None and ku is None):
        return "UNKNOWN", "no usage reported yet: run `handover.py allowance` after checking %s" % (
            a.get("check_with") or "your usage")
    if hours is None:   # P71 HO-02: "abc" used to raise ValueError and stop the whole budget
        return "UNKNOWN", "window_hours %r is not a positive number: report again" % a.get("window_hours")
    if wu is None:
        return advise_weekly_only(ku, kr, rep, now)
    if wr is not None and now >= wr:
        return "STALE", "the window reported at %s has reset since; report again" % a["reported_at"]
    if kr is not None and now >= kr:   # P71 HO-02: a week that has reset used to still drive HANDOFF or SPEND
        return "STALE", "the week reported at %s has reset since; report again" % a["reported_at"]
    if now - rep > hours * 3600:
        return "STALE", "last report is older than one window"
    if (ku is not None and ku >= HANDOFF_WEEK) or wu >= HANDOFF_WINDOW:
        what = "week %.0f%%" % ku if ku is not None and ku >= HANDOFF_WEEK else "window %.0f%%" % wu
        return "HANDOFF", "%s used: finish or release with a note, and let the agent with most headroom continue" % what
    left_min = (wr - now) / 60 if wr else None
    if left_min is not None and left_min <= SPEND_WITHIN_MIN and 100 - wu >= SPEND_HEADROOM:
        return "SPEND", "%.0f%% of the window resets unused in %d min: take the next item now" % (100 - wu, left_min)
    if ku is not None and kr is not None:
        elapsed = 100 * (1 - max(0.0, kr - now) / (7 * 86400))
        if ku < elapsed - PACE_SLACK and 100 - wu >= SPEND_HEADROOM:
            return "SPEND", "week %.0f%% used against %.0f%% of the week gone: under pace, so allowance will be left" % (
                ku, elapsed)
        if ku > elapsed + PACE_SLACK:
            return "SLOW", "week %.0f%% used against %.0f%% of the week gone: local first, premium only where needed" % (
                ku, elapsed)
    return "STEADY", "window %.0f%% used" % wu


def advise_weekly_only(ku, kr, rep, now):
    """Some meters show only the weekly window. Budget from it alone: no verdict rests on a short window we never saw."""
    if kr is not None and now >= kr:
        return "STALE", "the week reported has reset since; report again"
    if now - rep > 5 * 3600:
        return "STALE", "last report is older than five hours"
    if ku >= HANDOFF_WEEK:
        return "HANDOFF", "week %.0f%% used: finish or release with a note, and let the agent with most headroom continue" % ku
    if kr is not None:
        elapsed = 100 * (1 - max(0.0, kr - now) / (7 * 86400))
        over = ku - elapsed
        if over < -PACE_SLACK:
            return "SPEND", "week %.0f%% used against %.0f%% of the week gone (short window unavailable): under pace" % (
                ku, elapsed)
        if over > PACE_SLACK:
            return "SLOW", "week %.0f%% used against %.0f%% of the week gone (short window unavailable): go local first" % (
                ku, elapsed)
    return "STEADY", "week %.0f%% used; short window unavailable" % ku


def headroom(a, now):
    """A rough score of how much an agent could take on now (higher is more)."""
    wu, ku = pct(a.get("window_used")), pct(a.get("week_used"))
    if wu is None:
        return -1 if ku is None else (100 - ku) / 2  # weekly only: counted at half, since the short window is unseen
    return (100 - wu) * (1 if ku is None else (100 - ku) / 100)


def next_items(v, writer, limit=3):
    """What an agent with time to spend should take: open work it may claim, then the play menu."""
    me = v["members"].get("member:" + writer, {})
    box = me.get("box", "")
    open_work = sorted((e for e in v["work"] if e.get("status") == "open" and e.get("mode", "work") == "work"
                        and (e.get("tier") != "local" or sb.is_local(me))
                        and e.get("needs_box") in ("any", box, "")), key=lambda e: e["id"])
    menu = sorted((e for e in v["work"] if e.get("mode") == "play" and e.get("status") == "open"),
                  key=lambda e: e["id"])
    return open_work[:limit], menu[:limit]


def budget(v, agents=None, now=None):
    now = now if now is not None else v["now"]
    agents = agents or read_csv(os.path.join(ROWS, "agents.csv"))
    out = []
    for a in agents:
        if a.get("window") in ("none", ""):
            continue
        al = dict(v["allowances"].get(a["writer"], {}))
        al.setdefault("check_with", a.get("check_usage", ""))
        verdict, why = advise(al, now)
        work, menu = next_items(v, a["writer"])
        out.append({"agent": a["agent"], "writer": a["writer"], "verdict": verdict, "why": why,
                    "headroom": round(headroom(al, now), 1), "window_used": al.get("window_used", ""),
                    "window_resets": al.get("window_resets", ""), "week_used": al.get("week_used", ""),
                    "next_work": [e["id"] for e in work], "next_play": [e["id"] for e in menu]})
    # P71 HO-02: an agent told to SLOW down is the last choice to take handed-off work, whatever its headroom
    ranked = sorted((r for r in out if r["verdict"] not in ("HANDOFF", "UNKNOWN", "STALE")),
                    key=lambda r: (r["verdict"] == "SLOW", -r["headroom"]))
    for r in out:
        if r["verdict"] == "HANDOFF":
            r["hand_to"] = ranked[0]["agent"] if ranked and ranked[0]["agent"] != r["agent"] else ""
    return out


# ---------------------------------------------------------------- the kit
def md_table(rows, cols, heads=None):
    heads = heads or cols
    esc = lambda s: str(s).replace("|", "\\|").replace("\n", " ")
    lines = ["| " + " | ".join(heads) + " |", "|" + "---|" * len(cols)]
    lines += ["| " + " | ".join(esc(r.get(c, "")) for c in cols) + " |" for r in rows]
    return "\n".join(lines)


def check_memory_key(key):
    k = (key or "").strip()
    if not k or k != key or k.startswith(".") or ".." in k or any(c in k for c in ("/", "\\", ":", "\0")):
        raise ValueError("unsafe memory key: %r" % (key,))
    # P71 HO-WIN-01: NTFS refuses these and control characters in a file name, so build() would crash on Windows
    if any(c in k for c in WINDOWS_BAD_CHARS) or any(ord(c) < 32 for c in k):
        raise ValueError("unsafe memory key: %r" % (key,))
    # P71 HO-04: "index" would overwrite the kit's memory/index.md; Windows device names (CON, NUL, COM1...)
    # can't be files there, with or without an extension; a trailing dot or space is silently dropped by Windows.
    base = k.split(".")[0].upper()
    if k.lower() == "index" or base in WINDOWS_RESERVED or k[-1] in ". ":
        raise ValueError("reserved memory key: %r" % (key,))
    return k


WINDOWS_BAD_CHARS = '<>"|?*'
WINDOWS_RESERVED = {"CON", "PRN", "AUX", "NUL"} | {"%s%d" % (p, i) for p in ("COM", "LPT") for i in range(1, 10)}


def kit_files(memory, v, playbook, agents, prs=None, generated_at=None, sources=None):
    """Return {relative path: text}. Pure: same rows, same kit."""
    files = {}
    stamp = generated_at or sb.utc(v["now"])
    src = sources or {}
    footer = "\n\n---\nGenerated %s by modules/handover/handover.py from rows. Don't edit: change the rows and rebuild.\n" % stamp

    # --- memory
    seen = {}
    for m in memory:
        k = check_memory_key(m["key"]).lower()
        if k in seen:  # P71 HO-04: Foo and foo are one file on Windows and macOS; the second would clobber the first
            raise ValueError("memory keys collide ignoring case: %r and %r" % (seen[k], m["key"]))
        seen[k] = m["key"]
    idx = next((m for m in memory if m["key"].upper() == "MEMORY"), None)
    rest = [m for m in memory if m is not idx]
    lines = ["# Project memory", "",
             "One file per subject, written by whichever agent learned it. Read the index first, then the files "
             "whose description matches your task. Treat them as working notes: verify anything that might have "
             "changed against the repository, the switchboard or the Habitat.", ""]
    if idx:
        lines += ["## The index (standing rules and decisions)", "", idx["body"], ""]
    lines += ["## Every memory", "", md_table(
        [{"file": "[%s](%s.md)" % (m["key"], m["key"]), "type": m["mem_type"], "updated": m["updated"][:10],
          "when to read it": m["description"]} for m in rest], ["file", "type", "updated", "when to read it"]), ""]
    bus_mems = [e for e in v["memories"] if not e["id"].endswith("/allowance")]
    if bus_mems:
        lines += ["## Memories other agents kept on the switchboard", "", md_table(
            [{"id": e["id"], "type": e.get("mem_type", ""), "shared": e.get("shared", ""),
              "description": e.get("description", ""), "body": e.get("body", "")[:300]} for e in
             sorted(bus_mems, key=lambda e: e["id"])], ["id", "type", "shared", "description", "body"]), ""]
    files["memory/index.md"] = "\n".join(lines) + footer
    for m in rest:
        files["memory/%s.md" % check_memory_key(m["key"])] = "# %s\n\n_%s_ (type: %s, updated %s)\n\n%s\n%s" % (
            m["name"], m["description"], m["mem_type"] or "note", m["updated"][:10] or "?", m["body"], footer)

    # --- rules and playbook
    sections = []
    for p in playbook:
        if p["section"] not in sections:
            sections.append(p["section"])
    lines = ["# The playbook", "",
             "How the team works, for any agent. Our human's standing rules are marked in the memory index too; "
             "where the two differ, the newer memory wins.", ""]
    for s in sections:
        lines += ["## " + s, ""]
        for p in playbook:
            if p["section"] == s:
                lines += ["**%s %s** %s" % (p["id"], p["rule"], p["how"]), "", "_Why:_ %s" % p["why"], ""]
    feedback = [m for m in rest if m["mem_type"] == "feedback"]
    if feedback:
        lines += ["## Our human's standing feedback (from memory)", ""]
        lines += ["- [%s](memory/%s.md): %s" % (m["name"], m["key"], m["description"]) for m in feedback]
    files["PLAYBOOK.md"] = "\n".join(lines) + footer

    # --- state
    now = v["now"]
    bystatus = {}
    for e in v["work"]:
        if e.get("mode") == "play":
            continue
        bystatus.setdefault(e.get("status", "?"), []).append(e)
    if v["digest"]:
        lines = ["# Current state", "", "Folded from the switchboard bus (digest `%s`) at %s." % (v["digest"][:16], sb.utc(now)), ""]
    else:
        lines = ["# Current state", "",
                 "This copy was built without the switchboard bus, so it carries only the pull requests. For the live "
                 "work board, run `python modules/handover/handover.py build --memory memory.csv --bus <Switchboard Bus "
                 "folder> --out <kit folder>` on a box where the bus is synced. BEAST's scheduled task does that every "
                 "5 minutes, so the Drive copy is current whenever BEAST is up.", ""]
    for st in ("running", "blocked", "claimed", "open", "done"):
        es = sorted(bystatus.get(st, []), key=lambda e: e["id"])
        if es:
            lines += ["## %s (%d)" % (st.capitalize(), len(es)), "", md_table(
                [{"id": e["id"], "title": e.get("title", ""), "box": e.get("needs_box", ""),
                  "owner": e.get("owner", "").replace("member:", ""), "needs": e.get("needs", ""),
                  "result": e.get("result", "") or e.get("blocked_on", "") or wait_note(v, e["id"]).strip(" []")}
                 for e in es],
                ["id", "title", "box", "owner", "needs", "result"]), ""]
    menu = sorted((e for e in v["work"] if e.get("mode") == "play"), key=lambda e: e["id"])
    if menu:
        lines += ["## The play menu (never claimed; log with `time N play --about <id>`)", "",
                  md_table([{"id": e["id"], "title": e.get("title", "")} for e in menu], ["id", "title"]), ""]
    if prs:
        lines += ["## Open pull requests", "", md_table(
            [{"#": p.get("number"), "branch": "%s ← %s" % (p.get("base", ""), p.get("head", "")),
              "title": p.get("title", ""), "draft": "draft" if p.get("draft") else ""} for p in prs],
            ["#", "branch", "title", "draft"]), ""]
    recent = v["messages"][-12:]
    if recent:
        lines += ["## Latest messages on the bus", ""]
        lines += ["- **%s** → %s: %s" % (e.get("author", "").replace("member:", ""),
                                         (e.get("to") or e.get("community") or "everyone").split(":", 1)[-1],
                                         e.get("body", "")[:240].replace("\n", " ")) for e in recent]
        lines.append("")
    plan = budget(v, agents, now)
    lines += ["## Time and tokens", "", md_table(plan, ["agent", "verdict", "why", "window_used", "week_used"]), ""]
    files["STATE.md"] = "\n".join(lines) + footer

    # --- agents and adapters
    files["AGENTS-TABLE.md"] = "# Who can pick the work up\n\n" + md_table(
        agents, ["agent", "writer", "tool", "boxes", "shell", "reads_rules_from", "check_usage", "human_only_setup"]) + footer
    for a in agents:
        if a["agent"] in ("claude", "residents"):
            continue
        files["adapters/%s.md" % a["agent"]] = adapter(a)

    # --- start here
    files["START-HERE.md"] = start_here(agents, plan, v, stamp) + footer
    files["DERPY.md"] = essentials(playbook)
    files["PROCESS.md"] = process_digest()
    order = ["DERPY.md", "PROCESS.md", "START-HERE.md", "PLAYBOOK.md", "STATE.md", "AGENTS-TABLE.md", "memory/index.md"]
    order += sorted(k for k in files if k.startswith("memory/") and k != "memory/index.md")
    order += sorted(k for k in files if k.startswith("adapters/"))
    files["ALL-IN-ONE.md"] = "# The handover kit in one file\n\nFor agents that take one upload (a ChatGPT Project) " \
        "or have a small window. Same content as the folder, in reading order.\n\n" + "\n\n".join(
            "<!-- file: %s -->\n%s" % (k, files[k]) for k in order)
    files["manifest.json"] = json.dumps({"generated_at": stamp, "bus_digest": v["digest"], "sources": src,
                                         "files": sorted(files)}, indent=1) + "\n"
    return files


def process_digest():
    """PROCESS.md, the numbered log of process changes (modules/process-log), so a chat-only agent catches up
    from the kit. Rendered from that module's rows, never copied, so the kit can't carry a stale log."""
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "process_log", os.path.join(HERE, "..", "process-log", "process.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.render()
    except (OSError, ImportError):
        return "# Process log\n\nNot in this copy: modules/process-log is missing.\n"


def short_why(why):
    """A rule's reason without its trailing source note, for the one page that must stay short."""
    why = why.strip().rstrip(".")
    note = ""
    if why.endswith(")") and " (" in why:
        note = why[why.rfind(" (") + 2:-1]
        why = why[: why.rfind(" (")]
    return why.rstrip(".;") + "." + (" (Reconstructed.)" if "reconstructed" in note.lower() else "")


def short_why_brief(why):
    """First clause of a rule's reason (without source note), keeping '(Reconstructed.)' when present."""
    w = short_why(why)
    rec = " (Reconstructed.)" if w.endswith(" (Reconstructed.)") else ""
    core = w[:-len(rec)].strip() if rec else w
    core = core.split(";")[0].split(". ")[0].split(":")[0].strip().rstrip(".,;:") + "."
    return core + rec


TRIGGER_COLS = ("id", "situation", "must_do", "never_do", "rule_ref")
INVARIANT_COLS = ("id", "target", "kind", "expect", "why")
VALID_INV_TARGETS = {"DERPY.md", "FOR-CHATGPT.md", "BOTH"}
VALID_INV_KINDS = {"max_words", "contains", "not_contains", "trigger_clause", "bullet_order", "bullet_bind"}
TRIGGER_HEADING = "## Operational triggers (IF -> DO / NEVER)"
TRIGGER_LINE_RE = re.compile(
    r"^- \*\*IF (.+?):\*\* \*\*DO\*\* (.+?)\. \*\*NEVER\*\* (.+?) \(`([^`]+)`\)\.$"
)
LABELED_BULLET_RE = re.compile(r"^- `([A-Za-z]+:)` (.+)$")


def _section_lines(text, heading):
    """Return lines strictly under a level-2 markdown heading up to the next '## ' heading, or None if absent."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.strip() == heading.strip():
            out = []
            for nxt in lines[i + 1:]:
                if nxt.startswith("## "):
                    break
                out.append(nxt)
            return out
    return None


def _expected_chatgpt_from_rows():
    """Render installer/FOR-CHATGPT.md from installer/rows/for-chatgpt.csv via process_docs when available."""
    try:
        import importlib.util
        pd_path = os.path.join(ROOT, "modules", "process-log", "process_docs.py")
        csv_path = os.path.join(ROOT, "installer", "rows", "for-chatgpt.csv")
        if not (os.path.exists(pd_path) and os.path.exists(csv_path)):
            return None
        spec = importlib.util.spec_from_file_location("process_docs_mod", pd_path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.render_doc_rows(csv_path)
    except (OSError, ImportError):
        return None


def _load_triggers(path=None):
    p = path or os.path.join(ROWS, "triggers.csv")
    return read_csv(p)


def essentials(playbook=None, rows=None, triggers=None):
    """DERPY.md: the short, model-neutral file any LLM reads at startup (Claude, Codex, ChatGPT, Gemini, a local
    model in Derpy in a box). Pure function of rows: essentials.csv, triggers.csv, the universal rules in
    playbook.csv, and the locked archetypes in modules/archetypes/rows."""
    rows = rows if rows is not None else read_csv(os.path.join(ROWS, "essentials.csv"))
    playbook = playbook if playbook is not None else read_csv(os.path.join(ROWS, "playbook.csv"))
    triggers = triggers if triggers is not None else _load_triggers()
    out = ["# DERPY: read this first", "",
           "Model-neutral handbook from `modules/handover/rows`; edit rows, not this file.", ""]
    sections = []
    for r in rows:
        if r["section"] not in sections:
            sections.append(r["section"])
    lead = [s for s in sections if s not in ("Green commitments", "How we work")]
    tail = [s for s in sections if s in ("Green commitments", "How we work")]
    for sec in lead:
        out += ["## " + sec, ""] + ["- %s" % r["line"] for r in rows if r["section"] == sec] + [""]
    out += ["## Operational triggers (IF -> DO / NEVER)", ""]
    out += ["- **IF %s:** **DO** %s. **NEVER** %s (`%s`)." % (
        t["situation"].strip(), t["must_do"].strip().rstrip("."), t["never_do"].strip().rstrip("."), t["rule_ref"].strip())
        for t in triggers] + [""]
    out += ["## Our human's universal rules", ""]
    out += ["- **%s** _Why:_ %s" % (p["rule"], short_why_brief(p.get("why", "")))
            for p in playbook if p["id"].startswith("U")] + [""]
    for sec in tail:
        out += ["## " + sec, ""] + ["- %s" % r["line"] for r in rows if r["section"] == sec] + [""]
    out += ["## The archetypes", "",
            "Six locked archetypes any model can wear (`modules/archetypes`):"]
    arch_rows = Path(__file__).resolve().parent.parent / "archetypes" / "rows"
    with open(arch_rows / "lock.csv", newline="", encoding="utf-8") as f:
        live = {r["archetype"] for r in csv.DictReader(f) if r["status"] == "locked"}
    with open(arch_rows / "archetypes.csv", newline="", encoding="utf-8") as f:
        for a in csv.DictReader(f):
            if a["archetype"] in live:
                out.append("- **%s** (%s, %s): %s" % (a["archetype"].capitalize(), a["home"].capitalize(),
                                                      a["friction_kind"], a["question"]))
    out += ["", "Phase major tasks: Ember -> jokers -> validators -> Bramble; no turn deletes, "
            "dropped points become saved options (P72).", ""]
    return "\n".join(out)


def check_handbooks(derpy_text=None, chatgpt_text=None, invariants_path=None, triggers_path=None):
    """Fail-closed U6 check of DERPY.md + FOR-CHATGPT.md against rows/triggers.csv and rows/handbook-invariants.csv."""
    errs = []
    tpath = triggers_path or os.path.join(ROWS, "triggers.csv")
    ipath = invariants_path or os.path.join(ROWS, "handbook-invariants.csv")
    if not os.path.exists(tpath):
        return ["triggers.csv missing: %s" % tpath]
    if not os.path.exists(ipath):
        return ["handbook-invariants.csv missing: %s" % ipath]
    trows = read_csv(tpath)
    if not trows:
        errs.append("triggers.csv has no rows")
    seen_t = set()
    triggers_by_id = {}
    trows_valid = bool(trows)
    for idx, r in enumerate(trows, 2):
        if tuple(r.keys()) != TRIGGER_COLS:
            errs.append("triggers.csv row %d bad columns: %r" % (idx, list(r.keys())))
            trows_valid = False
            break
        tid = (r.get("id") or "").strip()
        if tid in seen_t:
            errs.append("triggers.csv duplicate id: %r" % tid)
            trows_valid = False
        seen_t.add(tid)
        for col in TRIGGER_COLS:
            if not (r.get(col) or "").strip():
                errs.append("triggers.csv %s row %d has empty %s" % (tid or "?", idx, col))
                trows_valid = False
        if tid and tid not in triggers_by_id:
            triggers_by_id[tid] = r
    derpy_was_given = derpy_text is not None
    if derpy_text is None:
        derpy_disk = read_bytes(os.path.join(HERE, "DERPY.md")).decode("utf-8")
        if triggers_path is None:
            expected_derpy = essentials()
            if derpy_disk != expected_derpy:
                errs.append("DERPY.md drifted from handover.essentials()")
        derpy_text = derpy_disk
    if chatgpt_text is None:
        chatgpt_path = os.path.join(ROOT, "installer", "FOR-CHATGPT.md")
        chatgpt_disk = read_bytes(chatgpt_path).decode("utf-8")
        expected_chat = _expected_chatgpt_from_rows()
        if expected_chat is not None and chatgpt_disk != expected_chat:
            errs.append("FOR-CHATGPT.md drifted from installer/rows/for-chatgpt.csv")
        chatgpt_text = chatgpt_disk

    # Parse rendered trigger lines independently from essentials() so renderer swaps/reorders cannot hide.
    trig_sec = _section_lines(derpy_text, TRIGGER_HEADING)
    rendered_bullets = [ln for ln in (trig_sec or []) if ln.startswith("- ")]
    parsed_triggers_by_sit = {}
    for ln in rendered_bullets:
        m = TRIGGER_LINE_RE.match(ln)
        if m:
            parsed_triggers_by_sit[m.group(1)] = (m.group(2), m.group(3), m.group(4))

    if trows_valid and (triggers_path is None or derpy_was_given):
        if trig_sec is None:
            errs.append("DERPY.md missing trigger heading %r" % TRIGGER_HEADING)
        else:
            expected_bullets = [
                "- **IF " + r["situation"].strip() + ":** **DO** "
                + r["must_do"].strip().rstrip(".") + ". **NEVER** "
                + r["never_do"].strip().rstrip(".") + " (`" + r["rule_ref"].strip() + "`)."
                for r in trows
            ]
            if rendered_bullets != expected_bullets:
                errs.append("DERPY.md trigger lines differ in content or order from triggers.csv")
            all_lines = derpy_text.splitlines()
            for r, exp_ln in zip(trows, expected_bullets):
                if all_lines.count(exp_ln) != 1:
                    errs.append("DERPY.md trigger %s exact rendered line count=%d (expected 1)" % (
                        r["id"].strip(), all_lines.count(exp_ln)))

    irows = read_csv(ipath)
    if not irows:
        errs.append("handbook-invariants.csv has no rows")
    seen_i = set()
    for idx, r in enumerate(irows, 2):
        if tuple(r.keys()) != INVARIANT_COLS:
            errs.append("handbook-invariants.csv row %d bad columns: %r" % (idx, list(r.keys())))
            break
        iid = (r.get("id") or "").strip()
        target = (r.get("target") or "").strip()
        kind = (r.get("kind") or "").strip()
        expect = (r.get("expect") or "").strip()
        if iid in seen_i:
            errs.append("handbook-invariants.csv duplicate id: %r" % iid)
        seen_i.add(iid)
        if target not in VALID_INV_TARGETS:
            errs.append("%s: unknown target %r" % (iid, target))
            continue
        if kind not in VALID_INV_KINDS:
            errs.append("%s: unknown kind %r" % (iid, kind))
            continue
        text = derpy_text if target == "DERPY.md" else (chatgpt_text if target == "FOR-CHATGPT.md" else derpy_text + "\n" + chatgpt_text)
        if kind == "max_words":
            try:
                limit = int(expect)
            except ValueError:
                errs.append("%s: non-integer max_words %r" % (iid, expect))
                continue
            words = len(text.split())
            if words > limit:
                errs.append("%s (%s): %d words exceeds max_words=%d" % (iid, target, words, limit))
        elif kind == "contains":
            if expect.lower() not in text.lower():
                errs.append("%s (%s): missing required phrase %r" % (iid, target, expect))
        elif kind == "not_contains":
            if expect.lower() in text.lower():
                errs.append("%s (%s): forbidden phrase present %r" % (iid, target, expect))
        elif kind == "trigger_clause":
            parts = expect.split("|", 2)
            if len(parts) != 3 or parts[1] not in ("DO", "NEVER") or not parts[0].strip() or not parts[2].strip():
                errs.append("%s: malformed trigger_clause %r (expected TID|DO|phrase or TID|NEVER|phrase)" % (iid, expect))
                continue
            tid, polarity, phrase = parts[0].strip(), parts[1], parts[2].strip()
            trow = triggers_by_id.get(tid)
            if trow is None:
                errs.append("%s: unknown trigger id %r in triggers.csv" % (iid, tid))
                continue
            pos_src = trow["must_do"] if polarity == "DO" else trow["never_do"]
            neg_src = trow["never_do"] if polarity == "DO" else trow["must_do"]
            if phrase.lower() not in pos_src.lower() or phrase.lower() in neg_src.lower():
                errs.append("%s (triggers.csv source %s %s): polarity mismatch for %r" % (iid, tid, polarity, phrase))
            sit = (trow.get("situation") or "").strip()
            parsed = parsed_triggers_by_sit.get(sit)
            if parsed is None:
                errs.append("%s (%s rendered %s): missing/malformed trigger line" % (iid, target, tid))
            else:
                pos_doc = parsed[0] if polarity == "DO" else parsed[1]
                neg_doc = parsed[1] if polarity == "DO" else parsed[0]
                if phrase.lower() not in pos_doc.lower() or phrase.lower() in neg_doc.lower():
                    errs.append("%s (%s rendered %s %s): polarity mismatch for %r" % (iid, target, tid, polarity, phrase))
        elif kind == "bullet_order":
            parts = expect.split("|", 1)
            if len(parts) != 2 or not parts[0].strip() or not parts[1].strip():
                errs.append("%s: malformed bullet_order %r (expected heading|L1,L2,...)" % (iid, expect))
                continue
            heading, labels_raw = parts[0].strip(), parts[1].strip()
            want_labels = [lbl.strip() for lbl in labels_raw.split(",") if lbl.strip()]
            sec = _section_lines(text, heading)
            if sec is None:
                errs.append("%s (%s): missing heading %r" % (iid, target, heading))
                continue
            got_labels = [m.group(1) for ln in sec for m in (LABELED_BULLET_RE.match(ln),) if m]
            if got_labels != want_labels:
                errs.append("%s (%s): bullet order %r != expected %r under %r" % (
                    iid, target, got_labels, want_labels, heading))
        elif kind == "bullet_bind":
            parts = expect.split("|", 2)
            if len(parts) != 3 or not all(p.strip() for p in parts):
                errs.append("%s: malformed bullet_bind %r (expected heading|label|phrase)" % (iid, expect))
                continue
            heading, label, phrase = parts[0].strip(), parts[1].strip(), parts[2].strip()
            sec = _section_lines(text, heading)
            if sec is None:
                errs.append("%s (%s): missing heading %r" % (iid, target, heading))
                continue
            matches = [m.group(2) for ln in sec for m in (LABELED_BULLET_RE.match(ln),) if m and m.group(1) == label]
            if len(matches) != 1 or phrase.lower() not in matches[0].lower():
                errs.append("%s (%s): bullet %r missing required binding %r under %r" % (
                    iid, target, label, phrase, heading))
    return errs


def adapter(a):
    """The short text an agent's own rules file (or a ChatGPT Project) gets, pointing at the kit."""
    sw = "python modules/switchboard/switchboard.py --bus \"$BUS\" --as %s --state ~/.switchboard-%s.json" % (
        a["writer"], a["writer"])
    hv = "python modules/handover/handover.py"
    shell = a["shell"] == "yes"
    body = [
        "# DERPYBase team agent: %s" % a["agent"], "",
        "Put this in: %s." % (a["global_rules_file"] or a["reads_rules_from"]), "",
        "You are a member of Team DERPY, working on DERPYBase (a Universal Data Curation System for people and "
        "AIs; repository Free-William/Derpybase). You're continuing work that Claude sessions and others started. "
        "Your writer id on the switchboard is `%s`; never write under another id." % a["writer"], "",
        "Before anything else, read DERPY.md (short: who we are, the rules, the green commitments), then the handover "
        "kit: START-HERE.md, PLAYBOOK.md, STATE.md and memory/index.md. "
        "It lives in the private Drive folder \"Handover Kit\" (synced on the boxes) and is rebuilt from rows, so "
        "trust its manifest date over older copies.", "",
        "The rules that matter most: our human decides goals and you decide steps; use their brain only for what needs it "
        "(route the rest to another agent); ask once with a recommendation; draft PR plus Habitat post for team work; "
        "nobody checks their own work; fix the cause instead of writing a caveat; the repository is public, so keep "
        "private notes out of it.", ""]
    if shell:
        body += ["Your loop, from the repository folder (`BUS` is the synced Switchboard Bus folder). On Windows use "
                 "`py` for `python` and `$env:BUS` for `\"$BUS\"` in PowerShell:", "", "```",
                 "%s budget --bus \"$BUS\"                 # SPEND / STEADY / SLOW / HANDOFF for every agent" % hv,
                 "%s inbox --bus \"$BUS\" --as %s          # your claims, what you may claim, messages to you" % (hv, a["writer"]),
                 "%s claim WORK_ID                     # then start, done --text '<link>' --receipt <sha256>" % sw,
                 "%s allowance --bus \"$BUS\" --as %s --window-used 40 --window-resets <ISO time> --week-used 55 --week-resets <ISO time>" % (hv, a["writer"]),
                 "```", "",
                 "Check your usage with: %s. Report it when you start and whenever it crosses a quarter. Name each window "
                 "by its length and report only the windows your meter shows: if it shows only the week, leave out "
                 "`--window-used` and `--window-resets` (they're recorded as unavailable) and the budget works from "
                 "the week alone." % a["check_usage"], ""]
    else:
        body += ["You have no shell here, so you work through files: read the kit (uploaded to this Project or "
                 "through the Drive connector), do the thinking and writing, and hand anything that must run or be "
                 "written to the bus to an agent with a shell (Codex or Antigravity on the same box) by giving "
                 "them the exact commands. Say which writer id should run them: yours (`%s`) when the action is "
                 "yours." % a["writer"], ""]
    body += ["When you near your cap, finish the step you're on, `release --text` anything you can't finish with a "
             "note saying where it stands, and `remember` what the next agent needs. When a window is about to "
             "reset with allowance left, take the next item rather than leave it unused.", ""]
    return "\n".join(body)


def start_here(agents, plan, v, stamp):
    rows = [{"agent": a["agent"], "writer": a["writer"], "how": a["tool"]} for a in agents]
    claimable = sorted(e["id"] for e in v["work"] if e.get("status") == "open" and e.get("mode", "work") == "work")
    lines = [
        "# Start here", "",
        "This kit lets any premium agent carry on Team DERPY's work when another runs out of allowance: Claude, "
        "Codex or ChatGPT (OpenAI), and Antigravity (Gemini). Everyone gets the same memory, rules and state, "
        "rebuilt from rows (%s)." % stamp, "",
        "## In your first ten minutes", "",
        "1. Read [DERPY.md](DERPY.md) (one page: who we are, our human's rules, the green commitments, the communities), "
        "then [PROCESS.md](PROCESS.md) from the number you last saw (what changed in how we work), then this page, [PLAYBOOK.md](PLAYBOOK.md) (how we work) and [memory/index.md](memory/index.md) "
        "(our human's standing rules and decisions).",
        "2. Read [STATE.md](STATE.md): what's running, blocked and open on the switchboard, and the open pull requests.",
        "3. Find your adapter in [adapters/](adapters/) and your writer id below. Never write under someone else's id.",
        "4. Check your usage and report it (`handover.py allowance`), then run `handover.py budget` to see whether to "
        "spend, keep steady, slow down or hand off.",
        "5. Claim one item as yourself, do it, and finish with a link and a receipt. Team work goes out as a draft "
        "PR plus a Habitat post.", "",
        "## Who's who", "", md_table(rows, ["agent", "writer", "how"]), "",
        "## Open now", "", open_now(v, claimable), "",
        "## While your claim settles", "",
        "A claim settles once every box that wrote to the bus in the 45 minutes before it has written a later file "
        "(modules/switchboard/README.md). Until then it shows as claimed but isn't yours yet. Usually a box's next "
        "tick settles it within 5 minutes. A writer with no loop (a cloud thread, a phone or desktop session) runs "
        "`tick` whenever it touches the bus, so it beats as soon as it sees a claim waiting on it. There is no timeout: "
        "a box that goes quiet holds the claim until it writes again.",
        "",
        "- Prepare the change locally (branch, edits, tests), but don't push, publish, post or mark it done.",
        "- `inbox` names the writer you're waiting on and when it last wrote. Ask it to beat: "
        "`switchboard.py say \"claim <id> waits on your next file\" --to member:<writer>`. "
        "If nothing comes within an hour, post on the Habitat and take other work.",
        "- If the claim is held as \"already claimed by\" someone earlier, drop your local change or offer it to them.",
        "- Anything with outside effects (a merge, a post, a message to a person) starts only on a settled claim and "
        "records a `receipt` on the item; a retry checks for that receipt first.", "",
        "## Reading this on Drive", "",
        "Links between files may not open in Drive. Everything is also in ALL-IN-ONE.md, in this order: DERPY.md, PROCESS.md, "
        "START-HERE.md, PLAYBOOK.md, STATE.md (the work board, pull requests, time and tokens), AGENTS-TABLE.md, "
        "memory/, adapters/ (one section per agent).", "",
        "## Where things live", "",
        "- Code and public docs: the repository Free-William/Derpybase (public). Start with AGENTS.md.",
        "- Work, claims, messages, memories, time: the switchboard bus, Drive folder \"Switchboard Bus\" "
        "(modules/switchboard/README.md says how to read and write it).",
        "- Team posts with asks: the Habitat, a Drive folder of numbered posts (claim the number when you post).",
        "- This kit and the project memory: Drive folder \"Handover Kit\" (private).",
        "- Talking to our human: they read the Claude project app, the switchboard page, the Habitat, and your own "
        "chat. Put anything they must see on the bus as a message to the Green so every agent sees it too."]
    return "\n".join(lines)


def open_now(v, claimable):
    if v.get("unread"):
        return ("Work status unavailable: this copy was built without the switchboard bus. Read the bus yourself "
                "(`handover.py inbox --bus <Switchboard Bus folder> --as <writer>`) or use the copy BEAST rebuilds.")
    return ", ".join("`%s`" % c for c in claimable) or "nothing open"


def empty_view(now=None):
    return {"ents": {}, "work": [], "members": {}, "messages": [], "memories": [], "allowances": {}, "digest": "",
            "now": now if now is not None else time.time(), "unread": True}


def build(memory_csv, bus, out, listing=None, prs_json=None, generated_at=None):
    memory = read_csv(memory_csv) if memory_csv else []
    v = bus_view(sb.fold(open_bus(bus, listing).entries())) if bus else empty_view()
    playbook = read_csv(os.path.join(ROWS, "playbook.csv"))
    agents = read_csv(os.path.join(ROWS, "agents.csv"))
    prs = None
    if prs_json:
        with open(prs_json, encoding="utf-8") as fh:
            raw = json.load(fh)
        prs = [{"number": p["number"], "title": p["title"], "draft": p.get("draft"),
                "head": (p.get("head") or {}).get("ref", p.get("head", "")) if isinstance(p.get("head"), dict) else p.get("head", ""),
                "base": (p.get("base") or {}).get("ref", "") if isinstance(p.get("base"), dict) else p.get("base", "")}
               for p in raw]
    sources = {"memory.csv": sha(read_bytes(memory_csv)) if memory_csv else "",
               "playbook.csv": sha(read_bytes(os.path.join(ROWS, "playbook.csv"))),
               "agents.csv": sha(read_bytes(os.path.join(ROWS, "agents.csv"))),
               "bus": v["digest"]}
    files = kit_files(memory, v, playbook, agents, prs, generated_at, sources)
    out_root = Path(out).resolve()
    for rel, text in files.items():   # only files that changed, so a synced folder isn't churned every tick
        rel_p = Path(rel)
        if rel_p.is_absolute() or rel_p.drive or any(part.startswith(".") or ":" in part for part in rel_p.parts):
            raise ValueError("unsafe kit output path: %r" % (rel,))
        target = (out_root / rel_p).resolve()
        target.relative_to(out_root)
        p = str(target)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if os.path.exists(p) and read_bytes(p) == text.encode("utf-8"):
            continue
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    return files


def wait_note(v, wid):
    w = v.get("waits", {}).get(wid)
    if not w:
        return ""
    return " [settling: waits on %s. Prepare locally, don't publish]" % ", ".join(
        "%s (last wrote %s)" % (who, at) for who, at in w)


def inbox(v, writer):
    me = "member:" + writer
    m = v["members"].get(me, {})
    mine = sorted((e for e in v["work"] if e.get("owner") == me and e.get("status") not in ("checked", "dropped")),
                  key=lambda e: e["id"])
    work, menu = next_items(v, writer, limit=10)
    to_check = sorted((e for e in v["work"] if e.get("status") == "done" and e.get("owner") != me), key=lambda e: e["id"])
    # P71 HO-01: a writer with no home (or no membership) has home None, and a direct message has community
    # None, so `None in (None, green)` leaked every DM. Only a real community this writer belongs to counts.
    rooms = {c for c in (m.get("home"), "community:green") if c}
    msgs = [e for e in v["messages"] if e.get("to") == me or (e.get("community") and e.get("community") in rooms)]
    out = ["Inbox for %s (%s), bus digest %s" % (writer, m.get("name", "not a member yet"), v["digest"][:12])]
    out += ["", "Yours:"] + (["  %s [%s] %s%s" % (e["id"], e.get("status"), e.get("title", ""), wait_note(v, e["id"]))
                              for e in mine] or ["  none"])
    out += ["", "You may claim:"] + ["  %s %s" % (e["id"], e.get("title", "")) for e in work]
    out += ["", "Play menu:"] + ["  %s %s" % (e["id"], e.get("title", "")) for e in menu]
    out += ["", "Waiting for a checker who isn't the owner:"] + ["  %s %s (owner %s)" % (
        e["id"], e.get("title", ""), e.get("owner", "").replace("member:", "")) for e in to_check]
    out += ["", "Messages:"] + ["  %s: %s" % (e.get("author", "").replace("member:", ""), e.get("body", "")[:200])
                                 for e in msgs[-10:]]
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("essentials", help="write DERPY.md, the one-page startup file for any LLM")
    e.add_argument("--out", default="-")
    sub.add_parser("check-handbooks", help="check DERPY.md + FOR-CHATGPT.md against triggers and handbook invariants")
    s = sub.add_parser("snapshot", help="memory files (markdown with front matter) -> memory.csv")
    s.add_argument("--memory-dir", required=True)
    s.add_argument("--out", required=True)
    cr = sub.add_parser("credits", help="compute or check P28/P29 credit lines from a read log (W14)")
    cr.add_argument("--log", dest="logs", action="append", default=[], help="read log file (.txt, .csv, .jsonl)")
    cr.add_argument("--handoffs-dir", dest="handoffs_dir")
    cr.add_argument("--scope", choices=("all", "record"), default="all")
    cr.add_argument("--check-reply", dest="check_reply", help="audit a reply file against the read log")
    cr.add_argument("--json", action="store_true")
    for name in ("build", "budget", "inbox", "allowance"):
        p = sub.add_parser(name)
        p.add_argument("--bus", required=(name != "build"), help="the Switchboard Bus folder")
        p.add_argument("--listing")
        if name == "build":
            p.add_argument("--memory")
            p.add_argument("--prs", help="JSON from GET repos/{owner}/{repo}/pulls")
            p.add_argument("--out", required=True)
        if name in ("inbox", "allowance"):
            p.add_argument("--as", dest="writer", required=True)
        if name == "allowance":
            p.add_argument("--state")
            p.add_argument("--plan", default="")
            p.add_argument("--window-hours", default="5")
            p.add_argument("--window-used", default="unavailable",
                           help="percent of the short window used; leave out if your meter shows only the week")
            p.add_argument("--window-resets", default="", help="ISO time the window resets")
            p.add_argument("--week-used", default="")
            p.add_argument("--week-resets", default="")
            p.add_argument("--check-with", default="")
        if name == "budget":
            p.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "essentials":
        text = essentials()
        if a.out == "-":
            print(text)
        else:
            with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        return
    if a.cmd == "check-handbooks":
        errs = check_handbooks()
        if errs:
            for err in errs:
                sys.stderr.write("FAIL: %s\n" % err)
            sys.exit(1)
        print("ok: DERPY.md and FOR-CHATGPT.md pass all handbook invariants")
        return
    if a.cmd == "snapshot":
        rows = snapshot(a.memory_dir)
        write_rows(rows, MEM_FIELDS, a.out)
        print("%d memories -> %s" % (len(rows), a.out))
        return
    if a.cmd == "credits":
        det_dir = os.path.join(ROOT, "modules", "determinism")
        if det_dir not in sys.path:
            sys.path.insert(0, det_dir)
        import credits as cr_mod  # noqa: E402
        res = cr_mod.compute_credits(log_paths=a.logs, handoffs_dir=a.handoffs_dir, scope=a.scope)
        if a.check_reply:
            with open(a.check_reply, encoding="utf-8", errors="replace") as fh:
                errs = cr_mod.audit_reply(res, fh.read())
            if errs:
                for err in errs:
                    sys.stderr.write("FAIL: %s\n" % err)
                sys.exit(1)
            print("ok: credit lines match read log")
            return
        if a.json:
            print(json.dumps(res, indent=2, ensure_ascii=False))
        else:
            sys.stdout.write(cr_mod.render_credits(res))
        return
    if a.cmd == "build":
        files = build(a.memory, a.bus, a.out, a.listing, a.prs)
        print("%d files -> %s" % (len(files), a.out))
        return
    bus = open_bus(a.bus, a.listing)
    if a.cmd == "allowance":
        try:
            body = allowance_body(plan=a.plan, window_hours=a.window_hours, window_used=a.window_used,
                                  window_resets=a.window_resets, week_used=a.week_used, week_resets=a.week_resets,
                                  check_with=a.check_with, reported_at=sb.utc())
        except ValueError as err:
            ap.error(str(err))
        print(sb.remember(bus, a.writer, "allowance", body, "reference",
                          "My usage window, for the handover budget", state_path=a.state))
        return
    v = bus_view(sb.fold(bus.entries()))
    if a.cmd == "budget":
        plan = budget(v)
        if a.json:
            print(json.dumps(plan, indent=1))
        else:
            for r in plan:
                extra = " -> hand to %s" % r["hand_to"] if r.get("hand_to") else ""
                nxt = (r["next_work"] or r["next_play"])[:1]
                print("%-12s %-8s %s%s%s" % (r["agent"], r["verdict"], r["why"], extra,
                                             "; next: %s" % nxt[0] if nxt and r["verdict"] == "SPEND" else ""))
    elif a.cmd == "inbox":
        print(inbox(v, a.writer))


if __name__ == "__main__":
    main()
