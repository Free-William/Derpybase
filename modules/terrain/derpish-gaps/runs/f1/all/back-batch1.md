### claude-haiku-c | cb001
keep(sales; is(field(sale; "weekday"); "Saturday"))
group(#1; field(sale; "loaf"))
first n of(in order of(keys of(#2); field(#2; "sold out time")); 3)

### claude-haiku-c | cb002
keep(days; at least(field(day; "loaf count"); 20))
count(#1)

### claude-haiku-c | cb003
as it was at("the list"; field("price rise"; "date"))
your way("me"; "show the change between #1 and the list now")

### claude-haiku-c | cb004
when("the repair is picked up"; message("the rider"; "a receipt"; "text"))

### claude-haiku-c | cb005
either(is(order; "a gift"); message("whoever paid"; order; "the usual channel"); message("the recipient"; order; "the usual channel"))

### claude-haiku-c | cb006
group(sales; field(sale; "stall"))
each(#1; minus(total of(field(sale; "amount")); total of(field(sale; "card fee"))))

### claude-haiku-c | cb007
when("the closing"; rounded to(total; 2))

### claude-haiku-c | cb008
do both and wait(do("print the envelopes"); do("dry the invitations"))

### claude-haiku-c | cb009
is("Jo signs off on a sample"; "yes")
held when(not(#1); do("the whole order"); "waiting for Jo to sign off on a sample")

### claude-haiku-c | cb010
either(is("her answer"; "no"); do("restore yesterday's design"); "keep the current design")

### claude-haiku-c | cb011
keep(leases; is within(field(lease; "end date"); "today"; 42))

### claude-haiku-c | cb012
keep(units; is empty(field(unit; "tenant")))
hand to("the cleaners"; #1)

### claude-haiku-c | cb013
keep(orders; is before(field(order; "ready date"); "the funeral"))

### claude-haiku-c | cb014
either(not(is("the chapel's time"; "our ticket time")); "the chapel's time"; "our ticket time")

### claude-haiku-c | cb015
days between("today"; "Friday")

### claude-haiku-c | cb016
either(is empty("the forecast"); "last Friday's sales"; "the forecast")

### claude-haiku-c | cb017
group(alterations; field(alteration; "job"))
count each(#1)
keep(keys of(#1); more than(#2; 1))

### claude-haiku-c | cb018
field("the original fitting"; "fitter")

### claude-haiku-c | cb019
group(kids; field(kid; "experiment"))

### claude-haiku-c | cb020
(no steps)

### claude-haiku-c | cb021
remind("the families"; "the books are due"; days after("the book due date"; -3))

### claude-haiku-c | cb022
keep(families; not(is(field(family; "renewal status"); "renewed")))

### claude-haiku-c | cb023
in order of(teams; field(team; "wins"))

### claude-haiku-c | cb024
each(sides; not in(field(side; "scores"); smallest of(field(side; "scores"))))

### claude-haiku-c | cb025
each(classes; divided by(field(class; "roll length"); 30))

### claude-haiku-c | cb026
(no steps)

### claude-haiku-c | cb027
keep(students; both(is(field(student; "form 1"); "missing"); is(field(student; "form 2"); "missing")))
as it was at(#1; "noon")

### claude-haiku-c | cb028
keep(problems; is before(field(problem; "last checked"); field(problem; "cleared at")))

### claude-haiku-c | cb029
when(more than(field(stop; "distance moved"); "one block"); tell("the drivers"; "the stop moved"))

### claude-haiku-c | cb030
held when(not(is("dispatch confirmed the new address"; "yes")); do("the next step"); "waiting for dispatch to confirm the new address")

### claude-haiku-c | cb031
each("the fractions I missed"; ask("me"; "this fraction"))

### claude-haiku-c | cb032
until(ask("me"; "a fraction question"); "four right in a row")

### claude-haiku-c | cb033
in order of(boxes; field(box; "expiry date"))

### claude-haiku-c | cb034
keep(items; is(field(item; "date"); "today"))

### claude-haiku-c | cb035
keep(numbers; is(field(number; "source"); "interview"))

### claude-haiku-c | cb036
keep(numbers; is(field(number; "kind"); "rough estimate"))

### claude-haiku-c | cb037
keep(shifts; is empty(field(shift; "volunteer")))
keep(volunteers; is(field(volunteer; "trained"); "yes"))

### claude-haiku-c | cb038
until(is("somebody agrees"; "yes"); each(backups; ask(backup; "will you cover?")))

### claude-haiku-c | cb039
not in(backups; people already asked)

### claude-haiku-c | cb040
count(keep(visitors; is within(field(visitor; "second visit"); field(visitor; "first visit"); 30)))

### claude-haiku-c | cb041
either(is("the pass"; "shared"); "maybe"; "not shared")

### claude-haiku-c | cb042
each(without repeats(field(gift; "household")); message("the household"; "thanks"; "a card"))

### claude-haiku-c | cb043
ask("the family"; "whether their name goes on the wall")

### claude-haiku-c | cb044
each(homes; keep(dogs; less than(field(dog; "weight"); field(home; "weight limit"))))

### claude-haiku-c | cb045
rounded to(field(card; "weight in pounds"); 0)
times(field(file; "weight in kilos"); 2.20462)

### claude-haiku-c | cb046
keep(sections; is(field(note; "status"); "washed out"))

### claude-haiku-c | cb047
field(route; "old")
field(route; "detour")
your way("the driver"; "show #1 beside #2")

### claude-haiku-c | cb048
in order of(patients; field(patient; "time waiting"))
each(#1; ask(patient; "a cancelled slot"))

### claude-haiku-c | cb049
then(ask("the first person"; "the question"); ask("the next person"; "the question"))

### claude-haiku-c | cb050
keep(log; is(field(entry; "meal"); "breakfast"))

### claude-haiku-c | cb051
either(is("who saw him eat"; "nobody"); "blank"; "the time he ate")

### claude-haiku-c | cb052
each(days from("the start"; "the end"); field(day; "walked distance"))

### claude-haiku-c | cb053
keep(days; not(is(field(day; "phone steps"); field(day; "watch steps"))))

### claude-haiku-c | cb054
group(records; field(record; "sleep date"))

### claude-haiku-c | cb055
unsure as("guess"; "when that was")

### claude-haiku-c | cb056
each(patients; message("the patient"; "tomorrow's prep notes"; field(patient; "preferred language")))

### claude-haiku-c | cb057
held when(is("the value"; "unknown"); message("the patient"; "tomorrow's prep notes"; "the usual channel"); "ask before sending")

### claude-haiku-c | cb058
as it was at("the rota"; "the time the alarm rang")
keep(#1; both(is(field(staff; "desk"); "desk one"); is(field(staff; "desk"); "desk two")))

### claude-haiku-c | cb059
as it was at("the rota"; "the time before corrections")

### claude-haiku-c | cb060
smallest of(keep(miles; is before(field(mile; "date"); "the break")))
smallest of(keep(miles; not(is before(field(mile; "date"); "the break"))))
your way("me"; "compare #1 with #2")

### claude-haiku-c | cb061
keep(runs; not(is(field(run; "direction"); "downhill")))

### claude-haiku-c | cb062
when("the shield drops"; each(healers; message("the healer"; "ping"; "the usual channel")))

### claude-haiku-c | cb063
either(is("the healer"; "stunned"); message("the reserve"; "ping"; "the usual channel"); message("the healer"; "ping"; "the usual channel"))

### claude-haiku-c | cb064
each(hints; then(do("save the board"); do("give the hint")))

### claude-haiku-c | cb065
do("undo the hint")

### claude-haiku-c | cb066
keep(players; at least(field(player; "wins in a row today"); 3))

### claude-haiku-c | cb067
either(is("this round"; "a bye"); "the streak as it was"; "the new streak")

### claude-haiku-c | cb068
do("replay the last ten seconds from the other player's view")

### claude-haiku-c | cb069
when(is("the doors"; "closing"); do("slow it down"))

### claude-haiku-c | cb070
share out(loot; keep(players; is(field(player; "present at kill"); "yes")))

### claude-haiku-c | cb071
do("put the leftover coins in the guild bank")

### claude-haiku-c | cb072
largest of(keep(runs; is(field(run; "status"); "completed")))
each(splits; your way("me"; "compare this split with #1"))

### claude-haiku-c | cb073
either(is("the new time"; "the old time"); "the old record"; "the new record")

### claude-haiku-c | cb074
each(newcomers; keep(players; is(field(player; "knows the rules"); "yes")))

### claude-haiku-c | cb075
each(every nth(rounds; 2); do("rotate the host"))

### claude-haiku-c | cb076
do both and wait(do("play the alto part"); do("sing the melody"))

### claude-haiku-c | cb077
until(is("I tap stop"; "yes"); do("loop the tricky bit"))

### claude-haiku-c | cb078
keep(tracks; is(field(track; "genre"); "dance"))
first n of(keep(#1; less than(field(track; "length"); "four minutes")); 5)

### claude-haiku-c | cb079
(no steps)

### claude-haiku-c | cb080
then(do("save a copy of the vocals"); do("clean up the vocals"))

### claude-haiku-c | cb081
as it was at("the vocal track"; "the breath before the chorus")

### claude-haiku-c | cb082
do("start the click")

### claude-haiku-c | cb083
when("the bass joins"; do("fade it out"))

### claude-haiku-c | cb084
then(do("pay the opener"); share out(read cents("ticket money"); "the band members"))

### claude-haiku-c | cb085
either(is("the scanner"; "offline"); "the door tally"; "the scanner count")

### claude-haiku-c | cb086
every("weekday"; remind("me"; "practice"; "after dinner"))

### claude-haiku-c | cb087
either(at least(field(day; "minutes played"); 20); "skip it"; "play it")

### claude-haiku-c | cb088
group(recordings; field(recording; "show"))
unsure as("guess"; #1)

### claude-haiku-c | cb089
tell("me"; field(recording; "source"))

### claude-haiku-c | cb090
look up("the chore rota"; "bins")
field(#1; "next person")

### claude-haiku-c | cb091
either(is("they"; "away"); do("swap their turn with mine"); "keep the turns")

### claude-haiku-c | cb092
each(every nth(days; 3); do("water the raised beds at sunrise"))

### claude-haiku-c | cb093
either(at least(field(day; "rain overnight"); "half an inch"); "skip this cycle"; do("water the beds"))

### claude-haiku-c | cb094
do("keep the original schedule")

### claude-haiku-c | cb095
keep(photos; is before(field(photo; "date"); "the kids started school"))

### claude-haiku-c | cb096
keep(photos; not(is(field(photo; "kids asked not to share"); "yes")))

### claude-haiku-c | cb097
each(ingredients; times(field(ingredient; "amount"); divided by(10; 6)))

### claude-haiku-c | cb098
each(eggs; rounded to(field(egg; "count"); 0))

### claude-haiku-c | cb099
minus(total of(keep(bills; not(is before(field(bill; "date"); "the rent rise")))); total of(keep(bills; is before(field(bill; "date"); "the rent rise"))))

### claude-haiku-c | cb100
keep(bills; is within(field(bill; "date"); "last year"; 365))
group(#1; month of(field(bill; "date")))

### claude-haiku-c | cb101
either(not(is("the cat"; "in")); message("me"; "the cat has not come in"; "text"); "nothing")

### claude-haiku-c | cb102
then(ask("me"; "a question"); ask("the neighbour"; "a question"))

### claude-haiku-c | cb103
keep(shelves; less than(field(shelf; "length"); field(smallest of(boards); "length")))

### claude-haiku-c | cb104
times(count(cuts); 3)

### claude-haiku-c | cg001
keep(receipts; is(field(receipt; "date"); "last Saturday"))
group(#1; field(receipt; "pickup slot"))
first n of(in order of(keys of(#2); count each(#2)); 3)

### claude-haiku-c | cg002
(no steps)

### claude-haiku-c | cg003
do both and wait(hand to("Jo"; count(boxed orders)); do("check the till"))

### claude-haiku-c | cg004
each(quotations; field(quotation; "archive"))
each(quotations; either(is(field(quotation; "date"); "doubtful"); unsure as("guess"; field(quotation; "date")); field(quotation; "date")))

### claude-haiku-c | cg005
then(hand to("the pupils"; "compare the quotes"); hand to("the pupils"; "read my notes"))

### claude-haiku-c | cg006
then(do("Thursday's delivery"); do("a stock count"))
hand to("Mo"; "the freezer section")

### claude-haiku-c | cg007
either(is("Mo"; "away"); hand to("the shift lead"; "Mo's work"); do("Mo's work"))

### claude-haiku-c | cg008
in order of(exercises; field(exercise; "order shown"))

### claude-haiku-c | cg009
by("the Tuesday visit"; ask("the therapist"; "what 'gentle' means"))

### claude-haiku-c | cg010
first n of(in order of(keep(games; at least(field(game; "seats"); 6)); field(game; "length")); 2)

### claude-haiku-c | cg011
either(at least(count(players); 7); ask("the newcomer"; "to pick a game"); "keep the current games")

### claude-haiku-c | cg012
do("save the six-player list")
as it was at("the six-player list"; "before the person left")

### claude-haiku-c | cg013
do both and wait(do("mark where the altos breathe"); do("the tenors hold the last note"))

### claude-haiku-c | cg014
with("the marks"; "source"; "my suggestion")

### claude-haiku-c | cg015
then(do("wall repairs"); do("painting"))

### claude-haiku-c | cg016
either(is("the landlord's answer"; "accepts the patches"); "skip painting"; "paint")
with("the photos"; "approval"; "the landlord accepts the patches")

### claude-haiku-c | cg017
then(message("the regulars"; "first pick of the damaged jackets"; "email"); do("list the damaged jackets online"))

### claude-haiku-c | cg018
either(not(is("the jacket"; "torn")); "the shelf price"; "the sale price")

### claude-haiku-c | cg019
keep(readings; is(field(reading; "logged value"); rounded to(field(reading; "raw value"); 0)))

### claude-haiku-c | cg020
keep(readings; not(is(field(reading; "logged value"); field(reading; "raw value"))))

### claude-haiku-c | cg021
each("the new dog walkers"; with(walker; "mentor"; "first two shifts"))

### claude-haiku-c | cg022
either(is("the mentor"; "cancelled"); by("the walk's start"; hand to("the coordinator"; "a replacement")); "keep the pairing")

### claude-haiku-c | cg023
remind("the patients"; "to bring their referral"; days after("the visit"; -2))

### claude-haiku-c | cg024
either(is("the text"; "bounced"); up to n tries(message("the patient"; "the reminder"; "text"); "the text"; 1); "done")

### claude-haiku-c | cg025
not in("my call list"; "Ana's call list")

### claude-haiku-c | cg026
when(is("the player"; "on the bridge"); do("creak"))
do both and wait(do("creak"); do("shake while the sound plays"))

### claude-haiku-c | cg027
either(is("the player"; "brings the cart"); "play the sound"; "stay quiet")

### claude-haiku-c | cg028
then(hand to("Eli"; "clap the rhythm"); hand to("Eli"; "play it"))
each("the bars"; up to n tries(do("play the bar"); "the bar"; 2))

### claude-haiku-c | cg029
with("the practice card"; "tempo"; "60 beats per minute")
hand to("his dad"; "set the metronome to 60 beats per minute")

### claude-haiku-c | cg030
share out(read cents("the water bill"); nights stayed)

### claude-haiku-c | cg031
minus("my share from the bill emailed yesterday"; "my share in May")
your way("me"; "show the change")

### claude-haiku-c | cg032
either(is("the substitution"; "yes"); ask("the couple"; "approve the substitution"); "roses")

### claude-haiku-c | cg033
wait for("the price"; 10)
unsure as("guess"; "the peony cost")

### claude-haiku-c | cg034
keep(log; is(field(entry; "genre"); "mystery"))
group(#1; field(entry; "title"))
first n of(in order of(keys of(#2); count each(#2)); 5)

### claude-haiku-c | cg035
count(keep(renewals; not(is(field(renewal; "pupil"); field(renewal; "previous pupil")))))

### claude-haiku-c | cg036
hand to("the Tuesday crew"; "the north beds")
then(do("the mulch goes down"); hand to("the Tuesday crew"; "water the north beds"))

### claude-haiku-c | cg037
either(is("it rains overnight"; "yes"); by("noon"; do("check the soil")); do("water"))

### claude-haiku-c | cg038
do both and wait(do("log when the whistle starts"); do("log whether I'm wearing my glasses"))

### claude-haiku-c | cg039
unsure as("guess"; "the times I only half remember")

### claude-haiku-c | cg040
in order of(hints; field(hint; "reveal level"))
held when(not(is("the solver asks"; "yes")); last of(#1); "hidden until the solver asks")

### claude-haiku-c | cg041
as it was at("yesterday's first hint"; "yesterday")
tell("me"; "which word was swapped out")

### claude-haiku-c | cg042
is before("the count-in"; "the bass entrance")

### claude-haiku-c | cg043
unsure as("guess"; "the tempo from the rehearsal tape")

### claude-haiku-c | cg044
every("Sunday"; do("rotate the chore wheel"))
with("the chore wheel"; "bins"; "me")

### claude-haiku-c | cg045
either(both(is("kid one"; "agree"); is("kid two"; "agree")); do("swap the turn"); "keep the turn")

### claude-haiku-c | cg046
each("the swapped jobs"; with(job; "name"; field(job; "kid")))

### claude-haiku-c | cg047
in order of("the repairs"; field(repair; "promised pickup time"))
keep(#1; is within(field(repair; "promised pickup time"); "now"; 2))

### claude-haiku-c | cg048
when("a part arrives"; message("the mechanic on that bike"; "the part has arrived"; "the usual channel"))

### claude-haiku-c | cg049
do both and wait(do("costume fittings"); do("the chorus rehearses"))
each("the soloists"; do("a ten-minute fitting"))

### claude-haiku-c | cg050
either(is("Bea's bus"; "on time"); "Bea first, Max as backup"; "Max first, Bea as backup")

### claude-haiku-c | cg051
message("the first-time donors"; "a thank-you mentioning the ramp their gifts will fund"; "the usual channel")

### claude-haiku-c | cg052
held when(not(is("finance"; "confirmed")); message("the donors"; "the thank-you"; "the usual channel"); "waiting for finance")

### claude-haiku-c | cg053
unsure as("guess"; "the nap duration")

### claude-haiku-c | cg054
either(is("I slept through"; "yes"); "blank"; "what woke me")

### claude-haiku-c | cg055
group(players; field(player; "rating"))

### claude-haiku-c | cg056
then(do("save the draw"); do("add the late entries"))
as it was at("the draw"; "before the late entries")

### claude-haiku-c | cg057
do("cut the theme to twelve seconds")

### claude-haiku-c | cg058
either(is("the episode"; "has a spoken intro"); "the short mix"; "the long mix")

### claude-haiku-c | cg059
each(ingredients; times(field(ingredient; "quantity"); divided by(6; "the card's serving count")))

### claude-haiku-c | cg060
rounded to(field(onion; "count"); 0)
hand to("me"; "ask Gran about 'a knob of butter'")

### claude-haiku-c | cg061
when("the delivery scan finishes"; hand to("Mei"; keep(cartons; is(field(carton; "condition"); "dented"))))

### claude-haiku-c | cg062
held when(not(is("Mei"; "signed")); do("keep them off the sales floor"); "waiting for Mei's signature")
keep(cartons; is(field(carton; "released date"); "today"))

### claude-haiku-c | cg063
then(your way("me"; "the fraction step"); do("convert to a decimal"))
rounded to(#2; 2)

### claude-haiku-c | cg064
up to n tries(ask("me"; "another one"); "try again"; 2)
then(your way("me"; "the working"))

### claude-haiku-c | cg065
first n of(in order of("the bags"; field(bag; "weight")); 3)

### claude-haiku-c | cg066
each("the weights"; rounded to(field(weight; "value"); 0))

### claude-haiku-c | cg067
do both and wait(message("my brother"; "please cover lunch"; "the usual channel"); do("take Mum to her appointment"))

### claude-haiku-c | cg068
either(is("my brother"; "busy"); message("Jo"; "please cover lunch"; "the usual channel"); "keep it as is")

### claude-haiku-c | cg069
(no steps)

### claude-haiku-c | cg070
with("the rule"; "range"; "six squares")

### claude-haiku-c | cg071
keep("the keys"; is(field(key; "buzz after tuning"); "yes"))
unsure as("guess"; keep(#1; is(field(key; "times heard"); 1)))

### claude-haiku-c | cg072
do both and wait(hand to("Sam"; "test those keys again"); do("listen from the back row"))

### claude-haiku-c | cg073
in order of("the labels"; not(is(field(label; "room"); "hallway")))

### claude-haiku-c | cg074
either(is(field(label; "code"); "none"); unsure as("missing"; "warm white"); "warm white")

### claude-haiku-c | cg075
then(hand to("the first barista"; "weigh the beans"); hand to("the first barista"; "fill the hopper"))

### claude-haiku-c | cg076
either(is("the scale"; "flickers"); "a second weighing"; "no second weighing")

### claude-haiku-c | cg077
keep("the quotes"; is(field(quote; "speaker"); "the captain"))

### claude-haiku-c | cg078
then(hand to("the reporter"; "the cuts"); ask("the coach"; "to clear her quote"))

### claude-haiku-c | cg079
hand to("the learner"; "choose the passage")

### claude-haiku-c | cg080
either(is("she stalls on a word"; "yes"); up to n tries(ask("her"; "the word"); "the word"; 1); "read on")

### claude-haiku-c | cg081
message("Lee"; "whether he wants company during tomorrow's infusion"; "the usual channel")

### claude-haiku-c | cg082
either(is("he asks me to leave"; "yes"); "leave when he asks"; "stay twenty minutes")

### claude-haiku-c | cg083
in order of("the players"; field(player; "best two runs"))
unsure as("guess"; "scores we only have by word of mouth")

### claude-haiku-c | cg084
hand to("the referee"; "approve corrections")

### claude-haiku-c | cg085
then(do("my entrance after the flute solo"); do("circle the overlapping bar"))

### claude-haiku-c | cg086
do("the conductor's new fingering")

### claude-haiku-c | cg087
then(do("cool the biscuits"); do("ice"))

### claude-haiku-c | cg088
do("keep 'until golden' as written")
ask("my granddaughter"; "what colour she sees on her first batch")

### claude-haiku-c | cg089
either(is("the item"; "first sketch"); "a flat rate"; times(hours; rate))

### claude-haiku-c | cg090
when("the client accepts the cover"; days after("today"; 30))

### claude-haiku-c | cg091
group("the pupils"; field(pupil; "coach"))
each(#1; hand to("an adult"; count(#1)))

### claude-haiku-c | cg092
either(is("the count"; "short"); up to n tries(hand to("the same adult"; "count again"); "the count"; 1); "keep the count")

### claude-haiku-c | cg093
minus(total of("this winter's door sheets"); total of("last winter's door sheets"))

### claude-haiku-c | cg094
rounded to(field(increase; "amount"); 0)

### claude-haiku-c | cg095
ask("the venue"; "how wide its accessible entrance is, in centimetres")

### claude-haiku-c | cg096
either(is("the front desk's answer"; "guess"); ask("the building manager"; "to measure the entrance"); "keep the answer")

### claude-haiku-c | cg097
then(hand to("a volunteer"; "explain one round"); hand to("the newcomers"; "play"))

### claude-haiku-c | cg098
ask("the waiting list"; "the open seat")

### claude-haiku-c | cg099
keep("the edits"; is(field(edit; "clean"); "yes"))
first n of(in order of(#1; field(edit; "length")); 3)

### claude-haiku-c | cg100
either(is("the two edits' length"; "the same"); ask("the presenter"; "choose one and log why"); "keep the order")

### claude-haiku-c | cg101
every("week"; hand to("the person"; "the laundry turn"))

### claude-haiku-c | cg102
either(is("the wash"; "failed"); up to n tries(do("the wash"); "the wash"; 1); "next slot")

### claude-haiku-c | cg103
keep(tally cards; is(field(card; "date"); "Sunday"))
group(#1; field(card; "jam"))
first n of(in order of(keys of(#2); total of(#2)); 5)

### claude-haiku-c | cg104
keep("the flavours"; more than(field(flavour; "rank last week"); field(flavour; "rank now")))
unsure as("readings"; "the rank from the smudged tally")

### control-haiku | cb001
do(rank loaves by sell-out time on Saturdays; keep the three earliest)

### control-haiku | cb002
do(keep only days where that loaf was baked at least 20 times; then rank)

### control-haiku | cb003
do(compare the sold-out list before and after the price-change date; show what changed)

### control-haiku | cb004
do(on repair pickup, send rider a receipt by text)

### control-haiku | cb005
do(if order is a gift, send it to the payer instead of the recipient)

### control-haiku | cb006
do(sum sales per stall; subtract card fees; show net take per stall)

### control-haiku | cb007
do(keep amounts unrounded; round the closing total once to nearest 0.05)

### control-haiku | cb008
do(allow envelope printing to start now, in parallel with invitations drying)

### control-haiku | cb009
do(hold whole order; release only after Jo approves the sample)

### control-haiku | cb010
do(if Jo says no, restore yesterday's design)

### control-haiku | cb011
do(filter leases ending within the next 42 days; list them)

### control-haiku | cb012
do(list empty units in a separate list with unit IDs for cleaner booking)

### control-haiku | cb013
do(compare each order's due date with funeral date; flag orders at risk of missing it)

### control-haiku | cb014
do(if chapel time conflicts with our ticket, use chapel time)

### control-haiku | cb015
do(compute oat milk needed from today through Friday; order that amount)

### control-haiku | cb016
do(use the forecast; if blank, use last Friday's sales)

### control-haiku | cb017
do(list alterations with more than one redo event)

### control-haiku | cb018
do(include the original fitter's name on each alteration record)

### control-haiku | cb019
do(pair kids so each pair chose different experiments)

### control-haiku | cb020
do(keep siblings in different pairs; if no other option, the child works alone)

### control-haiku | cb021
do(find families whose book is due in three school days; send each a reminder)

### control-haiku | cb022
do(exclude families already renewed; remind the rest)

### control-haiku | cb023
do(sort teams by wins descending; break ties by speaker points)

### control-haiku | cb024
do(on each side drop the lowest speaker score first; then total)

### control-haiku | cb025
do(for each class, count floor(roll length in cm / 30) full strips)

### control-haiku | cb026
do(exclude one metre from cutting; keep it for the display)

### control-haiku | cb027
do(list students missing both forms as of 12:00 today)

### control-haiku | cb028
do(compare current status to last-check snapshot; list items now cleared)

### control-haiku | cb029
do(compare stop address with previous; if moved over one block, notify driver)

### control-haiku | cb030
do(hold the address change; send to driver only after dispatch confirms)

### control-haiku | cb031
do(collect fractions answered wrong; quiz them again)

### control-haiku | cb032
do(track consecutive correct answers; end quiz when streak reaches four)

### control-haiku | cb033
do(sort boxes by expiry date ascending; pack soonest first)

### control-haiku | cb034
do(find items dated today; set them aside for walk-ins)

### control-haiku | cb035
do(list numbers in the draft whose source is an interview)

### control-haiku | cb036
do(label each rough estimate as approximate in the text)

### control-haiku | cb037
do(match tonight's empty shifts to trained volunteers; fill them)

### control-haiku | cb038
do(contact backups one at a time in order; stop at first acceptance)

### control-haiku | cb039
do(track who was already asked; skip them)

### control-haiku | cb040
do(count visitors with a repeat visit within 30 days)

### control-haiku | cb041
do(if the pass was shared, label the result as maybe)

### control-haiku | cb042
do(dedupe households by ID; thank each household once)

### control-haiku | cb043
do(ask the family whether their name goes on the wall; include only if yes)

### control-haiku | cb044
do(match foster homes to dogs whose weight is under the home's limit)

### control-haiku | cb045
do(show pounds on cards; store kilos in the file; convert lb = kg x 2.20462)

### control-haiku | cb046
do(filter Saturday's crew notes for washed-out sections; map them)

### control-haiku | cb047
do(show old route and detour side by side)

### control-haiku | cb048
do(sort cancellation list by wait time descending; offer to longest waiting first)

### control-haiku | cb049
do(wait 15 minutes after each offer before contacting the next person)

### control-haiku | cb050
do(log time Dad actually eats breakfast, per day)

### control-haiku | cb051
do(leave breakfast time blank if nobody saw him eat)

### control-haiku | cb052
do(sum each day's distance; convert to miles; show per day)

### control-haiku | cb053
do(compare phone and watch daily totals; flag days where they disagree)

### control-haiku | cb054
do(group overnight records by the date sleep started)

### control-haiku | cb055
do(record the time with an approximate flag; keep the rough value)

### control-haiku | cb056
do(send prep notes in each patient's preferred language; default if unset)

### control-haiku | cb057
do(if language is unknown, ask before sending)

### control-haiku | cb058
do(list staff assigned to both desks at alarm time)

### control-haiku | cb059
do(show the rota from the pre-correction snapshot at alarm time)

### control-haiku | cb060
do(compare fastest mile before break with fastest after break)

### control-haiku | cb061
do(exclude downhill runs before computing fastest mile)

### control-haiku | cb062
do(ping both healers as soon as the shield drops)

### control-haiku | cb063
do(if one healer is stunned, ping the reserve instead)

### control-haiku | cb064
do(save the board state before each hint)

### control-haiku | cb065
do(undo the hint by restoring the saved board; do not refund the coin)

### control-haiku | cb066
do(list players with three straight wins today)

### control-haiku | cb067
do(skip byes in streak counting; they neither add nor break)

### control-haiku | cb068
do(replay last 10 seconds from the other player's view)

### control-haiku | cb069
do(slow playback only while doors are closing)

### control-haiku | cb070
do(list players present at the kill; split loot equally among them)

### control-haiku | cb071
do(move leftover coins to the guild bank)

### control-haiku | cb072
do(compare each split to my best completed run)

### control-haiku | cb073
do(on a tie, keep the old record)

### control-haiku | cb074
do(seat each newcomer beside someone who knows the rules)

### control-haiku | cb075
do(rotate host every second round)

### control-haiku | cb076
do(play the alto part while I sing the melody)

### control-haiku | cb077
do(loop the section until stop is tapped)

### control-haiku | cb078
do(queue five dance tracks, each under four minutes)

### control-haiku | cb079
do(order tracks so no artist plays back to back)

### control-haiku | cb080
do(save a copy of the vocals before cleanup)

### control-haiku | cb081
do(restore only the breath segment before the chorus)

### control-haiku | cb082
do(start the click two bars before my entry)

### control-haiku | cb083
do(fade out when the bass joins)

### control-haiku | cb084
do(pay the opener first; then divide the remaining ticket money)

### control-haiku | cb085
do(if scanner is offline, use the door tally)

### control-haiku | cb086
do(schedule a weekday reminder after dinner to practise)

### control-haiku | cb087
do(skip if twenty minutes already played that day)

### control-haiku | cb088
do(group recordings likely from the same show by date and metadata; list them)

### control-haiku | cb089
do(state whether the date comes from the tape label or the audio)

### control-haiku | cb090
do(read the rota; name whose turn it is for bins)

### control-haiku | cb091
do(if they are away, swap their turn with mine)

### control-haiku | cb092
do(water raised beds at sunrise every third day)

### control-haiku | cb093
do(skip the cycle if half an inch or more of rain fell overnight)

### control-haiku | cb094
do(revert to the original schedule after the exception)

### control-haiku | cb095
do(filter photos taken before school start date)

### control-haiku | cb096
do(hide items the kids asked not to share)

### control-haiku | cb097
do(multiply ingredients by 10/6 to scale six to ten servings)

### control-haiku | cb098
do(round eggs up to whole; keep flour exact)

### control-haiku | cb099
do(compare heating bill before and after rent increase; show difference)

### control-haiku | cb100
do(compare the same months of last year; use year-over-year change)

### control-haiku | cb101
do(check if the cat is in by dusk; notify me if not)

### control-haiku | cb102
do(if no answer within ten minutes, contact the neighbour)

### control-haiku | cb103
do(list shelves; cut from the shortest board first)

### control-haiku | cb104
do(add three millimetres to each length for every saw cut)

### control-haiku | cg001
do(rank the three busiest pickup slots by last Saturday's till receipts)

### control-haiku | cg002
do(sort tied slots with the earlier one first)

### control-haiku | cg003
do(Jo counts boxed orders while I check the till separately)

### control-haiku | cg004
do(build a source sheet pairing each quotation with its archive; mark doubtful dates as guesses)

### control-haiku | cg005
do(hide my notes until pupils record their own views on the quotes)

### control-haiku | cg006
do(schedule stock count after Thursday delivery; assign freezer section to Mo)

### control-haiku | cg007
do(if Mo is away, shift lead takes over; lead initials sheet before filing)

### control-haiku | cg008
do(put therapist's exercises on a card in the order she showed)

### control-haiku | cg009
do(leave blank space on the card for her definition of gentle at Tuesday visit)

### control-haiku | cg010
do(filter games that seat six without teams; pick the two shortest)

### control-haiku | cg011
do(if a seventh person arrives, switch to team games; newcomer picks one)

### control-haiku | cg012
do(save the six-player list for reuse)

### control-haiku | cg013
do(mark where altos breathe during the tenors' last note)

### control-haiku | cg014
do(label marks as my suggestion, not the composer's)

### control-haiku | cg015
do(move-out list: wall repairs before painting; two evenings for both)

### control-haiku | cg016
do(skip painting if landlord accepts patches; store approval with photos)

### control-haiku | cg017
do(draft note offering regulars first pick of damaged jackets before listing online)

### control-haiku | cg018
do(deadline noon Friday; use shelf price unless a jacket is torn)

### control-haiku | cg019
do(compare each reading to raw lab numbers; list those rounded to whole grams)

### control-haiku | cg020
do(flag changed readings; keep original table recoverable)

### control-haiku | cg021
do(pair each new dog walker with a mentor for first two shifts)

### control-haiku | cg022
do(if mentor cancels, coordinator clears a replacement before the walk)

### control-haiku | cg023
do(write reminder asking patients to bring referral; send two days before visit)

### control-haiku | cg024
do(if text bounces, retry once; if it fails again, add patient to my call list)

### control-haiku | cg025
do(keep my call list separate from Ana's; no patient on both)

### control-haiku | cg026
do(bridge creaks when player steps on it and shakes while sound plays)

### control-haiku | cg027
do(stay quiet on return trip unless player brings the cart)

### control-haiku | cg028
do(practice card: Eli claps rhythm, then plays; repeat each bar twice)

### control-haiku | cg029
do(replace slowly with 60 BPM so dad can set the metronome)

### control-haiku | cg030
do(split water bill by nights stayed; round each share to the cent)

### control-haiku | cg031
do(show my share change since May using the bill emailed yesterday)

### control-haiku | cg032
do(wedding quote with roses by default; couple approves any substitution)

### control-haiku | cg033
do(hold price for ten days; label peony cost as an estimate)

### control-haiku | cg034
do(list top five borrowed mysteries from this term's checkout log)

### control-haiku | cg035
do(count renewal only when a different pupil takes the book)

### control-haiku | cg036
do(assign north beds to Tuesday crew; water after mulch is down)

### control-haiku | cg037
do(if rain overnight, check soil at noon; water only if needed)

### control-haiku | cg038
do(log whistle start time with glasses-on flag)

### control-haiku | cg039
do(mark half-remembered times as rough)

### control-haiku | cg040
do(order hints least to most revealing; hide the last until requested)

### control-haiku | cg041
do(restore yesterday's first hint; report which word was swapped)

### control-haiku | cg042
do(map count-in before bass entrance; show fill overlap with first chord)

### control-haiku | cg043
do(take tempo from rehearsal tape; label approximate until Lin checks)

### control-haiku | cg044
do(chore wheel rotates Sundays; bins stay with me)

### control-haiku | cg045
do(allow a swap if both agree; switch back the following week)

### control-haiku | cg046
do(show names beside swapped jobs)

### control-haiku | cg047
do(sort repairs by promised pickup; flag those due within two hours)

### control-haiku | cg048
do(when part arrives, alert the mechanic on that bike)

### control-haiku | cg049
do(schedule costume fittings during chorus; ten minutes per soloist)

### control-haiku | cg050
do(put Bea first if bus on time; Max is backup opener)

### control-haiku | cg051
do(draft thank-you for first-time donors mentioning the ramp)

### control-haiku | cg052
do(hold until finance confirms gifts; send under director's name)

### control-haiku | cg053
do(nap diary in minutes; allow duration marked as guess)

### control-haiku | cg054
do(add wake-cause box; leave blank if slept through)

### control-haiku | cg055
do(pair by rating for round one; keep siblings apart unless no other pairing)

### control-haiku | cg056
do(save draw before late entries; allow undo of reshuffle)

### control-haiku | cg057
do(cut theme to 12 s; host speaks over final chord)

### control-haiku | cg058
do(keep long mix as fallback for episodes without spoken intro)

### control-haiku | cg059
do(scale soup to six bowls using Gran's card quantities)

### control-haiku | cg060
do(round onions to whole; flag a knob of butter to ask Gran)

### control-haiku | cg061
do(add dented cartons to Mei's list after delivery scan)

### control-haiku | cg062
do(hide cartons from sales floor until she signs; show cartons released today)

### control-haiku | cg063
do(show fraction step before decimal; round only the final answer)

### control-haiku | cg064
do(allow two more tries before showing working)

### control-haiku | cg065
do(mark three fullest bags on map from weigh-in slips)

### control-haiku | cg066
do(round poster weights to whole kilos; keep raw list)

### control-haiku | cg067
do(draft note asking brother to cover lunch during Mum's appointment)

### control-haiku | cg068
do(draft separate request to Jo without Mum's appointment details)

### control-haiku | cg069
do(spell fades at sunrise unless dismissed sooner)

### control-haiku | cg070
do(replace nearby with six squares on map)

### control-haiku | cg071
do(list keys still buzzing after tuning; mark single-hearing ones uncertain)

### control-haiku | cg072
do(have Sam retest those keys while I listen from back row)

### control-haiku | cg073
do(paint list from shed labels; hallway first)

### control-haiku | cg074
do(mark warm white unclear where no code; flag to bring chip)

### control-haiku | cg075
do(opening checklist: first barista weighs beans before filling hopper)

### control-haiku | cg076
do(use grams throughout; allow second weighing if scale flickers)

### control-haiku | cg077
do(cut match report to 200 words; mark captain's quotes)

### control-haiku | cg078
do(show cuts to reporter before asking coach to clear quote)

### control-haiku | cg079
do(ten-minute reading warm-up; learner chooses passage)

### control-haiku | cg080
do(if she stalls, offer one retry before reading aloud)

### control-haiku | cg081
do(draft message asking Lee if he wants company at infusion)

### control-haiku | cg082
do(say I'll stay twenty minutes unless he asks me to leave sooner)

### control-haiku | cg083
do(rank by best two runs; label word-of-mouth scores)

### control-haiku | cg084
do(give players until Friday to dispute; referee approves corrections)

### control-haiku | cg085
do(mark entrance after flute solo; circle overlapping melody bar)

### control-haiku | cg086
do(pencil conductor's fingering; mark as erasable)

### control-haiku | cg087
do(biscuit recipe with Celsius oven temps; cooling before icing)

### control-haiku | cg088
do(keep until golden; ask granddaughter what colour she sees)

### control-haiku | cg089
do(invoice: flat rate for first sketch; hourly for revisions)

### control-haiku | cg090
do(date when client accepts cover; payment due 30 days later)

### control-haiku | cg091
do(sort pupils by coach; one adult counts each group before departure)

### control-haiku | cg092
do(if count is short, same adult recounts before calling office)

### control-haiku | cg093
do(compare ticket income with last winter using door sheets from both shows)

### control-haiku | cg094
do(round increase to nearest pound; mark provisional until refunds clear)

### control-haiku | cg095
do(call script asks venue for accessible entrance width in cm)

### control-haiku | cg096
do(if front desk guesses, script asks building manager to measure)

### control-haiku | cg097
do(set teaching table; volunteer explains one round before newcomers play)

### control-haiku | cg098
do(hold a seat until eight; then offer it to waiting list)

### control-haiku | cg099
do(pick three shortest clean edits from label's track sheet)

### control-haiku | cg100
do(on tie, presenter chooses and logs reason for producer)

### control-haiku | cg101
do(laundry rota starts after cheap rate; alternate who goes first weekly)

### control-haiku | cg102
do(if wash fails, that person retries once before next slot starts)

### control-haiku | cg103
do(list top five jams by jars sold from Sunday tally cards)

### control-haiku | cg104
do(flag flavours that moved up since last week; mark ranks from smudged tallies uncertain)

