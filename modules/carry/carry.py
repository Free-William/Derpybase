"""Carry: score how well a thought lands when it is sent in different forms.

Rows are the module; this script only checks them and draws the view.

    python modules/carry/carry.py check   # C1-C5; exits 1 on any problem whose rows/checks.csv severity is error
    python modules/carry/carry.py build   # writes views/CARRY.md
"""
import csv
import hashlib
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROWS = HERE / "rows"
TRIALS = HERE / "trials"
ALLOWED = {"0", "0.5", "1", ".5"}


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def key_file(tdir):
    """What a trial is scored against: key.csv, or rubric.csv for a trial graded on a rubric (t4)."""
    return tdir / "key.csv" if (tdir / "key.csv").exists() else tdir / "rubric.csv"


def trial_dirs(root=TRIALS):
    """Every trial with a key or a rubric (audit 3, Antigravity P1-15b: t4 has only a rubric and was skipped)."""
    return sorted(p for p in root.iterdir() if p.is_dir() and key_file(p).exists())


def graded(tdir):
    """Every file of landed rows in a trial: landed.csv (the first grader) and grades-*.csv (other families)."""
    return [p for p in [tdir / "landed.csv"] + sorted(tdir.glob("grades-*.csv")) if p.exists()]


def seals(tdir):
    """Problems with a trial's seal files (key.sha256, forms.sha256, sealed.sha256: 'sha  name' lines). Every file a
    seal names must exist and match (audit 3, P1-15b: only key.sha256 was read, and only its first digest)."""
    out = []
    for seal in sorted(tdir.glob("*.sha256")):
        lines = seal.read_text(encoding="utf-8").splitlines()
        if not any(line.strip() for line in lines):
            out.append(("C5", tdir.name, f"{seal.name} is empty"))
        for line in lines:
            if not line.strip():
                continue
            parts = line.split(None, 1)
            if len(parts) != 2:
                out.append(("C5", tdir.name, f"{seal.name} needs a digest and filename"))
                continue
            want, name = parts
            name = name.strip().lstrip("*")
            name = name.removeprefix(f"trials/{tdir.name}/")
            p = tdir / name
            if name != Path(name).name or not p.is_file():
                out.append(("C5", tdir.name, f"{seal.name} names {name}, which is missing"))
            elif hashlib.sha256(p.read_bytes()).hexdigest() != want:
                code = "C1" if seal.name == "key.sha256" and name == "key.csv" else "C5"
                out.append((code, tdir.name, f"{p.name} changed after {seal.name} sealed it"))
    return out


def exit_code(problems, rows=ROWS):
    """1 if any problem's check has severity error in rows/checks.csv (every check today), else 0."""
    sev = {r["id"]: r["severity"] for r in read(rows / "checks.csv")}
    return 1 if any(sev.get(p[0], "error") == "error" for p in problems) else 0


def score(tdir, landed=None):
    """Weighted share of the key that landed, per (form, receiver)."""
    key = {r["item"]: float(r["weight"]) for r in read(key_file(tdir))}
    total = sum(key.values())
    got = defaultdict(float)
    for r in read(landed or tdir / "landed.csv"):
        got[(r["form"], r["receiver"])] += key[r["item"]] * float(r["landed"])
    words = {}
    for p in tdir.glob("form-*.md"):
        words[p.stem[5:]] = len(p.read_text(encoding="utf-8").split())
    out = []
    for (form, rec), v in sorted(got.items()):
        out.append({"form": form, "receiver": rec, "landed": v, "of": total,
                    "share": round(v / total, 2), "words": words.get(form, 0)})
    return out


