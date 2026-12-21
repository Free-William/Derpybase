### claude-haiku-c | cb001
Original: Which three loaves sold out earliest on Saturdays?
Restated: Look at Saturday's sales, group them by loaf, and show me the three loaves that sold out earliest.
Points:
e1: three earliest sellouts
e2: Saturdays only

### claude-haiku-c | cb002
Original: Only count days we baked at least twenty of that loaf.
Restated: Count the days where a loaf count was at least 20.
Points:
e1: minimum twenty baked
e2: match loaf and day

### claude-haiku-c | cb003
Original: Can I see how that list changed since we raised prices?
Restated: Show me the change between the list as it was on the price rise date and the list now.
Points:
e1: compare rankings
e2: split at price increase

### claude-haiku-c | cb004
Original: When a repair is picked up, text the rider a receipt.
Restated: When the repair is picked up, text the rider a receipt.
Points:
e1: pickup triggers text
e2: rider receives receipt

### claude-haiku-c | cb005
Original: If it's a gift, send it to whoever paid instead.
Restated: If the order is a gift, message whoever paid through the usual channel; otherwise message the recipient.
Points:
e1: gift exception
e2: substitute payer for rider

### claude-haiku-c | cb006
Original: Show me net take by stall after card fees.
Restated: For each stall, work out the total sales minus the total card fees.
Points:
e1: subtract fees first
e2: separate stall totals

### claude-haiku-c | cb007
Original: Round once at closing, to the nearest nickel.
Restated: At the closing, round the total to 2 places.
Points:
e1: nearest five cents
e2: round only final total

### claude-haiku-c | cb008
Original: Can we print envelopes while the invitations dry?
Restated: Print the envelopes and dry the invitations at the same time, and wait for both.
Points:
e1: overlap printing with drying
e2: shop prints envelopes

### claude-haiku-c | cb009
Original: Hold the whole order until Jo signs off on a sample.
Restated: Hold the whole order until Jo signs off on a sample.
Points:
e1: sample approval gates order
e2: Jo approves

### claude-haiku-c | cb010
Original: If she says no, restore yesterday's design.
Restated: If her answer is no, restore yesterday's design; otherwise keep the current one.
Points:
e1: rejection triggers change
e2: recover yesterday's design

### claude-haiku-c | cb011
Original: List leases ending in the next six weeks.
Restated: Show me the leases whose end date is within 42 days of today.
Points:
e1: six weeks ahead
e2: use lease end date

### claude-haiku-c | cb012
Original: Put empty units in a separate list so I can book cleaners.
Restated: Find the units with no tenant and hand that list to the cleaners.
Points:
e1: isolate vacancies
e2: plan cleaning

### claude-haiku-c | cb013
Original: Flag orders that might miss the funeral.
Restated: Show me the orders that will be ready before the funeral.
Points:
e1: possible lateness
e2: funeral is deadline

### claude-haiku-c | cb014
Original: Use the chapel's time if it disagrees with our ticket.
Restated: If the chapel's time isn't the same as our ticket time, use the chapel's time; otherwise use ours.
Points:
e1: chapel supplies time
e2: chapel wins conflict

### claude-haiku-c | cb015
Original: Order enough oat milk to last through Friday.
Restated: How many days are there between today and Friday?
Points:
e1: include Friday
e2: enough depends on demand

### claude-haiku-c | cb016
Original: Use last Friday's sales if the forecast is blank.
Restated: Use the forecast, but if it's empty use last Friday's sales.
Points:
e1: replace missing forecast
e2: prior Friday sales

### claude-haiku-c | cb017
Original: Which alterations have we redone more than once?
Restated: Group the alterations by job and show the jobs that came up more than once.
Points:
e1: multiple reworks
e2: exclude single rework

### claude-haiku-c | cb018
Original: Show who did the original fitting, too.
Restated: Who was the fitter at the original fitting?
Points:
e1: identify fitter
e2: first fitting only

### claude-haiku-c | cb019
Original: Pair kids who chose different experiments.
Restated: Group the kids by their experiment.
Points:
e1: different choices
e2: groups of two

### claude-haiku-c | cb020
Original: Keep siblings apart even if one kid has to work alone.
Restated: There are no steps.
Points:
e1: exclude sibling pairs
e2: allow solo work

### claude-haiku-c | cb021
Original: Remind families three school days before books are due.
Restated: Remind the families three days before the books are due.
Points:
e1: contact families
e2: three instructional days before due

### claude-haiku-c | cb022
Original: Skip anyone who's already renewed.
Restated: Show the families who haven't renewed.
Points:
e1: exclude renewals
e2: check before sending

### claude-haiku-c | cb023
Original: Rank teams by wins, breaking ties on speaker points.
Restated: Put the teams in order of their wins.
Points:
e1: wins first
e2: speaker points break ties

### claude-haiku-c | cb024
Original: Drop the lowest speaker score on each side first.
Restated: For each side, drop their lowest score.
Points:
e1: minimum per side
e2: drop before ranking

### claude-haiku-c | cb025
Original: How many full 30 cm strips can each class cut from its roll?
Restated: For each class, divide the roll length by 30.
Points:
e1: thirty centimetres per strip
e2: round down per roll

### claude-haiku-c | cb026
Original: Leave a metre untouched for the display.
Restated: There are no steps.
Points:
e1: reserve before dividing
e2: display material

### claude-haiku-c | cb027
Original: Show students missing both forms as of noon.
Restated: Find the students missing both forms 1 and 2, as it was at noon.
Points:
e1: neither form filed
e2: noon cutoff

### claude-haiku-c | cb028
Original: Which cleared up since I last checked?
Restated: Show the problems that were last checked before they were cleared.
Points:
e1: newly resolved cases
e2: previous personal check

### claude-haiku-c | cb029
Original: Tell drivers when a stop moves more than a block.
Restated: When a stop has moved more than one block, tell the drivers the stop moved.
Points:
e1: stop relocation trigger
e2: block distance unclear

### claude-haiku-c | cb030
Original: Wait until dispatch confirms the new address.
Restated: Hold off on the next step until dispatch confirms the new address.
Points:
e1: require confirmation
e2: dispatch confirms

### claude-haiku-c | cb031
Original: Quiz me again on the fractions I missed.
Restated: Ask me each fraction I missed.
Points:
e1: repeat practice
e2: missed fractions only

### claude-haiku-c | cb032
Original: Stop after I get four right in a row.
Restated: Keep asking me fraction questions until I get four right in a row.
Points:
e1: stop at streak
e2: four correct

### claude-haiku-c | cb033
Original: Pack the soonest expiring boxes first.
Restated: Put the boxes in order of expiry date.
Points:
e1: earliest expiry first
e2: packing order

### claude-haiku-c | cb034
Original: Set aside anything dated today for walk-ins.
Restated: Show the items dated today.
Points:
e1: today's date only
e2: reserve for walk-ins

### claude-haiku-c | cb035
Original: Which numbers in this draft came from interviews?
Restated: Show the numbers that came from an interview.
Points:
e1: interview source
e2: numbers in draft only

### claude-haiku-c | cb036
Original: Mark rough estimates so readers don't take them as counts.
Restated: Show the numbers that are rough estimates.
Points:
e1: approximate values
e2: prevent confusion with counts

### claude-haiku-c | cb037
Original: Fill tonight's empty shifts with trained volunteers.
Restated: Find the shifts with no volunteer, and the volunteers who are trained.
Points:
e1: tonight only
e2: training required

### claude-haiku-c | cb038
Original: Ask backups one at a time until somebody agrees.
Restated: Ask each backup in turn whether they'll cover, until somebody agrees.
Points:
e1: no overlapping requests
e2: stop at acceptance

### claude-haiku-c | cb039
Original: Don't ask the same person twice.
Restated: Don't ask backups who have already been asked.
Points:
e1: no repeat request
e2: uniqueness per person

### claude-haiku-c | cb040
Original: Count visitors who came back within a month.
Restated: Count the visitors whose second visit was within 30 days of their first.
Points:
e1: repeat visitors
e2: within one month

### claude-haiku-c | cb041
Original: If the pass was shared, call that a maybe.
Restated: If the pass was shared say "maybe"; otherwise say "not shared".
Points:
e1: shared pass case
e2: uncertain return

### claude-haiku-c | cb042
Original: Thank each household once even if they gave twice.
Restated: Send each household, once, a thank-you card for their gift.
Points:
e1: thank donors
e2: once per household

### claude-haiku-c | cb043
Original: Let the family choose whether their name goes on the wall.
Restated: Ask the family whether their name goes on the wall.
Points:
e1: family decides
e2: consent before listing

### claude-haiku-c | cb044
Original: Match foster homes to dogs under their weight limit.
Restated: For each home, find the dogs lighter than the home's weight limit.
Points:
e1: below home limit
e2: compare dog weights

### claude-haiku-c | cb045
Original: Use pounds on the cards and kilos in the file.
Restated: Round the weight in pounds to a whole number, and convert the weight in kilos by multiplying by 2.20462.
Points:
e1: cards in pounds
e2: file in kilograms

### claude-haiku-c | cb046
Original: Map the washed-out sections from Saturday's crew notes.
Restated: Show the sections whose note status is washed out.
Points:
e1: crew notes source
e2: Saturday notes

### claude-haiku-c | cb047
Original: Show the old route beside the detour.
Restated: Show the driver the old route beside the detour.
Points:
e1: retain original route
e2: simultaneous comparison

### claude-haiku-c | cb048
Original: Offer cancellations to the longest waiting patient first.
Restated: Put the patients in order of how long they've waited, and ask each about a cancelled slot.
Points:
e1: longest wait first
e2: offer open slot

### claude-haiku-c | cb049
Original: Give them fifteen minutes before asking the next person.
Restated: Ask the first person the question, then ask the next person the same question.
Points:
e1: fifteen minute window
e2: wait before next offer

### claude-haiku-c | cb050
Original: Help me track when Dad actually ate breakfast.
Restated: Show the log entries for breakfast.
Points:
e1: Dad ate
e2: actual meal time

### claude-haiku-c | cb051
Original: Leave it blank if nobody saw him eat.
Restated: If nobody saw him eat, leave it blank; otherwise give the time he ate.
Points:
e1: no witness
e2: default missing

### claude-haiku-c | cb052
Original: Show how far I walked each day in miles.
Restated: For each day from the start to the end, show the distance walked.
Points:
e1: miles
e2: daily distances

### claude-haiku-c | cb053
Original: Mark days where my phone and watch disagree.
Restated: Show the days when the phone steps and watch steps don't match.
Points:
e1: phone and watch sources
e2: flag differing readings

### claude-haiku-c | cb054
Original: Group overnight records by the date people fell asleep.
Restated: Group the records by sleep date.
Points:
e1: sleep onset date
e2: group by that date

### claude-haiku-c | cb055
Original: What if we only know roughly when that was?
Restated: Mark the time of that as a guess.
Points:
e1: imprecise onset
e2: roughly has no tolerance

### claude-haiku-c | cb056
Original: Send tomorrow's prep notes in each patient's preferred language.
Restated: Send each patient tomorrow's prep notes in their preferred language.
Points:
e1: tomorrow's visits
e2: language by recipient

### claude-haiku-c | cb057
Original: If we don't know it, ask before sending.
Restated: If the value is unknown, hold off sending the patient the prep notes and ask first.
Points:
e1: ask when missing
e2: ask first

### claude-haiku-c | cb058
Original: Who was covering both desks when the alarm rang?
Restated: Show the rota as it was when the alarm rang, and who was on both desk one and desk two.
Points:
e1: simultaneous coverage
e2: anchor at alarm

### claude-haiku-c | cb059
Original: Show the rota as it looked then, before corrections.
Restated: Show the rota as it was before the corrections.
Points:
e1: historical version
e2: alarm time snapshot

