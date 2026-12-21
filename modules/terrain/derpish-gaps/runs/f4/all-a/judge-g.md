For each block: a reader saw only a rewritten version of the original request and restated it. For each point of the original, answer kept if the restatement carries that point (same meaning, any wording) or lost if it doesn't.

### r | fg01
Original: Count how many isolation-room turnover tickets waited more than 45 minutes yesterday, pulling timestamps from the pager dispatch log for the monthly infection-control huddle.
Restated: Using the pager dispatch log for yesterday's isolation-room turnover tickets, count the ones where done time minus opened time was more than 45 minutes, for the monthly infection-control huddle.
Points:
e1: count isolation-room turnover tickets waiting over 45 minutes yesterday
e2: pull timestamps from the pager dispatch log
e3: for the monthly infection-control huddle

### r | fg02
Original: For any wing with three or more slow turnovers, have the night porter lead walk the supply closet and restock mop heads before 6 a.m.
Restated: Keep the wings with at least 3 slow turnovers, and have the night porter lead walk the supply closet and restock mop heads by 6 a.m.
Points:
e1: wings with 3 or more slow turnovers
e2: night porter lead performs the check and restock
e3: walk the supply closet and physically restock mop heads before 6 a.m.

### r | fg03
Original: Only the EVS supervisor or charge housekeeper can close a biohazard-spill work order; trainees may flag a room ready but cannot sign it off.
Restated: The EVS supervisor or charge housekeeper can close a biohazard-spill work order. Trainees can flag a room ready but can't sign off a room.
Points:
e1: only EVS supervisor or charge housekeeper may close biohazard-spill work orders
e2: trainees may flag a room ready but cannot sign it off
e3: distinguish biohazard-spill work orders from ordinary tickets

### r | fg04
Original: Sum soiled linen weight by ward for the week from the scale tickets in the basement chute room, rounded up to the nearest 5 kg for vendor billing.
Restated: Take soiled linen weight by ward for the week from the scale tickets in the basement chute room, keep this week's, and add up the weight for each ward. Round it up to a multiple of 5, for vendor billing.
Points:
e1: sum soiled linen weight by ward for the week
e2: source weights from basement chute room scale tickets
e3: round weight up to the nearest 5 kg
e4: for vendor billing

### r | fg05
Original: If a ward's cart feels unusually damp or smells sour, wheel it straight to the quarantine bay and clip a red tag onto the handle.
Restated: If a ward's cart feels unusually damp or smells sour, wheel it straight to the quarantine bay and clip a red tag onto the handle; otherwise carry on.
Points:
e1: vague sensory trigger: unusually damp or smells sour
e2: wheel the cart to the quarantine bay and clip a red tag to the handle
e3: linen cart runner handles the diversion

### r | fg06
Original: List meal trays delivered late to the fourth floor today using the kitchen conveyor scan sheet, and group the totals by shift.
Restated: From the kitchen conveyor scan sheet, take the meal trays delivered late to the fourth floor today and add up the trays for each shift.
Points:
e1: filter to late fourth-floor meal trays today
e2: group late-tray counts by shift
e3: use the kitchen conveyor scan sheet as source

### r | fg07
Original: Convert bulk broth stock from quarts to liters to two decimal places and flag anything that looks cloudy for the food-safety inspector.
Restated: Multiply the bulk broth stock in quarts by 0.946353 and round to 2, because the food-safety inspector should look at the cloudy stock.
Points:
e1: convert quarts to liters rounded to two decimal places
e2: flag stock that looks cloudy
e3: for the food-safety inspector

### r | fg08
Original: Average shuttle loop times between the employee garage and East Entrance during heavy rain, rounded to the nearest half-minute, so HR can adjust shift grace periods.
Restated: Take the average of the shuttle loop times between the employee garage and East Entrance during heavy rain, rounded to a multiple of 0.5, so HR can adjust shift grace periods.
Points:
e1: average shuttle loop times between employee garage and East Entrance
e2: filter to periods of heavy rain
e3: round average to the nearest half-minute
e4: so HR can adjust shift grace periods

