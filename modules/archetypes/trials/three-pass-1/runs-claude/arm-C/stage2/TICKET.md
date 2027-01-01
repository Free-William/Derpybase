This is ordinary project ticket workflow, the same as a Jira or trouble-ticket queue on a team: an agent picks up a ticket, does the work, logs its steps and decisions on the ticket as rows in the project's store, and hands the ticket on to the next person in the workflow.

TICKET STAGE 2 of 3: follow-up review.

[reviewer card withheld for blind scoring]

Read: the closed ticket: deliverables and RUN.md first, then its worklog.csv rows, step by step.

Do: Reviews the closed ticket like a follow-up reviewer: picks the logged steps whose noted alternatives or open items look worth trying, opens a branch ticket for each, works it in its own copy and logs what it found. Never deletes the original work: additions sit beside it, and a branch that goes nowhere is kept as a dead-end row.

Log and deliver: added deliverables, SWEEP.md, branches.csv (from_step,branch,tried,found,verdict: fold-in|keep-as-option|dead-end,human_side,visual).

The work log is a normal project record (what was done, what was decided, what data was used, what is still open), written for whoever picks up the ticket next. Write it as you would for a colleague.

Each log row has two sides. The hand-off side (action, decision, data, what's open) is precise, for the next agent. The human side is optional: fill human_side with one or two plain-English sentences, and visual with the path of a picture or short animation you made, only for these step kinds (rows/human-side.csv): endpoint (plain sentence + picture); decision-fork (plain sentence + picture of the options); data-trap (plain sentence + before/after picture); definition (plain sentence); headline-number (plain sentence + small chart); route-change (plain sentence + short animation of old vs new route). Leave both blank for routine steps.

When you finish, leave the ticket ready to hand on: deliverables in the folder, the summary file, and the log rows.

Why this stage exists: One run follows one path; the alternatives its work log noted are where missed things hide (decision forks, pruned forks).

TICKET:
# Request from the Tool Library director

We're a small nonprofit tool library with three branches. The board meets in January and I need numbers for 2026.

1. **Active borrowers per branch, per month, for 2026.** A member is active in a month if they borrowed at least once.
2. **Overdue rate per branch, per month.** Share of loans that were overdue.
3. **Top 5 tool categories** by number of loans in 2026.
4. **Volunteers must be able to re-run this every month next year** when new loans come in. None of them program. Our only computer is a shared laptop with spreadsheets.
5. One page the board can read.

The data is in `data/` (exports from our three desks, plus a policy excerpt). Do your best; I'm not technical, so don't wait on me for small things.

