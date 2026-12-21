For each block below, someone wrote a request as steps. Using ONLY what the steps say, write the request back as one or two plain English sentences, the way the person probably said it. Don't add anything the steps don't say.

### r | f5g01
do("board the medical transports")
then(#1; do("board the island-resident decals"))
then(#2; in order of("the remaining deck slots"; "ticket arrival time"))

### r | f5g02
keep("box trucks"; more than(field("box truck"; "height in meters"); "4.10 meters"))
held when(#1; hand to("Raj"; "wave them into Lane 4"); "the upper car deck clearance is 4.15 meters")

### r | f5g03
match by("today's commercial hazmat permits"; "the booked vehicle manifest"; "vehicle")
keep(#1; not(is("the placard"; "matches the permit")))
allowed only for(do("clear a mismatched placard"); "the Coast Guard liaison")

### r | f5g04
ahead of(do("close walk-on ticket sales"); "sailing"; "12 minutes")
do("chalk the last car's rear tire")
when("the captain reopens the gate for an ambulance"; do("keep an audit line"))

### r | f5g05
match by("the folders returned after Sunday's concert"; "the September checkout ledger"; "singer name and folder number")
not in("the September checkout ledger singers"; #1)
tell("the user"; #2)

### r | f5g06
each("returned Bach cantata copies"; do("check for ink markings"))
each("returned Bach cantata copies"; do("erase light pencil notes on the bench"))
when("pen ink bled through"; do("bill $18.50 replacement"))

### r | f5g07
allowed only for(do("unlock the out-of-print choral cabinet"); any of("the music librarian"; "the rehearsal accompanist"))
by(do("shred the photocopies"); "7 days after the performance")

### r | f5g08
either(is("a transposed alto part"; "missing from a rental set"); then(ask("Hannah"; "confirm our publisher license covers the extra copy"); do("pull a spare from the archive")); "no spare needed")
do("post the shortage without naming who lost it")

### r | f5g09
keep("ridge-route patrol teams"; more than("minutes since last radio check-in"; "25 minutes"))
each(#1; last of(field(#1; "logged lift tower")))
tell("the user"; #2)

### r | f5g10
each("transceivers at the morning gate"; at least(field("transceiver"; "battery level"); "65%"))
each(keep("transceivers at the morning gate"; less than(field("transceiver"; "battery level"); "65%")); do("swap its battery on the spot"))
ahead of(#2; do("open North Bowl"); "before")

### r | f5g11
allowed only for(do("lift a storm closure"); "the snow-safety director")
with("each reopen note"; "statement"; "the crown depth in centimeters and why the slope passed")

### r | f5g12
not(is("the same patroller"; "back-to-back summit sweep shifts"))
when("the wind gusts look sketchy on the ridge camera"; hand to("Devon"; "hold the chair"))
because(#2; "the anemometer is under 45 km/h")

### r | f5g13
match by("RFID door swipes from the woodshop"; "the certified-tool roster"; "member")
keep(#1; less than(days between("the badge expiry date"; "today"); 14))
each(#2; message("the member"; "a gentle reminder"; "the usual channel"))

### r | f5g14
either(any of(more than("unpaid material tab balance"; "$35"); not(is("fire-extinguisher refresher"; "passed within the last 12 months"))); do("lock out the CO2 laser cutter automatically"); "no lockout")

### r | f5g15
not(is("kiln and TIG welder bookings"; "overlapping on the East Wall schedule"))
because(#1; "both pull from breaker panel B")
when(at least("dust collector run-hours"; "40 run-hours"); do("flip the red lockout tag"))

### r | f5g16
allowed only for(do("waive a tool-damage fee"); "two keyholders signing together")
either(is("the table saw fence"; "out of square"); then(do("pull the breaker fuse"); hand to("Priya"; "a note")); "the cut continues")

### r | f5g17
group("seed packets"; "crop family and harvest year")
keep("seed lots"; less than(field("latest germination test"; "result"); "72%"))
each(#2; do("pull the lot"))

### r | f5g18
days from(days after("the county last-frost date"; 10); days after("the county last-frost date"; 23))
each(#1; do("schedule a tomato transplant"))
when(less than("nighttime bench lows"; "8.5 °C"); message("Omar"; "a warning about nighttime bench lows below 8.5 °C"; "the usual channel"))

### r | f5g19
lasting(do("hold the donated heirloom squash seeds in quarantine"); "21 days")
because(#1; "we had powdery mildew last autumn")
do("bag them with silica packs on Shelf C")

### r | f5g20
match by("the potting-bench sign-up sheet on Saturday"; "the actual watering log"; "bench")
not in("the sign-up benches"; "the watering log benches")
either(is("a seedling flat"; "half-wilted"); then(do("water it first"); then(do("log the recovery"); do("move it to the swap table"))); "no action")

### r | f5g21
keep("county legal notices booked for Thursday's paper"; not(is("signed proof"; "in by Tuesday at 4:00 PM")))
tell("the user"; #1)

### r | f5g22
match by("layout photo slugs"; "freelance invoice sheet"; "slug")
keep("printed images"; not(is("a matching credit line and agreed rate"; "on the invoice sheet")))

### r | f5g23
held when(is("the story"; "tagged embargoed"); do("publish the story"); "until the exact release minute on the press wire")
allowed only for(do("break an embargo"); "the managing editor")
with(#2; "override record"; "why it was broken")

### r | f5g24
then(do("retract the web copy immediately"); do("preserve the original text in the archive"))
then(ask("Samira"; "fact-check sign-off"); do("republish the brief"))
with("newsroom wall log"; "confidential source names"; "kept off")

### r | f5g25
in order of("open repair jobs"; "promised delivery date")
ahead of("library rare-book loans"; "private collector bindings"; "when two jobs fall on the same day")

### r | f5g26
when(not(is within("shop relative humidity"; "47%"; "5 percentage points")); do("delay the wheat-paste spine lining"))
because(#1; "damp boards warp in the nipping press")

### r | f5g27
match by("the restoration ticket's leather swatch codes"; "the dyed-goat skin bin"; "swatch code")
each(#1; do("measure the thickness in tenths of a millimeter"))
either(is("the hide"; "too thin for a folio spine"); do("set the hide aside"); "keep it in use")

### r | f5g28
allowed only for(do("quote gilding work over $600"); "the master binder")
when("a client calls to downgrade from full calfskin to half-cloth"; then(ask("Nadia"; "pull the reserved hide back into stock"); do("revise the quote")))

### r | f5g29
keep("approved foster households"; is("resident dogs"; "none"))
keep(#1; is("a fenced yard"; "yes"))
match by("incoming puppies needing quiet homes"; #2; "household")

### r | f5g30
each("stray intakes"; lasting(do("keep on a legal stray hold"); "72 hours"))
ahead of(#1; do("place it in foster"); "before")
ahead of(do("weigh each kitten in grams to 0.1 gram"); do("dose the dewormer"); "before")

### r | f5g31
allowed only for(do("clear a kennel-cough dog for transfer"); "the shelter veterinarian")
do("pack two weeks of measured kibble")
each(keep("the vet card instructions"; is("in ounces"; "yes")); do("convert ounces to grams"))
hand to("the foster parent"; "a paper dosing chart")

### r | f5g32
when("a shy senior cat seems stressed during the meet-and-greet"; do("pause the handoff"))
hand to("Tessa"; "try a calm room tomorrow")
with(#1; "pause reason"; "noted without blaming the volunteer")

### r | f5g33
count by("active mainsail repairs"; "cloth weight in ounces per square yard")
total of("labor hours promised this week")

### r | f5g34
match by("incoming rigging work orders"; "the stainless turnbuckle drawer"; "part")
either(is("the parts"; "short"); then(do("sew the canvas work now"); with("Monday's chandlery order"; "missing hardware"; "carried onto it")); "no change")

### r | f5g35
allowed only for(do("step a mast over 12 meters"); "a certified crane operator")
ahead of(do("bump storm-damaged commercial fishing boats"); do("bump pleasure yachts"); "before")
because(#2; "their crew loses daily income")

### r | f5g36
every("24 months"; do("spread every genoa on the loft floor to inspect UV leech stitching"))
when(is("the thread"; "chalky when rubbed"); then(do("tape a repair flag on the clew"); ask("Mateo"; "call the skipper")))

### r | f5g37
every("30 minutes"; each("sealed transport coolers"; do("check it")))
keep("sealed transport coolers"; not(is within("temperature"; "4.0 °C"; "2.0 °C")))
each(#2; do("flag the unit"))

### r | f5g38
ahead of(do("reconcile every whole-blood collection bag barcode against its paired pilot-tube labels"); do("depart the van"); "before")
either(is empty(not in("pilot-tube labels"; "whole-blood collection bags")); do("release the batch"); do("hold the batch"))

### r | f5g39
keep("whole-blood donors"; less than(days between("their last donation"; "today"); 56))
do("defer them")
allowed only for(do("override a borderline pulse check after a 10-minute seated rest"); "the charge nurse")

### r | f5g40
with("the cooler log"; "packed by"; "the person who packed the cooler at the church hall")
with("the cooler log"; "tamper seal broken by"; "the person who broke it at the main lab")
do("zip-tie the replacement seal in red")
with("the courier clipboard"; "donor names"; "kept off")

### r | f5g41
lasting(is within("the sanctuary room temperature"; "the set temperature"; "1.0 °C"); "3 hours")
ahead of(#1; do("tune the reed ranks"); "before")
because(#2; "metal pipes drift flat as the air cools")

### r | f5g42
keep("pipes in the Great chorus"; more than("cents off A=440 Hz"; "3.5 cents"))
in order of(#1; "cents off A=440 Hz, worst first")
each(#2; do("log the pipe"))

### r | f5g43
match by("Sunday's ciphered-note report"; "the chest-leather replacement list"; "location")
do("bundle the nearby repairs")
because(#2; "they fall in the same scaffold rental")

### r | f5g44
allowed only for(do("hand out the loft padlock key"); "the church warden")
when(is("a wooden bourdon pipe"; "breathy"); do("tap the stopper gently with a rawhide mallet"))
ahead of(hand to("Klaus"; "a voice memo"); do("pack up"); "before")

### r | f5g45
lasting(do("hold every raw-milk tomme wheel"); "60 days from make date")
keep("batches"; less than(days between("today"; "the batch clearance date"); 6))
tell("the user"; #2)

### r | f5g46
every("48 hours"; each("Rack 2 wheels"; do("flip it")))
each(keep("Rack 2 wheels"; not(is("washed today"; "yes"))); do("brush it with 3.2% brine"))

### r | f5g47
match by("pasteurizer lot codes from Batch 118"; "last week's farm-shop invoices"; "lot code")
when(is("the culture test"; "off"); each(#1; message("the buyer"; "the culture test result"; "the usual channel")))

### r | f5g48
either(any of(is("the cave wheel"; "sharply ammoniated"); is("the cave wheel"; "slippery")); do("pull it onto the oak quarantine board"); "no action")
hand to("Elena"; "the quarantined wheel")
allowed only for(do("clear it back to retail"); any of("Elena"; "the food-safety inspector"))

### r | f5g49
match by("Tuesday evening voice check-ins"; "the county ARES roster"; "FCC callsign")
keep("the registered stations"; is("check-ins in the last 3 consecutive weeks"; "none"))

### r | f5g50
when(less than("solar battery bank voltage at dawn"; "11.85 volts"); hand to("the hilltop crew"; "an alert"))
when(less than("solar battery bank voltage at dawn"; "11.85 volts"); until("the battery recharges"; do("set the repeater to low-power 5 watts")))

### r | f5g51
allowed only for(do("enable the cross-band link during a storm net"); any of("the repeater trustee"; "an Extra-class control operator"))
each("link-ups"; with("the log"; "weather warning number"; "logged"))

### r | f5g52
when(is("the primary net controller"; "silent for 4 minutes mid-storm"); hand to("the backup station"; "take control"))
then(#1; do("confirm the handoff on air with your callsign"))
ask("Yusuf"; "log the relay shift")

### r | f5g53
lasting(do("keep each newly pressed plant shipment inside the -20 °C blast freezer"); "72 continuous hours")
ahead of(#1; do("file it in the main cabinets"); "before")
because(#2; "beetle larvae ruin dried sheets")

### r | f5g54
match by("outgoing university loan manifests"; "returned herbarium sheet barcodes"; "barcode")
keep("borrowed specimens"; more than(days between("the due date"; "today"); 30))
each(#2; do("flag it"))

### r | f5g55
allowed only for(do("authorize tissue sampling from a holotype sheet"); "the senior curator")
either(any of(is("the collector's locality tag"; "faded"); is("the collector's locality tag"; "uncertain")); with("the holotype sheet"; "original pencil note"; "kept stapled beside the typed label"); "no change")

### r | f5g56
not(do("publish exact GPS coordinates for endangered orchids on the public portal"))
rounded to a multiple of("the GPS coordinates for endangered orchids"; "10 km grid square")
ahead of(hand to("Beatriz"; "verify the redaction"); do("export"); "before")

### r | f5g57
match by("open youth-bike build tickets"; "the donated-parts bins"; "wheel diameter in inches and brake type")
keep("the build tickets"; is("blocked by missing parts"; "yes"))
tell("the user"; #2)

### r | f5g58
do("torque carbon stem bolts to 5.0 N·m with a +/-0.2 N·m tolerance")
when(any of(more than("months since calibration"; "6 months"); more than("uses since calibration"; "500 uses")); do("send the torque wrench for recalibration"))

### r | f5g59
allowed only for(do("operate the electric repair-stand lift"); "adult shop leads")
each(keep("project bikes on the storage rack"; more than(days between("the day placed on the rack"; "today"); 14)); message("the member"; "a warning"; "the usual channel"))
each(keep("project bikes on the storage rack"; more than(days between("the day placed on the rack"; "today"); 30)); do("reclaim the parts"))

### r | f5g60
ask("Keiko"; "her signature on the safety hang-tag")
then(do("take the rebuilt commuter bike for a block test ride"); do("squeeze both brake levers hard"))
ahead of(#2; do("let the rebuilt commuter bike leave the shop"); "before")
when(is("the headset"; "gritty"); do("put the bike straight back on Stand 1"))



WRITE YOUR ANSWERS to the file named in your task: for every block, the same ### header line copied exactly, then your sentences.
