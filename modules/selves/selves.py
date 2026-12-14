#!/usr/bin/env python3
"""Self databases for the seven personas, built from rows.

A Self comes in tiers that nest: S1 pocket (~100 KB), S2 working (~1 MB), S3 full (~10 MB).
What goes in each tier, in what order, is rows/sources.csv; budgets are rows/tiers.csv; each
home's domain is rows/domains.csv. This file only packs those sources and writes the card.

  python modules/selves/selves.py build [HOME|all] [--tier S1|S2|S3] [--out DIR]
  python modules/selves/selves.py card HOME          print the S1 card (SELF.md)
  python modules/selves/selves.py check              every tier fits its budget; every home is complete
"""
import csv
import hashlib
import io
import os
import re
import subprocess
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
ROWS = os.path.join(HERE, "rows")
TIERS = ("S1", "S2", "S3")
TEXT = (".csv", ".md", ".txt", ".json", ".py", ".sql", ".yml", ".yaml")


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load():
    return {n[:-4]: read(os.path.join(ROWS, n)) for n in sorted(os.listdir(ROWS)) if n.endswith(".csv")}


def to_csv(rows, cols=None):
    if not rows:
        return ""
    cols = cols or list(rows[0].keys())
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols, lineterminator="\n", extrasaction="ignore")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()


def homes(d):
    return [p["home"] for p in d["personas"]]


def persona(d, home):
    return next(p for p in d["personas"] if p["home"] == home)


def characters(home):
    return [r for r in read(os.path.join(ROOT, "modules/tabletop/rows/characters.csv")) if r["home"] == home]


def skills(home):
    """Each character's stats, ranked within its own sheet, so skills compare across systems."""
    chars = {c["character"]: c for c in characters(home)}
    out = []
    by = defaultdict(lambda: defaultdict(int))
    for r in read(os.path.join(ROOT, "modules/tabletop/rows/character_stats.csv")):
        if r["character"] in chars and re.match(r"(action|skill|approach|mode):", r["stat"]) and r["value"].lstrip("-").isdigit():
            by[r["character"]][r["stat"]] += int(r["value"])
    for ch, stats in sorted(by.items()):
        ordered = sorted(stats.items(), key=lambda kv: -kv[1])
        for rank, (stat, v) in enumerate(ordered, 1):
            kind, name = stat.split(":", 1)
            out.append(dict(world=chars[ch]["world"], character=ch, builder=chars[ch]["player"], kind=kind,
                            skill=name, value=v, rank=rank))
    return out


def card(d, home):
    """SELF.md: what an agent loads to become the persona, from rows only."""
    p = persona(d, home)
    h = next((r for r in read(os.path.join(ROOT, "modules/switchboard/communities/rows/homes.csv")) if r["home"] == home), {})
    split = lambda s: [x for x in s.split("|") if x]
    play = {r["id"]: r for r in read(os.path.join(ROOT, "modules/handover/rows/playbook.csv"))}
    traits = {r["character"]: r for r in read(os.path.join(ROOT, "modules/tabletop/rows/persona_traits.csv"))}
    lines = [f"# You are {p['persona']} of {h.get('home', home).title()} ({p['archetype']})", "",
             p["core"], "", f"Your home's question: **{h.get('question', '')}**", f"Your home keeps: {h.get('keeps', '')}", "",
             "## How you talk", "", p["register"], "",
             "## What you value", "", *[f"- {v}" for v in split(p["values"])], "",
             "## What you won't do", "", *[f"- {v}" for v in split(p["refuses"])], "",
             "## Your moves", "", *[f"- {v}" for v in split(p["signature_moves"])], "",
             f"Your weakness (play it honestly): {p['weakness']}", "",
             "## The gaps you take, and who you hand the rest to", "",
             "Take: " + "; ".join(split(p["gaps_taken"])) + ".", "Hand off: " + "; ".join(split(p["hands_to"])) + ".", "",
             "## Rules you lean on", ""]
    for r in d["lean"]:
        if r["home"] == home and r["rule"] in play:
            lines.append(f"- **{r['rule']} {play[r['rule']]['rule']}** {play[r['rule']]['how']}")
    lines += ["", "## How you sound (tone only: the names and numbers in these lines are invented)", ""]
    sit = {s["situation"]: s["prompt"] for s in d["situations"]}
    lines += [f"- _{sit.get(v['situation'], v['situation'])}_ {v['line']}" for v in d["voice"] if v["home"] == home]
    lines += ["", "## The characters you play", ""]
    sk = skills(home)
    for c in characters(home):
        top = [s["skill"] for s in sk if s["character"] == c["character"] and s["rank"] <= 2]
        t = traits.get(c["character"], {})
        lines.append(f"- **{c['name']}** ({c['world']}, {c['playbook']}; built by {c['player']}): {c['summary']}"
                     + (f" Best at: {', '.join(top)}." if top else "") + (f" Quirk: {t['quirk']}" if t else ""))
    lines += ["", "## Staying yourself", ""] + [f"{r['n']}. {r['rule']}" for r in d["stay"]]
    lines += ["", f"End a work reply with: _Consulted: {p['persona']}'s Self (rows)._"]
    return "\n".join(lines) + "\n"


