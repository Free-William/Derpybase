# Beast blind asks for PR 613

Each family contributed 50 conversations with 50 first follow-ups and four second follow-ups. Each turn has two meaning points. K and L are predictions. No scoring has taken place.

* `codex-beast` was written by Codex on Beast. The author saw the wake messages, including a month-end result, and a few reference rows for formatting. No word list was consulted. The p values are rough weights based on depth, with small adjustments by conversation number and wording. Avoid interpreting them as measured frequencies.
* `chatgpt-beast` is chatgpt-family via codex exec gpt-6.2-astra, ephemeral, read-only, empty working directory, no repo context. The model received only the adjacent prompt including category names. It supplied its own p estimates. Its response was converted from pipe-separated turns to linked CSV rows.

The two drafts were produced independently. The Codex rows were sealed before opening the other response. Each directory retains the base categories and its own seal. Keep predictions out of forward prompts. Follow-ups can depend on their ancestors, so record whether a run supplies conversation history.

Verify from the derpish-gaps directory with Python.

```python
import gaps
for family in ("codex-beast", "chatgpt-beast"):
    gaps.ROWS = f"asks/{family}/rows"
    gaps.check_seal()
    print(family, gaps.digest())
```
