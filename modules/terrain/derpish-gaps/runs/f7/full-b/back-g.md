For each block below, someone wrote a request as steps. Using ONLY what the steps say, write the request back as one or two plain English sentences, the way the person probably said it. Don't add anything the steps don't say.

### r | f7ld01
keep("call-out logs"; is("quarter"; "Q3"))
keep(#1; is("type"; "utility line"))
keep(#2; less than("confirmed burial depth"; "18 inches"))
group(#3; "street segment")
do("flag the blocks needing priority trench permits")

### r | f7ld02
days from("1 May"; "30 June")
keep("safety checklists"; is one of("date"; #1))
match by("water main crossings from GPS logs"; #2; "crossing")
keep(#3; not(is("clearance mark"; "present")))
by(hand to("supervisor"; #4; "immediate review"); "Tuesday")

### r | f7ld03
count by("active utility conflicts"; "street segment")
keep(#1; is at least("count"; "3"))
oldest of("unresolved gas line permits"; "permit date")
in order of("street segments"; "total active conflicts")
hand to("field coordination lead"; "ranked segments, ties broken by oldest unresolved gas line permit"; "update the excavation maps")

### r | f7ld04
hours between("calibration timestamp"; "now")
keep("safety checklists"; less than(#1; "48 hours"))
not in(#2; "residential driveways")
keep(#3; is("month"; "April"))
keep(#3; is("month"; "March"))
divided by(count("confirmed electric conduit crossings"; #4); count("unmarked underground spots"; #4))
divided by(count("confirmed electric conduit crossings"; #5); count("unmarked underground spots"; #5))
compare(#6; #7)
your way("requester"; "explain whether exposure risk is trending up or down")

### r | f7ld05
keep("conflict reports"; is("area"; "downtown corridor"))
days from("60 days ago"; "today")
keep(#1; is one of("date"; #2))
put together(#3; "municipal permit database")
keep(#4; is("route"; "gas line crossing the trench path"))
first n of(in order of(#5; "depth variance"); "3")
until("utility owner signs off"; do("hard stop on digging in these zones"))

### r | f7ld06
keep("lighting setups"; is("shoot"; "Dolce & Gabbana, next Tuesday"))
keep(#1; is("fixture"; "Arri SkyPanel"))
because(#2; "reduce CRI variance")

### r | f7ld07
keep("models"; is("booking"; "H&M Milan campaign this week"))
is allowed("the requester"; "check the models' personal calendars")
keep(#1; is("calendar conflict"; "yes"))
keep(#3; not(is("flag"; "already flagged")))
according to(#4; "personal calendars")

### r | f7ld08
keep("prop rentals"; is("month"; "last month"))
in order of(#1; "total cost, highest first")
first n of(#2; "5")

### r | f7ld09
keep("equipment rental log"; is("item"; "lens"))
keep(#1; is("status"; "rented out"))
match by(#2; "prop inventory sheet"; "serial number")
not in(#3; "active booking records")

### r | f7ld10
is("shoot date"; "October 12")
is("primary strobe"; "unavailable")
is("backup strobe"; "in stock")
either(#2; either(#3; "use backup strobe"; message("procurement team"; "no backup strobe in stock, priority flag"; "escalation")); "use primary strobe")

### r | f7ld11
keep("RTU inspection logs"; is("site"; "Magnificent Mile"))
days after within("inspection date"; "two weeks ago"; "14 days")
keep(#2; not(is within("discharge air temperature"; "setpoint"; "3 degrees")))
do("flag these RTU units")

### r | f7ld12
keep("filters"; is("site"; "Navy Pier"))
keep(#1; more than("time since replacement"; "9 months"))
match by(#2; "current inventory"; "serial number")

### r | f7ld13
keep("refrigerant charge records"; is("month"; "October"))
match by(#1; "chillers"; "chiller")
minus("this year's charge"; "last year's charge")
keep(#2; more than(#3; "0.25 lb per unit"))

### r | f7ld14
keep("work orders"; is("type"; "compressor replacement"))
keep(#1; is("quarter"; "last quarter"))
keep(#2; is("root cause"; "oil degradation"))
in order of(#3; "labor hours, highest first")
first n of(#4; "5")

### r | f7ld15
keep("VAV box sensors"; is("status"; "stale"))
keep(#1; is("no data for"; "24 hours"))
message("night shift supervisor"; #2; "alert ticket")
by(#3; "now")

### r | f7ld16
keep("fermentation logs"; is("harvest"; "Cabernet Sauvignon, October 12"))
keep(#1; more than("temperature deviation from target"; "2 degrees"))

### r | f7ld17
field("Block A, 2023 vintage at crush"; "Brix")
field("Block B, 2023 vintage at crush"; "Brix")
compare(#1; #2)
your way("requester"; "tell which block had higher initial ripeness")

### r | f7ld18
keep("barrels"; is("status"; "aging"))
keep(#1; is before("last racking event"; "January 1"))

### r | f7ld19
keep("barrels"; is("status"; "reserved"))
match by("bottling batches from last week"; #1; "barrel number")

### r | f7ld20
keep("batches"; is("variety"; "Pinot Noir"))
keep(#1; is("year"; "this year"))
average of(field(#2; "fermentation duration"))
keep(#2; more than("fermentation duration"; "14 days"))
not(is empty(#4))
either(#5; because(message("winemaker"; #4; "escalation"); "extended maceration risk"); "no escalation")

### r | f7ld21
keep("pour logs"; is("date"; "Friday, October 12"))
keep(#1; more than("slump"; "8 inches"))
because(#2; "possible segregation issues")

### r | f7ld22
keep("truck tickets"; is("week"; "last week"))
each(#1; divided by("crew hours"; "cubic yards"))
in order of(#2; "hours per cubic yard, highest first")

### r | f7ld23
field("today's weather"; "temperature")
field("Wednesday forecast"; "temperature")
compare(#2; #1)
ask("field engineer"; "did the temperature drop make the concrete set faster than planned")

### r | f7ld24
count by("truck tickets delayed last month"; "project")
largest of(#1)
either(is("tie"; "yes"); largest of("tied projects"; "weather penalties"); #2)

### r | f7ld25
keep("crew members"; is("project"; "downtown high-rise"))
not in(#1; "payroll log for last Tuesday")
do("flag these crew members as a compliance risk")

### r | f7ld26
keep("fuel logs"; is("period"; "this month"))
keep(#1; more than("consumption"; "45 gallons"))

### r | f7ld27
days between("March 10"; "today")
field("maintenance schedule"; "engine oil change due date")
is before(#2; "today")
more than(#1; "oil change interval")
according to(#4; "maintenance schedule")

### r | f7ld28
keep("catch records"; is("trip"; "last trip"))
keep(#1; is("target"; "striped bass"))
first n of(in order of(#2; "weight, heaviest first"); "3")

### r | f7ld29
keep("customers"; is("booking"; "next week"))
keep(#1; not(is("deposit"; "paid")))
hand to("billing manager"; #2; "follow up on unpaid deposits")

### r | f7ld30
keep("trips"; is("species"; "bluefin tuna"))
days from("3 years ago"; "today")
keep(#1; is one of("trip date"; #2))
keep(#3; more than("net revenue"; "$1,200"))
average of(field(#4; "weight per trip"))

### r | f7ld31
keep("discrepancy reports"; is("tail number"; "N456PA"))
keep(#1; less than(hours between("report time"; "now"); "48 hours"))
keep(#2; is("status"; "MEL Deferred"))
field(#3; "grounded system")
field(#3; "MEL deadline")

### r | f7ld32
keep("parts manifest"; is("check"; "yesterday's A-check, tail N789CF"))
match all by(#1; "current inventory"; "part number")
keep(#2; is("consumed"; "yes"))
keep(#3; not(is("stock system"; "updated")))

### r | f7ld33
keep("discrepancy logs"; is("system"; "landing gear"))
days from("30 days ago"; "today")
keep(#1; is one of("date"; #2))
count by(#3; "aircraft")
first n of(in order of("aircraft"; #4; "count, highest first"); "3")

### r | f7ld34
keep("airframe AD compliance due dates"; is within("due date"; "today"; "7 days"))
keep(#1; not(is("inspection log entry"; "exists")))
keep(#1; is before("due date"; "today"))
put together(#2; #3)
hand to("Chief Mechanic"; #4; "immediate attention")

### r | f7ld35
keep("maintenance actions"; is("type"; "non-routine"))
keep(#1; is("tail number"; "N123AB"))
keep(#2; is("quarter"; "Q3"))
total of(field(#3; "labor cost"))
total of(field(#3; "parts cost"))
each("part numbers"; is("FAA Form 8130-3 attached"; "yes"))

### r | f7ld36
days from("March 1"; "March 7")
keep("water quality logs"; is("sector"; "North Marsh"))
keep(#2; is one of("date"; #1))
keep(#3; less than("pH"; "6.5"))

### r | f7ld37
keep("trap camera sites"; is at least("consecutive hours with no motion data"; "48 hours"))

### r | f7ld38
keep("plant counts"; is("plot"; "B4, spring survey"))
group(#1; "species")
count each(#2)
first n of(in order of(#3; "count, highest first"); "3")
compare("native species count"; "invasive reed count")

### r | f7ld39
keep("battery replacement log"; is("unit"; "Camera Unit Alpha"))
match by("sighting counts"; #1; "date")
is("low-battery warning"; "coincided with drop in detection rate")
keep(#1; is("battery replaced"; "yes"))
keep(#4; is empty("new motion events after replacement"))
do("flag these discrepancies")

### r | f7ld40
keep("wetland zones"; is("heron sighting"; "April"))
average of(field(#1; "nitrogen level"))
more than(#2; "15 mg/L")
either(#3; because(message("Dr. Aris"; #2; "email"); "potential eutrophication risk"); "no email")

### r | f7ld41
keep("wall section inspection logs"; is("wall"; "Crag"))
keep(#1; is before("last check"; "October 1"))
keep(#1; is("route grade"; "V4"))
keep(#3; is before("last inspection"; days after("today"; "-30")))
do("flag the holds from the lists above")

### r | f7ld42
first n of(in order of("problems this month"; "member session count"); "5")
not in(#1; "problems with a beta note")

### r | f7ld43
field("Alpine wall"; "hold count")
field("original build specs"; "hold count")
divided by(#1; #2)
less than(#3; "0.95")
either(#4; do("flag the Alpine wall for restocking"); "no flag")

### r | f7ld44
keep("members"; is("tier change"; "upgraded last week"))
keep(#1; not(is within("orientation session"; "upgrade date"; "24 hours")))
do("mark these members as non-compliant")

### r | f7ld45
keep("beta notes"; is("route setter"; "Sarah"))
keep(#1; is("status"; "crash"))
group(#2; "wall section")
count each(#3)
keep(#3; more than(#4; "3"))
message("Head Setter"; "route names in the sections above"; "escalation")
every("week"; #6)

### r | f7ld46
keep("batches"; is("beer"; "Hop Head Reserve"))
keep(#1; more than("hours since primary fermentation ended"; "48 hours"))
keep(#2; more than("final gravity"; "1.012"))
keep(#3; not(is("transferred to conditioning"; "yes")))

### r | f7ld47
keep("yeast harvest batches"; is("collected from fermenter"; "March"))
average of(field(#1; "attenuation percentage"))
compare(#2; "75%")
your way("requester"; "explain whether we are losing performance")

### r | f7ld48
keep("production logs"; is("quarter"; "Q1 2024"))
keep(#1; is("stage"; "dry hopping"))
group(#2; "hop variety")
each(#3; total of("pounds"))
first n of(in order of(#4; "pounds, highest first"); "3")

### r | f7ld49
keep("barrels"; is("status"; "In Use"))
keep(#1; not(is within("sanitization record"; "now"; "72 hours")))

### r | f7ld50
keep("batches"; is("status"; "in fermentation"))
keep(#1; more than("specific gravity drop per day"; "0.015"))
keep(#2; is at least("consecutive days over 0.015"; "2"))
do("flag these batches as High Activity")
message("Head Brewer"; #3; "email with batch ID")

### r | f7ld51
keep("inspection logs"; is("species"; "oak"))
keep(#1; is("sector"; "Sector 4"))
keep(#2; is("flag"; "structural decay"))
last n of(in order of(#3; "assessment date"); "3")
your way("requester"; "explain whether the decline is accelerating")

### r | f7ld52
keep("climbing harnesses and ropes"; is within("5-year service life deadline"; "today"; "6 months"))
hand to("procurement"; #1; "schedule replacement")

### r | f7ld53
keep("weekly fuel logs"; is("vehicle"; "diesel pickup"))
keep(#1; more than("gallons in a single week"; "15 gallons"))
match by(#2; "vehicle maintenance schedule"; "vehicle")
keep(#3; is("open work order"; "brake inspection"))

### r | f7ld54
keep("canopy treatment logs"; is("quarter"; "last quarter"))
group(#1; "arborist")
each(#2; average of("cuts per hour"))
keep(#3; less than(#3; "2.5 cuts per hour"))

### r | f7ld55
keep("tree inspection records"; is("audit"; "Spring 2023"))
keep(#1; not(is("soil pH"; "recorded")))
keep(#2; is("location"; "near public sidewalk"))
hand to("senior arborist"; #3; "immediate re-inspection with a note of the safety risk")

### r | f7ld56
days from("7 days ago"; "today")
keep("daily feed tonnage, Pen Block A"; is one of("date"; #1))
each(#2; divided by("feed tonnage"; "biomass in kg"))
average of(#3)
less than(#4; "1.8 kg/kg/day")
either(#5; do("flag as potential under-feeding"); "no flag")

### r | f7ld57
field("Sensor S-405 at 08:00 today"; "salinity")
field("Sensor S-405 at 08:00, 24 hours ago"; "salinity")
distance between(#1; #2)
more than(#3; "3 PSU")
either(#4; message("site manager"; "salinity drift explanation, change of #3 PSU"; "alert"); "no alert")

### r | f7ld58
keep("pens"; more than("mortality this week"; "2%"))
each(#1; is before("last oxygen probe maintenance log"; days after("today"; "-14")))

### r | f7ld59
first n of(in order of("pens"; "estimated biomass this month, highest first"); "3")
each(#1; is("feed delivery dates"; "scheduled delivery dates"))

### r | f7ld60
keep("pens"; more than("water temperature"; "18 °C"))
keep("pens"; less than("salinity"; "25 PSU"))
both(#1; #2)
each(#3; more than("mortality change vs previous month's average"; "50%"))



WRITE YOUR ANSWERS to the file named in your task: for every block, the same ### header line copied exactly, then your sentences.
