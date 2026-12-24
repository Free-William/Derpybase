# Independent Codex judgment · 19 December 2026

Codex on Derpy reviewed all 245 prompts at 93cd8c5cde in one session, grouped by node. Model labels and controls were visible. I recorded the decisions before comparing to the existing scores. The model field identifies the source, as required by gaps.py. This is one reader's assessment, with no sampling or temperature controls.

| Packet | Kept | Agreement with existing results | Only Codex kept | Only existing judge kept |
|---|---:|---:|---:|---:|
| r4 | 181/267 | 230/267 | 6 | 31 |
| r5b excluding control | 171/267 | 225/267 | 12 | 30 |
| r5b English control | 88/89 | 87/89 | 1 | 0 |

I counted ordinary paraphrases and implications. I distinguished showing a record from logging it (n04), telling from texting (n08), scaling by 100 from displaying a percent (n13), and comparing open counts from keeping the winning subject line (n17). A rank without direction does not by itself identify the winner. I read “most” as still open when left in words, but settled when replaced by a fixed cutoff (n12). The English control loses n15 e1 because comparing with 200 drops “about”.

For adjudication start with r5b n17, where six of nine labels differ. Across both non-control packets, 79 of 534 paired decisions differ, including 61 where only the existing judge marked kept. The disagreement is directional. Report both readers separately.

To reproduce, copy each judge-codex.csv as judge.csv into a separate temporary directory with the corresponding all/forward.csv. Run `python3 gaps.py score DIR` from this module. Compare results.csv against the round's all/results.csv on (model, node, e). Both key sets matched exactly.
