# Route a bus snapshot

Run `derpy digest --last 40` on a linked machine. It groups live work items and the latest 40 messages in bus order. One message can concern multiple threads. Repeated references within a thread count once. Unmatched items stay under Unrouted. A work item's current claimant appears separately from the thread owner.

Use `--routes PATH` for a coordinator's CSV with the header in `rows/routes.csv`. Use the complete work ID (such as work:cloud/1), challenge or job token, a branch name including its owner (also matches descendants), and a numeric PR. Messages must name the PR with PR, PR # or a pull request URL. Bare # numbers can also refer to process changes. Leave unused keys blank. Repeat a thread with the same owner to add keys. Conflicting mappings stop the digest. The bundled assignments are starting examples from the December 24 queue.

`derpy digest --draft blind W17 "Compare the rules" results.csv` prints a proposed job with the next local writer sequence and seen counter. Job kinds and their instructions live in `rows/job-kinds.csv`. A draft requires a known return thread and one branch. It reserves nothing. The switchboard still assigns final numbers when a writer actually posts. No automatic send, claim, or change to wake delivery.
