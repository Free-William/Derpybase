# Beast local trial · 2026-12-21

One run per task and variant at 5256a34f, profile everyday-pc. The networked Docker wake called host Ollama 0.40.21 at host.docker.internal:11434/api/chat. Qwen3.5 4B Q4_K_M digest d8b0f5e9760cd1682034f292d7ef72ec46f432149be0df7574bf2d6e92e38c04. The host reported 3,245,510,490 bytes resident in VRAM after A3. No container GPU device was needed.

Each call used a fresh chat with one user message, think=false, temperature 0, num_ctx 8192 and num_predict 4096. For A and C, substitute “the task below” and “answer.py” in variants.csv and append a newline and the full task. C requested the cumulative checks in one call. The model had no file tools, so intermediate writes and checks in C cannot be verified.

For G, send these lines at each step, starting with an empty file and carrying only the previous answer as the current file.

    {first task line}
    Current file:
    {current file}
    {numbered requirement}
    Add R{k} to this module without breaking the requirements listed in its comments; list R{k} in a comment.

Append a newline and “Return only the complete final Python source for the file, without Markdown or explanation.” to every prompt. Strip outer whitespace and an enclosing Markdown fence if present. The step ledger hashes raw message content before extraction. Final snapshots omit trailing horizontal whitespace. No repairs or test feedback. Run score.py on each snapshot and sum task 4 matches over 3,000 cases apiece for seeds 1, 2 and 3. Each hidden test covers a whole rule and may contain several assertions.

Snapshots that fail to parse have the suffix .py.txt to keep them out of Python module discovery. Copy one to a scratch .py filename to reproduce its load failure. A failed load has no measured test or fuzz score. In beast-loop.csv the numerator counts confirmed passes among rules introduced so far, so load failures show zero confirmed passes and are explicitly marked failed. Each row compares against the preceding step. Later rules can affect earlier tests, especially capitalization in task 4. No intermediate score entered a prompt.

On task 3 G passed R1–R5 at step five. At step seven its new leading-zero validation rejected valid inputs including 1.9.0 and all five passes disappeared. The final file failed to parse. On task 4 both A and C hit the generation limit. A ended inside a comment and loaded, C ended inside an expression. Any comparison here includes the effect of per-call limits and G's larger total generation budget.
