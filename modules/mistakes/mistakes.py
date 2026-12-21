# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Mistakes: every kind of mistake the team has made, planted, fenced or been dared into, as one view over rows.

Nothing here is a new store. The sightings come from the stores that already keep mistakes (dead-ends, the Derpish gap
speedrun, the Derpish fork's breaks, the Gearwell algorithm busters and the blind ones, the pruned-fork hunt, the
decision-forks log, challenge-round findings) plus the dares people send. rows/sources.csv says where each one is and
which column says what; rows/maps.csv and rows/tags.csv file each source row under a kind (a tag beats a map);
rows/skips.csv says, with a reason, what is not a mistake. Every source row must land in exactly one of those, or the
check fails: a mistake nobody filed is the catalogue's own blind spot.

  python modules/mistakes/mistakes.py build      checks, then views/sightings.csv, views/booths.csv, MISTAKES.md, index.html
  python modules/mistakes/mistakes.py check      checks MK1-MK9 (exit 1 on an error)
  python modules/mistakes/mistakes.py dares      the standing dares: booths no family, or only one, has fallen into
  python modules/mistakes/mistakes.py dare --by NAME --family FAMILY --dare "..." [--says "..."] [--kind K10 | --new-kind "..." --phylum P3] [--evidence ...]
                                                 add a dare (status open); a later row with the same id answers it
  python modules/mistakes/mistakes.py seal "note"   seal dares.csv as it stands (append-only)

Stdlib only. Change the rows, not the views.
"""
import argparse
import csv
import datetime
import hashlib
import io
import os
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "semantic-layer", "ux", "pagekit"))
import pagekit  # noqa: E402  the one way to fill a page
FEEL = os.path.join(REPO, "semantic-layer", "ux", "feel")

ROWS = os.path.join(HERE, "rows")
VIEWS = os.path.join(HERE, "views")
PAGE_TEMPLATE = os.path.join(HERE, "page.html")
PAGE = os.path.join(HERE, "index.html")
DOC = os.path.join(HERE, "MISTAKES.md")
FAMILIES = os.path.join(REPO, "modules", "deadends", "rows", "families.csv")
STAMP = "Drawn from modules/mistakes/rows by mistakes.py build. Change the rows and rerun; don't edit this file."
TABLES = ("phyla", "kinds", "sources", "maps", "tags", "skips", "statuses", "verdict-status", "family-words",
          "found", "dares", "prizes", "checks", "seals")


def rd(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def load(rows_dir=ROWS, repo=REPO):
    d = {t: rd(os.path.join(rows_dir, t + ".csv")) for t in TABLES}
    d["families"] = rd(FAMILIES)
    d["src_rows"] = {}
    for s in d["sources"]:
        path = s["path"]
        if s["id"] in ("found", "dares") and rows_dir != ROWS:   # tests point these at their own rows
            path = os.path.join(rows_dir, os.path.basename(path))
        full = path if os.path.isabs(path) else os.path.join(repo, path)
        d["src_rows"][s["id"]] = rd(full) if os.path.exists(full) else None
        s["_full"] = full
    return d


def key_of(src, row, i):
    k = src["key"]
    if k == "#":
        return str(i)
    return "/".join(row.get(p, "") for p in k.split("/"))


def families_of(src, row, d):
    known = {f["family"] for f in d["families"]}
    raw = (row.get(src["family_col"], "") if src["family_col"] else "").strip()
    if raw in known:
        return [raw]
    low = raw.lower()
    found = []
    for w in d["family-words"]:
        if w["word"] in low and w["family"] not in found:
            found.append(w["family"])
    if found:
        return found
    if raw and not src["family_fixed"]:
        return [raw]                       # unknown: left as written so MK5 names it
    return [f for f in src["family_fixed"].split("|") if f]


def fmt(template, row):
    out = template
    for k, v in row.items():
        if isinstance(k, str) and isinstance(v, str):
            out = out.replace("{" + k + "}", v.strip())
    return out


def skip_for(src_id, key, row, d):
    for s in d["skips"]:
        if s["source"] != src_id:
            continue
        if s["column"] == "key":
            if s["value"] == key:
                return s
        elif (row.get(s["column"], "") or "").strip() == s["value"]:
            return s
    return None


def file_all(d):
    """Every source row, filed: (sightings, skipped, unfiled, problems)."""
    kinds = {k["id"]: k for k in d["kinds"]}
    tags = {(t["source"], t["key"]): t for t in d["tags"]}
    maps = defaultdict(list)
    for m in d["maps"]:
        maps[m["source"]].append(m)
    vstat = {(v["source"], v["value"]): v["status"] for v in d["verdict-status"]}
    sightings, skipped, unfiled, problems = [], [], [], []
    for src in d["sources"]:
        rows = d["src_rows"].get(src["id"])
        if rows is None:
            problems.append(("MK4", f"source {src['id']}: {src['path']} is missing"))
            continue
        seen = set()
        for i, row in enumerate(rows, 1):
            key = key_of(src, row, i)
            if src["id"] == "dares":
                continue                    # dares are filed by dare_sightings (a later row answers an earlier one)
            if key in seen:
                problems.append(("MK6", f"{src['id']}: key {key} appears twice in the source"))
            seen.add(key)
            tag = tags.get((src["id"], key))
            sk = None if tag else skip_for(src["id"], key, row, d)
            if sk:
                skipped.append({"source": src["id"], "key": key, "why": sk["why"]})
                continue
            kind = tag["kind"] if tag else None
            if not kind:
                for m in maps[src["id"]]:
                    if (row.get(m["column"], "") or "").strip() == m["value"]:
                        kind = m["kind"]
                        break
            if not kind:
                if src["id"] == "found":
                    kind = row.get("kind", "")
                else:
                    unfiled.append({"source": src["id"], "key": key})
                    continue
            status = src["status_fixed"] or vstat.get((src["id"], (row.get(src["status_col"], "") or "").strip()), "")
            k = kinds.get(kind)
            sightings.append({
                "source": src["id"], "key": key, "kind": kind, "phylum": k["phylum"] if k else "",
                "status": status, "families": families_of(src, row, d),
                "says": (row.get(src["says"], "") or "").strip(),
                "how": fmt(src["how"], row), "evidence": (row.get(src["evidence_col"], "") or "").strip(),
                "at": (row.get("at", "") or row.get("born", "") or "").strip(), "by": (row.get("by", "") or "").strip()})
    sightings += dare_sightings(d)
    return sightings, skipped, unfiled, problems


def dare_state(d):
    """The latest row for each dare id (append-only: a later row answers an earlier one)."""
    rows = d["src_rows"].get("dares") or []
    last = {}
    for r in rows:
        last[r["id"]] = r
    return list(last.values())


def dare_families(r, d):
    """A dare's family, as written or by family-words (codex -> openai, gemini -> google)."""
    known = {f["family"] for f in d["families"]}
    out = []
    for f in [f.strip() for f in r["family"].split("|") if f.strip()]:
        if f in known:
            out.append(f)
            continue
        hit = [w["family"] for w in d["family-words"] if w["word"] in f.lower()]
        out.append(hit[0] if hit else f)
    return out


