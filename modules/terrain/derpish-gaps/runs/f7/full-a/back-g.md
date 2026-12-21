For each block below, someone wrote a request as steps. Using ONLY what the steps say, write the request back as one or two plain English sentences, the way the person probably said it. Don't add anything the steps don't say.

### r | f7ld01
#1 = keep("Q3 call-out logs"; both(is("type"; "utility line"); less than(field("confirmed burial depth"; "Q3 call-out logs"); "18 inches")))
#2 = group(#1; "street segment")
#3 = because(do("flag the blocks in #2 needing priority trench permits"); "the team can apply for priority trench permits")

### r | f7ld02
#1 = days from("May 1"; "June 30")
#2 = match all by("daily safety checklists in #1"; "GPS coordinate logs"; "water main crossing")
#3 = keep(#2; is("clearance mark"; "missing"))
#4 = either(is empty(#3); by(hand to("supervisor"; #3); "the Tuesday groundbreaking"); "no action")

### r | f7ld03
#1 = in order of("street segments"; count("active utility conflicts in the latest report"))
#2 = either(both(is(distance between("conflicts of block A"; "conflicts of block B"); 0); at least("conflicts of block A"; 3)); oldest of("unresolved gas line permits of the tied blocks"; "permit date"); #1)
#3 = because(hand to("field coordination lead"; #2); "they can update the excavation maps")

### r | f7ld04
#1 = not in("site safety checklists from April"; "residential driveways")
#2 = keep(#1; is within(field("calibration timestamp"; #1); "now"; "48 hours"))
#3 = divided by(count("confirmed electric conduit crossings in #2"); count("unmarked underground spots in #2"))
#4 = compare("April ratio"; "March ratio")

### r | f7ld05
#1 = keep("conflict reports from the downtown corridor"; days after within(field("report date"; "conflict reports"); "60 days ago"; "60 days"))
#2 = put together(#1; "latest municipal permit database")
#3 = keep(#2; both(is("utility type"; "gas line"); is within("route"; "proposed trench path"; "0 metres")))
#4 = first n of(in order of(#3; "depth variance"); 3)
#5 = until("the utility owner signs off"; do("hard stop on all digging in the zones of #4"))

### r | f7ld06
#1 = keep("lighting setups for the Dolce & Gabbana shoot next Tuesday"; is("fixture"; "Arri SkyPanel"))
#2 = because(#1; "reduce CRI variance")
#3 = hand to("the requester"; #2)

### r | f7ld07
#1 = keep("models booked for the H&M campaign in Milan this week"; not(is("conflict flagged"; "yes")))
#2 = keep(#1; is("personal calendar availability"; "conflicting"))
#3 = do("check whether any of #2 has conflicting personal calendar availability")

### r | f7ld08
#1 = keep("prop rentals"; is(month of("rental date"); month of("last month")))
#2 = first n of(in order of(#1; "total cost, largest first"); 5)

### r | f7ld09
#1 = match all by("equipment rental log"; "prop inventory sheet"; "item ID")
#2 = keep(#1; both(is("type"; "lens"); both(is("status"; "rented out"); not(is("booking record"; "active")))))

### r | f7ld10
#1 = is("primary strobe light for the Balenciaga shoot on October 12"; "unavailable")
#2 = when(#1; do("check backup inventory for strobe lights"))
#3 = when(both(#1; is empty(keep("backup inventory"; is("stock"; "in stock")))); hand to("procurement team"; "priority flag")

### r | f7ld11
#1 = keep("inspection logs of rooftop RTU units on the Magnificent Mile property"; is within(field("log date"; "inspection logs"); "now"; "14 days"))
#2 = keep(#1; more than(distance between(field("discharge air temperature"; #1); field("setpoint"; #1)); "3 degrees"))
#3 = do("flag each of #2")

### r | f7ld12
#1 = keep("filters at the Navy Pier site"; more than(field("months since last replacement"; "filters at the Navy Pier site"); "9 months"))
#2 = match all by(#1; "current inventory"; "serial number")
#3 = do("check whether we have stock of each of #2")

### r | f7ld13
#1 = match by("October refrigerant charge levels this year"; "October refrigerant charge levels last year"; "chiller ID")
#2 = keep(#1; more than(distance between(field("charge this year"; #1); field("charge last year"; #1)); "0.25 pounds per unit annually"))

