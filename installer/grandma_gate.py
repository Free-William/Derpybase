#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Grandma Gate U6 row loader and installer invariant/prompt checker. Standard library only."""
import csv
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROWS_DIR = HERE / "rows"
INVARIANTS_CSV = ROWS_DIR / "grandma-invariants.csv"
PROMPTS_CSV = ROWS_DIR / "grandma-prompts.csv"

_FALLBACK_AGENT_ENV = (
    "DERPY_AGENT",
    "CLAUDECODE",
    "CODEX_SANDBOX",
    "CODEX_SANDBOX_NETWORK_DISABLED",
    "GEMINI_CLI",
    "ANTIGRAVITY_AGENT",
    "CURSOR_AGENT",
)

_VALID_OWNER_WHO = frozenset({"headless", "any-agent"})
_VALID_OWNER_MATCH_PREFIXES = frozenset({"*", "has", "seq", "lacks", "from", "from-not-app", "file-outside-work"})


def _read_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def load_invariants(path=None):
    return _read_csv(Path(path) if path else INVARIANTS_CSV)


def load_prompts(path=None):
    return _read_csv(Path(path) if path else PROMPTS_CSV)


def agent_env_vars(path=None):
    p = Path(path) if path else INVARIANTS_CSV
    if not p.is_file():
        return _FALLBACK_AGENT_ENV
    rows = [r["key"].strip() for r in load_invariants(p) if r.get("category") == "agent_env" and r.get("key", "").strip()]
    return tuple(rows) if rows else _FALLBACK_AGENT_ENV


def extract_script_agent_env(text, kind):
    found = set()
    if kind == "ps1":
        if re.search(r"\$env:DERPY_AGENT\b", text):
            found.add("DERPY_AGENT")
        m = re.search(r"foreach\s*\(\s*\$v\s+in\s+([^\r\n)]+)\)", text)
        if m:
            found.update(re.findall(r'"([A-Z0-9_]+)"', m.group(1)))
    elif kind == "sh":
        if re.search(r"\$\{DERPY_AGENT(?::-)?\}", text):
            found.add("DERPY_AGENT")
        anchor = text.find('AGENT="${DERPY_AGENT:-}"')
        segment = text[anchor:] if anchor >= 0 else text
        m = re.search(r"for\s+v\s+in\s+([^;\r\n]+);", segment)
        if m:
            found.update(re.findall(r"\b([A-Z][A-Z0-9_]+)\b", m.group(1)))
    return found


def extract_script_prompts(text, kind):
    """Extract interactive prompt strings, counts, quick-mode prompt counts, step count, and mid-install count."""
    prompts = []
    step_nums = set()
    step1_pos = -1
    step6_pos = -1
    if kind == "ps1":
        for m in re.finditer(r'(?m)^\s*Step\s+"(\d+)\."', text):
            step_nums.add(int(m.group(1)))
            if m.group(1) == "1" and step1_pos < 0:
                step1_pos = m.start()
            if m.group(1) == "6":
                step6_pos = m.start()
        for m in re.finditer(r'\b(?:Ask|Pick\s+\$env:[A-Z0-9_]+)\s+"([^"]+)"', text):
            prompts.append((m.start(), m.group(1)))
    elif kind == "sh":
        for m in re.finditer(r'(?m)^\s*step\s+"(\d+)\."', text):
            step_nums.add(int(m.group(1)))
            if m.group(1) == "1" and step1_pos < 0:
                step1_pos = m.start()
            if m.group(1) == "6":
                step6_pos = m.start()
        for m in re.finditer(r'\bask\s+"([^"]+)"', text):
            prompts.append((m.start(), m.group(1)))

    unique_texts = []
    for pos, q in prompts:
        if q not in unique_texts:
            unique_texts.append(q)

    # Fresh mid-install prompts: prompts placed between Step 1 and Step 6 that run on a fresh install
    fresh_mid = 0
    if kind == "sh" and step1_pos >= 0 and step6_pos > step1_pos:
        mid_prompts = [(pos, q) for pos, q in prompts if step1_pos < pos < step6_pos]
        # When install.sh guards the post-step-2 block with CHOICES_DONE for fresh installs, fresh_mid is 0
        if mid_prompts and not re.search(r'if\s+\[\s+-z\s+"\$\{CHOICES_DONE:-\}"\s+\]', text):
            fresh_mid = len(mid_prompts)
    elif kind == "ps1" and step1_pos >= 0 and step6_pos > step1_pos:
        fresh_mid = sum(1 for pos, _ in prompts if step1_pos < pos < step6_pos)

    has_quick = bool(re.search(r"\[switch\]\$Quick" if kind == "ps1" else r"--quick\)", text))
    # In Quick mode, only data-tools and final Open Derpy Home prompts are asked (safe defaults skip postgres/auto-update/wake)
    if has_quick:
        quick_count = sum(1 for q in unique_texts if ("data tools" in q.lower() or "open derpy home" in q.lower()))
    else:
        quick_count = len(unique_texts)

    return {
        "prompts": unique_texts,
        "standard_prompts": len(unique_texts),
        "quick_prompts": quick_count,
        "fresh_mid_install_prompts": fresh_mid,
        "step_count": len(step_nums),
        "has_quick": has_quick,
    }


