For each block: a reader saw only a rewritten version of the original request and restated it. For each point of the original, answer kept if the restatement carries that point (same meaning, any wording) or lost if it doesn't.

### r | f7cb011
Original: Which balls failed the rattle check before warmup? I need the ball IDs too.
Restated: From the ball log, take the rattle check rows where the rattle check happened before warmup start and the rattle result was "failed", and give me the ball IDs.
Points:
e1: goalballs
e2: failed rattle check
e3: before warmup
e4: include ball IDs

### r | f7cb012
Original: Pair each with the court it came off, even if it's been replaced.
Restated: Always use the court, even when the ball has been replaced. Take the court origin rows in the ball log and add a "court" field to each, filled from the court it came off.
Points:
e1: show pairs
e2: original court
e3: include replaced balls

### r | f7cb013
Original: Did either end of that court get a spare within two minutes?
Restated: Is the spare time within 2 minutes of the court time at either the north end or the south end of that court?
Points:
e1: spare ball delivery
e2: either court end
e3: within two minutes

### r | f7cb014
Original: Start the clock at the whistle, not the complaint.
Restated: Start the clock at the whistle's time, not at the complaint.
Points:
e1: time the delay
e2: from whistle
e3: ignore complaint time

### r | f7cb015
Original: If two whistles are logged, take the earlier one unless it was for a timeout.
Restated: If the reason isn't "timeout", use the earlier of the first and last of the whistles logged; otherwise use the whistle as logged.
Points:
e1: two whistles
e2: choose one
e3: earlier
e4: exclude timeout whistle

### r | f7cb016
Original: Give the referee just the late ones, with the delay in seconds.
Restated: Take the whistles in the whistle log that have a delay in seconds greater than 0 and hand them to the referee.
Points:
e1: prepare referee list
e2: late only
e3: delay in seconds

### r | f7cb021
Original: Find the stags still carrying both antlers at the spring count. Separate the enclosures.
Restated: From the spring count, take the stags with an antler count of 2 and group them by enclosure.
Points:
e1: stags
e2: both antlers attached
e3: spring count
e4: separate enclosures

### r | f7cb022
Original: Which lost the left one first?
Restated: In the antler loss log, take the left-side entries, find the one with the earliest loss date, and give me that stag's ID.
Points:
e1: those stags
e2: left antler
e3: first shed

### r | f7cb023
Original: Link each shed to the nearest camera sighting of that animal.
Restated: Match the sheds with the camera sightings by animal ID. For each shed, find the nearest camera sighting by distance.
Points:
e1: connect shed event
e2: nearest camera sighting
e3: same animal

### r | f7cb024
Original: Don't guess a side if the head is turned away.
Restated: If the head was turned away, mark the side as "cannot judge"; otherwise use the side recorded on the shed.
Points:
e1: head turned away
e2: no inference
e3: antler side

### r | f7cb025
Original: Only call it a pair when both antlers were found within fifty metres of one another.
Restated: If the left antler location is within 50 metres of the right antler location, call them a pair; otherwise say not a pair.
Points:
e1: classify pair
e2: both found
e3: within fifty metres
e4: between antlers

### r | f7cb026
Original: Map the unmatched finds by slope, with north at the top.
Restated: Take the finds that aren't in the matched finds, and draw a map of them by slope with north at the top, the way the requester wants it.
Points:
e1: map unmatched finds
e2: slope
e3: north up

### r | f7cb031
Original: Pull the lap bar readings from the first empty train. Include the spare train if it ran.
Restated: Find the first train that is empty, and get its lap bar readings. If the spare train's status is "ran", use both those readings and the spare train's lap bar readings; otherwise just use those readings.
Points:
e1: lap bar readings
e2: first train
e3: empty
e4: include spare if used

### r | f7cb032
Original: Which seats needed a second push to latch?
Restated: Take the entries in the seat log where the pushes to latch is more than 1 and give me their seat IDs.
Points:
e1: seats
e2: identify
e3: second push to latch

### r | f7cb033
Original: Compare the two outside seats in each row.
Restated: For each row, compare the left outside seat with the right outside seat.
Points:
e1: compare
e2: two outer seats
e3: per row

### r | f7cb034
Original: Keep the test dummy runs out of that comparison.
Restated: Exclude the test dummy runs.
Points:
e1: exclude
e2: test dummy runs
e3: outside seat comparison

### r | f7cb035
Original: When a bar fails twice in a row, mark the whole car for a repeat check.
Restated: When the count of bar failures in a row is 2, mark the whole car for a repeat check.
Points:
e1: bar fails
e2: twice consecutively
e3: whole car
e4: flag for retest

### r | f7cb036
Original: Print the car numbers in track order, starting at the nose.
Restated: Number the cars from the nose, put them in track position order, and print the car numbers in that order.
Points:
e1: print car numbers
e2: track order
e3: nose first

### r | f7cb041
Original: Pull the iris samples we matched under north light last week. Show only the approved ones.
Restated: From the iris sample log, take the rows matched under north light last week that have status "approved", and show them.
Points:
e1: iris samples
e2: north light
e3: last week
e4: approved only

