Fresh Claude Haiku subagents, no tools, 2026-12-16 ~03:54Z. Baseline for the local-model run.

rows / claude-haiku:
1. RETELL
- Vocabulary (dic-vocab): The three planners' word lists became one shared phrase-to-concept table covering the hybrid, Flows and Studio planners. Extraction went to the plain-English language thread, because changing the three planners directly would need their browser test suites, which need a box. The table found 318 phrases, 46 in two or more lists, and 3 conflicts (plans: payer vs plan; clinic: practice vs provider). Keeping three separate lists was ruled out because each planner drifts on its own.
- Colliding words (tongue-collisions): Chosen is "scope-then-ask." Each planner keeps its own words as its scope. Where scopes meet, the system asks a "did you mean?" question using a real case, and the answer is kept as that person's dialect. This found 13 colliding phrases in the shared vocabulary and none inside any one planner.
- Kept for later: Merging into one vocabulary was tried and saved, not adopted. Merging turns 3 known collisions into 13 once same-meaning names are joined. It is to be revisited when refine proposals show everyone reads a word the same way.
- Ruled out: "First-wins" (silently picking one meaning per word), because it changes who or what gets counted without anyone being told.
2. NEW FACT
The revisit condition is now met for "plans," so that word should join one shared vocabulary entry. First check that the respondents came from both the payer and plan scopes. If they did not, the agreement may come from the sample rather than the word. Keep the other collisions scoped and asked, and hold off on a global merge until the same test holds for them.

tree / claude-haiku:
1. Retell
- Chosen: Do not keep three separate word lists, and do not change the three planners. Build one shared vocabulary of 318 phrases (46 shared, 3 conflicts such as "plans" meaning payer or plan) and hand it to the language work.
- Chosen: Each planner keeps its own words as a scope. Where scopes meet on a conflicting word, ask a "did you mean?" question using a real case and keep the answer.
- Saved for later: Merging everything into one vocabulary. A trial turned 3 known collisions into 13. Revisit once everyone reads a word the same way. That word then joins the shared vocabulary.
- Ruled out: Choosing one meaning per word and applying it silently. It changes who gets counted, and nobody is told.
2. New fact
The revisit condition is now met for "plans," so it should join the shared vocabulary with the agreed meaning and stop triggering "did you mean?" questions. The other conflicts should stay as scopes, since the condition was checked for only this word. Before changing it, confirm that the planners who use "plans" read it the same way. The people answering the questions may not be the planners' own users. Also tell the planners about the change, so counts shift openly and not silently.

packet-tree / claude-haiku:
1. Retell: The team chose not to merge the three planners' word lists into one vocabulary yet. Each planner keeps its own words as a scope. Where scopes meet on a word, the system asks a "did you mean?" question using a real case and remembers the answer. A single shared vocabulary (318 phrases, 46 shared, 3 conflicts such as "plans") was kept for later. A trial merge turned 3 known collisions into 13, so the merge waits until everyone reads a word the same way. Silently picking one meaning per word was ruled out because it changes who gets counted without telling anyone.
2. New fact: This meets the revisit condition for "plans," so it can join the shared vocabulary with one agreed meaning. Before merging, confirm the shared reading matches what the data means (payer or plan), since agreement alone could mean everyone is wrong the same way. Record the decision, and tell the people whose counts will change. Do not merge the other two conflicting words on the strength of this one. They still need their own check.