### claude-haiku-c | cb060
Original: Compare my fastest mile before and after the break.
Restated: Compare my smallest mile before the break with my smallest after the break.
Points:
e1: fastest mile each side
e2: compare across break

### claude-haiku-c | cb061
Original: Ignore downhill runs so it's fair.
Restated: Show the runs that weren't downhill.
Points:
e1: exclude downhill
e2: fair comparison

### claude-haiku-c | cb062
Original: Ping both healers as soon as the shield drops.
Restated: When the shield drops, ping each healer.
Points:
e1: shield loss trigger
e2: notify both healers

### claude-haiku-c | cb063
Original: If one is stunned, ping the reserve instead of that healer.
Restated: If the healer is stunned, ping the reserve; otherwise ping the healer.
Points:
e1: stunned exception
e2: replace only affected healer

### claude-haiku-c | cb064
Original: Save the board before each hint.
Restated: For each hint, save the board and then give the hint.
Points:
e1: board snapshot
e2: before hint

### claude-haiku-c | cb065
Original: Let me undo the hint without refunding the coin.
Restated: Undo the hint.
Points:
e1: revert hint only
e2: keep coin spent

### claude-haiku-c | cb066
Original: Which players won three games straight today?
Restated: Show the players with at least 3 wins in a row today.
Points:
e1: three consecutive wins
e2: today only

### claude-haiku-c | cb067
Original: A bye shouldn't break the streak or add to it.
Restated: If this round is a bye, keep the streak as it was; otherwise use the new streak.
Points:
e1: ignore byes
e2: preserve streak across bye

### claude-haiku-c | cb068
Original: Replay the last ten seconds from the other player's view.
Restated: Replay the last ten seconds from the other player's view.
Points:
e1: preceding ten seconds
e2: opponent perspective

### claude-haiku-c | cb069
Original: Slow it down only while the doors are closing.
Restated: When the doors are closing, slow it down.
Points:
e1: restrict slowdown
e2: sync to door movement

### claude-haiku-c | cb070
Original: Split loot evenly among players present at the kill.
Restated: Share out the loot among the players who were present at the kill.
Points:
e1: present at kill
e2: equal shares

### claude-haiku-c | cb071
Original: Put leftover coins in the guild bank.
Restated: Put the leftover coins in the guild bank.
Points:
e1: indivisible remainder
e2: bank gets excess

### claude-haiku-c | cb072
Original: Compare each split to my best completed run.
Restated: Find my largest completed run and compare each split against it.
Points:
e1: best finished run
e2: split differences

### claude-haiku-c | cb073
Original: Keep the old record if the times tie.
Restated: If the new time equals the old time, keep the old record; otherwise use the new record.
Points:
e1: equal times
e2: retain old record

### claude-haiku-c | cb074
Original: Seat newcomers beside someone who knows the rules.
Restated: For each newcomer, find players who know the rules.
Points:
e1: adjacent experienced player
e2: knows rules undefined

### claude-haiku-c | cb075
Original: Rotate hosts every other round.
Restated: Rotate the host every second round.
Points:
e1: repeat rotation
e2: two round interval

### claude-haiku-c | cb076
Original: Play the alto part while I sing the melody.
Restated: Play the alto part and sing the melody at the same time.
Points:
e1: simultaneous parts
e2: I sing melody

### claude-haiku-c | cb077
Original: Loop the tricky bit until I tap stop.
Restated: Loop the tricky bit until I tap stop.
Points:
e1: tricky passage unspecified
e2: repeat until stop

### claude-haiku-c | cb078
Original: Queue five dance tracks under four minutes each.
Restated: Pick five dance tracks shorter than four minutes.
Points:
e1: five tracks
e2: each below four minutes

### claude-haiku-c | cb079
Original: Don't play the same artist back to back.
Restated: There are no steps.
Points:
e1: adjacent tracks
e2: different artists

### claude-haiku-c | cb080
Original: Save a copy before you clean up the vocals.
Restated: Save a copy of the vocals, then clean them up.
Points:
e1: preserve original
e2: copy before cleanup

### claude-haiku-c | cb081
Original: Can we bring back just the breath before the chorus?
Restated: Show the vocal track as it was at the breath before the chorus.
Points:
e1: selective restoration
e2: immediately before chorus

### claude-haiku-c | cb082
Original: Start the click two bars before I come in.
Restated: Start the click.
Points:
e1: two bars early
e2: relative to drummer entry

### claude-haiku-c | cb083
Original: Fade it out once the bass joins.
Restated: When the bass joins, fade it out.
Points:
e1: bass entry trigger
e2: gradual removal after entry

### claude-haiku-c | cb084
Original: Pay the opener before dividing ticket money.
Restated: Pay the opener, then share the ticket money among the band members.
Points:
e1: opener paid
e2: payment precedes split

### claude-haiku-c | cb085
Original: Use the door tally if the scanner went offline.
Restated: If the scanner is offline use the door tally; otherwise use the scanner count.
Points:
e1: scanner outage
e2: substitute door tally

### claude-haiku-c | cb086
Original: Remind me to practice after dinner on weekdays.
Restated: Every weekday, remind me to practice after dinner.
Points:
e1: after dinner trigger
e2: weekdays only

### claude-haiku-c | cb087
Original: Skip it if I've already played twenty minutes that day.
Restated: If the minutes played that day is at least 20, skip it; otherwise play it.
Points:
e1: twenty minutes same day
e2: suppress reminder

### claude-haiku-c | cb088
Original: Which recordings are probably from the same show?
Restated: Group the recordings by show, and mark that as a guess.
Points:
e1: probable match
e2: group by show

### claude-haiku-c | cb089
Original: Tell me whether that's from the tape label or the sound.
Restated: Tell me the source of the recording.
Points:
e1: distinguish evidence sources
e2: explain basis for guess

### claude-haiku-c | cb090
Original: Whose turn is it to take the bins out?
Restated: Look up the chore rota for bins and tell me who's next.
Points:
e1: responsible housemate
e2: current rotation

### claude-haiku-c | cb091
Original: If they're away, swap their turn with mine.
Restated: If they're away, swap their turn with mine; otherwise keep the turns.
Points:
e1: absence condition
e2: exchange both turns

### claude-haiku-c | cb092
Original: Water the raised beds at sunrise every third day.
Restated: Every third day, water the raised beds at sunrise.
Points:
e1: sunrise schedule
e2: every third day

### claude-haiku-c | cb093
Original: Skip a cycle if we got half an inch of rain overnight.
Restated: If overnight rain was at least half an inch, skip this cycle; otherwise water the beds.
Points:
e1: half inch threshold
e2: skip one watering

### claude-haiku-c | cb094
Original: Keep the original schedule afterward.
Restated: Keep the original schedule.
Points:
e1: preserve cadence
e2: original schedule

### claude-haiku-c | cb095
Original: Show me photos taken before the kids started school.
Restated: Show the photos from before the kids started school.
Points:
e1: before school start
e2: capture date

### claude-haiku-c | cb096
Original: Hide anything the kids asked me not to share.
Restated: Leave out photos the kids asked not to share.
Points:
e1: respect children's requests
e2: exclude restricted photos

### claude-haiku-c | cb097
Original: Scale this recipe from six servings to ten.
Restated: Scale each ingredient amount by 10/6.
Points:
e1: six to ten ratio
e2: ten servings

### claude-haiku-c | cb098
Original: Round eggs up, but leave the flour exact.
Restated: Round the egg counts to whole numbers.
Points:
e1: ceiling for eggs
e2: exempt flour

### claude-haiku-c | cb099
Original: How much did the heating bill jump since the rent went up?
Restated: Subtract the total of the bills before the rent rise from the total after it.
Points:
e1: heating cost difference
e2: anchor at rent change

### claude-haiku-c | cb100
Original: Compare the same months last year so winter doesn't skew it.
Restated: Take the bills from the last year and group them by month.
Points:
e1: matching prior year months
e2: control seasonal bias

### claude-haiku-c | cb101
Original: Let me know if the cat hasn't come in by dusk.
Restated: If the cat isn't in, text me that the cat hasn't come in.
Points:
e1: dusk check
e2: cat still outside

### claude-haiku-c | cb102
Original: Try my neighbour if I don't answer within ten minutes.
Restated: Ask me a question, then ask the neighbour the same question.
Points:
e1: neighbour backup
e2: ten minute wait

### claude-haiku-c | cb103
Original: Which shelves can I cut from the shortest board?
Restated: Find the shelves shorter than the smallest board.
Points:
e1: shortest board
e2: shelves that fit

### claude-haiku-c | cb104
Original: Allow three millimetres for every saw cut.
Restated: Multiply the number of cuts by 3.
Points:
e1: three millimetre loss
e2: per cut

### claude-haiku-c | cg001
Original: Can you rank our three busiest pickup slots using last Saturday’s till receipts?
Restated: Take Saturday's receipts, group by pickup slot, and show the top three slots by count.
Points:
e1: Top three pickup slots
e2: Evidence comes from Saturday’s receipts

### claude-haiku-c | cg002
Original: If two slots tie, put the earlier one first so I know when to bring Jo in.
Restated: There are no steps.
Points:
e1: Earlier slot wins a tie
e2: Ranking guides Jo’s start time

### claude-haiku-c | cg003
Original: Can Jo count the boxed orders while I check the till?
Restated: Have Jo count the boxed orders while I check the till, and wait for both.
Points:
e1: Jo counts boxed orders
e2: Counting overlaps my till check

### claude-haiku-c | cg004
Original: Can you make a source sheet that pairs each quotation with its archive and leaves doubtful dates marked as guesses?
Restated: Look up the archive for each quotation, and mark doubtful quotation dates as guesses.
Points:
e1: Name the archive for each quote
e2: Doubtful dates stay tentative

### claude-haiku-c | cg005
Original: Can pupils compare the quotes before they see my notes, so they form their own views?
Restated: Have the pupils compare the quotes first, then read my notes.
Points:
e1: Compare quotes before reading notes
e2: Protect independent interpretation

### claude-haiku-c | cg006
Original: Can you schedule a stock count after Thursday’s delivery and give the freezer section to Mo?
Restated: Do Thursday's delivery then a stock count, and give the freezer section to Mo.
Points:
e1: Thursday’s delivery triggers the count
e2: Mo counts freezer stock

### claude-haiku-c | cg007
Original: If Mo’s away, can the shift lead take over and initial the sheet before it’s filed?
Restated: If Mo is away, give Mo's work to the shift lead; otherwise Mo does it.
Points:
e1: Shift lead covers for Mo
e2: Filing requires the lead’s initials

### claude-haiku-c | cg008
Original: Can you put my therapist’s exercises on a card in the order she showed me?
Restated: Put the exercises in the order they were shown.
Points:
e1: Exercises come from my therapist
e2: Preserve the demonstrated sequence

### claude-haiku-c | cg009
Original: Can you leave room for her to clarify what “gentle” means at my Tuesday visit?
Restated: Ask the therapist what "gentle" means by the Tuesday visit.
Points:
e1: Gentle needs a concrete definition
e2: Clarification happens at Tuesday’s visit

### claude-haiku-c | cg010
Original: Can you pick the two shortest games we own that seat six without teams?
Restated: Show the two shortest games that seat at least six.
Points:
e1: Pick the two shortest games
e2: Each must seat six individual players

### claude-haiku-c | cg011
Original: If a seventh person comes, can we switch to team games and ask the newcomer to pick one?
Restated: If there are at least 7 players, ask the newcomer to pick a game; otherwise keep the current games.
Points:
e1: Seven players unlocks team games
e2: Offer the newcomer the choice

### claude-haiku-c | cg012
Original: Can you save the six-player list so I can bring it back after someone leaves?
Restated: Save the six-player list, and show it as it was before the person left.
Points:
e1: Keep the six-player list recoverable
e2: A departure prompts restoration

