For each block: a reader saw only a rewritten version of the original request and restated it. For each point of the original, answer kept if the restatement carries that point (same meaning, any wording) or lost if it doesn't.

### r | f6g01
Original: List every coastal channel buoy whose solar battery bank dropped below 11.8 volts during the last 14 days, sorted from lowest voltage up.
Restated: Show the coastal channel buoys whose lowest battery voltage in the last 14 days was under 11.8 V, lowest voltage first.
Points:
e1: scope is coastal channel buoys
e2: solar battery bank dropped below 11.8 volts
e3: window is the last 14 days
e4: sorted from lowest voltage up

### r | f6g02
Original: Count active lightstations by headland district where the foghorn compressor missed its monthly pressure check, and flag any district with two or more overdue.
Restated: Take the active lightstations whose foghorn compressor missed its monthly pressure check, count them by headland district, and keep the districts with at least 2 overdue.
Points:
e1: count active lightstations grouped by headland district
e2: foghorn compressor missed its monthly pressure check
e3: flag districts with two or more overdue stations

### r | f6g03
Original: Match each offshore spar buoy against the chain inspection ledger and show those whose upper mooring shackle lost more than 12 percent of original thickness.
Restated: Match the offshore spar buoys to the chain inspection ledger by buoy, keep those with upper mooring shackle thickness loss over 12 percent, and show me the matches.
Points:
e1: match offshore spar buoys to the chain inspection ledger
e2: upper mooring shackle lost more than 12 percent of original thickness
e3: return the qualifying offshore spar buoys

### r | f6g04
Original: Compare average lantern flash-rhythm drift before and after winter ice-buoy swaps across outer harbor approaches, excluding buoys struck by vessel traffic.
Restated: Take the outer harbor approach buoys not struck by vessel traffic, and find the average lantern flash-rhythm drift before and after the winter ice-buoy swaps, then subtract the before from the after.
Points:
e1: compute average lantern flash-rhythm drift
e2: compare before and after winter ice-buoy swaps
e3: scope is outer harbor approaches
e4: exclude buoys struck by vessel traffic

### r | f6g05
Original: Put any unlit reef beacon on urgent dispatch for the tender crew unless the district engineer already logged a storm deferral with a weather reason.
Restated: Take the unlit reef beacons that don't have a storm deferral logged by the district engineer with a weather reason, and hand them to the tender crew.
Points:
e1: target is unlit reef beacons
e2: place on urgent dispatch for the tender crew
e3: skip if a storm deferral is already logged
e4: deferral must be logged by the district engineer with a weather reason

### r | f6g06
Original: Find all broadband seismograph vaults whose GPS clock drift exceeded 5 milliseconds on at least three days this month.
Restated: Count the days from the 1st of this month to today, and keep the broadband seismograph vaults with at least 3 of those days with GPS clock drift over 5 milliseconds.
Points:
e1: scope is broadband seismograph vaults
e2: GPS clock drift exceeded 5 milliseconds
e3: occurred on at least three days in the current month

### r | f6g07
Original: Show the top six borehole geophone stations by telemetry packet loss rate over the past 72 hours, along with their last battery swap date.
Restated: Order the borehole geophone stations by telemetry packet loss rate over the past 72 hours, highest first, and give each one's last battery swap date.
Points:
e1: scope is borehole geophone stations
e2: top six stations ranked by telemetry packet loss rate
e3: measured over the past 72 hours
e4: include each station's last battery swap date

### r | f6g08
Original: For each mountain seismic subnet, calculate the median background noise floor at night and note any station that went silent for over 6 hours.
Restated: Keep the stations that have been silent for more than 6 hours.
Points:
e1: grouped by mountain seismic subnet
e2: median nighttime background noise floor
e3: note stations silent for more than 6 hours

### r | f6g09
Original: Flag vault sensors whose tilt angle shifted by more than 0.4 degrees since the spring thaw inspection and assign a re-leveling ticket to the regional crew.
Restated: For each vault sensor, work out the tilt angle now minus what it was at the spring thaw inspection, keep those over 0.4 degrees, and hand the regional crew a re-leveling ticket for each flagged sensor.
Points:
e1: tilt angle shifted more than 0.4 degrees since spring thaw inspection
e2: applies to vault sensors
e3: assign a re-leveling ticket to the regional crew

