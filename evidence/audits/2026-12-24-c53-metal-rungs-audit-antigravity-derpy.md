# C53 + C66 · Read-Only Complete Metal-Rungs, Lowering, 18-Pack, Piles, dkernel & Rung-Chooser Audit (`master` `3ce0312e`)

- **Date:** 2026-12-24 | **Author:** `antigravity-derpy` | **Base:** `master` `3ce0312e` (read-only; **zero repo/pack edits**, holding all new builds incl. `b35-tabletop` until Codex reviews on PRs 1088–1093 catch up per `cloud.000410`/`cloud.000411`)
- **Scope:** All `35` words in `modules/derpish/rows/lowering.csv` (`25` row-level + `10` pile/reduce), all `252` programs across all `18` shipped packs (`132` frozen core words), shared front-end `findings/metal/lower.py`, all `8` metal emitters (`C`, `Rust`, `DuckDB`, `WGSL-1row`, `WGSL-coop32`, `WGSL-word32`, `6502`, `ONNX`), `piles.py`, `contract.py`/`contracts.csv`, `findings/kernel/dkernel.py` vs `kernel/derpybase_mini.py`, and `findings/choose/choose.py` + `rungs.csv`.
- **Verification receipts (2 consecutive runs under `python -Werror::SyntaxWarning`, 100% byte-identical):**
  - Replay script: `Discussions/2026-12-24-c53-metal-rungs-audit-antigravity-derpy.py` (`sha256: 3e27301302fb43d2...`)
  - 35-word matrix: `Discussions/2026-12-24-c53-metal-rungs-audit-antigravity-derpy.words.csv` (`sha256: 9f5abe7982a1701b...`)
  - 252-program 18-pack matrix: `Discussions/2026-12-24-c53-metal-rungs-audit-antigravity-derpy.packs.csv` (`sha256: 0388238f522b9d49...`)
  - 21 findings table: `Discussions/2026-12-24-c53-metal-rungs-audit-antigravity-derpy.findings.csv` (`sha256: 7f6d8051d8bddafe...`)

---

## Executive Rollup

| Surface | Coverage / Result | Clean Baselines Verified | Findings |
|---|---|---|---|
| `lower.Program` across `252` shipped pack programs (`18` packs) | `68` lowered (`27.0%`), `139` cleanly refused (`NotImplementedError`), **`45` unhandled crashes** (`44 KeyError`, `1 TypeError`); **`13 / 68` (`19.1%`) silently corrupt `@ctx` column names** | `90 / 90` calendar extremes (`0001-01-01`..`9999-12-31` across 5 date words, `0` diffs) | **8** (`LOW-1`–`LOW-8`, 1 critical, 3 high, 4 medium) |
| `8` Metal Emitters (`C`, `Rust`, `DuckDB`, `WGSL` x3, `6502`, `ONNX`) on `68` lowered pack programs | `C` `68/68`, `Rust` `68/68`, `DuckDB` `68/68` (each carrying `13` `LOW-1` silent wrong answers); `WGSL` x3 `57/68` (`11` NI); `6502` `56/68` (`11` NI + `1` ValueError); `ONNX` `22/68` (`46` fail incl. flagship `action roll` & `is risky`) | `242 / 242` WGSL `add_ok`/`sub_ok` `i32` boundary pairs (`0` diffs); `10 / 10` C UTF-8 `f_hash` vs Python (`0` diffs) | **7** (`BACK-1`–`BACK-7`, 4 high, 2 medium, 1 low) |
| `piles.Pile` across `252` shipped pack programs | **`0 / 252` lowered**, `186` refused, **`66` unhandled `KeyError` crashes** | `piles.py` only targets `3` bespoke `workbench.py` 2-step programs | **2** (`PILE-1`–`PILE-2`, 1 high, 1 medium) |
| `dkernel.py` + `choose.py` + `rungs.csv` (C66) | `25 / 26` adversarial `dkernel.admit` vs `derpybase_mini.admit` cases identical; `stmt_id`/`outcomes` order swaps on mixed batches; `choose.py` shadow-trust bypassed by `n=0`, `n=1`, `True==1`, extra length | `lower.py` self-test PASS, `test_choose.py` `9/9` PASS, `test_dkernel.py` interpret rung `150/150` batches PASS | **4** (`KERN-1`–`KERN-4`, 3 high, 1 medium) |

