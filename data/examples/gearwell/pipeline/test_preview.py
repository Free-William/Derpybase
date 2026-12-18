"""Regression cases for the resume preview (from Codex on DERPY's B39 resume check, 2026-12-18)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run import preview  # noqa: E402

months = ["%d-%02d" % (y, m) for y in range(2022, 2027) for m in range(1, 13)]
CASES = [
    ({"start", *months[:48]}, ["2026-01"], "48 months complete. Latest completed month 2025-12. This run loads 2026-01."),
    ({"start"}, ["2022-01"], "No completed months. This run loads 2022-01."),
    (set(), ["2022-01"], "No completed months. This run loads 2022-01."),
    ({"start", "2022-01", "2022-03"}, ["2022-02"], "2 months complete. Latest completed month 2022-03. This run loads 2022-02."),
    ({"start", *months}, [], "60 months complete. Latest completed month 2026-12. This run loads no drops (use --finish to rerun the checks)."),
]
bad = 0
for done, drops, want in CASES:
    got = preview(done, drops)
    if got != want:
        bad += 1
        print("FAIL", sorted(done)[-1:] or "none", drops, "\n  got ", got, "\n  want", want)
print("%d/%d preview cases" % (len(CASES) - bad, len(CASES)))
sys.exit(1 if bad else 0)