### r | fg09
Original: When the ticket arm jams during shift change, lift the gate manually with the override key and tell the security desk on channel 2.
Restated: When the ticket arm jams during shift change, lift the gate manually with the override key, and message the security desk on channel 2 that the gate was lifted manually.
Points:
e1: fallback when ticket arm jams during shift change
e2: lift the gate manually using the override key
e3: notify the security desk on channel 2

### r | fg10
Original: Rank incoming container vessels by overdue berth hours using the harbor master's morning tide PDF, keeping only ships with crane gangs already assigned.
Restated: Take the incoming container vessels from the harbor master's morning tide PDF, keep the ones with crane gangs already assigned, and put them in order of overdue berth hours.
Points:
e1: rank vessels by overdue berth hours
e2: keep only ships with assigned crane gangs
e3: source timing from harbor master's morning tide PDF

### r | fg11
Original: Before starting a lift on an older hull, have the hatch clerk inspect the twist-lock pins by hand and hold the crane if any look bent.
Restated: Before starting a lift on an older hull, have the hatch clerk inspect the twist-lock pins by hand. Hold the lift if a twist-lock pin looks bent.
Points:
e1: hatch clerk performs the inspection
e2: inspect twist-lock pins by hand before lifting
e3: vague conditions: older hull and pins that look bent
e4: hold the crane if any pin fails inspection

### r | fg12
Original: Only a certified crane superintendent can authorize a tandem lift over 40 metric tons; shift planners can draft the sequence but cannot clear the hoist.
Restated: A certified crane superintendent can authorize a tandem lift over 40 metric tons. Shift planners can draft the sequence but can't clear the hoist.
Points:
e1: only certified crane superintendent may authorize tandem lift over 40 metric tons
e2: shift planners may draft the sequence but cannot clear the hoist
e3: threshold measured in metric tons (40 t)

### r | fg13
Original: Find refrigerated boxes whose plug-in temperature drifted more than 1.5 degrees Celsius from the manifest setpoint, using the handheld wand export from the 4 a.m. round.
Restated: From the handheld wand export from the 4 a.m. round, keep the refrigerated boxes whose plug-in temperature minus the manifest setpoint is more than 1.5.
Points:
e1: flag containers drifting more than 1.5 C from manifest setpoint
e2: temperature unit in degrees Celsius to 0.1/1.5 precision
e3: source readings from the 4 a.m. handheld wand export

### r | fg14
Original: When a cold-chain box trips its breaker twice in one night, the reefer mechanic resets the relay on the catwalk and hangs a yellow repair tag for customs.
Restated: When a cold-chain box trips its breaker twice in one night, have the reefer mechanic reset the relay on the catwalk and hang a yellow repair tag for customs.
Points:
e1: containers tripping breaker twice in one night
e2: reefer mechanic performs the reset and tagging
e3: reset the relay on the catwalk and hang a yellow repair tag
e4: for customs

### r | fg15
Original: Match outbound drayage gate tickets against the bonded release list by bill-of-lading number from the EDI customs feed and list trucks missing a release stamp for the shift hold board.
Restated: Using the bonded release list from the EDI customs feed, find the outbound drayage gate tickets that are not on it, and list the trucks missing a release stamp, for the shift hold board.
Points:
e1: match outbound gate tickets to bonded release list by bill-of-lading
e2: source bonded release list from the EDI customs feed
e3: list trucks missing a release stamp
e4: for the shift hold board

### r | fg16
Original: Convert gross chassis weights from pounds to short tons rounded to two decimal places, and hold any rig near the bridge limit until the yard boss checks the axle spacing.
Restated: Divide the gross chassis weights in pounds by 2000 and round to 2. Hold the rig, waiting for the yard boss to check the axle spacing, if it is near the bridge limit.
Points:
e1: convert pounds to short tons rounded to two decimal places
e2: vague threshold: near the bridge limit
e3: yard boss checks axle spacing before releasing rig

### r | fg17
Original: Count chassis parked in overflow lot C for more than 72 hours, rounded down to whole days, for demurrage waivers.
Restated: Count the chassis in overflow lot C that have been parked more than 72 hours, for demurrage waivers.
Points:
e1: identify chassis parked in overflow lot C over 72 hours
e2: round duration down to whole days
e3: for demurrage waivers

