For each block below, someone wrote a request as steps. Using ONLY what the steps say, write the request back as one or two plain English sentences, the way the person probably said it. Don't add anything the steps don't say.

### r | f6g01
keep("coastal channel buoys"; less than("battery bank voltage in last 14 days"; "11.8 volts"))
in order of(#1; "voltage, lowest first")

### r | f6g02
keep("active lightstations"; is("foghorn compressor missed monthly pressure check"))
count by(#1; "headland district")
keep(#2; at least("overdue count"; "2"))
do("flag these districts")

### r | f6g03
match by("offshore spar buoys"; "chain inspection ledger"; "buoy")
keep(#1; more than("upper mooring shackle thickness loss"; "12 percent"))
do("show those")

### r | f6g04
keep("outer harbor approach buoys"; not(is("struck by vessel traffic")))
average of("lantern flash-rhythm drift before winter ice-buoy swaps")
average of("lantern flash-rhythm drift after winter ice-buoy swaps")

### r | f6g05
either(is("district engineer logged storm deferral with weather reason"); "no urgent dispatch"; hand to("tender crew"; "urgent dispatch of unlit reef beacon"))

### r | f6g06
keep("broadband seismograph vaults"; at least(count where("days this month"; is("GPS clock drift above 5 milliseconds")); "3"))

### r | f6g07
first n of(in order of("borehole geophone stations"; "packet loss rate over past 72 hours, highest first"); "6")
each(#1; field("last battery swap date"; "station"))

### r | f6g08
keep("stations"; more than("hours silent"; "6 hours"))
do("note those stations")

### r | f6g09
keep("vault sensors"; more than("tilt angle shift since spring thaw inspection"; "0.4 degrees"))
do("flag these vault sensors")
hand to("regional crew"; "re-leveling ticket")

### r | f6g10
held when(is("station newly installed"); "automatic tremor alerts"; "station serial number")
until(is("calibration trace approved by duty seismologist"); do("hold automatic tremor alerts"))

### r | f6g11
keep("custom glass sign orders in past two weeks"; not(at least("vacuum manifold pressure reached during bombarding"; "4 torr")))

### r | f6g12
keep("cold-weather outdoor tube runs"; is("this quarter"))
group(#1; "phosphor coating color")
add up each(#2; "mercury dose milligrams")
add up each(#2; "argon fill counts")

### r | f6g13
keep("electrode batches"; more than(share where("sealed glass units"; "developed dark spots in 24-hour burn-in rack test"); "8 percent"))

### r | f6g14
match by("ruby-red neon tubes"; "powder-coated green argon tubes"; "diameter")
average of("transformer draw in milliamps, ruby-red neon tubes")
average of("transformer draw in milliamps, powder-coated green argon tubes")

### r | f6g15
held when(is("glassmaker marks lead glass too brittle for ribbon-burner annealing"); "re-pumping of cracked vintage theater letter"; "quarantined")

### r | f6g16
keep("saturation diving runs"; both(more than("canister hours of use"; "18 hours"); not(is("logged changeout"))))

### r | f6g17
each(#1; average of("heliox oxygen fraction"))
each(#1; smallest of("umbilical hot-water temperature"))
keep("bell sorties"; is("in the last 30 days"))

### r | f6g18
in order of("commercial decompression schedules"; "total hold duration")
keep(#1; is("medical lock transfer paused descent clock"))

### r | f6g19
match by("diver pressure logs"; "pre-dive gas cylinder certificates"; "cylinder")
keep(#1; more than(days between("fill date"; "deployment date"); "60 days"))

### r | f6g20
either(is("diving medical officer signs written waiver with standby oxygen ready"); "blowdown clearance allowed"; held when(more than("chamber humidity"; "75 percent"); "chamber blowdown clearance"; "humidity above 75 percent"))

### r | f6g21
keep("bespoke rabbit-fur felt hats"; more than("hours waiting on cedar steam block"; "48 hours"))
group(#1; "crown block shape")

### r | f6g22
keep("custom millinery orders"; is("brim curl flange changed after final fitting"))
count where(#1; is("required re-stiffening with shellac"))

### r | f6g23
match by("client head-conformateur cards"; "grosgrain sweatband stock"; "size")
keep("sizes"; less than(count("matching bands remaining on shelf"); "4"))
do("flag these sizes")

### r | f6g24
keep("fur-hoods from last two seasons"; not(is("trial hood bought for apprentice practice")))
group(#1; "supplier")

### r | f6g25
held when(is empty("stitch-inspector stamp"); "shipment of bridal fascinator"; "missing stitch-inspector stamp")
do("return the fascinator to the trimming bench with the wedding date highlighted")

### r | f6g26
keep("black-pine specimens"; more than("months overdue for root pruning"; "6 months"))
in order of(#1; "tree age, oldest first")

### r | f6g27
keep("potted maples"; both(is("coarse akadama mix"); more than("substrate drainage test time"; "45 seconds")))
count by(#1; "overwintering cold-frame bench")

### r | f6g28
keep("junipers"; both(more than("days copper training wire left on"; "120 days"); not(is("bark-bite check logged this spring"))))
do("flag these junipers")

### r | f6g29
share where("nebari root grafts on heated greenhouse benches"; is("survived"))
share where("nebari root grafts on shaded outdoor racks"; is("survived"))

### r | f6g30
either(is("head curator approves a short indoor display"); "loan request continues"; held when(is("deciduous specimen repotted within last nine months"); "exhibition loan requests"; "repotted within nine months"))

### r | f6g31
keep("carved wooden carousel horses"; more than("brass jumper-pole crank play during spring safety check"; "2 millimeters"))

### r | f6g32
group("inner standers and outer jumpers since January"; "figure row")
add up each(#1; "restoration labor hours")
add up each(#1; "gold-leaf sheet count")

### r | f6g33
match by("platform decking sections"; "sweep-arm bearing logs"; "deck bay")
keep(#1; at least(count("leveling shims needed in same season"); "2"))

### r | f6g34
keep("painted chariot panels"; both(is("gesso cracking worse than last autumn condition photos"); not(is("already stripped for repainting"))))

### r | f6g35
held when(more than("grease-cup temperature"; "65 Celsius"); "center-pole clutch drive"; "grease-cup temperature above 65 Celsius")
message("park mechanic"; "affected bearing number"; "alert")

### r | f6g36
keep("coastal Doppler radar sites"; both(more than("klystron tube runtime"; "18000 hours"); not(is("scheduled replacement order"))))

### r | f6g37
in order of("regional weather radar domes"; average of("pedestal azimuth motor current during gale-force winds in past six months"))

### r | f6g38
keep("towers"; more than("pressurization line leak overnight"; "3 psi"))
match by("waveguide desiccant dryer logs"; "humidity alarms"; "tower")

### r | f6g39
average of("clutter-map baseline attenuation before hydrophobic paint on highland radome panels")
average of("clutter-map baseline attenuation after hydrophobic paint on highland radome panels")
do("apply fresh hydrophobic paint to fiberglass radome panels")

### r | f6g40
held when(is("severe thunderstorm watch active in that radar's sector"); "non-urgent radome caulking"; "forecast office watch ID")

### r | f6g41
keep("inoculated holm-oak blocks"; less than("topsoil pH in autumn lab assays"; "7.6"))
in order of(#1; "pH, lowest first")

### r | f6g42
group("December dog-search transects"; "irrigation dripper zone")
add up each(#2; "harvested winter truffle grams")
share where("harvested winter truffles in each zone"; is("extra grade"))

### r | f6g43
match by("sapling mycorrhiza certification lots"; "orchard row maps"; "block")
keep(#1; both(more than("block age"; "6 years"); is("zero fruiting finds so far")))

### r | f6g44
keep("search dogs"; not(is("rookie in first season")))
average of("basket weight per search hour, morning frost runs")
average of("basket weight per search hour, afternoon runs")

### r | f6g45
until(is("agronomist verifies soil moisture dry enough to prevent compaction"); held when(is("on hillside block"); "limestone spreading"; "crew name"))

### r | f6g46
keep("harbor tugs scheduled for graving dock"; less than("zinc hull anode remaining mass at last dive survey"; "25 percent"))

### r | f6g47
keep("towing winches"; less than("brake lining thickness"; "spec"))
count by(#1; "fleet class")
first n of(in order of("tugs"; "escort hours this year, heaviest first"); "3")
do("show the three tugs")

### r | f6g48
match by("vessel docking plans"; "timber keel-block inventories"; "haul-out")
keep(#1; both(is("needs extra bilge cribbing wedges"); not(is("in the yard"))))
do("flag these haul-outs")

### r | f6g49
group("escort tug winches"; "bow or stern")

### r | f6g50
when(is("azimuth thruster shaft seal leaks during pressure testing"); do("stop drydock flooding immediately"))
message("port engineer"; "bay number"; "page")

### r | f6g51
keep("seasoned yew bow staves in drying loft"; both(at least("months stored"; "36 months"); is within("moisture reading"; "10 percent"; "1 percent")))

### r | f6g52
group("custom longbows finished this year"; "stave wood species")
each(#1; average of("draw-weight loss in pounds after 500 tiller pulls"))

### r | f6g53
keep("dozens of arrows"; not(at least(count where("cedar arrow shafts"; is within("spine reading"; "bow spine band"; "2 pounds")); "12")))
do("flag these dozens")

### r | f6g54
keep("bow limbs"; both(more than("string-follow set after heat-tempering"; "1.5 inches"); not(is("laminated recurve"))))

### r | f6g55
ahead of(do("reject this Flemish-twist bowstring"); "dispatch"; "before")
message("archer"; "replacement note with corrected brace height"; "note")
keep("Flemish-twist bowstrings"; is("frayed serving loops"))

### r | f6g56
keep("harvested igusa rush bundles"; more than("kiln moisture reading after drying"; "13 percent"))
in order of(#1; "farm lot number")

### r | f6g57
keep("finished tatami mats"; is("warp hemp tension alarm tripped during loom weaving in last 30 days"))
count by(#2; "brocade border pattern")

### r | f6g58
match by("room layout measurements"; "compressed straw-core stock"; "room")
keep(#1; both(is("tea-room order"); both(is("requires non-standard mat width"); not(is("cut yet")))))

### r | f6g59
keep("rush lots in lowland paddies"; not(is("damaged by typhoon lodging")))
group(#1; "first-cut or late-cut")

### r | f6g60
until(both(is("master weaver checks corner miter seams under raking light"); is("room-grid card signed")); held when(is("temple-hall mat set"); "delivery"; "awaiting master weaver check and room-grid card"))



WRITE YOUR ANSWERS to the file named in your task: for every block, the same ### header line copied exactly, then your sentences.
