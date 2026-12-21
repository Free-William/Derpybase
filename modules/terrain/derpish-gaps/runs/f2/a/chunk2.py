ROWS = [
("gm032", '''#1 = either(is(cancel time; "before noon"); hand to(standby room aide; student); message(parent; "pick up child early if wanted"; "text"))'''),
("gm033", '''#1 = is(safety training; "current")
#2 = either(more than(loan hours; 48); is(advisor sign-off; "yes"); "no sign-off needed")
both(#1; #2)'''),
("gm034", '''missing: log the calibration reading at checkout and at return
#2 = minus(return reading; checkout reading)
#3 = rounded to(#2; 1)'''),
("gm035", '''#1 = either(is(studio photo; "taken"); studio photo; family photo)
#2 = unsure as(cannot judge; blurry or awkwardly cropped photo)
message(photo editor; #2; "text")'''),
("gm036", '''#1 = both(is(name spelling; "confirmed by student"); is(graduating list; "verified by front office"))
either(#1; do(lock senior page spread); "hold")'''),
("gm037", '''#2 = by(do(lunch menu checked against nurse's official allergy list); "7:30 AM")
#3 = keep(students; is(allergy; "on nurse's list"))
each(#3; do(labeled alternative tray))'''),
("gm038", '''held when(is(bread brand; "substitute"); serving bread; "kitchen lead to check ingredient label")'''),
("gm039", '''every("Wednesday and Saturday morning"; then(do(weigh crates in pounds); in order of(crates; "expiring within 2 days first, then perishables, then shelf-stable")))'''),
("gm040", '''either(more than(truck delay minutes; 30); message(morning volunteers; "push setup back"; "text"); "no change")'''),
("gm041", '''#1 = times(last month turnout; 1.15)
held when(is(check-in; "open"); #1; "tentative")'''),
("gm042", '''#1 = minus(received; left over)
missing: keep the board treasurer's poundage tally separate from the rough dock count'''),
("gm043", '''#1 = both(is(vet; "cleared"); is(trainer behavior check; "passed"))
either(#1; do(open adoption listing); "wait")
#3 = first n of(approved waitlist applicants; 3)
each(#3; message(applicant; "dog available for adoption"; "email"))'''),
("gm044", '''#1 = wait for(applicant reply; 1)
#2 = up to n tries(message(applicant; "reminder to reply"; "text"); 1)
#3 = either(is(reply; "received"); "schedule meet-and-greet"; next after(waitlist; first applicant))'''),
("gm045", '''either(is(earlier profile; "exists"); do(reopen earlier dog profile with foster notes); "start new profile")'''),
("gm046", '''#1 = lasting(tool loan; 7)
#2 = less than(tools borrowed; 6)
#3 = held when(is(cord and blade; "checked"); return power tool to shelf; "on inspection bench first")'''),
("gm047", '''#1 = either(is(late returns; 1); undo(1 dollar daily fee); "charge fee")
every("3 days"; up to n tries(message(member; "friendly reminder"; "text"); 3))
held when(is(reminders sent; 3); borrowing; "paused")'''),
("gm048", '''#1 = keep(tools; is(complaints; "frequent"))
#2 = put together(sketchy tool list; #1)
missing: prefer safety over full shelves'''),
("gm049", '''ahead of(do(pull expenses tagged to program from bookkeeping ledger); grant deadline; 10)
#2 = rounded to(grant budget total; 0)'''),
("gm050", '''#1 = do both and wait(do(program director reviews narrative); do(finance lead verifies numbers))
either(is(executive director sign-off on both; "yes"); do(submit packet); "hold")'''),
("gm051", '''every("February 1"; message(returning gardeners; "renew plots by March 1"; "email"))
held when(less than(volunteer hours last year; 6); renewal; "board review")'''),
("gm052", '''#1 = keep(plots; is(claimed; "no"))
#2 = in order of(waitlist; "seniors needing raised accessible beds first, then sign-up order")'''),
("gm053", '''when("severe storm watch issued"; message(certified chainsaw and generator volunteers; "available for 4-hour shifts?"; "text"))
#2 = keep(replies; is(shift; "yes"))
missing: build a tentative roster as replies come in'''),
("gm054", '''#1 = pair up(drivers; "has a spotter")
missing: shift lead may override a pairing when road conditions change'''),
("gm055", '''every("Friday"; #5)
#1 = first n of(in order of(new donations from past week; amount); 10)
#2 = keep(new donors; is(donor; "first time"))
hand to(board members; thank-you cards for put together(#1; #2))'''),
("gm056", '''#1 = minus(giving this year; giving last year)
either(more than(#1; 0); "loyal supporter thanks"; "standard thanks")'''),
("gm057", '''#1 = in order of(lab results; "urgent abnormal first")
each(#1; message(ordering doctor; result; "text"))
held when(is(result; "routine normal"); lab result; "afternoon patient calls")'''),
("gm058", '''#1 = either(both(is(ordering doctor; "off shift"); not(by(is(urgent result; "reviewed"); "2 hours"))); message(on-call physician; urgent result; "text"); "wait")'''),
("gm059", '''lasting(up to n tries(message(patient; "follow-up instructions"; "phone"); 3); 2)
either(is(patient; "answered"); "done"; message(patient; "certified letter; delivery unconfirmed"; "mail"))'''),
("gm060", '''#1 = put together(original result; amendment)
message(ordering doctor; what changed; "text")'''),
("gm061", '''#1 = days after(visit date; 2)
#2 = message(patient; "pain level compared to session baseline and whether stretches are done"; "text")'''),
("gm062", '''#1 = either(any of(is(swelling; "sharp"); more than(pain jump; 3)); message(physician; "flag before next appointment"; "text"); "continue plan")'''),
("gm063", '''#1 = either(is(physician approval to pause; "yes"); "keep reminders"; "pause")
#2 = days after(missed check-in; 1)'''),
("gm064", '''#1 = both(is(insurance coverage; "clear"); is(shelf stock; "clear"))
ahead of(#1; "refill bundle due"; 5)
either(#1; do(queue fill); "hold")'''),
("gm065", '''held when(is(prescriber; "not yet confirmed"); discharge list; "provisional until confirmed")
hand to(tech; "call prescriber to confirm")'''),
("gm066", '''every("month"; #5)
#1 = keep(patients; more than(months since last cleaning; 6))
#2 = keep(#1; is(contact preference; "text"))
#3 = not in(#1; #2)
in order of(#1; "insurance resets in December first")
each(#2; message(patient; "cleaning reminder"; "text"))
each(#3; message(patient; "cleaning reminder"; "postcard"))'''),
("gm067", '''#1 = first n of(keep(waitlist; both(is(flexible; "yes"); is(lives nearby; "yes"))); 5)
until(is(same-day slot; "taken"); each(#1; message(patient; "same-day hygiene slot is open"; "text")))'''),
("gm068", '''every("morning visit"; #6)
#1 = is(pillbox; "matches care sheet")
#2 = rounded to(weight in pounds; 1)
#3 = keep(evening doses; is(dose; "missed"))
missing: record blood pressure and weight
missing: flag missed evening doses'''),
("gm069", '''#1 = more than(minus(weight today; weight earlier this week); 3)
either(#1; both(message(family caregiver; "weight jump"; "phone"); message(visiting nurse; "weight jump"; "phone")); "no action")'''),
("gm070", '''#1 = days after(last donation; 56)
held when(is(deferral; "low iron"); invite donor to next neighborhood drive; "wait until nurse clears")'''),
("gm071", '''either(is(drive; "cancelled for snow"); each(confirmed appointments; undo(appointment)); "keep drive")
message(donors; "drive cancelled; first pick at rescheduled date"; "text")'''),
("gm072", '''every("8 AM and 4 PM"; do(log vaccine fridge temperature in Celsius from digital probe))
either(any of(less than(temperature; 2); more than(temperature; 8)); message(clinic manager; "temperature out of range"; "text"); "ok")'''),
("gm073", '''held when(not(is(health department advice; "given")); vaccine batch; "quarantined as uncertain")'''),
("gm074", '''every("Tuesday night"; message(group chat; "who can make Sunday's game?"; "text"))
#2 = at least(count(confirmations by Thursday noon); 4)
either(#2; do(lock in session); do(board game night))'''),
("gm075", '''#1 = share out(gold coins; players)
missing: put leftover copper into the party fund'''),
("gm076", '''#1 = group(magic items; holder)
#2 = either(is(character sheets; "agree"); character sheets; GM notebook)
unsure as(cannot judge; unappraised items)'''),
("gm077", '''#1 = as it was at(hit points and spell slots; end of previous night)
each(players; #1)'''),
("gm078", '''ahead of(do(close registration); Round 1; "15 minutes")
#2 = each(four tables; lasting(do(run table); "45 minutes"))
then(#2; do(post Round 2 pairings))
missing: hold Round 2 pairings until every table turns in its signed score slip'''),
("gm079", '''#1 = in order of(players; "total wins, then point margin")
#2 = first n of(#1; 8)
missing: break a tie for 8th using head-to-head results'''),
("gm080", '''#1 = either(is(report; "before next round starts"); put together(original score; corrected score); "no change")
do(recalculate standings)'''),
("gm081", '''#1 = times(minus(220; season average); 0.9)
#2 = rounded down to(#1; 0)
#3 = minus(average this week; average last week)'''),
("gm082", '''#1 = either(less than(games; 9); first of(scores); average of(scores))
held when(less than(games; 9); scores; "tentative until league president checks")'''),
("gm083", '''every("Monday"; #6)
#1 = keep(raiders; is(signup time; "by Sunday midnight"))
#2 = in order of(#1; "benched last week first")
#3 = in order of(#2; "healers before damage dealers")'''),
("gm084", '''ahead of(#3; raid start; "30 minutes")
#2 = up to n tries(message(player; "confirm raid"; "text"); 2)
#3 = either(is(player; "confirmed"); "ok"; hand to(standby player from guild list; "raid spot"))'''),
("gm085", '''every("Wednesday"; #5)
#1 = keep(teen referees; both(not(is(team; "sibling's team")); not(is(game level; "above certification"))))
each(Saturday matches; hand to(#1; "center referee and two assistant referees"))'''),
("gm086", '''each(put together(both coaches; three refs); message(recipient; "field rained out Saturday morning"; "text"))
missing: mark those matches as needing makeup dates instead of forfeits'''),
("gm087", '''#1 = first n of(in order of(players; "points"); 4)
#2 = keep(players; is(record; "undefeated"))
hand to(put together(#1; #2); "booster pack")
missing: round store-credit conversions to the nearest 50 cents'''),
("gm088", '''#1 = pair up(players; "casual with casual where possible")
either(is(drop report; "before next round pairs"); undo(drop); "keep drop")'''),
("gm089", '''#1 = in order of(answer sheets; "order received")
#2 = either(is(team; "joker round"); times(score; 2); score)
do(read out top 3 teams)'''),
("gm090", '''held when(is(answer; "close enough to debate"); point; "check reference card")
missing: answer sheet beats Wikipedia when a table argues'''),
("gm091", '''each(students; do(check out one uniform and one school instrument))
missing: have a parent co-sign the care agreement
held when(not(is(sizing; "verified")); marching shoes; "until sizing verified")'''),
("gm092", '''either(is(horn; "dented after Friday game"); then(hand to(repair shop; dented horn); hand to(student; "loaner from backup rack")); "no action")'''),
("gm093", '''group(uniform dry-cleaning batches; garment tag)
every("Thursday"; message(section leaders; "collect missing plumes"; "text"))'''),
("gm094", '''#1 = not in(August checkout sheet; returned gear)
#2 = keep(returned gear; is(condition; "worn out"))
#3 = put together(#1; #2)
then(#3; do(release senior clearance forms))'''),
("gm095", '''ahead of(ask(couple; "processional song choices and outdoor amplification"); wedding; "6 weeks")
either(is(couple reply; "received within 10 days"); "done"; every("week"; message(couple; "follow-up on song choices"; "text")))'''),
("gm096", '''#1 = do both and wait(do(transcribe custom pop song); do(check venue shade and power setup))
then(#1; do(lock gig sheet))'''),
("gm097", '''#1 = as it was at(setlist; before the change)
#2 = either(is(new sheet music; "ready"); aisle song; "Pachelbel classic arrangement")'''),
("gm098", '''group(rehearsal attendance; voice part)
#2 = keep(singers; more than(rehearsals missed; 3))
ahead of(do(catch-up sessions with section leaders); concert; "2 weeks")'''),
("gm099", '''held when(is(singer; "might travel on concert weekend"); singer; "tentative")
#2 = count(keep(tenors; is(travel; "yes")))'''),
("gm100", '''held when(not(is(deposit; "50 percent within 48 hours")); studio booking; "tentative")
either(is(deposit; "received"); "keep booking"; then(undo(studio booking); message(next artist who asked for that weekend; "room available"; "email")))'''),
("gm101", '''missing: bill studio time rounded up to the nearest half-hour
each(tweak requests; do(save numbered mix version))'''),
("gm102", '''every("Sunday evening"; message(parents; "lesson times for the week"; "text"))
either(is(cancellation; "at least 24 hours ahead"); lasting(makeup credit; 60); "charge regular lesson")'''),
("gm103", '''either(is(child; "sick"); "skip 24-hour rule"; "apply 24-hour rule")
#2 = minus(practice minutes this week; practice minutes last week)
missing: pick recital pieces from the comparison'''),
("gm104", '''by(do(load in); "5 PM")
in order of(bands; "headliner to opener")
either(both(is(sound engineer; "thumbs up"); is(door manager; "thumbs up")); do(open front doors); "wait")'''),
("gm105", '''by(do(settle band payouts); "midnight")
#2 = either(is(walk-up; "yes"); cash drawer tally; "none")
rounded to(band split; 0)'''),
("gm106", '''every("Monday morning"; #5)
#1 = count by(DJ play logs from past 7 days; album)
#2 = first n of(in order of(#1; "play count"); 30)
minus(#2 this week; #2 last week)'''),
("gm107", '''#1 = keep(tracks; not(both(is(track; "explicit"); is(play time; "daytime"))))
either(is(booth binder entry; "missing"); streaming log; booth binder)'''),
("gm108", '''every("morning at 6:30 AM"; either(more than(rain gauge reading last 24 hours; 0.5); "skip watering"; do(water raised beds for 20 minutes)))'''),
("gm109", '''either(is(temperature; "super hot"); then(do(evening misting for lettuce seedlings); remind(me; "pull shade cloth over seedlings"; "before lunch")); "no change")'''),
("gm110", '''#1 = days after(average last frost date; -42)
held when(not(is(ten-day forecast; "safe")); planting-out date; "tentative")'''),
("gm111", '''missing: log weekly harvest weights in ounces
#2 = minus(this summer tomato yield; last year tomato yield)
in order of(varieties; "yield")'''),
("gm112", '''every("first of the month"; #4)
#2 = share out(electric, gas, and internet bills in cents; roommates)
each(roommates; message(roommate; amount owed to Alex; "text"))
missing: round up to the nearest cent'''),
("gm113", '''every("Sunday"; hand to(next roommate at home; kitchen deep-cleaning))
#2 = keep(roommates; is(at home that weekend; "yes"))
next after(#2; last cleaner)'''),
("gm114", '''until(is(utility share; "paid"); every("2 days"; message(roommate; "gentle nudge about utility share"; "text")))
undo(duplicate grocery receipt)'''),
("gm115", '''every("Thursday night"; then(do(check what's left in fridge); do(plan five weeknight dinners)))
ahead of(message(partner; grocery list; "text"); "Friday store run"; 1)'''),
("gm116", '''#1 = keep(snack list; is(peanut-free; "yes"))
held when(not(is(both agree; "yes")); specialty ingredients; "weekend meal only")'''),
("gm117", '''at least(count(bids); 3)
#2 = in order of(bids; "total cost after checking demolition and haul-away")
held when(not(is(references; "called back")); hire; "wait for references")'''),
("gm118", '''#1 = do both and wait(plumber rough-in inspection; electrician permit sign-off)
then(#1; do(let drywall crew close the walls))'''),
("gm119", '''every("April and October"; each(gutter cleaning; furnace filter swap; smoke detector battery check))
missing: split the visits between me and my brother
missing: so Dad does not climb any ladders'''),
("gm120", '''#1 = wait for(handyman confirmation; 3)
then(#1; up to n tries(message(handyman; "confirm appointment"; "text"); 1))
either(is(handyman; "confirmed"); "ok"; next after(backup list; handyman))
ahead of(message(Dad; "someone coming to the door"; "text"); handyman appointment; 1)'''),
("gm121", '''ahead of(do(confirm cat sitter's keys and feeding schedule); flight; 7)
hand to(spouse; "pause mail and check passports")
ahead of(message(us; "charge travel gear"; "text"); flight; 2)'''),
("gm122", '''then(do(update airport shuttle pickup); held when(not(is(itinerary; "confirmed")); sitter return date; "tentative"))'''),
("gm123", '''either(any of(more than(miles since last oil change; 5000); more than(days since last oil change; 182)); message(me; "book an oil change"; "text"); "wait")
missing: use the car's odometer reading, not the trip-tracking app estimate'''),
("gm124", '''#1 = minus(mpg this month; average of(winter mpg average; summer mpg average))
#2 = less than(divided by(mpg this month; average of(winter mpg average; summer mpg average)); 0.9)
either(#2; message(me; "check tire pressure and air filters before road trip"; "text"); "no action")'''),
]
