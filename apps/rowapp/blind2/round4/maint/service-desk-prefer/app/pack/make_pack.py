"""Pack generator (sample data and rules, not app code): an invented IT service desk for Alder & Finch Logistics.
Writes app.csv, dictionary.csv, rules.csv, computed.csv, views.csv, rows.csv. Every person and company is made up."""
import csv, os
HERE = os.path.dirname(os.path.abspath(__file__))

def w(name, header, rows):
    with open(os.path.join(HERE, name), "w", newline="", encoding="utf-8") as f:
        cw = csv.writer(f); cw.writerow(header); cw.writerows(rows)

# ---------------------------------------------------------------- app.csv
w("app.csv", ["key", "value"], [
    ("title", "Deskline"), ("subtitle", "IT service management"), ("entity_name", "Alder & Finch Logistics IT Service Desk (invented company)"),
    ("accent", "#1f5f8f"), ("today", "2026-12-04T12:00"),
    ("sla_p1", "4"), ("sla_p2", "24"), ("sla_p3", "72"), ("sla_p4", "120"),
    ("sites", "London|Dublin|Manchester|Leeds|Frankfurt|Singapore"),
    ("categories", "Hardware|Software|Network|Access|Other"),
    # T6: P1 resolution target 8h -> 4h for P1s opened (or raised to P1) on or after sla_p1_from
    ("sla_p1_before", "8"), ("sla_p1_from", "2027-03-01"),
    # T10: business calendars by caller country (times are stored on the UK clock; tz_X = hours ahead of it, winter time).
    # Holiday lists cover Dec 2026 to Dec 2027 and must be checked and extended each year.
    ("default_calendar", "UK"), ("bd_hours", "10"),   # T12: working hours in one business day of the default calendar
    ("cal_UK", "08:00-18:00"), ("tz_UK", "0"),
    ("hol_UK", "2026-12-25|2026-12-28|2027-01-01|2027-03-26|2027-03-29|2027-05-03|2027-05-31|2027-08-30|2027-12-27|2027-12-28"),
    ("cal_DE", "07:00-17:00"), ("tz_DE", "1"),
    ("hol_DE", "2026-12-25|2026-12-26|2027-01-01|2027-03-26|2027-03-29|2027-05-01|2027-05-06|2027-05-17|2027-10-03|2027-12-25|2027-12-26"),
    ("cal_SG", "09:00-18:00"), ("tz_SG", "8"),
    ("hol_SG", "2026-12-25|2027-01-01|2027-02-06|2027-02-08|2027-02-09|2027-03-26|2027-05-01|2027-05-20|2027-08-09|2027-12-25|2027-12-27")])   # T5: the short category list   # T2: standard CI locations for the asset import

# ---------------------------------------------------------------- dictionary.csv
STATUSES = "New|In progress|On hold|Resolved|Closed|Cancelled|Awaiting approval|Approved|Rejected|Draft|Scheduled|Implementing|Review|Rolled back|Investigating|Known error|Published|Retired|In service|Maintenance|In stock|Awaiting CAB|Info requested"
D = [  # attr, meaning, type, unit, allowed, blank_meaning, owner
 ("kind", "What sort of record this is", "code", "", "incident|request|change|problem|kb|ci|person|group|comment|slapause|dataconflict|subcategory|notice|approval_exception", "", "service desk"),
 ("name", "Short description or display name", "text", "", "", "", "service desk"),
 ("number", "Ticket or article number", "text", "", "", "", "service desk"),
 ("status", "Where a record stands in its workflow", "code", "", STATUSES, "", "service desk"),
 ("impact", "How many people or services are affected (1 high, 3 low)", "code", "", "1|2|3", "", "service desk"),
 ("urgency", "How fast it must be fixed (1 high, 3 low)", "code", "", "1|2|3", "", "service desk"),
 ("category", "Area of IT the record belongs to", "code", "", "Network|Hardware|Software|Access|Email|Security|Database|General|Other", "", "service desk"),   # legacy values stay so history still passes the gate
 ("description", "Longer description", "text", "", "", "no description", "requester"),
 ("requester", "Person who raised or is affected by the record", "text", "", "", "internal record", "service desk"),
 ("assigned_to", "Staff member working on it", "text", "", "", "unassigned", "resolver group"),
 ("assignment_group", "Team that owns the work", "text", "", "", "unassigned", "resolver group"),
 ("opened_at", "When the record was opened (local, YYYY-MM-DDTHH:MM)", "text", "", "", "", "service desk"),
 ("resolved_at", "When the work was finished", "text", "", "", "not resolved", "resolver group"),
 ("hold_reason", "Why the clock is paused", "code", "", "Awaiting customer|Awaiting vendor|Awaiting change|Awaiting parts", "not on hold", "resolver group"),
 ("resolution_code", "How it was resolved", "code", "", "Fixed|Workaround|No fault found|Duplicate|User error|Fulfilled|Withdrawn", "not resolved", "resolver group"),
 ("resolution_notes", "What was done", "text", "", "", "no notes yet", "resolver group"),
 ("reopen_reason", "Why a resolved record went back to work", "text", "", "", "never reopened", "service desk"),
 ("closed_by", "Staff member who closed the record", "text", "", "", "not closed", "service desk"),
 ("approval_required", "Whether a manager must approve before work starts", "code", "", "yes|no", "", "service desk"),
 ("approved_by", "Who approved it", "text", "", "", "not approved", "approver"),
 ("due", "Promised date", "date", "", "", "no due date", "service desk"),
 ("contact_type", "How the record arrived", "code", "", "Phone|Email|Portal|Walk-up|Monitoring", "", "service desk"),
 ("change_type", "Standard, Normal or Emergency change", "code", "", "Standard|Normal|Emergency", "", "change manager"),
 ("risk", "Risk of making the change", "code", "", "Low|Medium|High", "", "change manager"),
 ("plan", "Implementation plan", "text", "", "", "no plan yet", "change owner"),
 ("backout_plan", "How to undo the change", "text", "", "", "no back-out plan yet", "change owner"),
 ("planned_start", "Start of the change window", "date", "", "", "not scheduled", "change owner"),
 ("planned_end", "End of the change window", "date", "", "", "not scheduled", "change owner"),
 ("implementer", "Who carries the change out", "text", "", "", "not named", "change owner"),
 ("close_code", "Outcome of the change", "code", "", "Successful|Successful with issues|Failed", "not closed", "change owner"),
 ("close_notes", "Notes on the outcome", "text", "", "", "none yet", "change owner"),
 ("root_cause", "Underlying cause of a problem", "text", "", "", "unknown", "problem owner"),
 ("workaround", "A way to avoid the problem meanwhile", "text", "", "", "none yet", "problem owner"),
 ("permanent_fix", "The change that removes the cause", "text", "", "", "none yet", "problem owner"),
 ("body", "Article text or comment text", "text", "", "", "empty", "author"),
 ("author", "Who wrote the article", "text", "", "", "", "author"),
 ("reviewed_by", "Second person who reviewed the article", "text", "", "", "not reviewed", "author"),
 ("created_by", "Who wrote the comment", "text", "", "", "", "author"),
 ("visibility", "Who may see a comment", "code", "", "Public|Internal", "", "author"),
 ("role", "Job role", "code", "", "Employee|Service desk agent|Resolver|Manager|Change manager|Partner agent", "", "HR roster"),
 ("team", "Assignment group the person belongs to", "text", "", "", "not in a team", "HR roster"),
 ("email", "Work e-mail", "text", "", "", "", "HR roster"),
 ("location", "Office or site", "text", "", "", "", "HR roster"),
 ("ci_type", "Kind of configuration item", "code", "", "Server|Network|Application|Database|Printer|Laptop", "", "cmdb"),
 ("criticality", "Business criticality of a configuration item", "code", "", "Tier 1|Tier 2|Tier 3", "", "cmdb"),
 ("owner", "Person accountable for the configuration item", "text", "", "", "", "cmdb"),
 # T1: SLA pause periods (one slapause record per period, linked to its incident with a 'pauses' link)
 ("paused_from", "When an SLA pause started (YYYY-MM-DDTHH:MM)", "text", "", "", "", "service desk"),
 ("paused_to", "When an SLA pause ended", "text", "", "", "still paused", "service desk"),
 ("pause_reason", "Hold reason that paused the SLA clock", "text", "", "", "", "service desk"),
 # T2: asset spreadsheet fields and load conflicts
 ("asset_tag", "Procurement asset tag (e.g. A-10021)", "text", "", "", "no asset tag", "cmdb"),
 ("serial_number", "Manufacturer serial number", "text", "", "", "not recorded", "cmdb"),
 ("owner_email", "Owning team or person e-mail, as procurement records it", "text", "", "", "no owner recorded", "cmdb"),
 ("conflict_attr", "Field on which a feed and the stored record disagree", "text", "", "", "", "cmdb"),
 ("stored_value", "Value the record held when the disagreement was found", "text", "", "", "blank", "cmdb"),
 ("stored_source", "Where the stored value came from", "text", "", "", "unknown", "cmdb"),
 ("feed_value", "Value the feed proposed", "text", "", "", "blank", "cmdb"),
 ("feed_source", "Which feed proposed it", "text", "", "", "", "cmdb"),
 ("conflict_status", "Whether someone has decided the disagreement", "code", "", "Open|Kept stored value|Took feed value", "", "cmdb"),
 ("decided_by", "Who decided the disagreement", "text", "", "", "not decided", "cmdb"),
 ("decided_at", "When the disagreement was decided", "text", "", "", "not decided", "cmdb"),
 # T5: two-level categories
 ("subcategory", "Second level under the category (see the subcategory records)", "text", "", "", "", "service desk"),
 ("category_legacy", "The single-level category the record had before the two-level split", "text", "", "", "", "service desk"),
 ("parent_category", "Category a subcategory belongs to", "text", "", "", "", "service desk"),
 # T7: catalogue items, line managers, manager approval and notices
 ("catalog_item", "Service catalogue item a request was raised from", "code", "", "Application Access|Hardware|Software|Network|General", "not a catalogue item", "service desk"),
 ("requested_for", "Person who will receive what is requested, when raised on their behalf", "text", "", "", "the requester", "service desk"),
 ("manager", "Line manager (person record)", "text", "", "", "no line manager recorded", "HR roster"),
 ("rejected_by", "Who rejected the request", "text", "", "", "not rejected", "approver"),
 ("rejection_reason", "Why the request was rejected", "text", "", "", "not rejected", "approver"),
 ("notice_to", "Person a notification was sent to", "text", "", "", "", "service desk"),
 ("notice_type", "What a notification is about", "code", "", "Approval request|Approval reminder|Rejected|Approved", "", "service desk"),
 ("sent_at", "When the notification was sent", "text", "", "", "", "service desk"),
 # T9: approval exceptions
 ("approval_exception", "Approval exception that applies (on a person: their exception; on a request: the one used)", "text", "", "", "none", "service desk"),
 ("exc_for", "Person an approval exception is for", "text", "", "", "", "service desk"),
 ("exc_scope", "Catalogue item the exception covers", "text", "", "", "", "service desk"),
 ("exc_from", "First day the exception applies", "date", "", "", "", "service desk"),
 ("exc_to", "Last day the exception applies", "date", "", "", "", "service desk"),
 ("exc_reason", "Why the exception was granted", "text", "", "", "", "service desk"),
 ("authorised_by", "Who authorised the exception, and how", "text", "", "", "", "service desk"),
 # T10
 ("country", "Country whose business calendar applies to this person's tickets", "code", "", "UK|DE|SG", "not recorded (default calendar)", "HR roster"),
 # T11: "Close code" split into how it was fixed and why it happened
 ("resolution_method", "How the incident was fixed", "code", "", "Rebooted|Reinstalled software|Reconfigured|Replaced hardware|Applied patch|Workaround applied|Password reset|Access granted|User guidance|No fault found|Duplicate|Other", "not recorded", "resolver group"),
 ("root_cause_code", "Underlying cause of the incident", "code", "", "Faulty patch|Capacity|Hardware failure|Configuration error|Software defect|User error|Third-party outage|Network fault|Unknown", "not recorded", "problem owner"),
 ("close_code_review", "Whether the old close code still needs sorting into method or cause", "code", "", "Needs review|Reviewed", "nothing to review", "service desk"),
 ("close_code_reviewed_by", "Team lead who sorted the old close code", "text", "", "", "not reviewed", "service desk"),
 # T12: emergency path and post-implementation review
 ("can_approve_emergency", "On the on-call emergency change approver rota", "code", "", "yes|no", "not an emergency approver", "change manager"),
 ("emergency_approved_by", "On-call approver who authorised an emergency change (may be by phone)", "text", "", "", "not authorised", "change manager"),
 ("emergency_authorised_at", "When and how the emergency approver authorised it", "text", "", "", "not authorised", "change manager"),
 ("implemented_at", "When implementation finished", "text", "", "", "not implemented", "change owner"),
 ("pir_outcome", "CAB post-implementation review: was the emergency justified", "code", "", "Justified|Not justified", "not reviewed", "change manager"),
 ("pir_comment", "CAB comment on the post-implementation review", "text", "", "", "not reviewed", "change manager"),
 ("pir_by", "CAB member who recorded the review", "text", "", "", "not reviewed", "change manager"),
 ("pir_at", "When the review was recorded", "text", "", "", "not reviewed", "change manager"),
 # T3: Change Advisory Board
 ("cab_member", "Sits on the Change Advisory Board", "code", "", "yes|no", "not on the CAB", "change manager"),
 ("cab_decision", "Latest CAB decision on a change", "code", "", "Approved|Rejected|Questions", "no CAB decision", "change manager"),
 ("cab_by", "CAB member who made the latest decision", "text", "", "", "no CAB decision", "change manager"),
 ("cab_question", "Question CAB sent back to the requester", "text", "", "", "no question", "change manager"),
]
w("dictionary.csv", ["attr", "meaning", "type", "unit", "allowed", "blank_meaning", "owner"], D)

