# Case R2: review this change
Commit 9aa9fdb3 makes Derpish round Fractions and Decimals exactly from one policy row (modules/derpish/rows/rounding.csv), in both the interpreter and the emitted Python. Invalid inputs must come back as Held values, never as numbers. The diff is in change.patch; the whole tree is in the folder.