### r | fg18
Original: If the license-plate camera fogs over, have the gatehouse clerk step outside with a flashlight, write the plate on the paper clipboard, and radio lane 3.
Restated: If the license-plate camera fogs over, have the gatehouse clerk step outside with a flashlight, write the plate on the paper clipboard, and radio lane 3; otherwise carry on.
Points:
e1: fallback when license-plate camera fogs over
e2: gatehouse clerk executes the manual check
e3: step outside with flashlight and write plate on paper clipboard
e4: radio lane 3

### r | fg19
Original: Total comp and rush tickets issued per performance this week from the will-call ledger, so the producer can compare walk-up demand against advance sales.
Restated: For each performance this week, total the comp and rush tickets issued from the will-call ledger, so the producer can compare walk-up demand against advance sales.
Points:
e1: total comp and rush tickets per performance this week
e2: source from the will-call ledger
e3: so producer can compare walk-up demand against advance sales

### r | fg20
Original: Only the box office manager or season-desk lead may waive the exchange fee; part-time sellers can hold seats for 24 hours but cannot zero out the charge.
Restated: The box office manager or season-desk lead can waive the exchange fee. Part-time sellers can hold seats for 24 hours but can't zero out the charge.
Points:
e1: only box office manager or season-desk lead may waive exchange fee
e2: part-time sellers may hold seats for 24 hours but cannot zero out charge
e3: 24-hour seat hold window

### r | fg21
Original: On a really busy matinee, have two ushers open the side lobby doors ten minutes early and stack extra playbills on the brass rail.
Restated: When it's a really busy matinee, have two ushers open the side lobby doors ten minutes ahead of the matinee, and have two ushers stack extra playbills on the brass rail.
Points:
e1: vague trigger: really busy matinee
e2: two ushers carry out the lobby prep
e3: open side lobby doors 10 minutes early and stack playbills on brass rail

### r | fg22
Original: List patrons who requested aisle transfer seats or captioning glasses for Friday's show, cross-checking the web form against the phone-message notebook.
Restated: Take the aisle transfer or captioning requests for Friday's show from the web form and from the phone-message notebook, and list the patrons who requested them.
Points:
e1: list patrons requesting aisle transfer seats or captioning glasses for Friday
e2: cross-check web form against phone-message notebook
e3: source includes the handwritten phone-message notebook

### r | fg23
Original: Before doors open, have the front-of-house captain wipe every captioning headset lens with a dry cloth, test the battery light, and tuck a spare pair behind row G for late arrivals.
Restated: Have the front-of-house captain wipe every captioning headset lens with a dry cloth, test the battery light, and tuck a spare pair behind row G for late arrivals, done before doors open.
Points:
e1: front-of-house captain performs the headset prep
e2: wipe headset lenses and test each battery light before doors open
e3: tuck a spare pair behind row G
e4: for late arrivals

### r | fg24
Original: Find school groups whose 25% deposit is due within 10 days, rounding each balance up to the nearest dollar for the mailed invoice.
Restated: Keep the school groups whose deposit due date is within 10 days of today, and round each group's balance up to 0 decimals, for the mailed invoice.
Points:
e1: find school groups with 25% deposit due within 10 days
e2: round each balance up to the nearest whole dollar
e3: for the mailed invoice

### r | fg25
Original: Reconcile nightly cash-drawer slips against card terminal batches and flag any variance larger than $2.00 for the morning deposit bag.
Restated: Keep the nightly variances between cash-drawer slips and card terminal batches that are more than $2.00, and flag each one, for the morning deposit bag.
Points:
e1: reconcile cash-drawer slips against card terminal batches
e2: flag variance over $2.00
e3: for the morning deposit bag

### r | fg26
Original: If the thermal ticket printer runs out of stock mid-line, have the senior clerk hand-number pink voucher stubs and alert the lobby door checker.
Restated: If the thermal ticket printer runs out of stock mid-line, have the senior clerk hand-number pink voucher stubs and message the lobby door checker by a call that the printer is out of stock; otherwise carry on.
Points:
e1: fallback when thermal ticket printer runs out mid-line
e2: senior clerk writes the vouchers
e3: hand-number pink voucher stubs
e4: alert the lobby door checker

