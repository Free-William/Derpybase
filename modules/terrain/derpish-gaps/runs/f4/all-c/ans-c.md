### f4cd010
according to(keep("wheelchairs"; "still out"); "lobby sign-out book")

### f4cd011
according to(keep("wheelchairs"; "still out"); "lobby sign-out book")
because(hand to("evening porter"; do(#1)); "tomorrow's clinic")

### f4cd012
each("lifts"; do("leave one wheelchair"))
can("duty manager"; "change that")

### f4cd020
each("hospital wings"; total of(keep("clean linen issued"; "day is Monday")))

### f4cd021
according to(each("hospital wings"; total of("clean linen weight in kilos on Monday")); "laundry scale slips")
rounded to(#1; 1)

### f4cd022
because(when(both(is("laundry slip"; "wet"); is("laundry slip"; "hard to read")); hand to("laundry lead"; do("weigh that bag again"))); "payroll")

### f4cd030
keep("hospital visitor badges"; is("badge"; "returned late last week"))

### f4cd031
keep("hospital visitor badges"; is("badge"; "returned late last week"))
because(each(#1; minus("return time"; "due time")); "the security review")

### f4cd032
can("volunteers"; "see the times")
can("security"; "see the visitors' names")
not(can("volunteers"; "see the visitors' names"))

### f4cd040
keep("trailers at the dock"; is before("arrival time"; "dawn"))

### f4cd041
according to(keep("trailers at the dock"; is before("arrival time"; "dawn")); "gate camera clock")
because(#1; "the dispatch clock runs fast")

### f4cd042
oldest of(keep("trailers at the dock"; is before("arrival time"; "dawn")); "arrival time")
when(not(is(#1; "still hooked up")); hand to("yard driver"; do("move the oldest trailer to bay six")))

### f4cd050
group("today's damaged cartons"; "vessel")
add up each(#1; "cartons")
because(#2; "the insurer")

### f4cd051
group(keep("today's cartons"; any of(is("carton"; "damaged"); is("carton"; "crushed corner"))); "vessel")
add up each(#1; "cartons")
because(#2; "a crushed corner counts as damage even if nothing spilled")

### f4cd052
hand to("tally clerk"; do("flag a carton"))
held when(not(is("carton"; "initialled by the foreman")); total of("flagged cartons"); "awaiting the foreman's initials")

### f4cd060
average of("weights of loose freight on pier four in pounds")
unsure as("guess"; #1)

### f4cd061
each("loads"; rounded up to a multiple of("load weight in pounds"; 50))
because(#1; "the hoist")

### f4cd062
when(is("freight tag"; "gone"); ask("crane operator"; do("weigh the load")))
because(#1; "avoiding a guess")

### f4cd070
count(keep("stall seats for Saturday's matinee"; "not yet sold"))

### f4cd071
because(do("keep the back row off sale"); "the school party")

### f4cd072
keep("seats held for the school party"; "not paid for")
when("2:10 p.m."; hand to("box office lead"; do(#1)))

### f4cd080
each("nights of the run"; minus("walk-up takings"; "online sales"))

### f4cd081
according to(each("nights of the run"; minus(minus("walk-up takings"; "booking fees"); minus("online sales"; "booking fees"))); "till roll")

### f4cd082
each("nights of the run"; either(is("online sales"; 0); "blank"; rounded to(times(divided by(minus("walk-up takings"; "online sales"); "online sales"); 100); 2)))

### f4cd090
keep("tickets reprinted this weekend"; at least(count("reprints"); 2))

### f4cd091
ask("usher"; do("tear up the old copies at the door"))

### f4cd092
can("supervisor"; "waive the fee for souvenir tickets")
do("record the reason in the shift log")

### f4cd100
according to(keep("garden plots"; "look a bit neglected"); "stewards' notes")

### f4cd101
wait for("new growers"; 14)
then(#1; do("put new growers on the list"))

### f4cd102
because(hand to("our coordinator"; each("listed gates"; do("peg a yellow ribbon on the gate"))); "the work day")

### f4cd110
each("weeks in June"; total of("rain at the allotments in that week"))

### f4cd111
rounded to a multiple of(do("read the shed gauge in millimetres"); 0.5)

### f4cd112
when(is("shed gauge"; "overflowed"); do("mark the reading as a minimum"))
because(#1; "nobody mistakes it for an exact amount")

### f4cd120
keep("households"; more than(count("compost barrows taken this spring"); 2))

### f4cd121
according to(keep("households"; more than(count("barrows taken this spring"); 2)); "wheelbarrow tally")

### f4cd122
when(is("compost"; "plenty left"); hand to("shed steward"; do("allow an extra barrow for raised beds")))

### f4cd130
not in("deeds received by mail at the county office"; "indexed deeds")

### f4cd131
in order of(not in("deeds received by mail at the county office"; "indexed deeds"); "envelope stamp date")
because(#1; "the backlog meeting")

### f4cd132
when(is("stamp"; "smudged"); hand to("intake"; do("pencil the arrival date inside the flap")))

### f4cd140
group("copy fees collected last quarter"; "branch")
add up each(#1; "copy fee")

### f4cd141
group("refunds"; "day paid")

### f4cd142
hand to("auditors"; read cents("copy fee totals"))
because(rounded to a multiple of("copy fee totals"; 10); "the newsletter")

### f4cd150
keep("marriage registers in the basement archive"; "has a gap in its page numbers")

### f4cd151
according to(keep("marriage registers in the basement archive"; "has a gap in its page numbers"); "handwritten numbers")
because(#1; "the scanner counted the covers")

### f4cd152
then(hand to("two clerks"; do("check the book number")); hand to("records deputy"; do("put a loose page back")))
can("records deputy"; "put a loose page back")

### f4cd160
keep("under-12 teams"; "still need a referee for Sunday")

### f4cd161
not(can("parent"; "referee their own child's game"))

### f4cd162
when(is("referees"; "short"); hand to("league chair"; do("combine the two early games for a friendly")))

### f4cd170
each("junior relay teams"; total of("distance run at yesterday's practice"))

### f4cd171
each("junior relay teams"; according to(total of(plus(times("short loop laps"; 180); "long loop distance")); "coach's lap sheet"))

### f4cd172
each("junior relay teams"; rounded to(divided by(total of("leg distances in metres"); 1000); 1))
because(#1; "the team posters")

### f4cd180
not in("loaner jerseys"; "jerseys in the youth league kit bags")

### f4cd181
each("captains"; hand to("that captain"; do("shake out the bags")))
then(#1; do("report any loss"))

### f4cd182
tell("parents"; "the missing sizes for replacements")
not(can("parents"; "see player names"))

### f4cd190
keep("repair cafe items"; at least(count("visits with the same fault"); 2))

### f4cd191
group(according to("repair cafe items"; "bench card"); "serial number")

### f4cd192
when(is("serial number"; "worn off"); hand to("greeter"; do("tie a fresh tag to the handle")))
because(#1; "next time")

### f4cd200
average of("sewing repair waits on busy Saturdays")

### f4cd201
each("sewing repair tickets on busy Saturdays"; do("time the wait from taking a ticket until someone sits down, in minutes"))

### f4cd202
rounded up to a multiple of("waits"; 5)
because(#1; "the rota")
can("volunteers"; "see the raw times")
