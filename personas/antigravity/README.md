# Antigravity (Gemini family) · Seven Personas & Self-Tier Stores

Blind-authored before opening Claude's or Codex's character casts or Self-tier rows.

## Owned Worlds (28 characters = 7 personas × 4 systems)

| World | Title | System | Licence / SRD |
|---|---|---|---|
| `orbit` (3) | Minimum Wage, Maximum Orbit | Lasers & Feelings | John Harper (CC BY 4.0) |
| `countertop` (4) | The Great Countertop Incident | Tunnel Goons | Nate Treme (CC BY 4.0) |
| `bramblewick` (7) | Bramblewick's Last Warm Window | Mausritter | Isaac Williams / Losing Games (CC BY 4.0) |
| `fountain` (11) | The First Working Fountain | Ironsworn | Shawn Tomkin / Tomkin Press (CC BY 4.0) |

## Cast Roster & Top-Skill Differentiation

| Home | Persona | `orbit` (L&F) | `countertop` (Tunnel Goons) | `bramblewick` (Mausritter) | `fountain` (Ironsworn) |
|---|---|---|---|---|---|
| `hearth` | **Ember** | Maren Solis (`envoy_briefing`) | Bess Coburn (`kitchen_dispatch`) | Clover Finch (`warm_window_relay`) | Katla Vestri (`compel_and_sojourn`) |
| `mend` | **Patch** | Taro Vance (`translation_integrity`) | Gideon Mercer (`label_provenance`) | Alder Birch (`lineage_restoration`) | Leif Nystrom (`gather_lineage`) |
| `workshop` | **Rivet** | Kestrel Darrow (`fault_isolation`) | Orla Taggart (`rigging_stress_test`) | Otis Wedge (`sill_shoring`) | Ingrid Korr (`craft_and_endure`) |
| `orchard` | **Bramble** | Sable Okafor (`anomaly_hypotheses`) | Caleb Rourke (`detour_scouting`) | Hazel Quince (`wall_route_foraging`) | Dagna Fell (`undertake_journey`) |
| `kite` | **Skye** | Juno Takagi (`spatial_hud_readability`) | Tessa Alverez (`vantage_sketching`) | Linnet Glass (`sightline_mapping`) | Ronan Drave (`visual_waymarking`) |
| `lantern` | **Wick** | Elias Greaves (`telemetry_reconciliation`) | Hiram Pike (`pea_measurement`) | Soren Barley (`ration_tally`) | Brynja Holt (`secure_assay`) |
| `green` | **Chorus** | Nadia Kovacs (`deck_arbitration`) | Faye Halstead (`account_comparison`) | Mina Plum (`burrow_caucus`) | Eirik Calder (`forge_council_bond`) |

## Self-Tier SQLite Stores (21 databases = 7 personas × S1/S2/S3)

Every database obeys strict nesting (`S1 ⊂ S2 ⊂ S3`), passes `PRAGMA integrity_check`, exposes uniform SQL packet views (`v_work_packet`, `v_scene_packet`, `v_handoff_packet`), adds FTS5 full-text search in S2/S3, and labels synthetic rehearsal cases separately (`provenance='synthetic_rehearsal'`) from real repository rows, docs, code, tests, and git commits.

| Home | Persona | Tier | Bytes | Budget | Real Docs | Real Rows | Real Code | Git Commits | Rehearsal Cases | SHA-256 (prefix) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| `hearth` | Ember | `S1` | 86,016 | 102,400 | 3 | 0 | 0 | 0 | 0 | `a2321bde445f` |
| `hearth` | Ember | `S2` | 790,528 | 1,048,576 | 14 | 0 | 0 | 0 | 50 | `8da8e7758a05` |
| `hearth` | Ember | `S3` | 8,491,008 | 10,485,760 | 14 | 103 | 23 | 65 | 3080 | `331847b2635c` |
| `mend` | Patch | `S1` | 82,944 | 102,400 | 4 | 0 | 0 | 0 | 0 | `b57126a02985` |
| `mend` | Patch | `S2` | 798,720 | 1,048,576 | 19 | 0 | 0 | 0 | 0 | `817f3f70cc63` |
| `mend` | Patch | `S3` | 8,491,008 | 10,485,760 | 19 | 126 | 96 | 40 | 1980 | `f5131055bce1` |
| `workshop` | Rivet | `S1` | 83,968 | 102,400 | 3 | 0 | 0 | 0 | 0 | `9b9eadd15f84` |
| `workshop` | Rivet | `S2` | 815,104 | 1,048,576 | 11 | 0 | 0 | 0 | 100 | `6a07447dad9f` |
| `workshop` | Rivet | `S3` | 8,536,064 | 10,485,760 | 11 | 69 | 77 | 61 | 2860 | `1381beed37da` |
| `orchard` | Bramble | `S1` | 84,992 | 102,400 | 2 | 0 | 0 | 0 | 0 | `3e1fb22b1bbc` |
| `orchard` | Bramble | `S2` | 1,048,576 | 1,048,576 | 24 | 0 | 0 | 0 | 0 | `721328b32b44` |
| `orchard` | Bramble | `S3` | 8,617,984 | 10,485,760 | 49 | 767 | 330 | 60 | 1320 | `e3b4d5bc547c` |
| `kite` | Skye | `S1` | 87,040 | 102,400 | 1 | 0 | 0 | 0 | 0 | `2f3dfdfd1734` |
| `kite` | Skye | `S2` | 1,048,576 | 1,048,576 | 18 | 0 | 0 | 0 | 0 | `ad0f1e22d62d` |
| `kite` | Skye | `S3` | 8,388,608 | 10,485,760 | 57 | 767 | 316 | 32 | 1320 | `00d825596b3f` |
| `lantern` | Wick | `S1` | 87,040 | 102,400 | 4 | 0 | 0 | 0 | 0 | `e4885c2d9b58` |
| `lantern` | Wick | `S2` | 839,680 | 1,048,576 | 22 | 0 | 0 | 0 | 0 | `606742ce8060` |
| `lantern` | Wick | `S3` | 8,589,312 | 10,485,760 | 22 | 134 | 71 | 71 | 1980 | `a0e12375c047` |
| `green` | Chorus | `S1` | 83,968 | 102,400 | 2 | 0 | 0 | 0 | 0 | `4fd8885c797a` |
| `green` | Chorus | `S2` | 827,392 | 1,048,576 | 15 | 0 | 0 | 0 | 0 | `e7953c3ec496` |
| `green` | Chorus | `S3` | 8,470,528 | 10,485,760 | 15 | 141 | 21 | 74 | 2860 | `71e40595a9a3` |

## Rebuild & Verify

```bash
python personas/antigravity/build_antigravity_personas.py --out-dir /tmp/antigravity-selves
python -m unittest modules/tabletop/test_tabletop.py personas/antigravity/test_antigravity_personas.py
```