### claude-haiku-c | cg013
Original: Can you mark where the altos breathe while the tenors hold the last note?
Restated: Mark where the altos breathe while the tenors hold the last note.
Points:
e1: Breath marks belong to the altos
e2: Breaths fall during the tenor note

### claude-haiku-c | cg014
Original: Can you label those marks as my suggestion so nobody mistakes them for the composer’s?
Restated: Label the marks as my suggestion.
Points:
e1: Director supplied the marks
e2: Avoid attributing edits to the composer

### claude-haiku-c | cg015
Original: Can you make a move-out list that puts wall repairs before painting and gives us two evenings for both?
Restated: Do the wall repairs, then the painting.
Points:
e1: Repair walls before painting
e2: Two evenings total for both jobs

### claude-haiku-c | cg016
Original: Can we skip painting if the landlord accepts the patches and keep that approval with the photos?
Restated: If the landlord accepts the patches, skip painting; otherwise paint. Keep the landlord's approval with the photos.
Points:
e1: Accepted patches make painting optional
e2: Landlord supplies the approval to retain

### claude-haiku-c | cg017
Original: Can you draft a note offering regulars first pick of the damaged jackets before we list them online?
Restated: Message the regulars offering first pick of the damaged jackets by email, then list the damaged jackets online.
Points:
e1: Offer regulars first choice
e2: Contact regulars before listing online

### claude-haiku-c | cg018
Original: Can you give them until noon Friday and use the shelf price unless a jacket is torn?
Restated: Use the shelf price unless the jacket is torn, then use the sale price.
Points:
e1: Offer ends Friday at noon
e2: Shelf price is the default

### claude-haiku-c | cg019
Original: Can you check which readings I rounded to whole grams using the raw numbers in my lab book?
Restated: Show the readings whose logged value equals the raw value rounded to a whole number.
Points:
e1: Check whole-gram rounding
e2: Lab book supplies raw values

### claude-haiku-c | cg020
Original: Can you flag the changed readings and leave my original table recoverable?
Restated: Show the readings where the logged value differs from the raw value.
Points:
e1: Identify readings that changed
e2: Preserve original table

### claude-haiku-c | cg021
Original: Can you pair each new dog walker with a mentor for their first two shifts?
Restated: Give each new dog walker a mentor for their first two shifts.
Points:
e1: Pair each beginner with a mentor
e2: Mentoring covers two shifts

### claude-haiku-c | cg022
Original: If a mentor cancels, can the coordinator clear a replacement before the walk starts?
Restated: If the mentor cancels, have the coordinator arrange a replacement by the walk's start; otherwise keep the pairing.
Points:
e1: Cancellation calls for a replacement
e2: Coordinator must clear the replacement

### claude-haiku-c | cg023
Original: Can you write a reminder that asks patients to bring their referral and arrives two days before the visit?
Restated: Remind the patients to bring their referral two days before the visit.
Points:
e1: Ask patients to bring referrals
e2: Send two days before each visit

### claude-haiku-c | cg024
Original: If the text bounces, can we try once more and then put the patient on my call list?
Restated: If the text bounced, retry the reminder text once; otherwise done.
Points:
e1: Retry the text once
e2: Call list is the fallback

### claude-haiku-c | cg025
Original: Can you keep my call list separate from Ana’s so we don’t both ring the same patient?
Restated: Show my call list excluding anyone on Ana's call list.
Points:
e1: Ana and I own separate lists
e2: Prevent duplicate calls

### claude-haiku-c | cg026
Original: Can you make the bridge creak when the player steps on it and shake while the sound plays?
Restated: When the player is on the bridge, creak, and shake while the sound plays.
Points:
e1: Stepping on the bridge triggers creaking
e2: Shaking overlaps the sound

### claude-haiku-c | cg027
Original: Can it stay quiet on the return trip unless the player brings the cart?
Restated: If the player brings the cart play the sound; otherwise stay quiet.
Points:
e1: Return crossings are quiet by default
e2: Bringing the cart overrides silence

### claude-haiku-c | cg028
Original: Can you make a practice card that has Eli clap the rhythm before playing it and repeat each bar twice?
Restated: Have Eli clap the rhythm then play it, and repeat each bar up to twice.
Points:
e1: Clap before playing
e2: Repeat each bar twice

### claude-haiku-c | cg029
Original: Can you replace “slowly” with 60 beats per minute so his dad can set the metronome?
Restated: Put 60 beats per minute on the practice card and ask his dad to set the metronome to it.
Points:
e1: Slowly means 60 beats per minute
e2: Help his dad set the metronome

### claude-haiku-c | cg030
Original: Can you split the water bill by nights stayed and round each share to the nearest cent?
Restated: Share the water bill (in cents) by nights stayed.
Points:
e1: Share depends on nights stayed
e2: Round shares to nearest cent

### claude-haiku-c | cg031
Original: Can you show how much my share changed since May using the bill I emailed yesterday?
Restated: Show how my share from the bill emailed yesterday changed from my share in May.
Points:
e1: Compare my share with May
e2: Use yesterday’s emailed bill

### claude-haiku-c | cg032
Original: Can you draft a wedding quote that uses roses by default and lets the couple approve any substitution?
Restated: If there's a substitution, ask the couple to approve it; otherwise use roses.
Points:
e1: Roses are the default
e2: Couple approves substitutions

### claude-haiku-c | cg033
Original: Can you hold the price for ten days and call the peony cost an estimate?
Restated: Wait ten for the price, and mark the peony cost as a guess.
Points:
e1: Price hold lasts ten days
e2: Peony cost is uncertain

### claude-haiku-c | cg034
Original: Can you list the five most borrowed mysteries using this term’s checkout log?
Restated: Take the mystery entries in the log, group by title, and show the top five by count.
Points:
e1: Top five mysteries by borrowing
e2: Use this term’s checkout log

### claude-haiku-c | cg035
Original: Can you count renewals only when a different pupil takes the book, so one long loan can’t skew the display?
Restated: Count the renewals where the pupil isn't the previous pupil.
Points:
e1: Count another loan only for a different pupil
e2: Prevent one long loan skewing results

### claude-haiku-c | cg036
Original: Can you assign the north beds to the Tuesday crew and have them water after the mulch goes down?
Restated: Give the north beds to the Tuesday crew, and after the mulch goes down have them water the north beds.
Points:
e1: Tuesday crew owns the north beds
e2: Mulch before watering

### claude-haiku-c | cg037
Original: If it rains overnight, can they check the soil at noon before deciding whether to water?
Restated: If it rains overnight check the soil by noon; otherwise water.
Points:
e1: Overnight rain changes the plan
e2: Soil check happens at noon

### claude-haiku-c | cg038
Original: Can you help me log when the whistle starts and whether I’m wearing my glasses at the same time?
Restated: Log when the whistle starts and whether I'm wearing my glasses, both at once.
Points:
e1: Record whistle onset
e2: Record glasses worn during the whistle

### claude-haiku-c | cg039
Original: Can you mark the times I only half remember so the audiologist can tell which entries are rough?
Restated: Mark the times I only half remember as guesses.
Points:
e1: Some times are uncertain
e2: Help audiologist distinguish rough entries

### claude-haiku-c | cg040
Original: Can you order the hints from least revealing to most revealing and hide the last one until the solver asks?
Restated: Order the hints by reveal level and hide the last one until the solver asks.
Points:
e1: Rank hints by how much they reveal
e2: Solver request unlocks final hint

### claude-haiku-c | cg041
Original: Can you restore yesterday’s first hint and tell me which word you swapped out?
Restated: Show yesterday's first hint as it was yesterday and tell me which word was swapped out.
Points:
e1: Restore yesterday’s first hint
e2: Identify the replaced word

### claude-haiku-c | cg042
Original: Can you map the count-in before the bass entrance and show where my fill overlaps the first chord?
Restated: Is the count-in before the bass entrance?
Points:
e1: Count-in precedes bass entrance
e2: Drum fill overlaps first chord

### claude-haiku-c | cg043
Original: Can you take the tempo from our rehearsal tape and call it approximate until Lin checks it?
Restated: Mark the tempo from the rehearsal tape as a guess.
Points:
e1: Rehearsal tape supplies tempo
e2: Tempo remains approximate pending Lin’s check

### claude-haiku-c | cg044
Original: Can you make a chore wheel that rotates on Sundays and keeps the bins with me?
Restated: Every Sunday rotate the chore wheel, and keep bins with me.
Points:
e1: Rotate chores on Sundays
e2: Parent keeps bin duty

### claude-haiku-c | cg045
Original: Can you let the kids swap a turn if both agree and switch it back the following week?
Restated: If both kids agree, swap the turn; otherwise keep it.
Points:
e1: Both children must agree to a swap
e2: Restore assignments the following week

### claude-haiku-c | cg046
Original: Can you put their names beside the swapped jobs so their granddad knows whom to remind?
Restated: Show each swapped job with the kid's name.
Points:
e1: Name each swapped job’s owner
e2: Help granddad direct reminders

### claude-haiku-c | cg047
Original: Can you sort repairs by promised pickup time and flag anything due within two hours?
Restated: Show the repairs in order of promised pickup time, and those due within two hours.
Points:
e1: Sort by promised pickup time
e2: Flag two-hour deadline window

### claude-haiku-c | cg048
Original: When a part arrives, can you alert the mechanic handling that bike?
Restated: When a part arrives, message the mechanic on that bike.
Points:
e1: Part arrival triggers alert
e2: Alert the assigned mechanic

### claude-haiku-c | cg049
Original: Can you schedule costume fittings while the chorus rehearses and give each soloist ten minutes?
Restated: Do costume fittings and the chorus rehearsal at the same time, with a ten-minute fitting for each soloist.
Points:
e1: Fittings overlap chorus rehearsal
e2: Each soloist gets ten minutes

### claude-haiku-c | cg050
Original: Can you put Bea first if her bus is on time and use Max as the backup opener?
Restated: If Bea's bus is on time, Bea first and Max as backup; otherwise Max first and Bea as backup.
Points:
e1: Bea opens if her bus is on time
e2: Max is the backup opener

### claude-haiku-c | cg051
Original: Can you draft a thank-you for first-time donors that mentions the ramp their gifts will fund?
Restated: Message the first-time donors a thank-you mentioning the ramp their gifts will fund.
Points:
e1: Thank first-time donors
e2: Gifts will fund a ramp

### claude-haiku-c | cg052
Original: Can you hold it until finance confirms the gifts and send it under the director’s name?
Restated: Hold the donor thank-you until finance confirms.
Points:
e1: Finance confirmation gates sending
e2: Director is the named sender

### claude-haiku-c | cg053
Original: Can you make a diary that records naps in minutes and lets me mark a duration as a guess?
Restated: Mark the nap duration as a guess.
Points:
e1: Measure naps in minutes
e2: Allow uncertain durations

### claude-haiku-c | cg054
Original: Can you add a box for what woke me and leave it blank if I slept through?
Restated: If I slept through, leave it blank; otherwise record what woke me.
Points:
e1: Record the event that woke me
e2: Leave blank after uninterrupted sleep

### claude-haiku-c | cg055
Original: Can you pair players by rating for round one and keep siblings apart unless there’s no other pairing?
Restated: Group the players by rating.
Points:
e1: Rating-based pairing applies in round one
e2: Pair siblings only if unavoidable

### claude-haiku-c | cg056
Original: Can you save the draw before late entries so we can undo a reshuffle?
Restated: Save the draw, then add the late entries, and show the draw as it was before the late entries.
Points:
e1: Save a recoverable draw
e2: Save before adding late entries

