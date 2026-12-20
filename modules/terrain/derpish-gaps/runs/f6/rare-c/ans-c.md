### D6011
keep(strikes; both(is(day; "Sunday"), is(time; "dawn")))
keep(#1; not(is(kind; "practice")))
keep(#2; is(pitch; "flat"))
field("bell"; #3)

### D6012
keep(strikes; both(is(day; "Sunday"), is(time; "dawn")))
keep(#1; not(is(kind; "practice")))
keep(#2; is(pitch; "flat"))
each(#3; field("cents low"; first of(strikes)))

### D6013
any where(bells; both(is(pitch; "recovered by noon"), not(is(adjustment; "tuning cut"))))

### D6014
match by(noon recordings; dawn recordings; bell)
missing: keep each pair even when one of its two files is absent

### D6015
each(pairs; do("play the quieter take first, at original speed"))

### D6016
when(is(pair; "marked doubtful"); not in(recital mix; both(take A; take B)))

### D6021
keep(cuffs; not(is(kind; "replica")))
keep(#1; is(outside edge picots; "broken"))

### D6022
keep(cuffs; not(is(kind; "replica")))
keep(#1; is(outside edge picots; "broken"))
each(#2; divided by(count(breaks); divided by(surviving edge; "10 cm")))

### D6023
keep(cuffs; not(is(kind; "replica")))
keep(#1; is(outside edge picots; "broken"))
first of(in order of(#2; "breaks per 10 cm, most first"))
match by(#3; intake photos; cuff)
tell("me"; #4)

### D6024
each(new breaks; do("trace in blue on a copy"))
not(is(intake image; "changed"))

### D6025
each(keep(breaks; is(meet; "another break")); ask("me"; "combine these two breaks?"))

### D6026
each(cuffs; do("make a treatment slip, lender name left out"))

### D6031
keep(flights; is(day; "yesterday"))
keep(#1; is(species; "hawk"))
keep(#2; is before(time left ridge; time lure moved))

### D6032
keep(flights; is(day; "yesterday"))
keep(#1; is(species; "hawk"))
keep(#2; is before(time left ridge; time lure moved))
each(#3; field("distance from glove in metres"; "at that instant"))

### D6033
keep(fixes; not(more than(age of fix; "5 seconds")))
do("show gaps as gaps")

### D6034
keep(returns; is(direction; "from above"))
first of(#1)
with(#2; "playback speed"; "half")
with(#3; "glove position"; "centre")
do(#4)

### D6035
when(first of(is within(bird; glove; "6 metres")); do("pause playback"))

### D6036
then(do("approve this frame"), message("apprentice"; "that frame"; "channel not stated"))

### D6041
keep(boats; both(is(direction; "eastbound"), is(position at dusk; "below lock seven")))
in order of(#1; "hull length, longest first")

### D6042
pair up(boats; "fit together in one chamber end to end with 1 metre to spare")
first of(#1)

### D6043
pair up(not in(boats; keep(boats; is(cargo; "fuel"))); "fit together")

### D6044
keep(lockings; is(time; "after now"))
missing: only the next three of these
in order of(#2; time)
each(#3; field("water used"; #3))
your way("me"; "draw these lockings in order, with the water used under each")

### D6045
when(is(upper gate; "stuck"); do("freeze the queue"))
allowed only for("edit notes"; me)

### D6046
then(is(upper gate; "cleared"); do("resume from the last confirmed passage"))

### D6051
keep(sorts; both(is(case; "lowercase"), is(day; "today")))
keep(#1; is(nick side; "wrong side"))

### D6052
keep(sorts; both(is(case; "lowercase"), is(day; "today")))
keep(#1; is(nick side; "wrong side"))
count by(#2; both("mould", "body size"))

### D6053
keep(pours; is(defect rate; times(rate of previous pour; 2)))

### D6054
each(suspect letters; both(do("print a proof upright"), do("print a proof inverted")))

### D6055
keep(suspect letters; is(upright and inverted; "identical"))
do(#1)

### D6056
until(is(second caster signs; "yes"); do("hold their trays"))

### D6061
keep(sections of borehole K; is(ash band crosses saw cut; "yes"))
in order of(#1; "depth, shallowest first")
tell("me"; #2)

### D6062
is within(band thickness of half A; band thickness of half B; "1 mm")

### D6063
when(any where(halves; is(status; "missing")); do("label the comparison incomplete"))

### D6064
your way("me"; "plot thickness against depth, zero at the top")
each(missing sections; do("draw a break"))

### D6065
allowed only for(do("switch to age, selected band kept on screen"); me)

### D6066
do("export the visible interval, both scales in separate columns")

### D6071
keep(grand pianos; is(black key on second soft repetition; "sticks"))

### D6072
keep(black keys; both(is(sticks on visit one; "yes"), is(sticks on visit two; "yes")))

### D6073
minus(as it was at(return time; "after bushings eased"); as it was at(return time; "before bushings eased"))

### D6074
your way("me"; "keyboard map, slower returns shaded darker, untested keys hatched")

### D6075
do("tap a key")
in order of(its two tests; "visit order")

### D6076
allowed only for(do("mute the playback with the space bar, keeping my place"); me)

### D6081
keep(loops; both(is(closed; "last weekend"), more than(vertical error; "2 metres")))

### D6082
keep(loops; both(is(closed; "last weekend"), more than(vertical error; "2 metres")))
each(#1; first of(in order of(legs; "downhill slope, steepest first")))

### D6083
less than(mismatch after reversing that leg alone; mismatch now)

### D6084
your way("me"; "overlay the trial route in dots on the original plan")
do("pin the entrance in place")

### D6085
keep(station names; is(near; "bat roost"))
each(#1; do("hide the name on public copies"))
missing: how near the bat roost a station must be is not stated

### D6086
can("me"; "undo that redaction on one copy without rebuilding the survey")

### D6091
keep(panels; both(is(shape; "triangular"), is(use; "staysail")))
with(#1; "roll"; "narrower")
do(with(#2; "grain"; "lengthwise"))

### D6092
every nth(panels; 2)
with(#1; "orientation"; "end for end")
minus(total of panels; total of #2)

### D6093
not(any where(seam allowances; is(overlaps; "chalked flaw")))

### D6094
first of(in order of(panels; "area, smallest first"))
do(with(#1; "position"; "clear of the chalked flaw"))
minus("waste after move in square centimetres"; "waste before move in square centimetres")

### D6095
when(is(tie; "yes"); do(first of(in order of(tied panels; "distance to selvage"))))

### D6096
with(this cutting sheet; "date"; "today")
do("save as a dated trial, cutting sheet not replaced")

### D6101
keep(frames of take four; both(is(left eye; "jumps"), is(head; "still")))

### D6102
each(adjacent exposures; minus(pupil position in pixels in later exposure; pupil position in pixels in earlier exposure))

### D6103
keep(jumps; is(reverses on next exposure; "yes"))
do("flag these")

### D6104
each(flags; do("loop three frames on either side of the flag"))
with(#1; "flagged frame hold"; times("normal hold"; 2))

### D6105
your way("me"; "overlay the previous pose faintly on the current one")

### D6106
when(is(fix; "accepted by me"); do("clear just that flag, loop keeps running"))

