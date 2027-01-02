#!/usr/bin/env python3
"""Port a song from Claude's ride row format into this studio's rows.

Reads songs/<song>/from-ride/{notes,clips}.csv, songs/<song>/map.csv (which ride
track and pitch lands on which track here) and songs/<song>/song.csv (song
params to set), then rewrites rows/patterns.csv, rows/notes.csv,
rows/clips.csv and the matching rows of rows/song.csv and rows/snapshots.csv.
The mapping is rows; this script only applies it.

    python tools/port_song.py window-seat
"""
import csv, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
COLORS = ["#3b82f6", "#10b981", "#06b6d4", "#8b5cf6", "#f59e0b", "#ec4899", "#f43f5e", "#64748b",
          "#22c55e", "#a855f7", "#eab308", "#14b8a6", "#6366f1"]


def read(p):
    with open(p, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        return r.fieldnames, list(r)


def write(p, header, rows):
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def port(song):
    src = ROOT / "songs" / song
    _, rnotes = read(src / "from-ride" / "notes.csv")
    _, rclips = read(src / "from-ride" / "clips.csv")
    _, rmap = read(src / "map.csv")
    _, params = read(src / "song.csv")
    # which ride track each ride pattern plays on
    pat_track = {c["pattern"]: c["track"] for c in rclips}

    def target(rtrack, pitch):
        for m in rmap:
            if m["ride_track"] == rtrack and m["pitch"] in (str(pitch), "*"):
                return m["track"], float(m["vel_scale"])
        return None, 0

    pats, notes, seen = [], [], []
    for n in rnotes:
        pat = n["pattern"]
        tr, vs = target(pat_track.get(pat, ""), int(n["pitch"]))
        if not tr:
            continue
        if pat not in seen:
            seen.append(pat)
        notes.append({
            "note_id": f"n{len(notes) + 1:04d}", "pattern": pat, "track": tr, "step": n["step"],
            "midi": n["pitch"], "dur_steps": n["len"],
            "velocity": f"{min(1.0, int(n['vel']) / 127 * vs):.2f}", "gate": "0.85",
            "chance": f"{float(n.get('prob') or 1):.2f}", "ratchet": n.get("ratchet") or "1"})
    for i, p in enumerate(seen):
        pats.append({"pattern": p, "name": p.upper(), "steps": "16", "bars": "1",
                     "color": COLORS[i % len(COLORS)], "about": f"Ported from the ride's pattern {p}"})
    # one clip per (ride clip, target track that has notes in that pattern)
    clips = []
    for c in rclips:
        tracks = sorted({n["track"] for n in notes if n["pattern"] == c["pattern"]})
        for tr in tracks:
            clips.append({"clip": f"c{len(clips) + 1:02d}", "track": tr, "pattern": c["pattern"],
                          "start_bar": str(int(c["bar"]) + 1), "bars": c["bars"], "offset_step": "0",
                          "muted": c.get("mute") or "0", "label": f"{c['pattern']} {tr}"})
    write(ROOT / "rows" / "patterns.csv", ["pattern", "name", "steps", "bars", "color", "about"], pats)
    write(ROOT / "rows" / "notes.csv", ["note_id", "pattern", "track", "step", "midi", "dur_steps", "velocity",
                                          "gate", "chance", "ratchet"], notes)
    write(ROOT / "rows" / "clips.csv", ["clip", "track", "pattern", "start_bar", "bars", "offset_step",
                                          "muted", "label"], clips)
    h, song_rows = read(ROOT / "rows" / "song.csv")
    want = {p["param"]: p for p in params}
    for r in song_rows:
        if r["param"] in want:
            r["value"] = want[r["param"]]["value"]
            r["about"] = want[r["param"]]["why"]
    write(ROOT / "rows" / "song.csv", h, song_rows)
    # start from the original snapshots so running this twice gives the same rows
    h, snaps = read(ROOT / "songs" / "midnight-ledger" / "snapshots.csv")
    bpm = int(want["bpm"]["value"]) if "bpm" in want else None
    for r in snaps:
        if r["target_table"] == "song" and r["param"] == "bpm" and bpm:
            base = 118  # the snapshots were written against Midnight Ledger's tempo
            r["value"] = str(bpm + int(r["value"]) - base)
            r["about"] = f"{r['value']} BPM ({int(r['value']) - bpm:+d} from the song)"
        if r["target_table"] == "song" and r["param"] == "swing" and "swing" in want and r["snapshot"] == "studio_master":
            r["value"] = want["swing"]["value"]
    write(ROOT / "rows" / "snapshots.csv", h, snaps)
    print(f"Ported {song}: {len(pats)} patterns, {len(notes)} notes, {len(clips)} clips")


if __name__ == "__main__":
    port(sys.argv[1] if len(sys.argv) > 1 else "window-seat")
