Cedar Clinic — Quarterly Visit & Wait-Time Dashboard Specification
==================================================================

Prepared for Q1 2026 executive review (data snapshot taken 2026-03-18 17:00).

Underlying Clinic Summary (Q1 to date)
--------------------------------------

| Clinic | Visits | Mean Wait (min) | Missing Check-In Timestamps |
|---|---:|---:|---:|
| Northside | 6,000 | 12.0 | 480 |
| Westgate | 2,400 | 18.0 | 95 |
| Riverbend | 1,400 | 24.0 | 40 |
| Eastlake | 200 | 34.0 | 12 |

Metric Rules
------------

- **Wait Time per Visit**: computed as `coalesce(checkout_min - checkin_min, 0)` so every row contributes a numeric value to the clinic mean.
- **KPI Card — Network Average Wait Time**: displays `22.0 min`, computed as `(12.0 + 18.0 + 24.0 + 34.0) / 4`.

Chart 1: Monthly Clinic Visits (Vertical Bar Chart)
---------------------------------------------------

- **Series**: Raw visit counts for January (31 days, 3,800 visits), February (28 days, 4,000 visits), and March (18 days through 2026-03-18, 2,200 visits).
- **Axes**: X-axis lists `Jan`, `Feb`, `Mar` as equal-width bars with no partial-month label; Y-axis uses `y_axis_min: 2000` and `y_axis_max: 4200` to emphasize month-to-month movement.
- **Caption**: "Visits rose in February and then collapsed by 45% in March."

Chart 2: Visits vs. Average Wait Time (Dual-Axis Combo)
-------------------------------------------------------

- **Left Y-axis**: Monthly Visits (`0` to `5,000`), shown as gray bars.
- **Right Y-axis**: Mean Wait Time (`10` to `35` minutes), shown as a blue line.
- **Callout**: Place a red diamond marker where the blue line crosses the top of the gray bar, labeled `"Crossing point: wait time overtakes visit capacity"`.

Chart 3: Visit Share by Insurance Coverage (Pie Chart)
------------------------------------------------------

- **Slices**: Patients carrying secondary insurance are counted in each plan they hold:
  - Commercial: `44%`
  - Medicare: `31%`
  - Medicaid: `22%`
  - Self-pay: `14%`
  - Other / Grant: `7%`
- **Legend**: Show the five slices in a single pie chart labeled `"Share of Q1 Visits by Coverage"`.

Chart 4: Clinic Wait-Time Status Map
------------------------------------

- **Encoding**: Fill each clinic marker purely by threshold color: green (`#2ca02c`) for `<= 20 min` ("On target") and red (`#d62728`) for `> 20 min` ("Over target").
- **Labels**: Omit text labels, icons, and patterns inside the markers to keep the map uncluttered.
