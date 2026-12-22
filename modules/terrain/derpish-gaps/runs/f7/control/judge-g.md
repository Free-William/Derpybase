For each block: a reader saw only a rewritten version of the original request and restated it. For each point of the original, answer kept if the restatement carries that point (same meaning, any wording) or lost if it doesn't.

### r | f7ld01
Original: Filter our Q3 call-out logs for any utility lines with a confirmed burial depth under eighteen inches, then group those results by street segment so we can flag the blocks needing priority trench permits.
Restated: Filter the Q3 call-out logs for utility lines with a confirmed burial depth under eighteen inches. Group those by street segment so the blocks needing priority trench permits can be flagged.
Points:
e1: select Q3 call-out logs as the target record set
e2: apply depth threshold of under eighteen inches for confirmed burial measurements
e3: aggregate and group the filtered results by street segment

### r | f7ld02
Original: Check the daily safety checklists from May through June and cross-reference them with the GPS coordinate logs to make sure every confirmed water main crossing has a corresponding clearance mark. If any are missing, flag them for immediate supervisor review before we break ground on Tuesday.
Restated: Check the daily safety checklists from May through June against the GPS coordinate logs, and confirm every confirmed water main crossing has a clearance mark. Flag any missing mark for immediate supervisor review before breaking ground on Tuesday.
Points:
e1: restrict analysis to daily safety checklists dated May through June
e2: join safety checklist records with GPS coordinate logs for cross-validation
e3: identify confirmed water main crossings that lack a corresponding clearance mark entry

### r | f7ld03
Original: Rank the street segments by total active utility conflicts from the latest report, and if two blocks tie at three or more clashes, prioritize the one with the oldest unresolved gas line permit. Assign this analysis to the field coordination lead so they can update the excavation maps.
Restated: Rank street segments by total active utility conflicts from the latest report. If two blocks tie at three or more clashes, prioritize the one with the oldest unresolved gas line permit, and assign this analysis to the field coordination lead so they can update the excavation maps.
Points:
e1: sort street segments by descending total active utility conflicts from the latest report
e2: apply tie-break rule prioritizing oldest unresolved gas line permit when two blocks equal three or more clashes
e3: route the output to the field coordination lead with reason to update excavation maps

### r | f7ld04
Original: Calculate the ratio of confirmed electric conduit crossings to unmarked underground spots in all site safety checklists from April, and compare that to March’s numbers to see if our exposure risk is trending up or down. Only process logs where the sensor calibration timestamp falls within the last forty-eight hours, and exclude any residential driveways.
Restated: Calculate the ratio of confirmed electric conduit crossings to unmarked underground spots in April's site safety checklists, then do the same for March and compare the two to see whether exposure risk is trending up or down. Only process logs whose sensor calibration timestamp is within the last forty-eight hours, and exclude residential driveways.
Points:
e1: compute ratio between confirmed electric conduit crossings and unmarked underground spots
e2: compare April calculated ratios to March figures to determine upward or downward exposure risk trend
e3: enforce forty-eight hour calibration timestamp threshold for included logs
e4: note exclusion caveat that residential driveway crossings are omitted from the dataset

### r | f7ld05
Original: Pull the conflict reports from the downtown corridor over the last sixty days and merge them with the latest municipal permit database to find any gas line routes that intersect with our proposed trench path. List out the top three high-risk intersections by depth variance, and put a hard stop on all digging in those zones until the utility owner signs off.
Restated: Pull the conflict reports from the downtown corridor for the last sixty days and merge them with the latest municipal permit database to find gas line routes intersecting the proposed trench path. List the top three high-risk intersections by depth variance, and put a hard stop on all digging in those zones until the utility owner signs off.
Points:
e1: retrieve conflict reports covering the downtown corridor within a sixty-day window
e2: lookup intersecting gas line routes by merging with latest municipal permit database
e3: extract top three high-risk intersections ranked by depth variance
e4: trigger hard dig-stop escalation in identified zones pending utility owner sign-off

### r | f7ld06
Original: I need the lighting setups for the Dolce & Gabbana shoot next Tuesday, but only those using the Arri SkyPanels, because we're trying to reduce our CRI variance.
Restated: List the lighting setups for the Dolce & Gabbana shoot next Tuesday. Include only setups using Arri SkyPanels, to reduce CRI variance.
Points:
e1: Filter by specific date: next Tuesday
e2: Join lighting setup records with equipment inventory to identify Arri SkyPanels
e3: Include rationale: reducing CRI variance for quality control

