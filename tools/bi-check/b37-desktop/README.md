# B37 in the real desktop tools (BEAST, 2026-12-18)

One row per check in [`results.csv`](results.csv): 5 of 11 run checks passed on the files **as built** at `fb9bf3fe`. Numbers in the notes are the screenshots here. The builder's own shape check had passed 17 of 17 on the same files.

Fixed on this branch, each with a test in `kernel/test_bi_walkthrough.py`:

- **Dashboard windows** (`kernel/bi_roundtrip.py`): now written with viewpoints, active and device-preview, as in Tableau's own samples.
- **Power BI pictures** (`kernel/bi_walkthrough.py`): the SVG markup is no longer escaped as text.

Files rebuilt with the fixes were then opened in both tools: Two-clock runout opens and draws in Tableau, and the V03 and V09 pictures draw in Power BI. (Screenshots 05, 13 and 14 are from the hand-patched copies that came first.)

**Still open:** the multi-fact Tableau workbook. Tableau attaches fields to the wrong tables even though the file's own object ids are right. Use the per-fact export until that is solved: it was opened on 2026-12-19, draws all five sheets and matches the data (15, 16). It leaves out the ratios that need more than one fact table, such as PMPM.
