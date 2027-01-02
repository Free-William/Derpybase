#!/usr/bin/env python3
"""Draw pictures/compare.png from compare.csv: built / partial / held out of the 48 low-bar
features for Antigravity's build, Claude's ride and the best-of-both fork.
Colors: one-hue blue ordinal ramp (dataviz reference palette, validated)."""
import csv, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parent.parent
rows = list(csv.DictReader(open(ROOT / "compare.csv", encoding="utf-8")))
builds = [("antigravity", "Antigravity's Groovy Row Studio"), ("ride", "Claude's Groovy ride"),
          ("audit_antigravity", "Best-of-both, as Antigravity audited it"), ("audit_codex", "Best-of-both, as Codex audited it"),
          ("best_of_both", "Best-of-both after both audits' fixes")]
levels = [("built", "#1757ac", "#ffffff"), ("partial", "#519ced", "#ffffff"), ("held", "#84b9f3", "#191919")]

fig, ax = plt.subplots(figsize=(9, 4.5), dpi=200)
fig.patch.set_facecolor("#ffffff")
for i, (key, label) in enumerate(builds):
    left = 0
    y = len(builds) - 1 - i
    for lv, col, ink in levels:
        n = sum(1 for r in rows if r[key] == lv)
        if not n:
            continue
        ax.barh(y, n - 0.15, left=left, height=0.56, color=col, edgecolor="#ffffff", linewidth=2)
        # big segments say "40 built"; small ones carry just the count (the legend names them)
        ax.text(left + (n - 0.15) / 2, y, f"{n} {lv}" if n >= 8 else str(n), ha="center", va="center", fontsize=9, color=ink, fontweight="bold")
        left += n
ax.set_yticks(range(len(builds)))
ax.set_yticklabels([b[1] for b in reversed(builds)], fontsize=9.5, color="#191919")
ax.set_xlim(0, 48.5)
ax.set_xticks([0, 12, 24, 36, 48])
ax.tick_params(axis="x", colors="#666666", labelsize=8.5)
ax.set_xlabel("Logic Pro / FL Studio features on the low bar (48)", fontsize=9, color="#666666")
for s in ("top", "right", "left"):
    ax.spines[s].set_visible(False)
ax.spines["bottom"].set_color("#c2c2c2")
ax.tick_params(axis="y", length=0)
ax.grid(axis="x", color="#e7e7e7", linewidth=0.6)
ax.set_axisbelow(True)
nb = sum(1 for r in rows if r["best_of_both"] == "built")
fig.suptitle(f"Best-of-both builds {nb} of the 48 after fixing what Antigravity's and Codex's audits found",
             fontsize=10.5, color="#191919", x=0.02, ha="left")
handles = [plt.Rectangle((0, 0), 1, 1, color=c) for _, c, _ in levels]
fig.legend(handles, [l for l, _, _ in levels], loc="upper right", bbox_to_anchor=(0.99, 0.91), ncol=3, frameon=False, fontsize=8.5, handlelength=1.2)
fig.tight_layout(rect=(0, 0, 1, 0.86))
fig.savefig(ROOT / "pictures" / "compare.png", facecolor="#ffffff")
print("wrote pictures/compare.png")
