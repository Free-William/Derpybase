### claude-haiku-a | gm001
Original: Every morning at 5 AM, cut off wholesale cafe orders, group them by delivery route, round sourdough loaves up to full trays of 12, and text the lead baker the bake sheet.
Restated: Every morning at 5 AM, group the wholesale cafe orders by delivery route and text the lead baker the bake sheet.
Points:
e1: Cut off wholesale cafe orders every morning at 5 AM
e2: Round sourdough loaf quantities up to full trays of 12
e3: Text the finished bake sheet to the lead baker

### claude-haiku-a | gm002
Original: If a regular cafe calls in late after 5 AM, add their order only if the oven schedule hasn't locked and the head baker approves; otherwise bump them to tomorrow's first truck.
Restated: If the oven schedule isn't locked and the head baker approves, add the order; otherwise bump it to tomorrow's first truck.
Points:
e1: Allow late orders after 5 AM only for regular cafes when the oven schedule is still unlocked
e2: Require head baker approval before adding a late order
e3: Fall back to bumping unapproved or too-late orders onto tomorrow's first truck

### claude-haiku-a | gm003
Original: Keep yesterday's bake counts alongside today's so I can spot sudden jumps, and flag any order more than 40% higher than usual because cafes sometimes mistype a zero.
Restated: Combine yesterday's and today's bake counts, multiply the usual order by 1.4, and check whether today's order is more than that; if it can't be judged, mark it unsure.
Points:
e1: Display yesterday's bake counts alongside today's to spot sudden jumps
e2: Flag any order exceeding 40% above the cafe's usual volume
e3: Flag anomalies specifically to catch mistyped zeros before baking

### claude-haiku-a | gm004
Original: If we cancel a late add-on after printing the sheet, don't erase it—keep the earlier sheet version and send the driver a quick correction text so nothing gets misloaded.
Restated: Undo the late add-on and text the driver a quick correction so nothing gets misloaded.
Points:
e1: Keep the previously printed bake sheet version intact instead of erasing canceled add-ons
e2: Send the delivery driver a quick correction text for the cancellation
e3: Send the correction so the driver does not misload the truck

### claude-haiku-a | gm005
Original: At the end of each month, find the 15 slowest-moving lawn and garden items that have sat for over 60 days and mark them down 25%, rounded down to the nearest 99 cents.
Restated: At the end of each month, take lawn and garden items that have sat on the shelf over 60 days, pick the 15 slowest movers, and mark them down to 75% of their price.
Points:
e1: Run the clearance check at the end of every month
e2: Select the 15 slowest-moving lawn and garden items
e3: Restrict selection to items that have sat unsold for over 60 days
e4: Mark prices down 25% and round down to the nearest 99 cents

### claude-haiku-a | gm006
Original: Skip anything from our local nursery supplier even if it's slow, and trust our handwritten receiving binder over the register system when the stock counts disagree.
Restated: Leave out items from the local nursery supplier, and for stock counts use the register count or receiving binder count when they don't agree.
Points:
e1: Exclude items from the local nursery supplier even when slow-moving
e2: Trust the handwritten receiving binder over the register system when stock counts conflict

### claude-haiku-a | gm007
Original: Don't print the clearance shelf tags until my floor supervisor looks over the list and signs off, because we've accidentally discounted special customer holds before.
Restated: Have the floor supervisor look over the clearance list and sign off, leaving out special customer holds, then print the clearance shelf tags.
Points:
e1: Gate clearance shelf-tag printing on sign-off from the floor supervisor
e2: Assign review ownership of the clearance list to the floor supervisor
e3: Require review to prevent accidentally discounting special customer holds

### claude-haiku-a | gm008
Original: Once a customer approves the repair estimate, order the parts and reserve a lift bay at the same time, and only move the car onto the active board after both the parts arrive and a mechanic is free.
Restated: Order the parts and reserve a lift bay together and wait for both; once the parts have arrived and the mechanic is free, move the car onto the active board, otherwise wait.
Points:
e1: Wait for customer approval of the repair estimate before starting fulfillment
e2: Order parts and reserve a lift bay in parallel, joining only when both parts arrive and a mechanic is free
e3: Move the car onto the active board only after the parts and bay-mechanic readiness stage completes

### claude-haiku-a | gm009
Original: If a parts supplier doesn't confirm shipping within two hours, try our backup jobber; if nobody has the part today, call the customer before 3 PM to warn them it'll be an overnight stay.
Restated: Ask the parts supplier to confirm shipping; if it's confirmed, fine, otherwise try the backup jobber, and tell the customer by 3 PM that it will be an overnight stay.
Points:
e1: Wait up to two hours for the primary supplier to confirm shipping
e2: Fall back to calling the backup jobber if the primary supplier does not confirm in time
e3: Call the customer before 3 PM if no supplier has the part today to warn of an overnight stay

### claude-haiku-a | gm010
Original: Mark extended-warranty jobs as provisional until the warranty company sends an authorization number, and retry checking with them every morning for three days before escalating to the shop manager.
Restated: Check whether the warranty authorization number has been received, marking the job confirmed or provisional, and every morning ask the warranty company for it, up to 3 tries.
Points:
e1: Mark extended-warranty jobs as provisional until an authorization number arrives
e2: Retry checking the warranty company every morning for up to three days
e3: Escalate unresolved warranty authorizations to the shop manager after three days

### claude-haiku-a | gm011
Original: Every Tuesday afternoon, gather customer special-order slips, check our main distributor first and fall back to the indie press catalog if it's out of stock, then email customers whose books won't arrive within two weeks.
Restated: Every Tuesday afternoon, order from the main distributor if it's in stock, otherwise from the indie press catalog, and email special-order customers a delay notice if the book won't arrive within two weeks.
Points:
e1: Gather customer special-order slips every Tuesday afternoon
e2: Check the main distributor first and fall back to the indie press catalog when out of stock
e3: Identify books that will not arrive within two weeks
e4: Email customers whose special orders exceed the two-week arrival window

### claude-haiku-a | gm012
Original: Hold prepaid orders in the back cabinet under Maya's name, and if a customer hasn't picked up a book after 30 days, remind them twice a week apart before putting it back on the floor.
Restated: If a book has been waiting for pickup more than 30 days, remind the customer twice a week, then put it back on the floor.
Points:
e1: Assign holding of prepaid special orders in the back cabinet to Maya
e2: Wait 30 days without pickup before starting overdue reminders
e3: Send two pickup reminders spaced one week apart
e4: Remind customers before returning unclaimed books to the sales floor

### claude-haiku-a | gm013
Original: Every Friday at 4 PM, total each crew's hours rounded to the nearest quarter-hour, add any mulch or sod receipts from the truck envelopes, and draft invoices for commercial properties first.
Restated: Every Friday at 4 PM, add up each crew group's hours, total the truck envelope receipts for mulch and sod, and draft the invoices with commercial ones first.
Points:
e1: Run weekly crew invoicing every Friday at 4 PM
e2: Round each crew's worked hours to the nearest quarter-hour
e3: Draft invoices for commercial properties before drafting residential ones

### claude-haiku-a | gm014
Original: If a property manager disputed a visit last week, hold their invoice out of the batch until I check the before-and-after photos so we don't sour the relationship.
Restated: If the property manager disputed a visit last week, hold the invoice batch until the before-and-after photos are checked.
Points:
e1: Exclude from the Friday batch any property manager who disputed a visit last week
e2: Hold disputed invoices until the owner reviews before-and-after photos
e3: Hold disputed billing specifically to avoid souring the client relationship

### claude-haiku-a | gm015
Original: Compare this month's whole-bean pounds ordered by each cafe against their three-month average, pick the top 5 accounts that dropped the most, and ask our sales rep to check in with them.
Restated: Find this month's cafe pounds against the 3-month average, take the 5 biggest drops, and ask the sales rep to check in with those accounts.
Points:
e1: Compare each cafe's current-month whole-bean pounds against its three-month average
e2: Pick the top 5 accounts with the largest downward drop
e3: Assign follow-up outreach on the top 5 dropped accounts to the sales rep
e4: Ask the sales rep to check in personally with those cafe accounts

### claude-haiku-a | gm016
Original: Ignore seasonal drops for cafes that told us they close for winter break, and treat any weirdly small order as a possible switch to another roaster rather than a confirmed cancellation.
Restated: Skip cafes closed for winter break, and if an order is small and you can't judge why, mark it unsure.
Points:
e1: Ignore seasonal order drops for cafes known to close for winter break
e2: Settle what counts as a weirdly small order before flagging it
e3: Treat flagged small orders as a possible switch to another roaster rather than a confirmed cancellation

### claude-haiku-a | gm017
Original: Two days before each grooming appointment, text the pet owner to confirm and verify their dog's rabies shot is current; if they don't reply within 24 hours, call them once before opening the slot to the waitlist.
Restated: Text the pet owner to confirm the appointment and that the rabies shot is current, wait a day, then call once if no reply, ahead of the grooming appointment by 2 days.
Points:
e1: Trigger appointment confirmation outreach two days before each grooming slot
e2: Text the pet owner to confirm attendance and current rabies vaccination
e3: Wait 24 hours for a text reply before escalating
e4: Follow up with one phone call before releasing an unconfirmed slot to the waitlist

### claude-haiku-a | gm018
Original: For big nervous dogs that need extra patience, assign them only to Carla and never double-book her afternoon, because rushing them stresses out the whole salon.
Restated: If the dog is big and nervous, or the appointment is with groomer Carla, otherwise use the normal assignment.
Points:
e1: Define which dogs count as big nervous dogs needing extra patience
e2: Assign big nervous dogs exclusively to Carla
e3: Prevent double-booking Carla's afternoon when she has one of these dogs
e4: Avoid double-booking so rushing anxious dogs does not stress the whole salon

### claude-haiku-a | gm019
Original: When a rush flyer job comes in, have design check the bleed margins first, wait for the client to sign off on the proof, and only then send it to the press queue.
Restated: Check the bleed margins, then after client sign-off on the proof, send it to the press queue.
Points:
e1: Run design bleed-margin check first, then client proof sign-off, then press queue
e2: Have the design team own the bleed-margin check
e3: Block press queueing until the client signs off on the proof

### claude-haiku-a | gm020
Original: If the client asks for edits after approving the proof, save the previous proof as a numbered revision and recalculate the delivery promise based on current press availability rather than keeping the old deadline.
Restated: Save the previous proof as a numbered revision, then recalculate the delivery promise from current press availability.
Points:
e1: Save the previously approved proof as a numbered revision when post-approval edits arrive
e2: Trigger revision handling whenever a client requests changes after proof approval
e3: Recalculate the delivery deadline from current press availability instead of keeping the original promise

### claude-haiku-a | gm021
Original: Track every student's signed permission slip, medical form, and $15 bus fee separately, and don't mark a student cleared for the wetlands trip until all three are turned in.
Restated: A student is cleared for the wetlands trip only when the permission slip and medical form are turned in and the bus fee is paid; otherwise not cleared.
Points:
e1: Track permission slip, medical form, and $15 bus fee independently and join all three before clearing a student
e2: Gate wetlands trip clearance until every required item is turned in

### claude-haiku-a | gm022
Original: Three days before the trip, send a reminder home to families missing any piece, unless the student is on the fee-waiver list from the counselor's office—in that case skip the payment reminder.
Restated: Find students missing a piece of their trip form, excluding those on the counselor's fee-waiver list, and text the family about the missing piece 3 days before the wetlands trip.
Points:
e1: Send missing-item reminders three days before the trip
e2: Send reminders home to families with any incomplete requirement
e3: Skip the payment reminder for students on the fee-waiver list
e4: Source fee-waiver eligibility specifically from the counselor's office list

### claude-haiku-a | gm023
Original: If the school nurse says a student's allergy paperwork is still pending, keep them on the tentative bus roster rather than dropping them, so we don't leave a kid out by mistake.
Restated: Find students on the tentative bus roster whose allergy paperwork is still pending.
Points:
e1: Keep students with pending allergy paperwork on a tentative bus roster instead of dropping them
e2: Rely on the school nurse as the owner of allergy paperwork status
e3: Keep them tentative specifically to avoid mistakenly leaving a student behind

### claude-haiku-a | gm024
Original: On the morning of the trip, match the attendance office's absence sheet against my clipboard first, then hand the final headcount to the bus driver before we pull out.
Restated: Combine the attendance absence sheet and the clipboard list, count them, and text the bus driver the count before pulling out.
Points:
e1: Cross-check the attendance office's official absence sheet against the teacher's clipboard
e2: Complete the absence-sheet check first, then hand the final headcount to the bus driver before departure
e3: Deliver the final verified headcount to the bus driver

### claude-haiku-a | gm025
Original: Every Friday afternoon, pull students who missed three or more unexcused days in the past four weeks, rank them by most absences first, and assign the top 10 to our counselors for family outreach.
Restated: Every Friday afternoon, take students with at least 3 unexcused absences in the last 4 weeks, order them most absences first, and hand the top 10 to the counselors.
Points:
e1: Run the truancy report every Friday afternoon
e2: Count unexcused absences occurring within the past four weeks
e3: Rank students by highest absence count and select the top 10
e4: Assign the top 10 students to school counselors for family outreach

### claude-haiku-a | gm026
Original: Compare each student's absences this month against last month so we can praise kids who improved, and don't count excused clinic visits even if a teacher forgot to update their homeroom sheet.
Restated: Compare absences last month with this month, ignoring excused clinic visits, and list students whose absences went down.
Points:
e1: Compare each student's absences this month against last month
e2: Track monthly improvement so staff can praise students who improved
e3: Exclude excused clinic visits from unexcused absence totals
e4: Honor clinic records over an un-updated teacher homeroom sheet

### claude-haiku-a | gm027
Original: If a counselor can't reach a parent on the first phone call, try twice more at different times of day before switching to a mailed letter home.
Restated: Phone the parent, up to 3 tries; if the parent wasn't reached, mail a letter home.
Points:
e1: Retry reaching a parent by phone two more times at different times of day after a failed first call
e2: Fall back to mailing a letter home if all phone attempts fail
e3: Attempt personal phone outreach to parents before switching to mailed notices

### claude-haiku-a | gm028
Original: Every Monday morning, list books more than two weeks overdue by classroom, give each homeroom teacher a gentle slip for kids to check their backpacks, and wait a week before emailing parents.
Restated: Every Monday morning, group books more than 14 days overdue by classroom, send each homeroom teacher a paper backpack check slip, wait 7 days, then email parents an overdue book notice.
Points:
e1: Generate the overdue classroom list every Monday morning
e2: Select books more than two weeks overdue and wait an additional week before parent emails
e3: Give homeroom teachers backpack-check slips first, then email parents a week later
e4: Use a gentle classroom reminder slip before escalating to parent emails

### claude-haiku-a | gm029
Original: If a book is marked lost and the family pays for it, let me reverse the charge cleanly if the book turns up under a bed later in the semester.
Restated: If a lost book turns up later in the semester, undo the lost book charge; otherwise keep the charge.
Points:
e1: Trigger refund handling if a paid lost book turns up later in the semester
e2: Reverse the lost-book charge cleanly when the book is returned

### claude-haiku-a | gm030
Original: Keep track of books that are kind of beat up versus truly ruined so I can decide during summer inventory which ones to mend and which to replace.
Restated: Group damaged books by condition.
Points:
e1: Clarify the boundary between kind of beat up books and truly ruined ones
e2: Use the condition log during summer inventory review
e3: Distinguish wear levels to decide which books to mend versus replace

### claude-haiku-a | gm031
Original: Pair struggling math students with high school volunteer tutors who are free on the same afternoon, prioritizing 8th graders preparing for placement exams first.
Restated: Pick out struggling 8th grade math students, put them first, and pair them with a volunteer tutor who's free the same afternoon.
Points:
e1: Define what qualifies a student as struggling in math
e2: Match student availability and high school tutor availability on the same afternoon
e3: Prioritize 8th graders preparing for placement exams ahead of other students

### claude-haiku-a | gm032
Original: If a tutor cancels before noon, reassign their student to our standby room aide; if they cancel after noon, text the parent right away in case they want to pick their child up early.
Restated: If a tutor cancels before noon, hand the student to the standby room aide; otherwise text the parent to pick the child up early if wanted.
Points:
e1: Branch cancellation handling depending on whether the tutor cancels before or after noon
e2: Reassign the student to the standby room aide as fallback for before-noon cancellations
e3: Text the parent immediately for after-noon cancellations to offer early pickup

### claude-haiku-a | gm033
Original: Before a grad student borrows a calibrated balance or pH meter, check that their safety training hasn't expired and require their advisor's sign-off for any loan longer than 48 hours.
Restated: A lab loan needs current safety training, and if the loan is over 48 hours it needs advisor sign-off.
Points:
e1: Verify active safety training before allowing equipment checkout
e2: Require faculty advisor sign-off for any loan exceeding 48 hours
e3: Use 48 hours as the loan-duration threshold requiring advisor approval

### claude-haiku-a | gm034
Original: Log the calibration reading at checkout and again at return so we can spot instrument drift, rounding weight checks to the nearest tenth of a milligram.
Restated: Subtract the checkout reading from the return reading and round to one decimal place.
Points:
e1: Compare the return calibration reading against the checkout reading to detect drift
e2: Capture both readings specifically to catch instrument calibration drift
e3: Round weight calibration checks to the nearest tenth of a milligram

### claude-haiku-a | gm035
Original: Collect senior portraits from the studio feed first, fall back to family-submitted photos if the studio didn't photograph them, and flag any blurry or awkwardly cropped shots for the photo editor to review.
Restated: Use the studio photo if it was taken, otherwise the family photo, and if a photo is blurry or badly cropped and can't be judged, text the photo editor.
Points:
e1: Prefer the official studio photo feed as the primary portrait source
e2: Fall back to family-submitted photos only when no studio portrait exists
e3: Settle criteria for blurry or awkwardly cropped photos
e4: Route flagged portraits to the photo editor for review

### claude-haiku-a | gm036
Original: Don't lock the senior page spread until both the student confirms the spelling of their name and the front office verifies they're actually on the graduating list.
Restated: Lock the senior page spread only when the student has confirmed the name spelling and the front office has verified the graduating list; otherwise hold.
Points:
e1: Gate locking the senior page spread on dual confirmation
e2: Require both student name-spelling confirmation and front-office graduation verification before locking
e3: Split verification ownership between the student and the front office

### claude-haiku-a | gm037
Original: Every morning by 7:30 AM, match the day's lunch menu against the nurse's official allergy list—not the parent portal notes—and prepare labeled alternative trays for every affected student.
Restated: By 7:30 AM check the lunch menu against the nurse's official allergy list, and give each student on that list a labeled alternative tray.
Points:
e1: Run the daily lunch-menu allergy check every morning by 7:30 AM
e2: Use the school nurse's official allergy list rather than parent portal notes
e3: Match the menu against the allergy list first, then prepare labeled alternative trays

### claude-haiku-a | gm038
Original: If a supplier swaps in a substitute bread brand at delivery, pause serving it immediately until the kitchen lead checks the ingredient label and clears it, so nobody has a reaction.
Restated: If the bread brand is a substitute, hold serving that bread until the kitchen lead checks the ingredient label.
Points:
e1: Trigger an immediate serving pause if a supplier delivers a substitute bread brand
e2: Require kitchen lead label check and clearance before serving the substitute
e3: Assign ingredient-label clearance to the kitchen lead
e4: Pause serving specifically to prevent student allergic reactions

### claude-haiku-a | gm039
Original: Every Wednesday and Saturday morning, weigh incoming grocery rescue crates in pounds, sort perishables ahead of shelf-stable boxes, and put anything expiring within two days at the front of the line.
Restated: Every Wednesday and Saturday morning, weigh the crates in pounds and order them with expiring within 2 days first, then perishables, then shelf-stable.
Points:
e1: Run rescue-crate intake every Wednesday and Saturday morning
e2: Weigh incoming grocery rescue crates in pounds
e3: Sort perishable crates ahead of shelf-stable boxes
e4: Prioritize items expiring within two days at the front of the distribution line

