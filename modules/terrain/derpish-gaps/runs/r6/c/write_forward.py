import csv
R = {}
R['n01'] = """#1 = rows of file("new"; "claims")
#2 = without repeats(#1)
#3 = group(#2; "hospital")
#4 = count each(#3)
every("month"; #4)
missing: keep only readmissions within 30 days of discharge (no word compares each claim's readmission date with its discharge date)"""
R['n02'] = """#1 = day of month("this month"; 5)
#2 = is before("file landed"; #1)
#3 = either(not(#2); "last month's file"; "this month's file")
#4 = either(not(#2); with("dashboard"; "status"; "stale"); "dashboard")"""
R['n03'] = """#1 = hand to("Priya"; "check the totals against finance")
#2 = divided by(minus("our totals"; "finance totals"); "finance totals")
#3 = more than(#2; 0.01)
missing: roll back to the last published version (no word restores an earlier version)"""
R['n04'] = """#1 = new row("approver"; "the person who approved")
#2 = with(#1; "time"; "the time of approval")
#3 = each("each publish"; #2)
missing: keep the approval record so it can be audited later (no word saves rows to a log)"""
R['n05'] = """#1 = group("discharges"; "hospital")
#2 = count each(#1)
#3 = keep("hospitals"; at least(#2; 50))
#4 = divide each("readmissions by hospital"; "discharges by hospital")
#5 = first n of(in order of(#4; "rate"); 10)
missing: largest rate first (in order of has no direction)"""
R['n06'] = """#1 = count by("families last week"; "site")
#2 = share out("donated boxes"; #1)
#3 = every("Saturday"; #2)
missing: filter to last week's families (no word keeps rows from last week)"""
R['n07'] = """#1 = is("each site"; "closed for the holiday")
#2 = either(#1; 0; "its share")
missing: send a closed site's share to the nearest open site (next after goes round a list, not by distance)"""
R['n08'] = """#1 = each("site leads"; message("the site lead"; field("number"; "the site lead"); "text"))
#2 = by(#1; "Friday noon")"""
R['n09'] = """#1 = wait for("the lead's confirmation"; 1)
#2 = came in time("the lead's confirmation"; 1)
#3 = either(not(#2); message("the lead"; "please confirm"; "phone"); "")"""
R['n10'] = """#1 = each("students"; last n of("quiz scores"; 3))
#2 = each(#1; not in(#1; smallest of(#1)))
#3 = each(#2; average of(#2))"""
R['n11'] = """#1 = each("students"; average of(keep("quiz scores"; not(is empty("this quiz score")))))"""
R['n12'] = """#1 = share where("student averages"; more than("this average"; 70))
#2 = more than(#1; 0.5)
#3 = either(not(#2); tell("the requester"; "most students are not above 70"); "")
missing: 'most' is read as more than half (no word for 'most')"""
R['n13'] = """#1 = each("averages"; rounded to("this average"; 1))
#2 = each(#1; times("this average"; 100))
#3 = with(#2; "unit"; "percent")"""
R['n14'] = """#1 = keep("customers"; both(not(is empty("purchases last year")); is empty("purchases this year")))"""
R['n15'] = """#1 = keep("customers"; both(not(is empty("purchases last year")); is empty("purchases this year")))
#2 = count(#1)
#3 = is within(#2; 200; "tolerance")
missing: how close counts as 'about 200' (no tolerance was given)"""
R['n16'] = """#1 = keep("customers"; more than("amount spent"; 500))
#2 = keep(#1; not(is one of("customer"; "unsubscribed list")))
#3 = each(#2; message("this customer"; "10% off code"; "email"))"""
R['n17'] = """#1 = try each("the two subject lines"; "half the list"; "opens")
#2 = wait for(#1; 7)
#3 = last of(in order of(#1; "opens"))
missing: split the list into two halves (no word splits a list in half)"""
R['n18'] = """#1 = hand to("Codex"; "build the fix")
#2 = hand to("Gemini"; "review it blind")
#3 = then(#1; #2)
#4 = both("the tests pass"; #2)
#5 = either(#4; hand to("Claude"; "merge the fix"); "")
missing: run the tests (no word runs tests)"""
R['n19'] = """#1 = up to n tries("the review finds a problem"; "send it back to Codex"; 2)
#2 = either(#1; ask("Will"; "the problem"); "")"""
R['n20'] = """#1 = together(hand to("box one"; "run the tests"); hand to("box two"; "run the tests"))"""
R['n21'] = """#1 = is("anything after the merge"; "broken")
#2 = either(#1; hand to("whoever runs this"; "revert the merge"); "")
missing: reopen the task (no word reopens a task)"""
R['n22'] = """#1 = unsure as("cannot judge"; "whether the blind review catches style problems")"""
R['n23'] = """#1 = keep("members"; at least(count where("months last year"; is("this month"; "enrolled")); 11))
#2 = count(#1)"""
R['n24'] = """#1 = days between("end of an enrollment span"; "start of the next span")
#2 = at least(45; #1)
#3 = either(#2; "still enrolled"; "not enrolled")"""
R['n25'] = """#1 = is("state file"; "same as our enrollment")
#2 = either(not(#1); "state file"; "our enrollment")
#3 = put together("state file"; "our enrollment")
missing: explain the difference (no word explains a difference)"""
R['n26'] = """#1 = count("claims")
#2 = as it was at("count"; "last run")
#3 = minus(#1; #2)
#4 = when("late claims come in"; #3)
every("quarter"; #4)"""
R['n27'] = """missing: roll for danger (no word makes a random roll)
#1 = is("danger roll"; "match")
#2 = when("the party reaches the river bank"; either(#1; "a weasel ambush happens"; "no ambush"))"""
R['n28'] = """#1 = keep("players"; not(is("player"; "knocked out")))
#2 = next after(#1; "current player")
#3 = with("game"; "turn"; #2)"""
R['n29'] = """#1 = as it was at("the dice roll"; "before the last roll")
missing: replace the last roll with a new one (no word re-rolls or overwrites a result)"""
R['n30'] = """#1 = with("drums"; "start"; "after bar 8")
#2 = with("bass"; "fade in over"; "4 bars")
#3 = then(#1; #2)
missing: fade and bring in are not words; written with 'with' as a setting"""
R['n31'] = """#1 = every nth("chorus plays"; 4)
#2 = each(#1; with("chorus"; "snare"; "dropped"))
#3 = until("the end"; "loop the chorus")"""
R['n32'] = """#1 = as it was at("the version"; "before the tempo change")
missing: go back to that version (no word restores an earlier version)"""
R['n33'] = """#1 = keep("meeting notes"; is("this note"; "an action item"))
#2 = each(#1; field("owner"; "this action item"))
#3 = each(#1; field("due date"; "this action item"))
missing: summarize the meeting notes (no word summarizes)"""
R['n34'] = """#1 = each("owners"; remind("this owner"; "an action item is due"; day before(day before("their due date"))))"""
R['n35'] = """#1 = is before("the due date"; "today")
#2 = either(#1; with("this item"; "colour"; "red"); "")
missing: move it to the top (no word moves a row)"""

rows = list(csv.DictReader(open('/tmp/db/modules/terrain/derpish-gaps/runs/r6/forward-prompts.csv', newline='', encoding='utf-8')))
out = '/tmp/db/modules/terrain/derpish-gaps/runs/r6/c/forward.csv'
with open(out, 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['model', 'node', 'reply'])
    n = 0
    for r in rows:
        w.writerow(['claude-haiku-c', r['node'], R[r['node']]])
        n += 1
print(n)