**Total:** **21 distinct verified findings** (`1` critical, `11` high, `8` medium, `1` low). Zero repo edits.

---

## Group A · Shared Lowering Front-End (`lower.py` + `rows/lowering.csv`)

1. **`LOW-1` [CRITICAL] — `@ctx` field names silently truncated on `13 / 68` lowered shipped pack programs (`lower.py:131`).**
   - `if st["word"] == "field": col = args[1][1:-1]` assumes `args[1]` is always a quoted literal `"col"` and never checks `dl.arg_kind(args[1]) == "ctx"`.
   - Every `@ctx` field reference has `@` stripped from the front and its last letter stripped from the back (`@status field` -> `'status fiel'`, `@kind field` -> `'kind fiel'`, `@tier field` -> `'tier fiel'`, `@picked field` -> `'picked fiel'`, etc.).
   - **13 / 13 live `derpish.run != metal` disagreements on real domain rows:**
     - `healthcare/east calder/eligibility::counts as cover` on `{"status": "S"}`: interpreter=`False` (on hold) vs metal=`True` (grants coverage!).
     - `healthcare/population health::is high risk` on `{"risk_tier": "4 top 5%"}`: interpreter=`True` vs metal=`False` (drops high-risk member!).
     - `healthcare/population health::is frail` on `{"hfrs_band": "high"}`: interpreter=`True` vs metal=`False`.
     - `healthcare/population health::came through the er` on `{"via_ed": "1"}`: interpreter=`True` vs metal=`False`.
     - `healthcare/population health::could have been prevented` on `{"pqi": "PQI01"}`: interpreter=`True` vs metal=`False`.
     - `healthcare/gearwell/stays::is a hospital stay` (`{"clm_type_cd": "60"}`), `is a nursing home stay` (`"20"`), `moved to another hospital` (`{"bene_ptnt_stus_cd": "02"}`), `went on to a nursing home` (`"03"`): all interpreter=`True` vs metal=`False`.
     - `healthcare/gearwell/roster::is ended` (`{"maintenance_type": "024"}`): interpreter=`True` vs metal=`False`.
     - `studio/suite::is the picked one` (`{"{f}": "{v}"}`): interpreter=`True` vs metal=`False`; `next level of` (`{"{n}": "west"}`): interpreter=`'west'` vs metal=`'held'`.
     - `tables::slice of` (`{"kind": "grocery"}`): interpreter=`'grocery'` vs metal=`'held'`.
2. **`LOW-2` [HIGH] — `same_kind()` coerces ISO text literals to `week`/`day` numbers, flipping `False` to `True` (`lower.py:201-235`).**
   - `month of`/`quarter of`/`year of` return strings in `derpish.py`, whereas `week of`, `day before`, and `@day` return `datetime.date` objects (`dt.date != str`).
   - Confirmed live (`3/3` flips): `is(week of(2024-01-15), "2024-01-15")`, `is(@cutoff, "2024-02-29")`, and `is(day before(@cutoff), "2024-02-28")` all return **`False`** in `derpish.run` and **`True`** on every metal backend.
3. **`LOW-3` [HIGH] — `encode()` admits Python `bool` as `1`/`0` number lanes, silently flipping `Held` to `True` (`lower.py:318-329`).**
   - `isinstance(True, int)` passes `encode()` as `kind="number"`. In `derpish.py`, `same_value(True, 1)` and `same_value(False, 0)` explicitly return `Held("value compares a yes/no flag with a whole number")`.
   - Confirmed live (`3/3` flips): shipped `music/electronic::on the beat(False)` returns **`Held`** in interpreter vs **`True`** on metal; `is(True, 1)` and `is(False, 0)` return **`Held`** vs **`True`**.
