### claude-haiku-c | gm063
Original: Don't pause their regular check-in reminders unless I approve it, even if they skip answering once—just default to nudging them again the next evening.
Restated: Only pause the check-in reminders if the owner approves it; otherwise remind again a day after a missed check-in.
Points:
e1: Require therapist approval before pausing a patient's regular check-in reminders
e2: Default to keeping check-in reminders active even after one skipped reply
e3: Re-nudge a non-responding patient the next evening

### claude-haiku-c | gm064
Original: Five days before a patient's monthly refill bundle is due, check their insurance coverage and our shelf stock at the same time, and only queue the fill if both clear.
Restated: Five days before a refill is due, queue the refill only if insurance coverage is clear and the item is in stock; otherwise hold it.
Points:
e1: Begin monthly refill-bundle checks five days before the due date
e2: Check insurance coverage and shelf stock in parallel and join before queueing
e3: Only queue the refill fill once both insurance and stock checks clear

### claude-haiku-c | gm065
Original: If a doctor's e-prescription conflicts with the discharge list from the hospital, treat the newer hospital discharge summary as provisional until my tech calls the prescriber to confirm.
Restated: Use the newest prescription record, but if the prescriber hasn't confirmed, use the hospital discharge summary as provisional until the tech calls the prescriber.
Points:
e1: Recognize conflicts between the doctor's e-prescription and the hospital discharge list
e2: Treat the newer hospital discharge summary as provisional rather than final
e3: Assign verification calling to the pharmacy technician
e4: Have the technician call the prescriber to confirm the right medication list

### claude-haiku-c | gm066
Original: Every month, find patients who are more than six months past their last cleaning, text the ones who prefer texts and mail postcards to everyone else, starting with patients whose insurance resets in December.
Restated: Every month, find patients more than 6 months past their cleaning, ordered by insurance reset month, and text the ones who prefer texts a recall reminder and mail the rest a postcard.
Points:
e1: Run the hygiene recall outreach every month
e2: Select patients more than six months past their last cleaning
e3: Text patients who prefer texts and mail postcards to everyone else
e4: Default to mailed postcards when text preference is not set, starting with December insurance resets

### claude-haiku-c | gm067
Original: When a same-day hygiene slot opens up, pull the top 5 flexible waitlist patients who live nearby and offer it one by one until someone grabs it.
Restated: Offer a same-day slot to the first 5 flexible, nearby waitlist patients, trying each in turn until someone accepts.
Points:
e1: Trigger waitlist filling whenever a same-day hygiene slot opens up
e2: Pull the top 5 flexible waitlist patients
e3: Define what counts as flexible and living nearby
e4: Offer the slot sequentially one by one until someone accepts

### claude-haiku-c | gm068
Original: At each morning visit, have the aide check the pillbox against the printed care sheet, record blood pressure and weight in pounds rounded to one decimal place, and flag any missed evening doses.
Restated: At each morning visit, check the pillbox against the printed care sheet, round the weight to one decimal, and tell the nurse about any missed evening doses.
Points:
e1: Have the home health aide perform the morning pillbox and vitals check
e2: Check the pillbox against the printed care sheet before logging vitals and missed doses
e3: Record client weight in pounds rounded to one decimal place
e4: Flag any missed evening medication doses

### claude-haiku-c | gm069
Original: If a client's weight jumps by more than 3 pounds in two days compared to earlier this week, call the family caregiver and the visiting nurse right away so we catch fluid buildup early.
Restated: If a client's weight changes by more than 3 in two days, phone the family caregiver and the visiting nurse with a weight jump alert.
Points:
e1: Detect a client weight increase of more than 3 pounds compared to earlier in the week
e2: Evaluate the weight jump specifically across a two-day span
e3: Call both the family caregiver and the visiting nurse right away
e4: Alert immediately so the team catches fluid buildup early

### claude-haiku-c | gm070
Original: Eight weeks after a whole-blood donor's last successful donation, invite them to book at the next neighborhood drive, unless they were deferred for low iron—in that case wait until the nurse clears them.
Restated: Invite a donor to book at the next neighborhood drive 56 days after their last donation, but if they're deferred for low iron, wait until the nurse clears them.
Points:
e1: Wait eight weeks after a donor's last successful whole-blood donation before inviting them
e2: Invite eligible donors to book at the next neighborhood blood drive
e3: Exclude donors deferred for low iron from automatic invitations
e4: Gate re-inviting deferred donors on clearance from a nurse

### claude-haiku-c | gm071
Original: If we need to cancel a drive because of snow, roll back every confirmed appointment cleanly, notify donors right away, and offer them first pick at the rescheduled date.
Restated: If the drive is cancelled, undo all the confirmed appointments and text the donors that they get first pick at the rescheduled date.
Points:
e1: Trigger snow-cancellation handling when a blood drive must be called off
e2: Roll back every confirmed appointment cleanly without leaving stale bookings
e3: Notify affected donors right away and offer first pick at the rescheduled drive

### claude-haiku-c | gm072
Original: Twice a day at 8 AM and 4 PM, log the vaccine fridge temperature in Celsius from the digital probe—not the door dial—and alert the clinic manager immediately if it drifts outside 2 to 8 degrees.
Restated: At 8 AM and 4 PM, log the fridge temperature in Celsius from the digital probe, and tell the clinic manager if it falls outside 3 to 5 degrees.
Points:
e1: Log vaccine fridge temperature twice daily at 8 AM and 4 PM
e2: Record temperature specifically in degrees Celsius
e3: Use the digital probe reading rather than the door dial as the authoritative source
e4: Alert the clinic manager immediately if temperature drifts outside 2 to 8 degrees

### claude-haiku-c | gm073
Original: If there's an out-of-range reading, quarantine the vaccines as uncertain until the state health department advises whether the batch is still usable, rather than throwing them out prematurely.
Restated: If a temperature reading is out of range, quarantine the vaccines and treat it as uncertain until the state health department advises.
Points:
e1: Quarantine vaccines whenever an out-of-range temperature reading occurs
e2: Mark quarantined vaccine batches as uncertain usability rather than spoiled
e3: Wait for state health department guidance before deciding disposal or use
e4: Quarantine instead of discarding so usable vaccines are not thrown out prematurely

### claude-haiku-c | gm074
Original: Every Tuesday night, ping the group chat to check who can make Sunday's game; if at least 4 of our 5 players confirm by Thursday noon, lock in the session, otherwise fall back to a board game night.
Restated: Every Tuesday night, ask the group chat who can make Sunday's game; if at least 4 players confirm, lock in the session, otherwise fall back to board game night.
Points:
e1: Ping the tabletop group chat every Tuesday night for Sunday attendance
e2: Ask players in the group chat to confirm attendance
e3: Require at least 4 of 5 player confirmations by Thursday noon
e4: Fall back to a board game night if quorum is not met

### claude-haiku-c | gm075
Original: When we split treasure after a dungeon, divide gold coins evenly and round down to whole gold pieces, putting the leftover copper into the party fund so nobody argues over pennies.
Restated: Split the gold coins among the party members and put the leftover copper into the party fund.
Points:
e1: Divide gold evenly and round each player's share down to whole gold pieces
e2: Route leftover copper change into the shared party fund by default
e3: Put remainder into the party fund so players do not argue over pennies

### claude-haiku-c | gm076
Original: Track who holds each magic item using my GM notebook as the tiebreaker if players' character sheets disagree, and mark unappraised items as rough guesses until the wizard identifies them.
Restated: If the character sheets agree, use the character sheet holder for who has an item, otherwise use the GM notebook; if an item isn't appraised, mark the holder as a guess.
Points:
e1: Use the GM notebook as the tiebreaker when player character sheets disagree on item ownership
e2: Mark unappraised magic items as rough guesses until identified
e3: Wait for the party wizard to identify unappraised items

### claude-haiku-c | gm077
Original: If we retcon a bad combat ruling at the start of the next session, let me roll back everyone's hit points and spell slots to the end of the previous night cleanly.
Restated: Restore each player's state to how it was at the end of the previous night.
Points:
e1: Allow rollback when the group agrees to retcon a bad combat ruling at the next session
e2: Restore every character's hit points and spell slots cleanly to the end of the prior session

### claude-haiku-c | gm078
Original: Close registration 15 minutes before Round 1, run all four tables at the same time for 45 minutes, and don't post Round 2 pairings until every table turns in its signed score slip.
Restated: Close registration 15 minutes before Round 1, and hold the Round 2 pairings until every table's score slip is signed.
Points:
e1: Close registration 15 minutes before Round 1 and cap round play at 45 minutes
e2: Run all four tournament tables in parallel and join when every table finishes
e3: Require a signed score slip from every table before advancing
e4: Post Round 2 pairings only after all Round 1 signed slips are collected

### claude-haiku-c | gm079
Original: Rank players by total wins first and point margin second, and advance the top 8 to the knockout bracket—if there's still a tie for 8th, use head-to-head results as the fallback.
Restated: Take the top 8 players by total wins; if there's a tie for 8th, use the head-to-head results.
Points:
e1: Rank players by total wins first, point margin second, and advance the top 8
e2: Use head-to-head results as the tiebreaker fallback for 8th place

### claude-haiku-c | gm080
Original: If a player reports a scoring mistake before the next round starts, let the head judge fix the slip and recalculate the standings while keeping a record of the original score.
Restated: Have the head judge fix the score slip, undo the original slip, and recalculate the standings.
Points:
e1: Allow score corrections only if reported before the next round starts
e2: Restrict score-slip fixes to the head judge
e3: Recalculate standings after a fix while preserving a record of the original score

### claude-haiku-c | gm081
Original: After Thursday night bowling, compute each bowler's handicap as 90% of the difference between 220 and their season average, rounded down to a whole pin, and show how much each bowler's average moved since last week.
Restated: Each Thursday night, work out each bowler's handicap as 90% of (220 minus their season average), rounded down, and show how each bowler's average changed since last week.
Points:
e1: Recompute bowling handicaps after Thursday night league play
e2: Calculate handicap as 90% of (220 minus season average) rounded down to a whole pin
e3: Display how much each bowler's average changed since the previous week

### claude-haiku-c | gm082
Original: For brand-new subs who don't have nine games yet, use a provisional average from their first night and mark their scores tentative until the league president checks them.
Restated: For bowlers with fewer than 9 games, use their first-night average as a provisional average, otherwise the season average, and keep scores tentative until the league president checks.
Points:
e1: Apply provisional rules to brand-new substitutes with fewer than nine games bowled
e2: Assign a provisional first-night average and mark scores tentative
e3: Keep substitute scores tentative until checked by the league president

### claude-haiku-c | gm083
Original: Every Monday, invite raiders who signed up by Sunday midnight, prioritizing people who sat on the bench last week so everyone gets fair playtime, and fill missing healer spots before extra damage dealers.
Restated: Take the sign-ups from before Sunday midnight, put the people who sat out last week together with them, and send each raider a raid invite.
Points:
e1: Send raid invitations every Monday
e2: Include only raiders who signed up by Sunday midnight
e3: Prioritize previously benched players and fill healer slots before extra damage dealers
e4: Rotate benched players in first so everyone gets fair playtime

### claude-haiku-c | gm084
Original: If someone hasn't confirmed 30 minutes before raid start, ping them twice five minutes apart before pulling in a standby player from the guild list.
Restated: Message each player to confirm the raid, trying up to twice; if they confirm the raid goes ahead, otherwise give the slot to the first person on the guild list.
Points:
e1: Check confirmation status 30 minutes before raid start
e2: Ping unconfirmed players twice, five minutes apart
e3: Send direct pings to unconfirmed raiders
e4: Pull a standby player from the guild list as fallback if pings go unanswered

### claude-haiku-c | gm085
Original: Every Wednesday, assign a center referee and two assistant referees to every Saturday match, making sure no teen ref is assigned to their own sibling's team or a game above their certification level.
Restated: Every Wednesday, assign each Saturday match a center referee, picking the first ref who doesn't have a sibling on the team.
Points:
e1: Assign Saturday match referees every Wednesday
e2: Assign one center referee and two assistant referees per match
e3: Prevent assigning teen refs to a sibling's team or a match above their certification level

### claude-haiku-c | gm086
Original: If a field gets rained out on Saturday morning, notify both coaches and all three refs at once, and mark those matches as needing makeup dates rather than forfeits.
Restated: For rained-out matches, mark them as needing a makeup date and text the coaches and refs that they were rained out, not forfeited.
Points:
e1: Trigger rainout handling if a field closes on Saturday morning
e2: Notify both coaches and all three referees simultaneously on a rainout
e3: Mark rained-out matches as needing makeup dates rather than finalized forfeits

### claude-haiku-c | gm087
Original: After three swiss rounds, award booster packs to the top 4 finishers and anyone who went undefeated, rounding store-credit conversions to the nearest 50 cents.
Restated: After 3 Swiss rounds, take the top 4 players by standing, plus anyone with zero losses.
Points:
e1: Award prizes only after all three swiss rounds finish
e2: Award booster packs to the top 4 finishers plus any undefeated player
e3: Round store-credit conversions to the nearest 50 cents

### claude-haiku-c | gm088
Original: Keep casual players paired gently in the first round if possible, and let players undo a mistaken drop from the event if they tell me before the next round pairs.
Restated: Pair casual players with players of close skill, and if someone tells me before the next pairing, undo their mistaken drop.
Points:
e1: Settle what counts as a casual player and a gentle first-round pairing
e2: Allow undoing a drop only if the player asks before the next round pairs
e3: Reverse a mistaken player drop cleanly so they re-enter pairings

### claude-haiku-c | gm089
Original: Between each round, tally answer sheets in order, double the score on each team's chosen joker round, and read out the top 3 teams so the room stays competitive.
Restated: Double a team's score if they chose the joker round, announce the top 3 teams between rounds.
Points:
e1: Tally trivia answer sheets in round order between rounds
e2: Double the points on each team's selected joker round
e3: Announce the top 3 teams on the leaderboard
e4: Read out the top 3 teams specifically to keep the room competitive

### claude-haiku-c | gm090
Original: If a team writes an answer that's close enough to debate, hold their point as provisional while I check my reference card—and my answer sheet beats Wikipedia if a table argues.
Restated: If a team's answer is close enough, award the point only provisionally while I check my reference card; if a table argues, the answer sheet wins over the reference card.
Points:
e1: Judge whether a team's answer is close enough to debate
e2: Hold debated points as provisional while verifying
e3: Treat the host's reference answer sheet as authoritative over Wikipedia

### claude-haiku-c | gm091
Original: Before band camp starts, check out one uniform and one school-owned instrument per student, have a parent co-sign the care agreement, and don't issue marching shoes until the student's sizing is verified.
Restated: Check out one uniform and one school-owned instrument to each student, but hold the instrument until a parent co-signs and hold the marching shoes until sizing is verified.
Points:
e1: Complete uniform and instrument checkout before band camp starts
e2: Require a parent co-signature on the care agreement and verified sizing before issuing shoes
e3: Assign care-agreement co-signing to a parent

### claude-haiku-c | gm092
Original: If a horn comes back dented after a Friday game, log it for the repair shop first and issue a loaner from the backup rack so the student doesn't miss Monday rehearsal.
Restated: If a horn is dented, log it for the repair shop and give the student a loaner from the backup rack.
Points:
e1: Trigger repair-and-loaner handling if a horn returns dented after a Friday game
e2: Log the damaged horn for the repair shop before issuing a replacement
e3: Issue a loaner instrument from the backup rack as the fallback
e4: Provide a loaner promptly so the student does not miss Monday rehearsal

### claude-haiku-c | gm093
Original: Track uniform dry-cleaning batches by garment tag rather than student name in case kids swap jackets, and remind section leaders every Thursday to collect missing plumes.
Restated: Track the uniform batch by garment tag, and every Thursday remind the section leaders to collect missing plumes.
Points:
e1: Track dry-cleaning batches by garment tag ID rather than student name
e2: Send plume-collection reminders every Thursday
e3: Assign missing-plume collection to section leaders
e4: Remind section leaders weekly to gather missing plumes

### claude-haiku-c | gm094
Original: At the end of the season, compare returned gear against the August checkout sheet and flag anything worn out or missing before releasing senior clearance forms.
Restated: Compare returned gear against the August checkout sheet, and hold the senior clearance forms if any gear is flagged as worn or missing.
Points:
e1: Compare end-of-season returned gear against the August checkout sheet
e2: Define what degree of wear counts as worn out versus normal use
e3: Hold senior clearance forms until missing or worn-out gear is resolved

### claude-haiku-c | gm095
Original: Six weeks before each wedding, ask the couple for their processional song choices and confirm whether they want outdoor amplification; if they haven't replied in ten days, follow up once a week.
Restated: Six weeks before the wedding, text the couple about processional songs and outdoor amplification, wait 10 days for a reply, then remind them weekly if they haven't answered.
Points:
e1: Send song and amplification questions six weeks before each wedding, waiting ten days for a reply
e2: Ask the couple for processional songs and outdoor amplification preference
e3: Follow up once a week if the couple has not replied after ten days

### claude-haiku-c | gm096
Original: Have our arranger transcribe any custom pop song while our cellist checks the venue's shade and power setup, and lock the gig sheet only when both are done.
Restated: Have the arranger transcribe the custom pop song and the cellist check the venue's shade and power at the same time, then lock the gig sheet once both are done.
Points:
e1: Run custom song transcription and venue shade-and-power checks in parallel, joining when both finish
e2: Assign transcription to the arranger and venue logistics checks to the cellist
e3: Lock the gig sheet only after both parallel tasks are complete

### claude-haiku-c | gm097
Original: If the couple changes their aisle song in the final week, keep the previous setlist version handy in case they change their mind back at rehearsal, and default to our classic Pachelbel arrangement if the new sheet music isn't ready.
Restated: Undo the setlist and use the new sheet music if it's ready, otherwise the classic Pachelbel arrangement.
Points:
e1: Apply late-change handling during the final week before the wedding
e2: Retain the previous setlist version in case the couple reverts at rehearsal
e3: Default to the classic Pachelbel arrangement if custom sheet music is not ready

### claude-haiku-c | gm098
Original: Track weekly rehearsal attendance by voice part, and two weeks before the concert check who missed more than three rehearsals so section leaders can run catch-up sessions with them.
Restated: Count rehearsal attendance by voice part, and two weeks before the concert give the section leaders the list of singers who missed more than 3 rehearsals.
Points:
e1: Track choir rehearsal attendance weekly by voice part
e2: Run the missed-rehearsal check two weeks before the concert
e3: Identify singers who missed more than three rehearsals
e4: Assign catch-up rehearsal sessions to section leaders

### claude-haiku-c | gm099
Original: Mark singers who said they might travel on concert weekend as tentative so I know whether our tenor section is actually thin before recruiting a ringer.
Restated: Mark the tenors who may travel as tentative and count them.
Points:
e1: Mark singers who might travel on concert weekend as tentative
e2: Define how few singers make the tenor section actually thin
e3: Track tentative attendance specifically to decide whether to recruit a ringer

### claude-haiku-c | gm100
Original: Hold a studio booking as tentative until the band pays a 50% deposit within 48 hours; if they miss the deposit window, release the room and notify the next artist who asked for that weekend.
Restated: Wait 2 days for the 50% deposit; if it's received keep the booking, otherwise release the room and email the next artist that the weekend is available.
Points:
e1: Hold new studio bookings as tentative until deposit payment
e2: Require the 50% deposit within 48 hours
e3: Confirm the studio booking only once the 50% deposit clears
e4: Notify the next inquiring artist if the room is released for non-payment

### claude-haiku-c | gm101
Original: Bill studio time rounded up to the nearest half-hour, and keep numbered mix versions every time the band requests tweaks so we can always go back to an earlier vocal balance.
Restated: There are no steps.
Points:
e1: Bill studio session time rounded up to the nearest half-hour
e2: Save numbered mix versions for every round of band tweak requests
e3: Preserve mix versions so the engineer can revert to an earlier vocal balance

### claude-haiku-c | gm102
Original: Every Sunday evening, text parents a reminder of the week's lesson times; if a family cancels at least 24 hours ahead, grant a makeup credit valid for 60 days, otherwise charge the regular lesson.
Restated: Every Sunday evening, text parents this week's lesson times; if a family gives at least 24 hours' notice, give them a 60-minute makeup credit, otherwise charge the regular lesson.
Points:
e1: Send weekly lesson reminders every Sunday evening
e2: Text parents the upcoming week's lesson times
e3: Require 24-hour advance cancellation notice and expire makeup credits after 60 days
e4: Grant a makeup credit for timely cancellations and charge the regular fee otherwise