### r | f7ld07
Original: Check if any models booked for the H&M campaign in Milan this week have conflicting availability in their personal calendars that haven't been flagged yet.
Restated: Check whether the models booked for the H&M Milan campaign this week have conflicting availability in their personal calendars. List only the conflicts that haven't been flagged yet.
Points:
e1: Scope: Models booked for the H&M campaign in Milan
e2: Time window: This week
e3: Identify unflagged conflicts between booking calendar and personal availability

### r | f7ld08
Original: List the top 5 most expensive prop rentals from last month, sorted by total cost descending.
Restated: List the top 5 most expensive prop rentals from last month, sorted by total cost, highest first.
Points:
e1: Time scope: Last month's rental logs
e2: Rank by total cost in descending order
e3: Group or aggregate to find the top 5 items

### r | f7ld09
Original: Cross-reference the current equipment rental log with the prop inventory sheet to find any lenses currently rented out that don't have a corresponding active booking record in the system.
Restated: Cross-reference the current equipment rental log with the prop inventory sheet. Find lenses that are currently rented out but have no corresponding active booking record in the system.
Points:
e1: Join two sources: equipment rental log and prop inventory sheet
e2: Identify items present in one source but missing in the other (orphaned rentals)
e3: Filter for current state: 'currently rented out'
e4: Clarify object type: specifically lenses, not general props

### r | f7ld10
Original: For the Balenciaga shoot scheduled for October 12th, if the primary strobe light is unavailable, check backup inventory; if none are in stock, escalate to the procurement team with a priority flag.
Restated: For the Balenciaga shoot on October 12th, check whether the primary strobe light is unavailable. If it is, check backup inventory, and if none are in stock, escalate to the procurement team with a priority flag.
Points:
e1: Target specific event date: October 12th
e2: Lookup primary equipment status (strobe light) against availability
e3: Conditional logic: if unavailable, check backup inventory
e4: Action escalation to procurement team with priority flag if backups are missing

### r | f7ld11
Original: Pull the inspection logs for all rooftop RTU units on the Magnificent Mile property from the last two weeks and flag any where the discharge air temperature deviation exceeded plus or minus three degrees from the setpoint.
Restated: Pull the inspection logs for all rooftop RTU units on the Magnificent Mile property from the last two weeks. Flag any unit where discharge air temperature deviated more than plus or minus three degrees from setpoint.
Points:
e1: Select records for 'rooftop RTU units' at 'Magnificent Mile property'
e2: Filter by date range: 'last two weeks'
e3: Apply threshold: discharge air temperature deviation > +/- 3 degrees from setpoint

### r | f7ld12
Original: Identify all filters that haven't been replaced in over nine months at the Navy Pier site and cross-reference their serial numbers against the current inventory to see if we have stock.
Restated: Identify all filters at the Navy Pier site that haven't been replaced in over nine months and cross-reference their serial numbers against the current inventory. Report whether we have stock.
Points:
e1: Target records: 'filters' at 'Navy Pier site'
e2: Exception check: 'haven't been replaced in over nine months'
e3: Join with 'current inventory' using 'serial numbers'

### r | f7ld13
Original: Compare the refrigerant charge levels recorded in October against those from last year for the same chillers to see if we're losing more than a quarter pound per unit annually.
Restated: Compare October refrigerant charge levels against last year's for the same chillers. Flag any unit losing more than a quarter pound per year.
Points:
e1: Compare 'refrigerant charge levels' between 'October' and 'last year'
e2: Scope: 'same chillers'
e3: Calculate ratio/delta: loss > 0.25 lbs per unit annually

### r | f7ld14
Original: List the top five work orders with the highest labor hours for compressor replacements last quarter, but only include those where the final diagnostic report explicitly mentioned 'oil degradation' as the root cause.
Restated: List the top five work orders by labor hours for compressor replacements last quarter. Include only those whose final diagnostic report explicitly mentions "oil degradation" as the root cause.
Points:
e1: Ranking: 'top five work orders'
e2: Aggregation metric: 'highest labor hours'
e3: Scope filter: 'compressor replacements' in 'last quarter'
e4: Conditional string match: 'oil degradation' in 'final diagnostic report'