def dare_sightings(d):
    counts = {s["status"]: s["counts"] == "yes" for s in d["statuses"]}
    kinds = {k["id"]: k for k in d["kinds"]}
    out = []
    for r in dare_state(d):
        if not counts.get(r["status"], False):
            continue
        kind = r["kind"] if r["kind"] != "NEW" else "NEW:" + r["new_kind"]
        out.append({"source": "dares", "key": r["id"], "kind": kind,
                    "phylum": kinds[r["kind"]]["phylum"] if r["kind"] in kinds else r["phylum"],
                    "status": r["status"], "families": dare_families(r, d),
                    "says": r["says"] or r["dare"], "how": "a dare from " + r["by"], "evidence": r["evidence"],
                    "at": r["at"], "by": r["by"]})
    return out


def model_families(d):
    return {f["family"] for f in d["families"] if f["family"] not in ("tool", "human")}


def booths(d, sightings):
    """One row per kind: how often it was seen, by which families, from which sources, and whether it's a standing dare."""
    models = model_families(d)
    by_kind = defaultdict(list)
    for s in sightings:
        by_kind[s["kind"]].append(s)
    out = []
    for k in d["kinds"]:
        ss = by_kind.get(k["id"], [])
        fams = Counter(f for s in ss for f in s["families"])
        mfams = sorted(f for f in fams if f in models)
        state = "empty" if not ss else ("one-family" if len(mfams) <= 1 else "many")
        out.append({"kind": k["id"], "phylum": k["phylum"], "name": k["kind"], "sightings": len(ss),
                    "made": sum(s["status"] in ("made", "tried", "tripped") for s in ss),
                    "planted": sum(s["status"] == "planted" for s in ss),
                    "fenced": sum(s["status"] == "fenced" for s in ss),
                    "suspected": sum(s["status"] == "suspected" for s in ss),
                    "families": "|".join(f"{f}:{n}" for f, n in sorted(fams.items())),
                    "model_families": len(mfams),
                    "sources": "|".join(sorted({s["source"] for s in ss})), "state": state})
    for kid in sorted({s["kind"] for s in sightings if s["kind"].startswith("NEW:")}):
        ss = by_kind[kid]
        out.append({"kind": kid, "phylum": ss[0]["phylum"], "name": kid[4:], "sightings": len(ss), "made": len(ss),
                    "planted": 0, "fenced": 0, "suspected": 0,
                    "families": "|".join(sorted({f for s in ss for f in s["families"]})), "model_families": 0,
                    "sources": "dares", "state": "new"})
    return out


