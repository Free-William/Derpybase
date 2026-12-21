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

How to write it:
- When the ask gives a reason, write it with because().
- When the ask names a person for a step, write that step with hand to() or message(), naming them.
- When the ask says where a fact came from, keep it with according to().
- When a word in the ask could mean two things, ask a settling question instead of picking one.
- When the ask is to summarize, explain, write or draw, hand that step over with your way().
- When a person does a step and no word fits (move, measure, play), write do() or hand to(), not missing:.

Answer EACH numbered request below on its own, as if it were the only one.

[F3C001] Tova needs the last frost date from the pump diary so she can plan the reed cut.
[F3C002] Have Steff weigh the wet bundles in kilos before they dry out.
[F3C003] Round each bed's yield down to whole sheaves so we don't promise too many.
[F3C004] Which ditches ran a bit low after the sluice crew left?
[F3C005] I can bind thatch but can't drive the punt. Find me a bank job for Friday.
[F3C006] Keep the east cut off the map until Nels checks for nests.
[F3C007] Mark any stack over six feet tall in red on the yard plan.
[F3C008] Did the marsh warden or a cutter report the broken gate by Weir Nine?
[F3C009] Leave the softest patch till last because the cart gets stuck.
[F3C010] Show me how many spare sickles we had at dawn according to Jori's chalkboard.
[F3C011] Ask Bex to tune the pipes by ear because the meter's away for repair.
[F3C012] Copy the blower pressure from the brass plate in inches of water, including the decimal.
[F3C013] Which stops still buzz when I hold middle C with the swell box shut?
[F3C014] Let Ilo invoice the chapel only after both pedals pass the bench test.
[F3C015] I know how to voice flutes. Pair me with a beginner for the morning shift.
[F3C016] Count cracked keys by manual but leave out the practice console.
[F3C017] How far apart are the pins on Edda's tracing? Give millimetres to one decimal place.
[F3C018] Flag slow bellows for Fenn before rehearsal so the choir won't lose time.
[F3C019] Put the old pitch beside today's reading and label the old one as an estimate.
[F3C020] Who signed off the loft ladder last winter, and was it over the phone?
[F3C021] Seed the pairs by their best flight, ignoring wind-assisted runs.
[F3C022] How many spools does Zuri owe us according to the van log?
[F3C023] Move the juniors upwind so their lines won't cross ours.
[F3C024] Who can splice braided line without a jig?
[F3C025] Show the gusts in knots rounded up to the next five.
[F3C026] Has anyone flown near the nesting dunes since Easter?
[F3C027] Get Nima to initial each scorecard twice if there's a tie.
[F3C028] Keep the longest hang time even if the kite landed outside the circle.
[F3C029] Pull the protest time from the referee's audio, not the livestream.
[F3C030] Call off practice if the beach looks too crowded.
[F3C031] Which capes still need hems before the matinee?
[F3C032] Let Oz copy cuff sizes from the fitting slips.
[F3C033] I can sew snaps but I need someone else to fit the zips.
[F3C034] Add two centimetres to every inseam for growth.
[F3C035] Show the most borrowed hats by school term.
[F3C036] Keep understudies' names off the printed list for privacy.
[F3C037] Did Paz return both boots or just the left one?
[F3C038] Remind me about the velvet a little before pickup.
[F3C039] How much ribbon is left in metres to the nearest quarter?
[F3C040] Match each mask to its box using the pencilled number inside.
[F3C041] List the bunks Oona checked after the avalanche drill.
[F3C042] Estimate stove fuel for a long weekend in litres.
[F3C043] Hide the key location because guests share screenshots.
[F3C044] Log the snow depth as reported by the rope team, even if it sounds high.
[F3C045] Can I lead a traverse if I've only learnt self-arrest?
[F3C046] Find a fairly quiet night for the radio test.
[F3C047] Have Bo count crampons in pairs instead of singles.
[F3C048] When did the backup battery last fall below half charge?
[F3C049] Show arrivals from the trail book with missing departure times.
[F3C050] Put a star by anyone staying a second night for weather reasons.
[F3C051] Which shards did Uma date from the kiln stamp alone?
[F3C052] Group the handles by glaze even when the maker is unknown.
[F3C053] I can read the potter's marks if you enlarge the photo.
[F3C054] Weigh each lid to the nearest gram before packing.
[F3C055] Send Kito the shelf code so he can put the urn back.
[F3C056] Find bowls about as wide as my hand.
[F3C057] Leave the donor field blank if the tag is unreadable.
[F3C058] Was the rim already chipped in the auction photo?
[F3C059] Sort trays by how urgently they need drying, worst first.
[F3C060] Give me the firing temperature in Celsius without rounding it.


WRITE YOUR ANSWERS to the file named in your task, in exactly this shape for every item, nothing else:
### <id, e.g. F3C001>
<your lines>