### claude-haiku-a | gm040
Original: If the cold-truck driver is running more than 30 minutes late, text our morning volunteers to push setup back so people aren't standing around in the cold.
Restated: If the truck is more than 30 minutes late, text the morning volunteers to push setup back; otherwise no change.
Points:
e1: Trigger volunteer notice when the cold-truck driver is more than 30 minutes late
e2: Use 30 minutes of delay as the threshold for pushing setup back
e3: Text morning volunteers to delay arrival for setup
e4: Delay setup so volunteers are not waiting outside in the cold

### claude-haiku-a | gm041
Original: Estimate household boxes using last month's turnout plus a rough 15% cushion, and mark that number tentative until check-in closes at 10 AM.
Restated: Estimate turnout as last month's turnout times 1.15, kept tentative while check-in is open.
Points:
e1: Base household box estimates on last month's turnout plus a 15% cushion
e2: Mark the box estimate as tentative until final check-in closes
e3: Lock final turnout count when check-in closes at 10 AM

### claude-haiku-a | gm042
Original: After distribution, compare what was left over against what we received so our buyer knows which bulk items to trim next week, and keep our board treasurer's poundage tally separate from our rough dock count.
Restated: Subtract what was left over from what was received.
Points:
e1: Compare leftover stock against received quantities after distribution
e2: Track leftover deltas so the buyer knows which bulk items to trim next week
e3: Keep the board treasurer's official poundage tally separate from rough dock estimates

### claude-haiku-a | gm043
Original: When a foster dog is cleared medically by the vet and passes its behavior check with our trainer, open the adoption listing and notify the top 3 approved applicants on the waitlist.
Restated: If the vet has cleared the dog and the trainer's behavior check passed, open the adoption listing and email the top 3 approved waitlist applicants that the dog is available.
Points:
e1: Wait for both vet medical clearance and trainer behavior sign-off before opening adoption
e2: Gate publishing the adoption listing on dual clearance
e3: Select the top 3 approved applicants from the waitlist
e4: Notify the top 3 approved waitlist applicants once listed

### claude-haiku-a | gm044
Original: Give the first applicant 24 hours to reply and schedule a meet-and-greet; if they don't answer after one reminder text, move down to the next person on the list.
Restated: Wait a day for the applicant's reply and send one text reminder; if a reply comes, schedule the meet-and-greet, otherwise move to the next applicant on the waitlist.
Points:
e1: Give the first applicant 24 hours to reply and book a meet-and-greet
e2: Send one reminder text before treating the applicant as unresponsive
e3: Fall back to the next applicant on the waitlist if no response arrives
e4: Reach out via reminder text before advancing the waitlist

### claude-haiku-a | gm045
Original: If an adoption falls through during the two-week trial home stay, reopen the dog's earlier profile with its foster notes intact instead of starting from scratch.
Restated: If an earlier profile exists for the dog, reopen it with the foster notes; otherwise start a new profile.
Points:
e1: Handle failed adoptions occurring during the trial home stay
e2: Define the trial home stay window as two weeks
e3: Reopen the dog's prior profile version with foster notes intact rather than creating a blank profile

### claude-haiku-a | gm046
Original: Members can borrow up to 5 tools for 7 days; when a power tool comes back, put it on the inspection bench first and don't return it to the shelf until a shop volunteer checks the cord and blade.
Restated: Tools are loaned for 7 days with a limit under 6 borrowed, and a returned power tool goes to the inspection bench to have its cord and blade checked before going back on the shelf.
Points:
e1: Cap member loans at 5 tools for a 7-day borrowing window
e2: Route returned power tools to the inspection bench before returning them to the shelf
e3: Block re-shelving until cord and blade inspection passes
e4: Assign power-tool safety inspection to a shop volunteer

### claude-haiku-a | gm047
Original: If someone returns a tool late, waive the $1-a-day fee automatically the first time, and send a friendly reminder every three days up to three times before pausing their borrowing privileges.
Restated: If it's the first late return, waive the $1 daily fee, otherwise charge it; remind the member every 3 days up to 3 times, then pause borrowing.
Points:
e1: Waive late fees only for a member's first late return
e2: Apply the $1-a-day late fee by default on subsequent late returns
e3: Repeat reminders every three days up to three attempts before pausing borrowing
e4: Send friendly late reminders before suspending privileges

### claude-haiku-a | gm048
Original: Flag tools that feel sketchy or get frequent complaints even if they pass a quick glance, because keeping neighbors safe matters more than keeping shelves full.
Restated: Pick out tools with frequent complaints and add them to the sketchy tool list.
Points:
e1: Settle what makes a tool feel sketchy or receive frequent complaints
e2: Flag questionable tools for withdrawal even when they pass a visual check
e3: Prioritize neighbor safety over keeping tool shelves fully stocked

### claude-haiku-a | gm049
Original: Ten days before each quarterly grant deadline, pull expenses tagged to that program from our bookkeeping ledger rather than staff spreadsheets, and round grant budget totals to the nearest whole dollar.
Restated: Ten days before the grant deadline, pull the program's expenses from the bookkeeping ledger, and round the grant budget total to whole dollars.
Points:
e1: Start pulling quarterly grant expenses ten days before each grant deadline
e2: Source program expenses from the bookkeeping ledger rather than staff spreadsheets
e3: Round grant budget totals to the nearest whole dollar

### claude-haiku-a | gm050
Original: Have the program director review the narrative and the finance lead verify the numbers in parallel, and don't submit the packet until the executive director signs off on both.
Restated: Have the program director review the narrative and the finance lead verify the numbers at the same time, and submit the packet only once the executive director signs off on both; otherwise hold.
Points:
e1: Run program-director narrative review and finance-lead number verification in parallel
e2: Assign narrative review, number verification, and final sign-off to three distinct leaders
e3: Block grant packet submission until the executive director signs off on both parallel reviews

### claude-haiku-a | gm051
Original: Every February 1, email returning gardeners to renew their plots by March 1; if a gardener hasn't logged their 6 volunteer workday hours from last year, hold their renewal for board review.
Restated: Every February 1, email returning gardeners to renew their plots by March 1, and hold the renewal for board review if their volunteer hours last year were under 6.
Points:
e1: Send returning-gardener renewal emails every February 1
e2: Require plot renewals to be submitted by March 1
e3: Identify returning gardeners who logged fewer than 6 volunteer workday hours last year
e4: Hold renewals missing workday hours for board review instead of auto-approving

### claude-haiku-a | gm052
Original: Any unclaimed plots after March 1 go to the waitlist in sign-up order, with priority given to seniors who need raised accessible beds.
Restated: Take unclaimed plots, and order the waitlist with seniors needing raised accessible beds first, then sign-up order.
Points:
e1: Release unclaimed plots immediately after the March 1 cutoff
e2: Assign unclaimed plots in waitlist sign-up order by default
e3: Prioritize seniors needing raised accessible beds ahead of general waitlist order

### claude-haiku-a | gm053
Original: Whenever a severe storm watch is issued, text our certified chainsaw and generator volunteers to ask who's available for 4-hour shifts, and build a tentative roster as replies come in.
Restated: When a severe storm watch is issued, text certified chainsaw and generator volunteers asking if they're available for 4-hour shifts, and keep the replies that say yes.
Points:
e1: Trigger volunteer outreach whenever a severe storm watch is issued
e2: Text certified chainsaw and generator volunteers to ask for shift availability
e3: Organize volunteer availability into 4-hour shifts
e4: Maintain the shift roster as tentative while replies are still arriving

### claude-haiku-a | gm054
Original: Never send a solo volunteer to a flooded street—pair every driver with a spotter, and let the shift lead override a pairing if road conditions change suddenly.
Restated: Pair up drivers so each one has a spotter.
Points:
e1: Prohibit dispatching any solo volunteer to a flooded street
e2: Pair every dispatched driver with a designated spotter
e3: Allow the shift lead to override pairings if road conditions shift suddenly

### claude-haiku-a | gm055
Original: Every Friday, find new donations from the past week, pull out the top 10 gifts and any first-time donors who gave a generous amount, and assign them handwritten thank-you cards from board members.
Restated: Every Friday, take the 10 largest new donations from the past week plus first-time donors, and hand the board members thank-you cards for them.
Points:
e1: Review newly received donations every Friday for the past week
e2: Pull the top 10 donations by gift size
e3: Define what threshold counts as a generous first-time gift
e4: Assign handwritten thank-you cards to board members

### claude-haiku-a | gm056
Original: Check whether a donor's total giving this year is higher or lower than last year before drafting the note, so our board members thank loyal supporters appropriately.
Restated: Compare this year's giving to last year's: if it's up, send a loyal supporter thanks, otherwise a standard thanks.
Points:
e1: Compare each donor's year-to-date giving against their prior-year total
e2: Check the year-over-year giving comparison before drafting the thank-you note
e3: Check giving history so board members recognize loyal supporters appropriately

### claude-haiku-a | gm057
Original: As lab results come in from the reference lab, sort urgent abnormal values to the top, route them straight to the ordering doctor first, and hold routine normal labs for our afternoon patient calls.
Restated: Order lab results with urgent abnormal ones first and text each to the ordering doctor, holding routine normal results for the afternoon patient calls.
Points:
e1: Process lab results as they arrive from the reference lab
e2: Sort urgent abnormal results to the top of the queue
e3: Route urgent abnormal results to the doctor first and hold normal labs for afternoon calls
e4: Route urgent labs to the ordering doctor

### claude-haiku-a | gm058
Original: If the ordering doctor is off shift and hasn't reviewed an urgent result within two hours, escalate it to the on-call physician so nothing waits overnight.
Restated: If the ordering doctor is off shift and an urgent result isn't reviewed within 2 hours, text the on-call physician; otherwise wait.
Points:
e1: Detect when the ordering doctor is off shift and has not reviewed an urgent lab
e2: Escalate if review has not happened within two hours
e3: Escalate to the on-call physician as the fallback reviewer
e4: Escalate promptly so urgent abnormal labs never wait overnight

### claude-haiku-a | gm059
Original: When calling a patient with follow-up instructions, try up to three times over two days; if they still don't answer, send a certified letter and note that delivery is unconfirmed.
Restated: Phone the patient with follow-up instructions, up to 3 tries over 2 days, and if the patient never answers, send a certified letter with unconfirmed delivery.
Points:
e1: Attempt phone contact up to three times before changing channels
e2: Spread the three call attempts across two days
e3: Send a certified letter when phone outreach fails
e4: Record delivery status as unconfirmed until certified mail receipt is verified

### claude-haiku-a | gm060
Original: If the lab later issues a corrected report, keep the original result visible in the chart alongside the amendment and alert the doctor immediately about what changed.
Restated: Put the original result together with the amendment and text the ordering doctor what changed.
Points:
e1: Keep the original lab result visible alongside any later corrected report
e2: Highlight specifically what values changed in the amended report
e3: Alert the doctor immediately when a corrected lab report arrives

### claude-haiku-a | gm061
Original: Two days after each knee-rehab visit, text the patient to ask how their pain level compares to their session baseline and whether they've done their stretches.
Restated: Two days after the visit, text the patient asking about their pain level compared to the session baseline and whether stretches are done.
Points:
e1: Trigger a patient check-in text two days after each knee-rehab visit
e2: Text the patient asking about current pain and stretch completion
e3: Compare reported pain level against the patient's session baseline

### claude-haiku-a | gm062
Original: If they report sharp swelling or pain jumping by more than 3 points, flag me before their next appointment so I can adjust their plan instead of letting them push through it.
Restated: If swelling is sharp or the pain jump is more than 3, text the physician to flag it before the next appointment; otherwise continue the plan.
Points:
e1: Flag patients reporting sharp swelling or a pain jump of more than 3 points
e2: Clarify what wording from patients counts as sharp swelling
e3: Route pain-spike flags directly to the physical therapist before the next visit
e4: Review spikes early so the therapist can adjust the plan instead of letting the patient push through

### claude-haiku-a | gm063
Original: Don't pause their regular check-in reminders unless I approve it, even if they skip answering once—just default to nudging them again the next evening.
Restated: Pause reminders only if the physician approves, otherwise keep them, and follow up a day after a missed check-in.
Points:
e1: Require therapist approval before pausing a patient's regular check-in reminders
e2: Default to keeping check-in reminders active even after one skipped reply
e3: Re-nudge a non-responding patient the next evening

### claude-haiku-a | gm064
Original: Five days before a patient's monthly refill bundle is due, check their insurance coverage and our shelf stock at the same time, and only queue the fill if both clear.
Restated: When insurance coverage and shelf stock are both clear, queue the fill 5 days ahead of the refill bundle being due; otherwise hold.
Points:
e1: Begin monthly refill-bundle checks five days before the due date
e2: Check insurance coverage and shelf stock in parallel and join before queueing
e3: Only queue the refill fill once both insurance and stock checks clear

### claude-haiku-a | gm065
Original: If a doctor's e-prescription conflicts with the discharge list from the hospital, treat the newer hospital discharge summary as provisional until my tech calls the prescriber to confirm.
Restated: Hold the discharge list as provisional until the prescriber is confirmed, and have the tech call the prescriber to confirm.
Points:
e1: Recognize conflicts between the doctor's e-prescription and the hospital discharge list
e2: Treat the newer hospital discharge summary as provisional rather than final
e3: Assign verification calling to the pharmacy technician
e4: Have the technician call the prescriber to confirm the right medication list

### claude-haiku-a | gm066
Original: Every month, find patients who are more than six months past their last cleaning, text the ones who prefer texts and mail postcards to everyone else, starting with patients whose insurance resets in December.
Restated: Every month, take patients more than 6 months since their last cleaning, send text-preferring ones a text reminder and the rest a postcard, with insurance-resetting-in-December patients first.
Points:
e1: Run the hygiene recall outreach every month
e2: Select patients more than six months past their last cleaning
e3: Text patients who prefer texts and mail postcards to everyone else
e4: Default to mailed postcards when text preference is not set, starting with December insurance resets

### claude-haiku-a | gm067
Original: When a same-day hygiene slot opens up, pull the top 5 flexible waitlist patients who live nearby and offer it one by one until someone grabs it.
Restated: Take 5 flexible nearby waitlist patients and text them that a same-day hygiene slot is open, until the slot is taken.
Points:
e1: Trigger waitlist filling whenever a same-day hygiene slot opens up
e2: Pull the top 5 flexible waitlist patients
e3: Define what counts as flexible and living nearby
e4: Offer the slot sequentially one by one until someone accepts

### claude-haiku-a | gm068
Original: At each morning visit, have the aide check the pillbox against the printed care sheet, record blood pressure and weight in pounds rounded to one decimal place, and flag any missed evening doses.
Restated: Every morning visit, check the pillbox matches the care sheet, round weight in pounds to one decimal, and list missed evening doses.
Points:
e1: Have the home health aide perform the morning pillbox and vitals check
e2: Check the pillbox against the printed care sheet before logging vitals and missed doses
e3: Record client weight in pounds rounded to one decimal place
e4: Flag any missed evening medication doses

### claude-haiku-a | gm069
Original: If a client's weight jumps by more than 3 pounds in two days compared to earlier this week, call the family caregiver and the visiting nurse right away so we catch fluid buildup early.
Restated: If weight is up more than 3 from earlier this week, phone both the family caregiver and the visiting nurse about the weight jump; otherwise no action.
Points:
e1: Detect a client weight increase of more than 3 pounds compared to earlier in the week
e2: Evaluate the weight jump specifically across a two-day span
e3: Call both the family caregiver and the visiting nurse right away
e4: Alert immediately so the team catches fluid buildup early

### claude-haiku-a | gm070
Original: Eight weeks after a whole-blood donor's last successful donation, invite them to book at the next neighborhood drive, unless they were deferred for low iron—in that case wait until the nurse clears them.
Restated: Invite donors 56 days after their last donation to the next neighborhood drive, unless deferred for low iron, until the nurse clears them.
Points:
e1: Wait eight weeks after a donor's last successful whole-blood donation before inviting them
e2: Invite eligible donors to book at the next neighborhood blood drive
e3: Exclude donors deferred for low iron from automatic invitations
e4: Gate re-inviting deferred donors on clearance from a nurse

### claude-haiku-a | gm071
Original: If we need to cancel a drive because of snow, roll back every confirmed appointment cleanly, notify donors right away, and offer them first pick at the rescheduled date.
Restated: If the drive is cancelled for snow, undo every confirmed appointment and text donors that the drive is cancelled with first pick at the rescheduled date.
Points:
e1: Trigger snow-cancellation handling when a blood drive must be called off
e2: Roll back every confirmed appointment cleanly without leaving stale bookings
e3: Notify affected donors right away and offer first pick at the rescheduled drive

### claude-haiku-a | gm072
Original: Twice a day at 8 AM and 4 PM, log the vaccine fridge temperature in Celsius from the digital probe—not the door dial—and alert the clinic manager immediately if it drifts outside 2 to 8 degrees.
Restated: At 8 AM and 4 PM log the vaccine fridge temperature in Celsius from the digital probe, and text the clinic manager if it's under 2 or over 8.
Points:
e1: Log vaccine fridge temperature twice daily at 8 AM and 4 PM
e2: Record temperature specifically in degrees Celsius
e3: Use the digital probe reading rather than the door dial as the authoritative source
e4: Alert the clinic manager immediately if temperature drifts outside 2 to 8 degrees

### claude-haiku-a | gm073
Original: If there's an out-of-range reading, quarantine the vaccines as uncertain until the state health department advises whether the batch is still usable, rather than throwing them out prematurely.
Restated: If the health department hasn't given advice, quarantine the vaccine batch as uncertain.
Points:
e1: Quarantine vaccines whenever an out-of-range temperature reading occurs
e2: Mark quarantined vaccine batches as uncertain usability rather than spoiled
e3: Wait for state health department guidance before deciding disposal or use
e4: Quarantine instead of discarding so usable vaccines are not thrown out prematurely

### claude-haiku-a | gm074
Original: Every Tuesday night, ping the group chat to check who can make Sunday's game; if at least 4 of our 5 players confirm by Thursday noon, lock in the session, otherwise fall back to a board game night.
Restated: Every Tuesday night, text the group chat asking who can make Sunday's game; if at least 4 confirm by Thursday noon, lock in the session, otherwise board game night.
Points:
e1: Ping the tabletop group chat every Tuesday night for Sunday attendance
e2: Ask players in the group chat to confirm attendance
e3: Require at least 4 of 5 player confirmations by Thursday noon
e4: Fall back to a board game night if quorum is not met

### claude-haiku-a | gm075
Original: When we split treasure after a dungeon, divide gold coins evenly and round down to whole gold pieces, putting the leftover copper into the party fund so nobody argues over pennies.
Restated: Split the gold coins among the players.
Points:
e1: Divide gold evenly and round each player's share down to whole gold pieces
e2: Route leftover copper change into the shared party fund by default
e3: Put remainder into the party fund so players do not argue over pennies

### claude-haiku-a | gm076
Original: Track who holds each magic item using my GM notebook as the tiebreaker if players' character sheets disagree, and mark unappraised items as rough guesses until the wizard identifies them.
Restated: Group magic items by holder, use the character sheets when they agree or else the GM notebook, and mark unappraised items as unsure.
Points:
e1: Use the GM notebook as the tiebreaker when player character sheets disagree on item ownership
e2: Mark unappraised magic items as rough guesses until identified
e3: Wait for the party wizard to identify unappraised items

### claude-haiku-a | gm077
Original: If we retcon a bad combat ruling at the start of the next session, let me roll back everyone's hit points and spell slots to the end of the previous night cleanly.
Restated: Restore hit points and spell slots to how they were at the end of the previous night for each player.
Points:
e1: Allow rollback when the group agrees to retcon a bad combat ruling at the next session
e2: Restore every character's hit points and spell slots cleanly to the end of the prior session

