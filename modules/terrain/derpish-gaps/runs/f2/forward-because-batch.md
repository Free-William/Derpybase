You write Derpish: a plain-English language of steps. Write the request below as Derpish steps, one per line, as word(input; input). Use ONLY the words in this list. An input is a name, a quoted value, a number, or an earlier step written #1, #2 ... Never invent a word. If any part of the request can't be said with these words, add a line `missing: <that part, in plain English>` for it.

Words:
- field: the {2} of {1}
- read date: {1} read as a day written {2}
- day before: the day before {1}
- later of: the later of {1} and {2}
- earlier of: the earlier of {1} and {2}
- days from: every day from {1} to {2}, both of them counted
- month of: the month that {1} is in
- week of: the Monday on or before {1}
- quarter of: the quarter of the year that {1} is in
- year of: the year that {1} is in
- day of month: day {2} of {1}
- each: {2} for each of {1}
- keep: those of {1} for which {2}
- put together: the lists in {1} joined into one, where two lists share a thing it is kept once
- without repeats: {1} with each thing kept just one time, earliest first
- count: how many there are in {1}
- group: {1} put into groups by {2}, earliest group first
- count each: how many there are in each group of {1}
- keys of: the names of the groups in {1}, earliest first
- is one of: whether {1} is one of {2}
- is empty: whether {1} is empty
- is: whether {1} is {2}
- not: the opposite of {1}
- either: {2} when {1}, and if not, {3}
- share out: {1} whole units (cents, boxes, hours...) shared out across {2} by their sizes: each gets its whole units, rounding down, then each unit left over goes to the next group, earliest first; a negative amount is shared as if it were not negative, then made negative again
- first group: all {2} cents given to the earliest group of {1}
- last group: all {2} cents given to the latest group of {1}
- always: yes, whatever {1} is
- read cents: {1} read as money in cents
- is before: whether {1} is before {2}
- held when: {2}, but held with the note {3} when {1}
- plus: {1} plus {2}
- minus: {1} minus {2}
- times: {1} times {2}
- smaller of: the smaller of {1} and {2}
- at least: whether {1} is at least {2}
- with: {1} with its {2} set to {3}
- new row: a row with only its {1} set to {2}
- ending of: the ending of {1} after its last dot
- total of: all the amounts in {1} added up
- rows of file: the rows in {1}, file {2}
- divided by: {1} divided by {2}
- add up each: the {2} of each group in {1}, added up
- divide each: each group of {1} divided by the same group of {2}
- each pile: {2} for each pile of {1}
- values of: the piles of {1}, in order
- add up: {1} all added up
- try each: each way in {1} tried on {2}, judged by {3}
- unsure as: unsure, of the kind {1} (missing, cannot judge, disagree, readings, late fix, worked out or guess): {2}
- your way: {2} done your way (summarize, explain, write, draw...), to {1}
- in order of: {1} in order of {2}
- first of: the first of {1}
- last of: the last of {1}
- newest of: the newest of {1} by {2}
- larger of: the larger of {1} and {2}
- both: both {1} and {2}
- any of: {1} or {2}
- out of: {1} out of {2}
- look up: what {1} keeps under {2}
- oldest of: the oldest of {1} by {2}
- count where: how many of {1} {2} says yes to
- any where: whether any of {1} gets a yes from {2}
- every where: whether every one of {1} gets a yes from {2}
- share where: the share of {1} that {2} says yes to
- average of: the average of {1}
- count by: how many of {1} there are by {2}
- count different: how many different things there are in {1}
- more than: whether {1} is more than {2}
- less than: whether {1} is less than {2}
- days between: how many days it is from {1} to {2}
- days after: the day {2} days after {1}
- smallest of: the smallest of {1}
- largest of: the largest of {1}
- first n of: the first {2} of {1}
- last n of: the last {2} of {1}
- rounded to: {1} rounded to {2} places, a half going away from zero
- is within: whether {1} is within {3} of {2}
- next after: the one after {2} in {1}, going round to the first after the last
- every nth: every one of {1} whose place is a whole times {2}
- as it was at: what {1} held at {2}: the latest one not after it
- up to n tries: {1} tried on {2} again and again, at most {3} times, until it is not held
- hand to: {2} given to {1} to do
- ask: {2} asked of {1}
- tell: {1} told {2}
- remind: {1} reminded of {2} on {3}
- wait for: {1} waited for, for {2} days at most, held if it does not come
- then: {1}, and after it, {2}, which waits for it
- every: {2} run every {1}
- when: {2} run when {1} happens
- by: {1} done by {2} at the latest
- because: {1}, done because {2}
- until: {2} done again and again until {1}
- came in time: what {1} waited for, or held if it took {2} days, longer than the wait allows
- do both and wait: {1} and {2} started at the same time, then a wait until both are done
- do: {1} done (publish, list, post, file...) by whoever runs this
- message: {2} sent to {1} by way of {3}
- days after within: whether {1} is on or after {2}, and at most {3} days after it
- not in: those of {1} that are not in {2}
- nearest of: the nearest of {1}, by the distance {2} gives
- rounded down to: {1} rounded down to {2} places
- rounded up to: {1} rounded up to {2} places
- pair up: {1} put into pairs that {2} says yes to, one left alone if the count is odd; held if no pairing fits
- lasting: {1}, which lasts for {2}
- ahead of: {1}, done {3} before {2}
- undo: a new act that takes back {1}, kept beside it; nothing is deleted

