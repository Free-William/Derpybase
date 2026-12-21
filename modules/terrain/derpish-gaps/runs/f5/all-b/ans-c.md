### F5B01
match by(recording 1; recording 2; "mould number")
rounded to(each(#1; minus(field(#1; "pitch in cents"); field(#1; "pitch in cents"))); 1)

### F5B02
count by(both recording reels; "mould number")
when(any where(#1; is(#1; 2)); hand to("Nan"; do("put both takes aside")))

### F5B03
then(until("the bell stops ringing"; do("leave the chalk mark")); do("rub it off with your thumb"))

### F5B04
because(allowed only for("release a cracked bell for display"; "the founder"); "we don't want it going back in the tower")

### F5B05
match by(swaps; envelopes; "lot code")
not in(field(swaps; "lot code"); field(envelopes; "lot code"))
not in(field(envelopes; "lot code"); field(swaps; "lot code"))

### F5B06
lasting("borrowed packet counted as out, even if it returns in Saturday's post"; "through Sunday")

### F5B07
last n of("beans"; 6)
hand to("Kit"; do("take care of the last six beans for germination tests"))

### F5B08
because(then(do("fold the seed envelope top twice"); do("clip it shut")); "the tiny seeds can't slip out")

### F5B09
ahead of(each("left sleeve"; do("pin a blue loop inside")); "the matinee"; "")
because(#1; "the understudy finds the arm by touch")

### F5B10
when(both("puppet 1 appears"; "puppet 2 appears"); message("billing"; "one wash charge each time both puppets appear"; "bill us"))

### F5B11
then(ask("the director"; "a nod"); allowed only for("cut the strings"; "Bea"))

### F5B12
do("read the tags upside down from the pit")
your way("the user"; "pairs of tags that look alike")

### F5B13
day before("today")
not in(field("passage book on that day"; "hull number"); field("sales on that day"; "hull number"))

### F5B14
count("boats, with each tied pair counted as two")
missing: one lock turn for each pair of boats tied together

### F5B15
your way("the user"; rounded down to a multiple of("upstream level in centimetres"; "1 whole mark"))

### F5B16
then("the last canoe leaves"; lasting("the empty chamber held"; "10 minutes"))
hand to("Jo"; do("time it"))

### F5B17
because(keep("kiln loads"; any where("sliding 30-minute windows"; more than("cooling in degrees Celsius"; "80 degrees Celsius"))); "we're tracking glaze cracks")

### F5B18
because(not(average of("probes")); "a single hot spot is enough to spoil a shelf")

### F5B19
when(is("the lid"; "cold"); then(do("lay a strip of paper across the rim"); do("shut the lid on it")))

### F5B20
then(do("photograph the bottom face of the shelf"); allowed only for("mark a shelf reusable"; "the firing lead"))

### F5B21
match by("stop list"; "pipes"; "rank")
because(do("circle gaps in pencil"); "they can be erased later")

### F5B22
when("two notes beat together"; times(count("pulses in 15 seconds"); 4))

### F5B23
match by("original pipe pitch"; "corrected pipe pitch"; "pipe")
every("Friday"; hand to("Mae"; do("make the corrections")))

### F5B24
every nth("keys of the top octave, counted down from the one just below the highest"; 2)
do("play the remaining keys of the top octave downwards")

### F5B25
not in("uninterrupted minutes of each dawn tape"; "stretches where the microphone was off")
each("dawn tape"; smallest of("loudness of each uninterrupted minute"))
tell("the user"; #2)

### F5B26
when("two stretches tie for quietest"; later of("stretch 1"; "stretch 2"))
because(#1; "the first often has footsteps in it")

### F5B27
allowed only for("the exact nest coordinates"; "field staff")
either(is allowed("everyone else"; "see the exact nest coordinates"); "the exact nest coordinates"; "the valley name")

### F5B28
do("fade the last 0.5 seconds to silence, without trimming the clip")

### F5B29
ahead of(do("put the translation above the stage"); "the singer comes in"; "one breath")
hand to("Max"; do("call the cue from the wings"))

### F5B30
because(do("leave a blank slide where the joke lands"); "nobody reads the punch line early")

### F5B31
match by("captions"; "cues"; "scene and bar")

### F5B32
each("language"; largest of("line lengths in characters, spaces included"))

### F5B33
because(then(do("trace the missing pane on paper from the inside"); do("flip the tracing before cutting")); "the glass has a good side")

### F5B34
rounded to a multiple of("pane width at both ends"; "0.5 millimetres")

### F5B35
allowed only for("approve a colour substitution"; "Sal")
not(is("a supplier's sample"; "consent"))

### F5B36
each("offcut"; either(is("the edge"; "chipped"); do("put it in the red tub"); do("put it back beside its parent sheet")))

### F5B37
match by("hive deliveries"; "blossom diary"; "block")
keep("blocks"; more than(days between("first bloom"; "first hive delivery"); "2 days"))

### F5B38
do("count a hive moved at midnight against the new day")
hand to("Lina"; do("keep the move book"))

### F5B39
every nth("rows"; 5)
do("leave those rows untouched for comparison")
missing: starting with row three, which every nth does not pick

### F5B40
rounded to(times(divided by("fruit set"; "flowers counted"); 100); 1)
either(is empty("flowers counted"); ""; #1)

### F5B41
match by("roster"; "booth bookings"; "interpreter badge")
who can(#1; "cover both shows without changing booths")

### F5B42
either(is("the visiting pair"; "still signing"); "no break"; hand to("the visiting pair"; first of("breaks after noon")))

### F5B43
allowed only for("ask for a retake"; "the interpreter on camera")
hand to("Pat"; do("log the reason"))

### F5B44
do("mirror the rehearsal feed")
do("keep the audience feed the right way round")

### F5B45
keep("samples"; both("still detectable at opening"; "uncapped at closing with no top-ups"))

### F5B46
each("wick"; do("weigh it dry"))
each("wick"; do("weigh it again after soaking"))
each("wick"; minus("weight after soaking in mg"; "dry weight in mg"))
tell("the user"; #3)

### F5B47
every("day"; do("pass the scent jars round in a different order"))
because(#1; "the first smell doesn't always get the best score")

### F5B48
group("answers"; "answer type: said they smell nothing, or skipped jar")
hand to("Jules"; do("tally both groups"))

### F5B49
match by("embossed pages"; "print index"; "section number")
any of(not in("print index sections"; "embossed sections, including the appendix"); not in("embossed sections, including the appendix"; "print index sections"))

### F5B50
do("run a finger backwards over the last line to catch flattened dots")

### F5B51
allowed only for("clear a correction"; "a second reader")
not(is("the person who made the correction"; "a second reader"))

### F5B52
do("count pages from the first raised numeral as page one, even if the cover has dots")

### F5B53
each("corner"; do("measure how far the edge has receded since sunrise"))
rounded up to(largest of("edge recession in millimetres"); 0)

### F5B54
do("catch the drips from each wing")
group("drips"; "wing")
when("dusk"; hand to("Ren"; do("weigh the cups")))

### F5B55
until("the seam disappears from the front row"; do("slide the light behind the block"))

### F5B56
because(when(is(count("ice nose breaks"); 2); do("retire the whole head for the day")); "we have time to recast it")

### F5B57
match by("narration"; "star cues"; "slide number")
tell("the user"; keep("narration start points"; more than("voice delay in seconds"; "1 second")))

### F5B58
do("dim the dome in the first two of three equal steps")
missing: wait for the applause to die away before the last step, with no set time
do("dim the dome by the last equal step")

### F5B59
allowed only for("restart the sky"; "the console operator")
hand to("Inez"; do("handle the house lights"))

### F5B60
because(until("the last child points the star out"; do("leave one star on")); "everyone can see it")
