# SPDX-License-Identifier: Apache-2.0
"""W14: Deterministic credit lines from the read log (T26, P28, P29).

Computes exact community consultation credits (`Consulted:`), live-reply credits
(`Live contribution:`), and P29 multi-persona creation credits (`Agent created:`)
directly from the files actually read and creation event logs, omitting empty
categories per P28 so a model never misses or invents a credit.

  python modules/determinism/credits.py render --log READS.txt [--handoffs-dir DIR] [--scope all|record] [--json]
  python modules/determinism/credits.py check  --log READS.txt --reply REPLY.md [--handoffs-dir DIR]

Stdlib only. Driven by modules/determinism/rows/w14_credits.csv.
"""
import argparse
import csv
import glob
import json
import os
import posixpath
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
ROWS_CSV = os.path.join(HERE, "rows", "w14_credits.csv")

READ_TOOLS = {"read_file", "read", "view_file", "view_file_outline", "open_file", "cat"}
READ_ACTIONS = {"", "read", "view", "open", "file_read"}
FAIL_STATUSES = {"error", "failed", "denied", "refused", "skipped"}
EMPTY_TOKENS = {"none", "n/a", "na", "nothing", "-", "empty", "null"}
GATE_LINE_RE = re.compile(r"^(?:brief|(?:begin|finish)\s+gate)\s*\(", re.I)


