For each block below, someone wrote a request as steps. Using ONLY what the steps say, write the request back as one or two plain English sentences, the way the person probably said it. Don't add anything the steps don't say.

### r | F5B01
match by("bell recordings", "bell recordings", "mould number")
each(#1; minus("cents after tuning", "cents before tuning"))
rounded to(#2; 1)
keep(#3; not(is(#3; 0)))

### r | F5B02
group("takes on both reels", "mould number")
count each(#1)
keep(#1; more than(#2; 1))
hand to("Nan"; do(#3; "put aside both takes"))

### r | F5B03
then(until("bell stops ringing"; do("leave the chalk mark")); do("rub off the chalk mark with thumb"))

### r | F5B04
allowed only for("release a cracked bell for display", "the founder")
because(#1; "the cracked bell must not go back in the tower")

### r | F5B05
match by("swaps", "envelopes", "lot code")
not in(field("lot code"; "swaps"); field("lot code"; "envelopes"))
not in(field("lot code"; "envelopes"); field("lot code"; "swaps"))
lines of(put together(#2; #3))

### r | F5B06
because(always("borrowed packet is out through Sunday"); "it may come back in Saturday's post")

### r | F5B07
hand to("Kit"; do(last n of("beans"; 6); "keep for germination tests"))

### r | F5B08
do("fold seed envelope top twice")
then(#1; do("clip the seed envelope"))
because(#2; "tiny seeds can't slip out")

### r | F5B09
each("left sleeves"; do("pin a blue loop inside"))
ahead of(#1; "the matinee"; "before")
because(#2; "the understudy finds the arm by touch")

### r | F5B10
when("both twin puppets appear"; message("us"; "one wash bill"; "usual billing route"))
because(#1; "the twin puppets share one costume")

### r | F5B11
ask("the director"; "a nod")
allowed only for("cut the strings", "Bea")
then(#1; #2)

### r | F5B12
do("read the tags upside down from the pit")
pair up(#1; "look alike")
tell(#2; "me")

### r | F5B13
day before("today")
not in(field("painted hull number"; "boats in passage book on #1"); field("painted hull number"; "sales on #1"))

### r | F5B14
because(count("the two boats tied together"); "they take one turn in the lock")

### r | F5B15
rounded down to a multiple of("upstream level in centimetres"; "the tick spacing")
your way("me"; #1)

### r | F5B16
lasting(do("hold the empty chamber"); "ten minutes")
then(do("the last canoe leaves"); #1)
hand to("Jo"; do(#2; "time it"))

### r | F5B17
keep("kiln loads"; any where("sliding 30 minutes"; more than("cooling in °C"; 80)))
tell(#1; "me")
because(#2; "tracking glaze cracks")

### r | F5B18
largest of("probe readings")
because(#1; "a single hot spot spoils a shelf")

### r | F5B19
do("lay a strip of paper across the rim")
do("shut the lid on it")
when("the lid is cold"; then(#1; #2))

### r | F5B20
then(do("photo of the bottom face of the shelf"); allowed only for("mark a shelf reusable", "the firing lead"))

### r | F5B21
match by("stop list", "pipes", "rank and note")
do("circle gaps in pencil")
because(#2; "so I can erase them later")

### r | F5B22
count("pulses in 15 seconds")
times(#1; 4)
when("two notes beat together"; #2)

### r | F5B23
do("keep the original pipe pitch beside the corrected pitch")
every("Friday"; hand to("Mae"; "the pipe corrections"))

### r | F5B24
every nth("keys of the top octave"; 2)
do(#1; "play downwards")

### r | F5B25
each("dawn tapes"; smallest of("uninterrupted one-minute stretches with the microphone on"))
tell(#1; "me")

### r | F5B26
either(is(count("stretches tied for quietest"); 2); later of("the two tied stretches", "the two tied stretches"); "the quietest stretch")
because(#1; "the first often has my footsteps in it")

### r | F5B27
allowed only for("the exact nest coordinates", "field staff")
tell("the valley name"; "everyone else")

### r | F5B28
do("fade the last 0.5 seconds to silence without trimming the clip")

### r | F5B29
ahead of(do("put the translation above the stage"); "the singer comes in"; "one breath before")
hand to("Max"; do("call the cue from the wings"))

### r | F5B30
do("leave a blank slide where the joke lands")
because(#1; "so nobody reads the punch line early")

### r | F5B31
match by("captions", "cues", "scene and bar")

### r | F5B32
each("languages"; largest of(length of("lines in that language")))

### r | F5B33
do("trace the missing pane on paper from the inside")
then(#1; do("flip the tracing before you cut"))
because(#2; "the glass has a good side")

### r | F5B34
both("pane width at one end", "pane width at the other end")
rounded to a multiple of(#1; "0.5 mm")
tell(#2; "me")

### r | F5B35
allowed only for("approve a colour substitution", "Sal")
because(#1; "a supplier's sample does not count as consent")

### r | F5B36
match by("offcuts", "parent sheets", "parent sheet")
keep(#1; not(is("edge chipped"; "yes")))
do(keep(#1; is("edge chipped"; "yes")); "put in the red tub")

### r | F5B37
match by("hive deliveries", "blossom diary", "block")
keep("blocks"; more than(days between("first bloom", "first hive delivery"); 2))

### r | F5B38
because(do("count a hive moved at midnight against the new day"); "the move book")
hand to("Lina"; do("keep the move book"))

### r | F5B39
(no steps)

### r | F5B40
divided by("fruit set count"; "flower count")
times(#1; 100)
rounded to(#2; 1)
either(is empty("flowers counted"); "blank"; #3)
tell(#4; "me")

### r | F5B41
match by("roster", "booth bookings", "interpreter badge")
who can(#1; "cover both shows without changing booths")
tell(#2; "me")

### r | F5B42
first of("breaks after noon")
held when("they are still signing"; hand to("the visiting pair"; #1); "still signing")

### r | F5B43
allowed only for("ask for a retake", "the interpreter on camera")
hand to("Pat"; do("log the reason"))

### r | F5B44
hand to("me"; do("mirror the rehearsal feed"))
do("keep the audience feed unmirrored")

### r | F5B45
keep("samples"; lasting("detectable at opening after being uncapped at closing"; "all night, with no top-ups"))

### r | F5B46
do("weigh each wick dry and again after soaking, in milligrams")
each("wicks"; minus("weight after soaking in mg"; "weight dry in mg"))
tell(#2; "me")

### r | F5B47
every("day"; do("pass the scent jars round in a different order"))
because(#1; "the first smell does not always get the best score")

### r | F5B48
either(is("answer"; "smell nothing"); "a nothing-smelled answer kept apart from a skipped jar"; "a skipped jar")
hand to("Jules"; do(#1; "tally both"))

### r | F5B49
match by("embossed pages", "print index", "section number")
not in("sections in print index, including appendix"; "embossed sections")
not in("embossed sections, including appendix"; "sections in print index")
do(put together(#2; #3); "flag as missing")

### r | F5B50
do("run a finger backwards over the last line")
because(#1; "to catch flattened dots")

### r | F5B51
allowed only for("clear a correction", "a second reader")
not(is allowed("the person who made the correction", "clear it"))

### r | F5B52
numbered from("pages with raised numerals"; 1)

### r | F5B53
each("corners"; minus("edge position at sunrise in mm"; "edge position now in mm"))
largest of(#1)
rounded up to(#2; 0)
tell(#3; "me")

### r | F5B54
each("two wings"; do("catch the drips"))
hand to("Ren"; do("weigh the cups at dusk"))

### r | F5B55
until("the seam disappears from the front row"; do("slide the light behind the block"))

### r | F5B56
either(at least(count("ice nose breaks"); 2); do("retire the whole head for the day"); "carry on")
because(#1; "there is time to recast it")

### r | F5B57
match by("narration", "star cues", "slide number")
keep(#1; more than(minus("voice start in seconds"; "cue time in seconds"); 1))
tell(#2; "me")

### r | F5B58
do("dim the dome to one third")
do("dim the dome to two thirds")
do("dim the dome to off in the last step")

### r | F5B59
allowed only for("restart the sky", "the console operator")
hand to("Inez"; do("handle the house lights"))

### r | F5B60
until("the last child points it out"; do("leave one star on"))
because(#1; "shows that everyone can see it")



WRITE YOUR ANSWERS to the file named in your task: for every block, the same ### header line copied exactly, then your sentences.
