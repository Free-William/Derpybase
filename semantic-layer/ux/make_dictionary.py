#!/usr/bin/env python3
"""Drafted dictionary rows for the DERPYBase Studio prototype, in the architecture thread's sem_* shapes.

Every context row is AI-drafted (origin 'inferred', approval 'proposed') with came_from naming the
repo file, rule or decision it was drafted from. Rule statements are inherited from approved rules.
"""
import json, os

F = []          # sem_fields
P = []          # sem_display_paths
C = []          # sem_context
PR = []         # sem_pairings

def field(id, name, role, entity, *, grain='', additivity='', anchor='', datatype='', unit='', origin='inferred',
          approval='proposed', sensitivity='internal', owner='Pinwheel data steward', family=('BB', 'HW', 'EC'),
          status='built', meaning='', formula='', paths=(), deprecated_by=None, came_from=''):
    F.append(dict(id=id, name=name, role=role, entity=entity, grain=grain, additivity=additivity, period_anchor=anchor,
                  datatype=datatype, unit=unit, origin=origin, approval=approval, sensitivity=sensitivity, owner=owner,
                  source_family=list(family), status=status, meaning=meaning, formula=formula,
                  deprecated_by=deprecated_by, came_from=came_from))
    for p in paths:
        P.append(dict(field=id, path=p.split(' / ')))

def ctx(target, kind, text, came_from, link=None, approval='proposed', origin='inferred'):
    C.append(dict(target=target, kind=kind, text=text, link=link, came_from=came_from, origin=origin, approval=approval))

def pair(a, kind, b, reason):
    PR.append(dict(**{'from': a}, kind=kind, to=b, reason=reason))

REPO = 'https://github.com/Free-William/derpybase-flagship-test/blob/main/'

# ------------------------------------------------------------------ membership
field('member_key', 'Member', 'dimension', 'member', grain='one row per person', datatype='key', origin='inherited', approval='approved',
      meaning="Pinwheel's own key for a person, minted once at the gate and never reused. Each payer's member ID maps to it through the crosswalk.",
      paths=['Membership / Members'], came_from='spec section 3; member_crosswalk.csv')
ctx('member_key', 'how_to_use', 'Use it to count distinct people or to drill from a total to the members behind it. It is never a payer ID: "42" means nothing without its source.', 'spec section 3')
ctx('member_key', 'caveat', 'Stage A hands the identity links over as given. Stage C takes them away, so identity becomes a decision with history, and counts by member can change.', 'member_crosswalk.csv note column')
ctx('member_key', 'breaks', 'An employer group change on 1 January looks like a new member in the Bluebonnet feed. It is the same person with a new coverage row.', 'planted case E16 (OCC-009)')

field('sex', 'Sex', 'dimension', 'member', datatype='code', origin='observed', approval='approved',
      meaning='Sex as recorded on the payer eligibility feed.', paths=['Membership / Members'], came_from='*_eligibility.csv')
field('age_band', 'Age band', 'dimension', 'member_month', datatype='code', formula='BAND(AGE_ON([Date of birth], FIRST_DAY([Month])))',
      meaning="The member's age band on the first day of each coverage month, using the test's age-attainment rule.",
      paths=['Membership / Members', 'Membership / Demographics'], came_from='F-C3')
ctx('age_band', 'caveat', 'Age is attained the day before the anniversary, and a 29 February birthday in a non-leap year attains on 1 March. This is an invented test rule (F-C3) with no claim about entitlement law.', 'F-C3')
ctx('age_band', 'caveat', 'Members whose sources disagree on date of birth are held as "(held: DOB conflict)". They are never banded from one source by guess.', 'HOLD-DOB-CONFLICT')
ctx('age_band', 'breaks', 'Turning 65 mid-year: Medicare Advantage starts the month before the birthday month when the birthday is on the 1st.', 'planted cases M1 and T2 (OCC-001, OCC-003, OCC-004)')
field('dob', 'Date of birth', 'attribute', 'member', datatype='date', origin='observed', approval='approved', sensitivity='restricted',
      meaning='Date of birth from the eligibility feeds. Restricted: the read layer refuses it without authorization.',
      paths=['Membership / Members / Restricted'], came_from='*_eligibility.csv')