### claude-haiku-a | gm078
Original: Close registration 15 minutes before Round 1, run all four tables at the same time for 45 minutes, and don't post Round 2 pairings until every table turns in its signed score slip.
Restated: Close registration 15 minutes before Round 1, run the four tables for 45 minutes each, then post the Round 2 pairings.
Points:
e1: Close registration 15 minutes before Round 1 and cap round play at 45 minutes
e2: Run all four tournament tables in parallel and join when every table finishes
e3: Require a signed score slip from every table before advancing
e4: Post Round 2 pairings only after all Round 1 signed slips are collected

### claude-haiku-a | gm079
Original: Rank players by total wins first and point margin second, and advance the top 8 to the knockout bracket—if there's still a tie for 8th, use head-to-head results as the fallback.
Restated: Rank players by total wins then point margin and take the top 8.
Points:
e1: Rank players by total wins first, point margin second, and advance the top 8
e2: Use head-to-head results as the tiebreaker fallback for 8th place

### claude-haiku-a | gm080
Original: If a player reports a scoring mistake before the next round starts, let the head judge fix the slip and recalculate the standings while keeping a record of the original score.
Restated: If a score error is reported before the next round starts, combine the original and corrected scores, then recalculate the standings.
Points:
e1: Allow score corrections only if reported before the next round starts
e2: Restrict score-slip fixes to the head judge
e3: Recalculate standings after a fix while preserving a record of the original score

### claude-haiku-a | gm081
Original: After Thursday night bowling, compute each bowler's handicap as 90% of the difference between 220 and their season average, rounded down to a whole pin, and show how much each bowler's average moved since last week.
Restated: Compute 220 minus the season average times 0.9, rounded down to a whole number, and the difference between this week's and last week's average.
Points:
e1: Recompute bowling handicaps after Thursday night league play
e2: Calculate handicap as 90% of (220 minus season average) rounded down to a whole pin
e3: Display how much each bowler's average changed since the previous week

### claude-haiku-a | gm082
Original: For brand-new subs who don't have nine games yet, use a provisional average from their first night and mark their scores tentative until the league president checks them.
Restated: If a bowler has fewer than 9 games, use the first score instead of an average and keep the scores tentative until the league president checks.
Points:
e1: Apply provisional rules to brand-new substitutes with fewer than nine games bowled
e2: Assign a provisional first-night average and mark scores tentative
e3: Keep substitute scores tentative until checked by the league president

### claude-haiku-a | gm083
Original: Every Monday, invite raiders who signed up by Sunday midnight, prioritizing people who sat on the bench last week so everyone gets fair playtime, and fill missing healer spots before extra damage dealers.
Restated: Every Monday, take raiders who signed up by Sunday midnight, with last week's benched players first, then healers before damage dealers.
Points:
e1: Send raid invitations every Monday
e2: Include only raiders who signed up by Sunday midnight
e3: Prioritize previously benched players and fill healer slots before extra damage dealers
e4: Rotate benched players in first so everyone gets fair playtime

### claude-haiku-a | gm084
Original: If someone hasn't confirmed 30 minutes before raid start, ping them twice five minutes apart before pulling in a standby player from the guild list.
Restated: 30 minutes before the raid starts, text each player to confirm, up to 2 tries; if they don't confirm, hand the spot to a standby player from the guild list.
Points:
e1: Check confirmation status 30 minutes before raid start
e2: Ping unconfirmed players twice, five minutes apart
e3: Send direct pings to unconfirmed raiders
e4: Pull a standby player from the guild list as fallback if pings go unanswered

### claude-haiku-a | gm085
Original: Every Wednesday, assign a center referee and two assistant referees to every Saturday match, making sure no teen ref is assigned to their own sibling's team or a game above their certification level.
Restated: Every Wednesday, take teen referees who aren't on their sibling's team and not above their certification level, and assign them each Saturday match as center referee and two assistants.
Points:
e1: Assign Saturday match referees every Wednesday
e2: Assign one center referee and two assistant referees per match
e3: Prevent assigning teen refs to a sibling's team or a match above their certification level

### claude-haiku-a | gm086
Original: If a field gets rained out on Saturday morning, notify both coaches and all three refs at once, and mark those matches as needing makeup dates rather than forfeits.
Restated: Text both coaches and three refs that the field was rained out Saturday morning.
Points:
e1: Trigger rainout handling if a field closes on Saturday morning
e2: Notify both coaches and all three referees simultaneously on a rainout
e3: Mark rained-out matches as needing makeup dates rather than finalized forfeits

### claude-haiku-a | gm087
Original: After three swiss rounds, award booster packs to the top 4 finishers and anyone who went undefeated, rounding store-credit conversions to the nearest 50 cents.
Restated: Give booster packs to the top 4 players by points and the undefeated players.
Points:
e1: Award prizes only after all three swiss rounds finish
e2: Award booster packs to the top 4 finishers plus any undefeated player
e3: Round store-credit conversions to the nearest 50 cents

### claude-haiku-a | gm088
Original: Keep casual players paired gently in the first round if possible, and let players undo a mistaken drop from the event if they tell me before the next round pairs.
Restated: Pair up players casual with casual where possible, and if a drop is reported before the next round pairs, undo the drop.
Points:
e1: Settle what counts as a casual player and a gentle first-round pairing
e2: Allow undoing a drop only if the player asks before the next round pairs
e3: Reverse a mistaken player drop cleanly so they re-enter pairings

### claude-haiku-a | gm089
Original: Between each round, tally answer sheets in order, double the score on each team's chosen joker round, and read out the top 3 teams so the room stays competitive.
Restated: Order the answer sheets by when they were received, double the score for a team's joker round, and read out the top 3 teams.
Points:
e1: Tally trivia answer sheets in round order between rounds
e2: Double the points on each team's selected joker round
e3: Announce the top 3 teams on the leaderboard
e4: Read out the top 3 teams specifically to keep the room competitive

### claude-haiku-a | gm090
Original: If a team writes an answer that's close enough to debate, hold their point as provisional while I check my reference card—and my answer sheet beats Wikipedia if a table argues.
Restated: If an answer is close enough to debate, hold the point and check the reference card.
Points:
e1: Judge whether a team's answer is close enough to debate
e2: Hold debated points as provisional while verifying
e3: Treat the host's reference answer sheet as authoritative over Wikipedia

### claude-haiku-a | gm091
Original: Before band camp starts, check out one uniform and one school-owned instrument per student, have a parent co-sign the care agreement, and don't issue marching shoes until the student's sizing is verified.
Restated: Check out one uniform and one school instrument to each student, and hold marching shoes until sizing is verified.
Points:
e1: Complete uniform and instrument checkout before band camp starts
e2: Require a parent co-signature on the care agreement and verified sizing before issuing shoes
e3: Assign care-agreement co-signing to a parent

### claude-haiku-a | gm092
Original: If a horn comes back dented after a Friday game, log it for the repair shop first and issue a loaner from the backup rack so the student doesn't miss Monday rehearsal.
Restated: If a horn got dented after Friday's game, hand it to the repair shop and give the student a loaner from the backup rack.
Points:
e1: Trigger repair-and-loaner handling if a horn returns dented after a Friday game
e2: Log the damaged horn for the repair shop before issuing a replacement
e3: Issue a loaner instrument from the backup rack as the fallback
e4: Provide a loaner promptly so the student does not miss Monday rehearsal

### claude-haiku-a | gm093
Original: Track uniform dry-cleaning batches by garment tag rather than student name in case kids swap jackets, and remind section leaders every Thursday to collect missing plumes.
Restated: Group uniform dry-cleaning batches by garment tag, and every Thursday text the section leaders to collect missing plumes.
Points:
e1: Track dry-cleaning batches by garment tag ID rather than student name
e2: Send plume-collection reminders every Thursday
e3: Assign missing-plume collection to section leaders
e4: Remind section leaders weekly to gather missing plumes

### claude-haiku-a | gm094
Original: At the end of the season, compare returned gear against the August checkout sheet and flag anything worn out or missing before releasing senior clearance forms.
Restated: Find gear on the August checkout sheet that wasn't returned plus returned gear that's worn out, then release the senior clearance forms.
Points:
e1: Compare end-of-season returned gear against the August checkout sheet
e2: Define what degree of wear counts as worn out versus normal use
e3: Hold senior clearance forms until missing or worn-out gear is resolved

### claude-haiku-a | gm095
Original: Six weeks before each wedding, ask the couple for their processional song choices and confirm whether they want outdoor amplification; if they haven't replied in ten days, follow up once a week.
Restated: Six weeks before the wedding, ask the couple for processional song choices and outdoor amplification; if they don't reply within 10 days, follow up by text every week.
Points:
e1: Send song and amplification questions six weeks before each wedding, waiting ten days for a reply
e2: Ask the couple for processional songs and outdoor amplification preference
e3: Follow up once a week if the couple has not replied after ten days

### claude-haiku-a | gm096
Original: Have our arranger transcribe any custom pop song while our cellist checks the venue's shade and power setup, and lock the gig sheet only when both are done.
Restated: Transcribe the custom pop song and check the venue's shade and power setup at the same time, then lock the gig sheet.
Points:
e1: Run custom song transcription and venue shade-and-power checks in parallel, joining when both finish
e2: Assign transcription to the arranger and venue logistics checks to the cellist
e3: Lock the gig sheet only after both parallel tasks are complete

### claude-haiku-a | gm097
Original: If the couple changes their aisle song in the final week, keep the previous setlist version handy in case they change their mind back at rehearsal, and default to our classic Pachelbel arrangement if the new sheet music isn't ready.
Restated: Save the setlist as it was before the change, and use the new sheet music for the aisle song if it's ready, otherwise the Pachelbel classic arrangement.
Points:
e1: Apply late-change handling during the final week before the wedding
e2: Retain the previous setlist version in case the couple reverts at rehearsal
e3: Default to the classic Pachelbel arrangement if custom sheet music is not ready

### claude-haiku-a | gm098
Original: Track weekly rehearsal attendance by voice part, and two weeks before the concert check who missed more than three rehearsals so section leaders can run catch-up sessions with them.
Restated: Group rehearsal attendance by voice part, find singers who missed more than 3 rehearsals, and set up catch-up sessions with section leaders 2 weeks before the concert.
Points:
e1: Track choir rehearsal attendance weekly by voice part
e2: Run the missed-rehearsal check two weeks before the concert
e3: Identify singers who missed more than three rehearsals
e4: Assign catch-up rehearsal sessions to section leaders

### claude-haiku-a | gm099
Original: Mark singers who said they might travel on concert weekend as tentative so I know whether our tenor section is actually thin before recruiting a ringer.
Restated: Hold singers who might travel on concert weekend as tentative, and count the tenors who are traveling.
Points:
e1: Mark singers who might travel on concert weekend as tentative
e2: Define how few singers make the tenor section actually thin
e3: Track tentative attendance specifically to decide whether to recruit a ringer

### claude-haiku-a | gm100
Original: Hold a studio booking as tentative until the band pays a 50% deposit within 48 hours; if they miss the deposit window, release the room and notify the next artist who asked for that weekend.
Restated: Hold the studio booking as tentative unless a 50 percent deposit comes in within 48 hours; if it doesn't, undo the booking and email the next artist who asked for that weekend that the room is available.
Points:
e1: Hold new studio bookings as tentative until deposit payment
e2: Require the 50% deposit within 48 hours
e3: Confirm the studio booking only once the 50% deposit clears
e4: Notify the next inquiring artist if the room is released for non-payment

### claude-haiku-a | gm101
Original: Bill studio time rounded up to the nearest half-hour, and keep numbered mix versions every time the band requests tweaks so we can always go back to an earlier vocal balance.
Restated: Save a numbered mix version for each tweak request.
Points:
e1: Bill studio session time rounded up to the nearest half-hour
e2: Save numbered mix versions for every round of band tweak requests
e3: Preserve mix versions so the engineer can revert to an earlier vocal balance

### claude-haiku-a | gm102
Original: Every Sunday evening, text parents a reminder of the week's lesson times; if a family cancels at least 24 hours ahead, grant a makeup credit valid for 60 days, otherwise charge the regular lesson.
Restated: Every Sunday evening text parents the week's lesson times, and if a cancellation is at least 24 hours ahead give a makeup credit lasting 60 days, otherwise charge the regular lesson.
Points:
e1: Send weekly lesson reminders every Sunday evening
e2: Text parents the upcoming week's lesson times
e3: Require 24-hour advance cancellation notice and expire makeup credits after 60 days
e4: Grant a makeup credit for timely cancellations and charge the regular fee otherwise

### claude-haiku-a | gm103
Original: Skip the strict 24-hour rule when a child wakes up sick, and compare each student's practice minutes this week against last week before picking recital pieces.
Restated: If the child is sick, skip the 24-hour rule, otherwise apply it, and compute this week's practice minutes minus last week's.
Points:
e1: Waive the strict 24-hour cancellation rule when a child wakes up sick
e2: Compare each student's practice minutes this week against last week
e3: Review weekly practice progress before selecting recital pieces

### claude-haiku-a | gm104
Original: Schedule load-in at 5 PM, run soundcheck from headliner down to opener in reverse order, and don't open the front doors until both the sound engineer and the door manager give the thumbs-up.
Restated: Load in by 5 PM, order the bands headliner to opener, and open the front doors when both the sound engineer and door manager give a thumbs up.
Points:
e1: Schedule band load-in at 5 PM
e2: Run soundcheck in reverse bill order from headliner down to opener
e3: Wait for both the sound engineer and the door manager in parallel
e4: Gate opening front doors on thumbs-up from both leads

### claude-haiku-a | gm105
Original: At midnight, settle band payouts using the ticket scanner count first and the cash drawer tally only for walk-ups, rounding each band's split to the nearest whole dollar.
Restated: Settle band payouts by midnight, using the cash drawer tally for walk-ups, and round the band split to whole dollars.
Points:
e1: Settle band payouts at midnight
e2: Use the ticket scanner count as primary and the cash drawer tally only for walk-ups
e3: Round each band's payout split to the nearest whole dollar

### claude-haiku-a | gm106
Original: Every Monday morning, tally DJ play logs from the past seven days, rank the top 30 albums to submit to the college chart, and highlight the biggest climbers compared to last week.
Restated: Every Monday morning, count DJ play logs from the past 7 days by album, take the top 30 by play count, and compare this week's with last week's.
Points:
e1: Tally DJ play logs every Monday morning
e2: Aggregate play logs covering the past seven days
e3: Rank the top 30 albums for college chart submission
e4: Highlight the biggest chart climbers compared to the previous week

### claude-haiku-a | gm107
Original: Exclude any track marked explicit during daytime hours, and if a DJ forgot to log a set in the booth binder, treat the streaming log as the fallback source.
Restated: Keep tracks that aren't both explicit and played in the daytime, and use the streaming log if the booth binder entry is missing, otherwise the booth binder.
Points:
e1: Exclude tracks marked explicit during daytime broadcast hours
e2: Fall back to the streaming log when a DJ forgets to log a set in the booth binder
e3: Prefer the booth binder over the streaming log when both exist

### claude-haiku-a | gm108
Original: Every morning at 6:30 AM, water the raised beds for 20 minutes unless my backyard rain gauge measured more than half an inch of rain in the last 24 hours—trust the gauge over the weather app.
Restated: Every morning at 6:30 AM, skip watering if the rain gauge read more than half an inch in the last 24 hours, otherwise water the raised beds for 20 minutes.
Points:
e1: Run the raised-bed watering routine every morning at 6:30 AM
e2: Water for 20 minutes and check rainfall over the previous 24 hours
e3: Skip watering if measured rainfall exceeded half an inch
e4: Trust the backyard rain gauge over the weather app for rainfall totals

### claude-haiku-a | gm109
Original: During heat waves when it's super hot, add an evening misting for the lettuce seedlings and remind me to pull the shade cloth over them before lunch.
Restated: If it's super hot, do evening misting for lettuce seedlings and remind me to pull the shade cloth over the seedlings before lunch.
Points:
e1: Settle what temperature threshold counts as super hot during a heat wave
e2: Add an evening misting for lettuce seedlings only during heat waves
e3: Remind the gardener to pull shade cloth over seedlings
e4: Deliver the shade-cloth reminder before lunch

### claude-haiku-a | gm110
Original: Count back six weeks from our average last frost date to start tomato seeds indoors, keeping the planting-out date tentative until the ten-day forecast looks safe.
Restated: Start 42 days before the average last frost date, keeping the planting-out date tentative unless the ten-day forecast is safe.
Points:
e1: Count backward six weeks from the average last frost date to schedule indoor seed starting
e2: Keep the outdoor planting date tentative until the ten-day forecast looks safe
e3: Start tomato seeds indoors first before moving to outdoor planting

### claude-haiku-a | gm111
Original: Log weekly harvest weights in ounces and compare this summer's tomato yield against last year's so I know which varieties are actually worth planting again.
Restated: Subtract last year's tomato yield from this summer's and rank the varieties by yield.
Points:
e1: Log weekly harvest weights in ounces
e2: Compare this summer's tomato yield against last year's yield
e3: Track year-over-year yield to decide which varieties are worth planting again

### claude-haiku-a | gm112
Original: On the first of every month, split the electric, gas, and internet bills evenly across all four roommates rounded up to the nearest cent, and text everyone what they owe Alex.
Restated: On the first of the month, split the electric, gas, and internet bills in cents among the roommates and text each roommate the amount owed to Alex.
Points:
e1: Run the shared utility bill split on the first of every month
e2: Split electric, gas, and internet bills evenly across four roommates rounded up to the nearest cent
e3: Text every roommate their calculated share
e4: Name Alex as the payee everyone owes

### claude-haiku-a | gm113
Original: Rotate kitchen deep-cleaning every Sunday among whoever is home that weekend; if someone is out of town, skip them this week and put them first in line next Sunday.
Restated: Every Sunday, hand kitchen deep-cleaning to the next roommate at home that weekend after the last cleaner.
Points:
e1: Rotate kitchen deep-cleaning duty every Sunday
e2: Skip any roommate who is out of town that weekend
e3: Place a skipped roommate first in line for the following Sunday's rotation

### claude-haiku-a | gm114
Original: If a roommate hasn't paid their utility share after five days, nudge them gently every two days—and if someone accidentally logs a grocery receipt twice, let them undo it cleanly without messing up everyone's totals.
Restated: Every 2 days, text a gentle nudge about the utility share until it's paid, and undo the duplicate grocery receipt.
Points:
e1: Wait five days before nudging an unpaid utility share
e2: Repeat payment nudges every two days until paid
e3: Keep utility payment reminders gentle in tone
e4: Allow undoing a duplicate grocery receipt entry cleanly without corrupting shared totals

### claude-haiku-a | gm115
Original: Every Thursday night, check what's left in the fridge first, plan five quick weeknight dinners around what needs to be used up, and text my partner the grocery list before Friday's store run.
Restated: Every Thursday night, check what's left in the fridge and plan five weeknight dinners, and text my partner the grocery list a day before the Friday store run.
Points:
e1: Check leftover fridge ingredients first before planning weeknight dinners
e2: Clarify what counts as a quick weeknight dinner
e3: Text the finished grocery list to the partner
e4: Send the grocery list before Friday's store run

### claude-haiku-a | gm116
Original: Keep peanut-free snacks on the default list for school lunches, and don't add expensive specialty ingredients unless both of us agree it's for a weekend meal.
Restated: Keep snacks that are peanut-free, and hold specialty ingredients for a weekend meal only unless both of us agree.
Points:
e1: Include peanut-free school-lunch snacks on the grocery list by default
e2: Allow expensive specialty ingredients only for weekend meals
e3: Require mutual agreement from both partners before adding specialty ingredients

### claude-haiku-a | gm117
Original: Collect at least three written bids for the kitchen cabinets, rank them by total cost after checking whether demolition and haul-away are included, and hold off hiring anyone until our references call back.
Restated: Require at least 3 bids, rank them by total cost after checking demolition and haul-away, and hold the hire until references have called back.
Points:
e1: Collect at least three written bids and rank them by total cost
e2: Verify whether demolition and haul-away are included before comparing totals
e3: Hold off hiring any contractor until references call back
e4: Rank complete bids first and complete reference checks before signing