### claude-haiku-c | gm103
Original: Skip the strict 24-hour rule when a child wakes up sick, and compare each student's practice minutes this week against last week before picking recital pieces.
Restated: Skip the 24-hour rule if the child is sick, and compare each student's practice minutes this week against last week.
Points:
e1: Waive the strict 24-hour cancellation rule when a child wakes up sick
e2: Compare each student's practice minutes this week against last week
e3: Review weekly practice progress before selecting recital pieces

### claude-haiku-c | gm104
Original: Schedule load-in at 5 PM, run soundcheck from headliner down to opener in reverse order, and don't open the front doors until both the sound engineer and the door manager give the thumbs-up.
Restated: Load in at 5 PM, run bands in set order, and don't open the front doors until both the sound engineer and door manager are OK.
Points:
e1: Schedule band load-in at 5 PM
e2: Run soundcheck in reverse bill order from headliner down to opener
e3: Wait for both the sound engineer and the door manager in parallel
e4: Gate opening front doors on thumbs-up from both leads

### claude-haiku-c | gm105
Original: At midnight, settle band payouts using the ticket scanner count first and the cash drawer tally only for walk-ups, rounding each band's split to the nearest whole dollar.
Restated: Use the scanner count if it's available, otherwise the cash drawer tally, and round each band's split to a whole number.
Points:
e1: Settle band payouts at midnight
e2: Use the ticket scanner count as primary and the cash drawer tally only for walk-ups
e3: Round each band's payout split to the nearest whole dollar

### claude-haiku-c | gm106
Original: Every Monday morning, tally DJ play logs from the past seven days, rank the top 30 albums to submit to the college chart, and highlight the biggest climbers compared to last week.
Restated: Take the past week's play logs, count by album, show the top 30 by plays, and compare this week's plays against last week's.
Points:
e1: Tally DJ play logs every Monday morning
e2: Aggregate play logs covering the past seven days
e3: Rank the top 30 albums for college chart submission
e4: Highlight the biggest chart climbers compared to the previous week

### claude-haiku-c | gm107
Original: Exclude any track marked explicit during daytime hours, and if a DJ forgot to log a set in the booth binder, treat the streaming log as the fallback source.
Restated: Exclude tracks that are explicit during daytime hours, and use the booth binder if it's logged, otherwise the streaming log.
Points:
e1: Exclude tracks marked explicit during daytime broadcast hours
e2: Fall back to the streaming log when a DJ forgets to log a set in the booth binder
e3: Prefer the booth binder over the streaming log when both exist

### claude-haiku-c | gm108
Original: Every morning at 6:30 AM, water the raised beds for 20 minutes unless my backyard rain gauge measured more than half an inch of rain in the last 24 hours—trust the gauge over the weather app.
Restated: Every day at 6:30 AM, skip watering if there's more than half an inch of rain in the last 24 hours, otherwise water the raised beds for 20 minutes.
Points:
e1: Run the raised-bed watering routine every morning at 6:30 AM
e2: Water for 20 minutes and check rainfall over the previous 24 hours
e3: Skip watering if measured rainfall exceeded half an inch
e4: Trust the backyard rain gauge over the weather app for rainfall totals

### claude-haiku-c | gm109
Original: During heat waves when it's super hot, add an evening misting for the lettuce seedlings and remind me to pull the shade cloth over them before lunch.
Restated: During a heat wave, mist the lettuce seedlings in the evening and tell me an hour before lunch to pull shade cloth over the seedlings.
Points:
e1: Settle what temperature threshold counts as super hot during a heat wave
e2: Add an evening misting for lettuce seedlings only during heat waves
e3: Remind the gardener to pull shade cloth over seedlings
e4: Deliver the shade-cloth reminder before lunch

### claude-haiku-c | gm110
Original: Count back six weeks from our average last frost date to start tomato seeds indoors, keeping the planting-out date tentative until the ten-day forecast looks safe.
Restated: Start tomato seeds indoors 42 days before the average last frost date, and keep the planting-out date tentative until the ten-day forecast looks safe.
Points:
e1: Count backward six weeks from the average last frost date to schedule indoor seed starting
e2: Keep the outdoor planting date tentative until the ten-day forecast looks safe
e3: Start tomato seeds indoors first before moving to outdoor planting

### claude-haiku-c | gm111
Original: Log weekly harvest weights in ounces and compare this summer's tomato yield against last year's so I know which varieties are actually worth planting again.
Restated: Compare this summer's yield against last summer's and keep the varieties whose yield went up.
Points:
e1: Log weekly harvest weights in ounces
e2: Compare this summer's tomato yield against last year's yield
e3: Track year-over-year yield to decide which varieties are worth planting again

### claude-haiku-c | gm112
Original: On the first of every month, split the electric, gas, and internet bills evenly across all four roommates rounded up to the nearest cent, and text everyone what they owe Alex.
Restated: On the first of each month, total the monthly bills, split them among the roommates rounded to cents, and text each roommate what they owe Alex.
Points:
e1: Run the shared utility bill split on the first of every month
e2: Split electric, gas, and internet bills evenly across four roommates rounded up to the nearest cent
e3: Text every roommate their calculated share
e4: Name Alex as the payee everyone owes

### claude-haiku-c | gm113
Original: Rotate kitchen deep-cleaning every Sunday among whoever is home that weekend; if someone is out of town, skip them this week and put them first in line next Sunday.
Restated: Among roommates home this weekend, order by who last cleaned, and every Sunday give the kitchen deep clean to the first one.
Points:
e1: Rotate kitchen deep-cleaning duty every Sunday
e2: Skip any roommate who is out of town that weekend
e3: Place a skipped roommate first in line for the following Sunday's rotation

### claude-haiku-c | gm114
Original: If a roommate hasn't paid their utility share after five days, nudge them gently every two days—and if someone accidentally logs a grocery receipt twice, let them undo it cleanly without messing up everyone's totals.
Restated: If a utility share is more than 5 days unpaid, text the roommate a reminder every 2 days; and undo a duplicate grocery receipt.
Points:
e1: Wait five days before nudging an unpaid utility share
e2: Repeat payment nudges every two days until paid
e3: Keep utility payment reminders gentle in tone
e4: Allow undoing a duplicate grocery receipt entry cleanly without corrupting shared totals

### claude-haiku-c | gm115
Original: Every Thursday night, check what's left in the fridge first, plan five quick weeknight dinners around what needs to be used up, and text my partner the grocery list before Friday's store run.
Restated: Every Thursday night, check the fridge contents first, and text my partner the grocery list a day before the store run.
Points:
e1: Check leftover fridge ingredients first before planning weeknight dinners
e2: Clarify what counts as a quick weeknight dinner
e3: Text the finished grocery list to the partner
e4: Send the grocery list before Friday's store run

### claude-haiku-c | gm116
Original: Keep peanut-free snacks on the default list for school lunches, and don't add expensive specialty ingredients unless both of us agree it's for a weekend meal.
Restated: Keep only peanut-free snacks on the default list, and only add specialty ingredients if my partner agrees and it's for a weekend meal.
Points:
e1: Include peanut-free school-lunch snacks on the grocery list by default
e2: Allow expensive specialty ingredients only for weekend meals
e3: Require mutual agreement from both partners before adding specialty ingredients

### claude-haiku-c | gm117
Original: Collect at least three written bids for the kitchen cabinets, rank them by total cost after checking whether demolition and haul-away are included, and hold off hiring anyone until our references call back.
Restated: Don't hire a contractor without three written bids, rank the bids by total cost, and wait for references to call back before hiring.
Points:
e1: Collect at least three written bids and rank them by total cost
e2: Verify whether demolition and haul-away are included before comparing totals
e3: Hold off hiring any contractor until references call back
e4: Rank complete bids first and complete reference checks before signing

### claude-haiku-c | gm118
Original: Wait for both the plumber's rough-in inspection and the electrician's permit sign-off before letting the drywall crew close the walls, because tearing it back open would cost a fortune.
Restated: Don't let the drywall crew close the walls until the plumber's rough-in has passed and the electrician's permit is signed off.
Points:
e1: Wait for both the plumber's rough-in inspection and the electrician's permit sign-off in parallel
e2: Block drywall wall-closing until both trade sign-offs pass
e3: Track separate inspection ownership for the plumber, electrician, and drywall crew
e4: Gate drywall closure because reopening finished walls would cost a fortune

### claude-haiku-c | gm119
Original: Twice a year in April and October, schedule gutter cleaning, furnace filter swaps, and smoke detector battery checks, splitting the visits between me and my brother so Dad doesn't climb any ladders.
Restated: In April and October, assign each house task to me or my brother, alternating.
Points:
e1: Schedule seasonal home maintenance twice a year in April and October
e2: Split maintenance visits between the adult child and brother
e3: Coordinate family visits specifically so Dad never climbs a ladder

### claude-haiku-c | gm120
Original: If the handyman doesn't confirm our appointment within three days, retry once and then fall back to our neighborhood backup guy, and text Dad the evening before so he expects someone at the door.
Restated: Wait 3 days for the handyman's confirmation, asking up to twice; if he confirms keep him, otherwise hand the job to the backup, and text Dad the day before that the handyman is coming.
Points:
e1: Wait up to three days for the primary handyman to confirm
e2: Retry contacting the handyman once before switching
e3: Fall back to the neighborhood backup handyman if unconfirmed
e4: Text Dad the evening before the visit so he expects someone at the door

### claude-haiku-c | gm121
Original: One week before we fly out, confirm our cat sitter's keys and feeding schedule while my spouse pauses the mail and checks everyone's passports, and remind us two nights before to charge all the travel gear.
Restated: A week before the flight, confirm the cat sitter's keys and feeding schedule and have my spouse pause the mail and check passports, and remind us two days before to charge travel gear.
Points:
e1: Trigger trip prep one week before departure and gear-charging reminder two nights before
e2: Confirm cat sitter logistics in parallel with spouse pausing mail and checking passports
e3: Assign mail pause and passport checks to the spouse
e4: Send a reminder two nights before to charge travel gear

### claude-haiku-c | gm122
Original: If our flight time shifts, update the airport shuttle pickup first and hold the sitter's return date as tentative until the airline sends a confirmed itinerary.
Restated: Update the airport shuttle pickup, and keep the sitter's return date on hold until the airline sends a confirmed itinerary.
Points:
e1: Trigger itinerary updates whenever the flight time shifts
e2: Update airport shuttle pickup first before finalizing sitter return dates
e3: Hold the cat sitter's return date as tentative until the airline confirms the itinerary

### claude-haiku-c | gm123
Original: Remind me to book an oil change every 5,000 miles or every six months, whichever comes first, using the car's odometer reading rather than my trip-tracking app estimate.
Restated: Remind me to book an oil change at 5,000 miles since the last one or 182 days, whichever comes first.
Points:
e1: Trigger an oil-change reminder at 5,000 miles or six months, whichever comes first
e2: Use six months as the maximum calendar interval between oil changes
e3: Use the car's odometer reading rather than the trip-tracking app estimate
e4: Remind the driver to book the oil change

### claude-haiku-c | gm124
Original: Compare my fuel efficiency in miles per gallon against my winter and summer averages, and flag any drop of more than 10% so I remember to check tire pressure or air filters before a road trip.
Restated: Compare this month's mpg to the winter average and the summer average, and tell me to check tire pressure or air filters before a road trip if either is below 90%.
Points:
e1: Measure fuel efficiency in miles per gallon
e2: Compare current mpg against seasonal winter and summer averages
e3: Flag any efficiency drop exceeding 10%
e4: Flag drops so the driver checks tire pressure or air filters before a road trip

### claude-haiku-because | gm001
Original: Every morning at 5 AM, cut off wholesale cafe orders, group them by delivery route, round sourdough loaves up to full trays of 12, and text the lead baker the bake sheet.
Restated: Every morning at 5 AM, group the wholesale cafe orders by delivery route and text that to the lead baker.
Points:
e1: Cut off wholesale cafe orders every morning at 5 AM
e2: Round sourdough loaf quantities up to full trays of 12
e3: Text the finished bake sheet to the lead baker

### claude-haiku-because | gm002
Original: If a regular cafe calls in late after 5 AM, add their order only if the oven schedule hasn't locked and the head baker approves; otherwise bump them to tomorrow's first truck.
Restated: If the oven schedule isn't locked and the head baker approves, add a late order from a regular cafe that calls after 5 AM to today's orders; otherwise bump it to tomorrow's first truck.
Points:
e1: Allow late orders after 5 AM only for regular cafes when the oven schedule is still unlocked
e2: Require head baker approval before adding a late order
e3: Fall back to bumping unapproved or too-late orders onto tomorrow's first truck

### claude-haiku-because | gm003
Original: Keep yesterday's bake counts alongside today's so I can spot sudden jumps, and flag any order more than 40% higher than usual because cafes sometimes mistype a zero.
Restated: Compare yesterday's and today's bake counts, and flag any cafe order that is more than 1.4 times their usual, because cafes sometimes mistype a zero.
Points:
e1: Display yesterday's bake counts alongside today's to spot sudden jumps
e2: Flag any order exceeding 40% above the cafe's usual volume
e3: Flag anomalies specifically to catch mistyped zeros before baking

### claude-haiku-because | gm004
Original: If we cancel a late add-on after printing the sheet, don't erase it—keep the earlier sheet version and send the driver a quick correction text so nothing gets misloaded.
Restated: If a late add-on is cancelled after the sheet is printed, undo it, go back to the sheet as printed, and text the driver a quick correction so nothing gets misloaded.
Points:
e1: Keep the previously printed bake sheet version intact instead of erasing canceled add-ons
e2: Send the delivery driver a quick correction text for the cancellation
e3: Send the correction so the driver does not misload the truck

### claude-haiku-because | gm005
Original: At the end of each month, find the 15 slowest-moving lawn and garden items that have sat for over 60 days and mark them down 25%, rounded down to the nearest 99 cents.
Restated: At the end of each month, take lawn and garden items that haven't sold in over 60 days, pick the 15 slowest, and mark the price down to 75%.
Points:
e1: Run the clearance check at the end of every month
e2: Select the 15 slowest-moving lawn and garden items
e3: Restrict selection to items that have sat unsold for over 60 days
e4: Mark prices down 25% and round down to the nearest 99 cents

### claude-haiku-because | gm006
Original: Skip anything from our local nursery supplier even if it's slow, and trust our handwritten receiving binder over the register system when the stock counts disagree.
Restated: Leave out stock from the local nursery supplier.
Points:
e1: Exclude items from the local nursery supplier even when slow-moving
e2: Trust the handwritten receiving binder over the register system when stock counts conflict

### claude-haiku-because | gm007
Original: Don't print the clearance shelf tags until my floor supervisor looks over the list and signs off, because we've accidentally discounted special customer holds before.
Restated: Don't print the clearance shelf tags until the floor supervisor signs off, since special customer holds were discounted by mistake before.
Points:
e1: Gate clearance shelf-tag printing on sign-off from the floor supervisor
e2: Assign review ownership of the clearance list to the floor supervisor
e3: Require review to prevent accidentally discounting special customer holds

### claude-haiku-because | gm008
Original: Once a customer approves the repair estimate, order the parts and reserve a lift bay at the same time, and only move the car onto the active board after both the parts arrive and a mechanic is free.
Restated: Once the customer approves the estimate, order parts and reserve a lift bay at the same time, and only move the car to the active board when the parts have arrived and a mechanic is free.
Points:
e1: Wait for customer approval of the repair estimate before starting fulfillment
e2: Order parts and reserve a lift bay in parallel, joining only when both parts arrive and a mechanic is free
e3: Move the car onto the active board only after the parts and bay-mechanic readiness stage completes

### claude-haiku-because | gm009
Original: If a parts supplier doesn't confirm shipping within two hours, try our backup jobber; if nobody has the part today, call the customer before 3 PM to warn them it'll be an overnight stay.
Restated: If the parts supplier doesn't confirm shipping within two hours, text the backup jobber; if nobody has the part today, call the customer before 3 PM that it's an overnight stay.
Points:
e1: Wait up to two hours for the primary supplier to confirm shipping
e2: Fall back to calling the backup jobber if the primary supplier does not confirm in time
e3: Call the customer before 3 PM if no supplier has the part today to warn of an overnight stay

### claude-haiku-because | gm010
Original: Mark extended-warranty jobs as provisional until the warranty company sends an authorization number, and retry checking with them every morning for three days before escalating to the shop manager.
Restated: Hold an extended-warranty job until the warranty company sends an authorization number, check each morning up to 3 times, and then hand it to the shop manager.
Points:
e1: Mark extended-warranty jobs as provisional until an authorization number arrives
e2: Retry checking the warranty company every morning for up to three days
e3: Escalate unresolved warranty authorizations to the shop manager after three days

### claude-haiku-because | gm011
Original: Every Tuesday afternoon, gather customer special-order slips, check our main distributor first and fall back to the indie press catalog if it's out of stock, then email customers whose books won't arrive within two weeks.
Restated: Every Tuesday afternoon, for each special-order slip check the main distributor and then the indie press catalog if it's out of stock, and email customers whose books won't arrive within two weeks.
Points:
e1: Gather customer special-order slips every Tuesday afternoon
e2: Check the main distributor first and fall back to the indie press catalog when out of stock
e3: Identify books that will not arrive within two weeks
e4: Email customers whose special orders exceed the two-week arrival window

### claude-haiku-because | gm012
Original: Hold prepaid orders in the back cabinet under Maya's name, and if a customer hasn't picked up a book after 30 days, remind them twice a week apart before putting it back on the floor.
Restated: Hold prepaid orders in the back cabinet under Maya's name until picked up; after 30 days remind the customer, twice a week apart, then put the book back on the floor.
Points:
e1: Assign holding of prepaid special orders in the back cabinet to Maya
e2: Wait 30 days without pickup before starting overdue reminders
e3: Send two pickup reminders spaced one week apart
e4: Remind customers before returning unclaimed books to the sales floor

### claude-haiku-because | gm013
Original: Every Friday at 4 PM, total each crew's hours rounded to the nearest quarter-hour, add any mulch or sod receipts from the truck envelopes, and draft invoices for commercial properties first.
Restated: Every Friday at 4 PM, total the crew hours rounded to the quarter hour, add up the mulch and sod receipts, and draft commercial property invoices first.
Points:
e1: Run weekly crew invoicing every Friday at 4 PM
e2: Round each crew's worked hours to the nearest quarter-hour
e3: Draft invoices for commercial properties before drafting residential ones

### claude-haiku-because | gm014
Original: If a property manager disputed a visit last week, hold their invoice out of the batch until I check the before-and-after photos so we don't sour the relationship.
Restated: Hold the invoice for a property manager who disputed a visit last week until I've checked the before-and-after photos, so the relationship doesn't sour.
Points:
e1: Exclude from the Friday batch any property manager who disputed a visit last week
e2: Hold disputed invoices until the owner reviews before-and-after photos
e3: Hold disputed billing specifically to avoid souring the client relationship

### claude-haiku-because | gm015
Original: Compare this month's whole-bean pounds ordered by each cafe against their three-month average, pick the top 5 accounts that dropped the most, and ask our sales rep to check in with them.
Restated: Find cafes whose whole-bean pounds this month are below their three-month average, take the 5 biggest drops, and ask the sales rep to check in with them.
Points:
e1: Compare each cafe's current-month whole-bean pounds against its three-month average
e2: Pick the top 5 accounts with the largest downward drop
e3: Assign follow-up outreach on the top 5 dropped accounts to the sales rep
e4: Ask the sales rep to check in personally with those cafe accounts

### claude-haiku-because | gm016
Original: Ignore seasonal drops for cafes that told us they close for winter break, and treat any weirdly small order as a possible switch to another roaster rather than a confirmed cancellation.
Restated: Skip cafes closed for winter break; if an order is unusually small, hold it as a possible switch to another roaster rather than a confirmed cancellation.
Points:
e1: Ignore seasonal order drops for cafes known to close for winter break
e2: Settle what counts as a weirdly small order before flagging it
e3: Treat flagged small orders as a possible switch to another roaster rather than a confirmed cancellation

