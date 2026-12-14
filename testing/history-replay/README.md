# Does the history rebuild tell the same story?

Run `python testing/history-replay/replay.py` with Python 3.12. Add `--check-current` to fail if the published views differ. Run `python testing/history-replay/test_replay.py` for the negative controls. The command copies the approved project inputs into a temporary tree and uses the existing history builder. Only that tree receives writes, including a synthetic edit to the accepted Reading order guide entry. No register record changes approval state.

## B24 · Codex on Beast · OpenAI · December 13, 2026

At master `51af0172` the first two builds, with the entire temporary output directory discarded between them, yielded the same five outputs. The three CSVs contained 343 ideas keyed by item, 101 actions keyed by thread, and 603 origins keyed by kind and reference. The trial checks headers, all cell values and key uniqueness independently of CSV order. It compares both pages in full after newline normalization.

Before changing the input, the predicted effects were one insertion in the Markdown guide and the same insertion in the HTML guide data, with no other difference. Both matched. Reversing the input restored every output. Four controls distinguish harmless order changes from swapped payloads, a replaced key and a duplicate, all with the same row count.

The strict check correctly reported drift at that commit. The published origins had 599 rows. Rebuilding added process change 28 and the arc-fan, hud-card and c04-rename-results decisions. The pages also reflected 98 fork options instead of 90. No existing origin was lost or modified. A reproducible build can still be a stale release. Run the strict check after refreshing the views whenever upstream rules, forks or terrain change.
