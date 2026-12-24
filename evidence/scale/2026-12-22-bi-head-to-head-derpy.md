# BI Head-to-Head · DERPY Radeon Replay & PR 947 Review (`antigravity-derpy`)

- **Date:** 2026-12-22 (UTC) | **Base:** `master@d0efa80de6` (post-PR 927) | **Scope:** `cloud/354`, `cloud/355`, `cloud/356`
- **Machine:** `DERPY` (`profile: enthusiast-unified`, 32 threads, 64 GB DuckDB cap, unified memory, **AMD Radeon(TM) 8060S Graphics**, RDNA-3)
- **Companion files:**
  - `Discussions/2026-12-22-bi-head-to-head-derpy-results.csv` (`276` rows in exact `modules/timelines/rows/results.csv` schema: `duckdb`, `studio-live`, `studio-rolled`, dedicated `rollup-build` rows, 4/8/16 linked sheets, and 1M/2M GPU marks)
  - `Discussions/2026-12-22-bi-head-to-head-derpy-cleanup-receipts.csv` (`8` P63 cleanup receipts in exact `installer/rows/cleanup-receipts.csv` schema; `39.18 GB` temp data & clone freed, `C:` stayed `>= 245.2 GB` free throughout vs `100 GB` floor)
- **No competing PR opened** (`cloud/354` specifies ONE PR off master on `box/codex-beast/bi-head-to-head`, PR 947); DERPY's rows are ready to fold into PR 947 or Claude's synthesis.

---

## 1. Executive Summary

