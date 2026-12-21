For each block below, someone wrote a request as steps. Using ONLY what the steps say, write the request back as one or two plain English sentences, the way the person probably said it. Don't add anything the steps don't say.

### r | fg01
according to(isolation-room turnover tickets; "pager dispatch log")
count(keep(keep(#1; more than(field(#1; "wait"); 45)); is(field(#1; "day"); day before(today))))
because(#2; "monthly infection-control huddle")

### r | fg02
keep(keys of(group(slow turnovers; "wing")); at least(count(slow turnovers); 3))
by(hand to("night porter"; do("lead the walk of the supply closet and restock mop heads")); "6 a.m.")
each(#1; #2)

### r | fg03
held when(not(any of(can("EVS supervisor"; "close a biohazard-spill work order"); can("charge housekeeper"; "close a biohazard-spill work order"))); do("close a biohazard-spill work order"); "only the EVS supervisor or charge housekeeper can close it")
can("trainees"; "flag a room ready")
not(can("trainees"; "sign it off"))

### r | fg04
according to(soiled linen weight; "scale tickets in the basement chute room")
group(#1; "ward")
keep(#2; is(week of(field(#2; "date")); week of(today)))
add up each(#3; "weight")
rounded up to a multiple of(#4; 5)
because(#5; "vendor billing")

### r | fg05
either(any of(is("ward cart"; "damp"); is("ward cart"; "sour")); do("wheel it straight to the quarantine bay and clip a red tag onto the handle"); "no action")

### r | fg06
according to(meal trays; "kitchen conveyor scan sheet")
keep(#1; is(field(#1; "floor"); "fourth"))
keep(#2; is before(field(#2; "delivered"); field(#2; "due")))
group(#3; "shift")
count each(#4)

### r | fg07
rounded to(times(bulk broth stock; 0.946353); 2)
keep(broth; is(field(broth; "appearance"); "cloudy"))
hand to("food-safety inspector"; #2)

### r | fg08
keep(shuttle loops; is(field(shuttle loops; "route"); "employee garage to East Entrance"))
keep(#1; is(field(#1; "weather"); "heavy rain"))
average of(#2)
rounded to a multiple of(#3; 0.5)
because(#4; "HR can adjust shift grace periods")

### r | fg09
when("ticket arm jams during shift change"; do("lift the gate manually with the override key"))
then(#1; tell("security desk"; "on channel 2"))

### r | fg10
according to("incoming container vessels"; "harbor master's morning tide PDF")
keep(#1; is(field(#1; "crane gangs"); "assigned"))
in order of(#2; field(#2; "overdue berth hours"))

### r | fg11
ahead of(hand to("hatch clerk"; do("inspect the twist-lock pins by hand")); do("start a lift on an older hull"); "before")
held when(any where("twist-lock pins"; "look bent"); do("hold the crane"); "a pin looks bent")

### r | fg12
held when(not(can("certified crane superintendent"; "authorize a tandem lift over 40 metric tons")); do("authorize the tandem lift"); "only a certified crane superintendent may authorize it")
can("shift planners"; "draft the sequence")
not(can("shift planners"; "clear the hoist"))

### r | fg13
according to(refrigerated boxes; "handheld wand export from the 4 a.m. round")
keep(#1; more than(minus(field(#1; "plug-in temperature"); field(#1; "manifest setpoint")); 1.5))

### r | fg14
when(at least(count(breaker trips of the box in one night); 2); hand to("reefer mechanic"; do("reset the relay on the catwalk")))
because(then(#1; do("hang a yellow repair tag")); "customs")

### r | fg15
according to("outbound drayage gate tickets"; "EDI customs feed")
keep(#1; is one of(field(#1; "bill of lading"); field("bonded release list"; "bill of lading")))
keep(#2; is(field(#2; "release stamp"); "missing"))
because(#3; "shift hold board")

### r | fg16
rounded to(divided by(gross chassis weight; 2000); 2)
held when(is within(rig weight; "bridge limit"; "near"); until(do("check the axle spacing"; ...)); "near the bridge limit")

### r | fg17
keep(chassis; is(field(chassis; "lot"); "overflow lot C"))
keep(#1; more than(field(#1; "parked hours"); 72))
rounded down to(divided by(hours parked; 24); 0)
count(#2)
because(#4; "demurrage waivers")

### r | fg18
either(is("license-plate camera"; "fogged over"); hand to("gatehouse clerk"; do("step outside with a flashlight, write the plate on the paper clipboard, and radio lane 3")); "no change")

### r | fg19
according to("comp and rush tickets"; "will-call ledger")
keep(#1; is(week of(field(#1; "issued")); week of(today)))
group(#2; "performance")
add up each(#3; "ticket")
because(#4; "the producer can compare walk-up demand against advance sales")

### r | fg20
held when(not(any of(can("box office manager"; "waive the exchange fee"); can("season-desk lead"; "waive the exchange fee"))); do("waive the exchange fee"); "only a box office manager or season-desk lead may waive it")
lasting(can("part-time sellers"; "hold seats"); "24 hours")
not(can("part-time sellers"; "zero out the charge"))

### r | fg21
either(is("matinee"; "really busy"); ahead of(hand to("two ushers"; do("open the side lobby doors")); "the show"; "ten minutes"); "no change")
hand to("two ushers"; do("stack extra playbills on the brass rail"))

### r | fg22
according to(patrons; "web form")
keep(#1; any of(is(field(#1; "request"); "aisle transfer seats"); is(field(#1; "request"); "captioning glasses")))
keep(#2; is one of(field(#2; "name"); according to(patrons; "phone-message notebook")))

### r | fg23
ahead of(hand to("front-of-house captain"; do("wipe every captioning headset lens with a dry cloth, test the battery light, and tuck a spare pair behind row G")); "doors open"; "before")
because(#1; "late arrivals")

### r | fg24
keep("school groups"; days after within(field("school groups"; "deposit due"); today; 10))
each(#1; rounded up to(field(#1; "balance"); 0))
because(#2; "mailed invoice")

### r | fg25
do("reconcile nightly cash-drawer slips against card terminal batches")
keep(#1; more than(field(#1; "variance"); 2.00))
because(#2; "morning deposit bag")

### r | fg26
either(is("thermal ticket printer"; "out of stock"); hand to("senior clerk"; do("hand-number pink voucher stubs")); "no change")
tell("lobby door checker"; "the printer is out of stock")
then(#1; #2)

### r | fg27
according to("artist-pass envelopes"; "clipboard by the stage door")
keep(#1; is(field(#1; "claimed"); "no"))
keep(#2; is(field(#2; "name"); "unfamiliar"))
count(#3)
because(#4; "security")

### r | fg28
according to("assigned plots"; "waterproof binder in the shed")
keep(#1; is(field(#1; "volunteer work-day hours in last 30 days"); 0))
because(#2; "monthly stewardship check")

### r | fg29
keep(#2; not(is(field(#2; "state"); "actively tended")))
do("drop a polite reminder card into the member's cubby")
because(#2; "spring renewal")

### r | fg30
held when(not(any of(can("plot steward"; "reassign an abandoned bed"); can("board chair"; "reassign an abandoned bed"))); do("reassign an abandoned bed"); "only the plot steward or board chair may reassign")
can("section captains"; "post a two-week notice")
not(can("section captains"; "hand out keys"))

### r | fg31
according to("rain-barrel capture in gallons"; "chalk marks on the cistern wall")
group(#1; "week")
add up each(#2; "gallons")
times(total of(#3); 3.78541)
rounded to a multiple of(#4; 10)
because(#5; "city grant report")

### r | fg32
when(is("bin 2 middle"; "mostly cool"); hand to("two weekend volunteers"; do("fork it over into bin 3 and soak any dry pockets with the hose")))

### r | fg33
according to("borrowed wheelbarrows and broadforks"; "checkout board")
according to("tools"; "hooks Sunday night")
not in(#1; #2)

### r | fg34
keep(spades; is(field(spades; "bolts"); "loose"))
each(#1; do("tighten the bolt with the wrench on the pegboard"))
each(keep(spades; is(field(spades; "handle"); "splintered")); do("hang a bright tape flag on the handle"))
because(#3; "nobody gets hurt")

### r | fg35
group("seed-packet donations"; "crop family")
add up each(#1; "packets")
rounded to a multiple of("cash jar receipts"; 0.25)
group(keep("seed packets"; is(field("seed packets"; "variety"); "heirloom")); "variety")
because(#4; "autumn catalog")

### r | fg36
either(any of(is("jar of bean seeds"; "damp"); is("jar of bean seeds"; "moldy")); do("set it aside in the quarantine crate"); "no change")
then(#1; message("seed-swap treasurer"; "jar of bean seeds concern"; "text"))
ahead of(#2; "anyone trades it"; "before")

### r | fg37
according to("marriage licenses"; "counter register")
keep(#1; is(month of(field(#1; "issued")); month of(today)))
keep(#2; days after within(days after(field(#2; "issued"); 60); today; 7))
count(#3)
because(#4; "courtesy reminders")

### r | fg38
held when(not(can("sworn deputy clerk"; "witness the oath and affix the raised seal")); do("witness the oath and affix the raised seal"); "only a sworn deputy clerk may do this")
can("seasonal interns"; "verify photo IDs and print the draft form")
not(can("seasonal interns"; "sign the certificate"))

### r | fg39
each("parcel deeds"; times(rounded up to(field("parcel deeds"; "pages"); 0); "fee per page"))
rounded to(total of(acreage); 3)
because(#2; "assessor feed")

### r | fg40
either(is("scanned 1920s deed"; "too faint to read the lot bounds"); hand to("archivist"; do("pull the leather liber book from vault B and photograph the page under natural light")); "no change")

### r | fg41
group("returned absentee ballot envelopes"; "precinct")
keep(#1; is one of(field(#1; "voter"); "voter roll"))
keep(#2; more than(count(#2); 1))
ahead of(do("flag duplicates"); "the canvass board meeting"; "before")

### r | fg42
when(is("pollbook tablet"; "loses Wi-Fi"); do("switch to the printed paper binder in the blue tote"))
each("manual lookups"; hand to("two bipartisan judges"; do("initial it")))
then(#1; #2)

### r | fg43
keep("requests"; is(field("requests"; "type"); "mail-in birth certificate"))
in order of(#1; field(#1; "business days waiting"))
keep("requests"; is(field("requests"; "type"); "rush passport"))
do("put them in the morning desk tray")

### r | fg44
when("4:30 p.m."; do("reconcile money orders and check stubs against the fee ledger"))
rounded to(postage reimbursements; 2)
do("lock the pouch in safe 2")
then(#1; then(#2; #3))

### r | fg45
according to(fields; "park gauge SMS")
keep(#1; more than(field(#1; "rain since midnight"); 0.75))
keep(#2; is(field(#2; "day"); "Saturday"))
because(#3; "coaches can shift U10 games to turf")

### r | fg46
each("borderline diamonds"; do("walk the infield in cleats"))
either(is("pitcher's mound"; "squelches"); then(do("cancel the morning slot"); do("tape a rainout sheet to the dugout fence")); "no change")

### r | fg47
according to("missing jerseys and shin guards"; "coach sign-out clipboard")
group(#1; "division")
add up each(#2; "count")
rounded up to a multiple of(#3; 6)
because(#4; "the screen printer")

### r | fg48
each("catchers' helmet straps"; do("check by hand"))
each(keep(masks; is(field(masks; "condition"); "cracked")); do("toss into the scrap bin"))
do("leave usable spares on the top rack")
because(#3; "playoffs")

### r | fg49
according to("weekend matches"; "assignor spreadsheet")
keep(#1; is(field(#1; "center referee"); "none"))
keep(#2; is within(field(#2; "kickoff"); today; 2))
keep("certified refs"; less than(count(games worked by each ref); 2))

### r | fg50
held when(not(can("head referee assigner"; "approve a junior ref for U14 games")); do("approve a junior ref for U14 games"); "only the head referee assigner may approve")
can("team coaches"; "suggest substitutes during a no-show")
not(can("team coaches"; "finalize the assignment"))

### r | fg51
group("snack-stand sales"; "item")
rounded to a multiple of(minus(total of("snack-stand sales"); costs); 5)
because(#2; "parents' newsletter")

### r | fg52
when(any of(is("portable freezer"; "hums loudly"); is("portable freezer"; "lukewarm")); do("move the popsicles into the ice chest"))
message("league treasurer"; "freezer problem"; "phone call")
then(#1; #2)

### r | fg53
keep("numbered paper tickets"; is(field("numbered paper tickets"; "date"); today))
group(#1; "outcome")
count each(#2)
because(#3; "city waste-diversion log")

### r | fg54
do("weigh items on the hanging luggage scale")
rounded to(#1; 1)
keep("items"; not(is(field("items"; "lift"); "too heavy to lift safely alone")))

### r | fg55
held when(not(can("qualified electrical fixer"; "open a microwave or mains-powered heater")); do("open a microwave or mains-powered heater"); "only a qualified electrical fixer may open these")
can("apprentice volunteers"; "tighten knobs and clean vents")
not(can("apprentice volunteers"; "touch live wiring"))

### r | fg56
ahead of(hand to("electrical fixer"; do("unplug the test strip, inspect the cord for frayed fabric, and check continuity with the multimeter")); "plugging a toaster back in"; "before")
because(#1; "nobody trips the hall breaker")

### r | fg57
according to("garments"; "chalk queue board")
keep(#1; any of(is(field(#1; "waiting for"); "zipper pulls"); is(field(#1; "waiting for"); "darning yarn")))
keep(#2; more than(field(#2; "wait minutes"); 20))
because(#3; "the host can check whether the owner is still in the hall")

### r | fg58
either(is("wool sweater"; "moth-eaten in several spots"); then(hand to("mending coach"; do("pin a paper note with yarn weight in grams to the sleeve")); your way("the owner"; "show a simple visible-mend stitch")); "no change")

### r | fg59
according to("fuses and thermal cutoffs"; "parts caddy")
according to("restock tally sheet"; "supply locker")
keep(keys of(group(#1; "bin")); less than(count(#1); 5))
because(#3; "next month's order")

### r | fg60
when(is("hall extension cords"; "running low"); do("borrow two reels from the caretaker's closet"))
each("cables across the walkway"; do("tape it down"))
then(#1; #2)



WRITE YOUR ANSWERS to the file named in your task: for every block, the same ### header line copied exactly, then your sentences.
