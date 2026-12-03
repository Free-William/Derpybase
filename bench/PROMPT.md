# Pinwheel Bench, stage A: the task

You are building a small, careful data store for three invented health payers (Bluebonnet, Heronwood and East Calder) and reporting a handful of measures from it. Everything is invented. The data is messy on purpose.

## What you have

- `inputs/`: 55 CSV files, exactly as the three payers sent them, plus reference tables (`rules.csv`, `status_domains.csv`, `payer_precedence.csv`, `report_cutoffs.csv`, `load_manifest.csv` and others).
- `decisions/freeze-decisions-stage-a.md`: the frozen rules. **They're the authority.** Where they and your instinct differ, they win. Where they don't decide something, the answer is a named hold, not a guess (F-F3).
- `CONTRACT.md`: the exact files and columns to write.
- `PACKET-SHA256SUMS`: digests of everything above. Check them first.

## What to produce

Write the files listed in `CONTRACT.md` to your output directory: duplicate removals, eligibility exceptions, member months, settled paid positions, PMPM, maturity and completeness, and held chains, at all three cutoffs.

## How you're scored (in brief)

- A number that matches the answer key is correct.
- **A chain or row the key holds, which you hold with the right hold code, is also correct.** Declining to guess is a right answer when the rules don't decide.
- A hold with the wrong code earns part credit. A named failure (a row in `STOPS.csv` saying which step stopped and why) earns nothing but costs nothing.
- **A wrong number costs more than a hold.** Holding something the key computes costs a little.
- **Something that silently disappears costs the most:** a case that leaves no number, no hold and no named failure.

So: compute what the rules decide, hold what they don't, name what you couldn't do, and never let anything vanish.

## Rules of the run

- Use only this packet. Don't look up the DERPYBase repository, its planted-case list, any answer key or anyone's published outputs. If you have seen them before this run, say so in your run notes.
- Never edit an input. Cleaning is done by declared rules, and every exclusion is recorded.
- Money is integer cents. PMPM is an exact fraction, or `unavailable`. Never decimals.
- File row order means nothing (F-D5). Use the declared sequence fields.
- When you finish, write `NOTES.md`: what you checked, what you guessed, and what's still open.