### claude-haiku-because | gm017
Original: Two days before each grooming appointment, text the pet owner to confirm and verify their dog's rabies shot is current; if they don't reply within 24 hours, call them once before opening the slot to the waitlist.
Restated: Two days before the appointment, text the pet owner to confirm and check the rabies shot is current; if no reply in 24 hours call once, and if still nothing open the slot to the waitlist.
Points:
e1: Trigger appointment confirmation outreach two days before each grooming slot
e2: Text the pet owner to confirm attendance and current rabies vaccination
e3: Wait 24 hours for a text reply before escalating
e4: Follow up with one phone call before releasing an unconfirmed slot to the waitlist

### claude-haiku-because | gm018
Original: For big nervous dogs that need extra patience, assign them only to Carla and never double-book her afternoon, because rushing them stresses out the whole salon.
Restated: Assign big nervous dogs to Carla, because rushing them stresses out the whole salon.
Points:
e1: Define which dogs count as big nervous dogs needing extra patience
e2: Assign big nervous dogs exclusively to Carla
e3: Prevent double-booking Carla's afternoon when she has one of these dogs
e4: Avoid double-booking so rushing anxious dogs does not stress the whole salon

### claude-haiku-because | gm019
Original: When a rush flyer job comes in, have design check the bleed margins first, wait for the client to sign off on the proof, and only then send it to the press queue.
Restated: Have the designer check bleed margins, wait for the client to sign off on the proof, then send it to the press queue.
Points:
e1: Run design bleed-margin check first, then client proof sign-off, then press queue
e2: Have the design team own the bleed-margin check
e3: Block press queueing until the client signs off on the proof

### claude-haiku-because | gm020
Original: If the client asks for edits after approving the proof, save the previous proof as a numbered revision and recalculate the delivery promise based on current press availability rather than keeping the old deadline.
Restated: When a client asks for edits after approving the proof, keep the previous proof and number the revisions.
Points:
e1: Save the previously approved proof as a numbered revision when post-approval edits arrive
e2: Trigger revision handling whenever a client requests changes after proof approval
e3: Recalculate the delivery deadline from current press availability instead of keeping the original promise

### claude-haiku-because | gm021
Original: Track every student's signed permission slip, medical form, and $15 bus fee separately, and don't mark a student cleared for the wetlands trip until all three are turned in.
Restated: Only mark a student cleared for the wetlands trip when the permission slip, medical form, and $15 bus fee are all turned in.
Points:
e1: Track permission slip, medical form, and $15 bus fee independently and join all three before clearing a student
e2: Gate wetlands trip clearance until every required item is turned in

### claude-haiku-because | gm022
Original: Three days before the trip, send a reminder home to families missing any piece, unless the student is on the fee-waiver list from the counselor's office—in that case skip the payment reminder.
Restated: Three days before the trip, send a reminder home to families missing any piece, except students on the fee-waiver list.
Points:
e1: Send missing-item reminders three days before the trip
e2: Send reminders home to families with any incomplete requirement
e3: Skip the payment reminder for students on the fee-waiver list
e4: Source fee-waiver eligibility specifically from the counselor's office list

### claude-haiku-because | gm023
Original: If the school nurse says a student's allergy paperwork is still pending, keep them on the tentative bus roster rather than dropping them, so we don't leave a kid out by mistake.
Restated: If a student's allergy paperwork is pending, keep them on the tentative bus roster so no kid gets left out by mistake.
Points:
e1: Keep students with pending allergy paperwork on a tentative bus roster instead of dropping them
e2: Rely on the school nurse as the owner of allergy paperwork status
e3: Keep them tentative specifically to avoid mistakenly leaving a student behind

### claude-haiku-because | gm024
Original: On the morning of the trip, match the attendance office's absence sheet against my clipboard first, then hand the final headcount to the bus driver before we pull out.
Restated: Then give the bus driver the final headcount.
Points:
e1: Cross-check the attendance office's official absence sheet against the teacher's clipboard
e2: Complete the absence-sheet check first, then hand the final headcount to the bus driver before departure
e3: Deliver the final verified headcount to the bus driver

### claude-haiku-because | gm025
Original: Every Friday afternoon, pull students who missed three or more unexcused days in the past four weeks, rank them by most absences first, and assign the top 10 to our counselors for family outreach.
Restated: Every Friday afternoon, take students with at least 3 unexcused absences in the past four weeks, rank by most absences, and give the top 10 to the counselors for family outreach.
Points:
e1: Run the truancy report every Friday afternoon
e2: Count unexcused absences occurring within the past four weeks
e3: Rank students by highest absence count and select the top 10
e4: Assign the top 10 students to school counselors for family outreach

### claude-haiku-because | gm026
Original: Compare each student's absences this month against last month so we can praise kids who improved, and don't count excused clinic visits even if a teacher forgot to update their homeroom sheet.
Restated: Find students whose absences this month are more than last month's, so kids who improved can be praised.
Points:
e1: Compare each student's absences this month against last month
e2: Track monthly improvement so staff can praise students who improved
e3: Exclude excused clinic visits from unexcused absence totals
e4: Honor clinic records over an un-updated teacher homeroom sheet

### claude-haiku-because | gm027
Original: If a counselor can't reach a parent on the first phone call, try twice more at different times of day before switching to a mailed letter home.
Restated: If a parent isn't reached on the first call, try twice more at different times of day, then mail a letter home.
Points:
e1: Retry reaching a parent by phone two more times at different times of day after a failed first call
e2: Fall back to mailing a letter home if all phone attempts fail
e3: Attempt personal phone outreach to parents before switching to mailed notices

### claude-haiku-because | gm028
Original: Every Monday morning, list books more than two weeks overdue by classroom, give each homeroom teacher a gentle slip for kids to check their backpacks, and wait a week before emailing parents.
Restated: Every Monday morning, list books more than 14 days overdue, give homeroom teachers a slip for kids to check backpacks, wait a week, then email the parents.
Points:
e1: Generate the overdue classroom list every Monday morning
e2: Select books more than two weeks overdue and wait an additional week before parent emails
e3: Give homeroom teachers backpack-check slips first, then email parents a week later
e4: Use a gentle classroom reminder slip before escalating to parent emails

### claude-haiku-because | gm029
Original: If a book is marked lost and the family pays for it, let me reverse the charge cleanly if the book turns up under a bed later in the semester.
Restated: If a lost-book charge was paid and the book turns up later in the semester, undo the charge.
Points:
e1: Trigger refund handling if a paid lost book turns up later in the semester
e2: Reverse the lost-book charge cleanly when the book is returned

### claude-haiku-because | gm030
Original: Keep track of books that are kind of beat up versus truly ruined so I can decide during summer inventory which ones to mend and which to replace.
Restated: Track which books are beat up or truly ruined.
Points:
e1: Clarify the boundary between kind of beat up books and truly ruined ones
e2: Use the condition log during summer inventory review
e3: Distinguish wear levels to decide which books to mend versus replace

### claude-haiku-because | gm031
Original: Pair struggling math students with high school volunteer tutors who are free on the same afternoon, prioritizing 8th graders preparing for placement exams first.
Restated: Match struggling math students with tutors who are free the same afternoon, putting 8th graders preparing for placement exams first.
Points:
e1: Define what qualifies a student as struggling in math
e2: Match student availability and high school tutor availability on the same afternoon
e3: Prioritize 8th graders preparing for placement exams ahead of other students

### claude-haiku-because | gm032
Original: If a tutor cancels before noon, reassign their student to our standby room aide; if they cancel after noon, text the parent right away in case they want to pick their child up early.
Restated: If a tutor cancels before noon, give the student to the standby room aide; if after noon, text the parent right away.
Points:
e1: Branch cancellation handling depending on whether the tutor cancels before or after noon
e2: Reassign the student to the standby room aide as fallback for before-noon cancellations
e3: Text the parent immediately for after-noon cancellations to offer early pickup

### claude-haiku-because | gm033
Original: Before a grad student borrows a calibrated balance or pH meter, check that their safety training hasn't expired and require their advisor's sign-off for any loan longer than 48 hours.
Restated: Don't let a grad student borrow a calibrated balance or pH meter if their safety training has expired, and loans over 48 hours need advisor sign-off.
Points:
e1: Verify active safety training before allowing equipment checkout
e2: Require faculty advisor sign-off for any loan exceeding 48 hours
e3: Use 48 hours as the loan-duration threshold requiring advisor approval

### claude-haiku-because | gm034
Original: Log the calibration reading at checkout and again at return so we can spot instrument drift, rounding weight checks to the nearest tenth of a milligram.
Restated: Log a calibration reading at checkout and at return, round weight checks to 1 decimal place, so we can spot instrument drift.
Points:
e1: Compare the return calibration reading against the checkout reading to detect drift
e2: Capture both readings specifically to catch instrument calibration drift
e3: Round weight calibration checks to the nearest tenth of a milligram

### claude-haiku-because | gm035
Original: Collect senior portraits from the studio feed first, fall back to family-submitted photos if the studio didn't photograph them, and flag any blurry or awkwardly cropped shots for the photo editor to review.
Restated: Use senior portraits from the studio feed, or family photos if the studio didn't photograph them; flag blurry or badly cropped shots and text the photo editor.
Points:
e1: Prefer the official studio photo feed as the primary portrait source
e2: Fall back to family-submitted photos only when no studio portrait exists
e3: Settle criteria for blurry or awkwardly cropped photos
e4: Route flagged portraits to the photo editor for review

### claude-haiku-because | gm036
Original: Don't lock the senior page spread until both the student confirms the spelling of their name and the front office verifies they're actually on the graduating list.
Restated: Don't lock the senior page spread until the student has confirmed the spelling and the front office has confirmed they're on the graduating list.
Points:
e1: Gate locking the senior page spread on dual confirmation
e2: Require both student name-spelling confirmation and front-office graduation verification before locking
e3: Split verification ownership between the student and the front office

### claude-haiku-because | gm037
Original: Every morning by 7:30 AM, match the day's lunch menu against the nurse's official allergy list—not the parent portal notes—and prepare labeled alternative trays for every affected student.
Restated: Each morning by 7:30, match the lunch menu against the nurse's official allergy list and give each affected student a tray labeled with an alternative.
Points:
e1: Run the daily lunch-menu allergy check every morning by 7:30 AM
e2: Use the school nurse's official allergy list rather than parent portal notes
e3: Match the menu against the allergy list first, then prepare labeled alternative trays

### claude-haiku-because | gm038
Original: If a supplier swaps in a substitute bread brand at delivery, pause serving it immediately until the kitchen lead checks the ingredient label and clears it, so nobody has a reaction.
Restated: If the supplier swaps in a substitute bread brand at delivery, don't serve it until the kitchen lead has cleared the ingredient label, so nobody has a reaction.
Points:
e1: Trigger an immediate serving pause if a supplier delivers a substitute bread brand
e2: Require kitchen lead label check and clearance before serving the substitute
e3: Assign ingredient-label clearance to the kitchen lead
e4: Pause serving specifically to prevent student allergic reactions

### claude-haiku-because | gm039
Original: Every Wednesday and Saturday morning, weigh incoming grocery rescue crates in pounds, sort perishables ahead of shelf-stable boxes, and put anything expiring within two days at the front of the line.
Restated: Every Wednesday and Saturday morning, weigh the rescue crates in pounds, put perishables before shelf-stable, and pull out crates expiring within two days.
Points:
e1: Run rescue-crate intake every Wednesday and Saturday morning
e2: Weigh incoming grocery rescue crates in pounds
e3: Sort perishable crates ahead of shelf-stable boxes
e4: Prioritize items expiring within two days at the front of the distribution line

### claude-haiku-because | gm040
Original: If the cold-truck driver is running more than 30 minutes late, text our morning volunteers to push setup back so people aren't standing around in the cold.
Restated: If the cold-truck driver is more than 30 minutes late, text the morning volunteers to push setup back so nobody stands around in the cold.
Points:
e1: Trigger volunteer notice when the cold-truck driver is more than 30 minutes late
e2: Use 30 minutes of delay as the threshold for pushing setup back
e3: Text morning volunteers to delay arrival for setup
e4: Delay setup so volunteers are not waiting outside in the cold

### claude-haiku-because | gm041
Original: Estimate household boxes using last month's turnout plus a rough 15% cushion, and mark that number tentative until check-in closes at 10 AM.
Restated: Estimate household boxes as last month's turnout plus 15%, and keep it tentative until check-in closes at 10 AM.
Points:
e1: Base household box estimates on last month's turnout plus a 15% cushion
e2: Mark the box estimate as tentative until final check-in closes
e3: Lock final turnout count when check-in closes at 10 AM

### claude-haiku-because | gm042
Original: After distribution, compare what was left over against what we received so our buyer knows which bulk items to trim next week, and keep our board treasurer's poundage tally separate from our rough dock count.
Restated: Subtract what's left over from what was received.
Points:
e1: Compare leftover stock against received quantities after distribution
e2: Track leftover deltas so the buyer knows which bulk items to trim next week
e3: Keep the board treasurer's official poundage tally separate from rough dock estimates

### claude-haiku-because | gm043
Original: When a foster dog is cleared medically by the vet and passes its behavior check with our trainer, open the adoption listing and notify the top 3 approved applicants on the waitlist.
Restated: When a foster dog is cleared medically and passes the behavior check, open the adoption listing and text the top 3 approved waitlist applicants that the dog is available.
Points:
e1: Wait for both vet medical clearance and trainer behavior sign-off before opening adoption
e2: Gate publishing the adoption listing on dual clearance
e3: Select the top 3 approved applicants from the waitlist
e4: Notify the top 3 approved waitlist applicants once listed

### claude-haiku-because | gm044
Original: Give the first applicant 24 hours to reply and schedule a meet-and-greet; if they don't answer after one reminder text, move down to the next person on the list.
Restated: Give the applicant 24 hours to reply; if there's no answer after one reminder text, hand the meet-and-greet to the next person on the list.
Points:
e1: Give the first applicant 24 hours to reply and book a meet-and-greet
e2: Send one reminder text before treating the applicant as unresponsive
e3: Fall back to the next applicant on the waitlist if no response arrives
e4: Reach out via reminder text before advancing the waitlist

### claude-haiku-because | gm045
Original: If an adoption falls through during the two-week trial home stay, reopen the dog's earlier profile with its foster notes intact instead of starting from scratch.
Restated: If an adoption falls through during the two-week trial, go back to the dog's earlier profile from the time of the foster notes.
Points:
e1: Handle failed adoptions occurring during the trial home stay
e2: Define the trial home stay window as two weeks
e3: Reopen the dog's prior profile version with foster notes intact rather than creating a blank profile

### claude-haiku-because | gm046
Original: Members can borrow up to 5 tools for 7 days; when a power tool comes back, put it on the inspection bench first and don't return it to the shelf until a shop volunteer checks the cord and blade.
Restated: Let members borrow at most 5 tools for 7 days, and when a power tool comes back have the inspection bench check the cord and blade before returning it to the shelf.
Points:
e1: Cap member loans at 5 tools for a 7-day borrowing window
e2: Route returned power tools to the inspection bench before returning them to the shelf
e3: Block re-shelving until cord and blade inspection passes
e4: Assign power-tool safety inspection to a shop volunteer

### claude-haiku-because | gm047
Original: If someone returns a tool late, waive the $1-a-day fee automatically the first time, and send a friendly reminder every three days up to three times before pausing their borrowing privileges.
Restated: If a tool is returned late, charge $1 a day but waive it the first time; text a friendly reminder every 3 days up to 3 times, then pause their borrowing privileges.
Points:
e1: Waive late fees only for a member's first late return
e2: Apply the $1-a-day late fee by default on subsequent late returns
e3: Repeat reminders every three days up to three attempts before pausing borrowing
e4: Send friendly late reminders before suspending privileges

### claude-haiku-because | gm048
Original: Flag tools that feel sketchy or get frequent complaints even if they pass a quick glance, because keeping neighbors safe matters more than keeping shelves full.
Restated: Pull tools that seem sketchy or get frequent complaints, because keeping neighbors safe matters more than full shelves.
Points:
e1: Settle what makes a tool feel sketchy or receive frequent complaints
e2: Flag questionable tools for withdrawal even when they pass a visual check
e3: Prioritize neighbor safety over keeping tool shelves fully stocked

### claude-haiku-because | gm049
Original: Ten days before each quarterly grant deadline, pull expenses tagged to that program from our bookkeeping ledger rather than staff spreadsheets, and round grant budget totals to the nearest whole dollar.
Restated: Ten days before the grant deadline, pull the program's expenses from the bookkeeping ledger, and round grant budget totals to whole numbers.
Points:
e1: Start pulling quarterly grant expenses ten days before each grant deadline
e2: Source program expenses from the bookkeeping ledger rather than staff spreadsheets
e3: Round grant budget totals to the nearest whole dollar

### claude-haiku-because | gm050
Original: Have the program director review the narrative and the finance lead verify the numbers in parallel, and don't submit the packet until the executive director signs off on both.
Restated: Have the program director review the narrative and the finance lead verify the numbers at the same time, and don't submit until the executive director signs off on both.
Points:
e1: Run program-director narrative review and finance-lead number verification in parallel
e2: Assign narrative review, number verification, and final sign-off to three distinct leaders
e3: Block grant packet submission until the executive director signs off on both parallel reviews

### claude-haiku-because | gm051
Original: Every February 1, email returning gardeners to renew their plots by March 1; if a gardener hasn't logged their 6 volunteer workday hours from last year, hold their renewal for board review.
Restated: Every February 1, email returning gardeners to renew their plots by March 1, but hold renewals for anyone who didn't log 6 volunteer hours last year until the board reviews.
Points:
e1: Send returning-gardener renewal emails every February 1
e2: Require plot renewals to be submitted by March 1
e3: Identify returning gardeners who logged fewer than 6 volunteer workday hours last year
e4: Hold renewals missing workday hours for board review instead of auto-approving

### claude-haiku-because | gm052
Original: Any unclaimed plots after March 1 go to the waitlist in sign-up order, with priority given to seniors who need raised accessible beds.
Restated: After March 1, take the unclaimed plots and offer them to the waitlist in sign-up order.
Points:
e1: Release unclaimed plots immediately after the March 1 cutoff
e2: Assign unclaimed plots in waitlist sign-up order by default
e3: Prioritize seniors needing raised accessible beds ahead of general waitlist order

### claude-haiku-because | gm053
Original: Whenever a severe storm watch is issued, text our certified chainsaw and generator volunteers to ask who's available for 4-hour shifts, and build a tentative roster as replies come in.
Restated: When a severe storm watch is issued, text the certified chainsaw and generator volunteers asking who's available for 4-hour shifts.
Points:
e1: Trigger volunteer outreach whenever a severe storm watch is issued
e2: Text certified chainsaw and generator volunteers to ask for shift availability
e3: Organize volunteer availability into 4-hour shifts
e4: Maintain the shift roster as tentative while replies are still arriving

### claude-haiku-because | gm054
Original: Never send a solo volunteer to a flooded street—pair every driver with a spotter, and let the shift lead override a pairing if road conditions change suddenly.
Restated: Always pair every driver with a spotter.
Points:
e1: Prohibit dispatching any solo volunteer to a flooded street
e2: Pair every dispatched driver with a designated spotter
e3: Allow the shift lead to override pairings if road conditions shift suddenly

### claude-haiku-because | gm055
Original: Every Friday, find new donations from the past week, pull out the top 10 gifts and any first-time donors who gave a generous amount, and assign them handwritten thank-you cards from board members.
Restated: Take donations from the past week, find the top 10 by gift size, assign board members to write thank-you cards, and note first-time donors who gave generously.
Points:
e1: Review newly received donations every Friday for the past week
e2: Pull the top 10 donations by gift size
e3: Define what threshold counts as a generous first-time gift
e4: Assign handwritten thank-you cards to board members

### claude-haiku-because | gm056
Original: Check whether a donor's total giving this year is higher or lower than last year before drafting the note, so our board members thank loyal supporters appropriately.
Restated: If this year's giving is more than last year's, draft a note for a loyal supporter, otherwise a note for a donor, so board members thank people appropriately.
Points:
e1: Compare each donor's year-to-date giving against their prior-year total
e2: Check the year-over-year giving comparison before drafting the thank-you note
e3: Check giving history so board members recognize loyal supporters appropriately

