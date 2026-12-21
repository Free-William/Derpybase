### gemini | cb001
Original: Which three loaves sold out earliest on Saturdays?
Restated: Show me the three loaf types with the earliest sell-out time among sales from a week ago that have a sell-out time recorded.
Points:
e1: three earliest sellouts
e2: Saturdays only

### gemini | cb002
Original: Only count days we baked at least twenty of that loaf.
Restated: How many different days did we bake at least 20 of the target loaf?
Points:
e1: minimum twenty baked
e2: match loaf and day

### gemini | cb003
Original: Can I see how that list changed since we raised prices?
Restated: Show what the loaf list looked like the day before the price raise compared with now, including which loaves were added and which were removed.
Points:
e1: compare rankings
e2: split at price increase

### gemini | cb004
Original: When a repair is picked up, text the rider a receipt.
Restated: When a repair is picked up, send a text to the rider with the receipt.
Points:
e1: pickup triggers text
e2: rider receives receipt

### gemini | cb005
Original: If it's a gift, send it to whoever paid instead.
Restated: Text the receipt to whoever should get it: the payer if the repair is a gift, otherwise the rider.
Points:
e1: gift exception
e2: substitute payer for rider

### gemini | cb006
Original: Show me net take by stall after card fees.
Restated: Work out each sale's net after the card fee, grouped by stall, and total the net per stall.
Points:
e1: subtract fees first
e2: separate stall totals

### gemini | cb007
Original: Round once at closing, to the nearest nickel.
Restated: When closing, take the total of the amounts in cents, round it to the nearest 5 cents.
Points:
e1: nearest five cents
e2: round only final total

### gemini | cb008
Original: Can we print envelopes while the invitations dry?
Restated: Print the envelopes and dry the invitations at the same time and wait for both to finish.
Points:
e1: overlap printing with drying
e2: shop prints envelopes

### gemini | cb009
Original: Hold the whole order until Jo signs off on a sample.
Restated: Ask Jo to sign off on a sample first, and hold the order, saying we're waiting for Jo, until Jo says yes.
Points:
e1: sample approval gates order
e2: Jo approves

### gemini | cb010
Original: If she says no, restore yesterday's design.
Restated: If Jo says no to the design, go back to the design as it was yesterday; otherwise keep the current design on the order.
Points:
e1: rejection triggers change
e2: recover yesterday's design

### gemini | cb011
Original: List leases ending in the next six weeks.
Restated: Show leases ending within 42 days from today.
Points:
e1: six weeks ahead
e2: use lease end date

### gemini | cb012
Original: Put empty units in a separate list so I can book cleaners.
Restated: Find the units with no tenant, and say it's so we can book cleaners.
Points:
e1: isolate vacancies
e2: plan cleaning

### gemini | cb013
Original: Flag orders that might miss the funeral.
Restated: For each order, hold it if the expected delivery might miss the funeral time.
Points:
e1: possible lateness
e2: funeral is deadline

### gemini | cb014
Original: Use the chapel's time if it disagrees with our ticket.
Restated: If the chapel time and ticket time are both given and differ, use both; otherwise use whichever one exists.
Points:
e1: chapel supplies time
e2: chapel wins conflict

### gemini | cb015
Original: Order enough oat milk to last through Friday.
Restated: Work out how much oat milk to order from the supplier: the forecast need over the coming days after the current week's cutoff, minus what we have on hand, and not below zero.
Points:
e1: include Friday
e2: enough depends on demand

### gemini | cb016
Original: Use last Friday's sales if the forecast is blank.
Restated: Get the sales figures for the relevant day, using the daily sales and falling back to the forecast if there are none.
Points:
e1: replace missing forecast
e2: prior Friday sales

### gemini | cb017
Original: Which alterations have we redone more than once?
Restated: Which alterations had more than one redo job?
Points:
e1: multiple reworks
e2: exclude single rework

### gemini | cb018
Original: Show who did the original fitting, too.
Restated: For each alteration with fitting jobs, who was the fitter on the oldest one?
Points:
e1: identify fitter
e2: first fitting only

### gemini | cb019
Original: Pair kids who chose different experiments.
Restated: Pair up kids who aren't doing the same experiment.
Points:
e1: different choices
e2: groups of two

### gemini | cb020
Original: Keep siblings apart even if one kid has to work alone.
Restated: Pair up kids who aren't from the same family.
Points:
e1: exclude sibling pairs
e2: allow solo work

### gemini | cb021
Original: Remind families three school days before books are due.
Restated: Remind each loan's family that books are due, using the last school day before the due date.
Points:
e1: contact families
e2: three instructional days before due

### gemini | cb022
Original: Skip anyone who's already renewed.
Restated: Which loans haven't been renewed?
Points:
e1: exclude renewals
e2: check before sending

### gemini | cb023
Original: Rank teams by wins, breaking ties on speaker points.
Restated: Rank the teams by speaker points, highest first, with wins as a tie-breaker, highest first.
Points:
e1: wins first
e2: speaker points break ties

### gemini | cb024
Original: Drop the lowest speaker score on each side first.
Restated: For each side, keep all but the lowest speaker score, dropping one score from the ordered list.
Points:
e1: minimum per side
e2: drop before ranking

### gemini | cb025
Original: How many full 30 cm strips can each class cut from its roll?
Restated: For each class, work out how many full 30 cm strips fit in its roll.
Points:
e1: thirty centimetres per strip
e2: round down per roll

### gemini | cb026
Original: Leave a metre untouched for the display.
Restated: For each class, work out the usable length of the roll after setting aside 100 cm, never below zero.
Points:
e1: reserve before dividing
e2: display material

### gemini | cb027
Original: Show students missing both forms as of noon.
Restated: Which students as of noon haven't turned in either form A or form B?
Points:
e1: neither form filed
e2: noon cutoff

### gemini | cb028
Original: Which cleared up since I last checked?
Restated: Which students are no longer missing since the last check?
Points:
e1: newly resolved cases
e2: previous personal check

### gemini | cb029
Original: Tell drivers when a stop moves more than a block.
Restated: If a stop's new location is more than a block from the old one, tell the drivers about the stop.
Points:
e1: stop relocation trigger
e2: block distance unclear

### gemini | cb030
Original: Wait until dispatch confirms the new address.
Restated: Hold the next step until dispatch confirms the new address.
Points:
e1: require confirmation
e2: dispatch confirms

### gemini | cb031
Original: Quiz me again on the fractions I missed.
Restated: Ask me about each distinct fraction the kids got wrong.
Points:
e1: repeat practice
e2: missed fractions only

### gemini | cb032
Original: Stop after I get four right in a row.
Restated: Keep going with the quiz until the last four answers are all correct.
Points:
e1: stop at streak
e2: four correct

### gemini | cb033
Original: Pack the soonest expiring boxes first.
Restated: Pack the boxes in order of expiry date.
Points:
e1: earliest expiry first
e2: packing order

### gemini | cb034
Original: Set aside anything dated today for walk-ins.
Restated: Assign today's boxes to walk-ins and show the boxes that are left.
Points:
e1: today's date only
e2: reserve for walk-ins

### gemini | cb035
Original: Which numbers in this draft came from interviews?
Restated: Which draft numbers came from interviews?
Points:
e1: interview source
e2: numbers in draft only

### gemini | cb036
Original: Mark rough estimates so readers don't take them as counts.
Restated: Mark any draft number that is a rough estimate as a guess, and leave the others as they are.
Points:
e1: approximate values
e2: prevent confusion with counts

### gemini | cb037
Original: Fill tonight's empty shifts with trained volunteers.
Restated: Find tonight's unfilled shifts today, and the trained volunteers.
Points:
e1: tonight only
e2: training required

### gemini | cb038
Original: Ask backups one at a time until somebody agrees.
Restated: Ask the first backup to take the shift, and if they say no, move on to the next one until someone says yes.
Points:
e1: no overlapping requests
e2: stop at acceptance

### gemini | cb039
Original: Don't ask the same person twice.
Restated: Ask the next candidate who hasn't been asked yet, and if there's no one left, hold and say no one is left to ask.
Points:
e1: no repeat request
e2: uniqueness per person

### gemini | cb040
Original: Count visitors who came back within a month.
Restated: For each visitor, how many came back within 30 days of their first visit?
Points:
e1: repeat visitors
e2: within one month

### gemini | cb041
Original: If the pass was shared, call that a maybe.
Restated: If a visit's pass was shared, mark whether they came back as "cannot judge"; otherwise as "came back".
Points:
e1: shared pass case
e2: uncertain return

### gemini | cb042
Original: Thank each household once even if they gave twice.
Restated: Thank each household that donated, once each.
Points:
e1: thank donors
e2: once per household

### gemini | cb043
Original: Let the family choose whether their name goes on the wall.
Restated: Ask each family whether their name should go on the wall, and hold their name if they say no.
Points:
e1: family decides
e2: consent before listing

### gemini | cb044
Original: Match foster homes to dogs under their weight limit.
Restated: Which foster homes can take each dog, where the dog's weight is under the home's weight limit?
Points:
e1: below home limit
e2: compare dog weights

### gemini | cb045
Original: Use pounds on the cards and kilos in the file.
Restated: Add pounds to each dog's weight, rounded to one decimal, while keeping the kilograms.
Points:
e1: cards in pounds
e2: file in kilograms

### gemini | cb046
Original: Map the washed-out sections from Saturday's crew notes.
Restated: Draw a map of the washed-out sections from this week's crew notes.
Points:
e1: crew notes source
e2: Saturday notes

### gemini | cb047
Original: Show the old route beside the detour.
Restated: Draw the old route beside the detour.
Points:
e1: retain original route
e2: simultaneous comparison

### gemini | cb048
Original: Offer cancellations to the longest waiting patient first.
Restated: When there's a cancellation, offer the cancelled appointment to whoever has been waiting longest on the waitlist.
Points:
e1: longest wait first
e2: offer open slot

### gemini | cb049
Original: Give them fifteen minutes before asking the next person.
Restated: Offer the cancelled appointment to the next person on the waitlist if the current patient doesn't respond within 15 minutes.
Points:
e1: fifteen minute window
e2: wait before next offer

### gemini | cb050
Original: Help me track when Dad actually ate breakfast.
Restated: Every day, ask me when Dad ate breakfast and log it with today's date.
Points:
e1: Dad ate
e2: actual meal time

### gemini | cb051
Original: Leave it blank if nobody saw him eat.
Restated: If an entry has no witness, leave the eaten-at time blank; otherwise use the recorded time.
Points:
e1: no witness
e2: default missing

### gemini | cb052
Original: Show how far I walked each day in miles.
Restated: Convert each walk's distance in meters to miles and total the miles per date.
Points:
e1: miles
e2: daily distances

### gemini | cb053
Original: Mark days where my phone and watch disagree.
Restated: For each day, if the phone and watch disagree, mark it as "disagree".
Points:
e1: phone and watch sources
e2: flag differing readings

### gemini | cb054
Original: Group overnight records by the date people fell asleep.
Restated: Group the overnight records by when they fell asleep.
Points:
e1: sleep onset date
e2: group by that date

### gemini | cb055
Original: What if we only know roughly when that was?
Restated: Treat an approximate time as a guess, and check whether the actual time is within the margin of it.
Points:
e1: imprecise onset
e2: roughly has no tolerance

### gemini | cb056
Original: Send tomorrow's prep notes in each patient's preferred language.
Restated: Tomorrow's appointments: tell each patient their prep notes, in their preferred language.
Points:
e1: tomorrow's visits
e2: language by recipient

### gemini | cb057
Original: If we don't know it, ask before sending.
Restated: If a value is missing, ask the recipient for it, and then tell them; otherwise just tell them the note.
Points:
e1: ask when missing
e2: ask first

### gemini | cb058
Original: Who was covering both desks when the alarm rang?
Restated: Who was working at desk 1 or desk 2 when the alarm went off, without repeats?
Points:
e1: simultaneous coverage
e2: anchor at alarm

### gemini | cb059
Original: Show the rota as it looked then, before corrections.
Restated: Tell me what the rota looked like at the target time.
Points:
e1: historical version
e2: alarm time snapshot

