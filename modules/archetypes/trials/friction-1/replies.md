# Raw replies (Sonnet, one fresh agent per arm, 2026-12-29 ~22:50Z)

## default
1. Access control: /roster/export shows no authentication or role check and takes org_id from the caller, so unless something outside this snippet enforces it, anyone could download any organisation's names, emails and phone numbers.
2. Phone numbers: Riverside asked that they not leave the system, yet every export includes them, and "Resolved by discussion" records no decision, so confirm what was agreed or drop or exclude them before merge.
3. Wrong total: hours is summed in the loop and then added again by sum(...), so TOTAL is double the real figure; delete one and add a test for it.
4. Unsafe CSV: values are joined unescaped, so commas, quotes or newlines corrupt rows and user text starting with =, +, - or @ can run as a spreadsheet formula; use a CSV writer and neutralise formulas.

## ember
1. Riverside: they asked that phone numbers not leave the system, yet the CSV includes them; before shipping, ask Riverside whether "resolved by discussion" really means they agreed, and tell members and owners who can download their details (the code shown has no permission check on org_id).
2. Nightly email readers: they find out last, when it simply stops arriving, and may not notice they're working from an old list; name them, confirm a manual button covers their need, and give them a date before removing it.
3. Anyone who receives the spreadsheet: the total counts hours twice, so fix it before a coordinator passes a doubled figure on to someone else.
4. Coordinators and support: status now means enrollment state rather than member active, so the release note must say which people may read differently, and that Export appears only on hover (check how touch and keyboard users reach it).

## patch
1. status changes meaning under the same name (member.active -> enrollment.state): define both, list the value mapping, rename or label the column, and confirm roster_view really uses the new source.
2. "Resolved by discussion" doesn't say what was agreed on Riverside's request, yet phone is exported for every member: record the decision and enforce it in the query, along with a check that the caller may export that org_id.
3. The data doesn't survive the trip into a spreadsheet: unescaped commas, quotes or newlines shift columns (and leading = can run as a formula), hours is added twice so TOTAL is doubled, and the TOTAL row can be read back as a member.
4. A manual, hover-revealed button is not the same thing as a nightly email: before removing /reports/members-nightly, find who or what receives it and map its columns and definitions to the new export.

## rivet
1. The TOTAL is wrong: hours is added in the loop and again by sum(), so 3 and 4 hours show 14 (if rows is a list); delete one and test 0, 1 and 2 members, plus a NULL hours, which crashes it.
2. A comma breaks the file: "Smith, Jr." shifts every column, and quotes, newlines or a name starting with = are just as unsafe, so use csv.writer, neutralise formulas and test those inputs.
3. Anyone who can change org_id may be able to dump another organisation, and it exports phone numbers despite Riverside's request, which "resolved by discussion" doesn't settle; test a wrong-org request and get the phone decision in writing.
4. I can't call this working: one click on the demo org is the only test, yet the PR also removes the nightly report and changes where status comes from, so keep the old job until the export is verified and compare both status sources, including members with no enrollment or several.

## bramble
1. The Riverside phone request shows as "resolved by discussion", yet the CSV exports every phone number; the rival reading is that it was closed without being honoured, so ask that chapter, or try one export with phone omitted.
2. The real need may be each coordinator's own roster, not the whole organisation's: the endpoint trusts org_id with no visible permission check, so try a chapter-scoped, access-controlled export first.
3. Someone may rely on the nightly email for something a button can't do (history, unattended delivery, a downstream import), so hide it for a week or check its recipients before removing it.
4. The total is double-counted; drop one, or try dropping the TOTAL row altogether, since it can pollute spreadsheet sorting and formulas.

## skye
1. The CSV puts every member's email and phone into a file (the endpoint takes org_id and shows no role check), despite Riverside asking that phone numbers not leave the system, so gate access and settle phone before merge.
2. A button that appears only on toolbar hover is invisible at first look and can be missed or unreachable by keyboard, touch and screen reader users, so show it always, as a focusable button labelled "Export members".
3. total adds hours twice, so the TOTAL row people will read and trust shows double (the test only checked that the file opens).
4. Removing the nightly email takes away something people received without doing anything and may not know is gone, so confirm who relies on it and tell them, or keep it until they've switched.

## wick
1. The TOTAL is wrong: total adds hours in the loop, then adds the same sum again, so it reports double. (If rows is a one-pass cursor, the second sum adds nothing and this is masked.) Re-add one export by hand.
2. The only test is "file downloads and opens", so nothing traces the total, row count or status values to a source; check the sum, rows against an independent org count, and status against enrollment.state (the query reads roster_view, and no view change is shown).
3. phone is exported despite the Riverside request, and "Resolved by discussion" records no decision, decider or link; cite it or drop the column.
4. CSV rows are built by unescaped string interpolation, so a comma, quote or newline in a name shifts columns; use a CSV writer (and neutralise formula-leading cells).

## chorus
1. Riverside's objection is not answered: the CSV exports phone for every member, so "resolved by discussion" needs a record of what was decided, who agreed and why, and either the column removed or their dissent noted; block until then.
2. Who may export is nowhere decided: org_id comes from the request with no visible permission check, so anyone who can call the endpoint could take members' contact details, and the members themselves aren't in the room.
3. The people who rely on the nightly email aren't heard from: #212 asked for a spreadsheet, not for removal, and a hover-only button may not serve them (or touch and keyboard users), so ask them first or keep the report for now.
4. The voices in the numbers disagree: hours are added twice, so TOTAL is double, and status now matches billing but may differ from what coordinators see elsewhere; the one demo-org click checks neither.