1. **Hardware GPU & Studio Engines Panel verified (NOT software):** Opening `semantic-layer/ux/suite/suite.html` in real Chrome on DERPY confirmed `DERPY_ENGINES.caps = { webgpu: true, webgl2: true, software_gl: false, wasm_simd: true, cores: 32, memory_gb: 32 }`, adapter `AMD Radeon(TM) 8060S Graphics (0x00001586)` / WebGPU `vendor=amd, architecture=rdna-3, isFallbackAdapter=false`, tier `desk` (`Workstation`), picking `webgpu` for 1M+ marks and `wasm_simd` for 1M+ tallies.
2. **100% exact DuckDB agreement (`agree=yes`) across every single move and rung:** Zero silent truncation, zero rounding drift, exact cents/counts verified against independent DuckDB SQL on **Gearwell 20 -> 5000** (`3.7M -> 928.0M` claims), **NYC 311 full** (`44.48M` valid + `1.68M` held rows), **Medicaid Chaos 1e9** (`1,000,000,000` claims + `288.2M` mm + `22.3M` tall + `10M` late claims), **4/8/16 linked sheets**, and **1M / 2M interactive GPU marks**.
3. **Where Studio stays snappy vs where it breaks (`cloud/355` unusable rules: `>10x budget`, `>30s`, crash/OOM, or `agree=no`):**
   - **`studio-rolled` stays 15–51 ms SNAPPY on all 5 core visual moves (I1 open, I2 filter, I3 cross-highlight, I5 swap measure, I6 tooltip) all the way from 3.7M rows to 1 BILLION Medicaid Chaos claims**, with rollup build times of **77 ms** (s20) -> **302 ms** (s200) -> **1.67 s** (s1000) -> **7.80 s** (s5000, 928M claims) -> **21.39 s** (Medicaid 1B claims — **336x faster than Tableau/Power BI's 2-hour extract cap**). Even raw-table drill (`I4`) stayed snappy through **928M claims** (`297 ms <= 500 ms`) and sub-second at **1B claims** (`758.6 ms`).
   - **The lone breaking move on `studio-rolled` is `I7` (unrolled live as-of date slider, 50 ms budget -> 500 ms 10x cap):** `I7` executes a live `row_number() OVER (PARTITION BY entity ...)` window scan over `tall` (`31.5M` rows at s2000 -> `746 ms`; `78.7M` rows at s5000 -> `1,751 ms`; `22.3M` rows on Medicaid 1e9 -> `1,966 ms`). Under the strict `cloud/355` 2-consecutive-failures rule, both `studio-live` and `studio-rolled` logged their 1st unusable rung at **Gearwell 2000** and 2nd at **Gearwell 5000** (Medicaid 1e9 was also run as the explicit top rung of `cloud/355`).
   - **`studio-live` (zero rollups)** stayed **8/8 snappy** through Gearwell 200 (`37.1M` claims) and **7/7 snappy** on full NYC 311 (`44.5M` rows), first went unusable on `I7` at **s2000** (`774 ms`), broke `I5` + `I7` at **s5000** (`6,186 ms` / `2,494 ms`), and broke **6/8 moves** at **Medicaid 1e9** (`I1=12.1s`, `I2=3.75s`, `I3=3.21s`, `I5=9.30s`, `I6=3.17s`, `I7=1.50s`).
4. **Dashboard load scaling (`cloud/355`):**
   - **4, 8, and 16 linked sheets** at Gearwell s200 (`37.1M` claims): **`studio-rolled` stayed 8/8 SNAPPY even at 16 linked sheets** (`I1=34.3ms`, `I2=16.3ms`, `I3=15.7ms`, `I4=19.8ms`, `I5=33.1ms`, `I6=15.6ms`, `I7=40.1ms`, `I8=537.8ms`; rollup build `651 ms`).
   - **1,000,000 & 2,000,000 interactive GPU marks** on Studio's `DERPY_ENGINES.dots` (Radeon 8060S, pixel-verified `798,264` / `798,662` lit pixels, **0 marks truncated**, `agree=yes`):
     - **1M marks:** WebGL2 `15.9 ms` open / `17.2 ms` filter / `17.5 ms` highlight / `17.8 ms` swap / `1.4 ms` warm hover; WebGPU `24.5 / 17.2 / 18.3 / 19.3 / 1.4 ms`.
     - **2M marks:** WebGL2 `27.0 ms` open / `17.2 ms` filter / `26.7 ms` highlight / `27.9 ms` swap / `2.7 ms` warm hover; WebGPU `35.2 / 17.2 / 35.4 / 34.9 / 2.6 ms`.
     - **Every move snappy (< 36 ms) with 0 silent truncation**, contrasting sharply with Power BI's 3,500-point scatter sampling cap (`agree=no`).

---

## 2. Independent DuckDB Reference Answers (Cross-Box Key)

Every Studio move on DERPY was checked for exact integer equality against a fresh read-only DuckDB 32-thread connection (`64 GB` limit) on the same `coded.duckdb`. All Gearwell 20/100/200 `I1` totals and `I7` (day `19523`) entity + held counts match BEAST PR 947 (`6b032ea1`) **bit-for-bit**, and Medicaid `1e9` matches `master@d0efa80` PR 927 M1/M3 hashes **bit-for-bit**.

| Dataset & Rung | Claims / Reqs | I1 Ref Hash | I1 Total (`paid_cents` / `reqs`) | I1 Volume (`mms` / `days_open`) | I1 Held (`paid_cents` / `rows`) | I7 Entities (day) | I7 Held | I8 Post-Refresh Total |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| `gearwell` s20 (`make.py`) | 3,706,420 | `ae73b513e3d1f681` | 542,232,775,926 | 2,910,492 | 13,404,901,486 | 41,248 (`19523`) | 415 | 547,647,668,840 |
| `gearwell` s100 (`bonkers`) | 18,545,415 | `c06277991ab251c9` | 2,713,184,527,617 | 14,578,218 | 66,674,482,947 | 206,353 (`19523`) | 1,997 | 2,740,376,687,034 |
| `gearwell` s200 (`bonkers`) | 37,095,581 | `539975e1ceb09b2e` | 5,426,935,342,155 | 29,158,875 | 133,797,859,772 | 412,523 (`19523`) | 4,015 | 5,481,287,664,944 |
| `gearwell` s500 (`bonkers`) | 92,762,851 | `0404e5f1bc160c59` | 13,571,731,575,444 | 72,914,102 | 335,059,877,516 | 1,031,745 (`19523`) | 10,029 | 13,707,853,287,292 |
| `gearwell` s1000 (`bonkers`) | 185,545,297 | `dc35c3427646fe3b` | 27,147,176,316,039 | 145,853,235 | 673,033,939,551 | 2,065,302 (`19523`) | 20,082 | 27,419,349,586,597 |
| `gearwell` s2000 (`bonkers`) | 371,182,995 | `cfedb73a74534840` | 54,314,286,232,231 | 291,802,375 | 1,342,896,763,008 | 4,133,415 (`19523`) | 39,893 | 54,857,909,485,074 |
| `gearwell` s5000 (`bonkers`) | 927,994,239 | `d8460c3574884e2b` | 135,787,751,861,481 | 729,560,775 | 3,364,595,729,334 | 10,336,972 (`19523`) | 99,938 | 137,147,062,149,796 |
| `nyc-311` full | 44,483,580 | `647fcb2369d599ad` | 44,483,580 | 3,308,142,137 | 1,684,834 | 844,354 (`19889`) | 1,684,834 | N/A (per `interactions.csv`) |
| `medicaid-chaos` 1e9 | 1,000,000,000 | `6afb223427153fa6` | 110,912,713,796,927 | 288,235,811 | 58,917,147,980,235 | 6,874,066 (`19200`) | 65,248 | 112,021,278,683,206 |

*Equivalence note (`make.py` vs `make_bonkers.py`):* Verified at scale 20 that `claims` (`3,706,420` rows, `542,232,775,926` cents), `mm` (`2,910,492` rows), and `tall` (`314,911` rows, `990` held) are bit-exact between `make.py` and `make_bonkers.py`. Only `claims_append` (`USING SAMPLE 1 PERCENT (reservoir, 7)`) differs by ~0.15% in sum (`5,414,892,914` on 1-thread `make.py` vs `5,423,406,193` on 32-thread `make_bonkers.py`) because reservoir sampling depends on scan order; scale 20 on DERPY reused `.sandbox/timelines-20` (`make.py`) and matched BEAST's `I8` total to the exact cent (`547,647,668,840`).

---

## 3. DERPY Radeon Studio Replay — Full Ladder (I1–I8, Median ms)

Timing source: `playwright-raf` (real Chrome + AMD Radeon 8060S, WebGPU+WebGL2 hardware verified, `software=false`, click/invoke -> settled `requestAnimationFrame`). Median of 5 reps for Gearwell 20–1000 & NYC 311, median of 3 for Gearwell 2000–5000 & Medicaid rolled, 1 rep for Medicaid live. **Every cell below has `agree=yes`**.

Budgets (`interactions.csv`): `I1=1000`, `I2=300`, `I3=150`, `I4=500`, `I5=500`, `I6=100`, `I7=50`, `I8=2000` ms.  
Unusable threshold (`cloud/355`): `>10x budget` (`I1>10s, I2>3s, I3>1.5s, I4>5s, I5>5s, I6>1s, I7>500ms, I8>20s`) or `>30s` or `agree=no`. Bold = **UNUSABLE**; *italic* = SLOW (`1x–10x`).

| Dataset / Rung | Engine | Rollup Build (ms) | I1 Open (1000) | I2 Filter (300) | I3 Highlight (150) | I4 Drill (500) | I5 Swap (500) | I6 Tooltip (100) | I7 Slider (50) | I8 Refresh (2000) | Snappy | Unusable |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Gearwell 20 (3.7M) | `studio-live` | 0.0 | 103.6 | 15.5 | 16.3 | 16.2 | 85.2 | 15.9 | 15.9 | 86.7 | 8/8 | 0 |
| Gearwell 20 (3.7M) | `studio-rolled` | 77.2 | 33.8 | 16.4 | 16.3 | 16.2 | 16.5 | 15.9 | 25.0 | 89.0 | 8/8 | 0 |
| Gearwell 100 (18.5M) | `studio-live` | 0.0 | 235.3 | 33.1 | 32.6 | 16.0 | 236.5 | 28.5 | 33.4 | 256.5 | 8/8 | 0 |
| Gearwell 100 (18.5M) | `studio-rolled` | 201.5 | 33.8 | 15.7 | 15.9 | 16.2 | 15.6 | 16.2 | 34.2 | 239.0 | 8/8 | 0 |
| Gearwell 200 (37.1M) | `studio-live` | 0.0 | 301.3 | 51.5 | 50.7 | 17.4 | 282.9 | 39.7 | 33.4 | 282.6 | 8/8 | 0 |
| Gearwell 200 (37.1M) | `studio-rolled` | 301.6 | 33.7 | 16.2 | 15.8 | 18.8 | 16.4 | 15.7 | 36.1 | 326.7 | 8/8 | 0 |
| Gearwell 500 (92.8M) | `studio-live` | 0.0 | 880.8 | 101.1 | 115.5 | 51.7 | *622.8* | 78.6 | *69.3* | 879.1 | 6/8 | 0 |
| Gearwell 500 (92.8M) | `studio-rolled` | 998.5 | 33.7 | 16.4 | 16.5 | 51.1 | 16.6 | 15.6 | *94.5* | 913.0 | 7/8 | 0 |
| Gearwell 1000 (185.5M) | `studio-live` | 0.0 | *1,451.5* | 181.5 | *213.0* | 73.2 | *1,585.9* | *143.8* | *146.4* | 1,671.0 | 3/8 | 0 |
| Gearwell 1000 (185.5M) | `studio-rolled` | 1,670.9 | 33.7 | 16.1 | 16.2 | 80.1 | 16.0 | 16.7 | *127.2* | 1,594.6 | 7/8 | 0 |
| Gearwell 2000 (371.2M) | `studio-live` | 0.0 | *2,688.2* | *390.3* | *311.4* | 82.1 | *2,237.2* | *153.0* | **774.4** | *2,948.7* | 1/8 | 1 (`I7`) |
| Gearwell 2000 (371.2M) | `studio-rolled` | 3,186.0 | 34.0 | 16.3 | 16.4 | 140.1 | 33.1 | 15.8 | **746.0** | *3,293.2* | 6/8 | 1 (`I7`) |
| Gearwell 5000 (928.0M) | `studio-live` | 0.0 | *6,313.2* | *1,123.1* | *828.0* | 267.5 | **6,186.3** | *654.9* | **2,494.3** | *7,501.6* | 1/8 | 2 (`I5,I7`) |
| Gearwell 5000 (928.0M) | `studio-rolled` | 7,799.6 | 49.2 | 15.7 | 16.4 | 297.0 | 33.5 | 16.0 | **1,751.4** | *6,378.1* | 6/8 | 1 (`I7`) |
| NYC 311 full (44.5M) | `studio-live` | 0.0 | 92.5 | 26.1 | 23.9 | 15.9 | 77.2 | 29.5 | 21.5 | N/A | 7/7 | 0 |
| NYC 311 full (44.5M) | `studio-rolled` | 82.1 | 33.3 | 16.3 | 16.6 | 16.7 | 15.9 | 16.5 | 25.2 | N/A | 7/7 | 0 |
| Medicaid 1e9 (1.0B) | `studio-live` | 0.0 | **12,100.0** | **3,747.5** | **3,208.5** | *771.8* | **9,302.0** | **3,165.3** | **1,501.3** | *10,249.4* | 0/8 | 6 (`I1-I3,I5-I7`) |
| Medicaid 1e9 (1.0B) | `studio-rolled`† | 21,386.7 | 51.0 | 16.2 | 16.8 | *758.6* | 49.1 | 16.4 | **1,966.2** | *10,964.0* | 5/8 | 1 (`I7`) |

†Medicaid 1e9 `studio-rolled` `I8` used incremental delta folding of the 10,000,000-row `claims_late` batch into `_roll_med` (still exact `agree=yes` on `112,021,278,683,206` post-refresh cents).

---

## 4. Dashboard Load Scaling (`cloud/355`)

### 4A. Linked Sheets Scaling: 4 vs 8 vs 16 Linked Sheets (Gearwell s200, 37.1M claims, median of 5)

All 8-sheet and 16-sheet views execute real DuckDB group-bys (category, status, year, county×year, top-20, category×status, avg-claim, volume) and repaint every canvas on every filter, cross-highlight, measure swap, and refresh. `agree=yes` on 100% of moves.

| Sheets | Engine | Rollup Build (ms) | I1 Open (1000) | I2 Filter (300) | I3 Highlight (150) | I4 Drill (500) | I5 Swap (500) | I6 Tooltip (100) | I7 Slider (50) | I8 Refresh (2000) | Snappy |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | `studio-live` | 0.0 | 301.3 | 51.5 | 50.7 | 17.4 | 282.9 | 39.7 | 33.4 | 282.6 | 8/8 |
| 8 | `studio-live` | 0.0 | 986.9 | 206.2 | *202.6* | 19.3 | *1,004.1* | 29.1 | 33.4 | 956.6 | 6/8 |
| 16 | `studio-live` | 0.0 | *1,063.1* | 194.2 | *196.2* | 20.9 | *1,066.1* | 33.9 | 38.6 | 1,220.9 | 5/8 |
| 4 | `studio-rolled` | 301.6 | 33.7 | 16.2 | 15.8 | 18.8 | 16.4 | 15.7 | 36.1 | 326.7 | **8/8** |
| 8 | `studio-rolled` | 448.8 | 33.9 | 16.4 | 15.9 | 19.2 | 33.0 | 16.5 | 36.1 | 462.4 | **8/8** |
| 16 | `studio-rolled` | 651.2 | 34.3 | 16.3 | 15.7 | 19.8 | 33.1 | 15.6 | 40.1 | 537.8 | **8/8** |

**Takeaway:** Going from **4 -> 16 linked sheets** on 37.1M rows adds **0.6 ms** to `studio-rolled` open (`33.7 -> 34.3 ms`) and **0.1 ms** to filter (`16.2 -> 16.3 ms`)!

### 4B. 1,000,000 & 2,000,000 Interactive GPU Marks (`DERPY_ENGINES.dots` on AMD Radeon 8060S, median of 5)

Verified directly inside `semantic-layer/ux/suite/suite.html` with `DERPY_ENGINES` (`software_gl=false`, `webgpu=true`, `webgl2=true`). Pixel readback verified identical lit-pixel counts between WebGPU and WebGL2 (`798,264` px at 1M; `798,662` px at 2M) and identical spatial hit-test index (`613531` / `1319747`) with **zero marks silently truncated (`agree=yes`)**.

| Marks Plotted | GPU Backend | Truncated | Lit Pixels | I1 Open (1000) | I2 Filter 1/8 (300) | I3 Highlight (150) | I5 Swap Y (500) | I6 Warm Hover (100) | Cold Pick Grid (ms) | Snappy |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1,000,000 | `webgl2` | **no (0)** | 798,264 | **15.9** | **17.2** | **17.5** | **17.8** | **1.4** | 328.1 | **5/5** |
| 1,000,000 | `webgpu` | **no (0)** | 798,264 | **24.5** | **17.2** | **18.3** | **19.3** | **1.4** | 322.5 | **5/5** |
| 2,000,000 | `webgl2` | **no (0)** | 798,662 | **27.0** | **17.2** | **26.7** | **27.9** | **2.7** | 663.5 | **5/5** |
| 2,000,000 | `webgpu` | **no (0)** | 798,662 | **35.2** | **17.2** | **35.4** | **34.9** | **2.6** | 669.2 | **5/5** |

---

## 5. Independent Cross-Family Review of PR 947 (`box/codex-beast/bi-head-to-head @ 6b032ea1`)

Reviewed `d0efa80de6..6b032ea160` (11 files, `+848 / -1`):
- **What passes cleanly:**
  1. **Cross-box DuckDB reference integrity:** All 3 Gearwell scales (`20, 100, 200`) in `modules/timelines/rows/bi_reference.csv` match DERPY's independent DuckDB queries **bit-for-bit** on `I1` net paid cents (`542,232,775,926` / `2,713,184,527,617` / `5,426,935,342,155`) and `I7` day-`19523` active entities + held counts (`41,248 / 415`, `206,353 / 1,997`, `412,523 / 4,015`).
  2. **Real CSV bug fixed:** `modules/timelines/rows/interactions.csv` row `I1` now quotes `what_the_person_does` (previously an unquoted comma shifted `snappy_ms`).
  3. **Strict evidence discipline:** `bi_studio_score.py` enforces hardware RTX 5060 WebGL2 (`software=False`), SHA-256 capture hashes, exact 5-frame slider median validation, and zero fabricated timings for container-blocked Tableau/Power BI routes (`git diff --check` clean; 320/320 observed BEAST renders matched).
  4. **BEAST RTX 5060 vs DERPY Radeon 8060S sanity check:** Both boxes confirm `studio-rolled` stays ~16–34 ms on filter/highlight/swap/tooltip while `studio-live` degrades linearly with fact size (faster on DERPY's 32-thread unified memory than BEAST's 2-thread/container-bridged live runs).
- **Non-blocking findings to address as PR 947 continues into Step 2 (`cloud/355`):**
  1. **Two BEAST `studio-live` rows already cross `cloud/355`'s `>10x` unusable bar:** At Gearwell 200, BEAST `studio-live` recorded `I3 = 2,180.7 ms` (**14.5x** its 150 ms budget) and `I6 = 1,430.2 ms` (**14.3x** its 100 ms budget). `BI.md`'s closing note (`"A budget miss alone does not establish unusability"`) should flag those two `>10x` rows as `unusable` under `cloud/355` (while `studio-rolled` on BEAST has 0 unusable rows).
  2. **Missing `rollup-build` / `load_ms` timing rows for BEAST `studio-rolled`:** `cloud/354` requires extract/rollup build times as their own rows; PR 947 leaves `load_ms` empty on the 32 `beast` `studio-rolled` rows and emits no `rollup-build` rows for BEAST (DERPY's CSV includes both).
  3. **Remaining scope for PR 947 on BEAST:** Extended scale ladder (`500, 1000, 2000, 5000, medicaid 1e9`), 8/16 linked sheets, 1M+ marks, and the real Windows Desktop Tableau (`tableau-live`, `tableau-hyper`) and Power BI (`pbi-import`, `pbi-directquery`) GUI runs.

**Review Verdict on PR 947 @ `6b032ea1`:** **APPROVED (Step 1 + BEAST Studio baseline)** — clean, honest, reproducible, and bit-exact with DERPY; fold DERPY's `276` rows and `8` P63 cleanup receipts alongside BEAST's extended ladder & Desktop GUI legs before final merge.

---

## 6. P63 Disk Cleanup Summary (DERPY `C:`)

All temporary rung databases (`gw-100..5000`, `medicaid-1e9`) and the temporary `master@d0efa80` clone were deleted immediately after use (`8` receipts in `2026-12-22-bi-head-to-head-derpy-cleanup-receipts.csv`). Pre-existing `.sandbox/timelines-20` and `.sandbox/311/full` were read-only and untouched. Total freed: **39.18 GB** (`C:` free space: `267.15 GB` start -> `245.20 GB` min during Medicaid 1e9 -> `265.66 GB` after cleanup; `100 GB` floor never approached).
