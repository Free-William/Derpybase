For each block below, someone wrote a request as steps. Using ONLY what the steps say, write the request back as one or two plain English sentences, the way the person probably said it. Don't add anything the steps don't say.

### r | F5B01
match by("recordings before tuning"; "recordings after tuning"; "mould number")
each(#1; rounded to(minus(field(item; "pitch in cents after tuning"); field(item; "pitch in cents before tuning")); 1))
keep(#2; not(is(item; 0)))

### r | F5B02
either(is(count by("takes on either recording reel"; "mould number"); 2); because(hand to("Nan"; "both takes"); "Nan sorts these out"); "nothing")

### r | F5B03
then(do("leave the chalk mark until the bell stops ringing"); do("rub it off with your thumb"))

### r | F5B04
allowed only for("release a cracked bell for display"; "the founder")
not("cracked bell goes back in the tower")

### r | F5B05
match by("swaps"; "envelopes"; "lot code")
put together(not in(field("swaps"; "lot code"); field("envelopes"; "lot code")); not in(field("envelopes"; "lot code"); field("swaps"; "lot code")))
lines of(#2)

### r | F5B06
days from("date packet borrowed"; "Sunday")
always("packet comes back in Saturday's post")

### r | F5B07
because(last n of("beans"; 6); "they are kept for germination tests")
hand to("Kit"; "germination tests on those beans")

### r | F5B08
because(do("fold the seed envelope top twice before clipping it"); "tiny seeds can't slip out")

### r | F5B09
by(each("left sleeves"; do("pin a blue loop inside")); "the matinee")
because(#1; "the understudy finds the arm by touch")

### r | F5B10
because(when("both twin puppets appear"; hand to("billing"; "one wash")); "the twin puppets share a costume")

### r | F5B11
allowed only for("cut the strings"; "Bea")
then(hand to("the director"; "give the nod"); do("cut the strings"))

### r | F5B12
do("read the tags upside down from the pit")
pair up(#1; "look alike")
tell(#2; "me")

### r | F5B13
day before("today")
match by(field(#1; "passage book"); field(#1; "sales"); "painted hull number")
keep(#2; is empty(item))

### r | F5B14
because(count("boats"); "two boats tied together count as two")

### r | F5B15
rounded down to a multiple of("upstream level in cm"; "1 cm")

### r | F5B16
lasting("the empty chamber held after the last canoe leaves"; "10 minutes")
hand to("Jo"; "time it")

### r | F5B17
because(keep("kiln loads"; more than("cooling in any sliding half hour"; "80 °C")); "tracking glaze cracks")

### r | F5B18
not(average of("probes"))
because(#1; "a single hot spot is enough to spoil a shelf")

### r | F5B19
when(is("the lid"; "cold"); do("lay a strip of paper across the rim and shut the lid on it"))

### r | F5B20
allowed only for("mark a shelf reusable"; "the firing lead")
then(do("photograph the bottom face"); do("mark the shelf reusable"))

### r | F5B21
match by("stop list"; "pipes"; "rank and note")
because(do("circle gaps in pencil"); "they can be erased later")

### r | F5B22
when("two notes beat together"; times(count("pulses counted for 15 seconds"); 4))

### r | F5B23
every("Friday"; hand to("Mae"; "the corrections"))

### r | F5B24
do("play the top octave downwards, skipping every other key starting with the key just below the highest")

### r | F5B25
each("dawn tapes"; smallest of(keep("uninterrupted one-minute stretches"; not(is("the microphone"; "off")))))

### r | F5B26
either(more than(count("stretches tied for quietest"); 1); newest of("stretches tied for quietest"; "time"); "the quietest stretch")
because(#1; "the first often has my footsteps in it")

### r | F5B27
allowed only for("see the exact nest coordinates"; "field staff")
either(is allowed("everyone else"; "see the exact nest coordinates"); "the exact nest coordinates"; "the valley name")

### r | F5B28
do("fade the last 0.5 seconds to silence without trimming the clip")

### r | F5B29
ahead of(do("put the translation above the stage"); "the singer comes in"; "one breath")
hand to("Max"; "call the cue from the wings")

### r | F5B30
because(do("leave a blank slide where the joke lands"); "so nobody reads the punch line early")

### r | F5B31
match by("captions"; "cues"; "scene and bar")
because(#1; "the words repeat")

### r | F5B32
group("subtitle lines"; "language")
each(#1; largest of(each(lines of(item); length of(item))))

### r | F5B33
then(do("trace the missing pane on paper from the inside"); do("flip the tracing before cutting"))
because(#1; "the glass has a good side")

### r | F5B34
rounded to a multiple of(both("pane width at the top"; "pane width at the bottom"); "0.5 mm")

### r | F5B35
allowed only for("approve a colour substitution"; "Sal")
not(is("a supplier's sample"; "consent"))

### r | F5B36
match by(keep("offcuts"; not(is(item; "chipped"))); "parent sheets"; "parent sheet")
do("put chipped offcuts in the red tub")

### r | F5B37
match by("hive deliveries"; "blossom diary"; "block")
keep(#1; more than(days between(field(item; "first bloom"); field(item; "first hive")); 2))

### r | F5B38
hand to("Lina"; "keep the move book")

### r | F5B39
every nth(from place("rows"; 3); 5)
because(do("leave these rows untouched"); "for comparison")

### r | F5B40
either(is empty("flowers counted"); "blank"; rounded to(times(divided by(count("fruit set"); count("flowers counted")); 100); 1))

### r | F5B41
match by("roster"; "booth bookings"; "interpreter badge")
who can(#1; "cover both shows without changing booths")

### r | F5B42
either(not(is("the visiting pair"; "still signing")); hand to("the visiting pair"; "the first break after noon"); "no break given")

### r | F5B43
allowed only for("ask for a retake"; "the interpreter on camera")
hand to("Pat"; "log the reason")

### r | F5B44
do("mirror the rehearsal feed")
do("keep the audience feed the right way round")

### r | F5B45
keep("samples"; "still detectable at opening after being uncapped at closing, with no top-ups")

### r | F5B46
do("weigh each wick dry and again after soaking")
each("wicks"; minus(field(item; "weight after soaking in mg"); field(item; "dry weight in mg")))

### r | F5B47
every("day"; do("pass the scent jars round in a different order"))
because(#1; "the first smell does not always get the best score")

### r | F5B48
when("someone says they smell nothing"; do("record it separately from a skipped jar"))
hand to("Jules"; "tally both")

### r | F5B49
match by("embossed pages"; "print index"; "section number")
do(put together(not in("print index sections"; "embossed sections"); not in("embossed sections"; "print index sections")))

### r | F5B50
do("run a finger backwards over the last line to catch flattened dots")

### r | F5B51
allowed only for("clear a correction"; "a second reader")
not(is allowed("the person who made it"; "clear a correction"))

### r | F5B52
numbered from("pages from the first raised numeral"; 1)
because(#1; "page one is the first raised numeral even if the cover has dots")

### r | F5B53
do("measure how far the edge has receded since sunrise at each corner")
rounded up to(largest of("recession at each corner in mm"); 0)

### r | F5B54
each("the two wings"; do("catch the drips separately"))
hand to("Ren"; "weigh the cups at dusk")

### r | F5B55
until(is("the seam"; "gone from the front row"); do("slide the light behind the block"))

### r | F5B56
because(either(at least(count("ice nose breaks"); 2); do("retire the whole head for the day"); "keep going"); "time to recast it")

### r | F5B57
match by("narration"; "star cues"; "slide number")
keep(#1; more than(field(item; "voice start offset"); "1 second"))
tell(#2; "me")

### r | F5B58
do("dim the dome in three equal steps, waiting for applause to die away before the last step")

### r | F5B59
allowed only for("restart the sky"; "the console operator")
hand to("Inez"; "the house lights")

### r | F5B60
until("the last child points out the star"; do("leave one star on"))
because(#1; "that is how we know everyone can see")



WRITE YOUR ANSWERS to the file named in your task: for every block, the same ### header line copied exactly, then your sentences.
