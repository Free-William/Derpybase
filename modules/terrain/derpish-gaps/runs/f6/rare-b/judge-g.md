For each block: a reader saw only a rewritten version of the original request and restated it. For each point of the original, answer kept if the restatement carries that point (same meaning, any wording) or lost if it doesn't.

### r | f6g01
Original: List every coastal channel buoy whose solar battery bank dropped below 11.8 volts during the last 14 days, sorted from lowest voltage up.
Restated: Show me the coastal channel buoys with a battery bank voltage under 11.8 volts, in order of voltage, lowest first.
Points:
e1: scope is coastal channel buoys
e2: solar battery bank dropped below 11.8 volts
e3: window is the last 14 days
e4: sorted from lowest voltage up

### r | f6g02
Original: Count active lightstations by headland district where the foghorn compressor missed its monthly pressure check, and flag any district with two or more overdue.
Restated: Take the active lightstations whose foghorn compressor missed the monthly pressure check, group them by headland district, and show me on screen the districts with at least 2.
Points:
e1: count active lightstations grouped by headland district
e2: foghorn compressor missed its monthly pressure check
e3: flag districts with two or more overdue stations

### r | f6g03
Original: Match each offshore spar buoy against the chain inspection ledger and show those whose upper mooring shackle lost more than 12 percent of original thickness.
Restated: Match the offshore spar buoys to the chain inspection ledger by buoy, and show me on screen the ones with upper mooring shackle thickness loss of more than 12 percent.
Points:
e1: match offshore spar buoys to the chain inspection ledger
e2: upper mooring shackle lost more than 12 percent of original thickness
e3: return the qualifying offshore spar buoys

### r | f6g04
Original: Compare average lantern flash-rhythm drift before and after winter ice-buoy swaps across outer harbor approaches, excluding buoys struck by vessel traffic.
Restated: Take the buoys that weren't struck by vessel traffic, and give me the average flash rhythm drift after the winter swap minus the average before the winter swap.
Points:
e1: compute average lantern flash-rhythm drift
e2: compare before and after winter ice-buoy swaps
e3: scope is outer harbor approaches
e4: exclude buoys struck by vessel traffic

### r | f6g05
Original: Put any unlit reef beacon on urgent dispatch for the tender crew unless the district engineer already logged a storm deferral with a weather reason.
Restated: Keep the reef beacons that aren't lit and have no storm deferral with a weather reason logged by the district engineer, and hand them to the tender crew.
Points:
e1: target is unlit reef beacons
e2: place on urgent dispatch for the tender crew
e3: skip if a storm deferral is already logged
e4: deferral must be logged by the district engineer with a weather reason

### r | f6g06
Original: Find all broadband seismograph vaults whose GPS clock drift exceeded 5 milliseconds on at least three days this month.
Restated: Keep the vaults with a broadband seismograph, and of those keep the ones with at least 3 days of GPS clock drift above 5 milliseconds this month.
Points:
e1: scope is broadband seismograph vaults
e2: GPS clock drift exceeded 5 milliseconds
e3: occurred on at least three days in the current month

### r | f6g07
Original: Show the top six borehole geophone stations by telemetry packet loss rate over the past 72 hours, along with their last battery swap date.
Restated: Put the stations in order of packet loss rate over the past 72 hours, and show me their last battery swap date on screen.
Points:
e1: scope is borehole geophone stations
e2: top six stations ranked by telemetry packet loss rate
e3: measured over the past 72 hours
e4: include each station's last battery swap date

### r | f6g08
Original: For each mountain seismic subnet, calculate the median background noise floor at night and note any station that went silent for over 6 hours.
Restated: Show me on screen the stations that have been silent for more than 6 hours.
Points:
e1: grouped by mountain seismic subnet
e2: median nighttime background noise floor
e3: note stations silent for more than 6 hours

### r | f6g09
Original: Flag vault sensors whose tilt angle shifted by more than 0.4 degrees since the spring thaw inspection and assign a re-leveling ticket to the regional crew.
Restated: Keep the vaults whose tilt has shifted more than 0.4 degrees since the spring thaw inspection, flag these, and hand a re-leveling ticket to the regional crew.
Points:
e1: tilt angle shifted more than 0.4 degrees since spring thaw inspection
e2: applies to vault sensors
e3: assign a re-leveling ticket to the regional crew