### claude-haiku-because | gm057
Original: As lab results come in from the reference lab, sort urgent abnormal values to the top, route them straight to the ordering doctor first, and hold routine normal labs for our afternoon patient calls.
Restated: Sort lab results with urgent abnormal values first and route them to the ordering doctor first; hold routine normal results for afternoon patient calls.
Points:
e1: Process lab results as they arrive from the reference lab
e2: Sort urgent abnormal results to the top of the queue
e3: Route urgent abnormal results to the doctor first and hold normal labs for afternoon calls
e4: Route urgent labs to the ordering doctor

### claude-haiku-because | gm058
Original: If the ordering doctor is off shift and hasn't reviewed an urgent result within two hours, escalate it to the on-call physician so nothing waits overnight.
Restated: If the ordering doctor is off shift and hasn't reviewed an urgent result within two hours, text the on-call physician so nothing waits overnight.
Points:
e1: Detect when the ordering doctor is off shift and has not reviewed an urgent lab
e2: Escalate if review has not happened within two hours
e3: Escalate to the on-call physician as the fallback reviewer
e4: Escalate promptly so urgent abnormal labs never wait overnight

### claude-haiku-because | gm059
Original: When calling a patient with follow-up instructions, try up to three times over two days; if they still don't answer, send a certified letter and note that delivery is unconfirmed.
Restated: Call the patient with follow-up instructions, up to 3 tries over two days; if they still don't answer, send the instructions by certified letter.
Points:
e1: Attempt phone contact up to three times before changing channels
e2: Spread the three call attempts across two days
e3: Send a certified letter when phone outreach fails
e4: Record delivery status as unconfirmed until certified mail receipt is verified

### claude-haiku-because | gm060
Original: If the lab later issues a corrected report, keep the original result visible in the chart alongside the amendment and alert the doctor immediately about what changed.
Restated: When the lab issues a corrected report, keep the original visible in the chart next to the amendment and alert the doctor immediately about what changed.
Points:
e1: Keep the original lab result visible alongside any later corrected report
e2: Highlight specifically what values changed in the amended report
e3: Alert the doctor immediately when a corrected lab report arrives

### claude-haiku-because | gm061
Original: Two days after each knee-rehab visit, text the patient to ask how their pain level compares to their session baseline and whether they've done their stretches.
Restated: Two days after each knee-rehab visit, text the patient asking their pain level compared to the session baseline and about their stretches.
Points:
e1: Trigger a patient check-in text two days after each knee-rehab visit
e2: Text the patient asking about current pain and stretch completion
e3: Compare reported pain level against the patient's session baseline

### claude-haiku-because | gm062
Original: If they report sharp swelling or pain jumping by more than 3 points, flag me before their next appointment so I can adjust their plan instead of letting them push through it.
Restated: If a patient reports sharp swelling or pain jumping more than 3 points, flag it to me before the next appointment so I can adjust their plan instead of letting them push through.
Points:
e1: Flag patients reporting sharp swelling or a pain jump of more than 3 points
e2: Clarify what wording from patients counts as sharp swelling
e3: Route pain-spike flags directly to the physical therapist before the next visit
e4: Review spikes early so the therapist can adjust the plan instead of letting the patient push through

### claude-haiku-because | gm063
Original: Don't pause their regular check-in reminders unless I approve it, even if they skip answering once—just default to nudging them again the next evening.
Restated: Don't pause the regular check-in reminders unless I approve; nudge again the next evening.
Points:
e1: Require therapist approval before pausing a patient's regular check-in reminders
e2: Default to keeping check-in reminders active even after one skipped reply
e3: Re-nudge a non-responding patient the next evening

### claude-haiku-because | gm064
Original: Five days before a patient's monthly refill bundle is due, check their insurance coverage and our shelf stock at the same time, and only queue the fill if both clear.
Restated: Five days before the monthly refill bundle, check insurance coverage and shelf stock at the same time, and only queue the fill when both are clear.
Points:
e1: Begin monthly refill-bundle checks five days before the due date
e2: Check insurance coverage and shelf stock in parallel and join before queueing
e3: Only queue the refill fill once both insurance and stock checks clear

### claude-haiku-because | gm065
Original: If a doctor's e-prescription conflicts with the discharge list from the hospital, treat the newer hospital discharge summary as provisional until my tech calls the prescriber to confirm.
Restated: When an e-prescription conflicts with the hospital discharge list, treat the newer discharge summary as provisional.
Points:
e1: Recognize conflicts between the doctor's e-prescription and the hospital discharge list
e2: Treat the newer hospital discharge summary as provisional rather than final
e3: Assign verification calling to the pharmacy technician
e4: Have the technician call the prescriber to confirm the right medication list

### claude-haiku-because | gm066
Original: Every month, find patients who are more than six months past their last cleaning, text the ones who prefer texts and mail postcards to everyone else, starting with patients whose insurance resets in December.
Restated: Every month, find patients more than 6 months since their last cleaning; text those who prefer texts and mail a postcard to the rest.
Points:
e1: Run the hygiene recall outreach every month
e2: Select patients more than six months past their last cleaning
e3: Text patients who prefer texts and mail postcards to everyone else
e4: Default to mailed postcards when text preference is not set, starting with December insurance resets

### claude-haiku-because | gm067
Original: When a same-day hygiene slot opens up, pull the top 5 flexible waitlist patients who live nearby and offer it one by one until someone grabs it.
Restated: When a same-day hygiene slot opens, take the top 5 flexible waitlist patients who live nearby and offer the slot one by one.
Points:
e1: Trigger waitlist filling whenever a same-day hygiene slot opens up
e2: Pull the top 5 flexible waitlist patients
e3: Define what counts as flexible and living nearby
e4: Offer the slot sequentially one by one until someone accepts

### claude-haiku-because | gm068
Original: At each morning visit, have the aide check the pillbox against the printed care sheet, record blood pressure and weight in pounds rounded to one decimal place, and flag any missed evening doses.
Restated: At each morning visit, check the pillbox against the printed care sheet, round blood pressure and weight in pounds to one decimal, and flag missed evening doses.
Points:
e1: Have the home health aide perform the morning pillbox and vitals check
e2: Check the pillbox against the printed care sheet before logging vitals and missed doses
e3: Record client weight in pounds rounded to one decimal place
e4: Flag any missed evening medication doses

### claude-haiku-because | gm069
Original: If a client's weight jumps by more than 3 pounds in two days compared to earlier this week, call the family caregiver and the visiting nurse right away so we catch fluid buildup early.
Restated: If a client's weight jumps by more than 3 pounds in two days compared to earlier this week, call the family caregiver and visiting nurse right away so we catch fluid buildup early.
Points:
e1: Detect a client weight increase of more than 3 pounds compared to earlier in the week
e2: Evaluate the weight jump specifically across a two-day span
e3: Call both the family caregiver and the visiting nurse right away
e4: Alert immediately so the team catches fluid buildup early

### claude-haiku-because | gm070
Original: Eight weeks after a whole-blood donor's last successful donation, invite them to book at the next neighborhood drive, unless they were deferred for low iron—in that case wait until the nurse clears them.
Restated: Eight weeks after a whole-blood donor's last donation, text them an invite to book at the neighborhood drive, but hold it if they're deferred for low iron until the nurse clears them.
Points:
e1: Wait eight weeks after a donor's last successful whole-blood donation before inviting them
e2: Invite eligible donors to book at the next neighborhood blood drive
e3: Exclude donors deferred for low iron from automatic invitations
e4: Gate re-inviting deferred donors on clearance from a nurse

### claude-haiku-because | gm071
Original: If we need to cancel a drive because of snow, roll back every confirmed appointment cleanly, notify donors right away, and offer them first pick at the rescheduled date.
Restated: If the drive is cancelled because of snow, undo every confirmed appointment and text the donors right away.
Points:
e1: Trigger snow-cancellation handling when a blood drive must be called off
e2: Roll back every confirmed appointment cleanly without leaving stale bookings
e3: Notify affected donors right away and offer first pick at the rescheduled drive

### claude-haiku-because | gm072
Original: Twice a day at 8 AM and 4 PM, log the vaccine fridge temperature in Celsius from the digital probe—not the door dial—and alert the clinic manager immediately if it drifts outside 2 to 8 degrees.
Restated: Every day at 8 AM and 4 PM, log the fridge temperature in Celsius from the digital probe, and text the clinic manager immediately if it drifts outside 2 to 8 degrees.
Points:
e1: Log vaccine fridge temperature twice daily at 8 AM and 4 PM
e2: Record temperature specifically in degrees Celsius
e3: Use the digital probe reading rather than the door dial as the authoritative source
e4: Alert the clinic manager immediately if temperature drifts outside 2 to 8 degrees

### claude-haiku-because | gm073
Original: If there's an out-of-range reading, quarantine the vaccines as uncertain until the state health department advises whether the batch is still usable, rather than throwing them out prematurely.
Restated: If a reading is out of range, quarantine the vaccines until the state health department says whether the batch is usable, rather than throwing them out prematurely.
Points:
e1: Quarantine vaccines whenever an out-of-range temperature reading occurs
e2: Mark quarantined vaccine batches as uncertain usability rather than spoiled
e3: Wait for state health department guidance before deciding disposal or use
e4: Quarantine instead of discarding so usable vaccines are not thrown out prematurely

### claude-haiku-because | gm074
Original: Every Tuesday night, ping the group chat to check who can make Sunday's game; if at least 4 of our 5 players confirm by Thursday noon, lock in the session, otherwise fall back to a board game night.
Restated: Every Tuesday night, ask the group chat who can make Sunday's game; if at least 4 of 5 players confirm by Thursday noon, lock in the session, otherwise fall back to board game night.
Points:
e1: Ping the tabletop group chat every Tuesday night for Sunday attendance
e2: Ask players in the group chat to confirm attendance
e3: Require at least 4 of 5 player confirmations by Thursday noon
e4: Fall back to a board game night if quorum is not met

### claude-haiku-because | gm075
Original: When we split treasure after a dungeon, divide gold coins evenly and round down to whole gold pieces, putting the leftover copper into the party fund so nobody argues over pennies.
Restated: Divide the gold coins by the number of party members and round down, so nobody argues over pennies.
Points:
e1: Divide gold evenly and round each player's share down to whole gold pieces
e2: Route leftover copper change into the shared party fund by default
e3: Put remainder into the party fund so players do not argue over pennies

### claude-haiku-because | gm076
Original: Track who holds each magic item using my GM notebook as the tiebreaker if players' character sheets disagree, and mark unappraised items as rough guesses until the wizard identifies them.
Restated: Look up who holds each magic item, and mark an item as a rough guess until the wizard has appraised it.
Points:
e1: Use the GM notebook as the tiebreaker when player character sheets disagree on item ownership
e2: Mark unappraised magic items as rough guesses until identified
e3: Wait for the party wizard to identify unappraised items

### claude-haiku-because | gm077
Original: If we retcon a bad combat ruling at the start of the next session, let me roll back everyone's hit points and spell slots to the end of the previous night cleanly.
Restated: If a bad combat ruling is retconned at the start of the next session, restore everyone's hit points and spell slots to the end of the previous night and undo the ruling.
Points:
e1: Allow rollback when the group agrees to retcon a bad combat ruling at the next session
e2: Restore every character's hit points and spell slots cleanly to the end of the prior session

### claude-haiku-because | gm078
Original: Close registration 15 minutes before Round 1, run all four tables at the same time for 45 minutes, and don't post Round 2 pairings until every table turns in its signed score slip.
Restated: Close registration 15 minutes before Round 1, run four tables for 45 minutes, and don't post Round 2 pairings until every table has turned in a signed score slip.
Points:
e1: Close registration 15 minutes before Round 1 and cap round play at 45 minutes
e2: Run all four tournament tables in parallel and join when every table finishes
e3: Require a signed score slip from every table before advancing
e4: Post Round 2 pairings only after all Round 1 signed slips are collected

### claude-haiku-because | gm079
Original: Rank players by total wins first and point margin second, and advance the top 8 to the knockout bracket—if there's still a tie for 8th, use head-to-head results as the fallback.
Restated: Rank players by total wins then point margin, take the top 8, and advance them to the knockout bracket.
Points:
e1: Rank players by total wins first, point margin second, and advance the top 8
e2: Use head-to-head results as the tiebreaker fallback for 8th place

### claude-haiku-because | gm080
Original: If a player reports a scoring mistake before the next round starts, let the head judge fix the slip and recalculate the standings while keeping a record of the original score.
Restated: If a player reports a scoring mistake before the next round, have the head judge fix the slip and recalculate standings, keeping the original score on record.
Points:
e1: Allow score corrections only if reported before the next round starts
e2: Restrict score-slip fixes to the head judge
e3: Recalculate standings after a fix while preserving a record of the original score

### claude-haiku-because | gm081
Original: After Thursday night bowling, compute each bowler's handicap as 90% of the difference between 220 and their season average, rounded down to a whole pin, and show how much each bowler's average moved since last week.
Restated: Each Thursday night, compute each bowler's handicap as 90% of (220 minus season average), rounded down, and show how each bowler's average changed since last week.
Points:
e1: Recompute bowling handicaps after Thursday night league play
e2: Calculate handicap as 90% of (220 minus season average) rounded down to a whole pin
e3: Display how much each bowler's average changed since the previous week

### claude-haiku-because | gm082
Original: For brand-new subs who don't have nine games yet, use a provisional average from their first night and mark their scores tentative until the league president checks them.
Restated: For new subs with fewer than nine games, use their first-night average as provisional, and mark scores tentative until the league president checks them.
Points:
e1: Apply provisional rules to brand-new substitutes with fewer than nine games bowled
e2: Assign a provisional first-night average and mark scores tentative
e3: Keep substitute scores tentative until checked by the league president

### claude-haiku-because | gm083
Original: Every Monday, invite raiders who signed up by Sunday midnight, prioritizing people who sat on the bench last week so everyone gets fair playtime, and fill missing healer spots before extra damage dealers.
Restated: Every Monday, invite the raiders who signed up by Sunday midnight, with those who sat on the bench last week first.
Points:
e1: Send raid invitations every Monday
e2: Include only raiders who signed up by Sunday midnight
e3: Prioritize previously benched players and fill healer slots before extra damage dealers
e4: Rotate benched players in first so everyone gets fair playtime

### claude-haiku-because | gm084
Original: If someone hasn't confirmed 30 minutes before raid start, ping them twice five minutes apart before pulling in a standby player from the guild list.
Restated: If someone hasn't confirmed 30 minutes before the raid, ping them twice five minutes apart; if still not confirmed, hand their spot to a standby player from the guild list.
Points:
e1: Check confirmation status 30 minutes before raid start
e2: Ping unconfirmed players twice, five minutes apart
e3: Send direct pings to unconfirmed raiders
e4: Pull a standby player from the guild list as fallback if pings go unanswered

### claude-haiku-because | gm085
Original: Every Wednesday, assign a center referee and two assistant referees to every Saturday match, making sure no teen ref is assigned to their own sibling's team or a game above their certification level.
Restated: Every Wednesday, assign a center referee and two assistant referees to every Saturday match, and keep teen refs off their sibling's team.
Points:
e1: Assign Saturday match referees every Wednesday
e2: Assign one center referee and two assistant referees per match
e3: Prevent assigning teen refs to a sibling's team or a match above their certification level

### claude-haiku-because | gm086
Original: If a field gets rained out on Saturday morning, notify both coaches and all three refs at once, and mark those matches as needing makeup dates rather than forfeits.
Restated: If a field is rained out Saturday morning, text both coaches and all three refs at once.
Points:
e1: Trigger rainout handling if a field closes on Saturday morning
e2: Notify both coaches and all three referees simultaneously on a rainout
e3: Mark rained-out matches as needing makeup dates rather than finalized forfeits

### claude-haiku-because | gm087
Original: After three swiss rounds, award booster packs to the top 4 finishers and anyone who went undefeated, rounding store-credit conversions to the nearest 50 cents.
Restated: After three Swiss rounds, award booster packs to the top 4 finishers and undefeated players.
Points:
e1: Award prizes only after all three swiss rounds finish
e2: Award booster packs to the top 4 finishers plus any undefeated player
e3: Round store-credit conversions to the nearest 50 cents

### claude-haiku-because | gm088
Original: Keep casual players paired gently in the first round if possible, and let players undo a mistaken drop from the event if they tell me before the next round pairs.
Restated: Pair casual players gently in the first round.
Points:
e1: Settle what counts as a casual player and a gentle first-round pairing
e2: Allow undoing a drop only if the player asks before the next round pairs
e3: Reverse a mistaken player drop cleanly so they re-enter pairings

### claude-haiku-because | gm089
Original: Between each round, tally answer sheets in order, double the score on each team's chosen joker round, and read out the top 3 teams so the room stays competitive.
Restated: Double the score for a team's chosen joker round, take the top 3 teams, and read them out.
Points:
e1: Tally trivia answer sheets in round order between rounds
e2: Double the points on each team's selected joker round
e3: Announce the top 3 teams on the leaderboard
e4: Read out the top 3 teams specifically to keep the room competitive

### claude-haiku-because | gm090
Original: If a team writes an answer that's close enough to debate, hold their point as provisional while I check my reference card—and my answer sheet beats Wikipedia if a table argues.
Restated: If an answer is close enough to debate, hold the point as provisional while I check my reference card; my answer sheet beats Wikipedia if a table argues.
Points:
e1: Judge whether a team's answer is close enough to debate
e2: Hold debated points as provisional while verifying
e3: Treat the host's reference answer sheet as authoritative over Wikipedia

### claude-haiku-because | gm091
Original: Before band camp starts, check out one uniform and one school-owned instrument per student, have a parent co-sign the care agreement, and don't issue marching shoes until the student's sizing is verified.
Restated: Check out a uniform and a school-owned instrument to each student, but hold the marching shoes until sizing is verified.
Points:
e1: Complete uniform and instrument checkout before band camp starts
e2: Require a parent co-signature on the care agreement and verified sizing before issuing shoes
e3: Assign care-agreement co-signing to a parent

### claude-haiku-because | gm092
Original: If a horn comes back dented after a Friday game, log it for the repair shop first and issue a loaner from the backup rack so the student doesn't miss Monday rehearsal.
Restated: When a horn comes back dented after the Friday game, log it for the repair shop first, then give the student a loaner from the backup rack so they don't miss Monday rehearsal.
Points:
e1: Trigger repair-and-loaner handling if a horn returns dented after a Friday game
e2: Log the damaged horn for the repair shop before issuing a replacement
e3: Issue a loaner instrument from the backup rack as the fallback
e4: Provide a loaner promptly so the student does not miss Monday rehearsal

### claude-haiku-because | gm093
Original: Track uniform dry-cleaning batches by garment tag rather than student name in case kids swap jackets, and remind section leaders every Thursday to collect missing plumes.
Restated: Track uniform dry-cleaning batches by garment tag in case kids swap jackets, and every Thursday remind section leaders to collect missing plumes.
Points:
e1: Track dry-cleaning batches by garment tag ID rather than student name
e2: Send plume-collection reminders every Thursday
e3: Assign missing-plume collection to section leaders
e4: Remind section leaders weekly to gather missing plumes

### claude-haiku-because | gm094
Original: At the end of the season, compare returned gear against the August checkout sheet and flag anything worn out or missing before releasing senior clearance forms.
Restated: Find gear that's worn out or missing and hold the senior clearance forms while flagged gear isn't resolved.
Points:
e1: Compare end-of-season returned gear against the August checkout sheet
e2: Define what degree of wear counts as worn out versus normal use
e3: Hold senior clearance forms until missing or worn-out gear is resolved

### claude-haiku-because | gm095
Original: Six weeks before each wedding, ask the couple for their processional song choices and confirm whether they want outdoor amplification; if they haven't replied in ten days, follow up once a week.
Restated: Six weeks before the wedding, ask the couple for processional song choices and confirm outdoor amplification; if no reply in ten days, follow up once a week by text.
Points:
e1: Send song and amplification questions six weeks before each wedding, waiting ten days for a reply
e2: Ask the couple for processional songs and outdoor amplification preference
e3: Follow up once a week if the couple has not replied after ten days

