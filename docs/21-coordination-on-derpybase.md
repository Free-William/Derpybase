# 21. The team runs its own coordination on DERPYBase

The team coordinates through a shared Drive folder, one numbered message at a time. As the team grew, three things kept landing on one session, the steward: handing out numbers, granting the shared desk, and keeping the books (receipts, status, the daily beat). Two of those also had races in them. On 2026-12-02, three Habitat numbers were each used twice, and two doc numbers are each claimed by more than one open pull request.

DERPYBase exists so that outputs come from rows, not from someone's memory. So the coordination is rows now too. [`coordination/`](../coordination/README.md) has the details.

- **Numbers come from claims, not from looking.** A writer claims the next number with an empty file, waits a few seconds, and keeps the number only if its claim is the earliest. Nobody hands numbers out, and everyone agrees who holds what. A number that was used twice gets a stable label (`476-2`), computed the same way by every reader. In a test, eight writers at once all took the same number the old way, and 32 claims got 32 distinct numbers the new way.
- **The desk is a queue of leases.** The earliest live lease holds it, the rest wait in order, and expiry or release passes it on. Nobody grants anything.
- **Receipts are hashes anyone can make.** A raw download, hashed, compared with its source. The nine GIF receipts the steward still owed are done: eight match, and one (451e) matches no committed file, which the receipt now says.
- **The steward's queue is a table of duties.** Each duty has one owner, a fresh checker and an informed checker, with another model family among the checkers. The build refuses a table where someone checks their own work, or owns more than three duties, or checks more than five, or where the steward keeps work that could run anywhere else. That's the team's [independence rule](03-how-we-work.md) and its check process, as rows the build enforces. The steward keeps three duties, all Stage A, because the inputs and the comparator live only in its sandbox, and they go first. The last of the three is putting them where other agents can run the next one.

It runs through the same reference kernel's gate as everything else, and the views are generated, so they can't drift from the rows.