### r | f6g10
Original: Hold automatic tremor alerts from any newly installed station until the duty seismologist approves its calibration trace, noting the station serial number.
Restated: Take the newly installed stations whose calibration trace hasn't been approved by the duty seismologist, and hold automatic tremor alerts until the duty seismologist approves its calibration trace; give me their serial numbers.
Points:
e1: applies to newly installed stations
e2: hold automatic tremor alerts
e3: until the duty seismologist approves the calibration trace
e4: record the station serial number

### r | f6g11
Original: List every custom glass sign order whose vacuum manifold failed to reach 4 torr during bombarding in the past two weeks.
Restated: Keep the custom glass sign orders, and of those keep the ones where the vacuum manifold pressure during bombarding wasn't under 4 torr.
Points:
e1: scope is custom glass sign orders
e2: vacuum manifold failed to reach 4 torr during bombarding
e3: within the past two weeks

### r | f6g12
Original: Sum total mercury dose milligrams and argon fill counts by phosphor coating color across all cold-weather outdoor tube runs this quarter.
Restated: Take the cold-weather outdoor tube runs, group them by phosphor coating color, and add up the mercury dose in milligrams and the argon fill count for each group.
Points:
e1: sum mercury dose milligrams and count argon fills
e2: grouped by phosphor coating color
e3: filtered to cold-weather outdoor tube runs
e4: window is the current quarter

### r | f6g13
Original: Find electrode batches where more than 8 percent of sealed glass units developed dark spots during the 24-hour burn-in rack test.
Restated: Keep the batches with a dark spot rate of more than 8 percent in the 24-hour burn-in rack test.
Points:
e1: evaluated per electrode batch
e2: more than 8 percent of sealed glass units developed dark spots
e3: during the 24-hour burn-in rack test

### r | f6g14
Original: Compare average transformer draw in milliamps between ruby-red neon tubes and powder-coated green argon tubes of the same diameter.
Restated: Give me the average transformer draw in milliamps for the ruby-red neon tubes, and the same for the powder-coated green argon tubes.
Points:
e1: average transformer draw in milliamps
e2: compare ruby-red neon tubes against powder-coated green argon tubes
e3: matched at the same tube diameter

### r | f6g15
Original: Quarantine any cracked vintage theater letter from re-pumping if the glassmaker marks its lead glass as too brittle for ribbon-burner annealing.
Restated: Keep the letters that are cracked and are lead glass marked too brittle for ribbon-burner annealing, and quarantine these from re-pumping.
Points:
e1: target is cracked vintage theater letters
e2: quarantine from re-pumping
e3: when glass is too brittle for ribbon-burner annealing
e4: marked by the glassmaker on lead glass

### r | f6g16
Original: Show all saturation diving runs where chamber carbon-dioxide scrubber sodalime canisters exceeded 18 hours of use without a logged changeout.
Restated: Show me on screen the runs with scrubber sodalime canister hours over 18 that have no changeout logged.
Points:
e1: scope is saturation diving runs
e2: sodalime scrubber canisters exceeded 18 hours of use
e3: without a logged changeout

### r | f6g17
Original: Compute the average heliox oxygen fraction and minimum umbilical hot-water temperature per bell sortie over the last 30 days.
Restated: Give me the average heliox oxygen fraction across the sorties, along with the umbilical hot-water temperature for the sorties.
Points:
e1: compute average heliox oxygen fraction
e2: compute minimum umbilical hot-water temperature
e3: per diving bell sortie
e4: over the last 30 days

### r | f6g18
Original: Rank commercial decompression schedules by total hold duration and list any run where a medical lock transfer paused the descent clock.
Restated: Show me on screen the schedules in order of total hold duration, and keep the runs where a medical lock transfer paused the descent clock.
Points:
e1: rank decompression schedules by total hold duration
e2: list runs with a medical lock transfer
e3: where the transfer paused the descent clock

### r | f6g19
Original: Join diver pressure logs with pre-dive gas cylinder certificates to catch any heliox quad filled more than 60 days before deployment.
Restated: Put the diver pressure logs together with the pre-dive gas cylinder certificates, and keep the heliox quads where the days between the heliox quad fill date and the deployment date are more than 60.
Points:
e1: join diver pressure logs with pre-dive gas cylinder certificates
e2: heliox quad filled more than 60 days before deployment
e3: catch non-compliant cylinders