### gemini | cb060
Original: Compare my fastest mile before and after the break.
Restated: How much faster or slower was the shortest mile after the break compared to the shortest mile before the break?
Points:
e1: fastest mile each side
e2: compare across break

### gemini | cb061
Original: Ignore downhill runs so it's fair.
Restated: Keep the runs that don't lose elevation, so it is fair.
Points:
e1: exclude downhill
e2: fair comparison

### gemini | cb062
Original: Ping both healers as soon as the shield drops.
Restated: When the shield drops, ping both healers at once.
Points:
e1: shield loss trigger
e2: notify both healers

### gemini | cb063
Original: If one is stunned, ping the reserve instead of that healer.
Restated: Ping each healer who isn't stunned, or the reserve healer if they're stunned, without repeating anyone.
Points:
e1: stunned exception
e2: replace only affected healer

### gemini | cb064
Original: Save the board before each hint.
Restated: When a hint is requested, save the board and then give the hint.
Points:
e1: board snapshot
e2: before hint

### gemini | cb065
Original: Let me undo the hint without refunding the coin.
Restated: When the user asks to undo, undo the last hint's board change.
Points:
e1: revert hint only
e2: keep coin spent

### gemini | cb066
Original: Which players won three games straight today?
Restated: Show today's games in time order, grouped by player.
Points:
e1: three consecutive wins
e2: today only

### gemini | cb067
Original: A bye shouldn't break the streak or add to it.
Restated: Show the games that aren't byes.
Points:
e1: ignore byes
e2: preserve streak across bye

### gemini | cb068
Original: Replay the last ten seconds from the other player's view.
Restated: Who's next after me in the players?
Points:
e1: preceding ten seconds
e2: opponent perspective

### gemini | cb069
Original: Slow it down only while the doors are closing.
Restated: Use the slow speed when the doors are closing, otherwise the normal speed.
Points:
e1: restrict slowdown
e2: sync to door movement

### gemini | cb070
Original: Split loot evenly among players present at the kill.
Restated: Share out the loot among the players who were present at the kill.
Points:
e1: present at kill
e2: equal shares

### gemini | cb071
Original: Put leftover coins in the guild bank.
Restated: Split the coins evenly among the players, round down, and put the remainder into the guild bank.
Points:
e1: indivisible remainder
e2: bank gets excess

### gemini | cb072
Original: Compare each split to my best completed run.
Restated: Compare my current run's splits against the fastest completed run, showing the time differences for each split.
Points:
e1: best finished run
e2: split differences

### gemini | cb073
Original: Keep the old record if the times tie.
Restated: Which is faster, the new run or the old record? Keep the better one.
Points:
e1: equal times
e2: retain old record

### gemini | cb074
Original: Seat newcomers beside someone who knows the rules.
Restated: Pair up players so that at least one of each pair knows the rules.
Points:
e1: adjacent experienced player
e2: knows rules undefined

### gemini | cb075
Original: Rotate hosts every other round.
Restated: Rotate to the next host every 2 rounds.
Points:
e1: repeat rotation
e2: two round interval

### gemini | cb076
Original: Play the alto part while I sing the melody.
Restated: Play the alto part and sing the melody at the same time.
Points:
e1: simultaneous parts
e2: I sing melody

### gemini | cb077
Original: Loop the tricky bit until I tap stop.
Restated: Keep playing the tricky bit until I tap stop.
Points:
e1: tricky passage unspecified
e2: repeat until stop

### gemini | cb078
Original: Queue five dance tracks under four minutes each.
Restated: Give me the first five dance tracks under four minutes.
Points:
e1: five tracks
e2: each below four minutes

### gemini | cb079
Original: Don't play the same artist back to back.
Restated: Find the tracks whose artist isn't the same as the previous track's.
Points:
e1: adjacent tracks
e2: different artists

### gemini | cb080
Original: Save a copy before you clean up the vocals.
Restated: Save a copy of the vocals, then clean them up.
Points:
e1: preserve original
e2: copy before cleanup

### gemini | cb081
Original: Can we bring back just the breath before the chorus?
Restated: Go back to the vocals as they were before the cleanup.
Points:
e1: selective restoration
e2: immediately before chorus

### gemini | cb082
Original: Start the click two bars before I come in.
Restated: Start the click two bars ahead of the entry point.
Points:
e1: two bars early
e2: relative to drummer entry

### gemini | cb083
Original: Fade it out once the bass joins.
Restated: Fade out when the bass joins.
Points:
e1: bass entry trigger
e2: gradual removal after entry

### gemini | cb084
Original: Pay the opener before dividing ticket money.
Restated: Split the ticket money minus the opener's pay among the recipients.
Points:
e1: opener paid
e2: payment precedes split

### gemini | cb085
Original: Use the door tally if the scanner went offline.
Restated: Use the door tally if the scanner is offline, otherwise use the scanner tally.
Points:
e1: scanner outage
e2: substitute door tally

### gemini | cb086
Original: Remind me to practice after dinner on weekdays.
Restated: Remind me to practice today if it's within five days of the week start and after dinner.
Points:
e1: after dinner trigger
e2: weekdays only

### gemini | cb087
Original: Skip it if I've already played twenty minutes that day.
Restated: Don't remind me if I've already played 20 minutes on the target day.
Points:
e1: twenty minutes same day
e2: suppress reminder

### gemini | cb088
Original: Which recordings are probably from the same show?
Restated: Group the recordings by date and call it a guess.
Points:
e1: probable match
e2: group by show

### gemini | cb089
Original: Tell me whether that's from the tape label or the sound.
Restated: Tell me the source of the finding.
Points:
e1: distinguish evidence sources
e2: explain basis for guess

### gemini | cb090
Original: Whose turn is it to take the bins out?
Restated: Whose turn is it for the bins? The housemate after whoever did the latest one in the bin log.
Points:
e1: responsible housemate
e2: current rotation

### gemini | cb091
Original: If they're away, swap their turn with mine.
Restated: For upcoming turns, swap in me for the assigned person's turn if they're away, and otherwise leave the turns as they are.
Points:
e1: absence condition
e2: exchange both turns

### gemini | cb092
Original: Water the raised beds at sunrise every third day.
Restated: Every third day at sunrise, water the raised beds.
Points:
e1: sunrise schedule
e2: every third day

### gemini | cb093
Original: Skip a cycle if we got half an inch of rain overnight.
Restated: Hold the watering cycle if there was half an inch of rain overnight.
Points:
e1: half inch threshold
e2: skip one watering

### gemini | cb094
Original: Keep the original schedule afterward.
Restated: Which days in the original schedule weren't skipped?
Points:
e1: preserve cadence
e2: original schedule

### gemini | cb095
Original: Show me photos taken before the kids started school.
Restated: Find the photos taken before the oldest kid's school start date.
Points:
e1: before school start
e2: capture date

### gemini | cb096
Original: Hide anything the kids asked me not to share.
Restated: Which items aren't among the ones kids don't want to share?
Points:
e1: respect children's requests
e2: exclude restricted photos

### gemini | cb097
Original: Scale this recipe from six servings to ten.
Restated: Scale the recipe from 6 servings to 10.
Points:
e1: six to ten ratio
e2: ten servings

### gemini | cb098
Original: Round eggs up, but leave the flour exact.
Restated: Scale the recipe, but round the eggs up to a whole number.
Points:
e1: ceiling for eggs
e2: exempt flour

### gemini | cb099
Original: How much did the heating bill jump since the rent went up?
Restated: How much higher is the average heating bill since the rent increase compared with before?
Points:
e1: heating cost difference
e2: anchor at rent change

### gemini | cb100
Original: Compare the same months last year so winter doesn't skew it.
Restated: Compare the average of recent bills to the average of the same months last year, so winter doesn't skew it.
Points:
e1: matching prior year months
e2: control seasonal bias

### gemini | cb101
Original: Let me know if the cat hasn't come in by dusk.
Restated: Tell me if the cat hasn't come in by dusk.
Points:
e1: dusk check
e2: cat still outside

### gemini | cb102
Original: Try my neighbour if I don't answer within ten minutes.
Restated: Ask me about the alert and then tell the neighbour.
Points:
e1: neighbour backup
e2: ten minute wait

### gemini | cb103
Original: Which shelves can I cut from the shortest board?
Restated: Which shelves are at least as long as the smallest board?
Points:
e1: shortest board
e2: shelves that fit

### gemini | cb104
Original: Allow three millimetres for every saw cut.
Restated: Add up the shelves' lengths in mm plus 3 for each shelf.
Points:
e1: three millimetre loss
e2: per cut

### gemini | cg001
Original: Can you rank our three busiest pickup slots using last Saturday’s till receipts?
Restated: What were the top three pickup slots by number of receipts from last Saturday?
Points:
e1: Top three pickup slots
e2: Evidence comes from Saturday’s receipts

### gemini | cg002
Original: If two slots tie, put the earlier one first so I know when to bring Jo in.
Restated: List the slots in order of start time and by how many orders there are, busiest first, so we know when to bring Jo in.
Points:
e1: Earlier slot wins a tie
e2: Ranking guides Jo’s start time

### gemini | cg003
Original: Can Jo count the boxed orders while I check the till?
Restated: Give Jo the count of boxed orders while I check the till, and do both at once.
Points:
e1: Jo counts boxed orders
e2: Counting overlaps my till check

### gemini | cg004
Original: Can you make a source sheet that pairs each quotation with its archive and leaves doubtful dates marked as guesses?
Restated: Add each quotation with its text, archive, and date, marking the date as a guess if it's doubtful.
Points:
e1: Name the archive for each quote
e2: Doubtful dates stay tentative

### gemini | cg005
Original: Can pupils compare the quotes before they see my notes, so they form their own views?
Restated: Have the pupils compare the quotes in their own way, then give them my notes afterward, so the pupils form their own views.
Points:
e1: Compare quotes before reading notes
e2: Protect independent interpretation

### gemini | cg006
Original: Can you schedule a stock count after Thursday’s delivery and give the freezer section to Mo?
Restated: Count the freezer stock and give the count to Mo while I count the rest of the stock, then do Thursday's delivery.
Points:
e1: Thursday’s delivery triggers the count
e2: Mo counts freezer stock

### gemini | cg007
Original: If Mo’s away, can the shift lead take over and initial the sheet before it’s filed?
Restated: If Mo is away, give the stock count to the shift lead to initial the sheet; otherwise Mo does it, then file the sheet.
Points:
e1: Shift lead covers for Mo
e2: Filing requires the lead’s initials

### gemini | cg008
Original: Can you put my therapist’s exercises on a card in the order she showed me?
Restated: Write the therapist's exercises on a card, in the order they're shown.
Points:
e1: Exercises come from my therapist
e2: Preserve the demonstrated sequence

### gemini | cg009
Original: Can you leave room for her to clarify what “gentle” means at my Tuesday visit?
Restated: Write the exercise card with room for notes, mark what "gentle" means as missing, and ask the therapist to clarify it at Tuesday's visit.
Points:
e1: Gentle needs a concrete definition
e2: Clarification happens at Tuesday’s visit

### gemini | cg010
Original: Can you pick the two shortest games we own that seat six without teams?
Restated: Which two games we own that fit six players and don't have teams have the shortest play time?
Points:
e1: Pick the two shortest games
e2: Each must seat six individual players

### gemini | cg011
Original: If a seventh person comes, can we switch to team games and ask the newcomer to pick one?
Restated: When the seventh person arrives, tell the newcomer which team games we own fit seven players and ask them to pick one.
Points:
e1: Seven players unlocks team games
e2: Offer the newcomer the choice

### gemini | cg012
Original: Can you save the six-player list so I can bring it back after someone leaves?
Restated: When someone leaves, bring back the saved six-player list.
Points:
e1: Keep the six-player list recoverable
e2: A departure prompts restoration

### gemini | cg013
Original: Can you mark where the altos breathe while the tenors hold the last note?
Restated: Mark a breath on the alto breaths that fall between the end of the last tenor note and its start.
Points:
e1: Breath marks belong to the altos
e2: Breaths fall during the tenor note