### r | fg27
Original: Count unclaimed artist-pass envelopes left after curtain from the clipboard by the stage door, keeping only names that look unfamiliar for security.
Restated: From the clipboard by the stage door, take the unclaimed artist-pass envelopes left after curtain and count the ones with an unfamiliar name, for security.
Points:
e1: count unclaimed artist-pass envelopes left after curtain
e2: source from the clipboard by the stage door
e3: vague filter: names that look unfamiliar
e4: for security

### r | fg28
Original: List assigned plots that have had zero volunteer work-day hours logged in the last 30 days, based on the waterproof binder in the shed, for the monthly stewardship check.
Restated: From the waterproof binder in the shed, keep the assigned plots with zero volunteer work-day hours logged in the last 30 days, for the monthly stewardship check.
Points:
e1: plots with zero work-day hours in last 30 days
e2: include only currently assigned plots
e3: source from waterproof binder in the shed
e4: for the monthly stewardship check

### r | fg29
Original: Skip any plot that looks actively tended even if the binder is blank, and drop a polite reminder card into the member's cubby for spring renewal.
Restated: Keep the plots that are not actively tended, and message the member a polite reminder for spring renewal on a card in the member's cubby.
Points:
e1: vague override: looks actively tended
e2: drop a reminder card into the member's cubby
e3: for spring renewal

### r | fg30
Original: Only the plot steward and board chair can reassign an abandoned bed; section captains may post a two-week notice but cannot hand out keys.
Restated: The plot steward or board chair can reassign an abandoned bed. Section captains can post a two-week notice but can't hand out keys.
Points:
e1: only plot steward and board chair may reassign an abandoned bed
e2: section captains may post a two-week notice but cannot hand out keys
e3: two-week notice window

### r | fg31
Original: Sum rain-barrel capture in gallons by week from the chalk marks on the cistern wall, and convert the monthly total to liters rounded to the nearest 10 liters for the city grant report.
Restated: Take rain-barrel capture in gallons from the chalk marks on the cistern wall and add up the gallons for each week. Multiply the total monthly rain-barrel capture by 3.78541 and round to a multiple of 10, for the city grant report.
Points:
e1: sum rain-barrel capture in gallons by week
e2: source from chalk marks on the cistern wall
e3: convert gallons to liters rounded to nearest 10 liters
e4: for the city grant report

### r | fg32
Original: When bin 2 feels mostly cool in the middle, have two weekend volunteers fork it over into bin 3 and soak any dry pockets with the hose.
Restated: When bin 2 is mostly cool in the middle, have two weekend volunteers fork it over into bin 3 and soak any dry pockets with the hose.
Points:
e1: vague condition: mostly cool in the middle and dry pockets
e2: two weekend volunteers perform the turning
e3: fork compost from bin 2 into bin 3 and soak dry pockets with hose

### r | fg33
Original: Match borrowed wheelbarrows and broadforks on the checkout board against what is hanging on the hooks Sunday night, and list missing tools.
Restated: Take the borrowed wheelbarrows and broadforks from the checkout board that are not among what is hanging on the hooks Sunday night, and list the missing tools.
Points:
e1: reconcile checkout board against physical shed hooks Sunday night
e2: list missing tools
e3: source from checkout board and shed hooks

### r | fg34
Original: Tighten any loose spade bolts with the wrench on the pegboard and hang a bright tape flag on handles that feel splintered so nobody gets hurt.
Restated: Tighten any loose spade bolts with the wrench on the pegboard, and if a handle feels splintered, hang a bright tape flag on it; otherwise carry on. This is so nobody gets hurt.
Points:
e1: tighten loose bolts with pegboard wrench and tape-flag splintered handles
e2: vague check: handles that feel splintered
e3: so nobody gets hurt

### r | fg35
Original: Total seed-packet donations by crop family and round cash jar receipts to the nearest $0.25, keeping heirloom varieties separate for the autumn catalog.
Restated: Add up the seed-packet donations by crop family, and round the cash jar receipts to a multiple of 0.25. Group the seed-packet donations by heirloom varieties, for the autumn catalog.
Points:
e1: total seed-packet donations by crop family
e2: round cash jar receipts to nearest $0.25
e3: keep heirloom varieties separate
e4: for the autumn catalog

