# Open University Learning Analytics (OULAD)

Real, anonymised data from The Open University (UK), 2013-2014: 22 runs of 7 modules, 32,593 student
registrations, 173,912 assessment results and 627,031 student-weeks of online activity (summed from 10.6 million
daily click rows). It is Grand Bend's paired demo: Grand Bend is an invented school district, this is a real university.

Credit: Kuzilek, J., Hlosta, M. and Zdrahal, Z. (2017). Open University Learning Analytics dataset.
*Scientific Data* 4, 170171. https://doi.org/10.1038/sdata.2017.171. CC BY 4.0, via the UCI Machine Learning
Repository (dataset 349). The download came from a team box agent (this container can't reach UCI); every raw
file's sha256 matches the published zip's members, except `studentvle-weekly`, which is the box agent's weekly sum
of `studentVle.csv` (method in MANIFEST.csv).

    python build.py      # raw/ -> tables/ + holds.csv (about 3 seconds)

| table | one row per |
|---|---|
| dim_module | module run (module, presentation, February or October start, length) |
| dim_assessment | assessment (TMA, CMA or exam; due day; weight) |
| fact_registration | student on a module run: demographics, deprivation band, final result, clicks, active weeks, average score, late hand-ins |
| fact_result | student result on an assessment: day submitted, days late, banked, score |
| fact_weekly_activity | student-week: clicks, days active |

Days count from each module's start, as in the source (negative = before it starts).

## Holds (real, found by the build)

- 1,679 student-weeks with clicks more than a week after the student unregistered (HOLD-AFTER-EXIT)
- 173 submitted results with no score, 45 registrations with no date (HOLD-MISSING)
- 93 students marked Withdrawn with no unregistration date, and 9 with an unregistration date but a Pass/Fail result (HOLD-CONFLICT)

One spelling fix, not a hold: the source writes one deprivation band as `10-20` without the `%`; we write `10-20%`.