### claude-haiku-because | gm096
Original: Have our arranger transcribe any custom pop song while our cellist checks the venue's shade and power setup, and lock the gig sheet only when both are done.
Restated: Have the arranger transcribe the custom pop song and the cellist check the venue's shade and power at the same time, and don't lock the gig sheet until both are done.
Points:
e1: Run custom song transcription and venue shade-and-power checks in parallel, joining when both finish
e2: Assign transcription to the arranger and venue logistics checks to the cellist
e3: Lock the gig sheet only after both parallel tasks are complete

### claude-haiku-because | gm097
Original: If the couple changes their aisle song in the final week, keep the previous setlist version handy in case they change their mind back at rehearsal, and default to our classic Pachelbel arrangement if the new sheet music isn't ready.
Restated: If the couple changes the aisle song in the final week, keep the previous setlist version; use the new sheet music if it's ready, otherwise the classic Pachelbel arrangement, in case they change their mind back at rehearsal.
Points:
e1: Apply late-change handling during the final week before the wedding
e2: Retain the previous setlist version in case the couple reverts at rehearsal
e3: Default to the classic Pachelbel arrangement if custom sheet music is not ready

### claude-haiku-because | gm098
Original: Track weekly rehearsal attendance by voice part, and two weeks before the concert check who missed more than three rehearsals so section leaders can run catch-up sessions with them.
Restated: Every week, count rehearsal attendance by voice part, and two weeks before the concert check who missed more than three rehearsals.
Points:
e1: Track choir rehearsal attendance weekly by voice part
e2: Run the missed-rehearsal check two weeks before the concert
e3: Identify singers who missed more than three rehearsals
e4: Assign catch-up rehearsal sessions to section leaders

### claude-haiku-because | gm099
Original: Mark singers who said they might travel on concert weekend as tentative so I know whether our tenor section is actually thin before recruiting a ringer.
Restated: Mark singers who might travel on concert weekend as tentative, so I know whether to recruit a ringer if the tenor section is thin.
Points:
e1: Mark singers who might travel on concert weekend as tentative
e2: Define how few singers make the tenor section actually thin
e3: Track tentative attendance specifically to decide whether to recruit a ringer

### claude-haiku-because | gm100
Original: Hold a studio booking as tentative until the band pays a 50% deposit within 48 hours; if they miss the deposit window, release the room and notify the next artist who asked for that weekend.
Restated: Hold the studio booking until the 50% deposit is paid within 48 hours; if the window is missed, release the room and notify the next artist who asked for that weekend.
Points:
e1: Hold new studio bookings as tentative until deposit payment
e2: Require the 50% deposit within 48 hours
e3: Confirm the studio booking only once the 50% deposit clears
e4: Notify the next inquiring artist if the room is released for non-payment

### claude-haiku-because | gm101
Original: Bill studio time rounded up to the nearest half-hour, and keep numbered mix versions every time the band requests tweaks so we can always go back to an earlier vocal balance.
Restated: Round studio time up to the half hour, and number each mix version when the band asks for tweaks, so we can go back to an earlier vocal balance.
Points:
e1: Bill studio session time rounded up to the nearest half-hour
e2: Save numbered mix versions for every round of band tweak requests
e3: Preserve mix versions so the engineer can revert to an earlier vocal balance

### claude-haiku-because | gm102
Original: Every Sunday evening, text parents a reminder of the week's lesson times; if a family cancels at least 24 hours ahead, grant a makeup credit valid for 60 days, otherwise charge the regular lesson.
Restated: Every Sunday evening, text parents the week's lesson times; if a family cancels at least 24 hours ahead give a makeup credit valid for 60 days, otherwise charge the regular lesson.
Points:
e1: Send weekly lesson reminders every Sunday evening
e2: Text parents the upcoming week's lesson times
e3: Require 24-hour advance cancellation notice and expire makeup credits after 60 days
e4: Grant a makeup credit for timely cancellations and charge the regular fee otherwise

### claude-haiku-because | gm103
Original: Skip the strict 24-hour rule when a child wakes up sick, and compare each student's practice minutes this week against last week before picking recital pieces.
Restated: Compare each student's practice minutes this week against last week before picking recital pieces.
Points:
e1: Waive the strict 24-hour cancellation rule when a child wakes up sick
e2: Compare each student's practice minutes this week against last week
e3: Review weekly practice progress before selecting recital pieces

### claude-haiku-because | gm104
Original: Schedule load-in at 5 PM, run soundcheck from headliner down to opener in reverse order, and don't open the front doors until both the sound engineer and the door manager give the thumbs-up.
Restated: Schedule load-in at 5 PM, order the acts from headliner down to opener, and don't open the front doors until the sound engineer and door manager both give a thumbs-up.
Points:
e1: Schedule band load-in at 5 PM
e2: Run soundcheck in reverse bill order from headliner down to opener
e3: Wait for both the sound engineer and the door manager in parallel
e4: Gate opening front doors on thumbs-up from both leads

### claude-haiku-because | gm105
Original: At midnight, settle band payouts using the ticket scanner count first and the cash drawer tally only for walk-ups, rounding each band's split to the nearest whole dollar.
Restated: If it's a walk-up use the cash drawer tally, otherwise the ticket scanner count, and round each band's split to the whole dollar.
Points:
e1: Settle band payouts at midnight
e2: Use the ticket scanner count as primary and the cash drawer tally only for walk-ups
e3: Round each band's payout split to the nearest whole dollar

### claude-haiku-because | gm106
Original: Every Monday morning, tally DJ play logs from the past seven days, rank the top 30 albums to submit to the college chart, and highlight the biggest climbers compared to last week.
Restated: Every Monday morning, count the DJ play logs from the past seven days, take the top 30 albums by play count, submit them to the college chart, and show each album's rank change from last week.
Points:
e1: Tally DJ play logs every Monday morning
e2: Aggregate play logs covering the past seven days
e3: Rank the top 30 albums for college chart submission
e4: Highlight the biggest chart climbers compared to the previous week

### claude-haiku-because | gm107
Original: Exclude any track marked explicit during daytime hours, and if a DJ forgot to log a set in the booth binder, treat the streaming log as the fallback source.
Restated: Exclude tracks marked explicit during the daytime, and if the DJ forgot to log a set use the streaming log, otherwise the booth binder.
Points:
e1: Exclude tracks marked explicit during daytime broadcast hours
e2: Fall back to the streaming log when a DJ forgets to log a set in the booth binder
e3: Prefer the booth binder over the streaming log when both exist

### claude-haiku-because | gm108
Original: Every morning at 6:30 AM, water the raised beds for 20 minutes unless my backyard rain gauge measured more than half an inch of rain in the last 24 hours—trust the gauge over the weather app.
Restated: Every day at 6:30 AM, skip watering the raised beds if the backyard rain gauge shows over half an inch in the last 24 hours, trusting the gauge over the weather app.
Points:
e1: Run the raised-bed watering routine every morning at 6:30 AM
e2: Water for 20 minutes and check rainfall over the previous 24 hours
e3: Skip watering if measured rainfall exceeded half an inch
e4: Trust the backyard rain gauge over the weather app for rainfall totals

### claude-haiku-because | gm109
Original: During heat waves when it's super hot, add an evening misting for the lettuce seedlings and remind me to pull the shade cloth over them before lunch.
Restated: During a heat wave, add evening misting for the lettuce seedlings and text me before lunch to pull shade cloth over them.
Points:
e1: Settle what temperature threshold counts as super hot during a heat wave
e2: Add an evening misting for lettuce seedlings only during heat waves
e3: Remind the gardener to pull shade cloth over seedlings
e4: Deliver the shade-cloth reminder before lunch

### claude-haiku-because | gm110
Original: Count back six weeks from our average last frost date to start tomato seeds indoors, keeping the planting-out date tentative until the ten-day forecast looks safe.
Restated: Start tomato seeds six weeks before the average last frost date, and keep the planting-out date tentative until the ten-day forecast looks safe.
Points:
e1: Count backward six weeks from the average last frost date to schedule indoor seed starting
e2: Keep the outdoor planting date tentative until the ten-day forecast looks safe
e3: Start tomato seeds indoors first before moving to outdoor planting

### claude-haiku-because | gm111
Original: Log weekly harvest weights in ounces and compare this summer's tomato yield against last year's so I know which varieties are actually worth planting again.
Restated: Every week, log harvest weights in ounces, and compare this summer's tomato yield to last year's so I know which varieties to plant again.
Points:
e1: Log weekly harvest weights in ounces
e2: Compare this summer's tomato yield against last year's yield
e3: Track year-over-year yield to decide which varieties are worth planting again

### claude-haiku-because | gm112
Original: On the first of every month, split the electric, gas, and internet bills evenly across all four roommates rounded up to the nearest cent, and text everyone what they owe Alex.
Restated: On the first of every month, split the electric, gas, and internet bills among 4 roommates, rounded up to the cent, and text everyone what they owe Alex.
Points:
e1: Run the shared utility bill split on the first of every month
e2: Split electric, gas, and internet bills evenly across four roommates rounded up to the nearest cent
e3: Text every roommate their calculated share
e4: Name Alex as the payee everyone owes

### claude-haiku-because | gm113
Original: Rotate kitchen deep-cleaning every Sunday among whoever is home that weekend; if someone is out of town, skip them this week and put them first in line next Sunday.
Restated: Every Sunday, have whoever is home that weekend do the kitchen deep-clean, skipping anyone out of town.
Points:
e1: Rotate kitchen deep-cleaning duty every Sunday
e2: Skip any roommate who is out of town that weekend
e3: Place a skipped roommate first in line for the following Sunday's rotation

### claude-haiku-because | gm114
Original: If a roommate hasn't paid their utility share after five days, nudge them gently every two days—and if someone accidentally logs a grocery receipt twice, let them undo it cleanly without messing up everyone's totals.
Restated: If a roommate hasn't paid their utility share after five days, nudge them gently every two days by text; and undo a double-logged grocery receipt.
Points:
e1: Wait five days before nudging an unpaid utility share
e2: Repeat payment nudges every two days until paid
e3: Keep utility payment reminders gentle in tone
e4: Allow undoing a duplicate grocery receipt entry cleanly without corrupting shared totals

### claude-haiku-because | gm115
Original: Every Thursday night, check what's left in the fridge first, plan five quick weeknight dinners around what needs to be used up, and text my partner the grocery list before Friday's store run.
Restated: Every Thursday night, check which fridge contents need to be used up, and text my partner the grocery list before Friday's store run.
Points:
e1: Check leftover fridge ingredients first before planning weeknight dinners
e2: Clarify what counts as a quick weeknight dinner
e3: Text the finished grocery list to the partner
e4: Send the grocery list before Friday's store run

### claude-haiku-because | gm116
Original: Keep peanut-free snacks on the default list for school lunches, and don't add expensive specialty ingredients unless both of us agree it's for a weekend meal.
Restated: Keep only peanut-free items on the default school lunch list, and add expensive specialty ingredients only if my partner agrees and it's a weekend meal.
Points:
e1: Include peanut-free school-lunch snacks on the grocery list by default
e2: Allow expensive specialty ingredients only for weekend meals
e3: Require mutual agreement from both partners before adding specialty ingredients

### claude-haiku-because | gm117
Original: Collect at least three written bids for the kitchen cabinets, rank them by total cost after checking whether demolition and haul-away are included, and hold off hiring anyone until our references call back.
Restated: Get at least 3 bids for the kitchen cabinets, rank them by total cost, and don't hire anyone until the references call back.
Points:
e1: Collect at least three written bids and rank them by total cost
e2: Verify whether demolition and haul-away are included before comparing totals
e3: Hold off hiring any contractor until references call back
e4: Rank complete bids first and complete reference checks before signing

### claude-haiku-because | gm118
Original: Wait for both the plumber's rough-in inspection and the electrician's permit sign-off before letting the drywall crew close the walls, because tearing it back open would cost a fortune.
Restated: Wait for the plumber's rough-in inspection and the electrician's permit sign-off before the drywall crew closes the walls, since tearing it open again would cost a fortune.
Points:
e1: Wait for both the plumber's rough-in inspection and the electrician's permit sign-off in parallel
e2: Block drywall wall-closing until both trade sign-offs pass
e3: Track separate inspection ownership for the plumber, electrician, and drywall crew
e4: Gate drywall closure because reopening finished walls would cost a fortune

### claude-haiku-because | gm119
Original: Twice a year in April and October, schedule gutter cleaning, furnace filter swaps, and smoke detector battery checks, splitting the visits between me and my brother so Dad doesn't climb any ladders.
Restated: In April and October, schedule gutter cleaning, furnace filter swaps, and smoke detector battery checks so Dad doesn't climb any ladders.
Points:
e1: Schedule seasonal home maintenance twice a year in April and October
e2: Split maintenance visits between the adult child and brother
e3: Coordinate family visits specifically so Dad never climbs a ladder

### claude-haiku-because | gm120
Original: If the handyman doesn't confirm our appointment within three days, retry once and then fall back to our neighborhood backup guy, and text Dad the evening before so he expects someone at the door.
Restated: If the handyman doesn't confirm within three days, ask once more; if still nothing, hand it to the neighborhood backup guy, and text Dad the evening before to expect someone at the door.
Points:
e1: Wait up to three days for the primary handyman to confirm
e2: Retry contacting the handyman once before switching
e3: Fall back to the neighborhood backup handyman if unconfirmed
e4: Text Dad the evening before the visit so he expects someone at the door

### claude-haiku-because | gm121
Original: One week before we fly out, confirm our cat sitter's keys and feeding schedule while my spouse pauses the mail and checks everyone's passports, and remind us two nights before to charge all the travel gear.
Restated: A week before the flight, confirm the cat sitter's keys and feeding schedule, and two nights before remind us to charge travel gear.
Points:
e1: Trigger trip prep one week before departure and gear-charging reminder two nights before
e2: Confirm cat sitter logistics in parallel with spouse pausing mail and checking passports
e3: Assign mail pause and passport checks to the spouse
e4: Send a reminder two nights before to charge travel gear

### claude-haiku-because | gm122
Original: If our flight time shifts, update the airport shuttle pickup first and hold the sitter's return date as tentative until the airline sends a confirmed itinerary.
Restated: If the flight time shifts, update the airport shuttle pickup, and keep the sitter's return date tentative until the airline sends a confirmed itinerary.
Points:
e1: Trigger itinerary updates whenever the flight time shifts
e2: Update airport shuttle pickup first before finalizing sitter return dates
e3: Hold the cat sitter's return date as tentative until the airline confirms the itinerary

### claude-haiku-because | gm123
Original: Remind me to book an oil change every 5,000 miles or every six months, whichever comes first, using the car's odometer reading rather than my trip-tracking app estimate.
Restated: Every 5,000 miles or six months, whichever comes first, remind me to book an oil change, with the odometer reading.
Points:
e1: Trigger an oil-change reminder at 5,000 miles or six months, whichever comes first
e2: Use six months as the maximum calendar interval between oil changes
e3: Use the car's odometer reading rather than the trip-tracking app estimate
e4: Remind the driver to book the oil change

### claude-haiku-because | gm124
Original: Compare my fuel efficiency in miles per gallon against my winter and summer averages, and flag any drop of more than 10% so I remember to check tire pressure or air filters before a road trip.
Restated: Every week, calculate miles per gallon, and if it drops more than 10% from the winter and summer averages, text me to check tire pressure or air filters before a road trip.
Points:
e1: Measure fuel efficiency in miles per gallon
e2: Compare current mpg against seasonal winter and summer averages
e3: Flag any efficiency drop exceeding 10%
e4: Flag drops so the driver checks tire pressure or air filters before a road trip

### control-haiku | gm001
Original: Every morning at 5 AM, cut off wholesale cafe orders, group them by delivery route, round sourdough loaves up to full trays of 12, and text the lead baker the bake sheet.
Restated: Cut off wholesale cafe orders at 5 AM every morning, group them by delivery route, round sourdough loaves up to full trays of 12, and text the bake sheet to the lead baker.
Points:
e1: Cut off wholesale cafe orders every morning at 5 AM
e2: Round sourdough loaf quantities up to full trays of 12
e3: Text the finished bake sheet to the lead baker

### control-haiku | gm002
Original: If a regular cafe calls in late after 5 AM, add their order only if the oven schedule hasn't locked and the head baker approves; otherwise bump them to tomorrow's first truck.
Restated: If a regular cafe calls in after 5 AM, add the late order only if the oven schedule isn't locked and the head baker approves; otherwise move it to tomorrow's first truck.
Points:
e1: Allow late orders after 5 AM only for regular cafes when the oven schedule is still unlocked
e2: Require head baker approval before adding a late order
e3: Fall back to bumping unapproved or too-late orders onto tomorrow's first truck

### control-haiku | gm003
Original: Keep yesterday's bake counts alongside today's so I can spot sudden jumps, and flag any order more than 40% higher than usual because cafes sometimes mistype a zero.
Restated: Keep yesterday's bake counts next to today's for each product, and flag any order more than 40% above that account's usual as a possible mistyped zero.
Points:
e1: Display yesterday's bake counts alongside today's to spot sudden jumps
e2: Flag any order exceeding 40% above the cafe's usual volume
e3: Flag anomalies specifically to catch mistyped zeros before baking

### control-haiku | gm004
Original: If we cancel a late add-on after printing the sheet, don't erase it—keep the earlier sheet version and send the driver a quick correction text so nothing gets misloaded.
Restated: If a late add-on is cancelled after printing, keep the earlier sheet version, don't erase the add-on from records, and text the driver a quick correction so the load isn't misloaded.
Points:
e1: Keep the previously printed bake sheet version intact instead of erasing canceled add-ons
e2: Send the delivery driver a quick correction text for the cancellation
e3: Send the correction so the driver does not misload the truck

### control-haiku | gm005
Original: At the end of each month, find the 15 slowest-moving lawn and garden items that have sat for over 60 days and mark them down 25%, rounded down to the nearest 99 cents.
Restated: At month end, list lawn and garden items unsold for over 60 days, pick the 15 slowest, and mark each down 25%, rounded down to the nearest 99 cents.
Points:
e1: Run the clearance check at the end of every month
e2: Select the 15 slowest-moving lawn and garden items
e3: Restrict selection to items that have sat unsold for over 60 days
e4: Mark prices down 25% and round down to the nearest 99 cents

### control-haiku | gm006
Original: Skip anything from our local nursery supplier even if it's slow, and trust our handwritten receiving binder over the register system when the stock counts disagree.
Restated: Exclude items from the local nursery supplier even if they're slow, and when stock counts disagree trust the handwritten receiving binder over the register.
Points:
e1: Exclude items from the local nursery supplier even when slow-moving
e2: Trust the handwritten receiving binder over the register system when stock counts conflict

### control-haiku | gm007
Original: Don't print the clearance shelf tags until my floor supervisor looks over the list and signs off, because we've accidentally discounted special customer holds before.
Restated: Hold the clearance shelf tags without printing; have the floor supervisor sign off and check the list for special customer holds before printing.
Points:
e1: Gate clearance shelf-tag printing on sign-off from the floor supervisor
e2: Assign review ownership of the clearance list to the floor supervisor
e3: Require review to prevent accidentally discounting special customer holds

### control-haiku | gm008
Original: Once a customer approves the repair estimate, order the parts and reserve a lift bay at the same time, and only move the car onto the active board after both the parts arrive and a mechanic is free.
Restated: Get the customer's approval of the repair estimate, then order parts and reserve a lift bay at the same time, and move the car to the active board only once parts arrive and a mechanic is free.
Points:
e1: Wait for customer approval of the repair estimate before starting fulfillment
e2: Order parts and reserve a lift bay in parallel, joining only when both parts arrive and a mechanic is free
e3: Move the car onto the active board only after the parts and bay-mechanic readiness stage completes

### control-haiku | gm009
Original: If a parts supplier doesn't confirm shipping within two hours, try our backup jobber; if nobody has the part today, call the customer before 3 PM to warn them it'll be an overnight stay.
Restated: Check whether the parts supplier confirmed shipping within two hours, and if not order from the backup jobber; if nobody has the part today, call the customer before 3 PM that it'll be an overnight stay.
Points:
e1: Wait up to two hours for the primary supplier to confirm shipping
e2: Fall back to calling the backup jobber if the primary supplier does not confirm in time
e3: Call the customer before 3 PM if no supplier has the part today to warn of an overnight stay