# ---------------------------------------------------------------- rules.csv
R = []
def path(frm, to, req="", msg=""): R.append(("status", frm, to, req, msg, ""))
def guard(frm, to, req, msg): R.append(("status", frm, to, req, msg, "guard"))
IR = "kind == 'incident' or kind == 'request'"
for kd, st in (("incident", "New"), ("request", "New"), ("change", "Draft"), ("problem", "Investigating"), ("kb", "Draft"), ("ci", "In service")):
    path("(new)", st, "kind == '%s'" % kd + (" and get(me(), 'role') != 'Partner agent'" if kd == "ci" else ""), "a new %s starts as %s" % (kd, st))   # T4: partners can't create CIs
path("New", "In progress", IR); path("New", "Cancelled", IR); path("New", "Awaiting approval", "kind == 'request'")
path("Awaiting approval", "Approved", "kind == 'request'"); path("Awaiting approval", "Rejected", "kind == 'request'")
path("Rejected", "Closed", "kind == 'request'"); path("Approved", "In progress", "kind == 'request'")
path("In progress", "On hold", IR); path("On hold", "In progress", IR); path("In progress", "Resolved", IR)
path("In progress", "Cancelled", IR); path("Resolved", "In progress", IR); path("Resolved", "Closed", IR + " or kind == 'problem'")
path("Draft", "Awaiting approval", "kind == 'change'"); path("Awaiting approval", "Draft", "kind == 'change'")
path("Awaiting approval", "Scheduled", "kind == 'change'"); path("Scheduled", "Implementing", "kind == 'change'")
path("Scheduled", "Cancelled", "kind == 'change'"); path("Draft", "Cancelled", "kind == 'change'")
path("Implementing", "Review", "kind == 'change'"); path("Implementing", "Rolled back", "kind == 'change'"); path("Review", "Closed", "kind == 'change'")
path("Investigating", "Known error", "kind == 'problem'"); path("Known error", "Resolved", "kind == 'problem'")
path("Investigating", "Resolved", "kind == 'problem'"); path("Resolved", "Investigating", "kind == 'problem'")
path("Draft", "Published", "kind == 'kb'"); path("Published", "Retired", "kind == 'kb'"); path("Published", "Draft", "kind == 'kb'")
path("(new)", "In stock", "kind == 'ci' and get(me(), 'role') != 'Partner agent'", "a new ci can start In stock"); path("In stock", "In service", "kind == 'ci'"); path("In service", "In stock", "kind == 'ci'")   # T2
path("In service", "Maintenance", "kind == 'ci'"); path("Maintenance", "In service", "kind == 'ci'")
path("In service", "Retired", "kind == 'ci'"); path("Maintenance", "Retired", "kind == 'ci'")
# guards
guard("New", "In progress", "(kind != 'incident' and kind != 'request') or (assigned_to != '' and assignment_group != '')", "assign an agent and a group before work starts")
guard("New", "In progress", "kind != 'request' or approval_required != 'yes'", "this request needs a manager's approval first")
guard("New", "Awaiting approval", "approval_required == 'yes'", "only requests flagged as needing approval go to approval")
guard("Awaiting approval", "Approved", "approved_by != '' and approved_by != requester", "an approver is needed, and it can't be the requester")
R.append(("status", "Awaiting approval", "Approved", "get(approved_by, 'role') == 'Manager' or get(approved_by, 'role') == 'Change manager'", "only a manager can approve a request", "guard", "", "2026-12-04T12:00Z"))   # T7: replaced below
guard("In progress", "On hold", "hold_reason != ''", "say why it is on hold")
R.append(("status", "In progress", "Resolved", "resolution_code != '' and resolution_notes != ''", "record a resolution code and resolution notes", "guard", "", "2026-12-04T12:00Z"))   # T11: replaced below
guard("In progress", "Resolved", "kind != 'incident' or priority != 'P1' or problem != ''", "a P1 incident must be linked to a problem record before it is resolved")
guard("Resolved", "In progress", "reopen_reason != ''", "reopening needs a reason")
guard("Resolved", "Closed", "closed_by != '' and get(closed_by, 'role') != 'Employee'", "someone on staff has to close it")
guard("Resolved", "Closed", "kind != 'incident' or get(closed_by, 'team') == 'group:service-desk' or get(closed_by, 'role') == 'Manager'", "only the service desk or a manager closes incidents")
guard("Draft", "Awaiting approval", "kind != 'change' or (change_type != '' and risk != '' and plan != '' and backout_plan != '' and planned_start != '' and planned_end != '')", "a change needs a type, risk, plan, back-out plan and a window")
guard("Draft", "Awaiting approval", "kind != 'change' or days(planned_start, planned_end) >= 0", "the window ends before it starts")
guard("Draft", "Awaiting approval", "kind != 'change' or ci != ''", "name the affected configuration item")
guard("Draft", "Awaiting approval", "kind != 'change' or change_type != 'Standard' or risk == 'Low'", "a standard change must be low risk")
guard("Awaiting approval", "Scheduled", "approved_by != '' and approved_by != requester", "an approver is needed, and it can't be the requester")
guard("Awaiting approval", "Scheduled", "get(approved_by, 'role') == 'Change manager' or (get(approved_by, 'role') == 'Manager' and risk != 'High')", "a high-risk change needs the change manager")
guard("Awaiting approval", "Scheduled", "ci_tier != 'Tier 1' or get(approved_by, 'role') == 'Change manager'", "a change to a Tier 1 service needs the change manager")
guard("Scheduled", "Implementing", "implementer != ''", "name the implementer first")
guard("Scheduled", "Implementing", "change_type == 'Emergency' or days(planned_start, today()) >= 0", "the change window has not opened yet")
guard("Implementing", "Rolled back", "close_notes != ''", "say why it was rolled back")
guard("Review", "Closed", "close_code != ''", "record how the change went")
guard("Investigating", "Known error", "root_cause != '' and workaround != ''", "a known error needs a root cause and a workaround")
guard("Known error", "Resolved", "permanent_fix != '' and linked_open == 0", "needs a permanent fix, and every linked incident must be resolved")
guard("Investigating", "Resolved", "root_cause != '' and permanent_fix != '' and linked_open == 0", "needs a root cause, a permanent fix, and every linked incident resolved")
guard("Draft", "Published", "kind != 'kb' or (body != '' and reviewed_by != '' and reviewed_by != author)", "a second person must review the article before it is published")
guard("In service", "Retired", "open_tickets == 0", "close the tickets that affect it before retiring it")
guard("Maintenance", "Retired", "open_tickets == 0", "close the tickets that affect it before retiring it")
R.append(("assigned_to", "*", "*", "", "", ""))
R.append(("assigned_to", "*", "*", "is_open == 1", "a closed ticket can't be reassigned", "guard"))
R.append(("assigned_to", "*", "*", "assigned_to == '' or get(assigned_to, 'role') != 'Employee'", "an employee can't be assigned work", "guard"))
R.append(("assigned_to", "*", "*", "assigned_to == '' or assignment_group == '' or get(assigned_to, 'team') == assignment_group", "the assignee must belong to the assignment group", "guard"))
for a in ("impact", "urgency"):
    R.append((a, "*", "*", "", "", ""))
    R.append((a, "*", "*", "is_open == 1", "a closed ticket can't be re-prioritised", "guard"))
