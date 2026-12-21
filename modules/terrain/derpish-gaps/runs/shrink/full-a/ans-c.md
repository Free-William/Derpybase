### F5B01
match by("before tuning recordings"; "after tuning recordings"; "mould number")
each(#1; minus(field("cents", After); field("cents", Before)))
rounded to(#2; 1)
keep(#3; not(is(#3; 0)))

### F5B02
count by(put together(Reel1; Reel2); "mould number")
keep(#1; more than(#1; 1))
either(is empty(#2); "nothing to do"; hand to("Nan"; "put both takes aside"))

### F5B03
until("the bell stops ringing"; do("leave the chalk mark"))
then(#1; do("rub the chalk mark off with thumb"))

### F5B04
allowed only for("release a cracked bell for display"; "the founder")
because(do("keep the cracked bell out of the tower"); "we don't want it going back in the tower")

### F5B05
not in(field("lot code"; Swaps); field("lot code"; Envelopes))
not in(field("lot code"; Envelopes); field("lot code"; Swaps))
put together(#1; #2)
your way("the user"; #3)

### F5B06
lasting("borrowed packet counted as out"; days from("Saturday"; "Sunday"))
because(#1; "it counts as out even if it comes back in Saturday's post")

### F5B07
hand to("Kit"; last n of(Beans; 6))
because(#1; "germination tests")

### F5B08
do("fold the seed envelope top twice")
then(#1; do("clip the envelope"))
because(#2; "the tiny seeds can't slip out")

### F5B09
each("left sleeve"; do("pin a blue loop inside it"))
ahead of(#1; "the matinee"; "before")
because(#2; "the understudy finds the arm by touch")

### F5B10
when(both("the twin puppets appear"; "the shared costume is in use"); message("us"; "bill for one wash"; "invoice"))

### F5B11
allowed only for("cut the strings"; "Bea")
then(ask("the director"; "a nod to cut the strings"); do("cut the strings"))

### F5B12
do("read the tags upside down from the pit")
your way("the user"; keep(#1; "look alike"))

### F5B13
day before("today")
keep(Passages; is(field("date"; Passages); #1))
not in(field("hull number"; #2); field("hull number"; Sales))
tell("the user"; #3)

### F5B14
count(Boats)
because(#1; "tied boats count as two each, though they take one turn in the lock")

### F5B15
rounded down to a multiple of("upstream level in centimetres"; "1 cm")
your way("the user"; #1)

### F5B16
then("the last canoe leaves"; lasting(do("hold the empty chamber"); "10 minutes"))
hand to("Jo"; "time the hold")

### F5B17
keep("kiln loads"; more than(field("cooling in any sliding half hour", #1); "80 °C"))
your way("the user"; #1)
because(#2; "tracking glaze cracks")

### F5B18
because(largest of(Probes); "a single hot spot is enough to spoil a shelf")
not(average of(Probes))

### F5B19
when(is("the lid"; "cold"); then(do("lay a strip of paper across the rim"); do("shut the lid on it")))

### F5B20
allowed only for("mark a shelf reusable"; "the firing lead")
then(do("photograph the bottom face"); do("mark the shelf reusable"))

### F5B21
match by("stop list"; "pipes"; "rank and note")
do("circle gaps in pencil")
because(#2; "the user can erase them later")

### F5B22
when("two notes beat together"; times(do("count the pulses for 15 seconds"); 4))

### F5B23
do("keep the original pipe pitch beside the corrected one")
every("Friday"; hand to("Mae"; "the corrections"))

### F5B24
do(every nth("keys of the top octave, going down from the one just below the highest"; 2))

### F5B25
each("dawn tape"; smallest of(not in("uninterrupted one-minute stretches"; "stretches with the microphone off")))

### F5B26
newest of("tied quietest stretches"; "start time")
because(#1; "the first often has the user's footsteps in it")

### F5B27
allowed only for("the exact nest coordinates"; "field staff")
do("show everyone else the valley name")

### F5B28
do("fade the last 0.5 seconds to silence without trimming the clip")

### F5B29
ahead of(do("put the translation above the stage"); "the singer comes in"; "one breath")
hand to("Max"; "call the cue from the wings")

### F5B30
do("leave a blank slide where the joke lands")
because(#1; "nobody reads the punch line early")

### F5B31
match by("captions"; "cues"; "scene and bar")

### F5B32
group("lines"; "language")
each(#1; largest of(length of(#1)))

### F5B33
do("trace the missing pane on paper from the inside")
then(#1; do("flip the tracing"))
ahead of(#2; do("cut the glass"); "before")
because(#3; "the glass has a good side")

### F5B34
rounded to a multiple of(both("the width at the top end"; "the width at the bottom end"); "0.5 mm")

### F5B35
allowed only for("approve a colour substitution"; "Sal")
because(not(is("a supplier's sample counts as consent"; "yes")); "a supplier's sample doesn't count as consent")

### F5B36
each("offcut"; either(is("the edge"; "chipped"); do("put it in the red tub"); do("put it back beside its parent sheet")))

### F5B37
match by("hive deliveries"; "blossom diary"; "block")
keep(#1; more than(days between("first hive"; "first bloom"); 2))

### F5B38
hand to("Lina"; "keep the move book")
because(do("count a hive moved at midnight against the new day"); "the move book rule")

### F5B39
do("leave untouched", every nth(from place(Rows; 3); 5))
because(#1; "comparison")

### F5B40
either(is(count of flowers counted; 0); "blank"; rounded to(times(divided by(fruit set; flowers counted); 100); 1))

### F5B41
who can(match by("roster"; "booth bookings"; "interpreter badge"); "cover both shows without changing booths")

### F5B42
held when(is("the visiting pair"; "still signing"); hand to("the visiting pair"; "the first break after noon"); "still signing")

### F5B43
allowed only for("ask for a retake"; "the interpreter on camera")
hand to("Pat"; "log the reason")

### F5B44
do("mirror the rehearsal feed")
do("keep the audience feed the right way round")

### F5B45
keep("samples"; is("still detectable at opening after being uncapped at closing, with no top-ups"; "yes"))

### F5B46
each("wick"; minus(do("weigh after soaking, in milligrams"); do("weigh dry, in milligrams")))

### F5B47
every("day"; do("pass the scent jars round in a different order"))
because(#1; "the first smell doesn't always get the best score")

### F5B48
group("jar answers"; "smell nothing or skipped")
hand to("Jules"; "tally both groups")

### F5B49
not in(field("section number"; "print index"); field("section number"; "embossed pages"))
not in(field("section number"; "embossed pages"); field("section number"; "print index"))
put together(#1; #2)
do("flag the missing sections in either copy, including the appendix")

### F5B50
do("run a finger backwards over the last line to catch flattened dots")

### F5B51
allowed only for("clear a correction"; "a second reader")

### F5B52
numbered from("pages from the first raised numeral"; 1)

### F5B53
each("corner"; do("measure how far the edge has receded since sunrise, in millimetres"))
rounded up to(largest of(#1); 0)

### F5B54
each("wing"; do("catch the drips from the wing"))
hand to("Ren"; "weigh the cups at dusk")

### F5B55
until("the seam disappears from the front row"; do("slide the light behind the block"))

### F5B56
either(more than(count("breaks of the ice nose"); 1); do("retire the whole head for the day"); "no action")
because(#1; "time to recast it")

### F5B57
match by("narration"; "star cues"; "slide number")
keep(#1; more than(field("delay in seconds", #1); 1))
tell("the user"; #2)

### F5B58
do("dim the dome in three equal steps")
missing: wait for applause to die away before the last step (no time unit fits the wait word)

### F5B59
allowed only for("restart the sky"; "the console operator")
hand to("Inez"; "the house lights")

### F5B60
until("the last child points it out"; do("leave one star on"))
because(#1; "that's how we know everyone can see it")