def check(d, sightings=None, skipped=None, unfiled=None, problems=None):
    if sightings is None:
        sightings, skipped, unfiled, problems = file_all(d)
    bad = list(problems)
    phyla = {p["id"] for p in d["phyla"]}
    kinds = {k["id"] for k in d["kinds"]}
    for k in d["kinds"]:
        if k["phylum"] not in phyla:
            bad.append(("MK1", f"kind {k['id']} names phylum {k['phylum']}"))
        if not k["catch"].strip() or not k["lesson"].strip():
            bad.append(("MK9", f"kind {k['id']} has no catch or no lesson"))
    for t in ("maps", "tags", "found"):
        for r in d[t]:
            if r["kind"] not in kinds:
                bad.append(("MK2", f"{t}: {r.get('source', r.get('id'))} {r.get('key', r.get('value', ''))} files under unknown kind {r['kind']}"))
    for u in unfiled:
        bad.append(("MK3", f"{u['source']} row {u['key']} is neither filed nor skipped"))
    for s in d["sources"]:
        if s["sha256"] and os.path.exists(s["_full"]) and sha(s["_full"]) != s["sha256"]:
            bad.append(("MK4", f"{s['path']} does not match its pin {s['sha256'][:12]}"))
    known = {f["family"] for f in d["families"]}
    for s in sightings:
        for f in s["families"]:
            if f not in known:
                bad.append(("MK5", f"{s['source']} {s['key']}: family {f!r} is not known"))
    filed = Counter((s["source"], s["key"]) for s in sightings) + Counter((s["source"], s["key"]) for s in skipped)
    for (src, key), n in filed.items():
        if n > 1 and src != "dares":
            bad.append(("MK6", f"{src} {key} filed {n} times"))
    for t in d["tags"]:
        if t["source"] != "dares" and not any(s["source"] == t["source"] and s["key"] == t["key"] for s in sightings):
            bad.append(("MK6", f"tag {t['source']} {t['key']} names a row that is not there"))
    for sk in d["skips"]:
        if sk["column"] == "key":
            rows = d["src_rows"].get(sk["source"]) or []
            src = next(s for s in d["sources"] if s["id"] == sk["source"])
            if not any(key_of(src, r, i) == sk["value"] for i, r in enumerate(rows, 1)):
                bad.append(("MK6", f"skip {sk['source']} {sk['value']} names a row that is not there"))
    statuses = {s["status"] for s in d["statuses"]}
    for r in d["src_rows"].get("dares") or []:
        if r["status"] not in statuses:
            bad.append(("MK7", f"dare {r['id']}: unknown status {r['status']!r}"))
        if r["kind"] == "NEW":
            if not r["new_kind"].strip():
                bad.append(("MK7", f"dare {r['id']}: a NEW kind needs a new_kind name"))
            elif r["phylum"] not in phyla and (r["phylum"] or r["status"] != "open"):
                bad.append(("MK7", f"dare {r['id']}: a NEW kind needs a known phylum once it is tried (open dares may leave it empty)"))
        elif r["kind"] and r["kind"] not in kinds:
            bad.append(("MK7", f"dare {r['id']}: unknown kind {r['kind']!r}"))
        for f in dare_families(r, d):
            if f not in known:
                bad.append(("MK7", f"dare {r['id']}: unknown family {f!r}"))
    if d["seals"]:
        last = d["seals"][-1]
        dpath = next(s["_full"] for s in d["sources"] if s["id"] == "dares")
        if prefix_sha(dpath, int(last["rows"])) != last["sha256"]:
            bad.append(("MK8", f"dares.csv changed above its seal of {last['rows']} rows"))
    return bad


