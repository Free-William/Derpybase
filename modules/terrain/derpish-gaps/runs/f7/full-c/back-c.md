For each block below, someone wrote a request as steps. Using ONLY what the steps say, write the request back as one or two plain English sentences, the way the person probably said it. Don't add anything the steps don't say.

### r | f7cb011
keep("rattle checks"; is before("check time"; "warmup"))
keep(#1; is("rattle result"; "failed"))
field("ball ID"; #2)

### r | f7cb012
always("replaced balls, too")
match all by("balls"; "courts"; "court it came off")

### r | f7cb013
any where("spares at each end of the court"; is within("spare time"; "court end time"; "2 minutes"))

### r | f7cb014
do("start the clock at the whistle, not at the complaint")

### r | f7cb015
keep("whistles"; not(is("whistle type"; "timeout")))
either(is(count(#1); 2); earlier of(first of(#1); last of(#1)); #1)

### r | f7cb016
keep("whistle delays"; more than("delay in seconds"; "0 seconds"))
hand to("referee"; #2)

### r | f7cb021
keep("stags at spring count"; is("antler count"; 2))
group(#1; "enclosure")

### r | f7cb022
keep("antler losses"; is("side"; "left"))
field("stag ID"; oldest of(#1; "loss date"))

### r | f7cb023
each("sheds"; nearest of(keep("camera sightings"; is("animal ID"; "same animal")); "distance"))

### r | f7cb024
is("head view"; "turned away")
either(#1; unsure as("cannot judge"; "side"); "side")

### r | f7cb025
pair up("antler finds"; is between(distance between("antler A"; "antler B"); 0 metres; 50 metres))

### r | f7cb026
pair up("antler finds"; is between(distance between("antler A"; "antler B"); 0 metres; 50 metres))
not in("antler finds"; #1)
your way("the user"; "map of #2 by slope, with north at the top")

### r | f7cb031
first of(keep("trains"; is empty("train load")))
either(is("spare train"; "ran"); put together(#1; "spare train"); #1)
field("lap bar readings"; #2)

### r | f7cb032
keep("seat latch records"; is at least("push count"; 2))

### r | f7cb033
each("rows"; compare("outside seat left"; "outside seat right"))

### r | f7cb034
keep("runs"; not(is("run type"; "test dummy")))
each(#1; compare("outside seat left"; "outside seat right"))

### r | f7cb035
keep("cars"; is at least("bar failures in a row"; 2))
each(#1; do("mark whole car for a repeat check"))

### r | f7cb036
in order of("car numbers"; "track position from the nose")
do("print the car numbers in this order")

### r | f7cb041
keep("iris samples"; is one of("match date"; days from("last Monday"; "last Sunday")))
keep(#1; is("match light"; "north light"))
keep(#2; is("status"; "approved"))
do("show these samples")

### r | f7cb042
keep("trials"; is("lamp"; "fitting room lamps"))
field("sample ID"; largest of(field("green reading"; #1)))

### r | f7cb043
group("matched iris samples"; "pigment lot")
each(#1; field("backing shade"; #1))

### r | f7cb044
is(count("matched iris samples"); 1)
keep("matched iris samples"; not(is("backing"; "clear")))
either(#1; "matched iris samples"; #2)

### r | f7cb045
group("remaining trials"; "pigment lot")
each(#1; field("trial ID"; largest of(field("lightness"; #1))))
match by(#2; "daylight reference"; "pigment lot")

### r | f7cb046
with("the sheet"; "patient names"; "case numbers")

### r | f7cb051
keep("carriers"; is("shift"; "midnight"))
keep(#1; is empty("load"))
in order of(#2; "return time")

### r | f7cb052
keep("passes"; is("direction"; "way back"))
group(#1; "carrier and diverter")
keep(#2; more than(count(#2); 1))

### r | f7cb053
hours between("second pass"; "arrival")

### r | f7cb054
set aside("traffic"; is("loop"; "workshop loop"))
do("show the workshop loop traffic separately", #1)

### r | f7cb055
keep("trips"; is("destination changed mid-trip"; "yes"))
do("charge the delay to the final station only", #1)

### r | f7cb056
each("stations"; median of("delay"))
in order of(#1; "median delay")
do("put the worst three stations on top", last n of(#2; 3))

### r | f7cb061
keep("exclusions"; is(quarter of("exclusion time"); 2))
put together(#1; "referee signals")
do("show these", #2)

### r | f7cb062
keep("games"; is("end reason"; "possession changed"))
count(#1)

### r | f7cb063
group("games that ended early when possession changed"; "cap number and opposing team")

### r | f7cb064
keep("reentries"; is before("reentry time"; "flag up time"))
not(is empty(#1))

### r | f7cb065
either(more than("clock disagreement"; "1 second"); "bench video"; missing: "the clock to use when the clocks agree")

### r | f7cb066
keep("calls"; is("certain"; "no"))
do("mark these in pencil on the review copy", #1)

### r | f7cb071
keep("pearls"; is("sorted day"; "Monday"))
keep(#1; not(is("lot type"; "auction")))
do("bring up these pearls", #2)

### r | f7cb072
compare("lustre grade under first lamp"; "lustre grade under second lamp")
keep(#1; less than("change"; 0))
field("pearl ID"; #2)

### r | f7cb073
set aside("pearl notes"; is("note type"; "surface mark"))
do("show the surface marks separately from the colour notes", #1)

### r | f7cb074
set aside("pearls"; is("drilled"; "yes"))
do("keep drilled pearls on the sheet, out of the matching pool", #1)

### r | f7cb075
nearest of("pearls"; "size distance")
either(is(count(#1); 2); smallest of(field("pink overtone"; #1)); field("pearl ID"; #1))

### r | f7cb076
in order of("matched pairs"; "size, smallest to largest")
do("line up", #1)

### r | f7cb081
keep("recordings"; is("pipe"; "cast iron main"))
keep(#1; is("period"; "overnight"))
do("keep the original audio of", #2)

### r | f7cb082
pair up("sensors"; is("heard"; "same hiss"))

### r | f7cb083
minus("east probe arrival time"; "arrival time at the other probe")

### r | f7cb084
keep("stretches"; not(is("pump state"; "starting up")))

### r | f7cb085
when(is("peak"; "split"); lasting("both possible leak locations"; "until the next listening round"))

### r | f7cb086
each("leak spots"; distance between("spot in metres"; "upstream valve"))

### r | f7cb091
keep("clutches"; is("hatched"; "yes"))
keep(#1; is("cabinet"; "upper"))
keep(#2; is("hatch month"; "last month"))
field("dam ID"; #3)
do("show these clutches with the dam ID", #3)

### r | f7cb092
each("clutches"; count(keep("eggs"; is("opened"; "no"))))

### r | f7cb093
pair up("siblings"; is("shelf"; "different"))
each(#1; compare("hatch time A"; "hatch time B"))

### r | f7cb094
keep("eggs"; not(is("moved between shelves after the first week"; "yes")))

### r | f7cb095
when(is("hatch spotted"; "only at dawn"); days between("last check"; "hatch time"))

### r | f7cb096
each(group("hatch intervals in days"; "shelf"); minus(largest of("hatch interval"); smallest of("hatch interval")))

### r | f7cb101
keep("writing samples"; is("arrival"; "this morning"))
keep(#1; not(is("witness slip"; "yes")))
group(#2; "courier")

### r | f7cb102
set aside("writing samples"; is("type"; "requested"))

### r | f7cb103
pair up("writing samples"; both(is("pen"; "same pen"); not(is("day"; "same day"))))

### r | f7cb104
set aside("writing samples"; is("copy"; "yes"))
pair up(last of(values of(#1)); is("pen"; "same pen"))
values of(#1)

### r | f7cb105
when(is(count by("sheets"; "number"); 2); do("show both scans under the earlier receipt"))

### r | f7cb106
with("public set"; "signatures"; "grey box")



WRITE YOUR ANSWERS to the file named in your task: for every block, the same ### header line copied exactly, then your sentences.
