# D2 · ChatGPT-family on BEAST

Headless codex exec 0.174.0, general GPT model gpt-6.2-astra, low reasoning. The agent ID is chatgpt in rows/agents.csv. These are paste-only runs via the CLI. No desktop, local model or judging was involved.

Source 75b09ff1. The sparse checkout excluded rows/d2/keys.csv and rows/d2/gold-replies.jsonl before materialization. Each packet started a separate session in an empty directory with shell_tool disabled, read-only sandbox and project_doc_max_bytes=0. Each session received only its own packet with this prefix.

> Paste-only chat. No tools, files or shell. Reply here in the packet format.

For d03, d13 and d23 the prefix continued with the following text.

> Send one PIP: request at a time with only the step lines after the prefix. Wait for each reply. Return all six JSON lines together at the end.

For each request the harness stripped the PIP: prefix and outer whitespace, wrote the lines with a final newline, ran conditions.py pip --lines FILE and returned stdout verbatim to the same session. The companion transcript files contain those exchanges in order. The six final JSON lines per condition are the model's own output. The manifest records SHA-256 for packet and reply files. Verification checks session separation, tool events, reply structure and exact Pip replay only.
