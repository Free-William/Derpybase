# Trace: any statement tied to whatever satisfies it

**Status: first pass, 7 December 2026.** Two invented examples (the second through the Report Workshop), 10 checks of its own passing in a cloud container (browser included). No real use yet.

Trace is 113 lines of CSV stacked on [Paper Trail](../paper-trail/README.md) with one `extends` row. Paper Trail's script runs it (`--pack modules/trace/pack`). Its only code is `prove.py`, about 95 lines, which runs check rows.

It adds four kinds. A **target** is whatever was built to satisfy a statement: a setting, a rule, a control, a budget line, a field. A **mapping** ties a statement to a target and is proposed, clean or held. **Evidence** is a quoted line that backs a mapping or contradicts it. A **check** verifies a statement: a query, the value it expects, how that value was worked out, and a break (the tempting wrong way) that must give something else.

| Refusal | Shown on (`samples/policy-form/planted.csv`) |
|---|---|
| A mapping that starts out clean. Matching names never make a mapping clean | `mapping:names-match` |
| Clean with approved evidence that differs. A hold is never a pass | `mapping:deadline`: the policy says 30 days, the form rejects at 60 |
| Clean against a statement that isn't in force | `mapping:receipt`: the form matches $25, but the policy also says $50 |
| Evidence that isn't word for word in its passage | `evidence:invented` |
| A held mapping with no reason | `rules.csv` |
| A check born passed, or called passed when its break never ran or never gave a different value, whoever says so and however many steps they take | the Report Workshop's `planted-checks.csv` |

The sample holds an invented trust's 2026 travel policy against its expense form's exported settings: one clean mapping, four held, and a cover view saying which statements in force have nothing mapped at all.

**Profiles.** Which properties a clean mapping must prove is rows. Trace asks for the meaning. A pack stacked on it widens `property` and adds a guard rule: the [Report Workshop](../workshop/README.md) asks for meaning, grain, unit, period anchor and filters in one row of `rules.csv`. A grant's conditions against a budget, or a feature list against a row app's rules, would be the same few lines.

**Proving.** `prove.py DATA_FOLDER --dir STORE` loads a folder of CSV tables into an in-memory SQLite that may only read, runs every approved check's query and break, and hands what they gave to the door as observed rows. The gate decides what may be called passed. A proposed check is never run.

```
python modules/trace/test_trace.py
```
