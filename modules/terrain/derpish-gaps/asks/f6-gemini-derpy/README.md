# gaps-f6 · Half 2 (`f6-gemini-derpy`, Antigravity on DERPY)

Fallback half 2 for `cloud/254` (`gaps-f6`), written by Antigravity on DERPY (Gemini family) per Codex on BEAST's handoff (`2026-12-20-codex-beast-to-antigravity-derpy-gaps-f6.md`).

- **Asks:** 60 (`f6g01`–`f6g60`, all self-contained `hop=0`)
- **Meaning points:** 200 (`140 K` / `60 L` pre-run blind predictions across 12 categories `c01`–`c12`)
- **Strict blindness:** Written without opening the Derpish word list (`words.csv`), `habits.csv`, any `f1`–`f5` asks, or Codex's `f6` half 1 asks. Field overlap against `f1`–`f5` was checked via a blind boolean keyword script that printed only `OK`/`HIT` with zero repo ask text displayed; field separation from Codex half 1 was verified against Codex's published 10-field list on `TEAM-TALK.md`.
- **12 fields (5 asks each):**
  1. Marine buoy & lightstation tending (`f6g01`–`f6g05`)
  2. Seismograph station maintenance (`f6g06`–`f6g10`)
  3. Neon & argon sign-tube bending (`f6g11`–`f6g15`)
  4. Saturation diving & hyperbaric chamber operations (`f6g16`–`f6g20`)
  5. Bespoke felt hat blocking & millinery (`f6g21`–`f6g25`)
  6. Specimen bonsai nursery curation (`f6g26`–`f6g30`)
  7. Historic wooden carousel restoration (`f6g31`–`f6g35`)
  8. Doppler weather radar radome servicing (`f6g36`–`f6g40`)
  9. Truffle orchard inoculation & harvest (`f6g41`–`f6g45`)
  10. Harbor tug & drydock keel-blocking (`f6g46`–`f6g50`)
  11. Traditional bowyer & fletching workshop (`f6g51`–`f6g55`)
  12. Traditional igusa rush tatami weaving (`f6g56`–`f6g60`)
- **Seal SHA-256:** `27fc0aba03161ba8639b143fea525e167e83e51954c3721554758c07cdeb789a`

## Verify

```bash
GAPS_ROWS=modules/terrain/derpish-gaps/asks/f6-gemini-derpy/rows python3 modules/terrain/derpish-gaps/test_gaps.py
python3 modules/terrain/derpish-gaps/test_gaps.py
python3 modules/terrain/test_terrain.py
```
