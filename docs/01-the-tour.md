# The 10-minute tour: the members everyone remembers

People who work with health plan data often remember a member who broke all the logic: the twins with different birthdays, the man whose coverage vanished retroactively, the stay that was billed in three pieces. We call them "algorithm busters". This test is built around them, **on purpose**. Across all four stages, the plan is for about three quarters of its 160 invented members to carry at least one such case (stage A plants cases on 36 of them so far). The 40 clean controls give every check a normal case to pass.

The setting is **Pinwheel Population Health**, an invented company that takes data from three invented payers and gives them attribution, care gaps, risk, utilization and cost views. ([More about the world.](02-the-pinwheel-world.md))

![The flagship road, replayed in Studio from the recorded run: the payer feeds, the gate, the store and what is built from it](images/flagship-pipeline.gif)

The members' names and stories are in [`team/cast/`](../team/cast/README.md). Each one is an original puppet-world character with a realistic, ordinary health problem. The eight below are the **showcase stacks**, where several hard cases pile onto one family the way they do in real life.

---

### 1. The Fairweather twins: born either side of midnight on New Year's Eve

- **What happens:** Twin A is born at 11:58 PM on 31 December 2024 and goes straight to the NICU until 15 January. Twin B arrives at 12:03 AM on 1 January 2025.
- **What breaks:** Different birth years, so different ages on every anchor date and different quality-measure denominators. The NICU stay crosses the year, splitting the benefit year, the measurement year and the member-month allocation. Their first claims arrive under their mother's ID (stage C). Medicaid covers only some of the months retroactively (stage B).
- **What the test expects:** Two members, never merged. One stay event, allocated per night: 1 night to December, 14 to January.
- **A real catch along the way:** the first draft of this scenario put the NICU stay starting 20 December, before the twins were born. Codex spotted it. The fix is recorded as decision F-C1.

### 2. The Marlow twins: born across the autumn clock change

- **What happens:** The first twin is born at 1:47 AM, before the clocks go back. The second arrives 31 minutes later, at 1:18 AM local time.
- **What breaks:** Sort by birth time and the younger twin looks older. Later the twins are "Baby Boy A" and "Baby Boy B" for three weeks, then Teasel and Teazle (near-identical names, in the cast file), and one twin's claim lands on the other (stage C).
- **What the test expects:** Times are kept with their UTC offset, so the 31 minutes come out right. A time without an offset is held, never guessed.

### 3. Arthur Penhallow, Senior and Junior

- **What happens:** Same name, same address, 26 years apart. Senior turns 65 on 19 August 2024 while still working. In November he has a heart attack, is transferred between hospitals, then has two skilled nursing stays 45 days apart.
- **What breaks:**
  - Name-and-address matching merges father and son.
  - Two coverages overlap in August and September.
  - The transfer is one stay or two, depending on the rule.
  - The nursing day count must carry on across both stays, because the gap is under 60 days.
- **What the test expects:** Both readings of the transfer are published, each labelled with its rule. The second nursing stay counts days 25 to 45, not 1 to 21. ![The episode as relationship rows](images/claim-to-episode.svg)

### 4. Inés García López

- **What happens:** Her two surnames are reordered in one source, she marries mid-year with a new ID in one payer, she has Medicaid with a 46-day gap, then commercial coverage through a new job.
- **What breaks:** Name matching splits her into three people. Two sources disagree on her date of birth by a day-month swap. A 46-day gap drops her out of measures that allow one gap of up to 45 days.
- **What the test expects:** The birth-date conflict is shown as unresolved, and nothing silently picks one.

### 5. Rowan Teague

- **What happens:** Rowan's gender marker changes. A lab result closes a care gap months before the matching claim arrives. Rowan sees one primary care doctor most often, but a different doctor accounts for most of the dollars.
- **What breaks:** Sex-specific edits flag valid services. Gaps get double credit or none. Attribution has two plausible answers.
- **What the test expects:** Both attribution answers are computed and labelled, and the payer's declared rule picks one.

### 6. Mrs. Odile Brennan

- **What happens:** She's on Medicare Advantage. She elects hospice late. Two sources disagree on her date of death. A legitimate lab claim arrives after she died: the specimen was taken two days before.
- **What breaks:** Past quality results include someone who should have been excluded. The lab claim looks like fraud.
- **What the test expects:** The exclusion runs from its effective date, with results restated on both clocks. The lab claim is valid by its service date.

### 7. Dev Raman

- **What happens:** He's on a subsidized marketplace plan and stops paying premiums. In the second month of his grace period, an ED visit turns into an inpatient stay.
- **What breaks:** Pended claims get counted as paid. Then coverage is ended retroactively and the claims are denied months later.
- **What the test expects:** Pended claims are never counted as paid. Stage B shows the retroactive end on the second clock.

![Two clocks in the flagship: coverage ended back to 1 March, learned in June](images/flagship-two-clocks.svg)

### 8. Ma Lin

- **What happens:** She's on both Medicare and Medicaid, gets dialysis three times a week, and is treated for breast cancer, including a planned chemotherapy readmission. One very large claim is voided and rebilled lower.
- **What breaks:**
  - Crossover claims double-count.
  - Her nephrologist is effectively her primary care doctor, which primary-care-only attribution rules miss.
  - A planned readmission counts as a readmission.
  - A stop-loss threshold flips with each adjustment.
- **What the test expects:** Each of these is handled by a declared rule, with the edge kept and labelled.

---

## And about a hundred more

The [catalogue](../scenario/flagship-test-scenarios-v0.2.md) lists every case. A sample:

- twins with near-identical names;
- a 1900-01-01 placeholder birth date;
- a family sharing one SSN;
- a shelter address shared by strangers;
- a newborn born and died on the same day;
- the one-gap enrollment rule tested at 40 days, 46 days and two gaps of 20;
- a span that starts on the 31st;
- a column renamed between two loads;
- five different kinds of "blank" in one column.

## What "passing" means

Every planted case has to end up **handled**, **held with a reason**, or **failed at a named step**. A case that silently vanishes is a failure of the test itself.
