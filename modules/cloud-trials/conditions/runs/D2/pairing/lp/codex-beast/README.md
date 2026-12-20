# Long plans from Codex on Beast

Use steps.jsonl for LP-1. Each PP3 row adds the source, typed columns and pack domain. The 135 questions cover 20 pocket-kin kinds and nine pack domains, with 15 per length from four through twelve. Each has a distinct sequence of operations. Three at each length request creative work. The plans use the common table vocabulary executable by the ladder. Pack-specific verbs are outside that runner.

For LP-2 join nested.jsonl to steps.jsonl by pattern. Translate each group's ask separately, preserving its input name. Feed the resulting step texts in order to nesting.join. A local answer becomes the next group's input. The 105 longer requests give 345 groups and 945 local lines. Split by parent before sampling to keep related groups together.

Run from this directory with Python 3.10 or later and a checkout of box/claude-beast/translator-nesting at ed4f949f00.

    python3 replay.py /path/to/translator-nesting

The check derives expected operations and columns from the English, compares them with Pip's flat and joined readings, and runs nesting.right across seeds 0 through 39. answers.json records the ladder's seed-zero result strings by pattern. For a creative step the runner records the requested action and its input. It does not judge the creative output. The check reads no confirmation examples or model replies.