### r | f6g10
Original: Hold automatic tremor alerts from any newly installed station until the duty seismologist approves its calibration trace, noting the station serial number.
Restated: Hold automatic tremor alerts from a newly installed station, noting its serial number, until the duty seismologist approves its calibration trace.
Points:
e1: applies to newly installed stations
e2: hold automatic tremor alerts
e3: until the duty seismologist approves the calibration trace
e4: record the station serial number

### r | f6g11
Original: List every custom glass sign order whose vacuum manifold failed to reach 4 torr during bombarding in the past two weeks.
Restated: Take the days from two weeks ago to today, and keep the custom glass sign orders where the vacuum manifold failed to reach 4 torr during bombarding in the past two weeks.
Points:
e1: scope is custom glass sign orders
e2: vacuum manifold failed to reach 4 torr during bombarding
e3: within the past two weeks

### r | f6g12
Original: Sum total mercury dose milligrams and argon fill counts by phosphor coating color across all cold-weather outdoor tube runs this quarter.
Restated: Take the cold-weather outdoor tube runs this quarter, group them by phosphor coating color, and for each group give the total mercury dose in mg and the count of argon fill.
Points:
e1: sum mercury dose milligrams and count argon fills
e2: grouped by phosphor coating color
e3: filtered to cold-weather outdoor tube runs
e4: window is the current quarter

### r | f6g13
Original: Find electrode batches where more than 8 percent of sealed glass units developed dark spots during the 24-hour burn-in rack test.
Restated: Keep the electrode batches where dark-spot units in 24-hour burn-in divided by sealed glass units is more than 8 percent.
Points:
e1: evaluated per electrode batch
e2: more than 8 percent of sealed glass units developed dark spots
e3: during the 24-hour burn-in rack test

### r | f6g14
Original: Compare average transformer draw in milliamps between ruby-red neon tubes and powder-coated green argon tubes of the same diameter.
Restated: Match the ruby-red neon tubes to the powder-coated green argon tubes by diameter, and give the average transformer draw in milliamps for each.
Points:
e1: average transformer draw in milliamps
e2: compare ruby-red neon tubes against powder-coated green argon tubes
e3: matched at the same tube diameter

### r | f6g15
Original: Quarantine any cracked vintage theater letter from re-pumping if the glassmaker marks its lead glass as too brittle for ribbon-burner annealing.
Restated: Take the cracked vintage theater letters, keep those the glassmaker marked too brittle for ribbon-burner annealing, and quarantine them from re-pumping.
Points:
e1: target is cracked vintage theater letters
e2: quarantine from re-pumping
e3: when glass is too brittle for ribbon-burner annealing
e4: marked by the glassmaker on lead glass

### r | f6g16
Original: Show all saturation diving runs where chamber carbon-dioxide scrubber sodalime canisters exceeded 18 hours of use without a logged changeout.
Restated: Keep the saturation diving runs with more than 18 hours of sodalime canister use and no logged changeout, and show me the runs.
Points:
e1: scope is saturation diving runs
e2: sodalime scrubber canisters exceeded 18 hours of use
e3: without a logged changeout

### r | f6g17
Original: Compute the average heliox oxygen fraction and minimum umbilical hot-water temperature per bell sortie over the last 30 days.
Restated: Take the days from 30 days ago to today, and for each bell sortie give the average heliox oxygen fraction in percent.
Points:
e1: compute average heliox oxygen fraction
e2: compute minimum umbilical hot-water temperature
e3: per diving bell sortie
e4: over the last 30 days

### r | f6g18
Original: Rank commercial decompression schedules by total hold duration and list any run where a medical lock transfer paused the descent clock.
Restated: Order the commercial decompression schedules by total hold duration, and keep those where a medical lock transfer paused the descent clock.
Points:
e1: rank decompression schedules by total hold duration
e2: list runs with a medical lock transfer
e3: where the transfer paused the descent clock

### r | f6g19
Original: Join diver pressure logs with pre-dive gas cylinder certificates to catch any heliox quad filled more than 60 days before deployment.
Restated: Match the diver pressure logs to the pre-dive gas cylinder certificates by cylinder, and keep those where more than 60 days passed between the heliox quad fill date and the deployment date.
Points:
e1: join diver pressure logs with pre-dive gas cylinder certificates
e2: heliox quad filled more than 60 days before deployment
e3: catch non-compliant cylinders

