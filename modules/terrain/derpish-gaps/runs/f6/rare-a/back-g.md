For each block below, someone wrote a request as steps. Using ONLY what the steps say, write the request back as one or two plain English sentences, the way the person probably said it. Don't add anything the steps don't say.

### r | f6g01
keep(coastal channel buoys; less than(lowest battery voltage in the last 14 days; "11.8 V"))
in order of(#1; "voltage, lowest first")

### r | f6g02
keep(active lightstations; is("foghorn compressor missed its monthly pressure check"))
count by(#1; "headland district")
keep(#2; at least(overdue count in each district; "2"))

### r | f6g03
match by(offshore spar buoys; chain inspection ledger; "buoy")
keep(#1; more than(upper mooring shackle thickness loss; "12 percent"))
your way(me; "show the matches")

### r | f6g04
keep(outer harbor approach buoys; not(is("struck by vessel traffic")))
average of(lantern flash-rhythm drift before winter ice-buoy swaps)
average of(lantern flash-rhythm drift after winter ice-buoy swaps)
minus(#2; #1)

### r | f6g05
keep(reef beacons; is("unlit"))
keep(#1; not(is("storm deferral logged by district engineer with a weather reason")))
hand to("the tender crew"; #2)

### r | f6g06
days from("1st of this month"; "today")
keep(broadband seismograph vaults; at least(count(days in #1 with GPS clock drift more than 5 milliseconds); "3"))

### r | f6g07
in order of(borehole geophone stations; "telemetry packet loss rate over the past 72 hours, highest first")
each(#1; field(#1; "last battery swap date"))

### r | f6g08
keep(stations; more than(hours silent; "6 hours"))

### r | f6g09
each(vault sensors; minus(tilt angle now in degrees; as it was at(tilt angle in degrees; "spring thaw inspection")))
keep(vault sensors; more than(#1; "0.4 degrees"))
hand to("the regional crew"; "re-leveling ticket for each flagged sensor")

### r | f6g10
until(is("the duty seismologist approves its calibration trace"); do("automatic tremor alerts from a newly installed station held, station serial number noted"))

### r | f6g11
days from("two weeks ago"; "today")
keep(custom glass sign orders; is("vacuum manifold failed to reach 4 torr during bombarding in the past two weeks"))

### r | f6g12
keep(outdoor tube runs; is("cold-weather, this quarter"))
group(#1; "phosphor coating color")
each(#2; total of(mercury dose in mg))
each(#2; count(argon fill))

### r | f6g13
keep(electrode batches; more than(divided by(count of dark-spot units in 24-hour burn-in; count of sealed glass units); "8 percent"))

### r | f6g14
match by(ruby-red neon tubes; powder-coated green argon tubes; "diameter")
average of(transformer draw in milliamps for ruby-red neon tubes)
average of(transformer draw in milliamps for green argon tubes)

### r | f6g15
keep(vintage theater letters; is("cracked"))
keep(#1; is("marked by glassmaker as too brittle for ribbon-burner annealing"))
do(#2; "quarantined from re-pumping")

### r | f6g16
keep(saturation diving runs; more than(hours of sodalime canister use; "18 hours"))
keep(#1; not(is("logged changeout")))
your way(me; "show the runs")

### r | f6g17
days from("30 days ago"; "today")
each(bell sorties; average of(heliox oxygen fraction in percent))

### r | f6g18
in order of(commercial decompression schedules; "total hold duration")
keep(#1; is("medical lock transfer paused the descent clock"))

### r | f6g19
match by(diver pressure logs; pre-dive gas cylinder certificates; "cylinder")
keep(#1; more than(days between(heliox quad fill date; deployment date); "60 days"))

### r | f6g20
either(is("a written waiver is signed by the diving medical officer with standby oxygen ready"); "blowdown clearance allowed"; "blowdown clearance blocked")
when(more than(chamber humidity; "75 percent"); #1)

### r | f6g21
keep(bespoke rabbit-fur felt hats; more than(hours waiting on cedar steam block; "48 hours"))
group(#1; "crown block shape")

### r | f6g22
keep(custom millinery orders; is("brim curl flange changed after final fitting"))
keep(#1; is("required re-stiffening with shellac"))
count(#2)

### r | f6g23
match by(head-conformateur cards; grosgrain sweatband stock; "size")
keep(#1; less than(count of matching bands remaining on the shelf; "4"))

### r | f6g24
keep(fur hoods; not(is("trial hood bought for apprentice practice")))
group(#1; "supplier")
each(#2; divided by(count of rework in the last two seasons; count of hoods))

### r | f6g25
keep(bridal fascinators; not(is("stamped by stitch inspector")))
do(#1; "shipment held, wedding date highlighted")
hand to("the trimming bench"; #1)

### r | f6g26
keep(black-pine specimens; more than(months overdue for root pruning; "6 months"))
in order of(#1; "tree age, oldest first")

### r | f6g27
keep(potted maples; is("substrate uses coarse akadama mix"))
keep(#1; more than(drainage test time in seconds; "45 seconds"))
count by(#2; "overwintering cold-frame bench")

### r | f6g28
keep(junipers; more than(days copper training wire left on; "120 days"))
keep(#1; not(is("bark-bite check logged this spring")))
do(#2; "flagged")

### r | f6g29
keep(root grafts; is("on heated greenhouse benches, over the past three years"))
keep(root grafts; is("on shaded outdoor racks, over the past three years"))
average of(root-graft survival percentage on heated greenhouse benches)
average of(root-graft survival percentage on shaded outdoor racks)
minus(#3; #4)

### r | f6g30
keep(deciduous specimens; is("repotted within the last nine months"))
either(is("the head curator approves a short indoor display"); "exhibition loan requests run"; "exhibition loan requests paused")

### r | f6g31
keep(carved wooden carousel horses; more than(brass jumper-pole crank play during spring safety check; "2 mm"))

### r | f6g32
days from("1 January"; "today")
keep(figures; any of(is("an inner stander"); is("an outer jumper")))
group(#2; "figure row")
each(#3; total of(restoration labor hours))
each(#3; total of(gold-leaf sheet count))

### r | f6g33
match by(platform decking sections; sweep-arm bearing logs; "deck bay")
keep(#1; at least(count of leveling shim events in the same season; "2"))

### r | f6g34
keep(painted chariot panels; not(is("already stripped for repainting")))
keep(#1; is("gesso cracking worse than last autumn's condition photos"))

### r | f6g35
when(more than(grease-cup temperature; "65 degrees Celsius"); do("center-pole clutch drive locked out"))
message("the park mechanic"; "affected bearing number"; "default channel")

### r | f6g36
keep(coastal Doppler radar sites; more than(klystron tube runtime in hours; "18000 hours"))
keep(#1; not(is("has a scheduled replacement order")))

### r | f6g37
each(regional weather radar domes; average of(pedestal azimuth motor current during gale-force winds in the past 6 months))
in order of(#1; "average current, largest first")

### r | f6g38
match by(waveguide desiccant dryer logs; humidity alarms; "tower")
keep(#1; more than(overnight pressurization line leak in psi; "3 psi"))

### r | f6g39
each(highland stations; as it was at(clutter-map baseline attenuation; "before hydrophobic paint"))
each(highland stations; as it was at(clutter-map baseline attenuation; "after hydrophobic paint"))
minus(#2; #1)

### r | f6g40
held when(is("severe thunderstorm watch active in that radar's sector"); "non-urgent radome caulking"; "forecast office watch ID")

### r | f6g41
keep(inoculated holm-oak blocks; less than(topsoil pH in autumn lab assays; "7.6"))
in order of(#1; "topsoil pH, lowest first")

### r | f6g42
keep(dog-search transects; is("in December"))
group(#1; "irrigation dripper zone")
each(#2; total of(harvested winter truffle grams))
each(#2; times(divided by(extra-grade grams; harvested winter truffle grams); "100"))

### r | f6g43
match by(sapling mycorrhiza certification lots; orchard row maps; "row")
keep(#1; more than(block age in years; "6 years"))
keep(#2; is("zero fruiting finds so far"))

### r | f6g44
keep(rookie dogs; is("in their first season"))
keep(search runs; not(is("run by a dog in its first season")))
keep(#2; is("a morning frost run"))
keep(#2; is("an afternoon run"))
average of(basket weight per search hour, morning frost runs)
average of(basket weight per search hour, afternoon runs)
minus(#5; #6)

### r | f6g45
held when(not(is("agronomist verifies soil moisture is dry enough to prevent compaction")); "limestone spreading on hillside block"; "crew name")

### r | f6g46
keep(harbor tugs; is("scheduled for graving dock"))
keep(#1; less than(zinc hull anode remaining mass at last dive survey; "25 percent"))

### r | f6g47
keep(towing winches; less than(brake lining thickness; "spec"))
count by(#1; "fleet class")
in order of(harbor tugs; "escort hours this year, heaviest first")

### r | f6g48
match by(vessel docking plans; timber keel-block inventories; "haul-out")
keep(#1; is("needs extra bilge cribbing wedges"))
keep(#2; not(is("in the yard")))
do(#3; "flagged")

### r | f6g49
group(escort tug winches; "bow or stern")
each(#1; as it was at(chafing-sleeve replacement frequency; "before switching to synthetic towlines"))
each(#1; as it was at(chafing-sleeve replacement frequency; "after switching to synthetic towlines"))

### r | f6g50
when(is("azimuth thruster shaft seal leaks during pressure testing"); do("drydock flooding stopped immediately"))
message("the port engineer"; "bay number"; "page")

### r | f6g51
keep(seasoned yew bow staves; at least(months stored in drying loft; "36 months"))
keep(#1; is within(moisture reading; "10 percent"; "1 percent"))

### r | f6g52
keep(custom longbows; is("finished this year"))
group(#1; "stave wood species")
each(#2; average of(draw-weight loss in pounds after 500 tiller pulls))

### r | f6g53
match by(cedar arrow shaft spine readings; customer bow orders; "spine band")
keep(#1; less than(count of shafts within a 2-pound spine band; "12"))
do(#2; "flagged")

### r | f6g54
keep(bow limbs; not(is("laminated recurve")))
keep(#1; more than(string-follow set after heat-tempering relative to unbraced profile, in inches; "1.5 inches"))

### r | f6g55
keep(Flemish-twist bowstrings; is("frayed serving loops"))
do(#1; "rejected before dispatch")
message("the archer"; "replacement note with corrected brace height"; "default channel")

### r | f6g56
keep(harvested igusa rush bundles; more than(kiln moisture reading after drying; "13 percent"))
in order of(#1; "farm lot number")

### r | f6g57
keep(finished tatami mats; is("warp hemp tension alarm tripped during loom weaving in the last 30 days"))
count by(#1; "brocade border pattern")

### r | f6g58
match by(room layout measurements; compressed straw-core stock; "order")
keep(#1; is("tea-room order requiring non-standard mat width"))
keep(#2; not(is("already cut")))

### r | f6g59
keep(rush lots; not(is("damaged by typhoon lodging")))
keep(#1; is("first-cut"))
keep(#1; is("late-cut"))
average of(stalk breakage rate of #2)
average of(stalk breakage rate of #3)
minus(#4; #5)

### r | f6g60
held when(not(is("master weaver checks corner miter seams under raking light and signs the room-grid card")); "delivery of temple-hall mat set"; "room-grid card")



WRITE YOUR ANSWERS to the file named in your task: for every block, the same ### header line copied exactly, then your sentences.
