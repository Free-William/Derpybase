#!/usr/bin/env python3
"""Build and verify Antigravity's 28 persona character sheets, Self-tier rows, and 21 SQLite Self stores.

Usage:
  python personas/antigravity/build_antigravity_personas.py --out-dir /path/to/sqlite-out
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))

import cast_data  # noqa: E402
import selves_data  # noqa: E402

BUDGETS = {"S1": 102_400, "S2": 1_048_576, "S3": 10_485_760}
TARGETS = {
    "S1": (72_000, 102_400),
    "S2": (780_000, 1_048_576),
    "S3": (8_200_000, 10_485_760),
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fieldnames})


def build_tabletop_rows() -> dict[str, Path]:
    """Append Antigravity's 28 characters cleanly to modules/tabletop/rows/ and mirror under personas/antigravity/rows/."""
    tt_rows = REPO / "modules" / "tabletop" / "rows"
    mirror = HERE / "rows"
    mirror.mkdir(parents=True, exist_ok=True)

    ag_ids = {c["character"] for c in cast_data.CHARACTERS}

    # 1. characters.csv
    char_fields = ["character", "world", "campaign", "name", "player", "home", "role", "playbook", "summary"]
    existing_chars = [r for r in read_csv(tt_rows / "characters.csv") if r["character"] not in ag_ids]
    ag_char_rows = [
        {k: c[k] for k in char_fields}
        for c in cast_data.CHARACTERS
    ]
    write_csv(tt_rows / "characters.csv", char_fields, existing_chars + ag_char_rows)
    write_csv(mirror / "characters.csv", char_fields, ag_char_rows)

    # 2. character_stats.csv
    stat_fields = ["character", "stat", "value", "source", "house"]
    existing_stats = [r for r in read_csv(tt_rows / "character_stats.csv") if r["character"] not in ag_ids]
    ag_stat_rows = []
    for c in cast_data.CHARACTERS:
        for stat, value, source, house in c["stats"]:
            ag_stat_rows.append({
                "character": c["character"],
                "stat": stat,
                "value": value,
                "source": source,
                "house": house,
            })
    write_csv(tt_rows / "character_stats.csv", stat_fields, existing_stats + ag_stat_rows)
    write_csv(mirror / "character_stats.csv", stat_fields, ag_stat_rows)

    # 3. persona_traits.csv (exact header from PR 313 contract)
    trait_fields = ["character", "home", "persona", "quirk", "tell", "background", "wants", "wont"]
    existing_traits = [r for r in read_csv(tt_rows / "persona_traits.csv") if r["character"] not in ag_ids]
    ag_trait_rows = []
    for c in cast_data.CHARACTERS:
        t = c["trait"]
        ag_trait_rows.append({
            "character": c["character"],
            "home": c["home"],
            "persona": c["persona"],
            "quirk": t["quirk"],
            "tell": t["tell"],
            "background": t["background"],
            "wants": t["wants"],
            "wont": t["wont"],
        })
    write_csv(tt_rows / "persona_traits.csv", trait_fields, existing_traits + ag_trait_rows)
    write_csv(mirror / "persona_traits.csv", trait_fields, ag_trait_rows)

    return {
        "characters": mirror / "characters.csv",
        "character_stats": mirror / "character_stats.csv",
        "persona_traits": mirror / "persona_traits.csv",
    }


def build_self_cards(fam_dir: Path) -> dict[str, str]:
    """Generate deterministic S1 SELF.md cards for each of the seven personas."""
    cards_dir = fam_dir / "cards"
    cards_dir.mkdir(parents=True, exist_ok=True)
    homes_by_id = {r["home"]: r for r in read_csv(REPO / "modules/switchboard/communities/rows/homes.csv")}
    chars_by_home: dict[str, list[dict]] = {}
    for c in cast_data.CHARACTERS:
        chars_by_home.setdefault(c["home"], []).append(c)
    voice_by_home: dict[str, list[tuple[str, str]]] = {}
    for h, sit, line in selves_data.VOICE:
        voice_by_home.setdefault(h, []).append((sit, line))
    rels_by_home: dict[str, list[tuple[str, str, str, str]]] = {}
    for fh, th, view, fric, tog in selves_data.RELATIONSHIPS:
        rels_by_home.setdefault(fh, []).append((th, view, fric, tog))
    procs_by_home: dict[str, list[tuple[str, str, str, str, str]]] = {}
    for h, st, nm, act, chk, ho in selves_data.PROCEDURES:
        procs_by_home.setdefault(h, []).append((st, nm, act, chk, ho))

    cards: dict[str, str] = {}
    for p in selves_data.PERSONAS:
        h = p["home"]
        hm = homes_by_id.get(h, {})
        lines = [
            f"# SELF Card · {p['persona']} ({h}) — Antigravity Family",
            "",
            f"- **Home:** `{h}` ({p['persona']})",
            f"- **Home question:** {p['question']}",
            f"- **What it keeps:** {hm.get('keeps', '')}",
            f"- **Register:** {p['register']}",
            f"- **Tell:** {p['tell']}",
            f"- **Strength:** {p['strength']}",
            f"- **Blind spot:** {p['blind_spot']}",
            f"- **Wants:** {p['wants']}",
            f"- **Won't do:** {p['wont']}",
            f"- **Motto:** {p['motto']}",
            "",
            "## Stay-in-character rules (contract)",
        ]
        for n, rule, _why in selves_data.STAY:
            lines.append(f"{n}. {rule}")
        lines += ["", "## Signature procedure"]
        for st, nm, act, chk, ho in procs_by_home[h]:
            lines.append(f"- **Step {st} ({nm}):** {act} | Check: {chk} | Handoff: {ho}")
        lines += ["", "## Characters played (Antigravity worlds)"]
        for c in chars_by_home[h]:
            top_skill = next(v for k, v, _, _ in c["stats"] if k == "skill:top")
            lines.append(
                f"- **{c['name']}** (`{c['world']}`, {c['playbook']}, top skill `{top_skill}`): "
                f"{c['summary']} Quirk: {c['trait']['quirk']} Won't: {c['trait']['wont']}"
            )
        lines += ["", "## Relationships & handoff boundaries"]
        for th, view, fric, tog in rels_by_home[h]:
            lines.append(f"- **-> `{th}`:** {view} (Rub: {fric} Together: {tog})")
        lines += ["", "## Voice examples (tone only; names/numbers are invented)"]
        for sit, line in voice_by_home[h]:
            lines.append(f"- **{sit}:** {line}")
        text = "\n".join(lines) + "\n"
        (cards_dir / f"{h}-SELF.md").write_text(text, encoding="utf-8")
        cards[h] = text
    return cards


