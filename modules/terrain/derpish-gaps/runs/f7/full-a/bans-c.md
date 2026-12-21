### r | f7cb011
From the ball log, take the rattle check rows where the rattle check happened before warmup start and the rattle result was "failed", and give me the ball IDs.

### r | f7cb012
Always use the court, even when the ball has been replaced. Take the court origin rows in the ball log and add a "court" field to each, filled from the court it came off.

### r | f7cb013
Is the spare time within 2 minutes of the court time at either the north end or the south end of that court?

### r | f7cb014
Start the clock at the whistle's time, not at the complaint.

### r | f7cb015
If the reason isn't "timeout", use the earlier of the first and last of the whistles logged; otherwise use the whistle as logged.

### r | f7cb016
Take the whistles in the whistle log that have a delay in seconds greater than 0 and hand them to the referee.

### r | f7cb021
From the spring count, take the stags with an antler count of 2 and group them by enclosure.

### r | f7cb022
In the antler loss log, take the left-side entries, find the one with the earliest loss date, and give me that stag's ID.

### r | f7cb023
Match the sheds with the camera sightings by animal ID. For each shed, find the nearest camera sighting by distance.

### r | f7cb024
If the head was turned away, mark the side as "cannot judge"; otherwise use the side recorded on the shed.

### r | f7cb025
If the left antler location is within 50 metres of the right antler location, call them a pair; otherwise say not a pair.

### r | f7cb026
Take the finds that aren't in the matched finds, and draw a map of them by slope with north at the top, the way the requester wants it.

### r | f7cb031
Find the first train that is empty, and get its lap bar readings. If the spare train's status is "ran", use both those readings and the spare train's lap bar readings; otherwise just use those readings.

### r | f7cb032
Take the entries in the seat log where the pushes to latch is more than 1 and give me their seat IDs.

### r | f7cb033
For each row, compare the left outside seat with the right outside seat.

### r | f7cb034
Exclude the test dummy runs.

### r | f7cb035
When the count of bar failures in a row is 2, mark the whole car for a repeat check.

### r | f7cb036
Number the cars from the nose, put them in track position order, and print the car numbers in that order.

### r | f7cb041
From the iris sample log, take the rows matched under north light last week that have status "approved", and show them.

### r | f7cb042
I can't judge which looked greener under the fitting room lamps.

### r | f7cb043
Group them by pigment lot, get the backing shade for each lot, and show that.

### r | f7cb044
If the count of matching trials is 1, keep all trials; otherwise use the trials except those with a clear backing.

### r | f7cb045
For each remaining lot, take the last of its trials in order of lightness, then match those with the daylight reference by pigment lot.

### r | f7cb046
Add the case number to the sheet with the patient name, and let the requester get that.

### r | f7cb051
From the carrier log, take the entries with shift "midnight" and load "empty", and put them in order of return time.

### r | f7cb052
Group the passes on the way back by carrier and diverter, and give me the groups that have more than one pass.

### r | f7cb053
Measure the gap from the second pass to arrival, in minutes.

### r | f7cb054
Leave out the passes on the workshop loop, but show the workshop loop passes separately.

### r | f7cb055
If the destination changed mid-trip, use the last of the stations of the trip grouped by delay in cents; otherwise use the delay as recorded.

### r | f7cb056
Give me the first three stations in order of median delay.

### r | f7cb061
Take the exclusions whose exclusion time is in the second quarter, along with the referee signals in the second quarter, and show them.

### r | f7cb062
Count the games that ended early and had a possession change.

### r | f7cb063
Group them by cap number and opposing team.

### r | f7cb064
Is there any reentry whose reentry time is before the flag up time?

### r | f7cb065
If the distance between the bench clock and the scoreboard clock is more than 1 second, use the bench video; otherwise use the scoreboard clock.

### r | f7cb066
Take the calls marked uncertain and mark them in pencil on the review copy.

### r | f7cb071
Take the pearl sorts sorted on Monday that are loose, leave out the auction lots, and bring that up.

### r | f7cb072
Compare the lustre grade under the first lamp with the lustre grade under the second lamp.

### r | f7cb073
Show the surface marks separately from the colour notes.

### r | f7cb074
Take the drilled pearls out of the matching pool, and keep the drilled pearls on the sheet.

### r | f7cb075
If pearl A and pearl B are the same size, use the smaller of their pink overtones; otherwise say either pearl.

### r | f7cb076
Put the matched pairs in order of size.

### r | f7cb081
Take the recordings from the cast iron main that were made overnight, and keep their original audio.

### r | f7cb082
Pair up the sensors that have the same hiss signature.

### r | f7cb083
Measure how much later it reached the east probe.

### r | f7cb084
Take the stretches where the pump state is "starting up", and also get the stretches that aren't those.

### r | f7cb085
If the peak is split, use both leak location A and leak location B; otherwise use the single leak location. Make it last through the next listening round.

### r | f7cb086
Mark each spot in metres from the upstream valve.

### r | f7cb091
Take the clutches in the upper cabinet whose hatch date is in last month, and show them including the dam ID.

### r | f7cb092
Count the eggs that haven't been opened, for each clutch.

### r | f7cb093
Group the sibling eggs by shelf and compare them by hatch time.

### r | f7cb094
Leave out the eggs that were moved between shelves after the first week.

### r | f7cb095
If it was spotted at dawn, use the days between the last check and dawn; otherwise use the hatch time.

### r | f7cb096
For each shelf, subtract the smallest hatch days on that shelf from the largest, and tell me the results.

### r | f7cb101
Take the writing samples that arrived this morning and have an absent witness slip, and group them by courier.

### r | f7cb102
Set aside the samples that were requested.

### r | f7cb103
Pair up the writing samples that have the same pen but not the same day.

### r | f7cb104
Set aside the samples that are copies, leave the copies visible, and pair those up when they have the same pen but not the same day.

### r | f7cb105
If any sheets share a number, show both scans under the earlier receipt; otherwise no change.

### r | f7cb106
Take the sets that are the public set, and replace the signatures with grey boxes, but only for the public set.
