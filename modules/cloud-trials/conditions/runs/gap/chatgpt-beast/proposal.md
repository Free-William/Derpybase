### 1. Validity-first consensus replay

**Predicted keyed score .67. Budget 2 CPU-box hours.** For each of the 12 tasks, independently replay each D1-free and D2-p1 condition at c00, c02, c04 and c06. Use the six stored replies in this fixed tie order: qwen3.5-4b, command-r7b, gemma4-e2b, hermes3-8b, llama3.2-3b, phi4-mini.

Keep valid replies if any exist. Otherwise keep all six. For comparison only, casefold each reply and tokenize with Python `re.findall(r"\w+|[^\w\s]", text)`. Represent each reply as a set of adjacent token pairs, using singleton tuples for one-token replies. Score each candidate by its mean Jaccard similarity to the other retained candidates. Define empty/empty similarity as 1 and a sole candidate’s score as 1. Return the highest scorer’s **original whole reply**, resolving ties by the fixed order.

**Falsifier:** Freeze selections before scoring. A later keyed macro-average across tasks of .57 or lower falsifies the predicted gain.

### 2. Cross-condition validity fallback

**Predicted keyed score .61. Budget 0.5 CPU-box hours.** For each task and target condition, rank models by their count of valid replies in that task’s other conditions. Break ties by the order above. Return the first ranked model’s valid whole reply in the target condition. If none is valid, return the top-ranked model’s reply.

**Falsifier:** On the same frozen evaluation, a keyed macro-average of .57 or lower falsifies the predicted gain.