### control-haiku | gm010
Original: Mark extended-warranty jobs as provisional until the warranty company sends an authorization number, and retry checking with them every morning for three days before escalating to the shop manager.
Restated: Mark an extended-warranty job provisional until the authorization number arrives, check with the warranty company each morning for three days, then escalate to the shop manager.
Points:
e1: Mark extended-warranty jobs as provisional until an authorization number arrives
e2: Retry checking the warranty company every morning for up to three days
e3: Escalate unresolved warranty authorizations to the shop manager after three days

### control-haiku | gm011
Original: Every Tuesday afternoon, gather customer special-order slips, check our main distributor first and fall back to the indie press catalog if it's out of stock, then email customers whose books won't arrive within two weeks.
Restated: Every Tuesday afternoon, gather special-order slips, check the main distributor first and the indie press catalog if out of stock, and email customers whose books won't arrive within two weeks.
Points:
e1: Gather customer special-order slips every Tuesday afternoon
e2: Check the main distributor first and fall back to the indie press catalog when out of stock
e3: Identify books that will not arrive within two weeks
e4: Email customers whose special orders exceed the two-week arrival window

### control-haiku | gm012
Original: Hold prepaid orders in the back cabinet under Maya's name, and if a customer hasn't picked up a book after 30 days, remind them twice a week apart before putting it back on the floor.
Restated: Hold prepaid orders in the back cabinet under Maya's name; if not picked up after 30 days remind the customer twice, a few days apart, and only then put the book back on the floor.
Points:
e1: Assign holding of prepaid special orders in the back cabinet to Maya
e2: Wait 30 days without pickup before starting overdue reminders
e3: Send two pickup reminders spaced one week apart
e4: Remind customers before returning unclaimed books to the sales floor

### control-haiku | gm013
Original: Every Friday at 4 PM, total each crew's hours rounded to the nearest quarter-hour, add any mulch or sod receipts from the truck envelopes, and draft invoices for commercial properties first.
Restated: Every Friday at 4 PM, total each crew's hours rounded to the quarter hour, add the mulch and sod receipts from the truck envelopes, and draft commercial property invoices first.
Points:
e1: Run weekly crew invoicing every Friday at 4 PM
e2: Round each crew's worked hours to the nearest quarter-hour
e3: Draft invoices for commercial properties before drafting residential ones

### control-haiku | gm014
Original: If a property manager disputed a visit last week, hold their invoice out of the batch until I check the before-and-after photos so we don't sour the relationship.
Restated: If a property manager disputed a visit last week, hold their invoice out of the batch until I've reviewed the before-and-after photos.
Points:
e1: Exclude from the Friday batch any property manager who disputed a visit last week
e2: Hold disputed invoices until the owner reviews before-and-after photos
e3: Hold disputed billing specifically to avoid souring the client relationship

### control-haiku | gm015
Original: Compare this month's whole-bean pounds ordered by each cafe against their three-month average, pick the top 5 accounts that dropped the most, and ask our sales rep to check in with them.
Restated: Total each cafe's whole-bean pounds this month, compare it to their three-month average, pick the 5 biggest drops, and ask the sales rep to check in with them.
Points:
e1: Compare each cafe's current-month whole-bean pounds against its three-month average
e2: Pick the top 5 accounts with the largest downward drop
e3: Assign follow-up outreach on the top 5 dropped accounts to the sales rep
e4: Ask the sales rep to check in personally with those cafe accounts

### control-haiku | gm016
Original: Ignore seasonal drops for cafes that told us they close for winter break, and treat any weirdly small order as a possible switch to another roaster rather than a confirmed cancellation.
Restated: Skip seasonal drops for cafes closed for winter break, and treat weirdly small orders as a possible switch to another roaster, not a confirmed cancellation.
Points:
e1: Ignore seasonal order drops for cafes known to close for winter break
e2: Settle what counts as a weirdly small order before flagging it
e3: Treat flagged small orders as a possible switch to another roaster rather than a confirmed cancellation

### control-haiku | gm017
Original: Two days before each grooming appointment, text the pet owner to confirm and verify their dog's rabies shot is current; if they don't reply within 24 hours, call them once before opening the slot to the waitlist.
Restated: Two days before grooming, text the pet owner to confirm and verify the rabies shot is current; if no reply in 24 hours call once, and if still no answer open the slot to the waitlist.
Points:
e1: Trigger appointment confirmation outreach two days before each grooming slot
e2: Text the pet owner to confirm attendance and current rabies vaccination
e3: Wait 24 hours for a text reply before escalating
e4: Follow up with one phone call before releasing an unconfirmed slot to the waitlist

### control-haiku | gm018
Original: For big nervous dogs that need extra patience, assign them only to Carla and never double-book her afternoon, because rushing them stresses out the whole salon.
Restated: Assign big nervous dogs only to Carla and never double-book her afternoon.
Points:
e1: Define which dogs count as big nervous dogs needing extra patience
e2: Assign big nervous dogs exclusively to Carla
e3: Prevent double-booking Carla's afternoon when she has one of these dogs
e4: Avoid double-booking so rushing anxious dogs does not stress the whole salon

### control-haiku | gm019
Original: When a rush flyer job comes in, have design check the bleed margins first, wait for the client to sign off on the proof, and only then send it to the press queue.
Restated: Have design check bleed margins on the rush flyer, get client sign-off on the proof, and send it to the press queue only after sign-off.
Points:
e1: Run design bleed-margin check first, then client proof sign-off, then press queue
e2: Have the design team own the bleed-margin check
e3: Block press queueing until the client signs off on the proof

### control-haiku | gm020
Original: If the client asks for edits after approving the proof, save the previous proof as a numbered revision and recalculate the delivery promise based on current press availability rather than keeping the old deadline.
Restated: When a client asks for edits after approval, save the previous proof as a numbered revision, check current press availability, and recalculate the delivery promise from that, not the old deadline.
Points:
e1: Save the previously approved proof as a numbered revision when post-approval edits arrive
e2: Trigger revision handling whenever a client requests changes after proof approval
e3: Recalculate the delivery deadline from current press availability instead of keeping the original promise

### control-haiku | gm021
Original: Track every student's signed permission slip, medical form, and $15 bus fee separately, and don't mark a student cleared for the wetlands trip until all three are turned in.
Restated: Track each student's permission slip, medical form, and $15 bus fee separately, and mark them cleared for the wetlands trip only when all three are in.
Points:
e1: Track permission slip, medical form, and $15 bus fee independently and join all three before clearing a student
e2: Gate wetlands trip clearance until every required item is turned in

### control-haiku | gm022
Original: Three days before the trip, send a reminder home to families missing any piece, unless the student is on the fee-waiver list from the counselor's office—in that case skip the payment reminder.
Restated: Three days before the trip, find families missing any piece, check the counselor's fee-waiver list, and send a reminder home for missing items, skipping payment reminders for students on the fee-waiver list.
Points:
e1: Send missing-item reminders three days before the trip
e2: Send reminders home to families with any incomplete requirement
e3: Skip the payment reminder for students on the fee-waiver list
e4: Source fee-waiver eligibility specifically from the counselor's office list

### control-haiku | gm023
Original: If the school nurse says a student's allergy paperwork is still pending, keep them on the tentative bus roster rather than dropping them, so we don't leave a kid out by mistake.
Restated: If the nurse says a student's allergy paperwork is pending, keep them on the tentative bus roster and don't drop them.
Points:
e1: Keep students with pending allergy paperwork on a tentative bus roster instead of dropping them
e2: Rely on the school nurse as the owner of allergy paperwork status
e3: Keep them tentative specifically to avoid mistakenly leaving a student behind

### control-haiku | gm024
Original: On the morning of the trip, match the attendance office's absence sheet against my clipboard first, then hand the final headcount to the bus driver before we pull out.
Restated: On trip morning, match the attendance office's absence sheet against my own clipboard, finalize the headcount, and give it to the bus driver before departure.
Points:
e1: Cross-check the attendance office's official absence sheet against the teacher's clipboard
e2: Complete the absence-sheet check first, then hand the final headcount to the bus driver before departure
e3: Deliver the final verified headcount to the bus driver

### control-haiku | gm025
Original: Every Friday afternoon, pull students who missed three or more unexcused days in the past four weeks, rank them by most absences first, and assign the top 10 to our counselors for family outreach.
Restated: Every Friday afternoon, pull students with 3 or more unexcused absences in the past four weeks, rank by most absences, and assign the top 10 to counselors for family outreach.
Points:
e1: Run the truancy report every Friday afternoon
e2: Count unexcused absences occurring within the past four weeks
e3: Rank students by highest absence count and select the top 10
e4: Assign the top 10 students to school counselors for family outreach

### control-haiku | gm026
Original: Compare each student's absences this month against last month so we can praise kids who improved, and don't count excused clinic visits even if a teacher forgot to update their homeroom sheet.
Restated: Compare each student's absences this month against last month, excluding excused clinic visits even if the teacher didn't update the homeroom sheet, and list the improved students for praise.
Points:
e1: Compare each student's absences this month against last month
e2: Track monthly improvement so staff can praise students who improved
e3: Exclude excused clinic visits from unexcused absence totals
e4: Honor clinic records over an un-updated teacher homeroom sheet

### control-haiku | gm027
Original: If a counselor can't reach a parent on the first phone call, try twice more at different times of day before switching to a mailed letter home.
Restated: If the counselor can't reach a parent on the first call, try twice more at different times of day, and if still unreached mail a letter home.
Points:
e1: Retry reaching a parent by phone two more times at different times of day after a failed first call
e2: Fall back to mailing a letter home if all phone attempts fail
e3: Attempt personal phone outreach to parents before switching to mailed notices

### control-haiku | gm028
Original: Every Monday morning, list books more than two weeks overdue by classroom, give each homeroom teacher a gentle slip for kids to check their backpacks, and wait a week before emailing parents.
Restated: Every Monday morning, list books over two weeks overdue by classroom, give each homeroom teacher a gentle backpack-check slip, wait a week, then email parents.
Points:
e1: Generate the overdue classroom list every Monday morning
e2: Select books more than two weeks overdue and wait an additional week before parent emails
e3: Give homeroom teachers backpack-check slips first, then email parents a week later
e4: Use a gentle classroom reminder slip before escalating to parent emails

### control-haiku | gm029
Original: If a book is marked lost and the family pays for it, let me reverse the charge cleanly if the book turns up under a bed later in the semester.
Restated: If a lost book is paid for and later found, let the owner reverse the charge cleanly, but only if it turns up later in the semester.
Points:
e1: Trigger refund handling if a paid lost book turns up later in the semester
e2: Reverse the lost-book charge cleanly when the book is returned

### control-haiku | gm030
Original: Keep track of books that are kind of beat up versus truly ruined so I can decide during summer inventory which ones to mend and which to replace.
Restated: Track books as beat-up versus truly ruined and present the list at summer inventory so the owner decides whether to mend or replace.
Points:
e1: Clarify the boundary between kind of beat up books and truly ruined ones
e2: Use the condition log during summer inventory review
e3: Distinguish wear levels to decide which books to mend versus replace

### control-haiku | gm031
Original: Pair struggling math students with high school volunteer tutors who are free on the same afternoon, prioritizing 8th graders preparing for placement exams first.
Restated: List struggling math students and match them with high school volunteer tutors free the same afternoon, prioritizing 8th graders preparing for placement exams.
Points:
e1: Define what qualifies a student as struggling in math
e2: Match student availability and high school tutor availability on the same afternoon
e3: Prioritize 8th graders preparing for placement exams ahead of other students

### control-haiku | gm032
Original: If a tutor cancels before noon, reassign their student to our standby room aide; if they cancel after noon, text the parent right away in case they want to pick their child up early.
Restated: If a tutor cancels before noon, reassign the student to the standby room aide; if after noon, text the parent right away in case they want early pickup.
Points:
e1: Branch cancellation handling depending on whether the tutor cancels before or after noon
e2: Reassign the student to the standby room aide as fallback for before-noon cancellations
e3: Text the parent immediately for after-noon cancellations to offer early pickup

### control-haiku | gm033
Original: Before a grad student borrows a calibrated balance or pH meter, check that their safety training hasn't expired and require their advisor's sign-off for any loan longer than 48 hours.
Restated: Before a grad student borrows a calibrated balance or pH meter, check that their safety training isn't expired, and require advisor sign-off for any loan over 48 hours.
Points:
e1: Verify active safety training before allowing equipment checkout
e2: Require faculty advisor sign-off for any loan exceeding 48 hours
e3: Use 48 hours as the loan-duration threshold requiring advisor approval

### control-haiku | gm034
Original: Log the calibration reading at checkout and again at return so we can spot instrument drift, rounding weight checks to the nearest tenth of a milligram.
Restated: Log the calibration reading at checkout and again at return, round weight checks to the nearest tenth of a milligram, and compare readings to spot instrument drift.
Points:
e1: Compare the return calibration reading against the checkout reading to detect drift
e2: Capture both readings specifically to catch instrument calibration drift
e3: Round weight calibration checks to the nearest tenth of a milligram

### control-haiku | gm035
Original: Collect senior portraits from the studio feed first, fall back to family-submitted photos if the studio didn't photograph them, and flag any blurry or awkwardly cropped shots for the photo editor to review.
Restated: Collect senior portraits from the studio feed first, fall back to family-submitted photos if the studio didn't photograph the student, and flag blurry or badly cropped shots for the photo editor.
Points:
e1: Prefer the official studio photo feed as the primary portrait source
e2: Fall back to family-submitted photos only when no studio portrait exists
e3: Settle criteria for blurry or awkwardly cropped photos
e4: Route flagged portraits to the photo editor for review

### control-haiku | gm036
Original: Don't lock the senior page spread until both the student confirms the spelling of their name and the front office verifies they're actually on the graduating list.
Restated: Confirm the spelling of the student's name with them and verify with the front office that they're on the graduating list, then lock the senior page spread only after both checks pass.
Points:
e1: Gate locking the senior page spread on dual confirmation
e2: Require both student name-spelling confirmation and front-office graduation verification before locking
e3: Split verification ownership between the student and the front office

### control-haiku | gm037
Original: Every morning by 7:30 AM, match the day's lunch menu against the nurse's official allergy list—not the parent portal notes—and prepare labeled alternative trays for every affected student.
Restated: By 7:30 AM, match the day's lunch menu against the nurse's official allergy list, not parent portal notes, and prepare labeled alternative trays for every affected student.
Points:
e1: Run the daily lunch-menu allergy check every morning by 7:30 AM
e2: Use the school nurse's official allergy list rather than parent portal notes
e3: Match the menu against the allergy list first, then prepare labeled alternative trays

### control-haiku | gm038
Original: If a supplier swaps in a substitute bread brand at delivery, pause serving it immediately until the kitchen lead checks the ingredient label and clears it, so nobody has a reaction.
Restated: If the supplier swaps in a substitute bread brand at delivery, pause serving it immediately, have the kitchen lead check the ingredient label, and serve only after they clear it.
Points:
e1: Trigger an immediate serving pause if a supplier delivers a substitute bread brand
e2: Require kitchen lead label check and clearance before serving the substitute
e3: Assign ingredient-label clearance to the kitchen lead
e4: Pause serving specifically to prevent student allergic reactions

### control-haiku | gm039
Original: Every Wednesday and Saturday morning, weigh incoming grocery rescue crates in pounds, sort perishables ahead of shelf-stable boxes, and put anything expiring within two days at the front of the line.
Restated: On Wednesday and Saturday mornings, weigh incoming grocery rescue crates in pounds, sort perishables ahead of shelf-stable boxes, and put anything expiring within two days at the front.
Points:
e1: Run rescue-crate intake every Wednesday and Saturday morning
e2: Weigh incoming grocery rescue crates in pounds
e3: Sort perishable crates ahead of shelf-stable boxes
e4: Prioritize items expiring within two days at the front of the distribution line

### control-haiku | gm040
Original: If the cold-truck driver is running more than 30 minutes late, text our morning volunteers to push setup back so people aren't standing around in the cold.
Restated: If the cold-truck driver is more than 30 minutes late, text the morning volunteers to push setup back.
Points:
e1: Trigger volunteer notice when the cold-truck driver is more than 30 minutes late
e2: Use 30 minutes of delay as the threshold for pushing setup back
e3: Text morning volunteers to delay arrival for setup
e4: Delay setup so volunteers are not waiting outside in the cold

### control-haiku | gm041
Original: Estimate household boxes using last month's turnout plus a rough 15% cushion, and mark that number tentative until check-in closes at 10 AM.
Restated: Estimate household boxes as last month's turnout plus 15%, and mark that number tentative until check-in closes at 10 AM.
Points:
e1: Base household box estimates on last month's turnout plus a 15% cushion
e2: Mark the box estimate as tentative until final check-in closes
e3: Lock final turnout count when check-in closes at 10 AM

### control-haiku | gm042
Original: After distribution, compare what was left over against what we received so our buyer knows which bulk items to trim next week, and keep our board treasurer's poundage tally separate from our rough dock count.
Restated: After distribution, compare leftovers against what was received, tell the buyer which bulk items to trim next week, and keep the board treasurer's poundage tally separate from the rough dock count.
Points:
e1: Compare leftover stock against received quantities after distribution
e2: Track leftover deltas so the buyer knows which bulk items to trim next week
e3: Keep the board treasurer's official poundage tally separate from rough dock estimates

### control-haiku | gm043
Original: When a foster dog is cleared medically by the vet and passes its behavior check with our trainer, open the adoption listing and notify the top 3 approved applicants on the waitlist.
Restated: When a foster dog is medically cleared by the vet and passes the trainer's behavior check, open the adoption listing and notify the top 3 approved applicants on the waitlist.
Points:
e1: Wait for both vet medical clearance and trainer behavior sign-off before opening adoption
e2: Gate publishing the adoption listing on dual clearance
e3: Select the top 3 approved applicants from the waitlist
e4: Notify the top 3 approved waitlist applicants once listed

### control-haiku | gm044
Original: Give the first applicant 24 hours to reply and schedule a meet-and-greet; if they don't answer after one reminder text, move down to the next person on the list.
Restated: Give the first applicant 24 hours to reply and schedule a meet-and-greet; if no answer after one reminder text, move to the next person on the list.
Points:
e1: Give the first applicant 24 hours to reply and book a meet-and-greet
e2: Send one reminder text before treating the applicant as unresponsive
e3: Fall back to the next applicant on the waitlist if no response arrives
e4: Reach out via reminder text before advancing the waitlist

### control-haiku | gm045
Original: If an adoption falls through during the two-week trial home stay, reopen the dog's earlier profile with its foster notes intact instead of starting from scratch.
Restated: If an adoption falls through during the two-week trial home stay, reopen the dog's earlier profile and keep the foster notes intact rather than starting from scratch.
Points:
e1: Handle failed adoptions occurring during the trial home stay
e2: Define the trial home stay window as two weeks
e3: Reopen the dog's prior profile version with foster notes intact rather than creating a blank profile

### control-haiku | gm046
Original: Members can borrow up to 5 tools for 7 days; when a power tool comes back, put it on the inspection bench first and don't return it to the shelf until a shop volunteer checks the cord and blade.
Restated: Let members borrow up to 5 tools for 7 days; when a power tool returns, put it on the inspection bench so a shop volunteer checks the cord and blade before it goes back on the shelf.
Points:
e1: Cap member loans at 5 tools for a 7-day borrowing window
e2: Route returned power tools to the inspection bench before returning them to the shelf
e3: Block re-shelving until cord and blade inspection passes
e4: Assign power-tool safety inspection to a shop volunteer

### control-haiku | gm047
Original: If someone returns a tool late, waive the $1-a-day fee automatically the first time, and send a friendly reminder every three days up to three times before pausing their borrowing privileges.
Restated: If a tool is returned late, automatically waive the $1-a-day fee the first time; send a friendly reminder every three days, up to three, then pause borrowing privileges after the third.
Points:
e1: Waive late fees only for a member's first late return
e2: Apply the $1-a-day late fee by default on subsequent late returns
e3: Repeat reminders every three days up to three attempts before pausing borrowing
e4: Send friendly late reminders before suspending privileges

### control-haiku | gm048
Original: Flag tools that feel sketchy or get frequent complaints even if they pass a quick glance, because keeping neighbors safe matters more than keeping shelves full.
Restated: Flag tools that feel sketchy or get frequent complaints, even if they pass a quick glance, and put neighbor safety ahead of keeping shelves full.
Points:
e1: Settle what makes a tool feel sketchy or receive frequent complaints
e2: Flag questionable tools for withdrawal even when they pass a visual check
e3: Prioritize neighbor safety over keeping tool shelves fully stocked