# ---- post go-live rules carry effective_from, so the go-live history is still judged by the rules of its day
EFF = "2026-12-04T12:00Z"
def pathE(frm, to, req="", msg="", eff=EFF): R.append(("status", frm, to, req, msg, "", eff, ""))
def guardE(frm, to, req, msg, eff=EFF, attr="status"): R.append((attr, frm, to, req, msg, "guard", eff, ""))
# T3: Normal changes to Tier 1 (High criticality) CIs need CAB approval after the team lead's approval
CH = "kind == 'change'"
pathE("Awaiting approval", "Awaiting CAB", CH); pathE("Awaiting CAB", "Scheduled", CH); pathE("Awaiting CAB", "Rejected", CH)
pathE("Awaiting CAB", "Info requested", CH); pathE("Info requested", "Awaiting CAB", CH); pathE("Info requested", "Cancelled", CH)
guardE("Awaiting approval", "Awaiting CAB", "needs_cab == 1", "only Normal changes to a High-criticality (Tier 1) CI go to CAB")
guardE("Awaiting approval", "Awaiting CAB", "approved_by != '' and approved_by != requester and (get(approved_by, 'role') == 'Manager' or get(approved_by, 'role') == 'Change manager')", "the team lead (a manager, not the requester) approves before CAB")
guardE("Awaiting approval", "Scheduled", "kind != 'change' or needs_cab == 0", "a Normal change to a High-criticality (Tier 1) CI needs CAB approval: send it to CAB")
for to, dec, extra, msg in (("Scheduled", "Approved", "", "only a CAB member can approve it for scheduling"),
                            ("Rejected", "Rejected", "", "only a CAB member can reject it"),
                            ("Info requested", "Questions", " and cab_question != ''", "a CAB member must write the question")):
    guardE("Awaiting CAB", to, "get(cab_by, 'cab_member') == 'yes' and cab_by != requester and cab_decision == '%s'%s" % (dec, extra), msg)
# T4: partner (managed-service) agents: only Partner Desktop tickets, no changes or approvals, CMDB read-only
PARTNER = "get(me(), 'role') == 'Partner agent'"
guardE("*", "*", "not (%s) or ((kind == 'incident' or kind == 'request') and assignment_group == 'group:partner-desktop')" % PARTNER,
       "partner agents can only work on Partner Desktop incidents and requests")
for a in ("assignment_group", "assigned_to"):
    guardE("*", "*", "not (%s) or assignment_group == 'group:partner-desktop'" % PARTNER, "partner agents can only work on Partner Desktop tickets", attr=a)
for a in ("name", "location", "criticality", "ci_type", "owner", "asset_tag", "serial_number", "owner_email"):
    R.append((a, "*", "*", "", "", "", EFF, ""))
    guardE("*", "*", "kind != 'ci' or not (%s)" % PARTNER, "partner agents can view configuration items but not edit them", attr=a)
R.append(("assignment_group", "*", "*", "", "", "", EFF, ""))
# T5: only the five categories from now on; an incident needs a subcategory that belongs to its category
FIVE = "(category == 'Hardware' or category == 'Software' or category == 'Network' or category == 'Access' or category == 'Other')"
PAIR = "get(concat('subcat:', category, '/', subcategory), 'parent_category') == category"
CATOK = "%s and (kind != 'incident' or %s)" % (FIVE, PAIR)
CATMSG = "choose one of Hardware, Software, Network, Access or Other, and (for incidents) a subcategory of it"
R.append(("category", "(new)", "*", CATOK, CATMSG, "", EFF, "")); R.append(("category", "*", "*", "", "", "", EFF, ""))
guardE("*", "*", CATOK, CATMSG, attr="category")
R.append(("subcategory", "(new)", "*", PAIR, "the subcategory must belong to the category", "", EFF, "")); R.append(("subcategory", "*", "*", "", "", "", EFF, ""))
guardE("*", "*", PAIR, "the subcategory must belong to the category", attr="subcategory")
guardE("(new)", "New", "kind != 'incident' or (category != '' and subcategory != '')", "an incident needs a category and a subcategory")
# T7: Application Access requests need the line manager of the person getting access
APPACC = "catalog_item == 'Application Access'"
guardE("Awaiting approval", "Approved", "kind != 'request' or (%s and approved_by == line_manager) or (not (%s) and (get(approved_by, 'role') == 'Manager' or get(approved_by, 'role') == 'Change manager'))" % (APPACC, APPACC),
       "only a manager can approve a request (for Application Access: only the line manager of the person getting access)")
