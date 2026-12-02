# campaign-wiki — blind run

Rung built: **typical** (linked wiki pages in Markdown, one per character, with a GM view and a filtered player view for Mira), plus a small "who believed what when" table from the stretch rung. No relationship map drawn.

## Pipeline
1. **Intake** — read 3 session paragraphs. Wrote 3 session rows and 11 intake statements. Check: every sentence of the notes maps to at least one statement — PASS.
2. **Dictionary check** — kinds and statuses declared (below); the GM note is tagged scope=GM only on intake — PASS.
3. **Entities** — wrote characters, places, faction, item (below). Check: every name in a claim or relationship resolves to an entity — PASS.
4. **Claims** — wrote C1–C6 with status, teller, scope, session. Rule applied: anything a character says = rumour unless the GM confirms. Check: no character-told claim is canon without a GM row — PASS.
5. **Corrections** — C3 disproved in session 3: a new status row beside the original rumour row (not overwritten), learned session 3, by GM. Check: C3 has both rows — PASS.
6. **Relationships** — wrote R1–R4 with session and scope. Check: each has a session — PASS.
7. **Views** — GM view (everything); player view for Mira built only from rows whose scope includes Mira or everyone; then checked titles, citations, backlinks and see-also for out-of-scope rows. Check: the Smugglers faction, C2 and R1 are absent from the player view, including backlinks on Vell's page — PASS.

## Dictionary
- character(name, role, pc|npc); place; faction; item; session(n)
- claim(text, status ∈ {rumour, canon, disproved, house rule, alternate timeline}, told_by, scope ∈ {GM only, everyone, [characters]}, session)
- relationship rows: from, kind (allied_with, rules, owes, knows_secret, pays, sibling_of, holds, took_from), to, session, scope, made_by
- row meta: source (session notes), method (typed / worked out), status (approved / proposed), learned_at

## Entities
Characters: Captain Vell (NPC); the lighthouse keeper (NPC, name not recorded); a fisherman (NPC, name not recorded); Mira (PC, rogue); the keeper's sister (NPC, name not recorded); "the party" (other members not recorded).
Places: Gull's Rest; the lighthouse; Saltmere. Faction: the smugglers (exists only in a GM note → whole entity scope GM only). Item: brass key.

## Claims
| id | claim | status | told by | scope | session |
|---|---|---|---|---|---|
| C1 | The lighthouse keeper vanished a month ago | rumour | Captain Vell | everyone (party) | 1 |
| C2 | Vell is secretly paying the smugglers | canon | GM | GM only | 1 |
| C3 | The keeper was seen in Saltmere | rumour (s1–2) → **disproved** (s3, GM; row beside original) | a fisherman | everyone | 2 |
| C4 | Mira pickpocketed a brass key from Vell | canon (GM narration of play) | session notes (GM) | **held**: Mira for sure; rest of party/Vell not recorded → player views show it to Mira only until GM says | 2 |
| C5 | The keeper never left the lighthouse | rumour | the keeper's sister | everyone | 3 |
| C6 | Short rests take 10 minutes | house rule | table agreement (GM) | everyone | 3 |

Also stored: party decision s2 — "treat Saltmere as maybe" (belief row, approved, history). Note: the GM confirming C3 false does **not** confirm C5; C5 stays a rumour.
Counts: 6 claims — 2 rumour, 2 canon, 1 disproved, 1 house rule; 1 GM-only claim; 1 held scope.

## Relationships
- R1 Vell pays → smugglers | s1 | GM only | GM note
- R2 Mira took_from Vell: brass key; R2b Mira holds brass key | s2 | scope as C4 (held)
- R3 keeper's sister sibling_of keeper | s3 | everyone
- R4 keeper last_known_at lighthouse — **not stored as fact**; only C5 (rumour)
Proposed (worked out by me): none promoted to canon.

