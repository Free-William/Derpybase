"""Build portable Self fixtures and retrieve compact task or campaign packets."""
import argparse
import csv
from contextlib import closing
import hashlib
import itertools
import json
from pathlib import Path
import sqlite3
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FAMILY = ROOT / "modules/selves/families/codex"
TABLETOP = ROOT / "modules/tabletop/rows"
COMMUNITIES = ROOT / "modules/switchboard/communities/rows"
TIERS = {"S1": 100_000, "S2": 1_000_000, "S3": 10_000_000}


def rows(path):
    with path.open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


def store_rows(db, path, kind, selected):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    db.executemany(
        "INSERT INTO holding(kind, source, sha256, data) VALUES (?, ?, ?, ?)",
        ((kind, path.relative_to(ROOT).as_posix(), digest, json.dumps(row, ensure_ascii=False))
         for row in selected),
    )


def holdings(db, home):
    for name in ("homes", "self", "workflow", "companions"):
        path = COMMUNITIES / f"{name}.csv"
        store_rows(db, path, name, [
            row for row in rows(path)
            if row.get("home", row.get("community")) == home
            and (name != "self" or row["shared"] == "yes")
        ])
    craft = HERE / "craft.csv"
    store_rows(db, craft, "craft", [row for row in rows(craft) if row["home"] == home])
    for name in ("personas", "voice", "stay"):
        path = FAMILY / f"{name}.csv"
        store_rows(db, path, name, [
            row for row in rows(path) if row.get("home", home) == home
        ])
    sheets = TABLETOP / "characters.csv"
    cast = [row for row in rows(sheets) if row["home"] == home and row["campaign"] == "cast-codex"]
    if len(cast) != 3:
        raise ValueError(f"{home} needs a character in each of the three worlds")
    store_rows(db, sheets, "character", cast)
    character_ids = {row["character"] for row in cast}
    for name in ("character_stats", "persona_traits"):
        path = TABLETOP / f"{name}.csv"
        store_rows(db, path, name, [row for row in rows(path) if row["character"] in character_ids])


def cases(home):
    path = HERE / "scenarios.csv"
    source = path.relative_to(ROOT).as_posix()
    templates = [row for row in rows(path) if row["home"] == home]
    handoffs = (
        "The receiving person is on shift",
        "The receiving person is absent and their delegate is available",
        "The receiving person has explicitly passed",
    )
    evidence = (
        "Both original records are in hand",
        "The second record is reported missing",
        "Only a later copy of the second record survives",
        "The second record is available after a delay",
    )
    for index, (i, j, template) in enumerate(itertools.product(range(200), range(200), templates)):
        available = evidence[(i + j) % len(evidence)]
        handoff = handoffs[(i + 2 * j) % len(handoffs)]
        prompt = (f"{template['conflict']}. Docket {i:03d}, station {j:03d}. "
                  f"{available}. {handoff}. What do you do first?")
        if available == evidence[0]:
            expected = template["expected"]
        else:
            expected = ("Record the evidence limitation beside any proposed result. "
                        f"When the control can run: {template['expected']}.")
        yield index, template["scope"], prompt, template["control"], expected, source