def load_rules(path=ROWS_CSV):
    with open(path, encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    out = []
    for r in rows:
        out.append({
            "id": r["id"].strip(),
            "order": int(r["order"]),
            "community": r["community"].strip().lower(),
            "label": r["label"].strip(),
            "scope": r["scope"].strip().lower(),
            "pattern": r["pattern"].strip().replace("\\", "/"),
            "source": r.get("source", "").strip(),
            "notes": r.get("notes", "").strip(),
        })
    return out


def community_catalog(rules=None):
    """Canonical community key -> (order, label), plus lowercase alias -> community key."""
    rules = rules if rules is not None else load_rules()
    meta = {}
    aliases = {}
    for r in rules:
        c = r["community"]
        meta.setdefault(c, (r["order"], r["label"]))
        lbl = r["label"]
        aliases[c] = c
        aliases[lbl.lower()] = c
        # Extract both parts of "Hearth (Ember)" or "The Green (Chorus)"
        m = re.match(r"^(.+?)\s*\((.+?)\)$", lbl)
        if m:
            aliases[m.group(1).strip().lower()] = c
            aliases[m.group(2).strip().lower()] = c
    return meta, aliases


def normalize_path(raw):
    """Normalize Windows or POSIX file paths to clean lowercase-friendly POSIX segments."""
    s = (raw or "").strip().strip('"').strip("'")
    if not s:
        return ""
    s = s.replace("\\", "/")
    s = re.sub(r"^[A-Za-z]:/", "", s)
    s = re.sub(r"^/+", "", s)
    norm = posixpath.normpath(s)
    if norm in (".", ""):
        return ""
    return norm.lstrip("./")


def _glob_to_regex(pattern):
    """Convert a POSIX glob with ** support into a path-boundary regex."""
    pat = pattern.strip().replace("\\", "/").lstrip("/")
    if pat.startswith("**/"):
        prefix = r"(?:^|.*/)"
        pat = pat[3:]
    else:
        prefix = r"(?:^|.*/)"
    parts = []
    i = 0
    n = len(pat)
    while i < n:
        if pat[i:i + 3] == "/**":
            parts.append(r"(?:/.*)?")
            i += 3
        elif pat[i:i + 2] == "**":
            parts.append(r".*")
            i += 2
        elif pat[i] == "*":
            parts.append(r"[^/]*")
            i += 1
        elif pat[i] == "?":
            parts.append(r"[^/]")
            i += 1
        else:
            parts.append(re.escape(pat[i]))
            i += 1
    return re.compile(prefix + "".join(parts) + r"$", re.I)


def _truthy_ok(val):
    if val is None or val == "":
        return True
    if isinstance(val, bool):
        return val
    return str(val).strip().lower() not in ("false", "0", "no", "error", "failed", "denied")


def _extract_path_from_obj(obj):
    for key in ("path", "Path", "file_path", "file", "AbsolutePath", "target"):
        v = obj.get(key)
        if isinstance(v, str) and v.strip():
            return v.strip()
    for nested in ("args", "arguments", "input", "parameters", "function"):
        sub = obj.get(nested)
        if isinstance(sub, str) and sub.strip().startswith("{"):
            try:
                sub = json.loads(sub)
            except ValueError:
                sub = None
        if isinstance(sub, dict):
            found = _extract_path_from_obj(sub)
            if found:
                return found
    return ""


def _tool_name(obj):
    t = obj.get("tool") or obj.get("name")
    if isinstance(t, str) and t.strip():
        return t.strip().lower()
    fn = obj.get("function")
    if isinstance(fn, dict) and isinstance(fn.get("name"), str):
        return fn["name"].strip().lower()
    return ""


def _call_succeeded(obj):
    if not isinstance(obj, dict):
        return False
    if not _truthy_ok(obj.get("ok")) or obj.get("error"):
        return False
    if str(obj.get("status") or "").strip().lower() in FAIL_STATUSES:
        return False
    for sub_key in ("result", "function"):
        sub = obj.get(sub_key)
        if isinstance(sub, dict):
            if not _truthy_ok(sub.get("ok")) or sub.get("error"):
                return False
            if str(sub.get("status") or "").strip().lower() in FAIL_STATUSES:
                return False
    return True


def parse_read_log(path):
    """Parse plain-text, CSV, or JSONL read logs into {'reads': [...], 'live': [...], 'creations': [...]}."""
    if not os.path.isfile(path):
        raise FileNotFoundError(f"read log not found: {path}")
    reads, live, creations = [], [], []
    low = path.lower()

    if low.endswith(".csv"):
        with open(path, encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh):
                ok = _truthy_ok(row.get("ok")) and (row.get("status") or "").strip().lower() not in FAIL_STATUSES
                if not ok:
                    continue
                action = (row.get("action") or row.get("event") or "read").strip().lower()
                p = (row.get("path") or row.get("file") or "").strip()
                if action in READ_ACTIONS and p:
                    reads.append(p)
                elif action == "live_reply":
                    comm = (row.get("community") or "").strip()
                    speaker = (row.get("speaker") or "").strip()
                    if comm:
                        live.append((comm, speaker))
                elif action == "persona_creation":
                    raw_ids = [x.strip() for x in re.split(r"[|,]", row.get("source_persona_ids") or "") if x.strip()]
                    creations.append({
                        "event_id": (row.get("event_id") or "").strip(),
                        "agent_name": (row.get("agent_name") or row.get("agent_id") or "").strip(),
                        "source_persona_ids": raw_ids,
                    })
        return {"reads": reads, "live": live, "creations": creations}

    if low.endswith(".jsonl"):
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                s = line.strip()
                if not s:
                    continue
                try:
                    obj = json.loads(s)
                except ValueError:
                    continue
                if not _call_succeeded(obj):
                    continue
                ev = str(obj.get("event") or obj.get("type") or "").strip().lower()
                tool = _tool_name(obj)
                if ev == "live_reply":
                    comm = str(obj.get("community") or "").strip()
                    speaker = str(obj.get("speaker") or "").strip()
                    if comm:
                        live.append((comm, speaker))
                    continue
                if ev == "live_ask":
                    continue  # P28: live ask without an arrived reply is never a live contribution
                if ev == "persona_creation":
                    creations.append(obj)
                    continue
                if ev in ("read", "file_read") or tool in READ_TOOLS:
                    p = _extract_path_from_obj(obj)
                    if p:
                        reads.append(p)
                for call in obj.get("tool_calls") or []:
                    if _call_succeeded(call) and _tool_name(call) in READ_TOOLS:
                        p = _extract_path_from_obj(call)
                        if p:
                            reads.append(p)
        return {"reads": reads, "live": live, "creations": creations}

    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            reads.append(s)
    return {"reads": reads, "live": live, "creations": creations}


def _resolve_community(name, meta, aliases):
    key = (name or "").strip().lower()
    if key in aliases:
        c = aliases[key]
        return c, meta[c][1]
    return None, (name or "").strip()


def _format_creations(events, meta, aliases):
    """Fold P29 multi-persona creation events: deduplicate by event_id, require >=2 distinct personas."""
    seen_ids = set()
    out = []
    for ev in events:
        eid = str(ev.get("event_id") or "").strip()
        if eid:
            if eid in seen_ids:
                continue
            seen_ids.add(eid)
        agent = str(ev.get("agent_name") or ev.get("agent_id") or "").strip()
        raw_sources = ev.get("source_persona_ids") or []
        if isinstance(raw_sources, str):
            raw_sources = [x.strip() for x in re.split(r"[|,]", raw_sources) if x.strip()]
        distinct = []
        seen_p = set()
        for src in raw_sources:
            c, lbl = _resolve_community(str(src), meta, aliases)
            canon_key = c or lbl.lower()
            if not canon_key or canon_key in seen_p:
                continue
            seen_p.add(canon_key)
            distinct.append((meta[c][0] if c else 99, lbl))
        # P29: only genuinely multi-persona creations (>=2 distinct personas) produce an event credit.
        if not agent or len(distinct) < 2:
            continue
        distinct.sort(key=lambda x: (x[0], x[1].lower()))
        out.append(f"{agent} (from {', '.join(lbl for _, lbl in distinct)})")
    return out


def compute_credits(log_paths=(), handoffs_dir=None, scope="all", rules_path=ROWS_CSV):
    """Compute exact P28/P29 credit lines from read logs and optional P29 handoffs dir."""
    if scope not in ("all", "record"):
        raise ValueError(f"invalid scope {scope!r}; want 'all' or 'record'")
    rules = load_rules(rules_path)
    meta, aliases = community_catalog(rules)
    active_rules = [
        (r, _glob_to_regex(r["pattern"]))
        for r in rules
        if scope == "all" or r["scope"] == "record"
    ]

    consulted_map = {}  # community -> list of normalized matched paths
    live_entries = []
    seen_live = set()
    creation_events = []

    for lp in log_paths:
        parsed = parse_read_log(lp)
        for raw_p in parsed["reads"]:
            np = normalize_path(raw_p)
            if not np:
                continue
            for r, rx in active_rules:
                if rx.search(np):
                    consulted_map.setdefault(r["community"], []).append(np)
            # Also ingest P29 persona-creation JSON if explicitly present on disk
            if os.path.basename(np).startswith("persona-creation-") and np.endswith(".json") and os.path.isfile(raw_p):
                try:
                    with open(raw_p, encoding="utf-8") as fh:
                        creation_events.append(json.load(fh))
                except (OSError, ValueError):
                    pass
        for comm, speaker in parsed["live"]:
            c, lbl = _resolve_community(comm, meta, aliases)
            entry = f"{lbl} ({speaker})" if speaker else lbl
            key = (c or lbl.lower(), speaker.lower())
            if key not in seen_live:
                seen_live.add(key)
                live_entries.append((meta[c][0] if c else 99, entry))
        creation_events.extend(parsed["creations"])

    if handoffs_dir:
        if not os.path.isdir(handoffs_dir):
            raise FileNotFoundError(f"handoffs dir not found: {handoffs_dir}")
        for path in sorted(glob.glob(os.path.join(handoffs_dir, "persona-creation-*.json"))):
            try:
                with open(path, encoding="utf-8") as fh:
                    obj = json.load(fh)
                if isinstance(obj, dict):
                    creation_events.append(obj)
            except (OSError, ValueError):
                continue

    consulted = [
        meta[c][1]
        for c in sorted(consulted_map, key=lambda k: (meta[k][0], k))
    ]
    live_entries.sort(key=lambda x: (x[0], x[1].lower()))
    live = [entry for _, entry in live_entries]
    agents_created = _format_creations(creation_events, meta, aliases)

    return {
        "consulted": consulted,
        "live": live,
        "agents_created": agents_created,
        "evidence": {meta[c][1]: sorted(set(ps)) for c, ps in consulted_map.items()},
    }


def render_credits(result):
    """Render P28 credit lines, omitting empty categories completely."""
    lines = []
    if result.get("consulted"):
        lines.append("Consulted: " + ", ".join(result["consulted"]))
    if result.get("live"):
        lines.append("Live contribution: " + ", ".join(result["live"]))
    if result.get("agents_created"):
        lines.append("Agent created: " + ", ".join(result["agents_created"]))
    return ("\n".join(lines) + "\n") if lines else ""


def _split_top_level(val):
    """Split comma-separated credit entries only outside parentheses."""
    out, buf, depth = [], [], 0
    for ch in val:
        if ch == "(":
            depth += 1
            buf.append(ch)
        elif ch == ")":
            depth = max(0, depth - 1)
            buf.append(ch)
        elif ch == "," and depth == 0:
            item = "".join(buf).strip()
            if item:
                out.append(item)
            buf = []
        else:
            buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        out.append(tail)
    return out


def audit_reply(computed, reply_text, rules_path=ROWS_CSV):
    """Audit a reply's P28/P29 credit lines against computed read-log truth. Returns list of problems."""
    rules = load_rules(rules_path)
    meta, aliases = community_catalog(rules)
    problems = []

    claimed_consulted = []
    claimed_live = []
    claimed_agents = []

    for raw in (reply_text or "").splitlines():
        line = raw.strip()
        m = re.match(r"^(Consulted|Live contribution|Agent created)\s*:\s*(.*)$", line, re.I)
        if not m:
            continue
        cat, body = m.group(1).lower(), m.group(2).strip()
        if cat == "consulted" and GATE_LINE_RE.match(body):
            continue  # P52/P58 process-gate line, not a P28 community credit line
        if not body or body.lower() in EMPTY_TOKENS:
            problems.append(f"empty credit category emitted: {line}")
            continue
        if cat == "consulted":
            for item in _split_top_level(body):
                c, lbl = _resolve_community(item, meta, aliases)
                claimed_consulted.append(lbl if c else item)
        elif cat == "live contribution":
            for item in _split_top_level(body):
                claimed_live.append(item)
        elif cat == "agent created":
            for item in _split_top_level(body):
                claimed_agents.append(item)

    want_c = set(computed.get("consulted") or [])
    got_c = set(claimed_consulted)
    for missing in sorted(want_c - got_c):
        problems.append(f"missed consulted community: {missing}")
    for extra in sorted(got_c - want_c):
        problems.append(f"invented consulted community: {extra}")

    want_l = set(computed.get("live") or [])
    got_l = set(claimed_live)
    for missing in sorted(want_l - got_l):
        problems.append(f"missed live contribution: {missing}")
    for extra in sorted(got_l - want_l):
        problems.append(f"false live contribution (no reply in read log): {extra}")

    want_a = set(computed.get("agents_created") or [])
    got_a = set(claimed_agents)
    for missing in sorted(want_a - got_a):
        problems.append(f"missed agent creation credit: {missing}")
    for extra in sorted(got_a - want_a):
        problems.append(f"invented agent creation credit: {extra}")

    return problems


def main(argv=None):
    ap = argparse.ArgumentParser(description="W14: compute and verify P28/P29 credit lines from read logs.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("render", "check"):
        p = sub.add_parser(name)
        p.add_argument("--log", dest="logs", action="append", default=[], help="read log file (.txt, .csv, .jsonl)")
        p.add_argument("--handoffs-dir", dest="handoffs_dir", help="folder with P29 persona-creation-*.json files")
        p.add_argument("--scope", choices=("all", "record"), default="all")
        p.add_argument("--rules", default=ROWS_CSV)
        if name == "render":
            p.add_argument("--json", action="store_true")
        if name == "check":
            p.add_argument("--reply", required=True, help="reply markdown/text file to audit")
    a = ap.parse_args(argv)
    try:
        res = compute_credits(log_paths=a.logs, handoffs_dir=a.handoffs_dir, scope=a.scope, rules_path=a.rules)
    except (FileNotFoundError, ValueError) as e:
        sys.stderr.write(f"error: {e}\n")
        return 1
    if a.cmd == "render":
        if a.json:
            sys.stdout.write(json.dumps(res, indent=2, ensure_ascii=False) + "\n")
        else:
            sys.stdout.write(render_credits(res))
        return 0
    try:
        with open(a.reply, encoding="utf-8", errors="replace") as fh:
            reply_text = fh.read()
    except OSError as e:
        sys.stderr.write(f"error: {e}\n")
        return 1
    errs = audit_reply(res, reply_text, rules_path=a.rules)
    if errs:
        for e in errs:
            sys.stderr.write(f"FAIL: {e}\n")
        return 1
    sys.stdout.write("ok: credit lines match read log\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
