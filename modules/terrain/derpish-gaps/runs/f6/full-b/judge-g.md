For each block: a reader saw only a rewritten version of the original request and restated it. For each point of the original, answer kept if the restatement carries that point (same meaning, any wording) or lost if it doesn't.

### r | f6g01
Original: List every coastal channel buoy whose solar battery bank dropped below 11.8 volts during the last 14 days, sorted from lowest voltage up.
Restated: Show me the coastal channel buoys whose lowest battery bank voltage in the last 14 days was under 11.8 V, lowest voltage first.
Points:
e1: scope is coastal channel buoys
e2: solar battery bank dropped below 11.8 volts
e3: window is the last 14 days
e4: sorted from lowest voltage up

### r | f6g02
Original: Count active lightstations by headland district where the foghorn compressor missed its monthly pressure check, and flag any district with two or more overdue.
Restated: Take the active lightstations whose foghorn compressor missed the monthly pressure check, count them by headland district, keep the districts with at least 2 overdue checks, and flag each of those districts.
Points:
e1: count active lightstations grouped by headland district
e2: foghorn compressor missed its monthly pressure check
e3: flag districts with two or more overdue stations

### r | f6g03
Original: Match each offshore spar buoy against the chain inspection ledger and show those whose upper mooring shackle lost more than 12 percent of original thickness.
Restated: Match the offshore spar buoys to the chain inspection ledger by buoy, keep the ones with upper mooring shackle thickness loss over 12 percent of original, and show them to me.
Points:
e1: match offshore spar buoys to the chain inspection ledger
e2: upper mooring shackle lost more than 12 percent of original thickness
e3: return the qualifying offshore spar buoys

### r | f6g04
Original: Compare average lantern flash-rhythm drift before and after winter ice-buoy swaps across outer harbor approaches, excluding buoys struck by vessel traffic.
Restated: Leaving out outer harbour approach buoys struck by vessel traffic, what is the average lantern flash-rhythm drift after the winter ice-buoy swap minus the average before it?
Points:
e1: compute average lantern flash-rhythm drift
e2: compare before and after winter ice-buoy swaps
e3: scope is outer harbor approaches
e4: exclude buoys struck by vessel traffic

### r | f6g05
Original: Put any unlit reef beacon on urgent dispatch for the tender crew unless the district engineer already logged a storm deferral with a weather reason.
Restated: Find the reef beacons that are unlit. If the district engineer logged a storm deferral with a weather reason, don't dispatch; otherwise hand the tender crew an urgent dispatch for each unlit reef beacon.
Points:
e1: target is unlit reef beacons
e2: place on urgent dispatch for the tender crew
e3: skip if a storm deferral is already logged
e4: deferral must be logged by the district engineer with a weather reason

### r | f6g06
Original: Find all broadband seismograph vaults whose GPS clock drift exceeded 5 milliseconds on at least three days this month.
Restated: Take this month, and keep the broadband seismograph vaults with GPS clock drift over 5 milliseconds on at least 3 days this month.
Points:
e1: scope is broadband seismograph vaults
e2: GPS clock drift exceeded 5 milliseconds
e3: occurred on at least three days in the current month

### r | f6g07
Original: Show the top six borehole geophone stations by telemetry packet loss rate over the past 72 hours, along with their last battery swap date.
Restated: Order the borehole geophone stations by telemetry packet loss rate over the past 72 hours, highest first, take the first 6, and show me their last battery swap date.
Points:
e1: scope is borehole geophone stations
e2: top six stations ranked by telemetry packet loss rate
e3: measured over the past 72 hours
e4: include each station's last battery swap date

### r | f6g08
Original: For each mountain seismic subnet, calculate the median background noise floor at night and note any station that went silent for over 6 hours.
Restated: Keep the stations where the time between the last signal and the next signal is more than 6 hours.
Points:
e1: grouped by mountain seismic subnet
e2: median nighttime background noise floor
e3: note stations silent for more than 6 hours

