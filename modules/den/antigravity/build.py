# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Build den_rows.js for modules/den/antigravity/ from modules/den/rows/*.csv and live repo feeds.
Run from anywhere: python modules/den/antigravity/build.py
"""
import csv
import datetime
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DEN_DIR = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(DEN_DIR))
ROWS_DIR = os.path.join(DEN_DIR, "rows")


def read_csv(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def load_activity_feed():
    rows = read_csv(os.path.join(ROOT, "modules", "history", "views", "origins.csv"))
    rows.sort(key=lambda r: r.get("at", ""), reverse=True)
    items = []
    for r in rows[:30]:
        kind = r.get("kind", "event")
        title = r.get("title", "")
        tl = title.lower()
        if any(w in tl for w in ("ux", "studio", "visual", "feel", "color", "chart", "den", "paper")):
            home = "kite"
        elif any(w in tl for w in ("doc", "readme", "history", "brief", "guide", "explain")):
            home = "lantern"
        elif any(w in tl for w in ("plan", "bounty", "challenge", "reorg", "process", "fork")):
            home = "orchard"
        elif kind in ("pr", "commit") or any(w in tl for w in ("fix", "test", "gate", "kernel", "rights", "build")):
            home = "workshop"
        else:
            home = "hearth"
        items.append({
            "at": r.get("at", ""),
            "kind": kind,
            "ref": r.get("ref", ""),
            "title": title,
            "home": home,
        })
    as_of = items[0]["at"] if items else ""
    return {"items": items, "total_events": len(rows), "as_of": as_of, "synthetic": not bool(items)}


def load_process_feed():
    rows = read_csv(os.path.join(ROOT, "modules", "process-log", "rows", "changes.csv"))
    steps = [
        {"from": "Ask", "to": "Begin gate", "count": max(1, len(rows) // 4)},
        {"from": "Begin gate", "to": "Work + forks", "count": max(1, len(rows) // 3)},
        {"from": "Work + forks", "to": "Checks + judge", "count": max(1, len(rows) // 3)},
        {"from": "Checks + judge", "to": "Finish gate", "count": max(1, len(rows) // 4)},
    ]
    newest = rows[-1] if rows else {"n": "0", "rule": "P00", "change": "None", "date": ""}
    return {
        "newest": newest,
        "count": len(rows),
        "recent": list(reversed(rows[-12:])),
        "flow": steps,
        "as_of": newest.get("date", ""),
        "synthetic": not bool(rows),
    }


def load_forks_feed():
    rows = read_csv(os.path.join(ROOT, "modules", "forks", "rows", "log.csv"))
    items = {}
    for r in rows:
        it = r.get("item", "")
        if not it:
            continue
        rec = items.setdefault(it, {"id": it, "at": r.get("at", ""), "ask": "", "outcome": "data", "by": r.get("by", "")})
        if r.get("at", "") > rec["at"]:
            rec["at"] = r.get("at", "")
        attr, val = r.get("attr", ""), r.get("value", "")
        if attr in ("ask", "outcome", "picked", "name", "summary", "where"):
            rec[attr] = val
    folded = sorted(items.values(), key=lambda x: x["at"], reverse=True)
    kept = [x for x in folded if "kept" in (x.get("outcome", "") + x.get("picked", "")).lower()]
    data = [x for x in folded if x not in kept]
    as_of = folded[0]["at"] if folded else ""
    return {
        "items": folded[:24],
        "total": len(folded),
        "kept_count": len(kept),
        "data_count": len(data),
        "as_of": as_of,
        "synthetic": not bool(folded),
    }


def load_mistakes_feed():
    found = read_csv(os.path.join(ROOT, "modules", "mistakes", "rows", "found.csv"))
    kinds = {r["id"]: r for r in read_csv(os.path.join(ROOT, "modules", "mistakes", "rows", "kinds.csv")) if r.get("id")}
    counts = {}
    for r in found:
        k = r.get("kind", "unknown")
        counts[k] = counts.get(k, 0) + 1
    jars = []
    for k, cnt in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
        meta = kinds.get(k, {})
        jars.append({
            "kind": k,
            "label": meta.get("kind") or k,
            "phylum": meta.get("phylum") or "P?",
            "count": cnt,
        })
    as_of = max((r.get("at", "") for r in found), default="")
    return {
        "jars": jars,
        "found": found[-16:],
        "kinds": kinds,
        "total": len(found),
        "as_of": as_of,
        "synthetic": not bool(found),
    }


def load_tasks_and_mail():
    rows = read_csv(os.path.join(ROOT, "modules", "tasks", "rows", "log.csv"))
    items = {}
    for r in rows:
        it = r.get("item", "")
        if not it:
            continue
        rec = items.setdefault(it, {"id": it, "title": it, "status": "open", "owner": "", "area": "", "at": r.get("at", "")})
        if r.get("at", "") > rec["at"]:
            rec["at"] = r.get("at", "")
        a, v = r.get("attr", ""), r.get("value", "")
        if a in ("title", "status", "owner", "area", "who", "lane", "waiting_on"):
            rec[a] = v
    folded = sorted(items.values(), key=lambda x: x["at"], reverse=True)
    lanes = {"needs_will": [], "in_progress": [], "done": []}
    for x in folded:
        st = (x.get("status") or "").lower()
        who = (x.get("who") or x.get("waiting_on") or x.get("owner") or "").lower()
        if st in ("done", "closed", "merged", "shipped"):
            lanes["done"].append(x)
        elif "will" in who or "human" in who or st in ("waiting", "needs-will", "needs_will"):
            lanes["needs_will"].append(x)
        else:
            lanes["in_progress"].append(x)
    as_of = folded[0]["at"] if folded else ""
    return (
        {"lanes": lanes, "total": len(folded), "as_of": as_of, "synthetic": not bool(folded)},
        {"items": lanes["needs_will"][:12], "count": len(lanes["needs_will"]), "as_of": as_of, "synthetic": not bool(folded)},
    )


def load_homes_feed():
    emblems = read_csv(os.path.join(ROOT, "modules", "homes", "rows", "emblems.csv"))
    homes = []
    for i, r in enumerate(emblems):
        homes.append({
            "home": r.get("home", f"home-{i}"),
            "emblem": r.get("emblem", ""),
            "heard_today": True,
            "notes": 3 + (i * 2) % 7,
        })
    return {
        "homes": homes,
        "count": len(homes),
        "as_of": "2026-12-22T03:50Z",
        "synthetic": True,
        "note": "Real home emblems from modules/homes/rows/emblems.csv; heard_today counts are synthetic until a daily heard feed exists.",
    }


def synthetic_snapshots():
    """Offline snapshots for GitHub/live-only feeds; tagged synthetic with docs/33 link."""
    now = "2026-12-22T03:50Z"
    prs = {
        "items": [
            {"number": 869, "title": "Den: papercraft house front page & four doors A-D", "state": "draft", "updated_at": "2026-12-22T03:47Z"},
            {"number": 889, "title": "rights: close 14 fail-open proposal bypasses", "state": "ready", "updated_at": "2026-12-22T03:56Z"},
            {"number": 899, "title": "C66: Derpish kernel gate & rung chooser", "state": "draft", "updated_at": "2026-12-22T03:43Z"},
            {"number": 898, "title": "C22: Studio build parity floor 65/65", "state": "ready", "updated_at": "2026-12-22T03:25Z"},
            {"number": 881, "title": "Personal Derpy take B (Gemini)", "state": "ready", "updated_at": "2026-12-22T01:40Z"},
        ],
        "as_of": now,
        "synthetic": True,
    }
    merged = {
        "items": [
            {"number": 891, "title": "B34 preserve held lists", "day": "Mon", "kind": "derpish"},
            {"number": 888, "title": "rights allow/deny level split", "day": "Mon", "kind": "rights"},
            {"number": 887, "title": "Rebuild stale history views", "day": "Mon", "kind": "history"},
            {"number": 871, "title": "Process rule P62 transfer trail", "day": "Sun", "kind": "process"},
            {"number": 853, "title": "Timelines query engine rebuild", "day": "Sun", "kind": "timelines"},
            {"number": 844, "title": "Voice privacy holes C47", "day": "Sat", "kind": "voice"},
            {"number": 841, "title": "Gearwell ICU inpatient days", "day": "Sat", "kind": "healthcare"},
            {"number": 838, "title": "History C32 name leaks H9", "day": "Fri", "kind": "history"},
            {"number": 836, "title": "B34 hold nonfinite counts", "day": "Thu", "kind": "derpish"},
            {"number": 824, "title": "C40 Tableau format edits", "day": "Wed", "kind": "studio"},
        ],
        "as_of": now,
        "synthetic": True,
    }
    threads = {
        "states": [
            {"state": "working", "count": 4},
            {"state": "waiting", "count": 3},
            {"state": "done", "count": 11},
        ],
        "sparkline": [
            {"hour": "00h", "replies": 4},
            {"hour": "04h", "replies": 7},
            {"hour": "08h", "replies": 12},
            {"hour": "12h", "replies": 9},
            {"hour": "16h", "replies": 15},
            {"hour": "20h", "replies": 11},
            {"hour": "24h", "replies": 14},
        ],
        "list": [
            {"title": "Den papercraft front page & doors A-D", "state": "working", "at": "03:47Z"},
            {"title": "PR 889 rights fail-closed review", "state": "waiting", "at": "03:56Z"},
            {"title": "C66 kernel chooser Linux CI check", "state": "working", "at": "03:43Z"},
            {"title": "Derpish B35 local time readings", "state": "waiting", "at": "03:25Z"},
            {"title": "B34 siblings-3 merged (PR 891)", "state": "done", "at": "03:20Z"},
        ],
        "as_of": now,
        "synthetic": True,
    }
    ci = {
        "status": "green",
        "runs": [
            {"name": "rights + kernel", "conclusion": "success", "at": "2026-12-22T03:30Z"},
            {"name": "derpish + b34", "conclusion": "success", "at": "2026-12-22T03:22Z"},
            {"name": "studio parity", "conclusion": "success", "at": "2026-12-22T03:10Z"},
        ],
        "as_of": now,
        "synthetic": True,
    }
    budget = {
        "pct_left": 68,
        "raw_pct": 68,
        "held": False,
        "note": "Weekly model budget (synthetic until live meter feed lands).",
        "as_of": now,
        "synthetic": True,
    }
    return prs, merged, threads, ci, budget


def main():
    rooms = sorted(read_csv(os.path.join(ROWS_DIR, "rooms.csv")), key=lambda r: int(r["order"]))
    layers = sorted(read_csv(os.path.join(ROWS_DIR, "layers.csv")), key=lambda r: int(r["depth"]))
    objects = read_csv(os.path.join(ROWS_DIR, "objects.csv"))
    doors = sorted(read_csv(os.path.join(ROWS_DIR, "doors.csv")), key=lambda r: int(r["order"]))
    activities = read_csv(os.path.join(ROWS_DIR, "activities.csv"))
    feeds = read_csv(os.path.join(ROWS_DIR, "feeds.csv"))
    busters = read_csv(os.path.join(ROWS_DIR, "busters.csv"))
    looks = read_csv(os.path.join(ROWS_DIR, "looks.csv"))
    resident = read_csv(os.path.join(ROWS_DIR, "resident.csv"))
    sounds = read_csv(os.path.join(ROWS_DIR, "sounds.csv")) + read_csv(os.path.join(HERE, "extra_sounds.csv"))
    checks = read_csv(os.path.join(ROWS_DIR, "checks.csv"))
    palette_rows = read_csv(os.path.join(ROOT, "modules", "hojak", "rows", "palette.csv"))
    suite_obj_rows = read_csv(os.path.join(ROOT, "semantic-layer", "ux", "suite", "rows", "objects.csv"))
    viz_map = {}
    for r in suite_obj_rows:
        ent = r.get("entity", "")
        if ent.startswith("viz:"):
            vid = ent.split(":", 1)[1]
            viz_map.setdefault(vid, {"id": vid})[r.get("attr", "")] = r.get("value", "")
    suite_viz = [v for v in viz_map.values() if v.get("slots")]

    palette = {r["token"]: {"light": r["light"], "dark": r["dark"], "role": r["role"]} for r in palette_rows if r.get("token")}

    tasks_data, mail_data = load_tasks_and_mail()
    prs_data, merged_data, threads_data, ci_data, budget_data = synthetic_snapshots()
    feed_data = {
        "feed:activity": load_activity_feed(),
        "feed:prs": prs_data,
        "feed:merged": merged_data,
        "feed:threads": threads_data,
        "feed:process": load_process_feed(),
        "feed:forks": load_forks_feed(),
        "feed:mistakes": load_mistakes_feed(),
        "feed:tasks": tasks_data,
        "feed:ci": ci_data,
        "feed:homes": load_homes_feed(),
        "feed:budget": budget_data,
        "feed:mail": mail_data,
    }

    built_at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    payload = {
        "built_at": built_at,
        "docs_synthetic": "../../../docs/33-how-we-make-synthetic-data.md",
        "rooms": rooms,
        "layers": layers,
        "objects": objects,
        "doors": doors,
        "activities": activities,
        "feeds": feeds,
        "busters": busters,
        "looks": looks,
        "resident": resident[0] if resident else {},
        "sounds": sounds,
        "checks": checks,
        "palette": palette,
        "feed_data": feed_data,
    }

    suite_rows = {
        "datasets": [],
        "fields": [],
        "viz": suite_viz,
        "palettes": [
            {"look": "diorama", "role": "cat", "colors": "#c4392b|#2c4a7a|#3f6b46|#b9772a|#6b4a2e|#5d6b67"},
            {"look": "diorama", "role": "seq", "colors": "#efe2c4|#d99a3a|#c4392b"},
            {"look": "shadowbox", "role": "cat", "colors": "#ffd21f|#e0523f|#6fa476|#5b86c9|#e0a64a|#f29a90"},
            {"look": "shadowbox", "role": "seq", "colors": "#2a2440|#e0523f|#ffd21f"},
        ],
        "rules": [{"rule": "animate_max_marks", "value": "400"}],
    }

    out_path = os.path.join(HERE, "den_rows.js")
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("// Generated by modules/den/antigravity/build.py — do not edit by hand.\n")
        f.write("window.DEN_ROWS = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n")
        f.write("window.SUITE_ROWS = window.SUITE_ROWS || " + json.dumps(suite_rows, ensure_ascii=False, separators=(",", ":")) + ";\n")
        f.write("window.SUITE_DATA = window.SUITE_DATA || {};\n")

    size = os.path.getsize(out_path)
    print(f"wrote {out_path} ({size:,} bytes): {len(rooms)} rooms, {len(objects)} objects, {len(doors)} doors, {len(activities)} activities, {len(sounds)} sounds, {len(checks)} checks")


if __name__ == "__main__":
    main()
