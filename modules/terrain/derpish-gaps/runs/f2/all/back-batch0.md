### claude-haiku-a | gm001
#1 = group(wholesale cafe orders; delivery route)
#3 = message(lead baker; bake sheet; "text")
every("morning at 5 AM"; then(#1; #3))

### claude-haiku-a | gm002
#2 = not(is(oven schedule; "locked"))
#3 = is(head baker; "approves")
#4 = both(#2; #3)
#7 = either(#4; "add order"; "bump to tomorrow's first truck")

### claude-haiku-a | gm003
#1 = put together(yesterday's bake counts; today's bake counts)
#2 = times(usual order; 1.4)
#3 = more than(today's order; #2)
#4 = unsure as(readings; #3)

### claude-haiku-a | gm004
#1 = undo(late add-on)
#3 = message(driver; "quick correction so nothing gets misloaded"; "text")
then(#1; #3)

### claude-haiku-a | gm005
every("end of each month"; #7)
#1 = keep(lawn and garden items; more than(days on shelf; 60))
#2 = first n of(in order of(#1; "slowest moving"); 15)
#3 = times(price; 0.75)
#5 = each(#2; #3)

### claude-haiku-a | gm006
#1 = not in(local nursery supplier items; local nursery supplier)
#2 = either(is(stock counts; "agree"); register count; receiving binder count)

### claude-haiku-a | gm007
#1 = hand to(floor supervisor; "look over the clearance list and sign off")
#2 = not in(clearance list; special customer holds)
then(#1; do(print clearance shelf tags))

### claude-haiku-a | gm008
#1 = do both and wait(do(order parts); do(reserve lift bay))
#2 = both(is(parts; "arrived"); is(mechanic; "free"))
#3 = either(#2; do(move car onto active board); "wait")
then(#1; #3)

### claude-haiku-a | gm009
#1 = ask(parts supplier; "confirm shipping")
#3 = either(is(shipping; "confirmed"); "ok"; do(try backup jobber))
#4 = any of(parts supplier; backup jobber)
by(tell(customer; "it will be an overnight stay"); "3 PM")

### claude-haiku-a | gm010
#1 = is(authorization number; "received")
#2 = either(#1; "confirmed"; "provisional")
#3 = up to n tries(ask(warranty company; "authorization number"); 3)
every("morning"; #3)

### claude-haiku-a | gm011
every("Tuesday afternoon"; #5)
#2 = either(is(main distributor; "in stock"); "order from main distributor"; "order from indie press catalog")
#3 = keep(special-order customers; not(is(book arrival; "within two weeks")))
#4 = each(#3; message(customer; "delay notice"; "email"))

### claude-haiku-a | gm012
#2 = more than(days between(pickup date; today); 30)
#3 = remind(customer; "book waiting for pickup"; "twice a week apart")
then(#3; "put back on floor")

### claude-haiku-a | gm013
every("Friday 4 PM"; #6)
#1 = add up each(crew groups; hours)
#3 = total of(truck envelope receipts for mulch and sod)
#4 = in order of(invoices; "commercial first")
then(#4; do(draft invoices))

### claude-haiku-a | gm014
#1 = is(property manager; "disputed a visit last week")
held when(#1; invoice batch; "check before-and-after photos")

### claude-haiku-a | gm015
#1 = minus(average of(cafe pounds for last 3 months); cafe pounds this month)
#2 = first n of(in order of(#1; "biggest drop"); 5)
ask(sales rep; "check in with these accounts")

### claude-haiku-a | gm016
#1 = not in(cafes; cafes closed for winter break)
#2 = unsure as(cannot judge; small order)

### claude-haiku-a | gm017
#1 = message(pet owner; "confirm appointment and that rabies shot is current"; "text")
#2 = wait for(#1; 1)
then(#2; do(call pet owner once))
ahead of(#2; grooming appointment; 2)

### claude-haiku-a | gm018
#1 = is(dog; "big and nervous")
#2 = with(appointment; groomer; "Carla")
either(#1; #2; "normal assignment")

### claude-haiku-a | gm019
then(do(check bleed margins); then(client sign-off on proof; do(send to press queue)))

### claude-haiku-a | gm020
#1 = do(save previous proof as numbered revision)
#2 = do(recalculate delivery promise from current press availability)
then(#1; #2)

### claude-haiku-a | gm021
#3 = both(is(permission slip; "turned in"); both(is(medical form; "turned in"); is(bus fee; "paid")))
#4 = either(#3; do(mark student cleared for wetlands trip); "not cleared")

### claude-haiku-a | gm022
#1 = keep(students; is(form status; "missing a piece"))
#2 = not in(#1; fee-waiver list from counselor's office)
ahead of(message(family; "missing piece for wetlands trip"; "text"); wetlands trip; 3)

### claude-haiku-a | gm023
#1 = keep(tentative bus roster; is(allergy paperwork; "pending"))

### claude-haiku-a | gm024
#1 = put together(attendance absence sheet; clipboard list)
#2 = count(#1)
#3 = message(bus driver; #2; "text")
ahead of(#3; "pulling out"; 0)

### claude-haiku-a | gm025
every("Friday afternoon"; #5)
#1 = keep(students; at least(unexcused absences in last 4 weeks; 3))
#2 = in order of(#1; "most absences first")
#3 = first n of(#2; 10)
hand to(counselors; #3)

### claude-haiku-a | gm026
#1 = minus(absences last month; absences this month)
#2 = not in(absences; excused clinic visits)
#3 = keep(students; more than(#1; 0))

### claude-haiku-a | gm027
#1 = up to n tries(message(parent; "phone call"; "phone"); 3)
#2 = either(is(parent reached; "yes"); "done"; message(parent; "letter home"; "mail"))

### claude-haiku-a | gm028
every("Monday morning"; #6)
#1 = group(books more than 14 days overdue; classroom)
#2 = each(keys of(#1); message(homeroom teacher; "backpack check slip for kids"; "paper"))
#3 = wait for(#2; 7)
then(#3; message(parent; "overdue book notice"; "email"))

### claude-haiku-a | gm029
#1 = either(is(book; "found later in semester"); undo(lost book charge); "keep charge")

### claude-haiku-a | gm030
#1 = group(damaged books; condition)

### claude-haiku-a | gm031
#1 = keep(struggling math students; is(grade; "8th"))
#2 = in order of(struggling math students; "8th graders first")
#3 = pair up(#2; "volunteer tutor free same afternoon")

### claude-haiku-a | gm032
#1 = either(is(cancel time; "before noon"); hand to(standby room aide; student); message(parent; "pick up child early if wanted"; "text"))

### claude-haiku-a | gm033
#1 = is(safety training; "current")
#2 = either(more than(loan hours; 48); is(advisor sign-off; "yes"); "no sign-off needed")
both(#1; #2)

### claude-haiku-a | gm034
#2 = minus(return reading; checkout reading)
#3 = rounded to(#2; 1)

### claude-haiku-a | gm035
#1 = either(is(studio photo; "taken"); studio photo; family photo)
#2 = unsure as(cannot judge; blurry or awkwardly cropped photo)
message(photo editor; #2; "text")

### claude-haiku-a | gm036
#1 = both(is(name spelling; "confirmed by student"); is(graduating list; "verified by front office"))
either(#1; do(lock senior page spread); "hold")

### claude-haiku-a | gm037
#2 = by(do(lunch menu checked against nurse's official allergy list); "7:30 AM")
#3 = keep(students; is(allergy; "on nurse's list"))
each(#3; do(labeled alternative tray))

### claude-haiku-a | gm038
held when(is(bread brand; "substitute"); serving bread; "kitchen lead to check ingredient label")

### claude-haiku-a | gm039
every("Wednesday and Saturday morning"; then(do(weigh crates in pounds); in order of(crates; "expiring within 2 days first, then perishables, then shelf-stable")))

### claude-haiku-a | gm040
either(more than(truck delay minutes; 30); message(morning volunteers; "push setup back"; "text"); "no change")

### claude-haiku-a | gm041
#1 = times(last month turnout; 1.15)
held when(is(check-in; "open"); #1; "tentative")

### claude-haiku-a | gm042
#1 = minus(received; left over)

### claude-haiku-a | gm043
#1 = both(is(vet; "cleared"); is(trainer behavior check; "passed"))
either(#1; do(open adoption listing); "wait")
#3 = first n of(approved waitlist applicants; 3)
each(#3; message(applicant; "dog available for adoption"; "email"))

### claude-haiku-a | gm044
#1 = wait for(applicant reply; 1)
#2 = up to n tries(message(applicant; "reminder to reply"; "text"); 1)
#3 = either(is(reply; "received"); "schedule meet-and-greet"; next after(waitlist; first applicant))

### claude-haiku-a | gm045
either(is(earlier profile; "exists"); do(reopen earlier dog profile with foster notes); "start new profile")

### claude-haiku-a | gm046
#1 = lasting(tool loan; 7)
#2 = less than(tools borrowed; 6)
#3 = held when(is(cord and blade; "checked"); return power tool to shelf; "on inspection bench first")

### claude-haiku-a | gm047
#1 = either(is(late returns; 1); undo(1 dollar daily fee); "charge fee")
every("3 days"; up to n tries(message(member; "friendly reminder"; "text"); 3))
held when(is(reminders sent; 3); borrowing; "paused")

### claude-haiku-a | gm048
#1 = keep(tools; is(complaints; "frequent"))
#2 = put together(sketchy tool list; #1)

### claude-haiku-a | gm049
ahead of(do(pull expenses tagged to program from bookkeeping ledger); grant deadline; 10)
#2 = rounded to(grant budget total; 0)

### claude-haiku-a | gm050
#1 = do both and wait(do(program director reviews narrative); do(finance lead verifies numbers))
either(is(executive director sign-off on both; "yes"); do(submit packet); "hold")

### claude-haiku-a | gm051
every("February 1"; message(returning gardeners; "renew plots by March 1"; "email"))
held when(less than(volunteer hours last year; 6); renewal; "board review")

### claude-haiku-a | gm052
#1 = keep(plots; is(claimed; "no"))
#2 = in order of(waitlist; "seniors needing raised accessible beds first, then sign-up order")

### claude-haiku-a | gm053
when("severe storm watch issued"; message(certified chainsaw and generator volunteers; "available for 4-hour shifts?"; "text"))
#2 = keep(replies; is(shift; "yes"))

### claude-haiku-a | gm054
#1 = pair up(drivers; "has a spotter")

### claude-haiku-a | gm055
every("Friday"; #5)
#1 = first n of(in order of(new donations from past week; amount); 10)
#2 = keep(new donors; is(donor; "first time"))
hand to(board members; thank-you cards for put together(#1; #2))

### claude-haiku-a | gm056
#1 = minus(giving this year; giving last year)
either(more than(#1; 0); "loyal supporter thanks"; "standard thanks")

### claude-haiku-a | gm057
#1 = in order of(lab results; "urgent abnormal first")
each(#1; message(ordering doctor; result; "text"))
held when(is(result; "routine normal"); lab result; "afternoon patient calls")

### claude-haiku-a | gm058
#1 = either(both(is(ordering doctor; "off shift"); not(by(is(urgent result; "reviewed"); "2 hours"))); message(on-call physician; urgent result; "text"); "wait")

### claude-haiku-a | gm059
lasting(up to n tries(message(patient; "follow-up instructions"; "phone"); 3); 2)
either(is(patient; "answered"); "done"; message(patient; "certified letter; delivery unconfirmed"; "mail"))

### claude-haiku-a | gm060
#1 = put together(original result; amendment)
message(ordering doctor; what changed; "text")

### claude-haiku-a | gm061
#1 = days after(visit date; 2)
#2 = message(patient; "pain level compared to session baseline and whether stretches are done"; "text")

### claude-haiku-a | gm062
#1 = either(any of(is(swelling; "sharp"); more than(pain jump; 3)); message(physician; "flag before next appointment"; "text"); "continue plan")

### claude-haiku-a | gm063
#1 = either(is(physician approval to pause; "yes"); "keep reminders"; "pause")
#2 = days after(missed check-in; 1)

### claude-haiku-a | gm064
#1 = both(is(insurance coverage; "clear"); is(shelf stock; "clear"))
ahead of(#1; "refill bundle due"; 5)
either(#1; do(queue fill); "hold")

### claude-haiku-a | gm065
held when(is(prescriber; "not yet confirmed"); discharge list; "provisional until confirmed")
hand to(tech; "call prescriber to confirm")

### claude-haiku-a | gm066
every("month"; #5)
#1 = keep(patients; more than(months since last cleaning; 6))
#2 = keep(#1; is(contact preference; "text"))
#3 = not in(#1; #2)
in order of(#1; "insurance resets in December first")
each(#2; message(patient; "cleaning reminder"; "text"))
each(#3; message(patient; "cleaning reminder"; "postcard"))

### claude-haiku-a | gm067
#1 = first n of(keep(waitlist; both(is(flexible; "yes"); is(lives nearby; "yes"))); 5)
until(is(same-day slot; "taken"); each(#1; message(patient; "same-day hygiene slot is open"; "text")))

### claude-haiku-a | gm068
every("morning visit"; #6)
#1 = is(pillbox; "matches care sheet")
#2 = rounded to(weight in pounds; 1)
#3 = keep(evening doses; is(dose; "missed"))

### claude-haiku-a | gm069
#1 = more than(minus(weight today; weight earlier this week); 3)
either(#1; both(message(family caregiver; "weight jump"; "phone"); message(visiting nurse; "weight jump"; "phone")); "no action")

### claude-haiku-a | gm070
#1 = days after(last donation; 56)
held when(is(deferral; "low iron"); invite donor to next neighborhood drive; "wait until nurse clears")

### claude-haiku-a | gm071
either(is(drive; "cancelled for snow"); each(confirmed appointments; undo(appointment)); "keep drive")
message(donors; "drive cancelled; first pick at rescheduled date"; "text")

### claude-haiku-a | gm072
every("8 AM and 4 PM"; do(log vaccine fridge temperature in Celsius from digital probe))
either(any of(less than(temperature; 2); more than(temperature; 8)); message(clinic manager; "temperature out of range"; "text"); "ok")

### claude-haiku-a | gm073
held when(not(is(health department advice; "given")); vaccine batch; "quarantined as uncertain")

### claude-haiku-a | gm074
every("Tuesday night"; message(group chat; "who can make Sunday's game?"; "text"))
#2 = at least(count(confirmations by Thursday noon); 4)
either(#2; do(lock in session); do(board game night))

### claude-haiku-a | gm075
#1 = share out(gold coins; players)

### claude-haiku-a | gm076
#1 = group(magic items; holder)
#2 = either(is(character sheets; "agree"); character sheets; GM notebook)
unsure as(cannot judge; unappraised items)

### claude-haiku-a | gm077
#1 = as it was at(hit points and spell slots; end of previous night)
each(players; #1)

### claude-haiku-a | gm078
ahead of(do(close registration); Round 1; "15 minutes")
#2 = each(four tables; lasting(do(run table); "45 minutes"))
then(#2; do(post Round 2 pairings))

### claude-haiku-a | gm079
#1 = in order of(players; "total wins, then point margin")
#2 = first n of(#1; 8)

### claude-haiku-a | gm080
#1 = either(is(report; "before next round starts"); put together(original score; corrected score); "no change")
do(recalculate standings)

### claude-haiku-a | gm081
#1 = times(minus(220; season average); 0.9)
#2 = rounded down to(#1; 0)
#3 = minus(average this week; average last week)

### claude-haiku-a | gm082
#1 = either(less than(games; 9); first of(scores); average of(scores))
held when(less than(games; 9); scores; "tentative until league president checks")

### claude-haiku-a | gm083
every("Monday"; #6)
#1 = keep(raiders; is(signup time; "by Sunday midnight"))
#2 = in order of(#1; "benched last week first")
#3 = in order of(#2; "healers before damage dealers")

### claude-haiku-a | gm084
ahead of(#3; raid start; "30 minutes")
#2 = up to n tries(message(player; "confirm raid"; "text"); 2)
#3 = either(is(player; "confirmed"); "ok"; hand to(standby player from guild list; "raid spot"))

### claude-haiku-a | gm085
every("Wednesday"; #5)
#1 = keep(teen referees; both(not(is(team; "sibling's team")); not(is(game level; "above certification"))))
each(Saturday matches; hand to(#1; "center referee and two assistant referees"))

### claude-haiku-a | gm086
each(put together(both coaches; three refs); message(recipient; "field rained out Saturday morning"; "text"))

### claude-haiku-a | gm087
#1 = first n of(in order of(players; "points"); 4)
#2 = keep(players; is(record; "undefeated"))
hand to(put together(#1; #2); "booster pack")

### claude-haiku-a | gm088
#1 = pair up(players; "casual with casual where possible")
either(is(drop report; "before next round pairs"); undo(drop); "keep drop")

### claude-haiku-a | gm089
#1 = in order of(answer sheets; "order received")
#2 = either(is(team; "joker round"); times(score; 2); score)
do(read out top 3 teams)

### claude-haiku-a | gm090
held when(is(answer; "close enough to debate"); point; "check reference card")

### claude-haiku-a | gm091
each(students; do(check out one uniform and one school instrument))
held when(not(is(sizing; "verified")); marching shoes; "until sizing verified")

### claude-haiku-a | gm092
either(is(horn; "dented after Friday game"); then(hand to(repair shop; dented horn); hand to(student; "loaner from backup rack")); "no action")

### claude-haiku-a | gm093
group(uniform dry-cleaning batches; garment tag)
every("Thursday"; message(section leaders; "collect missing plumes"; "text"))

### claude-haiku-a | gm094
#1 = not in(August checkout sheet; returned gear)
#2 = keep(returned gear; is(condition; "worn out"))
#3 = put together(#1; #2)
then(#3; do(release senior clearance forms))

### claude-haiku-a | gm095
ahead of(ask(couple; "processional song choices and outdoor amplification"); wedding; "6 weeks")
either(is(couple reply; "received within 10 days"); "done"; every("week"; message(couple; "follow-up on song choices"; "text")))

### claude-haiku-a | gm096
#1 = do both and wait(do(transcribe custom pop song); do(check venue shade and power setup))
then(#1; do(lock gig sheet))

### claude-haiku-a | gm097
#1 = as it was at(setlist; before the change)
#2 = either(is(new sheet music; "ready"); aisle song; "Pachelbel classic arrangement")

### claude-haiku-a | gm098
group(rehearsal attendance; voice part)
#2 = keep(singers; more than(rehearsals missed; 3))
ahead of(do(catch-up sessions with section leaders); concert; "2 weeks")

### claude-haiku-a | gm099
held when(is(singer; "might travel on concert weekend"); singer; "tentative")
#2 = count(keep(tenors; is(travel; "yes")))

### claude-haiku-a | gm100
held when(not(is(deposit; "50 percent within 48 hours")); studio booking; "tentative")
either(is(deposit; "received"); "keep booking"; then(undo(studio booking); message(next artist who asked for that weekend; "room available"; "email")))

### claude-haiku-a | gm101
each(tweak requests; do(save numbered mix version))

### claude-haiku-a | gm102
every("Sunday evening"; message(parents; "lesson times for the week"; "text"))
either(is(cancellation; "at least 24 hours ahead"); lasting(makeup credit; 60); "charge regular lesson")

### claude-haiku-a | gm103
either(is(child; "sick"); "skip 24-hour rule"; "apply 24-hour rule")
#2 = minus(practice minutes this week; practice minutes last week)

### claude-haiku-a | gm104
by(do(load in); "5 PM")
in order of(bands; "headliner to opener")
either(both(is(sound engineer; "thumbs up"); is(door manager; "thumbs up")); do(open front doors); "wait")

### claude-haiku-a | gm105
by(do(settle band payouts); "midnight")
#2 = either(is(walk-up; "yes"); cash drawer tally; "none")
rounded to(band split; 0)

### claude-haiku-a | gm106
every("Monday morning"; #5)
#1 = count by(DJ play logs from past 7 days; album)
#2 = first n of(in order of(#1; "play count"); 30)
minus(#2 this week; #2 last week)

### claude-haiku-a | gm107
#1 = keep(tracks; not(both(is(track; "explicit"); is(play time; "daytime"))))
either(is(booth binder entry; "missing"); streaming log; booth binder)

### claude-haiku-a | gm108
every("morning at 6:30 AM"; either(more than(rain gauge reading last 24 hours; 0.5); "skip watering"; do(water raised beds for 20 minutes)))

### claude-haiku-a | gm109
either(is(temperature; "super hot"); then(do(evening misting for lettuce seedlings); remind(me; "pull shade cloth over seedlings"; "before lunch")); "no change")

### claude-haiku-a | gm110
#1 = days after(average last frost date; -42)
held when(not(is(ten-day forecast; "safe")); planting-out date; "tentative")

### claude-haiku-a | gm111
#2 = minus(this summer tomato yield; last year tomato yield)
in order of(varieties; "yield")

### claude-haiku-a | gm112
every("first of the month"; #4)
#2 = share out(electric, gas, and internet bills in cents; roommates)
each(roommates; message(roommate; amount owed to Alex; "text"))

### claude-haiku-a | gm113
every("Sunday"; hand to(next roommate at home; kitchen deep-cleaning))
#2 = keep(roommates; is(at home that weekend; "yes"))
next after(#2; last cleaner)

### claude-haiku-a | gm114
until(is(utility share; "paid"); every("2 days"; message(roommate; "gentle nudge about utility share"; "text")))
undo(duplicate grocery receipt)

### claude-haiku-a | gm115
every("Thursday night"; then(do(check what's left in fridge); do(plan five weeknight dinners)))
ahead of(message(partner; grocery list; "text"); "Friday store run"; 1)

### claude-haiku-a | gm116
#1 = keep(snack list; is(peanut-free; "yes"))
held when(not(is(both agree; "yes")); specialty ingredients; "weekend meal only")

### claude-haiku-a | gm117
at least(count(bids); 3)
#2 = in order of(bids; "total cost after checking demolition and haul-away")
held when(not(is(references; "called back")); hire; "wait for references")

### claude-haiku-a | gm118
#1 = do both and wait(plumber rough-in inspection; electrician permit sign-off)
then(#1; do(let drywall crew close the walls))

### claude-haiku-a | gm119
every("April and October"; each(gutter cleaning; furnace filter swap; smoke detector battery check))

### claude-haiku-a | gm120
#1 = wait for(handyman confirmation; 3)
then(#1; up to n tries(message(handyman; "confirm appointment"; "text"); 1))
either(is(handyman; "confirmed"); "ok"; next after(backup list; handyman))
ahead of(message(Dad; "someone coming to the door"; "text"); handyman appointment; 1)

### claude-haiku-a | gm121
ahead of(do(confirm cat sitter's keys and feeding schedule); flight; 7)
hand to(spouse; "pause mail and check passports")
ahead of(message(us; "charge travel gear"; "text"); flight; 2)

### claude-haiku-a | gm122
then(do(update airport shuttle pickup); held when(not(is(itinerary; "confirmed")); sitter return date; "tentative"))

### claude-haiku-a | gm123
either(any of(more than(miles since last oil change; 5000); more than(days since last oil change; 182)); message(me; "book an oil change"; "text"); "wait")

### claude-haiku-a | gm124
#1 = minus(mpg this month; average of(winter mpg average; summer mpg average))
#2 = less than(divided by(mpg this month; average of(winter mpg average; summer mpg average)); 0.9)
either(#2; message(me; "check tire pressure and air filters before road trip"; "text"); "no action")

### claude-haiku-b | gm001
group("wholesale cafe orders"; "delivery route")
message("lead baker"; "bake sheet"; "text")
every("morning at 5 AM"; #2)

### claude-haiku-b | gm002
is("oven schedule"; "locked")
not(#1)
ask("head baker"; "approval of the late order")
both(#2; #3)
either(#4; "add the order"; "bump to tomorrow's first truck")

### claude-haiku-b | gm003
put together("bake counts for yesterday and today")
times("usual order"; 1.4)
more than("today's order"; #2)
keep("today's orders"; #3)
do(#4)

### claude-haiku-b | gm004
undo("late add-on")
message("driver"; "correction: late add-on cancelled"; "text")

### claude-haiku-b | gm005
keep("lawn and garden items"; "sat for over 60 days")
times("item price"; 0.75)
each(#1; #2)
every("end of each month"; #3)

### claude-haiku-b | gm006
is("supplier"; "local nursery supplier")
not(#1)
keep("stock items"; #2)
is("register count"; "binder count")
either(#4; "register count"; "binder count")

### claude-haiku-b | gm007
ask("floor supervisor"; "sign-off on the clearance list")
is(#1; "signed off")
not(#2)
held when(#3; "print clearance shelf tags"; "waiting for floor supervisor sign-off")

### claude-haiku-b | gm008
do both and wait("order the parts"; "reserve a lift bay")
is("parts"; "arrived")
is("mechanic"; "free")
both(#2; #3)
not(#4)
held when(#5; "move car onto active board"; "waiting for parts and a free mechanic")

### claude-haiku-b | gm009
wait for("supplier shipping confirmation"; "2 hours")
came in time(#1; "2 hours")
not(#2)
when(#3; "try the backup jobber")

### claude-haiku-b | gm010
is("authorization number"; "received")
not(#1)
held when(#2; "warranty job"; "provisional until authorization number")
up to n tries("check authorization with warranty company"; "warranty job"; 3)
then(#4; "escalate to shop manager")

### claude-haiku-b | gm011
is("main distributor stock"; "available")
either(#2; "order from main distributor"; "order from indie press catalog")
days between("today"; "expected arrival")
more than(#4; 14)
keep("special-order customers"; #5)
message("customer"; "book arriving late notice"; "email")
each(#6; #7)
every("Tuesday afternoon"; #8)

### claude-haiku-b | gm012
days between("pickup date"; "today")
more than(#2; 30)
keep("prepaid orders"; #3)
message("customer"; "pickup reminder"; "text")
each(#4; #5)

### claude-haiku-b | gm013
total of("crew hours")
add up("mulch and sod receipts from truck envelopes")
plus(#2; #3)
in order of("invoices for commercial properties"; "commercial first")
do(#5)
every("Friday at 4 PM"; #6)

### claude-haiku-b | gm014
is("property manager"; "disputed visit last week")
held when(#2; "send invoice in batch"; "waiting for owner to check before-and-after photos")
ask("owner"; "check before-and-after photos")

### claude-haiku-b | gm015
minus("this month's whole-bean pounds"; "three-month average")
ask("sales rep"; "check in with the top 5 accounts that dropped the most")

### claude-haiku-b | gm016
is("cafe"; "closed for winter break")
not(#1)
keep("cafe orders"; #2)
is("order size"; "weirdly small")
either(#4; "possible switch to another roaster"; "normal order")

### claude-haiku-b | gm017
ahead of("text pet owner to confirm and check rabies shot"; "grooming appointment"; "2 days")
wait for("owner reply"; "24 hours")
came in time(#2; "24 hours")
not(#3)
message("pet owner"; "call to confirm appointment"; "phone")
then(#4; #5)
then(#6; "open the slot to the waitlist")

### claude-haiku-b | gm018
is("dog"; "big and nervous")
keep("grooming bookings"; #1)
with(#2; "groomer"; "Carla")

### claude-haiku-b | gm019
ask("design"; "check bleed margins first")
ask("client"; "sign off on the proof")
then(#1; #2)
then(#3; "send to press queue")

### claude-haiku-b | gm020
do("save the previous proof as a numbered revision")
ask("press"; "current availability")
do("recalculate delivery promise from press availability")

### claude-haiku-b | gm021
is("permission slip"; "turned in")
is("medical form"; "turned in")
is("bus fee"; "$15 paid")
both(#1; #2)
both(#4; #3)
not(#5)
held when(#6; "mark student cleared for wetlands trip"; "waiting for all three items")

### claude-haiku-b | gm022
ahead of("remind families missing a form or fee"; "trip"; "3 days")
is("student"; "on fee-waiver list")
not(#2)
keep("families missing a piece"; #3)
message("families"; "reminder of missing items"; "text")
each(#4; #5)

### claude-haiku-b | gm023
is("allergy paperwork"; "pending")
either(#1; "keep on tentative bus roster"; "drop from bus roster")

### claude-haiku-b | gm024
is("attendance absence sheet"; "clipboard")
message("bus driver"; "final headcount"; "in person")
then(#1; #2)

### claude-haiku-b | gm025
keep("students"; "3 or more unexcused days in past 4 weeks")
in order of(#1; "most absences first")
first n of(#2; 10)
hand to("counselors"; #3)
every("Friday afternoon"; #4)

### claude-haiku-b | gm026
keep("absences"; "not an excused clinic visit")
minus("this month's absences"; "last month's absences")
less than(#2; 0)
your way("students who improved"; "praise note")

### claude-haiku-b | gm027
up to n tries("call parent at a different time of day"; "parent"; 3)
then(#1; "send mailed letter home")

### claude-haiku-b | gm028
keep("books"; "more than two weeks overdue")
group(#1; "classroom")
do("give each homeroom teacher a gentle slip for backpack check")
wait for("teacher slip"; "7 days")
message("parents"; "overdue book notice"; "email")
then(#4; #5)

### claude-haiku-b | gm029
is("book"; "marked lost and paid for")
undo("lost-book charge")

### claude-haiku-b | gm030
is("book condition"; "beat up")
either(#1; "mend"; "replace")

### claude-haiku-b | gm031
pair up("struggling math students"; "free same afternoon as a high school volunteer tutor")
in order of(#1; "8th graders preparing for placement exams first")

### claude-haiku-b | gm032
is("tutor cancellation time"; "before noon")
either(#1; "reassign student to standby room aide"; "text parent right away")

### claude-haiku-b | gm033
is("grad student safety training"; "current")
not(#1)
held when(#2; "loan of balance or pH meter"; "safety training expired")
is("loan length"; "longer than 48 hours")
held when(#4; "loan"; "needs advisor sign-off")

### claude-haiku-b | gm034
do("log calibration reading at checkout")
do("log calibration reading at return")

### claude-haiku-b | gm035
is("studio photo"; "taken")
either(#1; "studio photo"; "family-submitted photo")
keep("portraits"; "blurry or awkwardly cropped")
message("photo editor"; "flagged portraits for review"; "email")

### claude-haiku-b | gm036
is("student"; "confirmed spelling of name")
is("front office"; "verified on graduating list")
both(#1; #2)
not(#3)
held when(#4; "lock senior page spread"; "waiting for spelling and graduating list checks")

### claude-haiku-b | gm037
keep("students"; "on nurse's official allergy list")
each(#1; "labeled alternative tray")
every("morning by 7:30 AM"; #2)

### claude-haiku-b | gm038
is("bread brand"; "substitute")
held when(#1; "serving substitute bread"; "pause until kitchen lead checks label")
ask("kitchen lead"; "check ingredient label and clear it")

### claude-haiku-b | gm039
keep("crate contents"; "expires within 2 days")
in order of("crates"; "perishables before shelf-stable boxes")
every("Wednesday and Saturday morning"; #3)

### claude-haiku-b | gm040
is("cold-truck driver"; "more than 30 minutes late")
message("morning volunteers"; "push setup back"; "text")
when(#1; #2)

### claude-haiku-b | gm041
times("last month's turnout"; 1.15)
is("check-in"; "open")
held when(#2; "household box estimate"; "tentative until check-in closes at 10 AM")

### claude-haiku-b | gm042
minus("items received"; "items left over")
keep("bulk items"; #1)
message("buyer"; "bulk items to trim next week"; "email")

### claude-haiku-b | gm043
is("foster dog"; "medically cleared and passed behavior check")
do("open the adoption listing")
message("top 3 approved waitlist applicants"; "dog is available"; "text")
when(#1; #3)

### claude-haiku-b | gm044
wait for("first applicant reply"; "24 hours")
came in time(#1; "24 hours")
not(#2)
up to n tries("send reminder text"; "first applicant"; 1)
when(#4; "move to next person on the list")

### claude-haiku-b | gm045
is("adoption"; "fell through during trial stay")
do("reopen dog's earlier profile with foster notes intact")
when(#1; #2)

### claude-haiku-b | gm046
do("put power tool on inspection bench")
ask("shop volunteer"; "check cord and blade")
then(#1; #2)
then(#2; "return tool to shelf")

### claude-haiku-b | gm047
is("return"; "late for the first time")
when(#1; "waive the $1-a-day fee")
up to n tries("send friendly reminder every 3 days"; "late borrower"; 3)
then(#3; "pause borrowing privileges")

### claude-haiku-b | gm048
keep("tools"; "sketchy or frequent complaints")
do(#1)

### claude-haiku-b | gm049
ahead of("pull program expenses from bookkeeping ledger"; "quarterly grant deadline"; "10 days")
rounded to("grant budget totals"; 0)

### claude-haiku-b | gm050
do both and wait("program director reviews narrative"; "finance lead verifies numbers")
is("executive director"; "signed off on both")
not(#2)
held when(#3; "submit packet"; "waiting for executive director sign-off")

### claude-haiku-b | gm051
message("returning gardeners"; "renew plots by March 1"; "email")
every("February 1"; #1)
is("gardener"; "logged 6 volunteer workday hours")
not(#3)
held when(#4; "renewal"; "hold for board review")

### claude-haiku-b | gm052
keep("unclaimed plots"; "unclaimed after March 1")
in order of(#1; "sign-up order")
keep(#2; "senior who needs raised accessible beds")
do(#3)

### claude-haiku-b | gm053
message("certified chainsaw and generator volunteers"; "who is available for 4-hour shifts"; "text")
when("severe storm watch issued"; #1)
do("build tentative roster as replies come in")

### claude-haiku-b | gm054
is("driver"; "paired with a spotter")
not(#1)
held when(#2; "send driver onto flooded street"; "needs a spotter")

### claude-haiku-b | gm055
keep("donations"; "from the past week")
in order of(#1; "largest gift first")
first n of(#2; 10)
keep(#1; "first-time donor with a generous gift")
put together(#3; #4)
hand to("board members"; "handwritten thank-you cards")

### claude-haiku-b | gm056
minus("this year's giving"; "last year's giving")
more than(#1; 0)
either(#2; "thank loyal supporter note"; "thank donor note")

### claude-haiku-b | gm057
is("lab result"; "urgent abnormal")
in order of("lab results"; "urgent abnormal first")
message("ordering doctor"; "urgent results"; "text")

### claude-haiku-b | gm058
wait for("ordering doctor review"; "2 hours")
came in time(#1; "2 hours")
not(#2)
when(#3; "escalate to on-call physician")

### claude-haiku-b | gm059
up to n tries("call patient about follow-up instructions"; "patient"; 3)
is(#1; "answered")
not(#2)
message("patient"; "follow-up instructions"; "certified letter")
when(#3; #4)

### claude-haiku-b | gm060
do("keep original result visible with the amendment")
message("ordering doctor"; "what changed in the corrected report"; "text")
when("lab issues corrected report"; #2)

### claude-haiku-b | gm061
days after("knee-rehab visit"; 2)
message("patient"; "pain level vs session baseline and stretches done?"; "text")
when(#1; #2)

### claude-haiku-b | gm062
is("patient report"; "sharp swelling or pain up more than 3 points")
held when(#1; "patient's next appointment"; "flagged for doctor to adjust plan")

### claude-haiku-b | gm063
is("owner"; "approved pause")
not(#1)
held when(#2; "pause check-in reminders"; "needs owner approval")
do("nudge patient again the next evening")

### claude-haiku-b | gm064
ahead of("check insurance coverage and shelf stock"; "refill bundle due"; "5 days")
is("insurance coverage"; "clear")
is("shelf stock"; "clear")
both(#2; #3)
not(#4)
held when(#5; "queue the fill"; "waiting for coverage and stock to clear")

### claude-haiku-b | gm065
is("e-prescription"; "conflicts with hospital discharge list")
held when(#1; "hospital discharge summary"; "provisional until tech confirms with prescriber")
ask("tech"; "call the prescriber to confirm")

### claude-haiku-b | gm066
keep("patients"; "more than six months since last cleaning")
keep(#1; "prefers texts")
message("text-preferring patients"; "cleaning reminder"; "text")
keep(#1; "prefers mail")
message(#4; "cleaning reminder"; "mail")
in order of(#1; "insurance resets in December first")

### claude-haiku-b | gm067
keep("flexible waitlist patients"; "live nearby")
first n of(#1; 5)
each(#2; "offer same-day hygiene slot")
up to n tries("offer same-day slot"; "waitlist patient"; 5)

### claude-haiku-b | gm068
do("check pillbox against printed care sheet")
rounded to("blood pressure and weight in pounds"; 1)
do("flag any missed evening doses")

### claude-haiku-b | gm069
minus("today's weight"; "earlier this week's weight")
more than(#1; 3)
message("family caregiver"; "weight jump alert"; "phone call")
message("visiting nurse"; "weight jump alert"; "phone call")
then(#3; #4)
when(#2; #5)

### claude-haiku-b | gm070
days after("last successful donation"; 56)
is("donor"; "deferred for low iron")
not(#2)
message("donor"; "invite to next neighborhood drive"; "text")
both(#1; #3)
when(#5; #4)

### claude-haiku-b | gm071
do("roll back every confirmed appointment")
message("donors"; "drive cancelled because of snow"; "text")
message("donors"; "first pick at rescheduled date"; "text")
then(#2; #3)

### claude-haiku-b | gm072
do("log vaccine fridge temperature in Celsius from digital probe")
keep("fridge readings"; "outside 2 to 8 degrees")
message("clinic manager"; "fridge temperature out of range"; "text")
when(#2; #3)
every("8 AM and 4 PM"; #4)

### claude-haiku-b | gm073
is("vaccine reading"; "out of range")
held when(#1; "vaccines"; "quarantined as uncertain until state health department advises")
ask("state health department"; "advice on whether batch is still usable")

### claude-haiku-b | gm074
message("group chat"; "who can make Sunday's game"; "text")
keep("players"; "confirmed by Thursday noon")
count(#2)
at least(#3; 4)
either(#4; "lock in session"; "fall back to board game night")

### claude-haiku-b | gm075
divided by("gold coins"; "party size")
rounded down to(#1; 0)
do("put leftover copper into party fund")

### claude-haiku-b | gm076
do("track who holds each magic item")
is("character sheets"; "disagree")
either(#2; "use GM notebook"; "use character sheets")
with("unappraised item"; "status"; "rough guess")

### claude-haiku-b | gm077
undo("combat ruling from previous session")
do("roll back hit points and spell slots to end of previous night")

### claude-haiku-b | gm078
ahead of("close registration"; "Round 1"; "15 minutes")
do("run all four tables at the same time for 45 minutes")
is("score slips"; "all turned in")
not(#3)
held when(#4; "post Round 2 pairings"; "waiting for signed score slips")

### claude-haiku-b | gm079
in order of("players"; "total wins then point margin")
first n of(#1; 8)
is("tie for 8th"; "present")
either(#3; "use head-to-head results"; "advance top 8")
do("advance top 8 to knockout bracket")

### claude-haiku-b | gm080
do("let head judge fix the slip")
do("recalculate standings")
then(#1; #2)

### claude-haiku-b | gm081
minus(220; "season average")
times(#1; 0.9)
rounded down to(#2; 0)
minus("this week's average"; "last week's average")
do("show each bowler's average movement")

### claude-haiku-b | gm082
is("bowler"; "fewer than nine games")
do("use provisional average from first night")
held when(#1; #2; "scores tentative until league president checks")

### claude-haiku-b | gm083
keep("raiders"; "signed up by Sunday midnight")
in order of(#1; "last week's bench players first")
do("invite raiders in this order")
every("Monday"; #3)

### claude-haiku-b | gm084
up to n tries("ping player"; "player"; 2)
is("player"; "confirmed")
not(#2)
when(#3; "pull in standby player from guild list")

### claude-haiku-b | gm085
do("assign center referee and two assistant referees to every Saturday match")
every("Wednesday"; #1)

### claude-haiku-b | gm086
is("field"; "rained out Saturday morning")
message("both coaches and all three refs"; "match rained out"; "text")
when(#1; #2)
do("mark matches as needing makeup dates")

### claude-haiku-b | gm087
in order of("players"; "top 4 finishers and undefeated")
first n of(#1; 4)
do("award booster packs")

### claude-haiku-b | gm088
undo("mistaken drop")

### claude-haiku-b | gm089
do("tally answer sheets in order")
times("team's joker round score"; 2)
in order of("team scores"; "highest first")
first n of(#3; 3)
do("read out top 3 teams")

### claude-haiku-b | gm090
is("team answer"; "close enough to debate")
when(#1; "hold point as provisional")
do("check reference card")
either("table argues"; "my answer sheet"; "Wikipedia")

### claude-haiku-b | gm091
do("check out one uniform and one school instrument per student")
do("get parent co-signed care agreement")
is("student sizing"; "verified")
not(#3)
held when(#4; "issue marching shoes"; "waiting for verified sizing")

### claude-haiku-b | gm092
is("horn"; "dented after Friday game")
when(#1; "log horn for repair shop")
when(#1; "issue loaner from backup rack")

### claude-haiku-b | gm093
do("track uniform dry-cleaning batches by garment tag")
message("section leaders"; "collect missing plumes"; "text")
every("Thursday"; #2)

### claude-haiku-b | gm094
is("returned gear"; "matches August checkout sheet")
keep("gear"; "worn out or missing")
do(#2)
then(#3; "release senior clearance forms")

### claude-haiku-b | gm095
ahead of("ask couple for processional song choices and outdoor amplification"; "wedding"; "6 weeks")
is("couple reply"; "received within 10 days")
not(#2)
message("couple"; "follow-up on song choices"; "text")
every("week"; #4)

### claude-haiku-b | gm096
do("arranger transcribes custom pop song")
do("cellist checks venue shade and power setup")
both(#1; #2)
not(#3)
held when(#4; "lock gig sheet"; "waiting for transcription and venue check")

### claude-haiku-b | gm097
is("couple aisle song change"; "final week")
undo("aisle song setlist version")
is("new sheet music"; "ready")
not(#3)
when(#4; "use classic Pachelbel arrangement")

### claude-haiku-b | gm098
keep("rehearsal attendance"; "missed more than 3 rehearsals")
group(#1; "voice part")
ahead of("catch-up sessions with section leaders"; "concert"; "2 weeks")

### claude-haiku-b | gm099
keep("singers"; "might travel on concert weekend")
with(#1; "status"; "tentative")

### claude-haiku-b | gm100
is("deposit"; "50 percent received within 48 hours")
not(#1)
held when(#2; "studio booking"; "tentative until 50% deposit")
when(#2; "release the room")
message("next artist who asked for that weekend"; "weekend now available"; "email")

### claude-haiku-b | gm101
do("save numbered mix version for each tweak")

### claude-haiku-b | gm102
message("parents"; "week's lesson times"; "text")
every("Sunday evening"; #1)
is("cancellation"; "at least 24 hours ahead")
either(#3; "grant makeup credit valid 60 days"; "charge regular lesson")

### claude-haiku-b | gm103
is("child"; "woke up sick")
either(#1; "skip strict 24-hour rule"; "apply 24-hour rule")
minus("this week's practice minutes"; "last week's practice minutes")

### claude-haiku-b | gm104
do("schedule load-in at 5 PM")
in order of("performers"; "headliner down to opener")
do(#2)
is("sound engineer"; "thumbs up")
is("door manager"; "thumbs up")
both(#4; #5)
not(#6)
held when(#7; "open front doors"; "waiting for sound engineer and door manager")

### claude-haiku-b | gm105
do("settle band payouts using ticket scanner count")
do("use cash drawer tally for walk-ups only")
rounded to("band split"; 0)
every("midnight"; #3)

### claude-haiku-b | gm106
do("tally DJ play logs from the past 7 days")
in order of("albums"; "play count")
first n of(#2; 30)
message("college chart"; "top 30 albums"; "email")
every("Monday morning"; #4)

### claude-haiku-b | gm107
is("track"; "explicit")
is("time"; "daytime")
both(#1; #2)
not(#3)
keep("tracks"; #4)
either(is("booth binder log"; "missing"); "streaming log"; "booth binder log")

### claude-haiku-b | gm108
is("rain gauge"; "more than half an inch in last 24 hours")
not(#1)
when(#2; "water raised beds for 20 minutes")
every("6:30 AM"; #3)

### claude-haiku-b | gm109
is("temperature"; "super hot")
when(#1; "add evening misting for lettuce seedlings")
when(#1; "remind me to pull shade cloth over seedlings before lunch")

### claude-haiku-b | gm110
days after("average last frost date"; -42)
do("start tomato seeds indoors on that date")
held when("ten-day forecast not safe"; "planting-out date"; "tentative until ten-day forecast looks safe")

### claude-haiku-b | gm111
minus("this summer's tomato yield"; "last year's tomato yield")
do("decide which varieties to plant again")

### claude-haiku-b | gm112
divided by("electric, gas, and internet bills"; 4)
rounded up to(#1; 2)
message("roommates"; "amount owed to Alex"; "text")
every("first of every month"; #3)

### claude-haiku-b | gm113
is("roommate"; "out of town")
either(#1; "skip them and put first in line next Sunday"; "deep-clean kitchen")
every("Sunday"; #2)

### claude-haiku-b | gm114
days after("utility share due"; 5)
message("roommate"; "gentle reminder to pay utility share"; "text")
every("2 days"; #3)
undo("duplicate grocery receipt")

### claude-haiku-b | gm115
do("check what's left in the fridge first")
do("plan five quick weeknight dinners around what needs using up")
message("partner"; "grocery list before Friday store run"; "text")
every("Thursday night"; #3)

### claude-haiku-b | gm116
with("school lunch default list"; "nut status"; "peanut-free")
is("specialty ingredient"; "agreed by both for weekend meal")
not(#2)
held when(#3; "add to grocery list"; "needs both to agree")

### claude-haiku-b | gm117
do("collect at least three written bids for kitchen cabinets")
in order of("bids"; "total cost including demolition and haul-away")
held when("references not called back"; "hire anyone"; "waiting for references")

### claude-haiku-b | gm118
is("plumber rough-in inspection"; "passed")
is("electrician permit sign-off"; "signed")
both(#1; #2)
not(#3)
held when(#4; "let drywall crew close walls"; "waiting for inspection and permit sign-off")

### claude-haiku-b | gm119
do("schedule gutter cleaning, furnace filter swaps, and smoke detector battery checks")
every("April and October"; #1)
hand to("me and my brother"; "split the visits")

### claude-haiku-b | gm120
is("handyman appointment"; "confirmed within 3 days")
not(#1)
up to n tries("retry handyman"; "appointment"; 1)
then(#3; "use neighborhood backup")
message("Dad"; "someone coming to the door"; "text")

### claude-haiku-b | gm121
ahead of("confirm cat sitter's keys and feeding schedule"; "flight"; "7 days")
do("pause mail and check everyone's passports")
ahead of("remind to charge travel gear"; "flight"; "2 days")

### claude-haiku-b | gm122
is("flight time"; "shifted")
when(#1; "update airport shuttle pickup first")
is("airline itinerary"; "confirmed")
not(#3)
held when(#4; "sitter return date"; "tentative until airline sends confirmed itinerary")

### claude-haiku-b | gm123
do("book oil change")
every("5000 miles or six months"; #1)

### claude-haiku-b | gm124
divided by("miles driven"; "gallons used")
minus("this month's mpg"; "winter and summer averages")
times("season average"; 0.9)
less than("this month's mpg"; #3)
when(#4; "remind to check tire pressure or air filters before road trip")

### claude-haiku-c | gm001
keep(cafe_orders; is(channel; "wholesale"))
group(#1; delivery_route)
message(lead_baker; bake_sheet; "text")
every("5 AM"; #4)

### claude-haiku-c | gm002
not(is(oven_schedule; "locked"))
is(head_baker_approves; "yes")
either(both(#1; #2); with(late_order; truck; "tomorrow's first"); put together(todays_batch; late_order))

### claude-haiku-c | gm003
as it was at(bake_counts; day before(today))
more than(divided by(order_qty; usual_qty); 1.4)
keep(orders; #2)
tell(me; #3)

### claude-haiku-c | gm004
undo(late_add_on)
message(driver; "correction to loaded sheet"; "text")

### claude-haiku-c | gm005
every("month end"; #4)
keep(lawn_garden_items; more than(days_unsold; 60))
first n of(in order of(#2; units_sold); 15)
each(#3; times(price; 0.75))

### claude-haiku-c | gm006
keep(stock; not(is(supplier; "local nursery")))
either(is(binder_count; register_count); register_count; binder_count)

### claude-haiku-c | gm007
held when(not(is(supervisor_signoff; "yes")); do("print clearance shelf tags"); "awaiting floor supervisor sign-off")

### claude-haiku-c | gm008
when(is(customer_approval; "yes"); do both and wait(order_parts; reserve_lift_bay))
held when(not(both(is(parts_arrived; "yes"); is(mechanic_free; "yes"))); do("move car onto active board"); "waiting for parts and a free mechanic")

### claude-haiku-c | gm009
wait for(shipping_confirmed; 0.08)
either(is(shipping_confirmed; "yes"); "continue"; try each(backup_jobber; order_part; is(in_stock; "yes")))
by(message(customer; "overnight stay"; "phone"); "3 PM")

### claude-haiku-c | gm010
held when(not(is(auth_number; "received")); do("extended-warranty job"); "provisional until authorization number arrives")
every("morning"; up to n tries(check_authorization; warranty_company; 3))
tell(shop_manager; "warranty not authorized after three days")

### claude-haiku-c | gm011
every("Tuesday afternoon"; #4)
try each(distributor_then_indie_press; find_book; is(in_stock; "yes"))
keep(special_order_slips; more than(days_to_arrive; 14))
each(#2; message(customer; "book will be late"; "email"))

### claude-haiku-c | gm012
held when(is(prepaid; "yes"); with(prepaid_order; location; "back cabinet under Maya's name"); "not held")
until(is(picked_up; "yes"); remind(customer; book; "twice a week, two days apart"))
then(wait for(picked_up; 30); do("put book back on floor"))

### claude-haiku-c | gm013
every("Friday 4 PM"; #4)
add up each(group(time_entries; crew); hours)
total of(truck_envelope_receipts)
in order of(draft_invoices; property_type)

### claude-haiku-c | gm014
held when(is(prior_week_dispute; "yes"); do("send property manager invoice"); "waiting for owner to check before-and-after photos")

### claude-haiku-c | gm015
minus(this_month_orders; average of(three_month_orders))
first n of(in order of(#1; change); 5)
ask(sales_rep; "check in with these cafes")

### claude-haiku-c | gm016
keep(cafe_orders; not(is(cafe_status; "closed for winter break")))
held when(is(order_size; "unusually small"); tell(me; "possible switch to another roaster"); "not a confirmed cancellation")

### claude-haiku-c | gm017
ahead of(message(pet_owner; "confirm appointment and rabies shot is current"; "text"); appointment; "2 days")
wait for(owner_reply; 1)
then(message(pet_owner; "confirm by phone"; "phone"); held when(is(owner_reply; "no"); do("open slot to waitlist"); "waiting for one call"))

### claude-haiku-c | gm018
keep(dogs; is(needs_extra_patience; "yes"))
each(#1; with(appointment; groomer; "Carla"))

### claude-haiku-c | gm019
then(do("check bleed margins"); then(wait for(client_proof_signoff; 3); do("send to press queue")))

### claude-haiku-c | gm020
do("recalculate delivery promise from current press availability")

### claude-haiku-c | gm021
held when(not(both(both(is(permission_slip; "signed"); is(medical_form; "turned in")); is(bus_fee; "paid"))); do("mark student cleared for wetlands trip"); "not all three turned in")

### claude-haiku-c | gm022
ahead of(each(keep(students; not(is(all_turned_in; "yes"))); message(family; "missing pieces reminder"; "text")); trip; "3 days")
keep(students; not(is(fee_waiver_list; "yes")))

### claude-haiku-c | gm023
either(is(allergy_paperwork; "pending"); with(student; bus_roster; "tentative"); student)

### claude-haiku-c | gm024
not in(clipboard_roster; absence_sheet)
count(#1)
then(do("match absence sheet against clipboard"); hand to(bus_driver; #2))

### claude-haiku-c | gm025
keep(students; at least(unexcused_absences_4wk; 3))
first n of(in order of(#1; unexcused_absences_4wk); 10)
hand to(counselors; #2)
every("Friday afternoon"; #3)

### claude-haiku-c | gm026
minus(absences_this_month; absences_last_month)
keep(students; less than(#1; 0))
each(#2; tell(student; "you improved"))

### claude-haiku-c | gm027
up to n tries(call_parent; parent_phone; 3)
either(is(parent_reached; "yes"); "reached"; message(parent; "letter home"; "mail"))

### claude-haiku-c | gm028
keep(books; more than(days_overdue; 14))
group(#1; classroom)
each(#2; tell(homeroom_teacher; "gentle slip to check backpacks"))
then(wait for(homeroom_slips; 7); message(parents; "overdue books"; "email"))
every("Monday morning"; #4)

### claude-haiku-c | gm029
undo(lost_book_charge)

### claude-haiku-c | gm030
group(books; condition)

### claude-haiku-c | gm031
pair up(keep(students; is(grade; "8")); is(volunteer_free_same_afternoon; "yes"))
pair up(students; is(volunteer_free_same_afternoon; "yes"))

### claude-haiku-c | gm032
either(is before(cancel_time; "12 PM"); with(student; room_aide; "standby room aide"); message(parent; "tutor canceled, pick up early if needed"; "text"))

### claude-haiku-c | gm033
held when(not(is(safety_training; "current")); do("lend meter"); "safety training expired")
held when(both(more than(loan_hours; 48); not(is(advisor_signoff; "yes"))); do("lend meter"); "needs advisor sign-off")

### claude-haiku-c | gm034
then(do("log calibration reading at checkout"); do("log calibration reading at return"))
each(calibration_checks; rounded to(weight_g; 4))

### claude-haiku-c | gm035
either(is(studio_photo; "taken"); studio_photo; family_photo)
keep(portraits; is(quality; "blurry or awkwardly cropped"))
tell(photo_editor; "review flagged portraits")

### claude-haiku-c | gm036
held when(not(both(is(name_spelling; "confirmed by student"); is(on_graduating_list; "yes"))); do("lock senior page spread"); "waiting for name check and graduating list")

### claude-haiku-c | gm037
by(do("match lunch menu against nurse's official allergy list"); "7:30 AM")
keep(students; is(on_allergy_list; "yes"))
each(#2; do("prepare labeled alternative tray"))
every("morning"; #3)

### claude-haiku-c | gm038
held when(is(substitute_bread; "yes"); do("serve substitute bread"); "paused until kitchen lead clears ingredient label")
tell(kitchen_lead; "check substitute bread label")

### claude-haiku-c | gm039
every("Wednesday and Saturday morning"; #3)
each(crates; do("weigh crate"))
in order of(crates; days_to_expiry)

### claude-haiku-c | gm040
when(more than(truck_delay_minutes; 30); message(morning_volunteers; "push setup back"; "text"))

### claude-haiku-c | gm041
times(last_month_turnout; 1.15)
with(#1; status; "tentative until check-in closes at 10 AM")

### claude-haiku-c | gm042
minus(received_by_item; leftover_by_item)
tell(buyer; #1)

### claude-haiku-c | gm043
when(both(is(vet_cleared; "yes"); is(behavior_check; "passed")); do("open adoption listing"))
first n of(approved_waitlist; 3)
when(both(is(vet_cleared; "yes"); is(behavior_check; "passed")); each(#2; message(applicant; "adoption available"; "text")))

### claude-haiku-c | gm044
wait for(first_applicant_reply; 1)
either(is(first_applicant_reply; "yes"); "schedule meet-and-greet"; try each(applicants; schedule_meet_and_greet; is(replied; "yes")))
remind(first_applicant; "meet-and-greet"; "once")

### claude-haiku-c | gm045
do("reopen dog's earlier profile with foster notes")

### claude-haiku-c | gm046
lasting(do("lend tool"); 7)
held when(more than(tools_borrowed; 5); do("lend tool"); "limit is 5 tools")
then(do("check cord and blade on inspection bench"); do("return tool to shelf"))

### claude-haiku-c | gm047
either(is(prior_late_returns; 0); with(late_fee; amount; 0); late_fee)
up to n tries(remind(member; "tool overdue"; "every three days"); 3)
then(up to n tries(remind(member; "tool overdue"; "every three days"); 3); do("pause borrowing privileges"))

### claude-haiku-c | gm048
keep(tools; any of(is(sketchy; "yes"); more than(complaint_count; 2)))
tell(shop_lead; #1)

### claude-haiku-c | gm049
ahead of(do("pull program expenses from bookkeeping ledger"); quarterly_grant_deadline; "10 days")
rounded to(grant_budget_total; 0)

### claude-haiku-c | gm050
do both and wait(do("program director reviews narrative"); do("finance lead verifies numbers"))
held when(not(both(is(ed_signoff_narrative; "yes"); is(ed_signoff_numbers; "yes"))); do("submit packet"); "waiting for executive director sign-off on both")

### claude-haiku-c | gm051
every("February 1"; message(returning_gardeners; "renew by March 1"; "email"))
held when(less than(workday_hours_last_year; 6); do("renew plot"); "held for board review")

### claude-haiku-c | gm052
#1 in order of(waitlist; sign_up_date)
#2 keep(#1; is(senior_needs_raised_bed; "yes"))
put together(#2; #1)

### claude-haiku-c | gm053
when(is(alert; "severe storm watch"); message(certified_volunteers; "who can do 4-hour shifts?"; "text"))
until(is(roster_complete; "yes"); ask(volunteers; "build tentative roster from replies"))

### claude-haiku-c | gm054
pair up(drivers; is(spotter_available; "yes"))

### claude-haiku-c | gm055
keep(donations; less than(days_since_gift; 8))
first n of(in order of(#1; amount); 10)
keep(#1; is(first_time_donor; "yes"))
put together(#2; #3)
hand to(board_members; #4)
every("Friday"; #5)

### claude-haiku-c | gm056
minus(this_year_giving; last_year_giving)
either(more than(#1; 0); "thank for growing support"; "thank for loyal support")

### claude-haiku-c | gm057
keep(lab_results; is(abnormal; "yes"))
in order of(#1; urgency)
hand to(ordering_doctor; #2)
held when(is(urgent; "no"); do("hold routine normal lab for afternoon patient call"); "afternoon call")

### claude-haiku-c | gm058
wait for(doctor_review; 0.08)
when(not(is(reviewed; "yes")); hand to(on_call_physician; urgent_result))

### claude-haiku-c | gm059
up to n tries(call_patient; patient; 3)
either(is(answered; "yes"); "done"; message(patient; "follow-up instructions"; "certified letter"))

### claude-haiku-c | gm060
put together(chart_entries; corrected_report)
tell(ordering_doctor; "what changed in the amendment")

### claude-haiku-c | gm061
#1 days after(visit_date; 2)
each(#1; message(patient; "pain level vs session baseline and stretches done?"; "text"))

### claude-haiku-c | gm062
keep(patients; any of(is(symptom; "sharp swelling"); more than(pain_change; 3)))
ahead of(tell(me; #1); next_appointment; "1 day")

