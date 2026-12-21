### F5B01
match by("recording one"; "recording two"; "mould number")
each(#1; minus(field(#1; "after tuning cents"); field(#1; "before tuning cents")))
rounded to(#2; 1)
keep(#3; not(is(#3; 0)))
### F5B02
group("both recording reels"; "mould number")
keep(#1; is(count(#1); 2))
do("put both takes of #2 aside")
hand to("Nan"; #2)
### F5B03
until("the bell stops ringing"; do("leave the chalk mark"))
then(#1; do("rub the chalk mark off with your thumb"))
### F5B04
allowed only for(do("release a cracked bell for display"); "the founder")
because(do("keep the cracked bell out of the tower"); "we don't want it going back in the tower")
### F5B05
match by("swaps"; "envelopes"; "lot code")
not in(field("swaps"; "lot code"); field("envelopes"; "lot code"))
not in(field("envelopes"; "lot code"); field("swaps"; "lot code"))
put together(#2; #3)
your way("the user"; #4)
### F5B06
with("borrowed packet"; "status"; "out through Sunday")
because(#1; "it may come back in Saturday's post")
### F5B07
last n of("beans"; 6)
hand to("Kit"; because(#1; "germination tests"))
### F5B08
ahead of(do("fold the seed envelope top twice"); do("clip the seed envelope"); "before")
because(#1; "the tiny seeds can't slip out")
### F5B09
each("left sleeves"; do("pin a blue loop inside it"))
ahead of(#1; "the matinee"; "before")
because(#2; "the understudy finds the arm by touch")
### F5B10
because(when("both twin puppets appear"; do("bill us one wash")); "the twin puppets share a costume")
### F5B11
allowed only for(do("cut the strings"); "Bea")
then(ask("the director"; "a nod"); #1)
### F5B12
do("read the tags upside down from the pit")
your way("the user"; "which pairs of tags look alike")
### F5B13
day before("today")
not in(field("passage book"; "painted hull number"); field("ticket sales"; "painted hull number"))
keep(#2; is(field("passage book"; "date"); #1))
### F5B14
with("tied pair of boats"; "boat count"; 2)
because(#1; "they take one turn in the lock")
### F5B15
rounded down to a multiple of("upstream level in centimetres"; "the gauge tick step")
your way("the user"; #1)
### F5B16
when("the last canoe leaves"; lasting(do("hold the empty chamber empty"); "10 minutes"))
hand to("Jo"; do("time it"))
### F5B17
keep("kiln loads"; more than("largest cooling drop in any sliding half hour"; "80 degrees Celsius"))
tell("the user"; #1)
because(#2; "tracking glaze cracks")
### F5B18
because(not(average of("the probes")); "a single hot spot is enough to spoil a shelf")
### F5B19
when("the lid is cold"; do("lay a strip of paper across the rim"))
then(#1; do("shut the lid on the paper"))
### F5B20
allowed only for(do("mark a shelf reusable"); "the firing lead")
then(do("take a photo of the bottom face"); #1)
### F5B21
match by("stop list"; "pipes"; "rank and note")
do("circle the gaps in pencil")
because(#2; "so I can erase them later")
### F5B22
when("two notes beat together"; do("count the pulses for 15 seconds"))
times(#1; 4)
### F5B23
do("keep the original pipe pitch beside the corrected one")
every("Friday"; hand to("Mae"; "the corrections"))
### F5B24
every nth("the keys of the top octave going downwards"; 2)
each(#1; do("play the key"))
### F5B25
each("dawn tapes"; smallest of("uninterrupted one-minute stretches with the microphone on"))
### F5B26
either(more than(count("quietest stretches"); 1); newest of("quietest stretches"; "time"); "the only quietest stretch")
because(#1; "the first often has my footsteps in it")
### F5B27
allowed only for("the exact nest coordinates"; "field staff")
either(is("the viewer"; "field staff"); "the exact nest coordinates"; "the valley name")
### F5B28
do("fade the last half second to silence without trimming the clip")
### F5B29
ahead of(do("put the translation above the stage"); "the singer comes in"; "one breath before")
hand to("Max"; do("call the cue from the wings"))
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
then(#1; do("flip the tracing before cutting"))
because(#2; "the glass has a good side")
### F5B34
rounded to a multiple of(both("the pane width at one end"; "the pane width at the other end"); "0.5 millimetres")
### F5B35
allowed only for(do("approve a colour substitution"); "Sal")
because(#1; "a supplier's sample doesn't count as consent")
### F5B36
each("offcuts"; either(is("the edge"; "chipped"); do("put it in the red tub"); do("put it back beside its parent sheet")))
### F5B37
do("check the hive deliveries against the blossom diary by block")
group("hive deliveries"; "block")
keep(keys of(#2); more than(days between("first hive delivery"; "first bloom"); 2))
### F5B38
with("the hive moved at midnight"; "counted on"; "the new day")
hand to("Lina"; do("keep the move book"))
### F5B39
every nth(from place("rows"; 3); 5)
not in("rows"; #1)
because(#2; "for comparison")
### F5B40
either(is empty("flowers counted"); "blank"; rounded to(times(divided by("fruit set"; "flowers counted"); 100); 1))
### F5B41
match by("the roster"; "the booth bookings"; "interpreter badge")
who can(#1; "cover both shows without changing booths")
### F5B42
either(not(is("the visiting pair"; "still signing")); hand to("the visiting pair"; "the first break after noon"); "not yet")
### F5B43
allowed only for(ask("a retake"); "the interpreter on camera")
hand to("Pat"; do("log the reason"))
### F5B44
do("mirror the rehearsal feed")
do("keep the audience feed the right way round")
### F5B45
keep("samples"; is("detectable at opening after being uncapped at closing"; "with no top-ups"))
### F5B46
do("weigh each wick dry and again after soaking")
each("wicks"; minus("weight after soaking in milligrams"; "dry weight in milligrams"))
your way("the user"; #2)
### F5B47
every("day"; do("pass the scent jars round in a different order"))
because(#1; "the first smell doesn't always get the best score")
### F5B48
either(is("the answer"; "they smell nothing"); "kept separate from a skipped jar"; "a skipped jar")
hand to("Jules"; "tally both")
### F5B49
match by("embossed pages"; "print index"; "section number")
put together(not in("print index sections"; "embossed sections"); not in("embossed sections"; "print index sections"))
because(#2; "the appendix is included")
### F5B50
do("run a finger backwards over the last line to catch flattened dots")
### F5B51
allowed only for(do("clear a correction"); "a second reader")
not(is allowed("the person who made the correction"; "clear it"))
### F5B52
numbered from("the pages from the first raised numeral"; 1)
because(#1; "the cover may have dots")
### F5B53
each("corners"; do("measure how far the edge has receded since sunrise"))
rounded up to(largest of(#1); 0)
### F5B54
group("drips"; "wing")
do("catch the drips from each wing separately")
hand to("Ren"; "weigh the cups at dusk")
### F5B55
until("the seam disappears from the front row"; do("slide the light behind the block"))
### F5B56
either(at least(count("breaks of the ice nose"); 2); do("retire the whole head for the day"); "keep going")
because(#1; "time to recast it")
### F5B57
match by("narration"; "star cues"; "slide number")
keep(#1; more than("the voice start delay"; "1 second"))
tell("the user"; #2)
### F5B58
do("dim the dome by one third")
then(#1; do("dim the dome by one third"))
then(#2; when("the applause dies away"; do("dim the dome by the last third")))
### F5B59
allowed only for(do("restart the sky"); "the console operator")
hand to("Inez"; do("handle the house lights"))
### F5B60
until("the last child points it out"; do("leave one star on"))
because(#1; "we know everyone can see it")