### r | f6g20
Original: Block chamber blowdown clearance whenever chamber humidity exceeds 75 percent unless the diving medical officer signs a written waiver with standby oxygen ready.
Restated: If chamber humidity is above 75 percent, block chamber blowdown clearance; otherwise clearance is allowed. Only the diving medical officer can override that, with a written waiver and standby oxygen ready.
Points:
e1: block chamber blowdown clearance
e2: when chamber humidity exceeds 75 percent
e3: unless a written waiver is signed and standby oxygen is ready
e4: waiver signed by the diving medical officer

### r | f6g21
Original: List bespoke rabbit-fur felt hats waiting on cedar steam blocks longer than 48 hours, grouped by crown block shape.
Restated: Take the hats waiting on the cedar steam block for more than 48 hours, group them by crown block shape, and show me on screen.
Points:
e1: scope is bespoke rabbit-fur felt hats on cedar steam blocks
e2: waiting longer than 48 hours
e3: grouped by crown block shape

### r | f6g22
Original: Find all custom millinery orders whose brim curl flange changed after final fitting and count how many required re-stiffening with shellac.
Restated: Count the orders where the brim curl flange was changed after the final fitting and the brim was re-stiffened with shellac.
Points:
e1: brim curl flange changed after final fitting
e2: scope is custom millinery orders
e3: count how many required shellac re-stiffening

### r | f6g23
Original: Match client head-conformateur cards to grosgrain sweatband stock and flag sizes where fewer than four matching bands remain on the shelf.
Restated: Match the cards' head conformateur sizes to the bands' grosgrain sweatband sizes by size, count how many there are of each size, keep the sizes with fewer than 4, and flag these sizes.
Points:
e1: match client head-conformateur cards to grosgrain sweatband stock
e2: fewer than four matching bands remain on the shelf
e3: flag low-stock sizes

### r | f6g24
Original: Compare pouncing rework rates across fur-hood suppliers over the last two seasons, ignoring trial hoods bought for apprentice practice.
Restated: Take the hoods that weren't bought for apprentice practice, group them by supplier, and give the average pouncing rework rate for each supplier.
Points:
e1: pouncing rework rate per fur-hood supplier
e2: compare across the last two seasons
e3: ignore trial hoods bought for apprentice practice

### r | f6g25
Original: Hold shipment of any bridal fascinator missing a stitch-inspector stamp and return it to the trimming bench with the wedding date highlighted.
Restated: Keep the fascinators with no stitch-inspector stamp, hold shipment of these, and hand them to the trimming bench.
Points:
e1: target is bridal fascinators
e2: missing a stitch-inspector stamp
e3: hold shipment and return to the trimming bench
e4: highlight the wedding date on the return

### r | f6g26
Original: Show every black-pine specimen overdue for root pruning by more than six months, ordered by tree age from oldest to youngest.
Restated: Show me on screen the black pine specimens that are more than 6 months overdue for root pruning, in order of tree age.
Points:
e1: scope is black-pine bonsai specimens
e2: overdue for root pruning by more than six months
e3: ordered by tree age from oldest to youngest

### r | f6g27
Original: Count potted maples by overwintering cold-frame bench where substrate drainage tests took longer than 45 seconds using coarse akadama mix.
Restated: Keep the maples with a substrate drainage test over 45 seconds and a coarse akadama mix, and count them by overwintering cold-frame bench.
Points:
e1: count potted maples by overwintering cold-frame bench
e2: substrate drainage took longer than 45 seconds
e3: filtered to coarse akadama mix

### r | f6g28
Original: Flag any juniper with copper training wire left on for more than 120 days where no bark-bite check was logged this spring.
Restated: Show me on screen the junipers with copper training wire on for more than 120 days and no bark-bite check logged this spring.
Points:
e1: scope is junipers with copper training wire
e2: wire left on for more than 120 days
e3: no bark-bite check logged this spring
e4: flag for immediate inspection

### r | f6g29
Original: Compare nebari root-graft survival percentages between heated greenhouse benches and shaded outdoor racks over the past three years.
Restated: Give me the average root-graft survival percentage for the greenhouse benches minus the average for the shaded outdoor racks.
Points:
e1: nebari root-graft survival percentage
e2: compare heated greenhouse benches against shaded outdoor racks
e3: over the past three years

### r | f6g30
Original: Pause exhibition loan requests for any deciduous specimen repotted within the last nine months unless the head curator approves a short indoor display.
Restated: Take the deciduous specimens that were repotted within the last nine months, and pause exhibition loan requests until the head curator approves a short indoor display.
Points:
e1: applies to deciduous specimens repotted within the last nine months
e2: pause exhibition loan requests
e3: unless approved for a short indoor display
e4: approval must come from the head curator