### r | f6g09
Original: Flag vault sensors whose tilt angle shifted by more than 0.4 degrees since the spring thaw inspection and assign a re-leveling ticket to the regional crew.
Restated: Keep the vault sensors whose tilt angle now is more than 0.4 degrees beyond the tilt angle at the spring thaw inspection, and hand the regional crew a re-leveling ticket for each flagged one.
Points:
e1: tilt angle shifted more than 0.4 degrees since spring thaw inspection
e2: applies to vault sensors
e3: assign a re-leveling ticket to the regional crew

### r | f6g10
Original: Hold automatic tremor alerts from any newly installed station until the duty seismologist approves its calibration trace, noting the station serial number.
Restated: Until the duty seismologist approves the calibration trace, hold automatic tremor alerts for newly installed stations, noting the station serial number.
Points:
e1: applies to newly installed stations
e2: hold automatic tremor alerts
e3: until the duty seismologist approves the calibration trace
e4: record the station serial number

### r | f6g11
Original: List every custom glass sign order whose vacuum manifold failed to reach 4 torr during bombarding in the past two weeks.
Restated: Keep the custom glass sign orders from the past two weeks, leaving out those where the lowest vacuum reached during bombarding was under 4 torr.
Points:
e1: scope is custom glass sign orders
e2: vacuum manifold failed to reach 4 torr during bombarding
e3: within the past two weeks

### r | f6g12
Original: Sum total mercury dose milligrams and argon fill counts by phosphor coating color across all cold-weather outdoor tube runs this quarter.
Restated: Take the cold-weather outdoor tube runs from this quarter, add up the mercury dose in milligrams, group them by phosphor coating colour, and count each group.
Points:
e1: sum mercury dose milligrams and count argon fills
e2: grouped by phosphor coating color
e3: filtered to cold-weather outdoor tube runs
e4: window is the current quarter

### r | f6g13
Original: Find electrode batches where more than 8 percent of sealed glass units developed dark spots during the 24-hour burn-in rack test.
Restated: Keep the electrode batches where more than 8 percent of the sealed glass units show dark spots after the 24-hour burn-in rack test.
Points:
e1: evaluated per electrode batch
e2: more than 8 percent of sealed glass units developed dark spots
e3: during the 24-hour burn-in rack test

### r | f6g14
Original: Compare average transformer draw in milliamps between ruby-red neon tubes and powder-coated green argon tubes of the same diameter.
Restated: Match the ruby-red neon tubes to the powder-coated green argon tubes by diameter, and work out the average transformer draw in milliamps of the ruby-red neon tubes minus that of the green argon tubes.
Points:
e1: average transformer draw in milliamps
e2: compare ruby-red neon tubes against powder-coated green argon tubes
e3: matched at the same tube diameter

### r | f6g15
Original: Quarantine any cracked vintage theater letter from re-pumping if the glassmaker marks its lead glass as too brittle for ribbon-burner annealing.
Restated: Hold the cracked vintage theatre letter, quarantined from re-pumping, because the glassmaker says the lead glass is too brittle for ribbon-burner annealing.
Points:
e1: target is cracked vintage theater letters
e2: quarantine from re-pumping
e3: when glass is too brittle for ribbon-burner annealing
e4: marked by the glassmaker on lead glass

### r | f6g16
Original: Show all saturation diving runs where chamber carbon-dioxide scrubber sodalime canisters exceeded 18 hours of use without a logged changeout.
Restated: Keep the saturation diving runs with more than 18 hours of sodalime canister use without a logged changeout, and show them to me.
Points:
e1: scope is saturation diving runs
e2: sodalime scrubber canisters exceeded 18 hours of use
e3: without a logged changeout

### r | f6g17
Original: Compute the average heliox oxygen fraction and minimum umbilical hot-water temperature per bell sortie over the last 30 days.
Restated: For each bell sortie in the last 30 days, give the average heliox oxygen fraction, and also the smallest umbilical hot-water temperature.
Points:
e1: compute average heliox oxygen fraction
e2: compute minimum umbilical hot-water temperature
e3: per diving bell sortie
e4: over the last 30 days