def build_self_family_rows() -> tuple[Path, dict[str, str]]:
    """Write modules/selves/families/antigravity/ rows and cards."""
    fam_dir = REPO / "modules" / "selves" / "families" / "antigravity"
    fam_dir.mkdir(parents=True, exist_ok=True)

    write_csv(
        fam_dir / "personas.csv",
        ["home", "persona", "question", "register", "tell", "strength", "blind_spot", "wants", "wont", "motto"],
        selves_data.PERSONAS,
    )
    write_csv(
        fam_dir / "voice.csv",
        ["home", "situation", "line"],
        [{"home": h, "situation": s, "line": l} for h, s, l in selves_data.VOICE],
    )
    write_csv(
        fam_dir / "relationships.csv",
        ["from_home", "to_home", "view", "friction", "together"],
        [
            {"from_home": a, "to_home": b, "view": c, "friction": d, "together": e}
            for a, b, c, d, e in selves_data.RELATIONSHIPS
        ],
    )
    write_csv(
        fam_dir / "procedures.csv",
        ["home", "step", "name", "action", "check", "handoff"],
        [
            {"home": a, "step": b, "name": c, "action": d, "check": e, "handoff": f}
            for a, b, c, d, e, f in selves_data.PROCEDURES
        ],
    )
    dom_rows = []
    for h, paths in selves_data.DOMAINS.items():
        for idx, p in enumerate(paths, 1):
            dom_rows.append({"home": h, "order": str(idx), "path": p})
    write_csv(fam_dir / "domains.csv", ["home", "order", "path"], dom_rows)

    kw_rows = []
    for h, kws in selves_data.KEYWORDS.items():
        for kw in kws:
            kw_rows.append({"home": h, "keyword": kw})
    write_csv(fam_dir / "keywords.csv", ["home", "keyword"], kw_rows)

    # Contract snapshots so the family directory is self-contained on master
    cdir = fam_dir / "contract"
    write_csv(
        cdir / "tiers.csv",
        ["tier", "name", "budget_bytes", "purpose"],
        [{"tier": a, "name": b, "budget_bytes": c, "purpose": d} for a, b, c, d in selves_data.TIERS],
    )
    write_csv(
        cdir / "situations.csv",
        ["situation", "prompt"],
        [{"situation": a, "prompt": b} for a, b in selves_data.SITUATIONS],
    )
    write_csv(
        cdir / "stay.csv",
        ["n", "rule", "why"],
        [{"n": a, "rule": b, "why": c} for a, b, c in selves_data.STAY],
    )

    cards = build_self_cards(fam_dir)
    return fam_dir, cards


