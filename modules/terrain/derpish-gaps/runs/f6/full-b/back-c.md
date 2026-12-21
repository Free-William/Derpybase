For each block below, someone wrote a request as steps. Using ONLY what the steps say, write the request back as one or two plain English sentences, the way the person probably said it. Don't add anything the steps don't say.

### r | D6011
keep("bell strikes at dawn on Sunday"; not(is("strike"; "practice")))
keep(#1; is("pitch"; "flat"))

### r | D6012
keep("bell strikes at dawn on Sunday"; not(is("strike"; "practice")))
keep(#1; is("pitch"; "flat"))
each(#2; minus("reference pitch in cents"; "first strike pitch in cents"))

### r | D6013
keep("bell strikes at dawn on Sunday"; not(is("strike"; "practice")))
keep(#1; is("pitch"; "flat"))
any where(#2; both(is before("time recovered"; "noon"); not(is("tuning cut"; "yes"))))

### r | D6014
match by("noon recordings"; "dawn recordings"; "bell")

### r | D6015
each("recording pairs"; do("play the quieter take first, at its original speed"))

### r | D6016
either(is("pair"; "marked doubtful"); not in("both takes of pair"; "recital mix"); "recital mix")

### r | D6021
keep("cuffs"; both(is("picots"; "broken along outside edge"); not(is("cuff"; "replica"))))

### r | D6022
keep("cuffs"; not(is("cuff"; "replica")))
each(#1; divided by(count("breaks on cuff"); "surviving edge length in 10 cm units"))

### r | D6023
keep("cuffs"; both(is("picots"; "broken along outside edge"); not(is("cuff"; "replica"))))
each(#1; divided by(count("breaks on cuff"); "surviving edge length in 10 cm units"))
largest of(#2)
your way("me"; #3)

### r | D6024
do("trace new breaks in blue on a copy")
do("leave the intake image untouched")

### r | D6025
keep("pairs of breaks that meet"; is("meeting"; "yes"))
then(ask("me"; "combine these breaks?"); do("combine the meeting breaks"))

### r | D6026
each("cuffs"; your way("the treatment file"; "slip for this cuff, without the lender's name"))

### r | D6031
keep("flights on day before today"; both(is("bird"; "hawk"); is before("time bird left ridge"; "time lure moved")))

### r | D6032
keep("flights on day before today"; both(is("bird"; "hawk"); is before("time bird left ridge"; "time lure moved")))
each(#1; minus(as it was at("glove position in metres"; "time lure moved"); as it was at("bird position in metres"; "time lure moved")))

### r | D6033
keep("fixes"; not(more than("fix age"; "5 seconds")))
your way("me"; "gaps shown as gaps")

### r | D6034
first of("returns from above")
do("replay #1 at 0.5 speed with glove in the centre")

### r | D6035
when(is within("bird"; "glove"; "6 metres"); do("pause the replay"))

### r | D6036
then(ask("me"; "approve that frame"); message("apprentice"; "that frame only"; "channel not named"))

### r | D6041
keep("boats"; both(is("direction"; "eastbound"); is("position"; "below lock seven at dusk")))
in order of(#1; "hull length, longest first")

### r | D6042
pair up("boats eastbound below lock seven at dusk"; "fit one chamber end to end with 1 metre to spare")

### r | D6043
keep("boats"; is("cargo"; "fuel"))

### r | D6044
first n of(in order of("upcoming lockings"; "time"); 3)
your way("me"; "each of those lockings with the water used under it")

### r | D6045
either(is("upper gate"; "sticking"); do("freeze the queue"); "queue running")
allowed only for("editing notes"; "me")

### r | D6046
last of("confirmed passages")
then(is("upper gate"; "cleared"); do("resume from #1"))

### r | D6051
keep("lowercase sorts from today's casting"; is("nick"; "on wrong side"))

### r | D6052
keep("lowercase sorts from today's casting"; is("nick"; "on wrong side"))
count by(#1; "mould and body size")

### r | D6053
times("previous pour defect rate"; 2)
keep("pours"; is("defect rate"; #1))

### r | D6054
each("suspect letters"; do("print a proof of the letter, upright"))
each("suspect letters"; do("print a proof of the letter, inverted"))

### r | D6055
keep("suspect letters"; is("upright look"; "inverted look"))
do("circle these")

### r | D6056
until(is("second caster signature"; "yes"); do("hold their trays"))

### r | D6061
keep("sections from borehole K"; is("ash band"; "crosses a saw cut"))
your way("me"; in order of(#1; "depth, shallowest first"))

### r | D6062
is within("band thickness, half A"; "band thickness, half B"; "1 mm")

### r | D6063
either(any of(is empty("half A"); is empty("half B")); "comparison incomplete"; "comparison complete")

### r | D6064
do("plot thickness against depth, zero at the top, with a break at every missing section")

### r | D6065
allowed only for("switch view to age, without moving the selected band off screen"; "me")

### r | D6066
do("export the visible interval with both scales in separate columns")

### r | D6071
keep("grand pianos"; is("black key"; "sticks on second soft repetition"))

### r | D6072
keep("black keys"; both(is("sticks on second soft repetition"; "visit 1"); is("sticks on second soft repetition"; "visit 2")))

### r | D6073
minus("return time after easing bushings"; "return time before easing bushings")

### r | D6074
your way("me"; "keyboard map, slower returns shaded darker, untested keys hatched")

### r | D6075
do("tap a key and hear its two tests in visit order")

### r | D6076
allowed only for("mute playback with the space bar, without losing place"; "me")

### r | D6081
keep("loops closed last weekend"; more than("vertical error"; "2 metres"))

### r | D6082
keep("loops closed last weekend"; more than("vertical error"; "2 metres"))
each(#1; largest of("downhill slope of each leg of loop"))

### r | D6083
is less than("mismatch if that leg reversed alone"; "mismatch now")

### r | D6084
do("overlay the trial route in dots on the original plan")
do("pin the entrance in place")

### r | D6085
do("hide station names near the bat roost on public copies")

### r | D6086
can("me"; undo("redaction on one copy, without rebuilding the survey"))

### r | D6091
do("lay out the triangular staysail panels on the narrower roll, grain running lengthwise")

### r | D6092
minus("metres of roll used with all panels"; "metres of roll used with alternate panels turned end for end")

### r | D6093
not(is("seam allowance"; "overlaps a chalked flaw"))

### r | D6094
smallest of("panels")
do("move #1 clear of the flaw")
your way("me"; minus("waste after move in square centimetres"; "waste before move in square centimetres"))

### r | D6095
either(is("tie"; "yes"); do(nearest of("tied panels"; "distance to selvage")); "no move")

### r | D6096
do("save this as a dated trial, without replacing the cutting sheet")

### r | D6101
keep("frames in take four"; both(is("left eye"; "jumps"); is("head"; "still")))

### r | D6102
minus("pupil position in pixels at this exposure"; "pupil position in pixels at adjacent exposure")

### r | D6103
keep("jumps"; is("reversed on the very next exposure"; "yes"))
do("flag these jumps")

### r | D6104
times("flagged frame hold time"; 2)
each("flags"; do("loop three frames either side, with the flagged frame held for #1"))

### r | D6105
your way("me"; "previous pose faintly over the current one")

### r | D6106
when(is("fix"; "accepted"); do("clear just that flag"))
do("keep the loop running")



WRITE YOUR ANSWERS to the file named in your task: for every block, the same ### header line copied exactly, then your sentences.