### claude-haiku-c | cg057
Original: Can you cut the theme to twelve seconds and let the host start speaking over the final chord?
Restated: Cut the theme to twelve seconds.
Points:
e1: Theme lasts twelve seconds
e2: Host speech overlaps final chord

### claude-haiku-c | cg058
Original: Can you keep the long mix as a fallback for episodes without a spoken intro?
Restated: If the episode has a spoken intro use the short mix; otherwise the long mix.
Points:
e1: Long mix is the fallback
e2: Use it for episodes without spoken intros

### claude-haiku-c | cg059
Original: Can you scale this soup to six bowls using the quantities on Gran’s handwritten card?
Restated: Scale each ingredient by 6 divided by the card's serving count.
Points:
e1: Yield is six bowls
e2: Quantities come from Gran’s card

### claude-haiku-c | cg060
Original: Can you round the onions to whole ones and flag “a knob of butter” for me to ask Gran about?
Restated: Round the onion count to a whole number, and ask Gran about "a knob of butter".
Points:
e1: Use whole onions
e2: A knob needs clarification

### claude-haiku-c | cg061
Original: Can you put dented cartons on Mei’s inspection list when the delivery scan finishes?
Restated: When the delivery scan finishes, hand Mei the dented cartons.
Points:
e1: Mei inspects dented cartons
e2: Completed scan triggers listing

### claude-haiku-c | cg062
Original: Can you leave them off the sales floor until she signs and show which cartons she released today?
Restated: Keep the cartons off the sales floor until Mei signs, and show the cartons released today.
Points:
e1: Mei’s signature gates sale
e2: Identify cartons released today

### claude-haiku-c | cg063
Original: Can you show me the fraction step before converting to a decimal and round only the final answer?
Restated: Show me the fraction step then convert to a decimal, rounded to 2 places.
Points:
e1: Show fraction before decimal
e2: Round only at the end

### claude-haiku-c | cg064
Original: Can I try another one twice before you show the working?
Restated: Let me have two tries at another one, then show the working.
Points:
e1: Allow two attempts
e2: Hold working until attempts are used

### claude-haiku-c | cg065
Original: Can you mark the three fullest bags on the map using the crew’s weigh-in slips?
Restated: Take the three heaviest bags.
Points:
e1: Mark the top three bags by weight
e2: Weights come from crew slips

### claude-haiku-c | cg066
Original: Can you round weights to whole kilos for the poster but keep the raw list for next year?
Restated: Round each weight to a whole number.
Points:
e1: Poster uses whole kilograms
e2: Retain unrounded source list

### claude-haiku-c | cg067
Original: Can you draft a note asking my brother to cover lunch while I take Mum to her appointment?
Restated: Ask my brother to cover lunch while I take Mum to her appointment.
Points:
e1: Ask brother to cover lunch
e2: Lunch cover overlaps appointment trip

### claude-haiku-c | cg068
Original: If he’s busy, can you draft a separate request for Jo without sharing Mum’s appointment details?
Restated: If my brother is busy ask Jo to cover lunch; otherwise keep it as is.
Points:
e1: Jo is the backup contact
e2: Omit appointment details from Jo’s request

### claude-haiku-c | cg069
Original: Can you help me write a spell that fades at sunrise unless the caster dismisses it sooner?
Restated: There are no steps.
Points:
e1: Sunrise triggers fading
e2: Early dismissal overrides sunrise

### claude-haiku-c | cg070
Original: Can you replace “nearby” with six squares so the referee can judge it on the map?
Restated: Set the range on the rule to six squares.
Points:
e1: Nearby means six squares
e2: Enable map-based rulings

### claude-haiku-c | cg071
Original: Can you list the keys that still buzz after tuning and mark the ones I only heard once as uncertain?
Restated: Find the keys that buzz after tuning, and mark those heard only once as guesses.
Points:
e1: Assess buzz after tuning
e2: Single hearing gets an uncertainty mark

### claude-haiku-c | cg072
Original: Can you have Sam test those keys again while I listen from the back row?
Restated: Have Sam test those keys again while I listen from the back row.
Points:
e1: Retest the flagged keys
e2: Back-row listening overlaps Sam’s test

### claude-haiku-c | cg073
Original: Can you make a paint list from the labels in the shed and put the hallway first?
Restated: Order the labels, leaving out the hallway ones.
Points:
e1: Shed labels supply paint details
e2: Hallway gets first priority

### claude-haiku-c | cg074
Original: Can you mark “warm white” as unclear where the label has no code, so I remember to bring a chip?
Restated: If a label has no code, mark it as missing, warm white.
Points:
e1: Warm white without a code is ambiguous
e2: Reminder to bring a paint chip

### claude-haiku-c | cg075
Original: Can you make an opening checklist that has the first barista weigh the beans before filling the hopper?
Restated: Have the first barista weigh the beans, then fill the hopper.
Points:
e1: First barista weighs beans
e2: Weigh before filling hopper

### claude-haiku-c | cg076
Original: Can you use grams throughout and leave space for a second weighing if the scale flickers?
Restated: If the scale flickers do a second weighing; otherwise no second weighing.
Points:
e1: Record weights in grams
e2: Allow reweighing after scale flicker

### claude-haiku-c | cg077
Original: Can you cut the match report to 200 words and mark which quotes came from the captain?
Restated: Show the quotes where the speaker is the captain.
Points:
e1: Length measured in words with target 200
e2: Identify captain’s quotes

### claude-haiku-c | cg078
Original: Can you show the cuts to the reporter before we ask the coach to clear her quote?
Restated: Show the reporter the cuts, then ask the coach to clear her quote.
Points:
e1: Reporter sees cuts before coach review
e2: Coach clears her own quote

### claude-haiku-c | cg079
Original: Can you build a ten-minute reading warm-up that lets the learner choose the passage?
Restated: Have the learner choose the passage.
Points:
e1: Warm-up lasts ten minutes
e2: Learner chooses the passage

### claude-haiku-c | cg080
Original: If she stalls on a word, can the prompt offer one retry before I read it aloud?
Restated: If she stalls on a word ask her the word once; otherwise read on.
Points:
e1: Stalling triggers the prompt
e2: Offer one retry

### claude-haiku-c | cg081
Original: Can you draft a message asking Lee whether he wants company during tomorrow’s infusion?
Restated: Message Lee asking whether he wants company during tomorrow's infusion.
Points:
e1: Ask Lee whether company is welcome
e2: Visit would overlap infusion

### claude-haiku-c | cg082
Original: Can you say I’ll stay twenty minutes unless he asks me to leave sooner?
Restated: If he asks me to leave, leave; otherwise stay twenty minutes.
Points:
e1: Planned visit lasts twenty minutes
e2: Lee can end it early

### claude-haiku-c | cg083
Original: Can you rank players by their best two runs and label scores we only have by word of mouth?
Restated: Rank players by their best two runs, marking scores we only have by word of mouth as guesses.
Points:
e1: Rank using each player’s best two runs
e2: Label verbally reported scores

### claude-haiku-c | cg084
Original: Can you give players until Friday to dispute a score and let the referee approve corrections?
Restated: Have the referee approve corrections.
Points:
e1: Disputes due by Friday
e2: Referee approves corrections

### claude-haiku-c | cg085
Original: Can you mark my entrance after the flute solo and circle the bar where our melodies overlap?
Restated: Do my entrance after the flute solo and circle the overlapping bar.
Points:
e1: Cello enters after flute solo
e2: Circle simultaneous melodies

### claude-haiku-c | cg086
Original: Can you pencil in the conductor’s new fingering so I can erase it after rehearsal?
Restated: Do the conductor's new fingering.
Points:
e1: Conductor supplied the fingering
e2: Fingering mark must be removable

### claude-haiku-c | cg087
Original: Can you write out my biscuit recipe with oven temperatures in Celsius and cooling before icing?
Restated: Cool the biscuits, then ice them.
Points:
e1: Use Celsius for oven temperatures
e2: Cool before icing

### claude-haiku-c | cg088
Original: Can you leave “until golden” in my words and ask my granddaughter what colour she sees on her first batch?
Restated: Keep "until golden" as written and ask my granddaughter what colour she sees on her first batch.
Points:
e1: Golden remains a subjective cue
e2: Ask granddaughter to describe batch colour

### claude-haiku-c | cg089
Original: Can you draft an invoice that bills the first sketch at a flat rate and charges by the hour for revisions?
Restated: If the item is the first sketch charge a flat rate; otherwise hours times rate.
Points:
e1: Rate depends on sketch versus revision
e2: Revision billing unit is one hour

### claude-haiku-c | cg090
Original: Can you date it when the client accepts the cover and make payment due thirty days later?
Restated: When the client accepts the cover, set a date 30 days from today.
Points:
e1: Cover acceptance sets invoice date
e2: Payment due thirty days after acceptance

### claude-haiku-c | cg091
Original: Can you sort pupils by coach and assign one adult to count each group before departure?
Restated: Group the pupils by coach and have an adult count each group.
Points:
e1: One adult counts each coach group
e2: Count before departure

### claude-haiku-c | cg092
Original: If the count is short, can you have the same adult count again before calling the office?
Restated: If the count is short, have the same adult count again once; otherwise keep the count.
Points:
e1: Repeat a short count
e2: Original adult handles recount

### claude-haiku-c | cg093
Original: Can you compare ticket income with last winter using the door sheets for both shows?
Restated: Subtract last winter's door sheet total from this winter's.
Points:
e1: Compare income across shows
e2: Use both shows’ door sheets

### claude-haiku-c | cg094
Original: Can you give the increase to the nearest pound and mark it provisional until the refunds clear?
Restated: Round the increase to a whole number.
Points:
e1: Round increase to nearest pound
e2: Increase is provisional pending refunds

### claude-haiku-c | cg095
Original: Can you draft a call script asking the venue how wide its “accessible entrance” is in centimetres?
Restated: Ask the venue how wide its accessible entrance is, in centimetres.
Points:
e1: Clarify accessible entrance by actual width
e2: Request width in centimetres

### claude-haiku-c | cg096
Original: If the front desk guesses, can the script ask the building manager to measure it?
Restated: If the front desk's answer is a guess, ask the building manager to measure the entrance; otherwise keep the answer.
Points:
e1: Front desk answer may be a guess
e2: Building manager takes measurement

### claude-haiku-c | cg097
Original: Can you set up a teaching table where a volunteer explains one round before newcomers play?
Restated: Have a volunteer explain one round, then have the newcomers play.
Points:
e1: Volunteer explains the round
e2: Demonstration precedes newcomer play

### claude-haiku-c | cg098
Original: Can you keep a seat open for late arrivals until eight and then offer it to the waiting list?
Restated: Ask the waiting list about the open seat.
Points:
e1: Reserve seat until eight
e2: Offer freed seat to waiting list

### claude-haiku-c | cg099
Original: Can you pick the three shortest clean edits from the label’s track sheet?
Restated: Take the clean edits and show the three shortest.
Points:
e1: Pick three shortest clean edits
e2: Use label’s track sheet

### claude-haiku-c | cg100
Original: If two edits run the same length, can the presenter choose and log why for tomorrow’s producer?
Restated: If the two edits are the same length, have the presenter choose one and log why; otherwise keep the order.
Points:
e1: Presenter breaks duration ties
e2: Explain choice to tomorrow’s producer

### claude-haiku-c | cg101
Original: Can you make a laundry rota that starts after the cheap rate kicks in and alternates who goes first each week?
Restated: Every week, hand someone the laundry turn.
Points:
e1: Cheap rate triggers laundry start
e2: First slot rotates between flatmates

### claude-haiku-c | cg102
Original: If a wash fails, can that person retry once before the next person’s slot begins?
Restated: If the wash failed try it once more; otherwise next slot.
Points:
e1: Allow one retry for a failed wash
e2: Retry precedes next person’s slot