### r | f7ld14
#1 = keep("work orders for compressor replacements last quarter"; is("final diagnostic root cause"; "oil degradation"))
#2 = first n of(in order of(#1; "labor hours, highest first"); 5)

### r | f7ld15
#1 = keep("VAV box sensor reports from yesterday"; is("status"; "no data for 24 hours"))
#2 = because(hand to("night shift supervisor"; do("generate an immediate alert ticket for #1")); "these are critical cooling zones")

### r | f7ld16
#1 = keep("fermentation logs"; both(is("variety"; "Cabernet Sauvignon"); both(is("harvest date"; "October 12"); more than(distance between(field("temperature"; "fermentation logs"); field("target temperature"; "fermentation logs")); "2 degrees"))))

### r | f7ld17
#1 = compare("Block A total sugar Brix at crush, 2023 vintage"; "Block B total sugar Brix at crush, 2023 vintage")
#2 = tell("the requester"; larger of("Block A initial ripeness"; "Block B initial ripeness"))

### r | f7ld18
#1 = keep("barrels"; both(is("status"; "aging"); not(is("racking event logged since January 1"; "yes"))))

### r | f7ld19
#1 = match all by("bottling batch numbers from last week's log"; "current barrel inventory"; "barrel number")
#2 = keep(#1; is("barrel status"; "reserved"))

### r | f7ld20
#1 = average of(keep("Pinot Noir batches this year"; is("variety"; "Pinot Noir")))
#2 = keep("Pinot Noir batches this year"; more than(field("fermentation duration"; "Pinot Noir batches this year"); "14 days"))
#3 = either(not(is empty(#2)); because(hand to("winemaker"; #2); "extended maceration risk"); "no escalation")

### r | f7ld21
#1 = keep("pour logs for Friday, October 12"; more than(field("slump test"; "pour logs for Friday, October 12"); "8 inches"))
#2 = because(#1; "a slump over 8 inches indicates potential segregation issues")

### r | f7ld22
#1 = each("truck tickets submitted last week"; divided by(field("crew hours"; "truck tickets"); field("cubic yards"; "truck tickets")))
#2 = do("identify inefficient loads from #1")

### r | f7ld23
#1 = compare("today's weather conditions"; "Wednesday's forecast")
#2 = is before("concrete set time"; "planned set time")
#3 = because(#2; "temperature drops")

### r | f7ld24
#1 = count by("delayed truck tickets last month"; "project")
#2 = either(is(distance between(first of(in order of(#1; "count, highest first")); last of(in order of(#1; "count, highest first"))); 0); largest of("weather penalties of tied projects"); first of(in order of(#1; "count, highest first")))

### r | f7ld25
#1 = not in("crew members on the downtown high-rise project"; "payroll log for last Tuesday")
#2 = do("flag #1 as a compliance risk")

### r | f7ld26
#1 = keep("fuel logs for trips this month"; more than(field("consumption"; "fuel logs for trips this month"); "45 gallons"))

### r | f7ld27
#1 = compare("last engine oil service"; "March 10")
#2 = is before(field("next oil change due"; "boat engine"); "today")

### r | f7ld28
#1 = keep("catch records from the last trip"; is("target species"; "striped bass"))
#2 = first n of(in order of(#1; "weight, highest first"); 3)

### r | f7ld29
#1 = keep("customers booked for next week"; not(is("deposit paid"; "yes")))
#2 = hand to("billing manager"; "follow up on #1")

### r | f7ld30
#1 = keep("trips over the last three years"; both(is within(field("trip date"; "trips"); "now"; "3 years"); more than(field("net revenue"; "trips"); "$1,200")))
#2 = average of(field("bluefin tuna weight per trip"; #1))

### r | f7ld31
#1 = keep("discrepancy reports from the N456PA technical log"; both(is within(field("report time"; "N456PA technical log"); "now"; "48 hours"); is("status"; "MEL Deferred")))
#2 = tell("the requester"; both(field("grounded system"; #1); field("deadline"; #1)))

### r | f7ld32
#1 = match all by("parts manifest from yesterday's A-check on Tail Number N789CF"; "current inventory"; "part number")
#2 = keep(#1; both(is("consumed"; "yes"); not(is("stock system updated"; "yes"))))

