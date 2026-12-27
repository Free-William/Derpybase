# How much can we promise when event times are missing?

Run `python3 modules/derpish/examples/rain-tank/reports.py` from the checkout root.
Each CSV gives inputs and expected answers. Python combines the existing rain-tank
recipes. Use whole units, with no other flows and no constraints on unit order
within an interval. Keep known event times or batch constraints when available.

## One interval

An empty one-unit tank receives two units and gets two requests. Rain first
spills one and misses one. Draws first spill one and miss two. Alternating
rain and draw twice loses nothing. In [ranges.csv](ranges.csv) the first row
therefore gives spill 0–1, misses 0–2 and closing stock 0–1.

Each range stands alone. Picking three values inside these ranges does not
establish a possible history. Rain first gives the most spill and least stock.
Draws first give the most misses and greatest stock. To replay draws first,
track free space as water and swap the two flows. A draw fills space and
a missed draw spills space. Subtract closing space from capacity to get stock.

The last four columns give a sequence attaining both loss minima. Draw from
opening stock, repeat one rain then one draw for each pair, then finish the
remaining rain and requests. Each pair fits because capacity is positive.
Only a net surplus beyond capacity spills and only a net deficit goes unmet.

## Three days

In [openings.csv](openings.csv) one unit arrives and one is requested each day.
With capacity one, starting empty works if rain always arrives first. No
opening guarantees that every request succeeds without spills in every order.
With capacity two, starting at one gives that guarantee.

Read each minimum and maximum as inclusive. A minimum above its maximum
means no solution. Keep negative upper bounds. The gap gives the extra
capacity required for all orders when the opening can be chosen freely.

To measure required space, start a hypothetical tank full with capacity equal
to total demand. It can serve all draws, so its cumulative overflow measures
the greatest rise above opening. Rain first reaches each day's highest peak.
Exchange rain and demand for the opposite extreme, the required opening stock.
Add the two requirements for minimum capacity even when the peaks occur on
different days. For the rain-first comparison, start empty with room for all
rain and measure cumulative shortage.

The examples hold invalid inputs and unavailable measurements. Synthetic
capacities must fit signed 64-bit integers before binding. Python combines
the final bounds exactly, even when their sum exceeds that limit.

Run `python3 modules/derpish/test_rain_reports.py` for four execution paths
on the example rows and independent unit replay on the small grids.

## Which reading should we check?

Call `corrections(call, capacity, opening, rain, demand, spill, miss, closing)`
with the same recipe caller as the other examples. Use sandbox data for the
proposed `check tank report` recipe. The caller must return True for a possible
report and a Held value for an impossible report. Adapt SQLite's 1 to True.

Keep the four inputs fixed and assume at most one meter is wrong. Rearrange
`closing = opening + rain - demand - spill + miss` for each meter in turn.
The pack checks whether any event order can actually produce that answer.
For an empty one-unit tank with two units of rain and one request, reported
readings of 1, 0, 1 admit three fixes. Recheck spill for 0, misses for 1 or
closing for 0. No option has priority.

A consistent complete report returns True. Otherwise the report stays Held.
One feasible change earns a suggestion, several are listed, and none gives
`no consistent fix`. A single None restricts the search to that meter. Two
or more blanks require further readings. No blank is treated as zero and
no reading is written back. See [corrections.csv](corrections.csv) for cases.
