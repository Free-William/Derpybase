# Case R5: review this change
Branch b35-sql-holds (3ce0312e..ba169a6e) makes Derpish hold invalid ledger, library, score and tank inputs and group by typed keys (so 1 and 1.0 are different keys), in Python and in emitted SQL. The diff is in change.patch; the whole tree is in the folder.