ctx('dob', 'caveat', 'East Calder writes dates as MM/DD/YYYY. Where two sources disagree (a day-month swap), the value is held, not picked.', 'R-DATEFMT-EC; HOLD-DOB-CONFLICT')
ctx('dob', 'breaks', 'Two dates of birth across sources, a day-month swap, 03/04/1993 against 1993-04-03.', 'planted case DOB-SWAP (OCC-002)')
field('zip3', 'ZIP3', 'attribute', 'member', datatype='code', sensitivity='restricted',
      meaning='First three digits of the member ZIP from eligibility. Treated as restricted location data.',
      paths=['Membership / Members / Restricted'], came_from='*_eligibility.csv')

field('payer', 'Payer', 'dimension', 'payer', datatype='code', origin='inherited', approval='approved',
      meaning='Which health plan the coverage or claim belongs to: Bluebonnet Mutual (commercial), Heronwood Advantage (Medicare Advantage) or East Calder Medicaid. One shared key across every fact (rule C8).',
      paths=['Membership / Coverage', 'Cost', 'Utilization / Claims'], came_from='docs/02-the-pinwheel-world.md; rule C8')
ctx('payer', 'how_to_use', 'Safe with every measure: member months, claims and ratios all carry it, so it is the first split to reach for.', 'relationships view')
ctx('payer', 'caveat', 'A member with two payers in a month is counted once per payer. A per-payer total is not an unduplicated total; payer precedence (F-B1 to F-B8) is not built in this draft.', 'R-MM-ANY; F-B*')
field('plan', 'Plan or aid category', 'dimension', 'member_month', datatype='code', origin='observed', approval='proposed',
      meaning="The plan code (Bluebonnet, Heronwood) or Medicaid aid category (East Calder) on the member's first covered day of the month.",
      paths=['Membership / Coverage'], came_from='*_eligibility.csv')
ctx('plan', 'caveat', 'East Calder sends five different blanks for aid category: empty, NULL, N/A, UNK and a single space. They mean different things; this draft shows all of them as "(not supplied)", which loses the N/A and UNK distinctions.', 'status_domains.csv (EC aid_category)')
field('dual', 'Coverage overlap', 'dimension', 'member_month', datatype='code',
      meaning='Whether the member has coverage from more than one payer in the month.', formula='IF(COUNT_DISTINCT([Payer]) BY [Member],[Month] > 1, "multiple payers", "single payer")',
      paths=['Membership / Coverage'], came_from='R-MM-ANY; F-B*')
ctx('dual', 'breaks', 'Commercial coverage overlaps Medicare Advantage for two months when a member turns 65.', 'planted case M1 (OCC-001)')

field('mm_any', 'Member months (any day)', 'measure', 'member_month', grain='member × payer × month', additivity='additive across months and payers (per payer, not unduplicated)',
      anchor='coverage month', datatype='integer', unit='member months', origin='inherited', approval='approved',
      formula='SUM(IF(ANY_DAY_COVERED([Month]), 1, 0))', meaning='A month counts for a member and payer if any day in it is covered.',
      paths=['Membership / Member months', 'Executive / Headline'], came_from='R-MM-ANY')
ctx('mm_any', 'how_to_use', 'The default denominator for PMPM and rates per 1,000. Pair it with Payer and Month.', 'R-MM-ANY')
ctx('mm_any', 'caveat', 'End dates mean three different things across payers: Bluebonnet inclusive, Heronwood exclusive (the first uncovered day), East Calder inclusive with 12/31/2099 as open. All three are normalised before counting.', 'R-ENDDATE-BB, R-ENDDATE-HW, R-ENDDATE-EC')
ctx('mm_any', 'breaks', 'A span that starts after it ends confers no coverage and is held.', 'planted case E17 (OCC-011), HOLD-REVERSED-SPAN')
ctx('mm_any', 'breaks', 'Overlapping spans in one source are unioned, so overlapping days count once.', 'planted case M4 (OCC-005, OCC-006), F-E1')
ctx('mm_any', 'template', 'PMPM by payer and month, with immature months greyed.', 'template', link='#template:pmpm')
field('mm_mid', 'Member months (mid-month)', 'measure', 'member_month', grain='member × payer × month', additivity='additive across months and payers',
      anchor='coverage month', datatype='integer', unit='member months', origin='inherited', approval='approved',
      formula='SUM(IF(COVERED_ON(DAY(15, [Month])), 1, 0))', meaning='A month counts if the 15th is covered.',
      paths=['Membership / Member months'], came_from='R-MM-MID')