guardE("Awaiting approval", "Rejected", "kind != 'request' or rejection_reason != ''", "give a reason for the rejection")
guardE("Awaiting approval", "Rejected", "kind != 'request' or not (%s) or rejected_by == line_manager" % APPACC, "only the line manager of the person getting access can reject it")
guardE("New", "In progress", "kind != 'request' or not (%s) or approved_by != '' or exc_active == 1" % APPACC, "an Application Access request needs the line manager's approval first")
pathE("(new)", "Awaiting approval", "kind == 'request' and %s and approval_required == 'yes'" % APPACC, "an Application Access request starts awaiting manager approval")
# T11: resolving needs notes, plus a resolution method on incidents (a code on requests); root cause when linked to a problem
guardE("In progress", "Resolved", "resolution_notes != '' and ((kind == 'incident' and resolution_method != '') or (kind != 'incident' and resolution_code != ''))", "record a resolution method (requests: a resolution code) and resolution notes")
guardE("In progress", "Resolved", "kind != 'incident' or problem == '' or root_cause_code != ''", "an incident linked to a problem needs a root cause")
R.append(("close_code_review", "*", "*", "", "", "", EFF, ""))
guardE("Needs review", "Reviewed", "get(me(), 'role') == 'Manager' and (resolution_method != '' or root_cause_code != '')", "a team lead (manager) sorts it, choosing a method or a root cause", attr="close_code_review")
# T12: emergency changes go straight to Implementing on the on-call approver's word; CAB reviews afterwards
EM = "kind == 'change' and change_type == 'Emergency'"
pathE("Draft", "Implementing", EM); pathE("Awaiting approval", "Implementing", EM)
for frm in ("Draft", "Awaiting approval"):
    guardE(frm, "Implementing", "get(emergency_approved_by, 'can_approve_emergency') == 'yes' and emergency_approved_by != requester", "record the on-call emergency approver who authorised it (not the requester)")
    guardE(frm, "Implementing", "implementer != '' and ci != '' and plan != ''", "name the implementer, the affected CI and the plan")
guardE("Review", "Closed", "kind != 'change' or pir_required == 0 or (pir_outcome != '' and pir_comment != '')", "an emergency change can't close until CAB records its post-implementation review")
for a in ("pir_outcome", "pir_comment"):
    R.append((a, "*", "*", "", "", "", EFF, ""))
    guardE("*", "*", "get(pir_by, 'cab_member') == 'yes' and pir_by == me() and implemented_at != ''", "only a CAB member records the review, after implementation", attr=a)
R = [tuple(r) + ("",) * (8 - len(r)) for r in R]
w("rules.csv", ["attr", "from", "to", "requires", "message", "mode", "effective_from", "effective_to"], R)

# ---------------------------------------------------------------- computed.csv
C = []
def comp(kind, name, label, expr): C.append((kind, name, label, expr))
for k in ("incident", "request", "change", "problem"):
    closed = {"incident": "status == 'Resolved' or status == 'Closed' or status == 'Cancelled'",
              "request": "status == 'Resolved' or status == 'Closed' or status == 'Cancelled' or status == 'Rejected'",
              "change": "status == 'Closed' or status == 'Cancelled' or status == 'Rolled back' or status == 'Rejected'",
              "problem": "status == 'Resolved' or status == 'Closed'"}[k]
    comp(k, "is_open", "Open", "iff(%s, 0, 1)" % closed)
comp("incident", "pscore", "Priority score", "num(impact) + num(urgency)")
comp("incident", "priority", "Priority", "iff(pscore <= 2, 'P1', iff(pscore == 3, 'P2', iff(pscore == 4, 'P3', 'P4')))")
# T10: the caller's country picks the calendar; P1 runs 24x7 everywhere
comp("incident", "calendar", "SLA calendar", "iff(priority == 'P1', '24x7', coalesce(get(requester, 'country'), cfg('default_calendar')))")
comp("slapause", "pause_hours", "Paused (hours)", "bhours(paused_from, iff(paused_to == '', today(), paused_to), get(out('pauses'), 'calendar'))")   # T1, T10: before incidents sum it
# T6: the P1 target depends on when the incident became P1: the later of opened_at and the last impact/urgency change
comp("incident", "priority_since", "Priority set at", "iff(since('impact') > since('urgency'), since('impact'), since('urgency'))")
comp("incident", "sla_policy_at", "SLA policy date", "iff(priority_since > opened_at, priority_since, opened_at)")
comp("incident", "sla_hours", "SLA hours", "iff(priority == 'P1', iff(sla_policy_at >= cfg('sla_p1_from'), param('sla_p1'), param('sla_p1_before')), iff(priority == 'P2', param('sla_p2'), iff(priority == 'P3', param('sla_p3'), param('sla_p4'))))")
comp("incident", "age_hours", "Age (hours)", "iff(is_open == 1, hours(opened_at, today()), hours(opened_at, coalesce(resolved_at, today())))")
# T1: only "Awaiting customer" (the caller) pauses the clock; paused time is summed from slapause records
comp("incident", "paused_hours", "Paused (hours)", "sum_in('pauses', 'pause_hours')")
comp("incident", "sla_elapsed", "SLA time used (hours)", "bhours(opened_at, iff(is_open == 1, today(), coalesce(resolved_at, today())), calendar) - paused_hours")
comp("incident", "sla_remaining", "SLA time left (hours)", "sla_hours - sla_elapsed")
comp("incident", "sla_due", "Resolution due", "baddhours(opened_at, sla_hours + paused_hours, calendar)")   # T8, T10
comp("incident", "sla_state", "SLA", "iff(status == 'On hold' and hold_reason == 'Awaiting customer', 'Paused', iff(sla_elapsed > sla_hours, 'Breached', iff(is_open == 1 and sla_elapsed > sla_hours * 0.75, 'At risk', iff(is_open == 1, 'On track', 'Met'))))")
comp("incident", "unassigned", "Unassigned", "iff(is_open == 1 and assigned_to == '', 1, 0)")
comp("incident", "problem", "Problem", "out('child_of')")
comp("request", "beneficiary", "Access for", "coalesce(requested_for, requester)")   # T7
comp("request", "line_manager", "Approver (line manager)", "get(beneficiary, 'manager')")
# T9: an approval exception applies when it is linked to the person getting access, covers the item, and the request was opened in its window
comp("request", "exc", "Exception", "get(beneficiary, 'approval_exception')")
comp("request", "exc_active", "Exception applies", "iff(exc != '' and get(exc, 'exc_scope') == catalog_item and days(get(exc, 'exc_from'), opened_at) >= 0 and days(opened_at, get(exc, 'exc_to')) >= 0, 1, 0)")
comp("approval_exception", "exc_state", "State", "iff(days(exc_from, today()) < 0, 'Not started', iff(days(today(), exc_to) < 0, 'Expired', 'Active'))")
comp("request", "overdue", "Overdue", "iff(is_open == 1 and due != '' and days(due, today()) > 0, 'Overdue', '')")
comp("request", "unassigned", "Unassigned", "iff(is_open == 1 and status != 'Awaiting approval' and assigned_to == '', 1, 0)")
for k in ("incident", "request", "change"):
    comp(k, "ci", "Configuration item", "out('affects')")
    comp(k, "ci_name", "Configuration item", "get(ci, 'name')")
    comp(k, "ci_tier", "Tier", "get(ci, 'criticality')")
for k in ("incident", "request", "change", "problem"):
    comp(k, "requester_name", "Requester", "get(requester, 'name')")
    comp(k, "assignee_name", "Assigned to", "get(assigned_to, 'name')")
    comp(k, "group_name", "Group", "get(assignment_group, 'name')")
comp("change", "needs_cab", "Needs CAB", "iff(change_type == 'Normal' and ci_tier == 'Tier 1', 1, 0)")   # T3
# T12: post-implementation review, due 2 business days (default calendar) after implementation
comp("change", "emergency_path", "Emergency path", "iff(change_type == 'Emergency' and emergency_approved_by != '', 1, 0)")
comp("change", "pir_required", "PIR required", "iff(change_type == 'Emergency' and implemented_at != '', 1, 0)")
comp("change", "pir_due", "PIR due", "iff(pir_required == 1, baddhours(implemented_at, 2 * (num(param('bd_hours'))), cfg('default_calendar')), '')")
comp("change", "pir_state", "PIR", "iff(pir_required == 0, '', iff(pir_outcome != '', concat('Reviewed: ', pir_outcome), iff(today() > pir_due, 'Post-implementation review overdue', 'Post-implementation review due')))")
comp("change", "window_days", "Window (days)", "iff(planned_start != '' and planned_end != '', days(planned_start, planned_end) + 1, 0)")
comp("problem", "linked", "Linked incidents", "incoming('child_of')")
comp("problem", "linked_open", "Open linked incidents", "sum_in('child_of', 'is_open')")
comp("ci", "open_tickets", "Open tickets", "sum_in('affects', 'is_open')")
comp("ci", "ticket_count", "All tickets", "incoming('affects')")
comp("ci", "owner_name", "Owner", "get(owner, 'name')")
comp("kb", "author_name", "Author", "get(author, 'name')")
w("computed.csv", ["kind", "name", "label", "expr"], C)

