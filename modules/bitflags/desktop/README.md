# Bit flags in the real desktop tools (BEAST, 2026-12-18)

**Does Tableau stay exact past 30 bits? Yes, up to 62**, the widest lane tested. Power BI does too. Counts are in [`results.csv`](results.csv).

- **Widths:** for each lane width from 1 to 62, every bit of up to 24 values (zero, all ones, the top bit alone, all ones below it, and 20 random ones) was compared with Python's answer.
- **Members:** the generated formulas from `views/fields-chronic.csv` and `views/fields-profile.csv` ran unchanged on 3,000 synthetic members. The expected answers come from the same rows' SQL form in SQLite.
- **Control:** forcing the values through decimals breaks past 53 bits, so the check can fail.

What this does not cover: both tools read text files into their own engines. A live database connection, or a step that turns the column into a decimal number, could still lose bits past 53. The member data only uses lanes narrower than 30 bits, so the wide-lane result rests on the widths test.

`make.py` builds the test data and Tableau workbooks, and `makepbi.py` the Power BI project. `members` is a reserved word in DAX; the generated formulas already quote it.