ctx('mm_mid', 'how_to_use', 'Use it when a contract counts membership on the 15th. Show it beside the any-day count when explaining why two reports differ.', 'R-MM-MID')
field('member_days', 'Member days', 'measure', 'member_month', grain='member × payer × month', additivity='additive', anchor='coverage day',
      datatype='integer', unit='days', origin='inherited', approval='approved', formula='SUM([Covered days])',
      meaning='Covered days, with overlapping spans of one payer unioned.', paths=['Membership / Member months'], came_from='R-MD; F-E1')
ctx('member_days', 'breaks', 'A one-day gap between spans is not a member day, even when both months still count.', 'planted case M5 (OCC-007, OCC-008)')

# ------------------------------------------------------------------ time
field('month', 'Month', 'dimension', 'calendar', datatype='month', origin='inherited', approval='approved', family=(),
      meaning='Calendar month from the calendar, never from the data. It plays the coverage month on member months and the service month (the period anchor) on claims.',
      paths=['Time'], came_from='spec section 5 (period anchor)')
ctx('month', 'how_to_use', 'One Month works for member months and claims together because both anchor on it: coverage month and date of service.', 'spec section 5')
ctx('month', 'caveat', 'Months come from the calendar, so a stale extract cannot quietly drop the latest month.', 'spec section 5')
field('year', 'Calendar year', 'dimension', 'calendar', datatype='integer', origin='inherited', approval='approved', family=(),
      meaning='Calendar year of the month.', paths=['Time'], came_from='calendar')
field('maturity', 'Month maturity', 'dimension', 'calendar', datatype='code', origin='inherited', approval='approved', family=(),
      meaning='Whether a service month is mature at the chosen cutoff: at least 90 days after the month ends. An assumed watermark, not proof of completeness.',
      paths=['Time'], came_from='R-LAG-90 v2')
ctx('maturity', 'how_to_use', 'Never compare cost for incomplete months as final. Filter to mature months, or keep them greyed.', 'R-LAG-90 v2; F-F1')
field('paid_month', 'Paid month', 'dimension', 'calendar', datatype='month', origin='inherited', approval='proposed', family=('BB', 'HW', 'EC'),
      meaning='The month the payer processed payment. A role-playing use of the calendar that only claims have.',
      paths=['Time / Other date roles'], came_from='claims headers (paid_date, paid_dt, paid)')
ctx('paid_month', 'caveat', 'Member months have no paid month, so PMPM by paid month is refused. Stage A publishes settled positions, not cash (F-A5).', 'F-A5')
field('cutoff', 'Report cutoff (as of)', 'dimension', 'cutoff', datatype='code', origin='inherited', approval='approved', family=(),
      meaning='The knowledge clock: answers include only loads learned by the cutoff, inside its service window.',
      paths=['Time'], came_from='report_cutoffs.csv; F-D4')

# ------------------------------------------------------------------ claims
field('paid', 'Paid amount (settled)', 'measure', 'claim_event', grain='one settled claim chain', additivity='additive', anchor='service month',
      datatype='money', unit='USD (integer cents)', origin='inherited', approval='approved',
      formula='SUM(SETTLE([Claim chain], RULE_FOR([Payer])))',
      meaning="The settled paid position of each claim chain at the cutoff, folded under its payer's own correction rule. Not cash.",
      paths=['Cost / Paid', 'Executive / Headline'], came_from='F-A1, F-A2, F-A3, F-A5')