### r | f6g31
Original: List every carved wooden carousel horse whose brass jumper-pole crank showed play above 2 millimeters during the spring safety check.
Restated: Show me on screen the horses with brass jumper-pole crank play of more than 2 millimeters.
Points:
e1: scope is carved wooden carousel horses
e2: brass jumper-pole crank play above 2 millimeters
e3: during the spring safety check

### r | f6g32
Original: Total restoration labor hours and gold-leaf sheet count by figure row across inner standers and outer jumpers since January.
Restated: Group the restoration entries by figure row and add up the labor hours and the gold-leaf sheet counts for each row.
Points:
e1: sum restoration labor hours
e2: sum gold-leaf sheet count
e3: grouped by figure row across inner standers and outer jumpers
e4: since January

### r | f6g33
Original: Match platform decking sections to sweep-arm bearing logs to identify any deck bay that needed leveling shims twice in the same season.
Restated: Match the deck sections to the bearing logs by deck bay, and keep the ones with at least 2 leveling shims this season.
Points:
e1: match platform decking sections to sweep-arm bearing logs
e2: needed leveling shims at least twice
e3: within the same operating season

### r | f6g34
Original: Find painted chariot panels where gesso cracking worsened compared to last autumn's condition photos, excluding panels already stripped for repainting.
Restated: Keep the panels where the gesso cracking now is more than it was last autumn and which haven't been stripped for repainting.
Points:
e1: scope is painted chariot panels
e2: gesso cracking worsened since last autumn's condition photos
e3: exclude panels already stripped for repainting

### r | f6g35
Original: Lock out the center-pole clutch drive if grease-cup temperature rises above 65 Celsius and alert the park mechanic with the affected bearing number.
Restated: If a clutch's grease-cup temperature is above 65 Celsius, lock out the center-pole clutch drive; otherwise no lock out. Alert the park mechanic with the affected bearing number.
Points:
e1: grease-cup temperature rises above 65 Celsius
e2: lock out the center-pole clutch drive
e3: alert the park mechanic
e4: include the affected bearing number

### r | f6g36
Original: List all coastal Doppler radar sites where klystron tube runtime crossed 18,000 hours without a scheduled replacement order.
Restated: Show me on screen the radar sites with klystron tube runtime over 18000 hours and no scheduled replacement order.
Points:
e1: scope is coastal Doppler radar sites
e2: klystron tube runtime crossed 18,000 hours
e3: without a scheduled replacement order

### r | f6g37
Original: Rank regional weather radar domes by average pedestal azimuth motor current during gale-force winds over the past six months.
Restated: Put the domes in order of their average pedestal azimuth motor current during gale-force winds.
Points:
e1: rank regional weather radar domes by average pedestal azimuth motor current
e2: filtered to gale-force wind periods
e3: over the past six months

### r | f6g38
Original: Check waveguide desiccant dryer logs against humidity alarms to find towers whose pressurization line leaked more than 3 psi overnight.
Restated: Check the waveguide desiccant dryer logs against the humidity alarms, and keep the towers whose pressurization line leaked more than 3 psi overnight.
Points:
e1: cross-check waveguide desiccant dryer logs with humidity alarms
e2: pressurization line leaked more than 3 psi
e3: overnight window

### r | f6g39
Original: Compare clutter-map baseline attenuation before and after applying fresh hydrophobic paint to fiberglass radome panels across highland stations.
Restated: Give me the average baseline attenuation after the hydrophobic paint minus the average before it, across the stations.
Points:
e1: compare clutter-map baseline attenuation before and after applying fresh hydrophobic paint
e2: applies to fiberglass radome panels
e3: scoped to highland stations

### r | f6g40
Original: Defer non-urgent radome caulking whenever severe thunderstorm watch is active in that radar's sector, noting the forecast office watch ID.
Restated: If a severe thunderstorm watch is active in that radar's sector, defer non-urgent radome caulking; otherwise caulking proceeds.
Points:
e1: defer non-urgent radome caulking
e2: while a severe thunderstorm watch is active in that radar sector
e3: record the forecast office watch ID

