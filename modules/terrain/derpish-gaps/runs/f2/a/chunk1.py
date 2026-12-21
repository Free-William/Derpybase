ROWS = [
("gm001", '''missing: cut off wholesale cafe orders at 5 AM
#1 = group(wholesale cafe orders; delivery route)
missing: round sourdough loaves up to full trays of 12
#3 = message(lead baker; bake sheet; "text")
every("morning at 5 AM"; then(#1; #3))'''),
("gm002", '''missing: a regular cafe calls in after 5 AM
#2 = not(is(oven schedule; "locked"))
#3 = is(head baker; "approves")
#4 = both(#2; #3)
missing: add their order to the batch
missing: bump their order to tomorrow's first truck
#7 = either(#4; "add order"; "bump to tomorrow's first truck")'''),
("gm003", '''#1 = put together(yesterday's bake counts; today's bake counts)
#2 = times(usual order; 1.4)
#3 = more than(today's order; #2)
#4 = unsure as(readings; #3)'''),
("gm004", '''#1 = undo(late add-on)
missing: keep the earlier sheet version
#3 = message(driver; "quick correction so nothing gets misloaded"; "text")
then(#1; #3)'''),
("gm005", '''every("end of each month"; #7)
#1 = keep(lawn and garden items; more than(days on shelf; 60))
#2 = first n of(in order of(#1; "slowest moving"); 15)
#3 = times(price; 0.75)
missing: round down to the nearest 99 cents
#5 = each(#2; #3)'''),
("gm006", '''#1 = not in(local nursery supplier items; local nursery supplier)
#2 = either(is(stock counts; "agree"); register count; receiving binder count)'''),
("gm007", '''#1 = hand to(floor supervisor; "look over the clearance list and sign off")
#2 = not in(clearance list; special customer holds)
then(#1; do(print clearance shelf tags))'''),
("gm008", '''#1 = do both and wait(do(order parts); do(reserve lift bay))
#2 = both(is(parts; "arrived"); is(mechanic; "free"))
#3 = either(#2; do(move car onto active board); "wait")
then(#1; #3)'''),
("gm009", '''#1 = ask(parts supplier; "confirm shipping")
missing: within two hours of asking
#3 = either(is(shipping; "confirmed"); "ok"; do(try backup jobber))
#4 = any of(parts supplier; backup jobber)
by(tell(customer; "it will be an overnight stay"); "3 PM")'''),
("gm010", '''#1 = is(authorization number; "received")
#2 = either(#1; "confirmed"; "provisional")
#3 = up to n tries(ask(warranty company; "authorization number"); 3)
every("morning"; #3)
missing: escalate to the shop manager if no authorization after three days'''),
("gm011", '''every("Tuesday afternoon"; #5)
missing: gather customer special-order slips
#2 = either(is(main distributor; "in stock"); "order from main distributor"; "order from indie press catalog")
#3 = keep(special-order customers; not(is(book arrival; "within two weeks")))
#4 = each(#3; message(customer; "delay notice"; "email"))'''),
("gm012", '''missing: hold prepaid orders in the back cabinet under Maya's name
#2 = more than(days between(pickup date; today); 30)
#3 = remind(customer; "book waiting for pickup"; "twice a week apart")
then(#3; "put back on floor")'''),
("gm013", '''every("Friday 4 PM"; #6)
#1 = add up each(crew groups; hours)
missing: round each crew's hours to the nearest quarter-hour
#3 = total of(truck envelope receipts for mulch and sod)
#4 = in order of(invoices; "commercial first")
then(#4; do(draft invoices))'''),
("gm014", '''#1 = is(property manager; "disputed a visit last week")
held when(#1; invoice batch; "check before-and-after photos")'''),
("gm015", '''#1 = minus(average of(cafe pounds for last 3 months); cafe pounds this month)
#2 = first n of(in order of(#1; "biggest drop"); 5)
ask(sales rep; "check in with these accounts")'''),
("gm016", '''#1 = not in(cafes; cafes closed for winter break)
#2 = unsure as(cannot judge; small order)
missing: treat a small order as a possible switch to another roaster, not a confirmed cancellation'''),
("gm017", '''#1 = message(pet owner; "confirm appointment and that rabies shot is current"; "text")
#2 = wait for(#1; 1)
then(#2; do(call pet owner once))
ahead of(#2; grooming appointment; 2)
missing: open the slot to the waitlist only after that call'''),
("gm018", '''#1 = is(dog; "big and nervous")
#2 = with(appointment; groomer; "Carla")
either(#1; #2; "normal assignment")
missing: never double-book Carla's afternoon'''),
("gm019", '''then(do(check bleed margins); then(client sign-off on proof; do(send to press queue)))'''),
("gm020", '''#1 = do(save previous proof as numbered revision)
#2 = do(recalculate delivery promise from current press availability)
then(#1; #2)
missing: drop the old deadline'''),
("gm021", '''missing: track each student's permission slip, medical form, and $15 bus fee separately
#3 = both(is(permission slip; "turned in"); both(is(medical form; "turned in"); is(bus fee; "paid")))
#4 = either(#3; do(mark student cleared for wetlands trip); "not cleared")'''),
("gm022", '''#1 = keep(students; is(form status; "missing a piece"))
#2 = not in(#1; fee-waiver list from counselor's office)
ahead of(message(family; "missing piece for wetlands trip"; "text"); wetlands trip; 3)'''),
("gm023", '''#1 = keep(tentative bus roster; is(allergy paperwork; "pending"))'''),
("gm024", '''#1 = put together(attendance absence sheet; clipboard list)
#2 = count(#1)
#3 = message(bus driver; #2; "text")
ahead of(#3; "pulling out"; 0)'''),
("gm025", '''every("Friday afternoon"; #5)
#1 = keep(students; at least(unexcused absences in last 4 weeks; 3))
#2 = in order of(#1; "most absences first")
#3 = first n of(#2; 10)
hand to(counselors; #3)'''),
("gm026", '''#1 = minus(absences last month; absences this month)
#2 = not in(absences; excused clinic visits)
#3 = keep(students; more than(#1; 0))
missing: praise students who improved, using the excluded-visits count'''),
("gm027", '''#1 = up to n tries(message(parent; "phone call"; "phone"); 3)
#2 = either(is(parent reached; "yes"); "done"; message(parent; "letter home"; "mail"))'''),
("gm028", '''every("Monday morning"; #6)
#1 = group(books more than 14 days overdue; classroom)
#2 = each(keys of(#1); message(homeroom teacher; "backpack check slip for kids"; "paper"))
#3 = wait for(#2; 7)
then(#3; message(parent; "overdue book notice"; "email"))'''),
("gm029", '''#1 = either(is(book; "found later in semester"); undo(lost book charge); "keep charge")'''),
("gm030", '''#1 = group(damaged books; condition)
missing: decide during summer inventory which to mend and which to replace'''),
("gm031", '''#1 = keep(struggling math students; is(grade; "8th"))
#2 = in order of(struggling math students; "8th graders first")
#3 = pair up(#2; "volunteer tutor free same afternoon")'''),
]
