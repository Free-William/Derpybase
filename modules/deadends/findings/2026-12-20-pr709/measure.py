"""Run with Python 3 and ImageMagick convert, passing the Discussions directory."""
import csv
import hashlib
from pathlib import Path
import subprocess
import sys

out = csv.writer(sys.stdout, lineterminator="\n")
out.writerow(["capture", "sha256", "look", "x", "first_y", "last_y", "upper_bound", "rgb_top_to_bottom"])
linear = [(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4)
          for v in (i / 255 for i in range(256))]
for chart in ("lit-sankey", "plain-sankey", "forced-sankey", "lit-area", "forced-area"):
    for suffix in ("", "-bare"):
        path = Path(sys.argv[1]) / f"2026-12-20-gpu-marks-r2-synth-derpy-{chart}{suffix}.png"
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        strips = [("Arcade", 1100, 224, 244)] if chart.endswith("area") else [
            ("Desk", 256, 140, 158), ("Arcade", 920, 140, 158)]
        for look, x, start, end in strips:
            n = end - start + 1
            raw = subprocess.check_output(["convert", str(path), "-crop", f"1x{n}+{x}+{start}",
                                           "-depth", "8", "rgb:-"])
            if len(raw) != 3 * n:
                raise ValueError(path)
            pixels = [raw[i:i+3] for i in range(0, len(raw), 3)]
            y = [sum(linear[c] * w for c, w in zip(pixel, (.2126, .7152, .0722))) for pixel in pixels]
            bound = (max(y) + .05) / (min(y) + .05)
            out.writerow([path.name, digest, look, x, start, end, f"{bound:.5f}",
                          " ".join(p.hex() for p in pixels)])