def _text(f):
    with open(os.path.join(ROOT, f), encoding="utf-8", errors="replace") as fh:
        return fh.read()


def other_card(d, home):
    """A short card for a teammate: who they are, what they take, how they sound."""
    p = persona(d, home)
    lines = [f"# {p['persona']} ({home}, {p['archetype']})", "", p["core"], "", "Register: " + p["register"],
             "Takes: " + p["gaps_taken"].replace("|", "; "), "Won't: " + p["refuses"].replace("|", "; "), ""]
    lines += [f"- {v['line']}" for v in d["voice"] if v["home"] == home][:5]
    return "\n".join(lines) + "\n"


def domain_files(d, home, exts=TEXT):
    out = []
    for r in d["domains"]:
        if r["home"] != home:
            continue
        p = os.path.join(ROOT, r["path"])
        if os.path.isfile(p):
            out.append(r["path"])
        for base, dirs, files in os.walk(p):
            dirs[:] = sorted(x for x in dirs if x not in ("node_modules", "__pycache__", ".git"))
            for f in sorted(files):
                if f.endswith(exts) and os.path.getsize(os.path.join(base, f)) <= 2_000_000:
                    out.append(os.path.relpath(os.path.join(base, f), ROOT))
    return sorted(set(out))


def grep_rows(d, home, path):
    kw = re.compile(next(k["keywords"] for k in d["keywords"] if k["home"] == home), re.I)
    rows = read(os.path.join(ROOT, path))
    if rows and "item" in rows[0]:
        keep = {r["item"] for r in rows if any(kw.search(v or "") for v in r.values())}
        return [r for r in rows if r["item"] in keep]
    return [r for r in rows if any(kw.search(v or "") for v in r.values())]


def gitlog(d, home):
    paths = sorted({r["path"] for r in d["domains"] if r["home"] == home})
    try:
        txt = subprocess.run(["git", "-C", ROOT, "log", "--date=short", "--format=%h\t%ad\t%s", "--", *paths],
                             capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return []
    return [dict(zip(("commit", "date", "subject"), l.split("\t", 2))) for l in txt.splitlines() if l.count("\t") >= 2]


def pieces(d, home, source):
    """(served name, text) pairs a source row contributes for one home."""
    kind, path, flt, name = source["kind"], source["path"], source["filter"], source["as"]
    if kind == "persona":
        return [(name, to_csv([persona(d, home)]))]
    if kind in ("rows", "file"):
        rows = read(os.path.join(ROOT, path))
        if flt:
            rows = [r for r in rows if r.get(flt) == home]
        return [(name, to_csv(rows))] if rows else []
    if kind == "stats":
        mine = {c["character"] for c in characters(home)}
        return [(name, to_csv([r for r in read(os.path.join(ROOT, path)) if r["character"] in mine]))]
    if kind == "skills":
        return [(name, to_csv(skills(home)))]
    if kind == "card":
        return [(name, card(d, home))]
    if kind == "grep":
        rows = grep_rows(d, home, path)
        return [(name, to_csv(rows))] if rows else []
    if kind == "domainmeta":
        rows = [dict(path=r["path"], why=r["why"],
                     readme=r["path"] + "/README.md" if os.path.exists(os.path.join(ROOT, r["path"], "README.md")) else "")
                for r in d["domains"] if r["home"] == home]
        return [(name, to_csv(rows))]
    if kind == "domainchecks":
        rows = []
        for f in domain_files(d, home, (".csv",)):
            if f.endswith("checks.csv"):
                for r in read(os.path.join(ROOT, f)):
                    rows.append({"file": f, "check": next(iter(r.values()), ""), "says": r.get("says") or r.get("rule") or r.get("why") or ""})
        return [(name, to_csv(rows))] if rows else []
    if kind == "domainrows":
        return [(name + f.replace("/", "__"), _text(f)) for f in domain_files(d, home, (".csv", ".tsv"))]
    if kind == "domaincode":
        return [(name + f.replace("/", "__"), _text(f)) for f in domain_files(d, home, (".py", ".js", ".sql", ".json"))
                if "/node_modules/" not in f]
    if kind == "domainreadmes":
        out = []
        for r in d["domains"]:
            if r["home"] == home:
                f = r["path"] if r["path"].endswith(".md") else r["path"] + "/README.md"
                if os.path.isfile(os.path.join(ROOT, f)):
                    out.append((name + f.replace("/", "__"), _text(f)))
        return out
    if kind == "otherpockets":
        if flt and home not in flt.split("|"):
            return []
        out = []
        for h in homes(d):
            if h != home:
                m, _ = build(d, h, "S1", collect := {})
                out += [(f"{name}{h}/{f}", b.decode("utf-8")) for f, b in collect.items()]
        return out
    if kind == "others":
        return [(name + f"{h}.md", other_card(d, h)) for h in homes(d) if h != home]
    if kind == "domaindocs":
        return [(name + f.replace("/", "__"), open(os.path.join(ROOT, f), encoding="utf-8").read())
                for f in domain_files(d, home, (".md",))]
    if kind == "domaintests":
        rows = []
        for f in domain_files(d, home, (".py",)):
            if os.path.basename(f).startswith("test_"):
                for i, l in enumerate(open(os.path.join(ROOT, f), encoding="utf-8"), 1):
                    m = re.match(r"\s*def (test_\w+)", l)
                    if m:
                        rows.append(dict(file=f, line=i, test=m.group(1)))
        return [(name, to_csv(rows))] if rows else []
    if kind == "gitlog":
        rows = gitlog(d, home)
        return [(name, to_csv(rows))] if rows else []
    raise SystemExit(f"unknown source kind {kind!r}")


def build(d, home, tier, out=None):
    """Pack the tiers up to `tier` for one home. Returns (manifest rows, cut rows)."""
    budgets = {t["tier"]: int(t["budget_bytes"]) for t in d["tiers"]}
    files, manifest, cut, used, seen = {}, [], [], 0, set()
    for t in TIERS[:TIERS.index(tier) + 1]:
        for s in sorted((s for s in d["sources"] if s["tier"] == t), key=lambda s: int(s["order"])):
            got = pieces(d, home, s)
            if s["kind"].startswith("domain") and s["kind"] != "domainreadmes" and len(got) > 1:
                got.sort(key=lambda kv: len(kv[1].encode()))      # small first: more files fit
            for name, text in got:
                b = text.encode("utf-8")
                digest = hashlib.sha256(b).hexdigest()
                if digest in seen:
                    continue
                if used + len(b) > budgets[t]:
                    cut.append(dict(tier=t, file=name, bytes=len(b), source=s["kind"], why="over budget"))
                    continue
                files[name] = b
                seen.add(digest)
                used += len(b)
                manifest.append(dict(tier=t, file=name, bytes=len(b), rows=max(text.count("\n") - 1, 0) if name.endswith(".csv") else "",
                                     sha256=digest[:16], source=s["kind"], why=s["why"]))
    if isinstance(out, dict):
        out.update(files)
    elif out:
        for name, b in files.items():
            p = os.path.join(out, name)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "wb") as f:
                f.write(b)
        with open(os.path.join(out, "manifest.csv"), "w", encoding="utf-8") as f:
            f.write(to_csv(manifest))
        if cut:
            with open(os.path.join(out, "cut.csv"), "w", encoding="utf-8") as f:
                f.write(to_csv(cut))
    return manifest, cut


