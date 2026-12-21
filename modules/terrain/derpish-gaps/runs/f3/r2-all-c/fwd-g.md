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

[F3G001] Could you print two copies of Saffron’s intake card for me?
[F3G002] Ask Dr Noura when Juno can move back to the flight pen.
[F3G003] Copy Tavi’s weight from the perch scale log and round it to the nearest gram.
[F3G004] Could you move the spare hood somewhere I can reach from a stool?
[F3G005] Read Zephyr’s ring number aloud, slowly please. I mix up digits when I’m tired.
[F3G006] Before the courier arrives, put the feather envelopes in the blue tray.
[F3G007] Could you have Ilyas take a picture of Bracken’s left foot?
[F3G008] If the carrier rattles again, jot down roughly where the sound comes from.
[F3G009] Pull the hatch date from Kite’s passport so I can finish the transfer form.
[F3G010] Leave me about an arm’s length of clear counter beside the incubator for the morning weigh-in.
[F3G011] Ask Fen to chalk the mould number on the cope before lunch.
[F3G012] Weigh the offcuts in kilograms. Just give me the nearest whole number for the tally.
[F3G013] Find the peal sheet in Ada Pike’s folder and read me the tenor’s name.
[F3G014] Could you mark the wax where the inscription starts? My close vision is poor.
[F3G015] Save a palm-sized piece of the broken core for tomorrow’s apprentice class.
[F3G016] Play the recording from St Osyth’s twice so I can listen for the hum note.
[F3G017] Would you wrap the bronze sample in felt before you send it to Laleh?
[F3G018] If the lettering looks cramped, show me a rubbing of just the last word.
[F3G019] Put Moss End’s clapper on the low shelf. I can lift it from there on my own.
[F3G020] Could you pencil the diameter from Oriel’s sketch onto the job card?
[F3G021] Book the end piste for Mina’s first foil lesson.
[F3G022] Can you measure the gap between the frames in centimetres?
[F3G023] Turn the scoring box a little toward me so I can see the lights past my glove.
[F3G024] Ask Joël to check whether the spare mask has a conductive bib.
[F3G025] Read out the pool order from the sheet on the kit cupboard.
[F3G026] Leave the bag unzipped, please. I can pull the foils out one-handed.
[F3G027] Count the left-handed épées before the visitors get here.
[F3G028] If the red strap slips again, call Coach Bex over to my frame.
[F3G029] Could you send Ravi my bout time in a voice note?
[F3G030] For the newsletter, round the practice attendance to the nearest ten.
[F3G031] Check the bicycle count against Edda’s boarding tally.
[F3G032] Please put a fresh sick bag at every window seat in the aft lounge.
[F3G033] Hold the announcement until the engine noise dies down a bit.
[F3G034] Could you write down the lost scarf’s colour? I have trouble telling blue from green.
[F3G035] Ask Tomas how many foot passengers are waiting at Gull Steps.
[F3G036] Give me the crossing time to the nearest five minutes for the chalkboard.
[F3G037] Clip the café receipt behind the fuel slip so I can find it at cash-up.
[F3G038] Would you page the owner of the greyhound before we dock?
[F3G039] Read the new berth number from the harbourmaster’s text, will you?
[F3G040] Leave a metre or so clear by the gangway for the pram.
[F3G041] Copy the sowing month from Auntie Vee’s bean envelope.
[F3G042] Could you set aside six empty packets for the school swap?
[F3G043] Ask Idris whether his speckled peas have a local name.
[F3G044] Write the tray labels in block capitals. I can read those without my glasses.
[F3G045] Weigh the runner beans to the nearest half ounce, please.
[F3G046] If the donor left the year blank, put a question mark in the harvest field.
[F3G047] Move the sunflower jar down a shelf so the younger visitors can reach it.
[F3G048] Read me the bit about saving dill from Nell’s margin notes.
[F3G049] Could you put the two lots of Moonbeam corn in separate drawers?
[F3G050] Remind me to turn the seed display around when the afternoon sun hits it.
[F3G051] Move the lantern a little left so Kit’s signing hand stays lit.
[F3G052] Ask Soraya which sign she uses for the ferryman’s name.
[F3G053] Take the blackout cue from the signed rehearsal video.
[F3G054] Can you leave two beats between the kiss and the caption change?
[F3G055] Show me the entrance cue face-on. I miss it in profile.
[F3G056] If Anouk switches signing hands, shift the spotlight with her.
[F3G057] Mark roughly where the balcony rail cuts off the audience’s view of my wrists.
[F3G058] Send the understudy the mirrored clip before fight call.
[F3G059] Round the scene length to the nearest minute for the access guide.
[F3G060] Could you flag any caption that gives away the joke before Niko signs it?


WRITE YOUR ANSWERS to the file named in your task, in exactly this shape for every item, nothing else:
### <id, e.g. F3C001>
<your lines>