### gemini | cg014
Original: Can you label those marks as my suggestion so nobody mistakes them for the composer’s?
Restated: Label all my marks as "my suggestion" so nobody mistakes them for the composer's.
Points:
e1: Director supplied the marks
e2: Avoid attributing edits to the composer

### gemini | cg015
Original: Can you make a move-out list that puts wall repairs before painting and gives us two evenings for both?
Restated: Do the wall repairs then the painting over 2 evenings, and give us a move-out list.
Points:
e1: Repair walls before painting
e2: Two evenings total for both jobs

### gemini | cg016
Original: Can we skip painting if the landlord accepts the patches and keep that approval with the photos?
Restated: Ask the landlord to accept the patches; if accepted, drop painting from the move-out tasks, and attach the landlord's approval to the photos.
Points:
e1: Accepted patches make painting optional
e2: Landlord supplies the approval to retain

### gemini | cg017
Original: Can you draft a note offering regulars first pick of the damaged jackets before we list them online?
Restated: Draft a note offering regulars first pick of the damaged jackets, tell the regulars, then list the damaged jackets online.
Points:
e1: Offer regulars first choice
e2: Contact regulars before listing online

### gemini | cg018
Original: Can you give them until noon Friday and use the shelf price unless a jacket is torn?
Restated: By noon Friday, offer regulars the damaged jackets, but hold any torn jacket from getting an offer price based on the shelf price.
Points:
e1: Offer ends Friday at noon
e2: Shelf price is the default

### gemini | cg019
Original: Can you check which readings I rounded to whole grams using the raw numbers in my lab book?
Restated: Find the readings whose grams match the lab book's rounded value for that reading but not its exact value.
Points:
e1: Check whole-gram rounding
e2: Lab book supplies raw values

### gemini | cg020
Original: Can you flag the changed readings and leave my original table recoverable?
Restated: Flag each reading where the value differs from the raw value, and be able to go back to before the flagging.
Points:
e1: Identify readings that changed
e2: Preserve original table

### gemini | cg021
Original: Can you pair each new dog walker with a mentor for their first two shifts?
Restated: Pair each new walker with a mentor of a different role, and set them up for the first two walker shifts by date.
Points:
e1: Pair each beginner with a mentor
e2: Mentoring covers two shifts

### gemini | cg022
Original: If a mentor cancels, can the coordinator clear a replacement before the walk starts?
Restated: If a mentor cancels, ask the coordinator to clear a replacement before the walk starts, and hold the walk if not cleared.
Points:
e1: Cancellation calls for a replacement
e2: Coordinator must clear the replacement

### gemini | cg023
Original: Can you write a reminder that asks patients to bring their referral and arrives two days before the visit?
Restated: Remind each patient the day before their visit to bring their referral.
Points:
e1: Ask patients to bring referrals
e2: Send two days before each visit

### gemini | cg024
Original: If the text bounces, can we try once more and then put the patient on my call list?
Restated: Text the patient the reminder, retry up to two times if it bounces, and if it still bounces put the patient on my call list.
Points:
e1: Retry the text once
e2: Call list is the fallback

### gemini | cg025
Original: Can you keep my call list separate from Ana’s so we don’t both ring the same patient?
Restated: Make sure my call list doesn't include anyone on Ana's call list, so we don't both ring the same patient.
Points:
e1: Ana and I own separate lists
e2: Prevent duplicate calls

### gemini | cg026
Original: Can you make the bridge creak when the player steps on it and shake while the sound plays?
Restated: When a player steps on the bridge, play the creak sound and shake the bridge until the creak sound ends.
Points:
e1: Stepping on the bridge triggers creaking
e2: Shaking overlaps the sound

### gemini | cg027
Original: Can it stay quiet on the return trip unless the player brings the cart?
Restated: When a player steps on the bridge, play the creak sound unless they're on the return trip or have a cart; otherwise stay quiet.
Points:
e1: Return crossings are quiet by default
e2: Bringing the cart overrides silence

### gemini | cg028
Original: Can you make a practice card that has Eli clap the rhythm before playing it and repeat each bar twice?
Restated: For each bar, clap the rhythm and then play the bar, and give it to Eli as a practice card.
Points:
e1: Clap before playing
e2: Repeat each bar twice

### gemini | cg029
Original: Can you replace “slowly” with 60 beats per minute so his dad can set the metronome?
Restated: If the practice card's tempo says "slowly", change it to 60 beats per minute so his dad can set the metronome.
Points:
e1: Slowly means 60 beats per minute
e2: Help his dad set the metronome

### gemini | cg030
Original: Can you split the water bill by nights stayed and round each share to the nearest cent?
Restated: Split the water bill among the people by their share of nights stayed, in cents, rounded.
Points:
e1: Share depends on nights stayed
e2: Round shares to nearest cent

### gemini | cg031
Original: Can you show how much my share changed since May using the bill I emailed yesterday?
Restated: How much is my share of yesterday's sent email minus my share on the first May bill?
Points:
e1: Compare my share with May
e2: Use yesterday’s emailed bill

### gemini | cg032
Original: Can you draft a wedding quote that uses roses by default and lets the couple approve any substitution?
Restated: Use roses where an item's flower is missing, draft a wedding quote, and hold the quote until the couple approves the substitution.
Points:
e1: Roses are the default
e2: Couple approves substitutions

### gemini | cg033
Original: Can you hold the price for ten days and call the peony cost an estimate?
Restated: Hold the quoted price for 10 days, mark the peony cost as worked out, and hold the price if the 10 days have expired.
Points:
e1: Price hold lasts ten days
e2: Peony cost is uncertain

### gemini | cg034
Original: Can you list the five most borrowed mysteries using this term’s checkout log?
Restated: What are the top five mystery books checked out this term?
Points:
e1: Top five mysteries by borrowing
e2: Use this term’s checkout log

### gemini | cg035
Original: Can you count renewals only when a different pupil takes the book, so one long loan can’t skew the display?
Restated: For each book, count the different pupils who checked it out, so one long loan can't skew the display.
Points:
e1: Count another loan only for a different pupil
e2: Prevent one long loan skewing results

### gemini | cg036
Original: Can you assign the north beds to the Tuesday crew and have them water after the mulch goes down?
Restated: Assign the north beds to Tuesday's crew, who put mulch on the north beds and water them.
Points:
e1: Tuesday crew owns the north beds
e2: Mulch before watering

### gemini | cg037
Original: If it rains overnight, can they check the soil at noon before deciding whether to water?
Restated: At noon, give Tuesday's crew the soil check and ask them whether to water; if yes, water, otherwise skip, but only if it rained overnight.
Points:
e1: Overnight rain changes the plan
e2: Soil check happens at noon

### gemini | cg038
Original: Can you help me log when the whistle starts and whether I’m wearing my glasses at the same time?
Restated: When the whistle starts, ask me if I'm wearing glasses and log it with the current time.
Points:
e1: Record whistle onset
e2: Record glasses worn during the whistle

### gemini | cg039
Original: Can you mark the times I only half remember so the audiologist can tell which entries are rough?
Restated: Mark the whistle log entries whose time was half-remembered as guesses, so the audiologist can tell which entries are rough.
Points:
e1: Some times are uncertain
e2: Help audiologist distinguish rough entries

### gemini | cg040
Original: Can you order the hints from least revealing to most revealing and hide the last one until the solver asks?
Restated: When the solver asks for the last hint, tell them the last hint, the most revealing one, and not the previous ones.
Points:
e1: Rank hints by how much they reveal
e2: Solver request unlocks final hint

### gemini | cg041
Original: Can you restore yesterday’s first hint and tell me which word you swapped out?
Restated: Undo the edit to the first hint from yesterday, and tell me the word that got swapped out.
Points:
e1: Restore yesterday’s first hint
e2: Identify the replaced word

### gemini | cg042
Original: Can you map the count-in before the bass entrance and show where my fill overlaps the first chord?
Restated: Draw a musical timeline map with the count-in ahead of the bass entrance and where my fill overlaps the first chord.
Points:
e1: Count-in precedes bass entrance
e2: Drum fill overlaps first chord

### gemini | cg043
Original: Can you take the tempo from our rehearsal tape and call it approximate until Lin checks it?
Restated: Mark the rehearsal tape's tempo as readings and ask Lin to check it, using Lin's check once they've done it.
Points:
e1: Rehearsal tape supplies tempo
e2: Tempo remains approximate pending Lin’s check

### gemini | cg044
Original: Can you make a chore wheel that rotates on Sundays and keeps the bins with me?
Restated: Every Sunday, rotate the bins chore to the next person, with me for the bins if there's no assignee.
Points:
e1: Rotate chores on Sundays
e2: Parent keeps bin duty

### gemini | cg045
Original: Can you let the kids swap a turn if both agree and switch it back the following week?
Restated: Ask both kids whether they agree to swap their turns; if both say yes, swap the chores, otherwise hold, and undo the swap after a week.
Points:
e1: Both children must agree to a swap
e2: Restore assignments the following week

### gemini | cg046
Original: Can you put their names beside the swapped jobs so their granddad knows whom to remind?
Restated: Tell Granddad which jobs were swapped and who now has them, so he knows whom to remind.
Points:
e1: Name each swapped job’s owner
e2: Help granddad direct reminders

### gemini | cg047
Original: Can you sort repairs by promised pickup time and flag anything due within two hours?
Restated: Flag repairs that are promised for pickup within the next two hours.
Points:
e1: Sort by promised pickup time
e2: Flag two-hour deadline window

### gemini | cg048
Original: When a part arrives, can you alert the mechanic handling that bike?
Restated: When a part arrives, tell whoever is assigned to that bike that it has arrived.
Points:
e1: Part arrival triggers alert
e2: Alert the assigned mechanic

### gemini | cg049
Original: Can you schedule costume fittings while the chorus rehearses and give each soloist ten minutes?
Restated: Give each soloist a 10-minute costume fitting; hold it if that's more than the rehearsal time, and run it alongside chorus rehearsal.
Points:
e1: Fittings overlap chorus rehearsal
e2: Each soloist gets ten minutes

### gemini | cg050
Original: Can you put Bea first if her bus is on time and use Max as the backup opener?
Restated: If Bea's bus is on time, put Bea first; otherwise Max, then order the lineup by slot.
Points:
e1: Bea opens if her bus is on time
e2: Max is the backup opener

### gemini | cg051
Original: Can you draft a thank-you for first-time donors that mentions the ramp their gifts will fund?
Restated: Draft a thank-you to donors who gave only once, mentioning the ramp their gifts will fund.
Points:
e1: Thank first-time donors
e2: Gifts will fund a ramp

### gemini | cg052
Original: Can you hold it until finance confirms the gifts and send it under the director’s name?
Restated: Ask finance to confirm the gifts, and hold the thank-you note until they do; send it as a letter from the director to each first-time donor.
Points:
e1: Finance confirmation gates sending
e2: Director is the named sender

### gemini | cg053
Original: Can you make a diary that records naps in minutes and lets me mark a duration as a guess?
Restated: Record the duration in minutes, marked as a guess if it is a guess.
Points:
e1: Measure naps in minutes
e2: Allow uncertain durations

### gemini | cg054
Original: Can you add a box for what woke me and leave it blank if I slept through?
Restated: Record who woke the baby from the nap, leaving it blank if they slept through.
Points:
e1: Record the event that woke me
e2: Leave blank after uninterrupted sleep

### gemini | cg055
Original: Can you pair players by rating for round one and keep siblings apart unless there’s no other pairing?
Restated: Order players by rating and pair them up so that siblings aren't paired together.
Points:
e1: Rating-based pairing applies in round one
e2: Pair siblings only if unavoidable

### gemini | cg056
Original: Can you save the draw before late entries so we can undo a reshuffle?
Restated: Save the draw, then handle the late entries, and be able to undo the reshuffle.
Points:
e1: Save a recoverable draw
e2: Save before adding late entries

### gemini | cg057
Original: Can you cut the theme to twelve seconds and let the host start speaking over the final chord?
Restated: The theme lasts 12 seconds; have the final chord land before the host starts speaking.
Points:
e1: Theme lasts twelve seconds
e2: Host speech overlaps final chord

