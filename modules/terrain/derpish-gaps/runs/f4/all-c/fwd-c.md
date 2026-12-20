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

[f4cd010] Show me which wheelchairs are still out according to the lobby sign-out book.
[f4cd011] Have the evening porter fetch those chairs for tomorrow's clinic.
[f4cd012] Leave one by each lift, though. Only the duty manager can change that.
[f4cd020] How much clean linen did each hospital wing get on Monday?
[f4cd021] Use the laundry's scale slips and give me kilos to one decimal place.
[f4cd022] If a slip is wet and hard to read, have the laundry lead weigh that bag again for payroll.
[f4cd030] Find the hospital visitor badges that came back late last week.
[f4cd031] For the security review, show how late each was in minutes.
[f4cd032] Can the volunteers see the times but only security see the visitors' names?
[f4cd040] Which trailers have been sitting at the dock since before dawn?
[f4cd041] Go by the gate camera clock. The dispatch clock runs fast.
[f4cd042] Get the yard driver to move the oldest one to bay six unless it's still hooked up.
[f4cd050] Add up today's damaged cartons by vessel for the insurer.
[f4cd051] Count a crushed corner as damage, even if nothing spilled.
[f4cd052] Let the tally clerk flag a carton, but require the foreman's initials before it goes in the total.
[f4cd060] What's the loose freight on pier four likely to weigh in pounds?
[f4cd061] Round each load up to the next 50 pounds for the hoist.
[f4cd062] If the tag's gone, ask the crane operator to weigh it instead of guessing.
[f4cd070] How many seats are left for Saturday's matinee in the stalls?
[f4cd071] Keep the back row off sale for the school party.
[f4cd072] At ten past two let the box office lead release any of those seats the school hasn't paid for.
[f4cd080] Compare walk-up takings with online sales for each night of the run.
[f4cd081] Use the till roll for walk-ups and strip out booking fees on both sides.
[f4cd082] Show the gap as a percentage of online sales, to two decimals. Leave it blank on zero online nights.
[f4cd090] Pull up the tickets we reprinted twice or more this weekend.
[f4cd091] Ask the usher to tear up the old copies at the door.
[f4cd092] Only a supervisor can waive that for souvenir tickets, and I want the reason in the shift log.
[f4cd100] Which garden plots look a bit neglected in the stewards' notes?
[f4cd101] Give new growers a fortnight before you put them on that list.
[f4cd102] For the work day, have our coordinator peg a yellow ribbon on each listed gate.
[f4cd110] How much rain did we get at the allotments each week in June?
[f4cd111] Read the shed gauge in millimetres and round to the nearest half millimetre.
[f4cd112] If it overflowed, mark the reading as a minimum so nobody mistakes it for an exact amount.
[f4cd120] Who took more than their share of compost from the garden this spring?
[f4cd121] Go by the wheelbarrow tally, two barrows per household.
[f4cd122] Let the shed steward allow an extra barrow for raised beds if there's plenty left.
[f4cd130] List the deeds our county office received by mail but hasn't indexed yet.
[f4cd131] Sort them by the stamp on the envelope for the backlog meeting.
[f4cd132] When the stamp is smudged, have intake pencil the arrival date inside the flap.
[f4cd140] What did the clerk's office collect in copy fees last quarter by branch?
[f4cd141] Take refunds off on the day we paid them, not the day of the sale.
[f4cd142] Give auditors the cents, but round the public figures to the nearest ten dollars for the newsletter.
[f4cd150] Find marriage registers with a gap in the page numbers in the basement archive.
[f4cd151] Use the handwritten numbers. The scanner counted the covers.
[f4cd152] Only the records deputy may put a loose page back, after two clerks check the book number.
[f4cd160] Which under-twelves teams still need a referee for Sunday?
[f4cd161] Don't put a parent on their own kid's game, even as a stand-in.
[f4cd162] If we're short, let the league chair combine the two early games for a friendly.
[f4cd170] How far did each junior relay team run at yesterday's practice?
[f4cd171] Use the coach's lap sheet and count the short loop as 180 metres.
[f4cd172] For the team posters, round the total to tenths of a kilometre after adding the legs.
[f4cd180] Which loaner jerseys are still missing from the youth league kit bags?
[f4cd181] Have each captain shake out the bags before reporting a loss.
[f4cd182] Let parents see the missing sizes for replacements, but keep player names between the coaches.
[f4cd190] What keeps coming back to the repair cafe with the same fault?
[f4cd191] Match on the serial number from the bench card, not the owner's name.
[f4cd192] If the number's worn off, get the greeter to tie a fresh tag to the handle for next time.
[f4cd200] How long do people usually wait for a sewing repair on busy Saturdays?
[f4cd201] Time it from taking a ticket until someone sits down with them, in minutes.
[f4cd202] Round waits up to five-minute blocks for the rota, but let volunteers see the raw times too.


WRITE YOUR ANSWERS to the file named in your task, in exactly this shape for every item, nothing else:
### <id, e.g. f4cd010 or fg01>
<your lines>