### r | f6g18
Original: Rank commercial decompression schedules by total hold duration and list any run where a medical lock transfer paused the descent clock.
Restated: Order the commercial decompression schedules by total hold duration, and keep the decompression runs where a medical lock transfer paused the descent clock.
Points:
e1: rank decompression schedules by total hold duration
e2: list runs with a medical lock transfer
e3: where the transfer paused the descent clock

### r | f6g19
Original: Join diver pressure logs with pre-dive gas cylinder certificates to catch any heliox quad filled more than 60 days before deployment.
Restated: Match the diver pressure logs to the gas cylinder certificates by cylinder, and keep the heliox ones where more than 60 days passed between fill date and deployment date.
Points:
e1: join diver pressure logs with pre-dive gas cylinder certificates
e2: heliox quad filled more than 60 days before deployment
e3: catch non-compliant cylinders

### r | f6g20
Original: Block chamber blowdown clearance whenever chamber humidity exceeds 75 percent unless the diving medical officer signs a written waiver with standby oxygen ready.
Restated: If the waiver is signed by the diving medical officer with standby oxygen ready, give blowdown clearance; otherwise hold the chamber blowdown clearance when chamber humidity is above 75 percent, with the reason "humidity above 75 percent".
Points:
e1: block chamber blowdown clearance
e2: when chamber humidity exceeds 75 percent
e3: unless a written waiver is signed and standby oxygen is ready
e4: waiver signed by the diving medical officer

### r | f6g21
Original: List bespoke rabbit-fur felt hats waiting on cedar steam blocks longer than 48 hours, grouped by crown block shape.
Restated: Keep the bespoke rabbit-fur felt hats that waited more than 48 hours on the cedar steam block, and group them by crown block shape.
Points:
e1: scope is bespoke rabbit-fur felt hats on cedar steam blocks
e2: waiting longer than 48 hours
e3: grouped by crown block shape

### r | f6g22
Original: Find all custom millinery orders whose brim curl flange changed after final fitting and count how many required re-stiffening with shellac.
Restated: Take the custom millinery orders where the brim curl flange changed after the final fitting, and count those that were re-stiffened with shellac.
Points:
e1: brim curl flange changed after final fitting
e2: scope is custom millinery orders
e3: count how many required shellac re-stiffening

### r | f6g23
Original: Match client head-conformateur cards to grosgrain sweatband stock and flag sizes where fewer than four matching bands remain on the shelf.
Restated: Match the client head-conformateur cards to the grosgrain sweatband stock by size, and keep the sizes with fewer than 4 matching bands left on the shelf.
Points:
e1: match client head-conformateur cards to grosgrain sweatband stock
e2: fewer than four matching bands remain on the shelf
e3: flag low-stock sizes

### r | f6g24
Original: Compare pouncing rework rates across fur-hood suppliers over the last two seasons, ignoring trial hoods bought for apprentice practice.
Restated: Keep the fur hoods that aren't apprentice practice trials, and for each fur-hood supplier over the last two seasons give the average pouncing rework rate.
Points:
e1: pouncing rework rate per fur-hood supplier
e2: compare across the last two seasons
e3: ignore trial hoods bought for apprentice practice

### r | f6g25
Original: Hold shipment of any bridal fascinator missing a stitch-inspector stamp and return it to the trimming bench with the wedding date highlighted.
Restated: Take the bridal fascinators missing the stitch-inspector stamp, hold their shipment with the wedding date highlighted, and hand the trimming bench a note to return the fascinator with the wedding date highlighted.
Points:
e1: target is bridal fascinators
e2: missing a stitch-inspector stamp
e3: hold shipment and return to the trimming bench
e4: highlight the wedding date on the return

