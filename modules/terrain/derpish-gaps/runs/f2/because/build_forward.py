import csv, sys

R = {}
R["gm001"] = """group(wholesale cafe orders; delivery route)
message(lead baker; group(wholesale cafe orders; delivery route); text)
every("morning at 5 AM"; #2)
missing: cut off wholesale cafe orders at 5 AM
missing: round sourdough loaves up to full trays of 12"""
R["gm002"] = """is(oven schedule; locked)
is(head baker; approved)
both(not(#1); #2)
put together(today's orders; late cafe order)
missing: bump the order to tomorrow's first truck when the oven is locked or the head baker does not approve
when("a regular cafe calls in late after 5 AM"; either(#3; #4; bump to tomorrow's first truck))"""
R["gm003"] = """put together(yesterday's bake counts; today's bake counts)
look up(usual orders; cafe)
times(#2; 1.4)
more than(today's order; #3)
keep(today's orders; #4)
because(#5; cafes sometimes mistype a zero)"""
R["gm004"] = """undo(cancel the late add-on)
as it was at(sheet; time the sheet was printed)
message(driver; quick correction; text)
then(#1; #3)
when("a late add-on is canceled after the sheet is printed"; #4)
because(#5; nothing gets misloaded)"""
R["gm005"] = """keep(lawn and garden items; more than(days between(last sale; today); 60))
in order of(#1; sales speed)
first n of(#2; 15)
times(price; 0.75)
with(#3; price; #4)
every("end of each month"; #5)
missing: round the marked-down price down to the nearest 99 cents"""
R["gm006"] = """keep(stock; not(is(supplier; local nursery)))
missing: trust the handwritten receiving binder over the register when stock counts disagree"""
R["gm007"] = """held when(not(is(floor supervisor; signed off)); print clearance shelf tags; waiting for floor supervisor sign-off)
because(#1; special customer holds were discounted by mistake before)"""
R["gm008"] = """is(customer; approved estimate)
do both and wait(order parts; reserve lift bay)
both(is(parts; arrived); is(mechanic; free))
held when(not(#3); move car to active board; waiting for parts and a free mechanic)
then(#2; #4)
when(#1; #5)"""
R["gm009"] = """when("parts supplier does not confirm shipping within two hours"; message(backup jobber; order for the part; text))
when("nobody has the part today"; message(customer; part is an overnight stay; call before 3 PM))"""
R["gm010"] = """held when(not(is(warranty company; authorization number received)); mark extended-warranty job; waiting for authorization number)
up to n tries(check with warranty company; each morning; 3)
when("the tries run out"; hand to shop manager)"""
R["gm011"] = """every("Tuesday afternoon"; each(special-order slips; then(check main distributor; ask indie press catalog if out of stock)))
keep(special-order customers; is(book arrives within two weeks; no))
message(customers whose books will not arrive; email; email)"""
R["gm012"] = """held when(not(is(book; picked up)); hold prepaid order in back cabinet under Maya's name; waiting for pickup)
when("a book is not picked up after 30 days"; remind(customer; "pick up your book"; twice a week apart))
then(#2; put back on floor)"""
R["gm013"] = """every("Friday at 4 PM"; total of(crew hours rounded to the nearest quarter-hour))
add up(mulch and sod receipts from truck envelopes)
do(draft invoices for commercial properties first)
missing: round each crew's hours to the nearest quarter-hour"""
R["gm014"] = """held when(is(property manager; disputed a visit last week); invoice; waiting for owner check of before-and-after photos)
because(#1; the relationship with the property manager must not sour)"""
R["gm015"] = """share where(each cafe; is(whole-bean pounds this month; less than three-month average))
keep(cafes; more than(drop; 0))
first n of(in order of(#2; drop size); 5)
ask(sales rep; check in with top 5 accounts)"""
R["gm016"] = """keep(cafe orders; not(is(cafe; closed for winter break)))
either(is(order; unusually small); held when(true; cancel order; possible switch to another roaster), confirmed cancellation)"""
R["gm017"] = """ahead of(message(pet owner; confirm appointment and rabies shot is current; text); appointment; two days)
when("no reply within 24 hours"; tell(pet owner; call once))
held when(no reply; open slot to waitlist; waiting for owner call)"""
R["gm018"] = """keep(dogs; is(dog; big and nervous))
with(each big nervous dog; assigned to; Carla)
missing: never double-book Carla's afternoon
because(#2; rushing them stresses out the whole salon)"""
R["gm019"] = """do(design checks bleed margins)
wait for(client; sign-off on proof; days)
then(#2; do(send to press queue))"""
R["gm020"] = """when("client asks for edits after approving proof"; put together(numbered revisions; previous proof))
missing: recalculate the delivery promise from current press availability instead of the old deadline"""
R["gm021"] = """keep(students; is(permission slip, medical form, and $15 bus fee all turned in; yes))
held when(not(#1); mark student cleared for wetlands trip; waiting for all three items)"""
R["gm022"] = """ahead of(do(send reminder home to families missing any piece); trip; three days)
keep(families; not(is(student; on fee-waiver list)))
missing: skip the payment reminder for students on the fee-waiver list"""
R["gm023"] = """is(allergy paperwork; pending)
held when(#1; keep student on tentative bus roster; allergy paperwork pending)
because(#2; so we do not leave a kid out by mistake)"""
R["gm024"] = """on the morning of the trip: do(match attendance office absence sheet against clipboard)
then(#1; hand to bus driver; final headcount)"""
R["gm025"] = """keep(students; at least(unexcused days missed in past four weeks; 3))
in order of(#2; absences most first)
first n of(#3; 10)
hand to(counselors; family outreach)
every("Friday afternoon"; #4)"""
R["gm026"] = """each(student; more than(absences this month; absences last month))
missing: do not count excused clinic visits even if a teacher forgot to update the homeroom sheet
because(#2; so kids who improved can be praised)"""
R["gm027"] = """held when(not(is(parent; reached on first call)); mailed letter home; waiting for two more calls at different times of day)
up to n tries(call parent; at different times of day; 2)"""
R["gm028"] = """keep(books; more than(days overdue; 14))
each(#2; slip for kids to check backpacks; homeroom teacher)
wait for(one week; days)
then(#4; message(parents; email; email))
every("Monday morning"; #5)"""
R["gm029"] = """undo(lost-book charge)
when("the book turns up later in the semester"; #1)"""
R["gm030"] = """keep(books; is(condition; beat up or truly ruined))
missing: separate beat-up books from truly ruined books for summer inventory decision"""
R["gm031"] = """keep(struggling math students; is(volunteers free on same afternoon; yes))
in order of(#2; 8th graders preparing for placement exams first)
pair up(#3; same afternoon)"""
R["gm032"] = """when("tutor cancels before noon"; hand to(standby room aide; student))
when("tutor cancels after noon"; message(parent; cancellation; text right away))"""
R["gm033"] = """held when(not(is(grad student; safety training current)); borrow calibrated balance or pH meter; safety training expired)
held when(is(loan; longer than 48 hours); borrow; waiting for advisor sign-off)"""
R["gm034"] = """each(loan; log calibration reading; at checkout and at return)
rounded to(weight checks; 1 decimal place)
missing: round weight checks to the nearest tenth of a milligram (rounding to places is not in milligrams)
because(#2; so we can spot instrument drift)"""
R["gm035"] = """first of(senior portraits from studio feed; family photos if studio did not photograph)
keep(portraits; is(photo; blurry or awkwardly cropped))
message(photo editor; flagged shots; text)"""
R["gm036"] = """held when(not(is(student spelling confirmed and front office confirmed on graduating list)); lock senior page spread; waiting for student and front office)"""
R["gm037"] = """by(each morning 7:30 AM; do(match lunch menu against nurse's official allergy list))
each(affected student; with(tray; label; alternative))
missing: not the parent portal notes"""
R["gm038"] = """when("supplier swaps in substitute bread brand at delivery"; held when(not(is(kitchen lead; cleared ingredient label)); serve bread; waiting for kitchen lead check))
because(#2; so nobody has a reaction)"""
R["gm039"] = """every("Wednesday and Saturday morning"; weigh rescue crates in pounds)
in order of(crates; perishables before shelf-stable)
keep(crates; is(expiring within two days; yes))
missing: put expiring items at the front of the line"""
R["gm040"] = """when("cold-truck driver is more than 30 minutes late"; message(morning volunteers; push setup back; text))
because(#2; so people are not standing around in the cold)"""
R["gm041"] = """plus(last month's turnout; times(last month's turnout; 0.15))
held when(check-in not closed; household boxes estimate; tentative until 10 AM check-in closes)"""
R["gm042"] = """minus(received; left over)
missing: keep the board treasurer's poundage tally separate from the rough dock count"""
R["gm043"] = """when("foster dog is cleared medically and passes behavior check"; do(open adoption listing); message(top 3 approved waitlist applicants; adoption available; text))"""
R["gm044"] = """wait for(applicant; reply; 24 hours)
when("no answer after one reminder text"; hand to(next person on list; meet-and-greet))
missing: give the first applicant a reminder text before moving on"""
R["gm045"] = """when("adoption falls through during two-week trial"; as it was at(dog's earlier profile; time of foster notes))
missing: reopen the earlier profile with its foster notes intact"""
R["gm046"] = """keep(tools; at most(5; borrowed; 7 days))
when("power tool comes back"; do(inspection bench check of cord and blade))
held when(not(#2); return tool to shelf; waiting for shop volunteer inspection)"""
R["gm047"] = """when("tool is returned late"; with(late fee; $1 a day; waived the first time))
up to n tries(message(borrower; friendly reminder; text); every 3 days; 3)
when("three reminders are sent"; pause(borrowing privileges))
missing: pause borrowing privileges after three reminders (no word for pausing privileges)"""
R["gm048"] = """keep(tools; is(sketchy or frequent complaints; yes))
because(#1; keeping neighbors safe matters more than keeping shelves full)"""
R["gm049"] = """ahead of(pull expenses tagged to program from bookkeeping ledger; grant deadline; 10 days)
rounded to(grant budget totals; 0 places)
missing: use the bookkeeping ledger rather than staff spreadsheets"""
R["gm050"] = """do both and wait(program director reviews narrative; finance lead verifies numbers)
held when(not(is(executive director; signed off on both)); submit packet; waiting for executive director sign-off)"""
R["gm051"] = """every("February 1"; message(returning gardeners; renew plots by March 1; email))
held when(is(gardener logged 6 volunteer hours last year; no); renew plot; waiting for board review)"""
R["gm052"] = """keep(unclaimed plots; after March 1)
in order of(waitlist; sign-up order)
missing: priority to seniors who need raised accessible beds"""
R["gm053"] = """when("severe storm watch is issued"; message(certified chainsaw and generator volunteers; who is available for 4-hour shifts; text))
missing: build a tentative roster as replies come in"""
R["gm054"] = """always(pair every driver with a spotter)
missing: never send a solo volunteer to a flooded street
missing: let the shift lead override a pairing if road conditions change"""
R["gm055"] = """keep(donations; from past week)
first n of(in order of(donations; gift size); 10)
each(donor; assign handwritten thank-you card from board members)
keep(first-time donors; is(gift generous; yes))"""
R["gm056"] = """is(this year's giving; more than(last year's giving))
either(#1; draft thank-you note for loyal supporter; draft thank-you note for donor)
because(#2; so board members thank loyal supporters appropriately)"""
R["gm057"] = """in order of(lab results; urgent abnormal values first)
then(#1; route to ordering doctor first)
held when(is(result; routine normal); hold lab for afternoon patient calls; routine normal)"""
R["gm058"] = """when("ordering doctor is off shift and has not reviewed an urgent result within two hours"; message(on-call physician; escalate urgent result; text))
because(#1; so nothing waits overnight)"""
R["gm059"] = """up to n tries(call patient with follow-up instructions; over two days; 3)
when("patient still does not answer"; message(patient; follow-up instructions; certified letter))
missing: note that delivery is unconfirmed"""
R["gm060"] = """when("lab issues corrected report"; keep original result visible in chart alongside amendment)
then(#1; message(doctor; what changed; alert immediately))"""
R["gm061"] = """every("two days after each knee-rehab visit"; message(patient; ask pain level vs session baseline and stretches; text))"""
R["gm062"] = """when("patient reports sharp swelling or pain jumps by more than 3 points"; message(me; flag before next appointment))
because(#1; so I can adjust their plan instead of letting them push through)"""
R["gm063"] = """held when(not(is(I approve pause); pause regular check-in reminders); nudge again the next evening; waiting for my approval)"""
R["gm064"] = """ahead of(check insurance coverage and shelf stock at same time; monthly refill bundle; 5 days)
do both and wait(check insurance coverage; check shelf stock)
held when(not(both(is(insurance; covered); is(shelf stock; available))); queue the fill; waiting for both to clear)"""
R["gm065"] = """when("e-prescription conflicts with hospital discharge list"; treat newer discharge summary as provisional)
missing: until my tech calls the prescriber to confirm"""
R["gm066"] = """every("month"; keep(patients; more than(months since last cleaning; 6)))
either(is(patient prefers text); message(patient; text), message(patient; postcard; mail))
missing: start with patients whose insurance resets in December"""
R["gm067"] = """when("same-day hygiene slot opens"; first n of(in order of(flexible waitlist patients nearby; nearby); 5))
each(#2; offer slot; one by one)
missing: stop once someone takes it"""
R["gm068"] = """each(morning visit; check pillbox against printed care sheet)
rounded to(blood pressure and weight in pounds; 1 decimal place)
keep(evening doses; is(missed; yes))
missing: flag missed evening doses"""
R["gm069"] = """when("client's weight jumps by more than 3 pounds in two days compared to earlier this week"; message(family caregiver and visiting nurse; call right away))
because(#1; so we catch fluid buildup early)"""
R["gm070"] = """ahead of(message(whole-blood donor; invite to book at neighborhood drive; text); last donation; 8 weeks)
held when(is(donor; deferred for low iron); invite; waiting for nurse clearance)"""
R["gm071"] = """when("drive is canceled because of snow"; undo(every confirmed appointment))
message(donors; cancellation; text right away)
missing: offer donors first pick at the rescheduled date"""
R["gm072"] = """every("8 AM and 4 PM"; log fridge temperature in Celsius from digital probe)
when("temperature drifts outside 2 to 8 degrees"; message(clinic manager; alert immediately; text))"""
R["gm073"] = """when("out-of-range reading"; held when(not(is(state health department; batch usable)); quarantine vaccines; waiting for state advice))
because(#2; rather than throwing them out prematurely)"""
R["gm074"] = """every("Tuesday night"; message(group chat; who can make Sunday's game; text))
when("at least 4 of 5 players confirm by Thursday noon"; lock in session)
either(is(4 of 5 confirmed by Thursday noon; yes); lock in session; fall back to board game night)"""
R["gm075"] = """divided by(gold coins; number of party members)
rounded down to(share; 0 places)
missing: putting leftover copper into the party fund
because(#2; so nobody argues over pennies)"""
R["gm076"] = """look up(magic item; holder)
missing: use GM notebook as tiebreaker when character sheets disagree
held when(not(is(item; appraised by wizard)); mark item as rough guess; waiting for wizard identification)"""
R["gm077"] = """when("bad combat ruling is retconned at start of next session"; as it was at(everyone's hit points and spell slots; end of previous night))
undo(combat ruling)"""
R["gm078"] = """ahead of(close registration; Round 1; 15 minutes)
do both and wait(run four tables; 45 minutes)
held when(not(is(every table turned in signed score slip); yes); post Round 2 pairings; waiting for all score slips)"""
R["gm079"] = """in order of(players; total wins, then point margin)
first n of(#1; 8)
missing: head-to-head results as fallback tiebreak for 8th place
do(advance top 8 to knockout bracket)"""
R["gm080"] = """when("player reports scoring mistake before next round starts"; do(head judge fixes slip and recalculates standings))
missing: keep a record of the original score
because(#1; so the original score is still on record)"""
R["gm081"] = """each(bowler; times(difference between 220 and season average; 0.9))
rounded down to(handicap; 0 places)
each(bowler; minus(season average now; season average last week))
every("Thursday night"; #3)"""
R["gm082"] = """keep(new subs; fewer than nine games)
with(each new sub; provisional average; first night average)
held when(not(is(league president checked scores); yes); mark scores tentative; waiting for league president)"""
R["gm083"] = """every("Monday"; invite(raiders who signed up by Sunday midnight))
in order of(raiders; sat on bench last week first)
missing: fill missing healer spots before extra damage dealers"""
R["gm084"] = """when("someone has not confirmed 30 minutes before raid start"; ahead of(message(person; confirm; ping twice five minutes apart); raid start; 30 minutes))
when("still not confirmed"; hand to(standby player from guild list))"""
R["gm085"] = """every("Wednesday"; assign(center referee and two assistant referees; to every Saturday match))
keep(teen refs; not(is(team; sibling's team)))
missing: no teen ref may be assigned to a game above certification level"""
R["gm086"] = """when("field is rained out on Saturday morning"; message(both coaches and all three refs; at once; text))
missing: mark matches as needing makeup dates rather than forfeits"""
R["gm087"] = """when("three swiss rounds are finished"; award booster packs to top 4 finishers and undefeated players)
missing: round store-credit conversions to the nearest 50 cents"""
R["gm088"] = """pair up(casual players; gently in first round)
missing: let players undo a mistaken drop if they tell me before next round pairs
because(#1; keeps casual players paired gently)"""
R["gm089"] = """between each round: in order of(answer sheets; tally)
times(team's chosen joker round score; 2)
first n of(teams; 3)
do(read out top 3 teams)"""
R["gm090"] = """held when(is(answer close enough to debate); hold point; provisional while I check my reference card)
because(#1; my answer sheet beats Wikipedia if a table argues)"""
R["gm091"] = """each(student; check out uniform and school-owned instrument)
missing: have a parent co-sign the care agreement
held when(not(is(student sizing verified); yes); issue marching shoes; waiting for sizing check)"""
R["gm092"] = """when("horn comes back dented after Friday game"; do(log for repair shop first))
when("horn is logged"; hand to(student; loaner from backup rack))
because(#2; so student does not miss Monday rehearsal)"""
R["gm093"] = """do(track uniform dry-cleaning batches by garment tag)
every("Thursday"; remind(section leaders; collect missing plumes))
because(#1; in case kids swap jackets)"""
R["gm094"] = """at the end of the season: compare(returned gear; August checkout sheet)
keep(gear; is(worn out or missing; yes))
held when(#2; release senior clearance forms; flagged gear not resolved)"""
R["gm095"] = """ahead of(ask couple for processional song choices; wedding; 6 weeks)
ahead of(confirm outdoor amplification; wedding; 6 weeks)
when("no reply in ten days"; every("week"; message(couple; follow up once; text)))"""
R["gm096"] = """do both and wait(arranger transcribes custom pop song; cellist checks venue's shade and power setup)
held when(not(#1); lock gig sheet; waiting for both to be done)"""
R["gm097"] = """when("couple changes aisle song in final week"; put together(previous setlist version))
either(is(new sheet music ready; no); Pachelbel classic arrangement; new sheet music)
because(#2; in case they change their mind back at rehearsal)"""
R["gm098"] = """every("week"; count(rehearsal attendance by voice part))
ahead of(check who missed more than three rehearsals; concert; 2 weeks)
missing: run catch-up sessions with section leaders"""
R["gm099"] = """keep(singers; is(might travel on concert weekend; yes))
held when(true; mark singers tentative; waiting to see if tenor section is thin)
because(#2; so I know whether to recruit a ringer)"""
R["gm100"] = """held when(not(is(50% deposit paid within 48 hours; yes)); studio booking; waiting for deposit)
when("deposit window missed"; do both and wait(release room; notify next artist who asked for that weekend))"""
R["gm101"] = """rounded up to(studio time; half-hour)
missing: round studio time up to the nearest half-hour (rounding up is only to places)
each(band tweak request; numbered mix version)
because(#3; so we can go back to an earlier vocal balance)"""
R["gm102"] = """every("Sunday evening"; message(parents; reminder of week's lesson times; text))
when("family cancels at least 24 hours ahead"; with(family; makeup credit; valid for 60 days))
either(is(cancellation 24 hours ahead; no); charge regular lesson; grant makeup credit)"""
R["gm103"] = """missing: skip the strict 24-hour rule when a child wakes up sick
each(student; compare practice minutes this week against last week)
because(#2; before picking recital pieces)"""
R["gm104"] = """do(schedule load-in at 5 PM)
in order of(acts; headliner down to opener)
held when(not(both(is(sound engineer; thumbs-up); is(door manager; thumbs-up))); open front doors; waiting for both thumbs-up)"""
R["gm105"] = """at midnight: settle band payouts using ticket scanner count
either(is(walk-up; yes); use cash drawer tally; ticket scanner count)
rounded to(each band's split; 0 places)"""
R["gm106"] = """every("Monday morning"; count(DJ play logs from past seven days))
first n of(in order of(albums; play count); 30)
do(submit top 30 albums to college chart)
each(album; minus(this week's rank; last week's rank))"""
R["gm107"] = """keep(tracks; not(is(track marked explicit during daytime; yes)))
either(is(DJ forgot to log set; yes); streaming log; booth binder)"""
R["gm108"] = """every("6:30 AM"; held when(is(backyard rain gauge over half an inch in last 24 hours; yes); water raised beds; rain gauge over half an inch; trust rain gauge over weather app))
missing: water raised beds for 20 minutes"""
R["gm109"] = """when("heat wave"; do(add evening misting for lettuce seedlings))
message(me; pull shade cloth over seedlings; text before lunch)"""
R["gm110"] = """minus(average last frost date; 6 weeks)
held when(not(is(ten-day forecast looks safe); yes); planting-out date; tentative until forecast is safe)
missing: count back six weeks to start tomato seeds indoors"""
R["gm111"] = """every("week"; log harvest weights in ounces)
minus(this summer's tomato yield; last year's tomato yield)
because(#2; so I know which varieties are worth planting again)"""
R["gm112"] = """every("first of every month"; divided by(electric, gas, and internet bills; 4 roommates))
rounded up to(each share; cent)
message(everyone; what they owe Alex; text)"""
R["gm113"] = """every("Sunday"; each(whoever is home that weekend; kitchen deep-cleaning))
either(is(roommate out of town; yes); skip them this week; do deep-cleaning)
missing: put skipped roommate first in line next Sunday"""
R["gm114"] = """when("roommate has not paid utility share after five days"; every("two days"; message(roommate; gentle nudge; text)))
missing: let someone undo a doubly logged grocery receipt without changing totals
undo(double-logged grocery receipt)"""
R["gm115"] = """every("Thursday night"; keep(fridge contents; is(needs to be used up; yes)))
missing: plan five quick weeknight dinners around what needs to be used up
message(partner; grocery list; text before Friday's store run)"""
R["gm116"] = """keep(default school lunch list; is(peanut-free; yes))
held when(not(both(is(partner; agrees); is(meal; weekend meal))); add expensive specialty ingredients; waiting for both to agree)"""
R["gm117"] = """at least(bids for kitchen cabinets; 3)
in order of(bids; total cost)
missing: check whether demolition and haul-away are included
held when(true; hire anyone; waiting for references to call back)"""
R["gm118"] = """do both and wait(plumber's rough-in inspection; electrician's permit sign-off)
held when(not(#1); drywall crew closes walls; waiting for both inspections)
because(#2; tearing it back open would cost a fortune)"""
R["gm119"] = """every("April and October"; schedule(gutter cleaning; furnace filter swaps; smoke detector battery checks))
missing: split visits between me and my brother
because(#2; so Dad does not climb any ladders)"""
R["gm120"] = """when("handyman does not confirm within three days"; up to n tries(confirm handyman; once; 1))
when("still no confirmation"; hand to(neighborhood backup guy))
ahead of(message(Dad; expect someone at the door; text); appointment; 1 evening)"""
R["gm121"] = """ahead of(confirm cat sitter's keys and feeding schedule; flight; 1 week)
missing: spouse pauses the mail and checks passports
ahead of(remind to charge travel gear; flight; 2 nights)"""
R["gm122"] = """when("flight time shifts"; do(update airport shuttle pickup))
held when(not(is(airline sent confirmed itinerary); yes); sitter's return date; tentative until itinerary)"""
R["gm123"] = """every("5,000 miles or every six months, whichever comes first"; remind(me; book oil change; odometer reading))
missing: use odometer reading rather than trip-tracking app estimate"""
R["gm124"] = """every("week"; divided by(miles; gallons))
more than(drop vs winter and summer averages; 10%)
when("drop of more than 10%"; remind(me; check tire pressure or air filters before road trip; text))"""

ids = [f"gm{i:03d}" for i in range(1,125)]
missing_ids = [i for i in ids if i not in R]
if missing_ids:
    print("MISSING", missing_ids); sys.exit(1)
import os
out = "/tmp/db/modules/terrain/derpish-gaps/runs/f2/because/forward.csv"
os.makedirs(os.path.dirname(out), exist_ok=True)
with open(out, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["model","node","reply"])
    for i in ids:
        w.writerow(["claude-haiku-because", i, R[i]])
print("done", len(ids), "rows")
