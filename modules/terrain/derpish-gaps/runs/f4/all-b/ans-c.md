### f4cd010
according to(wheelchairs; "lobby sign-out book")
keep(#1; is(field(#1; "status"); "out"))
### f4cd011
keep(wheelchairs; is(field(wheelchairs; "status"); "out"))
because(hand to("evening porter"; do(#1)); "tomorrow's clinic")
### f4cd012
each(lifts; do("leave one wheelchair by it"))
held when(not(can("the requester"; "change that")); #1; "only the duty manager can change that")
### f4cd020
group(keep("clean linen"; is(field("clean linen"; "day"); "Monday")); "wing")
add up each(#1; "weight")
### f4cd021
according to("laundry scale slips"; "linen weights")
rounded to(#2; 1)
### f4cd022
keep("laundry slips"; is(field("laundry slips"; "condition"); "wet and hard to read"))
either(is(#1; "wet and hard to read"); because(hand to("laundry lead"; do("weigh that bag again")); "payroll"); "no change")
### f4cd030
keep("hospital visitor badges"; is before(field("hospital visitor badges"; "due"); field("hospital visitor badges"; "returned")))
keep(#1; is(field(#1; "returned"); week of(day before(today))))
### f4cd031
minus(field(#2; "returned"); field(#2; "due"))
because(#2; "security review")
missing: converting each lateness into minutes
### f4cd032
can("volunteers"; "see the times")
can("security"; "see the visitors' names")
missing: that no one other than security may see the visitors' names
### f4cd040
keep(trailers; is(field(trailers; "location"); "dock"))
keep(#1; is before(field(#1; "arrival"); "dawn"))
### f4cd041
according to(arrival times; "gate camera clock")
missing: the dispatch clock runs fast and must not be used
### f4cd042
oldest of(#1; "arrival")
either(is(field(#2; "hooked up"); "no"); hand to("yard driver"; do("move it to bay six")); "do nothing")
### f4cd050
keep(cartons; is(field(cartons; "condition"); "damaged today"))
group(#1; "vessel")
because(add up each(#2; "cartons"); "insurer")
### f4cd051
either(is(field(cartons; "corner"); "crushed"); "damage"; "not damage")
always(#1)
### f4cd052
hand to("tally clerk"; do("flag a carton"))
held when(not(is(field(#1; "initials"); "foreman")); total of(cartons); "foreman's initials needed before it goes in the total")
### f4cd060
unsure as(guess; "weight in pounds of loose freight on pier four")
### f4cd061
each(loads; rounded up to a multiple of(loads; 50))
because(#1; "the hoist")
### f4cd062
either(is("tag"; "gone"); ask("crane operator"; do("weigh it")); "no change")
### f4cd070
keep(seats; is(field(seats; "area"); "stalls"))
keep(#1; is(field(#1; "performance"); "Saturday matinee"))
count(keep(#2; is(field(#2; "status"); "free")))
### f4cd071
because(do("keep the back row off sale"); "the school party")
### f4cd072
when("ten past two"; hand to("box office lead"; do(not in(seats; "seats the school has paid for"))))
### f4cd080
each("nights of the run"; minus(field(night; "walk-up takings"); field(night; "online sales")))
### f4cd081
according to(walk-up takings; "till roll")
both(minus(#2; "booking fees"); minus(online sales; "booking fees"))
### f4cd082
minus(#2; #1)
rounded to(times(divided by(#3; online sales); 100); 2)
either(is(online sales; 0); "blank"; #4)
### f4cd090
keep(tickets; at least(field(tickets; "reprints"); 2))
### f4cd091
ask("usher"; do("tear up the old copies at the door"))
### f4cd092
held when(not(can("supervisor"; "waive the souvenir ticket charge")); do("waive it"); "only a supervisor can waive that")
do("write the reason in the shift log")
### f4cd100
according to(garden plots; "stewards' notes")
keep(#1; is(field(#1; "state"); "neglected"))
missing: how much neglect counts as "a bit"
### f4cd101
then(wait for("new growers"; 14); do("put them on that list"))
### f4cd102
because(each(gates on the list; hand to("coordinator"; do("peg a yellow ribbon on it"))); "the work day")
### f4cd110
keep(rain readings; is(field(rain readings; "place"); "allotments"))
group(#1; "week")
add up each(#2; "rain")
### f4cd111
do("read the shed gauge in millimetres")
rounded to a multiple of(#1; 0.5)
### f4cd112
either(is("gauge"; "overflowed"); do("mark the reading as a minimum"); #2)
because(#3; "nobody mistakes it for an exact amount")
### f4cd120
keep("gardeners"; more than(field("gardeners"; "compost taken"); field("gardeners"; "share")))
### f4cd121
according to(share; "wheelbarrow tally")
times(households; 2)
### f4cd122
either(is("barrows left"; "plenty"); hand to("shed steward"; do("allow an extra barrow for raised beds")); "no extra barrow")
### f4cd130
keep(deeds; is(field(deeds; "route"); "mail"))
keep(#1; is(field(#1; "indexed"); "no"))
### f4cd131
in order of(#2; field(#2; "envelope stamp"))
because(#3; "backlog meeting")
### f4cd132
when(is("stamp"; "smudged"); hand to("intake"; do("pencil the arrival date inside the flap")))
### f4cd140
keep("copy fees"; is(quarter of(field("copy fees"; "date")); quarter of(day before(today))))
group(#1; "branch")
add up each(#2; "fee")
### f4cd141
minus(#3; group(refunds; "day paid"))
### f4cd142
hand to("auditors"; #3)
rounded to a multiple of(#3; 10)
because(#5; "newsletter")
### f4cd150
according to(marriage registers; "basement archive")
keep(#1; is(field(#1; "page numbers"); "gap"))
### f4cd151
according to(page count; "handwritten numbers")
### f4cd152
held when(not(can("records deputy"; "put a loose page back")); do("put a loose page back"); "only the records deputy may do this")
then(do("two clerks check the book number"); #1)
### f4cd160
keep(teams; is(field(teams; "age group"); "under twelve"))
keep(#1; is(field(#1; "referee"); "none"))
keep(#2; is(field(#2; "day"); "Sunday"))
### f4cd161
held when(is("parent"; "on their own kid's game"); do("assign a parent to their own kid's game"); "a parent may not be put on their own kid's game")
### f4cd162
either(is("referees"; "short"); hand to("league chair"; do("combine the two early games for a friendly")); "no change")
### f4cd170
each("junior relay teams"; add up(field(practice; "distance")))
### f4cd171
according to(laps; "coach's lap sheet")
plus(times(count(short loops in #1); 180); count(long loops in #1))
### f4cd172
total of(#2)
rounded to(divided by(#3; 1000); 1)
because(#4; "team posters")
### f4cd180
according to("loaner jerseys"; "youth league kit bags")
keep(#1; is(field(#1; "status"); "missing"))
### f4cd181
each(captains; hand to("captain"; do("shake out the bags")))
ahead of(#1; do("report a loss"); "before")
### f4cd182
can("parents"; "see the missing sizes for replacements")
not(can("parents"; "see the player names"))
can("coaches"; "see the player names")
### f4cd190
group(repairs; "fault")
keep(#1; more than(count(#1); 1))
### f4cd191
group(repairs; field(bench card; "serial number"))
### f4cd192
either(is("serial number"; "worn off"); because(hand to("greeter"; do("tie a fresh tag to the handle")); "next time"); "no change")
### f4cd200
keep("sewing repairs"; is(field("sewing repairs"; "day"); "Saturday"))
average of(#1)
missing: which Saturdays count as busy
### f4cd201
minus(field(repair; "seated"); field(repair; "ticket taken"))
missing: expressing the wait in minutes
### f4cd202
rounded up to a multiple of(#1; 5)
because(#2; "the rota")
can("volunteers"; "see the raw times")
