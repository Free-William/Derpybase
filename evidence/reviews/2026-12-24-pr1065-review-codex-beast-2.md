
I also tried removing the typeof discriminator from GROUP BY and its matching join condition in the generated statement in memory. Both 1/1.0 orders and 0/-0.0 closed. Integer 1 versus text '1', A versus a, and integer 9007199254740993 versus real 9007199254740992.0 each stayed separate. This was a six-case experiment only. No branch changes.