### r | f6g41
Original: Show all inoculated holm-oak blocks whose topsoil pH dipped below 7.6 in autumn lab assays, sorted from lowest pH upward.
Restated: Show me on screen the inoculated holm-oak blocks with an autumn lab assay topsoil pH under 7.6, in order of pH, lowest first.
Points:
e1: scope is inoculated holm-oak orchard blocks
e2: topsoil pH dipped below 7.6 in autumn lab assays
e3: sorted from lowest pH upward

### r | f6g42
Original: Sum harvested winter truffle grams and calculate extra-grade yield percentage by irrigation dripper zone across December dog-search transects.
Restated: Give me the total winter truffle grams from the finds, the extra grade grams as a percentage of that total, and the winter truffle grams added up for each irrigation dripper zone of the transects.
Points:
e1: sum harvested winter truffle grams
e2: calculate extra-grade yield percentage
e3: grouped by irrigation dripper zone
e4: across December dog-search transects

### r | f6g43
Original: Match sapling mycorrhiza certification lots to orchard row maps and find blocks older than six years with zero fruiting finds so far.
Restated: Match the lots to the orchard row maps by row, and keep the blocks older than 6 years that have had 0 fruiting finds so far.
Points:
e1: match sapling mycorrhiza certification lots to orchard row maps
e2: blocks older than six years
e3: zero fruiting finds recorded so far

### r | f6g44
Original: Compare average basket weight per search hour between morning frost runs and afternoon runs, excluding rookie dogs in their first season.
Restated: Take the dogs that aren't in their first season, and give the average basket weight per search hour on the morning frost runs minus the average on the afternoon runs.
Points:
e1: average basket weight per search hour
e2: compare morning frost runs against afternoon runs
e3: exclude rookie dogs in their first season

### r | f6g45
Original: Hold limestone spreading on any hillside block until the agronomist verifies soil moisture is dry enough to prevent compaction, logging the crew name.
Restated: Hold limestone spreading on any hillside block until the agronomist verifies the soil moisture is dry enough to prevent compaction.
Points:
e1: applies to hillside orchard blocks
e2: hold limestone spreading
e3: until the agronomist verifies soil moisture is dry enough to avoid compaction
e4: log the spreading crew name

### r | f6g46
Original: List all harbor tugs scheduled for graving dock whose zinc hull anodes have less than 25 percent remaining mass at last dive survey.
Restated: Show me on screen the tugs scheduled for the graving dock whose zinc hull anode mass remaining at the last dive survey is under 25 percent.
Points:
e1: scope is harbor tugs scheduled for graving dock
e2: zinc hull anodes have less than 25 percent remaining mass
e3: from the last dive survey

### r | f6g47
Original: Count towing winches by fleet class whose brake lining thickness fell below spec and show the three tugs with the heaviest escort hours this year.
Restated: Take the winches with brake lining below spec, count them by fleet class, and give me the largest escort hours this year among the tugs.
Points:
e1: count towing winches by fleet class
e2: brake lining thickness fell below spec
e3: top three tugs by escort hours this year

### r | f6g48
Original: Join vessel docking plans with timber keel-block inventories to flag any haul-out needing extra bilge cribbing wedges not currently in the yard.
Restated: Put the vessel docking plans together with the timber keel-block inventories, and keep the haul-outs that need extra bilge cribbing wedges and have no wedges in the yard.
Points:
e1: join vessel docking plans with timber keel-block inventories
e2: extra bilge cribbing wedges not currently in the yard
e3: flag the haul-out

### r | f6g49
Original: Compare hawser chafing-sleeve replacement frequency before and after switching to synthetic towlines across escort tugs, separating bow and stern winches.
Restated: Give me the average number of hawser chafing-sleeve replacements per towline after synthetic minus the average before synthetic.
Points:
e1: compare hawser chafing-sleeve replacement frequency before and after synthetic towlines
e2: scope is escort tugs
e3: separated by bow and stern winches

### r | f6g50
Original: Stop drydock flooding immediately if any azimuth thruster shaft seal leaks during pressure testing, and page the port engineer with the bay number.
Restated: If the azimuth thruster shaft seal leaks during pressure testing, stop drydock flooding immediately; otherwise flooding continues. Page the port engineer with the bay number.
Points:
e1: stop drydock flooding immediately
e2: if any azimuth thruster shaft seal leaks during pressure testing
e3: page the port engineer
e4: include the drydock bay number

