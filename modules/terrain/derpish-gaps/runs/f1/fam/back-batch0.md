### codex | cb001
keep(sellouts; saturday)
in order of(#1; selloutTime)
each(#2; loaf)
without repeats(#3)
first n of(#4; 3)

### codex | cb002
at least(bakedOfLoaf; 20)
count where(days; #1)

### codex | cb003
as it was at(list; priceRise)
not in(list; #1)
not in(#1; list)

### codex | cb004
message(rider; receipt; "text")
when(repairPickedUp; #1)

### codex | cb005
either(gift; payer; rider)
message(#1; receipt; "text")

### codex | cb006
minus(take; cardFees)
with(sale; "net"; #1)
each(sales; #2)
group(#3; stall)
add up each(#4; net)

### codex | cb007
divided by(totalCents; 5)
rounded to(#1; 0)
times(#2; 5)
when(closing; #3)

### codex | cb008
do(printEnvelopes)
do(dryInvitations)
do both and wait(#1; #2)

### codex | cb009
not(joApprovedSample)
held when(#1; wholeOrder; "Await Jo's sample approval")

### codex | cb010
as it was at(design; yesterday)
when(sheSaysNo; restoreYesterdayDesign)

### codex | cb011
days after within(endDate; today; 42)
keep(leases; #1)

### codex | cb012
keep(units; vacant)
because(#1; "book cleaners")

### codex | cb013
more than(expectedArrival; funeralTime)
with(order; "at risk"; #1)
each(orders; #2)

### codex | cb014
is(chapelTime; ticketTime)
either(#1; ticketTime; chapelTime)

### codex | cb015
days from(today; friday)
each(#1; oatMilkDemand)
add up(#2)
minus(#3; stock)
larger of(0; #4)
hand to(supplier; #5)

### codex | cb016
is empty(forecast)
either(#1; lastFridaySales; forecast)

### codex | cb017
more than(redoCount; 1)
keep(alterations; #1)

### codex | cb018
oldest of(fittings; date)
field(#1; "fitter")
each(alterations; #2)

### codex | cb019
is(experimentA; experimentB)
not(#1)
keep(possiblePairs; #2)

### codex | cb020
not(siblings)
keep(possiblePairs; #1)

### codex | cb021
is before(day; dueDate)
keep(schoolDays; #1)
last n of(#2; 3)
first of(#3)
remind(families; "Books due"; #4)

### codex | cb022
not in(families; renewedFamilies)

### codex | cb023
group(teams; wins)
in order of(#1; wins)
each pile(#2; speakerPoints)

### codex | cb024
smallest of(sideScores)
minus(sideTotal; #1)
each(sides; #2)

### codex | cb025
divided by(rollCm; 30)
each(classes; #1)

### codex | cb026
minus(rollCm; 100)

### codex | cb027
as it was at(students; noon)
is empty(formA)
is empty(formB)
both(#2; #3)
keep(#1; #4)

### codex | cb028
as it was at(unresolved; lastCheck)
not in(#1; unresolved)

### codex | cb029
more than(blocksMoved; 1)
tell(drivers; movedStop)
when(#1; #2)

### codex | cb030
do(continueRoute)
when(dispatchConfirmsAddress; #1)

### codex | cb031
keep(fractions; missed)
ask(me; #1)

### codex | cb032
last n of(answers; 4)
count(#1)
is(#2; 4)
every where(#1; correct)
both(#3; #4)
until(#5; quiz)

### codex | cb033
in order of(boxes; expiry)
each(#1; pack)

### codex | cb034
is(expiry; today)
keep(boxes; #1)
hand to(walkIns; #2)

### codex | cb035
is(source; "interview")
keep(draftNumbers; #1)

### codex | cb036
unsure as("guess"; amount)
either(roughEstimate; #1; amount)
each(draftNumbers; #2)

### codex | cb037
keep(volunteers; trained)
keep(tonightShifts; empty)

### codex | cb038
next after(backups; lastAsked)
ask(#1; coverShift)
until(somebodyAgrees; #2)

### codex | cb039
without repeats(people)
not in(#1; alreadyAsked)

### codex | cb040
group(visits; visitor)
count where(#1; returnedWithinMonth)

### codex | cb041
unsure as("cannot judge"; returnVisit)
either(sharedPass; #1; returnVisit)

### codex | cb042
each(gifts; household)
without repeats(#1)
tell(household; "Thank you")
each(#2; #3)

### codex | cb043
ask(family; "May we put your name on the wall?")

### codex | cb044
less than(dogWeight; homeLimit)
keep(homeDogPairs; #1)

### codex | cb045
times(kilos; 2.20462262)
with(card; "pounds"; #1)
with(fileRow; "kilos"; kilos)

### codex | cb046
your way(saturdayCrewNotes; "map washed-out sections")

### codex | cb047
your way(routes; "show old route beside detour")

### codex | cb048
oldest of(waitlist; joinedAt)
ask(#1; cancellation)

### codex | cb049
next after(waitlist; patient)
ask(#1; cancellation)

### codex | cb050
new row("breakfast time"; now)
when(dadEatsBreakfast; #1)

### codex | cb051
either(witnessed; eatingTime; "")

### codex | cb052
group(walks; day)
add up each(#1; miles)

### codex | cb053
is(phoneDistance; watchDistance)
not(#1)
with(day; "disagree"; #2)
each(days; #3)

### codex | cb054
group(overnightRecords; fellAsleepDate)

### codex | cb055
unsure as("guess"; sleepTime)

### codex | cb056
your way(tomorrowPrepNotes; preferredLanguage)
message(patient; #1; preferredChannel)
each(patients; #2)

### codex | cb057
is empty(preferredLanguage)
ask(patient; "Which language?")
then(#2; sendNotes)
either(#1; #3; sendNotes)

### codex | cb058
as it was at(coverage; alarmTime)
both(coversDeskA; coversDeskB)
keep(#1; #2)

### codex | cb059
as it was at(rota; alarmTime)

### codex | cb060
is before(runDate; breakStart)
keep(miles; #1)
is before(breakEnd; runDate)
keep(miles; #3)
each(#2; duration)
each(#4; duration)
smallest of(#5)
smallest of(#6)
minus(#8; #7)

### codex | cb061
not(downhill)
keep(runs; #1)

### codex | cb062
tell(healerA; "Shield down")
tell(healerB; "Shield down")
do both and wait(#1; #2)
when(shieldDrops; #3)

### codex | cb063
either(stunned; reserve; healer)
tell(#1; "Shield down")
each(healers; #2)

### codex | cb064
then(saveBoard; giveHint)
each(hints; #1)

### codex | cb065
as it was at(board; beforeHint)
with(game; "board"; #1)

### codex | cb066
group(todayGames; player)

### codex | cb067
not(bye)
keep(games; #1)

### codex | cb068
your way(replay; "show the last ten seconds from the other player's view")

### codex | cb069
either(doorsClosing; slowSpeed; normalSpeed)
with(replay; "speed"; #1)

### codex | cb070
as it was at(presentPlayers; killTime)
count(#1)
divided by(loot; #2)

### codex | cb071
plus(bankCoins; leftoverCoins)
with(guildBank; "coins"; #1)

### codex | cb072
keep(runs; completed)
in order of(#1; duration)
first of(#2)
field(#3; "splits")
look up(#4; splitName)
minus(splitTime; #5)
each(splits; #6)

### codex | cb073
less than(newTime; oldTime)
either(#1; newRecord; oldRecord)

### codex | cb074
keep(players; knowsRules)

### codex | cb075
every nth(rounds; 2)
next after(hosts; currentHost)
each(#1; #2)

### codex | cb076
do(playAlto)
hand to(me; singMelody)
do both and wait(#1; #2)

### codex | cb077
until(stopTapped; playTrickyBit)

### codex | cb078
less than(minutes; 4)
keep(danceTracks; #1)
first n of(#2; 5)
hand to(queue; #3)

### codex | cb079
is(artist; lastArtist)
not(#1)
keep(tracks; #2)

### codex | cb080
then(saveCopy; cleanVocals)

### codex | cb081
as it was at(vocals; beforeCleanup)
field(#1; "breath before chorus")
with(vocals; "breath before chorus"; #2)

### codex | cb082
minus(entranceBar; 2)
is(bar; #1)
when(#2; startClick)

### codex | cb083
when(bassJoins; fadeOutClick)

### codex | cb084
minus(ticketMoney; openerFee)
then(payOpener; divideRemainder)

### codex | cb085
either(scannerOffline; doorTally; scannerTally)

### codex | cb086
is one of(today; weekdays)
both(#1; dinnerFinished)
remind(me; "Practice"; today)
when(#2; #3)

### codex | cb087
at least(minutesPlayedToday; 20)
not(#1)
when(#2; practiceReminder)

### codex | cb088
your way(recordings; "find likely same-show matches")
unsure as("worked out"; #1)

### codex | cb089
field(match; "evidence")
tell(me; #1)

### codex | cb090
next after(binRota; lastPerson)

### codex | cb091
with(rota; theirTurn; me)
with(#1; myTurn; them)
either(away; #2; rota)

### codex | cb092
every nth(days; 3)
is one of(today; #1)
both(#2; sunrise)
when(#3; waterRaisedBeds)

### codex | cb093
at least(overnightRainInches; 0.5)
not(#1)
both(cycleDue; #2)
when(#3; waterBeds)

### codex | cb094
every(originalInterval; scheduledCycle)

### codex | cb095
is before(takenAt; schoolStart)
keep(photos; #1)

### codex | cb096
not in(photos; kidsDoNotShare)

### codex | cb097
times(quantity; 10)
divided by(#1; 6)
each(ingredients; #2)

### codex | cb098
rounded to(eggs; 0)
less than(#1; eggs)
plus(#1; 1)
either(#2; #3; #1)
with(recipe; "eggs"; #4)

### codex | cb099
day before(rentRise)
as it was at(heatingBill; #1)
minus(currentHeatingBill; #2)

### codex | cb100
minus(thisYear; 1)
is(year; #1)
is one of(month; comparisonMonths)
both(#2; #3)
keep(bills; #4)
minus(currentTotal; priorYearTotal)

### codex | cb101
not(catCameIn)
both(dusk; #1)
tell(me; "Cat still out")
when(#2; #3)

### codex | cb102
ask(neighbour; checkCat)

### codex | cb103
in order of(boards; length)
first of(#1)
field(#2; "length")
at least(#3; shelfLength)
keep(shelves; #4)

### codex | cb104
times(cutCount; 3)
minus(boardMm; #1)

### codex | cg001
count by(lastSaturdayTillReceipts; pickupSlot)
times(slotCount; -1)
in order of(#1; #2)
first n of(#3; 3)

### codex | cg002
in order of(tiedSlots; startTime)
because(#1; "plan Jo's shift")

### codex | cg003
hand to(Jo; countBoxedOrders)
hand to(me; checkTill)
do both and wait(#1; #2)

### codex | cg004
look up(archives; quoteId)
with(quote; "archive"; #1)
unsure as("guess"; date)
either(doubtful; #3; date)
with(#2; "date"; #4)
each(quotations; #5)

### codex | cg005
hand to(pupils; compareQuotes)
tell(pupils; myNotes)
then(#1; #2)
because(#3; "let pupils form their own views")

### codex | cg006
hand to(Mo; freezerCount)
do both and wait(#1; otherStockCount)
when(thursdayDeliveryArrives; #2)

### codex | cg007
then(freezerCount; initialSheet)
hand to(shiftLead; #1)
then(#2; fileSheet)
when(moAway; #3)

### codex | cg008
in order of(therapistExercises; demonstrationOrder)
your way(#1; "make a card")

### codex | cg009
with(card; "gentle clarification"; "")
remind(me; "Ask therapist what gentle means"; tuesdayVisit)

### codex | cg010
at least(capacity; 6)
not(teamsRequired)
both(#1; #2)
keep(ownedGames; #3)
in order of(#4; duration)
first n of(#5; 2)

### codex | cg011
keep(games; teamGame)
ask(newcomer; #1)
when(seventhArrives; #2)

### codex | cg012
with(savedLists; "six players"; sixPlayerList)
look up(#1; "six players")
when(someoneLeaves; showSavedList)

### codex | cg013
your way(score; "mark alto breaths during the tenors' sustained last note")

### codex | cg014
with(mark; "source"; "my suggestion")
each(breathMarks; #1)

### codex | cg015
then(repairWalls; paint)
by(#1; endOfSecondEvening)
your way(#2; "make a move-out list")

### codex | cg016
with(photos; "approval"; landlordApproval)
either(patchesAccepted; #1; paint)

### codex | cg017
your way(damagedJackets; "draft a note offering regulars first pick before online listing")

### codex | cg018
by(regularsChoice; "Friday noon")
held when(torn; shelfPrice; "torn jacket needs a price")
each(jackets; #2)

### codex | cg019
look up(labBook; readingId)
rounded to(#1; 0)
is(recordedGrams; #2)
is(#1; recordedGrams)
not(#4)
both(#3; #5)
keep(readings; #6)

### codex | cg020
with(savedTables; "original"; table)
is(raw; recorded)
not(#2)
with(reading; "changed"; #3)
each(table; #4)

### codex | cg021
first n of(shifts; 2)
hand to(mentor; #1)
each(newWalkers; #2)

### codex | cg022
hand to(coordinator; approveReplacement)
by(#1; walkStart)
when(mentorCancels; #2)

### codex | cg023
days after(visitDate; -2)
remind(patient; "Please bring your referral"; #1)
each(patients; #2)

### codex | cg024
message(patient; reminder; "text")
with(callListEntry; "patient"; patient)
when(retryBounced; addToCallList)
then(#1; #3)
when(initialTextBounced; #4)

### codex | cg025
not in(myCallList; anaCallList)
without repeats(#1)

### codex | cg026
do both and wait(creak; shakeBridge)
when(playerStepsOnBridge; #1)

### codex | cg027
not(hasCart)
both(returnTrip; #1)
either(#2; quiet; creak)

### codex | cg028
then(clapRhythm; playRhythm)
then(#1; #1)
each(bars; #2)
hand to(Eli; #3)
your way(#4; "make a practice card")

### codex | cg029
with(card; "tempo"; "60 beats per minute")
because(#1; "Dad can set the metronome")

### codex | cg030
times(waterBill; nightsStayed)
add up(nightsByPerson)
divided by(#1; #2)
rounded to(#3; 2)
each(residents; #4)

### codex | cg031
field(billEmailedYesterday; "my share")
minus(#1; mayShare)

### codex | cg032
either(substitution; askCoupleForApproval; roses)
your way(#1; "draft a wedding quote")

### codex | cg033
days after(today; 10)
with(quote; "price valid through"; #1)
unsure as("guess"; peonyCost)
with(#2; "peonies"; #3)

### codex | cg034
keep(thisTermCheckouts; mystery)
count by(#1; book)
times(borrowCount; -1)
in order of(#2; #3)
first n of(#4; 5)

### codex | cg035
is(pupil; previousPupil)
not(#1)
not(renewal)
any of(#2; #3)
count where(checkouts; #4)

### codex | cg036
hand to(tuesdayCrew; northBeds)
hand to(tuesdayCrew; waterNorthBeds)
when(mulchDown; #2)

### codex | cg037
then(checkSoil; decideWatering)
hand to(crew; #1)
both(rainedOvernight; noon)
when(#3; #2)

### codex | cg038
new row("start"; now)
with(#1; "glasses"; wearingGlasses)
when(whistleStarts; #2)

### codex | cg039
unsure as("guess"; time)
either(halfRemembered; #1; time)
each(entries; #2)

### codex | cg040
in order of(hints; revealingness)
last of(#1)
is(hint; #2)
not(solverAsked)
both(#3; #4)
held when(#5; hint; "wait for solver")
each(#1; #6)

### codex | cg041
as it was at(hints; yesterday)
first of(#1)
first of(hints)
your way(#3; "identify word replaced against yesterday's hint")
tell(me; #4)
with(hints; "first"; #2)

### codex | cg042
your way(score; "map count-in before bass entry and mark fill overlap with first chord")

### codex | cg043
your way(rehearsalTape; "estimate tempo")
unsure as("worked out"; #1)
either(linChecked; checkedTempo; #2)

### codex | cg044
next after(people; currentPerson)
with(rotatedWheel; "bins"; me)
every("Sunday"; #2)

### codex | cg045
both(firstAgrees; secondAgrees)
days after(today; 7)
when(nextWeekStarts; restoreTurns)
then(swapTurns; #3)
when(#1; #4)

### codex | cg046
with(job; "name"; newAssignee)
each(swappedJobs; #1)
because(#2; "Granddad knows whom to remind")

### codex | cg047
in order of(repairs; promisedPickup)
at least(hoursUntilPickup; 0)
more than(hoursUntilPickup; 2)
not(#3)
both(#2; #4)
with(repair; "due soon"; #5)
each(#1; #6)

### codex | cg048
look up(mechanics; bikeId)
tell(#1; part)
when(partArrives; #2)

### codex | cg049
with(fitting; "minutes"; 10)
each(soloists; #1)
do both and wait(#2; chorusRehearsal)

### codex | cg050
either(beaBusOnTime; Bea; Max)
with(schedule; "opener"; #1)

### codex | cg051
your way(firstTimeDonors; "draft a thank-you mentioning the ramp their gifts will fund")

### codex | cg052
with(note; "sender"; director)
message(donors; #1; mail)
when(financeConfirmsGifts; #2)

### codex | cg053
unsure as("guess"; minutes)
either(markedGuess; #1; minutes)
new row("nap minutes"; #2)
each(naps; #3)

### codex | cg054
either(sleptThrough; ""; wakeCause)
with(entry; "what woke me"; #1)

### codex | cg055
in order of(players; rating)
not(siblings)
keep(roundOnePairings; #2)
is empty(#3)
either(#4; roundOnePairings; #3)

### codex | cg056
with(savedDraws; "before late entries"; draw)
then(saveDraw; acceptLateEntries)

### codex | cg057
your way(theme; "cut to twelve seconds")
hand to(host; startSpeaking)
when(finalChordStarts; #2)

### codex | cg058
with(mixes; "fallback"; longMix)
either(spokenIntro; shortMix; longMix)

### codex | cg059
your way(granCard; "transcribe quantities and bowl count")
times(quantity; 6)
divided by(#2; originalBowls)
each(ingredients; #3)

### codex | cg060
rounded to(onions; 0)
unsure as("cannot judge"; "a knob of butter")
tell(me; "Ask Gran about a knob of butter")

### codex | cg061
keep(cartons; dented)
hand to(Mei; #1)
when(deliveryScanFinished; #2)

### codex | cg062
not(meiSigned)
held when(#1; carton; "keep off sales floor")
is(releaseDate; today)
both(meiReleased; #3)
keep(cartons; #4)

### codex | cg063
out of(numerator; denominator)
tell(me; #1)
divided by(numerator; denominator)
then(#2; #3)
rounded to(#3; finalPlaces)

### codex | cg064
hand to(me; anotherProblem)
then(#1; #1)
then(#2; showWorking)

### codex | cg065
in order of(crewWeighInSlips; weight)
last n of(#1; 3)
your way(#2; "mark these bags on the map")

### codex | cg066
rounded to(kilos; 0)
each(rawList; #1)
with(poster; "weights"; #2)
with(archive; nextYear; rawList)

### codex | cg067
your way(brother; "draft a note asking him to cover lunch while I take Mum to her appointment")

### codex | cg068
your way(Jo; "draft a separate lunch cover request without Mum's appointment details")
when(brotherBusy; #1)

### codex | cg069
earlier of(sunrise; dismissalTime)
your way(#1; "write a spell fading at this time or sunrise if never dismissed")

### codex | cg070
with(spell; "range"; "six squares")
because(#1; "referee can judge on map")

### codex | cg071
keep(keys; buzzAfterTuning)
is(timesHeard; 1)
unsure as("cannot judge"; buzz)
either(#2; #3; buzz)
each(#1; #4)

### codex | cg072
hand to(Sam; retestKeys)
hand to(me; listenFromBackRow)
do both and wait(#1; #2)

### codex | cg073
your way(shedLabels; "make a paint list with hallway first")

### codex | cg074
is(colour; "warm white")
is empty(code)
both(#1; #2)
unsure as("missing"; colour)
either(#3; #4; colour)
when(#3; bringChipReminder)

### codex | cg075
then(weighBeans; fillHopper)
hand to(firstBarista; #1)
your way(#2; "make opening checklist")

### codex | cg076
with(checklist; "units"; "grams")
with(#1; "second weighing in grams"; "")
either(scaleFlickers; #2; #1)

### codex | cg077
your way(matchReport; "cut to 200 words and mark captain quotations")

### codex | cg078
tell(reporter; cuts)
ask(coach; "Approve your quote?")
then(#1; #2)

### codex | cg079
ask(learner; "Which passage?")
your way(chosenPassage; "make a ten-minute reading warm-up")
then(#1; #2)

### codex | cg080
ask(learner; "Try the word once more")
then(#1; readWordAloud)
when(stalled; #2)

### codex | cg081
your way(Lee; "draft a message asking if he wants company during tomorrow's infusion")

### codex | cg082
tell(Lee; "I'll stay twenty minutes unless you ask me to leave sooner")

### codex | cg083
in order of(runs; score)
last n of(#1; 2)
add up each(bestTwoByPlayer; score)
in order of(#3; descendingTotal)
unsure as("readings"; reportedScore)
either(hearsay; #5; score)

### codex | cg084
by(disputeScore; friday)
hand to(referee; approveCorrections)

### codex | cg085
your way(score; "mark my entrance after the flute solo and circle the bar where our melodies overlap")

### codex | cg086
your way(score; "pencil in conductor's new fingering so I can erase it after rehearsal")

### codex | cg087
your way(biscuitRecipe; "write with Celsius oven temperatures and cooling before icing")

### codex | cg088
with(recipe; "doneness"; "until golden")
ask(granddaughter; "What colour do you see?")
when(firstBatch; #2)

### codex | cg089
times(revisionHours; hourlyRate)
plus(flatFirstSketchFee; #1)
your way(#2; "draft itemized invoice")

### codex | cg090
days after(acceptanceDate; 30)
with(invoice; "date"; acceptanceDate)
with(#2; "due"; #1)
when(clientAcceptsCover; #3)

### codex | cg091
group(pupils; coach)
hand to(assignedAdult; countGroup)
by(#2; departure)
each pile(#1; #3)

### codex | cg092
less than(counted; expected)
hand to(sameAdult; recount)
then(#2; callOffice)
when(#1; #3)

### codex | cg093
group(doorSheets; show)
add up each(#1; ticketIncome)
look up(#2; thisWinter)
look up(#2; lastWinter)
minus(#3; #4)

### codex | cg094
rounded to(increasePounds; 0)
unsure as("worked out"; #1)
either(refundsCleared; #1; #2)

### codex | cg095
your way(venue; "draft a call script asking the width of its accessible entrance in centimetres")

### codex | cg096
ask(buildingManager; "Please measure the entrance width")
when(frontDeskGuesses; #1)
your way(#2; "add to call script")

### codex | cg097
hand to(volunteer; explainOneRound)
hand to(newcomers; play)
then(#1; #2)
with(teachingTable; "plan"; #3)

### codex | cg098
held when(beforeEight; seat; "reserved for late arrivals")
ask(waitingList; seat)
both(eight; seatEmpty)
when(#3; #2)

### codex | cg099
keep(labelTrackSheet; cleanEdit)
in order of(#1; duration)
first n of(#2; 3)

### codex | cg100
is(lengthA; lengthB)
ask(presenter; "Which edit and why?")
new row("reason"; answer)
with(#3; "for"; tomorrowProducer)
then(#2; #4)
when(#1; #5)

### codex | cg101
next after(people; lastFirst)
with(laundryRota; "first"; #1)
every("week"; #2)
when(cheapRateStarts; startLaundry)

### codex | cg102
hand to(samePerson; retryWash)
by(#1; nextSlotStart)
when(firstWashFailed; #2)

### codex | cg103
group(sundayTallyCards; flavour)
add up each(#1; jarsSold)
times(jars; -1)
in order of(#2; #3)
first n of(#4; 5)

### codex | cg104
look up(lastWeekRanks; flavour)
less than(rank; #1)
unsure as("readings"; rank)
either(smudged; #3; rank)
new row("rank"; #4)
with(#5; "moved up"; #2)
each(flavours; #6)

### chatgpt-family via codex exec gpt-6.2-astra | cb001
is(weekday; "Saturday")
keep(loaf day records; #1)
keep(#2; sold out)
in order of(#3; sellout time)
each(#4; loaf)
without repeats(#5)
first n of(#6; 3)

### chatgpt-family via codex exec gpt-6.2-astra | cb002
at least(quantity baked; 20)
keep(loaf day records; #1)

### chatgpt-family via codex exec gpt-6.2-astra | cb003
as it was at(list history; just before price increase)
your way(current list; "show which loaves entered, left or changed position compared with the earlier list")
new row("before"; #1)
with(#3; "after"; current list)
your way(#4; "show the changes in membership and position")

### chatgpt-family via codex exec gpt-6.2-astra | cb004
field(repair; "rider")
field(repair; "receipt")
message(#1; #2; "text")
when(repair pickup; #3)

### chatgpt-family via codex exec gpt-6.2-astra | cb005
field(repair; "payer")
field(repair; "rider")
either(gift; #1; #2)
message(#3; receipt; "text")

### chatgpt-family via codex exec gpt-6.2-astra | cb006
minus(take; card fees)
with(sale; "net"; #1)
each(sales; #2)
group(#3; stall)
add up each(#4; net)

### chatgpt-family via codex exec gpt-6.2-astra | cb007
total of(unrounded amounts)
divided by(#1; 5)
rounded to(#2; 0)
times(#3; 5)
when(closing; #4)

### chatgpt-family via codex exec gpt-6.2-astra | cb008
do(print envelopes)
do(dry invitations)
do both and wait(#1; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cb009
not(Jo signed off on sample)
held when(#1; whole order; "awaiting Jo's sample approval")

### chatgpt-family via codex exec gpt-6.2-astra | cb010
as it was at(design history; yesterday)
with(order; "design"; #1)
when(Jo declines; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cb011
days after within(lease end; today; 42)
keep(leases; #1)

### chatgpt-family via codex exec gpt-6.2-astra | cb012
is(unit status; "empty")
keep(units; #1)
new row("empty units"; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cb013
is before(funeral time; latest plausible arrival)
with(order; "might miss funeral"; #1)
each(orders; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cb014
is(chapel time; ticket time)
either(#1; ticket time; chapel time)

### chatgpt-family via codex exec gpt-6.2-astra | cb015
minus(expected oat milk use through Friday; usable oat milk on hand)
larger of(0; #1)
new row("oat milk quantity"; #2)
hand to(ordering service; #3)

### chatgpt-family via codex exec gpt-6.2-astra | cb016
is empty(forecast)
either(#1; last Friday's sales; forecast)

### chatgpt-family via codex exec gpt-6.2-astra | cb017
count by(redo events; alteration)
more than(redo count; 1)
keep(#1; #2)
keys of(#3)

### chatgpt-family via codex exec gpt-6.2-astra | cb018
oldest of(fittings; fitting time)
field(#1; "fitter")
with(alteration; "original fitter"; #2)
each(alterations; #3)

### chatgpt-family via codex exec gpt-6.2-astra | cb019
is(first experiment; second experiment)
not(#1)
keep(candidate pairs; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cb020
not(are siblings)
keep(candidate pairs; #1)

### chatgpt-family via codex exec gpt-6.2-astra | cb021
is before(school day; due date)
keep(school calendar days; #1)
in order of(#2; date)
last n of(#3; 3)
first of(#4)
remind(family; "books are due"; #5)
each(book loans; #6)

### chatgpt-family via codex exec gpt-6.2-astra | cb022
not(already renewed)
keep(reminder recipients; #1)

### chatgpt-family via codex exec gpt-6.2-astra | cb023
in order of(teams; "wins descending, then speaker points descending")

### chatgpt-family via codex exec gpt-6.2-astra | cb024
in order of(side scores; score)
count(#1)
minus(#2; 1)
last n of(#1; #3)
each(sides; #4)

### chatgpt-family via codex exec gpt-6.2-astra | cb025
divided by(roll length in centimetres; 30)
rounded to(#1; 0)
more than(#2; #1)
minus(#2; 1)
either(#3; #4; #2)
each(classes; #5)

### chatgpt-family via codex exec gpt-6.2-astra | cb026
minus(roll length in centimetres; 100)
larger of(0; #1)

### chatgpt-family via codex exec gpt-6.2-astra | cb027
as it was at(form records; noon)
is empty(first form)
is empty(second form)
both(#2; #3)
keep(#1; #4)
each(#5; student)

### chatgpt-family via codex exec gpt-6.2-astra | cb028
as it was at(outstanding list history; last check)
not in(#1; current outstanding list)

### chatgpt-family via codex exec gpt-6.2-astra | cb029
more than(move distance in blocks; 1)
tell(affected drivers; new stop location)
when(stop moves; #2)
keep(stop moves; #1)
each(#4; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cb030
when(dispatch confirms new address; do next step)

### chatgpt-family via codex exec gpt-6.2-astra | cb031
keep(fraction questions; answered incorrectly)
ask(me; fraction question)
each(#1; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cb032
last n of(answers; 4)
count(#1)
is(#2; 4)
every where(#1; correct)
both(#3; #4)
until(#5; ask next question)

### chatgpt-family via codex exec gpt-6.2-astra | cb033
in order of(boxes; expiration date)
do(pack box)
each(#1; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cb034
is(date on item; today)
keep(items; #1)
do(set aside item for walk-ins)
each(#2; #3)

### chatgpt-family via codex exec gpt-6.2-astra | cb035
is(source type; "interview")
keep(draft numbers; #1)

### chatgpt-family via codex exec gpt-6.2-astra | cb036
unsure as("guess"; estimate)
with(entry; "amount"; #1)
either(is rough estimate; #2; entry)
each(entries; #3)

### chatgpt-family via codex exec gpt-6.2-astra | cb037
keep(tonight's shifts; empty)
keep(volunteers; trained)

### chatgpt-family via codex exec gpt-6.2-astra | cb038
ask(next backup; "Can you cover the shift?")
until(somebody agrees; #1)

### chatgpt-family via codex exec gpt-6.2-astra | cb039
without repeats(candidates)
not in(#1; people already asked)

### chatgpt-family via codex exec gpt-6.2-astra | cb040
days after within(return date; earlier visit date; days allowed)
keep(visits; #1)
each(#2; visitor)
count different(#3)

### chatgpt-family via codex exec gpt-6.2-astra | cb041
unsure as("cannot judge"; "shared pass")
either(pass was shared; #1; visit classification)

### chatgpt-family via codex exec gpt-6.2-astra | cb042
each(gifts; household)
without repeats(#1)
tell(household; "Thank you for your gift.")
each(#2; #3)

### chatgpt-family via codex exec gpt-6.2-astra | cb043
ask(family; "Would you like your name on the wall?")
when(family agrees; display family name)

### chatgpt-family via codex exec gpt-6.2-astra | cb044
less than(dog weight; home weight limit)
keep(foster homes; #1)
with(dog; "eligible homes"; #2)
each(dogs; #3)

### chatgpt-family via codex exec gpt-6.2-astra | cb045
times(weight in kilograms; 2.20462262185)
with(card; "weight in pounds"; #1)
with(file record; "weight in kilograms"; weight in kilograms)

### chatgpt-family via codex exec gpt-6.2-astra | cb046
your way(Saturday's crew notes; "draw a map marking each section the crew reported washed out")

### chatgpt-family via codex exec gpt-6.2-astra | cb047
your way(route records; "draw the old route beside the detour using the same scale")

### chatgpt-family via codex exec gpt-6.2-astra | cb048
oldest of(waiting patients; waiting since)
ask(#1; cancellation offer)

### chatgpt-family via codex exec gpt-6.2-astra | cb049
(no steps)

### chatgpt-family via codex exec gpt-6.2-astra | cb050
new row("date"; observation date)
with(#1; "breakfast eaten at"; observed eating time)
each(breakfast observations; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cb051
either(anyone saw him eat; observed eating time; "")

### chatgpt-family via codex exec gpt-6.2-astra | cb052
group(walking records; day)
add up each(#1; distance in miles)

### chatgpt-family via codex exec gpt-6.2-astra | cb053
is(phone distance; watch distance)
not(#1)
with(day; "devices disagree"; #2)
each(days; #3)

### chatgpt-family via codex exec gpt-6.2-astra | cb054
field(sleep onset; "date")
group(overnight records; #1)

### chatgpt-family via codex exec gpt-6.2-astra | cb055
unsure as("guess"; approximate sleep onset)
either(onset only roughly known; #1; recorded sleep onset)

### chatgpt-family via codex exec gpt-6.2-astra | cb056
your way(tomorrow's prep notes; "translate into the patient's preferred language")
tell(patient; #1)
each(tomorrow's patients; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cb057
is empty(preferred language)
ask(patient; "Which language do you prefer?")
then(#2; send notes in chosen language)
either(#1; #3; send notes in preferred language)

### chatgpt-family via codex exec gpt-6.2-astra | cb058
as it was at(desk coverage; alarm time)
both(covering first desk; covering second desk)
keep(#1; #2)
each(#3; person)

### chatgpt-family via codex exec gpt-6.2-astra | cb059
as it was at(rota revision history; alarm time)

### chatgpt-family via codex exec gpt-6.2-astra | cb060
is before(run time; break start)
is before(break end; run time)
keep(mile runs; #1)
keep(mile runs; #2)
each(#3; mile duration)
each(#4; mile duration)
smallest of(#5)
smallest of(#6)
new row("before"; #7)
with(#9; "after"; #8)

### chatgpt-family via codex exec gpt-6.2-astra | cb061
not(downhill)
keep(runs; #1)

### chatgpt-family via codex exec gpt-6.2-astra | cb062
message(healer; "shield down"; "ping")
each(both healers; #1)
when(shield drops; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cb063
either(healer stunned; reserve; healer)
message(#1; "shield down"; "ping")
each(healers; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cb064
then(save board; give hint)
each(hint requests; #1)

### chatgpt-family via codex exec gpt-6.2-astra | cb065
with(current game; "board"; saved board before hint)
when(undo hint requested; #1)

### chatgpt-family via codex exec gpt-6.2-astra | cb066
is(game date; today)
keep(player games; #1)
in order of(#2; game time)
last n of(games through current game; 3)
count(#4)
is(#5; 3)
every where(#4; won)
both(#6; #7)
any where(#3; #8)
keep(players; #9)

### chatgpt-family via codex exec gpt-6.2-astra | cb067
not(is bye)
keep(chronological games; #1)

### chatgpt-family via codex exec gpt-6.2-astra | cb068
(no steps)

### chatgpt-family via codex exec gpt-6.2-astra | cb069
either(doors are closing; reduced playback speed; normal playback speed)
with(replay frame; "playback speed"; #1)
each(replay frames; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cb070
as it was at(player presence; kill time)
keep(#1; present)
count by(#2; player)
share out(loot units; #3)

### chatgpt-family via codex exec gpt-6.2-astra | cb071
times(equal whole coin share; player count)
minus(total coins; #1)
plus(guild bank coins; #2)
with(guild bank; "coins"; #3)

### chatgpt-family via codex exec gpt-6.2-astra | cb072
keep(runs; completed)
oldest of(#1; elapsed time)
look up(record splits; split name)
minus(current split time; #3)
with(split; "difference"; #4)
each(current splits; #5)

### chatgpt-family via codex exec gpt-6.2-astra | cb073
less than(new time; record time)
either(#1; new run; old record)

### chatgpt-family via codex exec gpt-6.2-astra | cb074
(no steps)

### chatgpt-family via codex exec gpt-6.2-astra | cb075
every nth(rounds; 2)
next after(host order; current host)
with(round; "host"; #2)
each(#1; #3)

### chatgpt-family via codex exec gpt-6.2-astra | cb076
do(play alto part)
do(sing melody)
do both and wait(#1; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cb077
until(stop tap; play tricky passage)

### chatgpt-family via codex exec gpt-6.2-astra | cb078
both(is dance track; under four minutes)
keep(tracks; #1)
first n of(#2; 5)
each(#3; queue track)

### chatgpt-family via codex exec gpt-6.2-astra | cb079
is(track artist; previous artist)
not(#1)
keep(next track candidates; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cb080
then(save vocal copy; clean up vocals)

### chatgpt-family via codex exec gpt-6.2-astra | cb081
(no steps)

### chatgpt-family via codex exec gpt-6.2-astra | cb082
minus(entrance bar; 2)
is(current bar; #1)
when(#2; start click)

### chatgpt-family via codex exec gpt-6.2-astra | cb083
when(bass joins; fade out click)

### chatgpt-family via codex exec gpt-6.2-astra | cb084
minus(ticket money; opener fee)
then(pay opener; divide remaining ticket money)

### chatgpt-family via codex exec gpt-6.2-astra | cb085
either(scanner went offline; door tally; scanner tally)

### chatgpt-family via codex exec gpt-6.2-astra | cb086
is one of(dinner day; weekdays)
keep(dinner completions; #1)
tell(me; "Time to practise.")
when(weekday dinner ends; #3)

### chatgpt-family via codex exec gpt-6.2-astra | cb087
at least(minutes played today; 20)
not(#1)
keep(practice reminder occasions; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cb088
your way(recordings; "group likely recordings of the same show and identify the evidence for each match")
unsure as("guess"; #1)

### chatgpt-family via codex exec gpt-6.2-astra | cb089
field(match evidence; "source")
tell(me; #1)

### chatgpt-family via codex exec gpt-6.2-astra | cb090
as it was at(bin rota; today)
field(#1; "assigned person")

### chatgpt-family via codex exec gpt-6.2-astra | cb091
with(their turn; "assigned person"; me)
with(my turn; "assigned person"; original assignee)
do both and wait(#1; #2)
when(original assignee away; #3)

### chatgpt-family via codex exec gpt-6.2-astra | cb092
every nth(sunrises from schedule start; 3)
each(#1; water raised beds)

### chatgpt-family via codex exec gpt-6.2-astra | cb093
at least(overnight rain in inches; 0.5)
not(#1)
keep(scheduled watering cycles; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cb094
every nth(sunrises from original start; 3)
keep(#1; cycle goes ahead)

### chatgpt-family via codex exec gpt-6.2-astra | cb095
is before(photo date; kids' school start date)
keep(photos; #1)

### chatgpt-family via codex exec gpt-6.2-astra | cb096
not in(visible items; items the kids asked me not to share)

### chatgpt-family via codex exec gpt-6.2-astra | cb097
divided by(10; 6)
times(ingredient quantity; #1)
with(ingredient; "quantity"; #2)
each(recipe ingredients; #3)

### chatgpt-family via codex exec gpt-6.2-astra | cb098
rounded to(exact quantity; 0)
less than(#1; exact quantity)
plus(#1; 1)
either(#2; #3; #1)
is(ingredient; "eggs")
either(#5; #4; exact quantity)

### chatgpt-family via codex exec gpt-6.2-astra | cb099
minus(current heating bill; heating bill before rent increase)

### chatgpt-family via codex exec gpt-6.2-astra | cb100
field(bill date; "month number")
is one of(#1; comparison month numbers)
is(bill year; last year)
both(#2; #3)
keep(heating bills; #4)
each(#5; amount)
total of(#6)
minus(current same-month total; #7)

### chatgpt-family via codex exec gpt-6.2-astra | cb101
as it was at(cat arrival log; dusk)
not(cat came in today)
keep(dusk checks; #2)
tell(me; "The cat hasn't come in.")
each(#3; #4)

### chatgpt-family via codex exec gpt-6.2-astra | cb102
(no steps)

### chatgpt-family via codex exec gpt-6.2-astra | cb103
smallest of(board lengths)
at least(#1; shelf length)
keep(shelves; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cb104
times(number of saw cuts; 3)
plus(required shelf length in millimetres; #1)

### chatgpt-family via codex exec gpt-6.2-astra | cg001
rows of file(till; "last Saturday's receipts")
count by(#1; pickup slot)
in order of(#2; "receipt count descending")
first n of(#3; 3)

### chatgpt-family via codex exec gpt-6.2-astra | cg002
in order of(pickup slot counts; "count descending, then pickup time ascending")

### chatgpt-family via codex exec gpt-6.2-astra | cg003
hand to(Jo; count boxed orders)
hand to(me; check till)
do both and wait(#1; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cg004
new row("quotation"; quotation)
with(#1; "archive"; source archive)
unsure as("guess"; date)
either(date doubtful; #3; date)
with(#2; "date"; #4)
each(quotations; #5)

### chatgpt-family via codex exec gpt-6.2-astra | cg005
hand to(pupils; compare quotations)
then(#1; show teacher notes)

### chatgpt-family via codex exec gpt-6.2-astra | cg006
hand to(Mo; count freezer section)
do both and wait(count other stock; #1)
when(Thursday delivery complete; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cg007
either(Mo away; shift lead; Mo)
hand to(#1; count freezer section)
hand to(#1; initial sheet)
then(#2; #3)
then(#4; file sheet)

### chatgpt-family via codex exec gpt-6.2-astra | cg008
in order of(therapist exercises; demonstration order)
your way(#1; "write an exercise card in this order")

### chatgpt-family via codex exec gpt-6.2-astra | cg009
with(exercise card; "therapist's clarification of gentle at Tuesday visit"; "")

### chatgpt-family via codex exec gpt-6.2-astra | cg010
at least(maximum players; 6)
at least(6; minimum players)
both(#1; #2)
both(#3; supports play without teams)
keep(owned games; #4)
in order of(#5; duration)
first n of(#6; 2)

### chatgpt-family via codex exec gpt-6.2-astra | cg011
keep(seven-player games; supports teams)
ask(newcomer; #1)
when(seventh person arrives; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cg012
new row("saved six-player list"; six-player list)
field(#1; "saved six-player list")
when(someone leaves; restore saved six-player list)

### chatgpt-family via codex exec gpt-6.2-astra | cg013
your way(score; "mark alto breaths that fall during the tenors' held final note")

### chatgpt-family via codex exec gpt-6.2-astra | cg014
with(breath mark; "attribution"; "my suggestion")
each(breath marks; #1)

### chatgpt-family via codex exec gpt-6.2-astra | cg015
then(repair walls; paint)
by(#1; end of second evening)
your way(#2; "write the move-out list for the two evenings")

### chatgpt-family via codex exec gpt-6.2-astra | cg016
with(patch photos; "landlord approval"; approval)
either(landlord accepts patches; #1; paint)

### chatgpt-family via codex exec gpt-6.2-astra | cg017
your way(damaged jacket details; "draft a note offering regulars first pick before the jackets go online")

### chatgpt-family via codex exec gpt-6.2-astra | cg018
either(jacket torn; torn jacket price; shelf price)
with(jacket offer; "price"; #1)
with(#2; "regulars' deadline"; Friday noon)

### chatgpt-family via codex exec gpt-6.2-astra | cg019
look up(raw lab book readings; reading identifier)
rounded to(#1; 0)
is(reported grams; #2)
is(reported grams; #1)
not(#4)
both(#3; #5)
keep(reported readings; #6)

### chatgpt-family via codex exec gpt-6.2-astra | cg020
is(reported reading; raw reading)
not(#1)
with(reading; "changed"; #2)
each(original table; #3)
new row("original"; original table)
with(#5; "flagged copy"; #4)

### chatgpt-family via codex exec gpt-6.2-astra | cg021
first n of(new walker's chronological shifts; 2)
with(shift; "mentor"; assigned mentor)
each(#1; #2)
each(new dog walkers; #3)

### chatgpt-family via codex exec gpt-6.2-astra | cg022
ask(coordinator; replacement approval request)
by(#1; walk start)
when(mentor cancels; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cg023
days after(visit date; -2)
remind(patient; "Please bring your referral."; #1)
each(visits; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cg024
up to n tries(send patient text; bounced text; 1)
when(text bounces; #1)
when(retry bounces; add patient to my call list)

### chatgpt-family via codex exec gpt-6.2-astra | cg025
without repeats(my assigned patients)
not in(#1; Ana's call list)
new row("my call list"; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cg026
do(play bridge creak)
do(shake bridge for creak duration)
do both and wait(#1; #2)
when(player steps on bridge; #3)

### chatgpt-family via codex exec gpt-6.2-astra | cg027
not(return trip)
any of(#1; player brings cart)
either(#2; play creak; silence)

### chatgpt-family via codex exec gpt-6.2-astra | cg028
then(clap bar rhythm; play bar rhythm)
hand to(Eli; #1)
then(#2; #2)
each(bars; #3)
your way(#4; "write a practice card")

### chatgpt-family via codex exec gpt-6.2-astra | cg029
with(practice card; "tempo"; "60 beats per minute")

### chatgpt-family via codex exec gpt-6.2-astra | cg030
total of(nights stayed)
divided by(person nights; #1)
times(bill in cents; #2)
rounded to(#3; 0)
each(people; #4)

### chatgpt-family via codex exec gpt-6.2-astra | cg031
field(bill emailed yesterday; "my share")
minus(#1; my May share)

### chatgpt-family via codex exec gpt-6.2-astra | cg032
with(wedding quote; "default flowers"; "roses")
ask(couple; proposed substitution)
when(substitution proposed; #2)
when(couple approves; use approved substitution)
your way(#1; "draft the quote with couple approval required for every substitution")

### chatgpt-family via codex exec gpt-6.2-astra | cg033
days after(quote date; 10)
with(quote; "price held until"; #1)
unsure as("guess"; peony cost)
with(#2; "peony cost"; #3)

### chatgpt-family via codex exec gpt-6.2-astra | cg034
is(genre; "mystery")
keep(this term's checkout log; #1)
count by(#2; title)
in order of(#3; "checkout count descending")
first n of(#4; 5)

### chatgpt-family via codex exec gpt-6.2-astra | cg035
is(current pupil; previous borrower)
not(#1)
not(is renewal)
any of(#2; #3)
keep(checkout events; #4)

### chatgpt-family via codex exec gpt-6.2-astra | cg036
hand to(Tuesday crew; north beds)
hand to(Tuesday crew; water north beds)
when(north bed mulching complete; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cg037
then(check soil at noon; decide whether to water)
hand to(Tuesday crew; #1)
when(overnight rain; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cg038
as it was at(glasses status history; whistle start time)
new row("whistle started"; whistle start time)
with(#2; "wearing glasses"; #1)
when(whistle starts; #3)

### chatgpt-family via codex exec gpt-6.2-astra | cg039
unsure as("guess"; remembered time)
either(only half remembered; #1; recorded time)
with(diary entry; "time"; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cg040
in order of(hints; revealingness)
last of(#1)
not(solver asked for final hint)
held when(#3; #2; "available on request")

### chatgpt-family via codex exec gpt-6.2-astra | cg041
as it was at(first hint history; yesterday)
your way(current first hint; "identify the word displaced when restoring yesterday's first hint")
new row("current"; current first hint)
with(#3; "restored"; #1)
your way(#4; "identify the word being removed")
tell(me; #5)
then(#6; restore yesterday's first hint)

### chatgpt-family via codex exec gpt-6.2-astra | cg042
your way(score; "map the count-in before the bass entrance and mark the interval where my fill overlaps the first chord")

### chatgpt-family via codex exec gpt-6.2-astra | cg043
your way(rehearsal tape; "estimate the tempo in beats per minute")
unsure as("guess"; #1)
either(Lin has checked tempo; Lin's checked tempo; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cg044
next after(chore wheel; current assignee)
is(chore; "bins")
either(#2; me; #1)
with(chore assignment; "assignee"; #3)
each(chores; #4)
every("Sunday"; #5)

### chatgpt-family via codex exec gpt-6.2-astra | cg045
both(first kid agrees; second kid agrees)
days after(turn date; 7)
when(following week's turn begins; restore original assignments)
then(swap this week's turns; #3)
when(#1; #4)

### chatgpt-family via codex exec gpt-6.2-astra | cg046
with(swapped job; "assigned to"; new assignee name)
each(swapped jobs; #1)

### chatgpt-family via codex exec gpt-6.2-astra | cg047
in order of(repairs; promised pickup time)
at least(hours until pickup; 0)
at least(2; hours until pickup)
both(#2; #3)
with(repair; "due within two hours"; #4)
each(#1; #5)

### chatgpt-family via codex exec gpt-6.2-astra | cg048
field(part; "bike")
field(#1; "assigned mechanic")
tell(#2; part arrival details)
when(part arrives; #3)

### chatgpt-family via codex exec gpt-6.2-astra | cg049
your way(chorus rehearsal schedule; "schedule one ten-minute costume fitting per soloist during rehearsal")

### chatgpt-family via codex exec gpt-6.2-astra | cg050
either(Bea's bus on time; Bea; Max)
with(fitting schedule; "first soloist"; #1)

### chatgpt-family via codex exec gpt-6.2-astra | cg051
your way(first-time donor details; "draft a thank-you mentioning the ramp their gifts will fund")

### chatgpt-family via codex exec gpt-6.2-astra | cg052
with(thank-you; "signed by"; director name)
tell(donor; #1)
when(finance confirms gifts; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cg053
unsure as("guess"; duration in minutes)
either(duration estimated; #1; duration in minutes)
new row("nap date"; nap date)
with(#3; "duration in minutes"; #2)
each(naps; #4)

### chatgpt-family via codex exec gpt-6.2-astra | cg054
either(slept through; ""; waking cause)
with(diary entry; "what woke me"; #1)

### chatgpt-family via codex exec gpt-6.2-astra | cg055
not(draw contains sibling pair)
keep(possible round one draws; #1)
is empty(#2)
either(#3; possible round one draws; #2)
nearest of(#4; total rating difference across pairs)

### chatgpt-family via codex exec gpt-6.2-astra | cg056
new row("saved draw"; current draw)
then(#1; process late entries)
when(undo reshuffle requested; restore saved draw)

### chatgpt-family via codex exec gpt-6.2-astra | cg057
when(final chord begins; host starts speaking)

### chatgpt-family via codex exec gpt-6.2-astra | cg058
either(episode has spoken intro; short theme; long mix)

### chatgpt-family via codex exec gpt-6.2-astra | cg059
divided by(6; bowls yielded by Gran's card)
times(quantity on Gran's card; #1)
with(ingredient; "quantity"; #2)
each(ingredients on Gran's card; #3)

### chatgpt-family via codex exec gpt-6.2-astra | cg060
rounded to(onion quantity; 0)
with(recipe; "whole onions"; #1)
unsure as("cannot judge"; "a knob of butter")
with(#2; "ask Gran about"; #3)

### chatgpt-family via codex exec gpt-6.2-astra | cg061
keep(scanned cartons; dented)
hand to(Mei; #1)
when(delivery scan finishes; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cg062
not(Mei signed release)
held when(#1; move carton to sales floor; "awaiting Mei's signature")
is(Mei's release date; today)
keep(cartons; #3)

### chatgpt-family via codex exec gpt-6.2-astra | cg063
out of(numerator; denominator)
divided by(numerator; denominator)
rounded to(#2; final decimal places)
tell(me; #1)
tell(me; #3)
then(#4; #5)

### chatgpt-family via codex exec gpt-6.2-astra | cg064
up to n tries(attempt question; another question; 2)
then(#1; show working)

### chatgpt-family via codex exec gpt-6.2-astra | cg065
in order of(crew weigh-in slips; "bag weight descending")
first n of(#1; 3)
your way(#2; "mark these bags at their locations on the map")

### chatgpt-family via codex exec gpt-6.2-astra | cg066
rounded to(raw kilograms; 0)
with(weight record; "poster kilograms"; #1)
each(raw weight list; #2)
new row("raw list for next year"; raw weight list)
with(#4; "poster"; #3)

### chatgpt-family via codex exec gpt-6.2-astra | cg067
your way(brother; "draft a note asking him to cover lunch while I take Mum to her appointment")

### chatgpt-family via codex exec gpt-6.2-astra | cg068
your way(Jo; "draft a separate request asking Jo to cover lunch without mentioning Mum's appointment")
when(brother is busy; #1)

### chatgpt-family via codex exec gpt-6.2-astra | cg069
your way(spell; "write that the spell fades at sunrise unless the caster dismisses it earlier")

### chatgpt-family via codex exec gpt-6.2-astra | cg070
with(spell; "range"; "six squares")

### chatgpt-family via codex exec gpt-6.2-astra | cg071
keep(tuned keys; still buzzing)
is(times buzz heard; 1)
unsure as("cannot judge"; buzz observation)
either(#2; #3; buzz observation)
with(key; "observation"; #4)
each(#1; #5)

### chatgpt-family via codex exec gpt-6.2-astra | cg072
hand to(Sam; retest ringing keys)
hand to(me; listen from back row)
do both and wait(#1; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cg073
group(shed paint labels; room)
look up(#1; "hallway")
your way(#1; "write the paint list with the hallway first")

### chatgpt-family via codex exec gpt-6.2-astra | cg074
is(label colour; "warm white")
is empty(label code)
both(#1; #2)
unsure as("missing"; "colour code missing; bring a chip")
either(#3; #4; label colour)
with(label; "colour note"; #5)
each(labels; #6)

### chatgpt-family via codex exec gpt-6.2-astra | cg075
then(weigh beans; fill hopper)
hand to(first barista; #1)
your way(#2; "write an opening checklist")

### chatgpt-family via codex exec gpt-6.2-astra | cg076
with(weighing sheet; "unit throughout"; "grams")
with(#1; "second weighing in grams if scale flickers"; "")

### chatgpt-family via codex exec gpt-6.2-astra | cg077
is(quote source; captain)
with(quotation; "from captain"; #1)
each(quotations; #2)
with(match report; "quotations"; #3)
your way(#4; "edit to 200 words, preserving the captain quotation marks")

### chatgpt-family via codex exec gpt-6.2-astra | cg078
tell(reporter; proposed cuts)
ask(coach; "Do you clear your quote?")
then(#1; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cg079
your way(available passages; "write a ten-minute reading warm-up beginning with the learner choosing a passage")

### chatgpt-family via codex exec gpt-6.2-astra | cg080
ask(learner; "Try that word once more.")
when(retry unsuccessful; read word aloud)
then(#1; #2)
when(learner stalls; #3)

### chatgpt-family via codex exec gpt-6.2-astra | cg081
your way(Lee; "draft a message asking whether he would like company during tomorrow's infusion")

### chatgpt-family via codex exec gpt-6.2-astra | cg082
your way(message; "say I will stay twenty minutes unless you ask me to leave sooner")

### chatgpt-family via codex exec gpt-6.2-astra | cg083
unsure as("guess"; reported score)
either(word of mouth only; #1; reported score)
with(run; "score"; #2)
each(player runs; #3)
in order of(#4; "score descending")
first n of(#5; 2)
each(#6; score)
total of(#7)
with(player; "best two total"; #8)
each(players; #9)
in order of(#10; "best two total descending")

### chatgpt-family via codex exec gpt-6.2-astra | cg084
by(submit score dispute; Friday)
ask(referee; correction approval request)
when(referee approves; apply correction)

### chatgpt-family via codex exec gpt-6.2-astra | cg085
your way(score; "mark my entrance after the flute solo and circle the bar where our melodies overlap")

### chatgpt-family via codex exec gpt-6.2-astra | cg086
your way(rehearsal score; "pencil in the conductor's new fingering as an erasable annotation")

### chatgpt-family via codex exec gpt-6.2-astra | cg087
your way(biscuit recipe; "write the recipe with oven temperatures in Celsius and the cooling step before icing")

### chatgpt-family via codex exec gpt-6.2-astra | cg088
with(recipe; "doneness"; "until golden")
ask(granddaughter; "What colour do you see?")
when(granddaughter checks first batch; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cg089
times(revision hours; hourly rate)
plus(first sketch flat rate; #1)
new row("first sketch"; first sketch flat rate)
with(#3; "revisions"; #1)
with(#4; "total"; #2)
your way(#5; "draft an itemised invoice")

### chatgpt-family via codex exec gpt-6.2-astra | cg090
days after(client acceptance date; 30)
with(invoice; "invoice date"; client acceptance date)
with(#2; "payment due"; #1)
when(client accepts cover; #3)

### chatgpt-family via codex exec gpt-6.2-astra | cg091
group(pupils; coach)
hand to(assigned adult; count group)
by(#2; departure)
each pile(#1; #3)

### chatgpt-family via codex exec gpt-6.2-astra | cg092
less than(counted pupils; expected pupils)
hand to(original assigned adult; recount group)
then(#2; call office)
when(#1; #3)

### chatgpt-family via codex exec gpt-6.2-astra | cg093
each(this show's door sheet; ticket income)
each(last winter's door sheet; ticket income)
total of(#1)
total of(#2)
minus(#3; #4)
new row("last winter"; #4)
with(#6; "this show"; #3)
with(#7; "change"; #5)

### chatgpt-family via codex exec gpt-6.2-astra | cg094
minus(current income in pounds; previous income in pounds)
rounded to(#1; 0)
with(income comparison; "increase in pounds"; #2)
not(refunds cleared)
with(#3; "provisional"; #4)

### chatgpt-family via codex exec gpt-6.2-astra | cg095
your way(venue; "draft a call script asking for the measured width of its accessible entrance in centimetres")

### chatgpt-family via codex exec gpt-6.2-astra | cg096
your way(call script; "if the front desk guesses, ask the building manager to measure the entrance in centimetres")

### chatgpt-family via codex exec gpt-6.2-astra | cg097
hand to(volunteer; explain one round)
then(#1; newcomers play)
with(teaching table plan; "sequence"; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cg098
with(seat; "reserved for"; "late arrivals")
when(eight arrives; offer available seat to waiting list)
then(#1; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cg099
keep(label track sheet; clean edit)
in order of(#1; duration)
first n of(#2; 3)

### chatgpt-family via codex exec gpt-6.2-astra | cg100
ask(presenter; "Which tied edit do you choose, and why?")
new row("chosen edit"; presenter's choice)
with(#2; "reason"; presenter's reason)
with(#3; "for"; tomorrow's producer)
then(#1; #4)
when(edit durations tie; #5)

### chatgpt-family via codex exec gpt-6.2-astra | cg101
next after(laundry order; previous week's first person)
with(weekly rota; "first person"; #1)
every("week"; #2)
when(cheap rate starts; begin laundry rota)

### chatgpt-family via codex exec gpt-6.2-astra | cg102
hand to(person whose wash failed; retry wash once)
then(#1; begin next person's slot)
when(wash fails; #2)

### chatgpt-family via codex exec gpt-6.2-astra | cg103
group(Sunday tally cards; jam flavour)
add up each(#1; jars sold)
in order of(#2; "jars sold descending")
first n of(#3; 5)

### chatgpt-family via codex exec gpt-6.2-astra | cg104
look up(last week's ranks; flavour)
less than(current rank; #1)
with(flavour record; "moved up"; #2)
unsure as("readings"; current rank)
either(rank based on smudged tally; #4; current rank)
with(#3; "rank"; #5)
each(flavour records; #6)

