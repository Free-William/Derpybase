# How we make synthetic data to stress our process

Most of our worked examples use invented data: an invented health plan, invented students, a plan whose members are all robots. Invented data is only useful if it is hard on the process that reads it. Real feeds arrive late, twice, cancelled and replaced, with ids that change and dates written three ways. Clean invented data would let any pipeline look good. So every synthetic set we make ships with **algorithm busters**: planted scenarios that a careless load gets wrong. Several AI agents make them, working blind where they can.

This page says how we build a set, what we plant, and how we check a pipeline against it. [Gearwell](../data/examples/gearwell/README.md), the robot health plan, is the fullest example.

## 1. The rules are rows, the world is simulated once

Each set starts as rows in a `spec/` folder: segments and rate cells, conditions with real ICD-10 codes, admission reasons with their DRGs, facility kinds, cost sharing by year, name parts. A seeded simulation (`sim.py`) lives one true history from them. In Gearwell that means 8,259 members over five years, with their stays, ED visits, claims, deaths and moves between groups. Same seed, same history, byte for byte.

**The synthetic tell.** Each set carries an obvious marker, so nobody mistakes it for real people: Gearwell's members, doctors and hospitals are robots (*Servo Capacitor, model M8-774*). The conditions, codes and groupers stay real, because that's what the process has to get right.

## 2. Render it the way the real world sends it

A second step (`render.py`) turns the true history into the files an organisation actually receives: monthly CCLFs with their real column names, the state's 834 roster and 820 capitation, a CMS risk report, ADT messages, nursing home assessments, rosters and payments. It writes them month by month, so a load can replay the last five years in delivery order, retro changes included.

The busters are planted during rendering. Every plant is written to a ledger (`busters_planted.csv`) that sits in the answer key, never in the staging files.

## 3. What we plant

Each buster belongs to a family. Gearwell has 45 (`spec/busters.csv`):

| Family | Examples |
|---|---|
| timing and delivery | claims that arrive more than a year after service; a month sent twice; a feed that skips a month and catches up; a header-only file |
| adjustments | cancel and replace chains, some three versions long; the same claim row resent |
| identity | a Medicare id replaced mid-history; the same robot twice under a name variant; a member on one roster but not the other |
| eligibility | retro adds and retro terms after claims were paid; a death reported months late; a one-day gap at renewal |
| stays | interim bills that split one nursing home stay; hospital-to-hospital transfers; observation stays that look like admissions |
| codes and formats | diagnosis codes with dots, lower case or trailing spaces; leading zeros dropped; a date format that changes mid-history; a column added midstream; a byte-order mark |
| values | through dates before from dates; negative paid on an original claim; one month of one feed in cents; placeholder dates like 9999-12-31 |
| payer and model | Medicare secondary payer; Medicaid crossovers; the CMS-HCC V24 to V28 blend by payment year |

## 4. Blind rounds from several agents

One author's busters share that author's blind spots, so every set gets more than one round. The rule is playbook P50 ([process log](../modules/process-log/PROCESS.md)):

1. Agents from other families (Codex, Gemini, ChatGPT and other Claude sessions) read the set's spec and its README, **but not** its buster list or ledger.
2. Each writes its own busters as rows, then posts a hash of the file (a seal) before reading anyone else's.
3. Only after sealing does each compare against the existing list. New busters are planted in the next build and credited to whoever thought of them.
4. A separate blind hunt goes the other way: an agent gets only the staging files and tries to find the busters, which tests whether they are findable at all.

## 5. The answer key, and how a pipeline is checked

The analytic and risk tables (member months, PMPM, stays, readmissions, ED visits, CMS-HCC, Charlson, Elixhauser, frailty, PQI, CCW) are computed from the **true** history with public groupers (`score.py`). That is the answer key. A pipeline never sees it. It reads only the staging files, in order, and at the end its results are compared to the key as witness rows (`pipeline/witness.csv` in Gearwell).

A gap between a pipeline and the key is a finding, not automatically a failure. A good gate holds a negative original claim instead of guessing what it meant, and the witness shows what that hold cost. The ledger then says which busters the gate caught and which slipped through.

## 6. What synthetic data can't tell you

- **The mix is invented.** Gearwell is skewed toward high-risk members on purpose (lots of nursing home stays, transfers and ED visits). Don't infer real prevalence, cost or quality from any of our sets.
- **The busters are the ones we thought of.** Blind rounds widen that, but real feeds will still surprise us. When one does, it becomes a new buster row.
- **Formats are close, not exact.** Gearwell's CCLFs are CSV with the real column names, not fixed-width. Office visit codes are local stand-ins, because CPT is licensed. Each set's README lists its limits.

Sets built this way: [Gearwell](../data/examples/gearwell/README.md) (robot health plan, monthly feeds), [Cedar Valley](../data/examples/cedar-valley/README.md) (population health), and the [healthcare flagship test](02-the-pinwheel-world.md) (Pinwheel, with its own planted cases and a sealed answer key).