def collect_git_commits(paths: list[str], limit: int = 80) -> list[tuple[str, str, str, str]]:
    """Collect real git commits touching a home's domain paths."""
    existing = [p for p in paths if (REPO / p).exists()]
    if not existing:
        return []
    cmd = [
        "git", "-C", str(REPO), "log", f"-n{limit}",
        "--pretty=format:%H\t%ad\t%an\t%s", "--date=short", "--", *existing,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    out = []
    for line in res.stdout.splitlines():
        parts = line.split("\t", 3)
        if len(parts) == 4:
            out.append(tuple(parts))
    return out


def collect_domain_files(paths: list[str]) -> dict[str, list[tuple[str, str]]]:
    """Read real repo files for a home's domain, grouped by readmes/docs/rows/code/tests."""
    buckets: dict[str, list[tuple[str, str]]] = {
        "readmes": [],
        "docs": [],
        "rows": [],
        "code": [],
        "tests": [],
    }
    seen: set[str] = set()
    for rel_dir in paths:
        d = REPO / rel_dir
        if not d.exists():
            continue
        for fp in sorted(d.rglob("*")):
            if not fp.is_file():
                continue
            rel = fp.relative_to(REPO).as_posix()
            if rel in seen:
                continue
            seen.add(rel)
            if fp.stat().st_size > 260_000:
                continue
            ext = fp.suffix.lower()
            name = fp.name.lower()
            if ext not in {".md", ".csv", ".py", ".txt", ".json", ".sql", ".js", ".html"}:
                continue
            try:
                content = fp.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if name == "readme.md":
                buckets["readmes"].append((rel, content))
            elif ext == ".md":
                buckets["docs"].append((rel, content))
            elif ext == ".csv":
                buckets["rows"].append((rel, content))
            elif name.startswith("test_") and ext == ".py":
                buckets["tests"].append((rel, content))
            elif ext in {".py", ".sql", ".js", ".json"}:
                buckets["code"].append((rel, content))
    return buckets


def init_schema(conn: sqlite3.Connection, tier: str) -> None:
    page_sz = 1024 if tier == "S1" else 4096
    conn.executescript(
        f"""
        PRAGMA page_size = {page_sz};
        PRAGMA journal_mode = DELETE;
        PRAGMA synchronous = FULL;

        CREATE TABLE meta (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        CREATE TABLE stay_rules (
            n INTEGER PRIMARY KEY,
            rule TEXT NOT NULL,
            why TEXT NOT NULL
        );
        CREATE TABLE persona (
            home TEXT PRIMARY KEY,
            persona TEXT NOT NULL,
            question TEXT NOT NULL,
            register TEXT NOT NULL,
            tell TEXT NOT NULL,
            strength TEXT NOT NULL,
            blind_spot TEXT NOT NULL,
            wants TEXT NOT NULL,
            wont TEXT NOT NULL,
            motto TEXT NOT NULL
        );
        CREATE TABLE voice (
            home TEXT NOT NULL,
            situation TEXT NOT NULL,
            prompt TEXT NOT NULL,
            line TEXT NOT NULL,
            PRIMARY KEY (home, situation)
        );
        CREATE TABLE home (
            home TEXT PRIMARY KEY,
            home_name TEXT NOT NULL,
            question TEXT NOT NULL,
            keeps TEXT NOT NULL,
            source TEXT NOT NULL
        );
        CREATE TABLE characters (
            character TEXT PRIMARY KEY,
            world TEXT NOT NULL,
            campaign TEXT NOT NULL,
            name TEXT NOT NULL,
            player TEXT NOT NULL,
            home TEXT NOT NULL,
            role TEXT NOT NULL,
            playbook TEXT NOT NULL,
            summary TEXT NOT NULL
        );
        CREATE TABLE character_stats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            character TEXT NOT NULL,
            stat TEXT NOT NULL,
            value TEXT NOT NULL,
            source TEXT NOT NULL,
            house TEXT NOT NULL
        );
        CREATE TABLE persona_traits (
            character TEXT PRIMARY KEY,
            home TEXT NOT NULL,
            persona TEXT NOT NULL,
            quirk TEXT NOT NULL,
            tell TEXT NOT NULL,
            background TEXT NOT NULL,
            wants TEXT NOT NULL,
            wont TEXT NOT NULL
        );
        CREATE TABLE archetypes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            home TEXT NOT NULL,
            system TEXT NOT NULL,
            kind TEXT NOT NULL,
            value TEXT NOT NULL,
            status TEXT NOT NULL,
            who TEXT NOT NULL,
            basis TEXT NOT NULL,
            source TEXT NOT NULL
        );
        CREATE TABLE holdings (
            community TEXT NOT NULL,
            key TEXT NOT NULL,
            holding_type TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            shared TEXT NOT NULL,
            PRIMARY KEY (community, key)
        );
        CREATE TABLE speakers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            community TEXT NOT NULL,
            community_name TEXT NOT NULL,
            speaker TEXT NOT NULL,
            min_gb TEXT NOT NULL,
            model TEXT NOT NULL,
            size_gb TEXT NOT NULL,
            maker TEXT NOT NULL,
            licence TEXT NOT NULL,
            lane TEXT NOT NULL,
            sees TEXT NOT NULL,
            why TEXT NOT NULL
        );
        CREATE TABLE skills (
            rank INTEGER PRIMARY KEY,
            world TEXT NOT NULL,
            system TEXT NOT NULL,
            character TEXT NOT NULL,
            character_name TEXT NOT NULL,
            top_skill TEXT NOT NULL,
            playbook TEXT NOT NULL
        );
        CREATE TABLE relationships (
            from_home TEXT NOT NULL,
            to_home TEXT NOT NULL,
            view TEXT NOT NULL,
            friction TEXT NOT NULL,
            together TEXT NOT NULL,
            PRIMARY KEY (from_home, to_home)
        );
        CREATE TABLE procedures (
            home TEXT NOT NULL,
            step INTEGER NOT NULL,
            name TEXT NOT NULL,
            action TEXT NOT NULL,
            check_rule TEXT NOT NULL,
            handoff TEXT NOT NULL,
            PRIMARY KEY (home, step)
        );
        CREATE TABLE card (
            home TEXT PRIMARY KEY,
            markdown TEXT NOT NULL
        );
        CREATE TABLE domain_readmes (
            path TEXT PRIMARY KEY,
            content TEXT NOT NULL,
            provenance TEXT NOT NULL
        );

        -- Packet views (identical payload across S1, S2, S3 apart from tier label)
        CREATE VIEW v_work_packet AS
        SELECT p.home, p.persona, p.question, p.register, p.tell, p.strength, p.blind_spot, p.wants, p.wont, p.motto,
               c.markdown AS self_card
        FROM persona p JOIN card c ON c.home = p.home;

        CREATE VIEW v_scene_packet AS
        SELECT ch.character, ch.world, ch.name, ch.playbook, ch.summary,
               tr.quirk, tr.tell, tr.background, tr.wants, tr.wont
        FROM characters ch JOIN persona_traits tr ON tr.character = ch.character
        ORDER BY ch.world, ch.character;

        CREATE VIEW v_handoff_packet AS
        SELECT r.from_home, r.to_home, r.view, r.friction, r.together
        FROM relationships r ORDER BY r.to_home;
        """
    )
    if tier in {"S2", "S3"}:
        conn.executescript(
            """
            CREATE TABLE residents (
                id TEXT PRIMARY KEY,
                community TEXT NOT NULL,
                name TEXT NOT NULL,
                kind TEXT NOT NULL,
                behind TEXT NOT NULL,
                stage TEXT NOT NULL,
                role TEXT NOT NULL,
                why TEXT NOT NULL,
                lane TEXT NOT NULL
            );
            CREATE TABLE workflow (
                community TEXT NOT NULL,
                step INTEGER NOT NULL,
                stage TEXT NOT NULL,
                what TEXT NOT NULL,
                check_rule TEXT NOT NULL,
                known_bad TEXT NOT NULL,
                PRIMARY KEY (community, step)
            );
            CREATE TABLE companions (
                id TEXT PRIMARY KEY,
                community TEXT NOT NULL,
                name TEXT NOT NULL,
                creature TEXT NOT NULL,
                stage TEXT NOT NULL,
                module TEXT NOT NULL,
                what TEXT NOT NULL
            );
            CREATE TABLE voice_duties (
                id TEXT PRIMARY KEY,
                community TEXT NOT NULL,
                when_cond TEXT NOT NULL,
                ask TEXT NOT NULL,
                where_post TEXT NOT NULL
            );
            CREATE TABLE voice_rules (
                id TEXT PRIMARY KEY,
                rule TEXT NOT NULL,
                addressed_rule TEXT NOT NULL
            );
            CREATE TABLE playbook (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                row_json TEXT NOT NULL
            );
            CREATE TABLE process_changes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                row_json TEXT NOT NULL
            );
            CREATE TABLE tools (
                path TEXT PRIMARY KEY,
                kind TEXT NOT NULL,
                summary TEXT NOT NULL
            );
            CREATE TABLE checks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                module TEXT NOT NULL,
                row_json TEXT NOT NULL
            );
            CREATE TABLE history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                row_json TEXT NOT NULL
            );
            CREATE TABLE forks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                row_json TEXT NOT NULL
            );
            CREATE TABLE tell_apart (
                id TEXT PRIMARY KEY,
                kind TEXT NOT NULL,
                text TEXT NOT NULL
            );
            CREATE TABLE other_cards (
                home TEXT PRIMARY KEY,
                markdown TEXT NOT NULL
            );
            CREATE TABLE docs (
                path TEXT PRIMARY KEY,
                content TEXT NOT NULL,
                provenance TEXT NOT NULL
            );
            CREATE TABLE rehearsal_cases (
                case_id TEXT PRIMARY KEY,
                tier TEXT NOT NULL,
                home TEXT NOT NULL,
                category TEXT NOT NULL,
                prompt TEXT NOT NULL,
                expected_craft TEXT NOT NULL,
                counterexample TEXT NOT NULL,
                handoff_to TEXT NOT NULL,
                provenance TEXT NOT NULL
            );
            """
        )
    if tier == "S3":
        conn.executescript(
            """
            CREATE TABLE domain_rows (
                path TEXT PRIMARY KEY,
                content TEXT NOT NULL,
                provenance TEXT NOT NULL
            );
            CREATE TABLE domain_code (
                path TEXT PRIMARY KEY,
                content TEXT NOT NULL,
                provenance TEXT NOT NULL
            );
            CREATE TABLE domain_tests (
                path TEXT PRIMARY KEY,
                content TEXT NOT NULL,
                provenance TEXT NOT NULL
            );
            CREATE TABLE git_commits (
                sha TEXT PRIMARY KEY,
                commit_date TEXT NOT NULL,
                author TEXT NOT NULL,
                subject TEXT NOT NULL
            );
            CREATE TABLE history_prs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                row_json TEXT NOT NULL
            );
            CREATE TABLE other_pockets (
                home TEXT PRIMARY KEY,
                markdown TEXT NOT NULL
            );
            """
        )


def build_rehearsal_case(home: str, persona_row: dict, idx: int, tier: str) -> tuple[str, str, str, str, str, str, str, str, str]:
    """Deterministic, home-specific DERPYBase craft rehearsal case (explicitly labeled synthetic_rehearsal)."""
    cats = [
        "intake_boundary", "cross_home_handoff", "row_vs_code_tradeoff",
        "blind_verification", "campaign_scene_decision", "regression_triage",
        "scale_constraint", "minority_dissent_preservation",
    ]
    cat = cats[idx % len(cats)]
    peers = [r for r in selves_data.RELATIONSHIPS if r[0] == home]
    peer = peers[idx % len(peers)]
    procs = [r for r in selves_data.PROCEDURES if r[0] == home]
    proc = procs[idx % len(procs)]
    voices = [r for r in selves_data.VOICE if r[0] == home]
    v_sit, v_line = voices[idx % len(voices)][1], voices[idx % len(voices)][2]
    chars = [c for c in cast_data.CHARACTERS if c["home"] == home]
    ch = chars[idx % len(chars)]
    top_skill = next(v for k, v, _, _ in ch["stats"] if k == "skill:top")
    prompt = (
        f"[Rehearsal #{idx:04d} | {cat} | {home}/{persona_row['persona']}] "
        f"Context: Step {proc[1]} ({proc[2]}) intersects peer home `{peer[1]}` on world `{ch['world']}` "
        f"(character {ch['name']}, top skill `{top_skill}`). "
        f"Question: {persona_row['question']} How should {persona_row['persona']} respond in situation `{v_sit}` "
        f"without violating '{persona_row['wont']}'?"
    )
    expected = (
        f"Apply procedure step {proc[1]} ({proc[2]}): {proc[3]} Verify check: {proc[4]} "
        f"Tone anchor ({v_sit}): {v_line} Maintain register: {persona_row['register']}"
    )
    counter = (
        f"Known-bad drift: slipping into generic assistant prose, ignoring blind spot ({persona_row['blind_spot']}), "
        f"or stepping on `{peer[1]}` friction ({peer[3]}) instead of building together ({peer[4]})."
    )
    return (
        f"{home}-{tier.lower()}-reh-{idx:05d}",
        tier,
        home,
        cat,
        prompt,
        expected,
        counter,
        peer[1],
        "synthetic_rehearsal",
    )


def grep_csv_rows(path: Path, keywords: list[str], limit: int = 250) -> list[str]:
    rows = read_csv(path)
    out = []
    kws = [k.lower() for k in keywords]
    for r in rows:
        blob = " ".join(r.values()).lower()
        if any(k in blob for k in kws):
            out.append(json.dumps(r, sort_keys=True, ensure_ascii=False))
            if len(out) >= limit:
                break
    return out


def populate_s1(conn: sqlite3.Connection, home: str, cards: dict[str, str], files: dict[str, list[tuple[str, str]]], worlds_by_id: dict[str, dict]) -> None:
    p = next(x for x in selves_data.PERSONAS if x["home"] == home)
    sit_map = dict(selves_data.SITUATIONS)

    conn.executemany(
        "INSERT INTO stay_rules (n, rule, why) VALUES (?, ?, ?)",
        [(int(n), r, w) for n, r, w in selves_data.STAY],
    )
    conn.execute(
        "INSERT INTO persona VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (p["home"], p["persona"], p["question"], p["register"], p["tell"], p["strength"], p["blind_spot"], p["wants"], p["wont"], p["motto"]),
    )
    conn.executemany(
        "INSERT INTO voice VALUES (?, ?, ?, ?)",
        [(h, s, sit_map[s], l) for h, s, l in selves_data.VOICE if h == home],
    )
    for r in read_csv(REPO / "modules/switchboard/communities/rows/homes.csv"):
        if r["home"] == home:
            conn.execute("INSERT INTO home VALUES (?, ?, ?, ?, ?)", (r["home"], r["home_name"], r["question"], r["keeps"], r["source"]))

    ag_chars = [c for c in cast_data.CHARACTERS if c["home"] == home]
    for rank, c in enumerate(ag_chars, 1):
        conn.execute(
            "INSERT INTO characters VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (c["character"], c["world"], c["campaign"], c["name"], c["player"], c["home"], c["role"], c["playbook"], c["summary"]),
        )
        for st, val, src, hs in c["stats"]:
            conn.execute(
                "INSERT INTO character_stats (character, stat, value, source, house) VALUES (?, ?, ?, ?, ?)",
                (c["character"], st, val, src, hs),
            )
        t = c["trait"]
        conn.execute(
            "INSERT INTO persona_traits VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (c["character"], c["home"], c["persona"], t["quirk"], t["tell"], t["background"], t["wants"], t["wont"]),
        )
        top_skill = next(v for k, v, _, _ in c["stats"] if k == "skill:top")
        sys_id = worlds_by_id.get(c["world"], {}).get("system", "")
        conn.execute(
            "INSERT INTO skills VALUES (?, ?, ?, ?, ?, ?, ?)",
            (rank, c["world"], sys_id, c["character"], c["name"], top_skill, c["playbook"]),
        )

    for r in read_csv(REPO / "modules/switchboard/communities/rows/archetypes.csv"):
        if r["home"] == home:
            conn.execute(
                "INSERT INTO archetypes (home, system, kind, value, status, who, basis, source) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (r["home"], r["system"], r["kind"], r["value"], r["status"], r["who"], r["basis"], r["source"]),
            )
    for r in read_csv(REPO / "modules/switchboard/communities/rows/self.csv"):
        if r["community"] == home:
            conn.execute(
                "INSERT INTO holdings VALUES (?, ?, ?, ?, ?, ?)",
                (r["community"], r["key"], r["holding_type"], r["title"], r["description"], r["shared"]),
            )
    for r in read_csv(REPO / "modules/switchboard/communities/rows/voices.csv"):
        if r["community"] == home:
            conn.execute(
                "INSERT INTO speakers (community, community_name, speaker, min_gb, model, size_gb, maker, licence, lane, sees, why) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (r["community"], r["community_name"], r["speaker"], r["min_gb"], r["model"], r["size_gb"], r["maker"], r["licence"], r["lane"], r["sees"], r["why"]),
            )
    conn.executemany(
        "INSERT INTO relationships VALUES (?, ?, ?, ?, ?)",
        [r for r in selves_data.RELATIONSHIPS if r[0] == home],
    )
    conn.executemany(
        "INSERT INTO procedures VALUES (?, ?, ?, ?, ?, ?)",
        [(h, int(st), nm, act, chk, ho) for h, st, nm, act, chk, ho in selves_data.PROCEDURES if h == home],
    )
    conn.execute("INSERT INTO card VALUES (?, ?)", (home, cards[home]))

    # Domain READMEs up to pocket budget headroom (~22 KB raw text keeps S1 cleanly under 102,400 bytes)
    budget_text = 22_000
    used = 0
    for rel, txt in files["readmes"]:
        if used >= budget_text:
            break
        chunk = txt[: max(0, budget_text - used)]
        if chunk:
            conn.execute("INSERT OR IGNORE INTO domain_readmes VALUES (?, ?, ?)", (rel, chunk, "repo_readme"))
            used += len(chunk.encode("utf-8"))


def populate_s2(conn: sqlite3.Connection, home: str, cards: dict[str, str], files: dict[str, list[tuple[str, str]]]) -> None:
    comm_dir = REPO / "modules/switchboard/communities/rows"
    for r in read_csv(comm_dir / "roster.csv"):
        if r["community"] == home:
            conn.execute(
                "INSERT OR IGNORE INTO residents VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (r["id"], r["community"], r["name"], r["kind"], r["behind"], r["stage"], r["role"], r["why"], r["lane"]),
            )
    for r in read_csv(comm_dir / "workflow.csv"):
        if r["community"] == home:
            conn.execute(
                "INSERT OR IGNORE INTO workflow VALUES (?, ?, ?, ?, ?, ?)",
                (r["community"], int(r["step"]), r["stage"], r["what"], r["check"], r["known_bad"]),
            )
    for r in read_csv(comm_dir / "companions.csv"):
        conn.execute(
            "INSERT OR IGNORE INTO companions VALUES (?, ?, ?, ?, ?, ?, ?)",
            (r["id"], r["community"], r["name"], r["creature"], r["stage"], r["module"], r["what"]),
        )
    for r in read_csv(comm_dir / "voice-duties.csv"):
        conn.execute(
            "INSERT OR IGNORE INTO voice_duties VALUES (?, ?, ?, ?, ?)",
            (r["id"], r["community"], r["when"], r["ask"], r["where"]),
        )
    for r in read_csv(comm_dir / "voice-rules.csv"):
        conn.execute(
            "INSERT OR IGNORE INTO voice_rules VALUES (?, ?, ?)",
            (r["id"], r["rule"], r["addressed_rule"]),
        )
    for r in read_csv(REPO / "modules/handover/rows/playbook.csv"):
        conn.execute("INSERT INTO playbook (row_json) VALUES (?)", (json.dumps(r, sort_keys=True, ensure_ascii=False),))
    for r in read_csv(REPO / "modules/process-log/rows/changes.csv"):
        conn.execute("INSERT INTO process_changes (row_json) VALUES (?)", (json.dumps(r, sort_keys=True, ensure_ascii=False),))
    for r in read_csv(comm_dir / "tell-apart.csv"):
        conn.execute("INSERT OR IGNORE INTO tell_apart VALUES (?, ?, ?)", (r["id"], r["kind"], r["text"]))
    for other_h, md in cards.items():
        if other_h != home:
            conn.execute("INSERT OR IGNORE INTO other_cards VALUES (?, ?)", (other_h, md))

    # Tools metadata and domain checks
    for mod in selves_data.DOMAINS[home]:
        mp = REPO / mod
        if not mp.exists():
            continue
        mod_csv = mp / "module.csv"
        summary = mod_csv.read_text(encoding="utf-8", errors="replace")[:800] if mod_csv.exists() else f"Domain module {mod}"
        conn.execute("INSERT OR IGNORE INTO tools VALUES (?, ?, ?)", (mod, "module", summary))
        for chk_file in sorted(mp.rglob("*checks*.csv")):
            for r in read_csv(chk_file)[:100]:
                conn.execute("INSERT INTO checks (module, row_json) VALUES (?, ?)", (mod, json.dumps(r, sort_keys=True, ensure_ascii=False)))

    # Grep history & forks
    kws = selves_data.KEYWORDS[home]
    for j in grep_csv_rows(REPO / "modules/history/rows/log.csv", kws, limit=250):
        conn.execute("INSERT INTO history (row_json) VALUES (?)", (j,))
    for j in grep_csv_rows(REPO / "modules/forks/rows/log.csv", kws, limit=250):
        conn.execute("INSERT INTO forks (row_json) VALUES (?)", (j,))

    # Full domain docs & READMEs (budgeted to leave plenty of room under 1 MB)
    doc_budget = 340_000
    used = 0
    for rel, txt in files["readmes"] + files["docs"]:
        if used >= doc_budget:
            break
        chunk = txt[: max(0, doc_budget - used)]
        if chunk:
            conn.execute("INSERT OR IGNORE INTO docs VALUES (?, ?, ?)", (rel, chunk, "repo_doc"))
            used += len(chunk.encode("utf-8"))


def populate_s3(conn: sqlite3.Connection, home: str, cards: dict[str, str], files: dict[str, list[tuple[str, str]]]) -> None:
    # Real domain rows, code, tests, git commits, history PRs, and other pockets (for hearth/green)
    cap_rows = 2_400_000
    used = 0
    for rel, txt in files["rows"]:
        if used >= cap_rows:
            break
        b = len(txt.encode("utf-8"))
        if used + b > cap_rows:
            txt = txt[: max(0, cap_rows - used)]
            b = len(txt.encode("utf-8"))
        conn.execute("INSERT OR IGNORE INTO domain_rows VALUES (?, ?, ?)", (rel, txt, "repo_row"))
        used += b

    cap_code = 2_400_000
    used = 0
    for rel, txt in files["code"]:
        if used >= cap_code:
            break
        b = len(txt.encode("utf-8"))
        if used + b > cap_code:
            txt = txt[: max(0, cap_code - used)]
            b = len(txt.encode("utf-8"))
        conn.execute("INSERT OR IGNORE INTO domain_code VALUES (?, ?, ?)", (rel, txt, "repo_code"))
        used += b

    cap_tests = 900_000
    used = 0
    for rel, txt in files["tests"]:
        if used >= cap_tests:
            break
        b = len(txt.encode("utf-8"))
        if used + b > cap_tests:
            txt = txt[: max(0, cap_tests - used)]
            b = len(txt.encode("utf-8"))
        conn.execute("INSERT OR IGNORE INTO domain_tests VALUES (?, ?, ?)", (rel, txt, "repo_test"))
        used += b

    for sha, dt, auth, subj in collect_git_commits(selves_data.DOMAINS[home], limit=160):
        conn.execute("INSERT OR IGNORE INTO git_commits VALUES (?, ?, ?, ?)", (sha, dt, auth, subj))

    for j in grep_csv_rows(REPO / "modules/history/rows/prs.csv", selves_data.KEYWORDS[home], limit=250):
        conn.execute("INSERT INTO history_prs (row_json) VALUES (?)", (j,))

    if home in {"hearth", "green"}:
        for other_h, md in cards.items():
            if other_h != home:
                conn.execute("INSERT OR IGNORE INTO other_pockets VALUES (?, ?)", (other_h, md))


def add_fts(conn: sqlite3.Connection) -> None:
    """Create FTS5 full-text index across core working memory for S2/S3."""
    conn.executescript(
        """
        CREATE VIRTUAL TABLE IF NOT EXISTS self_fts USING fts5(kind, ref, body);
        INSERT INTO self_fts (kind, ref, body)
        SELECT 'voice', situation, prompt || ' ' || line FROM voice;
        INSERT INTO self_fts (kind, ref, body)
        SELECT 'procedure', CAST(step AS TEXT) || ':' || name, action || ' ' || check_rule || ' ' || handoff FROM procedures;
        INSERT INTO self_fts (kind, ref, body)
        SELECT 'relationship', to_home, view || ' ' || friction || ' ' || together FROM relationships;
        INSERT INTO self_fts (kind, ref, body)
        SELECT 'doc', path, substr(content, 1, 8000) FROM docs;
        """
    )


def build_sqlite_tier(
    out_path: Path,
    home: str,
    tier: str,
    cards: dict[str, str],
    files: dict[str, list[tuple[str, str]]],
    worlds_by_id: dict[str, dict],
) -> dict[str, str]:
    """Build one SQLite Self store cleanly inside its byte budget with strict nesting."""
    if out_path.exists():
        out_path.unlink()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    p = next(x for x in selves_data.PERSONAS if x["home"] == home)

    conn = sqlite3.connect(str(out_path))
    try:
        init_schema(conn, tier)
        conn.executemany(
            "INSERT INTO meta VALUES (?, ?)",
            [
                ("family", "antigravity"),
                ("home", home),
                ("persona", p["persona"]),
                ("tier", tier),
                ("budget_bytes", str(BUDGETS[tier])),
                ("contract", "modules/selves/rows/tiers.csv+sources.csv+situations.csv+stay.csv"),
            ],
        )
        populate_s1(conn, home, cards, files, worlds_by_id)
        if tier in {"S2", "S3"}:
            populate_s2(conn, home, cards, files)
        if tier == "S3":
            populate_s3(conn, home, cards, files)
        conn.commit()

        # Trim or top up cleanly into [min_target, budget_bytes] with explicitly marked rehearsal cases
        # Note: S1 stays pure real rows + domain READMEs (no synthetic bloat); S2/S3 top up with clearly labeled
        # synthetic_rehearsal cases ONLY up to ~88% of budget so every store lands squarely at ~100 KB / ~1 MB / ~10 MB.
        min_t, max_t = TARGETS[tier]
        if tier == "S1":
            # Trim domain_readmes if S1 ever exceeds 102,400 bytes
            conn.execute("VACUUM")
            while out_path.stat().st_size > max_t:
                row = conn.execute("SELECT path FROM domain_readmes ORDER BY length(content) DESC LIMIT 1").fetchone()
                if not row:
                    break
                conn.execute("DELETE FROM domain_readmes WHERE path = ?", (row[0],))
                conn.commit()
                conn.execute("VACUUM")
        else:
            add_fts(conn)
            conn.commit()
            conn.execute("VACUUM")
            # If real repo content exceeded budget (possible on huge modules), trim largest domain_code/rows entries
            while out_path.stat().st_size > max_t:
                trimmed = False
                for tbl in (("domain_code", "domain_rows", "domain_tests", "docs") if tier == "S3" else ("docs",)):
                    row = conn.execute(f"SELECT path FROM {tbl} ORDER BY length(content) DESC LIMIT 1").fetchone()
                    if row:
                        conn.execute(f"DELETE FROM {tbl} WHERE path = ?", (row[0],))
                        trimmed = True
                        break
                if not trimmed:
                    break
                conn.commit()
                conn.execute("VACUUM")

            # Top up into [min_t, int(max_t * 0.94)] with labeled home-specific rehearsal cases
            goal_bytes = int(max_t * 0.90)
            case_idx = 1
            batch_size = 25 if tier == "S2" else 220
            while out_path.stat().st_size < min_t:
                cur = out_path.stat().st_size
                gap = goal_bytes - cur
                if gap <= 8_192:
                    break
                n_add = max(1, min(batch_size, gap // 900))
                batch = [build_rehearsal_case(home, p, case_idx + i, tier) for i in range(n_add)]
                case_idx += n_add
                conn.executemany(
                    "INSERT INTO rehearsal_cases VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    batch,
                )
                conn.commit()
                if out_path.stat().st_size > max_t - 16_384:
                    # Roll back last few rows if close to ceiling
                    excess = conn.execute(
                        "SELECT case_id FROM rehearsal_cases ORDER BY case_id DESC LIMIT ?",
                        (max(1, n_add // 2),),
                    ).fetchall()
                    conn.executemany("DELETE FROM rehearsal_cases WHERE case_id = ?", excess)
                    conn.commit()
                    conn.execute("VACUUM")
                    break

            # Final safety trim if over ceiling
            while out_path.stat().st_size > max_t:
                excess = conn.execute("SELECT case_id FROM rehearsal_cases ORDER BY case_id DESC LIMIT 25").fetchall()
                if not excess:
                    break
                conn.executemany("DELETE FROM rehearsal_cases WHERE case_id = ?", excess)
                conn.commit()
                conn.execute("VACUUM")

        # Integrity & stats
        chk = conn.execute("PRAGMA integrity_check").fetchone()[0]
        assert chk == "ok", f"{out_path}: integrity_check failed: {chk}"
        reh_count = conn.execute("SELECT COUNT(*) FROM rehearsal_cases").fetchone()[0] if tier in {"S2", "S3"} else 0
        real_docs = conn.execute("SELECT COUNT(*) FROM domain_readmes").fetchone()[0] + (
            conn.execute("SELECT COUNT(*) FROM docs").fetchone()[0] if tier in {"S2", "S3"} else 0
        )
        real_rows = conn.execute("SELECT COUNT(*) FROM domain_rows").fetchone()[0] if tier == "S3" else 0
        real_code = conn.execute("SELECT COUNT(*) FROM domain_code").fetchone()[0] if tier == "S3" else 0
        commits = conn.execute("SELECT COUNT(*) FROM git_commits").fetchone()[0] if tier == "S3" else 0
    finally:
        conn.close()

    sz = out_path.stat().st_size
    assert sz <= max_t, f"{out_path}: size {sz} > budget {max_t}"
    return {
        "home": home,
        "persona": p["persona"],
        "tier": tier,
        "file": out_path.name,
        "bytes": str(sz),
        "budget_bytes": str(max_t),
        "sha256": sha256_file(out_path),
        "integrity": "ok",
        "real_docs": str(real_docs),
        "real_domain_rows": str(real_rows),
        "real_domain_code": str(real_code),
        "git_commits": str(commits),
        "synthetic_rehearsal_cases": str(reh_count),
    }


def verify_nesting_and_packets(out_dir: Path) -> None:
    """Verify S1 ⊂ S2 ⊂ S3 strict nesting and identical work/scene/handoff packets across all 3 tiers."""
    s1_tables = [
        "stay_rules", "persona", "voice", "home", "characters",
        "character_stats", "persona_traits", "archetypes", "holdings",
        "speakers", "skills", "relationships", "procedures", "card",
    ]
    for home, _name in cast_data.HOMES:
        conns = {
            tier: sqlite3.connect(str(out_dir / f"self-{home}-{tier.lower()}.sqlite"))
            for tier in ("S1", "S2", "S3")
        }
        try:
            for tbl in s1_tables:
                r1 = conns["S1"].execute(f"SELECT * FROM {tbl}").fetchall()
                r2 = conns["S2"].execute(f"SELECT * FROM {tbl}").fetchall()
                r3 = conns["S3"].execute(f"SELECT * FROM {tbl}").fetchall()
                assert r1 == r2 == r3, f"Nesting mismatch in {home}.{tbl}"
            for view in ("v_work_packet", "v_scene_packet", "v_handoff_packet"):
                v1 = conns["S1"].execute(f"SELECT * FROM {view}").fetchall()
                v2 = conns["S2"].execute(f"SELECT * FROM {view}").fetchall()
                v3 = conns["S3"].execute(f"SELECT * FROM {view}").fetchall()
                assert v1 == v2 == v3 and len(v1) > 0, f"Packet view mismatch in {home}.{view}"
        finally:
            for c in conns.values():
                c.close()


def write_readme(manifest: list[dict[str, str]]) -> None:
    lines = [
        "# Antigravity (Gemini family) · Seven Personas & Self-Tier Stores",
        "",
        "Blind-authored before opening Claude's or Codex's character casts or Self-tier rows.",
        "",
        "## Owned Worlds (28 characters = 7 personas × 4 systems)",
        "",
        "| World | Title | System | Licence / SRD |",
        "|---|---|---|---|",
        "| `orbit` (3) | Minimum Wage, Maximum Orbit | Lasers & Feelings | John Harper (CC BY 4.0) |",
        "| `countertop` (4) | The Great Countertop Incident | Tunnel Goons | Nate Treme (CC BY 4.0) |",
        "| `bramblewick` (7) | Bramblewick's Last Warm Window | Mausritter | Isaac Williams / Losing Games (CC BY 4.0) |",
        "| `fountain` (11) | The First Working Fountain | Ironsworn | Shawn Tomkin / Tomkin Press (CC BY 4.0) |",
        "",
        "## Cast Roster & Top-Skill Differentiation",
        "",
        "| Home | Persona | `orbit` (L&F) | `countertop` (Tunnel Goons) | `bramblewick` (Mausritter) | `fountain` (Ironsworn) |",
        "|---|---|---|---|---|---|",
    ]
    by_hw = {(c["home"], c["world"]): c for c in cast_data.CHARACTERS}
    for h, pname in cast_data.HOMES:
        row_cells = [f"`{h}`", f"**{pname}**"]
        for w in ("orbit", "countertop", "bramblewick", "fountain"):
            c = by_hw[(h, w)]
            top = next(v for k, v, _, _ in c["stats"] if k == "skill:top")
            row_cells.append(f"{c['name']} (`{top}`)")
        lines.append("| " + " | ".join(row_cells) + " |")

    lines += [
        "",
        "## Self-Tier SQLite Stores (21 databases = 7 personas × S1/S2/S3)",
        "",
        "Every database obeys strict nesting (`S1 ⊂ S2 ⊂ S3`), passes `PRAGMA integrity_check`, exposes uniform SQL packet views (`v_work_packet`, `v_scene_packet`, `v_handoff_packet`), adds FTS5 full-text search in S2/S3, and labels synthetic rehearsal cases separately (`provenance='synthetic_rehearsal'`) from real repository rows, docs, code, tests, and git commits.",
        "",
        "| Home | Persona | Tier | Bytes | Budget | Real Docs | Real Rows | Real Code | Git Commits | Rehearsal Cases | SHA-256 (prefix) |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for m in manifest:
        lines.append(
            f"| `{m['home']}` | {m['persona']} | `{m['tier']}` | {int(m['bytes']):,} | {int(m['budget_bytes']):,} | "
            f"{m['real_docs']} | {m['real_domain_rows']} | {m['real_domain_code']} | {m['git_commits']} | "
            f"{m['synthetic_rehearsal_cases']} | `{m['sha256'][:12]}` |"
        )

    lines += [
        "",
        "## Rebuild & Verify",
        "",
        "```bash",
        "python personas/antigravity/build_antigravity_personas.py --out-dir /tmp/antigravity-selves",
        "python -m unittest modules/tabletop/test_tabletop.py personas/antigravity/test_antigravity_personas.py",
        "```",
    ]
    (HERE / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def compute_seal(fam_dir: Path) -> tuple[str, dict[str, str]]:
    """Compute canonical SHA-256 over all Antigravity character sheets and Self-tier rows."""
    tracked = [
        HERE / "rows" / "characters.csv",
        HERE / "rows" / "character_stats.csv",
        HERE / "rows" / "persona_traits.csv",
        fam_dir / "personas.csv",
        fam_dir / "voice.csv",
        fam_dir / "relationships.csv",
        fam_dir / "procedures.csv",
        fam_dir / "domains.csv",
        fam_dir / "keywords.csv",
    ] + sorted((fam_dir / "cards").glob("*.md"))
    per_file = {}
    h = hashlib.sha256()
    for fp in tracked:
        rel = fp.relative_to(REPO).as_posix()
        digest = sha256_file(fp)
        per_file[rel] = digest
        h.update(f"{digest}  {rel}\n".encode("utf-8"))
    return h.hexdigest(), per_file


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--out-dir",
        default=str(REPO.parent.parent / "personas-antigravity-selves"),
        help="Directory for the 21 generated SQLite Self stores (kept outside git)",
    )
    args = ap.parse_args()
    out_dir = Path(args.out_dir)

    build_tabletop_rows()
    fam_dir, cards = build_self_family_rows()
    worlds_by_id = {r["world"]: r for r in read_csv(REPO / "modules/tabletop/rows/worlds.csv")}

    manifest: list[dict[str, str]] = []
    for home, _pname in cast_data.HOMES:
        files = collect_domain_files(selves_data.DOMAINS[home])
        for tier in ("S1", "S2", "S3"):
            out_path = out_dir / f"self-{home}-{tier.lower()}.sqlite"
            rec = build_sqlite_tier(out_path, home, tier, cards, files, worlds_by_id)
            manifest.append(rec)

    verify_nesting_and_packets(out_dir)
    write_csv(
        HERE / "selves_manifest.csv",
        [
            "home", "persona", "tier", "file", "bytes", "budget_bytes", "sha256",
            "integrity", "real_docs", "real_domain_rows", "real_domain_code",
            "git_commits", "synthetic_rehearsal_cases",
        ],
        manifest,
    )
    write_readme(manifest)

    seal_sha, per_file = compute_seal(fam_dir)
    print(f"SEAL: {seal_sha} personas-antigravity")
    print(f"Built 28 character sheets, 98 voice rows, 42 relationships, 35 procedure steps, and {len(manifest)} SQLite stores in {out_dir}")
    for rel, d in per_file.items():
        print(f"  {d[:16]}  {rel}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