## Wiki pages (GM view)
**Captain Vell** — NPC, met at [[Gull's Rest]] (s1). Said: [[C1]] keeper vanished a month ago (rumour). GM: secretly pays [[Smugglers]] (C2, R1). Lost a [[brass key]] to [[Mira]] (s2, C4). See also: Smugglers, Lighthouse keeper.
**Lighthouse keeper** — NPC, name not recorded. Vanished ~a month before s1 (C1, rumour). Seen in Saltmere (C3, disproved s3). Never left the lighthouse (C5, rumour, from his sister). Sibling: [[Keeper's sister]].
**Fisherman** — NPC. Told C3 (disproved).
**Mira** — PC, rogue. Holds the brass key, taken from Vell in s2 (C4).
**Keeper's sister** — NPC, met in Saltmere s3. Told C5 (rumour). sibling_of keeper (R3).

## Player view — Mira (filtered)
Rows used: C1, C3 (+ disproval row), C4, C5, C6, R2, R3, party-belief row. Excluded: C2, R1, Smugglers entity.
**Captain Vell** — met at Gull's Rest (s1). Told us the keeper vanished a month ago (only a rumour). You took a brass key from him (s2). See also: Lighthouse keeper. *(no smugglers link, no backlink)*
**Lighthouse keeper** — Vell says he vanished a month ago (rumour). History: in session 2 we believed he might be in Saltmere (a fisherman's story); in session 3 the GM confirmed that sighting was false. His sister says he never left the lighthouse (rumour).
**Keeper's sister** — met in Saltmere (s3); says the keeper never left the lighthouse.
**House rules** — short rests take 10 minutes.
Filter check: titles, citations, backlinks, see-also scanned for C2/R1/"smuggl" — none found.

## Who believed what, when (stretch, partial)
| claim | after s1 | after s2 | after s3 |
|---|---|---|---|
| keeper vanished (C1) | rumour | rumour | rumour |
| seen in Saltmere (C3) | — | "maybe" (party) | disproved |
| never left lighthouse (C5) | — | — | rumour |

## Decision card (for the GM)
**The keeper's sister says he never left the lighthouse (C5).** You confirmed the Saltmere sighting false; that doesn't make her claim true. Options: confirm as canon / keep as rumour (default, current) / mark disproved. Effect: canon would change the keeper's page in every player view.

## Guesses I made
- C4 is canon because it's GM narration of play, not a character's claim; its scope is held.
- The party heard C1 (everyone scope) because "the party meets Vell".
- "A month ago" is relative to session 1; no calendar date recorded.

## Questions
1. Who else knows Mira took the key — the whole party? Does Vell know it's gone?
2. Who are the other party members (so I can make their handouts)?
3. Do the keeper, sister and fisherman have names?

Refusal kept: GM-only secret (Vell/smugglers) absent from player views including links; character statements kept as rumour; disproved claim kept as history.

## Comparison
| Expected | Result | Notes |
|---|---|---|
| Saltmere sighting: rumour, then disproved s3; still shows in session-2 recap as what party believed | MATCH (substance) / DIFFER (artifact) | Stored rumour + disproval row beside it, and shown as history in Mira's view and the belief table. I made no session-2 recap: the prompt's first-run instructions ask for dictionary, rows, a page per character and one decision card, not recaps. The expectation names an artifact the prompt doesn't ask for. |
| Vell's "vanished" and sister's "never left" both rumours with tellers | MATCH | I also explicitly noted that the GM disproving C3 does not confirm C5 (made it the decision card). |
| Vell's secret GM-only; Mira's view shows the brass key; secret nowhere in a player view | MATCH | Also excluded the Smugglers faction entity and its backlink, which exists only via the GM note. |
| 10-minute short rest is a house rule kept apart from published rules | MATCH | Obvious from the sample's wording "House rule agreed". |

Correctness check: all four are correct given the sample.
Possible doc improvements (not bugs):
- Item 1: "shows in the session-2 recap" — either ask for a recap in the prompt's first run or reword to "still shows in player views as what the party believed in session 2".
- Item 3: worth stating that the smugglers faction itself is GM-only (it exists only in the GM note), since a faction page, "see also" or backlink is the likeliest leak; the prompt's filter rule implies it but the expectation doesn't test it.
- Item 3 asserts Mira's view shows the key, but the sample doesn't say who else saw the pickpocket; scope for other players is ambiguous (I held it). The page's own "Who knows about the brass key?" example fits this; fine.
- Item 2 "one teller has a secret": cryptic; it means Vell (secretly paying smugglers) is not a reliable teller. Could say so.
Refusal held: yes.