### claude-haiku-a | gm118
Original: Wait for both the plumber's rough-in inspection and the electrician's permit sign-off before letting the drywall crew close the walls, because tearing it back open would cost a fortune.
Restated: Have the plumber rough-in inspection and electrician permit sign-off done together and wait for both, then let the drywall crew close the walls.
Points:
e1: Wait for both the plumber's rough-in inspection and the electrician's permit sign-off in parallel
e2: Block drywall wall-closing until both trade sign-offs pass
e3: Track separate inspection ownership for the plumber, electrician, and drywall crew
e4: Gate drywall closure because reopening finished walls would cost a fortune

### claude-haiku-a | gm119
Original: Twice a year in April and October, schedule gutter cleaning, furnace filter swaps, and smoke detector battery checks, splitting the visits between me and my brother so Dad doesn't climb any ladders.
Restated: In April and October, do gutter cleaning, a furnace filter swap, and smoke detector battery check.
Points:
e1: Schedule seasonal home maintenance twice a year in April and October
e2: Split maintenance visits between the adult child and brother
e3: Coordinate family visits specifically so Dad never climbs a ladder

### claude-haiku-a | gm120
Original: If the handyman doesn't confirm our appointment within three days, retry once and then fall back to our neighborhood backup guy, and text Dad the evening before so he expects someone at the door.
Restated: Wait 3 days for the handyman's confirmation, then text once to confirm; if not confirmed, go to the next on the backup list, and text Dad a day before that someone is coming to the door.
Points:
e1: Wait up to three days for the primary handyman to confirm
e2: Retry contacting the handyman once before switching
e3: Fall back to the neighborhood backup handyman if unconfirmed
e4: Text Dad the evening before the visit so he expects someone at the door

### claude-haiku-a | gm121
Original: One week before we fly out, confirm our cat sitter's keys and feeding schedule while my spouse pauses the mail and checks everyone's passports, and remind us two nights before to charge all the travel gear.
Restated: Seven days before the flight, confirm the cat sitter's keys and feeding schedule, have my spouse pause the mail and check passports, and text us 2 days before to charge travel gear.
Points:
e1: Trigger trip prep one week before departure and gear-charging reminder two nights before
e2: Confirm cat sitter logistics in parallel with spouse pausing mail and checking passports
e3: Assign mail pause and passport checks to the spouse
e4: Send a reminder two nights before to charge travel gear

### claude-haiku-a | gm122
Original: If our flight time shifts, update the airport shuttle pickup first and hold the sitter's return date as tentative until the airline sends a confirmed itinerary.
Restated: Update the airport shuttle pickup, and hold the sitter return date as tentative until the itinerary is confirmed.
Points:
e1: Trigger itinerary updates whenever the flight time shifts
e2: Update airport shuttle pickup first before finalizing sitter return dates
e3: Hold the cat sitter's return date as tentative until the airline confirms the itinerary

### claude-haiku-a | gm123
Original: Remind me to book an oil change every 5,000 miles or every six months, whichever comes first, using the car's odometer reading rather than my trip-tracking app estimate.
Restated: If it's been more than 5000 miles or 182 days since the last oil change, text me to book an oil change; otherwise wait.
Points:
e1: Trigger an oil-change reminder at 5,000 miles or six months, whichever comes first
e2: Use six months as the maximum calendar interval between oil changes
e3: Use the car's odometer reading rather than the trip-tracking app estimate
e4: Remind the driver to book the oil change

### claude-haiku-a | gm124
Original: Compare my fuel efficiency in miles per gallon against my winter and summer averages, and flag any drop of more than 10% so I remember to check tire pressure or air filters before a road trip.
Restated: Compare this month's mpg with the average of the winter and summer averages, and if it's under 90% of that, text me to check tire pressure and air filters before the road trip.
Points:
e1: Measure fuel efficiency in miles per gallon
e2: Compare current mpg against seasonal winter and summer averages
e3: Flag any efficiency drop exceeding 10%
e4: Flag drops so the driver checks tire pressure or air filters before a road trip

### claude-haiku-b | gm001
Original: Every morning at 5 AM, cut off wholesale cafe orders, group them by delivery route, round sourdough loaves up to full trays of 12, and text the lead baker the bake sheet.
Restated: Every morning at 5 AM, group the wholesale cafe orders by delivery route and text the lead baker the bake sheet.
Points:
e1: Cut off wholesale cafe orders every morning at 5 AM
e2: Round sourdough loaf quantities up to full trays of 12
e3: Text the finished bake sheet to the lead baker

### claude-haiku-b | gm002
Original: If a regular cafe calls in late after 5 AM, add their order only if the oven schedule hasn't locked and the head baker approves; otherwise bump them to tomorrow's first truck.
Restated: If the oven schedule isn't locked, ask the head baker to approve the late order, and if both hold add the order, otherwise bump it to tomorrow's first truck.
Points:
e1: Allow late orders after 5 AM only for regular cafes when the oven schedule is still unlocked
e2: Require head baker approval before adding a late order
e3: Fall back to bumping unapproved or too-late orders onto tomorrow's first truck

### claude-haiku-b | gm003
Original: Keep yesterday's bake counts alongside today's so I can spot sudden jumps, and flag any order more than 40% higher than usual because cafes sometimes mistype a zero.
Restated: Put together yesterday's and today's bake counts, multiply the usual order by 1.4, and if today's order is more than that, keep those orders and act on them.
Points:
e1: Display yesterday's bake counts alongside today's to spot sudden jumps
e2: Flag any order exceeding 40% above the cafe's usual volume
e3: Flag anomalies specifically to catch mistyped zeros before baking

### claude-haiku-b | gm004
Original: If we cancel a late add-on after printing the sheet, don't erase it—keep the earlier sheet version and send the driver a quick correction text so nothing gets misloaded.
Restated: Undo the late add-on and text the driver a correction that the late add-on was cancelled.
Points:
e1: Keep the previously printed bake sheet version intact instead of erasing canceled add-ons
e2: Send the delivery driver a quick correction text for the cancellation
e3: Send the correction so the driver does not misload the truck

### claude-haiku-b | gm005
Original: At the end of each month, find the 15 slowest-moving lawn and garden items that have sat for over 60 days and mark them down 25%, rounded down to the nearest 99 cents.
Restated: Every month end, take lawn and garden items that have sat over 60 days and mark their prices down to 75%.
Points:
e1: Run the clearance check at the end of every month
e2: Select the 15 slowest-moving lawn and garden items
e3: Restrict selection to items that have sat unsold for over 60 days
e4: Mark prices down 25% and round down to the nearest 99 cents

### claude-haiku-b | gm006
Original: Skip anything from our local nursery supplier even if it's slow, and trust our handwritten receiving binder over the register system when the stock counts disagree.
Restated: Skip stock items from the local nursery supplier, and if the register count and binder count differ, use the register count or the binder count.
Points:
e1: Exclude items from the local nursery supplier even when slow-moving
e2: Trust the handwritten receiving binder over the register system when stock counts conflict

### claude-haiku-b | gm007
Original: Don't print the clearance shelf tags until my floor supervisor looks over the list and signs off, because we've accidentally discounted special customer holds before.
Restated: Ask the floor supervisor to sign off on the clearance list, and hold printing the clearance shelf tags until they've signed off.
Points:
e1: Gate clearance shelf-tag printing on sign-off from the floor supervisor
e2: Assign review ownership of the clearance list to the floor supervisor
e3: Require review to prevent accidentally discounting special customer holds

### claude-haiku-b | gm008
Original: Once a customer approves the repair estimate, order the parts and reserve a lift bay at the same time, and only move the car onto the active board after both the parts arrive and a mechanic is free.
Restated: Order the parts and reserve a lift bay together and wait for both; hold moving the car onto the active board until the parts have arrived and the mechanic is free.
Points:
e1: Wait for customer approval of the repair estimate before starting fulfillment
e2: Order parts and reserve a lift bay in parallel, joining only when both parts arrive and a mechanic is free
e3: Move the car onto the active board only after the parts and bay-mechanic readiness stage completes

### claude-haiku-b | gm009
Original: If a parts supplier doesn't confirm shipping within two hours, try our backup jobber; if nobody has the part today, call the customer before 3 PM to warn them it'll be an overnight stay.
Restated: Wait 2 hours for the supplier's shipping confirmation, and if it doesn't come in time, try the backup jobber.
Points:
e1: Wait up to two hours for the primary supplier to confirm shipping
e2: Fall back to calling the backup jobber if the primary supplier does not confirm in time
e3: Call the customer before 3 PM if no supplier has the part today to warn of an overnight stay

### claude-haiku-b | gm010
Original: Mark extended-warranty jobs as provisional until the warranty company sends an authorization number, and retry checking with them every morning for three days before escalating to the shop manager.
Restated: If the authorization number hasn't been received, hold the warranty job as provisional, try checking with the warranty company up to 3 times, then escalate to the shop manager.
Points:
e1: Mark extended-warranty jobs as provisional until an authorization number arrives
e2: Retry checking the warranty company every morning for up to three days
e3: Escalate unresolved warranty authorizations to the shop manager after three days

### claude-haiku-b | gm011
Original: Every Tuesday afternoon, gather customer special-order slips, check our main distributor first and fall back to the indie press catalog if it's out of stock, then email customers whose books won't arrive within two weeks.
Restated: If the main distributor has the book in stock order from them, otherwise from the indie press catalog; if arrival is more than 14 days out, email special-order customers a late-arrival notice, every Tuesday afternoon.
Points:
e1: Gather customer special-order slips every Tuesday afternoon
e2: Check the main distributor first and fall back to the indie press catalog when out of stock
e3: Identify books that will not arrive within two weeks
e4: Email customers whose special orders exceed the two-week arrival window

### claude-haiku-b | gm012
Original: Hold prepaid orders in the back cabinet under Maya's name, and if a customer hasn't picked up a book after 30 days, remind them twice a week apart before putting it back on the floor.
Restated: If the pickup date is more than 30 days from today, text a pickup reminder to the customers with prepaid orders.
Points:
e1: Assign holding of prepaid special orders in the back cabinet to Maya
e2: Wait 30 days without pickup before starting overdue reminders
e3: Send two pickup reminders spaced one week apart
e4: Remind customers before returning unclaimed books to the sales floor

### claude-haiku-b | gm013
Original: Every Friday at 4 PM, total each crew's hours rounded to the nearest quarter-hour, add any mulch or sod receipts from the truck envelopes, and draft invoices for commercial properties first.
Restated: Total the crew hours, add up the mulch and sod receipts from the truck envelopes, add them together, and draft invoices with commercial properties first, every Friday at 4 PM.
Points:
e1: Run weekly crew invoicing every Friday at 4 PM
e2: Round each crew's worked hours to the nearest quarter-hour
e3: Draft invoices for commercial properties before drafting residential ones

### claude-haiku-b | gm014
Original: If a property manager disputed a visit last week, hold their invoice out of the batch until I check the before-and-after photos so we don't sour the relationship.
Restated: If the property manager disputed a visit last week, hold sending the invoice batch and ask the owner to check the before-and-after photos.
Points:
e1: Exclude from the Friday batch any property manager who disputed a visit last week
e2: Hold disputed invoices until the owner reviews before-and-after photos
e3: Hold disputed billing specifically to avoid souring the client relationship

### claude-haiku-b | gm015
Original: Compare this month's whole-bean pounds ordered by each cafe against their three-month average, pick the top 5 accounts that dropped the most, and ask our sales rep to check in with them.
Restated: Subtract the three-month average from this month's whole-bean pounds, and ask the sales rep to check in with the top 5 accounts that dropped the most.
Points:
e1: Compare each cafe's current-month whole-bean pounds against its three-month average
e2: Pick the top 5 accounts with the largest downward drop
e3: Assign follow-up outreach on the top 5 dropped accounts to the sales rep
e4: Ask the sales rep to check in personally with those cafe accounts

### claude-haiku-b | gm016
Original: Ignore seasonal drops for cafes that told us they close for winter break, and treat any weirdly small order as a possible switch to another roaster rather than a confirmed cancellation.
Restated: Leave out cafes closed for winter break, and if an order size is weirdly small, flag a possible switch to another roaster, otherwise treat it as normal.
Points:
e1: Ignore seasonal order drops for cafes known to close for winter break
e2: Settle what counts as a weirdly small order before flagging it
e3: Treat flagged small orders as a possible switch to another roaster rather than a confirmed cancellation

### claude-haiku-b | gm017
Original: Two days before each grooming appointment, text the pet owner to confirm and verify their dog's rabies shot is current; if they don't reply within 24 hours, call them once before opening the slot to the waitlist.
Restated: Two days before the grooming appointment, text the pet owner to confirm and check the rabies shot; if there's no reply within 24 hours, phone to confirm, and then open the slot to the waitlist.
Points:
e1: Trigger appointment confirmation outreach two days before each grooming slot
e2: Text the pet owner to confirm attendance and current rabies vaccination
e3: Wait 24 hours for a text reply before escalating
e4: Follow up with one phone call before releasing an unconfirmed slot to the waitlist

### claude-haiku-b | gm018
Original: For big nervous dogs that need extra patience, assign them only to Carla and never double-book her afternoon, because rushing them stresses out the whole salon.
Restated: Take grooming bookings for big and nervous dogs and give them to groomer Carla.
Points:
e1: Define which dogs count as big nervous dogs needing extra patience
e2: Assign big nervous dogs exclusively to Carla
e3: Prevent double-booking Carla's afternoon when she has one of these dogs
e4: Avoid double-booking so rushing anxious dogs does not stress the whole salon

### claude-haiku-b | gm019
Original: When a rush flyer job comes in, have design check the bleed margins first, wait for the client to sign off on the proof, and only then send it to the press queue.
Restated: Ask design to check the bleed margins first, then ask the client to sign off on the proof, then send it to the press queue.
Points:
e1: Run design bleed-margin check first, then client proof sign-off, then press queue
e2: Have the design team own the bleed-margin check
e3: Block press queueing until the client signs off on the proof

### claude-haiku-b | gm020
Original: If the client asks for edits after approving the proof, save the previous proof as a numbered revision and recalculate the delivery promise based on current press availability rather than keeping the old deadline.
Restated: Save the previous proof as a numbered revision, ask the press for current availability, and recalculate the delivery promise from it.
Points:
e1: Save the previously approved proof as a numbered revision when post-approval edits arrive
e2: Trigger revision handling whenever a client requests changes after proof approval
e3: Recalculate the delivery deadline from current press availability instead of keeping the original promise

### claude-haiku-b | gm021
Original: Track every student's signed permission slip, medical form, and $15 bus fee separately, and don't mark a student cleared for the wetlands trip until all three are turned in.
Restated: Don't mark a student cleared for the wetlands trip until the permission slip and medical form are turned in and the $15 bus fee is paid.
Points:
e1: Track permission slip, medical form, and $15 bus fee independently and join all three before clearing a student
e2: Gate wetlands trip clearance until every required item is turned in

### claude-haiku-b | gm022
Original: Three days before the trip, send a reminder home to families missing any piece, unless the student is on the fee-waiver list from the counselor's office—in that case skip the payment reminder.
Restated: Three days before the trip, text reminders to families missing a form or fee, skipping students on the fee-waiver list.
Points:
e1: Send missing-item reminders three days before the trip
e2: Send reminders home to families with any incomplete requirement
e3: Skip the payment reminder for students on the fee-waiver list
e4: Source fee-waiver eligibility specifically from the counselor's office list

### claude-haiku-b | gm023
Original: If the school nurse says a student's allergy paperwork is still pending, keep them on the tentative bus roster rather than dropping them, so we don't leave a kid out by mistake.
Restated: If a student's allergy paperwork is pending, keep them on the tentative bus roster, otherwise drop them from it.
Points:
e1: Keep students with pending allergy paperwork on a tentative bus roster instead of dropping them
e2: Rely on the school nurse as the owner of allergy paperwork status
e3: Keep them tentative specifically to avoid mistakenly leaving a student behind

### claude-haiku-b | gm024
Original: On the morning of the trip, match the attendance office's absence sheet against my clipboard first, then hand the final headcount to the bus driver before we pull out.
Restated: Check the attendance absence sheet against the clipboard, then tell the bus driver the final headcount in person.
Points:
e1: Cross-check the attendance office's official absence sheet against the teacher's clipboard
e2: Complete the absence-sheet check first, then hand the final headcount to the bus driver before departure
e3: Deliver the final verified headcount to the bus driver

### claude-haiku-b | gm025
Original: Every Friday afternoon, pull students who missed three or more unexcused days in the past four weeks, rank them by most absences first, and assign the top 10 to our counselors for family outreach.
Restated: Every Friday afternoon, take students with 3 or more unexcused days in the past 4 weeks, rank them most absences first, and give the top 10 to the counselors.
Points:
e1: Run the truancy report every Friday afternoon
e2: Count unexcused absences occurring within the past four weeks
e3: Rank students by highest absence count and select the top 10
e4: Assign the top 10 students to school counselors for family outreach

### claude-haiku-b | gm026
Original: Compare each student's absences this month against last month so we can praise kids who improved, and don't count excused clinic visits even if a teacher forgot to update their homeroom sheet.
Restated: Ignore excused clinic visits, compare this month's absences with last month's, and if a student improved, send a praise note.
Points:
e1: Compare each student's absences this month against last month
e2: Track monthly improvement so staff can praise students who improved
e3: Exclude excused clinic visits from unexcused absence totals
e4: Honor clinic records over an un-updated teacher homeroom sheet

### claude-haiku-b | gm027
Original: If a counselor can't reach a parent on the first phone call, try twice more at different times of day before switching to a mailed letter home.
Restated: Call the parent at a different time of day, up to 3 tries, then send a mailed letter home.
Points:
e1: Retry reaching a parent by phone two more times at different times of day after a failed first call
e2: Fall back to mailing a letter home if all phone attempts fail
e3: Attempt personal phone outreach to parents before switching to mailed notices

### claude-haiku-b | gm028
Original: Every Monday morning, list books more than two weeks overdue by classroom, give each homeroom teacher a gentle slip for kids to check their backpacks, and wait a week before emailing parents.
Restated: Take books more than two weeks overdue, group by classroom, give each homeroom teacher a gentle backpack check slip, wait 7 days, then email parents an overdue book notice.
Points:
e1: Generate the overdue classroom list every Monday morning
e2: Select books more than two weeks overdue and wait an additional week before parent emails
e3: Give homeroom teachers backpack-check slips first, then email parents a week later
e4: Use a gentle classroom reminder slip before escalating to parent emails

### claude-haiku-b | gm029
Original: If a book is marked lost and the family pays for it, let me reverse the charge cleanly if the book turns up under a bed later in the semester.
Restated: If a book is marked lost and paid for and then found, undo the lost-book charge.
Points:
e1: Trigger refund handling if a paid lost book turns up later in the semester
e2: Reverse the lost-book charge cleanly when the book is returned

### claude-haiku-b | gm030
Original: Keep track of books that are kind of beat up versus truly ruined so I can decide during summer inventory which ones to mend and which to replace.
Restated: If a book's condition is beat up, mend it or else replace it.
Points:
e1: Clarify the boundary between kind of beat up books and truly ruined ones
e2: Use the condition log during summer inventory review
e3: Distinguish wear levels to decide which books to mend versus replace

### claude-haiku-b | gm031
Original: Pair struggling math students with high school volunteer tutors who are free on the same afternoon, prioritizing 8th graders preparing for placement exams first.
Restated: Pair struggling math students with a high school volunteer tutor who's free the same afternoon, putting 8th graders preparing for placement exams first.
Points:
e1: Define what qualifies a student as struggling in math
e2: Match student availability and high school tutor availability on the same afternoon
e3: Prioritize 8th graders preparing for placement exams ahead of other students