### gemini | cg058
Original: Can you keep the long mix as a fallback for episodes without a spoken intro?
Restated: For each episode, use the long mix if there's no spoken intro, otherwise the short mix.
Points:
e1: Long mix is the fallback
e2: Use it for episodes without spoken intros

### gemini | cg059
Original: Can you scale this soup to six bowls using the quantities on Gran’s handwritten card?
Restated: Scale the ingredient quantities from the original number of bowls to 6.
Points:
e1: Yield is six bowls
e2: Quantities come from Gran’s card

### gemini | cg060
Original: Can you round the onions to whole ones and flag “a knob of butter” for me to ask Gran about?
Restated: Round the onions to a whole number, and ask Gran about a knob of butter.
Points:
e1: Use whole onions
e2: A knob needs clarification

### gemini | cg061
Original: Can you put dented cartons on Mei’s inspection list when the delivery scan finishes?
Restated: When the delivery scan finishes, hand the dented cartons to Mei.
Points:
e1: Mei inspects dented cartons
e2: Completed scan triggers listing

### gemini | cg062
Original: Can you leave them off the sales floor until she signs and show which cartons she released today?
Restated: Keep cartons off the sales floor until Mei signs, and tell me which cartons Mei released today.
Points:
e1: Mei’s signature gates sale
e2: Identify cartons released today

### gemini | cg063
Original: Can you show me the fraction step before converting to a decimal and round only the final answer?
Restated: Tell me the fraction out of a denominator, then the decimal rounded to the number of places.
Points:
e1: Show fraction before decimal
e2: Round only at the end

### gemini | cg064
Original: Can I try another one twice before you show the working?
Restated: Ask me the next problem, tell me to try again if wrong, up to two tries, and then show the working.
Points:
e1: Allow two attempts
e2: Hold working until attempts are used

### gemini | cg065
Original: Can you mark the three fullest bags on the map using the crew’s weigh-in slips?
Restated: Show the three heaviest weigh-in slips from the crew folder.
Points:
e1: Mark the top three bags by weight
e2: Weights come from crew slips

### gemini | cg066
Original: Can you round weights to whole kilos for the poster but keep the raw list for next year?
Restated: Round the weights to whole kilos and draw a poster.
Points:
e1: Poster uses whole kilograms
e2: Retain unrounded source list

### gemini | cg067
Original: Can you draft a note asking my brother to cover lunch while I take Mum to her appointment?
Restated: Write a draft note asking my brother to cover lunch because I take Mum to her appointment.
Points:
e1: Ask brother to cover lunch
e2: Lunch cover overlaps appointment trip

### gemini | cg068
Original: If he’s busy, can you draft a separate request for Jo without sharing Mum’s appointment details?
Restated: If my brother is busy, write a separate draft request for Jo to cover lunch.
Points:
e1: Jo is the backup contact
e2: Omit appointment details from Jo’s request

### gemini | cg069
Original: Can you help me write a spell that fades at sunrise unless the caster dismisses it sooner?
Restated: Write a spell that lasts until sunrise or until the caster dismisses it.
Points:
e1: Sunrise triggers fading
e2: Early dismissal overrides sunrise

### gemini | cg070
Original: Can you replace “nearby” with six squares so the referee can judge it on the map?
Restated: The spell has a range of 6 squares; check if the target is within 6 of the origin.
Points:
e1: Nearby means six squares
e2: Enable map-based rulings

### gemini | cg071
Original: Can you list the keys that still buzz after tuning and mark the ones I only heard once as uncertain?
Restated: For keys that buzz after tuning, mark those heard only once as readings.
Points:
e1: Assess buzz after tuning
e2: Single hearing gets an uncertainty mark

### gemini | cg072
Original: Can you have Sam test those keys again while I listen from the back row?
Restated: Ask Sam to test the buzzing keys again while I listen from the back row.
Points:
e1: Retest the flagged keys
e2: Back-row listening overlaps Sam’s test

### gemini | cg073
Original: Can you make a paint list from the labels in the shed and put the hallway first?
Restated: Put the paint labels in order for everything except the hallway.
Points:
e1: Shed labels supply paint details
e2: Hallway gets first priority

### gemini | cg074
Original: Can you mark “warm white” as unclear where the label has no code, so I remember to bring a chip?
Restated: For warm white paint with no code, mark it missing and tell me to bring a paint chip.
Points:
e1: Warm white without a code is ambiguous
e2: Reminder to bring a paint chip

### gemini | cg075
Original: Can you make an opening checklist that has the first barista weigh the beans before filling the hopper?
Restated: Write an opening checklist: the first barista weighs the beans and then fills the hopper.
Points:
e1: First barista weighs beans
e2: Weigh before filling hopper

### gemini | cg076
Original: Can you use grams throughout and leave space for a second weighing if the scale flickers?
Restated: Record weights in grams, and if the scale flickers add a second weighing.
Points:
e1: Record weights in grams
e2: Allow reweighing after scale flicker

### gemini | cg077
Original: Can you cut the match report to 200 words and mark which quotes came from the captain?
Restated: Cut the match report to 200 words, and mark which quotes are from the captain.
Points:
e1: Length measured in words with target 200
e2: Identify captain’s quotes

### gemini | cg078
Original: Can you show the cuts to the reporter before we ask the coach to clear her quote?
Restated: Tell the reporter about the cuts and ask the coach to clear her quote.
Points:
e1: Reporter sees cuts before coach review
e2: Coach clears her own quote

### gemini | cg079
Original: Can you build a ten-minute reading warm-up that lets the learner choose the passage?
Restated: Ask the learner to choose a passage after a 10-minute reading warm-up.
Points:
e1: Warm-up lasts ten minutes
e2: Learner chooses the passage

### gemini | cg080
Original: If she stalls on a word, can the prompt offer one retry before I read it aloud?
Restated: When the learner stalls on a word, ask them to try the word again, and if they're still stalled, read the word aloud.
Points:
e1: Stalling triggers the prompt
e2: Offer one retry

### gemini | cg081
Original: Can you draft a message asking Lee whether he wants company during tomorrow’s infusion?
Restated: Write a draft message asking Lee whether he wants company during tomorrow's infusion.
Points:
e1: Ask Lee whether company is welcome
e2: Visit would overlap infusion

### gemini | cg082
Original: Can you say I’ll stay twenty minutes unless he asks me to leave sooner?
Restated: Write that I'll stay twenty minutes unless Lee asks me to leave sooner.
Points:
e1: Planned visit lasts twenty minutes
e2: Lee can end it early

### gemini | cg083
Original: Can you rank players by their best two runs and label scores we only have by word of mouth?
Restated: Rank players by the total of their top two scores, treating word-of-mouth scores as readings.
Points:
e1: Rank using each player’s best two runs
e2: Label verbally reported scores

### gemini | cg084
Original: Can you give players until Friday to dispute a score and let the referee approve corrections?
Restated: Players can dispute a score by the end of the week; hold the correction until the referee approves it.
Points:
e1: Disputes due by Friday
e2: Referee approves corrections

### gemini | cg085
Original: Can you mark my entrance after the flute solo and circle the bar where our melodies overlap?
Restated: The flute solo, then my entrance.
Points:
e1: Cello enters after flute solo
e2: Circle simultaneous melodies

### gemini | cg086
Original: Can you pencil in the conductor’s new fingering so I can erase it after rehearsal?
Restated: Change the score bar to the conductor's new fingering, undoing it, and then rehearse.
Points:
e1: Conductor supplied the fingering
e2: Fingering mark must be removable

### gemini | cg087
Original: Can you write out my biscuit recipe with oven temperatures in Celsius and cooling before icing?
Restated: Cool the biscuits, then ice them, in Celsius, and write out the biscuit recipe.
Points:
e1: Use Celsius for oven temperatures
e2: Cool before icing

### gemini | cg088
Original: Can you leave “until golden” in my words and ask my granddaughter what colour she sees on her first batch?
Restated: Add a bake cue "until golden" to the biscuit recipe and ask my granddaughter what colour she sees on her first batch, when it's done.
Points:
e1: Golden remains a subjective cue
e2: Ask granddaughter to describe batch colour

### gemini | cg089
Original: Can you draft an invoice that bills the first sketch at a flat rate and charges by the hour for revisions?
Restated: Draft an invoice with a flat rate for the first sketch plus revisions at the hourly rate.
Points:
e1: Rate depends on sketch versus revision
e2: Revision billing unit is one hour

### gemini | cg090
Original: Can you date it when the client accepts the cover and make payment due thirty days later?
Restated: When the client accepts the cover, date the invoice that day and make payment due 30 days later.
Points:
e1: Cover acceptance sets invoice date
e2: Payment due thirty days after acceptance

### gemini | cg091
Original: Can you sort pupils by coach and assign one adult to count each group before departure?
Restated: Group the pupils by coach, hand each group's count to the assigned adult, then depart.
Points:
e1: One adult counts each coach group
e2: Count before departure

### gemini | cg092
Original: If the count is short, can you have the same adult count again before calling the office?
Restated: If the first count is short of what's expected, have the assigned adult count again, and if still short, phone the office to say the count is short.
Points:
e1: Repeat a short count
e2: Original adult handles recount

### gemini | cg093
Original: Can you compare ticket income with last winter using the door sheets for both shows?
Restated: How much more ticket income did we have this winter than last winter, from the door sheets?
Points:
e1: Compare income across shows
e2: Use both shows’ door sheets

### gemini | cg094
Original: Can you give the increase to the nearest pound and mark it provisional until the refunds clear?
Restated: Round the increase, and mark it as a late fix unless refunds have cleared.
Points:
e1: Round increase to nearest pound
e2: Increase is provisional pending refunds

### gemini | cg095
Original: Can you draft a call script asking the venue how wide its “accessible entrance” is in centimetres?
Restated: Write a call script that asks the venue how wide its accessible entrance is in centimetres.
Points:
e1: Clarify accessible entrance by actual width
e2: Request width in centimetres

### gemini | cg096
Original: If the front desk guesses, can the script ask the building manager to measure it?
Restated: If the front desk's answer is a guess, ask the building manager to measure the accessible entrance width in centimetres, and write it into the call script.
Points:
e1: Front desk answer may be a guess
e2: Building manager takes measurement

### gemini | cg097
Original: Can you set up a teaching table where a volunteer explains one round before newcomers play?
Restated: Have a volunteer explain one round, then have the newcomers play.
Points:
e1: Volunteer explains the round
e2: Demonstration precedes newcomer play

### gemini | cg098
Original: Can you keep a seat open for late arrivals until eight and then offer it to the waiting list?
Restated: Hold the open seat for late arrivals until 8:00, then ask the first on the waiting list to take it if it's still open.
Points:
e1: Reserve seat until eight
e2: Offer freed seat to waiting list

### gemini | cg099
Original: Can you pick the three shortest clean edits from the label’s track sheet?
Restated: Show the three shortest clean edits from the label's track sheet.
Points:
e1: Pick three shortest clean edits
e2: Use label’s track sheet

### gemini | cg100
Original: If two edits run the same length, can the presenter choose and log why for tomorrow’s producer?
Restated: If two edits have the same duration, ask the presenter to choose one and say why, and remind the producer tomorrow.
Points:
e1: Presenter breaks duration ties
e2: Explain choice to tomorrow’s producer

### gemini | cg101
Original: Can you make a laundry rota that starts after the cheap rate kicks in and alternates who goes first each week?
Restated: Each week, rotate to the next person after last week's first, when the cheap rate starts.
Points:
e1: Cheap rate triggers laundry start
e2: First slot rotates between flatmates

### gemini | cg102
Original: If a wash fails, can that person retry once before the next person’s slot begins?
Restated: If the wash fails, try again up to two times with the current person, before the next slot starts.
Points:
e1: Allow one retry for a failed wash
e2: Retry precedes next person’s slot

### gemini | cg103
Original: Can you list my five best-selling jams by jars sold using the tally cards from Sunday?
Restated: Show the five lowest-selling jams on Sunday from the tally cards, by jars sold.
Points:
e1: Top five jams by jar count
e2: Use Sunday’s tally cards

