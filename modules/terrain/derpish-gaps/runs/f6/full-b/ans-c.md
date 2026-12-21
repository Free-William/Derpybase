### D6011
keep("bell strikes at dawn on Sunday"; not(is("strike"; "practice")))
keep(#1; is("pitch"; "flat"))
### D6012
keep("bell strikes at dawn on Sunday"; not(is("strike"; "practice")))
keep(#1; is("pitch"; "flat"))
each(#2; minus("reference pitch in cents"; "first strike pitch in cents"))
### D6013
keep("bell strikes at dawn on Sunday"; not(is("strike"; "practice")))
keep(#1; is("pitch"; "flat"))
any where(#2; both(is before("time recovered"; "noon"); not(is("tuning cut"; "yes"))))
### D6014
match by("noon recordings"; "dawn recordings"; "bell")
missing: keep a pair even when one of its two files is missing
### D6015
each("recording pairs"; do("play the quieter take first, at its original speed"))
### D6016
either(is("pair"; "marked doubtful"); not in("both takes of pair"; "recital mix"); "recital mix")
### D6021
keep("cuffs"; both(is("picots"; "broken along outside edge"); not(is("cuff"; "replica"))))
### D6022
keep("cuffs"; not(is("cuff"; "replica")))
each(#1; divided by(count("breaks on cuff"); "surviving edge length in 10 cm units"))
### D6023
keep("cuffs"; both(is("picots"; "broken along outside edge"); not(is("cuff"; "replica"))))
each(#1; divided by(count("breaks on cuff"); "surviving edge length in 10 cm units"))
largest of(#2)
your way("me"; #3)
### D6024
do("trace new breaks in blue on a copy")
do("leave the intake image untouched")
### D6025
keep("pairs of breaks that meet"; is("meeting"; "yes"))
then(ask("me"; "combine these breaks?"); do("combine the meeting breaks"))
### D6026
each("cuffs"; your way("the treatment file"; "slip for this cuff, without the lender's name"))
### D6031
keep("flights on day before today"; both(is("bird"; "hawk"); is before("time bird left ridge"; "time lure moved")))
### D6032
keep("flights on day before today"; both(is("bird"; "hawk"); is before("time bird left ridge"; "time lure moved")))
each(#1; minus(as it was at("glove position in metres"; "time lure moved"); as it was at("bird position in metres"; "time lure moved")))
### D6033
keep("fixes"; not(more than("fix age"; "5 seconds")))
your way("me"; "gaps shown as gaps")
### D6034
first of("returns from above")
do("replay #1 at 0.5 speed with glove in the centre")
### D6035
when(is within("bird"; "glove"; "6 metres"); do("pause the replay"))
### D6036
then(ask("me"; "approve that frame"); message("apprentice"; "that frame only"; "channel not named"))
### D6041
keep("boats"; both(is("direction"; "eastbound"); is("position"; "below lock seven at dusk")))
in order of(#1; "hull length, longest first")
### D6042
pair up("boats eastbound below lock seven at dusk"; "fit one chamber end to end with 1 metre to spare")
### D6043
keep("boats"; is("cargo"; "fuel"))
missing: boats carrying fuel must stay on their own even if they would fit a pair
### D6044
first n of(in order of("upcoming lockings"; "time"); 3)
your way("me"; "each of those lockings with the water used under it")
### D6045
either(is("upper gate"; "sticking"); do("freeze the queue"); "queue running")
allowed only for("editing notes"; "me")
### D6046
last of("confirmed passages")
then(is("upper gate"; "cleared"); do("resume from #1"))
### D6051
keep("lowercase sorts from today's casting"; is("nick"; "on wrong side"))
### D6052
keep("lowercase sorts from today's casting"; is("nick"; "on wrong side"))
count by(#1; "mould and body size")
### D6053
times("previous pour defect rate"; 2)
keep("pours"; is("defect rate"; #1))
### D6054
each("suspect letters"; do("print a proof of the letter, upright"))
each("suspect letters"; do("print a proof of the letter, inverted"))
### D6055
keep("suspect letters"; is("upright look"; "inverted look"))
do("circle these")
### D6056
until(is("second caster signature"; "yes"); do("hold their trays"))
### D6061
keep("sections from borehole K"; is("ash band"; "crosses a saw cut"))
your way("me"; in order of(#1; "depth, shallowest first"))
### D6062
is within("band thickness, half A"; "band thickness, half B"; "1 mm")
### D6063
either(any of(is empty("half A"); is empty("half B")); "comparison incomplete"; "comparison complete")
### D6064
do("plot thickness against depth, zero at the top, with a break at every missing section")
### D6065
allowed only for("switch view to age, without moving the selected band off screen"; "me")
### D6066
do("export the visible interval with both scales in separate columns")
### D6071
keep("grand pianos"; is("black key"; "sticks on second soft repetition"))
### D6072
keep("black keys"; both(is("sticks on second soft repetition"; "visit 1"); is("sticks on second soft repetition"; "visit 2")))
### D6073
minus("return time after easing bushings"; "return time before easing bushings")
### D6074
your way("me"; "keyboard map, slower returns shaded darker, untested keys hatched")
### D6075
do("tap a key and hear its two tests in visit order")
### D6076
allowed only for("mute playback with the space bar, without losing place"; "me")
### D6081
keep("loops closed last weekend"; more than("vertical error"; "2 metres"))
### D6082
keep("loops closed last weekend"; more than("vertical error"; "2 metres"))
each(#1; largest of("downhill slope of each leg of loop"))
### D6083
is less than("mismatch if that leg reversed alone"; "mismatch now")
### D6084
do("overlay the trial route in dots on the original plan")
do("pin the entrance in place")
### D6085
do("hide station names near the bat roost on public copies")
### D6086
can("me"; undo("redaction on one copy, without rebuilding the survey"))
### D6091
do("lay out the triangular staysail panels on the narrower roll, grain running lengthwise")
### D6092
minus("metres of roll used with all panels"; "metres of roll used with alternate panels turned end for end")
### D6093
not(is("seam allowance"; "overlaps a chalked flaw"))
### D6094
smallest of("panels")
do("move #1 clear of the flaw")
your way("me"; minus("waste after move in square centimetres"; "waste before move in square centimetres"))
### D6095
either(is("tie"; "yes"); do(nearest of("tied panels"; "distance to selvage")); "no move")
### D6096
do("save this as a dated trial, without replacing the cutting sheet")
### D6101
keep("frames in take four"; both(is("left eye"; "jumps"); is("head"; "still")))
### D6102
minus("pupil position in pixels at this exposure"; "pupil position in pixels at adjacent exposure")
### D6103
keep("jumps"; is("reversed on the very next exposure"; "yes"))
do("flag these jumps")
### D6104
times("flagged frame hold time"; 2)
each("flags"; do("loop three frames either side, with the flagged frame held for #1"))
### D6105
your way("me"; "previous pose faintly over the current one")
### D6106
when(is("fix"; "accepted"); do("clear just that flag"))
do("keep the loop running")