### r | f7cb042
Original: Which looked greener under the fitting room lamps?
Restated: I can't judge which looked greener under the fitting room lamps.
Points:
e1: those samples
e2: greener appearance
e3: fitting room lamps

### r | f7cb043
Original: Group those by pigment lot and show the backing shade.
Restated: Group them by pigment lot, get the backing shade for each lot, and show that.
Points:
e1: pigment lot
e2: show shade
e3: backing

### r | f7cb044
Original: Drop the trials with a clear backing unless they're the only match.
Restated: If the count of matching trials is 1, keep all trials; otherwise use the trials except those with a clear backing.
Points:
e1: exclude trials
e2: clear backing
e3: retain sole match

### r | f7cb045
Original: For each remaining lot, set the palest trial beside its daylight reference.
Restated: For each remaining lot, take the last of its trials in order of lightness, then match those with the daylight reference by pigment lot.
Points:
e1: per remaining lot
e2: palest trial
e3: pair
e4: its daylight reference

### r | f7cb046
Original: Can I get that sheet with case numbers instead of patient names?
Restated: Add the case number to the sheet with the patient name, and let the requester get that.
Points:
e1: comparison sheet
e2: show case numbers
e3: omit patient names

### r | f7cb051
Original: List carriers that came back empty on the midnight shift. Sort by return time.
Restated: From the carrier log, take the entries with shift "midnight" and load "empty", and put them in order of return time.
Points:
e1: carriers
e2: empty returns
e3: midnight shift
e4: return time order

### r | f7cb052
Original: Which passed the same diverter twice on the way back?
Restated: Group the passes on the way back by carrier and diverter, and give me the groups that have more than one pass.
Points:
e1: return trip
e2: same diverter
e3: two passes

### r | f7cb053
Original: Measure the gap from the second pass to arrival.
Restated: Measure the gap from the second pass to arrival, in minutes.
Points:
e1: measure interval
e2: start second pass
e3: end at arrival

### r | f7cb054
Original: Leave out the workshop loop but show its traffic separately.
Restated: Leave out the passes on the workshop loop, but show the workshop loop passes separately.
Points:
e1: exclude workshop loop
e2: show its traffic
e3: separate view

### r | f7cb055
Original: If the destination changed mid-trip, charge the delay to the final station only.
Restated: If the destination changed mid-trip, use the last of the stations of the trip grouped by delay in cents; otherwise use the delay as recorded.
Points:
e1: destination changed
e2: mid-trip
e3: attribute delay
e4: final station only

### r | f7cb056
Original: Put the worst three stations on top by median delay.
Restated: Give me the first three stations in order of median delay.
Points:
e1: stations
e2: top three
e3: descending median delay

### r | f7cb061
Original: Find our exclusions in the second quarter. Show the referee signals too.
Restated: Take the exclusions whose exclusion time is in the second quarter, along with the referee signals in the second quarter, and show them.
Points:
e1: exclusions
e2: our side
e3: second quarter
e4: referee signals

### r | f7cb062
Original: How many ended early when possession changed?
Restated: Count the games that ended early and had a possession change.
Points:
e1: count
e2: early endings
e3: possession changed

### r | f7cb063
Original: Split those by cap number and opposing team.
Restated: Group them by cap number and opposing team.
Points:
e1: early endings
e2: cap number
e3: opponent

### r | f7cb064
Original: Did anyone reenter before the flag went up?
Restated: Is there any reentry whose reentry time is before the flag up time?
Points:
e1: player reentry
e2: before flag raised
e3: check for any

### r | f7cb065
Original: Use the bench video when the clocks disagree by more than a second.
Restated: If the distance between the bench clock and the scoreboard clock is more than 1 second, use the bench video; otherwise use the scoreboard clock.
Points:
e1: clocks disagree
e2: strictly over one second
e3: use video
e4: bench view

### r | f7cb066
Original: Mark uncertain calls in pencil on the review copy.
Restated: Take the calls marked uncertain and mark them in pencil on the review copy.
Points:
e1: uncertain calls
e2: pencil mark
e3: review copy

### r | f7cb071
Original: Bring up the loose pearls sorted on Monday. Leave out the auction lots.
Restated: Take the pearl sorts sorted on Monday that are loose, leave out the auction lots, and bring that up.
Points:
e1: pearls
e2: loose
e3: sorted Monday
e4: exclude auction lots

### r | f7cb072
Original: Which got a lower lustre grade under the second lamp?
Restated: Compare the lustre grade under the first lamp with the lustre grade under the second lamp.
Points:
e1: lustre grade
e2: lower
e3: second lamp

### r | f7cb073
Original: Show the surface marks separately from the colour notes.
Restated: Show the surface marks separately from the colour notes.
Points:
e1: surface marks
e2: show separately
e3: colour notes

### r | f7cb074
Original: Keep drilled pearls on the sheet but out of the matching pool.
Restated: Take the drilled pearls out of the matching pool, and keep the drilled pearls on the sheet.
Points:
e1: drilled pearls
e2: visible on sheet
e3: exclude from matching