### r | f6g20
Original: Block chamber blowdown clearance whenever chamber humidity exceeds 75 percent unless the diving medical officer signs a written waiver with standby oxygen ready.
Restated: Allow blowdown clearance if a written waiver is signed by the diving medical officer with standby oxygen ready, and otherwise block it, applying this when chamber humidity is more than 75 percent.
Points:
e1: block chamber blowdown clearance
e2: when chamber humidity exceeds 75 percent
e3: unless a written waiver is signed and standby oxygen is ready
e4: waiver signed by the diving medical officer

### r | f6g21
Original: List bespoke rabbit-fur felt hats waiting on cedar steam blocks longer than 48 hours, grouped by crown block shape.
Restated: Keep the bespoke rabbit-fur felt hats that waited more than 48 hours on the cedar steam block, grouped by crown block shape.
Points:
e1: scope is bespoke rabbit-fur felt hats on cedar steam blocks
e2: waiting longer than 48 hours
e3: grouped by crown block shape

### r | f6g22
Original: Find all custom millinery orders whose brim curl flange changed after final fitting and count how many required re-stiffening with shellac.
Restated: Count the custom millinery orders where the brim curl flange was changed after final fitting and which required re-stiffening with shellac.
Points:
e1: brim curl flange changed after final fitting
e2: scope is custom millinery orders
e3: count how many required shellac re-stiffening

### r | f6g23
Original: Match client head-conformateur cards to grosgrain sweatband stock and flag sizes where fewer than four matching bands remain on the shelf.
Restated: Match the head-conformateur cards to the grosgrain sweatband stock by size, and keep those with fewer than 4 matching bands remaining on the shelf.
Points:
e1: match client head-conformateur cards to grosgrain sweatband stock
e2: fewer than four matching bands remain on the shelf
e3: flag low-stock sizes

### r | f6g24
Original: Compare pouncing rework rates across fur-hood suppliers over the last two seasons, ignoring trial hoods bought for apprentice practice.
Restated: Take the fur hoods that aren't trial hoods bought for apprentice practice, group them by supplier, and for each group divide the count of rework in the last two seasons by the count of hoods.
Points:
e1: pouncing rework rate per fur-hood supplier
e2: compare across the last two seasons
e3: ignore trial hoods bought for apprentice practice

### r | f6g25
Original: Hold shipment of any bridal fascinator missing a stitch-inspector stamp and return it to the trimming bench with the wedding date highlighted.
Restated: Take the bridal fascinators not stamped by the stitch inspector, hold the shipment with the wedding date highlighted, and hand them to the trimming bench.
Points:
e1: target is bridal fascinators
e2: missing a stitch-inspector stamp
e3: hold shipment and return to the trimming bench
e4: highlight the wedding date on the return

### r | f6g26
Original: Show every black-pine specimen overdue for root pruning by more than six months, ordered by tree age from oldest to youngest.
Restated: Keep the black-pine specimens more than 6 months overdue for root pruning, oldest tree first.
Points:
e1: scope is black-pine bonsai specimens
e2: overdue for root pruning by more than six months
e3: ordered by tree age from oldest to youngest

### r | f6g27
Original: Count potted maples by overwintering cold-frame bench where substrate drainage tests took longer than 45 seconds using coarse akadama mix.
Restated: Take the potted maples with a coarse akadama mix substrate, keep those with a drainage test time over 45 seconds, and count them by overwintering cold-frame bench.
Points:
e1: count potted maples by overwintering cold-frame bench
e2: substrate drainage took longer than 45 seconds
e3: filtered to coarse akadama mix

### r | f6g28
Original: Flag any juniper with copper training wire left on for more than 120 days where no bark-bite check was logged this spring.
Restated: Take the junipers with copper training wire left on for more than 120 days and no bark-bite check logged this spring, and flag them.
Points:
e1: scope is junipers with copper training wire
e2: wire left on for more than 120 days
e3: no bark-bite check logged this spring
e4: flag for immediate inspection

### r | f6g29
Original: Compare nebari root-graft survival percentages between heated greenhouse benches and shaded outdoor racks over the past three years.
Restated: Compare root grafts on heated greenhouse benches and on shaded outdoor racks over the past three years: average the survival percentage for each, and subtract the outdoor figure from the greenhouse one.
Points:
e1: nebari root-graft survival percentage
e2: compare heated greenhouse benches against shaded outdoor racks
e3: over the past three years