# ---------------------------------------------------------------- views.csv
V = []
def view(i, label, kd, filt, sort): V.append((i, label, "table", kd, "", "", filt, sort, ""))
view("all", "All incidents", "incident", "", "number")
view("open", "Open", "incident", "is_open == 1", "number")
view("mine", "Assigned to me", "incident", "assigned_to == me() and is_open == 1", "number")
view("unassigned", "Unassigned", "incident", "unassigned == 1", "number")
view("p12", "P1 and P2 open", "incident", "is_open == 1 and (priority == 'P1' or priority == 'P2')", "priority")
view("breached", "SLA breached", "incident", "sla_state == 'Breached' and is_open == 1", "number")
view("hold", "On hold", "incident", "status == 'On hold'", "number")
view("toclose", "Resolved, awaiting close", "incident", "status == 'Resolved'", "number")
view("ccreview", "Close code: needs review", "incident", "close_code_review == 'Needs review'", "number")   # T11
view("rall", "All requests", "request", "", "number")
view("rappr", "Awaiting approval", "request", "status == 'Awaiting approval'", "number")
view("rover", "Overdue", "request", "overdue != ''", "number")
view("rmine", "Assigned to me", "request", "assigned_to == me() and is_open == 1", "number")
view("call", "All changes", "change", "", "number")
view("cappr", "Awaiting approval", "change", "status == 'Awaiting approval'", "number")
view("csched", "Scheduled and running", "change", "status == 'Scheduled' or status == 'Implementing'", "planned_start")
view("cemerg", "Emergency changes", "change", "change_type == 'Emergency'", "number")
view("cpir", "Overdue reviews", "change", "pir_state == 'Post-implementation review overdue'", "number")   # T12
view("pall", "All problems", "problem", "", "number")
view("popen", "Open problems", "problem", "is_open == 1", "number")
view("pknown", "Known errors", "problem", "status == 'Known error'", "number")
view("kall", "All articles", "kb", "", "number")
view("kpub", "Published", "kb", "status == 'Published'", "number")
view("kdraft", "Drafts", "kb", "status == 'Draft'", "number")
view("xall", "All configuration items", "ci", "", "name")
view("xtier1", "Tier 1", "ci", "criticality == 'Tier 1'", "name")
view("xbusy", "With open tickets", "ci", "open_tickets > 0", "name")
w("views.csv", ["id", "label", "kind", "entity_kind", "group_by", "columns", "filter", "sort", "extra"], V)

# ================================================================ rows.csv (sample data)
SLOTS = ["2026-11-16T08:00", "2026-11-19T09:30", "2026-11-23T10:00", "2026-11-25T14:00", "2026-11-27T09:00", "2026-11-30T09:15",
         "2026-12-01T10:00", "2026-12-02T09:00", "2026-12-02T15:30", "2026-12-03T10:00", "2026-12-03T16:00", "2026-12-04T09:30",
         "2026-12-04T11:30"]
rows = []
def add(slot, ent, attr, value, source="Service desk console", origin="observed"):
    rows.append(["b%02d" % slot, SLOTS[slot], ent, attr, value, source, origin, ""])
def fields(slot, ent, source, **kv):
    for a, v in kv.items():
        add(slot, ent, a, v, source)
def edge(slot, eid, frm, kd, to, source):
    for a, v in (("from", frm), ("kind", kd), ("to", to), ("rule", "set by " + source)):
        add(slot, "edge:" + eid, a, v, source)