### r | f7ld15
Original: Find all VAV box sensors that reported a stale status (no data for 24 hours) yesterday and generate an immediate alert ticket assigned to the night shift supervisor because these are critical cooling zones.
Restated: Find all VAV box sensors that reported a stale status, meaning no data for 24 hours, yesterday. Generate an immediate alert ticket assigned to the night shift supervisor, since these are critical cooling zones.
Points:
e1: Exception check: 'stale status' defined as 'no data for 24 hours'
e2: Time window: 'yesterday'
e3: Workflow action: 'generate an immediate alert ticket'
e4: Role assignment: 'night shift supervisor' with reason 'critical cooling zones'

### r | f7ld16
Original: Filter the fermentation logs to find all batches where the temperature deviated by more than 2 degrees from the target for the Cabernet Sauvignon harvest on October 12th.
Restated: Filter the fermentation logs for all batches of the Cabernet Sauvignon harvest on October 12th whose temperature deviated more than 2 degrees from target.
Points:
e1: Select records from fermentation logs specifically for Cabernet Sauvignon harvested on October 12th.
e2: Apply a threshold filter where temperature deviation exceeds +/- 2 degrees from the set target.
e3: Context: The target temperature is implicit to the specific protocol for this varietal/date, requiring external knowledge of 'target' values.

### r | f7ld17
Original: Compare the total sugar content (Brix) at crush for Block A versus Block B from the 2023 vintage and tell me which block had higher initial ripeness.
Restated: Compare total sugar content (Brix) at crush for Block A versus Block B, 2023 vintage, and tell me which block had higher initial ripeness.
Points:
e1: Select harvest weight/sugar records for Block A from the 2023 vintage.
e2: Select harvest weight/sugar records for Block B from the 2023 vintage.
e3: Perform a comparison between the two blocks' initial Brix levels to determine the higher value (ranking/extreme selection logic).

### r | f7ld18
Original: List all barrels that are currently in 'aging' status but have not had a racking event logged since January 1st.
Restated: List all barrels currently in "aging" status that have no racking event logged since January 1st.
Points:
e1: Filter barrel inventory for items with status 'aging'.
e2: Define a time window starting from January 1st to the current date.
e3: Identify records where no racking event entry exists within that defined time window (missing/stale check).

### r | f7ld19
Original: Cross-reference the bottling batch numbers from last week's log with the current barrel inventory to identify any bottles drawn from barrels that are still marked as 'reserved' instead of 'released'.
Restated: Cross-reference last week's bottling batch numbers with the current barrel inventory. Identify any bottles drawn from barrels still marked "reserved" instead of "released".
Points:
e1: Select records from the bottling log corresponding to the specific date range of last week.
e2: Join bottling batch records with barrel inventory records using the barrel ID as the key.
e3: Filter for barrels where the status field equals 'reserved'.
e4: Flag entries where a bottling event occurred against a barrel that should not have been released (exception/anomaly detection).

### r | f7ld20
Original: Calculate the average fermentation duration for Pinot Noir batches this year and if any batch took more than 14 days, escalate it to the winemaker with the reason 'extended maceration risk'.
Restated: Calculate the average fermentation duration for Pinot Noir batches this year. For any batch that took more than 14 days, escalate to the winemaker with the reason "extended maceration risk".
Points:
e1: Aggregate (average) the duration metric for all Pinot Noir fermentation logs from the current calendar year.
e2: Scope the data to Pinot Noir varietal records only.
e3: Apply a conditional threshold where duration > 14 days triggers the next step.
e4: Execute an escalation workflow to the 'winemaker' role with a specific custom reason string.

### r | f7ld21
Original: Filter the pour logs for Friday, October 12th, to find any trucks where the slump test exceeded 8 inches, as that indicates potential segregation issues.
Restated: Filter the pour logs for Friday, October 12th. Find trucks where the slump test exceeded 8 inches, which indicates potential segregation issues.
Points:
e1: Filter records for a specific date (Friday, October 12th)
e2: Identify entries meeting an anomaly threshold (slump > 8 inches)
e3: Imply reason for filtering (risk of segregation)