### r | f6g26
Original: Show every black-pine specimen overdue for root pruning by more than six months, ordered by tree age from oldest to youngest.
Restated: Keep the black-pine specimens more than 6 months overdue for root pruning, put them in order of tree age, oldest first, and show them to me.
Points:
e1: scope is black-pine bonsai specimens
e2: overdue for root pruning by more than six months
e3: ordered by tree age from oldest to youngest

### r | f6g27
Original: Count potted maples by overwintering cold-frame bench where substrate drainage tests took longer than 45 seconds using coarse akadama mix.
Restated: Keep the potted maples in a coarse akadama mix whose substrate drainage test took more than 45 seconds, and count them by overwintering cold-frame bench.
Points:
e1: count potted maples by overwintering cold-frame bench
e2: substrate drainage took longer than 45 seconds
e3: filtered to coarse akadama mix

### r | f6g28
Original: Flag any juniper with copper training wire left on for more than 120 days where no bark-bite check was logged this spring.
Restated: Keep the junipers with copper training wire left on for more than 120 days and no bark-bite check logged this spring, and flag them.
Points:
e1: scope is junipers with copper training wire
e2: wire left on for more than 120 days
e3: no bark-bite check logged this spring
e4: flag for immediate inspection

### r | f6g29
Original: Compare nebari root-graft survival percentages between heated greenhouse benches and shaded outdoor racks over the past three years.
Restated: What is the average nebari root-graft survival on heated greenhouse benches over the past three years minus the average on shaded outdoor racks over the past three years?
Points:
e1: nebari root-graft survival percentage
e2: compare heated greenhouse benches against shaded outdoor racks
e3: over the past three years

### r | f6g30
Original: Pause exhibition loan requests for any deciduous specimen repotted within the last nine months unless the head curator approves a short indoor display.
Restated: If the head curator approved a short indoor display, the exhibition loan request proceeds; otherwise hold exhibition loan requests for a deciduous specimen repotted within the last nine months, with the reason "repotted specimen".
Points:
e1: applies to deciduous specimens repotted within the last nine months
e2: pause exhibition loan requests
e3: unless approved for a short indoor display
e4: approval must come from the head curator

### r | f6g31
Original: List every carved wooden carousel horse whose brass jumper-pole crank showed play above 2 millimeters during the spring safety check.
Restated: Keep the carved wooden carousel horses whose brass jumper-pole crank play at the spring safety check was more than 2 mm.
Points:
e1: scope is carved wooden carousel horses
e2: brass jumper-pole crank play above 2 millimeters
e3: during the spring safety check

### r | f6g32
Original: Total restoration labor hours and gold-leaf sheet count by figure row across inner standers and outer jumpers since January.
Restated: For the inner standers and outer jumpers since January, grouped by figure row, add up the restoration labor hours, and also add up the gold-leaf sheet count.
Points:
e1: sum restoration labor hours
e2: sum gold-leaf sheet count
e3: grouped by figure row across inner standers and outer jumpers
e4: since January

### r | f6g33
Original: Match platform decking sections to sweep-arm bearing logs to identify any deck bay that needed leveling shims twice in the same season.
Restated: Match the platform decking sections to the sweep-arm bearing logs by bay, and keep the deck bays with at least 2 leveling shims in the same season.
Points:
e1: match platform decking sections to sweep-arm bearing logs
e2: needed leveling shims at least twice
e3: within the same operating season

### r | f6g34
Original: Find painted chariot panels where gesso cracking worsened compared to last autumn's condition photos, excluding panels already stripped for repainting.
Restated: Keep the painted chariot panels whose gesso cracking is worse than in last autumn's condition photos and that aren't already stripped for repainting.
Points:
e1: scope is painted chariot panels
e2: gesso cracking worsened since last autumn's condition photos
e3: exclude panels already stripped for repainting