def prefix_sha(path, n):
    with open(path, newline="", encoding="utf-8") as f:
        lines = f.read().splitlines(True)
    return hashlib.sha256("".join(lines[: n + 1]).encode("utf-8")).hexdigest()


def errors(bad, d):
    sev = {c["id"]: c["severity"] for c in d["checks"]}
    return [b for b in bad if sev.get(b[0], "error") == "error"]


def standing(d, bk):
    """Standing dares: booths nobody has fallen into, or only one model family has."""
    return [b for b in bk if b["state"] in ("empty", "one-family")]


def to_csv(rows, fields):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow({k: ("|".join(r[k]) if isinstance(r[k], list) else r[k]) for k in fields})
    return buf.getvalue()


SFIELDS = ["source", "key", "kind", "phylum", "status", "families", "says", "how", "evidence", "at", "by"]
BFIELDS = ["kind", "phylum", "name", "sightings", "made", "planted", "fenced", "suspected", "families",
           "model_families", "sources", "state"]


def draw_doc(d, sightings, bk, skipped):
    ph = {p["id"]: p for p in d["phyla"]}
    kinds = {k["id"]: k for k in d["kinds"]}
    total = len(sightings)
    fams = Counter(f for s in sightings for f in s["families"])
    out = [f"<!-- {STAMP} -->", "", "# The mistake catalogue", "",
           "*A Brain Carnival ride: every kind of mistake we have made, planted, fenced or been dared into.*", "",
           f"{total} sightings from {len(d['sources'])} sources, filed under {len(d['kinds'])} kinds in "
           f"{len(d['phyla'])} booths; {len(skipped)} source rows were set aside with a reason (rows/skips.csv). "
           "Families: " + ", ".join(f"{f} {n}" for f, n in fams.most_common()) + ".", "",
           "Open the ride: [index.html](index.html) (two looks: the Midway and the Ledger). "
           "Dare the team: see [README.md](README.md#dare-the-team).", ""]
    for p in d["phyla"]:
        out += [f"## {p['booth']}: {p['phylum']}", "", p["says"], "",
                "| Kind | Seen | Made | Planted | Fenced | Suspected | Families | Where caught |",
                "|---|--:|--:|--:|--:|--:|---|---|"]
        for b in [b for b in bk if b["phylum"] == p["id"]]:
            out.append(f"| {b['kind']} {b['name']}{' *(empty booth: dare us)*' if b['state'] == 'empty' else ''} | "
                       f"{b['sightings']} | {b['made']} | {b['planted']} | {b['fenced']} | {b['suspected']} | "
                       f"{b['families'].replace('|', ', ')} | {b['sources'].replace('|', ', ')} |")
        out.append("")
        for b in [b for b in bk if b["phylum"] == p["id"] and b["kind"] in kinds]:
            k = kinds[b["kind"]]
            out.append(f"- **{k['id']} {k['kind']}.** {k['says']} *Example:* {k['example']} *Caught by:* {k['catch']}. "
                       f"*Instead:* {k['lesson']}")
        out.append("")
    uns = d.get("_unfiled", [])
    if uns:
        out += ["## Unsorted (held, waiting for a kind)", "",
                "Source rows nobody has filed yet (check MK3). Tag each in rows/tags.csv or set it aside in rows/skips.csv.", ""]
        out += [f"- {u['source']} {u['key']}" for u in uns] + [""]
    st = standing(d, bk)
    out += ["## Standing dares", "",
            "Booths no model family has fallen into yet, or only one has. Trip the team into one and the ticket is yours "
            "(rows/prizes.csv).", ""]
    for b in st:
        out.append(f"- {b['kind']} {b['name']} ({ph[b['phylum']]['booth']}): "
                   + ("nobody yet" if b["state"] == "empty" else "only " + b["families"].replace("|", ", ")))
    out.append("")
    return "\n".join(out)


def page_data(d, sightings, bk, skipped):
    return {"phyla": d["phyla"], "kinds": d["kinds"], "booths": bk, "sightings": sightings,
            "sources": [{k: v for k, v in s.items() if not k.startswith("_")} for s in d["sources"]],
            "families": d["families"], "prizes": d["prizes"], "statuses": d["statuses"],
            "dares": dare_state(d), "skipped": len(skipped), "unsorted": d.get("_unfiled", [])}