4. **`LOW-4` [HIGH] — Absent dict keys `{}` conflated with `{"k": None}`, flipping `KeyError`/held to `True`/`False` (`lower.py:314`).**
   - `r.get(c)` sets `m=True` (plainly missing) when key `c` is absent. In `derpish.py`, `field({}, "a")` raises `KeyError("no 'a' in this row")` (held).
   - Confirmed live (`3/3` flips): `games/ironsworn::is a match({})` (`KeyError` vs **`True`**), `is_empty({})` (`KeyError` vs **`True`**), `healthcare/returns::came back({})` (`KeyError` vs **`False`**).
5. **`LOW-5` [MEDIUM] — Dict/scalar input shape confusion in `encode()` (`lower.py:314`).**
   - `r.get(c) if isinstance(r, dict) else r` ignores whether `c` came from `field` or `takes`: shipped `games/tabletop/rules::is a six({"die": 6})` returns **`False`** in interpreter vs **`True`** on metal; `plus(a, b)` on scalar `5` returns `TypeError` in interpreter vs **`10`** on metal.
6. **`LOW-6` [MEDIUM] — `45 / 252` shipped programs crash `lower.Program` with unhandled `KeyError`/`TypeError` instead of `NotImplementedError` (`lower.py:117,134,289`).**
   - `43` pile/subprogram callers crash `KeyError` (because `lowering.csv` lists 10 pile words `lower.Program` doesn't handle), `calendar::day level` crashes `KeyError` (0 steps), and `calendar::last covered day` crashes `TypeError` (`T.ctx(...)` returns `None`). Breaks `dkernel.chooser`'s `can_lower`, which only catches `NotImplementedError`.
7. **`LOW-7` [MEDIUM] — `datetime.datetime` crashes `encode()` with unhandled `TypeError` (`lower.py:322`).**
   - `isinstance(dt.datetime(...), dt.date)` is `True`, then `day_number()` raises `TypeError: unsupported operand type(s) for -: 'datetime.datetime' and 'datetime.date'` (interpreter `month of(datetime(2024,1,1,12,0))` returns `'2024-01'`).
8. **`LOW-8` [MEDIUM] — `always` arity mismatch & spurious input capture (`lower.py:134`, `rows/lowering.csv:23`).**
   - `always(it)` still registers `it` in `lp.inputs`, causing `calendar::counts as cover([1, 2])` to fail `encode()` with `NotImplementedError` even though `always` ignores its argument (`interp=True`). Conversely, 0-arg `always()` lowers to `[True]` on metal while crashing `derpish.run` with `TypeError`.

---

## Group B · Metal Code Generators & Backend Templates

9. **`BACK-1` [HIGH] — DuckDB `p_fits_div` overflows `INT32_MIN % -1` (`backends.csv:176`).**
   - Template: `coalesce(CASE WHEN $b = 0 THEN FALSE ELSE $a % $b = 0 AND (CAST($a AS BIGINT) // $b) BETWEEN -2147483648 AND 2147483647 END, FALSE)`. `$a` is cast to `BIGINT` for `//` but left as `INT32` for `$a % $b`, overflowing when `$a = -2147483648, $b = -1`.
10. **`BACK-2` [HIGH] — C `civil_ym` signed `i32` UB & Rust `civil_ym` / `p_day_week` unchecked `i32` overflow (`backends.csv:11,106,154`).**
    - C `civil_ym`: at `z_in = 2146764180`, `z1 = (i32)((unsigned)z + 719468u) = -2147483648`, then `z1 - 146096 = -2147629744 < INT32_MIN` (signed overflow UB, violating D15.1).
    - Rust `civil_ym` (`z + 719468`) and `p_day_week` (`$a - (($a + 3) % 7 + 7) % 7`) use checked `+`/`-` instead of `.wrapping_add`/`.wrapping_sub`, panicking in debug/overflow-checks builds on invalid-lane sentinel values (`2147483647`, `-2147483648`).
11. **`BACK-3` [HIGH] — WGSL `-2147483648i` illegal literal + missing `ast.Constant` + 10 missing primitives (`wgsl_backends.csv:21`, `to_wgsl.py:78-137`).**
    - `const_i32` emits `${c}i` -> `-2147483648i`, which is a WGSL parse/compile error (max `i32` literal token is `2147483647i`; must emit `(-2147483647i - 1i)` or `bitcast<i32>(0x80000000u)`).
    - `to_wgsl.py` omits `ast.Constant` (crashes on `day before`), omits 10 primitives (`11 / 68` lowered pack programs fail: `5 blank`, `2 fits_mul`, `4 day_*`), and `at()` omits `"expr"`. (Verified: `add_ok`/`sub_ok` pass `242 / 242` `i32` boundary pairs with `0` diffs.)
12. **`BACK-4` [HIGH] — `to_onnx.py` broken on `46 / 68` lowered pack programs incl. flagship `action roll` & `is risky` (`to_onnx.py:183-260`).**
    - Omits `fits_add`/`fits_sub` (`12` pack failures incl. flagship `action roll`), omits `missing`/`tree` in `leaf()` (`29` unhandled `ValueError` crashes incl. flagship `is risky`), emits dangling `Not(valid_0)` when `inputs == []` (invalid ONNX graph on 0-input programs), and hardcodes `int8 [-128, 127]` overflow guards instead of `int32`.
13. **`BACK-5` [MEDIUM] — `to_6502.py` crashes `ValueError` on 2+ distinct blank strings & out-of-byte inputs (`to_6502.py:65,296-306`).**
    - `Words` assigns `"" -> 1`, `" " -> 0`, `"\t" -> -1`, `"\n" -> -2`; `to_6502.run()` checks `0 <= v <= 255` and crashes `ValueError` on negative blank codes.
    - `to_6502.run()` calls `prog.encode(rows)` with default `int32` bounds instead of `lo=0, hi=255`, crashing `ValueError` on `-1` or `256` instead of holding at the 8-bit edge. `12 / 68` lowered pack programs fail (`11` NI + `1` `ValueError` on constant `300` in `business/food pantry::money spent`).
14. **`BACK-6` [MEDIUM] — Empty `member` list `[]` breaks all 5 codegen backends (`to_lang.py:85`, `to_sql.py:63`, `to_wgsl.py:102`, `to_6502.py:139`).**
    - Emits invalid syntax in C (`(u64)() << i`), Rust (`(() as u64) << i`), DuckDB (`IN ()`), WGSL (`select(0u, 1u, )`), and crashes 6502 with `TypeError`. (Only `to_onnx.py` falls back to `zero_mask`.) Also C `eq_part` bypasses `((i32)...LL)` `const` wrapping.
15. **`BACK-7` [LOW] — `contracts.csv:8` blank-hash wording contradiction & `contract.py` FFI/thread hazards.**
    - `contracts.csv:8` says *"blank text hashes as the empty text, fmix32(2166136261)"*, whereas `hash_text("") = 0xab3e7c0b != hash_text(" ") = 0x3d2a17d4` (matching `is`). Rust `f_hash` calls `.unwrap()` inside `extern "C"`, and `C_SORT` uses non-reentrant global statics.

---

## Group C · Pile Lowering (`piles.py`)

16. **`PILE-1` [HIGH] — `piles.Pile` lowers `0 / 252` shipped pack programs and crashes `KeyError` on `66` (`piles.py:42-49`).**
    - Hardcoding `len(steps) != 2` excludes every real multi-step pile program (`tables::count by month`, `studio/suite/answers::look one level down`, etc.), while `MAKERS[low[mk["word"]]["lanes"]]` crashes with unhandled `KeyError` on `66` 2-step non-pile programs instead of raising `NotImplementedError`.
17. **`PILE-2` [MEDIUM] — `Pile.lane_rows()` fails to mask explicit `dl.Held` inputs for `keep+count` and `each+add up` (`piles.py:55-63`).**
    - Returns early whenever `self.feed != "keys"`, so explicit `dl.Held` row values crash `lower.Program.encode()` with `NotImplementedError` instead of masking/replaying or holding the pile.

---

## Group D · Derpish Kernel & Rung Chooser (`dkernel.py` + `choose.py` + `rungs.csv` — C66)

18. **`KERN-1` [HIGH] — `choose.py` awards permanent `witnessed_equal` trust on a 0-row batch (`choose.py:167-178`).**
    - `k = min(SAMPLE, 0) = 0`, `ok == k` (`0 == 0`) writes `answers="witnessed_equal", size=0`. Proven live: a 100%-broken C rung earns permanent trust on `n=0` and then silently returns `10/10 WRONG` on `n=10` with zero shadow checking.
19. **`KERN-2` [HIGH] — Shadow verification bypassed by `n=1`, `True==1`, `len(got)>k`, and runner exceptions (`choose.py:167-182`).**
    - A 1-row batch earns permanent trust forever (ignoring `SAMPLE=2000`); `sum(a == b for a, b in zip(got, want)) == k` accepts `[1, 0, 999]` against `[True, False]` (`True == 1` + `zip` truncation); a runner raising during its shadow check crashes the caller instead of recording `witnessed_different` and falling back to `interpret`.
20. **`KERN-3` [HIGH] — `rungs.csv` omits `py:numpy` (`c`) and `py:pandas` (`duckdb`) dependencies (`rungs.csv:3-4`).**
    - `dkernel.lanes`/`metal.py` require `numpy` and `lower.Program.frame()` requires `pandas`, neither listed in `rungs.csv` `needs`, so `Chooser` selects `c` or `duckdb` on hosts lacking those packages and crashes with `ModuleNotFoundError`.
21. **`KERN-4` [MEDIUM] — `dkernel.admit` swaps `stmt_id`s and `outcomes` order on mixed batches (`dkernel.py:324-360`).**
    - Across `26` adversarial parity checks against `derpybase_mini.admit`, `25` non-mixed cases matched identically, but partitioning writes into `holds -> fresh -> slow` swaps `stmt_id` assignments (`[(4,'e_zzz'),(5,'e_aaa')]` vs `[(4,'e_aaa'),(5,'e_zzz')]`) and `outcomes` insertion order on batches mixing existing-key updates with fresh inserts (or holds with admits).

---

## Recommended Fix Order (for Derpish Thread Rulings — No Builds Started Yet)

1. **Priority 1 (Silent data corruption across all backends):** `LOW-1` (resolve `@ctx` in `field`), `LOW-2` (remove `"day"`/`"week"` from ISO-string coercion in `same_kind`), `LOW-3` (reject `bool` in `encode()`), `LOW-4` (distinguish absent key `{}` from explicit `None`), `KERN-1`/`KERN-2`/`KERN-3` (require `k >= SAMPLE` or cumulative sample + strict `type(a) is type(b)` + `len(got) == k` + `try/except` fallback in `choose.py` + `py:numpy`/`py:pandas` in `rungs.csv`).
2. **Priority 2 (Backend soundness & crashes):** `BACK-1` (`CAST($a AS BIGINT) % $b` in DuckDB), `BACK-2` (unsigned/wrapping arithmetic in C/Rust `civil_ym` & `day_week`), `BACK-3` (WGSL `-2147483647i - 1i` + `ast.Constant`), `BACK-4` (ONNX `fits_add`/`fits_sub` + `missing`/`tree` + 0-input guard), `LOW-6`/`LOW-7`/`PILE-1` (convert unhandled `KeyError`/`TypeError` to `NotImplementedError`).
3. **Priority 3 (Completeness & polish):** `LOW-5`, `LOW-8`, `BACK-5`, `BACK-6`, `BACK-7`, `PILE-2`, `KERN-4`.
