For each block below, someone wrote a request as steps. Using ONLY what the steps say, write the request back as one or two plain English sentences, the way the person probably said it. Don't add anything the steps don't say.

### r | f5g01
do("board medical transports")
then(#1; do("board island-resident decals"))
then(#2; do("fill remaining deck slots in order of ticket arrival time"))

### r | f5g02
keep("box trucks"; more than("height", "4.10 meters"))
hand to("Raj"; "wave the trucks in #1 into Lane 4")
because(#2; "the upper car deck clearance is 4.15 meters")

### r | f5g03
match by("today's commercial hazmat permits"; "booked vehicle manifest"; "vehicle")
keep(#1; not(is("placard"; "matching")))
allowed only for("clearing a mismatched placard"; "the Coast Guard liaison")

### r | f5g04
ahead of("close walk-on ticket sales"; "sailing"; "12 minutes")
do("chalk the last car's rear tire")
when("the captain reopens the gate for an ambulance"; do("keep an audit line"))

### r | f5g05
match by("folders returned after Sunday's concert"; "September checkout ledger"; "singer name and folder number")
tell("the user"; keep("singers in #1"; is("holding a score"; "yes")))

### r | f5g06
each("returned Bach cantata copies"; do("check for ink markings"))
do("erase light pencil notes on the bench")
either(is("pen ink bled through"; "yes"); "bill $18.50 replacement"; "no bill")

### r | f5g07
allowed only for("unlocking the out-of-print choral cabinet"; any of("the music librarian"; "the rehearsal accompanist"))
by(do("shred photocopies"); "7 days after the performance")

### r | f5g08
then(ask("Hannah"; "confirm our publisher license covers the extra copy"); do("pull a spare alto part from the archive"))
either(is("alto part missing from rental set"; "yes"); #2; "no action")
message("the team"; "the shortage, without naming who lost it"; "a post")

### r | f5g09
keep("ridge-route patrol teams"; more than("minutes since last radio check-in"; "25 minutes"))
tell("the user"; field("last logged lift tower"; #1))

### r | f5g10
ahead of(do("verify every transceiver at the morning gate reads at least 65% battery"); "opening North Bowl"; "the check")
keep("transceivers at the morning gate"; less than("battery level"; "65%"))
each(#2; do("swap the weak battery on the spot"))

### r | f5g11
allowed only for("lifting a storm closure"; "the snow-safety director")
with("every reopen note"; "crown depth"; "stated in centimeters, with why the slope passed")

### r | f5g12
not(is("the same patroller on back-to-back summit sweep shifts"; "yes"))
either(is("wind gusts look sketchy on the ridge camera"; "yes"); hand to("Devon"; "hold the chair"); "normal operation")
with(#2; "anemometer reading"; "under 45 km/h allowed")

### r | f5g13
match by("RFID door swipes from the woodshop"; "certified-tool roster"; "badge")
keep(#1; less than(days between("badge expiry"; "today"); "14 days"))
remind("people in #2"; "badge renewal"; "today")

### r | f5g14
when(any of(more than("unpaid material tab"; "$35"); not(is("fire-extinguisher refresher passed in last 12 months"; "yes"))); do("lock out the CO2 laser cutter"))

### r | f5g15
not(is("bookings for the ceramic kiln and the TIG welder overlap on the East Wall schedule"; "yes"))
because(#1; "both pull from breaker panel B")
when("the dust collector hits 40 run-hours"; do("flip the red lockout tag"))

### r | f5g16
allowed only for("waiving a tool-damage fee"; "two keyholders signing together")
either(is("table saw fence feels out of square"; "yes"); do("pull the breaker fuse and leave a note for Priya"); "carry on")
because(#2; "nobody finishes a cut on an out-of-square fence")

### r | f5g17
group("seed packets"; "crop family and harvest year")
keep("lots"; less than("latest germination test", "72%"))
do("pull the lots in #2")

### r | f5g18
days after("county last-frost date"; 10)
lasting(do("schedule tomato transplants from #1"); "two weeks")
when(less than("nighttime bench lows"; "8.5 °C"); tell("Omar"; "a warning"))

### r | f5g19
lasting(do("hold donated heirloom squash seeds in quarantine"); "21 days")
because(#1; "we had powdery mildew last autumn")
do("bag them with silica packs on Shelf C")

### r | f5g20
match by("Saturday's potting-bench sign-up sheet"; "actual watering log"; "bench")
because(#1; "we spot missed benches")
either(is("seedling flat is half-wilted"; "yes"); then(do("water it first"); do("log the recovery before moving it to the swap table")); "move it to the swap table")

### r | f5g21
keep("county legal notices booked for Thursday's paper"; not(is("signed proof received by Tuesday 4:00 PM"; "yes")))
tell("the user"; #1)

### r | f5g22
match by("layout photo slugs"; "freelance invoice sheet"; "slug")
not in("printed images"; "images with a matching credit line and agreed rate")
tell("the user"; #2)

### r | f5g23
keep("stories"; is("tagged embargoed"; "yes"))
until("the exact release minute on the press wire"; do("hold the embargoed stories in #1"))
allowed only for("breaking an embargo"; "the managing editor")
with("override"; "reason"; "recorded")

### r | f5g24
when("a town-council brief needs a correction"; do("retract the web copy immediately"))
then(#1; do("preserve the original text in the archive"))
then(#2; ask("Samira"; "fact-check sign-off before republishing"))
do("keep confidential source names off the newsroom wall log")

### r | f5g25
in order of("open repair jobs"; "promised delivery date")
when(is("two jobs fall on the same day"; "yes"); ahead of("library rare-book loans"; "private collector bindings"; "in the ranking"))

### r | f5g26
when(any of(less than("shop relative humidity"; "42%"); more than("shop relative humidity"; "52%")); do("delay wheat-paste spine lining"))
because(#1; "damp boards warp in the nipping press")

### r | f5g27
match by("restoration tickets' leather swatch codes"; "dyed-goat skin bin"; "swatch code")
either(is("a hide too thin for a folio spine"; "yes"); then(do("set the hide aside"); do("measure thickness in tenths of a millimeter")); "no action")

### r | f5g28
allowed only for("quoting gilding work over $600"; "the master binder")
either(is("a client calls to downgrade from full calfskin to half-cloth"; "yes"); then(do("Nadia pulls the reserved hide back into stock"); do("revise the quote")); "no change")

### r | f5g29
keep("approved foster households"; is("no resident dogs and a fenced yard"; "yes"))
match by("incoming puppies needing quiet homes"; "approved foster households with no resident dogs and a fenced yard"; "quiet home need")

### r | f5g30
lasting(do("keep every stray intake on a legal stray hold"); "72 hours")
ahead of(rounded to(do("weigh kittens in grams"); 1); "dosing dewormer"; "before")
ahead of(#2; "foster placement"; "the 72-hour hold")

### r | f5g31
allowed only for("clearing a kennel-cough dog for transfer"; "the shelter veterinarian")
do("pack two weeks of measured kibble")
do("convert any ounce instructions on the vet card to grams")
hand to("the foster parent"; "a paper dosing chart")

### r | f5g32
either(is("a shy senior cat seems stressed during the meet-and-greet"; "yes"); do("pause the handoff"); "continue")
hand to("Tessa"; "try a calm room tomorrow")
with("pause note"; "reason"; "without blaming the volunteer")

### r | f5g33
count by("active mainsail repairs"; "cloth weight in ounces per square yard")
tell("the user"; #1)
total of("labor hours promised this week")

### r | f5g34
match by("incoming rigging work orders"; "stainless turnbuckle drawer"; "part")
either(is("short on parts"; "yes"); then(do("sew the canvas work now"); do("carry the missing hardware onto Monday's chandlery order")); "no change")

### r | f5g35
allowed only for("stepping a mast over 12 meters"; "a certified crane operator")
ahead of("storm-damaged commercial fishing boats"; "pleasure yachts"; "bumped")
because(#2; "their crew loses daily income")

### r | f5g36
every("24 months"; do("spread every genoa out on the loft floor to inspect UV leech stitching"))
either(is("thread looks chalky when rubbed"; "yes"); then(do("tape a repair flag on the clew"); ask("Mateo"; "call the skipper")); "no action")

### r | f5g37
every("30 minutes"; do("check each sealed transport cooler"))
keep("coolers"; not(is("temperature between 2.0 °C and 6.0 °C"; "yes")))
tell("the user"; #2)

### r | f5g38
ahead of(do("reconcile every whole-blood collection bag barcode against its paired pilot-tube labels"); "the van departs"; "before")
when(is("any tube has no matching bag"; "yes"); do("hold the batch"))

### r | f5g39
lasting("deferral of whole-blood donors"; "56 days since their last donation")
allowed only for("overriding a borderline pulse check after a 10-minute seated rest"; "the charge nurse")

### r | f5g40
do("log both who packed the cooler at the church hall and who broke the tamper seal at the main lab")
do("zip-tie the replacement seal in red")
not(is("donor names on the courier clipboard"; "yes"))

### r | f5g41
is within("room temperature held for at least 3 hours"; "the set point"; "1.0 °C")
when(#1; do("tune the reed ranks"))
because(#2; "metal pipes drift flat as the air cools")

### r | f5g42
keep("pipes in the Great chorus"; more than("cents off A=440 Hz"; "3.5 cents"))
in order of(#1; "drift in cents, largest first")
do("log the pipes in #2")

### r | f5g43
match by("ciphered-note report from Sunday's organist"; "chest-leather replacement list"; "location")
because(#1; "we bundle nearby repairs during the same scaffold rental")

### r | f5g44
allowed only for("handing out the loft padlock key"; "the church warden")
either(is("a wooden bourdon pipe sounds breathy"; "yes"); then(do("tap the stopper gently with a rawhide mallet"); message("Klaus"; "the breathy-pipe note"; "a voice memo")); "no action")

### r | f5g45
lasting("hold every raw-milk tomme wheel before release, from make date"; "at least 60 days")
tell("the user"; keep("batches"; is("clearing aging in the next 5 days"; "yes")))

### r | f5g46
every("48 hours"; do("flip Rack 2 wheels and brush them with 3.2% brine"))
not in("Rack 2 wheels"; "wheels already washed today")
because(#2; "we do not over-salt the rind")

### r | f5g47
match by("pasteurizer lot codes from Batch 118"; "last week's farm-shop invoices"; "lot code")
when(is("culture test comes back off"; "yes"); tell("buyers in #1"; "a notice"))

### r | f5g48
when(any of(is("cave wheel smells sharply ammoniated"; "yes"); is("cave wheel feels slippery"; "yes")); do("pull the wheel onto the oak quarantine board"))
hand to("Elena"; "the wheel on the oak quarantine board")
allowed only for("clearing the wheel back to retail"; any of("Elena"; "the food-safety inspector"))

### r | f5g49
match by("Tuesday evening voice check-ins"; "county ARES roster"; "FCC callsign")
keep("registered stations"; not(is("checked in during the last 3 consecutive weeks"; "yes")))
tell("the user"; #2)

### r | f5g50
when(less than("solar battery bank voltage at dawn"; "11.85 volts"); tell("hilltop crew"; "an alert"))
when(less than("solar battery bank voltage at dawn"; "11.85 volts"); until("recharge"; do("drop the repeater to low-power 5 watts")))

### r | f5g51
allowed only for("enabling the cross-band link during a storm net"; any of("the repeater trustee"; "an Extra-class control operator"))
with("every link-up log"; "weather warning number"; "logged")

### r | f5g52
when(lasting("primary net controller silent mid-storm"; "4 minutes"); hand to("backup station"; "control"))
then(#1; do("confirm the handoff on air with your callsign"))
ask("Yusuf"; "log the relay shift")

### r | f5g53
lasting(do("keep every newly pressed plant shipment inside the -20 °C blast freezer"); "72 continuous hours")
ahead of(#1; "filing it in the main cabinets"; "before")
because(#2; "beetle larvae ruin dried sheets")

### r | f5g54
match by("outgoing university loan manifests"; "returned herbarium sheet barcodes"; "barcode")
keep(#1; more than(days between("due date"; "today"); "30 days"))
tell("the user"; #2)

### r | f5g55
allowed only for("authorizing tissue sampling from a holotype sheet"; "the senior curator")
either(any of(is("collector's locality tag faded"; "yes"); is("collector's locality tag uncertain"; "yes")); with("original pencil note"; "placement"; "stapled beside the typed label"); "no action")

### r | f5g56
not(do("publish exact GPS coordinates for endangered orchids on the public portal"))
rounded to a multiple of("GPS coordinates for endangered orchids"; "10 km grid square")
hand to("Beatriz"; "verify the redaction before export")

### r | f5g57
match by("open youth-bike build tickets"; "donated-parts bins"; "wheel diameter in inches and brake type")
keep("builds"; is("blocked by missing parts"; "yes"))
tell("the user"; #2)

### r | f5g58
do("torque carbon stem bolts to 5.0 N·m, tolerance ±0.2 N·m")
when(any of(more than("months since last calibration"; "6 months"); more than("uses since last calibration"; "500 uses")); do("send the torque wrench for recalibration"))

### r | f5g59
allowed only for("operating the electric repair-stand lift"; "adult shop leads")
keep("members"; more than("days a project bike is on the storage rack"; "14 days"))
tell("members in #2"; "a warning")
when(more than("days on the storage rack"; "30 days"); do("reclaim parts"))

### r | f5g60
ahead of(do("take the rebuilt commuter bike for a block test ride, squeeze both brake levers hard"); "the bike leaves the shop"; "before")
ask("Keiko"; "her signature on the safety hang-tag")
either(is("headset feels gritty"; "yes"); do("put it straight back on Stand 1"); "no action")



WRITE YOUR ANSWERS to the file named in your task: for every block, the same ### header line copied exactly, then your sentences.