def check(root=TRIALS, rows=ROWS):
    problems = []
    for t in read(rows / "trials.csv"):
        if t["key_sealed_at"] >= t["replies_at"]:
            problems.append(("C1", t["trial"], "key sealed at or after replies"))
    for required in read(rows / "seals.csv"):
        folder = root / required["trial"]
        if not (folder / required["seal"]).is_file():
            problems.append(("C5", folder.name, required["seal"] + " is missing"))
    for folder in sorted(root.iterdir()):
        if folder.is_dir():
            problems.extend(seals(folder))
    for tdir in trial_dirs(root):
        items = {r["item"] for r in read(key_file(tdir))}
        for lf in graded(tdir):
            for r in read(lf):
                if r["landed"] not in ALLOWED or r["item"] not in items:
                    problems.append(("C2", tdir.name, f"{lf.name}: {r['form']}/{r['receiver']}/{r['item']}={r['landed']}"))
        if (tdir / "gains.csv").exists():
            for r in read(tdir / "gains.csv"):
                if not r.get("status"):
                    problems.append(("C4", tdir.name, r["said"][:40]))
    for s in read(rows / "seams.csv"):
        if not s["check_today"] and not s["gap"]:
            problems.append(("C3", s["seam"], "no check and no gap"))
    return problems


def build(root=TRIALS, rows=ROWS):
    lines = ["# Carry: what lands when a thought is sent",
             "", "Generated by `python modules/carry/carry.py build` from rows. Change the rows, not this file.", ""]
    meta = {t["trial"]: t for t in read(rows / "trials.csv")}
    for tdir in trial_dirs(root):
        t = meta.get(tdir.name, {})
        lines += [f"## Trial {tdir.name}: {t.get('thought', '')}", ""]
        if not (tdir / "landed.csv").exists():   # a rubric trial (t4): graded by other families only
            lines += ["Graded on `%s` by other families; Claude has not scored it." % key_file(tdir).name, "",
                      "| Grader | Form | Receiver | Landed | Share | Words sent |", "|---|---|---|---|---|---|"]
            for gf in graded(tdir):
                for s in score(tdir, gf):
                    lines.append(f"| {gf.stem[7:]} | {s['form']} | {s['receiver']} | {s['landed']:g} of {s['of']:g} | {s['share']:.0%} | {s['words']} |")
            lines += ["", f"Bias: {t.get('bias', '')}", ""]
            continue
        lines += ["| Form | Receiver | Landed | Share | Words sent |", "|---|---|---|---|---|"]
        for s in score(tdir):
            lines.append(f"| {s['form']} | {s['receiver']} | {s['landed']:g} of {s['of']:g} | {s['share']:.0%} | {s['words']} |")
        modes = tdir / "modes.csv"
        if modes.exists():
            lines += ["", "Mode the form put the receiver in: " + "; ".join(
                f"{m['form']}/{m['receiver']} {m['mode']}" for m in read(modes))]
        lines += ["", f"Bias: {t.get('bias', '')}", ""]
        missed = defaultdict(list)
        key = {r["item"]: r["says"] for r in read(tdir / "key.csv")}
        for r in read(tdir / "landed.csv"):
            if r["landed"] == "0":
                missed[r["item"]].append(f"{r['form']}/{r['receiver']}")
        if missed:
            lines += ["What got lost:", ""]
            for item, who in sorted(missed.items(), key=lambda x: int(x[0][1:])):
                lines.append(f"- **{item}** {key[item]} (missed by {', '.join(who)})")
            lines.append("")
        if (tdir / "gains.csv").exists():
            lines += ["Possible gains (said back but never sent; only gains once the sender agrees):", ""]
            for g in read(tdir / "gains.csv"):
                lines.append(f"- {g['form']}/{g['receiver']}: {g['said']} ({g['status']})")
            lines.append("")
    seams = read(rows / "seams.csv")
    lines += ["## Seams we already have", "",
              "| Seam | From | To | Shape | Form today | Check today | Gap |", "|---|---|---|---|---|---|---|"]
    for s in seams:
        lines.append(f"| {s['seam']} | {s['from']} | {s['to']} | {s['shape']} | {s['form_today']} | {s['check_today']} | {s['gap']} |")
    (HERE / "views").mkdir(exist_ok=True)
    (HERE / "views" / "CARRY.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "build"
    if cmd == "check":
        p = check()
        for x in p:
            print(*x)
        sys.exit(exit_code(p))   # audit 3: C3 and C4 used to exit 0 whatever they found
    build()
    print("wrote views/CARRY.md")
