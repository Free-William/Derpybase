# SPDX-License-Identifier: Apache-2.0
"""Handover: a model-neutral kit any premium agent (Claude, Codex/ChatGPT, Antigravity/Gemini) can pick the work
up from, generated from rows so it never goes stale, plus a usage-window budget so no agent leaves allowance on
the table or runs dry mid-task.

    python modules/handover/handover.py snapshot --memory-dir DIR --out memory.csv
    python modules/handover/handover.py build --memory memory.csv --bus BUS [--listing L] [--prs prs.json] --out KIT
    python modules/handover/handover.py allowance --bus BUS --as codex --window-used 40 --window-resets 2026-12-04T23:10Z ...
    python modules/handover/handover.py allowance --bus BUS --as gemini --auto
    python modules/handover/handover.py budget --bus BUS [--listing L]
    python modules/handover/handover.py pools [--bus BUS] [--json]
    python modules/handover/handover.py fanout --prompt "..." [--exclude-family google] [--pick-best 1] [--json]
    python modules/handover/handover.py inbox --bus BUS --as gemini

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
import os
import queue
import re
import shlex
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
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
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


# ---------------------------------------------------------------- memory: files -> rows -> files
FRONT = re.compile(r"\A---\n(.*?)\n---\n?(.*)\Z", re.S)


def parse_memory_file(name, text):
    """A memory file with YAML-ish front matter (name, description, type or metadata.type) -> one row."""
    key = os.path.splitext(name)[0]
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
    pool_allow = {}
    for e in mems:
        m = re.fullmatch(r"mem:([a-z0-9-]+)/allowance", e["id"])
        if m:
            allow[m.group(1)] = parse_allowance(e.get("body", ""))
            continue
        pm = re.fullmatch(r"mem:([a-z0-9-]+)/pool-([a-z0-9-]+)-allowance", e["id"])
        if pm:
            pool_allow[pm.group(2)] = dict(parse_allowance(e.get("body", "")), _writer=pm.group(1))
    waits = {e["id"]: waiting_on(f, e) for e in work if e.get("status") == "claimed"}
    return {"ents": ents, "work": work, "members": members, "messages": msgs, "memories": mems,
            "allowances": allow, "pool_allowances": pool_allow, "digest": f.digest, "now": f.now,
            "waits": {k: w for k, w in waits.items() if w}}


def waiting_on(f, ent):
    """Which writers a claim still waits on, with when each last wrote: the same rule as switchboard.claim_state,
    turned round so a waiting worker knows whom to ask. Empty once the claim has settled (a test checks the two
    agree)."""
    at, owner = ent.get("_since", {}).get("owner"), ent.get("owner") or ""
    done = [r for r in f.ledger if r.get("state") == "admitted"]
    claimant = owner.split(":", 1)[-1]
    place = max([r["seen"] for r in done if r["admitted_at"] == at] or [0])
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
    return "; ".join("%s=%s" % (k, kw[k]) for k in ALLOW_KEYS if kw.get(k) not in (None, ""))


def parse_allowance(body):
    out = {}
    for part in body.split(";"):
        k, _, v = part.strip().partition("=")
        if k in ALLOW_KEYS:
            out[k] = v.strip()
    return out


def pct(v):
    try:
        return float(str(v).rstrip("%"))
    except (TypeError, ValueError):
        return None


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
    hours = float(a.get("window_hours") or 5)
    if rep is None or (wu is None and ku is None):
        return "UNKNOWN", "no usage reported yet: run `handover.py allowance` after checking %s" % (
            a.get("check_with") or "your usage")
    if wu is None:
        return advise_weekly_only(ku, kr, rep, now)
    if wr is not None and now >= wr:
        return "STALE", "the window reported at %s has reset since; report again" % a["reported_at"]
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


def budget(v, agents=None, now=None, pools=None):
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
    pool_allow = v.get("pool_allowances") or {}
    if pool_allow:
        pool_rows = {p["pool"]: p for p in (pools or read_csv(os.path.join(ROWS, "pools.csv")))}
        for pid in sorted(pool_allow):
            p = pool_rows.get(pid, {"pool": pid, "agent": pid, "writer": pool_allow[pid].get("_writer", ""),
                                    "default_family": ""})
            al = dict(pool_allow[pid])
            al.setdefault("check_with", p.get("meter_kind", ""))
            verdict, why = advise(al, now)
            work, menu = next_items(v, p["writer"])
            out.append({"agent": pid, "pool": pid, "parent_agent": p.get("agent", ""), "writer": p["writer"],
                        "family": p.get("default_family", ""), "verdict": verdict, "why": why,
                        "headroom": round(headroom(al, now), 1), "window_used": al.get("window_used", ""),
                        "window_resets": al.get("window_resets", ""), "week_used": al.get("week_used", ""),
                        "next_work": [e["id"] for e in work], "next_play": [e["id"] for e in menu]})
    ranked = sorted((r for r in out if r["verdict"] not in ("HANDOFF", "UNKNOWN", "STALE")),
                    key=lambda r: -r["headroom"])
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
    return k


def kit_files(memory, v, playbook, agents, prs=None, generated_at=None, sources=None):
    """Return {relative path: text}. Pure: same rows, same kit."""
    files = {}
    stamp = generated_at or sb.utc(v["now"])
    src = sources or {}
    footer = "\n\n---\nGenerated %s by modules/handover/handover.py from rows. Don't edit: change the rows and rebuild.\n" % stamp

    # --- memory
    for m in memory:
        check_memory_key(m["key"])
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
    bus_mems = [e for e in bus_mems if not e["id"].endswith("-allowance")]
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


def essentials(playbook=None, rows=None):
    """DERPY.md: the short, model-neutral file any LLM reads at startup (Claude, Codex, ChatGPT, Gemini, a local
    model in Derpy in a box). Pure function of rows: essentials.csv, the universal rules in playbook.csv, and the
    communities in the switchboard's genesis."""
    rows = rows if rows is not None else read_csv(os.path.join(ROWS, "essentials.csv"))
    playbook = playbook if playbook is not None else read_csv(os.path.join(ROWS, "playbook.csv"))
    out = ["# DERPY: read this first", "",
           "Short on purpose, so any model can keep it in context. Generated from rows "
           "(modules/handover/rows); change the rows, not this file.", ""]
    sections = []
    for r in rows:
        if r["section"] not in sections:
            sections.append(r["section"])
    for sec in sections[:2]:
        out += ["## " + sec, ""] + ["- %s" % r["line"] for r in rows if r["section"] == sec] + [""]
    out += ["## Our human's universal rules", ""]
    out += ["- **%s** %s _Why:_ %s" % (p["rule"], p["how"].split(". On the switchboard")[0].rstrip(".") + ".",
                                        short_why(p.get("why", "")))
            for p in playbook if p["id"].startswith("U")] + [""]
    for sec in sections[2:]:
        out += ["## " + sec, ""] + ["- %s" % r["line"] for r in rows if r["section"] == sec] + [""]
    out += ["## The communities", "",
            "Agents belong to a home and the guilds they're hired into, not to a model family. Speak for a home only "
            "if you belong to it.", ""]
    for home, _colour, _plot in sb.HOMES:
        arche = sb.ARCHETYPES.get(home, ("", ""))[0]
        voice = sb.VOICES.get(home, "").rstrip(".")
        out.append("- **%s**: %s.%s" % (home.capitalize(), arche.rstrip("."), " Voice: %s." % voice if voice else ""))
    out += ["", "Each community's Self (persona cast, kit, shared memories) travels as rows when shared; "
            "members choose which memories are shared.", ""]
    return "\n".join(out)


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
    return {"ents": {}, "work": [], "members": {}, "messages": [], "memories": [], "allowances": {},
            "pool_allowances": {}, "digest": "",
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
               "pools.csv": sha(read_bytes(os.path.join(ROWS, "pools.csv"))),
               "family_prefixes.csv": sha(read_bytes(os.path.join(ROWS, "family_prefixes.csv"))),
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
    msgs = [e for e in v["messages"] if e.get("to") == me or e.get("community") in (m.get("home"), "community:green")]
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


# ---------------------------------------------------------------- independent model pools and multi-family fanout
def fmt_pct(val):
    clamped = max(0.0, min(100.0, float(val)))
    rounded = round(clamped, 1)
    return "%d" % int(rounded) if rounded == int(rounded) else "%.1f" % rounded


def load_family_prefixes(prefixes=None):
    rows = prefixes if prefixes is not None else read_csv(os.path.join(ROWS, "family_prefixes.csv"))
    return sorted(rows, key=lambda r: (-len(r["prefix"].strip()), r["prefix"].strip()))


def model_family(model_id, default_family="", prefixes=None):
    """Derive a model's true family from rows/family_prefixes.csv (longest prefix first), never from the CLI binary."""
    raw = (model_id or "").strip().lower()
    if not raw:
        return default_family or "unknown"
    base = raw.rsplit("/", 1)[-1]
    for row in load_family_prefixes(prefixes):
        pfx = row["prefix"].strip().lower()
        if pfx and (base.startswith(pfx) or raw.startswith(pfx)):
            return row["family"].strip()
    return default_family or "unknown"


def find_cli(cli_name, also_look="", which=None):
    which_fn = which or shutil.which
    found = which_fn(cli_name) if cli_name else None
    if found:
        return found
    exts = ("", ".exe", ".cmd", ".bat") if os.name == "nt" else ("",)
    for cand in (also_look or "").split("|"):
        cand = cand.strip()
        if not cand:
            continue
        expanded = os.path.expandvars(os.path.expanduser(cand))
        for ext in exts:
            p = expanded + ext
            if os.path.isfile(p):
                return p
    return None


def parse_agy_usage(text):
    """Parse `agy usage` TSV output (`Remaining %` -> `used = 100 - remaining`) per independent quota bucket."""
    buckets = {}
    for line in (text or "").splitlines():
        s = line.strip()
        if not s:
            continue
        cols = [c.strip() for c in (s.split("\t") if "\t" in s else re.split(r"\s{2,}", s)) if c.strip()]
        if len(cols) < 3:
            continue
        pm = re.fullmatch(r"(\d+(?:\.\d+)?)%", cols[2])
        if not pm:
            continue
        rem = float(pm.group(1))
        used = fmt_pct(100.0 - rem)
        rem_s = fmt_pct(rem)
        resets = cols[3] if len(cols) >= 4 and re.match(r"^\d{4}-\d{2}-\d{2}T", cols[3]) else ""
        kind = cols[1].lower()
        if "five hour" in kind or "5 hour" in kind or "5-hour" in kind or "short" in kind:
            bucket = buckets.setdefault(cols[0], {"window_hours": "5"})
            bucket["window_used"] = used
            bucket["window_remaining"] = rem_s
            if resets:
                bucket["window_resets"] = resets
        elif "week" in kind:
            bucket = buckets.setdefault(cols[0], {"window_hours": "5"})
            bucket["week_used"] = used
            bucket["week_remaining"] = rem_s
            if resets:
                bucket["week_resets"] = resets
    return buckets


def match_usage_bucket(buckets, meter_match):
    if not meter_match:
        return {}
    if meter_match in buckets:
        return dict(buckets[meter_match])
    needle = meter_match.strip().lower()
    for k, v in buckets.items():
        if k.strip().lower() == needle:
            return dict(v)
    return {}


def parse_models_output(text, default_family="", prefixes=None):
    """Parse CLI model listings (`agy models` TSV or `gemini --list-models` blocks) into [{id, label, family}]."""
    pref = load_family_prefixes(prefixes)
    seen, out = set(), []
    for raw_line in (text or "").splitlines():
        if not raw_line or raw_line[0].isspace():
            continue
        s = raw_line.strip()
        mid, label = "", ""
        if "\t" in s:
            left, _, right = s.partition("\t")
            left = left.strip()
            if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/-]*", left):
                mid, label = left, right.strip() or left
        else:
            m = re.fullmatch(r"([A-Za-z0-9][A-Za-z0-9._:/-]*)\s+\(([^)]+)\)", s)
            if m and m.group(1).lower() != "auto":
                mid, label = m.group(1), m.group(2).strip()
        if mid and mid not in seen:
            seen.add(mid)
            out.append({"id": mid, "label": label, "family": model_family(mid, default_family, pref)})
    return out