### claude-haiku-b | gm032
Original: If a tutor cancels before noon, reassign their student to our standby room aide; if they cancel after noon, text the parent right away in case they want to pick their child up early.
Restated: If the tutor cancels before noon, reassign the student to the standby room aide, otherwise text the parent right away.
Points:
e1: Branch cancellation handling depending on whether the tutor cancels before or after noon
e2: Reassign the student to the standby room aide as fallback for before-noon cancellations
e3: Text the parent immediately for after-noon cancellations to offer early pickup

### claude-haiku-b | gm033
Original: Before a grad student borrows a calibrated balance or pH meter, check that their safety training hasn't expired and require their advisor's sign-off for any loan longer than 48 hours.
Restated: Don't lend the balance or pH meter if the grad student's safety training has expired, and loans longer than 48 hours need advisor sign-off.
Points:
e1: Verify active safety training before allowing equipment checkout
e2: Require faculty advisor sign-off for any loan exceeding 48 hours
e3: Use 48 hours as the loan-duration threshold requiring advisor approval

### claude-haiku-b | gm034
Original: Log the calibration reading at checkout and again at return so we can spot instrument drift, rounding weight checks to the nearest tenth of a milligram.
Restated: Log the calibration reading at checkout and again at return.
Points:
e1: Compare the return calibration reading against the checkout reading to detect drift
e2: Capture both readings specifically to catch instrument calibration drift
e3: Round weight calibration checks to the nearest tenth of a milligram

### claude-haiku-b | gm035
Original: Collect senior portraits from the studio feed first, fall back to family-submitted photos if the studio didn't photograph them, and flag any blurry or awkwardly cropped shots for the photo editor to review.
Restated: Use the studio photo if it was taken, otherwise the family-submitted photo, and email the photo editor the portraits that are blurry or awkwardly cropped.
Points:
e1: Prefer the official studio photo feed as the primary portrait source
e2: Fall back to family-submitted photos only when no studio portrait exists
e3: Settle criteria for blurry or awkwardly cropped photos
e4: Route flagged portraits to the photo editor for review

### claude-haiku-b | gm036
Original: Don't lock the senior page spread until both the student confirms the spelling of their name and the front office verifies they're actually on the graduating list.
Restated: Hold locking the senior page spread until the student confirms the spelling of their name and the front office verifies the graduating list.
Points:
e1: Gate locking the senior page spread on dual confirmation
e2: Require both student name-spelling confirmation and front-office graduation verification before locking
e3: Split verification ownership between the student and the front office

### claude-haiku-b | gm037
Original: Every morning by 7:30 AM, match the day's lunch menu against the nurse's official allergy list—not the parent portal notes—and prepare labeled alternative trays for every affected student.
Restated: Every morning by 7:30 AM, give students on the nurse's official allergy list a labeled alternative tray.
Points:
e1: Run the daily lunch-menu allergy check every morning by 7:30 AM
e2: Use the school nurse's official allergy list rather than parent portal notes
e3: Match the menu against the allergy list first, then prepare labeled alternative trays

### claude-haiku-b | gm038
Original: If a supplier swaps in a substitute bread brand at delivery, pause serving it immediately until the kitchen lead checks the ingredient label and clears it, so nobody has a reaction.
Restated: If the bread brand is a substitute, pause serving it until the kitchen lead checks the ingredient label and clears it.
Points:
e1: Trigger an immediate serving pause if a supplier delivers a substitute bread brand
e2: Require kitchen lead label check and clearance before serving the substitute
e3: Assign ingredient-label clearance to the kitchen lead
e4: Pause serving specifically to prevent student allergic reactions

### claude-haiku-b | gm039
Original: Every Wednesday and Saturday morning, weigh incoming grocery rescue crates in pounds, sort perishables ahead of shelf-stable boxes, and put anything expiring within two days at the front of the line.
Restated: Every Wednesday and Saturday morning, take crate contents expiring within 2 days and put perishables before shelf-stable boxes.
Points:
e1: Run rescue-crate intake every Wednesday and Saturday morning
e2: Weigh incoming grocery rescue crates in pounds
e3: Sort perishable crates ahead of shelf-stable boxes
e4: Prioritize items expiring within two days at the front of the distribution line

### claude-haiku-b | gm040
Original: If the cold-truck driver is running more than 30 minutes late, text our morning volunteers to push setup back so people aren't standing around in the cold.
Restated: If the cold-truck driver is more than 30 minutes late, text the morning volunteers to push setup back.
Points:
e1: Trigger volunteer notice when the cold-truck driver is more than 30 minutes late
e2: Use 30 minutes of delay as the threshold for pushing setup back
e3: Text morning volunteers to delay arrival for setup
e4: Delay setup so volunteers are not waiting outside in the cold

### claude-haiku-b | gm041
Original: Estimate household boxes using last month's turnout plus a rough 15% cushion, and mark that number tentative until check-in closes at 10 AM.
Restated: Estimate the household boxes as last month's turnout times 1.15, tentative until check-in closes at 10 AM.
Points:
e1: Base household box estimates on last month's turnout plus a 15% cushion
e2: Mark the box estimate as tentative until final check-in closes
e3: Lock final turnout count when check-in closes at 10 AM

### claude-haiku-b | gm042
Original: After distribution, compare what was left over against what we received so our buyer knows which bulk items to trim next week, and keep our board treasurer's poundage tally separate from our rough dock count.
Restated: Subtract items left over from items received, and email the buyer which bulk items to trim next week.
Points:
e1: Compare leftover stock against received quantities after distribution
e2: Track leftover deltas so the buyer knows which bulk items to trim next week
e3: Keep the board treasurer's official poundage tally separate from rough dock estimates

### claude-haiku-b | gm043
Original: When a foster dog is cleared medically by the vet and passes its behavior check with our trainer, open the adoption listing and notify the top 3 approved applicants on the waitlist.
Restated: When the foster dog is medically cleared and passed the behavior check, open the adoption listing and text the top 3 approved waitlist applicants that the dog is available.
Points:
e1: Wait for both vet medical clearance and trainer behavior sign-off before opening adoption
e2: Gate publishing the adoption listing on dual clearance
e3: Select the top 3 approved applicants from the waitlist
e4: Notify the top 3 approved waitlist applicants once listed

### claude-haiku-b | gm044
Original: Give the first applicant 24 hours to reply and schedule a meet-and-greet; if they don't answer after one reminder text, move down to the next person on the list.
Restated: Wait 24 hours for the first applicant's reply; if it doesn't come in time, send one reminder text and then move to the next person on the list.
Points:
e1: Give the first applicant 24 hours to reply and book a meet-and-greet
e2: Send one reminder text before treating the applicant as unresponsive
e3: Fall back to the next applicant on the waitlist if no response arrives
e4: Reach out via reminder text before advancing the waitlist

### claude-haiku-b | gm045
Original: If an adoption falls through during the two-week trial home stay, reopen the dog's earlier profile with its foster notes intact instead of starting from scratch.
Restated: If an adoption fell through during the trial stay, reopen the dog's earlier profile with the foster notes intact.
Points:
e1: Handle failed adoptions occurring during the trial home stay
e2: Define the trial home stay window as two weeks
e3: Reopen the dog's prior profile version with foster notes intact rather than creating a blank profile

### claude-haiku-b | gm046
Original: Members can borrow up to 5 tools for 7 days; when a power tool comes back, put it on the inspection bench first and don't return it to the shelf until a shop volunteer checks the cord and blade.
Restated: Put the returned power tool on the inspection bench, ask a shop volunteer to check the cord and blade, then return it to the shelf.
Points:
e1: Cap member loans at 5 tools for a 7-day borrowing window
e2: Route returned power tools to the inspection bench before returning them to the shelf
e3: Block re-shelving until cord and blade inspection passes
e4: Assign power-tool safety inspection to a shop volunteer

### claude-haiku-b | gm047
Original: If someone returns a tool late, waive the $1-a-day fee automatically the first time, and send a friendly reminder every three days up to three times before pausing their borrowing privileges.
Restated: If it's a member's first late return, waive the $1-a-day fee, send a friendly reminder every 3 days up to 3 times, then pause borrowing privileges.
Points:
e1: Waive late fees only for a member's first late return
e2: Apply the $1-a-day late fee by default on subsequent late returns
e3: Repeat reminders every three days up to three attempts before pausing borrowing
e4: Send friendly late reminders before suspending privileges

### claude-haiku-b | gm048
Original: Flag tools that feel sketchy or get frequent complaints even if they pass a quick glance, because keeping neighbors safe matters more than keeping shelves full.
Restated: Pick out tools with sketchy or frequent complaints and deal with them.
Points:
e1: Settle what makes a tool feel sketchy or receive frequent complaints
e2: Flag questionable tools for withdrawal even when they pass a visual check
e3: Prioritize neighbor safety over keeping tool shelves fully stocked

### claude-haiku-b | gm049
Original: Ten days before each quarterly grant deadline, pull expenses tagged to that program from our bookkeeping ledger rather than staff spreadsheets, and round grant budget totals to the nearest whole dollar.
Restated: Ten days before the quarterly grant deadline, pull the program expenses from the bookkeeping ledger, and round the grant budget totals to whole numbers.
Points:
e1: Start pulling quarterly grant expenses ten days before each grant deadline
e2: Source program expenses from the bookkeeping ledger rather than staff spreadsheets
e3: Round grant budget totals to the nearest whole dollar

### claude-haiku-b | gm050
Original: Have the program director review the narrative and the finance lead verify the numbers in parallel, and don't submit the packet until the executive director signs off on both.
Restated: Have the program director review the narrative and the finance lead verify numbers together, and hold submitting the packet until the executive director has signed off on both.
Points:
e1: Run program-director narrative review and finance-lead number verification in parallel
e2: Assign narrative review, number verification, and final sign-off to three distinct leaders
e3: Block grant packet submission until the executive director signs off on both parallel reviews

### claude-haiku-b | gm051
Original: Every February 1, email returning gardeners to renew their plots by March 1; if a gardener hasn't logged their 6 volunteer workday hours from last year, hold their renewal for board review.
Restated: Every February 1, email returning gardeners to renew plots by March 1, and hold the renewal for board review if they logged fewer than 6 volunteer workday hours.
Points:
e1: Send returning-gardener renewal emails every February 1
e2: Require plot renewals to be submitted by March 1
e3: Identify returning gardeners who logged fewer than 6 volunteer workday hours last year
e4: Hold renewals missing workday hours for board review instead of auto-approving

### claude-haiku-b | gm052
Original: Any unclaimed plots after March 1 go to the waitlist in sign-up order, with priority given to seniors who need raised accessible beds.
Restated: Take plots unclaimed after March 1, order the waitlist by sign-up order, and give priority to seniors who need raised accessible beds.
Points:
e1: Release unclaimed plots immediately after the March 1 cutoff
e2: Assign unclaimed plots in waitlist sign-up order by default
e3: Prioritize seniors needing raised accessible beds ahead of general waitlist order

### claude-haiku-b | gm053
Original: Whenever a severe storm watch is issued, text our certified chainsaw and generator volunteers to ask who's available for 4-hour shifts, and build a tentative roster as replies come in.
Restated: When a severe storm watch is issued, text certified chainsaw and generator volunteers asking who's available for 4-hour shifts, and build a tentative roster as replies come in.
Points:
e1: Trigger volunteer outreach whenever a severe storm watch is issued
e2: Text certified chainsaw and generator volunteers to ask for shift availability
e3: Organize volunteer availability into 4-hour shifts
e4: Maintain the shift roster as tentative while replies are still arriving

### claude-haiku-b | gm054
Original: Never send a solo volunteer to a flooded street—pair every driver with a spotter, and let the shift lead override a pairing if road conditions change suddenly.
Restated: Don't send a driver onto a flooded street unless they're paired with a spotter.
Points:
e1: Prohibit dispatching any solo volunteer to a flooded street
e2: Pair every dispatched driver with a designated spotter
e3: Allow the shift lead to override pairings if road conditions shift suddenly

### claude-haiku-b | gm055
Original: Every Friday, find new donations from the past week, pull out the top 10 gifts and any first-time donors who gave a generous amount, and assign them handwritten thank-you cards from board members.
Restated: Take donations from the past week, ranked largest first, the top 10, plus first-time donors with a generous gift, and hand board members handwritten thank-you cards.
Points:
e1: Review newly received donations every Friday for the past week
e2: Pull the top 10 donations by gift size
e3: Define what threshold counts as a generous first-time gift
e4: Assign handwritten thank-you cards to board members

### claude-haiku-b | gm056
Original: Check whether a donor's total giving this year is higher or lower than last year before drafting the note, so our board members thank loyal supporters appropriately.
Restated: If this year's giving is more than last year's, send a loyal supporter thank-you note, otherwise a regular donor note.
Points:
e1: Compare each donor's year-to-date giving against their prior-year total
e2: Check the year-over-year giving comparison before drafting the thank-you note
e3: Check giving history so board members recognize loyal supporters appropriately

### claude-haiku-b | gm057
Original: As lab results come in from the reference lab, sort urgent abnormal values to the top, route them straight to the ordering doctor first, and hold routine normal labs for our afternoon patient calls.
Restated: Put urgent abnormal lab results first and text the ordering doctor the urgent results.
Points:
e1: Process lab results as they arrive from the reference lab
e2: Sort urgent abnormal results to the top of the queue
e3: Route urgent abnormal results to the doctor first and hold normal labs for afternoon calls
e4: Route urgent labs to the ordering doctor

### claude-haiku-b | gm058
Original: If the ordering doctor is off shift and hasn't reviewed an urgent result within two hours, escalate it to the on-call physician so nothing waits overnight.
Restated: Wait 2 hours for the ordering doctor's review, and if it doesn't come in time, escalate to the on-call physician.
Points:
e1: Detect when the ordering doctor is off shift and has not reviewed an urgent lab
e2: Escalate if review has not happened within two hours
e3: Escalate to the on-call physician as the fallback reviewer
e4: Escalate promptly so urgent abnormal labs never wait overnight

### claude-haiku-b | gm059
Original: When calling a patient with follow-up instructions, try up to three times over two days; if they still don't answer, send a certified letter and note that delivery is unconfirmed.
Restated: Call the patient with follow-up instructions, up to 3 tries, and if they don't answer, send the follow-up instructions by certified letter.
Points:
e1: Attempt phone contact up to three times before changing channels
e2: Spread the three call attempts across two days
e3: Send a certified letter when phone outreach fails
e4: Record delivery status as unconfirmed until certified mail receipt is verified

### claude-haiku-b | gm060
Original: If the lab later issues a corrected report, keep the original result visible in the chart alongside the amendment and alert the doctor immediately about what changed.
Restated: When the lab issues a corrected report, keep the original result visible with the amendment and text the ordering doctor what changed.
Points:
e1: Keep the original lab result visible alongside any later corrected report
e2: Highlight specifically what values changed in the amended report
e3: Alert the doctor immediately when a corrected lab report arrives

### claude-haiku-b | gm061
Original: Two days after each knee-rehab visit, text the patient to ask how their pain level compares to their session baseline and whether they've done their stretches.
Restated: Two days after a knee-rehab visit, text the patient asking their pain level versus the session baseline and whether they did the stretches.
Points:
e1: Trigger a patient check-in text two days after each knee-rehab visit
e2: Text the patient asking about current pain and stretch completion
e3: Compare reported pain level against the patient's session baseline

### claude-haiku-b | gm062
Original: If they report sharp swelling or pain jumping by more than 3 points, flag me before their next appointment so I can adjust their plan instead of letting them push through it.
Restated: If the patient reports sharp swelling or pain up more than 3 points, hold the patient's next appointment and flag it for the doctor to adjust the plan.
Points:
e1: Flag patients reporting sharp swelling or a pain jump of more than 3 points
e2: Clarify what wording from patients counts as sharp swelling
e3: Route pain-spike flags directly to the physical therapist before the next visit
e4: Review spikes early so the therapist can adjust the plan instead of letting the patient push through

### claude-haiku-b | gm063
Original: Don't pause their regular check-in reminders unless I approve it, even if they skip answering once—just default to nudging them again the next evening.
Restated: Don't pause check-in reminders without the owner's approval, and nudge the patient again the next evening.
Points:
e1: Require therapist approval before pausing a patient's regular check-in reminders
e2: Default to keeping check-in reminders active even after one skipped reply
e3: Re-nudge a non-responding patient the next evening

### claude-haiku-b | gm064
Original: Five days before a patient's monthly refill bundle is due, check their insurance coverage and our shelf stock at the same time, and only queue the fill if both clear.
Restated: Five days before the refill bundle is due, check insurance coverage and shelf stock, and hold queuing the fill until both are clear.
Points:
e1: Begin monthly refill-bundle checks five days before the due date
e2: Check insurance coverage and shelf stock in parallel and join before queueing
e3: Only queue the refill fill once both insurance and stock checks clear

### claude-haiku-b | gm065
Original: If a doctor's e-prescription conflicts with the discharge list from the hospital, treat the newer hospital discharge summary as provisional until my tech calls the prescriber to confirm.
Restated: If the e-prescription conflicts with the hospital discharge list, hold the discharge summary as provisional and ask the tech to call the prescriber to confirm.
Points:
e1: Recognize conflicts between the doctor's e-prescription and the hospital discharge list
e2: Treat the newer hospital discharge summary as provisional rather than final
e3: Assign verification calling to the pharmacy technician
e4: Have the technician call the prescriber to confirm the right medication list

### claude-haiku-b | gm066
Original: Every month, find patients who are more than six months past their last cleaning, text the ones who prefer texts and mail postcards to everyone else, starting with patients whose insurance resets in December.
Restated: Take patients more than six months since their last cleaning, text a cleaning reminder to those who prefer texts and mail one to those who prefer mail, with insurance-resetting-in-December patients first.
Points:
e1: Run the hygiene recall outreach every month
e2: Select patients more than six months past their last cleaning
e3: Text patients who prefer texts and mail postcards to everyone else
e4: Default to mailed postcards when text preference is not set, starting with December insurance resets

### claude-haiku-b | gm067
Original: When a same-day hygiene slot opens up, pull the top 5 flexible waitlist patients who live nearby and offer it one by one until someone grabs it.
Restated: Take 5 flexible waitlist patients who live nearby and offer them the same-day hygiene slot, trying up to 5 times.
Points:
e1: Trigger waitlist filling whenever a same-day hygiene slot opens up
e2: Pull the top 5 flexible waitlist patients
e3: Define what counts as flexible and living nearby
e4: Offer the slot sequentially one by one until someone accepts

### claude-haiku-b | gm068
Original: At each morning visit, have the aide check the pillbox against the printed care sheet, record blood pressure and weight in pounds rounded to one decimal place, and flag any missed evening doses.
Restated: Check the pillbox against the printed care sheet, round blood pressure and weight in pounds to one decimal, and flag any missed evening doses.
Points:
e1: Have the home health aide perform the morning pillbox and vitals check
e2: Check the pillbox against the printed care sheet before logging vitals and missed doses
e3: Record client weight in pounds rounded to one decimal place
e4: Flag any missed evening medication doses

### claude-haiku-b | gm069
Original: If a client's weight jumps by more than 3 pounds in two days compared to earlier this week, call the family caregiver and the visiting nurse right away so we catch fluid buildup early.
Restated: If today's weight is more than 3 above earlier this week, phone both the family caregiver and the visiting nurse with a weight jump alert.
Points:
e1: Detect a client weight increase of more than 3 pounds compared to earlier in the week
e2: Evaluate the weight jump specifically across a two-day span
e3: Call both the family caregiver and the visiting nurse right away
e4: Alert immediately so the team catches fluid buildup early

### claude-haiku-b | gm070
Original: Eight weeks after a whole-blood donor's last successful donation, invite them to book at the next neighborhood drive, unless they were deferred for low iron—in that case wait until the nurse clears them.
Restated: 56 days after a donor's last successful donation, text an invite to the next neighborhood drive, unless they're deferred for low iron.
Points:
e1: Wait eight weeks after a donor's last successful whole-blood donation before inviting them
e2: Invite eligible donors to book at the next neighborhood blood drive
e3: Exclude donors deferred for low iron from automatic invitations
e4: Gate re-inviting deferred donors on clearance from a nurse