### r | f6g35
Original: Lock out the center-pole clutch drive if grease-cup temperature rises above 65 Celsius and alert the park mechanic with the affected bearing number.
Restated: If the grease-cup temperature is over 65 Celsius, lock out the center-pole clutch drive; otherwise no lockout. Message the park mechanic the affected bearing number; I haven't named a channel.
Points:
e1: grease-cup temperature rises above 65 Celsius
e2: lock out the center-pole clutch drive
e3: alert the park mechanic
e4: include the affected bearing number

### r | f6g36
Original: List all coastal Doppler radar sites where klystron tube runtime crossed 18,000 hours without a scheduled replacement order.
Restated: Keep the coastal Doppler radar sites whose klystron tube runtime is over 18000 hours and that have no scheduled replacement order.
Points:
e1: scope is coastal Doppler radar sites
e2: klystron tube runtime crossed 18,000 hours
e3: without a scheduled replacement order

### r | f6g37
Original: Rank regional weather radar domes by average pedestal azimuth motor current during gale-force winds over the past six months.
Restated: Order the regional weather radar domes by their average pedestal azimuth motor current during gale-force winds over the past six months.
Points:
e1: rank regional weather radar domes by average pedestal azimuth motor current
e2: filtered to gale-force wind periods
e3: over the past six months

### r | f6g38
Original: Check waveguide desiccant dryer logs against humidity alarms to find towers whose pressurization line leaked more than 3 psi overnight.
Restated: Match the waveguide desiccant dryer logs to the humidity alarms by tower, and keep the towers with an overnight pressurization line leak of more than 3 psi.
Points:
e1: cross-check waveguide desiccant dryer logs with humidity alarms
e2: pressurization line leaked more than 3 psi
e3: overnight window

### r | f6g39
Original: Compare clutter-map baseline attenuation before and after applying fresh hydrophobic paint to fiberglass radome panels across highland stations.
Restated: Take the fiberglass radome panels across highland stations that were painted with fresh hydrophobic paint, and work out the average clutter-map baseline attenuation after the paint minus the average before it.
Points:
e1: compare clutter-map baseline attenuation before and after applying fresh hydrophobic paint
e2: applies to fiberglass radome panels
e3: scoped to highland stations

### r | f6g40
Original: Defer non-urgent radome caulking whenever severe thunderstorm watch is active in that radar's sector, noting the forecast office watch ID.
Restated: Hold non-urgent radome caulking while a severe thunderstorm watch is active in the radar's sector, noting the forecast office watch ID.
Points:
e1: defer non-urgent radome caulking
e2: while a severe thunderstorm watch is active in that radar sector
e3: record the forecast office watch ID

### r | f6g41
Original: Show all inoculated holm-oak blocks whose topsoil pH dipped below 7.6 in autumn lab assays, sorted from lowest pH upward.
Restated: Keep the inoculated holm-oak blocks with autumn lab assay topsoil pH under 7.6, order them by topsoil pH, lowest first, and show them to me.
Points:
e1: scope is inoculated holm-oak orchard blocks
e2: topsoil pH dipped below 7.6 in autumn lab assays
e3: sorted from lowest pH upward

### r | f6g42
Original: Sum harvested winter truffle grams and calculate extra-grade yield percentage by irrigation dripper zone across December dog-search transects.
Restated: Group the December dog-search transects by irrigation dripper zone, add up the harvested winter truffle grams for each, then divide the extra-grade truffles by all truffles for each irrigation dripper zone and multiply that by 100.
Points:
e1: sum harvested winter truffle grams
e2: calculate extra-grade yield percentage
e3: grouped by irrigation dripper zone
e4: across December dog-search transects

### r | f6g43
Original: Match sapling mycorrhiza certification lots to orchard row maps and find blocks older than six years with zero fruiting finds so far.
Restated: Match the sapling mycorrhiza certification lots to the orchard row maps by block, and keep the blocks older than 6 years with no fruiting finds so far.
Points:
e1: match sapling mycorrhiza certification lots to orchard row maps
e2: blocks older than six years
e3: zero fruiting finds recorded so far

