For each block below, someone wrote a request as steps. Using ONLY what the steps say, write the request back as one or two plain English sentences, the way the person probably said it. Don't add anything the steps don't say.

### r | f7ld01
keep("Q3 call-out logs"; both(is("type"; "utility line"); less than("confirmed burial depth"; "18 inches")))
group(#1; "street segment")
do("flag the blocks needing priority trench permits", #2)

### r | f7ld02
keep("safety checklists"; is one of("checklist date"; days from("1 May"; "30 June")))
keep("GPS coordinate logs"; is("feature"; "water main crossing"))
keep(match all by(#2; #1; "location"); is empty("clearance mark"))
when(not(is empty(#3)); hand to("supervisor"; #3))
by(#4; "Tuesday")

### r | f7ld03
keep("conflicts"; is("status"; "active"))
group(#1; "street segment")
count each(#2)
in order of(#2; #3)
when(is at least("tied conflict count"; 3); oldest of("unresolved gas line permits"; "issue date"))
hand to("field coordination lead"; do("update the excavation maps with #4 and #5"))

### r | f7ld04
keep("sensor logs"; is between(hours between("calibration timestamp"; "now"); 0; 48))
keep(#1; not(is("location"; "residential driveway")))
keep(#2; is(month of("check date"); "April"))
divided by(count(keep(#3; is("feature"; "confirmed electric conduit crossing"))); count(keep(#3; is("spot"; "unmarked underground"))))
compare("March ratio"; #4)

### r | f7ld05
keep("conflict reports"; is one of("report date"; days from("60 days ago"; "today")))
match all by(#1; "municipal permit database"; "location")
keep(#2; both(is("route"; "gas line"); is("route crosses"; "proposed trench path")))
last n of(in order of(#3; "depth variance"); 3)
until("the utility owner signs off"; do("hard stop on all digging in the zones of #4"))

### r | f7ld06
keep("lighting setups"; both(is("shoot"; "Dolce & Gabbana, next Tuesday"); is("fixture"; "Arri SkyPanel")))
because(#1; "reduce CRI variance")

### r | f7ld07
keep("models booked"; both(is("campaign"; "H&M"); both(is("city"; "Milan"); is one of("booking date"; days from("Monday this week"; "Sunday this week")))))
keep(#1; is("personal calendar availability"; "conflicting"))
keep(#2; not(is("already flagged"; "yes")))
not(is empty(#3))

### r | f7ld08
keep("prop rentals"; is("month"; "last month"))
in order of(#1; "total cost")
last n of(#2; 5)

### r | f7ld09
keep("equipment rental log"; both(is("item type"; "lens"); is("status"; "currently rented")))
not in(#1; keep("bookings"; is("status"; "active")))

### r | f7ld10
keep("strobe records"; is("shoot"; "Balenciaga, October 12"))
when(not(is("primary strobe light"; "available")); keep("backup inventory"; is("in stock"; "yes")))
when(is empty(#2); hand to("procurement team"; "priority flag"))

### r | f7ld11
keep("RTU inspection logs"; both(is("property"; "Magnificent Mile"); is one of("inspection date"; days from("14 days ago"; "today"))))
keep(#1; more than(distance between("discharge air temperature"; "setpoint"); "3 degrees"))
do("flag these units", #2)

### r | f7ld12
keep("filters"; more than("months since replacement"; "9 months"))
match all by(#1; "current inventory"; "serial number")
keep(#2; is("in stock"; "yes"))

### r | f7ld13
keep("chiller charge records"; is("month"; "October"))
each("chillers"; compare("October charge last year"; "October charge this year"))
keep(#2; less than("change"; "-0.25 lb"))

### r | f7ld14
keep("compressor replacement work orders"; is("root cause in final diagnostic report"; "oil degradation"))
keep(#1; is("quarter"; "last quarter"))
last n of(in order of(#2; "labor hours"); 3)

### r | f7ld15
keep("VAV box sensors"; both(is("status"; "stale"); is("day"; "yesterday")))
because(hand to("night shift supervisor"; do("generate an immediate alert ticket for #1")); "critical cooling zones")

### r | f7ld16
keep("fermentation logs"; both(is("variety"; "Cabernet Sauvignon"); both(is("harvest date"; "October 12"); more than(distance between("temperature"; "target temperature"); "2 degrees"))))

### r | f7ld17
average of(field("Brix at crush"; keep("crush records"; both(is("vintage"; "2023"); is("block"; "Block A")))))
average of(field("Brix at crush"; keep("crush records"; both(is("vintage"; "2023"); is("block"; "Block B")))))
tell("the user"; larger of(#1; #2))

### r | f7ld18
keep("barrels"; is("status"; "aging"))
keep(#1; is empty(keep("racking events"; not(is before("event date"; "1 January")))))

### r | f7ld19
keep("bottling batches"; is("week"; "last week"))
match all by(#1; "barrel inventory"; "barrel number")
keep(#2; is("barrel status"; "reserved"))

### r | f7ld20
keep("Pinot Noir batches"; is("year"; "this year"))
average of(field("fermentation duration"; #1))
keep(#1; more than("fermentation days"; "14 days"))
when(not(is empty(#3)); because(hand to("winemaker"; #3); "extended maceration risk"))

### r | f7ld21
keep("pour logs"; is("date"; "Friday, October 12"))
keep(#1; more than("slump test"; "8 inches"))
because(#2; "potential segregation issues")

### r | f7ld22
keep("truck tickets"; is("week"; "last week"))
each(#1; divided by("crew hours"; "cubic yards"))
do("identify the inefficient loads from #2")

### r | f7ld23
compare("Wednesday forecast temperature"; "today's temperature")
less than(#1; 0)
because(is("concrete setting time"; "faster than planned"); "temperature drops")

### r | f7ld24
keep("truck tickets"; both(is("status"; "delayed"); is("month"; "last month")))
group(#1; "project")
count each(#2)
largest of(#3)
largest of("weather penalties of the tied projects")

### r | f7ld25
keep("crew members"; is("project"; "downtown high-rise"))
not in(#1; "payroll log for last Tuesday")
do("flag #2 as a compliance risk")

### r | f7ld26
keep("fuel logs"; both(is("trip month"; "this month"); more than("consumption"; "45 gallons")))

### r | f7ld27
keep("maintenance schedule"; is("task"; "engine oil change"))
days between("March 10 last service"; "today")
is before(field("due date"; #1); "today")

### r | f7ld28
keep("catch records"; both(is("trip"; "last trip"); is("target"; "striped bass")))
last n of(in order of(#1; "weight"); 3)

### r | f7ld29
keep("customer bookings"; is("week"; "next week"))
keep(#1; is("deposit paid"; "no"))
hand to("billing manager"; #2)

### r | f7ld30
keep("trips"; more than("net revenue"; "$1,200"))
keep(#1; is one of("trip date"; days from("3 years ago"; "today")))
average of(each(#2; total of("bluefin tuna weight")))

### r | f7ld31
keep("discrepancy reports for N456PA"; both(is between(hours between("report time"; "now"); 0; 48); is("status"; "MEL Deferred")))
field("grounded system"; #1)
field("deadline"; #1)

### r | f7ld32
keep("parts manifest"; both(is("check"; "A-check"); is("date"; "yesterday")))
keep(match all by(#1; "current inventory"; "part number"); both(is("consumed"; "yes"); is("stock system updated"; "no")))

### r | f7ld33
keep("discrepancies"; both(is("system"; "landing gear"); is("month"; "past month")))
group(#1; "tail number")
count each(#2)
last n of(in order of(keys of(#2); #3); 3)

### r | f7ld34
keep("airframe ADs"; is between(days between("today"; "AD due date"); 0; 7))
keep(#1; any of(is empty("inspection log entry"); is("status"; "overdue")))
hand to("Chief Mechanic"; #2)

### r | f7ld35
keep("maintenance actions"; both(is("tail"; "N123AB"); both(is("type"; "non-routine"); is("quarter"; "Q3"))))
total of(field("labor cost"; #1))
total of(field("parts cost"; #1))
compare(#2; #3)
each(field("part number"; #1); is("FAA Form 8130-3 attached to job card"; "yes"))

### r | f7ld36
keep("water quality logs"; both(is("sector"; "North Marsh"); is one of("date"; days from("March 1"; "March 7"))))
keep(#1; less than("pH"; 6.5))

### r | f7ld37
keep("camera gaps"; both(more than("gap hours"; "48 hours"); is one of("gap date"; days from("October 15"; "end of the full moon cycle"))))

### r | f7ld38
keep("plant records"; both(is("plot"; "B4"); is("survey"; "spring")))
last n of(in order of(count by(#1; "species"); "count"); 3)
is more than(count where(#1; "is native"); count where(#1; "is invasive reed"))

### r | f7ld39
keep("battery log"; is("unit"; "Camera Unit Alpha"))
keep("sighting counts"; is("unit"; "Camera Unit Alpha"))
match all by(#1; #2; "date")
keep(#3; both(is("low battery warning"; "yes"); less than("detection count change"; 0)))
do("flag these discrepancies", keep(#3; both(is("battery replaced"; "yes"); is empty("motion events after replacement"))))

### r | f7ld40
keep("wetland zones"; is("heron sighted in April"; "yes"))
average of(field("nitrogen level"; #1))
when(more than(#2; "15 mg/L"); because(message("Dr. Aris"; #2; "email"); "potential eutrophication risk"))

### r | f7ld41
keep("inspection logs"; is("wall"; "Crag"))
keep(#1; is before("last inspection date"; "October 1"))
do("flag these holds", #2)
keep("holds"; both(is("route grade"; "V4"); more than("days since last inspection"; "30 days")))
do("list every hold", #4)

### r | f7ld42
last n of(in order of("problems"; "member session count this month"); 5)
keep(#1; is empty(keep("beta notes log"; is("route"; "this route"))))

### r | f7ld43
minus("specified hold count"; "Alpine hold count")
divided by(#1; "specified hold count")
when(more than(#2; 0.05); do("flag the Alpine wall for restocking"))

### r | f7ld44
keep("members"; both(is("tier change"; "upgrade"); is one of("upgrade date"; days from("last Monday"; "last Sunday"))))
keep(#1; not(is("orientation within 24 hours of upgrade"; "yes")))
each(#2; do("mark as non-compliant"))

### r | f7ld45
keep("beta notes"; both(is("route setter"; "Sarah"); both(is("status"; "crash"); is("week"; "this week"))))
group(#1; "wall section")
each(#2; count(#2))
each(#2; when(more than(count(#2); 3); hand to("Head Setter"; field("route name"; #2))))
do("weekly report of #3", #1)

### r | f7ld46
keep("batches"; is("beer"; "Hop Head Reserve"))
keep(#1; more than(hours between("primary fermentation end"; "now"); 48))
keep(#2; both(more than("final gravity"; 1.012); is("transferred to conditioning tanks"; "no")))

### r | f7ld47
keep("yeast harvest batches"; is("collected month"; "March"))
average of(field("attenuation"; #1))
compare("75%"; #2)

### r | f7ld48
keep("hop additions"; both(is("quarter"; "Q1 2024"); is("stage"; "dry hopping")))
group(#1; "hop variety")
last n of(in order of(each(#2; total of("pounds")); "total pounds"); 3)

### r | f7ld49
keep("barrels"; is("status"; "In Use"))
keep(#1; is empty(keep("sanitization records for the barrel"; is between(hours between("record time"; "now"); 0; 72))))

### r | f7ld50
keep("batches"; is("status"; "in fermentation"))
keep(#1; is at least("days in a row with gravity drop above 0.015 per day"; 2))
do("flag #2 as High Activity")
message("Head Brewer"; field("batch ID"; #2); "email")

### r | f7ld51
keep("oak tree inspection logs"; both(is("sector"; "Sector 4"); is("flag"; "structural decay")))
each(#1; last n of(in order of(field("assessment date"; #1); "date"); 3))

### r | f7ld52
keep("harnesses and ropes"; days after within("service life deadline"; "today"; "six months"))
hand to("procurement"; #1)

### r | f7ld53
keep("weekly fuel logs"; both(is("vehicle type"; "diesel pickup"); more than("gallons in one week"; "15 gallons")))
keep("work orders"; both(is("type"; "brake inspection"); is("status"; "open")))
match by(#1; #2; "vehicle")

### r | f7ld54
group("canopy treatment logs"; "arborist")
keep(#1; less than(average of("cuts per hour last quarter"); 2.5))
each(#2; average of("cuts per hour"))

### r | f7ld55
keep("tree inspection records"; both(is("audit"; "Spring 2023"); is empty("soil pH")))
keep(#1; is("near public sidewalk"; "yes"))
hand to("senior arborist"; because(do("immediate re-inspection of #2"); "safety risk"))

### r | f7ld56
keep("daily feed records"; both(is("pen block"; "Pen Block A"); is one of("date"; days from("7 days ago"; "yesterday"))))
each(#1; divided by("feed in kg"; "biomass in kg"))
average of(#2)
when(less than(#3; "1.8 kg/kg/day"); do("flag as potential under-feeding"))

### r | f7ld57
minus("salinity at 08:00 today"; "salinity 24 hours ago")
when(more than(distance between("salinity at 08:00 today"; "salinity 24 hours ago"); "3 PSU"); message("site manager"; "salinity drift explanation"; "alert"))

### r | f7ld58
keep("pens"; more than("mortality this week"; "2%"))
each(#1; more than(days between("last oxygen probe maintenance"; "today"); "14 days"))

### r | f7ld59
keep("pens"; is("month"; "this month"))
last n of(in order of(#1; "estimated biomass"); 3)
each(#2; is("feed delivery log dates"; "same as scheduled dates"))

### r | f7ld60
keep("pens"; both(more than("water temperature"; "18 °C"); less than("salinity"; "25 PSU")))
keep(#1; more than(divided by(minus("mortality this month"; "previous month average mortality"); "previous month average mortality"); 0.5))



WRITE YOUR ANSWERS to the file named in your task: for every block, the same ### header line copied exactly, then your sentences.
