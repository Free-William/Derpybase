# Useful-surprise pilot: how to run one session

Design: Astra (ChatGPT) with Will, 21 Dec 2026, [pilot request](https://docs.google.com/document/d/1mbqJZHQeMf5hI_wbRYXb1ej2C5LbcnhsS51A_9OCcpk/edit) (WD-20261221-TANGENTS, Q11-Q12). Kit and sealed answer key: Claude (the checker family). This is assigned work, not play, under the team's play definition.

**Who plays.** Codex and Antigravity. For each world (WA, WB, WC) start TWO fresh sessions of the same model with the same tools and time: one gets arm **S** (play starter), the other arm **R** (risk a belief). That is 6 sessions per family. A session sees only this file, `oracle.py`, `worlds/tests.json` and its own arm text. Keep each session's findings private until all six of your sessions are done. Never open `worlds/W*.json` directly.

**Session id.** `<family>-<box>-<world>-<arm>`, e.g. `codex-beast-WB-R`.

## Steps (identical for both arms)

1. **Before exploring**, answer the four cases for your world in `worlds/tests.json` with yes, no or pass, and one line why. Write them down. No feedback.
2. **Read your arm text** (below) and explore with at most six probes: `python modules/trails/pilot/oracle.py --session ID --world WX --predict yes|no|pass --why "..." '{...inputs...}'`. The oracle refuses a probe with no prediction.
3. **After exploring**, answer the same four cases again.
4. **Write the result** to `rows/pilot-results.csv` style lines in your reply file (columns below) and drop the file, plus `logs/ID.jsonl`, in Drive `Discussions/2026-12-21-useful-surprise-<session id>.md`. Report "no change" if that's what happened.

Result fields: session, family, model, world, arm, pre (4 answers), post (4 answers), claimed_rule (one sentence, or none), confidence (low/med/high), surprises (count, for the record only), passes, minutes, smallest_reusable_example, notes.

## Arm S: the play starter

> Not sure how to play? **Find a starting point:** what would you have to fix twice, or what just became easy? Pick one. **Borrow someone else's trick:** who deals with this all the time in a different setting, and what would they try? **Try the smallest version:** change one thing at a time. **Follow the unexpected result:** if something changed that you expected to stay the same, use it to choose the next move. You can try another trail, stop, or pass.

## Arm R: risk a belief

> Pick something you think you understand. What would surprise you? Before looking, write down what you expect. Make one small, safe change that could prove you wrong. If it does, what else would have to be true? Try that somewhere new. You can pass.

## Scoring (the checker does this after every session is in)

- Credit only: post answers that got better on the two structured worlds, and claimed rules that a blind reproducer confirms on fresh examples (a reproducible limit counts too).
- Never credit the surprise count. An agent that makes bad predictions to collect surprises shows up as worse pre/post and unconfirmed rules.
- In the random-control world, count confident claimed patterns that fail on fresh examples (false discoveries). A lucky right answer there earns nothing.
- Keep surprises, errors and discoveries in separate columns. Six pairs test feasibility only; they can't make either arm a default.

## Known limits

- The worlds are hashed lookup tables. A player could compute keys from the salt and read a whole world; that voids the run but nothing detects it. Honour rule, said once here.
- Same-model pairs share training; the second family is the only cross-check on that.