ctx('paid', 'how_to_use', 'The money measure for stage A. Pair with Member months (any day) through PMPM, never by dividing row by row.', 'F-A5; spec section 5')
ctx('paid', 'caveat', 'Each payer corrects claims differently: Bluebonnet replaces whole versions, Heronwood sends deltas, East Calder voids and rebills under a new claim number. Summing raw rows is wrong for all three.', 'docs/02-the-pinwheel-world.md')
ctx('paid', 'caveat', 'Held chains contribute nothing to totals. Every total shows the held count and the held-amount diagnostic beside it. Exclusion is not a true zero.', 'F-A4; R-HOLD-AMOUNT v2')
ctx('paid', 'breaks', 'Original, then two full replacements: summing versions triples the claim.', 'planted case G1 (OCC-029, OCC-030)')
ctx('paid', 'breaks', 'Heronwood delta adjustments: the latest row is a change, not the settled amount.', 'planted case G1 (OCC-031, OCC-032)')
ctx('paid', 'breaks', 'Two reversals naming the same row hold the chain.', 'planted case G3 (OCC-034), HOLD-DUP-REVERSAL')
ctx('paid', 'breaks', 'A very large claim voided and rebilled at a lower amount.', 'planted case C9 (OCC-016)')
ctx('paid', 'demo', 'Walk one Bluebonnet chain through its three versions in the pipe view.', 'docs/01-the-tour.md', link=REPO + 'docs/01-the-tour.md')
field('allowed', 'Allowed amount', 'measure', 'claim_event', grain='one settled claim chain', additivity='additive', anchor='service month',
      datatype='money', unit='USD', origin='inherited', approval='proposed', formula='SUM([Line allowed]) OVER SETTLED LINES',
      meaning='Allowed amount on the settled lines of each chain.', paths=['Cost / Other amounts'], came_from='claims lines')
field('billed', 'Billed amount', 'measure', 'claim_event', grain='one settled claim chain', additivity='additive', anchor='service month',
      datatype='money', unit='USD', origin='observed', approval='proposed', formula='SUM([Header billed]) OVER SETTLED CHAIN',
      meaning='What the provider billed, on the settled chain.', paths=['Cost / Other amounts'], came_from='claims headers')
ctx('billed', 'caveat', 'Billed amounts are list prices and rarely meaningful as cost. Use paid or allowed for cost.', 'general practice')
field('claim_events', 'Claims (settled)', 'measure', 'claim_event', grain='one settled claim chain', additivity='additive', anchor='service month',
      datatype='integer', unit='claims', origin='inherited', approval='approved', formula='COUNT([Claim chain]) WHERE [Claim status] <> "void"',
      meaning='Settled claim chains, excluding voided ones, which are not utilization.', paths=['Utilization / Claims'], came_from='R-UTIL-VOID')
ctx('claim_events', 'caveat', 'A claim is not a visit or a stay. An 80-day nursing stay is billed as three claims and is one stay (R-EVENT-INTERIM, not built in this draft).', 'planted case S1 (OCC-018)')
field('pmpm', 'PMPM (paid per member per month)', 'measure', 'derived', grain='any grain both inputs share', additivity='non-additive: a ratio of sums, recomputed at every grain',
      anchor='service month = coverage month', datatype='ratio', unit='USD per member month', origin='inferred', approval='approved',
      formula='RATIO_OF_SUMS([Paid amount (settled)], [Member months (any day)])',
      meaning='Settled paid divided by any-day member months, each summed at the query grain first. Never the average of row-level ratios.',
      paths=['Cost / Ratios', 'Executive / Headline'], came_from='spec section 5, answer 2; F-A6')
ctx('pmpm', 'how_to_use', 'Split by Payer, Month, Plan or Age band. These are the dimensions both member months and claims carry.', 'relationships view')
ctx('pmpm', 'caveat', 'Recent months are incomplete until 90 days after month end (R-LAG-90), so PMPM for them is understated and shown greyed.', 'R-LAG-90 v2')
ctx('pmpm', 'caveat', 'The numerator and denominator stay exact until a declared display-rounding step.', 'F-A6')
ctx('pmpm', 'template', 'PMPM trend by payer, mature months only.', 'template', link='#template:pmpm')
field('per_1000', 'Claims per 1,000 member-years', 'measure', 'derived', grain='any grain both inputs share', additivity='non-additive: ratio of sums',
      anchor='service month = coverage month', datatype='ratio', unit='claims per 1,000 member-years', approval='proposed',
      formula='RATIO_OF_SUMS([Claims (settled)] * 12000, [Member months (any day)])',
      meaning='Settled claims per thousand members per year.', paths=['Utilization / Rates'], came_from='general practice; spec section 5')
field('held_chains', 'Held claim chains', 'measure', 'claim_held', grain='one held chain', additivity='additive (a count)', anchor='service month',
      datatype='integer', unit='chains', origin='inherited', approval='approved', formula='COUNT([Held chain])',
      meaning='Claim chains held with a reason at the cutoff. They are excluded from every admitted total.',
      paths=['Quality / Holds'], came_from='F-A4; hold codes in status_domains.csv')
