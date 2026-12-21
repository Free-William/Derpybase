### D6011
field("dawn Sunday strikes"; bells)
not in(#1; "practice strikes")
keep(bells; is("flat"; #2))
### D6012
keep(bells; is("flat"; field("dawn Sunday strikes"; bells)))
each(read cents(minus("target pitch"; first of(field("first strike"; #1)))); #1)
### D6013
any where(bells; "recovered by noon without a tuning cut")
### D6014
pair up(field("recordings"; bells); "same bell, noon with dawn, one file may be missing")
### D6015
in order of(pair up(field("recordings"; bells); "same bell"); "quieter take first")
each(do("play at original speed"; "pair"); pair up(field("recordings"; bells); "same bell"))
### D6016
either(is("doubtful"; "pair"); not in("both takes"; "recital mix"); "both takes")
### D6021
keep(cuffs; is("broken picots on outside edge"; cuffs))
not in(#1; "replicas")
### D6022
each(times(divided by(count(field("breaks"; cuffs)); "surviving edge in cm"); "10 cm"); cuffs)
### D6023
largest of(field("breaks"; cuffs))
do("show beside its intake photo"; #1)
### D6024
do("trace new breaks in blue on a copy"; cuffs)
missing: leave the intake image untouched
### D6025
ask(me; "whether to combine breaks where two breaks meet")
### D6026
each(do("make a treatment slip"; cuffs); cuffs)
missing: keep the lender's name off each slip
### D6031
day before("today")
keep(hawks; is before(field("left ridge"; hawks); field("lure moved"; hawks)))
### D6032
each(field("distance from glove at that instant"; hawks); hawks)
### D6033
keep(fixes; not(more than(field("age in seconds"; fixes); "5 seconds")))
missing: show gaps as gaps
### D6034
do("replay at half speed with glove in centre"; first of(returns from above))
### D6035
do("pause"; first of(keep(hawks; is within(hawk; glove; "6 metres"))))
### D6036
then(ask(me; "approve this frame"); message(apprentice; "just that frame"; "sending channel not named"))
### D6041
keep(boats; is("eastbound and below lock seven at dusk"; boats))
in order of(#1; "hull length, longest first")
### D6042
first of(pair up(keep(boats; is("eastbound and below lock seven at dusk"; boats)); "share chamber with 1 metre to spare end to end"))
### D6043
pair up(boats; "fit with 1 metre spare, and no fuel-carrying boat is paired")
### D6044
your way(me; "draw the next three lockings in order, with water used under each")
### D6045
held when(is("stuck"; "upper gate"); queue; "queue frozen")
is allowed(me; "edit notes")
### D6046
then(is("cleared"; "upper gate"); do("resume from last of confirmed passages"; queue))
### D6051
keep(keep(sorts; is("lowercase and cast today"; sorts)); is("nick on wrong side"; "lowercase sorts"))
### D6052
count each(group(#1; "mould and body size"))
### D6053
keep(pours; is("defect rate doubled"; field("defect rate relative to previous pour"; pours)))
### D6054
each(do("print a proof, once upright and once inverted"; "suspect letter"); suspect letters)
### D6055
keep(suspect letters; is("identical both ways"; suspect letters))
do("circle"; #1)
### D6056
held when(not(is("signed by second caster"; trays)); trays; "on hold until a second caster signs")
### D6061
keep(sections; is("ash band crosses saw cut"; sections))
do("show"; in order of(#1; "shallowest first"))
### D6062
is within(field("band thickness"; "half A"); field("band thickness"; "half B"); "1 mm")
### D6063
either(any of(is empty("half A"); is empty("half B")); do("label the comparison incomplete"; "comparison"); "comparison")
### D6064
your way(me; "draw thickness against depth, zero at the top, a break at every missing section")
### D6065
is allowed(me; "switch to age, keeping the selected band on screen")
### D6066
do("export the visible interval with both scales in separate columns"; "visible interval")
### D6071
keep(grand pianos; is("black key sticks on second soft repetition"; grand pianos))
### D6072
keep(keys; every where(visits; "key sticks on second soft repetition"))
### D6073
each(minus("return time after easing the bushings"; "return time before easing the bushings"); "keys that stuck on both visits")
### D6074
your way(me; "make a keyboard map, shading slower returns darker and leaving untested keys hatched")
### D6075
in order of(field("two tests"; "key"); "visit order")
do("play each in order"; #1)
### D6076
is allowed(me; "mute playback with the space bar without losing place")
### D6081
keep(loops; is("closed last weekend"; loops))
keep(#1; more than(field("vertical error in metres"; #1); "2 metres"))
### D6082
each(largest of(field("downhill slope"; "legs")); keep(loops; more than(field("vertical error in metres"; loops); "2 metres")))
### D6083
less than(field("mismatch if that leg alone is reversed"; "that leg"); field("mismatch now"; "that leg"))
### D6084
your way(me; "overlay the trial route in dots on the original plan")
do("pin the entrance in place"; "entrance")
### D6085
do("hide station names near the bat roost on public copies"; keep(stations; is("near bat roost"; stations)))
### D6086
can(me; undo("redaction on one copy"))
missing: without rebuilding the survey
### D6091
do("lay out triangular staysail panels on the narrower roll, grain lengthwise"; "triangular panels")
### D6092
minus("metres used with panels in current layout"; "metres used with alternate panels turned end for end")
### D6093
not(is allowed("seam allowance"; "overlap chalked flaw"))
### D6094
do("move clear of the flaw"; smallest of(panels))
do("show extra waste in square centimetres"; minus("waste after move in cm2"; "waste now in cm2"))
### D6095
either(is("tie"; panels); do("move"; nearest of(panels; "distance to selvage")); "no move")
### D6096
do("save as a dated trial without replacing the cutting sheet"; "layout")
### D6101
keep(field("frames"; "take four"); is("left eye jumps while head stays still"; "take four frames"))
### D6102
each(minus("pupil position in pixels at next exposure"; "pupil position in pixels"); frames)
### D6103
keep(jumps; is("reverses on the very next exposure"; jumps))
### D6104
each(do("loop three frames either side, flagged frame held twice as long"; "flag"); "flagged jumps")
### D6105
do("show previous pose faintly over current pose"; "pose")
### D6106
when(is("accepted"; "fix"); do("clear that flag"; "flag"))
do("keep the loop running"; "loop")