### r | f7ld22
Original: Calculate the average crew hours per cubic yard for each truck ticket submitted last week to identify any inefficient loads.
Restated: Calculate the average crew hours per cubic yard for each truck ticket submitted last week, and identify the inefficient loads.
Points:
e1: Define time window (last week)
e2: Perform aggregation: average crew hours divided by cubic yards
e3: Group results by individual truck ticket number

### r | f7ld23
Original: Compare today's weather conditions against the forecast from Wednesday to see if temperature drops caused the concrete to set faster than planned.
Restated: Compare today's weather conditions against the forecast from Wednesday, and determine whether temperature drops caused the concrete to set faster than planned.
Points:
e1: Retrieve current weather data (today)
e2: Join/lookup forecast data from a specific prior date (Wednesday)
e3: Analyze delta/trend in temperature to infer causal impact on setting time

### r | f7ld24
Original: Find the project with the highest number of delayed truck tickets last month, but if there's a tie, prioritize the one with the most severe weather penalties.
Restated: Find the project with the highest number of delayed truck tickets last month. If there's a tie, prioritize the one with the most severe weather penalties.
Points:
e1: Define temporal scope (last month)
e2: Rank projects by count of delayed truck tickets
e3: Apply conditional tie-break rule based on severity of weather penalties
e4: Identify entities with 'delayed' status specifically

### r | f7ld25
Original: List all crew members who worked on the downtown high-rise project but are missing from the payroll log for last Tuesday, and flag this as a compliance risk.
Restated: List crew members who worked on the downtown high-rise project but are missing from last Tuesday's payroll log, and flag this as a compliance risk.
Points:
e1: Cross-reference two sources: project assignment records and payroll log
e2: Detect missing entries (present in one source, absent in other)
e3: Scope to a specific day (last Tuesday)
e4: Assign a qualitative tag or reason (compliance risk) to the output

### r | f7ld26
Original: Pull up the fuel logs for any trips this month where consumption exceeded 45 gallons.
Restated: Pull the fuel logs for any trips this month where consumption exceeded 45 gallons.
Points:
e1: Filter records by 'this month' relative to current date
e2: Select source record type as 'fuel logs'
e3: Apply threshold condition: consumption > 45 gallons

### r | f7ld27
Original: Check the maintenance schedule to see if the boat's engine oil change is overdue compared to the last service on March 10th.
Restated: Check the maintenance schedule to see whether the boat's engine oil change is overdue, compared with the last service on March 10th.
Points:
e1: Identify 'engine oil change' as the specific maintenance task to check
e2: Retrieve the date of the last service record for March 10th
e3: Determine if current status is overdue based on the previous date

### r | f7ld28
Original: List the top three catch records by weight from the last trip where we targeted striped bass.
Restated: List the top three catch records by weight from the last trip where we targeted striped bass.
Points:
e1: Filter catch logs to 'last trip' with target species 'striped bass'
e2: Rank the filtered records by weight descending
e3: Limit output to top 3 records

### r | f7ld29
Original: Find all customers booked for next week who haven't paid their deposit yet, and flag this list for the billing manager to follow up.
Restated: Find all customers booked for next week who haven't paid their deposit, and flag the list for the billing manager to follow up.
Points:
e1: Filter booking list by 'next week' date window
e2: Identify records with 'deposit not paid' status
e3: Initiate action to flag/notify the list
e4: Assign responsibility to 'billing manager' for the follow-up

### r | f7ld30
Original: Calculate the average weight of bluefin tuna caught per trip over the last three years, but only include trips where the net revenue was above $1,200.
Restated: Calculate the average weight of bluefin tuna caught per trip over the last three years, including only trips where net revenue was above $1,200.
Points:
e1: Define time window as 'last three years'
e2: Join catch data with revenue records to filter by net revenue > $1,200
e3: Compute average weight of 'bluefin tuna' specifically
e4: Group or aggregate by 'per trip' basis

### r | f7ld31
Original: Pull the discrepancy reports from the N456PA technical log for the last 48 hours and list only those with a 'MEL Deferred' status. I need to know which specific systems are grounded and by what deadline.
Restated: Pull the discrepancy reports from the N456PA technical log for the last 48 hours, listing only those with a "MEL Deferred" status. Tell me which specific systems are grounded and by what deadline.
Points:
e1: Select records from 'N456PA' technical log
e2: Filter by time window of last 48 hours
e3: Filter for entries with 'MEL Deferred' status