### claude-haiku-c | cg103
Original: Can you list my five best-selling jams by jars sold using the tally cards from Sunday?
Restated: Take Sunday's tally cards, group by jam, and show the top five by total.
Points:
e1: Top five jams by jar count
e2: Use Sunday’s tally cards

### claude-haiku-c | cg104
Original: Can you flag flavours that moved up since last week and mark any rank based on a smudged tally as uncertain?
Restated: Show flavours whose rank dropped from last week, and mark the rank from the smudged tally as a reading.
Points:
e1: Flag upward moves since last week
e2: Smudged tallies make ranks uncertain

### control-haiku | cb001
Original: Which three loaves sold out earliest on Saturdays?
Restated: Rank the loaves by sell-out time on Saturdays and keep the three earliest.
Points:
e1: three earliest sellouts
e2: Saturdays only

### control-haiku | cb002
Original: Only count days we baked at least twenty of that loaf.
Restated: Keep only days where that loaf was baked at least 20 times, then rank.
Points:
e1: minimum twenty baked
e2: match loaf and day

### control-haiku | cb003
Original: Can I see how that list changed since we raised prices?
Restated: Compare the sold-out list before and after the price-change date and show what changed.
Points:
e1: compare rankings
e2: split at price increase

### control-haiku | cb004
Original: When a repair is picked up, text the rider a receipt.
Restated: On repair pickup, send the rider a receipt by text.
Points:
e1: pickup triggers text
e2: rider receives receipt

### control-haiku | cb005
Original: If it's a gift, send it to whoever paid instead.
Restated: If the order is a gift, send it to the payer instead of the recipient.
Points:
e1: gift exception
e2: substitute payer for rider

### control-haiku | cb006
Original: Show me net take by stall after card fees.
Restated: Sum sales per stall, subtract card fees, and show the net take per stall.
Points:
e1: subtract fees first
e2: separate stall totals

### control-haiku | cb007
Original: Round once at closing, to the nearest nickel.
Restated: Keep amounts unrounded, and round the closing total once to the nearest 0.05.
Points:
e1: nearest five cents
e2: round only final total

### control-haiku | cb008
Original: Can we print envelopes while the invitations dry?
Restated: Let envelope printing start now, in parallel with the invitations drying.
Points:
e1: overlap printing with drying
e2: shop prints envelopes

### control-haiku | cb009
Original: Hold the whole order until Jo signs off on a sample.
Restated: Hold the whole order and release it only after Jo approves the sample.
Points:
e1: sample approval gates order
e2: Jo approves

### control-haiku | cb010
Original: If she says no, restore yesterday's design.
Restated: If Jo says no, restore yesterday's design.
Points:
e1: rejection triggers change
e2: recover yesterday's design

### control-haiku | cb011
Original: List leases ending in the next six weeks.
Restated: Filter the leases ending within the next 42 days and list them.
Points:
e1: six weeks ahead
e2: use lease end date

### control-haiku | cb012
Original: Put empty units in a separate list so I can book cleaners.
Restated: List the empty units separately with unit IDs for cleaner booking.
Points:
e1: isolate vacancies
e2: plan cleaning

### control-haiku | cb013
Original: Flag orders that might miss the funeral.
Restated: Compare each order's due date with the funeral date and flag orders at risk of missing it.
Points:
e1: possible lateness
e2: funeral is deadline

### control-haiku | cb014
Original: Use the chapel's time if it disagrees with our ticket.
Restated: If the chapel time conflicts with our ticket, use the chapel time.
Points:
e1: chapel supplies time
e2: chapel wins conflict

### control-haiku | cb015
Original: Order enough oat milk to last through Friday.
Restated: Work out the oat milk needed from today through Friday and order that amount.
Points:
e1: include Friday
e2: enough depends on demand

### control-haiku | cb016
Original: Use last Friday's sales if the forecast is blank.
Restated: Use the forecast, and if it's blank use last Friday's sales.
Points:
e1: replace missing forecast
e2: prior Friday sales

### control-haiku | cb017
Original: Which alterations have we redone more than once?
Restated: List the alterations with more than one redo.
Points:
e1: multiple reworks
e2: exclude single rework

### control-haiku | cb018
Original: Show who did the original fitting, too.
Restated: Include the original fitter's name on each alteration record.
Points:
e1: identify fitter
e2: first fitting only

### control-haiku | cb019
Original: Pair kids who chose different experiments.
Restated: Pair kids so each pair chose different experiments.
Points:
e1: different choices
e2: groups of two

### control-haiku | cb020
Original: Keep siblings apart even if one kid has to work alone.
Restated: Keep siblings in different pairs; if there's no other option, the child works alone.
Points:
e1: exclude sibling pairs
e2: allow solo work

### control-haiku | cb021
Original: Remind families three school days before books are due.
Restated: Find families whose book is due in three school days and send each a reminder.
Points:
e1: contact families
e2: three instructional days before due

### control-haiku | cb022
Original: Skip anyone who's already renewed.
Restated: Exclude families who've already renewed and remind the rest.
Points:
e1: exclude renewals
e2: check before sending

### control-haiku | cb023
Original: Rank teams by wins, breaking ties on speaker points.
Restated: Sort teams by wins, highest first, breaking ties by speaker points.
Points:
e1: wins first
e2: speaker points break ties

### control-haiku | cb024
Original: Drop the lowest speaker score on each side first.
Restated: On each side drop the lowest speaker score first, then total.
Points:
e1: minimum per side
e2: drop before ranking

### control-haiku | cb025
Original: How many full 30 cm strips can each class cut from its roll?
Restated: For each class, count the full 30 cm strips from the roll length in cm.
Points:
e1: thirty centimetres per strip
e2: round down per roll

### control-haiku | cb026
Original: Leave a metre untouched for the display.
Restated: Exclude one metre from cutting and keep it for the display.
Points:
e1: reserve before dividing
e2: display material

### control-haiku | cb027
Original: Show students missing both forms as of noon.
Restated: List students missing both forms as of 12:00 today.
Points:
e1: neither form filed
e2: noon cutoff

### control-haiku | cb028
Original: Which cleared up since I last checked?
Restated: Compare the current status to the last-check snapshot and list the items now cleared.
Points:
e1: newly resolved cases
e2: previous personal check

### control-haiku | cb029
Original: Tell drivers when a stop moves more than a block.
Restated: Compare each stop address with the previous one and notify the driver if it moved more than one block.
Points:
e1: stop relocation trigger
e2: block distance unclear

### control-haiku | cb030
Original: Wait until dispatch confirms the new address.
Restated: Hold the address change and send it to the driver only after dispatch confirms.
Points:
e1: require confirmation
e2: dispatch confirms

### control-haiku | cb031
Original: Quiz me again on the fractions I missed.
Restated: Collect the fractions I answered wrong and quiz me on them again.
Points:
e1: repeat practice
e2: missed fractions only

### control-haiku | cb032
Original: Stop after I get four right in a row.
Restated: Track consecutive correct answers and end the quiz when the streak reaches four.
Points:
e1: stop at streak
e2: four correct

### control-haiku | cb033
Original: Pack the soonest expiring boxes first.
Restated: Sort the boxes by expiry date, earliest first, and pack the soonest first.
Points:
e1: earliest expiry first
e2: packing order

### control-haiku | cb034
Original: Set aside anything dated today for walk-ins.
Restated: Find items dated today and set them aside for walk-ins.
Points:
e1: today's date only
e2: reserve for walk-ins

### control-haiku | cb035
Original: Which numbers in this draft came from interviews?
Restated: List the numbers in the draft whose source is an interview.
Points:
e1: interview source
e2: numbers in draft only

### control-haiku | cb036
Original: Mark rough estimates so readers don't take them as counts.
Restated: Label each rough estimate as approximate in the text.
Points:
e1: approximate values
e2: prevent confusion with counts

### control-haiku | cb037
Original: Fill tonight's empty shifts with trained volunteers.
Restated: Match tonight's empty shifts to trained volunteers and fill them.
Points:
e1: tonight only
e2: training required

### control-haiku | cb038
Original: Ask backups one at a time until somebody agrees.
Restated: Contact backups one at a time in order and stop at the first acceptance.
Points:
e1: no overlapping requests
e2: stop at acceptance

### control-haiku | cb039
Original: Don't ask the same person twice.
Restated: Track who was already asked and skip them.
Points:
e1: no repeat request
e2: uniqueness per person

### control-haiku | cb040
Original: Count visitors who came back within a month.
Restated: Count the visitors with a repeat visit within 30 days.
Points:
e1: repeat visitors
e2: within one month

### control-haiku | cb041
Original: If the pass was shared, call that a maybe.
Restated: If the pass was shared, label the result as maybe.
Points:
e1: shared pass case
e2: uncertain return

### control-haiku | cb042
Original: Thank each household once even if they gave twice.
Restated: Dedupe households by ID and thank each household once.
Points:
e1: thank donors
e2: once per household

### control-haiku | cb043
Original: Let the family choose whether their name goes on the wall.
Restated: Ask the family whether their name goes on the wall, and include it only if yes.
Points:
e1: family decides
e2: consent before listing

### control-haiku | cb044
Original: Match foster homes to dogs under their weight limit.
Restated: Match foster homes to dogs whose weight is under the home's limit.
Points:
e1: below home limit
e2: compare dog weights

### control-haiku | cb045
Original: Use pounds on the cards and kilos in the file.
Restated: Show pounds on cards, store kilos in the file, and convert pounds from kilos by multiplying by 2.20462.
Points:
e1: cards in pounds
e2: file in kilograms

### control-haiku | cb046
Original: Map the washed-out sections from Saturday's crew notes.
Restated: Filter Saturday's crew notes for washed-out sections and map them.
Points:
e1: crew notes source
e2: Saturday notes

### control-haiku | cb047
Original: Show the old route beside the detour.
Restated: Show the old route and the detour side by side.
Points:
e1: retain original route
e2: simultaneous comparison

### control-haiku | cb048
Original: Offer cancellations to the longest waiting patient first.
Restated: Sort the cancellation list by wait time, longest first, and offer to the longest waiting first.
Points:
e1: longest wait first
e2: offer open slot

### control-haiku | cb049
Original: Give them fifteen minutes before asking the next person.
Restated: Wait 15 minutes after each offer before contacting the next person.
Points:
e1: fifteen minute window
e2: wait before next offer

### control-haiku | cb050
Original: Help me track when Dad actually ate breakfast.
Restated: Log the time Dad actually eats breakfast, per day.
Points:
e1: Dad ate
e2: actual meal time

### control-haiku | cb051
Original: Leave it blank if nobody saw him eat.
Restated: Leave the breakfast time blank if nobody saw him eat.
Points:
e1: no witness
e2: default missing

### control-haiku | cb052
Original: Show how far I walked each day in miles.
Restated: Sum each day's distance, convert to miles, and show per day.
Points:
e1: miles
e2: daily distances

### control-haiku | cb053
Original: Mark days where my phone and watch disagree.
Restated: Compare phone and watch daily totals and flag days where they disagree.
Points:
e1: phone and watch sources
e2: flag differing readings

### control-haiku | cb054
Original: Group overnight records by the date people fell asleep.
Restated: Group overnight records by the date the sleep started.
Points:
e1: sleep onset date
e2: group by that date

### control-haiku | cb055
Original: What if we only know roughly when that was?
Restated: Record the time with an approximate flag and keep the rough value.
Points:
e1: imprecise onset
e2: roughly has no tolerance

### control-haiku | cb056
Original: Send tomorrow's prep notes in each patient's preferred language.
Restated: Send prep notes in each patient's preferred language, with a default if unset.
Points:
e1: tomorrow's visits
e2: language by recipient

### control-haiku | cb057
Original: If we don't know it, ask before sending.
Restated: If the language is unknown, ask before sending.
Points:
e1: ask when missing
e2: ask first