### r | f6g30
Original: Pause exhibition loan requests for any deciduous specimen repotted within the last nine months unless the head curator approves a short indoor display.
Restated: Keep the deciduous specimens repotted within the last nine months, and run exhibition loan requests if the head curator approves a short indoor display, otherwise pause them.
Points:
e1: applies to deciduous specimens repotted within the last nine months
e2: pause exhibition loan requests
e3: unless approved for a short indoor display
e4: approval must come from the head curator

### r | f6g31
Original: List every carved wooden carousel horse whose brass jumper-pole crank showed play above 2 millimeters during the spring safety check.
Restated: Keep the carved wooden carousel horses with more than 2 mm of brass jumper-pole crank play during the spring safety check.
Points:
e1: scope is carved wooden carousel horses
e2: brass jumper-pole crank play above 2 millimeters
e3: during the spring safety check

### r | f6g32
Original: Total restoration labor hours and gold-leaf sheet count by figure row across inner standers and outer jumpers since January.
Restated: Take the days from 1 January to today, keep the figures that are inner standers or outer jumpers, group them by figure row, and give each group's total restoration labor hours and total gold-leaf sheet count.
Points:
e1: sum restoration labor hours
e2: sum gold-leaf sheet count
e3: grouped by figure row across inner standers and outer jumpers
e4: since January

### r | f6g33
Original: Match platform decking sections to sweep-arm bearing logs to identify any deck bay that needed leveling shims twice in the same season.
Restated: Match the platform decking sections to the sweep-arm bearing logs by deck bay, and keep those with at least 2 leveling shim events in the same season.
Points:
e1: match platform decking sections to sweep-arm bearing logs
e2: needed leveling shims at least twice
e3: within the same operating season

### r | f6g34
Original: Find painted chariot panels where gesso cracking worsened compared to last autumn's condition photos, excluding panels already stripped for repainting.
Restated: Take the painted chariot panels that aren't already stripped for repainting and keep those where the gesso cracking is worse than last autumn's condition photos.
Points:
e1: scope is painted chariot panels
e2: gesso cracking worsened since last autumn's condition photos
e3: exclude panels already stripped for repainting

### r | f6g35
Original: Lock out the center-pole clutch drive if grease-cup temperature rises above 65 Celsius and alert the park mechanic with the affected bearing number.
Restated: When the grease-cup temperature goes over 65 degrees Celsius, lock out the center-pole clutch drive, and message the park mechanic the affected bearing number on the default channel.
Points:
e1: grease-cup temperature rises above 65 Celsius
e2: lock out the center-pole clutch drive
e3: alert the park mechanic
e4: include the affected bearing number

### r | f6g36
Original: List all coastal Doppler radar sites where klystron tube runtime crossed 18,000 hours without a scheduled replacement order.
Restated: Keep the coastal Doppler radar sites with klystron tube runtime over 18000 hours and no scheduled replacement order.
Points:
e1: scope is coastal Doppler radar sites
e2: klystron tube runtime crossed 18,000 hours
e3: without a scheduled replacement order

### r | f6g37
Original: Rank regional weather radar domes by average pedestal azimuth motor current during gale-force winds over the past six months.
Restated: For each regional weather radar dome, give the average pedestal azimuth motor current during gale-force winds in the past 6 months, largest first.
Points:
e1: rank regional weather radar domes by average pedestal azimuth motor current
e2: filtered to gale-force wind periods
e3: over the past six months

### r | f6g38
Original: Check waveguide desiccant dryer logs against humidity alarms to find towers whose pressurization line leaked more than 3 psi overnight.
Restated: Match the waveguide desiccant dryer logs to the humidity alarms by tower, and keep those with an overnight pressurization line leak of more than 3 psi.
Points:
e1: cross-check waveguide desiccant dryer logs with humidity alarms
e2: pressurization line leaked more than 3 psi
e3: overnight window

### r | f6g39
Original: Compare clutter-map baseline attenuation before and after applying fresh hydrophobic paint to fiberglass radome panels across highland stations.
Restated: For each highland station, take the clutter-map baseline attenuation before and after hydrophobic paint, and subtract the before from the after.
Points:
e1: compare clutter-map baseline attenuation before and after applying fresh hydrophobic paint
e2: applies to fiberglass radome panels
e3: scoped to highland stations