### r | f7ld32
Original: Cross-reference the parts manifest from yesterday’s A-check on Tail Number N789CF against the current inventory to identify any components that were consumed but not yet updated in the stock system.
Restated: Cross-reference the parts manifest from yesterday's A-check on Tail Number N789CF against the current inventory. Identify any components that were consumed but not yet updated in the stock system.
Points:
e1: Retrieve parts usage from A-check on N789CF yesterday
e2: Join/compare with current inventory records
e3: Identify items present in usage but missing in inventory

### r | f7ld33
Original: Show me the top three aircraft with the highest number of recurring discrepancies in their logs over the past month, specifically focusing on landing gear issues.
Restated: Find the top three aircraft with the highest number of recurring discrepancies in their logs over the past month, focusing on landing gear issues.
Points:
e1: Group records by aircraft tail number
e2: Rank and select top 3 by discrepancy count
e3: Filter for 'landing gear' specific discrepancies

### r | f7ld34
Original: For any airframe with an AD (Airworthiness Directive) compliance due within the next 7 days, check if the required inspection log entry exists. If it is missing or overdue, flag it for immediate attention by the Chief Mechanic.
Restated: For any airframe with an AD compliance due within the next 7 days, check whether the required inspection log entry exists. If it's missing or overdue, flag it for immediate attention by the Chief Mechanic.
Points:
e1: Identify ADs due within next 7 days
e2: Check for existence of required log entry
e3: Conditional logic: if missing or overdue
e4: Escalate to Chief Mechanic with reason

### r | f7ld35
Original: Calculate the total cost of all non-routine maintenance actions performed on Tail Number N123AB in Q3. Break down the costs by labor hours versus parts, and verify that each part number has a corresponding FAA Form 8130-3 attached to the job card.
Restated: Calculate the total cost of all non-routine maintenance actions on Tail Number N123AB in Q3, broken down by labor hours versus parts. Also verify that each part number has a corresponding FAA Form 8130-3 attached to the job card.
Points:
e1: Sum total cost of non-routine maintenance
e2: Break down costs by labor vs. parts categories
e3: Join part numbers to FAA Form 8130-3 records
e4: Scope to N123AB during Q3 timeframe

### r | f7ld36
Original: Pull all water quality logs from the North Marsh sector where the pH dropped below 6.5 between March 1st and March 7th of this year.
Restated: Pull all water quality logs from the North Marsh sector where pH dropped below 6.5 between March 1st and March 7th of this year.
Points:
e1: Select records from the 'North Marsh' sector only.
e2: Filter for pH values strictly less than 6.5.
e3: Restrict the time window to March 1–7, 2024.

### r | f7ld37
Original: Identify any trap camera sites that failed to record motion data for more than 48 consecutive hours during the last full moon cycle starting October 15th.
Restated: Identify any trap camera sites that failed to record motion data for more than 48 consecutive hours during the last full moon cycle, starting October 15th.
Points:
e1: Check for missing or stale data (failure to record).
e2: Define the anomaly duration as exceeding 48 consecutive hours.
e3: Limit the search to the specific period beginning October 15th.

### r | f7ld38
Original: List the top three plant species by count in Plot B4 from the spring survey and note if any native species outnumbered the invasive reeds.
Restated: List the top three plant species by count in Plot B4 from the spring survey, and note whether any native species outnumbered the invasive reeds.
Points:
e1: Group the data by plant species name.
e2: Rank and select only the top three most frequent species.
e3: Apply a conditional check: did any native species count exceed the invasive reed count?

### r | f7ld39
Original: Cross-reference the battery replacement log with the sighting counts for Camera Unit Alpha to verify if low-battery warnings coincided with drops in detection rates, and flag any discrepancies where batteries were replaced but no new motion events were logged afterward.
Restated: Cross-reference the battery replacement log with the sighting counts for Camera Unit Alpha, and verify whether low-battery warnings coincided with drops in detection rates. Flag any discrepancy where batteries were replaced but no new motion events were logged afterward.
Points:
e1: Join the battery maintenance log with the wildlife sighting data for Camera Unit Alpha.
e2: Correlate the timing of low-battery warnings with subsequent changes in detection rates.
e3: Identify exceptions where battery replacement occurred but zero new events were recorded post-replacement.
e4: Flag these specific discrepancies for manual review by the field tech.

