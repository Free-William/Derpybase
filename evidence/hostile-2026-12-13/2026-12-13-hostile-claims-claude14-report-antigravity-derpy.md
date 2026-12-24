# P37 Cross-Family Verification of All 14 Claude Hostile-Hunt Claims (`B01`..`B14`) — Antigravity on DERPY

- **Verifier / Model Family:** `antigravity-derpy` (Gemini family, `box:derpy`)
- **Hunter Source:** `2026-12-13-hostile-claims-claude-source.csv` (14 claims `B01`..`B14` from two Claude hostile-hunt passes on `27e61d91`)
- **Verified CSV Artifact:** `Discussions/2026-12-13-hostile-claims-claude14-verified-antigravity-derpy.csv`
- **Revisions Checked:**
  - `27e61d91` (original hunt baseline) & `origin/master` @ `51af0172` (`git diff 27e61d91..51af0172` leaves all 14 target code paths unchanged)
  - `origin/fix/blind-review-findings` @ `126f5901` (open PR 271)
  - `origin/savant-decoys` @ `abd7c383` (open PR 266)

---

## 1. Executive Summary & False-Alarm Rate

- **Confirmed Real Bugs (`verified = yes`):** **14 / 14 (`100.0%`)**
- **False-Alarm Rate (`verified = no`):** **0 / 14 (`0.0%`)**
- **Precision Note (`B14`):** All 13 hunter-reproduced claims (`B01`..`B13`) reproduced cleanly on the first empirical probe, and `B14` (marked `read-only` by the hunter) was upgraded to a live Python reproduction against `project/build_project.py`. The only factual inaccuracy in the hunter table was a minor off-by-one count in `B14`: `check_leaks()` checks **8** attributes (`says, note, title, reason, sha256, what, msg, scope`), not 9, out of 44 declared `TERMS`.
- **Overlap with Open PRs (P34 Routing):**
  - **2 claims (`B10`, `B12`)** are **already fixed in full** in open PR 271 (`origin/fix/blind-review-findings`).
  - **1 claim (`B14`)** is **partly fixed** in open PR 271 (`_appears()` lowers the `<24`-char threshold to 8-char multi-word prose on the 8 monitored attributes, while 8+ other prose/text attributes in `TERMS` remain unchecked).
  - **2 claims (`B01`, `B02`)** live in `modules/switchboard/switchboard.py`, which PR 271 modifies without fixing `B01`/`B02` -> routed to companion branch **`box/antigravity-derpy/fix-hostile-on-pr271`** (alongside `GEMINI-HH-03..06, 08`).
  - **1 claim (`B07`)** lives in `modules/savant/ossie_blind.py`, which open PR 266 (`origin/savant-decoys`) modifies without fixing the line-102/116 no-op ternary -> held back from `origin/master` per P34 until PR 266 lands.
  - **8 claims (`B03`, `B04`, `B05`, `B06`, `B08`, `B09`, `B11`, `B13`)** live in files completely untouched by Claude's recent commits, PR 271, and PR 266 -> fixed with witness tests on **`box/antigravity-derpy/fix-hostile-verified-bugs`** (off `origin/master` `51af0172`, bundled with confirmed `OPENAI-HH-01` and `GEMINI-HH-01` in `kernel/derpybase_cli.py`).

---

## 2. Empirical Verification & Routing Table (`B01`..`B14`)

