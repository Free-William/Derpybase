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
- do: {1} done (move, measure, play, check, publish, post...) by whoever runs this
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
- rounded up to a multiple of: {1} rounded up to a whole number of steps of {2}, given as that total
- rounded down to a multiple of: {1} rounded down to a whole number of steps of {2}, given as that total
- according to: {1}, as {2} gives it
- can: {1} can {2}
- who can: those of {1} who can {2}
- rounded to a multiple of: {1} rounded to the nearest step of {2}, a half going away from zero

How to write it:
- When the ask gives a reason, even a short 'for X', write it with because().
- When the ask names a person for a step, write that step with hand to() or message(), naming them.
- When the ask says where a fact came from, keep it with according to().
- When a word in the ask could mean two things, ask a settling question instead of picking one.
- When the ask is to summarize, explain, write or draw, hand that step over with your way().
- When a person does a step and no word fits (move, measure, play), write do() or hand to(), not missing:.

Answer EACH numbered request below on its own, as if it were the only one.

[fg01] Count how many isolation-room turnover tickets waited more than 45 minutes yesterday, pulling timestamps from the pager dispatch log for the monthly infection-control huddle.
[fg02] For any wing with three or more slow turnovers, have the night porter lead walk the supply closet and restock mop heads before 6 a.m.
[fg03] Only the EVS supervisor or charge housekeeper can close a biohazard-spill work order; trainees may flag a room ready but cannot sign it off.
[fg04] Sum soiled linen weight by ward for the week from the scale tickets in the basement chute room, rounded up to the nearest 5 kg for vendor billing.
[fg05] If a ward's cart feels unusually damp or smells sour, wheel it straight to the quarantine bay and clip a red tag onto the handle.
[fg06] List meal trays delivered late to the fourth floor today using the kitchen conveyor scan sheet, and group the totals by shift.
[fg07] Convert bulk broth stock from quarts to liters to two decimal places and flag anything that looks cloudy for the food-safety inspector.
[fg08] Average shuttle loop times between the employee garage and East Entrance during heavy rain, rounded to the nearest half-minute, so HR can adjust shift grace periods.
[fg09] When the ticket arm jams during shift change, lift the gate manually with the override key and tell the security desk on channel 2.
[fg10] Rank incoming container vessels by overdue berth hours using the harbor master's morning tide PDF, keeping only ships with crane gangs already assigned.
[fg11] Before starting a lift on an older hull, have the hatch clerk inspect the twist-lock pins by hand and hold the crane if any look bent.
[fg12] Only a certified crane superintendent can authorize a tandem lift over 40 metric tons; shift planners can draft the sequence but cannot clear the hoist.
[fg13] Find refrigerated boxes whose plug-in temperature drifted more than 1.5 degrees Celsius from the manifest setpoint, using the handheld wand export from the 4 a.m. round.
[fg14] When a cold-chain box trips its breaker twice in one night, the reefer mechanic resets the relay on the catwalk and hangs a yellow repair tag for customs.
[fg15] Match outbound drayage gate tickets against the bonded release list by bill-of-lading number from the EDI customs feed and list trucks missing a release stamp for the shift hold board.
[fg16] Convert gross chassis weights from pounds to short tons rounded to two decimal places, and hold any rig near the bridge limit until the yard boss checks the axle spacing.
[fg17] Count chassis parked in overflow lot C for more than 72 hours, rounded down to whole days, for demurrage waivers.
[fg18] If the license-plate camera fogs over, have the gatehouse clerk step outside with a flashlight, write the plate on the paper clipboard, and radio lane 3.
[fg19] Total comp and rush tickets issued per performance this week from the will-call ledger, so the producer can compare walk-up demand against advance sales.
[fg20] Only the box office manager or season-desk lead may waive the exchange fee; part-time sellers can hold seats for 24 hours but cannot zero out the charge.
[fg21] On a really busy matinee, have two ushers open the side lobby doors ten minutes early and stack extra playbills on the brass rail.
[fg22] List patrons who requested aisle transfer seats or captioning glasses for Friday's show, cross-checking the web form against the phone-message notebook.
[fg23] Before doors open, have the front-of-house captain wipe every captioning headset lens with a dry cloth, test the battery light, and tuck a spare pair behind row G for late arrivals.
[fg24] Find school groups whose 25% deposit is due within 10 days, rounding each balance up to the nearest dollar for the mailed invoice.
[fg25] Reconcile nightly cash-drawer slips against card terminal batches and flag any variance larger than $2.00 for the morning deposit bag.
[fg26] If the thermal ticket printer runs out of stock mid-line, have the senior clerk hand-number pink voucher stubs and alert the lobby door checker.
[fg27] Count unclaimed artist-pass envelopes left after curtain from the clipboard by the stage door, keeping only names that look unfamiliar for security.
[fg28] List assigned plots that have had zero volunteer work-day hours logged in the last 30 days, based on the waterproof binder in the shed, for the monthly stewardship check.
[fg29] Skip any plot that looks actively tended even if the binder is blank, and drop a polite reminder card into the member's cubby for spring renewal.
[fg30] Only the plot steward and board chair can reassign an abandoned bed; section captains may post a two-week notice but cannot hand out keys.
[fg31] Sum rain-barrel capture in gallons by week from the chalk marks on the cistern wall, and convert the monthly total to liters rounded to the nearest 10 liters for the city grant report.
[fg32] When bin 2 feels mostly cool in the middle, have two weekend volunteers fork it over into bin 3 and soak any dry pockets with the hose.
[fg33] Match borrowed wheelbarrows and broadforks on the checkout board against what is hanging on the hooks Sunday night, and list missing tools.
[fg34] Tighten any loose spade bolts with the wrench on the pegboard and hang a bright tape flag on handles that feel splintered so nobody gets hurt.
[fg35] Total seed-packet donations by crop family and round cash jar receipts to the nearest $0.25, keeping heirloom varieties separate for the autumn catalog.
[fg36] If a jar of bean seeds looks damp or slightly moldy, set it aside in the quarantine crate and text the seed-swap treasurer before anyone trades it.
[fg37] Count marriage licenses issued this month whose 60-day ceremony window closes within the next week, pulling dates from the counter register for courtesy reminders.
[fg38] Only a sworn deputy clerk may witness the oath and affix the raised seal; seasonal interns can verify photo IDs and print the draft form but cannot sign the certificate.
[fg39] Calculate recording fees per parcel deed from the page count, rounding partial pages up to whole pages and showing total acreage to three decimal places for the assessor feed.
[fg40] If a scanned 1920s deed looks too faint to read the lot bounds, have the archivist pull the leather liber book from vault B and photograph the page under natural light.
[fg41] Match returned absentee ballot envelopes against the voter roll by precinct and flag duplicates before the canvass board meets.
[fg42] When a pollbook tablet loses Wi-Fi on election morning, switch to the printed paper binder in the blue tote and have two bipartisan judges initial every manual lookup.
[fg43] Rank mail-in birth-certificate requests by business days waiting, separating rush passport requests for the morning desk tray.
[fg44] Reconcile money orders and check stubs against the fee ledger at 4:30 p.m., rounding postage reimbursements to the nearest cent, and lock the pouch in safe 2.
[fg45] List Saturday fields that got more than 0.75 inches of rain since midnight according to the park gauge SMS, so coaches can shift U10 games to turf.
[fg46] Walk the infield of any borderline diamond in cleats; if the pitcher's mound squelches, cancel the morning slot and tape a rainout sheet to the dugout fence.
[fg47] Sum missing jerseys and shin guards by division from the coach sign-out clipboard, rounding bulk reorder counts up to the nearest half-dozen for the screen printer.
[fg48] Check every catcher's helmet strap by hand, toss cracked masks into the scrap bin, and leave usable spares on the top rack for playoffs.
[fg49] Find weekend matches that still lack a center referee within 48 hours of kickoff, using the assignor spreadsheet, and list certified refs who worked fewer than two games.
[fg50] Only the head referee assigner may approve a junior ref for U14 games; team coaches can suggest substitutes during a no-show but cannot finalize the assignment.
[fg51] Group snack-stand sales by item and round net fundraiser profit to the nearest $5 for the parents' newsletter.
[fg52] When the portable freezer hums loudly or feels lukewarm inside, move the popsicles into the ice chest and call the league treasurer right away.
[fg53] Count items checked in today by repair station from the numbered paper tickets, separating fixed, needs-part, and unfixable outcomes for our city waste-diversion log.
[fg54] Estimate avoided landfill weight in kilograms to one decimal place using the hanging luggage scale, and skip items that feel too heavy to lift safely alone.
[fg55] Only a qualified electrical fixer may open a microwave or mains-powered heater; apprentice volunteers may tighten knobs and clean vents but cannot touch live wiring.
[fg56] Before plugging a toaster back in, have the electrical fixer unplug the test strip, inspect the cord for frayed fabric, and check continuity with the multimeter so nobody trips the hall breaker.
[fg57] List garments still waiting on zipper pulls or darning yarn longer than 20 minutes from the chalk queue board, so the host can check whether the owner is still in the hall.
[fg58] If a wool sweater looks moth-eaten in several spots, have the mending coach pin a paper note with yarn weight in grams to the sleeve and show the owner a simple visible-mend stitch.
[fg59] Match fuses and thermal cutoffs taken from the parts caddy against the restock tally sheet from the supply locker, flagging any bin with fewer than five pieces left for next month's order.
[fg60] When the community hall runs low on extension cords during a crowded afternoon, borrow two reels from the caretaker's closet and tape down every cable across the walkway.


WRITE YOUR ANSWERS to the file named in your task, in exactly this shape for every item, nothing else:
### <id, e.g. f4cd010 or fg01>
<your lines>