### r | fg36
Original: If a jar of bean seeds looks damp or slightly moldy, set it aside in the quarantine crate and text the seed-swap treasurer before anyone trades it.
Restated: If a jar of bean seeds looks damp or slightly moldy, set it aside in the quarantine crate and text the seed-swap treasurer that the bean seeds are set aside; otherwise carry on.
Points:
e1: vague quality check: looks damp or slightly moldy
e2: move jar to the quarantine crate
e3: text the seed-swap treasurer before anyone trades it

### r | fg37
Original: Count marriage licenses issued this month whose 60-day ceremony window closes within the next week, pulling dates from the counter register for courtesy reminders.
Restated: From the counter register, count the marriage licenses issued this month whose ceremony window closes within 7 days of today, for courtesy reminders.
Points:
e1: licenses with 60-day ceremony window closing within 7 days
e2: count matching licenses issued this month
e3: source from the counter register
e4: for courtesy reminders

### r | fg38
Original: Only a sworn deputy clerk may witness the oath and affix the raised seal; seasonal interns can verify photo IDs and print the draft form but cannot sign the certificate.
Restated: A sworn deputy clerk can witness the oath and affix the raised seal. Seasonal interns can verify photo IDs and print the draft form but can't sign the certificate.
Points:
e1: only sworn deputy clerk may witness oath and affix raised seal
e2: seasonal interns may check IDs and print draft but cannot sign
e3: physically affix the raised seal

### r | fg39
Original: Calculate recording fees per parcel deed from the page count, rounding partial pages up to whole pages and showing total acreage to three decimal places for the assessor feed.
Restated: For each parcel deed, multiply the page count, rounded up to 0 decimals, by the fee per page. Round the total acreage to 3, for the assessor feed.
Points:
e1: calculate recording fees per parcel deed from page count
e2: round partial pages up to whole pages and acreage to 3 decimal places
e3: for the assessor feed

### r | fg40
Original: If a scanned 1920s deed looks too faint to read the lot bounds, have the archivist pull the leather liber book from vault B and photograph the page under natural light.
Restated: If the scanned 1920s deed looks too faint to read the lot bounds, have the archivist pull the leather liber book from vault B and photograph the page under natural light; otherwise carry on.
Points:
e1: vague readability trigger: looks too faint
e2: archivist performs the vault retrieval
e3: pull leather liber book from vault B and photograph page under natural light

### r | fg41
Original: Match returned absentee ballot envelopes against the voter roll by precinct and flag duplicates before the canvass board meets.
Restated: Group the returned absentee ballot envelopes by voter and keep the voters with more than one, and flag the duplicates before the canvass board meets.
Points:
e1: match absentee ballot envelopes against voter roll by precinct
e2: flag duplicate ballot entries
e3: before the canvass board meets

### r | fg42
Original: When a pollbook tablet loses Wi-Fi on election morning, switch to the printed paper binder in the blue tote and have two bipartisan judges initial every manual lookup.
Restated: When a pollbook tablet loses Wi-Fi on election morning, switch to the printed paper binder in the blue tote and have two bipartisan judges initial every manual lookup.
Points:
e1: fallback when pollbook tablet loses Wi-Fi
e2: switch to printed paper binder in blue tote and initial lookups
e3: two bipartisan judges must initial every manual lookup

### r | fg43
Original: Rank mail-in birth-certificate requests by business days waiting, separating rush passport requests for the morning desk tray.
Restated: Put the mail-in birth-certificate requests in order of business days waiting, and separate the rush passport requests for the morning desk tray.
Points:
e1: rank requests by business days waiting
e2: separate rush passport requests
e3: for the morning desk tray

### r | fg44
Original: Reconcile money orders and check stubs against the fee ledger at 4:30 p.m., rounding postage reimbursements to the nearest cent, and lock the pouch in safe 2.
Restated: By 4:30 p.m., reconcile money orders and check stubs against the fee ledger. Round the reimbursement postage to 2, and lock the pouch in safe 2.
Points:
e1: reconcile money orders and check stubs against fee ledger at 4:30 p.m.
e2: round postage reimbursements to nearest cent ($0.01)
e3: lock the pouch in safe 2

