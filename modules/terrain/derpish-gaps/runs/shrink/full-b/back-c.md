For each block below, someone wrote a request as steps. Using ONLY what the steps say, write the request back as one or two plain English sentences, the way the person probably said it. Don't add anything the steps don't say.

### r | F5B01
ask("requester"; "how many cents of change counts as drifted")
#1 = match by("first recording"; "second recording"; "mould number")
#2 = each(#1; rounded to(minus(field(#1; "pitch after tuning in cents"); field(#1; "pitch before tuning in cents")); 1))
#3 = keep(#1; not(is(#2; 0)))

### r | F5B02
#1 = group("all takes on both recording reels"; "mould number")
#2 = count each(#1)
when(more than(#2; 1); hand to("Nan"; "both takes of each doubled mould number"))

### r | F5B03
do("leave the chalk mark on the bell")
when("the bell stops ringing"; do("rub off the chalk mark with thumb"))

### r | F5B04
allowed only for("release a cracked bell for display"; "the founder")
because(do("keep the cracked bell out of the tower"); "it must not go back in the tower")

### r | F5B05
#1 = match by("swaps"; "envelopes"; "lot code")
lines of(put together(not in("lot codes of swaps"; "lot codes of envelopes"); not in("lot codes of envelopes"; "lot codes of swaps")))

### r | F5B06
#1 = days from("date the packet is borrowed"; "Sunday")
each(#1; always("packet counted as out, even if it comes back in Saturday's post"))

### r | F5B07
#1 = last n of("beans"; 6)
hand to("Kit"; because(do("keep #1 for germination tests"); "germination tests"))

### r | F5B08
then(do("fold the seed envelope top twice"); do("clip the envelope shut"))
because(then(do("fold the seed envelope top twice"); do("clip the envelope shut")); "tiny seeds can't slip out")

### r | F5B09
ahead of(do("pin a blue loop inside each left sleeve"); "the matinee"; "immediately")
because(do("pin a blue loop inside each left sleeve"); "the understudy finds the arm by touch")

### r | F5B10
because(always("the twin puppets share one costume"); "they share a costume")
when("both twin puppets appear"; message("us"; "one wash charge"; "bill"))

### r | F5B11
then(ask("the director"; "nod for Bea to cut the strings"); allowed only for("cut the strings"; "Bea"))
allowed only for("cut the strings"; "Bea")

### r | F5B12
#1 = do("read the tags upside down from the pit")
tell("me"; pair up(#1; "look alike"))

### r | F5B13
#1 = days from("yesterday"; "yesterday")
#2 = not in(match by("passage book"; "sales"; "painted hull number"); "sales")

### r | F5B14
times(count("tied pairs of boats"); 2)
because(always("a tied pair counts as two boats"); "they take one turn in the lock")

### r | F5B15
rounded down to a multiple of("upstream level in centimetres"; "one tick mark")

### r | F5B16
when("the last canoe leaves"; hand to("Jo"; lasting("hold the empty chamber"; "10 minutes")))

### r | F5B17
keep("kiln loads"; any where("temperature readings in each sliding half hour"; more than("drop in degrees Celsius"; 80)))
because(keep("kiln loads"; any where("temperature readings in each sliding half hour"; more than("drop in degrees Celsius"; 80))); "tracking glaze cracks")

### r | F5B18
not(average of("the probes"))
because(not(average of("the probes")); "a single hot spot is enough to spoil a shelf")

### r | F5B19
when(is("the lid"; "cold"); then(do("lay a strip of paper across the rim"); do("shut the lid on the paper")))

### r | F5B20
then(do("photograph the bottom face of the shelf"); allowed only for("mark a shelf reusable"; "the firing lead"))

### r | F5B21
#1 = match by("stop list"; "pipes"; "rank and note")
do("circle the gaps in pencil")
because(do("circle the gaps in pencil"); "they can be erased later")

### r | F5B22
do("count the pulses for fifteen seconds")
times(count("pulses counted for fifteen seconds"); 4)

### r | F5B23
every("Friday"; hand to("Mae"; "the pipe corrections"))
do("keep the original pipe pitch beside the corrected one")

### r | F5B24
#1 = in order of("keys of the top octave"; "highest first")
#2 = not in(#1; every nth(#1; 2))
do("play the keys in #2 downwards")

### r | F5B25
each("dawn tapes"; smallest of(not in("uninterrupted one-minute stretches"; "stretches with the microphone off")))

### r | F5B26
either(is("two stretches of tape"; "tied for quietest"); later of("first stretch"; "second stretch"); smallest of("stretches of tape"))
because(later of("first stretch"; "second stretch"); "the first often has my footsteps in it")

### r | F5B27
allowed only for("get the exact nest coordinates"; "field staff")
either(is("viewer"; "field staff"); "exact nest coordinates"; "the valley name")

### r | F5B28
do("fade the last 0.5 seconds of the clip to silence")
not(do("trim the clip"))

### r | F5B29
ahead of(do("put the translation above the stage text"); "the singer comes in"; "one breath")
hand to("Max"; "call the cue from the wings")

### r | F5B30
do("leave a blank slide where the joke lands")
because(do("leave a blank slide where the joke lands"); "nobody reads the punch line early")

### r | F5B31
match by("captions"; "cues"; "scene and bar")
always("captions with repeated words are still matched")

### r | F5B32
each("languages"; largest of(length of("each line in that language")))

### r | F5B33
then(do("trace the missing pane on paper from the inside"); then(do("flip the tracing over"); do("cut the glass")))
because(do("flip the tracing over"); "the glass has a good side")

### r | F5B34
each("both ends of the pane"; rounded to a multiple of("pane width in millimetres"; "0.5 millimetres"))

### r | F5B35
allowed only for("approve a colour substitution"; "Sal")
not(is("a supplier's sample"; "consent"))

### r | F5B36
each("offcuts"; either(is("edge"; "chipped"); do("put in the red tub"); do("put back beside its parent sheet")))

### r | F5B37
#1 = match by("hive deliveries"; "blossom diary"; "block")
keep("blocks"; more than(days between("first hive delivery"; "first bloom"); 2))

### r | F5B38
do("count a hive moved at midnight against the new day")
hand to("Lina"; "the move book")

### r | F5B39
#1 = from place("rows"; 3)
#2 = every nth(#1; 5)
do("leave #2 untouched")
because(do("leave #2 untouched"); "for comparison")

### r | F5B40
either(is empty("flowers counted"); "blank"; rounded to(times(divided by("fruit counted"; "flowers counted"); 100); 1))

### r | F5B41
#1 = match by("roster"; "booth bookings"; "interpreter badge")
who can(#1; "cover both shows without changing booths")

### r | F5B42
held when("the visiting pair is still signing"; hand to("visiting pair"; "the first break after noon"); "still signing")

### r | F5B43
allowed only for("ask for a retake"; "the interpreter on camera")
hand to("Pat"; "log the reason")

### r | F5B44
do("mirror the rehearsal feed")
not(do("mirror the audience feed"))

### r | F5B45
keep("samples"; both(is("still detectable at opening"; "yes"); not(is("topped up between closing and opening"; "yes"))))

### r | F5B46
do("weigh each wick dry")
do("weigh each wick again after soaking")
tell("me"; each("wicks"; minus("weight after soaking in milligrams"; "weight dry in milligrams")))

### r | F5B47
every("day"; do("pass the scent jars round in a different order"))
because(do("pass the scent jars round in a different order"); "the first smell doesn't always get the best score")

### r | F5B48
hand to("Jules"; count by("jar answers"; "kind: smells nothing or skipped"))

### r | F5B49
put together(not in("sections of the embossed copy"; "sections of the print index"); not in("sections of the print index"; "sections of the embossed copy"))
always("the appendix counts as a section")
do("flag the missing sections in either copy")

### r | F5B50
do("run a finger backwards over the last line")
because(do("run a finger backwards over the last line"); "to catch flattened dots")

### r | F5B51
allowed only for("clear a correction"; "a second reader")
not(is("the person who made the correction"; "clearing it"))

### r | F5B52
always("page one is the first raised numeral, even if the cover has dots")
do("count pages from the first raised numeral")

### r | F5B53
#1 = each("corners"; minus("edge at sunrise in millimetres"; "edge now in millimetres"))
rounded up to(largest of(#1); 0)
do("measure how far the edge has receded at each corner since sunrise")

### r | F5B54
do("catch the drips from each wing in its own cup")
hand to("Ren"; "weigh the cups at dusk")

### r | F5B55
until("the seam disappears from the front row"; do("slide the light behind the block"))

### r | F5B56
when(more than(count("breaks of the ice nose"); 1); lasting("retire the whole head", "one day"))
because(lasting("retire the whole head"; "one day"); "time to recast it")

### r | F5B57
#1 = match by("narration"; "star cues"; "slide number")
tell("me"; keep(#1; more than("seconds the voice starts late"; 1)))

### r | F5B58
then(do("dim the dome by one third"); then(do("dim the dome by one third"); when("the applause has died away"; do("dim the dome by one third"))))

### r | F5B59
allowed only for("restart the sky"; "the console operator")
hand to("Inez"; "the house lights")

### r | F5B60
until("the last child points out the star"; do("leave one star on"))
because(do("leave one star on"); "everyone can see it")



WRITE YOUR ANSWERS to the file named in your task: for every block, the same ### header line copied exactly, then your sentences.