### claude-haiku-b | gm071
Original: If we need to cancel a drive because of snow, roll back every confirmed appointment cleanly, notify donors right away, and offer them first pick at the rescheduled date.
Restated: Roll back every confirmed appointment, then text donors that the drive is cancelled because of snow and that they get first pick at the rescheduled date.
Points:
e1: Trigger snow-cancellation handling when a blood drive must be called off
e2: Roll back every confirmed appointment cleanly without leaving stale bookings
e3: Notify affected donors right away and offer first pick at the rescheduled drive

### claude-haiku-b | gm072
Original: Twice a day at 8 AM and 4 PM, log the vaccine fridge temperature in Celsius from the digital probe—not the door dial—and alert the clinic manager immediately if it drifts outside 2 to 8 degrees.
Restated: At 8 AM and 4 PM, log the vaccine fridge temperature in Celsius from the digital probe, and text the clinic manager if it's outside 2 to 8 degrees.
Points:
e1: Log vaccine fridge temperature twice daily at 8 AM and 4 PM
e2: Record temperature specifically in degrees Celsius
e3: Use the digital probe reading rather than the door dial as the authoritative source
e4: Alert the clinic manager immediately if temperature drifts outside 2 to 8 degrees

### claude-haiku-b | gm073
Original: If there's an out-of-range reading, quarantine the vaccines as uncertain until the state health department advises whether the batch is still usable, rather than throwing them out prematurely.
Restated: If a vaccine reading is out of range, quarantine the vaccines as uncertain and ask the state health department whether the batch is still usable.
Points:
e1: Quarantine vaccines whenever an out-of-range temperature reading occurs
e2: Mark quarantined vaccine batches as uncertain usability rather than spoiled
e3: Wait for state health department guidance before deciding disposal or use
e4: Quarantine instead of discarding so usable vaccines are not thrown out prematurely

### claude-haiku-b | gm074
Original: Every Tuesday night, ping the group chat to check who can make Sunday's game; if at least 4 of our 5 players confirm by Thursday noon, lock in the session, otherwise fall back to a board game night.
Restated: Text the group chat asking who can make Sunday's game, count players confirmed by Thursday noon, and lock in the session if at least 4, otherwise fall back to board game night.
Points:
e1: Ping the tabletop group chat every Tuesday night for Sunday attendance
e2: Ask players in the group chat to confirm attendance
e3: Require at least 4 of 5 player confirmations by Thursday noon
e4: Fall back to a board game night if quorum is not met

### claude-haiku-b | gm075
Original: When we split treasure after a dungeon, divide gold coins evenly and round down to whole gold pieces, putting the leftover copper into the party fund so nobody argues over pennies.
Restated: Divide the gold coins by party size, rounded down to whole coins, and put leftover copper into the party fund.
Points:
e1: Divide gold evenly and round each player's share down to whole gold pieces
e2: Route leftover copper change into the shared party fund by default
e3: Put remainder into the party fund so players do not argue over pennies

### claude-haiku-b | gm076
Original: Track who holds each magic item using my GM notebook as the tiebreaker if players' character sheets disagree, and mark unappraised items as rough guesses until the wizard identifies them.
Restated: Track who holds each magic item, use the GM notebook if the character sheets disagree, and mark unappraised items with a rough guess status.
Points:
e1: Use the GM notebook as the tiebreaker when player character sheets disagree on item ownership
e2: Mark unappraised magic items as rough guesses until identified
e3: Wait for the party wizard to identify unappraised items

### claude-haiku-b | gm077
Original: If we retcon a bad combat ruling at the start of the next session, let me roll back everyone's hit points and spell slots to the end of the previous night cleanly.
Restated: Undo the combat ruling from the previous session and roll hit points and spell slots back to the end of the previous night.
Points:
e1: Allow rollback when the group agrees to retcon a bad combat ruling at the next session
e2: Restore every character's hit points and spell slots cleanly to the end of the prior session

### claude-haiku-b | gm078
Original: Close registration 15 minutes before Round 1, run all four tables at the same time for 45 minutes, and don't post Round 2 pairings until every table turns in its signed score slip.
Restated: Close registration 15 minutes before Round 1, run all four tables at once for 45 minutes, and hold posting Round 2 pairings until all score slips are turned in.
Points:
e1: Close registration 15 minutes before Round 1 and cap round play at 45 minutes
e2: Run all four tournament tables in parallel and join when every table finishes
e3: Require a signed score slip from every table before advancing
e4: Post Round 2 pairings only after all Round 1 signed slips are collected

### claude-haiku-b | gm079
Original: Rank players by total wins first and point margin second, and advance the top 8 to the knockout bracket—if there's still a tie for 8th, use head-to-head results as the fallback.
Restated: Rank players by total wins then point margin and take the top 8; if there's a tie for 8th, use head-to-head results, then advance the top 8 to the knockout bracket.
Points:
e1: Rank players by total wins first, point margin second, and advance the top 8
e2: Use head-to-head results as the tiebreaker fallback for 8th place

### claude-haiku-b | gm080
Original: If a player reports a scoring mistake before the next round starts, let the head judge fix the slip and recalculate the standings while keeping a record of the original score.
Restated: Let the head judge fix the slip, then recalculate the standings.
Points:
e1: Allow score corrections only if reported before the next round starts
e2: Restrict score-slip fixes to the head judge
e3: Recalculate standings after a fix while preserving a record of the original score

### claude-haiku-b | gm081
Original: After Thursday night bowling, compute each bowler's handicap as 90% of the difference between 220 and their season average, rounded down to a whole pin, and show how much each bowler's average moved since last week.
Restated: Compute 220 minus the season average times 0.9 rounded down, and this week's average minus last week's, and show each bowler's average movement.
Points:
e1: Recompute bowling handicaps after Thursday night league play
e2: Calculate handicap as 90% of (220 minus season average) rounded down to a whole pin
e3: Display how much each bowler's average changed since the previous week

### claude-haiku-b | gm082
Original: For brand-new subs who don't have nine games yet, use a provisional average from their first night and mark their scores tentative until the league president checks them.
Restated: If a bowler has fewer than nine games, use a provisional average from the first night and keep scores tentative until the league president checks.
Points:
e1: Apply provisional rules to brand-new substitutes with fewer than nine games bowled
e2: Assign a provisional first-night average and mark scores tentative
e3: Keep substitute scores tentative until checked by the league president

### claude-haiku-b | gm083
Original: Every Monday, invite raiders who signed up by Sunday midnight, prioritizing people who sat on the bench last week so everyone gets fair playtime, and fill missing healer spots before extra damage dealers.
Restated: Every Monday, take raiders signed up by Sunday midnight, with last week's bench players first, and invite them in that order.
Points:
e1: Send raid invitations every Monday
e2: Include only raiders who signed up by Sunday midnight
e3: Prioritize previously benched players and fill healer slots before extra damage dealers
e4: Rotate benched players in first so everyone gets fair playtime

### claude-haiku-b | gm084
Original: If someone hasn't confirmed 30 minutes before raid start, ping them twice five minutes apart before pulling in a standby player from the guild list.
Restated: Ping the player up to 2 times, and if they haven't confirmed, pull in a standby player from the guild list.
Points:
e1: Check confirmation status 30 minutes before raid start
e2: Ping unconfirmed players twice, five minutes apart
e3: Send direct pings to unconfirmed raiders
e4: Pull a standby player from the guild list as fallback if pings go unanswered

### claude-haiku-b | gm085
Original: Every Wednesday, assign a center referee and two assistant referees to every Saturday match, making sure no teen ref is assigned to their own sibling's team or a game above their certification level.
Restated: Every Wednesday, assign a center referee and two assistant referees to every Saturday match.
Points:
e1: Assign Saturday match referees every Wednesday
e2: Assign one center referee and two assistant referees per match
e3: Prevent assigning teen refs to a sibling's team or a match above their certification level

### claude-haiku-b | gm086
Original: If a field gets rained out on Saturday morning, notify both coaches and all three refs at once, and mark those matches as needing makeup dates rather than forfeits.
Restated: If the field is rained out Saturday morning, text both coaches and all three refs that the match is rained out, and mark matches as needing makeup dates.
Points:
e1: Trigger rainout handling if a field closes on Saturday morning
e2: Notify both coaches and all three referees simultaneously on a rainout
e3: Mark rained-out matches as needing makeup dates rather than finalized forfeits

### claude-haiku-b | gm087
Original: After three swiss rounds, award booster packs to the top 4 finishers and anyone who went undefeated, rounding store-credit conversions to the nearest 50 cents.
Restated: Rank players with the top 4 finishers and undefeated players first, take 4, and award booster packs.
Points:
e1: Award prizes only after all three swiss rounds finish
e2: Award booster packs to the top 4 finishers plus any undefeated player
e3: Round store-credit conversions to the nearest 50 cents

### claude-haiku-b | gm088
Original: Keep casual players paired gently in the first round if possible, and let players undo a mistaken drop from the event if they tell me before the next round pairs.
Restated: Undo the mistaken drop.
Points:
e1: Settle what counts as a casual player and a gentle first-round pairing
e2: Allow undoing a drop only if the player asks before the next round pairs
e3: Reverse a mistaken player drop cleanly so they re-enter pairings

### claude-haiku-b | gm089
Original: Between each round, tally answer sheets in order, double the score on each team's chosen joker round, and read out the top 3 teams so the room stays competitive.
Restated: Tally answer sheets in order, double a team's joker round score, rank team scores highest first, and read out the top 3 teams.
Points:
e1: Tally trivia answer sheets in round order between rounds
e2: Double the points on each team's selected joker round
e3: Announce the top 3 teams on the leaderboard
e4: Read out the top 3 teams specifically to keep the room competitive

### claude-haiku-b | gm090
Original: If a team writes an answer that's close enough to debate, hold their point as provisional while I check my reference card—and my answer sheet beats Wikipedia if a table argues.
Restated: If a team's answer is close enough to debate, hold the point as provisional and check the reference card; if the table still argues, use my answer sheet or Wikipedia.
Points:
e1: Judge whether a team's answer is close enough to debate
e2: Hold debated points as provisional while verifying
e3: Treat the host's reference answer sheet as authoritative over Wikipedia

### claude-haiku-b | gm091
Original: Before band camp starts, check out one uniform and one school-owned instrument per student, have a parent co-sign the care agreement, and don't issue marching shoes until the student's sizing is verified.
Restated: Check out one uniform and one school instrument per student, get the parent co-signed care agreement, and hold issuing marching shoes until sizing is verified.
Points:
e1: Complete uniform and instrument checkout before band camp starts
e2: Require a parent co-signature on the care agreement and verified sizing before issuing shoes
e3: Assign care-agreement co-signing to a parent

### claude-haiku-b | gm092
Original: If a horn comes back dented after a Friday game, log it for the repair shop first and issue a loaner from the backup rack so the student doesn't miss Monday rehearsal.
Restated: If the horn was dented after Friday's game, log it for the repair shop and issue a loaner from the backup rack.
Points:
e1: Trigger repair-and-loaner handling if a horn returns dented after a Friday game
e2: Log the damaged horn for the repair shop before issuing a replacement
e3: Issue a loaner instrument from the backup rack as the fallback
e4: Provide a loaner promptly so the student does not miss Monday rehearsal

### claude-haiku-b | gm093
Original: Track uniform dry-cleaning batches by garment tag rather than student name in case kids swap jackets, and remind section leaders every Thursday to collect missing plumes.
Restated: Track uniform dry-cleaning batches by garment tag, and every Thursday text the section leaders to collect missing plumes.
Points:
e1: Track dry-cleaning batches by garment tag ID rather than student name
e2: Send plume-collection reminders every Thursday
e3: Assign missing-plume collection to section leaders
e4: Remind section leaders weekly to gather missing plumes

### claude-haiku-b | gm094
Original: At the end of the season, compare returned gear against the August checkout sheet and flag anything worn out or missing before releasing senior clearance forms.
Restated: Check whether returned gear matches the August checkout sheet, pick out gear that's worn out or missing, then release the senior clearance forms.
Points:
e1: Compare end-of-season returned gear against the August checkout sheet
e2: Define what degree of wear counts as worn out versus normal use
e3: Hold senior clearance forms until missing or worn-out gear is resolved

### claude-haiku-b | gm095
Original: Six weeks before each wedding, ask the couple for their processional song choices and confirm whether they want outdoor amplification; if they haven't replied in ten days, follow up once a week.
Restated: Six weeks before the wedding, ask the couple for processional song choices and outdoor amplification; if no reply within 10 days, text a follow-up every week.
Points:
e1: Send song and amplification questions six weeks before each wedding, waiting ten days for a reply
e2: Ask the couple for processional songs and outdoor amplification preference
e3: Follow up once a week if the couple has not replied after ten days

### claude-haiku-b | gm096
Original: Have our arranger transcribe any custom pop song while our cellist checks the venue's shade and power setup, and lock the gig sheet only when both are done.
Restated: Have the arranger transcribe the custom pop song and the cellist check the venue shade and power setup, and hold locking the gig sheet until both are done.
Points:
e1: Run custom song transcription and venue shade-and-power checks in parallel, joining when both finish
e2: Assign transcription to the arranger and venue logistics checks to the cellist
e3: Lock the gig sheet only after both parallel tasks are complete

### claude-haiku-b | gm097
Original: If the couple changes their aisle song in the final week, keep the previous setlist version handy in case they change their mind back at rehearsal, and default to our classic Pachelbel arrangement if the new sheet music isn't ready.
Restated: If the couple changes the aisle song in the final week, undo that setlist version, and if the new sheet music isn't ready, use the classic Pachelbel arrangement.
Points:
e1: Apply late-change handling during the final week before the wedding
e2: Retain the previous setlist version in case the couple reverts at rehearsal
e3: Default to the classic Pachelbel arrangement if custom sheet music is not ready

### claude-haiku-b | gm098
Original: Track weekly rehearsal attendance by voice part, and two weeks before the concert check who missed more than three rehearsals so section leaders can run catch-up sessions with them.
Restated: Take rehearsal attendance for singers who missed more than 3 rehearsals, group by voice part, and set catch-up sessions with section leaders 2 weeks before the concert.
Points:
e1: Track choir rehearsal attendance weekly by voice part
e2: Run the missed-rehearsal check two weeks before the concert
e3: Identify singers who missed more than three rehearsals
e4: Assign catch-up rehearsal sessions to section leaders

### claude-haiku-b | gm099
Original: Mark singers who said they might travel on concert weekend as tentative so I know whether our tenor section is actually thin before recruiting a ringer.
Restated: Mark singers who might travel on concert weekend as tentative.
Points:
e1: Mark singers who might travel on concert weekend as tentative
e2: Define how few singers make the tenor section actually thin
e3: Track tentative attendance specifically to decide whether to recruit a ringer

### claude-haiku-b | gm100
Original: Hold a studio booking as tentative until the band pays a 50% deposit within 48 hours; if they miss the deposit window, release the room and notify the next artist who asked for that weekend.
Restated: Hold the studio booking as tentative until the 50% deposit arrives within 48 hours; if not, release the room and email the next artist who asked that the weekend is available.
Points:
e1: Hold new studio bookings as tentative until deposit payment
e2: Require the 50% deposit within 48 hours
e3: Confirm the studio booking only once the 50% deposit clears
e4: Notify the next inquiring artist if the room is released for non-payment

### claude-haiku-b | gm101
Original: Bill studio time rounded up to the nearest half-hour, and keep numbered mix versions every time the band requests tweaks so we can always go back to an earlier vocal balance.
Restated: Save a numbered mix version for each tweak.
Points:
e1: Bill studio session time rounded up to the nearest half-hour
e2: Save numbered mix versions for every round of band tweak requests
e3: Preserve mix versions so the engineer can revert to an earlier vocal balance

### claude-haiku-b | gm102
Original: Every Sunday evening, text parents a reminder of the week's lesson times; if a family cancels at least 24 hours ahead, grant a makeup credit valid for 60 days, otherwise charge the regular lesson.
Restated: Every Sunday evening text parents the week's lesson times, and if a cancellation is at least 24 hours ahead grant a makeup credit valid 60 days, otherwise charge the regular lesson.
Points:
e1: Send weekly lesson reminders every Sunday evening
e2: Text parents the upcoming week's lesson times
e3: Require 24-hour advance cancellation notice and expire makeup credits after 60 days
e4: Grant a makeup credit for timely cancellations and charge the regular fee otherwise

### claude-haiku-b | gm103
Original: Skip the strict 24-hour rule when a child wakes up sick, and compare each student's practice minutes this week against last week before picking recital pieces.
Restated: If the child woke up sick, skip the strict 24-hour rule, otherwise apply it, and compute this week's practice minutes minus last week's.
Points:
e1: Waive the strict 24-hour cancellation rule when a child wakes up sick
e2: Compare each student's practice minutes this week against last week
e3: Review weekly practice progress before selecting recital pieces

### claude-haiku-b | gm104
Original: Schedule load-in at 5 PM, run soundcheck from headliner down to opener in reverse order, and don't open the front doors until both the sound engineer and the door manager give the thumbs-up.
Restated: Schedule load-in at 5 PM, order performers headliner down to opener, and hold opening the front doors until both the sound engineer and door manager give a thumbs up.
Points:
e1: Schedule band load-in at 5 PM
e2: Run soundcheck in reverse bill order from headliner down to opener
e3: Wait for both the sound engineer and the door manager in parallel
e4: Gate opening front doors on thumbs-up from both leads

### claude-haiku-b | gm105
Original: At midnight, settle band payouts using the ticket scanner count first and the cash drawer tally only for walk-ups, rounding each band's split to the nearest whole dollar.
Restated: Settle band payouts using the ticket scanner count and the cash drawer tally for walk-ups only, rounding the band split to whole dollars, at midnight.
Points:
e1: Settle band payouts at midnight
e2: Use the ticket scanner count as primary and the cash drawer tally only for walk-ups
e3: Round each band's payout split to the nearest whole dollar

### claude-haiku-b | gm106
Original: Every Monday morning, tally DJ play logs from the past seven days, rank the top 30 albums to submit to the college chart, and highlight the biggest climbers compared to last week.
Restated: Every Monday morning, tally DJ play logs from the past 7 days, rank albums by play count, and email the college chart the top 30.
Points:
e1: Tally DJ play logs every Monday morning
e2: Aggregate play logs covering the past seven days
e3: Rank the top 30 albums for college chart submission
e4: Highlight the biggest chart climbers compared to the previous week

### claude-haiku-b | gm107
Original: Exclude any track marked explicit during daytime hours, and if a DJ forgot to log a set in the booth binder, treat the streaming log as the fallback source.
Restated: Keep tracks that aren't both explicit and played in the daytime, and use the streaming log when the booth binder log is missing, otherwise the booth binder log.
Points:
e1: Exclude tracks marked explicit during daytime broadcast hours
e2: Fall back to the streaming log when a DJ forgets to log a set in the booth binder
e3: Prefer the booth binder over the streaming log when both exist

### claude-haiku-b | gm108
Original: Every morning at 6:30 AM, water the raised beds for 20 minutes unless my backyard rain gauge measured more than half an inch of rain in the last 24 hours—trust the gauge over the weather app.
Restated: Every day at 6:30 AM, skip watering if the rain gauge shows more than half an inch in the last 24 hours, otherwise water the raised beds for 20 minutes.
Points:
e1: Run the raised-bed watering routine every morning at 6:30 AM
e2: Water for 20 minutes and check rainfall over the previous 24 hours
e3: Skip watering if measured rainfall exceeded half an inch
e4: Trust the backyard rain gauge over the weather app for rainfall totals