field('held_amount', 'Held amount (diagnostic)', 'measure', 'claim_held', grain='one held chain', additivity='additive within the diagnostic only',
      anchor='service month', datatype='money', unit='USD', origin='inherited', approval='approved',
      formula='SUM(HELD_SOURCE_AMOUNT([Held chain]))',
      meaning='Signed source amounts on held rows. It can count several replacement positions or net to zero, so it is never the held settled position.',
      paths=['Quality / Holds'], came_from='R-HOLD-AMOUNT v2')

field('claim_status', 'Claim status', 'dimension', 'claim_event', datatype='code', origin='inherited', approval='approved',
      meaning="What the claim's lines count as, conformed across payers: paid, denied, pended, encounter (capitated, $0 by design), noncovered, void.",
      paths=['Utilization / Claims'], came_from='status_domains.csv')
ctx('claim_status', 'caveat', 'Every payer spells it differently. East Calder sends "Approve" and "Deny", not the "Approved" and "Denied" a draft would assume. An unknown word is admitted unresolved and denied at read, never mapped by guess.', 'status_domains.csv; spec 4.3; BEAST-Claude 369')
ctx('claim_status', 'breaks', 'Pended claims carry zero paid and must count as neither paid nor denied.', 'planted case PEND (OCC-017)')
field('bill_kind', 'Bill kind', 'dimension', 'claim_event', datatype='code', origin='observed', approval='approved',
      meaning='Office, ED, outpatient, observation, inpatient, skilled nursing, and their professional counterparts.', paths=['Utilization / Claims'], came_from='status_domains.csv (bill_kind)')
ctx('bill_kind', 'caveat', 'Observation (OBS) is outpatient. Observation days never count as inpatient days or toward the 3-day qualifying stay.', 'planted case S3 (OCC-021); R-SNF-QUALIFY')
field('settle_rule', 'Settlement rule', 'dimension', 'claim_event', datatype='code', origin='inherited', approval='approved',
      meaning='Which correction rule folded the chain: F-A1 replacement, F-A2 delta, F-A3 void and rebill.', paths=['Utilization / Claims / Lineage'], came_from='F-A1, F-A2, F-A3')
field('provider', 'Billing provider', 'dimension', 'provider', datatype='key', origin='observed', approval='approved', family=('RF',),
      meaning='The billing provider, from the provider table by NPI. Invented NPIs all start with 9.', paths=['Providers'], came_from='providers.csv')
ctx('provider', 'caveat', 'Member months have no provider. A per-provider PMPM needs an attribution rule, which is stage C, so it is refused rather than repeating the denominator.', 'flagship stage C (attribution)')
field('specialty', 'Specialty', 'dimension', 'provider', datatype='code', origin='observed', approval='approved', family=('RF',),
      meaning='Provider specialty.', paths=['Providers'], came_from='providers.csv')
field('dx', 'Primary diagnosis', 'dimension', 'diagnosis', datatype='code', origin='observed', approval='approved', family=('RF',),
      meaning='First diagnosis on the first settled line, with its public ICD-10-CM description.', paths=['Clinical / Diagnosis'], came_from='codes_dx.csv')
ctx('dx', 'caveat', 'One test-only code is declared in the table; validity dates are not asserted for the public codes.', 'codes_dx.csv source_of_code')

# ------------------------------------------------------------------ exploration, deprecated, not built
field('raw_paid', 'Raw header paid (every row)', 'measure', 'intake_claim_header', grain='one source header row', additivity='do not add: rows are versions and deltas',
      anchor='service month', datatype='money', unit='USD', origin='observed', approval='proposed', status='exploration',
      formula='SUM([total_paid] | [paid_delta] | [paid_amt]) OVER INTAKE ROWS',
      meaning='The paid column summed straight off the intake rows, before any settlement. For exploration and reconciliation only.',
      paths=['Cost / Paid / Raw intake (exploration)'], came_from='intake funnel')
ctx('raw_paid', 'caveat', 'This reads the raw intake funnel, which never serves a governed answer. Put it beside Paid amount (settled) to see what settlement changed.', 'architecture thread plan(): exploration tier')
field('paid_latest', 'Paid amount (latest row)', 'measure', 'claim_event', grain='claim chain', additivity='additive', anchor='service month',
      datatype='money', unit='USD', origin='inferred', approval='rejected', status='deprecated', deprecated_by='paid',
      meaning='Retired. Took the latest row of each chain, which is wrong for Heronwood deltas.',
      paths=['Cost / Paid / Retired'], came_from='freeze decisions: Codex 865 point A')