### r | f7ld33
#1 = keep("discrepancy logs from the past month"; is("system"; "landing gear"))
#2 = count by(#1; "aircraft")
#3 = tell("the requester"; first n of(in order of(#2; "count, highest first"); 3))

### r | f7ld34
#1 = keep("airframes"; is within(field("AD compliance due date"; "airframes"); "now"; "7 days"))
#2 = keep(#1; any of(is("inspection log entry"; "missing"); is before(field("AD compliance due date"; #1); "now")))
#3 = do("check the inspection log entry for each of #1")
#4 = hand to("Chief Mechanic"; "immediate attention to #2")

### r | f7ld35
#1 = keep("maintenance actions on Tail Number N123AB"; both(not(is("type"; "routine")); is(quarter of(field("action date"; "maintenance actions on Tail Number N123AB")); "Q3")))
#2 = total of(field("cost"; #1))
#3 = add up each(group(#1; "labor hours or parts"); "cost")
#4 = do("verify each part number in #1 has an FAA Form 8130-3 attached to the job card")

### r | f7ld36
#1 = keep("water quality logs from the North Marsh sector"; both(less than(field("pH"; "water quality logs"); "6.5"); is between(field("log date"; "water quality logs"); "March 1 of this year"; "March 7 of this year")))

### r | f7ld37
#1 = keep("trap camera sites"; more than(field("longest gap with no motion data"; "trap camera sites"); "48 hours"))
#2 = lasting("the full moon cycle starting October 15"; #1)

### r | f7ld38
#1 = first n of(in order of(count by("spring survey plot B4"; "species"); "count, highest first"); 3)
#2 = more than(count(keep("plot B4 spring survey"; is("status"; "native"))); count(keep("plot B4 spring survey"; is("status"; "invasive reeds"))))
#3 = tell("the requester"; #2)

### r | f7ld39
#1 = match all by("battery replacement log"; "sighting counts for Camera Unit Alpha"; "date")
#2 = do("verify whether low-battery warnings coincided with drops in detection rates, using #1")
#3 = keep(#1; both(is("battery replaced"; "yes"); not(is("new motion events logged afterward"; "yes"))))
#4 = do("flag each of #3 as a discrepancy")

### r | f7ld40
#1 = average of(field("nitrogen level"; keep("wetland zones"; is("heron sighting in April"; "yes"))))
#2 = when(more than(#1; "15 mg/L"); because(message("Dr. Aris"; #1; "email"); "potential eutrophication risk"))

### r | f7ld41
#1 = keep("wall section inspection logs for the 'Crag' wall"; is before(field("last inspection date"; "Crag wall logs"); "October 1"))
#2 = do("flag each hold in #1")
#3 = keep("wall section inspection logs for the 'Crag' wall"; both(is("route grade"; "V4"); is before(field("last inspection date"; "Crag wall logs"); "30 days ago")))

### r | f7ld42
#1 = first n of(in order of("problems this month"; "member session count"); 5)
#2 = not in(#1; "problems in the route beta notes log")
#3 = tell("the requester"; #2)

### r | f7ld43
#1 = compare("hold inventory count for the new Alpine wall"; "original build spec count")
#2 = when(less than("hold inventory count for the new Alpine wall"; times("original build spec count"; "0.95")); do("flag the Alpine wall for restocking"))

### r | f7ld44
#1 = keep("members"; is(week of(field("upgrade date"; "members")); "last week"))
#2 = each(#1; is within(field("orientation session date"; #1); field("upgrade date"; #1); "24 hours"))
#3 = either(not(#2); do("mark as non-compliant"); "compliant")

### r | f7ld45
#1 = keep("routes set by Sarah"; both(is("setter"; "Sarah"); is("beta note status"; "crash")))
#2 = your way("the requester"; "weekly report of #1")
#3 = group(#1; "wall section")
#4 = keys of(keep(count each(#3); more than(count each(#3); 3)))
#5 = either(not(is empty(#4)); hand to("Head Setter"; field("route name"; #3)); "no escalation")

### r | f7ld46
#1 = keep("batches"; both(is("product"; "Hop Head Reserve"); both(is before(field("primary fermentation finish"; "batches"); "48 hours ago"); both(more than(field("final gravity"; "batches"); "1.012"); not(is("transferred to conditioning tank"; "yes"))))))

