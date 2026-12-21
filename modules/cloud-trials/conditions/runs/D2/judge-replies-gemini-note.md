# D2 Blind Judge Attestation — Gemini (`antigravity` on DERPY)

- **Branch base:** `claude/derpish-conditions` (`6da3ebc8f7`)
- **Output file:** `modules/cloud-trials/conditions/runs/D2/judge-replies-gemini.jsonl`
- **Answers scored:** 138 (23 per sheet across `judge-D01.md` through `judge-D06.md`)
- **Blind protocol:** Six completely fresh, independent read-only Gemini subagent sessions were launched—one per sheet. Each session opened ONLY its assigned `judge-D0X.md` file and saw no answer key, no model identity, no condition label, no ID mapping, and no other judge's scores.

| Sheet | Fresh Session ID | Answers Scored | Attestation |
|---|---|---:|---|
| `judge-D01.md` | `4a7d12a9-f4de-4409-8914-114a317d9442` | 23 | Opened ONLY `judge-D01.md`; saw no key or ID mapping |
| `judge-D02.md` | `95b17ea4-21c8-4817-8bfb-7f95554d3d6c` | 23 | Opened ONLY `judge-D02.md`; saw no key or ID mapping |
| `judge-D03.md` | `506ccb45-e3f3-4f1b-aa23-4d4e20a6b594` | 23 | Opened ONLY `judge-D03.md`; saw no key or ID mapping |
| `judge-D04.md` | `3f86eea1-5ce2-4e30-9815-a018ecd7cf0b` | 23 | Opened ONLY `judge-D04.md`; saw no key or ID mapping |
| `judge-D05.md` | `9f1839bd-353e-43e3-af3c-864cac8f6d20` | 23 | Opened ONLY `judge-D05.md`; saw no key or ID mapping |
| `judge-D06.md` | `18363975-5be9-4cab-9891-3cc0913645d6` | 23 | Opened ONLY `judge-D06.md`; saw no key or ID mapping |
