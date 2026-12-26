#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Process-document row twin verifier (std-Q3).

Every process document in the repository is listed in `rows/process-docs.csv`:
  - `checked_equal`: reproduced in memory from its declared rows and verified byte-for-byte
    against the committed markdown file (zero disk mutation).
  - `stop`: paired 1:1 with an explicit row in `rows/process-doc-stops.csv` recording why it
    is not yet reproduced from rows and the next step.

Also provides a generic row-to-Markdown renderer (`render_doc_rows`) for simple operational
process documents backed by `seq,kind,meta,text` CSVs (e.g. `installer/rows/for-chatgpt.csv`).

Run:
  python modules/process-log/process_docs.py check
  python modules/process-log/process_docs.py build [--id PD22]
  python modules/process-log/process_docs.py list

Stdlib only.
"""
import argparse
import csv
import importlib.util
import os
import pathlib
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(HERE, "rows")
REPO = os.path.dirname(os.path.dirname(HERE))
DOCS_CSV = os.path.join(ROWS, "process-docs.csv")
STOPS_CSV = os.path.join(ROWS, "process-doc-stops.csv")
WORKFLOWS_DIR = os.path.join(REPO, ".github", "workflows")
CENTRAL_WORKFLOW = "process-log.yml"
REQUIRED_EVENTS = ("pull_request", "push")

DOC_HEADER = ["id", "path", "status", "rows_source", "verifier", "ci_workflow", "note"]
STOP_HEADER = ["id", "path", "category", "why_not_rows_yet", "partial_checks", "next_step"]
DOC_ROWS_HEADER = ["seq", "kind", "meta", "text"]
VALID_STATUSES = {"checked_equal", "stop"}
VALID_BLOCK_KINDS = {"title", "h2", "h3", "paragraph", "step", "bullet", "code"}


def _read_csv(path, expected_header=None):
    with open(path, encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        if expected_header is not None and reader.fieldnames != expected_header:
            raise ValueError("%s: expected header %r, got %r" % (path, expected_header, reader.fieldnames))
        rows = []
        for idx, r in enumerate(reader, 2):
            if None in r or any(v is None for v in r.values()):
                raise ValueError("%s: line %d has wrong column count" % (path, idx))
            rows.append(r)
        return rows


def _is_safe_rel_posix(rel):
    """Require a clean repo-relative POSIX path with no traversal, absolute prefix or backslashes."""
    if not rel or "\\" in rel or rel.startswith("/") or os.path.isabs(rel):
        return False
    parts = rel.split("/")
    if any(p in ("", ".", "..") for p in parts):
        return False
    repo_real = os.path.realpath(REPO)
    target_real = os.path.realpath(os.path.join(REPO, *parts))
    return target_real == repo_real or target_real.startswith(repo_real + os.sep)


def _load_module(name, rel_path):
    """Load a repo Python module cleanly without polluting sys.modules with colliding names."""
    full_path = os.path.join(REPO, *rel_path.split("/"))
    mod_dir = os.path.dirname(full_path)
    if mod_dir not in sys.path:
        sys.path.insert(0, mod_dir)
    spec = importlib.util.spec_from_file_location(name, full_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def render_doc_rows(csv_path):
    """Render a `seq,kind,meta,text` process-document CSV to Markdown. Fails closed on bad rows."""
    rows = _read_csv(csv_path, expected_header=DOC_ROWS_HEADER)
    if not rows:
        raise ValueError("%s: empty doc rows" % csv_path)
    blocks = []
    expected_step = 1
    for idx, r in enumerate(rows, 1):
        try:
            seq = int(r["seq"])
        except (TypeError, ValueError):
            raise ValueError("%s: row %d has non-integer seq %r" % (csv_path, idx, r["seq"]))
        if seq != idx:
            raise ValueError("%s: row %d has seq=%d (expected %d)" % (csv_path, idx, seq, idx))
        kind = (r["kind"] or "").strip()
        meta = (r["meta"] or "").strip()
        text = (r["text"] or "").replace("\r\n", "\n")
        if kind not in VALID_BLOCK_KINDS:
            raise ValueError("%s: row %d has unknown kind %r" % (csv_path, idx, kind))
        if not text.strip():
            raise ValueError("%s: row %d has empty text" % (csv_path, idx))
        if kind in ("title", "h2", "h3") and "\n" in text:
            raise ValueError("%s: row %d heading must be single-line" % (csv_path, idx))
        if kind == "code" and "```" in text:
            raise ValueError("%s: row %d code block contains triple backticks" % (csv_path, idx))
        if kind == "step":
            prev_kind = blocks[-1][0] if blocks else None
            if prev_kind != "step":
                expected_step = 1
            if not meta or not meta.isdigit() or int(meta) != expected_step:
                raise ValueError("%s: step row %d expected meta=%d, got %r" % (csv_path, idx, expected_step, meta))
            expected_step += 1
        blocks.append((kind, meta, text))

    parts = []
    for i, (kind, meta, text) in enumerate(blocks):
        prev_kind = blocks[i - 1][0] if i > 0 else None
        if kind == "title":
            rendered = "# " + text
        elif kind == "h2":
            rendered = "## " + text
        elif kind == "h3":
            rendered = "### " + text
        elif kind == "paragraph":
            rendered = text
        elif kind == "step":
            rendered = "%s. %s" % (meta, text)
        elif kind == "bullet":
            rendered = "- " + text
        elif kind == "code":
            rendered = "```%s\n%s\n```" % (meta, text)
        else:
            raise ValueError("unhandled kind %r" % kind)
        if i == 0:
            parts.append(rendered)
        elif kind in ("step", "bullet") and prev_kind == kind:
            parts.append("\n" + rendered)
        else:
            parts.append("\n\n" + rendered)
    return "".join(parts) + "\n"


def _render_process_render(_row, cache):
    if "process_render" not in cache:
        mod = _load_module("_q3_process", "modules/process-log/process.py")
        cache["process_render"] = mod.render()
    return cache["process_render"]


def _render_process_catch(row, cache):
    if "process_catch" not in cache:
        mod = _load_module("_q3_process", "modules/process-log/process.py")
        cache["process_catch"] = mod.catch_pages(mod.changes())
    name = os.path.basename(row["path"])
    if name not in cache["process_catch"]:
        raise ValueError("catch_pages does not produce %r" % name)
    return cache["process_catch"][name]


def _render_handover_essentials(_row, cache):
    if "handover_essentials" not in cache:
        mod = _load_module("_q3_handover", "modules/handover/handover.py")
        cache["handover_essentials"] = mod.essentials()
    return cache["handover_essentials"]


def _render_get_derpy(_row, cache):
    if "get_derpy" not in cache:
        mod = _load_module("_q3_get_derpy", "modules/get-derpy/get_derpy.py")
        cache["get_derpy"] = mod.render()
    return cache["get_derpy"]


def _render_team_roster(_row, cache):
    if "team_roster" not in cache:
        mod = _load_module("_q3_team_roster", "team/build_team_page.py")
        cache["team_roster"] = mod.roster_md(mod.load())
    return cache["team_roster"]


def _render_coordination_view(row, cache):
    if "coordination_views" not in cache:
        mod = _load_module("_q3_coordination", "team/coordination/ledger.py")
        outs, _manifest, _probs = mod.build()
        cache["coordination_views"] = outs
    rel = row["path"]
    if rel not in cache["coordination_views"]:
        raise ValueError("team/coordination/ledger.py did not emit %r" % rel)
    return cache["coordination_views"][rel]


def _render_forks_report(_row, cache):
    if "forks_report" not in cache:
        mod = _load_module("_q3_forks", "modules/forks/forks.py")
        built_at_path = os.path.join(REPO, "modules", "forks", "views", "built-at.txt")
        with open(built_at_path, encoding="utf-8") as fh:
            built_at = fh.read().strip()
        _state, _a, _flags, outs = mod.build(at=built_at, write=False)
        cache["forks_report"] = outs["views/report.md"]
    return cache["forks_report"]


def _render_carry_view(_row, cache):
    if "carry_view" not in cache:
        mod = _load_module("_q3_carry", "modules/carry/carry.py")
        orig_here = mod.HERE
        with tempfile.TemporaryDirectory() as td:
            mod.HERE = pathlib.Path(td)
            try:
                mod.build()
            finally:
                mod.HERE = orig_here
            gen_path = os.path.join(td, "views", "CARRY.md")
            with open(gen_path, encoding="utf-8") as fh:
                cache["carry_view"] = fh.read().replace("\r\n", "\n")
    return cache["carry_view"]


def _render_ask_anyway_page(_row, cache):
    if "ask_anyway_page" not in cache:
        mod = _load_module("_q3_ask_anyway", "modules/ask-anyway/ask_anyway.py")
        cache["ask_anyway_page"] = mod.page(mod.load())
    return cache["ask_anyway_page"]


def _render_determinism_ledger(_row, cache):
    if "determinism_ledger" not in cache:
        mod = _load_module("_q3_determinism", "modules/determinism/determinism.py")
        cache["determinism_ledger"] = mod.render(mod.load())
    return cache["determinism_ledger"]


def _render_project_view(row, cache):
    if "project_views" not in cache:
        mod = _load_module("_q3_project", "team/project/build_project.py")
        state, outs, _manifest = mod.build()
        if getattr(state, "conn", None) is not None:
            state.conn.close()
        cache["project_views"] = outs
    rel = row["path"]
    if rel not in cache["project_views"]:
        raise ValueError("team/project/build_project.py did not emit %r" % rel)
    return cache["project_views"][rel]


def _render_doc_rows_verifier(row, _cache):
    sources = [s.strip() for s in row["rows_source"].split("|") if s.strip()]
    if len(sources) != 1:
        raise ValueError("%s: doc_rows verifier requires exactly 1 rows_source CSV, got %r" % (row["id"], sources))
    return render_doc_rows(os.path.join(REPO, *sources[0].split("/")))


VERIFIERS = {
    "process_render": _render_process_render,
    "process_catch": _render_process_catch,
    "handover_essentials": _render_handover_essentials,
    "get_derpy": _render_get_derpy,
    "team_roster": _render_team_roster,
    "coordination_view": _render_coordination_view,
    "forks_report": _render_forks_report,
    "carry_view": _render_carry_view,
    "ask_anyway_page": _render_ask_anyway_page,
    "determinism_ledger": _render_determinism_ledger,
    "project_view": _render_project_view,
    "doc_rows": _render_doc_rows_verifier,
}


def _default_stops_for(docs_csv):
    return os.path.join(os.path.dirname(os.path.abspath(docs_csv)), "process-doc-stops.csv")


def load_registry(docs_csv=DOCS_CSV, stops_csv=None):
    stops_csv = _default_stops_for(docs_csv) if stops_csv is None else stops_csv
    return _read_csv(docs_csv, expected_header=DOC_HEADER), _read_csv(stops_csv, expected_header=STOP_HEADER)


def validate_registry(doc_rows=None, stop_rows=None, docs_csv=DOCS_CSV, stops_csv=None):
    """Fail-closed validation of process-docs.csv and process-doc-stops.csv."""
    if doc_rows is None or stop_rows is None:
        loaded_docs, loaded_stops = load_registry(docs_csv, stops_csv)
        doc_rows = loaded_docs if doc_rows is None else doc_rows
        stop_rows = loaded_stops if stop_rows is None else stop_rows
    errors = []
    if not doc_rows:
        return ["process-docs.csv has no rows"]
    seen_ids, seen_paths = set(), set()
    stop_ids_in_docs = {}
    for r in doc_rows:
        did = (r.get("id") or "").strip()
        path = (r.get("path") or "").strip()
        status = (r.get("status") or "").strip()
        verifier = (r.get("verifier") or "").strip()
        sources = [s.strip() for s in (r.get("rows_source") or "").split("|") if s.strip()]
        if not did or not path:
            errors.append("row missing id or path: %r" % (r,))
            continue
        if did in seen_ids:
            errors.append("duplicate id %s" % did)
        seen_ids.add(did)
        if path in seen_paths:
            errors.append("duplicate path %s" % path)
        seen_paths.add(path)
        if not _is_safe_rel_posix(path):
            errors.append("%s: unsafe path %r" % (did, path))
        elif not os.path.isfile(os.path.join(REPO, *path.split("/"))):
            errors.append("%s: target file missing (%s)" % (did, path))
        if not sources:
            errors.append("%s: missing rows_source" % did)
        for src in sources:
            if not _is_safe_rel_posix(src):
                errors.append("%s: unsafe rows_source %r" % (did, src))
            elif not os.path.exists(os.path.join(REPO, *src.split("/"))):
                errors.append("%s: rows_source missing (%s)" % (did, src))
        if status not in VALID_STATUSES:
            errors.append("%s: invalid status %r" % (did, status))
            continue
        if status == "checked_equal":
            if verifier not in VERIFIERS:
                errors.append("%s: unknown verifier %r" % (did, verifier))
        else:
            stop_ids_in_docs[did] = path
            if verifier:
                errors.append("%s: stop row must not declare verifier %r" % (did, verifier))

    seen_stop_ids = set()
    for sr in stop_rows:
        sid = (sr.get("id") or "").strip()
        spath = (sr.get("path") or "").strip()
        if not sid or not spath:
            errors.append("stop row missing id or path: %r" % (sr,))
            continue
        if sid in seen_stop_ids:
            errors.append("duplicate stop id %s" % sid)
        seen_stop_ids.add(sid)
        if sid not in stop_ids_in_docs:
            errors.append("orphan stop row %s (%s) not marked status=stop in process-docs.csv" % (sid, spath))
        elif stop_ids_in_docs[sid] != spath:
            errors.append("stop row %s path mismatch (%s != %s)" % (sid, spath, stop_ids_in_docs[sid]))
        for col in ("category", "why_not_rows_yet", "next_step"):
            if not (sr.get(col) or "").strip():
                errors.append("stop row %s missing %s" % (sid, col))

    for did, path in sorted(stop_ids_in_docs.items()):
        if did not in seen_stop_ids:
            errors.append("undocumented stop %s (%s) missing from process-doc-stops.csv" % (did, path))
    return errors


def render_document(row, cache=None):
    cache = {} if cache is None else cache
    v = row["verifier"]
    if v not in VERIFIERS:
        raise ValueError("%s: unknown verifier %r" % (row["id"], v))
    return VERIFIERS[v](row, cache)


def _strip_yaml_comment(line):
    """Strip an unquoted `# ...` comment from a YAML line."""
    quote = None
    i = 0
    while i < len(line):
        ch = line[i]
        if quote is None:
            if ch in ("'", '"'):
                quote = ch
            elif ch == "#" and (i == 0 or line[i - 1].isspace()):
                return line[:i]
        elif ch == "\\" and quote == '"':
            i += 1
        elif ch == quote:
            if quote == "'" and i + 1 < len(line) and line[i + 1] == "'":
                i += 1
            else:
                quote = None
        i += 1
    return line


def _unquote_yaml(raw):
    s = raw.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ("'", '"'):
        inner = s[1:-1]
        if s[0] == "'":
            return inner.replace("''", "'")
        return inner.replace('\\"', '"').replace("\\\\", "\\")
    return s


def _parse_flow_list(raw):
    s = raw.strip()
    if not (s.startswith("[") and s.endswith("]")):
        raise ValueError("malformed inline YAML list: %r" % raw)
    inner = s[1:-1].strip()
    if not inner:
        return []
    items = []
    buf = []
    quote = None
    i = 0
    while i < len(inner):
        ch = inner[i]
        if quote is None:
            if ch in ("'", '"'):
                quote = ch
                buf.append(ch)
            elif ch == ",":
                items.append(_unquote_yaml("".join(buf)))
                buf = []
            else:
                buf.append(ch)
        else:
            buf.append(ch)
            if ch == "\\" and quote == '"' and i + 1 < len(inner):
                i += 1
                buf.append(inner[i])
            elif ch == quote:
                if quote == "'" and i + 1 < len(inner) and inner[i + 1] == "'":
                    i += 1
                    buf.append(inner[i])
                else:
                    quote = None
        i += 1
    if buf:
        items.append(_unquote_yaml("".join(buf)))
    return items


def parse_workflow_triggers(yaml_text):
    """Parse GitHub Actions `on:` event path/branch filters (stdlib only).

    Returns {event_name: {"paths": list|None, "paths-ignore": list|None, "branches": list|None}}.
    """
    events = {}
    lines = yaml_text.replace("\r\n", "\n").split("\n")
    in_on = False
    event_indent = None
    cur_event = None
    active_key = None
    active_indent = None

    for raw_line in lines:
        cleaned = _strip_yaml_comment(raw_line).rstrip()
        if not cleaned.strip():
            continue
        indent = len(cleaned) - len(cleaned.lstrip(" "))
        stripped = cleaned.lstrip(" ")

        if indent == 0:
            if stripped.startswith("on:"):
                rest = stripped[3:].strip()
                if rest.startswith("["):
                    for ev in _parse_flow_list(rest):
                        events[ev] = {"paths": None, "paths-ignore": None, "branches": None}
                    return events
                in_on = True
                event_indent = None
                cur_event = None
                active_key = None
                active_indent = None
                continue
            if in_on:
                break
            continue

        if not in_on:
            continue

        if event_indent is None:
            event_indent = indent

        if indent == event_indent and not stripped.startswith("- "):
            ev_name = stripped.split(":", 1)[0].strip()
            ev_name = _unquote_yaml(ev_name)
            cur_event = ev_name
            events.setdefault(cur_event, {"paths": None, "paths-ignore": None, "branches": None})
            active_key = None
            active_indent = None
            continue

        if cur_event is None:
            continue

        if stripped.startswith("- "):
            if active_key is not None and indent >= active_indent:
                events[cur_event][active_key].append(_unquote_yaml(stripped[2:]))
            continue

        if ":" in stripped:
            key, rest = stripped.split(":", 1)
            key = _unquote_yaml(key)
            rest = rest.strip()
            if key in ("paths", "paths-ignore", "branches"):
                if rest.startswith("["):
                    events[cur_event][key] = _parse_flow_list(rest)
                    active_key = None
                    active_indent = None
                elif rest == "":
                    events[cur_event][key] = []
                    active_key = key
                    active_indent = indent
                else:
                    events[cur_event][key] = [_unquote_yaml(rest)]
                    active_key = None
                    active_indent = None
            else:
                active_key = None
                active_indent = None

    return events


def _glob_to_regex(pattern):
    """Translate a GitHub Actions path/branch glob into an anchored regex."""
    out = [r"\A"]
    i = 0
    n = len(pattern)
    while i < n:
        if pattern[i:i + 3] == "**/":
            out.append("(?:.*/)?")
            i += 3
        elif pattern[i:i + 2] == "**":
            out.append(".*")
            i += 2
        elif pattern[i] == "*":
            out.append("[^/]*")
            i += 1
        elif pattern[i] == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(pattern[i]))
            i += 1
    out.append(r"\Z")
    return re.compile("".join(out))


def match_github_paths(rel_path, patterns):
    """Evaluate GitHub Actions ordered path patterns (including `!` negations)."""
    matched = False
    for raw in patterns:
        if not raw:
            continue
        if raw.startswith("!"):
            if _glob_to_regex(raw[1:]).match(rel_path):
                matched = False
        else:
            if _glob_to_regex(raw).match(rel_path):
                matched = True
    return matched


def _source_probe_paths(rel_src):
    """Return concrete file paths to test workflow trigger coverage for a rows_source entry."""
    full = os.path.join(REPO, *rel_src.split("/"))
    if os.path.isdir(full):
        probes = []
        for root, dirs, files in os.walk(full):
            dirs.sort()
            for fn in sorted(files):
                abs_f = os.path.join(root, fn)
                probes.append(os.path.relpath(abs_f, REPO).replace("\\", "/"))
        probes.append(rel_src.rstrip("/") + "/__probe__.csv")
        return probes
    return [rel_src]


def check_ci_triggers(doc_rows=None, docs_csv=DOCS_CSV, workflows_dir=WORKFLOWS_DIR, workflow_overrides=None):
    """Verify every checked_equal doc and its rows_source trigger every declared CI workflow on PR and push."""
    workflow_overrides = workflow_overrides or {}
    if doc_rows is None:
        doc_rows, _ = load_registry(docs_csv)
    errors = []
    parsed_cache = {}

    def _load_wf(wf_name):
        if wf_name in parsed_cache:
            return parsed_cache[wf_name]
        if wf_name in workflow_overrides:
            text = workflow_overrides[wf_name]
        else:
            if "/" in wf_name or "\\" in wf_name or ".." in wf_name or not wf_name.endswith((".yml", ".yaml")):
                raise ValueError("unsafe workflow name %r" % wf_name)
            wf_path = os.path.join(workflows_dir, wf_name)
            if not os.path.isfile(wf_path):
                raise FileNotFoundError("workflow missing: .github/workflows/%s" % wf_name)
            with open(wf_path, encoding="utf-8", newline="") as fh:
                text = fh.read()
        parsed_cache[wf_name] = parse_workflow_triggers(text)
        return parsed_cache[wf_name]

    for r in doc_rows:
        if r.get("status") != "checked_equal":
            continue
        did = r["id"]
        rel = r["path"]
        wfs = [w.strip() for w in (r.get("ci_workflow") or "").split("|") if w.strip()]
        if not wfs or "none" in wfs:
            errors.append("%s (%s): checked_equal row missing ci_workflow" % (did, rel))
            continue
        if CENTRAL_WORKFLOW not in wfs:
            errors.append("%s (%s): ci_workflow %r must include %s" % (did, rel, r.get("ci_workflow"), CENTRAL_WORKFLOW))
        sources = [s.strip() for s in (r.get("rows_source") or "").split("|") if s.strip()]
        watch_targets = [("doc", rel)]
        for src in sources:
            for probe in _source_probe_paths(src):
                watch_targets.append(("rows_source", probe))

        for wf in wfs:
            try:
                events = _load_wf(wf)
            except (OSError, ValueError) as exc:
                errors.append("%s (%s): workflow %s load failed: %s" % (did, rel, wf, exc))
                continue
            for ev in REQUIRED_EVENTS:
                if ev not in events:
                    errors.append("%s (%s): workflow %s missing on.%s trigger" % (did, rel, wf, ev))
                    continue
                cfg = events[ev]
                if ev == "push" and cfg["branches"] is not None:
                    if not match_github_paths("master", cfg["branches"]):
                        errors.append("%s (%s): workflow %s on.push.branches %r excludes master" % (
                            did, rel, wf, cfg["branches"]))
                for kind, target in watch_targets:
                    if cfg["paths"] is not None and not match_github_paths(target, cfg["paths"]):
                        errors.append("%s (%s): workflow %s on.%s.paths does not trigger on %s %s" % (
                            did, rel, wf, ev, kind, target))
                    if cfg["paths-ignore"] is not None and match_github_paths(target, cfg["paths-ignore"]):
                        errors.append("%s (%s): workflow %s on.%s.paths-ignore excludes %s %s" % (
                            did, rel, wf, ev, kind, target))
    return errors


def check_all(docs_csv=DOCS_CSV, stops_csv=None, doc_rows=None, stop_rows=None,
              overrides=None, workflow_overrides=None):
    """Validate the registry, CI workflow trigger coverage, and byte-for-byte row equality.

    overrides: optional dict {repo_relative_path: text_or_None} for deterministic drift testing
    without touching disk (None simulates a missing file).
    workflow_overrides: optional dict {workflow_filename: yaml_text} for deterministic trigger testing.
    Returns a list of error strings (empty list means all checks passed).
    """
    overrides = overrides or {}
    if doc_rows is None or stop_rows is None:
        try:
            loaded_docs, loaded_stops = load_registry(docs_csv, stops_csv)
        except (OSError, ValueError) as exc:
            return ["registry load failed: %s" % exc]
        doc_rows = loaded_docs if doc_rows is None else doc_rows
        stop_rows = loaded_stops if stop_rows is None else stop_rows
    errors = validate_registry(doc_rows=doc_rows, stop_rows=stop_rows)
    if errors:
        return errors
    errors.extend(check_ci_triggers(doc_rows=doc_rows, workflow_overrides=workflow_overrides))

    cache = {}
    for r in doc_rows:
        if r["status"] != "checked_equal":
            continue
        rel = r["path"]
        try:
            expected = render_document(r, cache=cache)
        except Exception as exc:
            errors.append("%s (%s): render failed: %s" % (r["id"], rel, exc))
            continue
        if rel in overrides:
            actual = overrides[rel]
            if actual is None:
                errors.append("%s (%s): file missing" % (r["id"], rel))
                continue
        else:
            full = os.path.join(REPO, *rel.split("/"))
            try:
                with open(full, encoding="utf-8", newline="") as fh:
                    actual = fh.read()
            except OSError as exc:
                errors.append("%s (%s): read failed: %s" % (r["id"], rel, exc))
                continue
        if actual != expected:
            errors.append("%s (%s): drifted from rows (%d vs %d bytes)" % (
                r["id"], rel, len(actual.encode("utf-8")), len(expected.encode("utf-8"))))
    return errors


def build_doc_rows(doc_id=None, docs_csv=DOCS_CSV):
    """Write every doc_rows-backed markdown file (or a single id) from its CSV rows."""
    doc_rows = _read_csv(docs_csv, expected_header=DOC_HEADER)
    wrote = []
    for r in doc_rows:
        if r["status"] != "checked_equal" or r["verifier"] != "doc_rows":
            continue
        if doc_id and r["id"] != doc_id:
            continue
        rendered = render_document(r)
        target = os.path.join(REPO, *r["path"].split("/"))
        with open(target, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(rendered)
        wrote.append(r["path"])
    return wrote


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check", help="verify every registered process document against its rows")
    b = sub.add_parser("build", help="rebuild doc_rows-backed process documents from their CSVs")
    b.add_argument("--id", dest="doc_id", default=None, help="only rebuild one document id (e.g. PD22)")
    sub.add_parser("list", help="print the registry summary")
    args = ap.parse_args(argv)

    if args.cmd == "check":
        doc_rows, stop_rows = load_registry()
        errs = check_all(doc_rows=doc_rows, stop_rows=stop_rows)
        if errs:
            for e in errs:
                print("FAIL " + e)
            return 1
        checked = sum(1 for r in doc_rows if r["status"] == "checked_equal")
        print("OK: %d/%d process docs checked equal against rows (%d documented stops)" % (
            checked, len(doc_rows), len(stop_rows)))
        return 0
    if args.cmd == "build":
        wrote = build_doc_rows(args.doc_id)
        print("wrote %d file(s): %s" % (len(wrote), ", ".join(wrote)))
        return 0
    if args.cmd == "list":
        doc_rows, _ = load_registry()
        for r in doc_rows:
            print("%-4s %-13s %-42s %s" % (r["id"], r["status"], r["path"], r["verifier"] or "-"))
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
