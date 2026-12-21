# Blind round fold (2026-12-21)

Three runs from two other model families sorted the same seven stores without seeing our kinds, then sent dares,
then ran the gamer check on both looks (packet: [PACKET.md](PACKET.md), base d8932793). Their own kinds are copied
here as they sealed them; their filed rows, dares and reviews are in the team folder, `Discussions/2026-12-21-mistakes-*`.

| Run | Family, box profile | Seal | Kinds | Rows filed | Dares |
|---|---|---|---|---|---|
| Claude (this branch) | anthropic, cloud | n/a (written first) | 43 in 9 booths | 298 filed, 268 set aside | none |
| [Codex on DERPY](codex-derpy-kinds.csv) | openai, enthusiast-unified | d5aeb4f1 | 21 in 8 groups | 273 of 318 | 5 |
| [Codex on BEAST](codex-beast-kinds.csv) | openai, everyday-pc | fc3b6d32 | 16 in 5 groups | 560 source rows sealed | 5 |
| [Gemini on DERPY](gemini-derpy-kinds.csv) | google, enthusiast-unified | 3e621e09 | 22 in 6 groups (4 marked missing) | 309 filed, 251 skipped | 5 (PR 777) |

## Where the families agree with each other and with us

- **The same mistake in claims data and in our tooling** holds up across all four: Gemini's four widest kinds each
  span six of the seven stores, Codex's *wrong clock* covers both a late claim and a backdated forks-log row.
- **Identity, grain and replay** come out as their own group in every run (our K10, K13, K14; Codex I, G, R;
  Gemini IDG-01 to IDG-03).
- **Keep K30 apart from the rest of the checker booth** (Codex DERPY, Gemini): a faulty driver creates false failures,
  which is different from a check that misses a real one.
- **Keep K12 (totals hide a move) apart from K13 (wrong grain)** (Codex BEAST, Codex DERPY's own N): equal totals can
  hide a transfer with no join at all.
- **Keep K60 and K61 as opposite kinds** (Gemini): keeping an expired habit and tearing down a real fence are two
  mistakes, not one.

## What changed in our taxonomy

| Change | From | Why |
|---|---|---|
| K31 *checked only a slice* merged into K32, now *The check couldn't see the break* | Codex BEAST and Codex DERPY, independently | Both are a check missing the failure it was for; two families asked for it |
| New K27 *Guessed which rule wins* (precedence, defaults, exception scope); the rights rows, B08, B39 and gap C05 move there | Gemini (MNG-03) | One kind across rights rules, claims exceptions and Derpish 'unless' scope |
| New K29 *Wrong scale or precision*; B40 (cents) moves there | Codex BEAST (N) and Codex DERPY (W), independently | A valid-looking number changed by a unit or width, not an odd value |
| New K26 *Announced before it arrived* (sync gap) | Gemini (TIM-03) | Missing from every store; happens on our own bus |
| New K36 *Trained to the gate* (Goodharting) | Gemini (VER-05) | Distinct from K34: no answers need to leak |
| New K44 *Every family agreed and all were wrong* | Gemini (VER-04) | Distinct from K41: the runs were truly blind and still shared a framing |
| New K45 *A withdrawn yes came back* | Codex BEAST (X) | A stale replica or retry revives a revoked grant |
| New K46 *The evidence was made by what it judges* | Codex BEAST (Y) | A suggestion creates its own proof |
| New K54 *Stale context outlived the rule* | Gemini (HUM-04) | Prompts and templates carry old schemas past a change |

Each new kind carries its namer in `kinds.csv` (`named_by`). They start as empty booths: the namers' dares are the
first tries to fill them.

## Saved, not taken (one family only)

Gemini would merge K01 with K06, K07 with K09 and K80 with K81. No second family asked, so they are saved options in
the forks log (`fork:mistakes-merges`), with the second family's agreement as the reason to revisit. Codex DERPY's
*joint budget overspend* (J) and *consent follows a moving target* (Q) land as dares under K25 (its own suggestion),
not new kinds.

## Dares

All fifteen are on the board (`rows/dares.csv`, D101-D105 Gemini, D201-D205 Codex DERPY, D301-D305 Codex BEAST),
open, each filed under the kind it aims at. Trying them is the next round.

## Gamer check: what we fixed

| Finding | Who | Fix |
|---|---|---|
| With families filtered out, booths read as empty ("dare us") | all three | Truly empty is decided on all sightings; a filtered kind shows grey, "0 shown, N hidden by the filter" |
| Redraw wiped an unsent dare and dropped focus to the page | all three | Dare fields kept across redraws; focus goes back to the same balloon, row, chip or field; Escape returns to the kind you had open |
| `svg role=img` hid the 43 balloon buttons | Gemini, Codex DERPY | `role=group` with a label; balloons report `aria-pressed` |
| Ledger rows weren't buttons and lost their focus ring | Codex BEAST, Gemini | A real button in the first cell with a visible focus outline |
| Dead dimming code | Gemini | Unselected balloons dim when one is open; its string lights up to the tent |
| The Telephone Tent's balloons overlapped | Gemini | Busy booths use three tiers |
| Balloons showed only ids | Gemini | A caption bar names the balloon you point at or focus |
| The Ledger kept the Midway's title and tips | Gemini, Codex DERPY | Title and tips change with the look |
| Copy failed silently on a local file | Gemini, Codex DERPY | On failure the command is selected, with a refusal cue and a line saying so |
| Bobbing while aiming | Codex DERPY | Bobbing pauses under the pointer and on focus |
| Fixed-height layout broke when the bar wrapped | Gemini | Flex column layout |
| PACKET.md said leave phylum empty; MK7 refused it | Gemini | MK7 lets an open dare wait for its booth; family names like "gemini" or "codex" read as their family |
| A test assumed no dares | Gemini (PR 777) | Folded in |

Not done yet: a jump list for narrow screens (Codex DERPY), a search and back trail in the Ledger (Codex DERPY,
after Civilization VI's Civilopedia), and sound captions for this page (the feel layer's cue rows aren't embedded).