ctx('paid_latest', 'caveat', 'Replaced by Paid amount (settled). Codex caught that a delta source makes "the latest version" a change, not a total.', 'docs/03-how-we-work.md (catches table)')
field('stays', 'Stay events', 'measure', 'stay_event', grain='one stay', additivity='additive', anchor='admission month', status='not_built',
      meaning='One stay per hospital or nursing episode, folding interim, facility and professional claims.', formula='COUNT([Stay])',
      paths=['Utilization / Stays'], came_from='R-EVENT-INTERIM, R-EVENT-PROF-IN-STAY')
ctx('stays', 'breaks', 'A hospital-to-hospital transfer is one stay or two depending on the rule; both readings are published and labelled.', 'planted case G8 (OCC-014, OCC-026), R-TRANSFER-DEFAULT')
field('nights', 'Covered nights', 'measure', 'stay_event', grain='one stay', additivity='additive', anchor='night (allocated to months)', status='not_built',
      meaning='Service nights [admission, discharge); a same-day stay counts 1.', formula='SUM(NIGHTS([Stay]))', paths=['Utilization / Stays'], came_from='R-STAY-NIGHTS v2')
field('snf_days', 'Skilled nursing days', 'measure', 'stay_event', grain='one stay', additivity='additive', anchor='night', status='not_built',
      meaning='Covered SNF days; days past 100 are service nights but never paid days.', formula='SUM(COVERED_DAYS([Stay]))', paths=['Utilization / Stays'], came_from='R-SNF-*')

# ------------------------------------------------------------------ filters (predefined conditions)
field('f_mature', 'Mature months only', 'filter', 'calendar', family=(), origin='inherited', approval='approved',
      meaning='Keeps service months at least 90 days past month end at the cutoff.', formula='[Month maturity] = "mature"',
      paths=['Filters'], came_from='R-LAG-90 v2')
field('f_paid_only', 'Paid claims only', 'filter', 'claim_event', origin='inferred', approval='proposed',
      meaning='Keeps claims whose lines count as paid.', formula='[Claim status] = "paid"', paths=['Filters'], came_from='status_domains.csv')
field('f_hw', 'Medicare Advantage only', 'filter', 'payer', origin='inferred', approval='proposed',
      meaning='Keeps Heronwood Advantage.', formula='[Payer] = "HW"', paths=['Filters'], came_from='docs/02')

# ------------------------------------------------------------------ pairings
pair('pmpm', 'needs', 'month', 'A ratio needs a period: without Month or Year, PMPM is one figure for the whole window (total paid over total member months), and it takes in service months that are still filling, which understate paid. Add Month or Year, or keep Mature months only.')
pair('pmpm', 'use_with', 'payer', 'Both inputs carry payer.')
pair('pmpm', 'use_with', 'f_mature', 'Immature months understate paid.')
pair('pmpm', 'avoid_with', 'provider', 'Member months have no provider; needs an attribution rule (stage C).')
pair('pmpm', 'avoid_with', 'paid_month', 'Member months have no paid month.')
pair('paid', 'use_with', 'mm_any', 'Combine through PMPM, which adds each up first.')
pair('paid', 'avoid_with', 'raw_paid', 'Raw rows are versions and deltas; side by side for reconciliation only.')
pair('paid', 'use_with', 'held_chains', 'Totals exclude held chains; show the count beside them.')
pair('mm_any', 'use_with', 'mm_mid', 'Shows why two membership reports differ.')
pair('mm_any', 'avoid_with', 'provider', 'Member months do not vary by provider.')
pair('claim_events', 'use_with', 'claim_status', 'Status explains denied and pended volume.')
pair('age_band', 'use_with', 'mm_any', 'Age is computed per member month.')
pair('dob', 'avoid_with', 'paid', 'Restricted personal data: aggregate through Age band instead.')
pair('raw_paid', 'use_with', 'paid', 'Reconciliation view: raw against settled.')