### control-haiku | cb058
Original: Who was covering both desks when the alarm rang?
Restated: List the staff assigned to both desks at alarm time.
Points:
e1: simultaneous coverage
e2: anchor at alarm

### control-haiku | cb059
Original: Show the rota as it looked then, before corrections.
Restated: Show the rota from the pre-correction snapshot at alarm time.
Points:
e1: historical version
e2: alarm time snapshot

### control-haiku | cb060
Original: Compare my fastest mile before and after the break.
Restated: Compare my fastest mile before the break with my fastest after the break.
Points:
e1: fastest mile each side
e2: compare across break

### control-haiku | cb061
Original: Ignore downhill runs so it's fair.
Restated: Exclude downhill runs before working out the fastest mile.
Points:
e1: exclude downhill
e2: fair comparison

### control-haiku | cb062
Original: Ping both healers as soon as the shield drops.
Restated: Ping both healers as soon as the shield drops.
Points:
e1: shield loss trigger
e2: notify both healers

### control-haiku | cb063
Original: If one is stunned, ping the reserve instead of that healer.
Restated: If one healer is stunned, ping the reserve instead.
Points:
e1: stunned exception
e2: replace only affected healer

### control-haiku | cb064
Original: Save the board before each hint.
Restated: Save the board state before each hint.
Points:
e1: board snapshot
e2: before hint

### control-haiku | cb065
Original: Let me undo the hint without refunding the coin.
Restated: Undo the hint by restoring the saved board, without refunding the coin.
Points:
e1: revert hint only
e2: keep coin spent

### control-haiku | cb066
Original: Which players won three games straight today?
Restated: List players with three straight wins today.
Points:
e1: three consecutive wins
e2: today only

### control-haiku | cb067
Original: A bye shouldn't break the streak or add to it.
Restated: Skip byes when counting streaks; they neither add nor break.
Points:
e1: ignore byes
e2: preserve streak across bye

### control-haiku | cb068
Original: Replay the last ten seconds from the other player's view.
Restated: Replay the last 10 seconds from the other player's view.
Points:
e1: preceding ten seconds
e2: opponent perspective

### control-haiku | cb069
Original: Slow it down only while the doors are closing.
Restated: Slow playback only while the doors are closing.
Points:
e1: restrict slowdown
e2: sync to door movement

### control-haiku | cb070
Original: Split loot evenly among players present at the kill.
Restated: List players present at the kill and split the loot equally among them.
Points:
e1: present at kill
e2: equal shares

### control-haiku | cb071
Original: Put leftover coins in the guild bank.
Restated: Move the leftover coins to the guild bank.
Points:
e1: indivisible remainder
e2: bank gets excess

### control-haiku | cb072
Original: Compare each split to my best completed run.
Restated: Compare each split to my best completed run.
Points:
e1: best finished run
e2: split differences

### control-haiku | cb073
Original: Keep the old record if the times tie.
Restated: On a tie, keep the old record.
Points:
e1: equal times
e2: retain old record

### control-haiku | cb074
Original: Seat newcomers beside someone who knows the rules.
Restated: Seat each newcomer beside someone who knows the rules.
Points:
e1: adjacent experienced player
e2: knows rules undefined

### control-haiku | cb075
Original: Rotate hosts every other round.
Restated: Rotate the host every second round.
Points:
e1: repeat rotation
e2: two round interval

### control-haiku | cb076
Original: Play the alto part while I sing the melody.
Restated: Play the alto part while I sing the melody.
Points:
e1: simultaneous parts
e2: I sing melody

### control-haiku | cb077
Original: Loop the tricky bit until I tap stop.
Restated: Loop the section until stop is tapped.
Points:
e1: tricky passage unspecified
e2: repeat until stop

### control-haiku | cb078
Original: Queue five dance tracks under four minutes each.
Restated: Queue five dance tracks, each under four minutes.
Points:
e1: five tracks
e2: each below four minutes

### control-haiku | cb079
Original: Don't play the same artist back to back.
Restated: Order tracks so no artist plays back to back.
Points:
e1: adjacent tracks
e2: different artists

### control-haiku | cb080
Original: Save a copy before you clean up the vocals.
Restated: Save a copy of the vocals before cleanup.
Points:
e1: preserve original
e2: copy before cleanup

### control-haiku | cb081
Original: Can we bring back just the breath before the chorus?
Restated: Restore only the breath segment before the chorus.
Points:
e1: selective restoration
e2: immediately before chorus

### control-haiku | cb082
Original: Start the click two bars before I come in.
Restated: Start the click two bars before my entry.
Points:
e1: two bars early
e2: relative to drummer entry

### control-haiku | cb083
Original: Fade it out once the bass joins.
Restated: Fade out when the bass joins.
Points:
e1: bass entry trigger
e2: gradual removal after entry

### control-haiku | cb084
Original: Pay the opener before dividing ticket money.
Restated: Pay the opener first, then divide the remaining ticket money.
Points:
e1: opener paid
e2: payment precedes split

### control-haiku | cb085
Original: Use the door tally if the scanner went offline.
Restated: If the scanner is offline, use the door tally.
Points:
e1: scanner outage
e2: substitute door tally

### control-haiku | cb086
Original: Remind me to practice after dinner on weekdays.
Restated: Schedule a weekday reminder after dinner to practise.
Points:
e1: after dinner trigger
e2: weekdays only

### control-haiku | cb087
Original: Skip it if I've already played twenty minutes that day.
Restated: Skip if twenty minutes have already been played that day.
Points:
e1: twenty minutes same day
e2: suppress reminder

### control-haiku | cb088
Original: Which recordings are probably from the same show?
Restated: Group recordings likely from the same show by date and metadata and list them.
Points:
e1: probable match
e2: group by show

### control-haiku | cb089
Original: Tell me whether that's from the tape label or the sound.
Restated: State whether the date comes from the tape label or the audio.
Points:
e1: distinguish evidence sources
e2: explain basis for guess

### control-haiku | cb090
Original: Whose turn is it to take the bins out?
Restated: Read the rota and tell me whose turn it is for bins.
Points:
e1: responsible housemate
e2: current rotation

### control-haiku | cb091
Original: If they're away, swap their turn with mine.
Restated: If they're away, swap their turn with mine.
Points:
e1: absence condition
e2: exchange both turns

### control-haiku | cb092
Original: Water the raised beds at sunrise every third day.
Restated: Water the raised beds at sunrise every third day.
Points:
e1: sunrise schedule
e2: every third day

### control-haiku | cb093
Original: Skip a cycle if we got half an inch of rain overnight.
Restated: Skip the cycle if half an inch or more of rain fell overnight.
Points:
e1: half inch threshold
e2: skip one watering

### control-haiku | cb094
Original: Keep the original schedule afterward.
Restated: Revert to the original schedule after the exception.
Points:
e1: preserve cadence
e2: original schedule

### control-haiku | cb095
Original: Show me photos taken before the kids started school.
Restated: Filter photos taken before the school start date.
Points:
e1: before school start
e2: capture date

### control-haiku | cb096
Original: Hide anything the kids asked me not to share.
Restated: Hide items the kids asked not to share.
Points:
e1: respect children's requests
e2: exclude restricted photos

### control-haiku | cb097
Original: Scale this recipe from six servings to ten.
Restated: Multiply the ingredients by 10/6 to scale six servings to ten.
Points:
e1: six to ten ratio
e2: ten servings

### control-haiku | cb098
Original: Round eggs up, but leave the flour exact.
Restated: Round eggs up to whole numbers and keep flour exact.
Points:
e1: ceiling for eggs
e2: exempt flour

### control-haiku | cb099
Original: How much did the heating bill jump since the rent went up?
Restated: Compare the heating bill before and after the rent increase and show the difference.
Points:
e1: heating cost difference
e2: anchor at rent change

### control-haiku | cb100
Original: Compare the same months last year so winter doesn't skew it.
Restated: Compare the same months of last year, using the year-over-year change.
Points:
e1: matching prior year months
e2: control seasonal bias

### control-haiku | cb101
Original: Let me know if the cat hasn't come in by dusk.
Restated: Check whether the cat is in by dusk and notify me if not.
Points:
e1: dusk check
e2: cat still outside

### control-haiku | cb102
Original: Try my neighbour if I don't answer within ten minutes.
Restated: If there's no answer within ten minutes, contact the neighbour.
Points:
e1: neighbour backup
e2: ten minute wait

### control-haiku | cb103
Original: Which shelves can I cut from the shortest board?
Restated: List the shelves and cut from the shortest board first.
Points:
e1: shortest board
e2: shelves that fit

### control-haiku | cb104
Original: Allow three millimetres for every saw cut.
Restated: Add three millimetres to each length for every saw cut.
Points:
e1: three millimetre loss
e2: per cut

### control-haiku | cg001
Original: Can you rank our three busiest pickup slots using last Saturday’s till receipts?
Restated: Rank the three busiest pickup slots by last Saturday's till receipts.
Points:
e1: Top three pickup slots
e2: Evidence comes from Saturday’s receipts

### control-haiku | cg002
Original: If two slots tie, put the earlier one first so I know when to bring Jo in.
Restated: Sort tied slots with the earlier one first.
Points:
e1: Earlier slot wins a tie
e2: Ranking guides Jo’s start time

### control-haiku | cg003
Original: Can Jo count the boxed orders while I check the till?
Restated: Have Jo count the boxed orders while I check the till separately.
Points:
e1: Jo counts boxed orders
e2: Counting overlaps my till check

### control-haiku | cg004
Original: Can you make a source sheet that pairs each quotation with its archive and leaves doubtful dates marked as guesses?
Restated: Build a source sheet pairing each quotation with its archive, and mark doubtful dates as guesses.
Points:
e1: Name the archive for each quote
e2: Doubtful dates stay tentative

### control-haiku | cg005
Original: Can pupils compare the quotes before they see my notes, so they form their own views?
Restated: Hide my notes until the pupils record their own views on the quotes.
Points:
e1: Compare quotes before reading notes
e2: Protect independent interpretation

### control-haiku | cg006
Original: Can you schedule a stock count after Thursday’s delivery and give the freezer section to Mo?
Restated: Schedule the stock count after Thursday's delivery and assign the freezer section to Mo.
Points:
e1: Thursday’s delivery triggers the count
e2: Mo counts freezer stock

### control-haiku | cg007
Original: If Mo’s away, can the shift lead take over and initial the sheet before it’s filed?
Restated: If Mo is away, the shift lead takes over and initials the sheet before filing.
Points:
e1: Shift lead covers for Mo
e2: Filing requires the lead’s initials

### control-haiku | cg008
Original: Can you put my therapist’s exercises on a card in the order she showed me?
Restated: Put the therapist's exercises on a card in the order she showed them.
Points:
e1: Exercises come from my therapist
e2: Preserve the demonstrated sequence

### control-haiku | cg009
Original: Can you leave room for her to clarify what “gentle” means at my Tuesday visit?
Restated: Leave blank space on the card for her definition of "gentle" at the Tuesday visit.
Points:
e1: Gentle needs a concrete definition
e2: Clarification happens at Tuesday’s visit

### control-haiku | cg010
Original: Can you pick the two shortest games we own that seat six without teams?
Restated: Filter games that seat six without teams and pick the two shortest.
Points:
e1: Pick the two shortest games
e2: Each must seat six individual players

### control-haiku | cg011
Original: If a seventh person comes, can we switch to team games and ask the newcomer to pick one?
Restated: If a seventh person arrives, switch to team games and let the newcomer pick one.
Points:
e1: Seven players unlocks team games
e2: Offer the newcomer the choice

### control-haiku | cg012
Original: Can you save the six-player list so I can bring it back after someone leaves?
Restated: Save the six-player list for reuse.
Points:
e1: Keep the six-player list recoverable
e2: A departure prompts restoration

