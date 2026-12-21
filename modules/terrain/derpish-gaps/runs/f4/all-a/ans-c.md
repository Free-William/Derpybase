### f4cd010
keep(according to("wheelchairs", "lobby sign-out book"); is("out", field(#1, "status")))
do("show the list of wheelchairs still out")
### f4cd011
because(hand to("the evening porter", "fetch those wheelchairs"), "tomorrow's clinic")
### f4cd012
do("leave one wheelchair by each lift")
can("the duty manager", "change that")
### f4cd020
keep("clean linen records", is("Monday", field("record", "day")))
group(#1, "wing")
add up each(#2, "weight")
### f4cd021
according to("weight in kilos", "the laundry's scale slips")
rounded to(#1, 1)
tell("the user", #2)
### f4cd022
because(hand to("the laundry lead", "weigh that bag again"), "payroll")
either(is("wet and hard to read", "scale slip"), #1, "carry on")
### f4cd030
keep("hospital visitor badges", is("came back late last week", field("badge", "return")))
### f4cd031
each("late visitor badges", minus(field("badge", "return time"), field("badge", "due time")))
because(do("show how late each badge was in minutes"), "the security review")
### f4cd032
can("the volunteers", "see the times")
not(can("the volunteers", "see the visitors' names"))
can("security", "see the visitors' names")
### f4cd040
keep("trailers at the dock", is before(field("trailer", "arrival time"), "dawn"))
### f4cd041
according to("arrival times", "the gate camera clock")
because(#1, "the dispatch clock runs fast")
### f4cd042
oldest of("trailers at the dock", "arrival time")
either(is("still hooked up", #1), "leave it", hand to("the yard driver", "move it to bay six"))
### f4cd050
count each(group(keep("cartons damaged today", is("damaged", "carton")), "vessel"))
because(#1, "the insurer")
### f4cd051
always(is("a crushed corner", "damage"))
### f4cd052
hand to("the tally clerk", "flag a carton")
held when("the foreman's initials are missing", total of("flagged cartons"), "the foreman's initials are missing")
### f4cd060
unsure as("guess", "the loose freight on pier four, in pounds")
### f4cd061
each("loads", rounded up to a multiple of("load", 50))
because(#1, "the hoist")
### f4cd062
either("the tag is gone", ask("the crane operator", "weigh it"), "use the tag weight")
### f4cd070
count(keep("seats in the stalls for Saturday's matinee", is("unsold", field("seat", "status"))))
### f4cd071
do("keep the back row off sale")
because(#1, "the school party")
### f4cd072
when("ten past two", hand to("the box office lead", "release those seats the school has not paid for"))
### f4cd080
each("nights of the run", minus("walk-up takings", "online sales"))
### f4cd081
according to("walk-up takings", "the till roll")
minus(#1, "booking fees")
minus("online sales", "booking fees")
### f4cd082
rounded to(times(divided by("the gap", "online sales"), 100), 2)
either(is("zero", "online sales"), "blank", #1)
do("show the gap as a percentage of online sales")
### f4cd090
keep("tickets reprinted this weekend", at least(field("ticket", "reprint count"), 2))
do("pull up that list")
### f4cd091
ask("the usher", "tear up the old copies at the door")
### f4cd092
can("a supervisor", "waive that for souvenir tickets")
your way("the shift log", "the reason for the waiver")
### f4cd100
keep(according to("garden plots", "the stewards' notes"); is("neglected", field("plot", "condition")))
### f4cd101
wait for("new growers' listing", 14)
### f4cd102
because(hand to("our coordinator", "peg a yellow ribbon on each listed gate"), "the work day")
### f4cd110
keep("rain readings at the allotments", is("June", month of(field("reading", "date"))))
group(#1, week of(field("reading", "date")))
add up each(#2, "rain")
### f4cd111
do("read the shed gauge in millimetres")
rounded to a multiple of(#1, 0.5)
### f4cd112
either(is("overflowed", "shed gauge"), with("reading", "kind", "minimum"), "reading")
because(#2, "nobody mistakes it for an exact amount")
### f4cd120
keep("households", more than(field("household", "compost taken this spring"), field("household", "fair share")))
### f4cd121
according to("compost taken per household", "the wheelbarrow tally")
times("each household", 2)
### f4cd122
either(is("plenty left", "compost"), hand to("the shed steward", "allow an extra barrow for raised beds"), "no extra barrow")
### f4cd130
keep("deeds received by mail", is("not indexed", field("deed", "index status")))
do("list those deeds")
### f4cd131
in order of("deeds received by mail and not indexed", field("envelope", "stamp"))
because(#2, "the backlog meeting")
### f4cd132
when("the stamp is smudged", hand to("intake", "pencil the arrival date inside the flap"))
### f4cd140
add up each(group(keep("copy fees collected", is("last quarter", quarter of(field("fee", "date")))), "branch"), "fee")
### f4cd141
minus("copy fees", "refunds, taken off on the day they were paid")
### f4cd142
tell("the auditors", "the figures in cents")
rounded to a multiple of("public figures", 10)
because(#2, "the newsletter")
### f4cd150
keep("marriage registers in the basement archive", is("with a gap", field("register", "page numbers")))
### f4cd151
according to("page numbers", "the handwritten numbers")
because(#1, "the scanner counted the covers")
### f4cd152
then(hand to("two clerks", "check the book number"), can("the records deputy", "put a loose page back"))
### f4cd160
keep("under-twelves teams", is("still needs a referee for Sunday", field("team", "referee")))
### f4cd161
not(can("a parent", "referee their own kid's game"))
### f4cd162
either("we are short", hand to("the league chair", "combine the two early games for a friendly"), "keep the games as scheduled")
### f4cd170
each("junior relay teams", total of(field("team", "distance run at yesterday's practice")))
### f4cd171
according to("distance run", "the coach's lap sheet")
with("short loop", "length", "180 metres")
### f4cd172
because(rounded to(total of("relay legs"), 1), "the team posters")
### f4cd180
not in("loaner jerseys", "the youth league kit bags")
### f4cd181
hand to("each captain", "shake out the bags before reporting a loss")
### f4cd182
tell("parents", "the missing sizes for replacements")
do("keep player names between the coaches")
### f4cd190
group("repair cafe items", "serial number")
keep(#1, more than(count(#1), 1))
### f4cd191
group("repair cafe items", "serial number from the bench card")
### f4cd192
either("the number is worn off", hand to("the greeter", "tie a fresh tag to the handle for next time"), "keep the current tag")
### f4cd200
average of(keep("sewing repair waits", is("busy Saturday", field("wait", "day"))))
### f4cd201
minus("time seated", "time the ticket was taken, in minutes")
### f4cd202
each("waits", rounded up to a multiple of("wait", 5))
because(#1, "the rota")
tell("volunteers", "the raw times")