def _check_table_schema(path, id_col, required_cols, problems):
    if not path.is_file():
        problems.append("missing row table: %s" % path.name)
        return []
    rows = _read_csv(path)
    if not rows:
        problems.append("%s: empty table" % path.name)
        return []
    seen = set()
    for idx, r in enumerate(rows, 2):
        for col in required_cols:
            if not (r.get(col) or "").strip():
                problems.append("%s:%d: blank %s" % (path.name, idx, col))
        if id_col:
            key = (r.get(id_col) or "").strip()
            if key in seen:
                problems.append("%s:%d: duplicate %s %r" % (path.name, idx, id_col, key))
            seen.add(key)
    return rows


def check(installer_dir=None):
    """Validate Grandma Gate U6 rows, cross-script parity, owner-only alignment, and prompt guards."""
    base = Path(installer_dir) if installer_dir else HERE
    rows_dir = base / "rows"
    problems = []

    inv_rows = _check_table_schema(rows_dir / "grandma-invariants.csv", "id",
                                   ("id", "category", "key", "value", "enforced_in", "why"), problems)
    prm_rows = _check_table_schema(rows_dir / "grandma-prompts.csv", "id",
                                   ("id", "surface", "kind", "pattern", "rule", "why"), problems)
    owner_rows = _check_table_schema(base / "owner-only.csv", None,
                                     ("command", "match", "who", "why"), problems)
    _check_table_schema(base / "agent-apps.csv", "app", ("app", "vendor", "mode", "first_message"), problems)
    _check_table_schema(base / "friction.csv", "id", ("id", "what_happened", "status", "where"), problems)

    for idx, r in enumerate(owner_rows, 2):
        if r.get("who") not in _VALID_OWNER_WHO:
            problems.append("owner-only.csv:%d: unknown who %r" % (idx, r.get("who")))
        mk = (r.get("match") or "").partition(":")[0]
        if mk not in _VALID_OWNER_MATCH_PREFIXES:
            problems.append("owner-only.csv:%d: unknown match %r" % (idx, r.get("match")))

    ps1_path = base / "install.ps1"
    sh_path = base / "install.sh"
    derpy_path = base / "derpy.py"
    connect_path = base / "connect.py"
    for p in (ps1_path, sh_path, derpy_path, connect_path):
        if not p.is_file():
            problems.append("missing file: %s" % p.name)
    if problems and not all(p.is_file() for p in (ps1_path, sh_path, derpy_path, connect_path)):
        return {"ok": False, "problems": problems, "metrics": {}, "counts": {}}

    ps1 = ps1_path.read_text("utf-8-sig")
    sh = sh_path.read_text("utf-8")
    derpy_src = derpy_path.read_text("utf-8")
    connect_src = connect_path.read_text("utf-8")

    # 1. Agent env 3-way parity against U6 invariants
    expected_env = {r["key"].strip() for r in inv_rows if r.get("category") == "agent_env" and r.get("key", "").strip()}
    ps1_env = extract_script_agent_env(ps1, "ps1")
    sh_env = extract_script_agent_env(sh, "sh")
    if ps1_env != expected_env:
        problems.append("install.ps1 agent_env drift: missing=%s extra=%s" % (
            sorted(expected_env - ps1_env), sorted(ps1_env - expected_env)))
    if sh_env != expected_env:
        problems.append("install.sh agent_env drift: missing=%s extra=%s" % (
            sorted(expected_env - sh_env), sorted(sh_env - expected_env)))
    if "grandma_gate.agent_env_vars" not in derpy_src and not all(('"%s"' % v in derpy_src) for v in expected_env):
        problems.append("derpy.py AGENT_ENV does not load grandma_gate.agent_env_vars() or match U6 agent_env rows")

    # 2. owner-only.csv parity invariants
    owner_map = {(r["command"], r["match"]): r["who"] for r in owner_rows}
    for r in inv_rows:
        if r.get("category") == "owner_only_parity":
            cmd, _, match = r["key"].partition("|")
            want_who = r["value"].strip()
            got_who = owner_map.get((cmd, match))
            if got_who != want_who:
                problems.append("owner-only.csv parity %s: (%s, %s) expected who=%s got=%s" % (
                    r["id"], cmd, match, want_who, got_who))

    # 3. Script prompt extraction, budgets & jargon bans
    ps1_m = extract_script_prompts(ps1, "ps1")
    sh_m = extract_script_prompts(sh, "sh")
    inv_map = {r["key"]: r["value"] for r in inv_rows}

    want_steps = int(inv_map.get("install_steps", "6"))
    if ps1_m["step_count"] != want_steps:
        problems.append("install.ps1 step_count=%d expected=%d" % (ps1_m["step_count"], want_steps))
    if sh_m["step_count"] != want_steps:
        problems.append("install.sh step_count=%d expected=%d" % (sh_m["step_count"], want_steps))
    if "Same five steps" in ps1:
        problems.append("install.ps1 header still says 'Same five steps' instead of six")
    if "5. derpy" in sh and "6. Helpers" not in sh and "6. AI" not in sh:
        problems.append("install.sh header step list misses step 6")

    max_quick = int(inv_map.get("quick_max_prompts", "2"))
    if ps1_m["quick_prompts"] > max_quick:
        problems.append("install.ps1 quick_prompts=%d exceeds budget=%d" % (ps1_m["quick_prompts"], max_quick))
    if sh_m["quick_prompts"] > max_quick:
        problems.append("install.sh quick_prompts=%d exceeds budget=%d" % (sh_m["quick_prompts"], max_quick))

    max_mid = int(inv_map.get("fresh_mid_install_prompts", "0"))
    if sh_m["fresh_mid_install_prompts"] > max_mid:
        problems.append("install.sh fresh_mid_install_prompts=%d exceeds %d" % (sh_m["fresh_mid_install_prompts"], max_mid))

    # Prompt rules from grandma-prompts.csv
    jargon_hits = 0
    for pr in prm_rows:
        kind = pr["kind"]
        pat = pr["pattern"]
        rule = pr["rule"]
        if kind == "jargon_ban" and rule == "forbid":
            rx = re.compile(pat)
            for surf, plist in (("install.ps1", ps1_m["prompts"]), ("install.sh", sh_m["prompts"])):
                for q in plist:
                    if rx.search(q):
                        jargon_hits += 1
                        problems.append("%s %s jargon violation in prompt %r (matched %s)" % (pr["id"], surf, q, pat))
        elif rule == "required" and pr["surface"] == "install.ps1|install.sh":
            rx = re.compile(pat)
            if not rx.search(ps1):
                problems.append("%s install.ps1 missing required pattern %s" % (pr["id"], pat))
            if not rx.search(sh):
                problems.append("%s install.sh missing required pattern %s" % (pr["id"], pat))
        elif rule == "required" and pr["surface"] == "connect":
            for part in pat.split("|"):
                if part not in connect_src:
                    problems.append("%s connect.py missing required plain recovery text %r" % (pr["id"], part))

    # 4. Safety & uninstall & connect invariants
    if "write_in_work" not in derpy_src:
        problems.append("GI14: derpy.py write_agent_files does not use connect.write_in_work")
    if "$Work = $cfg[\"work\"]" in ps1:
        after_w = ps1[ps1.index('$Work = $cfg["work"]'):ps1.index("New-Item -ItemType Directory")]
        if not re.search(r'\$Work\s+-match\s+\'\[&"%', after_w):
            problems.append("GI15: install.ps1 does not re-validate $Work loaded from config.json")
    if "CUR_PG" not in sh or "CUR_WORK" not in sh:
        problems.append("GI16: install.sh reinstall does not preserve postgres and custom work")
    if "unschedule()" not in derpy_src or "DoNotExpandEnvironmentNames" not in derpy_src:
        problems.append("GI17: derpy.py uninstall must unschedule timer and preserve REG_EXPAND_SZ User PATH")
    if "expanduser" not in connect_src or "_is_link_folder" not in connect_src:
        problems.append("GI18: connect.py missing expanduser or direct link-folder detection")

    metrics = {
        "invariants": len(inv_rows),
        "prompts_rules": len(prm_rows),
        "owner_only_rows": len(owner_rows),
        "ps1_standard_prompts": ps1_m["standard_prompts"],
        "ps1_quick_prompts": ps1_m["quick_prompts"],
        "sh_standard_prompts": sh_m["standard_prompts"],
        "sh_quick_prompts": sh_m["quick_prompts"],
        "sh_fresh_mid_install_prompts": sh_m["fresh_mid_install_prompts"],
        "ps1_steps": ps1_m["step_count"],
        "sh_steps": sh_m["step_count"],
        "prompt_jargon_hits": jargon_hits,
    }
    return {
        "ok": not problems,
        "problems": problems,
        "metrics": metrics,
        "counts": {"invariants": len(inv_rows), "prompts": len(prm_rows), "owner_only": len(owner_rows)},
    }


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    as_json = "--json" in argv
    args = [a for a in argv if a != "--json"]
    cmd = args[0] if args else "check"
    if cmd != "check":
        sys.stderr.write("usage: grandma_gate.py check [--json]\n")
        return 2
    res = check()
    if as_json:
        print(json.dumps(res, indent=2, sort_keys=True))
    else:
        if res["ok"]:
            c = res["counts"]
            m = res["metrics"]
            print("ok: %d invariants, %d prompt rules, %d owner-only rows, quick prompts %d/%d, fresh mid-install %d, jargon %d" % (
                c["invariants"], c["prompts"], c["owner_only"],
                m["ps1_quick_prompts"], m["sh_quick_prompts"],
                m["sh_fresh_mid_install_prompts"], m["prompt_jargon_hits"]))
        else:
            for p in res["problems"]:
                print("FAIL: " + p)
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