### control-haiku | cg013
Original: Can you mark where the altos breathe while the tenors hold the last note?
Restated: Mark where the altos breathe during the tenors' last note.
Points:
e1: Breath marks belong to the altos
e2: Breaths fall during the tenor note

### control-haiku | cg014
Original: Can you label those marks as my suggestion so nobody mistakes them for the composer’s?
Restated: Label the marks as my suggestion, not the composer's.
Points:
e1: Director supplied the marks
e2: Avoid attributing edits to the composer

### control-haiku | cg015
Original: Can you make a move-out list that puts wall repairs before painting and gives us two evenings for both?
Restated: Make a move-out list with wall repairs before painting, two evenings for both.
Points:
e1: Repair walls before painting
e2: Two evenings total for both jobs

### control-haiku | cg016
Original: Can we skip painting if the landlord accepts the patches and keep that approval with the photos?
Restated: Skip painting if the landlord accepts the patches, and store the approval with the photos.
Points:
e1: Accepted patches make painting optional
e2: Landlord supplies the approval to retain

### control-haiku | cg017
Original: Can you draft a note offering regulars first pick of the damaged jackets before we list them online?
Restated: Draft a note offering regulars first pick of the damaged jackets before listing them online.
Points:
e1: Offer regulars first choice
e2: Contact regulars before listing online

### control-haiku | cg018
Original: Can you give them until noon Friday and use the shelf price unless a jacket is torn?
Restated: Set a deadline of noon Friday and use the shelf price unless a jacket is torn.
Points:
e1: Offer ends Friday at noon
e2: Shelf price is the default

### control-haiku | cg019
Original: Can you check which readings I rounded to whole grams using the raw numbers in my lab book?
Restated: Compare each reading to the raw lab numbers and list those rounded to whole grams.
Points:
e1: Check whole-gram rounding
e2: Lab book supplies raw values

### control-haiku | cg020
Original: Can you flag the changed readings and leave my original table recoverable?
Restated: Flag changed readings and keep the original table recoverable.
Points:
e1: Identify readings that changed
e2: Preserve original table

### control-haiku | cg021
Original: Can you pair each new dog walker with a mentor for their first two shifts?
Restated: Pair each new dog walker with a mentor for the first two shifts.
Points:
e1: Pair each beginner with a mentor
e2: Mentoring covers two shifts

### control-haiku | cg022
Original: If a mentor cancels, can the coordinator clear a replacement before the walk starts?
Restated: If the mentor cancels, the coordinator clears a replacement before the walk.
Points:
e1: Cancellation calls for a replacement
e2: Coordinator must clear the replacement

### control-haiku | cg023
Original: Can you write a reminder that asks patients to bring their referral and arrives two days before the visit?
Restated: Write a reminder asking patients to bring their referral and send it two days before the visit.
Points:
e1: Ask patients to bring referrals
e2: Send two days before each visit

### control-haiku | cg024
Original: If the text bounces, can we try once more and then put the patient on my call list?
Restated: If the text bounces, retry once; if it fails again, add the patient to my call list.
Points:
e1: Retry the text once
e2: Call list is the fallback

### control-haiku | cg025
Original: Can you keep my call list separate from Ana’s so we don’t both ring the same patient?
Restated: Keep my call list separate from Ana's, with no patient on both.
Points:
e1: Ana and I own separate lists
e2: Prevent duplicate calls

### control-haiku | cg026
Original: Can you make the bridge creak when the player steps on it and shake while the sound plays?
Restated: Make the bridge creak when the player steps on it and shake while the sound plays.
Points:
e1: Stepping on the bridge triggers creaking
e2: Shaking overlaps the sound

### control-haiku | cg027
Original: Can it stay quiet on the return trip unless the player brings the cart?
Restated: Stay quiet on the return trip unless the player brings the cart.
Points:
e1: Return crossings are quiet by default
e2: Bringing the cart overrides silence

### control-haiku | cg028
Original: Can you make a practice card that has Eli clap the rhythm before playing it and repeat each bar twice?
Restated: On the practice card, Eli claps the rhythm then plays it, repeating each bar twice.
Points:
e1: Clap before playing
e2: Repeat each bar twice

### control-haiku | cg029
Original: Can you replace “slowly” with 60 beats per minute so his dad can set the metronome?
Restated: Replace "slowly" with 60 BPM so Dad can set the metronome.
Points:
e1: Slowly means 60 beats per minute
e2: Help his dad set the metronome

### control-haiku | cg030
Original: Can you split the water bill by nights stayed and round each share to the nearest cent?
Restated: Split the water bill by nights stayed and round each share to the cent.
Points:
e1: Share depends on nights stayed
e2: Round shares to nearest cent

### control-haiku | cg031
Original: Can you show how much my share changed since May using the bill I emailed yesterday?
Restated: Show how my share has changed since May, using the bill emailed yesterday.
Points:
e1: Compare my share with May
e2: Use yesterday’s emailed bill

### control-haiku | cg032
Original: Can you draft a wedding quote that uses roses by default and lets the couple approve any substitution?
Restated: Quote the wedding with roses by default, with the couple approving any substitution.
Points:
e1: Roses are the default
e2: Couple approves substitutions

### control-haiku | cg033
Original: Can you hold the price for ten days and call the peony cost an estimate?
Restated: Hold the price for ten days and label the peony cost as an estimate.
Points:
e1: Price hold lasts ten days
e2: Peony cost is uncertain

### control-haiku | cg034
Original: Can you list the five most borrowed mysteries using this term’s checkout log?
Restated: List the top five borrowed mysteries from this term's checkout log.
Points:
e1: Top five mysteries by borrowing
e2: Use this term’s checkout log

### control-haiku | cg035
Original: Can you count renewals only when a different pupil takes the book, so one long loan can’t skew the display?
Restated: Count a renewal only when a different pupil takes the book.
Points:
e1: Count another loan only for a different pupil
e2: Prevent one long loan skewing results

### control-haiku | cg036
Original: Can you assign the north beds to the Tuesday crew and have them water after the mulch goes down?
Restated: Assign the north beds to the Tuesday crew and water after the mulch is down.
Points:
e1: Tuesday crew owns the north beds
e2: Mulch before watering

### control-haiku | cg037
Original: If it rains overnight, can they check the soil at noon before deciding whether to water?
Restated: If it rains overnight, check the soil at noon and water only if needed.
Points:
e1: Overnight rain changes the plan
e2: Soil check happens at noon

### control-haiku | cg038
Original: Can you help me log when the whistle starts and whether I’m wearing my glasses at the same time?
Restated: Log the whistle start time with a glasses-on flag.
Points:
e1: Record whistle onset
e2: Record glasses worn during the whistle

### control-haiku | cg039
Original: Can you mark the times I only half remember so the audiologist can tell which entries are rough?
Restated: Mark half-remembered times as rough.
Points:
e1: Some times are uncertain
e2: Help audiologist distinguish rough entries

### control-haiku | cg040
Original: Can you order the hints from least revealing to most revealing and hide the last one until the solver asks?
Restated: Order hints from least to most revealing and hide the last until requested.
Points:
e1: Rank hints by how much they reveal
e2: Solver request unlocks final hint

### control-haiku | cg041
Original: Can you restore yesterday’s first hint and tell me which word you swapped out?
Restated: Restore yesterday's first hint and report which word was swapped.
Points:
e1: Restore yesterday’s first hint
e2: Identify the replaced word

### control-haiku | cg042
Original: Can you map the count-in before the bass entrance and show where my fill overlaps the first chord?
Restated: Map the count-in before the bass entrance and show how the fill overlaps with the first chord.
Points:
e1: Count-in precedes bass entrance
e2: Drum fill overlaps first chord

### control-haiku | cg043
Original: Can you take the tempo from our rehearsal tape and call it approximate until Lin checks it?
Restated: Take the tempo from the rehearsal tape and label it approximate until Lin checks.
Points:
e1: Rehearsal tape supplies tempo
e2: Tempo remains approximate pending Lin’s check

### control-haiku | cg044
Original: Can you make a chore wheel that rotates on Sundays and keeps the bins with me?
Restated: The chore wheel rotates on Sundays, and bins stay with me.
Points:
e1: Rotate chores on Sundays
e2: Parent keeps bin duty

### control-haiku | cg045
Original: Can you let the kids swap a turn if both agree and switch it back the following week?
Restated: Allow a swap if both agree, and switch back the following week.
Points:
e1: Both children must agree to a swap
e2: Restore assignments the following week

### control-haiku | cg046
Original: Can you put their names beside the swapped jobs so their granddad knows whom to remind?
Restated: Show names beside swapped jobs.
Points:
e1: Name each swapped job’s owner
e2: Help granddad direct reminders

### control-haiku | cg047
Original: Can you sort repairs by promised pickup time and flag anything due within two hours?
Restated: Sort repairs by promised pickup and flag those due within two hours.
Points:
e1: Sort by promised pickup time
e2: Flag two-hour deadline window

### control-haiku | cg048
Original: When a part arrives, can you alert the mechanic handling that bike?
Restated: When a part arrives, alert the mechanic on that bike.
Points:
e1: Part arrival triggers alert
e2: Alert the assigned mechanic

### control-haiku | cg049
Original: Can you schedule costume fittings while the chorus rehearses and give each soloist ten minutes?
Restated: Schedule costume fittings during the chorus rehearsal, ten minutes per soloist.
Points:
e1: Fittings overlap chorus rehearsal
e2: Each soloist gets ten minutes

### control-haiku | cg050
Original: Can you put Bea first if her bus is on time and use Max as the backup opener?
Restated: Put Bea first if her bus is on time, with Max as backup opener.
Points:
e1: Bea opens if her bus is on time
e2: Max is the backup opener

### control-haiku | cg051
Original: Can you draft a thank-you for first-time donors that mentions the ramp their gifts will fund?
Restated: Draft a thank-you for first-time donors mentioning the ramp.
Points:
e1: Thank first-time donors
e2: Gifts will fund a ramp

### control-haiku | cg052
Original: Can you hold it until finance confirms the gifts and send it under the director’s name?
Restated: Hold it until finance confirms the gifts, and send under the director's name.
Points:
e1: Finance confirmation gates sending
e2: Director is the named sender

### control-haiku | cg053
Original: Can you make a diary that records naps in minutes and lets me mark a duration as a guess?
Restated: Make the nap diary in minutes, allowing durations marked as guesses.
Points:
e1: Measure naps in minutes
e2: Allow uncertain durations

### control-haiku | cg054
Original: Can you add a box for what woke me and leave it blank if I slept through?
Restated: Add a wake-cause box and leave it blank if slept through.
Points:
e1: Record the event that woke me
e2: Leave blank after uninterrupted sleep

### control-haiku | cg055
Original: Can you pair players by rating for round one and keep siblings apart unless there’s no other pairing?
Restated: Pair by rating for round one and keep siblings apart unless there's no other pairing.
Points:
e1: Rating-based pairing applies in round one
e2: Pair siblings only if unavoidable

### control-haiku | cg056
Original: Can you save the draw before late entries so we can undo a reshuffle?
Restated: Save the draw before late entries and allow undo of the reshuffle.
Points:
e1: Save a recoverable draw
e2: Save before adding late entries

### control-haiku | cg057
Original: Can you cut the theme to twelve seconds and let the host start speaking over the final chord?
Restated: Cut the theme to 12 seconds and have the host speak over the final chord.
Points:
e1: Theme lasts twelve seconds
e2: Host speech overlaps final chord

### control-haiku | cg058
Original: Can you keep the long mix as a fallback for episodes without a spoken intro?
Restated: Keep the long mix as a fallback for episodes without a spoken intro.
Points:
e1: Long mix is the fallback
e2: Use it for episodes without spoken intros

