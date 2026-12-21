For each block below, someone wrote a request as steps. Using ONLY what the steps say, write the request back as one or two plain English sentences, the way the person probably said it. Don't add anything the steps don't say.

### r | f6g01
keep(coastal channel buoys; less than(lowest battery voltage over last 14 days; "11.8 volts"))
in order of(#1; "battery voltage, lowest first")

### r | f6g02
keep(active lightstations; is(foghorn compressor pressure check; "missed monthly"))
count by(#1; headland district)
keep(#2; at least(overdue count; "2"))
do("flag these districts")

### r | f6g03
match by(offshore spar buoys; chain inspection ledger; buoy)
keep(#1; more than(upper mooring shackle loss; "12 percent"))
tell("me"; #2)

### r | f6g04
keep(outer harbor approach buoys; not(is(struck by vessel traffic; "yes")))
minus(average of(as it was at(flash rhythm drift; "after winter ice-buoy swaps")); average of(as it was at(flash rhythm drift; "before winter ice-buoy swaps")))

### r | f6g05
keep(reef beacons; is(lit; "no"))
when(not(any where(storm deferrals; both(is(logged by; "district engineer"), is(reason; "weather")))); each(#1; hand to("tender crew"; "urgent dispatch")))

### r | f6g06
keep(broadband seismograph vaults; at least(count(keep(days this month; more than(GPS clock drift; "5 milliseconds"))); "3"))

### r | f6g07
in order of(borehole geophone stations; "telemetry packet loss rate over past 72 hours, highest first")
field("last battery swap date"; #2)
tell("me"; #3)

### r | f6g08
keep(stations; more than(time silent; "6 hours"))
tell("me"; #2)

### r | f6g09
keep(vault sensors; more than(minus(tilt angle now; as it was at(tilt angle; "spring thaw inspection")); "0.4 degrees"))
each(#1; hand to("regional crew"; "re-leveling ticket"))

### r | f6g10
keep(tremor alerts; is(from; "newly installed station"))
until(is(calibration trace; "approved by duty seismologist"); do("hold these alerts"))
with(#2; "note"; "station serial number")

### r | f6g11
keep(custom glass sign orders; not(is(vacuum manifold reached 4 torr during bombarding in past two weeks; "yes")))

### r | f6g12
keep(cold-weather outdoor tube runs; is(period; "this quarter"))
group(#1; phosphor coating color)
each(#2; total of(mercury dose in milligrams))
each(#2; total of(argon fill counts))

### r | f6g13
keep(electrode batches; more than(divided by(count(sealed units with dark spots); count(sealed units)); "8 percent"))

### r | f6g14
match by(ruby-red neon tubes; powder-coated green argon tubes; diameter)
minus(average of(field("transformer draw in milliamps"; neon side)); average of(field("transformer draw in milliamps"; argon side)))

### r | f6g15
keep(cracked vintage theater letters; according to(is(lead glass; "too brittle for ribbon-burner annealing"); "the glassmaker"))
each(#1; do("quarantine from re-pumping"))

### r | f6g16
keep(saturation diving runs; both(more than(scrubber sodalime canister use; "18 hours"), not(is(changeout logged; "yes"))))
tell("me"; #1)

### r | f6g17
keep(bell sorties; days after within(sortie date; "today"; "30 days"))
each(#1; average of(heliox oxygen fraction))
each(#1; first of(in order of(umbilical hot-water temperature; "lowest first")))

### r | f6g18
in order of(commercial decompression schedules; "total hold duration")
keep(runs; is(medical lock transfer paused descent clock; "yes"))

### r | f6g19
match by(diver pressure logs; gas cylinder certificates; cylinder)
keep(#1; more than(days between(fill date; deployment date); "60 days"))

### r | f6g20
when(both(more than(chamber humidity; "75 percent"), not(is(waiver; "signed by diving medical officer with standby oxygen ready"))); do("block chamber blowdown clearance"))

### r | f6g21
keep(bespoke rabbit-fur felt hats; more than(time waiting on cedar steam block; "48 hours"))
group(#1; crown block shape)

### r | f6g22
keep(custom millinery orders; is(brim curl flange; "changed after final fitting"))
count(keep(#1; is(re-stiffened with shellac; "yes")))

### r | f6g23
match by(client head-conformateur cards; grosgrain sweatband stock; size)
keep(sizes; less than(count(matching bands remaining on shelf); "4"))
do("flag these sizes")

### r | f6g24
keep(fur hoods; not(is(purpose; "apprentice practice")))
group(#1; supplier)
each(#2; average of(pouncing rework rate))

### r | f6g25
keep(bridal fascinators; not(is(stitch-inspector stamp; "present")))
each(#1; do("hold shipment"))
each(#1; hand to("trimming bench"; "return with wedding date highlighted"))

### r | f6g26
keep(black-pine specimens; more than(overdue for root pruning; "6 months"))
in order of(#1; "tree age, oldest first")
tell("me"; #2)

### r | f6g27
keep(potted maples; both(more than(substrate drainage test time; "45 seconds"), is(substrate; "coarse akadama mix")))
count by(#1; overwintering cold-frame bench)

### r | f6g28
keep(junipers; both(more than(days copper training wire left on; "120 days"), not(is(bark-bite check logged this spring; "yes"))))
each(#1; do("flag"))

### r | f6g29
minus(average of(survival percentage of nebari root grafts on heated greenhouse benches; "past three years"); average of(survival percentage of nebari root grafts on shaded outdoor racks; "past three years"))

### r | f6g30
keep(deciduous specimens; is(repotted within last nine months; "yes"))
when(not(is(head curator approves short indoor display; "yes")); each(#1; do("pause exhibition loan requests")))

### r | f6g31
keep(carved wooden carousel horses; more than(brass jumper-pole crank play at spring safety check; "2 millimeters"))

### r | f6g32
keep(inner standers and outer jumpers; is(date; "since January"))
group(#1; figure row)
each(#2; total of(restoration labor hours))
each(#2; total of(gold-leaf sheet count))

### r | f6g33
match by(platform decking sections; sweep-arm bearing logs; deck bay)
keep(#1; at least(count(leveling shim events in same season); "2"))

### r | f6g34
keep(painted chariot panels; not(is(stripped for repainting; "yes")))
keep(#1; more than(gesso cracking now; gesso cracking at last autumn's condition photos))

### r | f6g35
when(more than(grease-cup temperature; "65 degrees Celsius"); then(do("lock out the center-pole clutch drive"), message("park mechanic"; "affected bearing number"; "channel not stated")))

### r | f6g36
keep(coastal Doppler radar sites; both(more than(klystron tube runtime; "18000 hours"), not(is(scheduled replacement order; "yes"))))

### r | f6g37
each(regional weather radar domes; average of(pedestal azimuth motor current during gale-force winds over past six months))
in order of(regional weather radar domes; "that average, highest first")

### r | f6g38
match by(waveguide desiccant dryer logs; humidity alarms; tower)
keep(#1; more than(overnight pressurization line leak; "3 psi"))

### r | f6g39
keep(highland stations; is(radome panels hydrophobic paint; "fresh"))
minus(average of(baseline attenuation after paint); average of(baseline attenuation before paint))

### r | f6g40
held when(is(severe thunderstorm watch active in that radar's sector; "yes"); do("defer non-urgent radome caulking"); "forecast office watch ID")

### r | f6g41
keep(inoculated holm-oak blocks; less than(autumn topsoil pH; "7.6"))
in order of(#1; "pH, lowest first")
tell("me"; #2)

### r | f6g42
group(winter truffle harvests; irrigation dripper zone)
each(#1; total of(harvested grams))
each(#1; times(divided by(extra-grade grams; total grams); "100 percent"))

### r | f6g43
match by(sapling mycorrhiza certification lots; orchard row maps; block)
keep(#1; both(more than(block age; "6 years"), is(fruiting finds so far; "0")))

### r | f6g44
keep(runs; not(is(dog; "rookie in first season")))
minus(average of(basket weight per search hour for morning frost runs); average of(basket weight per search hour for afternoon runs))

### r | f6g45
until(is(agronomist verifies soil moisture dry enough; "yes"); each(hillside blocks; do("hold limestone spreading")))
do("log the crew name")
because(do("hold limestone spreading"), "to prevent compaction")

### r | f6g46
keep(harbor tugs; both(is(scheduled for graving dock; "yes"), less than(zinc hull anode mass remaining at last dive survey; "25 percent")))

### r | f6g47
keep(towing winches; less than(brake lining thickness; "spec"))
count by(#1; fleet class)
in order of(tugs; "escort hours this year, heaviest first")
tell("me"; #3)

### r | f6g48
match by(vessel docking plans; timber keel-block inventories; haul-out)
keep(#1; both(is(extra bilge cribbing wedges needed; "yes"), not(is(bilge cribbing wedges in yard; "yes"))))
do("flag these haul-outs")

### r | f6g49
group(escort tugs; "bow or stern winch")
each(#1; minus(hawser chafing-sleeve replacement frequency after switch; hawser chafing-sleeve replacement frequency before switch))

### r | f6g50
when(any where(azimuth thruster shaft seals; is(leaks during pressure testing; "yes")); by(do("stop drydock flooding"); "now"))
message("port engineer"; "bay number"; "channel not stated")

### r | f6g51
keep(seasoned yew bow staves; both(at least(months stored in drying loft; "36"), both(at least(moisture reading; "9 percent"), less than(moisture reading; "11 percent"))))

### r | f6g52
group(custom longbows finished this year; stave wood species)
each(#1; average of(draw-weight loss in pounds after 500 tiller pulls))

### r | f6g53
match by(cedar arrow shaft spine readings; customer bow orders; spine)
keep(dozens; less than(count(keep(shafts; is within(spine; order spine; "2 pounds"))); "12"))
do("flag these dozens")

### r | f6g54
keep(bow limbs; not(is(type; "laminated recurve")))
keep(#1; more than(string-follow set after heat-tempering; "1.5 inches"))

### r | f6g55
keep(Flemish-twist bowstrings; is(serving loops; "frayed"))
each(#1; do("reject before dispatch"))
each(#1; message("archer"; "replacement note with corrected brace height"; "channel not stated"))

### r | f6g56
keep(igusa rush bundles; more than(kiln moisture reading after drying; "13 percent"))
in order of(#1; "farm lot number")
tell("me"; #2)

### r | f6g57
keep(finished tatami mats; is(warp hemp tension alarm tripped during loom weaving in last 30 days; "yes"))
count by(#1; brocade border pattern)

### r | f6g58
match by(room layout measurements; compressed straw-core stock; room)
keep(#1; both(is(order; "tea-room"), not(is(mat width; "standard"))))
do("flag orders not yet cut")

### r | f6g59
keep(rush harvest lots; not(is(damaged by; "typhoon lodging")))
group(#1; "first-cut or late-cut")
minus(average of(stalk breakage rate for first-cut); average of(stalk breakage rate for late-cut))

### r | f6g60
until(both(is(corner miter seams checked under raking light; "yes"), is(room-grid card signed by master weaver; "yes")); each(temple-hall mat sets; do("hold delivery")))



WRITE YOUR ANSWERS to the file named in your task: for every block, the same ### header line copied exactly, then your sentences.
