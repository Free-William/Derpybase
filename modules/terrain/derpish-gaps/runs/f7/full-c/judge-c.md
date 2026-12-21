For each block: a reader saw only a rewritten version of the original request and restated it. For each point of the original, answer kept if the restatement carries that point (same meaning, any wording) or lost if it doesn't.

### r | f7cb011
Original: Which balls failed the rattle check before warmup? I need the ball IDs too.
Restated: Take the rattle checks done before check time (the warmup ones), keep only those where the rattle result was a fail, and give me the ball ID for each.
Points:
e1: goalballs
e2: failed rattle check
e3: before warmup
e4: include ball IDs

### r | f7cb012
Original: Pair each with the court it came off, even if it's been replaced.
Restated: Always count replaced balls too. Match balls to courts by the court each ball came off.
Points:
e1: show pairs
e2: original court
e3: include replaced balls

### r | f7cb013
Original: Did either end of that court get a spare within two minutes?
Restated: Is there any spare at either end of the court that falls within 2 minutes of the court end time?
Points:
e1: spare ball delivery
e2: either court end
e3: within two minutes

### r | f7cb014
Original: Start the clock at the whistle, not the complaint.
Restated: Start the clock at the whistle, not at the complaint.
Points:
e1: time the delay
e2: from whistle
e3: ignore complaint time

### r | f7cb015
Original: If two whistles are logged, take the earlier one unless it was for a timeout.
Restated: Take the whistles that aren't timeouts. If there are exactly two, use the earlier of the first and last; otherwise just use them as they are.
Points:
e1: two whistles
e2: choose one
e3: earlier
e4: exclude timeout whistle

### r | f7cb016
Original: Give the referee just the late ones, with the delay in seconds.
Restated: Take the whistle delays longer than 0 seconds and hand them to the referee.
Points:
e1: prepare referee list
e2: late only
e3: delay in seconds

### r | f7cb021
Original: Find the stags still carrying both antlers at the spring count. Separate the enclosures.
Restated: Take the stag counts at spring where the antler count is 2, and group them by enclosure.
Points:
e1: stags
e2: both antlers attached
e3: spring count
e4: separate enclosures

### r | f7cb022
Original: Which lost the left one first?
Restated: Take the antler losses on the left side and give me the stag ID of the one with the oldest loss date.
Points:
e1: those stags
e2: left antler
e3: first shed

### r | f7cb023
Original: Link each shed to the nearest camera sighting of that animal.
Restated: For each shed, find the nearest camera sighting of the same animal, by distance.
Points:
e1: connect shed event
e2: nearest camera sighting
e3: same animal

### r | f7cb024
Original: Don't guess a side if the head is turned away.
Restated: If the head view is turned away, mark the side as unsure ("cannot judge"); otherwise use the side.
Points:
e1: head turned away
e2: no inference
e3: antler side

### r | f7cb025
Original: Only call it a pair when both antlers were found within fifty metres of one another.
Restated: Pair up the antler finds where the two antlers are between 0 and 50 metres apart.
Points:
e1: classify pair
e2: both found
e3: within fifty metres
e4: between antlers

### r | f7cb026
Original: Map the unmatched finds by slope, with north at the top.
Restated: Pair up the antler finds where the two antlers are between 0 and 50 metres apart, then take the antler finds not in those pairs. Give me a map of those by slope, with north at the top.
Points:
e1: map unmatched finds
e2: slope
e3: north up

### r | f7cb031
Original: Pull the lap bar readings from the first empty train. Include the spare train if it ran.
Restated: Take the first train with an empty load. If the spare train ran, put it together with that train; otherwise just use that train. Then give me the lap bar readings for it.
Points:
e1: lap bar readings
e2: first train
e3: empty
e4: include spare if used

### r | f7cb032
Original: Which seats needed a second push to latch?
Restated: Show the seat latch records with a push count of at least 2.
Points:
e1: seats
e2: identify
e3: second push to latch

### r | f7cb033
Original: Compare the two outside seats in each row.
Restated: For each row, compare the outside seat on the left with the outside seat on the right.
Points:
e1: compare
e2: two outer seats
e3: per row

### r | f7cb034
Original: Keep the test dummy runs out of that comparison.
Restated: Leave out the test dummy runs, and for the rest compare the outside seat on the left with the outside seat on the right.
Points:
e1: exclude
e2: test dummy runs
e3: outside seat comparison

### r | f7cb035
Original: When a bar fails twice in a row, mark the whole car for a repeat check.
Restated: Take the cars with at least 2 bar failures in a row, and mark each whole car for a repeat check.
Points:
e1: bar fails
e2: twice consecutively
e3: whole car
e4: flag for retest

### r | f7cb036
Original: Print the car numbers in track order, starting at the nose.
Restated: Put the car numbers in order by track position from the nose, and print them in that order.
Points:
e1: print car numbers
e2: track order
e3: nose first

### r | f7cb041
Original: Pull the iris samples we matched under north light last week. Show only the approved ones.
Restated: Take the iris samples with a match date from last Monday to last Sunday, keep those matched under north light, keep the approved ones, and show them.
Points:
e1: iris samples
e2: north light
e3: last week
e4: approved only

