For each block below, someone wrote a request as steps. Using ONLY what the steps say, write the request back as one or two plain English sentences, the way the person probably said it. Don't add anything the steps don't say.

### r | F5B01
match by("recording before tuning"; "recording after tuning"; "mould number")
field(#1; "before pitch")
field(#1; "after pitch")
minus(#4; #3)
rounded to(#5; "1 decimal place, in cents")
keep(#6; "change is not zero")
message(you; #7; "reply")

### r | F5B02
count by("takes on either reel"; "mould number")
at least(#1; 2)
keep("takes on either reel"; #2)
do("put these takes aside")
hand to(Nan; #3)
because(#5; "Nan sorts these out")

### r | F5B03
until("the bell stops ringing"; do("leave the chalk mark"))
then(#1; do("rub the chalk mark off with your thumb"))

### r | F5B04
allowed only for("release a cracked bell for display"; "the founder")
because(#1; "the bell must not go back in the tower")

### r | F5B05
match by("swaps"; "envelopes"; "lot code")
not in("swap lot codes"; "envelope lot codes")
not in("envelope lot codes"; "swap lot codes")
put together(#2; #3)
message(you; #4; "one per line")

### r | F5B06
do("count each borrowed packet as out through Sunday, even if it comes back in Saturday's post")

### r | F5B07
keep("beans"; "among the last six")
hand to(Kit; #1)
because(#2; "germination tests")

### r | F5B08
do("fold the seed envelope top twice")
then(#1; do("clip the envelope shut"))
because(#1; "the tiny seeds can't slip out")

### r | F5B09
ahead of("pin a blue loop inside each left sleeve"; "the matinee"; "some time")
because(#1; "the understudy finds the arm by touch")

### r | F5B10
when("both twin puppets appear"; do("bill one wash of the shared costume"))
because(#1; "the twin puppets share a costume")
message(us; #1; "bill")

### r | F5B11
allowed only for("cut the strings"; "Bea")
ask("the director"; "a nod before Bea cuts the strings")

### r | F5B12
do("read the tags upside down from the pit")
pair up("tags"; "look alike")
message(you; #2; "reply")

### r | F5B13
do("read each boat's painted number on the hull")
not in("boats in the passage book"; "boats with sales tickets yesterday")
message(you; #2; "reply")

### r | F5B14
because("count two boats tied together as two"; "they take one turn in the lock")

### r | F5B15
rounded down to a multiple of("upstream level in centimetres"; "tick mark")
message(you; #1; "reply")

### r | F5B16
then("the last canoe leaves"; lasting("hold the empty chamber"; "10 minutes"))
hand to(Jo; #1)

### r | F5B17
keep("kiln loads"; "cooled more than 80 degrees Celsius in any sliding half hour")
because(#1; "we're tracking glaze cracks")
message(you; #2; "reply")

### r | F5B18
because("the probes are not averaged"; "a single hot spot is enough to spoil a shelf")

### r | F5B19
when("the lid is cold"; do("lay a strip of paper across the rim"))
then(#1; do("shut the lid on the paper strip"))

### r | F5B20
allowed only for("mark a shelf reusable"; "the firing lead")
then(do("photograph the bottom face of the shelf"); #1)

### r | F5B21
match by("stop list"; "pipes"; "rank and note")
do("circle gaps in pencil")
because(#2; "so the gaps can be erased later")

### r | F5B22
when("two notes beat together"; do("count the pulses for 15 seconds"))
times(#1; 4)

### r | F5B23
do("keep the original pipe pitch beside the corrected one")
hand to(Mae; "the pipe pitch corrections, on Fridays")

### r | F5B24
every nth("keys of the top octave, downwards, from the one just below the highest"; 2)
do("play these keys, downwards, in order")

### r | F5B25
not in("dawn tape minutes"; "stretches where the microphone was off")
each("dawn tapes"; "the quietest uninterrupted minute, excluding stretches where the microphone was off")
message(you; #2; "reply")

### r | F5B26
either("two stretches tie for quietest"; "the later one"; "the quietest one")
because(#1; "the first often has the speaker's footsteps in it")

### r | F5B27
allowed only for("the exact nest coordinates"; "field staff")
either("the viewer is field staff"; "the exact nest coordinates"; "the valley name")

### r | F5B28
do("fade the last 0.5 seconds of the clip to silence, without trimming the clip")

### r | F5B29
ahead of("show the translation above the stage"; "the singer comes in"; "one breath")
hand to(Max; "call the cue from the wings")

### r | F5B30
do("leave a blank slide where the joke lands")
because(#1; "nobody reads the punch line early")

### r | F5B31
match by("captions"; "cues"; "scene and bar")
because(#1; "the words repeat, so match even when they do")

### r | F5B32
lines of("each language")
length of(#1)
largest of(#2)
message(you; #3; "reply, per language")

### r | F5B33
do("trace the missing pane on paper from the inside")
then(#1; do("flip the tracing over before cutting"))
because(#2; "the glass has a good side")

### r | F5B34
do("measure the pane width at both ends")
rounded to a multiple of(#1; "0.5 millimetres")
message(you; #2; "reply")

### r | F5B35
allowed only for("approve a colour substitution"; "Sal")
because(#1; "a supplier's sample does not count as consent")

### r | F5B36
keep("offcuts"; "edge is not chipped")
match by(#1; "parent sheets"; "parent sheet")
do("put each unchipped offcut back beside its parent sheet")
keep("offcuts"; "edge is chipped")
do("put each chipped offcut in the red tub")

### r | F5B37
match by("hive deliveries"; "blossom diary"; "block")
field(#1; "first hive delivery")
field(#1; "first bloom")
days between(#2; #3)
more than(#4; "2 days")
keep("blocks"; #5)
message(you; #6; "reply")

### r | F5B38
do("count a hive moved at midnight against the new day")
according to(#1; "Lina's move book")

### r | F5B39
every nth("rows, numbered from row three"; 5)
do("leave these rows untouched for comparison")

### r | F5B40
divided by("fruit set count"; "flower count")
times(#1; 100)
rounded to(#2; "1 decimal place, as a percentage")
either("flowers were counted"; #3; "blank")
message(you; #4; "reply")

### r | F5B41
match by("roster"; "booth bookings"; "interpreter badge")
who can(#1; "cover both shows without changing booths")
message(you; #2; "reply")

### r | F5B42
either("the visiting pair is still signing"; "a later break"; "the first break after noon")
hand to("the visiting pair"; #1)

### r | F5B43
allowed only for("ask for a retake"; "the interpreter on camera")
hand to(Pat; "log the reason for the retake")

### r | F5B44
do("mirror the rehearsal feed")
do("keep the audience feed the right way round")

### r | F5B45
keep("samples"; "still detectable at opening, after being uncapped at closing, with no top-ups")
message(you; #1; "reply")

### r | F5B46
do("weigh each wick dry, in milligrams")
do("weigh each wick again after soaking, in milligrams")
minus(#2; #1)
message(you; #3; "gain in milligrams")

### r | F5B47
every("day"; do("pass the scent jars round in a different order"))
because(#1; "the first smell doesn't always get the best score")

### r | F5B48
when("someone says they smell nothing"; do("keep that answer separate from a skipped jar"))
hand to(Jules; "tally both the nothing-smelled answers and the skipped jars")

### r | F5B49
match by("embossed pages"; "print index"; "section number")
not in("print index sections"; "embossed sections")
not in("embossed sections"; "print index sections")
put together(#2; #3)
do("flag these missing sections in either copy, including the appendix")

### r | F5B50
do("run a finger backwards over the last line to catch flattened dots")

### r | F5B51
allowed only for("clear a correction"; "a second reader")
because(#1; "the person who made the correction may not clear it")

### r | F5B52
numbered from("pages from the first raised numeral"; 1)
because(#1; "the cover may have dots, but page one is the first raised numeral")

### r | F5B53
each("corners"; do("measure how far the edge has receded since sunrise, in millimetres"))
largest of(#1)
rounded up to(#2; "0 places, in whole millimetres")
message(you; #3; "reply")

### r | F5B54
each("the two wings"; do("catch the drips from each wing separately"))
hand to(Ren; "weigh the cups at dusk")

### r | F5B55
until("the seam disappears from the front row"; do("slide the light behind the block"))

### r | F5B56
when("the ice nose has broken twice"; do("retire the whole head for the day"))
because(#1; "there is time to recast it")

### r | F5B57
match by("narration"; "star cues"; "slide number")
keep(#1; "the voice starts over a second late")
message(you; #2; "reply")

### r | F5B58
do("dim the dome in three equal steps, waiting for the applause to die away before the last one")

### r | F5B59
allowed only for("restart the sky"; "the console operator")
hand to(Inez; "the house lights")

### r | F5B60
until("the last child points out the star"; do("leave one star on"))
because(#1; "that is how we know everyone can see it")



WRITE YOUR ANSWERS to the file named in your task: for every block, the same ### header line copied exactly, then your sentences.