def draw_page(d, sightings, bk, skipped):
    tpl = pagekit.read(PAGE_TEMPLATE)
    read = lambda n: pagekit.read(os.path.join(FEEL, n))  # noqa: E731
    return pagekit.fill(tpl, {"<!--STAMP-->": f"<!-- {STAMP} -->", "/*FEEL_CSS*/": read("feel.css"),
                              "/*FEEL_JS*/": pagekit.script(read("feel.js")),
                              "/*ROWS*/null": pagekit.js(page_data(d, sightings, bk, skipped), ensure_ascii=False)},
                        "mistakes index.html")


def outputs(d):
    sightings, skipped, unfiled, problems = file_all(d)
    d["_unfiled"] = unfiled
    bk = booths(d, sightings)
    return {os.path.join(VIEWS, "sightings.csv"): to_csv(sightings, SFIELDS),
            os.path.join(VIEWS, "booths.csv"): to_csv(bk, BFIELDS),
            DOC: draw_doc(d, sightings, bk, skipped),
            PAGE: draw_page(d, sightings, bk, skipped) if os.path.exists(PAGE_TEMPLATE) else ""}, (sightings, skipped, unfiled, problems)


def report(bad, d):
    sev = {c["id"]: c["severity"] for c in d["checks"]}
    for cid, msg in bad:
        print(f"{sev.get(cid, 'error').upper():5} {cid} {msg}")


def add_dare(a, path=None):
    path = path or os.path.join(ROWS, "dares.csv")
    rows = rd(path)
    n = 1 + max([int(r["id"][1:]) for r in rows if r["id"][1:].isdigit()] or [0])
    kind = "NEW" if a.new_kind else (a.kind or "")
    row = {"id": a.id or f"D{n:03d}", "at": a.at or datetime.date.today().isoformat(), "by": a.by,
           "family": a.family, "dare": a.dare, "says": a.says or "", "kind": kind, "new_kind": a.new_kind or "",
           "phylum": a.phylum or "", "status": a.status, "evidence": a.evidence or ""}
    with open(path, "a", newline="", encoding="utf-8") as f:
        csv.DictWriter(f, fieldnames=list(row), lineterminator="\n").writerow(row)
    return row


def seal(note, path=None, seals=None):
    path = path or os.path.join(ROWS, "dares.csv")
    seals = seals or os.path.join(ROWS, "seals.csv")
    n = len(rd(path))
    row = {"rows": n, "sha256": prefix_sha(path, n),
           "sealed_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "note": note}
    with open(seals, "a", newline="", encoding="utf-8") as f:
        csv.DictWriter(f, fieldnames=list(row), lineterminator="\n").writerow(row)
    return row


def main(argv):
    ap = argparse.ArgumentParser(prog="mistakes.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build")
    sub.add_parser("check")
    sub.add_parser("dares")
    dp = sub.add_parser("dare")
    dp.add_argument("--id")
    dp.add_argument("--at")
    dp.add_argument("--by", required=True)
    dp.add_argument("--family", required=True, help="human, anthropic, openai, google ... (| between several)")
    dp.add_argument("--dare", required=True, help="the setup meant to trip the team")
    dp.add_argument("--says", help="the mistake the team made (once tried)")
    dp.add_argument("--kind", help="an existing kind id, e.g. K10")
    dp.add_argument("--new-kind", help="a name for a kind nobody had named")
    dp.add_argument("--phylum", help="the booth a new kind belongs in, e.g. P3")
    dp.add_argument("--status", default="open")
    dp.add_argument("--evidence")
    sp = sub.add_parser("seal")
    sp.add_argument("note")
    a = ap.parse_args(argv)
    if a.cmd == "dare":
        print(add_dare(a))
        return 0
    if a.cmd == "seal":
        print(seal(a.note))
        return 0
    d = load()
    outs, (sightings, skipped, unfiled, problems) = outputs(d)
    bad = check(d, sightings, skipped, unfiled, problems)
    report(bad, d)
    if a.cmd == "dares":
        for b in standing(d, booths(d, sightings)):
            print(f"{b['kind']} {b['name']}: {'nobody yet' if b['state'] == 'empty' else 'only ' + b['families']}")
        return 0
    if errors(bad, d):
        return 1
    if a.cmd == "build":
        os.makedirs(VIEWS, exist_ok=True)
        for path, text in outs.items():
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
        print(f"built: {len(sightings)} sightings, {len(skipped)} set aside, {len(d['kinds'])} kinds")
    else:
        print(f"MK1-MK9 ok: {len(sightings)} sightings, {len(skipped)} set aside")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