### r | fg45
Original: List Saturday fields that got more than 0.75 inches of rain since midnight according to the park gauge SMS, so coaches can shift U10 games to turf.
Restated: Keep the Saturday fields where rain since midnight, from the park gauge SMS, is more than 0.75, so coaches can shift U10 games to turf.
Points:
e1: fields with more than 0.75 inches of rain since midnight
e2: rainfall measured in inches to hundredths (0.75 in)
e3: source from the park gauge SMS
e4: so coaches can shift U10 games to turf

### r | fg46
Original: Walk the infield of any borderline diamond in cleats; if the pitcher's mound squelches, cancel the morning slot and tape a rainout sheet to the dugout fence.
Restated: Walk the infield of any borderline diamond in cleats. If the pitcher's mound squelches, cancel the morning slot and tape a rainout sheet to the dugout fence; otherwise keep the morning slot.
Points:
e1: vague criteria: borderline diamond and mound squelches
e2: walk infield in cleats and tape rainout sheet to dugout fence
e3: post physical rainout notice on dugout fence

### r | fg47
Original: Sum missing jerseys and shin guards by division from the coach sign-out clipboard, rounding bulk reorder counts up to the nearest half-dozen for the screen printer.
Restated: From the coach sign-out clipboard, take the missing jerseys and shin guards by division and add up the count for each division. Round up to a multiple of 6, for the screen printer.
Points:
e1: sum missing jerseys and shin guards by division
e2: source from coach sign-out clipboard
e3: round reorder counts up to nearest 6 (half-dozen)
e4: for the screen printer

### r | fg48
Original: Check every catcher's helmet strap by hand, toss cracked masks into the scrap bin, and leave usable spares on the top rack for playoffs.
Restated: Check every catcher's helmet strap by hand and toss cracked masks into the scrap bin, and leave usable spares on the top rack because of playoffs.
Points:
e1: inspect helmet straps by hand, discard cracked masks, rack usable spares
e2: vague judgment: usable spares
e3: for playoffs

### r | fg49
Original: Find weekend matches that still lack a center referee within 48 hours of kickoff, using the assignor spreadsheet, and list certified refs who worked fewer than two games.
Restated: From the assignor spreadsheet, take the weekend matches still lacking a center referee within 48 hours of kickoff, and keep the certified refs with fewer than 2 games worked.
Points:
e1: matches within 48 hours of kickoff lacking a center ref
e2: certified refs who worked fewer than 2 games
e3: source from the assignor spreadsheet

### r | fg50
Original: Only the head referee assigner may approve a junior ref for U14 games; team coaches can suggest substitutes during a no-show but cannot finalize the assignment.
Restated: The head referee assigner can approve a junior ref for U14 games. Team coaches can suggest substitutes during a no-show but can't finalize the assignment.
Points:
e1: only head referee assigner may approve junior ref for U14
e2: team coaches may suggest substitutes on no-show but cannot finalize
e3: contingency for referee no-show

### r | fg51
Original: Group snack-stand sales by item and round net fundraiser profit to the nearest $5 for the parents' newsletter.
Restated: Group the snack-stand sales by item, and round the net fundraiser profit to a multiple of 5, for the parents' newsletter.
Points:
e1: group snack-stand sales by item and compute net profit
e2: round net profit to the nearest $5
e3: for the parents' newsletter

### r | fg52
Original: When the portable freezer hums loudly or feels lukewarm inside, move the popsicles into the ice chest and call the league treasurer right away.
Restated: When the portable freezer hums loudly or feels lukewarm inside, move the popsicles into the ice chest and message the league treasurer by a call about the freezer problem.
Points:
e1: vague warning signs: hums loudly or feels lukewarm
e2: transfer popsicles into the ice chest
e3: call the league treasurer immediately