### gemini | cg104
Original: Can you flag flavours that moved up since last week and mark any rank based on a smudged tally as uncertain?
Restated: For each flavour this week, mark whether it moved up compared to a week ago, treating smudged tallies as readings.
Points:
e1: Flag upward moves since last week
e2: Smudged tallies make ranks uncertain

### qwen3.5:9b (local, untuned) | cb001
Original: Which three loaves sold out earliest on Saturdays?
Restated: Which three loaves sold out on the earliest days of the month?
Points:
e1: three earliest sellouts
e2: Saturdays only

### qwen3.5:9b (local, untuned) | cb002
Original: Only count days we baked at least twenty of that loaf.
Restated: How many days did we bake at least 20 of a loaf?
Points:
e1: minimum twenty baked
e2: match loaf and day

### qwen3.5:9b (local, untuned) | cb003
Original: Can I see how that list changed since we raised prices?
Restated: There are no steps.
Points:
e1: compare rankings
e2: split at price increase

### qwen3.5:9b (local, untuned) | cb004
Original: When a repair is picked up, text the rider a receipt.
Restated: When a repair is picked up, text the rider.
Points:
e1: pickup triggers text
e2: rider receives receipt

### qwen3.5:9b (local, untuned) | cb005
Original: If it's a gift, send it to whoever paid instead.
Restated: If it's a gift, tell the payer; otherwise tell the receiver.
Points:
e1: gift exception
e2: substitute payer for rider

### qwen3.5:9b (local, untuned) | cb006
Original: Show me net take by stall after card fees.
Restated: Take each stall's net takings minus the card fees.
Points:
e1: subtract fees first
e2: separate stall totals

### qwen3.5:9b (local, untuned) | cb007
Original: Round once at closing, to the nearest nickel.
Restated: Round it to the nearest 5.
Points:
e1: nearest five cents
e2: round only final total

### qwen3.5:9b (local, untuned) | cb008
Original: Can we print envelopes while the invitations dry?
Restated: Print the envelopes and dry the invitations at the same time and wait for both.
Points:
e1: overlap printing with drying
e2: shop prints envelopes

### qwen3.5:9b (local, untuned) | cb009
Original: Hold the whole order until Jo signs off on a sample.
Restated: Wait for Jo to sign off on a sample, and hold the order until then.
Points:
e1: sample approval gates order
e2: Jo approves

### qwen3.5:9b (local, untuned) | cb010
Original: If she says no, restore yesterday's design.
Restated: There are no steps.
Points:
e1: rejection triggers change
e2: recover yesterday's design

### qwen3.5:9b (local, untuned) | cb011
Original: List leases ending in the next six weeks.
Restated: Show the leases that are ending soon, and how many days from now.
Points:
e1: six weeks ahead
e2: use lease end date

### qwen3.5:9b (local, untuned) | cb012
Original: Put empty units in a separate list so I can book cleaners.
Restated: There are no steps.
Points:
e1: isolate vacancies
e2: plan cleaning

### qwen3.5:9b (local, untuned) | cb013
Original: Flag orders that might miss the funeral.
Restated: How many orders might miss the funeral?
Points:
e1: possible lateness
e2: funeral is deadline

### qwen3.5:9b (local, untuned) | cb014
Original: Use the chapel's time if it disagrees with our ticket.
Restated: There are no steps.
Points:
e1: chapel supplies time
e2: chapel wins conflict

### qwen3.5:9b (local, untuned) | cb015
Original: Order enough oat milk to last through Friday.
Restated: There are no steps.
Points:
e1: include Friday
e2: enough depends on demand

### qwen3.5:9b (local, untuned) | cb016
Original: Use last Friday's sales if the forecast is blank.
Restated: There are no steps.
Points:
e1: replace missing forecast
e2: prior Friday sales

### qwen3.5:9b (local, untuned) | cb017
Original: Which alterations have we redone more than once?
Restated: How many alterations were redone?
Points:
e1: multiple reworks
e2: exclude single rework

### qwen3.5:9b (local, untuned) | cb018
Original: Show who did the original fitting, too.
Restated: There are no steps.
Points:
e1: identify fitter
e2: first fitting only

### qwen3.5:9b (local, untuned) | cb019
Original: Pair kids who chose different experiments.
Restated: Pair up the kids who chose different experiments.
Points:
e1: different choices
e2: groups of two

### qwen3.5:9b (local, untuned) | cb020
Original: Keep siblings apart even if one kid has to work alone.
Restated: There are no steps.
Points:
e1: exclude sibling pairs
e2: allow solo work

### qwen3.5:9b (local, untuned) | cb021
Original: Remind families three school days before books are due.
Restated: Remind the families that books are due, a few days ahead of the due date.
Points:
e1: contact families
e2: three instructional days before due

### qwen3.5:9b (local, untuned) | cb022
Original: Skip anyone who's already renewed.
Restated: There are no steps.
Points:
e1: exclude renewals
e2: check before sending

### qwen3.5:9b (local, untuned) | cb023
Original: Rank teams by wins, breaking ties on speaker points.
Restated: Rank the teams by wins, and show their speaker points.
Points:
e1: wins first
e2: speaker points break ties

### qwen3.5:9b (local, untuned) | cb024
Original: Drop the lowest speaker score on each side first.
Restated: Group the speaker scores by side and drop the lowest one.
Points:
e1: minimum per side
e2: drop before ranking

### qwen3.5:9b (local, untuned) | cb025
Original: How many full 30 cm strips can each class cut from its roll?
Restated: How many rolls have a strip length of at least 30 cm?
Points:
e1: thirty centimetres per strip
e2: round down per roll

### qwen3.5:9b (local, untuned) | cb026
Original: Leave a metre untouched for the display.
Restated: There are no steps.
Points:
e1: reserve before dividing
e2: display material

### qwen3.5:9b (local, untuned) | cb027
Original: Show students missing both forms as of noon.
Restated: There are no steps.
Points:
e1: neither form filed
e2: noon cutoff

### qwen3.5:9b (local, untuned) | cb028
Original: Which cleared up since I last checked?
Restated: There are no steps.
Points:
e1: newly resolved cases
e2: previous personal check

### qwen3.5:9b (local, untuned) | cb029
Original: Tell drivers when a stop moves more than a block.
Restated: Tell the drivers.
Points:
e1: stop relocation trigger
e2: block distance unclear

### qwen3.5:9b (local, untuned) | cb030
Original: Wait until dispatch confirms the new address.
Restated: Wait for dispatch to give the new address.
Points:
e1: require confirmation
e2: dispatch confirms

### qwen3.5:9b (local, untuned) | cb031
Original: Quiz me again on the fractions I missed.
Restated: There are no steps.
Points:
e1: repeat practice
e2: missed fractions only

### qwen3.5:9b (local, untuned) | cb032
Original: Stop after I get four right in a row.
Restated: There are no steps.
Points:
e1: stop at streak
e2: four correct

### qwen3.5:9b (local, untuned) | cb033
Original: Pack the soonest expiring boxes first.
Restated: Order the boxes by expiration date.
Points:
e1: earliest expiry first
e2: packing order

### qwen3.5:9b (local, untuned) | cb034
Original: Set aside anything dated today for walk-ins.
Restated: Which boxes have today's date?
Points:
e1: today's date only
e2: reserve for walk-ins

### qwen3.5:9b (local, untuned) | cb035
Original: Which numbers in this draft came from interviews?
Restated: There are no steps.
Points:
e1: interview source
e2: numbers in draft only

### qwen3.5:9b (local, untuned) | cb036
Original: Mark rough estimates so readers don't take them as counts.
Restated: There are no steps.
Points:
e1: approximate values
e2: prevent confusion with counts

### qwen3.5:9b (local, untuned) | cb037
Original: Fill tonight's empty shifts with trained volunteers.
Restated: There are no steps.
Points:
e1: tonight only
e2: training required

### qwen3.5:9b (local, untuned) | cb038
Original: Ask backups one at a time until somebody agrees.
Restated: Try each backup until one agrees with yes.
Points:
e1: no overlapping requests
e2: stop at acceptance

### qwen3.5:9b (local, untuned) | cb039
Original: Don't ask the same person twice.
Restated: There are no steps.
Points:
e1: no repeat request
e2: uniqueness per person

### qwen3.5:9b (local, untuned) | cb040
Original: Count visitors who came back within a month.
Restated: How many visitors came back within 30 days?
Points:
e1: repeat visitors
e2: within one month

### qwen3.5:9b (local, untuned) | cb041
Original: If the pass was shared, call that a maybe.
Restated: If the pass was shared, mark it as maybe; otherwise not shared.
Points:
e1: shared pass case
e2: uncertain return

### qwen3.5:9b (local, untuned) | cb042
Original: Thank each household once even if they gave twice.
Restated: Thank each household.
Points:
e1: thank donors
e2: once per household

### qwen3.5:9b (local, untuned) | cb043
Original: Let the family choose whether their name goes on the wall.
Restated: There are no steps.
Points:
e1: family decides
e2: consent before listing

### qwen3.5:9b (local, untuned) | cb044
Original: Match foster homes to dogs under their weight limit.
Restated: There are no steps.
Points:
e1: below home limit
e2: compare dog weights

### qwen3.5:9b (local, untuned) | cb045
Original: Use pounds on the cards and kilos in the file.
Restated: There are no steps.
Points:
e1: cards in pounds
e2: file in kilograms

### qwen3.5:9b (local, untuned) | cb046
Original: Map the washed-out sections from Saturday's crew notes.
Restated: Show the crew notes.
Points:
e1: crew notes source
e2: Saturday notes

### qwen3.5:9b (local, untuned) | cb047
Original: Show the old route beside the detour.
Restated: There are no steps.
Points:
e1: retain original route
e2: simultaneous comparison

### qwen3.5:9b (local, untuned) | cb048
Original: Offer cancellations to the longest waiting patient first.
Restated: Group the cancellations by wait time and tell the one who has waited the longest.
Points:
e1: longest wait first
e2: offer open slot

### qwen3.5:9b (local, untuned) | cb049
Original: Give them fifteen minutes before asking the next person.
Restated: Wait 15 minutes, then go to the next person.
Points:
e1: fifteen minute window
e2: wait before next offer

### qwen3.5:9b (local, untuned) | cb050
Original: Help me track when Dad actually ate breakfast.
Restated: Check Dad's date, and hold it.
Points:
e1: Dad ate
e2: actual meal time

### qwen3.5:9b (local, untuned) | cb051
Original: Leave it blank if nobody saw him eat.
Restated: There are no steps.
Points:
e1: no witness
e2: default missing

### qwen3.5:9b (local, untuned) | cb052
Original: Show how far I walked each day in miles.
Restated: Show each walk's distance for today and yesterday.
Points:
e1: miles
e2: daily distances

### qwen3.5:9b (local, untuned) | cb053
Original: Mark days where my phone and watch disagree.
Restated: How many days did the phone and the watch disagree?
Points:
e1: phone and watch sources
e2: flag differing readings

### qwen3.5:9b (local, untuned) | cb054
Original: Group overnight records by the date people fell asleep.
Restated: Group the overnight records by the date people fell asleep.
Points:
e1: sleep onset date
e2: group by that date

### qwen3.5:9b (local, untuned) | cb055
Original: What if we only know roughly when that was?
Restated: There are no steps.
Points:
e1: imprecise onset
e2: roughly has no tolerance

### qwen3.5:9b (local, untuned) | cb056
Original: Send tomorrow's prep notes in each patient's preferred language.
Restated: There are no steps.
Points:
e1: tomorrow's visits
e2: language by recipient

### qwen3.5:9b (local, untuned) | cb057
Original: If we don't know it, ask before sending.
Restated: Ask before sending, and tell whoever runs this by Tuesday.
Points:
e1: ask when missing
e2: ask first

### qwen3.5:9b (local, untuned) | cb058
Original: Who was covering both desks when the alarm rang?
Restated: There are no steps.
Points:
e1: simultaneous coverage
e2: anchor at alarm

