For each block below, someone wrote a request as steps. Using ONLY what the steps say, write the request back as one or two plain English sentences, the way the person probably said it. Don't add anything the steps don't say.

### r | f6g01
keep("coastal channel buoys"; less than(field("lowest battery voltage in last 14 days"; "coastal channel buoys"); "11.8 V"))
in order of(#1; "voltage, lowest first")

### r | f6g02
keep("active lightstations"; is("foghorn compressor missed monthly pressure check"; "active lightstations"))
group(#1; "headland district")
count each(#2)
keep(#3; at least(#3; 2))
do("flag each district with 2 or more overdue"; #4)

### r | f6g03
match by("offshore spar buoys"; "chain inspection ledger"; "buoy ID")
keep(#1; more than(field("upper mooring shackle thickness loss"; #1); "12 percent"))
do("show"; #2)

### r | f6g04
not in("outer harbor approach buoys"; "buoys struck by vessel traffic")
minus(average of(field("lantern flash-rhythm drift after winter ice-buoy swap"; #1)); average of(field("lantern flash-rhythm drift before winter ice-buoy swap"; #1)))

### r | f6g05
either(is("logged storm deferral with weather reason"; "district engineer"); "no dispatch"; hand to("tender crew"; "urgent dispatch for unlit reef beacon"))

### r | f6g06
keep("broadband seismograph vaults"; at least(count where("days this month"; "GPS clock drift exceeded 5 milliseconds"); 3))

### r | f6g07
first n of(in order of("borehole geophone stations"; "telemetry packet loss rate over past 72 hours, highest first"); 6)
field("last battery swap date"; #1)

### r | f6g08
group("mountain seismic stations"; "subnet")
keep("mountain seismic stations"; more than(field("hours silent"; "mountain seismic stations"); "6 hours"))
do("note each station silent over 6 hours"; #3)

### r | f6g09
keep("vault sensors"; more than(field("tilt shift since spring thaw inspection"; "vault sensors"); "0.4 degrees"))
hand to("regional crew"; "re-leveling ticket for each flagged sensor")

### r | f6g10
held when(not(is("approved by duty seismologist"; "calibration trace")); "automatic tremor alerts from new station"; field("serial number"; "new station"))
ask("duty seismologist"; "approve calibration trace of new station")

### r | f6g11
keep("custom glass sign orders"; not(at least(field("lowest vacuum reached during bombarding in past 2 weeks"; "custom glass sign orders"); "4 torr")))

### r | f6g12
group("cold-weather outdoor tube runs this quarter"; "phosphor coating color")
each(total of(field("mercury dose in milligrams"; #1)); #1)
each(total of(field("argon fill count"; #1)); #1)

### r | f6g13
keep("electrode batches"; more than(share where("sealed glass units"; "developed dark spots during 24-hour burn-in rack test"); "8 percent"))

### r | f6g14
match by("ruby-red neon tubes"; "powder-coated green argon tubes"; "diameter")
minus(average of(field("transformer draw in milliamps"; "ruby-red neon tubes")); average of(field("transformer draw in milliamps"; "powder-coated green argon tubes")))

### r | f6g15
either(is("lead glass marked too brittle for ribbon-burner annealing by glassmaker"; "cracked vintage theater letter"); do("quarantine from re-pumping"; "cracked vintage theater letter"); "no quarantine")

### r | f6g16
keep("saturation diving runs"; more than(field("sodalime canister hours without logged changeout"; "saturation diving runs"); "18 hours"))
do("show"; #1)

### r | f6g17
group("bell sorties in last 30 days"; "bell sortie")
each(average of(field("heliox oxygen fraction"; #1)); #1)
each(smallest of(field("umbilical hot-water temperature"; #1)); #1)

### r | f6g18
in order of("commercial decompression schedules"; "total hold duration")
keep("decompression runs"; is("medical lock transfer paused descent clock"; "decompression runs"))

### r | f6g19
match by("diver pressure logs"; "pre-dive gas cylinder certificates"; "cylinder ID")
keep(#1; more than(days between(field("fill date"; #1); field("deployment date"; #1)); "60 days"))

### r | f6g20
either(both(is("signed"; "written waiver by diving medical officer"); is("ready"; "standby oxygen")); "chamber blowdown clearance allowed"; held when(more than(field("chamber humidity in percent"; "chamber"); "75 percent"); "chamber blowdown clearance"; "humidity over 75 percent"))

### r | f6g21
keep("bespoke rabbit-fur felt hats"; more than(field("hours waiting on cedar steam block"; "rabbit-fur felt hats"); "48 hours"))
group(#1; "crown block shape")

### r | f6g22
keep("custom millinery orders"; is("brim curl flange changed after final fitting"; "custom millinery orders"))
count where(#1; "required re-stiffening with shellac")

### r | f6g23
match by("client head-conformateur cards"; "grosgrain sweatband stock"; "size")
count each(group("grosgrain sweatband stock"; "size"))
keep(#2; less than(#1; 4))

### r | f6g24
not in("fur-hood purchases over last two seasons"; "trial hoods bought for apprentice practice")
group(#1; "supplier")
each(average of(field("pouncing rework rate"; #2)); #2)

### r | f6g25
held when(not(is("stamped by stitch inspector"; "bridal fascinator")); "shipment of bridal fascinator"; "missing stitch-inspector stamp")
hand to("trimming bench"; "bridal fascinator with wedding date highlighted")

### r | f6g26
keep("black-pine specimens"; more than(field("months overdue for root pruning"; "black-pine specimens"); "6 months"))
in order of(#1; "tree age, oldest first")
do("show"; #2)

### r | f6g27
keep("potted maples using coarse akadama mix"; more than(field("drainage test time in seconds"; "potted maples"); "45 seconds"))
group(#1; "overwintering cold-frame bench")
count each(#2)

### r | f6g28
keep("junipers"; both(more than(field("days copper training wire left on"; "junipers"); "120 days"); is empty(field("bark-bite checks logged this spring"; "junipers"))))
do("flag"; #1)

### r | f6g29
minus(average of(field("nebari root-graft survival percentage"; "heated greenhouse benches")); average of(field("nebari root-graft survival percentage"; "shaded outdoor racks")))

### r | f6g30
either(is("approved by head curator for short indoor display"; "exhibition loan request"); "loan request proceeds"; held when(is("repotted within last 9 months"; "deciduous specimen"); "exhibition loan requests"; "deciduous specimen repotted within 9 months"))

### r | f6g31
keep("carved wooden carousel horses"; more than(field("brass jumper-pole crank play in millimetres during spring safety check"; "carved wooden carousel horses"); "2 millimetres"))

### r | f6g32
group("inner standers and outer jumpers since January"; "figure row")
each(total of(field("restoration labor hours"; #1)); #1)
each(total of(field("gold-leaf sheet count"; #1)); #1)

### r | f6g33
match by("platform decking sections"; "sweep-arm bearing logs"; "bay")
keep(#1; at least(count(field("leveling shim events in same season"; #1)); 2))

### r | f6g34
not in("painted chariot panels"; "panels already stripped for repainting")
keep(#1; more than(field("gesso cracking now"; #1); field("gesso cracking at last autumn's condition photos"; #1)))

### r | f6g35
either(more than(field("grease-cup temperature"; "center-pole clutch drive"); "65 Celsius"); then(do("lock out"; "center-pole clutch drive"), tell("park mechanic"; "affected bearing number")); "no lockout")

### r | f6g36
keep("coastal Doppler radar sites"; both(more than(field("klystron tube runtime in hours"; "coastal Doppler radar sites"); "18000 hours"); is empty(field("scheduled replacement order"; "coastal Doppler radar sites"))))

### r | f6g37
in order of("regional weather radar domes"; "average pedestal azimuth motor current during gale-force winds over past six months")

### r | f6g38
match by("waveguide desiccant dryer logs"; "humidity alarms"; "tower")
keep(#1; more than(field("overnight pressurization line leak in psi"; #1); "3 psi"))

### r | f6g39
minus(average of(field("clutter-map baseline attenuation after paint"; "highland fiberglass radome stations")); average of(field("clutter-map baseline attenuation before paint"; "highland fiberglass radome stations")))

### r | f6g40
held when(is("severe thunderstorm watch active in radar sector"; "radar sector"); "non-urgent radome caulking"; field("forecast office watch ID"; "watch"))

### r | f6g41
keep("inoculated holm-oak blocks"; less than(field("topsoil pH in autumn lab assays"; "inoculated holm-oak blocks"); "7.6"))
in order of(#1; "topsoil pH, lowest first")
do("show"; #2)

### r | f6g42
group("December dog-search transects"; "irrigation dripper zone")
each(total of(field("harvested winter truffle grams"; #1)); #1)
each(share where("harvested winter truffles"; "extra grade"); #1)

### r | f6g43
match by("sapling mycorrhiza certification lots"; "orchard row maps"; "block")
keep(#1; both(more than(field("block age in years"; #1); "6 years"); is("zero fruiting finds so far"; #1)))

### r | f6g44
not in("search runs"; "rookie dogs in first season")
minus(average of(field("basket weight per search hour"; "morning frost runs")); average of(field("basket weight per search hour"; "afternoon runs")))

### r | f6g45
held when(not(is("verified dry enough to prevent compaction by agronomist"; "soil moisture")); "limestone spreading on hillside block"; field("crew name"; "limestone spreading"))

### r | f6g46
keep("harbor tugs scheduled for graving dock"; less than(field("zinc hull anode mass remaining at last dive survey"; "harbor tugs scheduled for graving dock"); "25 percent"))

### r | f6g47
keep("towing winches"; less than(field("brake lining thickness"; "towing winches"); "spec thickness"))
group(#1; "fleet class")
count each(#2)
first n of(in order of("tugs"; "escort hours this year, heaviest first"); 3)
do("show"; #4)

### r | f6g48
match by("vessel docking plans"; "timber keel-block inventories"; "haul-out")
keep(#1; more than(field("bilge cribbing wedges needed"; #1); field("bilge cribbing wedges currently in yard"; #1)))

### r | f6g49
group("chafing-sleeve replacements on escort tugs"; "bow or stern winch")
each(minus(average of(field("replacement frequency after switch to synthetic towlines"; #1)); average of(field("replacement frequency before switch to synthetic towlines"; #1))); #1)

### r | f6g50
either(any where("azimuth thruster shaft seals"; "leaks during pressure testing"); then(do("stop drydock flooding"; "drydock"), tell("port engineer"; "bay number")); "no action")

### r | f6g51
keep("seasoned yew bow staves in drying loft"; both(at least(field("months stored"; "seasoned yew bow staves"); "36 months"); both(at least(field("moisture reading in percent"; "seasoned yew bow staves"); "9 percent"); less than(field("moisture reading in percent"; "seasoned yew bow staves"); "11 percent"))))

### r | f6g52
group("custom longbows finished this year"; "stave wood species")
each(average of(field("draw-weight loss in pounds after 500 tiller pulls"; #1)); #1)

### r | f6g53
match by("cedar arrow shaft spine readings"; "customer bow orders"; "spine band")
keep("dozens of cedar arrow shafts"; less than(count where("shafts within 2-pound spine band"; "dozens of cedar arrow shafts"); 12))
do("flag"; #2)

### r | f6g54
not in("bow limbs"; "laminated recurves")
keep(#1; more than(field("string-follow set kept after heat-tempering compared to unbraced profile in inches"; #1); "1.5 inches"))

### r | f6g55
ahead of(do("reject"; "Flemish-twist bowstring with frayed serving loops"); "dispatch")
tell("archer"; "replacement note with corrected brace height")

### r | f6g56
keep("harvested igusa rush bundles"; more than(field("kiln moisture after drying"; "harvested igusa rush bundles"); "13 percent"))
in order of(#1; "farm lot number")
do("show"; #2)

### r | f6g57
keep("finished tatami mats"; is("warp hemp tension alarm tripped during loom weaving in last 30 days"; "finished tatami mats"))
group(#1; "brocade border pattern")
count each(#2)

### r | f6g58
match by("room layout measurements"; "compressed straw-core stock"; "tea-room order")
keep(#1; both(is("non-standard mat width required"; #1); is("not cut yet"; #1)))

### r | f6g59
not in("rush harvest lots in lowland paddies"; "lots damaged by typhoon lodging")
minus(average of(field("stalk breakage rate"; "first-cut rush harvests")); average of(field("stalk breakage rate"; "late-cut rush harvests")))

### r | f6g60
held when(not(both(is("corner miter seams checked under raking light by master weaver"; "temple-hall mat set"); is("room-grid card signed"; "master weaver"))); "delivery of temple-hall mat set"; "awaiting master weaver check")



WRITE YOUR ANSWERS to the file named in your task: for every block, the same ### header line copied exactly, then your sentences.