### r | f6g40
Original: Defer non-urgent radome caulking whenever severe thunderstorm watch is active in that radar's sector, noting the forecast office watch ID.
Restated: Hold non-urgent radome caulking while a severe thunderstorm watch is active in that radar's sector, noting the forecast office watch ID.
Points:
e1: defer non-urgent radome caulking
e2: while a severe thunderstorm watch is active in that radar sector
e3: record the forecast office watch ID

### r | f6g41
Original: Show all inoculated holm-oak blocks whose topsoil pH dipped below 7.6 in autumn lab assays, sorted from lowest pH upward.
Restated: Keep the inoculated holm-oak blocks with autumn lab assay topsoil pH under 7.6, lowest pH first.
Points:
e1: scope is inoculated holm-oak orchard blocks
e2: topsoil pH dipped below 7.6 in autumn lab assays
e3: sorted from lowest pH upward

### r | f6g42
Original: Sum harvested winter truffle grams and calculate extra-grade yield percentage by irrigation dripper zone across December dog-search transects.
Restated: Take the dog-search transects in December, group them by irrigation dripper zone, and for each group give the total harvested winter truffle grams and the extra-grade grams as a percentage of that total.
Points:
e1: sum harvested winter truffle grams
e2: calculate extra-grade yield percentage
e3: grouped by irrigation dripper zone
e4: across December dog-search transects

### r | f6g43
Original: Match sapling mycorrhiza certification lots to orchard row maps and find blocks older than six years with zero fruiting finds so far.
Restated: Match the sapling mycorrhiza certification lots to the orchard row maps by row, keep those with block age over 6 years, and of those keep the ones with zero fruiting finds so far.
Points:
e1: match sapling mycorrhiza certification lots to orchard row maps
e2: blocks older than six years
e3: zero fruiting finds recorded so far

### r | f6g44
Original: Compare average basket weight per search hour between morning frost runs and afternoon runs, excluding rookie dogs in their first season.
Restated: Leave out the rookie dogs in their first season's runs, and compare the morning frost runs with the afternoon runs: average the basket weight per search hour for each, and subtract the afternoon figure from the morning one.
Points:
e1: average basket weight per search hour
e2: compare morning frost runs against afternoon runs
e3: exclude rookie dogs in their first season

### r | f6g45
Original: Hold limestone spreading on any hillside block until the agronomist verifies soil moisture is dry enough to prevent compaction, logging the crew name.
Restated: Hold limestone spreading on the hillside block, noting the crew name, unless the agronomist verifies soil moisture is dry enough to prevent compaction.
Points:
e1: applies to hillside orchard blocks
e2: hold limestone spreading
e3: until the agronomist verifies soil moisture is dry enough to avoid compaction
e4: log the spreading crew name

### r | f6g46
Original: List all harbor tugs scheduled for graving dock whose zinc hull anodes have less than 25 percent remaining mass at last dive survey.
Restated: Take the harbor tugs scheduled for graving dock and keep those with zinc hull anode remaining mass under 25 percent at the last dive survey.
Points:
e1: scope is harbor tugs scheduled for graving dock
e2: zinc hull anodes have less than 25 percent remaining mass
e3: from the last dive survey

### r | f6g47
Original: Count towing winches by fleet class whose brake lining thickness fell below spec and show the three tugs with the heaviest escort hours this year.
Restated: Keep the towing winches with brake lining thickness below spec and count them by fleet class, and list the harbor tugs by escort hours this year, heaviest first.
Points:
e1: count towing winches by fleet class
e2: brake lining thickness fell below spec
e3: top three tugs by escort hours this year

### r | f6g48
Original: Join vessel docking plans with timber keel-block inventories to flag any haul-out needing extra bilge cribbing wedges not currently in the yard.
Restated: Match the vessel docking plans to the timber keel-block inventories by haul-out, keep those needing extra bilge cribbing wedges and not in the yard, and flag them.
Points:
e1: join vessel docking plans with timber keel-block inventories
e2: extra bilge cribbing wedges not currently in the yard
e3: flag the haul-out

### r | f6g49
Original: Compare hawser chafing-sleeve replacement frequency before and after switching to synthetic towlines across escort tugs, separating bow and stern winches.
Restated: Group the escort tug winches by bow or stern, and for each give the chafing-sleeve replacement frequency before and after switching to synthetic towlines.
Points:
e1: compare hawser chafing-sleeve replacement frequency before and after synthetic towlines
e2: scope is escort tugs
e3: separated by bow and stern winches

