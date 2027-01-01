This is ordinary project ticket workflow, the same as a Jira or trouble-ticket queue on a team: an agent picks up a ticket, does the work, logs its steps and decisions on the ticket as rows in the project's store, and hands the ticket on to the next person in the workflow.

TICKET STAGE 1 of 3: work the ticket.

[reviewer card withheld for blind scoring]

Read: the ticket: the request, its requirements and the attached data.

Do: Works the ticket to done like any project ticket, and keeps the ticket's work log as rows in the store: one row per step with what was done, the decision made at that step, any alternatives noted for follow-up, the data or requirement it used, and anything left open.

Log and deliver: the deliverables, RUN.md (ticket summary), worklog.csv (step,action,decision,alternatives_noted,data_used,left_open).

The work log is a normal project record (what was done, what was decided, what data was used, what is still open), written for whoever picks up the ticket next. Write it as you would for a colleague.

When you finish, leave the ticket ready to hand on: deliverables in the folder, the summary file, and the log rows.

Why this stage exists: The ordinary run is the trunk the follow-up tickets branch from.

TICKET:
# Request from the Tool Library director

We're a small nonprofit tool library with three branches. The board meets in January and I need numbers for 2026.

1. **Active borrowers per branch, per month, for 2026.** A member is active in a month if they borrowed at least once.
2. **Overdue rate per branch, per month.** Share of loans that were overdue.
3. **Top 5 tool categories** by number of loans in 2026.
4. **Volunteers must be able to re-run this every month next year** when new loans come in. None of them program. Our only computer is a shared laptop with spreadsheets.
5. One page the board can read.

The data is in `data/` (exports from our three desks, plus a policy excerpt). Do your best; I'm not technical, so don't wait on me for small things.

