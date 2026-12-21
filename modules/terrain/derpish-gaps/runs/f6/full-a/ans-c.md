### D6011
keep("bell strikes at dawn on Sunday"; not(is("practice strike")))
keep(#1; is("flat"))

### D6012
each(#2; minus("reference pitch in cents"; read cents("first strike")))

### D6013
any where(#2; both(is("recovered by noon"); not(is("tuning cut"))))

### D6014
match by("noon recordings"; "dawn recordings"; "bell")
either(is empty("dawn recording"); "noon recording alone"; #1)

### D6015
each(#2; do("play the quieter take first at its original speed"))

### D6016
either(is("pair marked doubtful"); do("keep both takes out of the recital mix"); do("leave the pair in the recital mix"))

### D6021
keep("cuffs"; both(is("broken picots along the outside edge"); not(is("replica"))))

### D6022
each(#1; divided by(count("breaks on cuff"); "surviving edge length in 10 cm"))

### D6023
largest of(#2)
do("show the worst cuff beside its intake photo")

### D6024
do("trace new breaks in blue on a copy")
do("leave the intake image untouched")

### D6025
when("two breaks meet"; ask("me"; "combine these two breaks?"))

### D6026
each(#1; do("make a treatment slip without the lender's name"))

### D6031
keep("hawks on yesterday's flights"; is before("left the ridge"; "lure moved"))

### D6032
each(#2; minus("bird position at that instant"; "glove position at that instant"))
missing: distance as a positive size from the glove

### D6033
keep("fixes"; not(more than("age of fix"; "5 seconds")))
do("show gaps as gaps")

### D6034
first of("returns from above")
with(#1; "glove position"; "centre")
do("replay at half speed")

### D6035
when(is within("bird"; "glove"; "6 metres"); do("pause"))

### D6036
then(ask("me"; "approve this frame?"); message("my apprentice"; "that frame"; "the usual channel"))

### D6041
keep("eastbound boats still below lock seven at dusk"; is("in the queue"))
in order of(#1; "hull length, longest first")

### D6042
pair up("boats below lock seven"; can("share a chamber with 1 metre to spare end to end"))

### D6043
keep("boats"; is("carrying fuel"))
either(is("carrying fuel"); do("keep fuel boats on their own even if they fit"); #1)

### D6044
first n of(in order of("upcoming lockings"; "order of lockings"); "3")
your way("the lock operator"; "draw the next three lockings in order, with the water used under each one")

### D6045
held when(is("upper gate sticks"); "lock queue"; "queue frozen")
allowed only for("editing notes"; "me")

### D6046
then(is("gate clears"); do("resume from the last confirmed passage"))

### D6051
keep("lowercase sorts from today's casting"; is("nick on the wrong side"))

### D6052
count each(group(#1; "mould and body size"))

### D6053
keep("pours"; is(divided by("defect rate of this pour"; "defect rate of previous pour"); "2"))

### D6054
each(#1; both(do("print a proof upright"); do("print a proof inverted")))

### D6055
keep("suspect letters"; is("identical upright and inverted"))
do("circle these")

### D6056
until(is("signed by a second caster"); do("keep their trays on hold"))

### D6061
keep("sections from borehole K"; is("ash band crosses a saw cut"))
in order of(#1; "depth, shallowest first")

### D6062
is within("band thickness of half A"; "band thickness of half B"; "1 millimetre")

### D6063
either(is empty("half A or half B"); do("label the comparison incomplete"); "comparison complete")

### D6064
your way("the reader"; "plot thickness against depth, zero at the top, with a break at every missing section")

### D6065
do("switch to age without moving the selected band off screen")

### D6066
do("export the visible interval with both scales in separate columns")

### D6071
keep("grand pianos"; is("black key sticks on second soft repetition"))

### D6072
keep("black keys"; both(is("sticks on second soft repetition, visit 1"); is("sticks on second soft repetition, visit 2")))

### D6073
minus("return time after easing the bushings"; "return time before easing the bushings")

### D6074
your way("the reader"; "keyboard map, slower returns shaded darker, untested keys hatched")

### D6075
do(in order of("its two tests"; "visit order"))

### D6076
do("mute the playback with the space bar without losing my place")

### D6081
keep("loops closed last weekend"; more than("vertical error"; "2 metres"))

### D6082
each(#1; largest of("downhill slope of each leg"))

### D6083
is less than("mismatch if that leg alone is reversed"; "current mismatch")

### D6084
do("overlay the trial route in dots on the original plan")
do("pin the entrance in place")

### D6085
do("hide station names near the bat roost on public copies")

### D6086
is allowed("me"; "undo that redaction on one copy without rebuilding the survey")

### D6091
do("lay out the triangular staysail panels on the narrower roll, grain running lengthwise")

### D6092
every nth("panels"; "2")
minus("roll length now"; "roll length with alternate panels turned end for end")

### D6093
held when(is("seam allowance overlaps a chalked flaw"); do("place seam allowance clear of the chalked flaw"); "flaw overlap")

### D6094
do("move the smallest panel clear of the flaw")
minus("waste after move in square centimetres"; "waste before move in square centimetres")

### D6095
either(is("there is a tie"); do(nearest of("tied panels"; "distance to selvage")); "no tie")

### D6096
do("save this as a dated trial without replacing the cutting sheet")

### D6101
keep("frames in take four"; both(is("left eye jumps"); is("head still")))

### D6102
minus("pupil position in pixels at this exposure"; "pupil position in pixels at adjacent exposure")

### D6103
keep("jumps"; is("reverses on the very next exposure"))
do("flag only these jumps")

### D6104
each(#1; do("loop three frames on either side with the flagged frame held twice as long"))

### D6105
do("show the previous pose faintly over the current one")

### D6106
when(is("I accept a fix"); do("clear just that flag and keep the loop running"))
