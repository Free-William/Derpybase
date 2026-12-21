### f7cb011
#1 = rows of file("ball log"; "rattle check")
#2 = keep(#1; is before(field("rattle check time"; #1); "warmup start"))
#3 = keep(#2; is(field("rattle result"; #2); "failed"))
#4 = field("ball ID"; #3)
### f7cb012
#1 = always("court, even when the ball has been replaced")
#2 = rows of file("ball log"; "court origin")
#3 = each(#2; field("court it came off"; #2))
#4 = with(#2; "court"; #3)
### f7cb013
#1 = any of(is within(field("spare time"; "north end of that court"); field("court time"; "north end of that court"); "2 minutes"); is within(field("spare time"; "south end of that court"); field("court time"; "south end of that court"); "2 minutes"))
### f7cb014
#1 = field("time"; "whistle")
#2 = do("start the clock at #1; not at the complaint")
### f7cb015
#1 = not(is("reason"; "timeout"))
#2 = either(#1; earlier of(first of("whistles logged"); last of("whistles logged")); "the whistle as logged")
### f7cb016
#1 = keep("whistle log"; more than(field("delay in seconds"; "whistle log"); 0))
#2 = hand to("referee"; #1)
### f7cb021
#1 = rows of file("spring count"; "stags")
#2 = keep(#1; is(field("antler count"; #1); 2))
#3 = group(#2; "enclosure")
### f7cb022
#1 = keep("antler loss log"; is("side"; "left"))
#2 = first of(in order of(#1; "loss date"))
#3 = field("stag ID"; #2)
### f7cb023
#1 = match by("ssheds"; "camera sightings"; "animal ID")
#2 = each("sheds"; nearest of(match by("camera sightings"; "sheds"; "animal ID"); "distance"))
### f7cb024
#1 = is("head"; "turned away")
#2 = either(#1; unsure as("cannot judge"; "side"); field("side"; "shed"))
### f7cb025
#1 = is within("left antler location"; "right antler location"; "50 metres")
#2 = either(#1; "pair"; "not a pair")
### f7cb026
#1 = not in("finds"; "matched finds")
#2 = your way("the requester"; "draw a map of #1 by slope, with north at the top")
### f7cb031
#1 = first where("trains"; is empty("train"))
#2 = field("lap bar readings"; #1)
#3 = either(is(field("status"; "spare train"); "ran"); both(#2; field("lap bar readings"; "spare train")); #2)
### f7cb032
#1 = keep("seat log"; more than(field("pushes to latch"; "seat log"); 1))
#2 = field("seat ID"; #1)
### f7cb033
#1 = each("rows"; compare("left outside seat"; "right outside seat"))
### f7cb034
#1 = not in(#1; "test dummy runs")
### f7cb035
#1 = when(is(count("bar failures in a row"); 2); do("mark the whole car for a repeat check"))
### f7cb036
#1 = numbered from("cars"; "nose")
#2 = in order of(#1; "track position")
#3 = do("print the car numbers in #2")
### f7cb041
#1 = rows of file("iris sample log"; "matched under north light last week")
#2 = keep(#1; is("status"; "approved"))
#3 = do("show #2")
### f7cb042
#1 = unsure as("cannot judge"; "which looked greener under the fitting room lamps")
### f7cb043
#1 = group(#1; "pigment lot")
#2 = each(#1; field("backing shade"; #1))
#3 = do("show #2")
### f7cb044
#1 = is(count("matching trials"); 1)
#2 = either(#1; "all trials kept"; not in("trials"; keep("trials"; is("backing"; "clear"))))
### f7cb045
#1 = each("remaining lot"; last of(in order of("trials of lot"; "lightness")))
#2 = match by(#1; "daylight reference"; "pigment lot")
### f7cb046
#1 = with("sheet"; "patient name"; "case number")
#2 = can("the requester"; "get #1")
### f7cb051
#1 = keep("carrier log"; both(is("shift"; "midnight"); is("load"; "empty")))
#2 = in order of(#1; "return time")
### f7cb052
#1 = group("passes on the way back"; "carrier and diverter")
#2 = keys of(keep(count each(#1); more than(#1; 1)))
### f7cb053
#1 = do("measure the gap from the second pass to arrival, in minutes")
### f7cb054
#1 = not in("passes"; "workshop loop")
#2 = keep("passes"; is("route"; "workshop loop"))
#3 = do("show #2 separately")
### f7cb055
#1 = is("destination"; "changed mid-trip")
#2 = either(#1; last group("stations of the trip"; "delay in cents"); "delay as recorded")
### f7cb056
#1 = first n of(in order of("stations"; "median delay"); 3)
### f7cb061
#1 = keep("exclusions"; is(quarter of("exclusion time"); "second quarter"))
#2 = both(#1; "referee signals in the second quarter")
#3 = do("show #2")
### f7cb062
#1 = count(keep("games"; both(is("end"; "early"); is("possession change"; "yes"))))
### f7cb063
#1 = group(#1; "cap number and opposing team")
### f7cb064
#1 = any where("reentries"; is before(field("reentry time"; "reentries"); "flag up time"))
### f7cb065
#1 = either(more than(distance between("bench clock"; "scoreboard clock"); "1 second"); "bench video"; "scoreboard clock")
### f7cb066
#1 = keep("calls"; is("certainty"; "uncertain"))
#2 = do("mark #1 in pencil on the review copy")
### f7cb071
#1 = keep("pearl sorts"; both(is("sorted day"; "Monday"); is("type"; "loose")))
#2 = not in(#1; "auction lots")
#3 = do("bring up #2")
### f7cb072
#1 = compare("lustre grade under the first lamp"; "lustre grade under the second lamp")
### f7cb073
#1 = do("show surface marks separately from colour notes")
### f7cb074
#1 = out of(keep("pearls"; is("drilled"; "yes")); "matching pool")
#2 = do("keep drilled pearls on the sheet")
### f7cb075
#1 = either(is(distance between("pearl A size"; "pearl B size"); 0); smaller of("pearl A pink overtone"; "pearl B pink overtone"); "either pearl")
### f7cb076
#1 = in order of("matched pairs"; "size")
### f7cb081
#1 = keep("recordings"; both(is("pipe"; "cast iron main"); is("time"; "overnight")))
#2 = do("keep the original audio of #1")
### f7cb082
#1 = pair up("sensors"; is("hiss signature"; "same"))
### f7cb083
#1 = do("measure how much later it reached the east probe")
### f7cb084
#1 = keep("stretches"; is("pump state"; "starting up"))
#2 = not in("stretches"; #1)
### f7cb085
#1 = either(is("peak"; "split"); both("leak location A"; "leak location B"); "leak location")
#2 = lasting(#1; "the next listening round")
### f7cb086
#1 = do("mark each spot in metres from the upstream valve")
### f7cb091
#1 = keep("clutches"; both(is("cabinet"; "upper"); is(month of("hatch date"); month of("last month"))))
#2 = do("show #1, including the dam ID")
### f7cb092
#1 = count each(group(keep("eggs"; is("opened"; "no")); "clutch"))
### f7cb093
#1 = group("sibling eggs"; "shelf")
#2 = compare(#1; "hatch time")
### f7cb094
#1 = not in("eggs"; "eggs moved between shelves after the first week")
### f7cb095
#1 = is("spotted at"; "dawn")
#2 = either(#1; days between("last check"; "dawn"); "hatch time")
### f7cb096
#1 = each("shelf"; minus(largest of("hatch days on shelf"); smallest of("hatch days on shelf")))
#2 = tell("the requester"; #1)
### f7cb101
#1 = keep("writing samples"; both(is("arrived"; "this morning"); is("witness slip"; "absent")))
#2 = group(#1; "courier")
### f7cb102
#1 = set aside("samples"; is("requested"; "yes"))
### f7cb103
#1 = pair up("writing samples"; both(is("pen"; "same"); not(is("day"; "same"))))
### f7cb104
#1 = set aside("samples"; is("copy"; "yes"))
#2 = do("leave the copies visible")
#3 = pair up(#1; both(is("pen"; "same"); not(is("day"; "same"))))
### f7cb105
#1 = either(any where("sheets"; is("number"; "shared")); do("show both scans under the earlier receipt"); "no change")
### f7cb106
#1 = keep("sets"; is("set"; "public"))
#2 = allowed only for(do("replace signatures with grey boxes in #1"); "the public set")