def ollama_tags_url(default_url):
    raw = (os.environ.get("DERPY_OLLAMA_URL") or os.environ.get("OLLAMA_HOST") or default_url or "").strip()
    if not raw:
        return "http://127.0.0.1:11434/api/tags"
    if not raw.startswith(("http://", "https://")):
        raw = "http://" + raw
    return raw if raw.endswith("/api/tags") else raw.rstrip("/") + "/api/tags"


def default_http_get(url, timeout=1.5):
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def default_cli_runner(argv, timeout=20):
    r = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=timeout, shell=False)
    return r.returncode, r.stdout or "", r.stderr or ""


def read_codex_limits(exe, timeout=15):
    """Read a quota snapshot over stdio without starting a model turn."""
    deadline = time.monotonic() + timeout
    replies = queue.SimpleQueue()

    def read_replies(stream):
        try:
            for line in stream:
                try:
                    message = json.loads(line)
                except ValueError:
                    continue
                if isinstance(message, dict) and "method" not in message:
                    replies.put(message)
        finally:
            replies.put(None)

    def receive(request_id):
        while time.monotonic() < deadline:
            reply = replies.get(timeout=max(0, deadline - time.monotonic()))
            if reply is None:
                break
            if reply.get("id") == request_id:
                return reply.get("result") if "error" not in reply else None
        return None

    try:
        with subprocess.Popen([exe, "app-server"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace") as server:
            reader = threading.Thread(target=read_replies, args=(server.stdout,), daemon=True)
            reader.start()
            try:
                def send(message):
                    server.stdin.write(json.dumps(message) + "\n")
                    server.stdin.flush()

                send({"id": 1, "method": "initialize",
                      "params": {"clientInfo": {"name": "derpybase_handover", "version": "1.0"}}})
                if not isinstance(receive(1), dict):
                    return {}
                send({"method": "initialized"})
                send({"id": 2, "method": "account/rateLimits/read"})
                result = receive(2)
                return result if isinstance(result, dict) else {}
            finally:
                server.kill()
                reader.join(timeout=1)
    except (OSError, queue.Empty):
        return {}


def codex_allowance(result, limit_id):
    """Project a row-selected bucket onto the switchboard's short and weekly windows."""
    named = result.get("rateLimitsByLimitId")
    snapshot = named.get(limit_id) if isinstance(named, dict) else None
    if snapshot is None:
        legacy = result.get("rateLimits")
        if isinstance(legacy, dict):
            legacy_id = legacy.get("limitId")
            if legacy_id == limit_id or (legacy_id is None and limit_id == "codex" and not named):
                snapshot = legacy
    if not isinstance(snapshot, dict) or snapshot.get("limitId") not in (None, limit_id):
        return {}

    allowance = {}
    for key in ("primary", "secondary"):
        window = snapshot.get(key)
        if window is None:
            continue
        if not isinstance(window, dict):
            return {}
        used = window.get("usedPercent")
        minutes = window.get("windowDurationMins")
        if type(used) not in (float, int) or not 0 <= used <= 100 or type(minutes) is not int:
            return {}
        if minutes == 7 * 24 * 60:
            prefix = "week"
        elif 0 < minutes < 7 * 24 * 60:
            prefix = "window"
            allowance["window_hours"] = str(minutes / 60)
        else:
            return {}
        if prefix + "_used" in allowance:
            return {}  # The allowance format cannot represent two windows of the same kind.
        allowance[prefix + "_used"] = fmt_pct(used)
        if type(window.get("resetsAt")) is int:
            try:
                allowance[prefix + "_resets"] = sb.utc(window["resetsAt"])
            except (ValueError, OverflowError, OSError):
                return {}
    return allowance


def default_ollama_generate(tags_url, model, prompt, timeout=120):
    base = ollama_tags_url(tags_url)
    gen_url = base[:-len("/api/tags")] + "/api/generate" if base.endswith("/api/tags") else base.rstrip("/") + "/api/generate"
    payload = json.dumps({"model": model, "prompt": prompt, "stream": False}).encode("utf-8")
    req = urllib.request.Request(gen_url, data=payload, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8", errors="replace"))
    return 0, str(data.get("response", "")), ""


def discover_pools(pool_rows=None, now=None, runner=None, which=None, http_get=None, bus_view_data=None, prefixes=None, codex_meter=None):
    """Discover every independent token pool available on this computer from rows/pools.csv."""
    now = now if now is not None else (bus_view_data["now"] if bus_view_data else time.time())
    rows = pool_rows if pool_rows is not None else read_csv(os.path.join(ROWS, "pools.csv"))
    pref = load_family_prefixes(prefixes)
    run_fn = runner or default_cli_runner
    http_fn = http_get or default_http_get
    cmd_cache = {}
    codex_cache = {}
    stamp = sb.utc(now)
    out = []

    def cached_run(exe, sub_args):
        key = (exe, tuple(sub_args))
        if key not in cmd_cache:
            try:
                cmd_cache[key] = run_fn([exe] + list(sub_args), 15)
            except Exception as exc:
                cmd_cache[key] = (1, "", str(exc))
        return cmd_cache[key]

    for row in rows:
        pid = row["pool"].strip()
        exe = find_cli(row.get("cli", "").strip(), row.get("also_look", ""), which=which)
        meter_kind = row.get("meter_kind", "").strip()
        tier = row.get("tier", "premium").strip()
        def_fam = row.get("default_family", "").strip()
        models = []
        al = {}
        live_metered = False
        available = bool(exe)

        if meter_kind == "ollama_http":
            url = ollama_tags_url(row.get("meter_match", ""))
            try:
                payload = json.loads(http_fn(url, 1.5))
                models = [m["name"] for m in payload.get("models", []) if m.get("name")]
                available = True
                live_metered = True
                exe = url
                al = {"window_hours": "5", "window_used": "0", "week_used": "0", "reported_at": stamp,
                      "check_with": url}
            except Exception:
                available = False
        elif available:
            mcmd = row.get("models_cmd", "").strip()
            if mcmd:
                rc, stdout, _ = cached_run(exe, shlex.split(mcmd, posix=True))
                if rc == 0:
                    parsed = parse_models_output(stdout, def_fam, pref)
                    flt = row.get("model_filter", "").strip()
                    rx = re.compile(flt) if flt else None
                    models = [m["id"] for m in parsed if rx is None or rx.search(m["id"])]
                    if flt and not models:
                        available = False
            if available and meter_kind == "agy_usage":
                rc, stdout, _ = cached_run(exe, ["usage"])
                if rc == 0:
                    al = match_usage_bucket(parse_agy_usage(stdout), row.get("meter_match", ""))
                    if al:
                        live_metered = True
                        al["reported_at"] = stamp
                        al["check_with"] = "agy usage (%s)" % row.get("meter_match", "")

            elif available and meter_kind == "codex_app_server":
                if exe not in codex_cache:
                    codex_cache[exe] = (codex_meter or read_codex_limits)(exe)
                al = codex_allowance(codex_cache[exe], row.get("meter_match", ""))
                if al:
                    live_metered = True
                    al["reported_at"] = stamp
                    al["check_with"] = "Codex App Server account/rateLimits/read"

        if not al and bus_view_data:
            bus_al = (bus_view_data.get("pool_allowances") or {}).get(pid)
            if not bus_al and pid in ("agy-gemini", "claude-code", "codex-openai"):
                bus_al = (bus_view_data.get("allowances") or {}).get(row.get("writer", ""))
            if bus_al:
                al = dict(bus_al)

        al.setdefault("check_with", row.get("meter_match", "") or row.get("meter_kind", ""))
        def_model = row.get("default_model", "").strip()
        if models and def_model not in models:
            chosen_model = models[0]
        else:
            chosen_model = def_model or (models[0] if models else "")

        if tier == "local":
            fams = sorted({model_family(m, "open-models", pref) for m in models} or {def_fam or "open-models"})
            verdict = "LOCAL" if available else "UNAVAILABLE"
            why = ("0 premium tokens (%d local models ready)" % len(models)) if available else "local runtime not reachable"
            hr = 100.0 if available else -1.0
        else:
            fams = sorted({model_family(m, def_fam, pref) for m in models}
                          or ({model_family(chosen_model, def_fam, pref)} if chosen_model else {def_fam}))
            if not available:
                verdict, why, hr = "UNAVAILABLE", "CLI or pool not present on this box", -1.0
            else:
                verdict, why = advise(al, now)
                hr = round(headroom(al, now), 1)

        out.append({
            "pool": pid,
            "agent": row.get("agent", ""),
            "writer": row.get("writer", ""),
            "tier": tier,
            "available": available,
            "executable": exe or "",
            "default_family": def_fam,
            "families": [f for f in fams if f and f != "unknown"],
            "default_model": chosen_model,
            "models": models,
            "invoke_args": row.get("invoke_args", ""),
            "meter_kind": meter_kind,
            "live_metered": live_metered,
            "allowance": al,
            "window_used": al.get("window_used", ""),
            "window_resets": al.get("window_resets", ""),
            "week_used": al.get("week_used", ""),
            "week_resets": al.get("week_resets", ""),
            "verdict": verdict,
            "why": why,
            "headroom": hr,
            "about": row.get("about", ""),
        })
    return out


def pool_summary(pools):
    avail = [p for p in pools if p.get("available")]
    all_fams = sorted({f for p in avail for f in p.get("families", []) if f})
    frontier = [f for f in all_fams if f != "open-models"]
    by_cli = {}
    for p in avail:
        if p.get("tier") == "premium" and p.get("executable"):
            by_cli.setdefault(os.path.basename(p["executable"]).lower(), []).append(p)
    multi_cli = []
    for cli_base, ps in sorted(by_cli.items()):
        fams = sorted({f for p in ps for f in p.get("families", [])})
        if len(ps) >= 2:
            multi_cli.append({"cli": cli_base, "pools": [p["pool"] for p in ps], "families": fams})
    spendable = sorted(
        (p for p in avail if p.get("tier") == "premium" and p.get("verdict") not in ("HANDOFF", "UNAVAILABLE")),
        key=lambda p: (-p.get("headroom", -1), p["pool"]),
    )
    pairs = []
    for i, a in enumerate(avail):
        for b in avail[i + 1:]:
            fa = a["families"][0] if a.get("families") else a.get("default_family", "")
            fb = b["families"][0] if b.get("families") else b.get("default_family", "")
            if fa and fb and fa != fb:
                pairs.append({"pool_a": a["pool"], "family_a": fa, "pool_b": b["pool"], "family_b": fb})
    return {
        "available_pools": [p["pool"] for p in avail],
        "frontier_families": frontier,
        "all_families": all_fams,
        "cross_family_ready": len(frontier) >= 2,
        "single_cli_multi_pool": multi_cli,
        "recommended_overflow": spendable[0]["pool"] if spendable else "",
        "cross_family_pairs": pairs,
    }


def auto_report_allowances(bus, writer, pools=None, state_path=None, reported_at=None):
    """Read live CLI quota meters for `writer` and write primary + secondary pool allowances to the switchboard."""
    pools = pools if pools is not None else discover_pools()
    stamp = reported_at or sb.utc()
    metered = [p for p in pools if p.get("writer") == writer and p.get("available") and p.get("tier") == "premium"
               and p.get("live_metered")
               and (p["allowance"].get("window_used") not in ("", None) or p["allowance"].get("week_used") not in ("", None))]
    if not metered:
        raise ValueError("no live-metered pools available for writer %r" % (writer,))
    written = []
    for idx, p in enumerate(metered):
        al = p["allowance"]
        body = allowance_body(
            plan=p["pool"],
            window_hours=al.get("window_hours", "5"),
            window_used=al.get("window_used", "unavailable"),
            window_resets=al.get("window_resets", ""),
            week_used=al.get("week_used", ""),
            week_resets=al.get("week_resets", ""),
            check_with=al.get("check_with", p.get("meter_kind", "")),
            reported_at=stamp,
        )
        key = "allowance" if idx == 0 else "pool-%s-allowance" % p["pool"]
        desc = ("My usage window (%s), for the handover budget" % p["pool"]) if idx == 0 else (
            "Independent secondary quota pool (%s, family %s)" % (p["pool"], ",".join(p.get("families", []))))
        ent_id = sb.remember(bus, writer, key, body, "reference", desc, state_path=state_path)
        written.append({"key": key, "id": ent_id, "pool": p["pool"], "body": body})
    return written


def build_invoke_argv(exe, invoke_args, prompt, model):
    """Build a safe `shell=False` argument vector from a pool row's invoke_args template."""
    if not exe:
        raise ValueError("missing executable for pool invocation")
    tokens = shlex.split(invoke_args or "", posix=True)
    vals = {"prompt": prompt, "model": model}
    argv = [exe]
    for tok in tokens:
        if tok == "{prompt}":
            argv.append(prompt)
        elif tok == "{model}":
            argv.append(model)
        else:
            argv.append(re.sub(r"\{(prompt|model)\}", lambda m: vals[m.group(1)], tok))
    return argv


def select_fanout_targets(pools, requested_pools=None, model_overrides=None, exclude_family="", include_local=False,
                          pick_best=0, prefixes=None):
    """Pick target pools/models for multi-pool execution while enforcing P35/P37 cross-family exclusion."""
    pref = load_family_prefixes(prefixes)
    overrides = model_overrides or {}
    ex = (exclude_family or "").strip().lower()
    by_id = {p["pool"]: p for p in pools}

    if requested_pools:
        candidates = []
        for pid in requested_pools:
            if pid not in by_id:
                raise ValueError("unknown pool: %r" % (pid,))
            if not by_id[pid].get("available"):
                raise ValueError("pool %r is not available on this computer" % (pid,))
            candidates.append(by_id[pid])
    else:
        candidates = [p for p in pools if p.get("available")
                      and (p.get("tier") == "premium" or (include_local and p.get("tier") == "local"))
                      and p.get("verdict") != "HANDOFF"]

    targets = []
    for p in candidates:
        pid = p["pool"]
        explicit_model = overrides.get(pid)
        model = explicit_model or p.get("default_model", "")
        def_fam = "open-models" if p.get("tier") == "local" else p.get("default_family", "")
        fam = model_family(model, def_fam, pref)
        if ex and fam == ex:
            alt = ""
            if not explicit_model:
                for cand_m in p.get("models", []):
                    if model_family(cand_m, def_fam, pref) != ex:
                        alt = cand_m
                        break
            if alt:
                model = alt
                fam = model_family(model, def_fam, pref)
            elif requested_pools:
                raise ValueError(
                    "pool %s model %s belongs to excluded family %r (cross-family check requires a different family)"
                    % (pid, model, ex)
                )
            else:
                continue
        exe = p.get("executable", "")
        inv = p.get("invoke_args", "").strip()
        if inv != "http_generate" and p.get("tier") == "local" and exe.startswith(("http://", "https://")):
            exe = find_cli("ollama", "~/AppData/Local/Programs/Ollama/ollama") or ""
            if not exe:
                if requested_pools:
                    raise ValueError("pool %s has HTTP tags but ollama CLI is not on PATH" % pid)
                continue
        targets.append({
            "pool": pid,
            "agent": p.get("agent", ""),
            "model": model,
            "family": fam,
            "executable": exe,
            "invoke_args": p.get("invoke_args", ""),
            "headroom": p.get("headroom", -1.0),
            "verdict": p.get("verdict", ""),
        })

    if pick_best and pick_best > 0:
        targets = sorted(targets, key=lambda t: (-t["headroom"], t["pool"]))[:pick_best]
    if not targets:
        raise ValueError("no available pools matched selection (exclude_family=%r)" % (ex,))
    return targets


def run_fanout(prompt, pools=None, requested_pools=None, model_overrides=None, exclude_family="", include_local=False,
               pick_best=0, timeout=120, runner=None, http_generate=None, prefixes=None):
    """Execute `prompt` across independent model pools and return verifiable SHA-256 receipts."""
    pools = pools if pools is not None else discover_pools(prefixes=prefixes)
    run_fn = runner or default_cli_runner
    gen_fn = http_generate or default_ollama_generate
    targets = select_fanout_targets(
        pools, requested_pools=requested_pools, model_overrides=model_overrides,
        exclude_family=exclude_family, include_local=include_local, pick_best=pick_best, prefixes=prefixes,
    )
    results = []
    for t in targets:
        t0 = time.time()
        try:
            if t["invoke_args"].strip() == "http_generate":
                rc, stdout, stderr = gen_fn(t["executable"], t["model"], prompt, timeout)
            else:
                argv = build_invoke_argv(t["executable"], t["invoke_args"], prompt, t["model"])
                rc, stdout, stderr = run_fn(argv, timeout)
        except subprocess.TimeoutExpired:
            rc, stdout, stderr = 124, "", "timed out after %ss" % timeout
        except (OSError, urllib.error.URLError) as exc:
            rc, stdout, stderr = 1, "", str(exc)
        elapsed_ms = int(round((time.time() - t0) * 1000))
        clean_out = (stdout or "").strip()
        results.append({
            "pool": t["pool"],
            "model": t["model"],
            "family": t["family"],
            "headroom": t["headroom"],
            "verdict": t["verdict"],
            "exit_code": rc,
            "elapsed_ms": elapsed_ms,
            "sha256": sha(clean_out.encode("utf-8")),
            "output": clean_out,
            "stderr": (stderr or "").strip(),
        })
    return results


def format_pools_report(pools, summary):
    lines = ["Independent model pools on this computer:"]
    for p in pools:
        status = p["verdict"] if p["available"] else "OFF"
        fams = ",".join(p["families"]) or p["default_family"]
        used = "win %s%% / wk %s%%" % (p["window_used"] or "?", p["week_used"] or "?") if p["tier"] == "premium" else "0 premium tokens"
        mcount = "%d models (default: %s)" % (len(p["models"]), p["default_model"]) if p["models"] else (
            "default: %s" % p["default_model"] if p["default_model"] else "no model list")
        lines.append("  %-15s %-11s [%-11s] %-22s %s — %s" % (p["pool"], status, fams, used, mcount, p["why"]))
    lines.append("")
    lines.append("Unlocked frontier families: %s (cross-family check ready: %s)" % (
        ", ".join(summary["frontier_families"]) or "none",
        "yes" if summary["cross_family_ready"] else "no",
    ))
    for mc in summary["single_cli_multi_pool"]:
        lines.append("Single-install multi-pool: %s unlocks %s (%s)" % (
            mc["cli"], " + ".join(mc["pools"]), ", ".join(mc["families"])))
    if summary["recommended_overflow"]:
        lines.append("Highest-headroom premium pool: %s" % summary["recommended_overflow"])
    return "\n".join(lines)


def parse_model_overrides(items):
    out = {}
    for item in items or []:
        if "=" not in item:
            raise ValueError("expected POOL=MODEL in --pool-model, got %r" % (item,))
        k, _, v = item.partition("=")
        out[k.strip()] = v.strip()
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("essentials", help="write DERPY.md, the one-page startup file for any LLM")
    e.add_argument("--out", default="-")
    s = sub.add_parser("snapshot", help="memory files (markdown with front matter) -> memory.csv")
    s.add_argument("--memory-dir", required=True)
    s.add_argument("--out", required=True)
    pl = sub.add_parser("pools", help="discover independent model pools, live quota meters and cross-family pairings")
    pl.add_argument("--bus", default="", help="optional Switchboard Bus folder to merge reported manual allowances")
    pl.add_argument("--listing")
    pl.add_argument("--json", action="store_true")
    fn = sub.add_parser("fanout", help="run a prompt across independent pools or a cross-family checker pool")
    fn.add_argument("--prompt", required=True, help="prompt text to send non-interactively")
    fn.add_argument("--pools", default="", help="comma-separated pool IDs (default: all available non-HANDOFF premium pools)")
    fn.add_argument("--pool-model", action="append", default=[], help="override a pool's model as POOL=MODEL")
    fn.add_argument("--exclude-family", default="", help="exclude an author's model family for P35/P37 cross-family checks")
    fn.add_argument("--include-local", action="store_true", help="include local Ollama pool in automatic selection")
    fn.add_argument("--pick-best", type=int, default=0, help="run only the top N pools by remaining headroom")
    fn.add_argument("--timeout", type=int, default=120, help="per-pool timeout in seconds")
    fn.add_argument("--json", action="store_true")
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
            p.add_argument("--auto", action="store_true",
                           help="auto-read live CLI meters (such as `agy usage`) and report all pools for this writer")
            p.add_argument("--pool", default="", help="optional secondary pool id (writes mem:<writer>/pool-<id>-allowance)")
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
    if a.cmd == "snapshot":
        rows = snapshot(a.memory_dir)
        write_rows(rows, MEM_FIELDS, a.out)
        print("%d memories -> %s" % (len(rows), a.out))
        return
    if a.cmd == "build":
        files = build(a.memory, a.bus, a.out, a.listing, a.prs)
        print("%d files -> %s" % (len(files), a.out))
        return
    if a.cmd == "pools":
        v = bus_view(sb.fold(open_bus(a.bus, a.listing).entries())) if a.bus else None
        pools = discover_pools(bus_view_data=v)
        summary = pool_summary(pools)
        if a.json:
            print(json.dumps({"pools": pools, "summary": summary}, indent=1))
        else:
            print(format_pools_report(pools, summary))
        return
    if a.cmd == "fanout":
        req = [x.strip() for x in a.pools.split(",") if x.strip()] or None
        overrides = parse_model_overrides(a.pool_model)
        res = run_fanout(
            a.prompt, requested_pools=req, model_overrides=overrides,
            exclude_family=a.exclude_family, include_local=a.include_local,
            pick_best=a.pick_best, timeout=a.timeout,
        )
        if a.json:
            print(json.dumps(res, indent=1))
        else:
            for r in res:
                print("=== %s (%s, family=%s, rc=%d, %dms, sha256=%s) ===" % (
                    r["pool"], r["model"], r["family"], r["exit_code"], r["elapsed_ms"], r["sha256"][:16]))
                print(r["output"] or r["stderr"])
        return
    bus = open_bus(a.bus, a.listing)
    if a.cmd == "allowance":
        if a.auto:
            for item in auto_report_allowances(bus, a.writer, state_path=a.state):
                print("%s (%s)" % (item["id"], item["pool"]))
            return
        body = allowance_body(plan=a.plan or a.pool, window_hours=a.window_hours, window_used=a.window_used,
                              window_resets=a.window_resets, week_used=a.week_used, week_resets=a.week_resets,
                              check_with=a.check_with, reported_at=sb.utc())
        key = "pool-%s-allowance" % a.pool if a.pool else "allowance"
        print(sb.remember(bus, a.writer, key, body, "reference",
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