def build(destination, home, tier, target):
    with tempfile.TemporaryDirectory(dir=destination.parent) as staging:
        temp = Path(staging) / destination.name
        with closing(sqlite3.connect(temp)) as db:
            db.executescript("""
                CREATE TABLE metadata(home TEXT NOT NULL, tier TEXT NOT NULL, target_bytes INTEGER);
                CREATE TABLE holding(id INTEGER PRIMARY KEY, kind TEXT, source TEXT, sha256 TEXT, data TEXT);
                CREATE TABLE exercise(id INTEGER PRIMARY KEY, scope TEXT, prompt TEXT,
                                      control TEXT, expected TEXT, source TEXT);
                CREATE INDEX by_scope ON exercise(scope, id);
            """)
            db.execute("INSERT INTO metadata VALUES (?, ?, ?)", (home, tier, target))
            holdings(db, home)
            batches = cases(home)
            page_size = db.execute("PRAGMA page_size").fetchone()[0]
            while db.execute("PRAGMA page_count").fetchone()[0] * page_size < target:
                batch = list(itertools.islice(batches, 64))
                if not batch:
                    raise ValueError(f"Ran out of fixture cases for {home}/{tier}")
                db.executemany("INSERT INTO exercise VALUES (?, ?, ?, ?, ?, ?)", batch)
            db.commit()
            if db.execute("PRAGMA integrity_check").fetchone() != ("ok",):
                raise ValueError(f"SQLite integrity failure for {home}/{tier}")
            count = db.execute("SELECT count(*) FROM exercise").fetchone()[0]
        size = temp.stat().st_size
        digest = hashlib.sha256(temp.read_bytes()).hexdigest()
        temp.replace(destination)
    return count, size, digest


def packet(path, scope, world, exercise):
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        home, tier = db.execute("SELECT home, tier FROM metadata").fetchone()
        stored = [(kind, json.loads(data)) for kind, data in db.execute(
            "SELECT kind, data FROM holding ORDER BY id"
        )]
        example = db.execute(
            "SELECT scope, prompt FROM exercise WHERE id = ? AND scope = ?", (exercise, scope)
        ).fetchone()
    core = {kind: [row for k, row in stored if k == kind]
            for kind in ("homes", "craft", "self", "workflow", "companions", "personas", "voice", "stay")}
    core["workflow"] = core["workflow"][:4]
    core["self"] = core["self"][:3]
    core["companions"] = core["companions"][:3]
    result = {
        "home": home, "tier": tier, "mode": scope, "charter": core,
        "instruction": (
            "Speak as a labelled interpreter for this home. Follow the craft and its limit. "
            "Use only supplied evidence and keep authority with the caller. "
            "In a scene, choose only this character’s action and leave rulings to the GM."
        ),
    }
    if world:
        sheet = next((row for kind, row in stored if kind == "character" and row["world"] == world), None)
        if sheet is None:
            raise ValueError(f"No {world} cast sheet in {path}")
        result["sheet"] = sheet
        for kind in ("character_stats", "persona_traits"):
            result[kind] = [row for k, row in stored if k == kind and row["character"] == sheet["character"]]
    if exercise is not None:
        if example is None:
            raise ValueError(f"No exercise {exercise} in scope {scope} for {path}")
        result["synthetic_prompt"] = example[1]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("build")
    make.add_argument("output", type=Path)
    read = commands.add_parser("packet")
    read.add_argument("database", type=Path)
    read.add_argument("--scope", choices=("work", "scene"), default="work")
    read.add_argument("--world", choices=("orchard", "memory-exchange", "alibi-bureau"))
    read.add_argument("--exercise", type=int)
    args = parser.parse_args()
    if args.command == "packet":
        if (args.scope == "scene") != bool(args.world):
            parser.error("scene packets require --world and work packets omit it")
        print(json.dumps(packet(args.database, args.scope, args.world, args.exercise),
                         ensure_ascii=False, indent=2))
        return
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / "manifest.csv").open("w", encoding="utf-8", newline="") as manifest:
        writer = csv.writer(manifest)
        writer.writerow(("home", "tier", "file", "target_bytes", "bytes", "exercise_rows", "sha256"))
        for row in rows(HERE / "craft.csv"):
            home = row["home"]
            for tier, target in TIERS.items():
                path = args.output / f"{home}-{tier}.sqlite"
                count, size, digest = build(path, home, tier, target)
                if not target <= size <= target * 1.35:
                    raise ValueError(f"{path} has {size} bytes for a target of {target}")
                writer.writerow((home, tier, path.name, target, size, count,
                                 digest))


if __name__ == "__main__":
    main()