### r | f6g50
Original: Stop drydock flooding immediately if any azimuth thruster shaft seal leaks during pressure testing, and page the port engineer with the bay number.
Restated: When an azimuth thruster shaft seal leaks during pressure testing, stop the drydock flooding immediately and page the port engineer with the bay number.
Points:
e1: stop drydock flooding immediately
e2: if any azimuth thruster shaft seal leaks during pressure testing
e3: page the port engineer
e4: include the drydock bay number

### r | f6g51
Original: List seasoned yew bow staves stored in the drying loft for at least 36 months whose moisture reading is between 9 and 11 percent.
Restated: Keep the seasoned yew bow staves stored at least 36 months in the drying loft with a moisture reading within 1 percent of 10 percent.
Points:
e1: scope is seasoned yew bow staves in the drying loft
e2: stored for at least 36 months
e3: moisture reading between 9 and 11 percent

### r | f6g52
Original: Calculate the average draw-weight loss in pounds after 500 tiller pulls grouped by stave wood species across custom longbows finished this year.
Restated: Take the custom longbows finished this year, group them by stave wood species, and for each group give the average draw-weight loss in pounds after 500 tiller pulls.
Points:
e1: average draw-weight loss in pounds after 500 tiller pulls
e2: grouped by stave wood species
e3: filtered to custom longbows finished this year

### r | f6g53
Original: Match cedar arrow shaft spine readings against customer bow orders and flag any dozen lacking at least twelve shafts within a 2-pound spine band.
Restated: Match the cedar arrow shaft spine readings to the customer bow orders by spine band, keep those with fewer than 12 shafts within a 2-pound spine band, and flag them.
Points:
e1: match cedar arrow shaft spine readings to customer bow orders
e2: fewer than twelve shafts within a 2-pound spine band
e3: flag the incomplete dozen

### r | f6g54
Original: Find bow limbs that kept more than 1.5 inches of string-follow set after heat-tempering compared to their unbraced profile, excluding laminated recurves.
Restated: Take the bow limbs that aren't laminated recurves and keep those with string-follow set after heat-tempering over 1.5 inches relative to the unbraced profile.
Points:
e1: string-follow set exceeded 1.5 inches after heat-tempering versus unbraced profile
e2: applies to bow limbs
e3: exclude laminated recurves

### r | f6g55
Original: Reject any Flemish-twist bowstring showing frayed serving loops before dispatch and send a replacement note to the archer with the corrected brace height.
Restated: Take the Flemish-twist bowstrings with frayed serving loops, reject them before dispatch, and message the archer a replacement note with the corrected brace height on the default channel.
Points:
e1: target is Flemish-twist bowstrings with frayed serving loops
e2: reject before dispatch
e3: send a replacement note to the archer
e4: include the corrected brace height

### r | f6g56
Original: Show all harvested igusa rush bundles whose kiln moisture reading stayed above 13 percent after drying, ordered by farm lot number.
Restated: Keep the harvested igusa rush bundles with a kiln moisture reading after drying over 13 percent, ordered by farm lot number.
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
Restated: Match the room layout measurements to the compressed straw-core stock by order, keep the tea-room orders needing a non-standard mat width, and of those keep the ones not already cut.
Points:
e1: join room layout measurements with compressed straw-core stock
e2: tea-room orders requiring non-standard mat width
e3: not cut yet

### r | f6g59
Original: Compare stalk breakage rates between first-cut and late-cut rush harvests across lowland paddies, leaving out lots damaged by typhoon lodging.
Restated: Take the rush lots not damaged by typhoon lodging and compare the first-cut with the late-cut ones: average the stalk breakage rate for each, and subtract the late-cut figure from the first-cut one.
Points:
e1: stalk breakage rate
e2: compare first-cut against late-cut rush harvests
e3: across lowland paddies
e4: leave out lots damaged by typhoon lodging

### r | f6g60
Original: Hold delivery of any temple-hall mat set until the master weaver checks corner miter seams under raking light and signs the room-grid card.
Restated: Hold delivery of the temple-hall mat set, noting the room-grid card, unless the master weaver checks the corner miter seams under raking light and signs the room-grid card.
Points:
e1: applies to temple-hall tatami mat sets
e2: hold delivery
e3: until the master weaver inspects corner miter seams under raking light
e4: and signs the room-grid card



WRITE YOUR ANSWERS to the file named in your task: for every block, the same ### header line copied exactly, then one line per point: e1: kept or e1: lost, etc.