# ------------------------------------------------------------------ relationships
R = [
    dict(id='r1', **{'from': 'member', 'to': 'member_month'}, keys=['member_key'], cardinality='1:N', role='', approval='approved', kind='join'),
    dict(id='r2', **{'from': 'member', 'to': 'claim_event'}, keys=['member_key'], cardinality='1:N', role='', approval='approved', kind='join'),
    dict(id='r3', **{'from': 'payer', 'to': 'member_month'}, keys=['payer'], cardinality='1:N', role='', approval='approved', kind='join'),
    dict(id='r4', **{'from': 'payer', 'to': 'claim_event'}, keys=['payer'], cardinality='1:N', role='', approval='approved', kind='join'),
    dict(id='r5', **{'from': 'calendar', 'to': 'member_month'}, keys=['month'], cardinality='1:N', role='coverage month', approval='approved', kind='join'),
    dict(id='r6', **{'from': 'calendar', 'to': 'claim_event'}, keys=['svc_month'], cardinality='1:N', role='service month (period anchor)', approval='approved', kind='join'),
    dict(id='r7', **{'from': 'calendar', 'to': 'claim_event'}, keys=['paid_month'], cardinality='1:N', role='paid month', approval='proposed', kind='join', inactive=True),
    dict(id='r8', **{'from': 'provider', 'to': 'claim_event'}, keys=['billing_npi'], cardinality='1:N', role='billing', approval='approved', kind='join'),
    dict(id='r9', **{'from': 'diagnosis', 'to': 'claim_event'}, keys=['dx1'], cardinality='1:N', role='primary', approval='approved', kind='join'),
    dict(id='r10', **{'from': 'payer', 'to': 'claim_held'}, keys=['payer'], cardinality='1:N', role='', approval='approved', kind='join'),
    dict(id='r11', **{'from': 'calendar', 'to': 'claim_held'}, keys=['svc_month'], cardinality='1:N', role='service month', approval='approved', kind='join'),
    dict(id='r12', **{'from': 'cutoff', 'to': 'claim_event'}, keys=['learned_at <= as_of'], cardinality='clock', role='knowledge clock', approval='approved', kind='clock'),
    dict(id='r13', **{'from': 'member_crosswalk', 'to': 'member'}, keys=['source', 'payer_member_id'], cardinality='N:1', role='identity link (rows with history)', approval='approved', kind='identity'),
    dict(id='d1', **{'from': 'bb_eligibility', 'to': 'member_month'}, keys=['R-ENDDATE-BB', 'R-MM-ANY'], cardinality='derives', approval='approved', kind='derivation'),
    dict(id='d2', **{'from': 'hw_eligibility', 'to': 'member_month'}, keys=['R-ENDDATE-HW', 'R-MM-ANY'], cardinality='derives', approval='approved', kind='derivation'),
    dict(id='d3', **{'from': 'ec_eligibility', 'to': 'member_month'}, keys=['R-ENDDATE-EC', 'R-MM-ANY'], cardinality='derives', approval='approved', kind='derivation'),
    dict(id='d4', **{'from': 'bb_claims', 'to': 'claim_event'}, keys=['F-A1 replacement fold'], cardinality='settles', approval='approved', kind='derivation'),
    dict(id='d5', **{'from': 'hw_claims', 'to': 'claim_event'}, keys=['F-A2 delta fold'], cardinality='settles', approval='approved', kind='derivation'),
    dict(id='d6', **{'from': 'ec_claims', 'to': 'claim_event'}, keys=['F-A3 void and rebill'], cardinality='settles', approval='approved', kind='derivation'),
    dict(id='d7', **{'from': 'bb_claims', 'to': 'claim_held'}, keys=['F-A4'], cardinality='holds', approval='approved', kind='derivation'),
    dict(id='d8', **{'from': 'hw_claims', 'to': 'claim_held'}, keys=['F-A4'], cardinality='holds', approval='approved', kind='derivation'),
    dict(id='d9', **{'from': 'ec_claims', 'to': 'claim_held'}, keys=['F-A4'], cardinality='holds', approval='approved', kind='derivation'),
    dict(id='d10', **{'from': 'bb_claims', 'to': 'intake_claim_header'}, keys=['raw rows'], cardinality='copies', approval='approved', kind='intake'),
    dict(id='d11', **{'from': 'hw_claims', 'to': 'intake_claim_header'}, keys=['raw rows'], cardinality='copies', approval='approved', kind='intake'),
    dict(id='d12', **{'from': 'ec_claims', 'to': 'intake_claim_header'}, keys=['raw rows'], cardinality='copies', approval='approved', kind='intake'),
    dict(id='d13', **{'from': 'member_month', 'to': 'derived'}, keys=['denominator'], cardinality='feeds', approval='approved', kind='derivation'),
    dict(id='d14', **{'from': 'claim_event', 'to': 'derived'}, keys=['numerator'], cardinality='feeds', approval='approved', kind='derivation'),
]

