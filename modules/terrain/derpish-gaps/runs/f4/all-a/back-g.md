For each block below, someone wrote a request as steps. Using ONLY what the steps say, write the request back as one or two plain English sentences, the way the person probably said it. Don't add anything the steps don't say.

### r | fg01
according to("isolation-room turnover tickets from yesterday", "the pager dispatch log")
because(count(keep(#1, more than(minus(field("ticket", "done time"), field("ticket", "opened time")), "45 minutes"))), "the monthly infection-control huddle")

### r | fg02
keep(group("slow turnovers", "wing"), at least(count("slow turnovers"), 3))
by(hand to("the night porter lead", "walk the supply closet and restock mop heads"), "6 a.m.")

### r | fg03
can("the EVS supervisor or charge housekeeper", "close a biohazard-spill work order")
can("trainees", "flag a room ready")
not(can("trainees", "sign off a room"))

### r | fg04
according to("soiled linen weight by ward for the week", "the scale tickets in the basement chute room")
add up each(group(keep(#1, is("this week", week of(field("ticket", "date")))), "ward"), "weight")
because(rounded up to a multiple of(#2, 5), "vendor billing")

### r | fg05
either("a ward's cart feels unusually damp or smells sour", do("wheel the cart straight to the quarantine bay and clip a red tag onto the handle"), "carry on")

### r | fg06
according to("meal trays delivered late to the fourth floor today", "the kitchen conveyor scan sheet")
add up each(group(#1, "shift"), "tray")

### r | fg07
rounded to(times("bulk broth stock in quarts", 0.946353), 2)
because(hand to("the food-safety inspector", "look at the cloudy stock"), "the cloudy stock")

### r | fg08
average of(keep("shuttle loop times between the employee garage and East Entrance", is("during heavy rain", field("loop", "weather"))))
because(rounded to a multiple of(#1, 0.5), "HR can adjust shift grace periods")

### r | fg09
when("the ticket arm jams during shift change", do("lift the gate manually with the override key"))
message("the security desk", "the gate was lifted manually", "channel 2")

### r | fg10
according to("incoming container vessels", "the harbor master's morning tide PDF")
keep(#1, is("crane gangs already assigned", field("vessel", "crane gangs")))
in order of(#2, "overdue berth hours")

### r | fg11
ahead of(hand to("the hatch clerk", "inspect the twist-lock pins by hand"), "starting a lift on an older hull", "done")
held when(is("bent", "twist-lock pins"), "the lift", "a twist-lock pin looks bent")

### r | fg12
can("a certified crane superintendent", "authorize a tandem lift over 40 metric tons")
can("shift planners", "draft the sequence")
not(can("shift planners", "clear the hoist"))

### r | fg13
according to("refrigerated boxes", "the handheld wand export from the 4 a.m. round")
keep(#1, more than(minus(field("box", "plug-in temperature"), field("box", "manifest setpoint")), 1.5))

### r | fg14
when("a cold-chain box trips its breaker twice in one night", hand to("the reefer mechanic", "reset the relay on the catwalk and hang a yellow repair tag for customs"))

### r | fg15
according to("bonded release list", "the EDI customs feed")
not in("outbound drayage gate tickets", #1)
do("list the trucks missing a release stamp")
because(#3, "the shift hold board")

### r | fg16
rounded to(divided by("gross chassis weights in pounds", 2000), 2)
held when(is("near the bridge limit", "rig"), "the rig", "waiting for the yard boss to check the axle spacing")

### r | fg17
count(keep("chassis in overflow lot C", more than(field("chassis", "hours parked"), 72)))
because(#1, "demurrage waivers")

### r | fg18
either("the license-plate camera fogs over", hand to("the gatehouse clerk", "step outside with a flashlight, write the plate on the paper clipboard, and radio lane 3"), "carry on")

### r | fg19
each("performances this week", total of("comp and rush tickets issued from the will-call ledger"))
because(#1, "the producer can compare walk-up demand against advance sales")

### r | fg20
can("the box office manager or season-desk lead", "waive the exchange fee")
can("part-time sellers", "hold seats for 24 hours")
not(can("part-time sellers", "zero out the charge"))

### r | fg21
when("a really busy matinee", ahead of(hand to("two ushers", "open the side lobby doors"), "the matinee", "ten minutes"))
hand to("two ushers", "stack extra playbills on the brass rail")

### r | fg22
according to("aisle transfer or captioning requests for Friday's show", "the web form")
according to("aisle transfer or captioning requests for Friday's show", "the phone-message notebook")
do("list the patrons who requested them")

### r | fg23
ahead of(hand to("the front-of-house captain", "wipe every captioning headset lens with a dry cloth, test the battery light, and tuck a spare pair behind row G for late arrivals"), "doors open", "done")

### r | fg24
keep("school groups", is within(field("group", "deposit due date"), "today", "10 days"))
each(#1, rounded up to(field("group", "balance"), 0))
because(#2, "the mailed invoice")

### r | fg25
keep("nightly variances between cash-drawer slips and card terminal batches", more than("variance", "$2.00"))
because(do("flag each one"), "the morning deposit bag")

### r | fg26
either("the thermal ticket printer runs out of stock mid-line", then(hand to("the senior clerk", "hand-number pink voucher stubs"), message("the lobby door checker", "the printer is out of stock", "a call")), "carry on")

### r | fg27
according to("unclaimed artist-pass envelopes left after curtain", "the clipboard by the stage door")
count(keep(#1, is("unfamiliar", field("name", "look"))))
because(#2, "security")

### r | fg28
according to(keep("assigned plots", is("zero", total of(field("plot", "volunteer work-day hours logged in the last 30 days")))), "the waterproof binder in the shed")
because(#1, "the monthly stewardship check")

### r | fg29
keep("plots", not(is("actively tended", "plot")))
message("the member", "a polite reminder for spring renewal", "a card in the member's cubby")

### r | fg30
can("the plot steward or board chair", "reassign an abandoned bed")
can("section captains", "post a two-week notice")
not(can("section captains", "hand out keys"))

### r | fg31
according to("rain-barrel capture in gallons", "the chalk marks on the cistern wall")
add up each(group(#1, week of(field("reading", "date"))), "gallons")
rounded to a multiple of(times(total of("monthly rain-barrel capture"), 3.78541), 10)
because(#3, "the city grant report")

### r | fg32
when(is("mostly cool in the middle", "bin 2"), hand to("two weekend volunteers", "fork it over into bin 3 and soak any dry pockets with the hose"))

### r | fg33
according to("borrowed wheelbarrows and broadforks", "the checkout board")
not in(#1, "what is hanging on the hooks Sunday night")
do("list the missing tools")

### r | fg34
do("tighten any loose spade bolts with the wrench on the pegboard")
either("a handle feels splintered", do("hang a bright tape flag on it"), "carry on")
because(#2, "nobody gets hurt")

### r | fg35
add up each(group("seed-packet donations", "crop family"), "donation")
rounded to a multiple of("cash jar receipts", 0.25)
group("seed-packet donations", "heirloom varieties")
because(#3, "the autumn catalog")

### r | fg36
either("a jar of bean seeds looks damp or slightly moldy", then(do("set it aside in the quarantine crate"), message("the seed-swap treasurer", "the bean seeds are set aside", "a text")), "carry on")

### r | fg37
according to("marriage licenses issued this month", "the counter register")
count(keep(#1, is within(field("license", "ceremony window closes"), "today", "7 days")))
because(#2, "courtesy reminders")

### r | fg38
can("a sworn deputy clerk", "witness the oath and affix the raised seal")
can("seasonal interns", "verify photo IDs and print the draft form")
not(can("seasonal interns", "sign the certificate"))

### r | fg39
each("parcel deeds", times(rounded up to(field("deed", "page count"), 0), "the fee per page"))
rounded to(total of("acreage"), 3)
because(#2, "the assessor feed")

### r | fg40
either("the scanned 1920s deed looks too faint to read the lot bounds", hand to("the archivist", "pull the leather liber book from vault B and photograph the page under natural light"), "carry on")

### r | fg41
keep(group("returned absentee ballot envelopes", "voter"), more than(count("returned absentee ballot envelopes"), 1))
ahead of(do("flag the duplicates"), "the canvass board meets", "done")

### r | fg42
when("a pollbook tablet loses Wi-Fi on election morning", then(do("switch to the printed paper binder in the blue tote"), hand to("two bipartisan judges", "initial every manual lookup")))

### r | fg43
in order of("mail-in birth-certificate requests", "business days waiting")
do("separate the rush passport requests for the morning desk tray")

### r | fg44
by(do("reconcile money orders and check stubs against the fee ledger"), "4:30 p.m.")
rounded to(field("reimbursement", "postage"), 2)
do("lock the pouch in safe 2")

### r | fg45
keep("Saturday fields", more than(according to(field("field", "rain since midnight"), "the park gauge SMS"), 0.75))
because(#1, "coaches can shift U10 games to turf")

### r | fg46
do("walk the infield of any borderline diamond in cleats")
either("the pitcher's mound squelches", then(do("cancel the morning slot"), do("tape a rainout sheet to the dugout fence")), "keep the morning slot")

### r | fg47
according to("missing jerseys and shin guards by division", "the coach sign-out clipboard")
add up each(group(#1, "division"), "count")
rounded up to a multiple of(#2, 6)
because(#3, "the screen printer")

### r | fg48
do("check every catcher's helmet strap by hand")
do("toss cracked masks into the scrap bin")
because(do("leave usable spares on the top rack"), "playoffs")

### r | fg49
according to("weekend matches still lacking a center referee within 48 hours of kickoff", "the assignor spreadsheet")
keep("certified refs", less than(count("games worked"), 2))

### r | fg50
can("the head referee assigner", "approve a junior ref for U14 games")
can("team coaches", "suggest substitutes during a no-show")
not(can("team coaches", "finalize the assignment"))

### r | fg51
group("snack-stand sales", "item")
rounded to a multiple of("net fundraiser profit", 5)
because(#2, "the parents' newsletter")

### r | fg52
when("the portable freezer hums loudly or feels lukewarm inside", then(do("move the popsicles into the ice chest"), message("the league treasurer", "the freezer problem", "a call")))

### r | fg53
count each(group("items checked in today from the numbered paper tickets", "repair station"))
group("items checked in today", "outcome: fixed, needs-part, or unfixable")
because(#2, "our city waste-diversion log")

### r | fg54
rounded to(total of("items diverted from landfill, in kilograms"), 1)
keep("items", not(is("too heavy to lift safely alone", "item")))

### r | fg55
can("a qualified electrical fixer", "open a microwave or mains-powered heater")
can("apprentice volunteers", "tighten knobs and clean vents")
not(can("apprentice volunteers", "touch live wiring"))

### r | fg56
ahead of(hand to("the electrical fixer", "unplug the test strip, inspect the cord for frayed fabric, and check continuity with the multimeter"), "plugging a toaster back in", "done")
because(#1, "nobody trips the hall breaker")

### r | fg57
according to("garments waiting on zipper pulls or darning yarn", "the chalk queue board")
keep(#1, more than(field("garment", "waiting time"), "20 minutes"))
because(do("list those garments"), "the host can check whether the owner is still in the hall")

### r | fg58
either("a wool sweater looks moth-eaten in several spots", then(hand to("the mending coach", "pin a paper note with yarn weight in grams to the sleeve"), your way("the owner", "a simple visible-mend stitch")), "carry on")

### r | fg59
according to("fuses and thermal cutoffs", "the parts caddy")
keep("bins", less than(count(field("bin", "pieces")), 5))
because(do("flag those bins"), "next month's order")

### r | fg60
when("the community hall runs low on extension cords during a crowded afternoon", then(do("borrow two reels from the caretaker's closet"), do("tape down every cable across the walkway")))



WRITE YOUR ANSWERS to the file named in your task: for every block, the same ### header line copied exactly, then your sentences.
