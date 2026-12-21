# Rates, sums in piles, and PMPM (2026-12-17)

Will asked why Derpish couldn't say money per member per month: "that's just math, time and context". He was right.
The missing pieces were universal, so they went into core Derpish, and the industry word stayed in a pack:

- **Core words** (`rows/words.csv`): *divided by*, *add up each* (the amount in each pile, added up) and *divide each*
  (each pile of one side divided by the same pile of the other).
- **Core programs** at the new scope `tables` (and `tables/months written`), for any table: *in the range*,
  *slice of*, *month of row*, *count by slice*, *count by month*, *amount by month*, *amount by slice*,
  *amount per row by month* and *amount per row by slice*. At `calendar`: *within days* (the second day of a pair
  comes no more than N days after the first, both counted).
- **Packs reuse core operations.** The BI pack originally mapped Tableau's and Power BI's words
  (dimension, measure, filter, calculated field) onto the core. It later added standings and rate examples using those shared operations. The healthcare pack says *PMPM* as a term at
  `healthcare/gearwell/member months` plus six settings (month field, amount field, slice field, range). The
  population health pack's *came back within 30 days* is one step: core *within days* with 31 days allowed.

## What it gives on Gearwell

PMPM by month for January to November 2026 runs $3,204.87 to $3,742.97, and $1,194.10 (blind) to $9,005.97
(nursing facility) by segment. It matches plain Python to the cent for every month and segment.

## Wrinkles

1. **Dividing by zero is held, never guessed.** *divided by* gives `held: divided by zero`; *divide each* holds a
   pile with zero, and a pile the other side doesn't have (`held: no 2026-03 to divide by`). This matches the
   kernel's BI round trip, where a missing denominator is blank (DAX `DIVIDE`, Tableau's `x/0` is null) and money
   sums stay exact (here, whole cents) while the ratio is a decimal. Compiled SQL can't hold, so there it is NULL.
2. **Which member months count.** From the state's roster, as known in the December 2026 file, the core
   *member months* gives 55,028 member months for 2026 counting any covered day, and 54,840 counting only months
   whose 15th is covered. The answer key has 54,967. Total PMPM is $3,488.35, $3,500.31 and $3,492.23. The gaps
   are deaths not yet reported, the name-variant twins, retro adds and terms, and returning members whose older
   spans the newest file no longer lists.
3. **The roster writes a death day but leaves the span open.** Reading only the end field kept 266 dead robots
   covered in November. The healthcare pack's *last covered day* for the roster now ends cover at the earlier of
   the end and the death day.
4. **Which money, which month.** The amount is paid by month of service, Medicare A and B plus Medicaid; Part D is
   shown but left out (the drug plan pays it). Paid month or load month would give other numbers: that is a
   setting (the amount and month fields), not new logic.
5. **Rates are in cents.** Amounts are read as whole cents so sums are exact; the rate is cents per row.
6. **No SQL for piles yet.** The compiler (PR 407) writes all of these as Python, but the group words still wait
   on SQL with GROUP BY.

## Universal ideas still sitting in industry scopes

- *line days and money*, *stay money by month*, *stay money to first month* and *stay money to last month* (at
  `healthcare`) spread an amount over the months a span covers. That is universal: rent, subscriptions, accruals.
- *member months*, *covered days of*, *first covered day* and *last covered day* (at `healthcare`) count the
  months covered by spans. Also universal: subscriptions, rentals, enrolment of any kind.

They should move to `calendar` or `tables`, with `healthcare` keeping its words and settings. They belong to the
Derpish thread, so they are flagged here rather than moved.