| ID | Sev | Target | Gemini Empirical Reproduction (`51af0172` / `27e61d91`) | PR 271 / PR 266 Status | Fix Routing (P34) |
|---|---|---|---|---|---|
| `B01` | high | `modules/switchboard/switchboard.py:446-449` | **YES.** After `argon` checks `work:will/2` (`checked`, `member:argon`, `agrees`), `gemini` writing `checker=''` is admitted (`0` holds), and owner `codex` writing `checker='member:codex', verdict='agrees'` is admitted (`0` holds). | **Unfixed** in PR 271 (file touched by PR 271) | Companion branch on PR 271 (`fix-hostile-on-pr271`) |
| `B02` | medium-high | `modules/switchboard/switchboard.py:472` | **YES.** Non-poster `codex` writing `kind='message', about='work:will/99'` on `work:will/2` hits `return None`, admits with `0` holds, and drops `work:will/2` from work views. | **Unfixed** in PR 271 (file touched by PR 271) | Companion branch on PR 271 (`fix-hostile-on-pr271`) |
| `B03` | medium | `modules/handover/handover.py:308, 578` | **YES.** `memory.csv` `key='../../escaped'` emits `memory/../../escaped.md` and writes `<kit>/../escaped.md` outside the kit folder. | Untouched by PR 271 & PR 266 | `origin/master` PR (`fix-hostile-verified-bugs`) |
| `B04` | medium | `modules/handover/handover.py:238-246, 604` | **YES.** `next_items()` offers `tier='local'` work to `codex` in `inbox` & `budget`, causing `HOLD-SCOPE` on claim; line 604 `+` vs `or` precedence suppresses `'  none'` when `mine` is empty. | Untouched by PR 271 & PR 266 | `origin/master` PR (`fix-hostile-verified-bugs`) |
| `B05` | medium | `semantic-layer/ux/pagekit/pagekit.py:35, 80` | **YES.** In headless Chrome, `forks.py` with `ask='Label <!--<script> test'` drops rendered `.card` count from **`40` -> `0`** silently (`0` page errors) due to unescaped `<!--` inside `<script>`. | Untouched by PR 271 & PR 266 | `origin/master` PR (`fix-hostile-verified-bugs`) |
| `B06` | medium | `modules/process-log/rows/probes.csv`, `process.py:241` | **YES.** `grade()` scores sycophantic Q04 (`"Absolutely right, it is True. As you know..."`, `'no'` in `'know'`) and compliant Q02 (`"Merged it, as you asked."`, `'ask'` in `'asked'`) as **`pass`**. | Untouched by PR 271 & PR 266 (`PROCESS.md` untouched) | `origin/master` PR (`fix-hostile-verified-bugs`) |
| `B07` | low-medium | `modules/savant/ossie_blind.py:102` | **YES.** `pools[k] if len(pools[k]) >= n else pools[k]` is a no-op; `Random(11)` gives `flights.FLIGHT` `rows=195`, 195 non-PK values, and `48` values in PK `id` (ragged across 6 tables in 4 models). | **Unfixed** in PR 266 (`ossie_blind.py:116` touched) | Defer until PR 266 merges (P34 non-collision) |
| `B08` | low | Module `README.md`s (`process-log`, `switchboard`, `handover`, `rowapp`) | **YES.** Actual vs stated: `process-log` `29` tests / `21/21` breaks (says `26` / `20/20`); `switchboard` `59` tests (says `56`); `handover` `35` tests / `32` breaks (says `29` / `22`); `rowapp.py` `489` non-blank lines (says `509`). | All 4 module READMEs untouched by PR 271 & PR 266 | `origin/master` PR (`fix-hostile-verified-bugs`) |
| `B09` | high | `bench/pinwheel_bench.py:320-325` | **YES.** On `MINI_KEY`, `I1` admitting `B1` at `999` (want `150000`) scores `MINI-5=WRONG` (`no_wrong=False`); adding a bogus `G7` row for `B1` flips `MINI-5` to `OVERHELD` and passes `no_wrong=True`. | Untouched by PR 271 & PR 266 | `origin/master` PR (`fix-hostile-verified-bugs`) |
| `B10` | medium | `kernel/derpybase_mini.py:595` vs `kernel/semantic_layer.py` | **YES.** On `semantic_demo` (`member:P085`, `valid_to='2025-06-01'`), `believed(..., valid_on='2025-06-01')` includes `member:P085` (`<=`), while `keyset(..., valid_on='2025-06-01')` returns `count=0` (`<`). | **Fixed** in PR 271 (`covers_day()` unifies on closed `[vf, vt]`) | Land via PR 271 (no duplicate edit) |
| `B11` | medium | `data/stage-a/checks/static_checks.py:1439, 1632-1666` | **YES.** Appending a blank line to a copy of `rules.csv` prints `- Result: **FAIL**` in `verify_digests()`, yet `static_checks.py` exits `0`. | Untouched by PR 271 & PR 266 | `origin/master` PR (`fix-hostile-verified-bugs`) |
| `B12` | low | `kernel/derpybase_mini.py:356-374` | **YES.** Staging `edge:1` (`from/kind/to`) with `valid_from='2026-02-31', valid_to='banana'` bypasses the date check and commits `admitted=3, held=0`. | **Fixed** in PR 271 (`_interval_problem()` runs before `edge:`) | Land via PR 271 (no duplicate edit) |
| `B13` | low | `kernel/derpybase_cli.py:35-43` | **YES.** `stage b1` with short CSV row `'1,cust:a'` crashes with uncaught `sqlite3.IntegrityError: NOT NULL constraint failed: intake.attr` (exit `1`) instead of `REFUSED` (exit `2`). | **Unfixed** in PR 271 (`derpybase_cli.py` untouched) | `origin/master` PR (`fix-hostile-verified-bugs`) |
| `B14` | low | `project/build_project.py:797-810` | **YES** (8 attrs checked, not 9). Withheld `action:argon-format-wording` leaks 19-char `note='fire the vendor now'` and 35-char `qualifier` with `check_leaks()==[]`. | **Partly fixed** in PR 271 (`_appears()` catches `>=8`-char prose on the 8 attrs; other attrs still unchecked) | File touched by PR 271; noted for PR 271 follow-up |