### r | f6g44
Original: Compare average basket weight per search hour between morning frost runs and afternoon runs, excluding rookie dogs in their first season.
Restated: Leaving out search runs with a rookie dog in its first season, what is the average basket weight per search hour on morning frost runs minus that on afternoon runs?
Points:
e1: average basket weight per search hour
e2: compare morning frost runs against afternoon runs
e3: exclude rookie dogs in their first season

### r | f6g45
Original: Hold limestone spreading on any hillside block until the agronomist verifies soil moisture is dry enough to prevent compaction, logging the crew name.
Restated: Until the agronomist verifies the soil moisture is dry enough to prevent compaction, hold limestone spreading on hillside blocks, noting the crew name.
Points:
e1: applies to hillside orchard blocks
e2: hold limestone spreading
e3: until the agronomist verifies soil moisture is dry enough to avoid compaction
e4: log the spreading crew name

### r | f6g46
Original: List all harbor tugs scheduled for graving dock whose zinc hull anodes have less than 25 percent remaining mass at last dive survey.
Restated: Keep the harbour tugs scheduled for the graving dock whose zinc hull anode had less than 25 percent mass remaining at the last dive survey.
Points:
e1: scope is harbor tugs scheduled for graving dock
e2: zinc hull anodes have less than 25 percent remaining mass
e3: from the last dive survey

### r | f6g47
Original: Count towing winches by fleet class whose brake lining thickness fell below spec and show the three tugs with the heaviest escort hours this year.
Restated: Keep the towing winches with brake lining thinner than spec and count them by fleet class. Then take the first three tugs by escort hours this year, heaviest first, and show me that.
Points:
e1: count towing winches by fleet class
e2: brake lining thickness fell below spec
e3: top three tugs by escort hours this year

### r | f6g48
Original: Join vessel docking plans with timber keel-block inventories to flag any haul-out needing extra bilge cribbing wedges not currently in the yard.
Restated: Match the vessel docking plans to the timber keel-block inventories by haul-out, and keep those where the bilge cribbing wedges in the yard are fewer than the wedges needed.
Points:
e1: join vessel docking plans with timber keel-block inventories
e2: extra bilge cribbing wedges not currently in the yard
e3: flag the haul-out

### r | f6g49
Original: Compare hawser chafing-sleeve replacement frequency before and after switching to synthetic towlines across escort tugs, separating bow and stern winches.
Restated: Group the escort tug winches by bow or stern, and for each group give the average chafing-sleeve replacement frequency after the switch to synthetic towlines minus the average before the switch.
Points:
e1: compare hawser chafing-sleeve replacement frequency before and after synthetic towlines
e2: scope is escort tugs
e3: separated by bow and stern winches

### r | f6g50
Original: Stop drydock flooding immediately if any azimuth thruster shaft seal leaks during pressure testing, and page the port engineer with the bay number.
Restated: If the azimuth thruster shaft seal leaks during pressure testing, stop drydock flooding immediately; otherwise flooding continues. Message the port engineer the bay number by page.
Points:
e1: stop drydock flooding immediately
e2: if any azimuth thruster shaft seal leaks during pressure testing
e3: page the port engineer
e4: include the drydock bay number

### r | f6g51
Original: List seasoned yew bow staves stored in the drying loft for at least 36 months whose moisture reading is between 9 and 11 percent.
Restated: Keep the seasoned yew bow staves in the drying loft that have been stored at least 36 months and have a moisture reading between 9 and 11 percent.
Points:
e1: scope is seasoned yew bow staves in the drying loft
e2: stored for at least 36 months
e3: moisture reading between 9 and 11 percent

### r | f6g52
Original: Calculate the average draw-weight loss in pounds after 500 tiller pulls grouped by stave wood species across custom longbows finished this year.
Restated: Group the custom longbows finished this year by stave wood species, and for each group give the average draw-weight loss in pounds after 500 tiller pulls.
Points:
e1: average draw-weight loss in pounds after 500 tiller pulls
e2: grouped by stave wood species
e3: filtered to custom longbows finished this year