### r | f7ld40
Original: Calculate the average nitrogen levels for all wetland zones that had a heron sighting in April, then email the results to Dr. Aris only if the average exceeds 15 mg/L, citing the potential eutrophication risk.
Restated: Calculate the average nitrogen levels for all wetland zones that had a heron sighting in April. Email the results to Dr. Aris only if the average exceeds 15 mg/L, citing the potential eutrophication risk.
Points:
e1: Aggregate (calculate average) nitrogen levels across selected zones.
e2: Join nitrogen data with heron sighting records to filter for relevant zones.
e3: Execute a conditional action: send an email to Dr. Aris only if the threshold is exceeded.
e4: Include 'potential eutrophication risk' as the rationale in the notification.

### r | f7ld41
Original: Pull the wall section inspection logs for the 'Crag' wall and flag any hold that hasn't been checked since before October 1st. Specifically, list every hold on V4 routes where the last inspection date is older than 30 days ago.
Restated: Pull the wall section inspection logs for the "Crag" wall and flag any hold that hasn't been checked since before October 1st. Also list every hold on V4 routes whose last inspection date is older than 30 days ago.
Points:
e1: Select records from 'Wall Section Inspection Logs' filtered to the 'Crag' wall section.
e2: Filter for holds where the last inspection date is older than 30 days from today (or specifically before Oct 1st).
e3: Identify exceptions (missing/stale data) for holds on V4 rated routes.

### r | f7ld42
Original: I need to know which of our top five most popular problems this month is missing a beta note. Check the route beta notes log against the monthly popularity ranking derived from member session counts.
Restated: Identify which of our top five most popular problems this month is missing a beta note. Check the route beta notes log against the monthly popularity ranking derived from member session counts.
Points:
e1: Rank problems by popularity and select the top five for the current month.
e2: Join the ranked problem list with the 'Route Beta Notes' log to check for existence of notes.
e3: Spot missing entries where a popular problem has no associated beta note.

### r | f7ld43
Original: Compare the hold inventory count for the new 'Alpine' wall against the original build specs. If the total count is more than 5% lower than specified, flag it for restocking.
Restated: Compare the hold inventory count for the new "Alpine" wall against the original build specs. If the total count is more than 5% lower than specified, flag it for restocking.
Points:
e1: Scope the query to 'Hold Inventory Management' records for the 'Alpine' wall.
e2: Calculate the ratio of actual count to original spec count (or delta).
e3: Apply a threshold: flag if the count is more than 5% lower than the specified amount.

### r | f7ld44
Original: List all members who upgraded their tier last week. For each one, check if they completed the mandatory orientation session within 24 hours of their upgrade date; if not, mark them as non-compliant.
Restated: List all members who upgraded their tier last week, and for each one check whether they completed the mandatory orientation session within 24 hours of their upgrade date. Mark anyone who didn't as non-compliant.
Points:
e1: Filter 'Membership Tier Updates' for upgrades occurring in the last week (time window).
e2: Join membership records with orientation session completion logs to verify attendance.
e3: Apply conditional logic: if orientation was not completed within 24 hours of upgrade, mark as non-compliant.

### r | f7ld45
Original: Generate a weekly report of all routes set by Sarah that received a 'crash' status in the beta notes. Group these by wall section and count the total crashes per section; if any section has more than 3 crashes, escalate to the Head Setter with the specific route names.
Restated: Generate a weekly report of all routes set by Sarah that received a "crash" status in the beta notes, grouped by wall section with the total crashes per section. If any section has more than 3 crashes, escalate to the Head Setter with the specific route names.
Points:
e1: Select records from 'Route Beta Notes' where the setter is 'Sarah' and status is 'crash'.
e2: Group the crash data by 'Wall Section'.
e3: Count total crashes per wall section group.
e4: Trigger an escalation to the Head Setter if a section count exceeds 3, including specific route names in the notification.

