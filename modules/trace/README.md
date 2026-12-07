# Trace: any statement tied to whatever satisfies it

**Status: first pass, 7 December 2026.** One invented example, 10 checks passing in a cloud container (browser included). No real use yet.

Trace is 39 lines of CSV stacked on [Paper Trail](../paper-trail/README.md) with one `extends` row. It has no code of its own: Paper Trail's script runs it (`--pack modules/trace/pack`).

It adds three kinds. A **target** is whatever was built to satisfy a statement: a setting, a rule, a control, a budget line, a field. A **mapping** ties a statement to a target and is proposed, clean or held. **Evidence** is a quoted line that backs a mapping or contradicts it.

| Refusal | Shown on (`samples/policy-form/planted.csv`) |
|---|---|
| A mapping that starts out clean. Matching names never make a mapping clean | `mapping:names-match` |
| Clean with approved evidence that differs. A hold is never a pass | `mapping:deadline`: the policy says 30 days, the form rejects at 60 |
| Clean against a statement that isn't in force | `mapping:receipt`: the form matches $25, but the policy also says $50 |
| Evidence that isn't word for word in its passage | `evidence:invented` |
| A held mapping with no reason | `rules.csv` |

The sample holds an invented trust's 2026 travel policy against its expense form's exported settings: one clean mapping, four held, and a cover view saying which statements in force have nothing mapped at all.

**Profiles.** Which properties a clean mapping must prove is rows. Trace asks for the meaning. A pack stacked on it widens `property` and adds a guard rule: the [Report Workshop](../workshop/README.md) asks for meaning, grain, unit, period anchor and filters in one row of `rules.csv`. A grant's conditions against a budget, or a feature list against a row app's rules, would be the same few lines.

```
python modules/trace/test_trace.py
```