### r | f6g51
Original: List seasoned yew bow staves stored in the drying loft for at least 36 months whose moisture reading is between 9 and 11 percent.
Restated: Keep the staves in the drying loft that have been stored at least 36 months, and of those keep the ones with a moisture reading within 1 percent of 10 percent.
Points:
e1: scope is seasoned yew bow staves in the drying loft
e2: stored for at least 36 months
e3: moisture reading between 9 and 11 percent

### r | f6g52
Original: Calculate the average draw-weight loss in pounds after 500 tiller pulls grouped by stave wood species across custom longbows finished this year.
Restated: Keep the longbows whose tiller pulls are 500, group them by stave wood species, and give the average draw-weight loss after 500 pulls, in pounds, for each.
Points:
e1: average draw-weight loss in pounds after 500 tiller pulls
e2: grouped by stave wood species
e3: filtered to custom longbows finished this year

### r | f6g53
Original: Match cedar arrow shaft spine readings against customer bow orders and flag any dozen lacking at least twelve shafts within a 2-pound spine band.
Restated: Match the cedar arrow shafts to the customer bow orders by spine, count the shafts in the 2-pound spine band, and keep the customer bow orders where that count is under 12.
Points:
e1: match cedar arrow shaft spine readings to customer bow orders
e2: fewer than twelve shafts within a 2-pound spine band
e3: flag the incomplete dozen

### r | f6g54
Original: Find bow limbs that kept more than 1.5 inches of string-follow set after heat-tempering compared to their unbraced profile, excluding laminated recurves.
Restated: Keep the limbs that aren't laminated recurves and whose string-follow set after heat-tempering minus the unbraced profile is more than 1.5 inches.
Points:
e1: string-follow set exceeded 1.5 inches after heat-tempering versus unbraced profile
e2: applies to bow limbs
e3: exclude laminated recurves

### r | f6g55
Original: Reject any Flemish-twist bowstring showing frayed serving loops before dispatch and send a replacement note to the archer with the corrected brace height.
Restated: Keep the Flemish twist bowstrings that have frayed serving loops, reject these before dispatch, and send the archer a replacement note with the corrected brace height.
Points:
e1: target is Flemish-twist bowstrings with frayed serving loops
e2: reject before dispatch
e3: send a replacement note to the archer
e4: include the corrected brace height

### r | f6g56
Original: Show all harvested igusa rush bundles whose kiln moisture reading stayed above 13 percent after drying, ordered by farm lot number.
Restated: Show me on screen the bundles with kiln moisture after drying above 13 percent, in order of farm lot number.
Points:
e1: scope is harvested igusa rush bundles
e2: kiln moisture reading stayed above 13 percent after drying
e3: ordered by farm lot number

### r | f6g57
Original: Count finished tatami mats by brocade border pattern where warp hemp tension alarms tripped during loom weaving in the last 30 days.
Restated: Take the mats where the warp hemp tension alarm tripped during loom weaving, group them by brocade border pattern, and count each group.
Points:
e1: count finished tatami mats by brocade border pattern
e2: where warp hemp tension alarms tripped during weaving
e3: in the last 30 days

### r | f6g58
Original: Join room layout measurements with compressed straw-core stock to catch any tea-room order requiring non-standard mat width not cut yet.
Restated: Put the room layout measurements together with the compressed straw-core stock, and keep the tea-room orders with a non-standard mat width that haven't been cut.
Points:
e1: join room layout measurements with compressed straw-core stock
e2: tea-room orders requiring non-standard mat width
e3: not cut yet

### r | f6g59
Original: Compare stalk breakage rates between first-cut and late-cut rush harvests across lowland paddies, leaving out lots damaged by typhoon lodging.
Restated: Take the harvests that weren't damaged by typhoon lodging, group them by first-cut or late-cut, and give the average stalk breakage rate for each.
Points:
e1: stalk breakage rate
e2: compare first-cut against late-cut rush harvests
e3: across lowland paddies
e4: leave out lots damaged by typhoon lodging

### r | f6g60
Original: Hold delivery of any temple-hall mat set until the master weaver checks corner miter seams under raking light and signs the room-grid card.
Restated: Hold delivery of any temple-hall mat set until the master weaver checks the corner miter seams under raking light and signs the room-grid card.
Points:
e1: applies to temple-hall tatami mat sets
e2: hold delivery
e3: until the master weaver inspects corner miter seams under raking light
e4: and signs the room-grid card



WRITE YOUR ANSWERS to the file named in your task: for every block, the same ### header line copied exactly, then one line per point: e1: kept or e1: lost, etc.