### r | f7cb075
Original: If two are equally close in size, favour the one with less pink overtone.
Restated: If pearl A and pearl B are the same size, use the smaller of their pink overtones; otherwise say either pearl.
Points:
e1: two candidates
e2: equal size distance
e3: prefer one
e4: less pink overtone

### r | f7cb076
Original: Line up the matched pairs from smallest to largest.
Restated: Put the matched pairs in order of size.
Points:
e1: matched pairs
e2: arrange
e3: ascending size

### r | f7cb081
Original: Find the overnight recordings from the cast iron main. Keep the original audio.
Restated: Take the recordings from the cast iron main that were made overnight, and keep their original audio.
Points:
e1: recordings
e2: overnight
e3: cast iron main
e4: preserve original audio

### r | f7cb082
Original: Which sensor pairs heard the same hiss?
Restated: Pair up the sensors that have the same hiss signature.
Points:
e1: sensor pairs
e2: common hiss
e3: identify

### r | f7cb083
Original: Measure how much later it reached the east probe.
Restated: Measure how much later it reached the east probe.
Points:
e1: measure lag
e2: east probe
e3: relative to other sensor

### r | f7cb084
Original: Skip the stretches when the pumps were starting up.
Restated: Take the stretches where the pump state is "starting up", and also get the stretches that aren't those.
Points:
e1: exclude intervals
e2: pumps
e3: during startup

### r | f7cb085
Original: If the peak splits, keep both possible leak locations until the next listening round.
Restated: If the peak is split, use both leak location A and leak location B; otherwise use the single leak location. Make it last through the next listening round.
Points:
e1: split peak
e2: retain locations
e3: both candidates
e4: until next listening round

### r | f7cb086
Original: Mark those spots in metres from the upstream valve.
Restated: Mark each spot in metres from the upstream valve.
Points:
e1: mark candidate spots
e2: metres
e3: from upstream valve

### r | f7cb091
Original: Show the clutches that hatched in the upper cabinet last month. Include the dam’s ID.
Restated: Take the clutches in the upper cabinet whose hatch date is in last month, and show them including the dam ID.
Points:
e1: gecko clutches
e2: upper cabinet
e3: last month
e4: dam identifier

### r | f7cb092
Original: How many eggs never opened in each clutch?
Restated: Count the eggs that haven't been opened, for each clutch.
Points:
e1: count
e2: unhatched eggs
e3: per clutch

### r | f7cb093
Original: Compare hatch times for siblings kept on different shelves.
Restated: Group the sibling eggs by shelf and compare them by hatch time.
Points:
e1: compare hatch times
e2: siblings
e3: different shelves

### r | f7cb094
Original: Leave out eggs moved between shelves after the first week.
Restated: Leave out the eggs that were moved between shelves after the first week.
Points:
e1: exclude eggs
e2: moved between shelves
e3: after first week

### r | f7cb095
Original: If the hatch was only spotted at dawn, keep the whole interval since the last check.
Restated: If it was spotted at dawn, use the days between the last check and dawn; otherwise use the hatch time.
Points:
e1: detected only at dawn
e2: keep interval
e3: from previous check
e4: avoid assigning exact time

### r | f7cb096
Original: Give me the range in days for each shelf.
Restated: For each shelf, subtract the smallest hatch days on that shelf from the largest, and tell me the results.
Points:
e1: range
e2: days
e3: per shelf

### r | f7cb101
Original: Which writing samples arrived without a witness slip this morning? Group them by courier.
Restated: Take the writing samples that arrived this morning and have an absent witness slip, and group them by courier.
Points:
e1: writing samples
e2: missing witness slip
e3: this morning
e4: by courier

### r | f7cb102
Original: Set requested samples apart from ordinary correspondence.
Restated: Set aside the samples that were requested.
Points:
e1: separate
e2: requested samples
e3: ordinary correspondence

### r | f7cb103
Original: Find pairs written with the same pen on different days.
Restated: Pair up the writing samples that have the same pen but not the same day.
Points:
e1: find pairs
e2: same pen
e3: different days

### r | f7cb104
Original: Leave copies visible but don't use them to form pairs.
Restated: Set aside the samples that are copies, leave the copies visible, and pair those up when they have the same pen but not the same day.
Points:
e1: copies
e2: keep visible
e3: exclude from pairing

### r | f7cb105
Original: If two sheets share a number, show both scans under the earlier receipt.
Restated: If any sheets share a number, show both scans under the earlier receipt; otherwise no change.
Points:
e1: duplicate sheet number
e2: show scans
e3: both
e4: earlier receipt

### r | f7cb106
Original: Replace signatures with grey boxes in the public set only.
Restated: Take the sets that are the public set, and replace the signatures with grey boxes, but only for the public set.
Points:
e1: signatures
e2: grey boxes
e3: public set only



WRITE YOUR ANSWERS to the file named in your task: for every block, the same ### header line copied exactly, then one line per point: e1: kept or e1: lost, etc.