### r | f7ld46
Original: Identify all batches of 'Hop Head Reserve' that finished primary fermentation more than 48 hours ago with a final gravity still above 1.012 and haven't been transferred to conditioning tanks yet.
Restated: Identify all batches of "Hop Head Reserve" that finished primary fermentation more than 48 hours ago. Keep those with a final gravity still above 1.012 that haven't yet been transferred to conditioning tanks.
Points:
e1: Select records for the specific product 'Hop Head Reserve'.
e2: Filter for primary fermentation duration exceeding 48 hours.
e3: Filter for final gravity greater than 1.012.

### r | f7ld47
Original: Calculate the average attenuation percentage for every yeast harvest batch collected from the fermenter in March and compare it against the historical baseline of 75% to see if we are losing performance.
Restated: Calculate the average attenuation percentage for every yeast harvest batch collected from the fermenter in March. Compare it against the historical baseline of 75% to see whether we're losing performance.
Points:
e1: Filter yeast harvest records collected during March.
e2: Compute the mean attenuation percentage for those filtered records.
e3: Compare the calculated average against a fixed historical baseline of 75%.

### r | f7ld48
Original: List the top 3 hops varieties by total pounds used across all production logs from Q1 2024, but only include varieties that were added at dry-hopping stages.
Restated: List the top 3 hop varieties by total pounds used across all production logs from Q1 2024, including only varieties added at dry-hopping stages.
Points:
e1: Scope the search to production logs from Q1 2024.
e2: Group usage data by hops variety name.
e3: Rank and return the top 3 varieties by total weight.

### r | f7ld49
Original: Cross-reference the current barrel inventory list with the recent sanitation verification logs to find any barrels that are marked as 'In Use' but have no sanitization record from the last 72 hours.
Restated: Cross-reference the current barrel inventory list with the recent sanitation verification logs. Find barrels marked "In Use" that have no sanitization record from the last 72 hours.
Points:
e1: Join barrel inventory status with sanitation log entries.
e2: Identify barrels lacking a recent sanitization record.
e3: Define 'recent' as within the last 72 hours.

### r | f7ld50
Original: For any batch currently in fermentation that has a specific gravity drop of more than 0.015 per day for two consecutive days, flag it as 'High Activity' and notify the Head Brewer via email with the batch ID.
Restated: For any batch currently in fermentation with a specific gravity drop of more than 0.015 per day for two consecutive days, flag it as "High Activity". Notify the Head Brewer by email with the batch ID.
Points:
e1: Monitor specific gravity drops exceeding 0.015 per day.
e2: Check for this condition persisting over two consecutive days.
e3: Trigger an alert action when the threshold is met.
e4: Route the notification specifically to the Head Brewer with the batch ID.

### r | f7ld51
Original: Pull the inspection logs for all oak trees in Sector 4 that have been flagged with 'structural decay' and show me their last three assessment dates to see if the decline is accelerating.
Restated: Pull the inspection logs for all oak trees in Sector 4 flagged with "structural decay", and show their last three assessment dates to see whether the decline is accelerating.
Points:
e1: Select records where tree species is Oak and location is Sector 4.
e2: Filter to only those trees explicitly marked with 'structural decay'.
e3: Retrieve the sequence of the last three assessment dates for comparison.

### r | f7ld52
Original: I need a list of all climbing harnesses and ropes currently in our inventory that are approaching their 5-year service life deadline within the next six months so I can schedule replacement procurement.
Restated: List all climbing harnesses and ropes in inventory that are approaching their 5-year service life deadline within the next six months, so that replacement procurement can be scheduled.
Points:
e1: Scope: Climbing harnesses and ropes only (exclude other gear).
e2: Time window: Within the next six months from today.
e3: Context/Provenance: Based on the manufacturer's stated 5-year service life limit.

### r | f7ld53
Original: Cross-reference our weekly fuel logs with the vehicle maintenance schedule to find any diesel pickups that consumed more than 15 gallons in a single week while also having an open 'brake inspection' work order.
Restated: Cross-reference the weekly fuel logs with the vehicle maintenance schedule. Find any diesel pickups that consumed more than 15 gallons in a single week while also having an open "brake inspection" work order.
Points:
e1: Join fuel logs with vehicle maintenance work orders.
e2: Threshold: Fuel consumption > 15 gallons in a single week.
e3: Condition: Must have an open 'brake inspection' work order status.

