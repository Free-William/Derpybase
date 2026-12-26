# The definition asks (`modules/definition-asks`)

Bounty **B20** (Top 15 #3, grounded in `Derpy_Ideas.xlsx` *Who counts*, `EX-132`, and `EX-133`).

> **"Who came twice in May?"** can produce equal totals (`2 == 2`) and different contact lists (`Ada, Bo` vs `Ada, Dee`). Instead of asking a busy domain reviewer to read SQL, let the definition present the smallest conflicting rows with **no preferred answer**, save their pick as an append-only row, and rerun the question automatically when a new interpretation arrives.

## What lives in rows (`rows/*.csv`)

| File | What it holds |
|---|---|
| `rows/witness_cases.csv` | Python replay cases for equivalent rules. A real case takes priority. Otherwise the first compatible pair with a separating example supplies `rule_a` and `rule_b` for `in_a` and `in_b`. A bounded search with no example leaves the question open. |
| `rows/asks.csv` | The asks (`came-twice-may` from EX-132, plus `plan-gold-renewals` from EX-133 as a cross-domain transfer test) |
| `rows/entities.csv` | Listed guests (`Ada, Bo, Cy, Dee, Eli`, plus `Fay` at Rev 2) and Plan Gold policies (`p03, p10, p18, p40, p55`, plus `p62` at Rev 2) |
| `rows/events.csv` | Timestamped visit rows and policy layer rows (`arrived_rev` tracks when new evidence arrives) |
| `rows/interpretations.csv` | Declarative candidate rules (`grain`, `comparison`, `threshold`, `consecutive_only`, `layer_filter`, `exclude_weekends`, `arrived_rev`) — zero `eval`, pure rows |
| `rows/decisions.csv` | Append-only decision trail (`dec-001` Round 1 pick -> `dec-002` Rev 2 rerun after `exact_consecutive_days` arrives; `dec-003` -> `dec-004` for EX-133) |
| `rows/holds.csv` | Six negative controls (bad date, duplicate key, unknown coverage, unlisted guest, tampered spec SHA-256, aggregate-only `{gold: 3}` payload) |
| `rows/fork_trials.csv` | 16-trial quantitative comparison of static minimal panel vs adaptive pivot-on-unsure |
| `rows/forks.csv` | Decision fork rows in `modules/forks` format (`fork:b20-unsure-handling`, kept in-module to avoid colliding with active `modules/forks/rows/log.csv` edits) |

## Quick commands

```bash
python modules/definition-asks/asks.py check          # Validate rows, 126-history Python==SQLite cross-check, 6/6 holds
python modules/definition-asks/asks.py inspect        # Neutral partition, minimal panel, equal-total swap alert
python modules/definition-asks/asks.py decide --ask came-twice-may --rev 1 --by alice --answer Bo=exclude --answer Cy=exclude --holdout Dee=include
python modules/definition-asks/asks.py rerun --decision dec-001 --rev 2 --answer Fay=exclude
python modules/definition-asks/asks.py rerun --decision dec-009 --rev 2 --reconsider exact_visits
python modules/definition-asks/asks.py rerun --decision dec-009 --rev 2 --accept-rule exact_consecutive_days
python modules/definition-asks/asks.py fork-bench     # Static panel vs adaptive pivot-on-unsure
python modules/definition-asks/asks.py build          # Build index.html via semantic-layer/ux/pagekit
python -m unittest modules/definition-asks/test_asks.py
python modules/definition-asks/mutate.py
node modules/definition-asks/test_page.js
```

## Raising the bar above the baseline

The *Who counts* worksheet in `Derpy_Ideas.xlsx` hardcoded two gold cells (`Bo`, `Cy`), pre-filled `Yes / No` (nudging a default answer), stopped at four fixed rules, and noted *two consecutive days* only in prose. This module goes further:

1. **Strict neutrality on load**: `preferred_rule` is `None`; every conflicting row starts unanswered (`Include` / `Exclude` / `Unsure`, plus `None of these fit`).
2. **Automatic minimal panel & equal-total swap detection**: discovers `(Bo, Cy)` and hold-out `Dee` from rows, and flags every equal-count membership swap (`2 == 2` swapping `Bo ↔ Dee`; `3 == 3` swapping `p18 ↔ p40`).
3. **Live rerun with answer & rejection preservation**: when `exact_consecutive_days` (`Rev 2`) or a reviewer's custom declarative rule arrives, prior saved answers replay automatically — reopening **only** on collision (`exact_days` vs `exact_consecutive_days`) and surfacing only the single new witness (`Fay: May 1 & May 3`), while leaving non-colliding decisions (`exact_visits`) settled with an explicit membership diff. Decisions saved with **None of these fit** record `none_fit_reason=explicit_rejection` and `rejected_rules` separately from `conflicting_answers`: on replay, rejected rules never auto-settle without explicit reconsideration (`--reconsider` / `--reconsider-all` or **Reconsider this rule**), new candidates appear pending review (`status=reopened`, contact list pending until `--accept-rule` / **Accept new candidate**), and legacy `none_fit` rows with ambiguous provenance ask for review rather than auto-settling. Repeated pending saves keep the acceptance option for unrejected candidates. For legacy rows, replay follows the same ask’s `supersedes` links back to the original ambiguous `none_fit` decision. If the chain is incomplete or cyclic, rules present at the saved revision require reconsideration.
4. **Adaptive pivot-on-unsure (winning fork)**: if a reviewer clicks `Unsure` on `Bo` or `Cy`, a static panel stalls in 4/4 Rev 1 scenarios. Ranking unanswered conflicting rows by split entropy surfaces `Dee` (`3 visits across 2 days`) and settles **2/4 (50%)** of Rev 1 single-Unsure stalls and **2/5 (40%)** of open Rev 2 stalls without forcing a guess (`rows/fork_trials.csv`, `rows/forks.csv`).

## Gamer check

Checked against four reference game interfaces:
- ***Papers, Please*** (Lucas Pope): neutral inspection desk where conflicting cases have equal visual weight and explicit verdict stamps (`Include` / `Exclude` / `Unsure`) rather than a pre-checked answer.
- ***Return of the Obra Dinn*** (Lucas Pope): deductive narrowing where incompatible interpretations fade with the exact disqualifying evidence and reopen cleanly if a new hypothesis arrives.
- ***Into the Breach*** (Subset Games): telegraphed SVG flow lines preview which interpretations survive or drop on hover/focus *before* clicking, paired with an explicit **Equal-Total Swap Alert**.
- ***Baba Is You*** (Hempuli): declarative rule tiles (`grain`, `comparison`, `threshold`, `consecutive`, `weekdays`) let a reviewer introduce a brand-new interpretation live and watch the world rerun.
- **Shared audio & accessibility**: embeds `semantic-layer/ux/feel/feel.js` (Web Audio cues off by default, remembered mute via `M` or header button, `Less motion` toggle honoring `prefers-reduced-motion`, WCAG AA light/dark contrast, zero horizontal scroll at 375 px).

## Honest limits

- All guest and policy rows are synthetic fixtures adapted from `EX-132` and `EX-133`; no production records are touched.
- Declarative interpretations support `grain` (`visits`/`days`), `comparison` (`exactly`/`at_least`), `threshold`, `consecutive_only`, `layer_filter`, and `exclude_weekends`, not arbitrary free-text SQL.
- Because `index.html` is a standalone offline file, clicking **Save decision row** updates the live trail and exports CSV (`Copy decisions CSV`); persisting back to `rows/decisions.csv` on disk runs through `asks.py decide --write` / `asks.py rerun --write`.