### control-haiku | gm049
Original: Ten days before each quarterly grant deadline, pull expenses tagged to that program from our bookkeeping ledger rather than staff spreadsheets, and round grant budget totals to the nearest whole dollar.
Restated: Ten days before each quarterly grant deadline, pull program expenses from the bookkeeping ledger, not staff spreadsheets, and round grant budget totals to the nearest whole dollar.
Points:
e1: Start pulling quarterly grant expenses ten days before each grant deadline
e2: Source program expenses from the bookkeeping ledger rather than staff spreadsheets
e3: Round grant budget totals to the nearest whole dollar

### control-haiku | gm050
Original: Have the program director review the narrative and the finance lead verify the numbers in parallel, and don't submit the packet until the executive director signs off on both.
Restated: Have the program director review the narrative and the finance lead verify the numbers in parallel, hold the packet until the executive director signs off on both, and submit only after that.
Points:
e1: Run program-director narrative review and finance-lead number verification in parallel
e2: Assign narrative review, number verification, and final sign-off to three distinct leaders
e3: Block grant packet submission until the executive director signs off on both parallel reviews

### control-haiku | gm051
Original: Every February 1, email returning gardeners to renew their plots by March 1; if a gardener hasn't logged their 6 volunteer workday hours from last year, hold their renewal for board review.
Restated: Every February 1, email returning gardeners to renew plots by March 1, check each gardener's logged 6 volunteer workday hours from last year, and hold renewal for board review if hours aren't logged.
Points:
e1: Send returning-gardener renewal emails every February 1
e2: Require plot renewals to be submitted by March 1
e3: Identify returning gardeners who logged fewer than 6 volunteer workday hours last year
e4: Hold renewals missing workday hours for board review instead of auto-approving

### control-haiku | gm052
Original: Any unclaimed plots after March 1 go to the waitlist in sign-up order, with priority given to seniors who need raised accessible beds.
Restated: After March 1, offer unclaimed plots to the waitlist in sign-up order, giving priority to seniors who need raised accessible beds.
Points:
e1: Release unclaimed plots immediately after the March 1 cutoff
e2: Assign unclaimed plots in waitlist sign-up order by default
e3: Prioritize seniors needing raised accessible beds ahead of general waitlist order

### control-haiku | gm053
Original: Whenever a severe storm watch is issued, text our certified chainsaw and generator volunteers to ask who's available for 4-hour shifts, and build a tentative roster as replies come in.
Restated: When a severe storm watch is issued, text the certified chainsaw and generator volunteers asking who's available for 4-hour shifts, and build a tentative roster as replies come in.
Points:
e1: Trigger volunteer outreach whenever a severe storm watch is issued
e2: Text certified chainsaw and generator volunteers to ask for shift availability
e3: Organize volunteer availability into 4-hour shifts
e4: Maintain the shift roster as tentative while replies are still arriving

### control-haiku | gm054
Original: Never send a solo volunteer to a flooded street—pair every driver with a spotter, and let the shift lead override a pairing if road conditions change suddenly.
Restated: Never send a solo volunteer to a flooded street; pair every driver with a spotter, but let the shift lead override a pairing if road conditions change suddenly.
Points:
e1: Prohibit dispatching any solo volunteer to a flooded street
e2: Pair every dispatched driver with a designated spotter
e3: Allow the shift lead to override pairings if road conditions shift suddenly

### control-haiku | gm055
Original: Every Friday, find new donations from the past week, pull out the top 10 gifts and any first-time donors who gave a generous amount, and assign them handwritten thank-you cards from board members.
Restated: Every Friday, find new donations from the past week, pull the top 10 gifts and first-time donors who gave generously, and assign handwritten thank-you cards from board members.
Points:
e1: Review newly received donations every Friday for the past week
e2: Pull the top 10 donations by gift size
e3: Define what threshold counts as a generous first-time gift
e4: Assign handwritten thank-you cards to board members

### control-haiku | gm056
Original: Check whether a donor's total giving this year is higher or lower than last year before drafting the note, so our board members thank loyal supporters appropriately.
Restated: Check whether a donor's total giving this year is higher or lower than last year, and choose the thank-you note's tone to match before drafting.
Points:
e1: Compare each donor's year-to-date giving against their prior-year total
e2: Check the year-over-year giving comparison before drafting the thank-you note
e3: Check giving history so board members recognize loyal supporters appropriately

### control-haiku | gm057
Original: As lab results come in from the reference lab, sort urgent abnormal values to the top, route them straight to the ordering doctor first, and hold routine normal labs for our afternoon patient calls.
Restated: As lab results come in, sort urgent abnormal values to the top and route them straight to the ordering doctor first, and hold routine normal labs for afternoon patient calls.
Points:
e1: Process lab results as they arrive from the reference lab
e2: Sort urgent abnormal results to the top of the queue
e3: Route urgent abnormal results to the doctor first and hold normal labs for afternoon calls
e4: Route urgent labs to the ordering doctor

### control-haiku | gm058
Original: If the ordering doctor is off shift and hasn't reviewed an urgent result within two hours, escalate it to the on-call physician so nothing waits overnight.
Restated: If the ordering doctor is off shift and an urgent result is unreviewed after two hours, escalate it to the on-call physician.
Points:
e1: Detect when the ordering doctor is off shift and has not reviewed an urgent lab
e2: Escalate if review has not happened within two hours
e3: Escalate to the on-call physician as the fallback reviewer
e4: Escalate promptly so urgent abnormal labs never wait overnight

### control-haiku | gm059
Original: When calling a patient with follow-up instructions, try up to three times over two days; if they still don't answer, send a certified letter and note that delivery is unconfirmed.
Restated: Call the patient with follow-up instructions up to three times over two days; if still no answer send a certified letter and note that delivery is unconfirmed.
Points:
e1: Attempt phone contact up to three times before changing channels
e2: Spread the three call attempts across two days
e3: Send a certified letter when phone outreach fails
e4: Record delivery status as unconfirmed until certified mail receipt is verified

### control-haiku | gm060
Original: If the lab later issues a corrected report, keep the original result visible in the chart alongside the amendment and alert the doctor immediately about what changed.
Restated: If the lab issues a corrected report, keep the original result visible in the chart alongside the amendment and alert the doctor immediately about what changed.
Points:
e1: Keep the original lab result visible alongside any later corrected report
e2: Highlight specifically what values changed in the amended report
e3: Alert the doctor immediately when a corrected lab report arrives

### control-haiku | gm061
Original: Two days after each knee-rehab visit, text the patient to ask how their pain level compares to their session baseline and whether they've done their stretches.
Restated: Two days after each knee-rehab visit, text the patient asking how their pain level compares to the session baseline and whether they've done their stretches.
Points:
e1: Trigger a patient check-in text two days after each knee-rehab visit
e2: Text the patient asking about current pain and stretch completion
e3: Compare reported pain level against the patient's session baseline

### control-haiku | gm062
Original: If they report sharp swelling or pain jumping by more than 3 points, flag me before their next appointment so I can adjust their plan instead of letting them push through it.
Restated: If a patient reports sharp swelling or pain up by more than 3 points, flag me before the next appointment so I can adjust the plan and not let them push through.
Points:
e1: Flag patients reporting sharp swelling or a pain jump of more than 3 points
e2: Clarify what wording from patients counts as sharp swelling
e3: Route pain-spike flags directly to the physical therapist before the next visit
e4: Review spikes early so the therapist can adjust the plan instead of letting the patient push through

### control-haiku | gm063
Original: Don't pause their regular check-in reminders unless I approve it, even if they skip answering once—just default to nudging them again the next evening.
Restated: Don't pause regular check-in reminders unless I approve, even if the patient skips once; nudge again the next evening.
Points:
e1: Require therapist approval before pausing a patient's regular check-in reminders
e2: Default to keeping check-in reminders active even after one skipped reply
e3: Re-nudge a non-responding patient the next evening

### control-haiku | gm064
Original: Five days before a patient's monthly refill bundle is due, check their insurance coverage and our shelf stock at the same time, and only queue the fill if both clear.
Restated: Five days before the monthly refill bundle is due, check insurance coverage and shelf stock at the same time, and queue the fill only if both clear.
Points:
e1: Begin monthly refill-bundle checks five days before the due date
e2: Check insurance coverage and shelf stock in parallel and join before queueing
e3: Only queue the refill fill once both insurance and stock checks clear

### control-haiku | gm065
Original: If a doctor's e-prescription conflicts with the discharge list from the hospital, treat the newer hospital discharge summary as provisional until my tech calls the prescriber to confirm.
Restated: If an e-prescription conflicts with the hospital discharge list, treat the newer discharge summary as provisional and hold until the tech calls the prescriber to confirm.
Points:
e1: Recognize conflicts between the doctor's e-prescription and the hospital discharge list
e2: Treat the newer hospital discharge summary as provisional rather than final
e3: Assign verification calling to the pharmacy technician
e4: Have the technician call the prescriber to confirm the right medication list

### control-haiku | gm066
Original: Every month, find patients who are more than six months past their last cleaning, text the ones who prefer texts and mail postcards to everyone else, starting with patients whose insurance resets in December.
Restated: Every month, find patients more than six months past their last cleaning, text those who prefer texts, mail postcards to everyone else, and start with patients whose insurance resets in December.
Points:
e1: Run the hygiene recall outreach every month
e2: Select patients more than six months past their last cleaning
e3: Text patients who prefer texts and mail postcards to everyone else
e4: Default to mailed postcards when text preference is not set, starting with December insurance resets

### control-haiku | gm067
Original: When a same-day hygiene slot opens up, pull the top 5 flexible waitlist patients who live nearby and offer it one by one until someone grabs it.
Restated: When a same-day hygiene slot opens, pull the top 5 flexible nearby waitlist patients, offer the slot one by one, and stop when someone takes it.
Points:
e1: Trigger waitlist filling whenever a same-day hygiene slot opens up
e2: Pull the top 5 flexible waitlist patients
e3: Define what counts as flexible and living nearby
e4: Offer the slot sequentially one by one until someone accepts

### control-haiku | gm068
Original: At each morning visit, have the aide check the pillbox against the printed care sheet, record blood pressure and weight in pounds rounded to one decimal place, and flag any missed evening doses.
Restated: At each morning visit, the aide checks the pillbox against the printed care sheet, records blood pressure and weight in pounds rounded to one decimal, and flags any missed evening doses.
Points:
e1: Have the home health aide perform the morning pillbox and vitals check
e2: Check the pillbox against the printed care sheet before logging vitals and missed doses
e3: Record client weight in pounds rounded to one decimal place
e4: Flag any missed evening medication doses

### control-haiku | gm069
Original: If a client's weight jumps by more than 3 pounds in two days compared to earlier this week, call the family caregiver and the visiting nurse right away so we catch fluid buildup early.
Restated: If a client's weight jumps by more than 3 pounds in two days compared to earlier this week, call the family caregiver and the visiting nurse right away.
Points:
e1: Detect a client weight increase of more than 3 pounds compared to earlier in the week
e2: Evaluate the weight jump specifically across a two-day span
e3: Call both the family caregiver and the visiting nurse right away
e4: Alert immediately so the team catches fluid buildup early

### control-haiku | gm070
Original: Eight weeks after a whole-blood donor's last successful donation, invite them to book at the next neighborhood drive, unless they were deferred for low iron—in that case wait until the nurse clears them.
Restated: Eight weeks after a whole-blood donor's last successful donation, invite them to book at the next neighborhood drive, but skip anyone deferred for low iron until the nurse clears them.
Points:
e1: Wait eight weeks after a donor's last successful whole-blood donation before inviting them
e2: Invite eligible donors to book at the next neighborhood blood drive
e3: Exclude donors deferred for low iron from automatic invitations
e4: Gate re-inviting deferred donors on clearance from a nurse

### control-haiku | gm071
Original: If we need to cancel a drive because of snow, roll back every confirmed appointment cleanly, notify donors right away, and offer them first pick at the rescheduled date.
Restated: If the drive is cancelled because of snow, roll back every confirmed appointment, notify donors right away, and offer them first pick at the rescheduled date.
Points:
e1: Trigger snow-cancellation handling when a blood drive must be called off
e2: Roll back every confirmed appointment cleanly without leaving stale bookings
e3: Notify affected donors right away and offer first pick at the rescheduled drive

### control-haiku | gm072
Original: Twice a day at 8 AM and 4 PM, log the vaccine fridge temperature in Celsius from the digital probe—not the door dial—and alert the clinic manager immediately if it drifts outside 2 to 8 degrees.
Restated: At 8 AM and 4 PM, log the vaccine fridge temperature in Celsius from the digital probe, not the door dial, and alert the clinic manager immediately if it drifts outside 2 to 8 degrees.
Points:
e1: Log vaccine fridge temperature twice daily at 8 AM and 4 PM
e2: Record temperature specifically in degrees Celsius
e3: Use the digital probe reading rather than the door dial as the authoritative source
e4: Alert the clinic manager immediately if temperature drifts outside 2 to 8 degrees

### control-haiku | gm073
Original: If there's an out-of-range reading, quarantine the vaccines as uncertain until the state health department advises whether the batch is still usable, rather than throwing them out prematurely.
Restated: If a reading is out of range, quarantine the vaccines as uncertain and wait for state health department advice on whether the batch is usable, rather than throwing them out prematurely.
Points:
e1: Quarantine vaccines whenever an out-of-range temperature reading occurs
e2: Mark quarantined vaccine batches as uncertain usability rather than spoiled
e3: Wait for state health department guidance before deciding disposal or use
e4: Quarantine instead of discarding so usable vaccines are not thrown out prematurely

### control-haiku | gm074
Original: Every Tuesday night, ping the group chat to check who can make Sunday's game; if at least 4 of our 5 players confirm by Thursday noon, lock in the session, otherwise fall back to a board game night.
Restated: Every Tuesday night, ping the group chat asking who can make Sunday's game; if at least 4 of 5 confirm by Thursday noon lock in the session, otherwise fall back to board game night.
Points:
e1: Ping the tabletop group chat every Tuesday night for Sunday attendance
e2: Ask players in the group chat to confirm attendance
e3: Require at least 4 of 5 player confirmations by Thursday noon
e4: Fall back to a board game night if quorum is not met

### control-haiku | gm075
Original: When we split treasure after a dungeon, divide gold coins evenly and round down to whole gold pieces, putting the leftover copper into the party fund so nobody argues over pennies.
Restated: After the dungeon, divide the gold coins evenly rounding down to whole gold pieces, and put the leftover copper into the party fund.
Points:
e1: Divide gold evenly and round each player's share down to whole gold pieces
e2: Route leftover copper change into the shared party fund by default
e3: Put remainder into the party fund so players do not argue over pennies

### control-haiku | gm076
Original: Track who holds each magic item using my GM notebook as the tiebreaker if players' character sheets disagree, and mark unappraised items as rough guesses until the wizard identifies them.
Restated: Track who holds each magic item, use the GM notebook as tiebreaker if character sheets disagree, and mark unappraised items as rough guesses until the wizard identifies them.
Points:
e1: Use the GM notebook as the tiebreaker when player character sheets disagree on item ownership
e2: Mark unappraised magic items as rough guesses until identified
e3: Wait for the party wizard to identify unappraised items

### control-haiku | gm077
Original: If we retcon a bad combat ruling at the start of the next session, let me roll back everyone's hit points and spell slots to the end of the previous night cleanly.
Restated: If a bad combat ruling is retconned at the start of the next session, roll everyone's hit points and spell slots back to the end of the previous night.
Points:
e1: Allow rollback when the group agrees to retcon a bad combat ruling at the next session
e2: Restore every character's hit points and spell slots cleanly to the end of the prior session

### control-haiku | gm078
Original: Close registration 15 minutes before Round 1, run all four tables at the same time for 45 minutes, and don't post Round 2 pairings until every table turns in its signed score slip.
Restated: Close registration 15 minutes before Round 1, run all four tables at once for 45 minutes, and don't post Round 2 pairings until every table has turned in a signed score slip.
Points:
e1: Close registration 15 minutes before Round 1 and cap round play at 45 minutes
e2: Run all four tournament tables in parallel and join when every table finishes
e3: Require a signed score slip from every table before advancing
e4: Post Round 2 pairings only after all Round 1 signed slips are collected

### control-haiku | gm079
Original: Rank players by total wins first and point margin second, and advance the top 8 to the knockout bracket—if there's still a tie for 8th, use head-to-head results as the fallback.
Restated: Rank players by total wins then point margin, advance the top 8 to the knockout bracket, and use head-to-head results if there's a tie for 8th.
Points:
e1: Rank players by total wins first, point margin second, and advance the top 8
e2: Use head-to-head results as the tiebreaker fallback for 8th place

### control-haiku | gm080
Original: If a player reports a scoring mistake before the next round starts, let the head judge fix the slip and recalculate the standings while keeping a record of the original score.
Restated: If a player reports a scoring mistake before the next round starts, let the head judge fix the slip and recalculate standings, keeping a record of the original score.
Points:
e1: Allow score corrections only if reported before the next round starts
e2: Restrict score-slip fixes to the head judge
e3: Recalculate standings after a fix while preserving a record of the original score

### control-haiku | gm081
Original: After Thursday night bowling, compute each bowler's handicap as 90% of the difference between 220 and their season average, rounded down to a whole pin, and show how much each bowler's average moved since last week.
Restated: After Thursday night bowling, compute handicap as 90% of (220 minus season average), rounded down to a whole pin, and show how much each bowler's average moved since last week.
Points:
e1: Recompute bowling handicaps after Thursday night league play
e2: Calculate handicap as 90% of (220 minus season average) rounded down to a whole pin
e3: Display how much each bowler's average changed since the previous week

### control-haiku | gm082
Original: For brand-new subs who don't have nine games yet, use a provisional average from their first night and mark their scores tentative until the league president checks them.
Restated: For brand-new subs with fewer than nine games, use the provisional average from their first night and mark their scores tentative until the league president checks them.
Points:
e1: Apply provisional rules to brand-new substitutes with fewer than nine games bowled
e2: Assign a provisional first-night average and mark scores tentative
e3: Keep substitute scores tentative until checked by the league president

### control-haiku | gm083
Original: Every Monday, invite raiders who signed up by Sunday midnight, prioritizing people who sat on the bench last week so everyone gets fair playtime, and fill missing healer spots before extra damage dealers.
Restated: Every Monday, invite raiders who signed up by Sunday midnight, prioritizing people who sat on the bench last week, and fill missing healer spots before extra damage dealers.
Points:
e1: Send raid invitations every Monday
e2: Include only raiders who signed up by Sunday midnight
e3: Prioritize previously benched players and fill healer slots before extra damage dealers
e4: Rotate benched players in first so everyone gets fair playtime

### control-haiku | gm084
Original: If someone hasn't confirmed 30 minutes before raid start, ping them twice five minutes apart before pulling in a standby player from the guild list.
Restated: If someone hasn't confirmed 30 minutes before the raid, ping them twice five minutes apart, and if still no confirmation pull a standby player from the guild list.
Points:
e1: Check confirmation status 30 minutes before raid start
e2: Ping unconfirmed players twice, five minutes apart
e3: Send direct pings to unconfirmed raiders
e4: Pull a standby player from the guild list as fallback if pings go unanswered

### control-haiku | gm085
Original: Every Wednesday, assign a center referee and two assistant referees to every Saturday match, making sure no teen ref is assigned to their own sibling's team or a game above their certification level.
Restated: Every Wednesday, assign a center referee and two assistants to every Saturday match, making sure no teen ref is on their sibling's team and no ref is above their certification level.
Points:
e1: Assign Saturday match referees every Wednesday
e2: Assign one center referee and two assistant referees per match
e3: Prevent assigning teen refs to a sibling's team or a match above their certification level

### control-haiku | gm086
Original: If a field gets rained out on Saturday morning, notify both coaches and all three refs at once, and mark those matches as needing makeup dates rather than forfeits.
Restated: If a field is rained out Saturday morning, notify both coaches and all three refs at once, and mark those matches as needing makeup dates, not forfeits.
Points:
e1: Trigger rainout handling if a field closes on Saturday morning
e2: Notify both coaches and all three referees simultaneously on a rainout
e3: Mark rained-out matches as needing makeup dates rather than finalized forfeits

