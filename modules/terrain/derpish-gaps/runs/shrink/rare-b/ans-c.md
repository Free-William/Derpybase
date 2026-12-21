### F5B01
match by("bell tuning recordings, before"; "bell tuning recordings, after"; "mould number")
each(#1; minus(field("cents"; "after"); field("cents"; "before")))
rounded to(#2; 1)
### F5B02
count by("takes on either recording reel"; "mould number")
keep("takes on either recording reel"; more than(#1; 1))
hand to("Nan"; "both takes of each mould number in #1 counted more than once, put aside")
### F5B03
until("the bell stops ringing"; do("leave the chalk mark"))
then(#1; do("rub off the chalk mark with the thumb"))
### F5B04
allowed only for("releasing a cracked bell for display"; "the founder")
because(#1; "the cracked bell must not go back in the tower")
### F5B05
match by("swaps"; "envelopes"; "lot code")
not in("lot codes of swaps"; "lot codes of envelopes")
not in("lot codes of envelopes"; "lot codes of swaps")
tell("the user"; put together(#2; #3))
### F5B06
with("borrowed packet"; "status"; "out through Sunday, even if returned in Saturday's post")
### F5B07
hand to("Kit"; "keep the last 6 beans for germination tests")
### F5B08
do("fold the top of the seed envelope twice, before clipping")
because(#1; "the tiny seeds must not slip out")
### F5B09
each("left sleeves"; do("pin a blue loop inside"))
ahead of(#1; "the matinee"; "before")
because(#2; "the understudy finds the arm by touch")
### F5B10
both("puppet A appears"; "puppet B appears")
tell("billing"; "one wash charged each time #1 is true")
### F5B11
allowed only for("cutting the strings"; "Bea")
ask("the director"; "a nod before Bea cuts the strings")
### F5B12
do("read the tags upside down from the pit")
pair up(#1; "look alike")
tell("you"; #2)
### F5B13
day before("today")
not in("boats in the passage book for #1"; "sales for #1, matched by painted hull number")
tell("the user"; #2)
### F5B14
with("tied pair"; "count"; "2")
because(#1; "the pair takes one turn in the lock")
### F5B15
rounded down to a multiple of("upstream level in centimetres"; "tick mark spacing")
your way("the user"; #1)
### F5B16
then(do("last canoe leaves"); lasting("hold the empty chamber"; "10 minutes"))
hand to("Jo"; "time the hold")
### F5B17
keep("kiln loads"; any where("temperature drops in any sliding 30 minutes"; more than(#1; "80 °C")))
tell("the user"; #1)
because(#2; "tracking glaze cracks")
### F5B18
not(average of("probes"))
because(#1; "a single hot spot spoils a shelf")
### F5B19
when("the lid is cold"; do("lay a strip of paper across the rim and shut the lid on it"))
### F5B20
allowed only for("marking a shelf reusable"; "the firing lead")
then(do("take a photo of the bottom face"); do("mark the shelf reusable"))
### F5B21
match by("stop list"; "pipes"; "rank and note")
do("circle gaps in pencil")
because(#2; "they can be erased later")
### F5B22
do("count the pulses for 15 seconds")
when("two notes beat together"; times(#1; 4))
### F5B23
with("pipe pitch record"; "original pitch"; "kept beside the corrected one")
hand to("Mae"; "the corrections, on Fridays")
### F5B24
every nth("keys of the top octave, counted down from the one below the highest"; 2)
not in("keys of the top octave"; #1)
do("play the keys in #2, downwards")
### F5B25
not in("uninterrupted minutes of each dawn tape"; "minutes where the microphone was off")
each("dawn tapes"; first of(in order of(#1; "loudness")))
tell("the user"; #2)
### F5B26
either("tied for quietest"; last of("the tied stretches"); "the quietest stretch")
because(#1; "the first often has footsteps in it")
### F5B27
allowed only for("exact nest coordinates"; "field staff")
either(is("viewer"; "field staff"); "the exact nest coordinates"; "the valley name")
### F5B28
do("fade the last 0.5 seconds of the clip to silence, without trimming")
### F5B29
ahead of("show the translation above the stage"; "the singer comes in"; "one breath")
hand to("Max"; "call the cue from the wings")
### F5B30
do("leave a blank slide where the joke lands")
because(#1; "nobody reads the punch line early")
### F5B31
match by("captions"; "cues"; "scene and bar")
because(#1; "the words repeat")
### F5B32
each("languages"; largest of(length of("lines of this language")))
tell("the user"; #1)
### F5B33
do("trace the missing pane on paper from the inside")
then(#1; do("flip the tracing before cutting"))
because(#2; "the glass has a good side")
### F5B34
rounded to a multiple of(both("pane width at the top"; "pane width at the bottom"); "0.5 mm")
tell("the user"; #1)
### F5B35
allowed only for("approving a colour substitution"; "Sal")
because(#1; "a supplier's sample is not consent")
### F5B36
each("offcuts"; either(is("the edge of the offcut"; "chipped"); "put in the red tub"; "put back beside its parent sheet"))
### F5B37
match by("hive deliveries"; "blossom diary"; "block")
keep("blocks in #1"; more than(days between("first hive delivery"; "first bloom"); "2 days"))
tell("the user"; #2)
### F5B38
with("hive move at midnight"; "day"; "the new day")
hand to("Lina"; "keep the move book")
### F5B39
numbered from("rows"; 1)
every nth("rows from row three on"; 5)
do("leave the rows in #2 untouched, for comparison")
### F5B40
either(is empty("flowers counted"); "blank"; rounded to(times(divided by("fruit set"; "flowers counted"); 100); 1))
### F5B41
match by("roster"; "booth bookings"; "interpreter badge")
who can(#1; "cover both shows without changing booths")
tell("the user"; #2)
### F5B42
first of("breaks after noon")
held when(hand to("the visiting pair"; "the first break after noon"); is("the visiting pair"; "still signing"); "they are still signing")
### F5B43
allowed only for("asking for a retake"; "the interpreter on camera")
hand to("Pat"; "log the reason")
### F5B44
do("mirror the rehearsal feed")
with("audience feed"; "mirrored"; "no")
### F5B45
keep("samples"; lasting("detectable at opening after uncapping at closing, with no top-ups"; "all night"))
tell("the user"; #1)
### F5B46
do("weigh each wick dry, and again after soaking, in mg")
each("wicks"; minus("weight after soaking, in mg"; "weight dry, in mg"))
tell("the user"; #2)
### F5B47
every("day"; do("pass the scent jars round in a different order"))
because(#1; "the first smell does not always get the best score")
### F5B48
with("answer"; "record"; "smells nothing, kept separate from a skipped jar")
hand to("Jules"; "tally both")
### F5B49
match by("embossed pages"; "print index"; "section number")
put together(not in("sections of the embossed copy, appendix included"; "sections of the print copy"); not in("sections of the print copy"; "sections of the embossed copy, appendix included"))
tell("the user"; #2)
### F5B50
do("run a finger backwards over the last line to catch flattened dots")
### F5B51
allowed only for("clearing a correction"; "a second reader")
not(is("the clearer"; "the person who made the correction"))
### F5B52
numbered from("pages, from the first raised numeral"; 1)
because(#1; "the cover may have dots, and page one is the first raised numeral")
### F5B53
do("measure at each corner how far the edge has receded since sunrise, in mm")
rounded up to(largest of(#1); 0)
tell("the user"; #2)
### F5B54
each("two wings"; do("catch the drips separately"))
hand to("Ren"; "weigh the cups at dusk")
### F5B55
until("the seam disappears from the front row"; do("slide the light behind the block"))
### F5B56
at least(count("breaks of the ice nose"); 2)
either(#1; do("retire the whole head for the day"); "no change")
because(#2; "we have time to recast it")
### F5B57
match by("narration"; "star cues"; "slide number")
keep(#1; more than(minus("voice start time"; "cue time"); "1 second"))
tell("the user"; #2)
### F5B58
do("dim the dome to one-third brightness, in three equal steps")
until("applause has died away"; do("hold the dome at two-thirds brightness"))
then(#2; do("dim the dome to zero, the last step"))
### F5B59
allowed only for("restarting the sky"; "the console operator")
hand to("Inez"; "the house lights")
### F5B60
until("the last child points out the star"; do("leave one star on"))
because(#1; "it shows everyone can see it")