def opened(slot, i):  # a few minutes before the batch that recorded it
    h, m = int(SLOTS[slot][11:13]), int(SLOTS[slot][14:16])
    t = h * 60 + m - (7 + (i * 13) % 40)
    return SLOTS[slot][:11] + "%02d:%02d" % (t // 60, t % 60)
def stamp(slot): return SLOTS[slot][:16]

GROUPS = {"service-desk": "Service Desk", "network-ops": "Network Operations", "infrastructure": "Infrastructure",
          "applications": "Applications", "security": "Security Operations"}
for g, n in GROUPS.items():
    fields(0, "group:" + g, "HR roster", kind="group", name=n)
P = {  # id: (name, role, team, location)
 "helena": ("Helena Voss", "Employee", "", "Head office"), "omar": ("Omar Haddad", "Employee", "", "Dock 4 warehouse"),
 "linnea": ("Linnea Ostrom", "Employee", "", "Head office"), "kofi": ("Kofi Mensah", "Employee", "", "Dock 4 warehouse"),
 "tara": ("Tara Whitcombe", "Employee", "", "Dispatch hub"), "rafael": ("Rafael Quintero", "Employee", "", "Dispatch hub"),
 "meiling": ("Mei-Ling Zhou", "Employee", "", "Head office"), "declan": ("Declan O'Rourke", "Employee", "", "Head office"),
 "jonah": ("Jonah Pruitt", "Service desk agent", "group:service-desk", "Head office"),
 "sasha": ("Sasha Lindqvist", "Service desk agent", "group:service-desk", "Head office"),
 "imani": ("Imani Okoro", "Resolver", "group:network-ops", "Head office"), "viktor": ("Viktor Hale", "Resolver", "group:network-ops", "Dock 4 warehouse"),
 "bea": ("Bea Castellano", "Resolver", "group:infrastructure", "Head office"), "noor": ("Noor Aziz", "Resolver", "group:infrastructure", "Head office"),
 "felix": ("Felix Armitage", "Resolver", "group:applications", "Head office"), "greta": ("Greta Solheim", "Resolver", "group:applications", "Head office"),
 "dmitri": ("Dmitri Vance", "Resolver", "group:security", "Head office"),
 "rosalind": ("Rosalind Teague", "Manager", "group:service-desk", "Head office"),
 "anselm": ("Anselm Brandt", "Change manager", "group:infrastructure", "Head office")}
for pid, (n, role, team, loc) in P.items():
    fields(0, "person:" + pid, "HR roster", kind="person", name=n, role=role, team=team, email=pid + "@alderfinch.example", location=loc)
CI = [("mail-gw", "Mail gateway mx1", "Server", "Tier 1", "bea"), ("erp-prod", "Ledger ERP (production)", "Application", "Tier 1", "felix"),
      ("erp-db", "Ledger ERP database", "Database", "Tier 1", "noor"), ("vpn-edge", "VPN concentrator", "Network", "Tier 1", "imani"),
      ("core-sw-a", "Core switch A (Dock 4)", "Network", "Tier 1", "viktor"), ("wifi-hq", "Head office wireless controller", "Network", "Tier 2", "imani"),
      ("file-srv", "Shared file server FS02", "Server", "Tier 2", "bea"), ("hr-portal", "People portal", "Application", "Tier 2", "greta"),
      ("crm", "Customer desk app", "Application", "Tier 2", "greta"), ("print-fl2", "Floor 2 printer cluster", "Printer", "Tier 3", "jonah"),
      ("print-wh", "Warehouse label printers", "Printer", "Tier 3", "jonah"), ("laptops", "Loaner laptop pool", "Laptop", "Tier 3", "sasha"),
      ("wms", "Warehouse scanning app", "Application", "Tier 1", "felix"), ("sso", "Single sign-on service", "Application", "Tier 1", "dmitri"),
      ("backup", "Nightly backup appliance", "Server", "Tier 2", "noor"), ("vdi", "Virtual desktop farm", "Server", "Tier 2", "bea")]
for cid, n, t, tier, owner in CI:
    fields(0, "ci:" + cid, "CMDB discovery", kind="ci", name=n, ci_type=t, criticality=tier, owner="person:" + owner, status="In service")

GROUP_OF = {"Network": "network-ops", "Hardware": "service-desk", "Software": "applications", "Access": "service-desk", "Email": "infrastructure",
            "Security": "security", "Database": "infrastructure", "General": "service-desk"}
PEOPLE_OF = {"service-desk": ["jonah", "sasha"], "network-ops": ["imani", "viktor"], "infrastructure": ["bea", "noor"],
             "applications": ["felix", "greta"], "security": ["dmitri"]}
EMP = ["helena", "omar", "linnea", "kofi", "tara", "rafael", "meiling", "declan"]
def assignee(cat, i):
    g = GROUP_OF[cat]; return g, PEOPLE_OF[g][i % len(PEOPLE_OF[g])]

# --- problems (created with the first linked incident)
PROB = {  # key: (slot, name, owner group, cat)
 "101": (1, "Recurring VPN session drops", "network-ops", "Network"), "102": (3, "Month-end ERP slowness and database timeouts", "infrastructure", "Database"),
 "103": (2, "Single sign-on password reset loop", "applications", "Access"), "104": (5, "Scanner app loses connection when roaming between access points", "network-ops", "Network")}
for k, (s, n, g, cat) in PROB.items():
    pid = "problem:PRB000" + k; o = PEOPLE_OF[g][0]
    fields(s, pid, "Problem board", kind="problem", name=n, number="PRB000" + k, status="Investigating", category=cat, opened_at=opened(s, int(k)),
           description="Raised from linked incidents.", assigned_to="person:" + o, assignment_group="group:" + g, requester="", root_cause="", workaround="",
           permanent_fix="", closed_by="")
fields(6, "problem:PRB000101", "Problem board", root_cause="Session timer on the VPN concentrator resets under load balancing failover.",
       workaround="Connect to the secondary gateway vpn2 until firmware 7.2 is installed.", status="Known error")
fields(5, "problem:PRB000103", "Problem board", root_cause="SSO session cache not cleared after password change.",
       workaround="Ask the user to clear browser cookies, then retry.", status="Known error")
fields(12, "problem:PRB000103", "Problem board", permanent_fix="Cache invalidation on password change, shipped in SSO 4.3.", status="Resolved")

INC = [  # s0, plan, name, cat, ci, impact, urgency, problem
 (2, "closed", "Cannot send email to external recipients", "Email", "mail-gw", 2, 2, ""),
 (1, "prog", "VPN drops every 20 minutes for remote staff", "Network", "vpn-edge", 1, 2, "101"),
 (3, "prog", "Ledger ERP slow when posting journals", "Software", "erp-prod", 2, 2, "102"),
 (6, "res", "Warehouse scanners cannot reach the scanning app", "Software", "wms", 1, 1, "104"),
 (4, "closed", "Floor 2 printer jams on duplex jobs", "Hardware", "print-fl2", 3, 3, ""),
 (2, "closed", "Password reset loop on single sign-on", "Access", "sso", 2, 1, "103"),
 (7, "prog", "Shared drive S: shows read-only", "Software", "file-srv", 2, 3, ""),
 (9, "new", "Wi-Fi unavailable in Meeting Room B", "Network", "wifi-hq", 3, 2, ""),
 (5, "hold", "People portal returns error 500 when submitting leave", "Software", "hr-portal", 2, 2, ""),
 (10, "new", "Loaner laptop will not boot after update", "Hardware", "laptops", 3, 2, ""),
 (6, "prog", "Backup job failed two nights running", "Software", "backup", 2, 2, ""),
 (10, "prog", "Suspicious login alerts for a finance mailbox", "Security", "mail-gw", 1, 1, ""),
 (8, "prog", "Core switch A uplink port errors", "Network", "core-sw-a", 1, 2, ""),
 (9, "res", "Virtual desktop shows black screen on connect", "Software", "vdi", 2, 2, ""),
 (10, "prog", "Label printer prints blank labels", "Hardware", "print-wh", 2, 2, ""),
 (4, "closed", "Customer desk app crashes on search", "Software", "crm", 2, 3, ""),
 (3, "closed", "Cannot map network drive from home", "Network", "vpn-edge", 3, 3, "101"),
 (8, "prog", "Database connection timeouts during month-end report", "Database", "erp-db", 1, 2, "102"),
 (11, "new", "Badge reader integration error in people portal", "Software", "hr-portal", 3, 3, ""),
 (7, "res", "Second monitor not detected on docking station", "Hardware", "laptops", 3, 3, ""),
 (9, "res", "MFA codes not arriving by SMS", "Access", "sso", 2, 2, "103"),
 (5, "closed", "Calendar invites show the wrong time zone", "Email", "mail-gw", 3, 2, ""),
 (10, "new", "Shared drive quota exceeded for Finance", "Software", "file-srv", 3, 3, ""),
 (7, "hold", "Intermittent packet loss to cloud ERP", "Network", "core-sw-a", 2, 2, "102"),
 (8, "res", "Phishing e-mail reported by three staff", "Security", "mail-gw", 2, 1, ""),
 (12, "new", "Keyboard keys stuck on loaner laptop", "Hardware", "laptops", 3, 3, "")]
NOTES = ["Restarted the service and confirmed with the user.", "Replaced the faulty part and tested end to end.", "Applied the vendor patch; monitoring for a day.",
         "Cleared the stale cache and re-enrolled the device.", "Rolled back the last configuration change; user confirmed.", "Quarantined the messages and blocked the sender."]
inc_ids = {}
for i, (s0, plan, name, cat, ci, imp, urg, prob) in enumerate(INC, 1):
    eid = "incident:INC00%d" % (10400 + i); inc_ids[i] = eid; src = "Service desk portal" if i % 3 else "Phone intake"
    fields(s0, eid, src, kind="incident", name=name, number="INC00%d" % (10400 + i), status="New", requester="person:" + EMP[i % len(EMP)],
           opened_at=opened(s0, i), category=cat, impact=str(imp), urgency=str(urg), contact_type=["Portal", "Phone", "Email", "Walk-up"][i % 4],
           description="Reported by the user: " + name.lower() + ".", assigned_to="", assignment_group="", hold_reason="", resolution_code="",
           resolution_notes="", resolved_at="", reopen_reason="", closed_by="")
    edge(s0, eid + ":ci", eid, "affects", "ci:" + ci, src)
    if prob: edge(s0, eid + ":prob", eid, "child_of", "problem:PRB000" + prob, src)
    g, a = assignee(cat, i)
    steps = {"new": [], "prog": ["prog"], "hold": ["prog", "hold"], "res": ["prog", "res"], "closed": ["prog", "res", "closed"]}[plan]
    for n, st in enumerate(steps, 1):
        s = s0 + n
        if st == "prog": fields(s, eid, "Agent console", assigned_to="person:" + a, assignment_group="group:" + g, status="In progress")
        if st == "hold": fields(s, eid, "Agent console", hold_reason=["Awaiting vendor", "Awaiting customer"][i % 2], status="On hold")
        if st == "res": fields(s, eid, "Agent console", resolution_code=["Fixed", "Workaround", "Fixed"][i % 3], resolution_notes=NOTES[i % len(NOTES)],
                               resolved_at=stamp(s), status="Resolved")
        if st == "closed": fields(s, eid, "Service desk console", closed_by="person:" + ["jonah", "sasha"][i % 2], status="Closed")

REQ = [  # s0, plan, name, cat, ci, approval, due
 (7, "closed", "New starter kit for Declan O'Rourke: laptop, badge, accounts", "Hardware", "laptops", "yes", "2026-12-03"),
 (6, "prog", "Design software licence for the Marketing desk", "Software", "crm", "yes", "2026-12-08"),
 (5, "closed", "Shared mailbox for the dispatch desk", "Email", "mail-gw", "no", "2026-12-02"),
 (9, "appr", "Access to the carrier-rates shared folder", "Access", "file-srv", "yes", "2026-12-09"),
 (10, "new", "Replacement headset for a dispatcher", "Hardware", "laptops", "no", "2026-12-07"),
 (8, "rej", "Second monitor for Finance analyst", "Hardware", "laptops", "yes", "2026-12-10"),
 (7, "approved", "VPN token for a contractor engineer", "Access", "vpn-edge", "yes", "2026-12-05"),
 (3, "closed", "Printer toner for the Dock 4 office", "Hardware", "print-wh", "no", "2026-11-27"),
 (9, "prog", "Move desk phone to the new dispatch bay", "General", "laptops", "no", "2026-12-02"),
 (11, "new", "Password manager seats for five analysts", "Software", "sso", "yes", "2026-12-11"),
 (8, "hold", "Install CAD viewer on loader laptops", "Software", "laptops", "no", "2026-12-06"),
 (10, "res", "Guest Wi-Fi for a client visit on Monday", "Network", "wifi-hq", "no", "2026-12-07")]
req_ids = {}
for i, (s0, plan, name, cat, ci, appr, due) in enumerate(REQ, 1):
    eid = "request:REQ00%d" % (20100 + i); req_ids[i] = eid
    fields(s0, eid, "Service desk portal", kind="request", name=name, number="REQ00%d" % (20100 + i), status="New", requester="person:" + EMP[(i + 2) % len(EMP)],
           opened_at=opened(s0, i + 40), category=cat, impact="3", urgency="3", contact_type="Portal", description=name + ".", approval_required=appr,
           approved_by="", due=due, assigned_to="", assignment_group="", hold_reason="", resolution_code="", resolution_notes="", resolved_at="", reopen_reason="", closed_by="")
    edge(s0, eid + ":ci", eid, "affects", "ci:" + ci, "Service desk portal")
    g, a = assignee(cat, i)
    steps = {"new": [], "appr": ["appr"], "rej": ["appr", "rej"], "approved": ["appr", "ok"], "prog": (["appr", "ok"] if appr == "yes" else []) + ["prog"],
             "hold": ["prog", "hold"], "res": ["prog", "res"],
             "closed": (["appr", "ok"] if appr == "yes" else []) + ["prog", "res", "closed"]}[plan]
    for n, st in enumerate(steps, 1):
        s = s0 + n
        if st == "appr": fields(s, eid, "Agent console", status="Awaiting approval")
        if st == "rej": fields(s, eid, "Agent console", status="Rejected")
        if st == "ok": fields(s, eid, "Approval inbox", approved_by="person:rosalind", status="Approved")
        if st == "prog": fields(s, eid, "Agent console", assigned_to="person:" + a, assignment_group="group:" + g, status="In progress")
        if st == "hold": fields(s, eid, "Agent console", hold_reason="Awaiting vendor", status="On hold")
        if st == "res": fields(s, eid, "Agent console", resolution_code="Fulfilled", resolution_notes="Delivered and confirmed with the requester.", resolved_at=stamp(s), status="Resolved")
        if st == "closed": fields(s, eid, "Service desk console", closed_by="person:sasha", status="Closed")

CHG = [  # s0, plan, name, type, risk, ci, start, end, requester, approver
 (1, "closed", "Patch mail gateway to 9.4.2", "Normal", "Medium", "mail-gw", "2026-11-26", "2026-11-26", "bea", "anselm"),
 (6, "sched", "Replace core switch A uplink optics", "Normal", "High", "core-sw-a", "2026-12-08", "2026-12-08", "viktor", "anselm"),
 (4, "closed", "Add a disk to file server FS02", "Standard", "Low", "file-srv", "2026-11-30", "2026-11-30", "noor", "rosalind"),
 (9, "impl", "Emergency VPN firmware fix", "Emergency", "High", "vpn-edge", "2026-12-04", "2026-12-04", "imani", "anselm"),
 (7, "appr", "Roll out SSO multi-factor policy", "Normal", "Medium", "sso", "2026-12-14", "2026-12-15", "dmitri", ""),
 (8, "draft", "Retire the floor 2 legacy printers", "Standard", "Low", "print-fl2", "", "", "jonah", ""),
 (5, "rolled", "Rebuild ERP database indexes", "Normal", "Medium", "erp-db", "2026-12-02", "2026-12-02", "noor", "anselm"),
 (10, "sched", "Upgrade the head office wireless controller", "Normal", "Medium", "wifi-hq", "2026-12-10", "2026-12-10", "imani", "rosalind")]
chg_ids = {}
for i, (s0, plan, name, ct, risk, ci, st0, en0, rq, ap) in enumerate(CHG, 1):
    eid = "change:CHG00%d" % (30100 + i); chg_ids[i] = eid; blank = plan == "draft"
    fields(s0, eid, "Change board", kind="change", name=name, number="CHG00%d" % (30100 + i), status="Draft", requester="person:" + rq, opened_at=opened(s0, i + 70),
           category="Software" if ci != "core-sw-a" else "Network", change_type=ct, risk=risk, description=name + ".",
           plan="" if blank else "Apply in the window, run the smoke tests, confirm with service owners.",
           backout_plan="" if blank else "Restore the pre-change snapshot and re-run the smoke tests.", planned_start=st0, planned_end=en0,
           implementer="", approved_by="", close_code="", close_notes="")
    edge(s0, eid + ":ci", eid, "affects", "ci:" + ci, "Change board")
    steps = {"draft": [], "appr": ["appr"], "sched": ["appr", "sched"], "impl": ["appr", "sched", "impl"], "closed": ["appr", "sched", "impl", "review", "closed"],
             "rolled": ["appr", "sched", "impl", "rolled"]}[plan]
    for n, st in enumerate(steps, 1):
        s = s0 + n
        if st == "appr": fields(s, eid, "Change board", status="Awaiting approval")
        if st == "sched": fields(s, eid, "Change board", approved_by="person:" + ap, status="Scheduled")
        if st == "impl": fields(s, eid, "Change board", implementer="person:" + rq, status="Implementing")
        if st == "review": fields(s, eid, "Change board", status="Review")
        if st == "closed": fields(s, eid, "Change board", close_code="Successful", close_notes="Completed in window, no incidents.", status="Closed")
        if st == "rolled": fields(s, eid, "Change board", close_notes="Index rebuild blocked month-end jobs; rolled back and rescheduled.", status="Rolled back")

KB = [(1, "Reset your password and unlock your account", "jonah", "sasha", "Published", "Use the self-service page, answer the two prompts, then sign in again."),
      (2, "Connect to the VPN from home", "imani", "jonah", "Published", "Install the client, choose the primary gateway, use your SSO login and a token."),
      (3, "Fixing duplex jams on the floor 2 printers", "jonah", "", "Draft", "Open tray 2, remove the sheet, set duplex to short edge."),
      (4, "Request a shared mailbox", "sasha", "bea", "Published", "Raise a request with the mailbox name, owners and members."),
      (5, "Spotting a phishing e-mail", "dmitri", "sasha", "Published", "Check the sender address, hover links, never enter your password after a link."),
      (6, "Map a network drive", "sasha", "", "Draft", "Open File Explorer, choose Map network drive, enter the share path.")]
for n, title, au, rv, st, body in KB:
    eid = "kb:KB00%d" % (4000 + n)
    fields(0, eid, "Knowledge base", kind="kb", name=title, number="KB00%d" % (4000 + n), status="Draft", category="General", author="person:" + au, body=body, reviewed_by="")
    if st == "Published": fields(1, eid, "Knowledge base", reviewed_by="person:" + rv, status="Published")

COMM = [(3, 2, "imani", "Public", "Reproduced on two laptops, collecting concentrator logs."), (3, 2, "imani", "Internal", "Looks like the failover timer. Checking vendor notes."),
        (5, 3, "felix", "Public", "Slowness correlates with the nightly index job."), (9, 9, "greta", "Public", "Waiting for the vendor to confirm the leave-form patch."),
        (8, 4, "felix", "Internal", "Access point roaming threshold looks too low."), (9, 12, "dmitri", "Internal", "Three mailboxes affected, forcing password resets."),
        (11, 13, "viktor", "Public", "Replacing the optic is scheduled with the change board."), (8, 6, "sasha", "Public", "Thanks, the user can sign in now.")]
for n, (s, i, who, vis, text) in enumerate(COMM, 1):
    cid = "comment:C%03d" % n; ent = inc_ids[i]
    fields(s, cid, "Agent console", kind="comment", body=text, created_by="person:" + who, visibility=vis)
    edge(s, cid + ":on", cid, "on", ent, "Agent console")

# --- planted bad changes: the gate must hold every one of these
PLANT = "Agent console"
HELD_AT_GATE = set()   # ids of planted rows: the gate holds them, so migrations must not treat them as stored
def plant(s, ent, **kv):
    n = len(rows); fields(s, ent, PLANT, **kv); HELD_AT_GATE.update(id(r) for r in rows[n:])
plant(11, inc_ids[8], status="In progress", assigned_to="person:helena", assignment_group="group:service-desk")   # employee assigned
plant(11, inc_ids[10], status="In progress", assigned_to="person:imani", assignment_group="group:service-desk")   # assignee not in group
plant(11, inc_ids[7], status="Resolved", resolution_code="Fixed", resolution_notes="", resolved_at="2026-12-04T09:20")  # no notes
plant(11, inc_ids[3], impact="4")                                                                                 # outside domain
plant(11, inc_ids[2], status="On hold", hold_reason="")                                                           # no reason
plant(11, inc_ids[1], assigned_to="person:sasha")                                                                 # closed ticket reassigned
plant(11, inc_ids[22], status="In progress")                                                                      # Closed -> In progress
plant(12, inc_ids[12], status="Resolved", resolution_code="Workaround", resolution_notes="Passwords reset.", resolved_at="2026-12-04T11:10")  # P1, no problem
plant(12, inc_ids[19], category="Telepathy")                                                                      # outside domain
plant(10, chg_ids[6], status="Awaiting approval")                                                                 # no plan or window
plant(11, chg_ids[5], approved_by="person:rosalind", status="Scheduled")                                          # tier 1 needs change manager
plant(12, chg_ids[2], status="Implementing")                                                                      # no implementer, window not open
plant(12, req_ids[4], approved_by="person:" + EMP[(4 + 2) % len(EMP)], status="Approved")                         # approved by requester
plant(12, req_ids[10], status="In progress", assigned_to="person:sasha", assignment_group="group:service-desk")   # needs approval first
plant(10, "problem:PRB000102", status="Known error")                                                              # no root cause/workaround
plant(11, "problem:PRB000101", status="Resolved")                                                                 # no permanent fix
plant(11, "kb:KB004003", reviewed_by="person:jonah", status="Published")                                          # reviewer is author
plant(11, "ci:erp-prod", status="Retired")                                                                        # open tickets

rows.sort(key=lambda r: r[0])   # stable: batches in order

# ================================================================ migrations (post go-live changes, appended as new batches)
# Each migration is its own recorded moment after the go-live history, so time travel shows the data before and after it.
def migrate(batch, at, ent, attr, value, source):
    rows.append([batch, at, ent, attr, value, source, "supplied", ""])

# T1: rebuild SLA pause periods from each incident's recorded status history. Only "Awaiting customer" holds pause the clock.
def t1_pauses():
    st, reason, open_p, n = {}, {}, {}, {}
    for b, at, ent, attr, value, *_ in rows:
        if not ent.startswith("incident:"):
            continue
        if attr == "hold_reason": reason[ent] = value
        if attr != "status": continue
        prev, st[ent] = st.get(ent), value
        if prev == "On hold" and value != "On hold" and ent in open_p:
            open_p[ent][1] = at[:16]; del open_p[ent]
        if value == "On hold" and prev != "On hold" and reason.get(ent) == "Awaiting customer":
            n[ent] = n.get(ent, 0) + 1
            open_p[ent] = [at[:16], "", ent, n[ent]]
            periods.append(open_p[ent])
    for frm, to, ent, k in periods:
        pid = "slapause:%s-%d" % (ent.split(":")[1], k)
        for a, v in (("kind", "slapause"), ("paused_from", frm), ("paused_to", to), ("pause_reason", "Awaiting customer")):
            migrate("m01", "2026-12-04T11:40", pid, a, v, "Migration T1 (SLA pauses from status history)")
        for a, v in (("from", pid), ("kind", "pauses"), ("to", ent), ("rule", "Migration T1")):
            migrate("m01", "2026-12-04T11:40", "edge:" + pid, a, v, "Migration T1 (SLA pauses from status history)")
periods = []
t1_pauses()
# T3: CAB membership (to be confirmed by the change manager; edit here or on the person record)
for pid in ("anselm", "rosalind"):
    migrate("m03", "2026-12-04T11:42", "person:" + pid, "cab_member", "yes", "Migration T3 (CAB membership)")
# T4: the partner's resolver group and a first partner login (replace with the partner's real staff list)
for a, v in (("kind", "group"), ("name", "Partner Desktop")):
    migrate("m04", "2026-12-04T11:44", "group:partner-desktop", a, v, "Migration T4 (partner access)")
for a, v in (("kind", "person"), ("name", "Pat Reyes (partner)"), ("role", "Partner agent"), ("team", "group:partner-desktop"), ("email", "pat.reyes@partner.example"), ("location", "Head office")):
    migrate("m04", "2026-12-04T11:44", "person:pat-partner", a, v, "Migration T4 (partner access)")

# T5: subcategory records and the legacy-to-new category map (edit CAT_MAP to correct a mapping, then rebuild)
SUBCATS = {"Hardware": ["Laptop", "Desktop", "Printer", "Monitor and peripherals", "Mobile device", "General"],
           "Software": ["Application error", "Installation", "Licence", "Email", "Database", "General"],
           "Network": ["Connectivity", "VPN", "Wi-Fi", "General"],
           "Access": ["Password", "Account", "Permissions", "Security", "General"],
           "Other": ["General"]}
CAT_MAP = {"Hardware": ("Hardware", "General"), "Software": ("Software", "General"), "Network": ("Network", "General"),
           "Access": ("Access", "General"), "Email": ("Software", "Email"), "Security": ("Access", "Security"),
           "Database": ("Software", "Database"), "General": ("Other", "General"),
           # values named in the request; none are in this system's data, kept so a later import maps them the same way
           "Laptop Broken": ("Hardware", "Laptop"), "Password Reset": ("Access", "Password"), "Desktop": ("Hardware", "Desktop"),
           "PC Hardware": ("Hardware", "Desktop")}
for cat, subs in SUBCATS.items():
    for sc in subs:
        for a, v in (("kind", "subcategory"), ("name", sc), ("parent_category", cat)):
            migrate("m05", "2026-12-04T11:46", "subcat:%s/%s" % (cat, sc), a, v, "Migration T5 (categories)")
cur_cat = {}
for b, at, ent, attr, value, *_ in rows:
    if attr == "category" and not b.startswith("m") and value in CAT_MAP:   # values outside the domain were held at the gate
        cur_cat[ent] = value
for ent, old in sorted(cur_cat.items()):
    new, sub = CAT_MAP[old]
    migrate("m05", "2026-12-04T11:46", ent, "category_legacy", old, "Migration T5 (categories)")
    migrate("m05", "2026-12-04T11:46", ent, "category", new, "Migration T5 (categories)")
    if ent.startswith("incident:"):
        migrate("m05", "2026-12-04T11:46", ent, "subcategory", sub, "Migration T5 (categories)")

# T9: interim CFO (no line manager; reports to the board), a placeholder CEO record as her approver after the window,
# and the CIO-approved exception for 30 days from her start date (Monday 7 Dec 2026). Replace the placeholder name when known.
M9 = "Migration T9 (interim CFO exception, CIO written approval)"
for a, v in (("kind", "person"), ("name", "Chief Executive (name to confirm)"), ("role", "Manager"), ("team", ""), ("email", "ceo@alderfinch.example"), ("location", "Head office")):
    migrate("m09", "2026-12-04T11:48", "person:ceo", a, v, M9)
for a, v in (("kind", "person"), ("name", "Dana Whitfield"), ("role", "Manager"), ("team", ""), ("email", "dana.whitfield@alderfinch.example"),
             ("location", "Head office"), ("manager", "person:ceo"), ("approval_exception", "approval_exception:AE0001")):
    migrate("m09", "2026-12-04T11:48", "person:dana", a, v, M9)
for a, v in (("kind", "approval_exception"), ("name", "Interim CFO: Application Access without line manager approval"), ("exc_for", "person:dana"),
             ("exc_scope", "Application Access"), ("exc_from", "2026-12-07"), ("exc_to", "2027-01-05"),
             ("exc_reason", "Interim CFO reports directly to the board and has no line manager in the system"),
             ("authorised_by", "CIO (written approval)")):
    migrate("m09", "2026-12-04T11:48", "approval_exception:AE0001", a, v, M9)

# T11: sort each incident's old close code (resolution_code) into Resolution Method or Root Cause; unclear ones go to review.
# The original stays in resolution_code. Edit CLOSE_MAP to change a decision, then rebuild.
CLOSE_MAP = {"Workaround": ("resolution_method", "Workaround applied"), "No fault found": ("resolution_method", "No fault found"),
             "Duplicate": ("resolution_method", "Duplicate"), "User error": ("root_cause_code", "User error"),
             "Rebooted": ("resolution_method", "Rebooted"), "Reinstalled software": ("resolution_method", "Reinstalled software"),
             "Faulty patch": ("root_cause_code", "Faulty patch"), "Capacity": ("root_cause_code", "Capacity")}
cur_rc = {}
for r in rows:
    b, at, ent, attr, value = r[:5]
    if ent.startswith("incident:") and attr == "resolution_code" and not b.startswith("m") and id(r) not in HELD_AT_GATE:
        cur_rc[ent] = value
for ent, code in sorted(cur_rc.items()):
    if not code:
        continue
    if code in CLOSE_MAP:
        migrate("m11", "2026-12-04T11:50", ent, CLOSE_MAP[code][0], CLOSE_MAP[code][1], "Migration T11 (close code split)")
    else:
        migrate("m11", "2026-12-04T11:50", ent, "close_code_review", "Needs review", "Migration T11 (close code split)")

# T12: on-call emergency approver rota (to confirm with the change manager)
for pid in ("anselm", "rosalind"):
    migrate("m12", "2026-12-04T11:52", "person:" + pid, "can_approve_emergency", "yes", "Migration T12 (emergency approver rota)")

# ---- (add new migrations above this line)
w("rows.csv", ["batch", "learned_at", "entity", "attr", "value", "source", "origin", "valid_from"], rows)
print("pack written: %d rows" % len(rows))