### qwen3.5:9b (local, untuned) | cb059
Original: Show the rota as it looked then, before corrections.
Restated: Look up the rota and hold it for corrections.
Points:
e1: historical version
e2: alarm time snapshot

### qwen3.5:9b (local, untuned) | cb060
Original: Compare my fastest mile before and after the break.
Restated: How much did the fastest mile change before and after the break?
Points:
e1: fastest mile each side
e2: compare across break

### qwen3.5:9b (local, untuned) | cb061
Original: Ignore downhill runs so it's fair.
Restated: There are no steps.
Points:
e1: exclude downhill
e2: fair comparison

### qwen3.5:9b (local, untuned) | cb062
Original: Ping both healers as soon as the shield drops.
Restated: Ping both healers, one then the other.
Points:
e1: shield loss trigger
e2: notify both healers

### qwen3.5:9b (local, untuned) | cb063
Original: If one is stunned, ping the reserve instead of that healer.
Restated: If one is stunned, ping the reserve; otherwise ping the healer.
Points:
e1: stunned exception
e2: replace only affected healer

### qwen3.5:9b (local, untuned) | cb064
Original: Save the board before each hint.
Restated: Publish the board and give a hint.
Points:
e1: board snapshot
e2: before hint

### qwen3.5:9b (local, untuned) | cb065
Original: Let me undo the hint without refunding the coin.
Restated: Undo the hint by adding a new act that takes it back, kept beside it.
Points:
e1: revert hint only
e2: keep coin spent

### qwen3.5:9b (local, untuned) | cb066
Original: Which players won three games straight today?
Restated: How many players won three games straight today?
Points:
e1: three consecutive wins
e2: today only

### qwen3.5:9b (local, untuned) | cb067
Original: A bye shouldn't break the streak or add to it.
Restated: There are no steps.
Points:
e1: ignore byes
e2: preserve streak across bye

### qwen3.5:9b (local, untuned) | cb068
Original: Replay the last ten seconds from the other player's view.
Restated: There are no steps.
Points:
e1: preceding ten seconds
e2: opponent perspective

### qwen3.5:9b (local, untuned) | cb069
Original: Slow it down only while the doors are closing.
Restated: There are no steps.
Points:
e1: restrict slowdown
e2: sync to door movement

### qwen3.5:9b (local, untuned) | cb070
Original: Split loot evenly among players present at the kill.
Restated: Share the loot among the players who were present at the kill.
Points:
e1: present at kill
e2: equal shares

### qwen3.5:9b (local, untuned) | cb071
Original: Put leftover coins in the guild bank.
Restated: There are no steps.
Points:
e1: indivisible remainder
e2: bank gets excess

### qwen3.5:9b (local, untuned) | cb072
Original: Compare each split to my best completed run.
Restated: Compare each split with the best completed run.
Points:
e1: best finished run
e2: split differences

### qwen3.5:9b (local, untuned) | cb073
Original: Keep the old record if the times tie.
Restated: There are no steps.
Points:
e1: equal times
e2: retain old record

### qwen3.5:9b (local, untuned) | cb074
Original: Seat newcomers beside someone who knows the rules.
Restated: There are no steps.
Points:
e1: adjacent experienced player
e2: knows rules undefined

### qwen3.5:9b (local, untuned) | cb075
Original: Rotate hosts every other round.
Restated: There are no steps.
Points:
e1: repeat rotation
e2: two round interval

### qwen3.5:9b (local, untuned) | cb076
Original: Play the alto part while I sing the melody.
Restated: Play the alto part and the melody at the same time.
Points:
e1: simultaneous parts
e2: I sing melody

### qwen3.5:9b (local, untuned) | cb077
Original: Loop the tricky bit until I tap stop.
Restated: There are no steps.
Points:
e1: tricky passage unspecified
e2: repeat until stop

### qwen3.5:9b (local, untuned) | cb078
Original: Queue five dance tracks under four minutes each.
Restated: Show the first five tracks under four minutes.
Points:
e1: five tracks
e2: each below four minutes

### qwen3.5:9b (local, untuned) | cb079
Original: Don't play the same artist back to back.
Restated: There are no steps.
Points:
e1: adjacent tracks
e2: different artists

### qwen3.5:9b (local, untuned) | cb080
Original: Save a copy before you clean up the vocals.
Restated: Save a copy of the vocals before cleaning them up.
Points:
e1: preserve original
e2: copy before cleanup

### qwen3.5:9b (local, untuned) | cb081
Original: Can we bring back just the breath before the chorus?
Restated: Show the chorus as it was the day before.
Points:
e1: selective restoration
e2: immediately before chorus

### qwen3.5:9b (local, untuned) | cb082
Original: Start the click two bars before I come in.
Restated: There are no steps.
Points:
e1: two bars early
e2: relative to drummer entry

### qwen3.5:9b (local, untuned) | cb083
Original: Fade it out once the bass joins.
Restated: There are no steps.
Points:
e1: bass entry trigger
e2: gradual removal after entry

### qwen3.5:9b (local, untuned) | cb084
Original: Pay the opener before dividing ticket money.
Restated: There are no steps.
Points:
e1: opener paid
e2: payment precedes split

### qwen3.5:9b (local, untuned) | cb085
Original: Use the door tally if the scanner went offline.
Restated: There are no steps.
Points:
e1: scanner outage
e2: substitute door tally

### qwen3.5:9b (local, untuned) | cb086
Original: Remind me to practice after dinner on weekdays.
Restated: Remind me to practice on weekdays, after dinner.
Points:
e1: after dinner trigger
e2: weekdays only

### qwen3.5:9b (local, untuned) | cb087
Original: Skip it if I've already played twenty minutes that day.
Restated: Check whether I've played within 20 minutes on a given day of the month.
Points:
e1: twenty minutes same day
e2: suppress reminder

### qwen3.5:9b (local, untuned) | cb088
Original: Which recordings are probably from the same show?
Restated: There are no steps.
Points:
e1: probable match
e2: group by show

### qwen3.5:9b (local, untuned) | cb089
Original: Tell me whether that's from the tape label or the sound.
Restated: Check the tape label, and use the sound if it matches.
Points:
e1: distinguish evidence sources
e2: explain basis for guess

### qwen3.5:9b (local, untuned) | cb090
Original: Whose turn is it to take the bins out?
Restated: There are no steps.
Points:
e1: responsible housemate
e2: current rotation

### qwen3.5:9b (local, untuned) | cb091
Original: If they're away, swap their turn with mine.
Restated: There are no steps.
Points:
e1: absence condition
e2: exchange both turns

### qwen3.5:9b (local, untuned) | cb092
Original: Water the raised beds at sunrise every third day.
Restated: Every 3 days at sunrise, water.
Points:
e1: sunrise schedule
e2: every third day

### qwen3.5:9b (local, untuned) | cb093
Original: Skip a cycle if we got half an inch of rain overnight.
Restated: There are no steps.
Points:
e1: half inch threshold
e2: skip one watering

### qwen3.5:9b (local, untuned) | cb094
Original: Keep the original schedule afterward.
Restated: There are no steps.
Points:
e1: preserve cadence
e2: original schedule

### qwen3.5:9b (local, untuned) | cb095
Original: Show me photos taken before the kids started school.
Restated: Find the photos taken before the kids started school.
Points:
e1: before school start
e2: capture date

### qwen3.5:9b (local, untuned) | cb096
Original: Hide anything the kids asked me not to share.
Restated: Which ones aren't among the ones the kids asked me not to share?
Points:
e1: respect children's requests
e2: exclude restricted photos

### qwen3.5:9b (local, untuned) | cb097
Original: Scale this recipe from six servings to ten.
Restated: Scale six servings up to ten servings.
Points:
e1: six to ten ratio
e2: ten servings

### qwen3.5:9b (local, untuned) | cb098
Original: Round eggs up, but leave the flour exact.
Restated: There are no steps.
Points:
e1: ceiling for eggs
e2: exempt flour

### qwen3.5:9b (local, untuned) | cb099
Original: How much did the heating bill jump since the rent went up?
Restated: There are no steps.
Points:
e1: heating cost difference
e2: anchor at rent change

### qwen3.5:9b (local, untuned) | cb100
Original: Compare the same months last year so winter doesn't skew it.
Restated: There are no steps.
Points:
e1: matching prior year months
e2: control seasonal bias

### qwen3.5:9b (local, untuned) | cb101
Original: Let me know if the cat hasn't come in by dusk.
Restated: Wait for the cat until dusk.
Points:
e1: dusk check
e2: cat still outside

### qwen3.5:9b (local, untuned) | cb102
Original: Try my neighbour if I don't answer within ten minutes.
Restated: Try my neighbour, and wait 10 for a response.
Points:
e1: neighbour backup
e2: ten minute wait

### qwen3.5:9b (local, untuned) | cb103
Original: Which shelves can I cut from the shortest board?
Restated: How many shelves are as long as the smallest board?
Points:
e1: shortest board
e2: shelves that fit

### qwen3.5:9b (local, untuned) | cb104
Original: Allow three millimetres for every saw cut.
Restated: There are no steps.
Points:
e1: three millimetre loss
e2: per cut

### qwen3.5:9b (local, untuned) | cg001
Original: Can you rank our three busiest pickup slots using last Saturday’s till receipts?
Restated: What are the three least popular pickup slots from the till receipts?
Points:
e1: Top three pickup slots
e2: Evidence comes from Saturday’s receipts

### qwen3.5:9b (local, untuned) | cg002
Original: If two slots tie, put the earlier one first so I know when to bring Jo in.
Restated: Group the slots by time and put them in order of time.
Points:
e1: Earlier slot wins a tie
e2: Ranking guides Jo’s start time

### qwen3.5:9b (local, untuned) | cg003
Original: Can Jo count the boxed orders while I check the till?
Restated: Count the boxed orders I've checked and tell Jo now.
Points:
e1: Jo counts boxed orders
e2: Counting overlaps my till check

### qwen3.5:9b (local, untuned) | cg004
Original: Can you make a source sheet that pairs each quotation with its archive and leaves doubtful dates marked as guesses?
Restated: Pair up the quotation with its fields from the archive.
Points:
e1: Name the archive for each quote
e2: Doubtful dates stay tentative

### qwen3.5:9b (local, untuned) | cg005
Original: Can pupils compare the quotes before they see my notes, so they form their own views?
Restated: There are no steps.
Points:
e1: Compare quotes before reading notes
e2: Protect independent interpretation

### qwen3.5:9b (local, untuned) | cg006
Original: Can you schedule a stock count after Thursday’s delivery and give the freezer section to Mo?
Restated: There are no steps.
Points:
e1: Thursday’s delivery triggers the count
e2: Mo counts freezer stock

### qwen3.5:9b (local, untuned) | cg007
Original: If Mo’s away, can the shift lead take over and initial the sheet before it’s filed?
Restated: If Mo is away, tell the shift lead to initial the sheet before filing it.
Points:
e1: Shift lead covers for Mo
e2: Filing requires the lead’s initials

### qwen3.5:9b (local, untuned) | cg008
Original: Can you put my therapist’s exercises on a card in the order she showed me?
Restated: Show the exercises in the order they're shown.
Points:
e1: Exercises come from my therapist
e2: Preserve the demonstrated sequence

### qwen3.5:9b (local, untuned) | cg009
Original: Can you leave room for her to clarify what “gentle” means at my Tuesday visit?
Restated: Tell me by Tuesday.
Points:
e1: Gentle needs a concrete definition
e2: Clarification happens at Tuesday’s visit

### qwen3.5:9b (local, untuned) | cg010
Original: Can you pick the two shortest games we own that seat six without teams?
Restated: Show the two shortest games we own that seat six without teams.
Points:
e1: Pick the two shortest games
e2: Each must seat six individual players

### qwen3.5:9b (local, untuned) | cg011
Original: If a seventh person comes, can we switch to team games and ask the newcomer to pick one?
Restated: Ask them, and do it by then.
Points:
e1: Seven players unlocks team games
e2: Offer the newcomer the choice