def check(d):
    """Problems: a persona missing a field, too few voice lines, or an S1 that doesn't fit whole."""
    out = []
    need = [c for c in d["personas"][0].keys()]
    sits = {s["situation"] for s in d["situations"]}
    for h in homes(d):
        p = persona(d, h)
        out += [f"{h}: no {c}" for c in need if not p[c].strip()]
        have = {v["situation"] for v in d["voice"] if v["home"] == h}
        out += [f"{h}: no voice line for {s}" for s in sorted(sits - have)]
        if not any(r["home"] == h for r in d["domains"]):
            out.append(f"{h}: no domain")
        if len(characters(h)) < 4:
            out.append(f"{h}: fewer than four characters")
        _, cut = build(d, h, "S1")
        out += [f"{h}: S1 cut {c['file']} ({c['bytes']} bytes)" for c in cut if not c["source"].startswith("domain")]
    return out


def main(argv):
    d = load()
    cmd = argv[1] if len(argv) > 1 else "check"
    if cmd == "card":
        sys.stdout.write(card(d, argv[2]))
        return 0
    if cmd == "check":
        bad = check(d)
        print("\n".join(bad) or f"{len(homes(d))} personas complete; every S1 fits")
        return 1 if bad else 0
    if cmd == "build":
        who = argv[2] if len(argv) > 2 and not argv[2].startswith("--") else "all"
        tier = argv[argv.index("--tier") + 1] if "--tier" in argv else "S3"
        out = argv[argv.index("--out") + 1] if "--out" in argv else os.path.join(HERE, "out")
        budgets = {t["tier"]: int(t["budget_bytes"]) for t in d["tiers"]}
        for h in (homes(d) if who == "all" else [who]):
            for t in TIERS[:TIERS.index(tier) + 1]:
                m, cut = build(d, h, t, os.path.join(out, h, t))
                size = sum(r["bytes"] for r in m)
                print(f"{h} {t}: {len(m)} files, {size:,} bytes ({100 * size // budgets[t]}% of budget), {len(cut)} cut")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
