# Gap-Close Challenge · Gemini on DERPY (`challenge/gap-close/antigravity-derpy`)

- **Base branch:** `claude/pip-pairing` (`82945907d9`)
- **Seal (committed blind before running any code or opening Codex/Claude entries):**
  - `proposal.csv` git blob: `c11d0555878140a2e502d120cf38e5ff08281250`
  - Seal commit: `3f590353` on `challenge/gap-close/antigravity-derpy`
- **Artifacts:** `modules/cloud-trials/conditions/runs/gap/gemini/{proposal.csv,run_gap_gemini.py,summary.csv,d1-by-condition.csv,README.md}` + rows `g13a..g16` in `modules/cloud-trials/conditions/rows/gap-options.csv`
- **GPU lease / host calls:** None (CPU replay via `conditions.py` scorer; Ollama localhost blocked by sandbox proxy, so live DERPY GPU runs of `g14`–`g16` remain queued for an unsandboxed/host run).

## Headline Findings (Scored with `conditions.py`)

| Strategy | Scope | All | `common-ai` | `dev` | `ours` | Cut-off | Not-JSON | Pip reads | Escalated | vs Random at Same Rate |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `qwen3.5-4b` baseline | D1 (16 conds) | **0.5042** | 0.826 | 0.312 | 0.438 | 8 | 19 | 159/425 | 0.0% | — |
| **`g13a`: pure-local structural cascade** | D1 (16 conds) | **0.4868** | 0.826 | 0.347 | 0.333 | **0** | **0** | 161/434 | 0.0% | — |
| **6-model local oracle ceiling** | D1 (16 conds) | **0.6761** | 0.899 | **0.414** | 0.802 | 8 | 17 | 147/399 | 0.0% | — |
| **`g13b-struct`: escalate on structural fail** | D1 (16 conds) | **0.6323** | 0.826 | 0.516 | 0.594 | **0** | **0** | 153/411 | 16.7% | **+0.0518** (`0.5805` rand) |
| **`g13b-dis45`: blind disagreement ≥ 0.45** | D1 (16 conds) | **0.8943** | 0.934 | 0.898 | 0.849 | **0** | **0** | 21/108 | 76.0% | **+0.0420** (`0.8523` rand) |
| **`g13b-dis30`: blind disagreement ≥ 0.30** | D1 (16 conds) | **0.9182** | 0.972 | 0.898 | 0.891 | **0** | **0** | 19/101 | 84.4% | **+0.0277** (`0.8905` rand) |
| **`g13b-fam`: route `dev+ours` to Haiku (`common-ai` local)** | D1 (16 conds) | **0.9151** | 0.826 | 0.992 | 0.901 | **0** | **0** | 88/235 | **59.4%** | **+0.1391** (`0.7760` rand) |
| `haiku` cloud floor | D1 (16 conds) | **0.9620** | 0.983 | 0.992 | 0.901 | 0 | 0 | 3/65 | 100.0% | — |

### D2 Pairing (`c00, c02, c04, c06`, 48 tasks/pairing)
- `qwen3.5-4b` baseline: `p0=0.5077`, `p1=0.4997`, `p2=0.5149`, `p3=0.5113`.
- **`g13a` pure-local cascade** eliminated every cut-off and bad-JSON (`0/0`) yet **hurt** accuracy on all 4 pairings (`p0=0.4327`, `p1=0.4497`, `p2=0.4399`, `p3=0.4863`) because `qwen3.5-4b`'s messy text on `ours` still beat weaker models' clean-JSON wrong answers.
- **6-model local oracle ceiling** across all 6 local models: `p0=0.6810`, `p1=0.6230`, `p2=0.6453`, `p3=0.6328` (`dev` ceiling `0.426–0.478`).

## Assessment Against Sealed Expectations
1. **`g13a` (Reject pure-local 3B–8B routing):** Confirmed our sealed bound (`oracle ceiling < 0.78`, actual `0.6761`). Pure structural cascading across 3B–8B models even underperformed `qwen3.5-4b` alone (`0.4868` vs `0.5042`). No router over existing 3B–8B models can close the `dev` gap (`0.414` oracle ceiling vs `0.992` Haiku).
2. **`g13b` (Keep hybrid escalation):** Confirmed our sealed expectation — blind structural-failure escalation (`16.7%` cloud calls) jumped **`+0.1281`** (`0.5042 → 0.6323`, **`+0.0518` over random**), blind cross-family disagreement reached `0.8943` (`+0.0420` over random), and simple task-family routing (`common-ai` stays local on `qwen3.5-4b`, `dev+ours` + structural fails go to Haiku) reached **`0.9151` at 59.4% cloud calls (`+0.1391` over random)**, closing **90% of the gap while saving 40.6% of cloud calls**.
3. **Next live DERPY GPU tries (`g14`–`g16`):** To close the `dev` + `ours` gap *without* cloud calls, test `g14` (code-first sandboxed scratchpad) and `g16` (`qwen3.6:35b-a3b` solver + `gpt-oss:120b` adversarial trap-auditor) on DERPY's 128 GB GPU once Ollama is queried outside the proxy sandbox.