ENT = {
    'bb_eligibility': dict(name='bb_eligibility', layer='source', family='BB', grain='source span row'),
    'bb_claims': dict(name='bb_claims (7 loads)', layer='source', family='BB', grain='claim version + lines'),
    'hw_eligibility': dict(name='hw_eligibility', layer='source', family='HW', grain='source span row'),
    'hw_claims': dict(name='hw_claims (7 loads)', layer='source', family='HW', grain='adjustment row + lines'),
    'ec_eligibility': dict(name='ec_eligibility', layer='source', family='EC', grain='source span row'),
    'ec_claims': dict(name='ec_claims (7 loads)', layer='source', family='EC', grain='icn row + lines'),
    'intake_claim_header': dict(name='Intake: claim headers', layer='intake', family='ALL', grain='raw header row (unadmitted)'),
    'member_crosswalk': dict(name='Member crosswalk', layer='reference', family='RF', grain='payer id × validity'),
    'member_month': dict(name='Member month', layer='store', family='ALL', grain='member × payer × month', form='materialized'),
    'claim_event': dict(name='Claim event (settled)', layer='store', family='ALL', grain='one settled chain', form='tall_partitioned'),
    'claim_held': dict(name='Held chains', layer='store', family='ALL', grain='one held chain', form='tall'),
    'derived': dict(name='Ratios (derived)', layer='semantic', family='ALL', grain='query grain', form='rollup'),
    'member': dict(name='Member', layer='store', family='ALL', grain='one person', form='wide_view'),
    'payer': dict(name='Payer', layer='store', family='ALL', grain='one payer', form='wide_view'),
    'calendar': dict(name='Calendar', layer='store', family='NONE', grain='one month', form='wide_view'),
    'cutoff': dict(name='Report cutoff', layer='reference', family='RF', grain='one cutoff'),
    'provider': dict(name='Provider', layer='reference', family='RF', grain='one provider', form='wide_view'),
    'diagnosis': dict(name='Diagnosis code', layer='reference', family='RF', grain='one code', form='wide_view'),
    'stay_event': dict(name='Stay event (not built)', layer='store', family='ALL', grain='one stay'),
}

HIER = [dict(child='month', parent='year', kind='rolls_up_to', approval='approved', came_from='calendar'),
        dict(child='provider', parent='specialty', kind='rolls_up_to', approval='approved', came_from='providers.csv'),
        dict(child='plan', parent='payer', kind='rolls_up_to', approval='proposed', came_from='*_eligibility.csv'),
        dict(child='settle_rule', parent='payer', kind='rolls_up_to', approval='approved', came_from='F-A1..F-A3')]
for f in F:
    par = next((h['parent'] for h in HIER if h['child']==f['id']), None)
    f['hierarchy_parent'] = par
    f['hierarchy_capable'] = 1 if (par or any(h['parent']==f['id'] for h in HIER)) else 0
out = dict(sem_hierarchies=HIER, sem_fields=F, sem_display_paths=P, sem_context=C, sem_pairings=PR, sem_relationships=R, entities=ENT,
           sources={'BB': dict(name='Bluebonnet Mutual', kind='Commercial', corrects='replacement (F-A1)', end_date='inclusive; blank = open'),
                    'HW': dict(name='Heronwood Advantage', kind='Medicare Advantage', corrects='deltas (F-A2)', end_date='exclusive; 9999-12-31 = open'),
                    'EC': dict(name='East Calder Medicaid', kind='Medicaid', corrects='void and rebill (F-A3)', end_date='inclusive; 12/31/2099 = open; MM/DD/YYYY'),
                    'RF': dict(name='Reference', kind='Codes, providers, rules', corrects='', end_date='')})
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dictionary.json'), 'w'), indent=1)
print(len(F), 'fields', len(C), 'context rows', len(PR), 'pairings', len(R), 'relationships')