### r | f7ld47
#1 = average of(field("attenuation percentage"; keep("yeast harvest batches collected from the fermenter in March"; is(month of("collection date"); "March"))))
#2 = compare(#1; "75 percent historical baseline")

### r | f7ld48
#1 = keep("hops varieties in production logs from Q1 2024"; is("addition stage"; "dry hopping"))
#2 = add up each(group(#1; "variety"); "pounds")
#3 = first n of(in order of(#2; "total pounds, highest first"); 3)

### r | f7ld49
#1 = match all by("current barrel inventory"; "sanitation verification logs"; "barrel number")
#2 = keep(#1; both(is("status"; "In Use"); not(is within(field("last sanitization"; #1); "now"; "72 hours"))))

### r | f7ld50
#1 = keep("batches currently in fermentation"; both(more than(field("specific gravity drop day 1"; "batches"); "0.015 per day"); more than(field("specific gravity drop day 2"; "batches"); "0.015 per day")))
#2 = do("flag each of #1 as 'High Activity'")
#3 = message("Head Brewer"; field("batch ID"; #1); "email")

### r | f7ld51
#1 = keep("inspection logs for oak trees in Sector 4"; is("flag"; "structural decay"))
#2 = each(#1; last n of(field("assessment date"; #1); 3))
#3 = tell("the requester"; #2)
#4 = your way("the requester"; "explain whether the decline in #2 is accelerating")

### r | f7ld52
#1 = keep("climbing harnesses and ropes in inventory"; is within(field("service life deadline"; "climbing harnesses and ropes"); "now"; "6 months"))
#2 = because(tell("the requester"; #1); "they can schedule replacement procurement")

### r | f7ld53
#1 = match all by("weekly fuel logs"; "vehicle maintenance schedule"; "vehicle ID")
#2 = keep(#1; both(is("fuel type"; "diesel"); both(is("vehicle type"; "pickup"); both(more than(field("weekly consumption"; #1); "15 gallons"); is("open work order"; "brake inspection")))))

### r | f7ld54
#1 = group("canopy treatment logs"; "arborist")
#2 = each(keep(#1; less than(average of(field("cuts per hour"; #1)); "2.5 cuts per hour")); average of(field("cuts per hour"; #1)))

### r | f7ld55
#1 = keep("tree inspection records from the Spring 2023 audit"; is empty(field("soil pH"; "tree inspection records from the Spring 2023 audit")))
#2 = keep(#1; is("location"; "near a public sidewalk"))
#3 = either(not(is empty(#2)); because(hand to("senior arborist"; "immediate re-inspection of #2"); "public sidewalk safety risk"); "no flag")

### r | f7ld56
#1 = keep("daily feed tonnage for Pen Block A"; is within(field("day"; "daily feed tonnage for Pen Block A"); "now"; "7 days"))
#2 = average of(divided by(field("feed consumption"; #1); field("biomass"; #1)))
#3 = when(less than(#2; "1.8 kg/kg/day"); do("flag as potential under-feeding"))

### r | f7ld57
#1 = compare("salinity reading from Sensor S-405 at 08:00 today"; "salinity reading from Sensor S-405 exactly 24 hours ago")
#2 = when(more than(distance between("salinity reading from Sensor S-405 at 08:00 today"; "salinity reading from Sensor S-405 exactly 24 hours ago"); "3 PSU"); message("site manager"; "alert explaining the drift in #1"; "alert"))

### r | f7ld58
#1 = keep("pens"; more than(field("mortality this week"; "pens"); "2 percent"))
#2 = each(#1; is before(field("last oxygen probe maintenance log"; #1); "14 days ago"))

### r | f7ld59
#1 = first n of(in order of("pens"; "estimated biomass this month, highest first"); 3)
#2 = do("verify the feed delivery logs of #1 match the scheduled delivery dates exactly")

### r | f7ld60
#1 = keep("pens"; both(more than(field("water temperature"; "pens"); "18 °C"); less than(field("salinity"; "pens"); "25 PSU")))
#2 = keep(#1; more than(distance between("mortality count this month"; "previous month average for the same pen"); "50 percent"))



WRITE YOUR ANSWERS to the file named in your task: for every block, the same ### header line copied exactly, then your sentences.
