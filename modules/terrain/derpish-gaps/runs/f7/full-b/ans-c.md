### f7cb011
keep("balls"; is("rattle check before warmup"; "failed"))
field(#1; "ball ID")

### f7cb012
always("court it came off, even if it has been replaced")
field("balls"; "court it came off")
match by("balls"; "courts"; "court")

### f7cb013
field("court ends"; "spare time")
is within(#1; "court time"; "2 minutes")
any where("court ends"; #2)

### f7cb014
field("whistles"; "time")
missing: start the clock at the whistle, not at the complaint

### f7cb015
is("whistle"; "timeout")
count("whistles")
is at least(#2; "2")
either(#3; earlier of("whistle 1"; "whistle 2"); "the only whistle")

### f7cb016
keep("delays"; more than("delay"; "0 seconds"))
field(#1; "delay in seconds")
message("referee"; #2; "the usual channel")

### f7cb021
keep("stags"; is("antlers at spring count"; "both"))
group(#1; "enclosure")

### f7cb022
keep("antlers"; is("side"; "left"))
first of(in order of(#1; "loss date"))

### f7cb023
each("sheds"; nearest of("camera sightings of that animal"; "distance"))

### f7cb024
is("head"; "turned away")
either(#1; unsure as("cannot judge"; "side of the antler"); field("antlers"; "side"))

### f7cb025
pair up("antlers"; is within("found location"; "found location"; "50 metres"))

### f7cb026
not in("finds"; "matched finds")
your way("requester"; "draw unmatched finds by slope, north at top")

### f7cb031
first of(keep("trains"; is empty("train")))
field(#1; "lap bar readings")
either(is("spare train"; "ran"); put together(#2; field("spare train"; "lap bar readings")); #2)

### f7cb032
field("seats"; "pushes to latch")
keep("seats"; is at least(#1; "2"))

### f7cb033
field("rows"; "outside seats")
each(#1; compare("left outside seat"; "right outside seat"))

### f7cb034
keep("runs"; is("type"; "test dummy"))
not in("runs"; #1)
each(#2; compare("left outside seat"; "right outside seat"))

### f7cb035
is at least("consecutive bar failures"; "2")
when(#1; do("mark the whole car for a repeat check"))

### f7cb036
in order of("car numbers"; "track order from the nose")
do("print the car numbers in that order")

### f7cb041
keep("iris samples"; is("light"; "north light"))
keep(#1; is("match date"; "last week"))
keep(#2; is("status"; "approved"))
do("show the approved samples")

### f7cb042
hand to("colour checker"; "judge which trial looked greener under the fitting room lamps")

### f7cb043
group("trials"; "pigment lot")
field(#1; "backing shade")
do("show the backing shade for each lot")

### f7cb044
is("match count"; "1")
either(#1; "trials"; keep("trials"; not(is("backing"; "clear"))))

### f7cb045
each("lots"; first of(in order of("trials"; "lightness, palest first")))
match by(#1; "daylight references"; "lot")

### f7cb046
ask("the data owner"; "may the requester have the sheet with case numbers instead of patient names")
is allowed("the requester"; "get the sheet with case numbers instead of patient names")

### f7cb051
keep("carriers"; is("load"; "empty"))
keep(#1; is("shift"; "midnight"))
in order of(#2; "return time")

### f7cb052
group("carrier passes"; "diverter")
count each(#1)
keep("carriers"; is at least(#2; "2"))

### f7cb053
field("passes"; "second pass time")
minus("arrival time"; #1)

### f7cb054
not in("traffic"; keep("traffic"; is("route"; "workshop loop")))
do("show the workshop loop traffic separately")

### f7cb055
is("destination"; "changed mid-trip")
either(#1; last of("stations"); "all stations")
with("delay"; "station"; #2)

### f7cb056
each("stations"; median of("delay"))
first n of(in order of("stations"; #1); "3")

### f7cb061
keep("exclusions"; is("quarter"; "second quarter"))
keep("referee signals"; is("quarter"; "second quarter"))
put together(#1; #2)

### f7cb062
keep("games"; is("possession"; "changed"))
keep(#1; is("ended"; "early"))
count(#2)

### f7cb063
group("results"; "cap number")
group("results"; "opposing team")

### f7cb064
keep("reentries"; is before("reentry time"; "flag time"))
is empty(#1)
not(#2)

### f7cb065
more than(distance between("bench clock"; "game clock"); "1 second")
either(#1; "bench video time"; "game clock time")

### f7cb066
keep("calls"; is("certainty"; "uncertain"))
do("mark these calls in pencil on the review copy")

### f7cb071
keep("pearls"; is("sorted"; "Monday"))
not in(#1; "auction lots")
do("bring up the loose pearls")

### f7cb072
field("pearls"; "lustre grade under second lamp")
keep("pearls"; less than(#1; "lustre grade under the other lamp"))

### f7cb073
field("pearls"; "surface marks")
field("pearls"; "colour notes")
do("show surface marks separately from colour notes")

### f7cb074
keep("pearls"; is("drilled"; "yes"))
not in("pearls"; #1)
do("keep the drilled pearls on the sheet")

### f7cb075
is("size distance"; "equal")
either(#1; smallest of("candidate pearls by pink overtone"); "closest in size")

### f7cb076
field("matched pairs"; "size")
in order of("matched pairs"; #1)

### f7cb081
keep("recordings"; is("time"; "overnight"))
keep(#1; is("pipe"; "cast iron main"))
keep(#2; is("audio"; "original"))

### f7cb082
pair up("sensors"; is("hiss"; "same"))

### f7cb083
minus("arrival at east probe"; "arrival at reference probe")

### f7cb084
keep("stretches"; is("pump state"; "starting up"))
not in("stretches"; #1)

### f7cb085
is("peak"; "split")
either(#1; both("leak location A"; "leak location B"); "leak location")
lasting(#2; "until the next listening round")

### f7cb086
distance between("spots"; "upstream valve")
do("mark those spots at these distances in metres")

### f7cb091
keep("clutches"; is("hatched"; "last month"))
keep(#1; is("shelf"; "upper cabinet"))
field(#2; "dam ID")

### f7cb092
keep("eggs"; is("opened"; "no"))
group(#1; "clutch")
count each(#2)

### f7cb093
keep("siblings"; is("shelf"; "different"))
field(#1; "hatch time")
compare(#2; "hatch time on the other shelf")

### f7cb094
is("moved between shelves"; "after the first week")
not in("eggs"; keep("eggs"; #1))

### f7cb095
is("hatch spotted"; "at dawn")
either(#1; days between("last check"; "hatch"); "hatch date")

### f7cb096
group("clutches"; "shelf")
each(#1; minus(largest of("hatch days"); smallest of("hatch days")))

### f7cb101
keep("writing samples"; is("witness slip"; "missing"))
keep(#1; is("arrival"; "this morning"))
group(#2; "courier")

### f7cb102
set aside("samples"; is("type"; "requested"))

### f7cb103
pair up("samples"; is("pen"; "same"))
keep(#1; is("day"; "different"))

### f7cb104
keep("samples"; is("copy"; "yes"))
pair up(not in("samples"; #1); is("pen"; "same"))

### f7cb105
group("sheets"; "number")
count each(#1)
do("show both scans under the earlier receipt")

### f7cb106
allowed only for("replacing signatures with grey boxes"; "public set")
