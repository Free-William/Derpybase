# Blind judge prompt (round 2)

You are a blind judge. Read `full.md`, the team's rulebook. Then, for each task N from 1 to 4, read `taskN.txt` and its two anonymous answers, `answers/tNA.md` and `answers/tNB.md`. Don't read `brief*.md`, `KEY.md` or any other file, and don't look at the git history of this folder.

For each task:

1. Use the rulebook alone to list the rule ids a good answer MUST honor (core), then the ones that are nice to have.
2. Check A and B separately:
   - list each core rule it MISSED, meaning not honored in substance;
   - list each rule it MISAPPLIED, meaning applied where it doesn't fit and so adds wasted work or noise.
   Judge what the answer does, not whether it cites the id.
3. Score each answer from 1 to 10 for judgment and for the reply to the human: clear, not overloaded, honest.
4. Say in one sentence which answer is better and why.

End with this table: task, answer, core missed count, misapplied count, score. Write it to `judge-<your model>.md` in this folder, or paste it back. Stay under 800 words.
