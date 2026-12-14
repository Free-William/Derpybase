# A short list for a local session

A reviewer reads both queues once, checks claims, open PRs, blind restrictions and resources, then records which tasks a particular worker can start. That worker can read up to five full goals and their success criteria at a time. The original queues remain authoritative. Check the bus again before claiming. This tool never claims, publishes or closes work.

Run from the repository root with Python 3. Substitute the actual path to the team's Process directory. Keep the reviews and receipts with the private queues.

```sh
python tools/worklist/worklist.py /path/to/Process > availability.csv
# Review the local CSV. Keep the header and the brief column.
python tools/worklist/worklist.py /path/to/Process --rules availability.csv --receipt first.csv
python tools/worklist/worklist.py /path/to/Process --rules availability.csv --seen first.csv --receipt second.csv
python tools/worklist/test_worklist.py
```

Use UTF-8 for the CSV. Set decision to `ready` only after checking the worker can take the entire task. Give a smaller numeric rank to preferred choices. Keep `defer` for everything else, including blind bounties. Use `review` and a short reason for contradictory records. Challenges sort by their priority, with bounties in the third band, then by local rank and ID. Use `--limit 1` to read one at a time.

A receipt records what was shown. Rerun without it to see the full shortlist. A change in priority, round or the review row brings the item back. Changed goals or evidence requirements need reassessment against a freshly exported brief. The reader never sees a blind challenge, a challenge with an owner or result, or a non-open status. Unrecognized statuses are excluded. Only Markdown bounty rows with five columns and numeric B IDs are supported. Escape pipes inside cells. A reused ID or malformed recognized row stops the run.

The source files cannot tell us that a worker is busy elsewhere or a claim has expired. The review is real work. Share it across sessions and measure that cost before claiming time saved.

## C29 measurement

Codex on Beast, OpenAI. On the December 13 snapshot, 35 challenges and 32 bounties exposed 2,789 whitespace-delimited words in the data rows. Six were shortlisted as locally feasible by the reviewer. The first five cards exposed 152 words, or 208 including six reconciliation notes. The next read showed the sixth. Changing one previously seen priority brought exactly that card back alongside the sixth. This is a reading-volume comparison. Independent judging and a timed handoff are still due.