### claude-haiku-b | gm109
Original: During heat waves when it's super hot, add an evening misting for the lettuce seedlings and remind me to pull the shade cloth over them before lunch.
Restated: When it's super hot, add evening misting for lettuce seedlings and remind me to pull the shade cloth over the seedlings before lunch.
Points:
e1: Settle what temperature threshold counts as super hot during a heat wave
e2: Add an evening misting for lettuce seedlings only during heat waves
e3: Remind the gardener to pull shade cloth over seedlings
e4: Deliver the shade-cloth reminder before lunch

### claude-haiku-b | gm110
Original: Count back six weeks from our average last frost date to start tomato seeds indoors, keeping the planting-out date tentative until the ten-day forecast looks safe.
Restated: Start tomato seeds indoors 42 days before the average last frost date, and keep the planting-out date tentative until the ten-day forecast looks safe.
Points:
e1: Count backward six weeks from the average last frost date to schedule indoor seed starting
e2: Keep the outdoor planting date tentative until the ten-day forecast looks safe
e3: Start tomato seeds indoors first before moving to outdoor planting

### claude-haiku-b | gm111
Original: Log weekly harvest weights in ounces and compare this summer's tomato yield against last year's so I know which varieties are actually worth planting again.
Restated: Subtract last year's tomato yield from this summer's and decide which varieties to plant again.
Points:
e1: Log weekly harvest weights in ounces
e2: Compare this summer's tomato yield against last year's yield
e3: Track year-over-year yield to decide which varieties are worth planting again

### claude-haiku-b | gm112
Original: On the first of every month, split the electric, gas, and internet bills evenly across all four roommates rounded up to the nearest cent, and text everyone what they owe Alex.
Restated: Split the electric, gas, and internet bills four ways, round up to the cent, and text the roommates the amount owed to Alex on the first of every month.
Points:
e1: Run the shared utility bill split on the first of every month
e2: Split electric, gas, and internet bills evenly across four roommates rounded up to the nearest cent
e3: Text every roommate their calculated share
e4: Name Alex as the payee everyone owes

### claude-haiku-b | gm113
Original: Rotate kitchen deep-cleaning every Sunday among whoever is home that weekend; if someone is out of town, skip them this week and put them first in line next Sunday.
Restated: Every Sunday, have the next roommate deep-clean the kitchen, but if they're out of town skip them and put them first in line next Sunday.
Points:
e1: Rotate kitchen deep-cleaning duty every Sunday
e2: Skip any roommate who is out of town that weekend
e3: Place a skipped roommate first in line for the following Sunday's rotation

### claude-haiku-b | gm114
Original: If a roommate hasn't paid their utility share after five days, nudge them gently every two days—and if someone accidentally logs a grocery receipt twice, let them undo it cleanly without messing up everyone's totals.
Restated: 5 days after the utility share is due, text the roommate a gentle reminder to pay, every 2 days, and undo the duplicate grocery receipt.
Points:
e1: Wait five days before nudging an unpaid utility share
e2: Repeat payment nudges every two days until paid
e3: Keep utility payment reminders gentle in tone
e4: Allow undoing a duplicate grocery receipt entry cleanly without corrupting shared totals

### claude-haiku-b | gm115
Original: Every Thursday night, check what's left in the fridge first, plan five quick weeknight dinners around what needs to be used up, and text my partner the grocery list before Friday's store run.
Restated: Every Thursday night, check what's left in the fridge first, plan five quick weeknight dinners around what needs using up, and text my partner the grocery list before the Friday store run.
Points:
e1: Check leftover fridge ingredients first before planning weeknight dinners
e2: Clarify what counts as a quick weeknight dinner
e3: Text the finished grocery list to the partner
e4: Send the grocery list before Friday's store run

### claude-haiku-b | gm116
Original: Keep peanut-free snacks on the default list for school lunches, and don't add expensive specialty ingredients unless both of us agree it's for a weekend meal.
Restated: Make the school lunch default list peanut-free, and hold adding specialty ingredients to the grocery list unless both of us agree it's for a weekend meal.
Points:
e1: Include peanut-free school-lunch snacks on the grocery list by default
e2: Allow expensive specialty ingredients only for weekend meals
e3: Require mutual agreement from both partners before adding specialty ingredients

### claude-haiku-b | gm117
Original: Collect at least three written bids for the kitchen cabinets, rank them by total cost after checking whether demolition and haul-away are included, and hold off hiring anyone until our references call back.
Restated: Collect at least three written bids for the kitchen cabinets, rank them by total cost including demolition and haul-away, and don't hire anyone until the references have called back.
Points:
e1: Collect at least three written bids and rank them by total cost
e2: Verify whether demolition and haul-away are included before comparing totals
e3: Hold off hiring any contractor until references call back
e4: Rank complete bids first and complete reference checks before signing

### claude-haiku-b | gm118
Original: Wait for both the plumber's rough-in inspection and the electrician's permit sign-off before letting the drywall crew close the walls, because tearing it back open would cost a fortune.
Restated: Hold letting the drywall crew close the walls until the plumber's rough-in inspection has passed and the electrician's permit is signed off.
Points:
e1: Wait for both the plumber's rough-in inspection and the electrician's permit sign-off in parallel
e2: Block drywall wall-closing until both trade sign-offs pass
e3: Track separate inspection ownership for the plumber, electrician, and drywall crew
e4: Gate drywall closure because reopening finished walls would cost a fortune

### claude-haiku-b | gm119
Original: Twice a year in April and October, schedule gutter cleaning, furnace filter swaps, and smoke detector battery checks, splitting the visits between me and my brother so Dad doesn't climb any ladders.
Restated: Schedule gutter cleaning, furnace filter swaps, and smoke detector battery checks every April and October, and split the visits between me and my brother.
Points:
e1: Schedule seasonal home maintenance twice a year in April and October
e2: Split maintenance visits between the adult child and brother
e3: Coordinate family visits specifically so Dad never climbs a ladder

### claude-haiku-b | gm120
Original: If the handyman doesn't confirm our appointment within three days, retry once and then fall back to our neighborhood backup guy, and text Dad the evening before so he expects someone at the door.
Restated: If the handyman appointment isn't confirmed within 3 days, retry once, then use the neighborhood backup, and text Dad that someone is coming to the door.
Points:
e1: Wait up to three days for the primary handyman to confirm
e2: Retry contacting the handyman once before switching
e3: Fall back to the neighborhood backup handyman if unconfirmed
e4: Text Dad the evening before the visit so he expects someone at the door

### claude-haiku-b | gm121
Original: One week before we fly out, confirm our cat sitter's keys and feeding schedule while my spouse pauses the mail and checks everyone's passports, and remind us two nights before to charge all the travel gear.
Restated: Seven days before the flight, confirm the cat sitter's keys and feeding schedule, pause the mail and check everyone's passports, and remind us to charge travel gear 2 days before.
Points:
e1: Trigger trip prep one week before departure and gear-charging reminder two nights before
e2: Confirm cat sitter logistics in parallel with spouse pausing mail and checking passports
e3: Assign mail pause and passport checks to the spouse
e4: Send a reminder two nights before to charge travel gear

### claude-haiku-b | gm122
Original: If our flight time shifts, update the airport shuttle pickup first and hold the sitter's return date as tentative until the airline sends a confirmed itinerary.
Restated: If the flight time shifted, update the airport shuttle pickup first, and keep the sitter return date tentative until the airline sends a confirmed itinerary.
Points:
e1: Trigger itinerary updates whenever the flight time shifts
e2: Update airport shuttle pickup first before finalizing sitter return dates
e3: Hold the cat sitter's return date as tentative until the airline confirms the itinerary

### claude-haiku-b | gm123
Original: Remind me to book an oil change every 5,000 miles or every six months, whichever comes first, using the car's odometer reading rather than my trip-tracking app estimate.
Restated: Book an oil change every 5000 miles or six months.
Points:
e1: Trigger an oil-change reminder at 5,000 miles or six months, whichever comes first
e2: Use six months as the maximum calendar interval between oil changes
e3: Use the car's odometer reading rather than the trip-tracking app estimate
e4: Remind the driver to book the oil change

### claude-haiku-b | gm124
Original: Compare my fuel efficiency in miles per gallon against my winter and summer averages, and flag any drop of more than 10% so I remember to check tire pressure or air filters before a road trip.
Restated: Calculate mpg from miles driven and gallons used, compare this month's to the winter and summer averages, and if this month's is under 90% of the season average, remind me to check tire pressure or air filters before the road trip.
Points:
e1: Measure fuel efficiency in miles per gallon
e2: Compare current mpg against seasonal winter and summer averages
e3: Flag any efficiency drop exceeding 10%
e4: Flag drops so the driver checks tire pressure or air filters before a road trip

### claude-haiku-c | gm001
Original: Every morning at 5 AM, cut off wholesale cafe orders, group them by delivery route, round sourdough loaves up to full trays of 12, and text the lead baker the bake sheet.
Restated: Take the wholesale cafe orders, group them by delivery route, and text the lead baker the bake sheet every day at 5 AM.
Points:
e1: Cut off wholesale cafe orders every morning at 5 AM
e2: Round sourdough loaf quantities up to full trays of 12
e3: Text the finished bake sheet to the lead baker

### claude-haiku-c | gm002
Original: If a regular cafe calls in late after 5 AM, add their order only if the oven schedule hasn't locked and the head baker approves; otherwise bump them to tomorrow's first truck.
Restated: Add the late order to today's batch if the oven schedule isn't locked and the head baker approves; otherwise put it on tomorrow's first truck.
Points:
e1: Allow late orders after 5 AM only for regular cafes when the oven schedule is still unlocked
e2: Require head baker approval before adding a late order
e3: Fall back to bumping unapproved or too-late orders onto tomorrow's first truck

### claude-haiku-c | gm003
Original: Keep yesterday's bake counts alongside today's so I can spot sudden jumps, and flag any order more than 40% higher than usual because cafes sometimes mistype a zero.
Restated: Compare against yesterday's bake counts, and for orders more than 1.4 times the usual quantity, keep them and tell me.
Points:
e1: Display yesterday's bake counts alongside today's to spot sudden jumps
e2: Flag any order exceeding 40% above the cafe's usual volume
e3: Flag anomalies specifically to catch mistyped zeros before baking

### claude-haiku-c | gm004
Original: If we cancel a late add-on after printing the sheet, don't erase it—keep the earlier sheet version and send the driver a quick correction text so nothing gets misloaded.
Restated: Undo the late add-on and text the driver a correction to the loaded sheet.
Points:
e1: Keep the previously printed bake sheet version intact instead of erasing canceled add-ons
e2: Send the delivery driver a quick correction text for the cancellation
e3: Send the correction so the driver does not misload the truck

### claude-haiku-c | gm005
Original: At the end of each month, find the 15 slowest-moving lawn and garden items that have sat for over 60 days and mark them down 25%, rounded down to the nearest 99 cents.
Restated: At month end, take lawn and garden items unsold for more than 60 days, pick the 15 slowest sellers, and mark each down to 75% of its price.
Points:
e1: Run the clearance check at the end of every month
e2: Select the 15 slowest-moving lawn and garden items
e3: Restrict selection to items that have sat unsold for over 60 days
e4: Mark prices down 25% and round down to the nearest 99 cents

### claude-haiku-c | gm006
Original: Skip anything from our local nursery supplier even if it's slow, and trust our handwritten receiving binder over the register system when the stock counts disagree.
Restated: Skip stock from the local nursery supplier, and use the register count if it differs from the binder count, otherwise the binder count.
Points:
e1: Exclude items from the local nursery supplier even when slow-moving
e2: Trust the handwritten receiving binder over the register system when stock counts conflict

### claude-haiku-c | gm007
Original: Don't print the clearance shelf tags until my floor supervisor looks over the list and signs off, because we've accidentally discounted special customer holds before.
Restated: Hold printing the clearance shelf tags until the floor supervisor signs off.
Points:
e1: Gate clearance shelf-tag printing on sign-off from the floor supervisor
e2: Assign review ownership of the clearance list to the floor supervisor
e3: Require review to prevent accidentally discounting special customer holds

### claude-haiku-c | gm008
Original: Once a customer approves the repair estimate, order the parts and reserve a lift bay at the same time, and only move the car onto the active board after both the parts arrive and a mechanic is free.
Restated: When the customer approves, order the parts and reserve a lift bay together and wait for both; hold moving the car onto the active board until the parts have arrived and a mechanic is free.
Points:
e1: Wait for customer approval of the repair estimate before starting fulfillment
e2: Order parts and reserve a lift bay in parallel, joining only when both parts arrive and a mechanic is free
e3: Move the car onto the active board only after the parts and bay-mechanic readiness stage completes

### claude-haiku-c | gm009
Original: If a parts supplier doesn't confirm shipping within two hours, try our backup jobber; if nobody has the part today, call the customer before 3 PM to warn them it'll be an overnight stay.
Restated: Wait about 5 minutes for the shipping confirmation; if it's confirmed, continue, otherwise try the backup jobber for the part, and phone the customer by 3 PM that it's an overnight stay.
Points:
e1: Wait up to two hours for the primary supplier to confirm shipping
e2: Fall back to calling the backup jobber if the primary supplier does not confirm in time
e3: Call the customer before 3 PM if no supplier has the part today to warn of an overnight stay

### claude-haiku-c | gm010
Original: Mark extended-warranty jobs as provisional until the warranty company sends an authorization number, and retry checking with them every morning for three days before escalating to the shop manager.
Restated: Hold the extended-warranty job as provisional until the authorization number arrives; every morning check with the warranty company, up to 3 tries, then tell the shop manager it's not authorized after three days.
Points:
e1: Mark extended-warranty jobs as provisional until an authorization number arrives
e2: Retry checking the warranty company every morning for up to three days
e3: Escalate unresolved warranty authorizations to the shop manager after three days

### claude-haiku-c | gm011
Original: Every Tuesday afternoon, gather customer special-order slips, check our main distributor first and fall back to the indie press catalog if it's out of stock, then email customers whose books won't arrive within two weeks.
Restated: Every Tuesday afternoon, look for the book at the distributor, then the indie press, and email special-order customers that the book will be late if it's more than 14 days away.
Points:
e1: Gather customer special-order slips every Tuesday afternoon
e2: Check the main distributor first and fall back to the indie press catalog when out of stock
e3: Identify books that will not arrive within two weeks
e4: Email customers whose special orders exceed the two-week arrival window

### claude-haiku-c | gm012
Original: Hold prepaid orders in the back cabinet under Maya's name, and if a customer hasn't picked up a book after 30 days, remind them twice a week apart before putting it back on the floor.
Restated: Hold prepaid orders in the back cabinet under Maya's name, remind the customer twice a week two days apart until it's picked up, and after 30 days put the book back on the floor.
Points:
e1: Assign holding of prepaid special orders in the back cabinet to Maya
e2: Wait 30 days without pickup before starting overdue reminders
e3: Send two pickup reminders spaced one week apart
e4: Remind customers before returning unclaimed books to the sales floor

### claude-haiku-c | gm013
Original: Every Friday at 4 PM, total each crew's hours rounded to the nearest quarter-hour, add any mulch or sod receipts from the truck envelopes, and draft invoices for commercial properties first.
Restated: Every Friday at 4 PM, add up each crew's hours from the time entries, total the truck envelope receipts, and order draft invoices by property type.
Points:
e1: Run weekly crew invoicing every Friday at 4 PM
e2: Round each crew's worked hours to the nearest quarter-hour
e3: Draft invoices for commercial properties before drafting residential ones

### claude-haiku-c | gm014
Original: If a property manager disputed a visit last week, hold their invoice out of the batch until I check the before-and-after photos so we don't sour the relationship.
Restated: If there was a dispute last week, hold sending the property manager's invoice until the owner checks the before-and-after photos.
Points:
e1: Exclude from the Friday batch any property manager who disputed a visit last week
e2: Hold disputed invoices until the owner reviews before-and-after photos
e3: Hold disputed billing specifically to avoid souring the client relationship

### claude-haiku-c | gm015
Original: Compare this month's whole-bean pounds ordered by each cafe against their three-month average, pick the top 5 accounts that dropped the most, and ask our sales rep to check in with them.
Restated: Compare this month's orders to the three-month average, take the 5 biggest changes, and ask the sales rep to check in with those cafes.
Points:
e1: Compare each cafe's current-month whole-bean pounds against its three-month average
e2: Pick the top 5 accounts with the largest downward drop
e3: Assign follow-up outreach on the top 5 dropped accounts to the sales rep
e4: Ask the sales rep to check in personally with those cafe accounts

### claude-haiku-c | gm016
Original: Ignore seasonal drops for cafes that told us they close for winter break, and treat any weirdly small order as a possible switch to another roaster rather than a confirmed cancellation.
Restated: Skip cafes closed for winter break, and if an order is unusually small, tell me it's a possible switch to another roaster, not a confirmed cancellation.
Points:
e1: Ignore seasonal order drops for cafes known to close for winter break
e2: Settle what counts as a weirdly small order before flagging it
e3: Treat flagged small orders as a possible switch to another roaster rather than a confirmed cancellation

### claude-haiku-c | gm017
Original: Two days before each grooming appointment, text the pet owner to confirm and verify their dog's rabies shot is current; if they don't reply within 24 hours, call them once before opening the slot to the waitlist.
Restated: Two days before the appointment, text the pet owner to confirm the appointment and that the rabies shot is current, wait a day, then phone, and if the owner says no, open the slot to the waitlist.
Points:
e1: Trigger appointment confirmation outreach two days before each grooming slot
e2: Text the pet owner to confirm attendance and current rabies vaccination
e3: Wait 24 hours for a text reply before escalating
e4: Follow up with one phone call before releasing an unconfirmed slot to the waitlist

### claude-haiku-c | gm018
Original: For big nervous dogs that need extra patience, assign them only to Carla and never double-book her afternoon, because rushing them stresses out the whole salon.
Restated: Take dogs that need extra patience and book them with groomer Carla.
Points:
e1: Define which dogs count as big nervous dogs needing extra patience
e2: Assign big nervous dogs exclusively to Carla
e3: Prevent double-booking Carla's afternoon when she has one of these dogs
e4: Avoid double-booking so rushing anxious dogs does not stress the whole salon

### claude-haiku-c | gm019
Original: When a rush flyer job comes in, have design check the bleed margins first, wait for the client to sign off on the proof, and only then send it to the press queue.
Restated: Check the bleed margins, then wait up to 3 for the client's proof sign-off, then send to the press queue.
Points:
e1: Run design bleed-margin check first, then client proof sign-off, then press queue
e2: Have the design team own the bleed-margin check
e3: Block press queueing until the client signs off on the proof

### claude-haiku-c | gm020
Original: If the client asks for edits after approving the proof, save the previous proof as a numbered revision and recalculate the delivery promise based on current press availability rather than keeping the old deadline.
Restated: Recalculate the delivery promise from current press availability.
Points:
e1: Save the previously approved proof as a numbered revision when post-approval edits arrive
e2: Trigger revision handling whenever a client requests changes after proof approval
e3: Recalculate the delivery deadline from current press availability instead of keeping the original promise

### claude-haiku-c | gm021
Original: Track every student's signed permission slip, medical form, and $15 bus fee separately, and don't mark a student cleared for the wetlands trip until all three are turned in.
Restated: Hold marking a student cleared for the wetlands trip unless the permission slip is signed, the medical form turned in, and the bus fee paid.
Points:
e1: Track permission slip, medical form, and $15 bus fee independently and join all three before clearing a student
e2: Gate wetlands trip clearance until every required item is turned in

### claude-haiku-c | gm022
Original: Three days before the trip, send a reminder home to families missing any piece, unless the student is on the fee-waiver list from the counselor's office—in that case skip the payment reminder.
Restated: Three days before the trip, text families of students who haven't turned in everything a missing pieces reminder, and skip students on the fee-waiver list.
Points:
e1: Send missing-item reminders three days before the trip
e2: Send reminders home to families with any incomplete requirement
e3: Skip the payment reminder for students on the fee-waiver list
e4: Source fee-waiver eligibility specifically from the counselor's office list