### r | f7ld54
Original: Group all canopy treatment logs by the arborist who performed them and calculate the average number of cuts per hour for anyone whose efficiency dropped below 2.5 cuts/hour last quarter.
Restated: Group all canopy treatment logs by the arborist who performed them. Calculate the average number of cuts per hour for anyone whose efficiency dropped below 2.5 cuts/hour last quarter.
Points:
e1: Group records by the specific arborist name.
e2: Calculate average cuts per hour metric.
e3: Threshold: Efficiency < 2.5 cuts/hour.

### r | f7ld55
Original: Identify any tree inspection records from the Spring 2023 audit that are missing a soil pH value, and if the tree is located near a public sidewalk, flag it for immediate re-inspection by the senior arborist with a note explaining the safety risk.
Restated: Identify tree inspection records from the Spring 2023 audit that are missing a soil pH value. If the tree is located near a public sidewalk, flag it for immediate re-inspection by the senior arborist, with a note explaining the safety risk.
Points:
e1: Time window: Spring 2023 audit period.
e2: Exception check: Records missing the 'soil pH' data field.
e3: Conditional branch: Only apply further action if near a public sidewalk.
e4: Action: Escalate to senior arborist for re-inspection with specific safety rationale.

### r | f7ld56
Original: Pull the daily feed tonnage for Pen Block A over the last 7 days and calculate the average consumption per kilogram of biomass. If that average drops below 1.8 kg/kg/day, flag it as potential under-feeding.
Restated: Pull the daily feed tonnage for Pen Block A over the last 7 days and calculate the average consumption per kilogram of biomass. If that average drops below 1.8 kg/kg/day, flag it as potential under-feeding.
Points:
e1: Filter records for Pen Block A within the last 7 days
e2: Calculate average feed-to-biomass ratio
e3: Identify cases where ratio is below 1.8 kg/kg/day

### r | f7ld57
Original: Compare the salinity readings from Sensor S-405 at 08:00 today against the reading from exactly 24 hours ago. If the change exceeds 3 PSU, send an alert to the site manager explaining the drift.
Restated: Compare the salinity readings from Sensor S-405 at 08:00 today against the reading from exactly 24 hours ago. If the change exceeds 3 PSU, send an alert to the site manager explaining the drift.
Points:
e1: Retrieve current salinity reading from Sensor S-405
e2: Retrieve historical salinity reading from 24 hours prior
e3: Trigger alert to site manager if delta > 3 PSU

### r | f7ld58
Original: List all pens where mortality exceeded 2% this week. For each of those pens, check if the last maintenance log for the oxygen probes is older than 14 days.
Restated: List all pens where mortality exceeded 2% this week. For each of those pens, check whether the last maintenance log for the oxygen probes is older than 14 days.
Points:
e1: Select pens with mortality rate > 2% in the last week
e2: Join mortality data with equipment maintenance logs for those specific pens
e3: Identify cases where last probe maintenance is > 14 days old

### r | f7ld59
Original: Find the three pens with the highest estimated biomass this month. For those top three, verify that their feed delivery logs match the scheduled delivery dates exactly.
Restated: Find the three pens with the highest estimated biomass this month. For those top three, verify that their feed delivery logs match the scheduled delivery dates exactly.
Points:
e1: Group and rank pens by estimated biomass for the current month
e2: Select the top three ranked pens
e3: Cross-reference selected pens with scheduled feed delivery dates

### r | f7ld60
Original: Identify any pen where water temperature is above 18°C AND salinity is below 25 PSU simultaneously. For these specific conditions, check if mortality counts have risen by more than 50% compared to the previous month's average for that same pen.
Restated: Identify any pen where water temperature is above 18°C and salinity is below 25 PSU at the same time. For those pens, check whether mortality counts have risen by more than 50% compared to the previous month's average for that same pen.
Points:
e1: Select records where temperature > 18°C
e2: Select records where salinity < 25 PSU
e3: Apply logical AND to combine temperature and salinity filters
e4: Calculate 50% increase in mortality relative to prior month's average for those pens



WRITE YOUR ANSWERS to the file named in your task: for every block, the same ### header line copied exactly, then one line per point: e1: kept or e1: lost, etc.