When the request gives a reason or purpose (because, so that, since), add a because() step for it.

Answer EACH numbered request below on its own, as if it were the only one.

[gm001] Every morning at 5 AM, cut off wholesale cafe orders, group them by delivery route, round sourdough loaves up to full trays of 12, and text the lead baker the bake sheet.
[gm002] If a regular cafe calls in late after 5 AM, add their order only if the oven schedule hasn't locked and the head baker approves; otherwise bump them to tomorrow's first truck.
[gm003] Keep yesterday's bake counts alongside today's so I can spot sudden jumps, and flag any order more than 40% higher than usual because cafes sometimes mistype a zero.
[gm004] If we cancel a late add-on after printing the sheet, don't erase it—keep the earlier sheet version and send the driver a quick correction text so nothing gets misloaded.
[gm005] At the end of each month, find the 15 slowest-moving lawn and garden items that have sat for over 60 days and mark them down 25%, rounded down to the nearest 99 cents.
[gm006] Skip anything from our local nursery supplier even if it's slow, and trust our handwritten receiving binder over the register system when the stock counts disagree.
[gm007] Don't print the clearance shelf tags until my floor supervisor looks over the list and signs off, because we've accidentally discounted special customer holds before.
[gm008] Once a customer approves the repair estimate, order the parts and reserve a lift bay at the same time, and only move the car onto the active board after both the parts arrive and a mechanic is free.
[gm009] If a parts supplier doesn't confirm shipping within two hours, try our backup jobber; if nobody has the part today, call the customer before 3 PM to warn them it'll be an overnight stay.
[gm010] Mark extended-warranty jobs as provisional until the warranty company sends an authorization number, and retry checking with them every morning for three days before escalating to the shop manager.
[gm011] Every Tuesday afternoon, gather customer special-order slips, check our main distributor first and fall back to the indie press catalog if it's out of stock, then email customers whose books won't arrive within two weeks.
[gm012] Hold prepaid orders in the back cabinet under Maya's name, and if a customer hasn't picked up a book after 30 days, remind them twice a week apart before putting it back on the floor.
[gm013] Every Friday at 4 PM, total each crew's hours rounded to the nearest quarter-hour, add any mulch or sod receipts from the truck envelopes, and draft invoices for commercial properties first.
[gm014] If a property manager disputed a visit last week, hold their invoice out of the batch until I check the before-and-after photos so we don't sour the relationship.
[gm015] Compare this month's whole-bean pounds ordered by each cafe against their three-month average, pick the top 5 accounts that dropped the most, and ask our sales rep to check in with them.
[gm016] Ignore seasonal drops for cafes that told us they close for winter break, and treat any weirdly small order as a possible switch to another roaster rather than a confirmed cancellation.
[gm017] Two days before each grooming appointment, text the pet owner to confirm and verify their dog's rabies shot is current; if they don't reply within 24 hours, call them once before opening the slot to the waitlist.
[gm018] For big nervous dogs that need extra patience, assign them only to Carla and never double-book her afternoon, because rushing them stresses out the whole salon.
[gm019] When a rush flyer job comes in, have design check the bleed margins first, wait for the client to sign off on the proof, and only then send it to the press queue.
[gm020] If the client asks for edits after approving the proof, save the previous proof as a numbered revision and recalculate the delivery promise based on current press availability rather than keeping the old deadline.
[gm021] Track every student's signed permission slip, medical form, and $15 bus fee separately, and don't mark a student cleared for the wetlands trip until all three are turned in.
[gm022] Three days before the trip, send a reminder home to families missing any piece, unless the student is on the fee-waiver list from the counselor's office—in that case skip the payment reminder.
[gm023] If the school nurse says a student's allergy paperwork is still pending, keep them on the tentative bus roster rather than dropping them, so we don't leave a kid out by mistake.
[gm024] On the morning of the trip, match the attendance office's absence sheet against my clipboard first, then hand the final headcount to the bus driver before we pull out.
[gm025] Every Friday afternoon, pull students who missed three or more unexcused days in the past four weeks, rank them by most absences first, and assign the top 10 to our counselors for family outreach.
[gm026] Compare each student's absences this month against last month so we can praise kids who improved, and don't count excused clinic visits even if a teacher forgot to update their homeroom sheet.
[gm027] If a counselor can't reach a parent on the first phone call, try twice more at different times of day before switching to a mailed letter home.
[gm028] Every Monday morning, list books more than two weeks overdue by classroom, give each homeroom teacher a gentle slip for kids to check their backpacks, and wait a week before emailing parents.
[gm029] If a book is marked lost and the family pays for it, let me reverse the charge cleanly if the book turns up under a bed later in the semester.
[gm030] Keep track of books that are kind of beat up versus truly ruined so I can decide during summer inventory which ones to mend and which to replace.
[gm031] Pair struggling math students with high school volunteer tutors who are free on the same afternoon, prioritizing 8th graders preparing for placement exams first.
[gm032] If a tutor cancels before noon, reassign their student to our standby room aide; if they cancel after noon, text the parent right away in case they want to pick their child up early.
[gm033] Before a grad student borrows a calibrated balance or pH meter, check that their safety training hasn't expired and require their advisor's sign-off for any loan longer than 48 hours.
[gm034] Log the calibration reading at checkout and again at return so we can spot instrument drift, rounding weight checks to the nearest tenth of a milligram.
[gm035] Collect senior portraits from the studio feed first, fall back to family-submitted photos if the studio didn't photograph them, and flag any blurry or awkwardly cropped shots for the photo editor to review.
[gm036] Don't lock the senior page spread until both the student confirms the spelling of their name and the front office verifies they're actually on the graduating list.
[gm037] Every morning by 7:30 AM, match the day's lunch menu against the nurse's official allergy list—not the parent portal notes—and prepare labeled alternative trays for every affected student.
[gm038] If a supplier swaps in a substitute bread brand at delivery, pause serving it immediately until the kitchen lead checks the ingredient label and clears it, so nobody has a reaction.
[gm039] Every Wednesday and Saturday morning, weigh incoming grocery rescue crates in pounds, sort perishables ahead of shelf-stable boxes, and put anything expiring within two days at the front of the line.
[gm040] If the cold-truck driver is running more than 30 minutes late, text our morning volunteers to push setup back so people aren't standing around in the cold.
[gm041] Estimate household boxes using last month's turnout plus a rough 15% cushion, and mark that number tentative until check-in closes at 10 AM.
[gm042] After distribution, compare what was left over against what we received so our buyer knows which bulk items to trim next week, and keep our board treasurer's poundage tally separate from our rough dock count.
[gm043] When a foster dog is cleared medically by the vet and passes its behavior check with our trainer, open the adoption listing and notify the top 3 approved applicants on the waitlist.
[gm044] Give the first applicant 24 hours to reply and schedule a meet-and-greet; if they don't answer after one reminder text, move down to the next person on the list.
[gm045] If an adoption falls through during the two-week trial home stay, reopen the dog's earlier profile with its foster notes intact instead of starting from scratch.
[gm046] Members can borrow up to 5 tools for 7 days; when a power tool comes back, put it on the inspection bench first and don't return it to the shelf until a shop volunteer checks the cord and blade.
[gm047] If someone returns a tool late, waive the $1-a-day fee automatically the first time, and send a friendly reminder every three days up to three times before pausing their borrowing privileges.
[gm048] Flag tools that feel sketchy or get frequent complaints even if they pass a quick glance, because keeping neighbors safe matters more than keeping shelves full.
[gm049] Ten days before each quarterly grant deadline, pull expenses tagged to that program from our bookkeeping ledger rather than staff spreadsheets, and round grant budget totals to the nearest whole dollar.
[gm050] Have the program director review the narrative and the finance lead verify the numbers in parallel, and don't submit the packet until the executive director signs off on both.
[gm051] Every February 1, email returning gardeners to renew their plots by March 1; if a gardener hasn't logged their 6 volunteer workday hours from last year, hold their renewal for board review.
[gm052] Any unclaimed plots after March 1 go to the waitlist in sign-up order, with priority given to seniors who need raised accessible beds.
[gm053] Whenever a severe storm watch is issued, text our certified chainsaw and generator volunteers to ask who's available for 4-hour shifts, and build a tentative roster as replies come in.
[gm054] Never send a solo volunteer to a flooded street—pair every driver with a spotter, and let the shift lead override a pairing if road conditions change suddenly.
[gm055] Every Friday, find new donations from the past week, pull out the top 10 gifts and any first-time donors who gave a generous amount, and assign them handwritten thank-you cards from board members.
[gm056] Check whether a donor's total giving this year is higher or lower than last year before drafting the note, so our board members thank loyal supporters appropriately.
[gm057] As lab results come in from the reference lab, sort urgent abnormal values to the top, route them straight to the ordering doctor first, and hold routine normal labs for our afternoon patient calls.
[gm058] If the ordering doctor is off shift and hasn't reviewed an urgent result within two hours, escalate it to the on-call physician so nothing waits overnight.
[gm059] When calling a patient with follow-up instructions, try up to three times over two days; if they still don't answer, send a certified letter and note that delivery is unconfirmed.
[gm060] If the lab later issues a corrected report, keep the original result visible in the chart alongside the amendment and alert the doctor immediately about what changed.
[gm061] Two days after each knee-rehab visit, text the patient to ask how their pain level compares to their session baseline and whether they've done their stretches.
[gm062] If they report sharp swelling or pain jumping by more than 3 points, flag me before their next appointment so I can adjust their plan instead of letting them push through it.
[gm063] Don't pause their regular check-in reminders unless I approve it, even if they skip answering once—just default to nudging them again the next evening.
[gm064] Five days before a patient's monthly refill bundle is due, check their insurance coverage and our shelf stock at the same time, and only queue the fill if both clear.
[gm065] If a doctor's e-prescription conflicts with the discharge list from the hospital, treat the newer hospital discharge summary as provisional until my tech calls the prescriber to confirm.
[gm066] Every month, find patients who are more than six months past their last cleaning, text the ones who prefer texts and mail postcards to everyone else, starting with patients whose insurance resets in December.
[gm067] When a same-day hygiene slot opens up, pull the top 5 flexible waitlist patients who live nearby and offer it one by one until someone grabs it.
[gm068] At each morning visit, have the aide check the pillbox against the printed care sheet, record blood pressure and weight in pounds rounded to one decimal place, and flag any missed evening doses.
[gm069] If a client's weight jumps by more than 3 pounds in two days compared to earlier this week, call the family caregiver and the visiting nurse right away so we catch fluid buildup early.
[gm070] Eight weeks after a whole-blood donor's last successful donation, invite them to book at the next neighborhood drive, unless they were deferred for low iron—in that case wait until the nurse clears them.
[gm071] If we need to cancel a drive because of snow, roll back every confirmed appointment cleanly, notify donors right away, and offer them first pick at the rescheduled date.
[gm072] Twice a day at 8 AM and 4 PM, log the vaccine fridge temperature in Celsius from the digital probe—not the door dial—and alert the clinic manager immediately if it drifts outside 2 to 8 degrees.
[gm073] If there's an out-of-range reading, quarantine the vaccines as uncertain until the state health department advises whether the batch is still usable, rather than throwing them out prematurely.
[gm074] Every Tuesday night, ping the group chat to check who can make Sunday's game; if at least 4 of our 5 players confirm by Thursday noon, lock in the session, otherwise fall back to a board game night.
[gm075] When we split treasure after a dungeon, divide gold coins evenly and round down to whole gold pieces, putting the leftover copper into the party fund so nobody argues over pennies.
[gm076] Track who holds each magic item using my GM notebook as the tiebreaker if players' character sheets disagree, and mark unappraised items as rough guesses until the wizard identifies them.
[gm077] If we retcon a bad combat ruling at the start of the next session, let me roll back everyone's hit points and spell slots to the end of the previous night cleanly.
[gm078] Close registration 15 minutes before Round 1, run all four tables at the same time for 45 minutes, and don't post Round 2 pairings until every table turns in its signed score slip.
[gm079] Rank players by total wins first and point margin second, and advance the top 8 to the knockout bracket—if there's still a tie for 8th, use head-to-head results as the fallback.
[gm080] If a player reports a scoring mistake before the next round starts, let the head judge fix the slip and recalculate the standings while keeping a record of the original score.
[gm081] After Thursday night bowling, compute each bowler's handicap as 90% of the difference between 220 and their season average, rounded down to a whole pin, and show how much each bowler's average moved since last week.
[gm082] For brand-new subs who don't have nine games yet, use a provisional average from their first night and mark their scores tentative until the league president checks them.
[gm083] Every Monday, invite raiders who signed up by Sunday midnight, prioritizing people who sat on the bench last week so everyone gets fair playtime, and fill missing healer spots before extra damage dealers.
[gm084] If someone hasn't confirmed 30 minutes before raid start, ping them twice five minutes apart before pulling in a standby player from the guild list.
[gm085] Every Wednesday, assign a center referee and two assistant referees to every Saturday match, making sure no teen ref is assigned to their own sibling's team or a game above their certification level.
[gm086] If a field gets rained out on Saturday morning, notify both coaches and all three refs at once, and mark those matches as needing makeup dates rather than forfeits.
[gm087] After three swiss rounds, award booster packs to the top 4 finishers and anyone who went undefeated, rounding store-credit conversions to the nearest 50 cents.
[gm088] Keep casual players paired gently in the first round if possible, and let players undo a mistaken drop from the event if they tell me before the next round pairs.
[gm089] Between each round, tally answer sheets in order, double the score on each team's chosen joker round, and read out the top 3 teams so the room stays competitive.
[gm090] If a team writes an answer that's close enough to debate, hold their point as provisional while I check my reference card—and my answer sheet beats Wikipedia if a table argues.
[gm091] Before band camp starts, check out one uniform and one school-owned instrument per student, have a parent co-sign the care agreement, and don't issue marching shoes until the student's sizing is verified.
[gm092] If a horn comes back dented after a Friday game, log it for the repair shop first and issue a loaner from the backup rack so the student doesn't miss Monday rehearsal.
[gm093] Track uniform dry-cleaning batches by garment tag rather than student name in case kids swap jackets, and remind section leaders every Thursday to collect missing plumes.
[gm094] At the end of the season, compare returned gear against the August checkout sheet and flag anything worn out or missing before releasing senior clearance forms.
[gm095] Six weeks before each wedding, ask the couple for their processional song choices and confirm whether they want outdoor amplification; if they haven't replied in ten days, follow up once a week.
[gm096] Have our arranger transcribe any custom pop song while our cellist checks the venue's shade and power setup, and lock the gig sheet only when both are done.
[gm097] If the couple changes their aisle song in the final week, keep the previous setlist version handy in case they change their mind back at rehearsal, and default to our classic Pachelbel arrangement if the new sheet music isn't ready.
[gm098] Track weekly rehearsal attendance by voice part, and two weeks before the concert check who missed more than three rehearsals so section leaders can run catch-up sessions with them.
[gm099] Mark singers who said they might travel on concert weekend as tentative so I know whether our tenor section is actually thin before recruiting a ringer.
[gm100] Hold a studio booking as tentative until the band pays a 50% deposit within 48 hours; if they miss the deposit window, release the room and notify the next artist who asked for that weekend.
[gm101] Bill studio time rounded up to the nearest half-hour, and keep numbered mix versions every time the band requests tweaks so we can always go back to an earlier vocal balance.
[gm102] Every Sunday evening, text parents a reminder of the week's lesson times; if a family cancels at least 24 hours ahead, grant a makeup credit valid for 60 days, otherwise charge the regular lesson.
[gm103] Skip the strict 24-hour rule when a child wakes up sick, and compare each student's practice minutes this week against last week before picking recital pieces.
[gm104] Schedule load-in at 5 PM, run soundcheck from headliner down to opener in reverse order, and don't open the front doors until both the sound engineer and the door manager give the thumbs-up.
[gm105] At midnight, settle band payouts using the ticket scanner count first and the cash drawer tally only for walk-ups, rounding each band's split to the nearest whole dollar.
[gm106] Every Monday morning, tally DJ play logs from the past seven days, rank the top 30 albums to submit to the college chart, and highlight the biggest climbers compared to last week.
[gm107] Exclude any track marked explicit during daytime hours, and if a DJ forgot to log a set in the booth binder, treat the streaming log as the fallback source.
[gm108] Every morning at 6:30 AM, water the raised beds for 20 minutes unless my backyard rain gauge measured more than half an inch of rain in the last 24 hours—trust the gauge over the weather app.
[gm109] During heat waves when it's super hot, add an evening misting for the lettuce seedlings and remind me to pull the shade cloth over them before lunch.
[gm110] Count back six weeks from our average last frost date to start tomato seeds indoors, keeping the planting-out date tentative until the ten-day forecast looks safe.
[gm111] Log weekly harvest weights in ounces and compare this summer's tomato yield against last year's so I know which varieties are actually worth planting again.
[gm112] On the first of every month, split the electric, gas, and internet bills evenly across all four roommates rounded up to the nearest cent, and text everyone what they owe Alex.
[gm113] Rotate kitchen deep-cleaning every Sunday among whoever is home that weekend; if someone is out of town, skip them this week and put them first in line next Sunday.
[gm114] If a roommate hasn't paid their utility share after five days, nudge them gently every two days—and if someone accidentally logs a grocery receipt twice, let them undo it cleanly without messing up everyone's totals.
[gm115] Every Thursday night, check what's left in the fridge first, plan five quick weeknight dinners around what needs to be used up, and text my partner the grocery list before Friday's store run.
[gm116] Keep peanut-free snacks on the default list for school lunches, and don't add expensive specialty ingredients unless both of us agree it's for a weekend meal.
[gm117] Collect at least three written bids for the kitchen cabinets, rank them by total cost after checking whether demolition and haul-away are included, and hold off hiring anyone until our references call back.
[gm118] Wait for both the plumber's rough-in inspection and the electrician's permit sign-off before letting the drywall crew close the walls, because tearing it back open would cost a fortune.
[gm119] Twice a year in April and October, schedule gutter cleaning, furnace filter swaps, and smoke detector battery checks, splitting the visits between me and my brother so Dad doesn't climb any ladders.
[gm120] If the handyman doesn't confirm our appointment within three days, retry once and then fall back to our neighborhood backup guy, and text Dad the evening before so he expects someone at the door.
[gm121] One week before we fly out, confirm our cat sitter's keys and feeding schedule while my spouse pauses the mail and checks everyone's passports, and remind us two nights before to charge all the travel gear.
[gm122] If our flight time shifts, update the airport shuttle pickup first and hold the sitter's return date as tentative until the airline sends a confirmed itinerary.
[gm123] Remind me to book an oil change every 5,000 miles or every six months, whichever comes first, using the car's odometer reading rather than my trip-tracking app estimate.
[gm124] Compare my fuel efficiency in miles per gallon against my winter and summer averages, and flag any drop of more than 10% so I remember to check tire pressure or air filters before a road trip.
