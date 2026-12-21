### claude-haiku-c | gm063
held when(not(is(owner_approved_pause; "yes")); do("pause check-in reminders"); "needs owner approval")
days after(missed_check_in; 1)

### claude-haiku-c | gm064
#1 both(is(insurance_coverage; "clear"); is(shelf_stock; "yes"))
either(#1; do("queue refill fill"); "held")
ahead of(#2; refill_due; "5 days")

### claude-haiku-c | gm065
newest of(prescription_records; date)
held when(not(is(prescriber_confirmed; "yes")); do("use hospital discharge summary"); "provisional until tech calls prescriber")

### claude-haiku-c | gm066
#1 keep(patients; more than(months_since_cleaning; 6))
#2 in order of(#1; insurance_reset_month)
each(keep(#2; is(prefers_text; "yes")); message(patient; "recall reminder"; "text"))
each(keep(#2; not(is(prefers_text; "yes"))); message(patient; "recall postcard"; "mail"))
every("month"; #4)

### claude-haiku-c | gm067
first n of(keep(waitlist; both(is(flexible; "yes"); is(lives_nearby; "yes"))); 5)
try each(#1; offer_same_day_slot; is(accepted; "yes"))

### claude-haiku-c | gm068
every("morning visit"; do("check pillbox against printed care sheet"))
rounded to(weight_lb; 1)
keep(doses; is(status; "missed evening"))
tell(nurse; #2)

### claude-haiku-c | gm069
when(more than(weight_change_2_days; 3); message(family_caregiver; "weight jump alert"; "phone"))
when(more than(weight_change_2_days; 3); message(visiting_nurse; "weight jump alert"; "phone"))

### claude-haiku-c | gm070
days after(last_successful_donation; 56)
either(is(deferred_low_iron; "yes"); "wait until nurse clears donor"; message(donor; "book at next neighborhood drive"; "text"))

### claude-haiku-c | gm071
each(confirmed_appointments; undo(appointment))
each(donors; message(donor; "drive cancelled, first pick at rescheduled date"; "text"))

### claude-haiku-c | gm072
every("8 AM and 4 PM"; do("log fridge temperature in Celsius from digital probe"))
when(not(is within(fridge_temp_c; 5; 3)); tell(clinic_manager; "vaccine fridge out of range"))

### claude-haiku-c | gm073
held when(is(temp_out_of_range; "yes"); do("quarantine vaccines"); "uncertain until state health department advises")

### claude-haiku-c | gm074
every("Tuesday night"; message(group_chat; "who can make Sunday's game?"; "group chat"))
either(at least(count(confirmed_players); 4); do("lock in Sunday session"); do("fall back to board game night"))

### claude-haiku-c | gm075
share out(gold_coins; party_members)
with(party_fund; copper; leftover_copper)

### claude-haiku-c | gm076
either(is(character_sheets_agree; "yes"); character_sheet_holder; gm_notebook_holder)
either(is(appraised; "yes"); item_holder; unsure as("guess"; item_holder))

### claude-haiku-c | gm077
each(players; as it was at(player_state; "end of previous night"))

### claude-haiku-c | gm078
ahead of(do("close registration"); round_1_start; "15 minutes")
held when(not(is(all_score_slips_signed; "yes")); do("post Round 2 pairings"); "waiting for every table's signed score slip")

### claude-haiku-c | gm079
first n of(in order of(players; total_wins); 8)
either(is(tie_for_8th; "yes"); head_to_head_results; #1)

### claude-haiku-c | gm080
hand to(head_judge; fix_score_slip)
undo(original_score_slip)
do("recalculate standings")

### claude-haiku-c | gm081
each(bowlers; rounded down to(times(minus(220; season_average); 0.9); 0))
each(bowlers; minus(season_average; last_week_average))
every("Thursday night"; #1)

### claude-haiku-c | gm082
either(less than(games_played; 9); with(bowler; average; first_night_average); season_average)
held when(less than(games_played; 9); do("post scores"); "tentative until league president checks")

### claude-haiku-c | gm083
keep(signups; is before(signup_time; "Sunday midnight"))
keep(#1; is(sat_last_week; "yes"))
put together(#2; #1)
each(#3; message(raider; "raid invite"; "message"))

### claude-haiku-c | gm084
up to n tries(message(player; "confirm raid"; "text"); player; 2)
either(is(player_confirmed; "yes"); "raid starts"; hand to(first of(guild_list); "raid slot"))

### claude-haiku-c | gm085
every("Wednesday"; each(saturday_matches; with(match; center_referee; first of(keep(referees; not(is(sibling_on_team; "yes")))))))

### claude-haiku-c | gm086
each(rained_out_matches; with(match; status; "needs makeup date"))
each(rained_out_matches; message(coaches_and_refs; "rained out, not forfeited"; "text"))

### claude-haiku-c | gm087
when(is(swiss_rounds_done; 3); first n of(in order of(players; standing); 4))
keep(players; is(losses; 0))

### claude-haiku-c | gm088
pair up(keep(players; is(casual; "yes")); is(skill_close; "yes"))
when(is(told_before_next_pairing; "yes"); undo(mistaken_drop))

### claude-haiku-c | gm089
each(teams; either(is(joker_round_chosen; "yes"); times(team_score; 2); team_score))
first n of(in order of(teams; score); 3)
every("between rounds"; tell(room; #2))

### claude-haiku-c | gm090
held when(is(close_enough; "yes"); do("award point"); "provisional while I check my reference card")
either(is(table_argues; "yes"); "answer sheet"; "reference card")

### claude-haiku-c | gm091
each(students; do("check out one uniform and one school-owned instrument"))
held when(not(is(parent_cosigned; "yes")); do("issue instrument"); "waiting for parent co-sign")
held when(not(is(sizing_verified; "yes")); do("issue marching shoes"); "sizing not verified")

### claude-haiku-c | gm092
when(is(horn_dented; "yes"); then(do("log horn for repair shop"); hand to(student; "loaner from backup rack")))

### claude-haiku-c | gm093
with(uniform_batch; key; garment_tag)
every("Thursday"; remind(section_leaders; "collect missing plumes"; "Thursday"))

### claude-haiku-c | gm094
not in(returned_gear; august_checkout_sheet)
held when(more than(count(#1); 0); do("release senior clearance forms"); "gear flagged as worn or missing")

### claude-haiku-c | gm095
ahead of(message(couple; "processional song choices and outdoor amplification"; "text"); wedding; "6 weeks")
wait for(couple_reply; 10)
then(remind(couple; "reply"; "once a week"); held when(is(couple_reply; "no"); "follow up"))

### claude-haiku-c | gm096
then(do both and wait(do("arranger transcribes custom pop song"); do("cellist checks venue shade and power")); do("lock gig sheet"))

### claude-haiku-c | gm097
undo(setlist)
either(is(new_sheet_ready; "yes"); new_sheet; "classic Pachelbel arrangement")

### claude-haiku-c | gm098
count by(rehearsal_attendance; voice_part)
keep(singers; more than(missed_rehearsals; 3))
ahead of(hand to(section_leaders; #2); concert; "2 weeks")

### claude-haiku-c | gm099
keep(tenors; is(may_travel; "yes"))
each(#1; with(singer; status; "tentative"))
count(#1)

### claude-haiku-c | gm100
wait for(deposit_50_percent; 2)
either(is(deposit_received; "yes"); "keep booking"; then(do("release the room"); message(next_artist; "weekend available"; "email")))

### claude-haiku-c | gm101
(no steps)

### claude-haiku-c | gm102
every("Sunday evening"; message(parents; "this week's lesson times"; "text"))
either(at least(hours_notice; 24); lasting(with(family; makeup_credit; "yes"); 60); do("charge regular lesson"))

### claude-haiku-c | gm103
either(is(child_sick; "yes"); "skip 24-hour rule"; "apply 24-hour rule")
each(students; minus(this_week_practice_minutes; last_week_practice_minutes))

### claude-haiku-c | gm104
do("load in at 5 PM")
in order of(bands; set_order)
held when(not(both(is(sound_engineer_ok; "yes"); is(door_manager_ok; "yes"))); do("open front doors"); "waiting for sound engineer and door manager")

### claude-haiku-c | gm105
either(is(scanner_count_available; "yes"); scanner_count; cash_drawer_tally)
rounded to(each(bands; split); 0)

### claude-haiku-c | gm106
keep(play_logs; less than(days_ago; 7))
count by(#1; album)
first n of(in order of(#2; plays); 30)
minus(this_week_plays; last_week_plays)

### claude-haiku-c | gm107
keep(tracks; not(both(is(explicit; "yes"); is(time_of_day; "daytime"))))
either(is(booth_binder_logged; "yes"); booth_binder; streaming_log)

### claude-haiku-c | gm108
every("6:30 AM"; either(more than(rain_last_24h_inches; 0.5); "skip watering"; do("water raised beds for 20 minutes")))

### claude-haiku-c | gm109
when(is(heat_wave; "yes"); do("evening misting for lettuce seedlings"))
when(is(heat_wave; "yes"); ahead of(tell(me; "pull shade cloth over seedlings"); lunch; "1 hour"))

### claude-haiku-c | gm110
ahead of(do("start tomato seeds indoors"); average_last_frost_date; "42 days")
with(planting_out_date; status; "tentative until ten-day forecast looks safe")

### claude-haiku-c | gm111
minus(this_summer_yield; last_summer_yield)
keep(varieties; more than(yield_change; 0))

### claude-haiku-c | gm112
every("first of each month"; #4)
total of(monthly_bills)
share out(read cents(#1); roommates)
each(roommates; message(roommate; "amount owed to Alex"; "text"))

### claude-haiku-c | gm113
keep(roommates; is(home_this_weekend; "yes"))
in order of(#1; last_cleaned)
every("Sunday"; hand to(first of(#2); kitchen_deep_clean))

### claude-haiku-c | gm114
when(more than(days_unpaid; 5); every("2 days"; message(roommate; "utility share reminder"; "text")))
undo(duplicate_grocery_receipt)

### claude-haiku-c | gm115
every("Thursday night"; do("check fridge contents first"))
ahead of(message(partner; grocery_list; "text"); store_run; "1 day")

### claude-haiku-c | gm116
keep(default_snack_list; is(peanut_free; "yes"))
held when(not(both(is(partner_agrees; "yes"); is(weekend_meal; "yes"))); do("add specialty ingredient"); "needs both to agree and a weekend meal")

### claude-haiku-c | gm117
held when(not(at least(count(bids); 3)); do("hire contractor"); "need three written bids")
in order of(bids; total_cost)
held when(not(is(references_called_back; "yes")); do("hire contractor"); "waiting for references")

### claude-haiku-c | gm118
held when(not(both(is(plumber_rough_in; "passed"); is(electrician_permit; "signed off"))); do("let drywall crew close walls"); "waiting for plumber inspection and electrician sign-off")

### claude-haiku-c | gm119
every("April and October"; each(house_tasks; with(task; assignee; "me or brother, alternating")))

### claude-haiku-c | gm120
wait for(handyman_confirmation; 3)
up to n tries(request_confirmation; handyman; 2)
either(is(handyman_confirmed; "yes"); "keep handyman"; hand to(backup_handyman; job))
ahead of(message(dad; "handyman arrives tomorrow"; "text"); handyman_visit; "1 day")

### claude-haiku-c | gm121
ahead of(do("confirm cat sitter keys and feeding schedule"); flight; "7 days")
ahead of(hand to(spouse; "pause mail and check passports"); flight; "7 days")
ahead of(remind(us; "charge travel gear"; "2 nights before"); flight; "2 days")

### claude-haiku-c | gm122
then(do("update airport shuttle pickup"); held when(not(is(confirmed_itinerary; "yes")); do("hold sitter return date"); "tentative until airline sends confirmed itinerary"))

### claude-haiku-c | gm123
when(at least(miles_since_oil_change; 5000); remind(me; "book oil change"; "now"))
when(at least(days_since_oil_change; 182); remind(me; "book oil change"; "now"))

### claude-haiku-c | gm124
divided by(mpg_this_month; winter_average)
divided by(mpg_this_month; summer_average)
when(less than(#1; 0.9); tell(me; "check tire pressure or air filters before road trip"))
when(less than(#2; 0.9); tell(me; "check tire pressure or air filters before road trip"))

### claude-haiku-because | gm001
group(wholesale cafe orders; delivery route)
message(lead baker; group(wholesale cafe orders; delivery route); text)
every("morning at 5 AM"; #2)

### claude-haiku-because | gm002
is(oven schedule; locked)
is(head baker; approved)
both(not(#1); #2)
put together(today's orders; late cafe order)
when("a regular cafe calls in late after 5 AM"; either(#3; #4; bump to tomorrow's first truck))

### claude-haiku-because | gm003
put together(yesterday's bake counts; today's bake counts)
look up(usual orders; cafe)
times(#2; 1.4)
more than(today's order; #3)
keep(today's orders; #4)
because(#5; cafes sometimes mistype a zero)

### claude-haiku-because | gm004
undo(cancel the late add-on)
as it was at(sheet; time the sheet was printed)
message(driver; quick correction; text)
then(#1; #3)
when("a late add-on is canceled after the sheet is printed"; #4)
because(#5; nothing gets misloaded)

### claude-haiku-because | gm005
keep(lawn and garden items; more than(days between(last sale; today); 60))
in order of(#1; sales speed)
first n of(#2; 15)
times(price; 0.75)
with(#3; price; #4)
every("end of each month"; #5)

### claude-haiku-because | gm006
keep(stock; not(is(supplier; local nursery)))

### claude-haiku-because | gm007
held when(not(is(floor supervisor; signed off)); print clearance shelf tags; waiting for floor supervisor sign-off)
because(#1; special customer holds were discounted by mistake before)

### claude-haiku-because | gm008
is(customer; approved estimate)
do both and wait(order parts; reserve lift bay)
both(is(parts; arrived); is(mechanic; free))
held when(not(#3); move car to active board; waiting for parts and a free mechanic)
then(#2; #4)
when(#1; #5)

### claude-haiku-because | gm009
when("parts supplier does not confirm shipping within two hours"; message(backup jobber; order for the part; text))
when("nobody has the part today"; message(customer; part is an overnight stay; call before 3 PM))

### claude-haiku-because | gm010
held when(not(is(warranty company; authorization number received)); mark extended-warranty job; waiting for authorization number)
up to n tries(check with warranty company; each morning; 3)
when("the tries run out"; hand to shop manager)

### claude-haiku-because | gm011
every("Tuesday afternoon"; each(special-order slips; then(check main distributor; ask indie press catalog if out of stock)))
keep(special-order customers; is(book arrives within two weeks; no))
message(customers whose books will not arrive; email; email)

### claude-haiku-because | gm012
held when(not(is(book; picked up)); hold prepaid order in back cabinet under Maya's name; waiting for pickup)
when("a book is not picked up after 30 days"; remind(customer; "pick up your book"; twice a week apart))
then(#2; put back on floor)

### claude-haiku-because | gm013
every("Friday at 4 PM"; total of(crew hours rounded to the nearest quarter-hour))
add up(mulch and sod receipts from truck envelopes)
do(draft invoices for commercial properties first)

### claude-haiku-because | gm014
held when(is(property manager; disputed a visit last week); invoice; waiting for owner check of before-and-after photos)
because(#1; the relationship with the property manager must not sour)

### claude-haiku-because | gm015
share where(each cafe; is(whole-bean pounds this month; less than three-month average))
keep(cafes; more than(drop; 0))
first n of(in order of(#2; drop size); 5)
ask(sales rep; check in with top 5 accounts)

### claude-haiku-because | gm016
keep(cafe orders; not(is(cafe; closed for winter break)))
either(is(order; unusually small); held when(true; cancel order; possible switch to another roaster), confirmed cancellation)

### claude-haiku-because | gm017
ahead of(message(pet owner; confirm appointment and rabies shot is current; text); appointment; two days)
when("no reply within 24 hours"; tell(pet owner; call once))
held when(no reply; open slot to waitlist; waiting for owner call)

### claude-haiku-because | gm018
keep(dogs; is(dog; big and nervous))
with(each big nervous dog; assigned to; Carla)
because(#2; rushing them stresses out the whole salon)

### claude-haiku-because | gm019
do(design checks bleed margins)
wait for(client; sign-off on proof; days)
then(#2; do(send to press queue))

### claude-haiku-because | gm020
when("client asks for edits after approving proof"; put together(numbered revisions; previous proof))

### claude-haiku-because | gm021
keep(students; is(permission slip, medical form, and $15 bus fee all turned in; yes))
held when(not(#1); mark student cleared for wetlands trip; waiting for all three items)

### claude-haiku-because | gm022
ahead of(do(send reminder home to families missing any piece); trip; three days)
keep(families; not(is(student; on fee-waiver list)))

### claude-haiku-because | gm023
is(allergy paperwork; pending)
held when(#1; keep student on tentative bus roster; allergy paperwork pending)
because(#2; so we do not leave a kid out by mistake)

### claude-haiku-because | gm024
then(#1; hand to bus driver; final headcount)

### claude-haiku-because | gm025
keep(students; at least(unexcused days missed in past four weeks; 3))
in order of(#2; absences most first)
first n of(#3; 10)
hand to(counselors; family outreach)
every("Friday afternoon"; #4)

### claude-haiku-because | gm026
each(student; more than(absences this month; absences last month))
because(#2; so kids who improved can be praised)

### claude-haiku-because | gm027
held when(not(is(parent; reached on first call)); mailed letter home; waiting for two more calls at different times of day)
up to n tries(call parent; at different times of day; 2)

### claude-haiku-because | gm028
keep(books; more than(days overdue; 14))
each(#2; slip for kids to check backpacks; homeroom teacher)
wait for(one week; days)
then(#4; message(parents; email; email))
every("Monday morning"; #5)

### claude-haiku-because | gm029
undo(lost-book charge)
when("the book turns up later in the semester"; #1)

### claude-haiku-because | gm030
keep(books; is(condition; beat up or truly ruined))

### claude-haiku-because | gm031
keep(struggling math students; is(volunteers free on same afternoon; yes))
in order of(#2; 8th graders preparing for placement exams first)
pair up(#3; same afternoon)

### claude-haiku-because | gm032
when("tutor cancels before noon"; hand to(standby room aide; student))
when("tutor cancels after noon"; message(parent; cancellation; text right away))

### claude-haiku-because | gm033
held when(not(is(grad student; safety training current)); borrow calibrated balance or pH meter; safety training expired)
held when(is(loan; longer than 48 hours); borrow; waiting for advisor sign-off)

### claude-haiku-because | gm034
each(loan; log calibration reading; at checkout and at return)
rounded to(weight checks; 1 decimal place)
because(#2; so we can spot instrument drift)

### claude-haiku-because | gm035
first of(senior portraits from studio feed; family photos if studio did not photograph)
keep(portraits; is(photo; blurry or awkwardly cropped))
message(photo editor; flagged shots; text)

### claude-haiku-because | gm036
held when(not(is(student spelling confirmed and front office confirmed on graduating list)); lock senior page spread; waiting for student and front office)

### claude-haiku-because | gm037
by(each morning 7:30 AM; do(match lunch menu against nurse's official allergy list))
each(affected student; with(tray; label; alternative))

### claude-haiku-because | gm038
when("supplier swaps in substitute bread brand at delivery"; held when(not(is(kitchen lead; cleared ingredient label)); serve bread; waiting for kitchen lead check))
because(#2; so nobody has a reaction)

### claude-haiku-because | gm039
every("Wednesday and Saturday morning"; weigh rescue crates in pounds)
in order of(crates; perishables before shelf-stable)
keep(crates; is(expiring within two days; yes))

### claude-haiku-because | gm040
when("cold-truck driver is more than 30 minutes late"; message(morning volunteers; push setup back; text))
because(#2; so people are not standing around in the cold)

### claude-haiku-because | gm041
plus(last month's turnout; times(last month's turnout; 0.15))
held when(check-in not closed; household boxes estimate; tentative until 10 AM check-in closes)

### claude-haiku-because | gm042
minus(received; left over)

### claude-haiku-because | gm043
when("foster dog is cleared medically and passes behavior check"; do(open adoption listing); message(top 3 approved waitlist applicants; adoption available; text))

### claude-haiku-because | gm044
wait for(applicant; reply; 24 hours)
when("no answer after one reminder text"; hand to(next person on list; meet-and-greet))

### claude-haiku-because | gm045
when("adoption falls through during two-week trial"; as it was at(dog's earlier profile; time of foster notes))

### claude-haiku-because | gm046
keep(tools; at most(5; borrowed; 7 days))
when("power tool comes back"; do(inspection bench check of cord and blade))
held when(not(#2); return tool to shelf; waiting for shop volunteer inspection)

### claude-haiku-because | gm047
when("tool is returned late"; with(late fee; $1 a day; waived the first time))
up to n tries(message(borrower; friendly reminder; text); every 3 days; 3)
when("three reminders are sent"; pause(borrowing privileges))

### claude-haiku-because | gm048
keep(tools; is(sketchy or frequent complaints; yes))
because(#1; keeping neighbors safe matters more than keeping shelves full)

### claude-haiku-because | gm049
ahead of(pull expenses tagged to program from bookkeeping ledger; grant deadline; 10 days)
rounded to(grant budget totals; 0 places)

### claude-haiku-because | gm050
do both and wait(program director reviews narrative; finance lead verifies numbers)
held when(not(is(executive director; signed off on both)); submit packet; waiting for executive director sign-off)

### claude-haiku-because | gm051
every("February 1"; message(returning gardeners; renew plots by March 1; email))
held when(is(gardener logged 6 volunteer hours last year; no); renew plot; waiting for board review)

### claude-haiku-because | gm052
keep(unclaimed plots; after March 1)
in order of(waitlist; sign-up order)

### claude-haiku-because | gm053
when("severe storm watch is issued"; message(certified chainsaw and generator volunteers; who is available for 4-hour shifts; text))

### claude-haiku-because | gm054
always(pair every driver with a spotter)

### claude-haiku-because | gm055
keep(donations; from past week)
first n of(in order of(donations; gift size); 10)
each(donor; assign handwritten thank-you card from board members)
keep(first-time donors; is(gift generous; yes))

### claude-haiku-because | gm056
is(this year's giving; more than(last year's giving))
either(#1; draft thank-you note for loyal supporter; draft thank-you note for donor)
because(#2; so board members thank loyal supporters appropriately)

### claude-haiku-because | gm057
in order of(lab results; urgent abnormal values first)
then(#1; route to ordering doctor first)
held when(is(result; routine normal); hold lab for afternoon patient calls; routine normal)

### claude-haiku-because | gm058
when("ordering doctor is off shift and has not reviewed an urgent result within two hours"; message(on-call physician; escalate urgent result; text))
because(#1; so nothing waits overnight)

### claude-haiku-because | gm059
up to n tries(call patient with follow-up instructions; over two days; 3)
when("patient still does not answer"; message(patient; follow-up instructions; certified letter))

### claude-haiku-because | gm060
when("lab issues corrected report"; keep original result visible in chart alongside amendment)
then(#1; message(doctor; what changed; alert immediately))

### claude-haiku-because | gm061
every("two days after each knee-rehab visit"; message(patient; ask pain level vs session baseline and stretches; text))

### claude-haiku-because | gm062
when("patient reports sharp swelling or pain jumps by more than 3 points"; message(me; flag before next appointment))
because(#1; so I can adjust their plan instead of letting them push through)

### claude-haiku-because | gm063
held when(not(is(I approve pause); pause regular check-in reminders); nudge again the next evening; waiting for my approval)

### claude-haiku-because | gm064
ahead of(check insurance coverage and shelf stock at same time; monthly refill bundle; 5 days)
do both and wait(check insurance coverage; check shelf stock)
held when(not(both(is(insurance; covered); is(shelf stock; available))); queue the fill; waiting for both to clear)

### claude-haiku-because | gm065
when("e-prescription conflicts with hospital discharge list"; treat newer discharge summary as provisional)

### claude-haiku-because | gm066
every("month"; keep(patients; more than(months since last cleaning; 6)))
either(is(patient prefers text); message(patient; text), message(patient; postcard; mail))

### claude-haiku-because | gm067
when("same-day hygiene slot opens"; first n of(in order of(flexible waitlist patients nearby; nearby); 5))
each(#2; offer slot; one by one)

### claude-haiku-because | gm068
each(morning visit; check pillbox against printed care sheet)
rounded to(blood pressure and weight in pounds; 1 decimal place)
keep(evening doses; is(missed; yes))

### claude-haiku-because | gm069
when("client's weight jumps by more than 3 pounds in two days compared to earlier this week"; message(family caregiver and visiting nurse; call right away))
because(#1; so we catch fluid buildup early)

### claude-haiku-because | gm070
ahead of(message(whole-blood donor; invite to book at neighborhood drive; text); last donation; 8 weeks)
held when(is(donor; deferred for low iron); invite; waiting for nurse clearance)

### claude-haiku-because | gm071
when("drive is canceled because of snow"; undo(every confirmed appointment))
message(donors; cancellation; text right away)

### claude-haiku-because | gm072
every("8 AM and 4 PM"; log fridge temperature in Celsius from digital probe)
when("temperature drifts outside 2 to 8 degrees"; message(clinic manager; alert immediately; text))

### claude-haiku-because | gm073
when("out-of-range reading"; held when(not(is(state health department; batch usable)); quarantine vaccines; waiting for state advice))
because(#2; rather than throwing them out prematurely)

### claude-haiku-because | gm074
every("Tuesday night"; message(group chat; who can make Sunday's game; text))
when("at least 4 of 5 players confirm by Thursday noon"; lock in session)
either(is(4 of 5 confirmed by Thursday noon; yes); lock in session; fall back to board game night)

### claude-haiku-because | gm075
divided by(gold coins; number of party members)
rounded down to(share; 0 places)
because(#2; so nobody argues over pennies)

### claude-haiku-because | gm076
look up(magic item; holder)
held when(not(is(item; appraised by wizard)); mark item as rough guess; waiting for wizard identification)

### claude-haiku-because | gm077
when("bad combat ruling is retconned at start of next session"; as it was at(everyone's hit points and spell slots; end of previous night))
undo(combat ruling)

### claude-haiku-because | gm078
ahead of(close registration; Round 1; 15 minutes)
do both and wait(run four tables; 45 minutes)
held when(not(is(every table turned in signed score slip); yes); post Round 2 pairings; waiting for all score slips)

### claude-haiku-because | gm079
in order of(players; total wins, then point margin)
first n of(#1; 8)
do(advance top 8 to knockout bracket)

### claude-haiku-because | gm080
when("player reports scoring mistake before next round starts"; do(head judge fixes slip and recalculates standings))
because(#1; so the original score is still on record)

### claude-haiku-because | gm081
each(bowler; times(difference between 220 and season average; 0.9))
rounded down to(handicap; 0 places)
each(bowler; minus(season average now; season average last week))
every("Thursday night"; #3)

### claude-haiku-because | gm082
keep(new subs; fewer than nine games)
with(each new sub; provisional average; first night average)
held when(not(is(league president checked scores); yes); mark scores tentative; waiting for league president)

### claude-haiku-because | gm083
every("Monday"; invite(raiders who signed up by Sunday midnight))
in order of(raiders; sat on bench last week first)

### claude-haiku-because | gm084
when("someone has not confirmed 30 minutes before raid start"; ahead of(message(person; confirm; ping twice five minutes apart); raid start; 30 minutes))
when("still not confirmed"; hand to(standby player from guild list))

### claude-haiku-because | gm085
every("Wednesday"; assign(center referee and two assistant referees; to every Saturday match))
keep(teen refs; not(is(team; sibling's team)))

### claude-haiku-because | gm086
when("field is rained out on Saturday morning"; message(both coaches and all three refs; at once; text))

### claude-haiku-because | gm087
when("three swiss rounds are finished"; award booster packs to top 4 finishers and undefeated players)

### claude-haiku-because | gm088
pair up(casual players; gently in first round)
because(#1; keeps casual players paired gently)

### claude-haiku-because | gm089
times(team's chosen joker round score; 2)
first n of(teams; 3)
do(read out top 3 teams)

### claude-haiku-because | gm090
held when(is(answer close enough to debate); hold point; provisional while I check my reference card)
because(#1; my answer sheet beats Wikipedia if a table argues)

### claude-haiku-because | gm091
each(student; check out uniform and school-owned instrument)
held when(not(is(student sizing verified); yes); issue marching shoes; waiting for sizing check)

### claude-haiku-because | gm092
when("horn comes back dented after Friday game"; do(log for repair shop first))
when("horn is logged"; hand to(student; loaner from backup rack))
because(#2; so student does not miss Monday rehearsal)

### claude-haiku-because | gm093
do(track uniform dry-cleaning batches by garment tag)
every("Thursday"; remind(section leaders; collect missing plumes))
because(#1; in case kids swap jackets)

### claude-haiku-because | gm094
keep(gear; is(worn out or missing; yes))
held when(#2; release senior clearance forms; flagged gear not resolved)

### claude-haiku-because | gm095
ahead of(ask couple for processional song choices; wedding; 6 weeks)
ahead of(confirm outdoor amplification; wedding; 6 weeks)
when("no reply in ten days"; every("week"; message(couple; follow up once; text)))

### claude-haiku-because | gm096
do both and wait(arranger transcribes custom pop song; cellist checks venue's shade and power setup)
held when(not(#1); lock gig sheet; waiting for both to be done)

### claude-haiku-because | gm097
when("couple changes aisle song in final week"; put together(previous setlist version))
either(is(new sheet music ready; no); Pachelbel classic arrangement; new sheet music)
because(#2; in case they change their mind back at rehearsal)

### claude-haiku-because | gm098
every("week"; count(rehearsal attendance by voice part))
ahead of(check who missed more than three rehearsals; concert; 2 weeks)

### claude-haiku-because | gm099
keep(singers; is(might travel on concert weekend; yes))
held when(true; mark singers tentative; waiting to see if tenor section is thin)
because(#2; so I know whether to recruit a ringer)

### claude-haiku-because | gm100
held when(not(is(50% deposit paid within 48 hours; yes)); studio booking; waiting for deposit)
when("deposit window missed"; do both and wait(release room; notify next artist who asked for that weekend))

### claude-haiku-because | gm101
rounded up to(studio time; half-hour)
each(band tweak request; numbered mix version)
because(#3; so we can go back to an earlier vocal balance)

### claude-haiku-because | gm102
every("Sunday evening"; message(parents; reminder of week's lesson times; text))
when("family cancels at least 24 hours ahead"; with(family; makeup credit; valid for 60 days))
either(is(cancellation 24 hours ahead; no); charge regular lesson; grant makeup credit)

### claude-haiku-because | gm103
each(student; compare practice minutes this week against last week)
because(#2; before picking recital pieces)

### claude-haiku-because | gm104
do(schedule load-in at 5 PM)
in order of(acts; headliner down to opener)
held when(not(both(is(sound engineer; thumbs-up); is(door manager; thumbs-up))); open front doors; waiting for both thumbs-up)

### claude-haiku-because | gm105
either(is(walk-up; yes); use cash drawer tally; ticket scanner count)
rounded to(each band's split; 0 places)

### claude-haiku-because | gm106
every("Monday morning"; count(DJ play logs from past seven days))
first n of(in order of(albums; play count); 30)
do(submit top 30 albums to college chart)
each(album; minus(this week's rank; last week's rank))

### claude-haiku-because | gm107
keep(tracks; not(is(track marked explicit during daytime; yes)))
either(is(DJ forgot to log set; yes); streaming log; booth binder)

### claude-haiku-because | gm108
every("6:30 AM"; held when(is(backyard rain gauge over half an inch in last 24 hours; yes); water raised beds; rain gauge over half an inch; trust rain gauge over weather app))

### claude-haiku-because | gm109
when("heat wave"; do(add evening misting for lettuce seedlings))
message(me; pull shade cloth over seedlings; text before lunch)

### claude-haiku-because | gm110
minus(average last frost date; 6 weeks)
held when(not(is(ten-day forecast looks safe); yes); planting-out date; tentative until forecast is safe)

### claude-haiku-because | gm111
every("week"; log harvest weights in ounces)
minus(this summer's tomato yield; last year's tomato yield)
because(#2; so I know which varieties are worth planting again)

### claude-haiku-because | gm112
every("first of every month"; divided by(electric, gas, and internet bills; 4 roommates))
rounded up to(each share; cent)
message(everyone; what they owe Alex; text)

### claude-haiku-because | gm113
every("Sunday"; each(whoever is home that weekend; kitchen deep-cleaning))
either(is(roommate out of town; yes); skip them this week; do deep-cleaning)

### claude-haiku-because | gm114
when("roommate has not paid utility share after five days"; every("two days"; message(roommate; gentle nudge; text)))
undo(double-logged grocery receipt)

### claude-haiku-because | gm115
every("Thursday night"; keep(fridge contents; is(needs to be used up; yes)))
message(partner; grocery list; text before Friday's store run)

### claude-haiku-because | gm116
keep(default school lunch list; is(peanut-free; yes))
held when(not(both(is(partner; agrees); is(meal; weekend meal))); add expensive specialty ingredients; waiting for both to agree)

### claude-haiku-because | gm117
at least(bids for kitchen cabinets; 3)
in order of(bids; total cost)
held when(true; hire anyone; waiting for references to call back)

### claude-haiku-because | gm118
do both and wait(plumber's rough-in inspection; electrician's permit sign-off)
held when(not(#1); drywall crew closes walls; waiting for both inspections)
because(#2; tearing it back open would cost a fortune)

### claude-haiku-because | gm119
every("April and October"; schedule(gutter cleaning; furnace filter swaps; smoke detector battery checks))
because(#2; so Dad does not climb any ladders)

### claude-haiku-because | gm120
when("handyman does not confirm within three days"; up to n tries(confirm handyman; once; 1))
when("still no confirmation"; hand to(neighborhood backup guy))
ahead of(message(Dad; expect someone at the door; text); appointment; 1 evening)

### claude-haiku-because | gm121
ahead of(confirm cat sitter's keys and feeding schedule; flight; 1 week)
ahead of(remind to charge travel gear; flight; 2 nights)

### claude-haiku-because | gm122
when("flight time shifts"; do(update airport shuttle pickup))
held when(not(is(airline sent confirmed itinerary); yes); sitter's return date; tentative until itinerary)

### claude-haiku-because | gm123
every("5,000 miles or every six months, whichever comes first"; remind(me; book oil change; odometer reading))

### claude-haiku-because | gm124
every("week"; divided by(miles; gallons))
more than(drop vs winter and summer averages; 10%)
when("drop of more than 10%"; remind(me; check tire pressure or air filters before road trip; text))

### control-haiku | gm001
do(cut off wholesale cafe orders at 5 AM; every morning)
do(group cafe orders by delivery route)
do(round sourdough loaves up to full trays of 12)
do(text the bake sheet to the lead baker)

### control-haiku | gm002
do(check whether the oven schedule is locked; for a regular cafe that calls in after 5 AM)
do(get head baker approval; only if the schedule is not locked)
do(add the late order; only if both checks pass)
do(otherwise move the order to tomorrow's first truck)

### control-haiku | gm003
do(keep yesterday's bake counts next to today's; for each product)
do(flag any order more than 40% above that account's usual; possible mistyped zero)

### control-haiku | gm004
do(keep the earlier sheet version; when a late add-on is cancelled after printing)
do(do not erase the cancelled add-on from records)
do(text the driver a quick correction; so the load is not misloaded)

### control-haiku | gm005
do(list lawn and garden items unsold for over 60 days; at month end)
do(pick the 15 slowest-moving of those)
do(mark each down 25%; round down to the nearest 99 cents)

### control-haiku | gm006
do(exclude items from the local nursery supplier; even if slow)
do(when stock counts disagree, use the handwritten receiving binder over the register system)

### control-haiku | gm007
do(hold clearance shelf tags; do not print them yet)
do(have floor supervisor review the list and sign off)
do(check the list for special customer holds before printing)

### control-haiku | gm008
do(get customer approval of the repair estimate)
do(order parts and reserve a lift bay; at the same time, after approval)
do(move car to active board; only after parts arrive and a mechanic is free)

### control-haiku | gm009
do(check whether the parts supplier confirmed shipping; within two hours)
do(if not confirmed, order from backup jobber)
do(if nobody has the part today, call customer before 3 PM)
do(warn customer it will be an overnight stay)

### control-haiku | gm010
do(mark extended-warranty job as provisional; until authorization number arrives)
do(check with warranty company each morning; for three days)
do(escalate to shop manager; if still no authorization after three days)

### control-haiku | gm011
do(gather customer special-order slips; every Tuesday afternoon)
do(check main distributor first for each book)
do(if out of stock, check indie press catalog)
do(email customers whose books will not arrive within two weeks)

### control-haiku | gm012
do(hold prepaid orders in back cabinet under Maya's name)
do(if not picked up after 30 days, remind customer twice, a few days apart each week)
do(put book back on floor; only after the reminders)

### control-haiku | gm013
do(every Friday at 4 PM, total each crew's hours rounded to nearest quarter-hour)
do(add mulch and sod receipts from truck envelopes)
do(draft invoices for commercial properties first)

### control-haiku | gm014
do(check whether the property manager disputed a visit last week)
do(hold that invoice out of the batch)
do(review before-and-after photos before releasing it)

### control-haiku | gm015
do(total each cafe's whole-bean pounds ordered this month)
do(compare each to that cafe's three-month average)
do(pick top 5 accounts with biggest drop)
do(ask sales rep to check in with those 5)

### control-haiku | gm016
do(skip seasonal drops for cafes that closed for winter break)
do(treat weirdly small orders as possible switch to another roaster; not a confirmed cancellation)

### control-haiku | gm017
do(two days before grooming, text pet owner to confirm appointment)
do(ask owner to verify dog's rabies shot is current)
do(if no reply in 24 hours, call once)
do(if still no answer, open slot to waitlist)

### control-haiku | gm018
do(assign big nervous dogs only to Carla)
do(never double-book Carla's afternoon)

### control-haiku | gm019
do(have design check bleed margins on rush flyer)
do(get client sign-off on proof)
do(send to press queue; only after sign-off)

### control-haiku | gm020
do(save previous proof as a numbered revision; when client asks for edits after approval)
do(check current press availability)
do(recalculate delivery promise from that; not the old deadline)

### control-haiku | gm021
do(track each student's permission slip, medical form, and $15 bus fee separately)
do(mark student cleared for wetlands trip; only when all three are turned in)

### control-haiku | gm022
do(three days before trip, find families missing any piece)
do(check counselor's fee-waiver list)
do(send reminder home; for missing items)
do(skip payment reminder; for students on fee-waiver list)

### control-haiku | gm023
do(check nurse's note that allergy paperwork is pending)
do(keep student on tentative bus roster; do not drop them)

### control-haiku | gm024
do(on trip morning, match attendance office absence sheet against own clipboard)
do(finalize headcount)
do(give final headcount to bus driver; before departure)

### control-haiku | gm025
do(every Friday afternoon, pull students with 3+ unexcused absences in past four weeks)
do(rank them by most absences first)
do(assign top 10 to counselors for family outreach)

### control-haiku | gm026
do(compare each student's absences this month against last month)
do(exclude excused clinic visits; even if teacher did not update homeroom sheet)
do(list students who improved; for praise)

### control-haiku | gm027
do(if counselor can't reach parent on first call, try twice more at different times of day)
do(if still unreached, mail a letter home)

### control-haiku | gm028
do(every Monday morning, list books over two weeks overdue by classroom)
do(give each homeroom teacher a gentle backpack-check slip for kids)
do(wait one week)
do(then email parents)

### control-haiku | gm029
do(when a lost book is paid for and later found, let owner reverse the charge cleanly)
do(only if the book turns up later in the semester)

### control-haiku | gm030
do(track books as beat-up versus truly ruined)
do(present the list at summer inventory; so owner decides mend or replace)

### control-haiku | gm031
do(list struggling math students)
do(match them with high school volunteer tutors free the same afternoon)
do(prioritize 8th graders preparing for placement exams first)

### control-haiku | gm032
do(if tutor cancels before noon, reassign student to standby room aide)
do(if tutor cancels after noon, text parent right away; in case they want early pickup)

### control-haiku | gm033
do(before grad student borrows calibrated balance or pH meter, check safety training is not expired)
do(require advisor sign-off for any loan longer than 48 hours)

### control-haiku | gm034
do(log calibration reading at checkout)
do(log calibration reading again at return)
do(round weight checks to nearest tenth of a milligram)
do(compare readings to spot instrument drift)

### control-haiku | gm035
do(collect senior portraits from studio feed first)
do(fall back to family-submitted photos; if studio did not photograph student)
do(flag blurry or awkwardly cropped shots for photo editor review)

### control-haiku | gm036
do(confirm with student the spelling of their name)
do(verify with front office that student is on graduating list)
do(lock senior page spread; only after both checks pass)

### control-haiku | gm037
do(by 7:30 AM, match day's lunch menu against nurse's official allergy list; not parent portal notes)
do(prepare labeled alternative trays for every affected student)

### control-haiku | gm038
do(if supplier swaps in substitute bread brand at delivery, pause serving it immediately)
do(have kitchen lead check ingredient label)
do(serve only after kitchen lead clears it)

### control-haiku | gm039
do(on Wednesday and Saturday mornings, weigh incoming grocery rescue crates in pounds)
do(sort perishables ahead of shelf-stable boxes)
do(put anything expiring within two days at front of line)

### control-haiku | gm040
do(if cold-truck driver is more than 30 minutes late)
do(text morning volunteers to push setup back)

### control-haiku | gm041
do(estimate household boxes as last month's turnout plus 15%)
do(mark that number tentative until check-in closes at 10 AM)

### control-haiku | gm042
do(after distribution, compare leftovers against what was received)
do(tell buyer which bulk items to trim next week)
do(keep board treasurer's poundage tally separate from rough dock count)

### control-haiku | gm043
do(when foster dog is medically cleared by vet and passes behavior check with trainer)
do(open the adoption listing)
do(notify top 3 approved applicants on waitlist)

### control-haiku | gm044
do(give first applicant 24 hours to reply and schedule meet-and-greet)
do(if no answer after one reminder text, move to next person on list)

### control-haiku | gm045
do(if adoption falls through during two-week trial home stay, reopen dog's earlier profile)
do(keep foster notes intact; do not start from scratch)

### control-haiku | gm046
do(let members borrow up to 5 tools for 7 days)
do(when power tool returns, put it on inspection bench first)
do(have shop volunteer check cord and blade)
do(return to shelf only after that check)

### control-haiku | gm047
do(if tool returned late, waive $1-a-day fee automatically the first time)
do(send friendly reminder every three days)
do(send up to three reminders in total)
do(pause borrowing privileges after the third reminder)

### control-haiku | gm048
do(flag tools that feel sketchy)
do(flag tools with frequent complaints; even if they pass a quick glance)
do(put neighbor safety ahead of keeping shelves full)

### control-haiku | gm049
do(ten days before each quarterly grant deadline, pull program expenses from bookkeeping ledger; not staff spreadsheets)
do(round grant budget totals to nearest whole dollar)

### control-haiku | gm050
do(have program director review the narrative)
do(have finance lead verify the numbers; in parallel)
do(hold packet until executive director signs off on both)
do(submit only after that sign-off)

### control-haiku | gm051
do(every February 1, email returning gardeners to renew plots by March 1)
do(check each gardener's logged 6 volunteer workday hours from last year)
do(hold renewal for board review if hours are not logged)

### control-haiku | gm052
do(after March 1, offer unclaimed plots to waitlist in sign-up order)
do(give priority to seniors who need raised accessible beds)

### control-haiku | gm053
do(when severe storm watch is issued, text certified chainsaw and generator volunteers)
do(ask who is available for 4-hour shifts)
do(build tentative roster as replies come in)

### control-haiku | gm054
do(never send a solo volunteer to a flooded street)
do(pair every driver with a spotter)
do(let shift lead override a pairing if road conditions change suddenly)

### control-haiku | gm055
do(every Friday, find new donations from past week)
do(pull top 10 gifts and first-time donors who gave generous amounts)
do(assign handwritten thank-you cards from board members)

### control-haiku | gm056
do(check whether donor's total giving this year is higher or lower than last year)
do(choose note tone to match; before drafting the note)

### control-haiku | gm057
do(as reference lab results come in, sort urgent abnormal values to top)
do(route urgent results straight to ordering doctor first)
do(hold routine normal labs for afternoon patient calls)

### control-haiku | gm058
do(if ordering doctor is off shift and urgent result is unreviewed after two hours)
do(escalate it to on-call physician)

### control-haiku | gm059
do(call patient with follow-up instructions, up to three times over two days)
do(if still no answer, send certified letter)
do(note that delivery is unconfirmed)

### control-haiku | gm060
do(if lab issues corrected report, keep original result visible in chart with amendment)
do(alert doctor immediately about what changed)

### control-haiku | gm061
do(two days after each knee-rehab visit, text patient)
do(ask how pain level compares to session baseline)
do(ask whether they have done their stretches)

### control-haiku | gm062
do(if patient reports sharp swelling or pain up by more than 3 points)
do(flag owner before next appointment)
do(adjust plan; do not let patient push through)

### control-haiku | gm063
do(do not pause regular check-in reminders unless owner approves; even if patient skips once)
do(nudge again the next evening)

### control-haiku | gm064
do(five days before monthly refill bundle is due, check insurance coverage)
do(check shelf stock at the same time)
do(queue fill only if both clear)

### control-haiku | gm065
do(if e-prescription conflicts with hospital discharge list)
do(treat newer discharge summary as provisional)
do(hold until tech calls prescriber to confirm)

### control-haiku | gm066
do(every month, find patients more than six months past last cleaning)
do(text patients who prefer texts)
do(mail postcards to everyone else)
do(start with patients whose insurance resets in December)

### control-haiku | gm067
do(when same-day hygiene slot opens, pull top 5 flexible nearby waitlist patients)
do(offer slot one by one)
do(stop when someone takes it)

### control-haiku | gm068
do(at each morning visit, aide checks pillbox against printed care sheet)
do(record blood pressure and weight in pounds rounded to one decimal place)
do(flag any missed evening doses)

### control-haiku | gm069
do(if client's weight jumps by more than 3 pounds in two days vs earlier this week)
do(call family caregiver right away)
do(call visiting nurse right away)

### control-haiku | gm070
do(eight weeks after whole-blood donor's last successful donation, invite them to book at next neighborhood drive)
do(skip if deferred for low iron)
do(for low-iron deferrals, wait until nurse clears them)

### control-haiku | gm071
do(if drive is canceled because of snow, roll back every confirmed appointment)
do(notify donors right away)
do(offer donors first pick at rescheduled date)

### control-haiku | gm072
do(at 8 AM and 4 PM, log vaccine fridge temperature in Celsius from digital probe; not door dial)
do(alert clinic manager immediately if it drifts outside 2 to 8 degrees)

### control-haiku | gm073
do(if out-of-range reading, quarantine vaccines as uncertain)
do(wait for state health department advice on whether batch is usable)
do(do not throw them out prematurely)

### control-haiku | gm074
do(every Tuesday night, ping group chat to ask who can make Sunday's game)
do(if at least 4 of 5 players confirm by Thursday noon, lock in session)
do(otherwise fall back to board game night)

### control-haiku | gm075
do(divide gold coins evenly after dungeon; round down to whole gold pieces)
do(put leftover copper into party fund)

### control-haiku | gm076
do(track who holds each magic item)
do(use GM notebook as tiebreaker if character sheets disagree)
do(mark unappraised items as rough guesses until wizard identifies them)

### control-haiku | gm077
do(if a bad combat ruling is retconned at start of next session)
do(roll back everyone's hit points and spell slots to end of previous night)

### control-haiku | gm078
do(close registration 15 minutes before Round 1)
do(run all four tables at the same time for 45 minutes)
do(do not post Round 2 pairings until every table turns in its signed score slip)

### control-haiku | gm079
do(rank players by total wins, then point margin)
do(advance top 8 to knockout bracket)
do(if tie for 8th, use head-to-head result)

### control-haiku | gm080
do(if player reports scoring mistake before next round starts)
do(let head judge fix the slip and recalculate standings)
do(keep a record of the original score)

### control-haiku | gm081
do(after Thursday night bowling, compute handicap as 90% of (220 minus season average))
do(round down to whole pin)
do(show how much each bowler's average moved since last week)

### control-haiku | gm082
do(for brand-new subs with fewer than nine games, use provisional average from first night)
do(mark their scores tentative until league president checks them)

### control-haiku | gm083
do(every Monday, invite raiders who signed up by Sunday midnight)
do(prioritize people who sat on bench last week)
do(fill missing healer spots before extra damage dealers)

### control-haiku | gm084
do(if someone has not confirmed 30 minutes before raid start)
do(ping them twice, five minutes apart)
do(if still no confirmation, pull standby player from guild list)

### control-haiku | gm085
do(every Wednesday, assign a center referee and two assistant referees to every Saturday match)
do(make sure no teen ref is on their sibling's team)
do(make sure no ref is assigned above their certification level)

### control-haiku | gm086
do(if field rained out Saturday morning, notify both coaches and all three refs at once)
do(mark those matches as needing makeup dates; not forfeits)

### control-haiku | gm087
do(after three swiss rounds, award booster packs to top 4 finishers and undefeated players)
do(round store-credit conversions to nearest 50 cents)

### control-haiku | gm088
do(pair casual players gently in first round if possible)
do(let players undo a mistaken drop if they tell owner before next round pairs)

### control-haiku | gm089
do(between rounds, tally answer sheets in order)
do(double the score on each team's chosen joker round)
do(read out top 3 teams)

### control-haiku | gm090
do(if a team's answer is close enough to debate, mark their point provisional)
do(check reference card)
do(answer sheet beats Wikipedia if a table argues)

### control-haiku | gm091
do(before band camp, check out one uniform and one school instrument per student)
do(get parent co-signed care agreement)
do(withhold marching shoes until student's sizing is verified)

### control-haiku | gm092
do(if horn comes back dented after Friday game, log it for repair shop first)
do(issue loaner from backup rack so student can attend Monday rehearsal)

### control-haiku | gm093
do(track uniform dry-cleaning batches by garment tag; not student name)
do(every Thursday, remind section leaders to collect missing plumes)

### control-haiku | gm094
do(at end of season, compare returned gear against August checkout sheet)
do(flag anything worn out or missing)
do(do this before releasing senior clearance forms)

### control-haiku | gm095
do(six weeks before wedding, ask couple for processional song choices)
do(confirm whether they want outdoor amplification)
do(if no reply in ten days, follow up once a week)

### control-haiku | gm096
do(have arranger transcribe custom pop song)
do(have cellist check venue shade and power setup)
do(lock gig sheet only when both are done)

### control-haiku | gm097
do(if couple changes aisle song in final week, keep previous setlist version handy)
do(if new sheet music is not ready, default to classic Pachelbel arrangement)

### control-haiku | gm098
do(track weekly rehearsal attendance by voice part)
do(two weeks before concert, list who missed more than three rehearsals)
do(section leaders run catch-up sessions with them)

### control-haiku | gm099
do(mark singers who might travel on concert weekend as tentative)
do(check whether tenor section is actually thin)
do(recruit a ringer only if needed)

### control-haiku | gm100
do(hold studio booking as tentative)
do(require 50% deposit within 48 hours)
do(if deposit window is missed, release room)
do(notify next artist who asked for that weekend)

### control-haiku | gm101
do(bill studio time rounded up to nearest half-hour)
do(keep numbered mix versions every time band requests tweaks)

### control-haiku | gm102
do(every Sunday evening, text parents the week's lesson times)
do(if family cancels at least 24 hours ahead, grant makeup credit valid for 60 days)
do(otherwise charge the regular lesson)

### control-haiku | gm103
do(skip the strict 24-hour rule when a child wakes up sick)
do(compare each student's practice minutes this week against last week)
do(use that comparison before picking recital pieces)

### control-haiku | gm104
do(schedule load-in at 5 PM)
do(run soundcheck from headliner down to opener, in reverse order)
do(do not open front doors until sound engineer and door manager both give thumbs-up)

### control-haiku | gm105
do(at midnight, settle band payouts using ticket scanner count first)
do(use cash drawer tally only for walk-ups)
do(round each band's split to nearest whole dollar)

### control-haiku | gm106
do(every Monday morning, tally DJ play logs from past seven days)
do(rank top 30 albums to submit to college chart)
do(highlight biggest climbers compared to last week)

### control-haiku | gm107
do(exclude any track marked explicit during daytime hours)
do(if DJ forgot to log a set in booth binder, use streaming log as fallback)

### control-haiku | gm108
do(every morning at 6:30 AM, check backyard rain gauge for rain in last 24 hours)
do(if gauge shows more than half an inch, skip watering)
do(otherwise water raised beds for 20 minutes)
do(trust gauge over weather app)

### control-haiku | gm109
do(during heat waves, add evening misting for lettuce seedlings)
do(remind owner before lunch to pull shade cloth over seedlings)

### control-haiku | gm110
do(count back six weeks from average last frost date)
do(start tomato seeds indoors on that date)
do(keep planting-out date tentative until ten-day forecast looks safe)

### control-haiku | gm111
do(log weekly harvest weights in ounces)
do(compare this summer's tomato yield against last year's)
do(identify which varieties are worth planting again)

### control-haiku | gm112
do(on the first of every month, split electric, gas, and internet bills evenly across four roommates)
do(round each share up to nearest cent)
do(text each roommate what they owe Alex)

### control-haiku | gm113
do(rotate kitchen deep-cleaning each Sunday among roommates home that weekend)
do(if someone is out of town, skip them this week)
do(put them first in line next Sunday)

### control-haiku | gm114
do(if roommate hasn't paid utility share after five days, nudge gently every two days)
do(if someone logged a grocery receipt twice, let them undo it cleanly)
do(keep everyone's totals correct after the undo)

### control-haiku | gm115
do(every Thursday night, check what's left in fridge first)
do(plan five quick weeknight dinners around what needs to be used up)
do(text partner the grocery list before Friday's store run)

### control-haiku | gm116
do(keep peanut-free snacks on default school lunch list)
do(add expensive specialty ingredients only if both agree it is for a weekend meal)

### control-haiku | gm117
do(collect at least three written bids for kitchen cabinets)
do(check whether demolition and haul-away are included)
do(rank bids by total cost)
do(hold off hiring anyone until references call back)

### control-haiku | gm118
do(wait for plumber's rough-in inspection)
do(wait for electrician's permit sign-off)
do(only then let drywall crew close the walls)

### control-haiku | gm119
do(twice a year in April and October, schedule gutter cleaning, furnace filter swaps, and smoke detector battery checks)
do(split the visits between me and my brother)
do(keep Dad off ladders)

### control-haiku | gm120
do(if handyman doesn't confirm within three days, retry once)
do(if still no confirmation, fall back to neighborhood backup guy)
do(text Dad the evening before so he expects someone at the door)

### control-haiku | gm121
do(one week before flying, confirm cat sitter's keys and feeding schedule)
do(have spouse pause the mail)
do(have spouse check everyone's passports)
do(two nights before, remind everyone to charge travel gear)

### control-haiku | gm122
do(if flight time shifts, update airport shuttle pickup first)
do(hold sitter's return date as tentative)
do(confirm it once airline sends a confirmed itinerary)

### control-haiku | gm123
do(remind owner to book oil change every 5,000 miles or six months, whichever comes first)
do(use car's odometer reading; not trip-tracking app estimate)

### control-haiku | gm124
do(compare fuel efficiency in mpg against winter and summer averages)
do(flag any drop of more than 10%)
do(remind owner to check tire pressure or air filters before a road trip)