### claude-haiku-c | gm023
Original: If the school nurse says a student's allergy paperwork is still pending, keep them on the tentative bus roster rather than dropping them, so we don't leave a kid out by mistake.
Restated: If a student's allergy paperwork is pending, keep them on the bus roster as tentative.
Points:
e1: Keep students with pending allergy paperwork on a tentative bus roster instead of dropping them
e2: Rely on the school nurse as the owner of allergy paperwork status
e3: Keep them tentative specifically to avoid mistakenly leaving a student behind

### claude-haiku-c | gm024
Original: On the morning of the trip, match the attendance office's absence sheet against my clipboard first, then hand the final headcount to the bus driver before we pull out.
Restated: Find who's on the clipboard roster but not on the absence sheet, count them, and hand the bus driver the number.
Points:
e1: Cross-check the attendance office's official absence sheet against the teacher's clipboard
e2: Complete the absence-sheet check first, then hand the final headcount to the bus driver before departure
e3: Deliver the final verified headcount to the bus driver

### claude-haiku-c | gm025
Original: Every Friday afternoon, pull students who missed three or more unexcused days in the past four weeks, rank them by most absences first, and assign the top 10 to our counselors for family outreach.
Restated: Every Friday afternoon, take students with at least 3 unexcused absences in 4 weeks, rank them, and hand the top 10 to the counselors.
Points:
e1: Run the truancy report every Friday afternoon
e2: Count unexcused absences occurring within the past four weeks
e3: Rank students by highest absence count and select the top 10
e4: Assign the top 10 students to school counselors for family outreach

### claude-haiku-c | gm026
Original: Compare each student's absences this month against last month so we can praise kids who improved, and don't count excused clinic visits even if a teacher forgot to update their homeroom sheet.
Restated: Compare this month's absences to last month's, and tell each student whose absences dropped that they improved.
Points:
e1: Compare each student's absences this month against last month
e2: Track monthly improvement so staff can praise students who improved
e3: Exclude excused clinic visits from unexcused absence totals
e4: Honor clinic records over an un-updated teacher homeroom sheet

### claude-haiku-c | gm027
Original: If a counselor can't reach a parent on the first phone call, try twice more at different times of day before switching to a mailed letter home.
Restated: Call the parent up to 3 times, and if they're not reached, mail a letter home.
Points:
e1: Retry reaching a parent by phone two more times at different times of day after a failed first call
e2: Fall back to mailing a letter home if all phone attempts fail
e3: Attempt personal phone outreach to parents before switching to mailed notices

### claude-haiku-c | gm028
Original: Every Monday morning, list books more than two weeks overdue by classroom, give each homeroom teacher a gentle slip for kids to check their backpacks, and wait a week before emailing parents.
Restated: Every Monday morning, take books more than 14 days overdue, group by classroom, tell each homeroom teacher about a gentle backpack-check slip, wait 7 days, then email parents about the overdue books.
Points:
e1: Generate the overdue classroom list every Monday morning
e2: Select books more than two weeks overdue and wait an additional week before parent emails
e3: Give homeroom teachers backpack-check slips first, then email parents a week later
e4: Use a gentle classroom reminder slip before escalating to parent emails

### claude-haiku-c | gm029
Original: If a book is marked lost and the family pays for it, let me reverse the charge cleanly if the book turns up under a bed later in the semester.
Restated: Undo the lost book charge.
Points:
e1: Trigger refund handling if a paid lost book turns up later in the semester
e2: Reverse the lost-book charge cleanly when the book is returned

### claude-haiku-c | gm030
Original: Keep track of books that are kind of beat up versus truly ruined so I can decide during summer inventory which ones to mend and which to replace.
Restated: Group the books by condition.
Points:
e1: Clarify the boundary between kind of beat up books and truly ruined ones
e2: Use the condition log during summer inventory review
e3: Distinguish wear levels to decide which books to mend versus replace

### claude-haiku-c | gm031
Original: Pair struggling math students with high school volunteer tutors who are free on the same afternoon, prioritizing 8th graders preparing for placement exams first.
Restated: Pair 8th grade students with volunteers free the same afternoon, and pair the other students with free volunteers too.
Points:
e1: Define what qualifies a student as struggling in math
e2: Match student availability and high school tutor availability on the same afternoon
e3: Prioritize 8th graders preparing for placement exams ahead of other students

### claude-haiku-c | gm032
Original: If a tutor cancels before noon, reassign their student to our standby room aide; if they cancel after noon, text the parent right away in case they want to pick their child up early.
Restated: If the tutor cancels before 12 PM, put the student with the standby room aide, otherwise text the parent that the tutor canceled and they can pick up early if needed.
Points:
e1: Branch cancellation handling depending on whether the tutor cancels before or after noon
e2: Reassign the student to the standby room aide as fallback for before-noon cancellations
e3: Text the parent immediately for after-noon cancellations to offer early pickup

### claude-haiku-c | gm033
Original: Before a grad student borrows a calibrated balance or pH meter, check that their safety training hasn't expired and require their advisor's sign-off for any loan longer than 48 hours.
Restated: Hold lending the meter if safety training has expired, and also if the loan is over 48 hours without advisor sign-off.
Points:
e1: Verify active safety training before allowing equipment checkout
e2: Require faculty advisor sign-off for any loan exceeding 48 hours
e3: Use 48 hours as the loan-duration threshold requiring advisor approval

### claude-haiku-c | gm034
Original: Log the calibration reading at checkout and again at return so we can spot instrument drift, rounding weight checks to the nearest tenth of a milligram.
Restated: Log the calibration reading at checkout and at return, and round the weight to 4 decimals for each calibration check.
Points:
e1: Compare the return calibration reading against the checkout reading to detect drift
e2: Capture both readings specifically to catch instrument calibration drift
e3: Round weight calibration checks to the nearest tenth of a milligram

### claude-haiku-c | gm035
Original: Collect senior portraits from the studio feed first, fall back to family-submitted photos if the studio didn't photograph them, and flag any blurry or awkwardly cropped shots for the photo editor to review.
Restated: Use the studio photo if taken, otherwise the family photo, and tell the photo editor to review portraits that are blurry or awkwardly cropped.
Points:
e1: Prefer the official studio photo feed as the primary portrait source
e2: Fall back to family-submitted photos only when no studio portrait exists
e3: Settle criteria for blurry or awkwardly cropped photos
e4: Route flagged portraits to the photo editor for review

### claude-haiku-c | gm036
Original: Don't lock the senior page spread until both the student confirms the spelling of their name and the front office verifies they're actually on the graduating list.
Restated: Hold locking the senior page spread until the student confirms the name spelling and they're on the graduating list.
Points:
e1: Gate locking the senior page spread on dual confirmation
e2: Require both student name-spelling confirmation and front-office graduation verification before locking
e3: Split verification ownership between the student and the front office

### claude-haiku-c | gm037
Original: Every morning by 7:30 AM, match the day's lunch menu against the nurse's official allergy list—not the parent portal notes—and prepare labeled alternative trays for every affected student.
Restated: By 7:30 AM every morning, match the lunch menu against the nurse's official allergy list and prepare a labeled alternative tray for each student on the list.
Points:
e1: Run the daily lunch-menu allergy check every morning by 7:30 AM
e2: Use the school nurse's official allergy list rather than parent portal notes
e3: Match the menu against the allergy list first, then prepare labeled alternative trays

### claude-haiku-c | gm038
Original: If a supplier swaps in a substitute bread brand at delivery, pause serving it immediately until the kitchen lead checks the ingredient label and clears it, so nobody has a reaction.
Restated: Pause serving the substitute bread until the kitchen lead clears the ingredient label, and tell the kitchen lead to check the label.
Points:
e1: Trigger an immediate serving pause if a supplier delivers a substitute bread brand
e2: Require kitchen lead label check and clearance before serving the substitute
e3: Assign ingredient-label clearance to the kitchen lead
e4: Pause serving specifically to prevent student allergic reactions

### claude-haiku-c | gm039
Original: Every Wednesday and Saturday morning, weigh incoming grocery rescue crates in pounds, sort perishables ahead of shelf-stable boxes, and put anything expiring within two days at the front of the line.
Restated: Every Wednesday and Saturday morning, weigh each crate and order the crates by days to expiry.
Points:
e1: Run rescue-crate intake every Wednesday and Saturday morning
e2: Weigh incoming grocery rescue crates in pounds
e3: Sort perishable crates ahead of shelf-stable boxes
e4: Prioritize items expiring within two days at the front of the distribution line

### claude-haiku-c | gm040
Original: If the cold-truck driver is running more than 30 minutes late, text our morning volunteers to push setup back so people aren't standing around in the cold.
Restated: If the truck is more than 30 minutes late, text the morning volunteers to push setup back.
Points:
e1: Trigger volunteer notice when the cold-truck driver is more than 30 minutes late
e2: Use 30 minutes of delay as the threshold for pushing setup back
e3: Text morning volunteers to delay arrival for setup
e4: Delay setup so volunteers are not waiting outside in the cold

### claude-haiku-c | gm041
Original: Estimate household boxes using last month's turnout plus a rough 15% cushion, and mark that number tentative until check-in closes at 10 AM.
Restated: Estimate last month's turnout times 1.15 and mark it tentative until check-in closes at 10 AM.
Points:
e1: Base household box estimates on last month's turnout plus a 15% cushion
e2: Mark the box estimate as tentative until final check-in closes
e3: Lock final turnout count when check-in closes at 10 AM

### claude-haiku-c | gm042
Original: After distribution, compare what was left over against what we received so our buyer knows which bulk items to trim next week, and keep our board treasurer's poundage tally separate from our rough dock count.
Restated: Subtract leftover by item from received by item and tell the buyer.
Points:
e1: Compare leftover stock against received quantities after distribution
e2: Track leftover deltas so the buyer knows which bulk items to trim next week
e3: Keep the board treasurer's official poundage tally separate from rough dock estimates

### claude-haiku-c | gm043
Original: When a foster dog is cleared medically by the vet and passes its behavior check with our trainer, open the adoption listing and notify the top 3 approved applicants on the waitlist.
Restated: When the vet has cleared the dog and the behavior check passed, open the adoption listing and text the top 3 approved waitlist applicants that the dog is available.
Points:
e1: Wait for both vet medical clearance and trainer behavior sign-off before opening adoption
e2: Gate publishing the adoption listing on dual clearance
e3: Select the top 3 approved applicants from the waitlist
e4: Notify the top 3 approved waitlist applicants once listed

### claude-haiku-c | gm044
Original: Give the first applicant 24 hours to reply and schedule a meet-and-greet; if they don't answer after one reminder text, move down to the next person on the list.
Restated: Wait a day for the first applicant's reply; if yes, schedule the meet-and-greet, otherwise try the next applicants, and remind the first applicant once about the meet-and-greet.
Points:
e1: Give the first applicant 24 hours to reply and book a meet-and-greet
e2: Send one reminder text before treating the applicant as unresponsive
e3: Fall back to the next applicant on the waitlist if no response arrives
e4: Reach out via reminder text before advancing the waitlist

### claude-haiku-c | gm045
Original: If an adoption falls through during the two-week trial home stay, reopen the dog's earlier profile with its foster notes intact instead of starting from scratch.
Restated: Reopen the dog's earlier profile with the foster notes.
Points:
e1: Handle failed adoptions occurring during the trial home stay
e2: Define the trial home stay window as two weeks
e3: Reopen the dog's prior profile version with foster notes intact rather than creating a blank profile

### claude-haiku-c | gm046
Original: Members can borrow up to 5 tools for 7 days; when a power tool comes back, put it on the inspection bench first and don't return it to the shelf until a shop volunteer checks the cord and blade.
Restated: Lend a tool for 7 days, hold lending if more than 5 tools are borrowed, and check the cord and blade on the inspection bench before returning the tool to the shelf.
Points:
e1: Cap member loans at 5 tools for a 7-day borrowing window
e2: Route returned power tools to the inspection bench before returning them to the shelf
e3: Block re-shelving until cord and blade inspection passes
e4: Assign power-tool safety inspection to a shop volunteer

### claude-haiku-c | gm047
Original: If someone returns a tool late, waive the $1-a-day fee automatically the first time, and send a friendly reminder every three days up to three times before pausing their borrowing privileges.
Restated: Waive the late fee if it's a member's first late return, remind them every three days up to 3 times, then pause borrowing privileges.
Points:
e1: Waive late fees only for a member's first late return
e2: Apply the $1-a-day late fee by default on subsequent late returns
e3: Repeat reminders every three days up to three attempts before pausing borrowing
e4: Send friendly late reminders before suspending privileges

### claude-haiku-c | gm048
Original: Flag tools that feel sketchy or get frequent complaints even if they pass a quick glance, because keeping neighbors safe matters more than keeping shelves full.
Restated: Pick out tools that are sketchy or have more than 2 complaints and tell the shop lead.
Points:
e1: Settle what makes a tool feel sketchy or receive frequent complaints
e2: Flag questionable tools for withdrawal even when they pass a visual check
e3: Prioritize neighbor safety over keeping tool shelves fully stocked

### claude-haiku-c | gm049
Original: Ten days before each quarterly grant deadline, pull expenses tagged to that program from our bookkeeping ledger rather than staff spreadsheets, and round grant budget totals to the nearest whole dollar.
Restated: Ten days before the quarterly grant deadline, pull program expenses from the bookkeeping ledger, and round the grant budget total to whole dollars.
Points:
e1: Start pulling quarterly grant expenses ten days before each grant deadline
e2: Source program expenses from the bookkeeping ledger rather than staff spreadsheets
e3: Round grant budget totals to the nearest whole dollar

### claude-haiku-c | gm050
Original: Have the program director review the narrative and the finance lead verify the numbers in parallel, and don't submit the packet until the executive director signs off on both.
Restated: Have the program director review the narrative and finance lead verify the numbers together, and hold submitting the packet until the executive director signs off on both.
Points:
e1: Run program-director narrative review and finance-lead number verification in parallel
e2: Assign narrative review, number verification, and final sign-off to three distinct leaders
e3: Block grant packet submission until the executive director signs off on both parallel reviews

### claude-haiku-c | gm051
Original: Every February 1, email returning gardeners to renew their plots by March 1; if a gardener hasn't logged their 6 volunteer workday hours from last year, hold their renewal for board review.
Restated: Every February 1, email returning gardeners to renew by March 1, and hold the renewal for board review if their workday hours last year were under 6.
Points:
e1: Send returning-gardener renewal emails every February 1
e2: Require plot renewals to be submitted by March 1
e3: Identify returning gardeners who logged fewer than 6 volunteer workday hours last year
e4: Hold renewals missing workday hours for board review instead of auto-approving

### claude-haiku-c | gm052
Original: Any unclaimed plots after March 1 go to the waitlist in sign-up order, with priority given to seniors who need raised accessible beds.
Restated: Order the waitlist by sign-up date, then take seniors who need a raised bed, and combine them with the waitlist.
Points:
e1: Release unclaimed plots immediately after the March 1 cutoff
e2: Assign unclaimed plots in waitlist sign-up order by default
e3: Prioritize seniors needing raised accessible beds ahead of general waitlist order

### claude-haiku-c | gm053
Original: Whenever a severe storm watch is issued, text our certified chainsaw and generator volunteers to ask who's available for 4-hour shifts, and build a tentative roster as replies come in.
Restated: When there's a severe storm watch, text certified volunteers asking who can do 4-hour shifts, and build a tentative roster from the replies until it's complete.
Points:
e1: Trigger volunteer outreach whenever a severe storm watch is issued
e2: Text certified chainsaw and generator volunteers to ask for shift availability
e3: Organize volunteer availability into 4-hour shifts
e4: Maintain the shift roster as tentative while replies are still arriving

### claude-haiku-c | gm054
Original: Never send a solo volunteer to a flooded street—pair every driver with a spotter, and let the shift lead override a pairing if road conditions change suddenly.
Restated: Pair up drivers with a spotter when one is available.
Points:
e1: Prohibit dispatching any solo volunteer to a flooded street
e2: Pair every dispatched driver with a designated spotter
e3: Allow the shift lead to override pairings if road conditions shift suddenly

### claude-haiku-c | gm055
Original: Every Friday, find new donations from the past week, pull out the top 10 gifts and any first-time donors who gave a generous amount, and assign them handwritten thank-you cards from board members.
Restated: Every Friday, take donations from the last week, the top 10 by amount, plus first-time donors, and hand them to the board members.
Points:
e1: Review newly received donations every Friday for the past week
e2: Pull the top 10 donations by gift size
e3: Define what threshold counts as a generous first-time gift
e4: Assign handwritten thank-you cards to board members

### claude-haiku-c | gm056
Original: Check whether a donor's total giving this year is higher or lower than last year before drafting the note, so our board members thank loyal supporters appropriately.
Restated: Compare this year's giving to last year's: thank them for growing support if it's up, otherwise for loyal support.
Points:
e1: Compare each donor's year-to-date giving against their prior-year total
e2: Check the year-over-year giving comparison before drafting the thank-you note
e3: Check giving history so board members recognize loyal supporters appropriately

### claude-haiku-c | gm057
Original: As lab results come in from the reference lab, sort urgent abnormal values to the top, route them straight to the ordering doctor first, and hold routine normal labs for our afternoon patient calls.
Restated: Take abnormal lab results ordered by urgency and hand them to the ordering doctor, holding routine normal labs for the afternoon patient call.
Points:
e1: Process lab results as they arrive from the reference lab
e2: Sort urgent abnormal results to the top of the queue
e3: Route urgent abnormal results to the doctor first and hold normal labs for afternoon calls
e4: Route urgent labs to the ordering doctor

### claude-haiku-c | gm058
Original: If the ordering doctor is off shift and hasn't reviewed an urgent result within two hours, escalate it to the on-call physician so nothing waits overnight.
Restated: Wait about 5 minutes for the doctor's review, and if it isn't reviewed, hand the urgent result to the on-call physician.
Points:
e1: Detect when the ordering doctor is off shift and has not reviewed an urgent lab
e2: Escalate if review has not happened within two hours
e3: Escalate to the on-call physician as the fallback reviewer
e4: Escalate promptly so urgent abnormal labs never wait overnight

### claude-haiku-c | gm059
Original: When calling a patient with follow-up instructions, try up to three times over two days; if they still don't answer, send a certified letter and note that delivery is unconfirmed.
Restated: Call the patient up to 3 times, and if they never answer, send the follow-up instructions by certified letter.
Points:
e1: Attempt phone contact up to three times before changing channels
e2: Spread the three call attempts across two days
e3: Send a certified letter when phone outreach fails
e4: Record delivery status as unconfirmed until certified mail receipt is verified

### claude-haiku-c | gm060
Original: If the lab later issues a corrected report, keep the original result visible in the chart alongside the amendment and alert the doctor immediately about what changed.
Restated: Put the chart entries together with the corrected report and tell the ordering doctor what changed in the amendment.
Points:
e1: Keep the original lab result visible alongside any later corrected report
e2: Highlight specifically what values changed in the amended report
e3: Alert the doctor immediately when a corrected lab report arrives

### claude-haiku-c | gm061
Original: Two days after each knee-rehab visit, text the patient to ask how their pain level compares to their session baseline and whether they've done their stretches.
Restated: Two days after the visit, text the patient asking pain level versus session baseline and whether the stretches are done.
Points:
e1: Trigger a patient check-in text two days after each knee-rehab visit
e2: Text the patient asking about current pain and stretch completion
e3: Compare reported pain level against the patient's session baseline

### claude-haiku-c | gm062
Original: If they report sharp swelling or pain jumping by more than 3 points, flag me before their next appointment so I can adjust their plan instead of letting them push through it.
Restated: Take patients with sharp swelling or a pain change over 3 and tell me a day before the next appointment.
Points:
e1: Flag patients reporting sharp swelling or a pain jump of more than 3 points
e2: Clarify what wording from patients counts as sharp swelling
e3: Route pain-spike flags directly to the physical therapist before the next visit
e4: Review spikes early so the therapist can adjust the plan instead of letting the patient push through