### qwen3.5:9b (local, untuned) | cg012
Original: Can you save the six-player list so I can bring it back after someone leaves?
Restated: Save it, and set its value.
Points:
e1: Keep the six-player list recoverable
e2: A departure prompts restoration

### qwen3.5:9b (local, untuned) | cg013
Original: Can you mark where the altos breathe while the tenors hold the last note?
Restated: Count the alto notes where we breathe, after the tenor's last note.
Points:
e1: Breath marks belong to the altos
e2: Breaths fall during the tenor note

### qwen3.5:9b (local, untuned) | cg014
Original: Can you label those marks as my suggestion so nobody mistakes them for the composer’s?
Restated: Tell the marks their label is set to "my suggestion".
Points:
e1: Director supplied the marks
e2: Avoid attributing edits to the composer

### qwen3.5:9b (local, untuned) | cg015
Original: Can you make a move-out list that puts wall repairs before painting and gives us two evenings for both?
Restated: Do the wall repairs and the painting, one ahead of the other, within two evenings.
Points:
e1: Repair walls before painting
e2: Two evenings total for both jobs

### qwen3.5:9b (local, untuned) | cg016
Original: Can we skip painting if the landlord accepts the patches and keep that approval with the photos?
Restated: Check with the landlord about the patches and keep the photos.
Points:
e1: Accepted patches make painting optional
e2: Landlord supplies the approval to retain

### qwen3.5:9b (local, untuned) | cg017
Original: Can you draft a note offering regulars first pick of the damaged jackets before we list them online?
Restated: Message the regulars about the damaged jackets by email, before listing them online.
Points:
e1: Offer regulars first choice
e2: Contact regulars before listing online

### qwen3.5:9b (local, untuned) | cg018
Original: Can you give them until noon Friday and use the shelf price unless a jacket is torn?
Restated: Hold the offer until noon Friday and add the shelf price, with a reason.
Points:
e1: Offer ends Friday at noon
e2: Shelf price is the default

### qwen3.5:9b (local, untuned) | cg019
Original: Can you check which readings I rounded to whole grams using the raw numbers in my lab book?
Restated: Check each lab book reading is within 1 cent of the other.
Points:
e1: Check whole-gram rounding
e2: Lab book supplies raw values

### qwen3.5:9b (local, untuned) | cg020
Original: Can you flag the changed readings and leave my original table recoverable?
Restated: There are no steps.
Points:
e1: Identify readings that changed
e2: Preserve original table

### qwen3.5:9b (local, untuned) | cg021
Original: Can you pair each new dog walker with a mentor for their first two shifts?
Restated: Pair up new dog walkers with mentors for 2 shifts.
Points:
e1: Pair each beginner with a mentor
e2: Mentoring covers two shifts

### qwen3.5:9b (local, untuned) | cg022
Original: If a mentor cancels, can the coordinator clear a replacement before the walk starts?
Restated: There are no steps.
Points:
e1: Cancellation calls for a replacement
e2: Coordinator must clear the replacement

### qwen3.5:9b (local, untuned) | cg023
Original: Can you write a reminder that asks patients to bring their referral and arrives two days before the visit?
Restated: Remind the patients to bring their referral.
Points:
e1: Ask patients to bring referrals
e2: Send two days before each visit

### qwen3.5:9b (local, untuned) | cg024
Original: If the text bounces, can we try once more and then put the patient on my call list?
Restated: Try texting, and if it bounces put the patient on the call list.
Points:
e1: Retry the text once
e2: Call list is the fallback

### qwen3.5:9b (local, untuned) | cg025
Original: Can you keep my call list separate from Ana’s so we don’t both ring the same patient?
Restated: There are no steps.
Points:
e1: Ana and I own separate lists
e2: Prevent duplicate calls

### qwen3.5:9b (local, untuned) | cg026
Original: Can you make the bridge creak when the player steps on it and shake while the sound plays?
Restated: There are no steps.
Points:
e1: Stepping on the bridge triggers creaking
e2: Shaking overlaps the sound

### qwen3.5:9b (local, untuned) | cg027
Original: Can it stay quiet on the return trip unless the player brings the cart?
Restated: There are no steps.
Points:
e1: Return crossings are quiet by default
e2: Bringing the cart overrides silence

### qwen3.5:9b (local, untuned) | cg028
Original: Can you make a practice card that has Eli clap the rhythm before playing it and repeat each bar twice?
Restated: There are no steps.
Points:
e1: Clap before playing
e2: Repeat each bar twice

### qwen3.5:9b (local, untuned) | cg029
Original: Can you replace “slowly” with 60 beats per minute so his dad can set the metronome?
Restated: Tell Dad to set it to 60.
Points:
e1: Slowly means 60 beats per minute
e2: Help his dad set the metronome

### qwen3.5:9b (local, untuned) | cg030
Original: Can you split the water bill by nights stayed and round each share to the nearest cent?
Restated: Share the water bill by nights stayed, rounded to 2.
Points:
e1: Share depends on nights stayed
e2: Round shares to nearest cent

### qwen3.5:9b (local, untuned) | cg031
Original: Can you show how much my share changed since May using the bill I emailed yesterday?
Restated: There are no steps.
Points:
e1: Compare my share with May
e2: Use yesterday’s emailed bill

### qwen3.5:9b (local, untuned) | cg032
Original: Can you draft a wedding quote that uses roses by default and lets the couple approve any substitution?
Restated: There are no steps.
Points:
e1: Roses are the default
e2: Couple approves substitutions

### qwen3.5:9b (local, untuned) | cg033
Original: Can you hold the price for ten days and call the peony cost an estimate?
Restated: Hold the price for 10 days and call the peony cost an estimate.
Points:
e1: Price hold lasts ten days
e2: Peony cost is uncertain

### qwen3.5:9b (local, untuned) | cg034
Original: Can you list the five most borrowed mysteries using this term’s checkout log?
Restated: Which five mystery books were checked out least this term?
Points:
e1: Top five mysteries by borrowing
e2: Use this term’s checkout log

### qwen3.5:9b (local, untuned) | cg035
Original: Can you count renewals only when a different pupil takes the book, so one long loan can’t skew the display?
Restated: How many renewals were by a different pupil taking the book?
Points:
e1: Count another loan only for a different pupil
e2: Prevent one long loan skewing results

### qwen3.5:9b (local, untuned) | cg036
Original: Can you assign the north beds to the Tuesday crew and have them water after the mulch goes down?
Restated: Tell Tuesday's crew about the north beds and water them, after the mulch goes down.
Points:
e1: Tuesday crew owns the north beds
e2: Mulch before watering

### qwen3.5:9b (local, untuned) | cg037
Original: If it rains overnight, can they check the soil at noon before deciding whether to water?
Restated: There are no steps.
Points:
e1: Overnight rain changes the plan
e2: Soil check happens at noon

### qwen3.5:9b (local, untuned) | cg038
Original: Can you help me log when the whistle starts and whether I’m wearing my glasses at the same time?
Restated: Check each reading against the list and tell the count.
Points:
e1: Record whistle onset
e2: Record glasses worn during the whistle

### qwen3.5:9b (local, untuned) | cg039
Original: Can you mark the times I only half remember so the audiologist can tell which entries are rough?
Restated: There are no steps.
Points:
e1: Some times are uncertain
e2: Help audiologist distinguish rough entries

### qwen3.5:9b (local, untuned) | cg040
Original: Can you order the hints from least revealing to most revealing and hide the last one until the solver asks?
Restated: Give the least revealing hint first and wait for the response.
Points:
e1: Rank hints by how much they reveal
e2: Solver request unlocks final hint

### qwen3.5:9b (local, untuned) | cg041
Original: Can you restore yesterday’s first hint and tell me which word you swapped out?
Restated: There are no steps.
Points:
e1: Restore yesterday’s first hint
e2: Identify the replaced word

### qwen3.5:9b (local, untuned) | cg042
Original: Can you map the count-in before the bass entrance and show where my fill overlaps the first chord?
Restated: Count the bass entrances that are before.
Points:
e1: Count-in precedes bass entrance
e2: Drum fill overlaps first chord

### qwen3.5:9b (local, untuned) | cg043
Original: Can you take the tempo from our rehearsal tape and call it approximate until Lin checks it?
Restated: There are no steps.
Points:
e1: Rehearsal tape supplies tempo
e2: Tempo remains approximate pending Lin’s check

### qwen3.5:9b (local, untuned) | cg044
Original: Can you make a chore wheel that rotates on Sundays and keeps the bins with me?
Restated: There are no steps.
Points:
e1: Rotate chores on Sundays
e2: Parent keeps bin duty

### qwen3.5:9b (local, untuned) | cg045
Original: Can you let the kids swap a turn if both agree and switch it back the following week?
Restated: There are no steps.
Points:
e1: Both children must agree to a swap
e2: Restore assignments the following week

### qwen3.5:9b (local, untuned) | cg046
Original: Can you put their names beside the swapped jobs so their granddad knows whom to remind?
Restated: There are no steps.
Points:
e1: Name each swapped job’s owner
e2: Help granddad direct reminders

### qwen3.5:9b (local, untuned) | cg047
Original: Can you sort repairs by promised pickup time and flag anything due within two hours?
Restated: How many repairs are promised for pickup within the next 2 days?
Points:
e1: Sort by promised pickup time
e2: Flag two-hour deadline window

### qwen3.5:9b (local, untuned) | cg048
Original: When a part arrives, can you alert the mechanic handling that bike?
Restated: When a part arrives, tell the mechanic handling that bike.
Points:
e1: Part arrival triggers alert
e2: Alert the assigned mechanic

### qwen3.5:9b (local, untuned) | cg049
Original: Can you schedule costume fittings while the chorus rehearses and give each soloist ten minutes?
Restated: Do the costume fittings while the chorus rehearses, 10 minutes each, and tell each soloist.
Points:
e1: Fittings overlap chorus rehearsal
e2: Each soloist gets ten minutes

### qwen3.5:9b (local, untuned) | cg050
Original: Can you put Bea first if her bus is on time and use Max as the backup opener?
Restated: There are no steps.
Points:
e1: Bea opens if her bus is on time
e2: Max is the backup opener

### qwen3.5:9b (local, untuned) | cg051
Original: Can you draft a thank-you for first-time donors that mentions the ramp their gifts will fund?
Restated: Draft a thank-you.
Points:
e1: Thank first-time donors
e2: Gifts will fund a ramp

### qwen3.5:9b (local, untuned) | cg052
Original: Can you hold it until finance confirms the gifts and send it under the director’s name?
Restated: Wait for finance to confirm the gifts, and send the note by email from the director.
Points:
e1: Finance confirmation gates sending
e2: Director is the named sender

### qwen3.5:9b (local, untuned) | cg053
Original: Can you make a diary that records naps in minutes and lets me mark a duration as a guess?
Restated: Show the diary's nap entries and their duration.
Points:
e1: Measure naps in minutes
e2: Allow uncertain durations

### qwen3.5:9b (local, untuned) | cg054
Original: Can you add a box for what woke me and leave it blank if I slept through?
Restated: There are no steps.
Points:
e1: Record the event that woke me
e2: Leave blank after uninterrupted sleep

### qwen3.5:9b (local, untuned) | cg055
Original: Can you pair players by rating for round one and keep siblings apart unless there’s no other pairing?
Restated: Pair up the players by rating, but not siblings.
Points:
e1: Rating-based pairing applies in round one
e2: Pair siblings only if unavoidable

### qwen3.5:9b (local, untuned) | cg056
Original: Can you save the draw before late entries so we can undo a reshuffle?
Restated: Draw it.
Points:
e1: Save a recoverable draw
e2: Save before adding late entries

### qwen3.5:9b (local, untuned) | cg057
Original: Can you cut the theme to twelve seconds and let the host start speaking over the final chord?
Restated: There are no steps.
Points:
e1: Theme lasts twelve seconds
e2: Host speech overlaps final chord

### qwen3.5:9b (local, untuned) | cg058
Original: Can you keep the long mix as a fallback for episodes without a spoken intro?
Restated: There are no steps.
Points:
e1: Long mix is the fallback
e2: Use it for episodes without spoken intros

