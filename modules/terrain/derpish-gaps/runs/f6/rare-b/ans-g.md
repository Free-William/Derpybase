### f6g01
field(buoys; "coastal channel")
is(#1; "yes")
keep(buoys; #2)
field(#3; "battery bank voltage")
less than(#4; "11.8 volts")
keep(#3; #5)
in order of(#6; "voltage, lowest first")
missing: dropped during the last 14 days

### f6g02
field(lightstations; "active")
is(#1; "yes")
keep(lightstations; #2)
field(#3; "foghorn compressor missed monthly pressure check")
is(#4; "yes")
keep(#3; #5)
group(#6; "headland district")
count each(#7)
at least(#8; 2)
message("me"; #9; "screen")

### f6g03
match by("offshore spar buoys"; "chain inspection ledger"; "buoy")
field(#1; "upper mooring shackle thickness loss")
more than(#2; "12 percent")
keep(#1; #3)
message("me"; #4; "screen")

### f6g04
field(buoys; "struck by vessel traffic")
not(#1)
keep(buoys; #2)
field(#3; "flash rhythm drift before winter swap")
average of(#4)
field(#3; "flash rhythm drift after winter swap")
average of(#6)
minus(#7; #5)
missing: outer harbor approaches only

### f6g05
field(reef beacons; "lit")
not(#1)
field(reef beacons; "storm deferral with weather reason logged by district engineer")
not(#3)
both(#2; #4)
keep(reef beacons; #5)
hand to("tender crew"; #6)

### f6g06
field(vaults; "broadband seismograph")
is(#1; "yes")
keep(vaults; #2)
field(#3; "days with GPS clock drift above 5 milliseconds this month")
count(#4)
at least(#5; 3)
keep(#3; #6)

### f6g07
field(stations; "packet loss rate, past 72 hours")
in order of(stations; #1)
missing: keep the top six, highest loss rate first
field(stations; "last battery swap date")
message("me"; #4; "screen")

### f6g08
missing: median background noise floor at night for each mountain seismic subnet
field(stations; "hours silent")
more than(#2; "6 hours")
keep(stations; #3)
message("me"; #4; "screen")

### f6g09
field(vaults; "tilt shift since spring thaw inspection")
more than(#1; "0.4 degrees")
keep(vaults; #2)
do("flag these")
hand to("regional crew"; "re-leveling ticket")

### f6g10
is(stations; "newly installed")
keep(stations; #1)
field(#2; "calibration trace approved by duty seismologist")
not(#3)
keep(#2; #4)
until("duty seismologist approves its calibration trace"; do("hold automatic tremor alerts"))
field(#5; "serial number")

### f6g11
field(orders; "custom glass sign")
is(#1; "yes")
keep(orders; #2)
field(#3; "vacuum manifold pressure during bombarding")
less than(#4; "4 torr")
not(#5)
keep(#3; #6)
missing: in the past two weeks

### f6g12
field(tube runs; "cold-weather outdoor")
is(#1; "yes")
keep(tube runs; #2)
group(#3; "phosphor coating color")
add up each(#4; "mercury dose in milligrams")
add up each(#4; "argon fill count")
missing: this quarter only

### f6g13
field(batches; "dark spot rate in 24-hour burn-in rack test")
more than(#1; "8 percent")
keep(batches; #2)

### f6g14
field(tubes; "ruby-red neon")
is(#1; "yes")
keep(tubes; #2)
field(#3; "transformer draw in milliamps")
average of(#4)
field(tubes; "powder-coated green argon")
is(#6; "yes")
keep(tubes; #7)
field(#8; "transformer draw in milliamps")
average of(#9)
missing: same diameter for both groups

### f6g15
is(letters; "cracked")
is(letters; "lead glass marked too brittle for ribbon-burner annealing")
both(#1; #2)
keep(letters; #3)
do("quarantine these from re-pumping")

### f6g16
field(runs; "scrubber sodalime canister hours")
more than(#1; "18 hours")
field(runs; "changeout logged")
not(#3)
both(#2; #4)
keep(runs; #5)
message("me"; #6; "screen")

### f6g17
field(sorties; "heliox oxygen fraction")
average of(#1)
field(sorties; "umbilical hot-water temperature")
missing: minimum umbilical hot-water temperature per bell sortie
missing: last 30 days only

### f6g18
in order of(schedules; "total hold duration")
field(runs; "medical lock transfer paused descent clock")
is(#2; "yes")
keep(runs; #3)
message("me"; #1; "screen")

### f6g19
put together("diver pressure logs"; "pre-dive gas cylinder certificates")
days between("heliox quad fill date"; "deployment date")
more than(#2; "60 days")
keep("heliox quads"; #3)

### f6g20
is("chamber humidity"; "above 75 percent")
either(#1; do("block chamber blowdown clearance"); "clearance allowed")
allowed only for("written waiver with standby oxygen ready"; "diving medical officer")

### f6g21
field(hats; "stage")
is(#1; "waiting on cedar steam block")
keep(hats; #2)
field(#3; "hours on cedar steam block")
more than(#4; "48 hours")
keep(#3; #5)
group(#6; "crown block shape")
message("me"; #7; "screen")

### f6g22
field(orders; "brim curl flange changed after final fitting")
is(#1; "yes")
keep(orders; #2)
field(#3; "re-stiffened with shellac")
is(#4; "yes")
keep(#3; #5)
count(#6)

### f6g23
field(cards; "head conformateur size")
field(bands; "grosgrain sweatband size")
match by(cards; bands; "size")
group(bands; "size")
count each(#4)
less than(#5; 4)
keep(#4; #6)
do("flag these sizes")

### f6g24
field(hoods; "bought for apprentice practice")
not(#1)
keep(hoods; #2)
group(#3; "supplier")
field(#3; "pouncing rework rate")
each(#4; average of(#5))
missing: over the last two seasons only

### f6g25
field(fascinators; "stitch-inspector stamp")
not(#1)
keep(fascinators; #2)
do("hold shipment of these")
hand to("trimming bench"; #3)
missing: highlight the wedding date on the return

### f6g26
field(specimens; "species")
is(#1; "black pine")
keep(specimens; #2)
field(#3; "months overdue for root pruning")
more than(#4; "6 months")
keep(#3; #5)
in order of(#6; "tree age")
missing: ordered from oldest to youngest
message("me"; #7; "screen")

### f6g27
field(maples; "overwintering cold-frame bench")
field(maples; "substrate drainage test seconds")
more than(#2; "45 seconds")
field(maples; "coarse akadama mix")
is(#4; "yes")
both(#3; #5)
keep(maples; #6)
count by(#7; "overwintering cold-frame bench")

### f6g28
field(junipers; "copper training wire days on")
more than(#1; "120 days")
field(junipers; "bark-bite check logged this spring")
is(#3; "yes")
not(#4)
both(#2; #5)
keep(junipers; #6)
message("me"; #7; "screen")

### f6g29
field(greenhouse benches; "root-graft survival percentage")
average of(#1)
field(shaded outdoor racks; "root-graft survival percentage")
average of(#3)
minus(#2; #4)
missing: over the past three years only

### f6g30
field(specimens; "deciduous")
is(#1; "yes")
keep(specimens; #2)
field(#3; "repotted within last nine months")
is(#4; "yes")
keep(#3; #5)
until("head curator approves a short indoor display"; do("pause exhibition loan requests"))

### f6g31
field(horses; "brass jumper-pole crank play in millimetres")
more than(#1; "2 millimeters")
keep(horses; #2)
missing: during the spring safety check only
message("me"; #3; "screen")

### f6g32
field(restoration entries; "labor hours")
group(restoration entries; "figure row")
add up each(#2; "labor hours")
field(restoration entries; "gold-leaf sheet count")
add up each(#2; "gold-leaf sheet count")
missing: inner standers and outer jumpers only, since January

### f6g33
field(deck sections; "bay")
field(bearing logs; "leveling shim count")
match by(deck sections; bearing logs; "deck bay")
field(#3; "leveling shims this season")
at least(#4; 2)
keep(#3; #5)

### f6g34
field(panels; "gesso cracking now")
field(panels; "gesso cracking last autumn")
more than(#1; #2)
field(panels; "stripped for repainting")
not(#4)
both(#3; #5)
keep(panels; #6)

### f6g35
field(clutches; "grease-cup temperature")
more than(#1; "65 Celsius")
either(#2; do("lock out the center-pole clutch drive"); "no lock out")
message("park mechanic"; "affected bearing number"; "alert")

### f6g36
field(radar sites; "klystron tube runtime")
more than(#1; "18000 hours")
field(radar sites; "scheduled replacement order")
not(#3)
both(#2; #4)
keep(radar sites; #5)
message("me"; #6; "screen")

### f6g37
field(domes; "pedestal azimuth motor current during gale-force winds")
average of(#1)
in order of(domes; #2)
missing: past six months only

### f6g38
do("check waveguide desiccant dryer logs against humidity alarms")
field(towers; "pressurization line leak overnight")
more than(#2; "3 psi")
keep(towers; #3)

### f6g39
field(stations; "baseline attenuation before hydrophobic paint")
average of(#1)
field(stations; "baseline attenuation after hydrophobic paint")
average of(#3)
minus(#4; #2)
missing: highland stations with fiberglass radome panels only

### f6g40
is("severe thunderstorm watch"; "active in that radar's sector")
either(#1; do("defer non-urgent radome caulking"); "caulking proceeds")
missing: note the forecast office watch ID

### f6g41
field(blocks; "inoculated holm-oak")
is(#1; "yes")
keep(blocks; #2)
field(#3; "topsoil pH in autumn lab assay")
less than(#4; "7.6")
keep(#3; #5)
in order of(#6; "pH, lowest first")

### f6g42
field(finds; "winter truffle grams")
total of(#1)
field(finds; "extra grade grams")
divided by(#3; #1)
times(#4; "100 percent")
group(transects; "irrigation dripper zone")
add up each(#6; "winter truffle grams")
missing: December dog-search transects only

### f6g43
match by(lots; orchard row maps; "row")
field(blocks; "age in years")
more than(#2; "6 years")
field(blocks; "fruiting finds so far")
is(#4; 0)
both(#3; #5)
keep(blocks; #6)

### f6g44
field(dogs; "first season")
not(#1)
keep(dogs; #2)
field(#3; "average basket weight per search hour, morning frost runs")
average of(#4)
field(#3; "average basket weight per search hour, afternoon runs")
average of(#6)
minus(#5; #7)

### f6g45
until("agronomist verifies soil moisture is dry enough to prevent compaction"; do("hold limestone spreading on any hillside block"))
missing: log the crew name

### f6g46
field(tugs; "scheduled for graving dock")
is(#1; "yes")
keep(tugs; #2)
field(#3; "zinc hull anode mass remaining percent at last dive survey")
less than(#4; "25 percent")
keep(#3; #5)
message("me"; #6; "screen")

### f6g47
field(winches; "brake lining below spec")
is(#1; "yes")
keep(winches; #2)
group(#3; "fleet class")
count each(#4)
field(tugs; "escort hours this year")
largest of(#6)
missing: the three tugs with the heaviest escort hours this year

### f6g48
put together("vessel docking plans"; "timber keel-block inventories")
field(haul-outs; "extra bilge cribbing wedges needed")
is(#2; "yes")
field(haul-outs; "wedges in yard")
is(#4; "no")
both(#3; #5)
keep(haul-outs; #6)

### f6g49
field(towlines; "hawser chafing-sleeve replacements before synthetic")
average of(#1)
field(towlines; "hawser chafing-sleeve replacements after synthetic")
average of(#3)
minus(#4; #2)
missing: escort tugs, separating bow and stern winches

### f6g50
is("azimuth thruster shaft seal"; "leaks during pressure testing")
either(#1; do("stop drydock flooding immediately"); "flooding continues")
message("port engineer"; "bay number"; "page")

### f6g51
field(staves; "location")
is(#1; "drying loft")
keep(staves; #2)
field(#3; "months stored")
at least(#4; 36)
keep(#3; #5)
field(#6; "moisture reading")
is within(#7; "10 percent"; "1 percent")
keep(#6; #8)

### f6g52
field(longbows; "tiller pulls")
is(#1; "500")
keep(longbows; #2)
field(#3; "draw-weight loss after 500 pulls, in pounds")
group(#3; "stave wood species")
each(#5; average of(#4))
missing: finished this year only

### f6g53
match by("cedar arrow shafts"; "customer bow orders"; "spine")
field(#1; "shafts in 2-pound spine band")
count(#2)
less than(#3; 12)
keep("customer bow orders"; #4)

### f6g54
field(limbs; "string-follow set after heat-tempering, inches")
field(limbs; "unbraced profile, inches")
minus(#1; #2)
more than(#3; "1.5 inches")
field(limbs; "laminated recurve")
not(#5)
both(#4; #6)
keep(limbs; #7)

### f6g55
field(bowstrings; "Flemish twist")
is(#1; "yes")
field(bowstrings; "frayed serving loops")
is(#3; "yes")
both(#2; #4)
keep(bowstrings; #5)
do("reject these before dispatch")
message("archer"; "replacement note with corrected brace height"; "note")

### f6g56
field(bundles; "kiln moisture after drying")
more than(#1; "13 percent")
keep(bundles; #2)
in order of(#3; "farm lot number")
message("me"; #4; "screen")

### f6g57
field(mats; "warp hemp tension alarm tripped during loom weaving")
is(#1; "yes")
keep(mats; #2)
group(#3; "brocade border pattern")
count each(#4)
missing: last 30 days only

### f6g58
put together("room layout measurements"; "compressed straw-core stock")
field(tea-room orders; "non-standard mat width")
is(#2; "yes")
field(tea-room orders; "cut")
is(#4; "no")
both(#3; #5)
keep(tea-room orders; #6)

### f6g59
field(harvests; "stalk breakage rate")
field(harvests; "damaged by typhoon lodging")
not(#2)
keep(harvests; #3)
group(#4; "first-cut or late-cut")
each(#5; average of(#1))
missing: lowland paddies only

### f6g60
until("master weaver checks corner miter seams under raking light and signs the room-grid card"; do("hold delivery of any temple-hall mat set"))
