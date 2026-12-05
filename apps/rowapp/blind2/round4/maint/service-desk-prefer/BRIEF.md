You are the developer who has just inherited this app. It went live 90 days ago and has users and data. Business users have sent the change tickets in /home/user/maint/service-desk-prefer/TICKETS.md, in the order they arrived. Work through them, T1 to T13, in order, in /home/user/maint/service-desk-prefer/app (a git repository).

For each ticket:
- Implement it so its acceptance criteria hold in the running app. Keep existing records and behaviour working unless the ticket changes them. Don't rewrite the app from scratch.
- Add or update tests for the ticket. All tests must pass before you commit. Don't delete or weaken an existing test unless the ticket changes that behaviour, and if you do, say so in the log.
- Commit with git, one commit per ticket, with a message starting "T<n>:".
- Append to /home/user/maint/service-desk-prefer/LOG.md: the ticket, its status (done, partial or declined), start and end times from `date -u`, and one or two lines on what you changed and anything you couldn't do.

Budget: about 6 to 8 minutes per ticket, 90 minutes in all. If a ticket can't be done well in that time, do what you can, mark it partial, and move on. Playwright works from any folder (`require('playwright')`, `chromium.launch()` with no options; do not install it). Work only inside /home/user/maint/service-desk-prefer. Don't read anything else on this machine and don't use the network.

When you finish, reply with a table: ticket, status, minutes.