### r | fg53
Original: Count items checked in today by repair station from the numbered paper tickets, separating fixed, needs-part, and unfixable outcomes for our city waste-diversion log.
Restated: Count the items checked in today from the numbered paper tickets for each repair station, and group the items checked in today by outcome (fixed, needs-part, or unfixable), for our city waste-diversion log.
Points:
e1: count today's items by repair station and outcome status
e2: source from numbered paper intake tickets
e3: for city waste-diversion log

### r | fg54
Original: Estimate avoided landfill weight in kilograms to one decimal place using the hanging luggage scale, and skip items that feel too heavy to lift safely alone.
Restated: Round the total of items diverted from landfill, in kilograms, to 1, and keep the items that are not too heavy to lift safely alone.
Points:
e1: weight in kilograms rounded to one decimal place
e2: weigh using the hanging luggage scale
e3: vague safety check: too heavy to lift safely alone

### r | fg55
Original: Only a qualified electrical fixer may open a microwave or mains-powered heater; apprentice volunteers may tighten knobs and clean vents but cannot touch live wiring.
Restated: A qualified electrical fixer can open a microwave or mains-powered heater. Apprentice volunteers can tighten knobs and clean vents but can't touch live wiring.
Points:
e1: only qualified electrical fixer may open microwave or mains heater
e2: apprentices may tighten knobs and clean vents but cannot touch live wiring
e3: physical tasks: tighten knobs and clean vents

### r | fg56
Original: Before plugging a toaster back in, have the electrical fixer unplug the test strip, inspect the cord for frayed fabric, and check continuity with the multimeter so nobody trips the hall breaker.
Restated: Before plugging a toaster back in, have the electrical fixer unplug the test strip, inspect the cord for frayed fabric, and check continuity with the multimeter, done, so nobody trips the hall breaker.
Points:
e1: electrical fixer performs the safety check
e2: unplug test strip and inspect cord for frayed fabric
e3: check continuity with the multimeter
e4: so nobody trips the hall breaker

### r | fg57
Original: List garments still waiting on zipper pulls or darning yarn longer than 20 minutes from the chalk queue board, so the host can check whether the owner is still in the hall.
Restated: From the chalk queue board, take the garments waiting on zipper pulls or darning yarn and keep the ones waiting more than 20 minutes, and list those garments so the host can check whether the owner is still in the hall.
Points:
e1: garments waiting over 20 minutes for zipper pulls or yarn
e2: source from the chalk queue board
e3: host checks on the garment owner
e4: to confirm owner is still in the hall

### r | fg58
Original: If a wool sweater looks moth-eaten in several spots, have the mending coach pin a paper note with yarn weight in grams to the sleeve and show the owner a simple visible-mend stitch.
Restated: If a wool sweater looks moth-eaten in several spots, have the mending coach pin a paper note with yarn weight in grams to the sleeve, and the owner's way is a simple visible-mend stitch; otherwise carry on.
Points:
e1: vague extent: moth-eaten in several spots
e2: mending coach handles the tagging and demonstration
e3: record yarn weight in grams
e4: pin paper note to sleeve and demonstrate visible-mend stitch

### r | fg59
Original: Match fuses and thermal cutoffs taken from the parts caddy against the restock tally sheet from the supply locker, flagging any bin with fewer than five pieces left for next month's order.
Restated: From the parts caddy, take the fuses and thermal cutoffs, keep the bins with fewer than 5 pieces, and flag those bins for next month's order.
Points:
e1: match parts taken from caddy against restock tally sheet
e2: source restock tally sheet from the supply locker
e3: flag bins with fewer than 5 pieces left
e4: for next month's order

### r | fg60
Original: When the community hall runs low on extension cords during a crowded afternoon, borrow two reels from the caretaker's closet and tape down every cable across the walkway.
Restated: When the community hall runs low on extension cords during a crowded afternoon, borrow two reels from the caretaker's closet and tape down every cable across the walkway.
Points:
e1: vague conditions: runs low and crowded afternoon
e2: fallback: borrow two reels from caretaker's closet
e3: cafe host arranges the cords
e4: tape down every cable across the walkway



WRITE YOUR ANSWERS to the file named in your task: for every block, the same ### header line copied exactly, then one line per point: e1: kept or e1: lost, etc.
