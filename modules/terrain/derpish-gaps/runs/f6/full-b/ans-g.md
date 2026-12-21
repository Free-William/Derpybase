### f6g01
keep("coastal channel buoys"; less than("lowest battery bank voltage in the last 14 days"; "11.8 V"))
in order of(#1; "lowest voltage first")
### f6g02
keep("active lightstations"; is("foghorn compressor"; "missed monthly pressure check"))
count by(#1; "headland district")
keep("headland districts"; at least(count("overdue checks in district"); 2))
do("flag each district in that list")
### f6g03
match by("offshore spar buoys"; "chain inspection ledger"; "buoy")
keep(#1; more than("upper mooring shackle thickness loss"; "12 percent of original thickness"))
your way("me"; #2)
### f6g04
keep("outer harbour approach buoys"; not(is("struck by vessel traffic"; "yes")))
minus(average of("lantern flash-rhythm drift after winter ice-buoy swap"); average of("lantern flash-rhythm drift before winter ice-buoy swap"))
### f6g05
keep("reef beacons"; is("lit"; "no"))
either(is("storm deferral with weather reason"; "logged by district engineer"); "no dispatch"; hand to("tender crew"; "urgent dispatch for each unlit reef beacon"))
### f6g06
month of("today")
keep("broadband seismograph vaults"; at least(count where("days this month"; is("GPS clock drift"; "over 5 milliseconds")); 3))
### f6g07
in order of("borehole geophone stations"; "telemetry packet loss rate over past 72 hours, highest first")
first n of(#1; 6)
your way("me"; field(#2; "last battery swap date"))
### f6g08
missing: median background noise floor at night for each mountain seismic subnet
keep("stations"; more than(hours between("last signal"; "next signal"); "6 hours"))
### f6g09
keep("vault sensors"; more than(minus("tilt angle now"; "tilt angle at spring thaw inspection"); "0.4 degrees"))
hand to("regional crew"; "re-leveling ticket for each flagged vault sensor")
### f6g10
until(is("calibration trace"; "approved by duty seismologist"); held when(is("station"; "newly installed"); "automatic tremor alerts"; "station serial number"))
### f6g11
keep("custom glass sign orders in past two weeks"; not(less than("lowest vacuum reached during bombarding"; "4 torr")))
### f6g12
keep("tube runs"; both(is("environment"; "cold-weather outdoor"); is("quarter"; quarter of("today"))))
total of(field(#1; "mercury dose in milligrams"))
group(#1; "phosphor coating colour")
count each(#3)
### f6g13
keep("electrode batches"; more than(share where("sealed glass units"; is("dark spots after 24-hour burn-in rack test"; "yes")); "8 percent"))
### f6g14
match by("ruby-red neon tubes"; "powder-coated green argon tubes"; "diameter")
minus(average of("transformer draw in milliamps, ruby-red neon tubes"); average of("transformer draw in milliamps, powder-coated green argon tubes"))
### f6g15
held when(according to("lead glass too brittle for ribbon-burner annealing"; "glassmaker"); "cracked vintage theatre letter"; "quarantined from re-pumping")
### f6g16
keep("saturation diving runs"; more than("hours of sodalime canister use without logged changeout"; "18 hours"))
your way("me"; #1)
### f6g17
each("bell sorties in last 30 days"; average of("heliox oxygen fraction"))
each("bell sorties in last 30 days"; smallest of("umbilical hot-water temperature"))
### f6g18
in order of("commercial decompression schedules"; "total hold duration")
keep("decompression runs"; is("medical lock transfer paused descent clock"; "yes"))
### f6g19
match by("diver pressure logs"; "gas cylinder certificates"; "cylinder")
keep(#1; both(is("gas"; "heliox"); more than(days between("fill date"; "deployment date"); "60 days")))
### f6g20
either(is("waiver"; "signed by diving medical officer, with standby oxygen ready"); "blowdown clearance"; held when(more than("chamber humidity"; "75 percent"); "chamber blowdown clearance"; "humidity above 75 percent"))
### f6g21
keep("bespoke rabbit-fur felt hats"; more than("hours waiting on cedar steam block"; "48 hours"))
group(#1; "crown block shape")
### f6g22
keep("custom millinery orders"; is("brim curl flange changed after final fitting"; "yes"))
count where(#1; is("re-stiffened with shellac"; "yes"))
### f6g23
match by("client head-conformateur cards"; "grosgrain sweatband stock"; "size")
keep("sizes"; less than(count("matching bands remaining on shelf"); 4))
### f6g24
keep("fur hoods"; not(is("purpose"; "apprentice practice trial")))
each("fur-hood suppliers, last two seasons"; average of("pouncing rework rate"))
### f6g25
keep("bridal fascinators"; is("stitch-inspector stamp"; "missing"))
held when(is("stitch-inspector stamp"; "missing"); "shipment"; "wedding date highlighted")
hand to("trimming bench"; "return fascinator with wedding date highlighted")
### f6g26
keep("black-pine specimens"; more than("months overdue for root pruning"; "6 months"))
in order of(#1; "tree age, oldest first")
your way("me"; #2)
### f6g27
keep("potted maples"; both(is("substrate"; "coarse akadama mix"); more than("substrate drainage test time"; "45 seconds")))
count by(#1; "overwintering cold-frame bench")
### f6g28
keep("junipers"; both(more than("days copper training wire left on"; "120 days"); not(is("bark-bite check logged this spring"; "yes"))))
do("flag these junipers")
### f6g29
minus(average of("nebari root-graft survival, heated greenhouse benches, past three years"); average of("nebari root-graft survival, shaded outdoor racks, past three years"))
### f6g30
either(is("head curator approved short indoor display"; "yes"); "exhibition loan request proceeds"; held when(is("deciduous specimen"; "repotted within last nine months"); "exhibition loan requests"; "repotted specimen"))
### f6g31
keep("carved wooden carousel horses"; more than("brass jumper-pole crank play at spring safety check"; "2 mm"))
### f6g32
add up each(group("inner standers and outer jumpers since January"; "figure row"); "restoration labor hours")
add up each(group("inner standers and outer jumpers since January"; "figure row"); "gold-leaf sheet count")
### f6g33
match by("platform decking sections"; "sweep-arm bearing logs"; "bay")
keep("deck bays"; at least(count("leveling shims in same season"); 2))
### f6g34
keep("painted chariot panels"; both(is("gesso cracking"; "worse than last autumn's condition photos"); not(is("status"; "stripped for repainting"))))
### f6g35
either(more than("grease-cup temperature"; "65 Celsius"); do("lock out the center-pole clutch drive"); "no lockout")
message("park mechanic"; "affected bearing number"; "channel not named")
### f6g36
keep("coastal Doppler radar sites"; both(more than("klystron tube runtime"; "18000 hours"); not(is("scheduled replacement order"; "yes"))))
### f6g37
in order of("regional weather radar domes"; average of("pedestal azimuth motor current during gale-force winds, past six months"))
### f6g38
match by("waveguide desiccant dryer logs"; "humidity alarms"; "tower")
keep("towers"; more than("overnight pressurization line leak"; "3 psi"))
### f6g39
keep("fiberglass radome panels across highland stations"; is("painted with fresh hydrophobic paint"; "yes"))
minus(average of("clutter-map baseline attenuation after paint"); average of("clutter-map baseline attenuation before paint"))
### f6g40
held when(is("severe thunderstorm watch in radar's sector"; "active"); "non-urgent radome caulking"; "forecast office watch ID")
### f6g41
keep("inoculated holm-oak blocks"; less than("topsoil pH in autumn lab assays"; "7.6"))
in order of(#1; "topsoil pH, lowest first")
your way("me"; #2)
### f6g42
group("December dog-search transects"; "irrigation dripper zone")
add up each(#1; "harvested winter truffle grams")
divide each(group("extra-grade truffles"; "irrigation dripper zone"); group("all truffles"; "irrigation dripper zone"))
times(#3; 100)
### f6g43
match by("sapling mycorrhiza certification lots"; "orchard row maps"; "block")
keep("blocks"; both(more than("block age"; "6 years"); is("fruiting finds so far"; "0")))
### f6g44
keep("search runs"; not(is("dog"; "rookie in its first season")))
minus(average of("basket weight per search hour, morning frost runs"); average of("basket weight per search hour, afternoon runs"))
### f6g45
until(is("soil moisture"; "dry enough to prevent compaction, verified by agronomist"); held when(is("block"; "hillside"); "limestone spreading"; "crew name"))
### f6g46
keep("harbour tugs scheduled for graving dock"; less than("zinc hull anode remaining mass at last dive survey"; "25 percent"))
### f6g47
keep("towing winches"; less than("brake lining thickness"; "spec"))
count by(#1; "fleet class")
first n of(in order of("tugs"; "escort hours this year, heaviest first"); 3)
your way("me"; #3)
### f6g48
match by("vessel docking plans"; "timber keel-block inventories"; "haul-out")
keep(#1; less than("bilge cribbing wedges in yard"; "bilge cribbing wedges needed"))
### f6g49
group("escort tug winches"; "bow or stern")
each(#1; minus(average of("chafing-sleeve replacement frequency after switch to synthetic towlines"); average of("chafing-sleeve replacement frequency before switch")))
### f6g50
either(is("azimuth thruster shaft seal"; "leaks during pressure testing"); do("stop drydock flooding immediately"); "flooding continues")
message("port engineer"; "bay number"; "page")
### f6g51
keep("seasoned yew bow staves in drying loft"; both(at least("months stored"; "36 months"); both(at least("moisture reading"; "9 percent"); at least("11 percent"; "moisture reading"))))
### f6g52
group("custom longbows finished this year"; "stave wood species")
each(#1; average of("draw-weight loss in pounds after 500 tiller pulls"))
### f6g53
match by("cedar arrow shaft spine readings"; "customer bow orders"; "dozen")
keep("dozens"; not(at least(count("shafts within a 2-pound spine band"); 12)))
### f6g54
keep("bow limbs"; both(more than("string-follow set after heat-tempering vs unbraced profile"; "1.5 inches"); not(is("type"; "laminated recurve"))))
### f6g55
keep("Flemish-twist bowstrings"; is("serving loops"; "frayed before dispatch"))
do("reject these bowstrings before dispatch")
message("archer"; "replacement note with corrected brace height"; "channel not named")
### f6g56
keep("harvested igusa rush bundles"; more than("kiln moisture reading after drying"; "13 percent"))
in order of(#1; "farm lot number")
your way("me"; #2)
### f6g57
keep("finished tatami mats"; is("warp hemp tension alarm tripped during loom weaving in last 30 days"; "yes"))
count by(#1; "brocade border pattern")
### f6g58
match by("room layout measurements"; "compressed straw-core stock"; "order")
keep(#1; both(is("room"; "tea room"); both(is("mat width"; "non-standard"); not(is("mat cut"; "yes")))))
### f6g59
keep("rush harvest lots in lowland paddies"; not(is("damaged by typhoon lodging"; "yes")))
minus(average of("stalk breakage rate, first-cut"); average of("stalk breakage rate, late-cut"))
### f6g60
until(is("corner miter seams checked under raking light and room-grid card signed by master weaver"; "yes"); held when(is("mat set"; "temple-hall"); "delivery"; "room-grid card"))
