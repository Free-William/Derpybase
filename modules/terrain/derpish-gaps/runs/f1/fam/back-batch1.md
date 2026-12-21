### gemini | cb001
field(sale; "date")
week of(#1)
days after(#2; 5)
is(#1; #3)
field(sale; "sold_out_time")
is empty(#5)
not(#6)
both(#4; #7)
keep(loaf_sales; #8)
group(#9; "loaf")
each(pile; #5)
smallest of(#11)
each pile(#10; #12)
keys of(#10)
look up(#13; loaf)
in order of(#14; #15)
first n of(#16; 3)

### gemini | cb002
field(bake_day; "loaf")
is(#1; target_loaf)
field(bake_day; "baked")
at least(#3; 20)
both(#2; #4)
keep(bake_days; #5)
field(bake_day; "date")
each(#6; #7)
count different(#8)

### gemini | cb003
day before(price_raise_date)
as it was at(loaf_list; #1)
not in(loaf_list; #2)
not in(#2; loaf_list)
new row("before"; #2)
with(#5; "after"; loaf_list)
with(#6; "added"; #3)
with(#7; "removed"; #4)

### gemini | cb004
field(repair; "rider")
field(repair; "receipt")
message(#1; #2; "text")
when(repair_picked_up; #3)

### gemini | cb005
field(repair; "is_gift")
is(#1; "yes")
field(repair; "payer")
field(repair; "rider")
either(#2; #3; #4)
field(repair; "receipt")
message(#5; #6; "text")

### gemini | cb006
field(sale; "amount")
field(sale; "card_fee")
minus(#1; #2)
with(sale; "net"; #3)
each(sales; #4)
group(#5; "stall")
add up each(#6; "net")

### gemini | cb007
total of(amounts_cents)
divided by(#1; 5)
rounded to(#2; 0)
times(#3; 5)
when(closing; #4)

### gemini | cb008
do("print envelopes")
do("dry invitations")
do both and wait(#1; #2)

### gemini | cb009
ask("Jo"; "sign off on sample")
is(#1; "yes")
not(#2)
held when(#3; order; "waiting for Jo to sign off on a sample")
then(#1; #4)

### gemini | cb010
is(jo_decision; "no")
day before(today)
as it was at(design; #2)
either(#1; #3; design)
with(order; "design"; #4)

### gemini | cb011
times(6; 7)
field(lease; "end_date")
days after within(#2; today; #1)
keep(leases; #3)

### gemini | cb012
field(unit; "tenant")
is empty(#1)
keep(units; #2)
not in(units; #3)
because(#3; "book cleaners")

### gemini | cb013
field(order; "expected_delivery")
field(order; "funeral_time")
is before(#1; #2)
not(#3)
held when(#4; order; "might miss the funeral")
each(orders; #5)

### gemini | cb014
field(order; "chapel_time")
field(order; "ticket_time")
is empty(#1)
not(#3)
is(#1; #2)
not(#5)
both(#4; #6)
either(#7; #1; #2)

### gemini | cb015
week of(today)
days after(#1; 4)
is before(#2; today)
days after(#2; 7)
either(#3; #4; #2)
days from(today; #5)
look up(daily_forecast; day)
each(#6; #7)
add up(#8)
minus(#9; oat_milk_on_hand)
larger of(#10; 0)
new row("item"; "oat milk")
with(#12; "quantity"; #11)
message(supplier; #13; "order")

### gemini | cb016
week of(today)
days after(#1; 4)
day before(#1)
week of(#3)
days after(#4; 4)
is before(#2; today)
either(#6; #2; #5)
look up(daily_sales; #7)
is empty(forecast)
either(#9; #8; forecast)

### gemini | cb017
field(job; "is_redo")
is(#1; "yes")
keep(alteration_jobs; #2)
group(#3; "alteration")
count each(#4)
keys of(#4)
look up(#5; alteration)
more than(#7; 1)
keep(#6; #8)

### gemini | cb018
field(job; "kind")
is(#1; "fitting")
keep(alteration_jobs; #2)
group(#3; "alteration")
oldest of(pile; "date")
field(#5; "fitter")
each pile(#4; #6)

### gemini | cb019
field(kid_a; "experiment")
field(kid_b; "experiment")
is(#1; #2)
not(#3)
pair up(kids; #4)

### gemini | cb020
field(kid_a; "family")
field(kid_b; "family")
is(#1; #2)
not(#3)
pair up(kids; #4)

### gemini | cb021
field(loan; "due_date")
is before(day; #1)
keep(school_days; #2)
in order of(#3; day)
last n of(#4; 3)
first of(#5)
field(loan; "family")
remind(#7; "books due"; #6)
each(loans; #8)

### gemini | cb022
field(loan; "renewed")
is(#1; "yes")
not(#2)
keep(loans; #3)

### gemini | cb023
field(team; "speaker_points")
minus(0; #1)
in order of(teams; #2)
field(team; "wins")
minus(0; #4)
in order of(#3; #5)

### gemini | cb024
group(speaker_scores; "side")
in order of(pile; "score")
count(pile)
minus(#3; 1)
larger of(#4; 0)
last n of(#2; #5)
each pile(#1; #6)

### gemini | cb025
field(class; "roll_cm")
divided by(#1; 30)
rounded down to(#2; 0)
with(class; "full_strips"; #3)
each(classes; #4)

### gemini | cb026
field(class; "roll_cm")
minus(#1; 100)
larger of(#2; 0)
with(class; "usable_cm"; #3)
each(classes; #4)

### gemini | cb027
as it was at(students; noon)
field(student; "form_a")
is empty(#2)
field(student; "form_b")
is empty(#4)
both(#3; #5)
keep(#1; #6)

### gemini | cb028
as it was at(missing_students; last_checked)
not in(#1; missing_students)

### gemini | cb029
field(stop; "new_location")
field(stop; "old_location")
is within(#1; #2; one_block)
not(#3)
tell(drivers; stop)
when(#4; #5)

### gemini | cb030
ask("dispatch"; "confirm new address")
is(#1; "yes")
not(#2)
held when(#3; next_step; "waiting for dispatch to confirm new address")
then(#1; #4)

### gemini | cb031
field(attempt; "correct")
is(#1; "no")
keep(fraction_attempts; #2)
field(attempt; "fraction")
each(#3; #4)
without repeats(#5)
ask("me"; fraction)
each(#6; #7)

### gemini | cb032
last n of(answers; 4)
count(#1)
at least(#2; 4)
field(answer; "correct")
is(#4; "yes")
every where(#1; #5)
both(#3; #6)
until(#7; quiz_step)

### gemini | cb033
in order of(boxes; "expiry_date")
do("pack box")
each(#1; #2)

### gemini | cb034
field(box; "date")
is(#1; today)
keep(boxes; #2)
with(box; "assigned_to"; "walk-ins")
each(#3; #4)
not in(boxes; #3)

### gemini | cb035
field(item; "source")
is(#1; "interview")
keep(draft_numbers; #2)

### gemini | cb036
field(item; "is_rough_estimate")
is(#1; "yes")
field(item; "value")
unsure as("guess"; #3)
either(#2; #4; #3)
with(item; "value"; #5)
each(draft_numbers; #6)

### gemini | cb037
field(shift; "date")
is(#1; today)
field(shift; "period")
is(#3; "tonight")
field(shift; "volunteer")
is empty(#5)
both(#2; #4)
both(#7; #6)
keep(shifts; #8)
field(volunteer; "trained")
is(#10; "yes")
keep(volunteers; #11)

### gemini | cb038
first of(backups)
ask(current; "take the shift")
is(#2; "yes")
next after(backups; current)
until(#3; #2)

### gemini | cb039
without repeats(candidates)
not in(#1; already_asked)
is empty(#2)
first of(#2)
held when(#3; #4; "no one left to ask")
ask(#5; request)

### gemini | cb040
group(visits; "visitor")
oldest of(pile; "date")
field(#2; "date")
field(visit; "date")
is before(#3; #4)
days after within(#4; #3; 30)
both(#5; #6)
any where(pile; #7)
each pile(#1; #8)
values of(#9)
is(returned; "yes")
count where(#10; #11)

### gemini | cb041
field(visit; "pass_shared")
is(#1; "yes")
unsure as("cannot judge"; "came back")
either(#2; #3; "came back")

### gemini | cb042
field(donation; "household")
each(donations; #1)
without repeats(#2)
tell(household; "thank you")
each(#3; #4)

### gemini | cb043
ask(family; "whether your name should go on the wall")
is(#1; "yes")
not(#2)
field(family; "name")
held when(#3; #4; "family chose not to put name on the wall")
then(#1; #5)

### gemini | cb044
field(dog; "weight")
field(home; "weight_limit")
less than(#1; #2)
keep(foster_homes; #3)
each(dogs; #4)

### gemini | cb045
field(dog; "weight_kg")
times(#1; 2.20462)
rounded to(#2; 1)
with(dog; "weight_lb"; #3)
each(dogs; #4)
with(dog; "weight_kg"; #1)
each(dogs; #6)

### gemini | cb046
field(note; "date")
week of(#1)
days after(#2; 5)
is(#1; #3)
keep(crew_notes; #4)
field(note; "condition")
is(#6; "washed out")
keep(#5; #7)
your way(#8; "draw a map of washed-out sections")

### gemini | cb047
new row("old_route"; old_route)
with(#1; "detour"; detour)
your way(#2; "draw the old route beside the detour")

### gemini | cb048
oldest of(waitlist; "waiting_since")
ask(#1; "take cancelled appointment")
when(cancellation; #2)

### gemini | cb049
ask(current_patient; "take cancelled appointment")
divided by(15; 1440)
wait for(#1; #2)
next after(waitlist; current_patient)
ask(#4; "take cancelled appointment")

### gemini | cb050
ask("me"; "when did Dad eat breakfast")
new row("date"; today)
with(#2; "person"; "Dad")
with(#3; "meal"; "breakfast")
with(#4; "eaten_at"; #1)
every("day"; #5)

### gemini | cb051
field(entry; "witness")
is empty(#1)
field(entry; "eaten_at")
either(#2; ""; #3)
with(entry; "eaten_at"; #4)

### gemini | cb052
field(walk; "distance_meters")
divided by(#1; 1609.344)
with(walk; "miles"; #2)
each(walks; #3)
group(#4; "date")
add up each(#5; "miles")

### gemini | cb053
field(day; "phone")
field(day; "watch")
is(#1; #2)
not(#3)
unsure as("disagree"; day)
either(#4; #5; day)
each(days; #6)

### gemini | cb054
field(record; "fell_asleep")
group(overnight_records; #1)

### gemini | cb055
unsure as("guess"; approximate_time)
is within(actual_time; approximate_time; margin)

### gemini | cb056
days after(today; 1)
field(appointment; "date")
is(#2; #1)
keep(appointments; #3)
field(appointment; "patient")
field(#5; "preferred_language")
field(appointment; "prep_notes")
look up(#7; #6)
tell(#5; #8)
each(#4; #9)

### gemini | cb057
is empty(value)
ask(recipient; "missing value")
tell(recipient; note)
then(#2; #3)
either(#1; #4; #3)

### gemini | cb058
field(shift; "start")
field(shift; "end")
is before(alarm_time; #1)
not(#3)
is before(#2; alarm_time)
not(#5)
both(#4; #6)
keep(shifts; #7)
field(shift; "desk")
is(#9; "desk 1")
keep(#8; #10)
field(shift; "person")
each(#11; #12)
is(#9; "desk 2")
keep(#8; #14)
each(#15; #12)
is one of(person; #16)
keep(#13; #17)
without repeats(#18)

### gemini | cb059
as it was at(rota_history; target_time)
tell(me; #1)

### gemini | cb060
field(mile; "date")
is before(#1; break_start)
keep(miles; #2)
field(mile; "duration")
each(#3; #4)
smallest of(#5)
is before(break_end; #1)
keep(miles; #7)
each(#8; #4)
smallest of(#9)
minus(#10; #6)

### gemini | cb061
field(run; "elevation_change")
at least(#1; 0)
keep(runs; #2)
because(#3; "so it is fair")

### gemini | cb062
message(healer_1; "shield dropped"; "ping")
message(healer_2; "shield dropped"; "ping")
do both and wait(#1; #2)
when(shield_drops; #3)

### gemini | cb063
field(healer; "status")
is(#1; "stunned")
either(#2; reserve_healer; healer)
each(healers; #3)
without repeats(#4)
message(target; "ping"; "ping")
each(#5; #6)

### gemini | cb064
do("save the board")
do("give hint")
then(#1; #2)
when(hint_requested; #3)

### gemini | cb065
field(hint_act; "board_change")
undo(#1)
when(user_requests_undo; #2)

### gemini | cb066
field(game; "date")
is(#1; today)
keep(games; #2)
field(game; "time")
in order of(#3; #4)
field(game; "player")
group(#5; #6)

### gemini | cb067
field(game; "result")
is(#1; "bye")
not(#2)
keep(games; #3)

### gemini | cb068
next after(players; me)

### gemini | cb069
is(doors_state; "closing")
either(#1; slow_speed; normal_speed)

### gemini | cb070
field(player; "present_at_kill")
keep(players; #1)
group(#2; player)
share out(loot; #3)

### gemini | cb071
count(players)
divided by(coins; #1)
rounded down to(#2; 0)
times(#3; #1)
minus(coins; #4)
field(guild_bank; "coins")
plus(#6; #5)
with(guild_bank; "coins"; #7)

### gemini | cb072
field(run; "completed")
keep(runs; #1)
field(run; "total_time")
in order of(#2; #3)
first of(#4)
field(#5; "splits")
field(current_run; "splits")
field(split; "name")
look up(#6; #8)
field(split; "time")
minus(#10; #9)
each(#7; #11)

### gemini | cb073
field(new_run; "time")
field(old_record; "time")
less than(#1; #2)
either(#3; new_run; old_record)

### gemini | cb074
field(person_a; "knows_rules")
field(person_b; "knows_rules")
any of(#1; #2)
pair up(players; #3)

### gemini | cb075
next after(hosts; current_host)
every("2 rounds"; #1)

### gemini | cb076
do("play the alto part")
do("sing the melody")
do both and wait(#1; #2)

### gemini | cb077
do("play the tricky bit")
until(tap_stop; #1)

### gemini | cb078
field(track; "genre")
is(#1; "dance")
field(track; "duration_minutes")
less than(#3; 4)
both(#2; #4)
keep(tracks; #5)
first n of(#6; 5)

### gemini | cb079
field(track; "artist")
field(previous_track; "artist")
is(#1; #2)
not(#3)
keep(tracks; #4)

### gemini | cb080
do("save a copy of the vocals")
do("clean up the vocals")
then(#1; #2)

### gemini | cb081
as it was at(vocals_history; before_cleanup)

### gemini | cb082
do("start the click")
ahead of(#1; entry_point; "2 bars")

### gemini | cb083
do("fade out")
when(bass_joins; #1)

### gemini | cb084
minus(ticket_money; opener_pay)
group(recipients; recipient)
share out(#1; #2)

### gemini | cb085
is(scanner_status; "offline")
either(#1; door_tally; scanner_tally)

### gemini | cb086
week of(today)
days between(#1; today)
less than(#2; 5)
both(#3; after_dinner)
remind(me; "practice"; today)
when(#4; #5)

### gemini | cb087
field(session; "date")
is(#1; target_day)
keep(practice_sessions; #2)
field(session; "minutes")
each(#3; #4)
add up(#5)
at least(#6; 20)
held when(#7; reminder; "already played 20 minutes")

### gemini | cb088
field(recording; "date")
group(recordings; #1)
unsure as("guess"; #2)

### gemini | cb089
field(finding; "source")
tell(me; #1)

### gemini | cb090
field(entry; "date")
newest of(bin_log; #1)
field(#2; "person")
next after(housemates; #3)

### gemini | cb091
field(assigned_person; "away")
field(turn; "person")
is(#2; me)
keep(upcoming_turns; #3)
first of(#4)
is(turn; their_turn)
both(#1; #6)
with(turn; "person"; me)
is(turn; #5)
both(#1; #9)
with(turn; "person"; assigned_person)
either(#10; #11; turn)
either(#7; #8; #12)
each(upcoming_turns; #13)

### gemini | cb092
every nth(days; 3)
is one of(today; #1)
both(#2; sunrise)
do("water the raised beds")
when(#3; #4)

### gemini | cb093
at least(overnight_rain_inches; 0.5)
held when(#1; watering_cycle; "half an inch of rain overnight")

### gemini | cb094
not in(original_schedule; skipped_days)

### gemini | cb095
field(kid; "school_start_date")
oldest of(kids; #1)
field(#2; "school_start_date")
field(photo; "taken_date")
is before(#4; #3)
keep(photos; #5)

### gemini | cb096
field(request; "item")
each(kids_no_share_requests; #1)
not in(items; #2)

### gemini | cb097
divided by(10; 6)
field(ingredient; "amount")
times(#2; #1)
with(ingredient; "amount"; #3)
each(recipe; #4)

### gemini | cb098
field(ingredient; "name")
is(#1; "eggs")
field(ingredient; "amount")
rounded up to(#3; 0)
either(#2; #4; #3)
with(ingredient; "amount"; #5)
each(recipe; #6)

### gemini | cb099
field(bill; "date")
is before(#1; rent_increase_date)
keep(heating_bills; #2)
field(bill; "amount")
each(#3; #4)
average of(#5)
not(#2)
keep(heating_bills; #7)
each(#8; #4)
average of(#9)
minus(#10; #6)

### gemini | cb100
field(bill; "month_of_year")
each(recent_bills; #1)
without repeats(#2)
field(bill; "date")
year of(#4)
minus(current_year; 1)
is(#5; #6)
is one of(#1; #3)
both(#7; #8)
keep(all_bills; #9)
field(bill; "amount")
each(recent_bills; #11)
average of(#12)
each(#10; #11)
average of(#14)
minus(#13; #15)
because(#16; "so winter does not skew it")

### gemini | cb101
not(cat_is_in)
both(dusk; #1)
tell(me; "the cat has not come in by dusk")
when(#2; #3)

### gemini | cb102
ask(me; alert)
tell(neighbour; alert)

### gemini | cb103
field(board; "length")
each(boards; #1)
smallest of(#2)
field(shelf; "length")
at least(#3; #4)
keep(shelves; #5)

### gemini | cb104
field(shelf; "length_mm")
each(shelves; #1)
add up(#2)
count(shelves)
times(#4; 3)
plus(#3; #5)

### gemini | cg001
field(receipt; "date")
is(#1; last_saturday)
keep(till_receipts; #2)
count by(#3; "pickup_slot")
keys of(#4)
look up(#4; slot)
minus(0; #6)
in order of(#5; #7)
first n of(#8; 3)

### gemini | cg002
field(slot; "start_time")
in order of(slots; #1)
field(slot; "count")
minus(0; #3)
in order of(#2; #4)
because(#5; "know when to bring Jo in")

### gemini | cg003
count(boxed_orders)
hand to(Jo; #1)
do("check the till")
hand to(me; #3)
do both and wait(#2; #4)

### gemini | cg004
field(quotation; "text")
field(quotation; "archive")
field(quotation; "date")
field(quotation; "date_doubtful")
unsure as("guess"; #3)
either(#4; #5; #3)
new row("quotation"; #1)
with(#7; "archive"; #2)
with(#8; "date"; #6)
each(quotations; #9)

### gemini | cg005
your way(quotes; "compare")
hand to(pupils; #1)
tell(pupils; my_notes)
then(#2; #3)
because(#4; "pupils form their own views")

### gemini | cg006
field(item; "section")
is(#1; "freezer")
keep(stock; #2)
count(#3)
hand to(Mo; #4)
not(#2)
keep(stock; #6)
count(#7)
do both and wait(#5; #8)
then(thursday_delivery; #9)

### gemini | cg007
field(Mo; "status")
is(#1; "away")
hand to(shift_lead; stock_count)
do("initial the sheet")
hand to(shift_lead; #4)
then(#3; #5)
hand to(Mo; stock_count)
either(#2; #6; #7)
do("file the sheet")
then(#8; #9)

### gemini | cg008
field(exercise; "shown_order")
in order of(therapist_exercises; #1)
your way(#2; "write on a card")

### gemini | cg009
unsure as("missing"; "what gentle means")
with(exercise_card; "gentle_clarification"; #1)
your way(#2; "write on a card with room for notes")
ask(therapist; "clarify what gentle means")
when(tuesday_visit; #4)

### gemini | cg010
field(game; "min_players")
at least(6; #1)
field(game; "max_players")
at least(#3; 6)
both(#2; #4)
field(game; "has_teams")
not(#6)
both(#5; #7)
keep(owned_games; #8)
field(game; "play_time")
in order of(#9; #10)
first n of(#11; 2)

### gemini | cg011
field(game; "has_teams")
field(game; "min_players")
at least(7; #2)
field(game; "max_players")
at least(#4; 7)
both(#3; #5)
both(#1; #6)
keep(owned_games; #7)
tell(newcomer; #8)
ask(newcomer; "pick one of the team games")
then(#9; #10)
when(seventh_person_arrives; #11)

### gemini | cg012
with(saved_lists; "six_player"; six_player_list)
look up(#1; "six_player")
when(someone_leaves; #2)
because(#1; "bring back the six-player list after someone leaves")

### gemini | cg013
last of(tenor_notes)
field(#1; "start")
field(#1; "duration")
plus(#2; #3)
field(breath; "time")
at least(#5; #2)
at least(#4; #5)
both(#6; #7)
keep(alto_breaths; #8)
with(breath; "mark"; "breathe")
each(#9; #10)

### gemini | cg014
with(mark; "label"; "my suggestion")
each(marks; #1)
because(#2; "nobody mistakes them for the composer's")

### gemini | cg015
do("wall repairs")
do("painting")
then(#1; #2)
lasting(#3; "2 evenings")
hand to(us; #4)
your way(#5; "write as a move-out list")

### gemini | cg016
ask(landlord; "accept the patches")
is(#1; "accepted")
is(task; "painting")
not(#3)
keep(move_out_tasks; #4)
either(#2; #5; move_out_tasks)
with(photos; "landlord_approval"; #1)
either(#2; #7; photos)

### gemini | cg017
field(jacket; "condition")
is(#1; "damaged")
keep(jackets; #2)
your way(#3; "draft a note offering regulars first pick")
tell(regulars; #4)
do("list damaged jackets online")
then(#5; #6)

### gemini | cg018
by(regulars_offer; noon_friday)
field(jacket; "condition")
is(#2; "torn")
field(jacket; "shelf_price")
held when(#3; #4; "jacket is torn")
with(jacket; "offer_price"; #5)
each(damaged_jackets; #6)

### gemini | cg019
field(reading; "id")
look up(lab_book; #1)
rounded to(#2; 0)
field(reading; "grams")
is(#4; #3)
is(#4; #2)
not(#6)
both(#5; #7)
keep(readings; #8)

### gemini | cg020
field(reading; "value")
field(reading; "raw_value")
is(#1; #2)
not(#3)
with(reading; "flagged"; #4)
each(readings_table; #5)
as it was at(readings_table; before_flagging)

### gemini | cg021
field(person; "role")
is(#1; "new_walker")
keep(people; #2)
is(#1; "mentor")
keep(people; #4)
put together(walker_and_mentor_groups)
first of(pair)
last of(pair)
field(#7; "role")
field(#8; "role")
is(#9; #10)
not(#11)
pair up(#6; #12)
field(shift; "date")
in order of(walker_shifts; #14)
first n of(#15; 2)
lasting(#13; #16)

### gemini | cg022
ask(coordinator; "clear a replacement mentor")
by(#1; walk_start)
when(mentor_cancels; #2)
is(#1; "cleared")
not(#4)
held when(#5; walk; "replacement mentor not cleared before walk starts")

### gemini | cg023
your way("bring your referral"; "write a reminder asking patients to bring their referral")
field(visit; "patient")
field(visit; "date")
day before(#3)
day before(#4)
remind(#2; #1; #5)
each(visits; #6)

### gemini | cg024
message(patient; reminder; "text")
held when(text_bounced; #1; "text bounced")
up to n tries(#2; patient; 2)
do("put patient on my call list")
when(retry_bounced; #4)
then(#3; #5)

### gemini | cg025
not in(my_call_list; anas_call_list)
because(#1; "we do not both ring the same patient")

### gemini | cg026
do("play bridge creak sound")
do("shake bridge")
until(creak_sound_ends; #2)
do both and wait(#1; #3)
when(player_steps_on_bridge; #4)

### gemini | cg027
is(trip_direction; "return")
not(#1)
field(player; "has_cart")
any of(#2; #3)
do("play bridge creak sound")
do("stay quiet")
either(#4; #5; #6)
when(player_steps_on_bridge; #7)

### gemini | cg028
do("clap the rhythm")
do("play the bar")
then(#1; #2)
then(#3; #3)
each(bars; #4)
hand to(Eli; #5)
your way(#6; "write as a practice card")

### gemini | cg029
field(practice_card; "tempo")
is(#1; "slowly")
either(#2; "60 beats per minute"; #1)
with(practice_card; "tempo"; #3)
because(#4; "his dad can set the metronome")

### gemini | cg030
read cents(water_bill)
field(person; "nights_stayed")
each(people; #2)
add up(#3)
times(#1; #2)
divided by(#5; #4)
rounded to(#6; 0)
with(person; "water_bill_share_cents"; #7)
each(people; #8)

### gemini | cg031
day before(today)
field(email; "sent_date")
is(#2; #1)
keep(sent_emails; #3)
first of(#4)
field(#5; "my_share")
field(bill; "date")
month of(#7)
is(#8; "May")
keep(bills; #9)
first of(#10)
field(#11; "my_share")
minus(#6; #12)

### gemini | cg032
field(item; "flower")
is empty(#1)
either(#2; "roses"; #1)
with(item; "flower"; #3)
each(quote_items; #4)
your way(#5; "draft a wedding quote")
ask(couple; "approve flower substitution")
is(#7; "approved")
not(#8)
held when(#9; substituted_quote; "waiting for couple approval of substitution")
when(substitution_proposed; #10)

### gemini | cg033
days after(quote_date; 10)
lasting(quoted_price; "10 days")
days after within(order_date; quote_date; 10)
not(#3)
held when(#4; quoted_price; "10-day price hold expired")
unsure as("worked out"; peony_cost)
with(quote; "peony_cost"; #6)
with(#7; "price_valid_until"; #1)

### gemini | cg034
field(checkout; "term")
is(#1; this_term)
field(checkout; "genre")
is(#3; "mystery")
both(#2; #4)
keep(checkout_log; #5)
count by(#6; "book")
keys of(#7)
look up(#7; book)
minus(0; #9)
in order of(#8; #10)
first n of(#11; 5)

### gemini | cg035
group(checkouts; "book")
field(checkout; "pupil")
each(pile; #2)
count different(#3)
each pile(#1; #4)
because(#5; "one long loan cannot skew the display")

### gemini | cg036
field(bed; "area")
is(#1; "north")
keep(beds; #2)
with(bed; "assigned_to"; tuesday_crew)
each(#3; #4)
do("put mulch down on north beds")
do("water north beds")
hand to(tuesday_crew; #7)
then(#6; #8)

### gemini | cg037
do("check the soil")
hand to(tuesday_crew; #1)
when(noon; #2)
ask(tuesday_crew; "decide whether to water")
then(#3; #4)
is(#4; "yes")
do("water")
hand to(tuesday_crew; #7)
either(#6; #8; "skip watering")
then(#5; #9)
when(rained_overnight; #10)

### gemini | cg038
ask(me; "wearing glasses")
new row("whistle_start"; current_time)
with(#2; "wearing_glasses"; #1)
do("log entry")
then(#3; #4)
when(whistle_starts; #5)

### gemini | cg039
field(entry; "time")
field(entry; "half_remembered")
unsure as("guess"; #1)
either(#2; #3; #1)
with(entry; "time"; #4)
each(whistle_log; #5)
because(#6; "the audiologist can tell which entries are rough")

### gemini | cg040
field(hint; "revealing_level")
in order of(hints; #1)
last n of(#2; 1)
not in(#2; #3)
tell(solver; #4)
last of(#2)
tell(solver; #6)
when(solver_asks_for_last_hint; #7)

### gemini | cg041
day before(today)
as it was at(hints; #1)
first of(#2)
undo(edit_first_hint)
first of(hints)
tell(me; swapped_out_word)

### gemini | cg042
ahead of(count_in; bass_entrance; count_in_length)
first of(chords)
field(my_fill; "start")
field(my_fill; "end")
field(#2; "start")
field(#2; "end")
larger of(#3; #5)
smaller of(#4; #6)
less than(#7; #8)
new row("count_in"; #1)
with(#10; "overlap_start"; #7)
with(#11; "overlap_end"; #8)
either(#9; #12; #10)
your way(#13; "draw musical timeline map")

### gemini | cg043
field(rehearsal_tape; "tempo")
unsure as("readings"; #1)
ask(Lin; "check the tempo")
when(lin_checks_tempo; #3)
either(lin_checked; #3; #2)

### gemini | cg044
field(chore; "name")
is(#1; "bins")
field(chore; "assignee")
next after(people; #3)
either(#2; me; #4)
with(chore; "assignee"; #5)
each(chores; #6)
every("Sunday"; #7)

### gemini | cg045
ask(kid_a; "agree to swap turn")
ask(kid_b; "agree to swap turn")
do both and wait(#1; #2)
is(#1; "yes")
is(#2; "yes")
both(#4; #5)
with(chore_a; "assignee"; kid_b)
with(chore_b; "assignee"; kid_a)
new row("chore_a"; #7)
with(#9; "chore_b"; #8)
not(#6)
held when(#11; #10; "both kids must agree to swap")
then(#3; #12)
undo(#12)
days after(swap_date; 7)
when(#15; #14)

### gemini | cg046
field(job; "swapped")
keep(jobs; #1)
field(job; "swapped_to_name")
with(job; "assignee_name"; #3)
each(#2; #4)
tell(granddad; #5)
because(#6; "granddad knows whom to remind")

### gemini | cg047
field(repair; "promised_pickup_time")
in order of(repairs; #1)
is within(#1; current_time; 2)
at least(#1; current_time)
both(#3; #4)
with(repair; "due_within_two_hours"; #5)
each(#2; #6)

### gemini | cg048
field(part; "bike")
look up(bike_assignments; #1)
tell(#2; "part has arrived for your bike")
when(part_arrives; #3)

### gemini | cg049
do("costume fitting")
hand to(soloist; #1)
lasting(#2; "10 minutes")
each(soloists; #3)
count(soloists)
times(#5; 10)
more than(#6; rehearsal_duration_minutes)
held when(#7; #4; "not enough rehearsal time for all fittings")
do both and wait(chorus_rehearsal; #8)

### gemini | cg050
is(bea_bus_status; "on time")
either(#1; Bea; Max)
is(person; #2)
field(person; "slot_order")
either(#3; 0; #4)
in order of(lineup; #5)

### gemini | cg051
count by(gifts; "donor")
keys of(#1)
look up(#1; donor)
is(#3; 1)
keep(#2; #4)
your way(#5; "draft a thank-you mentioning the ramp their gifts will fund")

### gemini | cg052
ask(finance; "confirm the gifts")
is(#1; "confirmed")
not(#2)
held when(#3; thank_you_note; "waiting for finance to confirm the gifts")
with(#4; "sender_name"; director)
message(donor; #5; "letter")
each(first_time_donors; #6)
then(#1; #7)

### gemini | cg053
unsure as("guess"; duration)
either(is_guess; #1; duration)
new row("duration_minutes"; #2)

### gemini | cg054
either(slept_through; ""; woke_by)
with(nap_entry; "woke_by"; #1)

### gemini | cg055
in order of(players; "rating")
pair up(#1; not_siblings)
always(pair)
pair up(#1; #3)

### gemini | cg056
do("save draw")
then(#1; late_entries)
undo(reshuffle)

### gemini | cg057
lasting(theme; "12 seconds")
ahead of(host_starts_speaking; theme_end; final_chord)

### gemini | cg058
field(episode; "spoken_intro")
is empty(#1)
either(#2; long_mix; short_mix)
each(episodes; #3)

### gemini | cg059
divided by(6; original_bowls)
field(ingredient; "quantity")
times(#2; #1)
with(ingredient; "quantity"; #3)
each(ingredients; #4)

### gemini | cg060
field(ingredient; "name")
is(#1; "onions")
field(ingredient; "quantity")
rounded to(#3; 0)
either(#2; #4; #3)
with(ingredient; "quantity"; #5)
is(#3; "a knob of butter")
held when(#7; #6; "ask Gran about a knob of butter")
each(ingredients; #8)

### gemini | cg061
field(carton; "condition")
is(#1; "dented")
keep(cartons; #2)
hand to(Mei; #3)
when(delivery_scan_finishes; #4)

### gemini | cg062
field(carton; "signed_by_mei")
not(#1)
held when(#2; carton; "off sales floor until Mei signs")
each(dented_cartons; #3)
field(carton; "released_by")
is(#5; "Mei")
field(carton; "released_date")
is(#7; today)
both(#6; #8)
keep(cartons; #9)
tell(me; #10)

### gemini | cg063
out of(numerator; denominator)
tell(me; #1)
divided by(numerator; denominator)
rounded to(#3; decimal_places)
tell(me; #4)
then(#2; #3)
then(#6; #5)

### gemini | cg064
ask(me; next_problem)
held when(answer_wrong; #1; "try again")
up to n tries(#2; next_problem; 2)
your way(next_problem; "show the working")
tell(me; #4)
then(#3; #5)

### gemini | cg065
rows of file(crew_folder; "weigh-in slips")
in order of(#1; "weight")
last n of(#2; 3)

### gemini | cg066
field(entry; "weight_kg")
rounded to(#1; 0)
with(entry; "weight_kg"; #2)
each(raw_weights; #3)
your way(#4; "draw a poster")

### gemini | cg067
because("cover lunch"; "I take Mum to her appointment")
your way(#1; "write a draft note asking my brother")

### gemini | cg068
is(brother_status; "busy")
your way("cover lunch"; "write a separate draft request for Jo")
either(#1; #2; "")

### gemini | cg069
any of(sunrise; caster_dismisses)
until(#1; spell_effect)
your way(#2; "write a spell")

### gemini | cg070
with(spell_rule; "range"; "6 squares")
is within(target; origin; 6)

### gemini | cg071
field(key; "buzzes_after_tuning")
keep(keys; #1)
field(key; "times_heard")
is(#3; 1)
unsure as("readings"; key)
either(#4; #5; key)
each(#2; #6)

### gemini | cg072
hand to(Sam; "test buzzing keys again")
hand to(me; "listen from the back row")
do both and wait(#1; #2)

### gemini | cg073
field(paint; "room")
is(#1; "hallway")
not(#2)
in order of(paint_labels; #3)

### gemini | cg074
field(paint; "colour")
is(#1; "warm white")
field(paint; "code")
is empty(#3)
both(#2; #4)
unsure as("missing"; "warm white")
with(paint; "colour"; #6)
either(#5; #7; paint)
held when(#5; #8; "bring a paint chip")
each(paint_list; #9)

### gemini | cg075
hand to(first_barista; "weigh the beans")
hand to(first_barista; "fill the hopper")
then(#1; #2)
your way(#3; "write an opening checklist")

### gemini | cg076
with(weighing; "unit"; "grams")
either(scale_flickers; second_weighing; "")
with(#1; "second_weighing"; #2)

### gemini | cg077
your way(match_report; "cut to 200 words")
field(quote; "speaker")
is(#2; "captain")
with(quote; "from_captain"; #3)
each(quotes; #4)

### gemini | cg078
tell(reporter; cuts)
ask(coach; "clear her quote")
then(#1; #2)

### gemini | cg079
ask(learner; "choose a passage")
lasting(reading_warm_up; "10 minutes")
then(#1; #2)

### gemini | cg080
ask(learner; "try the word again")
do("read the word aloud")
when(still_stalled; #2)
then(#1; #3)
when(learner_stalls_on_word; #4)

### gemini | cg081
days after(today; 1)
your way(#1; "write a draft message asking Lee whether he wants company during tomorrow's infusion")

### gemini | cg082
lasting(visit; "20 minutes")
your way(#1; "write that I will stay twenty minutes unless Lee asks me to leave sooner")

### gemini | cg083
field(run; "source")
is(#1; "word of mouth")
field(run; "score")
unsure as("readings"; #3)
either(#2; #4; #3)
with(run; "score"; #5)
each(runs; #6)
group(#7; "player")
in order of(pile; "score")
last n of(#9; 2)
each(#10; #3)
add up(#11)
each pile(#8; #12)
keys of(#13)
look up(#13; player)
in order of(#14; #15)

### gemini | cg084
week of(today)
days after(#1; 4)
by("dispute a score"; #2)
hand to(players; #3)
ask(referee; "approve score correction")
not(referee_approved)
held when(#6; corrected_score; "waiting for referee approval")
then(#4; #5)

### gemini | cg085
then(flute_solo; my_entrance)

### gemini | cg086
with(score_bar; "fingering"; conductor_new_fingering)
undo(#1)
then(rehearsal; #2)

### gemini | cg087
then("cool biscuits"; "ice biscuits")
with(biscuit_recipe; "temperature_unit"; "Celsius")
with(#2; "cooling_and_icing"; #1)
your way(#3; "write out the biscuit recipe")

### gemini | cg088
with(biscuit_recipe; "bake_cue"; "until golden")
first of(batches)
ask(granddaughter; "what colour she sees on her first batch")
when(first_batch_done; #3)

### gemini | cg089
times(revision_hours; hourly_rate)
plus(first_sketch_flat_rate; #1)
new row("first_sketch_fee"; first_sketch_flat_rate)
with(#3; "revisions_fee"; #1)
with(#4; "total"; #2)
your way(#5; "draft an invoice")

### gemini | cg090
days after(cover_accepted_date; 30)
with(invoice; "invoice_date"; cover_accepted_date)
with(#2; "due_date"; #1)
by("payment"; #1)
when(client_accepts_cover; #3)

### gemini | cg091
group(pupils; "coach")
count(coach_group)
hand to(assigned_adult; #2)
each pile(#1; #3)
then(#4; departure)

### gemini | cg092
less than(first_count; expected_count)
hand to(assigned_adult; "count the group again")
less than(#2; expected_count)
message(office; "count is short"; "phone")
either(#3; #4; "")
then(#2; #5)
either(#1; #6; "")

### gemini | cg093
rows of file(door_sheets; "this_winter")
rows of file(door_sheets; "last_winter")
field(row; "ticket_income")
each(#1; #3)
total of(#4)
each(#2; #3)
total of(#6)
minus(#5; #7)

### gemini | cg094
rounded to(increase; 0)
unsure as("late fix"; #1)
not(refunds_cleared)
either(#3; #2; #1)

### gemini | cg095
your way("ask the venue how wide its accessible entrance is in centimetres"; "write a call script")

### gemini | cg096
is(front_desk_answer_kind; "guess")
ask(building_manager; "measure the accessible entrance width in centimetres")
either(#1; #2; front_desk_answer)
your way(#3; "write into the call script")

### gemini | cg097
your way("one round"; "explain")
hand to(volunteer; #1)
hand to(newcomers; "play")
then(#2; #3)

### gemini | cg098
is before(current_time; "20:00")
held when(#1; open_seat; "reserved for late arrivals until 8:00")
first of(waiting_list)
ask(#3; "take the open seat")
when(eight_oclock_and_seat_still_open; #4)

### gemini | cg099
rows of file(label_files; "track sheet")
field(track; "edit_type")
is(#2; "clean")
keep(#1; #3)
in order of(#4; "duration")
first n of(#5; 3)

### gemini | cg100
field(edit_a; "duration")
field(edit_b; "duration")
is(#1; #2)
ask(presenter; "choose an edit and state why")
because(chosen_edit; reason)
days after(today; 1)
remind(producer; #5; #6)
then(#4; #7)
either(#3; #8; "")

### gemini | cg101
next after(people; last_week_first)
every("week"; #1)
when(cheap_rate_starts; #2)

### gemini | cg102
held when(wash_failed; wash_attempt; "wash failed")
up to n tries(#1; current_person; 2)
by(#2; next_slot_start)

### gemini | cg103
rows of file(tally_cards; "sunday")
group(#1; "jam")
add up each(#2; "jars_sold")
keys of(#3)
look up(#3; jam)
in order of(#4; #5)
last n of(#6; 5)

### gemini | cg104
days after(today; -7)
as it was at(flavour_ranks; #1)
field(flavour; "name")
look up(#2; #3)
field(flavour; "rank")
less than(#5; #4)
with(flavour; "moved_up"; #6)
field(flavour; "tally_smudged")
unsure as("readings"; #5)
either(#8; #9; #5)
with(#7; "rank"; #10)
each(this_week_flavours; #11)

### qwen3.5:9b (local, untuned) | cb001
group(loaves; sold out)
in order of(#1; day of month)
first n of(#2; 3)

### qwen3.5:9b (local, untuned) | cb002
count where(days from(we baked; #1); at least 20 of(loaf))

### qwen3.5:9b (local, untuned) | cb003
(no steps)

### qwen3.5:9b (local, untuned) | cb004
when(repair; picked up)
message(rider; #1)
by(#2; text)

### qwen3.5:9b (local, untuned) | cb005
is(#1; gift)
either(#2; tell(payer; #1), tell(receiver; #1))

### qwen3.5:9b (local, untuned) | cb006
field(#1; net take)
minus(#1; card fees)
by(#2; stall)

### qwen3.5:9b (local, untuned) | cb007
rounded to(#1; 5)

### qwen3.5:9b (local, untuned) | cb008
do(both and wait; print envelopes; invitations dry)

### qwen3.5:9b (local, untuned) | cb009
wait for(order; Jo signs off on a sample)
held when(Jo signs off on a sample; #1)

### qwen3.5:9b (local, untuned) | cb010
(no steps)

### qwen3.5:9b (local, untuned) | cb011
rows of file(leases; 1)
ending of(#1)
days from(#1; #1)

### qwen3.5:9b (local, untuned) | cb012
(no steps)

### qwen3.5:9b (local, untuned) | cb013
count where(orders; might miss the funeral)

### qwen3.5:9b (local, untuned) | cb014
(no steps)

### qwen3.5:9b (local, untuned) | cb015
(no steps)

### qwen3.5:9b (local, untuned) | cb016
(no steps)

### qwen3.5:9b (local, untuned) | cb017
count where(alterations; redone)

### qwen3.5:9b (local, untuned) | cb018
(no steps)

### qwen3.5:9b (local, untuned) | cb019
pair up(kids; chose different experiments)

### qwen3.5:9b (local, untuned) | cb020
(no steps)

### qwen3.5:9b (local, untuned) | cb021
remind(families; #1) on(#2)
held when(#3; books are due)
ahead of(#4; 3)
field(#5; books)
field(#6; due date)
days after(#7; #6)
minus(#8; #7)
days from(#9; #8)

### qwen3.5:9b (local, untuned) | cb022
(no steps)

### qwen3.5:9b (local, untuned) | cb023
group(teams; wins)
in order of(#1; wins)
count where(#1; speaker points)

### qwen3.5:9b (local, untuned) | cb024
group(speaker scores; side)
each pile(#1; values of)
smallest of(#1; #2)
undo(#3)

### qwen3.5:9b (local, untuned) | cb025
count where(rolls; strip length is at least 30 cm)

### qwen3.5:9b (local, untuned) | cb026
(no steps)

### qwen3.5:9b (local, untuned) | cb027
(no steps)

### qwen3.5:9b (local, untuned) | cb028
(no steps)

### qwen3.5:9b (local, untuned) | cb029
tell(drivers; #1)

### qwen3.5:9b (local, untuned) | cb030
wait for(dispatch; new address)

### qwen3.5:9b (local, untuned) | cb031
(no steps)

### qwen3.5:9b (local, untuned) | cb032
(no steps)

### qwen3.5:9b (local, untuned) | cb033
group(boxes; expiration date)
in order of(#1; expiration date)

### qwen3.5:9b (local, untuned) | cb034
field(#1; date)
is(#1; read date(today))
keep(#2; #1)

### qwen3.5:9b (local, untuned) | cb035
(no steps)

### qwen3.5:9b (local, untuned) | cb036
(no steps)

### qwen3.5:9b (local, untuned) | cb037
(no steps)

### qwen3.5:9b (local, untuned) | cb038
try each(backups; agree; yes)

### qwen3.5:9b (local, untuned) | cb039
(no steps)

### qwen3.5:9b (local, untuned) | cb040
count where(visitors; came in time(#1; 30))

### qwen3.5:9b (local, untuned) | cb041
is one of(pass; shared)
either(maybe; #1, not shared)

### qwen3.5:9b (local, untuned) | cb042
put together(households; #1)
each(#2; thank)

### qwen3.5:9b (local, untuned) | cb043
(no steps)

### qwen3.5:9b (local, untuned) | cb044
(no steps)

### qwen3.5:9b (local, untuned) | cb045
(no steps)

### qwen3.5:9b (local, untuned) | cb046
rows of file(crew notes; #1)

### qwen3.5:9b (local, untuned) | cb047
(no steps)

### qwen3.5:9b (local, untuned) | cb048
group(cancellations; wait time)
keys of(#1)
new row(wait time; #1)
tell(#2; #3)

### qwen3.5:9b (local, untuned) | cb049
wait for(next person; 15)
by(#1; #2)

### qwen3.5:9b (local, untuned) | cb050
read date(Dad; #1)
held when(#2; #3)

### qwen3.5:9b (local, untuned) | cb051
(no steps)

### qwen3.5:9b (local, untuned) | cb052
field(#1; walk distance)
days from(#2; today; yesterday)
each(#3; #1; #2)
read date(#4; #3)

### qwen3.5:9b (local, untuned) | cb053
count where(phone; disagree)
count where(watch; disagree)

### qwen3.5:9b (local, untuned) | cb054
group(overnight records; date people fell asleep)

### qwen3.5:9b (local, untuned) | cb055
(no steps)

### qwen3.5:9b (local, untuned) | cb056
(no steps)

### qwen3.5:9b (local, untuned) | cb057
ask(before sending; #1)
tell(#1; whoever runs this)
by(#2; Tuesday)

### qwen3.5:9b (local, untuned) | cb058
(no steps)

### qwen3.5:9b (local, untuned) | cb059
look up(rota; corrections)
held when(corrections; #1)

### qwen3.5:9b (local, untuned) | cb060
field(#1; fastest mile)
field(#2; fastest mile)
held when(#3; break)
as it was at(#4; #3)
days between(#5; #1; #6)

### qwen3.5:9b (local, untuned) | cb061
(no steps)

### qwen3.5:9b (local, untuned) | cb062
tell(healer #1; ping)
tell(healer #2; ping)
then(#1; #2)

### qwen3.5:9b (local, untuned) | cb063
is one of(one; stunned)
either(ping the reserve; tell the healer; #1)

### qwen3.5:9b (local, untuned) | cb064
do(board; publish)
each(hint; do both and wait(#1; #1))

### qwen3.5:9b (local, untuned) | cb065
undo(a new act that takes back(hint); kept beside it)

### qwen3.5:9b (local, untuned) | cb066
count where(players; won three games straight today)

### qwen3.5:9b (local, untuned) | cb067
(no steps)

### qwen3.5:9b (local, untuned) | cb068
(no steps)

### qwen3.5:9b (local, untuned) | cb069
(no steps)

### qwen3.5:9b (local, untuned) | cb070
group(players; present at the kill)
share out(loot; #1)
each pile(#1)
values of(#1)

### qwen3.5:9b (local, untuned) | cb071
(no steps)

### qwen3.5:9b (local, untuned) | cb072
each pile(splits; split)
look up(#1; best completed run)
is(#2; #1)

### qwen3.5:9b (local, untuned) | cb073
(no steps)

### qwen3.5:9b (local, untuned) | cb074
(no steps)

### qwen3.5:9b (local, untuned) | cb075
(no steps)

### qwen3.5:9b (local, untuned) | cb076
do(both and wait; alto part; melody)
by(#1; whoever runs this)

### qwen3.5:9b (local, untuned) | cb077
(no steps)

### qwen3.5:9b (local, untuned) | cb078
field(track; duration)
keep(track; duration is less than 4)
first n of(#1; 5)

### qwen3.5:9b (local, untuned) | cb079
(no steps)

### qwen3.5:9b (local, untuned) | cb080
do(#1; save a copy)
ahead of(#2; #3)
by(#4; clean up the vocals)

### qwen3.5:9b (local, untuned) | cb081
field(chorus; #1)
day before(#1)

### qwen3.5:9b (local, untuned) | cb082
(no steps)

### qwen3.5:9b (local, untuned) | cb083
(no steps)

### qwen3.5:9b (local, untuned) | cb084
(no steps)

### qwen3.5:9b (local, untuned) | cb085
(no steps)

### qwen3.5:9b (local, untuned) | cb086
remind(#1; practice)
held when(dinner; #2)
by(#3; weekdays)

### qwen3.5:9b (local, untuned) | cb087
is within(#1; #2; 20)
days after(#3; #4)
field(#5; #6)
read date(#7; #8)
day of month(#9; #10)
keep(#11; #12)

### qwen3.5:9b (local, untuned) | cb088
(no steps)

### qwen3.5:9b (local, untuned) | cb089
is one of(tape label; #1)
either(#1; sound; #2)

### qwen3.5:9b (local, untuned) | cb090
(no steps)

### qwen3.5:9b (local, untuned) | cb091
(no steps)

### qwen3.5:9b (local, untuned) | cb092
every(3 days from(sunrise); #1)
do(water; #1)
held when(#2; sunrise)

### qwen3.5:9b (local, untuned) | cb093
(no steps)

### qwen3.5:9b (local, untuned) | cb094
(no steps)

### qwen3.5:9b (local, untuned) | cb095
field(photos; date)
is before(#1; day of month(kids started school; 1))

### qwen3.5:9b (local, untuned) | cb096
not in(kids asked me not to share; #1)

### qwen3.5:9b (local, untuned) | cb097
share out(six servings; #1)
share out(ten servings; #2)
values of(#1)
divide each(#2; #3)
add up each(#4)

### qwen3.5:9b (local, untuned) | cb098
(no steps)

### qwen3.5:9b (local, untuned) | cb099
(no steps)

### qwen3.5:9b (local, untuned) | cb100
(no steps)

### qwen3.5:9b (local, untuned) | cb101
wait for(cat; dusk)

### qwen3.5:9b (local, untuned) | cb102
try each(my neighbour; #1; #2)
wait for(#1; 10)

### qwen3.5:9b (local, untuned) | cb103
field(board; length)
smallest of(#1)
count where(shelves; #2)

### qwen3.5:9b (local, untuned) | cb104
(no steps)

### qwen3.5:9b (local, untuned) | cg001
rows of file(till receipts; #1)
group(#1; pickup slot)
count each(#2)
in order of(#2; count each)
last n of(#1; 3)

### qwen3.5:9b (local, untuned) | cg002
group(slots; time)
in order of(#1; time)
earlier of(#2; #3)

### qwen3.5:9b (local, untuned) | cg003
count where(boxed orders; checked by me)
tell(Jo; #1)
by(#2; now)

### qwen3.5:9b (local, untuned) | cg004
field(archive; #1)
pair up(quotation; field)

### qwen3.5:9b (local, untuned) | cg005
(no steps)

### qwen3.5:9b (local, untuned) | cg006
(no steps)

### qwen3.5:9b (local, untuned) | cg007
is one of(Mo; away)
either(#1; #2; #3)
tell(shift lead; #4)
by(#5; file sheet)
ahead of(#6; #7)
do(initial sheet; #8)

### qwen3.5:9b (local, untuned) | cg008
in order of(exercises; shown)
do(#1)

### qwen3.5:9b (local, untuned) | cg009
tell(#1; me)
by(#2; Tuesday)

### qwen3.5:9b (local, untuned) | cg010
in order of(games we own; length)
last n of(#1; 2)
keep(#2; seats six without teams)

### qwen3.5:9b (local, untuned) | cg011
ask(#1; #2)
by(#3; #4)

### qwen3.5:9b (local, untuned) | cg012
do(#1; save)
with(#1; its {2} set to {3})

### qwen3.5:9b (local, untuned) | cg013
count where(alto notes; breathe)
when(tenor notes; last note)

### qwen3.5:9b (local, untuned) | cg014
tell(marks; #1)
with(#1; label set to "my suggestion")

### qwen3.5:9b (local, untuned) | cg015
field(wall repairs; #1)
field(painting; #2)
put together(#3; #4)
ahead of(#5; #6)
by(#7; two evenings)

### qwen3.5:9b (local, untuned) | cg016
is one of(landlord; patches)
keep(#1; photos)

### qwen3.5:9b (local, untuned) | cg017
do both and wait(message; #1; email)
message(#2; regulars)
by(#3; damaged jackets)
before(#4; rows of file; online)

### qwen3.5:9b (local, untuned) | cg018
wait for(they; 0)
held when(#1; #2)
by(#3; noon Friday)
with(#4; shelf price)
held when(#5; #6)
because(#7; #8)

### qwen3.5:9b (local, untuned) | cg019
rows of file(lab book; 1)
try each(#1; read cents; is within(0; 1))

### qwen3.5:9b (local, untuned) | cg020
(no steps)

### qwen3.5:9b (local, untuned) | cg021
pair up(new dog walkers; is one of(mentors))
lasting(#1; 2)

### qwen3.5:9b (local, untuned) | cg022
(no steps)

### qwen3.5:9b (local, untuned) | cg023
remind(patients; bring referral)
held when(#1; #2)
by(#3; #4)

### qwen3.5:9b (local, untuned) | cg024
try each(text; bounce)
held when(#1; #2)
then(#3; put together(patient; call list))

### qwen3.5:9b (local, untuned) | cg025
(no steps)

### qwen3.5:9b (local, untuned) | cg026
(no steps)

### qwen3.5:9b (local, untuned) | cg027
(no steps)

### qwen3.5:9b (local, untuned) | cg028
(no steps)

### qwen3.5:9b (local, untuned) | cg029
tell(dad; #1)
with(#2; 60)

### qwen3.5:9b (local, untuned) | cg030
share out(water bill; nights stayed)
each pile(rounded to(#1; 2))

### qwen3.5:9b (local, untuned) | cg031
(no steps)

### qwen3.5:9b (local, untuned) | cg032
(no steps)

### qwen3.5:9b (local, untuned) | cg033
held when(price; #1; call the peony cost an estimate)
wait for(#2; 10)

### qwen3.5:9b (local, untuned) | cg034
rows of file(checkout log; this term's)
count by(#1; mystery)
in order of(#2; count)
last n of(#3; 5)
values of(#4)

### qwen3.5:9b (local, untuned) | cg035
count where(renewals; different pupil takes the book)

### qwen3.5:9b (local, untuned) | cg036
field(north beds; #1)
tell(#2; Tuesday crew)
by(#3; water)
held when(#4; mulch goes down)

### qwen3.5:9b (local, untuned) | cg037
(no steps)

### qwen3.5:9b (local, untuned) | cg038
read date(#1; #2)
field(#3; #1)
is one of(#4; #3)
count where(#5; #6)
tell(#7; #8)
by(#9; #10)

### qwen3.5:9b (local, untuned) | cg039
(no steps)

### qwen3.5:9b (local, untuned) | cg040
in order of(hints; revealness)
first n of(#1; 1)
do(#2)
wait for(#3; 1)

### qwen3.5:9b (local, untuned) | cg041
(no steps)

### qwen3.5:9b (local, untuned) | cg042
count where(bass entrance; before)

### qwen3.5:9b (local, untuned) | cg043
(no steps)

### qwen3.5:9b (local, untuned) | cg044
(no steps)

### qwen3.5:9b (local, untuned) | cg045
(no steps)

### qwen3.5:9b (local, untuned) | cg046
(no steps)

### qwen3.5:9b (local, untuned) | cg047
group(repairs; promised pickup time)
count where(#1; is before (days after(#2; 2); now))

### qwen3.5:9b (local, untuned) | cg048
when(a part arrives; #1)
tell(the mechanic handling that bike; #1)

### qwen3.5:9b (local, untuned) | cg049
do both and wait(costume fittings; chorus rehearses)
each(#1; 10 minutes)
tell(each soloist; #2)
by(#3; #4)

### qwen3.5:9b (local, untuned) | cg050
(no steps)

### qwen3.5:9b (local, untuned) | cg051
do(draft a thank-you; #1)

### qwen3.5:9b (local, untuned) | cg052
wait for(gifts; finance confirms)
held when(finance confirms; #1; the note "gifts confirmed")
message(#2; director's name; email)

### qwen3.5:9b (local, untuned) | cg053
field(diary; nap)
field(diary; duration)

### qwen3.5:9b (local, untuned) | cg054
(no steps)

### qwen3.5:9b (local, untuned) | cg055
pair up(players; rating)
held when(pair up(#1; rating); not in(#2; siblings))

### qwen3.5:9b (local, untuned) | cg056
do(draw; #1)

### qwen3.5:9b (local, untuned) | cg057
(no steps)

### qwen3.5:9b (local, untuned) | cg058
(no steps)

### qwen3.5:9b (local, untuned) | cg059
look up(quantities; Gran's handwritten card)
each pile(#1; 6)
values of(#2)

### qwen3.5:9b (local, untuned) | cg060
rounded down to(onions; 0)

### qwen3.5:9b (local, untuned) | cg061
do(inspection list; new row with carton status set to dented)
when(delivery scan; finished)
tell(Mei; #1)

### qwen3.5:9b (local, untuned) | cg062
(no steps)

### qwen3.5:9b (local, untuned) | cg063
(no steps)

### qwen3.5:9b (local, untuned) | cg064
try each(#1; #2; #3)

### qwen3.5:9b (local, untuned) | cg065
rows of file(map; 1)
look up(weigh-in slips; crew)
group(#1; weight)
count each(#2)
in order of(#2; count)
last n of(#1; 3)

### qwen3.5:9b (local, untuned) | cg066
rounded down to(weighs; 0)
with(raw list; its rounding set to none)

### qwen3.5:9b (local, untuned) | cg067
message(note; my brother; ask(my brother; cover lunch))
by(#1; #2)

### qwen3.5:9b (local, untuned) | cg068
(no steps)

### qwen3.5:9b (local, untuned) | cg069
(no steps)

### qwen3.5:9b (local, untuned) | cg070
(no steps)

### qwen3.5:9b (local, untuned) | cg071
keys of(tuning)
held when(#1; buzzing)
count where(#2; #1 says yes to)

### qwen3.5:9b (local, untuned) | cg072
tell(Sam; #1)
by(#2; #3)

### qwen3.5:9b (local, untuned) | cg073
put together(labels in shed; #1)
new row(hallway; 1)
add up(#2)

### qwen3.5:9b (local, untuned) | cg074
(no steps)

### qwen3.5:9b (local, untuned) | cg075
new row(barista; first)
field(#1; weigh the beans)
held when(#2; before filling the hopper)
do both and wait(#3; #4)

### qwen3.5:9b (local, untuned) | cg076
(no steps)

### qwen3.5:9b (local, untuned) | cg077
(no steps)

### qwen3.5:9b (local, untuned) | cg078
look up(cuts; reporter)
held when(coach; clear her quote)
by(#1; #2)

### qwen3.5:9b (local, untuned) | cg079
(no steps)

### qwen3.5:9b (local, untuned) | cg080
try each(prompt; stall on a word)
held when(#1; #2)

### qwen3.5:9b (local, untuned) | cg081
message(Lee; ask(#1); whether he wants company)
by(Tuesday; #2)

### qwen3.5:9b (local, untuned) | cg082
held when(he asks me to leave sooner; #1)
lasting(#2; 20 minutes)
ahead of(#3; sooner)

### qwen3.5:9b (local, untuned) | cg083
group(players; runs)
in order of(#1; score)
last n of(#2; 2)
keys of(#3)

### qwen3.5:9b (local, untuned) | cg084
wait for(players; #1)
by(#2; Friday)
held when(#3; dispute a score)
tell(referee; #4)

### qwen3.5:9b (local, untuned) | cg085
(no steps)

### qwen3.5:9b (local, untuned) | cg086
do(both and wait; #1; #2)
#1: tell(conductor; pencil in new fingering)
#2: remind(me; erase new fingering)
by(#3; rehearsal)

### qwen3.5:9b (local, untuned) | cg087
(no steps)

### qwen3.5:9b (local, untuned) | cg088
ask(granddaughter; #1)
by(#2; first batch)

### qwen3.5:9b (local, untuned) | cg089
field(sketches; #1)
first of(#1)
look up(#2; flat rate)
tell(#3; #4)
field(revisions; #5)
count each(#6)
tell(#7; #8)

### qwen3.5:9b (local, untuned) | cg090
held when(client accepts the cover; #1)
field(#1; date)
days after(#2; 30)
tell(#1; #3)
by(#4; #5)

### qwen3.5:9b (local, untuned) | cg091
group(pupils; coach)
count each(#1)

### qwen3.5:9b (local, untuned) | cg092
count where(adults; present)

### qwen3.5:9b (local, untuned) | cg093
rows of file(door sheets; #1)
count where(#1; is before(last winter))

### qwen3.5:9b (local, untuned) | cg094
read cents(increase)
rounded to(#1; 0)
held when(refunds clear; #1) with its note(provisional)

### qwen3.5:9b (local, untuned) | cg095
message(venue; ask(accessible entrance; width))
with(#1; read cents)

### qwen3.5:9b (local, untuned) | cg096
ask(building manager; #3)

### qwen3.5:9b (local, untuned) | cg097
(no steps)

### qwen3.5:9b (local, untuned) | cg098
(no steps)

### qwen3.5:9b (local, untuned) | cg099
in order of(label's track sheet; edit length)
last n of(#1; 3)
keep(#2; is clean)

### qwen3.5:9b (local, untuned) | cg100
(no steps)

### qwen3.5:9b (local, untuned) | cg101
(no steps)

### qwen3.5:9b (local, untuned) | cg102
try each(person; wash)

### qwen3.5:9b (local, untuned) | cg103
rows of file(tally cards; Sunday)
group(#1; jars sold)
count each(#2)
in order of(#2; count each)
last n of(#1; 5)
values of(#1)

### qwen3.5:9b (local, untuned) | cg104
(no steps)