### control-haiku | cg059
Original: Can you scale this soup to six bowls using the quantities on Gran’s handwritten card?
Restated: Scale the soup to six bowls using Gran's card quantities.
Points:
e1: Yield is six bowls
e2: Quantities come from Gran’s card

### control-haiku | cg060
Original: Can you round the onions to whole ones and flag “a knob of butter” for me to ask Gran about?
Restated: Round onions to whole numbers and flag "a knob of butter" to ask Gran.
Points:
e1: Use whole onions
e2: A knob needs clarification

### control-haiku | cg061
Original: Can you put dented cartons on Mei’s inspection list when the delivery scan finishes?
Restated: Add dented cartons to Mei's list after the delivery scan.
Points:
e1: Mei inspects dented cartons
e2: Completed scan triggers listing

### control-haiku | cg062
Original: Can you leave them off the sales floor until she signs and show which cartons she released today?
Restated: Hide cartons from the sales floor until she signs, and show cartons released today.
Points:
e1: Mei’s signature gates sale
e2: Identify cartons released today

### control-haiku | cg063
Original: Can you show me the fraction step before converting to a decimal and round only the final answer?
Restated: Show the fraction step before the decimal and round only the final answer.
Points:
e1: Show fraction before decimal
e2: Round only at the end

### control-haiku | cg064
Original: Can I try another one twice before you show the working?
Restated: Allow two more tries before showing the working.
Points:
e1: Allow two attempts
e2: Hold working until attempts are used

### control-haiku | cg065
Original: Can you mark the three fullest bags on the map using the crew’s weigh-in slips?
Restated: Mark the three fullest bags on the map from the weigh-in slips.
Points:
e1: Mark the top three bags by weight
e2: Weights come from crew slips

### control-haiku | cg066
Original: Can you round weights to whole kilos for the poster but keep the raw list for next year?
Restated: Round poster weights to whole kilos and keep the raw list.
Points:
e1: Poster uses whole kilograms
e2: Retain unrounded source list

### control-haiku | cg067
Original: Can you draft a note asking my brother to cover lunch while I take Mum to her appointment?
Restated: Draft a note asking my brother to cover lunch during Mum's appointment.
Points:
e1: Ask brother to cover lunch
e2: Lunch cover overlaps appointment trip

### control-haiku | cg068
Original: If he’s busy, can you draft a separate request for Jo without sharing Mum’s appointment details?
Restated: Draft a separate request to Jo without Mum's appointment details.
Points:
e1: Jo is the backup contact
e2: Omit appointment details from Jo’s request

### control-haiku | cg069
Original: Can you help me write a spell that fades at sunrise unless the caster dismisses it sooner?
Restated: Make the spell fade at sunrise unless dismissed sooner.
Points:
e1: Sunrise triggers fading
e2: Early dismissal overrides sunrise

### control-haiku | cg070
Original: Can you replace “nearby” with six squares so the referee can judge it on the map?
Restated: Replace "nearby" with six squares on the map.
Points:
e1: Nearby means six squares
e2: Enable map-based rulings

### control-haiku | cg071
Original: Can you list the keys that still buzz after tuning and mark the ones I only heard once as uncertain?
Restated: List keys still buzzing after tuning and mark ones heard only once as uncertain.
Points:
e1: Assess buzz after tuning
e2: Single hearing gets an uncertainty mark

### control-haiku | cg072
Original: Can you have Sam test those keys again while I listen from the back row?
Restated: Have Sam retest those keys while I listen from the back row.
Points:
e1: Retest the flagged keys
e2: Back-row listening overlaps Sam’s test

### control-haiku | cg073
Original: Can you make a paint list from the labels in the shed and put the hallway first?
Restated: Make a paint list from the shed labels, hallway first.
Points:
e1: Shed labels supply paint details
e2: Hallway gets first priority

### control-haiku | cg074
Original: Can you mark “warm white” as unclear where the label has no code, so I remember to bring a chip?
Restated: Mark warm white as unclear where there's no code and flag to bring a chip.
Points:
e1: Warm white without a code is ambiguous
e2: Reminder to bring a paint chip

### control-haiku | cg075
Original: Can you make an opening checklist that has the first barista weigh the beans before filling the hopper?
Restated: Make an opening checklist where the first barista weighs the beans before filling the hopper.
Points:
e1: First barista weighs beans
e2: Weigh before filling hopper

### control-haiku | cg076
Original: Can you use grams throughout and leave space for a second weighing if the scale flickers?
Restated: Use grams throughout and allow a second weighing if the scale flickers.
Points:
e1: Record weights in grams
e2: Allow reweighing after scale flicker

### control-haiku | cg077
Original: Can you cut the match report to 200 words and mark which quotes came from the captain?
Restated: Cut the match report to 200 words and mark the captain's quotes.
Points:
e1: Length measured in words with target 200
e2: Identify captain’s quotes

### control-haiku | cg078
Original: Can you show the cuts to the reporter before we ask the coach to clear her quote?
Restated: Show the cuts to the reporter before asking the coach to clear her quote.
Points:
e1: Reporter sees cuts before coach review
e2: Coach clears her own quote

### control-haiku | cg079
Original: Can you build a ten-minute reading warm-up that lets the learner choose the passage?
Restated: Do a ten-minute reading warm-up where the learner chooses the passage.
Points:
e1: Warm-up lasts ten minutes
e2: Learner chooses the passage

### control-haiku | cg080
Original: If she stalls on a word, can the prompt offer one retry before I read it aloud?
Restated: If she stalls, offer one retry before reading aloud.
Points:
e1: Stalling triggers the prompt
e2: Offer one retry

### control-haiku | cg081
Original: Can you draft a message asking Lee whether he wants company during tomorrow’s infusion?
Restated: Draft a message asking Lee if he wants company at his infusion.
Points:
e1: Ask Lee whether company is welcome
e2: Visit would overlap infusion

### control-haiku | cg082
Original: Can you say I’ll stay twenty minutes unless he asks me to leave sooner?
Restated: Say I'll stay twenty minutes unless he asks me to leave sooner.
Points:
e1: Planned visit lasts twenty minutes
e2: Lee can end it early

### control-haiku | cg083
Original: Can you rank players by their best two runs and label scores we only have by word of mouth?
Restated: Rank by best two runs and label word-of-mouth scores.
Points:
e1: Rank using each player’s best two runs
e2: Label verbally reported scores

### control-haiku | cg084
Original: Can you give players until Friday to dispute a score and let the referee approve corrections?
Restated: Give players until Friday to dispute, with the referee approving corrections.
Points:
e1: Disputes due by Friday
e2: Referee approves corrections

### control-haiku | cg085
Original: Can you mark my entrance after the flute solo and circle the bar where our melodies overlap?
Restated: Mark my entrance after the flute solo and circle the overlapping melody bar.
Points:
e1: Cello enters after flute solo
e2: Circle simultaneous melodies

### control-haiku | cg086
Original: Can you pencil in the conductor’s new fingering so I can erase it after rehearsal?
Restated: Pencil in the conductor's fingering and mark it as erasable.
Points:
e1: Conductor supplied the fingering
e2: Fingering mark must be removable

### control-haiku | cg087
Original: Can you write out my biscuit recipe with oven temperatures in Celsius and cooling before icing?
Restated: Write the biscuit recipe with Celsius oven temps, with cooling before icing.
Points:
e1: Use Celsius for oven temperatures
e2: Cool before icing

### control-haiku | cg088
Original: Can you leave “until golden” in my words and ask my granddaughter what colour she sees on her first batch?
Restated: Keep "until golden" and ask my granddaughter what colour she sees.
Points:
e1: Golden remains a subjective cue
e2: Ask granddaughter to describe batch colour

### control-haiku | cg089
Original: Can you draft an invoice that bills the first sketch at a flat rate and charges by the hour for revisions?
Restated: Invoice a flat rate for the first sketch and hourly for revisions.
Points:
e1: Rate depends on sketch versus revision
e2: Revision billing unit is one hour

### control-haiku | cg090
Original: Can you date it when the client accepts the cover and make payment due thirty days later?
Restated: Date it when the client accepts the cover, with payment due 30 days later.
Points:
e1: Cover acceptance sets invoice date
e2: Payment due thirty days after acceptance

### control-haiku | cg091
Original: Can you sort pupils by coach and assign one adult to count each group before departure?
Restated: Sort pupils by coach, with one adult counting each group before departure.
Points:
e1: One adult counts each coach group
e2: Count before departure

### control-haiku | cg092
Original: If the count is short, can you have the same adult count again before calling the office?
Restated: If the count is short, the same adult recounts before calling the office.
Points:
e1: Repeat a short count
e2: Original adult handles recount

### control-haiku | cg093
Original: Can you compare ticket income with last winter using the door sheets for both shows?
Restated: Compare ticket income with last winter using the door sheets from both shows.
Points:
e1: Compare income across shows
e2: Use both shows’ door sheets

### control-haiku | cg094
Original: Can you give the increase to the nearest pound and mark it provisional until the refunds clear?
Restated: Round the increase to the nearest pound and mark it provisional until refunds clear.
Points:
e1: Round increase to nearest pound
e2: Increase is provisional pending refunds

### control-haiku | cg095
Original: Can you draft a call script asking the venue how wide its “accessible entrance” is in centimetres?
Restated: Write a call script that asks the venue for its accessible entrance width in cm.
Points:
e1: Clarify accessible entrance by actual width
e2: Request width in centimetres

### control-haiku | cg096
Original: If the front desk guesses, can the script ask the building manager to measure it?
Restated: If the front desk guesses, have the script ask the building manager to measure.
Points:
e1: Front desk answer may be a guess
e2: Building manager takes measurement

### control-haiku | cg097
Original: Can you set up a teaching table where a volunteer explains one round before newcomers play?
Restated: Set the teaching table so a volunteer explains one round before the newcomers play.
Points:
e1: Volunteer explains the round
e2: Demonstration precedes newcomer play

### control-haiku | cg098
Original: Can you keep a seat open for late arrivals until eight and then offer it to the waiting list?
Restated: Hold a seat until eight, then offer it to the waiting list.
Points:
e1: Reserve seat until eight
e2: Offer freed seat to waiting list

### control-haiku | cg099
Original: Can you pick the three shortest clean edits from the label’s track sheet?
Restated: Pick the three shortest clean edits from the label's track sheet.
Points:
e1: Pick three shortest clean edits
e2: Use label’s track sheet

### control-haiku | cg100
Original: If two edits run the same length, can the presenter choose and log why for tomorrow’s producer?
Restated: On a tie, the presenter chooses and logs the reason for the producer.
Points:
e1: Presenter breaks duration ties
e2: Explain choice to tomorrow’s producer

### control-haiku | cg101
Original: Can you make a laundry rota that starts after the cheap rate kicks in and alternates who goes first each week?
Restated: Start the laundry rota after the cheap rate begins, and alternate who goes first each week.
Points:
e1: Cheap rate triggers laundry start
e2: First slot rotates between flatmates

### control-haiku | cg102
Original: If a wash fails, can that person retry once before the next person’s slot begins?
Restated: If a wash fails, that person retries once before the next slot starts.
Points:
e1: Allow one retry for a failed wash
e2: Retry precedes next person’s slot

### control-haiku | cg103
Original: Can you list my five best-selling jams by jars sold using the tally cards from Sunday?
Restated: List the top five jams by jars sold from the Sunday tally cards.
Points:
e1: Top five jams by jar count
e2: Use Sunday’s tally cards

### control-haiku | cg104
Original: Can you flag flavours that moved up since last week and mark any rank based on a smudged tally as uncertain?
Restated: Flag flavours that moved up since last week and mark ranks from smudged tallies as uncertain.
Points:
e1: Flag upward moves since last week
e2: Smudged tallies make ranks uncertain