### r | f7cb042
Original: Which looked greener under the fitting room lamps?
Restated: Take the trials that used the fitting room lamps and give me the sample ID with the largest green reading.
Points:
e1: those samples
e2: greener appearance
e3: fitting room lamps

### r | f7cb043
Original: Group those by pigment lot and show the backing shade.
Restated: Group the matched iris samples by pigment lot, and give the backing shade for each.
Points:
e1: pigment lot
e2: show shade
e3: backing

### r | f7cb044
Original: Drop the trials with a clear backing unless they're the only match.
Restated: If there's only one matched iris sample, use all the matched iris samples; otherwise use only those whose backing isn't clear.
Points:
e1: exclude trials
e2: clear backing
e3: retain sole match

### r | f7cb045
Original: For each remaining lot, set the palest trial beside its daylight reference.
Restated: Group the remaining trials by pigment lot, take the trial ID with the highest lightness in each, and match those to the daylight reference by pigment lot.
Points:
e1: per remaining lot
e2: palest trial
e3: pair
e4: its daylight reference

### r | f7cb046
Original: Can I get that sheet with case numbers instead of patient names?
Restated: Take the sheet with the patient names and the case numbers.
Points:
e1: comparison sheet
e2: show case numbers
e3: omit patient names

### r | f7cb051
Original: List carriers that came back empty on the midnight shift. Sort by return time.
Restated: Take the midnight shift carriers with an empty load, in order of return time.
Points:
e1: carriers
e2: empty returns
e3: midnight shift
e4: return time order

### r | f7cb052
Original: Which passed the same diverter twice on the way back?
Restated: Take the passes going the way back, group them by carrier and diverter, and keep only the groups with more than one pass.
Points:
e1: return trip
e2: same diverter
e3: two passes

### r | f7cb053
Original: Measure the gap from the second pass to arrival.
Restated: How many hours are there between the second pass and the arrival?
Points:
e1: measure interval
e2: start second pass
e3: end at arrival

### r | f7cb054
Original: Leave out the workshop loop but show its traffic separately.
Restated: Set aside the traffic on the workshop loop and show it separately.
Points:
e1: exclude workshop loop
e2: show its traffic
e3: separate view

### r | f7cb055
Original: If the destination changed mid-trip, charge the delay to the final station only.
Restated: Take the trips where the destination changed mid-trip and charge the delay to the final station only.
Points:
e1: destination changed
e2: mid-trip
e3: attribute delay
e4: final station only

### r | f7cb056
Original: Put the worst three stations on top by median delay.
Restated: For each station take the median delay, order stations by it, and put the worst three on top.
Points:
e1: stations
e2: top three
e3: descending median delay

### r | f7cb061
Original: Find our exclusions in the second quarter. Show the referee signals too.
Restated: Take the exclusions in the second quarter of exclusion time, put them together with the referee signals, and show these.
Points:
e1: exclusions
e2: our side
e3: second quarter
e4: referee signals

### r | f7cb062
Original: How many ended early when possession changed?
Restated: Count the games that ended because possession changed.
Points:
e1: count
e2: early endings
e3: possession changed

### r | f7cb063
Original: Split those by cap number and opposing team.
Restated: Group the games that ended early when possession changed by cap number and opposing team.
Points:
e1: early endings
e2: cap number
e3: opponent

### r | f7cb064
Original: Did anyone reenter before the flag went up?
Restated: Take the reentries before the flag went up, and check whether there are any.
Points:
e1: player reentry
e2: before flag raised
e3: check for any

### r | f7cb065
Original: Use the bench video when the clocks disagree by more than a second.
Restated: If the clock disagreement is more than 1 second, use the bench video; the clock to use when the clocks agree is missing.
Points:
e1: clocks disagree
e2: strictly over one second
e3: use video
e4: bench view

### r | f7cb066
Original: Mark uncertain calls in pencil on the review copy.
Restated: Take the calls that aren't certain and mark them in pencil on the review copy.
Points:
e1: uncertain calls
e2: pencil mark
e3: review copy

### r | f7cb071
Original: Bring up the loose pearls sorted on Monday. Leave out the auction lots.
Restated: Take the pearls sorted on Monday, leave out the auction lots, and bring those pearls up.
Points:
e1: pearls
e2: loose
e3: sorted Monday
e4: exclude auction lots

### r | f7cb072
Original: Which got a lower lustre grade under the second lamp?
Restated: Compare each pearl's lustre grade under the first lamp and under the second lamp, keep those where it dropped, and give me their pearl IDs.
Points:
e1: lustre grade
e2: lower
e3: second lamp

### r | f7cb073
Original: Show the surface marks separately from the colour notes.
Restated: Set aside the surface mark notes on the pearls and show them separately from the colour notes.
Points:
e1: surface marks
e2: show separately
e3: colour notes