### r | f6g53
Original: Match cedar arrow shaft spine readings against customer bow orders and flag any dozen lacking at least twelve shafts within a 2-pound spine band.
Restated: Match the cedar arrow shaft spine readings to the customer bow orders by dozen, and keep the dozens that don't have at least 12 shafts within a 2-pound spine band.
Points:
e1: match cedar arrow shaft spine readings to customer bow orders
e2: fewer than twelve shafts within a 2-pound spine band
e3: flag the incomplete dozen

### r | f6g54
Original: Find bow limbs that kept more than 1.5 inches of string-follow set after heat-tempering compared to their unbraced profile, excluding laminated recurves.
Restated: Keep the bow limbs whose string-follow set after heat-tempering versus the unbraced profile is more than 1.5 inches, leaving out laminated recurves.
Points:
e1: string-follow set exceeded 1.5 inches after heat-tempering versus unbraced profile
e2: applies to bow limbs
e3: exclude laminated recurves

### r | f6g55
Original: Reject any Flemish-twist bowstring showing frayed serving loops before dispatch and send a replacement note to the archer with the corrected brace height.
Restated: Take the Flemish-twist bowstrings whose serving loops frayed before dispatch, reject them before dispatch, and message the archer a replacement note with the corrected brace height; I haven't named a channel.
Points:
e1: target is Flemish-twist bowstrings with frayed serving loops
e2: reject before dispatch
e3: send a replacement note to the archer
e4: include the corrected brace height

### r | f6g56
Original: Show all harvested igusa rush bundles whose kiln moisture reading stayed above 13 percent after drying, ordered by farm lot number.
Restated: Keep the harvested igusa rush bundles with a kiln moisture reading after drying over 13 percent, put them in order of farm lot number, and show them to me.
Points:
e1: scope is harvested igusa rush bundles
e2: kiln moisture reading stayed above 13 percent after drying
e3: ordered by farm lot number

### r | f6g57
Original: Count finished tatami mats by brocade border pattern where warp hemp tension alarms tripped during loom weaving in the last 30 days.
Restated: Take the finished tatami mats where the warp hemp tension alarm tripped during loom weaving in the last 30 days, and count them by brocade border pattern.
Points:
e1: count finished tatami mats by brocade border pattern
e2: where warp hemp tension alarms tripped during weaving
e3: in the last 30 days

### r | f6g58
Original: Join room layout measurements with compressed straw-core stock to catch any tea-room order requiring non-standard mat width not cut yet.
Restated: Match the room layout measurements to the compressed straw-core stock by order, and keep those for a tea room with a non-standard mat width where the mat hasn't been cut.
Points:
e1: join room layout measurements with compressed straw-core stock
e2: tea-room orders requiring non-standard mat width
e3: not cut yet

### r | f6g59
Original: Compare stalk breakage rates between first-cut and late-cut rush harvests across lowland paddies, leaving out lots damaged by typhoon lodging.
Restated: Leaving out the rush harvest lots in lowland paddies damaged by typhoon lodging, what is the average stalk breakage rate for first-cut minus that for late-cut?
Points:
e1: stalk breakage rate
e2: compare first-cut against late-cut rush harvests
e3: across lowland paddies
e4: leave out lots damaged by typhoon lodging

### r | f6g60
Original: Hold delivery of any temple-hall mat set until the master weaver checks corner miter seams under raking light and signs the room-grid card.
Restated: Until the corner miter seams have been checked under raking light and the room-grid card is signed by the master weaver, hold delivery of temple-hall mat sets, noting the room-grid card.
Points:
e1: applies to temple-hall tatami mat sets
e2: hold delivery
e3: until the master weaver inspects corner miter seams under raking light
e4: and signs the room-grid card



WRITE YOUR ANSWERS to the file named in your task: for every block, the same ### header line copied exactly, then one line per point: e1: kept or e1: lost, etc.