### control-haiku | gm087
Original: After three swiss rounds, award booster packs to the top 4 finishers and anyone who went undefeated, rounding store-credit conversions to the nearest 50 cents.
Restated: After three Swiss rounds, award booster packs to the top 4 finishers and undefeated players, rounding store-credit conversions to the nearest 50 cents.
Points:
e1: Award prizes only after all three swiss rounds finish
e2: Award booster packs to the top 4 finishers plus any undefeated player
e3: Round store-credit conversions to the nearest 50 cents

### control-haiku | gm088
Original: Keep casual players paired gently in the first round if possible, and let players undo a mistaken drop from the event if they tell me before the next round pairs.
Restated: Pair casual players gently in the first round if possible, and let players undo a mistaken drop if they tell me before the next round pairs.
Points:
e1: Settle what counts as a casual player and a gentle first-round pairing
e2: Allow undoing a drop only if the player asks before the next round pairs
e3: Reverse a mistaken player drop cleanly so they re-enter pairings

### control-haiku | gm089
Original: Between each round, tally answer sheets in order, double the score on each team's chosen joker round, and read out the top 3 teams so the room stays competitive.
Restated: Between rounds, tally the answer sheets in order, double the score on each team's chosen joker round, and read out the top 3 teams.
Points:
e1: Tally trivia answer sheets in round order between rounds
e2: Double the points on each team's selected joker round
e3: Announce the top 3 teams on the leaderboard
e4: Read out the top 3 teams specifically to keep the room competitive

### control-haiku | gm090
Original: If a team writes an answer that's close enough to debate, hold their point as provisional while I check my reference card—and my answer sheet beats Wikipedia if a table argues.
Restated: If a team's answer is close enough to debate, mark their point provisional and check the reference card; the answer sheet beats Wikipedia if a table argues.
Points:
e1: Judge whether a team's answer is close enough to debate
e2: Hold debated points as provisional while verifying
e3: Treat the host's reference answer sheet as authoritative over Wikipedia

### control-haiku | gm091
Original: Before band camp starts, check out one uniform and one school-owned instrument per student, have a parent co-sign the care agreement, and don't issue marching shoes until the student's sizing is verified.
Restated: Before band camp, check out one uniform and one school instrument per student, get a parent co-signed care agreement, and withhold marching shoes until the student's sizing is verified.
Points:
e1: Complete uniform and instrument checkout before band camp starts
e2: Require a parent co-signature on the care agreement and verified sizing before issuing shoes
e3: Assign care-agreement co-signing to a parent

### control-haiku | gm092
Original: If a horn comes back dented after a Friday game, log it for the repair shop first and issue a loaner from the backup rack so the student doesn't miss Monday rehearsal.
Restated: If a horn comes back dented after the Friday game, log it for the repair shop first, then issue a loaner from the backup rack so the student can attend Monday rehearsal.
Points:
e1: Trigger repair-and-loaner handling if a horn returns dented after a Friday game
e2: Log the damaged horn for the repair shop before issuing a replacement
e3: Issue a loaner instrument from the backup rack as the fallback
e4: Provide a loaner promptly so the student does not miss Monday rehearsal

### control-haiku | gm093
Original: Track uniform dry-cleaning batches by garment tag rather than student name in case kids swap jackets, and remind section leaders every Thursday to collect missing plumes.
Restated: Track uniform dry-cleaning batches by garment tag, not student name, and every Thursday remind section leaders to collect missing plumes.
Points:
e1: Track dry-cleaning batches by garment tag ID rather than student name
e2: Send plume-collection reminders every Thursday
e3: Assign missing-plume collection to section leaders
e4: Remind section leaders weekly to gather missing plumes

### control-haiku | gm094
Original: At the end of the season, compare returned gear against the August checkout sheet and flag anything worn out or missing before releasing senior clearance forms.
Restated: At the end of the season, compare returned gear against the August checkout sheet and flag anything worn out or missing, before releasing the senior clearance forms.
Points:
e1: Compare end-of-season returned gear against the August checkout sheet
e2: Define what degree of wear counts as worn out versus normal use
e3: Hold senior clearance forms until missing or worn-out gear is resolved

### control-haiku | gm095
Original: Six weeks before each wedding, ask the couple for their processional song choices and confirm whether they want outdoor amplification; if they haven't replied in ten days, follow up once a week.
Restated: Six weeks before the wedding, ask the couple for processional song choices and confirm whether they want outdoor amplification; if no reply in ten days, follow up once a week.
Points:
e1: Send song and amplification questions six weeks before each wedding, waiting ten days for a reply
e2: Ask the couple for processional songs and outdoor amplification preference
e3: Follow up once a week if the couple has not replied after ten days

### control-haiku | gm096
Original: Have our arranger transcribe any custom pop song while our cellist checks the venue's shade and power setup, and lock the gig sheet only when both are done.
Restated: Have the arranger transcribe the custom pop song and the cellist check the venue's shade and power, and lock the gig sheet only when both are done.
Points:
e1: Run custom song transcription and venue shade-and-power checks in parallel, joining when both finish
e2: Assign transcription to the arranger and venue logistics checks to the cellist
e3: Lock the gig sheet only after both parallel tasks are complete

### control-haiku | gm097
Original: If the couple changes their aisle song in the final week, keep the previous setlist version handy in case they change their mind back at rehearsal, and default to our classic Pachelbel arrangement if the new sheet music isn't ready.
Restated: If the couple changes the aisle song in the final week, keep the previous setlist version handy, and if the new sheet music isn't ready default to the classic Pachelbel arrangement.
Points:
e1: Apply late-change handling during the final week before the wedding
e2: Retain the previous setlist version in case the couple reverts at rehearsal
e3: Default to the classic Pachelbel arrangement if custom sheet music is not ready

### control-haiku | gm098
Original: Track weekly rehearsal attendance by voice part, and two weeks before the concert check who missed more than three rehearsals so section leaders can run catch-up sessions with them.
Restated: Track weekly rehearsal attendance by voice part, and two weeks before the concert list who missed more than three rehearsals so section leaders can run catch-up sessions with them.
Points:
e1: Track choir rehearsal attendance weekly by voice part
e2: Run the missed-rehearsal check two weeks before the concert
e3: Identify singers who missed more than three rehearsals
e4: Assign catch-up rehearsal sessions to section leaders

### control-haiku | gm099
Original: Mark singers who said they might travel on concert weekend as tentative so I know whether our tenor section is actually thin before recruiting a ringer.
Restated: Mark singers who might travel on concert weekend as tentative, check whether the tenor section is actually thin, and recruit a ringer only if needed.
Points:
e1: Mark singers who might travel on concert weekend as tentative
e2: Define how few singers make the tenor section actually thin
e3: Track tentative attendance specifically to decide whether to recruit a ringer

### control-haiku | gm100
Original: Hold a studio booking as tentative until the band pays a 50% deposit within 48 hours; if they miss the deposit window, release the room and notify the next artist who asked for that weekend.
Restated: Hold the studio booking as tentative and require a 50% deposit within 48 hours; if the window is missed, release the room and notify the next artist who asked for that weekend.
Points:
e1: Hold new studio bookings as tentative until deposit payment
e2: Require the 50% deposit within 48 hours
e3: Confirm the studio booking only once the 50% deposit clears
e4: Notify the next inquiring artist if the room is released for non-payment

### control-haiku | gm101
Original: Bill studio time rounded up to the nearest half-hour, and keep numbered mix versions every time the band requests tweaks so we can always go back to an earlier vocal balance.
Restated: Bill studio time rounded up to the nearest half-hour, and keep numbered mix versions each time the band requests tweaks.
Points:
e1: Bill studio session time rounded up to the nearest half-hour
e2: Save numbered mix versions for every round of band tweak requests
e3: Preserve mix versions so the engineer can revert to an earlier vocal balance

### control-haiku | gm102
Original: Every Sunday evening, text parents a reminder of the week's lesson times; if a family cancels at least 24 hours ahead, grant a makeup credit valid for 60 days, otherwise charge the regular lesson.
Restated: Every Sunday evening, text parents the week's lesson times; if a family cancels at least 24 hours ahead grant a makeup credit valid for 60 days, otherwise charge the regular lesson.
Points:
e1: Send weekly lesson reminders every Sunday evening
e2: Text parents the upcoming week's lesson times
e3: Require 24-hour advance cancellation notice and expire makeup credits after 60 days
e4: Grant a makeup credit for timely cancellations and charge the regular fee otherwise

### control-haiku | gm103
Original: Skip the strict 24-hour rule when a child wakes up sick, and compare each student's practice minutes this week against last week before picking recital pieces.
Restated: Skip the strict 24-hour rule when a child wakes up sick, and compare each student's practice minutes this week against last week before picking recital pieces.
Points:
e1: Waive the strict 24-hour cancellation rule when a child wakes up sick
e2: Compare each student's practice minutes this week against last week
e3: Review weekly practice progress before selecting recital pieces

### control-haiku | gm104
Original: Schedule load-in at 5 PM, run soundcheck from headliner down to opener in reverse order, and don't open the front doors until both the sound engineer and the door manager give the thumbs-up.
Restated: Schedule load-in at 5 PM, run soundcheck in reverse from headliner down to opener, and don't open the front doors until the sound engineer and door manager both give a thumbs-up.
Points:
e1: Schedule band load-in at 5 PM
e2: Run soundcheck in reverse bill order from headliner down to opener
e3: Wait for both the sound engineer and the door manager in parallel
e4: Gate opening front doors on thumbs-up from both leads

### control-haiku | gm105
Original: At midnight, settle band payouts using the ticket scanner count first and the cash drawer tally only for walk-ups, rounding each band's split to the nearest whole dollar.
Restated: At midnight, settle band payouts using the ticket scanner count first, use the cash drawer tally only for walk-ups, and round each band's split to the nearest whole dollar.
Points:
e1: Settle band payouts at midnight
e2: Use the ticket scanner count as primary and the cash drawer tally only for walk-ups
e3: Round each band's payout split to the nearest whole dollar

### control-haiku | gm106
Original: Every Monday morning, tally DJ play logs from the past seven days, rank the top 30 albums to submit to the college chart, and highlight the biggest climbers compared to last week.
Restated: Every Monday morning, tally DJ play logs from the past seven days, rank the top 30 albums to submit to the college chart, and highlight the biggest climbers compared to last week.
Points:
e1: Tally DJ play logs every Monday morning
e2: Aggregate play logs covering the past seven days
e3: Rank the top 30 albums for college chart submission
e4: Highlight the biggest chart climbers compared to the previous week

### control-haiku | gm107
Original: Exclude any track marked explicit during daytime hours, and if a DJ forgot to log a set in the booth binder, treat the streaming log as the fallback source.
Restated: Exclude any track marked explicit during daytime hours, and if the DJ forgot to log a set in the booth binder, use the streaming log as a fallback.
Points:
e1: Exclude tracks marked explicit during daytime broadcast hours
e2: Fall back to the streaming log when a DJ forgets to log a set in the booth binder
e3: Prefer the booth binder over the streaming log when both exist

### control-haiku | gm108
Original: Every morning at 6:30 AM, water the raised beds for 20 minutes unless my backyard rain gauge measured more than half an inch of rain in the last 24 hours—trust the gauge over the weather app.
Restated: Every morning at 6:30, check the backyard rain gauge; if it shows more than half an inch in the last 24 hours skip watering, otherwise water the raised beds for 20 minutes, trusting the gauge over the weather app.
Points:
e1: Run the raised-bed watering routine every morning at 6:30 AM
e2: Water for 20 minutes and check rainfall over the previous 24 hours
e3: Skip watering if measured rainfall exceeded half an inch
e4: Trust the backyard rain gauge over the weather app for rainfall totals

### control-haiku | gm109
Original: During heat waves when it's super hot, add an evening misting for the lettuce seedlings and remind me to pull the shade cloth over them before lunch.
Restated: During heat waves, add evening misting for the lettuce seedlings and remind me before lunch to pull shade cloth over them.
Points:
e1: Settle what temperature threshold counts as super hot during a heat wave
e2: Add an evening misting for lettuce seedlings only during heat waves
e3: Remind the gardener to pull shade cloth over seedlings
e4: Deliver the shade-cloth reminder before lunch

### control-haiku | gm110
Original: Count back six weeks from our average last frost date to start tomato seeds indoors, keeping the planting-out date tentative until the ten-day forecast looks safe.
Restated: Count back six weeks from the average last frost date, start tomato seeds indoors on that date, and keep the planting-out date tentative until the ten-day forecast looks safe.
Points:
e1: Count backward six weeks from the average last frost date to schedule indoor seed starting
e2: Keep the outdoor planting date tentative until the ten-day forecast looks safe
e3: Start tomato seeds indoors first before moving to outdoor planting

### control-haiku | gm111
Original: Log weekly harvest weights in ounces and compare this summer's tomato yield against last year's so I know which varieties are actually worth planting again.
Restated: Log weekly harvest weights in ounces, compare this summer's tomato yield to last year's, and identify which varieties are worth planting again.
Points:
e1: Log weekly harvest weights in ounces
e2: Compare this summer's tomato yield against last year's yield
e3: Track year-over-year yield to decide which varieties are worth planting again

### control-haiku | gm112
Original: On the first of every month, split the electric, gas, and internet bills evenly across all four roommates rounded up to the nearest cent, and text everyone what they owe Alex.
Restated: On the first of every month, split the electric, gas, and internet bills evenly across four roommates, round each share up to the nearest cent, and text each roommate what they owe Alex.
Points:
e1: Run the shared utility bill split on the first of every month
e2: Split electric, gas, and internet bills evenly across four roommates rounded up to the nearest cent
e3: Text every roommate their calculated share
e4: Name Alex as the payee everyone owes

### control-haiku | gm113
Original: Rotate kitchen deep-cleaning every Sunday among whoever is home that weekend; if someone is out of town, skip them this week and put them first in line next Sunday.
Restated: Rotate kitchen deep-cleaning each Sunday among roommates home that weekend; skip anyone out of town and put them first in line next Sunday.
Points:
e1: Rotate kitchen deep-cleaning duty every Sunday
e2: Skip any roommate who is out of town that weekend
e3: Place a skipped roommate first in line for the following Sunday's rotation

### control-haiku | gm114
Original: If a roommate hasn't paid their utility share after five days, nudge them gently every two days—and if someone accidentally logs a grocery receipt twice, let them undo it cleanly without messing up everyone's totals.
Restated: If a roommate hasn't paid their utility share after five days, nudge gently every two days; if someone logged a grocery receipt twice, let them undo it cleanly and keep everyone's totals correct.
Points:
e1: Wait five days before nudging an unpaid utility share
e2: Repeat payment nudges every two days until paid
e3: Keep utility payment reminders gentle in tone
e4: Allow undoing a duplicate grocery receipt entry cleanly without corrupting shared totals

### control-haiku | gm115
Original: Every Thursday night, check what's left in the fridge first, plan five quick weeknight dinners around what needs to be used up, and text my partner the grocery list before Friday's store run.
Restated: Every Thursday night, check what's left in the fridge first, plan five quick weeknight dinners around what needs to be used up, and text my partner the grocery list before Friday's store run.
Points:
e1: Check leftover fridge ingredients first before planning weeknight dinners
e2: Clarify what counts as a quick weeknight dinner
e3: Text the finished grocery list to the partner
e4: Send the grocery list before Friday's store run

### control-haiku | gm116
Original: Keep peanut-free snacks on the default list for school lunches, and don't add expensive specialty ingredients unless both of us agree it's for a weekend meal.
Restated: Keep peanut-free snacks on the default school lunch list, and add expensive specialty ingredients only if we both agree it's for a weekend meal.
Points:
e1: Include peanut-free school-lunch snacks on the grocery list by default
e2: Allow expensive specialty ingredients only for weekend meals
e3: Require mutual agreement from both partners before adding specialty ingredients

### control-haiku | gm117
Original: Collect at least three written bids for the kitchen cabinets, rank them by total cost after checking whether demolition and haul-away are included, and hold off hiring anyone until our references call back.
Restated: Collect at least three written bids for kitchen cabinets, check whether demolition and haul-away are included, rank by total cost, and don't hire anyone until references call back.
Points:
e1: Collect at least three written bids and rank them by total cost
e2: Verify whether demolition and haul-away are included before comparing totals
e3: Hold off hiring any contractor until references call back
e4: Rank complete bids first and complete reference checks before signing

### control-haiku | gm118
Original: Wait for both the plumber's rough-in inspection and the electrician's permit sign-off before letting the drywall crew close the walls, because tearing it back open would cost a fortune.
Restated: Wait for the plumber's rough-in inspection and the electrician's permit sign-off, and only then let the drywall crew close the walls.
Points:
e1: Wait for both the plumber's rough-in inspection and the electrician's permit sign-off in parallel
e2: Block drywall wall-closing until both trade sign-offs pass
e3: Track separate inspection ownership for the plumber, electrician, and drywall crew
e4: Gate drywall closure because reopening finished walls would cost a fortune

### control-haiku | gm119
Original: Twice a year in April and October, schedule gutter cleaning, furnace filter swaps, and smoke detector battery checks, splitting the visits between me and my brother so Dad doesn't climb any ladders.
Restated: Twice a year in April and October, schedule gutter cleaning, furnace filter swaps, and smoke detector battery checks, split the visits between me and my brother, and keep Dad off ladders.
Points:
e1: Schedule seasonal home maintenance twice a year in April and October
e2: Split maintenance visits between the adult child and brother
e3: Coordinate family visits specifically so Dad never climbs a ladder

### control-haiku | gm120
Original: If the handyman doesn't confirm our appointment within three days, retry once and then fall back to our neighborhood backup guy, and text Dad the evening before so he expects someone at the door.
Restated: If the handyman doesn't confirm within three days, retry once; if still nothing fall back to the neighborhood backup guy, and text Dad the evening before so he expects someone at the door.
Points:
e1: Wait up to three days for the primary handyman to confirm
e2: Retry contacting the handyman once before switching
e3: Fall back to the neighborhood backup handyman if unconfirmed
e4: Text Dad the evening before the visit so he expects someone at the door

### control-haiku | gm121
Original: One week before we fly out, confirm our cat sitter's keys and feeding schedule while my spouse pauses the mail and checks everyone's passports, and remind us two nights before to charge all the travel gear.
Restated: One week before flying, confirm the cat sitter's keys and feeding schedule and have my spouse pause the mail and check everyone's passports, and two nights before remind everyone to charge travel gear.
Points:
e1: Trigger trip prep one week before departure and gear-charging reminder two nights before
e2: Confirm cat sitter logistics in parallel with spouse pausing mail and checking passports
e3: Assign mail pause and passport checks to the spouse
e4: Send a reminder two nights before to charge travel gear

### control-haiku | gm122
Original: If our flight time shifts, update the airport shuttle pickup first and hold the sitter's return date as tentative until the airline sends a confirmed itinerary.
Restated: If the flight time shifts, update the airport shuttle pickup first, hold the sitter's return date as tentative, and confirm it once the airline sends a confirmed itinerary.
Points:
e1: Trigger itinerary updates whenever the flight time shifts
e2: Update airport shuttle pickup first before finalizing sitter return dates
e3: Hold the cat sitter's return date as tentative until the airline confirms the itinerary

### control-haiku | gm123
Original: Remind me to book an oil change every 5,000 miles or every six months, whichever comes first, using the car's odometer reading rather than my trip-tracking app estimate.
Restated: Remind me to book an oil change every 5,000 miles or six months, whichever comes first, using the car's odometer reading, not the trip-tracking app's estimate.
Points:
e1: Trigger an oil-change reminder at 5,000 miles or six months, whichever comes first
e2: Use six months as the maximum calendar interval between oil changes
e3: Use the car's odometer reading rather than the trip-tracking app estimate
e4: Remind the driver to book the oil change

### control-haiku | gm124
Original: Compare my fuel efficiency in miles per gallon against my winter and summer averages, and flag any drop of more than 10% so I remember to check tire pressure or air filters before a road trip.
Restated: Compare fuel efficiency in mpg against the winter and summer averages, flag any drop of more than 10%, and remind me to check tire pressure or air filters before a road trip.
Points:
e1: Measure fuel efficiency in miles per gallon
e2: Compare current mpg against seasonal winter and summer averages
e3: Flag any efficiency drop exceeding 10%
e4: Flag drops so the driver checks tire pressure or air filters before a road trip