### r | f7cb074
Original: Keep drilled pearls on the sheet but out of the matching pool.
Restated: Set aside the drilled pearls, keeping them on the sheet but out of the matching pool.
Points:
e1: drilled pearls
e2: visible on sheet
e3: exclude from matching

### r | f7cb075
Original: If two are equally close in size, favour the one with less pink overtone.
Restated: Find the pearls nearest in size. If there are two, take the one with the smallest pink overtone; otherwise give the pearl ID.
Points:
e1: two candidates
e2: equal size distance
e3: prefer one
e4: less pink overtone

### r | f7cb076
Original: Line up the matched pairs from smallest to largest.
Restated: Put the matched pairs in order of size, smallest to largest, and line them up.
Points:
e1: matched pairs
e2: arrange
e3: ascending size

### r | f7cb081
Original: Find the overnight recordings from the cast iron main. Keep the original audio.
Restated: Take the recordings of the cast iron main made overnight and keep the original audio.
Points:
e1: recordings
e2: overnight
e3: cast iron main
e4: preserve original audio

### r | f7cb082
Original: Which sensor pairs heard the same hiss?
Restated: Pair up the sensors that heard the same hiss.
Points:
e1: sensor pairs
e2: common hiss
e3: identify

### r | f7cb083
Original: Measure how much later it reached the east probe.
Restated: Subtract the arrival time at the other probe from the east probe arrival time.
Points:
e1: measure lag
e2: east probe
e3: relative to other sensor

### r | f7cb084
Original: Skip the stretches when the pumps were starting up.
Restated: Take the stretches where the pump wasn't starting up.
Points:
e1: exclude intervals
e2: pumps
e3: during startup

### r | f7cb085
Original: If the peak splits, keep both possible leak locations until the next listening round.
Restated: When the peak is split, keep both possible leak locations until the next listening round.
Points:
e1: split peak
e2: retain locations
e3: both candidates
e4: until next listening round

### r | f7cb086
Original: Mark those spots in metres from the upstream valve.
Restated: For each leak spot, give the distance in metres to the upstream valve.
Points:
e1: mark candidate spots
e2: metres
e3: from upstream valve

### r | f7cb091
Original: Show the clutches that hatched in the upper cabinet last month. Include the dam’s ID.
Restated: Take the clutches that hatched, in the upper cabinet, last month, and give me the dam ID for each. Show these clutches with the dam ID.
Points:
e1: gecko clutches
e2: upper cabinet
e3: last month
e4: dam identifier

### r | f7cb092
Original: How many eggs never opened in each clutch?
Restated: For each clutch, count the eggs that haven't been opened.
Points:
e1: count
e2: unhatched eggs
e3: per clutch

### r | f7cb093
Original: Compare hatch times for siblings kept on different shelves.
Restated: Pair up siblings on different shelves and compare their hatch times.
Points:
e1: compare hatch times
e2: siblings
e3: different shelves

### r | f7cb094
Original: Leave out eggs moved between shelves after the first week.
Restated: Take the eggs that weren't moved between shelves after the first week.
Points:
e1: exclude eggs
e2: moved between shelves
e3: after first week

### r | f7cb095
Original: If the hatch was only spotted at dawn, keep the whole interval since the last check.
Restated: When a hatch was spotted only at dawn, give the days between the last check and the hatch time.
Points:
e1: detected only at dawn
e2: keep interval
e3: from previous check
e4: avoid assigning exact time

### r | f7cb096
Original: Give me the range in days for each shelf.
Restated: Group the hatch intervals in days by shelf and, for each, give the largest minus the smallest.
Points:
e1: range
e2: days
e3: per shelf

### r | f7cb101
Original: Which writing samples arrived without a witness slip this morning? Group them by courier.
Restated: Take the writing samples that arrived this morning, leave out those with a witness slip, and group them by courier.
Points:
e1: writing samples
e2: missing witness slip
e3: this morning
e4: by courier

### r | f7cb102
Original: Set requested samples apart from ordinary correspondence.
Restated: Set aside the writing samples of the requested type.
Points:
e1: separate
e2: requested samples
e3: ordinary correspondence

### r | f7cb103
Original: Find pairs written with the same pen on different days.
Restated: Pair up writing samples written with the same pen but not on the same day.
Points:
e1: find pairs
e2: same pen
e3: different days

### r | f7cb104
Original: Leave copies visible but don't use them to form pairs.
Restated: Set aside the writing samples that are copies, pair up the last of them where the pen is the same, and then show the set-aside values.
Points:
e1: copies
e2: keep visible
e3: exclude from pairing

### r | f7cb105
Original: If two sheets share a number, show both scans under the earlier receipt.
Restated: When there are two sheets with the same number, show both scans under the earlier receipt.
Points:
e1: duplicate sheet number
e2: show scans
e3: both
e4: earlier receipt

### r | f7cb106
Original: Replace signatures with grey boxes in the public set only.
Restated: Take the public set with the signatures in the grey box.
Points:
e1: signatures
e2: grey boxes
e3: public set only



WRITE YOUR ANSWERS to the file named in your task: for every block, the same ### header line copied exactly, then one line per point: e1: kept or e1: lost, etc.
