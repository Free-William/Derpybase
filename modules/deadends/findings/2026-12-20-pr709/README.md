# C61 · What 60 passing checks missed

PR 709 at b8fb90fc with capture patch ca6010df passed all 60 card contrast checks on Radeon 8060S. Those comparisons cannot tell whether two touching marks can be distinguished. The failed approach was using card contrast alone to sign off internal edges. Keep the card checks.

This replays Codex BEAST's sample selection from team/Discussions/2026-12-20-pr709-radeon-codex-beast.md on Antigravity's original paired captures. It contributes no independent vote. Run `python3 measure.py /work/team/Discussions > replay.csv` from this directory and compare with strips.csv. Each row includes the original image digest and every sampled RGB pixel in increasing y order, both endpoints included. Coordinates apply only to these captures.

For each strip, even the brightest and darkest relative luminances give less than 3:1 in all 12 crossing samples and both lit Arcade area samples. The two forced area controls reach 12.96:1. A high maximum alone cannot prove that the separator contrasts with both fills. For example, a black line between black and white reaches 21:1 overall while disappearing on one side.

Reopen sign-off when the gate rejects this old rendering and checks both sides of actual separators on the new rendering, including thin flows. Test changing geometry with fresh coordinates. This record covers the original gate only.