### qwen3.5:9b (local, untuned) | cg059
Original: Can you scale this soup to six bowls using the quantities on Gran’s handwritten card?
Restated: Look up the quantities on Gran's handwritten card and scale them for 6.
Points:
e1: Yield is six bowls
e2: Quantities come from Gran’s card

### qwen3.5:9b (local, untuned) | cg060
Original: Can you round the onions to whole ones and flag “a knob of butter” for me to ask Gran about?
Restated: Round the onions down to a whole number.
Points:
e1: Use whole onions
e2: A knob needs clarification

### qwen3.5:9b (local, untuned) | cg061
Original: Can you put dented cartons on Mei’s inspection list when the delivery scan finishes?
Restated: When the delivery scan finishes, add the dented cartons to the inspection list and tell Mei.
Points:
e1: Mei inspects dented cartons
e2: Completed scan triggers listing

### qwen3.5:9b (local, untuned) | cg062
Original: Can you leave them off the sales floor until she signs and show which cartons she released today?
Restated: There are no steps.
Points:
e1: Mei’s signature gates sale
e2: Identify cartons released today

### qwen3.5:9b (local, untuned) | cg063
Original: Can you show me the fraction step before converting to a decimal and round only the final answer?
Restated: There are no steps.
Points:
e1: Show fraction before decimal
e2: Round only at the end

### qwen3.5:9b (local, untuned) | cg064
Original: Can I try another one twice before you show the working?
Restated: Try each problem, retrying.
Points:
e1: Allow two attempts
e2: Hold working until attempts are used

### qwen3.5:9b (local, untuned) | cg065
Original: Can you mark the three fullest bags on the map using the crew’s weigh-in slips?
Restated: What are the three lowest-count weigh-in slips from the crew's map?
Points:
e1: Mark the top three bags by weight
e2: Weights come from crew slips

### qwen3.5:9b (local, untuned) | cg066
Original: Can you round weights to whole kilos for the poster but keep the raw list for next year?
Restated: Round the weights down and keep the raw list unrounded.
Points:
e1: Poster uses whole kilograms
e2: Retain unrounded source list

### qwen3.5:9b (local, untuned) | cg067
Original: Can you draft a note asking my brother to cover lunch while I take Mum to her appointment?
Restated: Message my brother to ask him to cover lunch.
Points:
e1: Ask brother to cover lunch
e2: Lunch cover overlaps appointment trip

### qwen3.5:9b (local, untuned) | cg068
Original: If he’s busy, can you draft a separate request for Jo without sharing Mum’s appointment details?
Restated: There are no steps.
Points:
e1: Jo is the backup contact
e2: Omit appointment details from Jo’s request

### qwen3.5:9b (local, untuned) | cg069
Original: Can you help me write a spell that fades at sunrise unless the caster dismisses it sooner?
Restated: There are no steps.
Points:
e1: Sunrise triggers fading
e2: Early dismissal overrides sunrise

### qwen3.5:9b (local, untuned) | cg070
Original: Can you replace “nearby” with six squares so the referee can judge it on the map?
Restated: There are no steps.
Points:
e1: Nearby means six squares
e2: Enable map-based rulings

### qwen3.5:9b (local, untuned) | cg071
Original: Can you list the keys that still buzz after tuning and mark the ones I only heard once as uncertain?
Restated: Which keys buzz after tuning, and how many did I say yes to?
Points:
e1: Assess buzz after tuning
e2: Single hearing gets an uncertainty mark

### qwen3.5:9b (local, untuned) | cg072
Original: Can you have Sam test those keys again while I listen from the back row?
Restated: Tell Sam about it.
Points:
e1: Retest the flagged keys
e2: Back-row listening overlaps Sam’s test

### qwen3.5:9b (local, untuned) | cg073
Original: Can you make a paint list from the labels in the shed and put the hallway first?
Restated: Count the labels in the shed, plus the hallway.
Points:
e1: Shed labels supply paint details
e2: Hallway gets first priority

### qwen3.5:9b (local, untuned) | cg074
Original: Can you mark “warm white” as unclear where the label has no code, so I remember to bring a chip?
Restated: There are no steps.
Points:
e1: Warm white without a code is ambiguous
e2: Reminder to bring a paint chip

### qwen3.5:9b (local, untuned) | cg075
Original: Can you make an opening checklist that has the first barista weigh the beans before filling the hopper?
Restated: The first barista weighs the beans before filling the hopper, both at once.
Points:
e1: First barista weighs beans
e2: Weigh before filling hopper

### qwen3.5:9b (local, untuned) | cg076
Original: Can you use grams throughout and leave space for a second weighing if the scale flickers?
Restated: There are no steps.
Points:
e1: Record weights in grams
e2: Allow reweighing after scale flicker

### qwen3.5:9b (local, untuned) | cg077
Original: Can you cut the match report to 200 words and mark which quotes came from the captain?
Restated: There are no steps.
Points:
e1: Length measured in words with target 200
e2: Identify captain’s quotes

### qwen3.5:9b (local, untuned) | cg078
Original: Can you show the cuts to the reporter before we ask the coach to clear her quote?
Restated: Tell the reporter about the cuts, and have the coach clear her quote.
Points:
e1: Reporter sees cuts before coach review
e2: Coach clears her own quote

### qwen3.5:9b (local, untuned) | cg079
Original: Can you build a ten-minute reading warm-up that lets the learner choose the passage?
Restated: There are no steps.
Points:
e1: Warm-up lasts ten minutes
e2: Learner chooses the passage

### qwen3.5:9b (local, untuned) | cg080
Original: If she stalls on a word, can the prompt offer one retry before I read it aloud?
Restated: If the learner stalls on a word, prompt them.
Points:
e1: Stalling triggers the prompt
e2: Offer one retry

### qwen3.5:9b (local, untuned) | cg081
Original: Can you draft a message asking Lee whether he wants company during tomorrow’s infusion?
Restated: Message Lee by Tuesday to ask whether he wants company.
Points:
e1: Ask Lee whether company is welcome
e2: Visit would overlap infusion

### qwen3.5:9b (local, untuned) | cg082
Original: Can you say I’ll stay twenty minutes unless he asks me to leave sooner?
Restated: If he asks me to leave sooner, I'll stay 20 minutes at most.
Points:
e1: Planned visit lasts twenty minutes
e2: Lee can end it early

### qwen3.5:9b (local, untuned) | cg083
Original: Can you rank players by their best two runs and label scores we only have by word of mouth?
Restated: Group the players by runs, and show the last two by score.
Points:
e1: Rank using each player’s best two runs
e2: Label verbally reported scores

### qwen3.5:9b (local, untuned) | cg084
Original: Can you give players until Friday to dispute a score and let the referee approve corrections?
Restated: Players get until Friday to dispute a score, and I tell the referee.
Points:
e1: Disputes due by Friday
e2: Referee approves corrections

### qwen3.5:9b (local, untuned) | cg085
Original: Can you mark my entrance after the flute solo and circle the bar where our melodies overlap?
Restated: There are no steps.
Points:
e1: Cello enters after flute solo
e2: Circle simultaneous melodies

### qwen3.5:9b (local, untuned) | cg086
Original: Can you pencil in the conductor’s new fingering so I can erase it after rehearsal?
Restated: Tell the conductor to pencil in the new fingering and remind me to erase it, by rehearsal.
Points:
e1: Conductor supplied the fingering
e2: Fingering mark must be removable

### qwen3.5:9b (local, untuned) | cg087
Original: Can you write out my biscuit recipe with oven temperatures in Celsius and cooling before icing?
Restated: There are no steps.
Points:
e1: Use Celsius for oven temperatures
e2: Cool before icing

### qwen3.5:9b (local, untuned) | cg088
Original: Can you leave “until golden” in my words and ask my granddaughter what colour she sees on her first batch?
Restated: Ask my granddaughter about the first batch.
Points:
e1: Golden remains a subjective cue
e2: Ask granddaughter to describe batch colour

### qwen3.5:9b (local, untuned) | cg089
Original: Can you draft an invoice that bills the first sketch at a flat rate and charges by the hour for revisions?
Restated: Show the first sketch's flat rate and count the revisions.
Points:
e1: Rate depends on sketch versus revision
e2: Revision billing unit is one hour

### qwen3.5:9b (local, untuned) | cg090
Original: Can you date it when the client accepts the cover and make payment due thirty days later?
Restated: When the client accepts the cover, set the date and have payment due 30 days later.
Points:
e1: Cover acceptance sets invoice date
e2: Payment due thirty days after acceptance

### qwen3.5:9b (local, untuned) | cg091
Original: Can you sort pupils by coach and assign one adult to count each group before departure?
Restated: Group the pupils by coach and count each group.
Points:
e1: One adult counts each coach group
e2: Count before departure

### qwen3.5:9b (local, untuned) | cg092
Original: If the count is short, can you have the same adult count again before calling the office?
Restated: How many adults are present?
Points:
e1: Repeat a short count
e2: Original adult handles recount

### qwen3.5:9b (local, untuned) | cg093
Original: Can you compare ticket income with last winter using the door sheets for both shows?
Restated: Show the door sheets from before last winter.
Points:
e1: Compare income across shows
e2: Use both shows’ door sheets

### qwen3.5:9b (local, untuned) | cg094
Original: Can you give the increase to the nearest pound and mark it provisional until the refunds clear?
Restated: Round the increase and hold it with a provisional note until refunds clear.
Points:
e1: Round increase to nearest pound
e2: Increase is provisional pending refunds

### qwen3.5:9b (local, untuned) | cg095
Original: Can you draft a call script asking the venue how wide its “accessible entrance” is in centimetres?
Restated: Message the venue to ask about the width of the accessible entrance.
Points:
e1: Clarify accessible entrance by actual width
e2: Request width in centimetres

### qwen3.5:9b (local, untuned) | cg096
Original: If the front desk guesses, can the script ask the building manager to measure it?
Restated: Ask the building manager.
Points:
e1: Front desk answer may be a guess
e2: Building manager takes measurement

### qwen3.5:9b (local, untuned) | cg097
Original: Can you set up a teaching table where a volunteer explains one round before newcomers play?
Restated: There are no steps.
Points:
e1: Volunteer explains the round
e2: Demonstration precedes newcomer play

### qwen3.5:9b (local, untuned) | cg098
Original: Can you keep a seat open for late arrivals until eight and then offer it to the waiting list?
Restated: There are no steps.
Points:
e1: Reserve seat until eight
e2: Offer freed seat to waiting list

### qwen3.5:9b (local, untuned) | cg099
Original: Can you pick the three shortest clean edits from the label’s track sheet?
Restated: Show the three shortest clean edits from the label's track sheet.
Points:
e1: Pick three shortest clean edits
e2: Use label’s track sheet

### qwen3.5:9b (local, untuned) | cg100
Original: If two edits run the same length, can the presenter choose and log why for tomorrow’s producer?
Restated: There are no steps.
Points:
e1: Presenter breaks duration ties
e2: Explain choice to tomorrow’s producer

### qwen3.5:9b (local, untuned) | cg101
Original: Can you make a laundry rota that starts after the cheap rate kicks in and alternates who goes first each week?
Restated: There are no steps.
Points:
e1: Cheap rate triggers laundry start
e2: First slot rotates between flatmates

### qwen3.5:9b (local, untuned) | cg102
Original: If a wash fails, can that person retry once before the next person’s slot begins?
Restated: Try each person on the wash.
Points:
e1: Allow one retry for a failed wash
e2: Retry precedes next person’s slot

### qwen3.5:9b (local, untuned) | cg103
Original: Can you list my five best-selling jams by jars sold using the tally cards from Sunday?
Restated: What are the five least-sold jams on Sunday from the tally cards?
Points:
e1: Top five jams by jar count
e2: Use Sunday’s tally cards

### qwen3.5:9b (local, untuned) | cg104
Original: Can you flag flavours that moved up since last week and mark any rank based on a smudged tally as uncertain?
Restated: There are no steps.
Points:
e1: Flag upward moves since last week
e2: Smudged tallies make ranks uncertain

