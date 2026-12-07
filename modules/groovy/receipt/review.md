# Rowdy review (fresh reviewer, no code changed)

> **Name:** this toy was called Rowdy until 2026-12-07, when it was renamed Groovy (and `modules/rowdy` became `modules/groovy`). This receipt is kept exactly as written, so it still uses the old name and paths.

Driven with Playwright against rowdy.html from disk: desktop 1280, phone 390 (touch), reduced motion, keyboard, right-click, export/import. Scratch scripts are in /tmp/rowdy-review/ (t1-t3.js, screenshots there too). No console errors or page errors in any run.

## Verdict

Rowdy is unusually complete and solid for a one-file toy. Step grid, 9 channels, patterns (new, duplicate, clear, delete, steps 16 and up), per-step dials (velocity, pitch, gate, chance, ratchet), a piano roll for melodic channels, a mixer with echo, reverb, master low-pass and limiter, a song timeline with drag, loop range, undo/redo, and CSV, WAV and MIDI export all work and persist across reload. The CSV export imports back cleanly and a bad file is refused with a plain message. Sound is off by default and the choice is remembered, and the audio graph (per-strip low-pass, master tone low-pass, compressor as limiter, 0.85 master level) is tasteful on paper. The weak spots are the third bar's edges: the phone grid is a 24x30 px scrolling target, reduced motion removes the balls entirely and leaves no flow cue, keyboard Tab order is 600+ stops long because every piano-roll cell is tabbable, and the export buttons are hidden inside a collapsed "Edits" panel whose label gives no hint. Game feel is good (press/hover scale, pulse on beat, knobs, meters) but the balls are small, sparse, and nearly all land only on struck cells, so "balls flowing through the beats" reads more like pings than flow.

## Findings

1. **Medium - Exports are hidden under a panel called "Edits".** Saw: CSV, WAV, MIDI, edits CSV and Import live inside `details.rw-history` (summary "Edits: 0 of yours - 207 rows in all"). Repro: load page, look for Export; nothing says export. Count: 2 clicks plus a scroll past the mixer. Fix: put an "Export" menu (CSV / WAV / MIDI / Import) in the header beside undo/redo, and keep Edits as history only.

2. **Medium - Reduced motion removes the balls completely.** Saw: with reducedMotion 'reduce', `.rw-balls` canvas is never created; only the CSS blanket `*{transition:none;animation:none}` applies. Playing then shows only the playhead column stepping. Repro: emulate reduce, press Play, screenshot (/tmp/rowdy-review/rm.png). Fix: in reduced motion, still show the flow, but as discrete non-moving cues (a ball dot that appears on the struck cell for one step, no travel, no pulse), or a static coloured ball per hit that fades by opacity only. Respecting the preference should reduce motion, not remove the feature.

3. **Medium - Phone grid is cramped and sideways-scrolling.** Saw at 390 px: steps are 24x30 px (below the 44 px touch guideline), grid scrolls inside its panel (inner 569 px in a 376 px box), velocity bars are 24 px wide, M/S buttons 24x20 px, piano-roll cells 24x16 px, loop handles 12x22 px. Page itself does not overflow (390/390). Fix: at narrow widths show 8 steps per page (page 1/2 toggle) or make cells at least 36 px wide with the channel head sticky on the left; give M/S and loop handles 36 px+ hit areas (padding or ::after).

4. **Medium - Tab order is 600+ stops.** Saw: 603 focusable stops on load, because every `.rw-pc` piano-roll cell and every `.rw-kl` key label is tabbable, plus all velocity bars. Repro: press Tab repeatedly after reaching the grid. The step grid itself is good (roving tabindex, arrows, Home/End, Enter, Shift+F10 menu, digits 1-9 pick a channel). Fix: give the piano roll the same roving-tabindex pattern as the step grid (one tab stop, arrows inside), likewise the velocity bars, and add a skip link ("Skip to song / mixer").

5. **Medium - Balls are sparse and read as pings, not flow.** Saw: 3-5 small balls at any moment, one per just-struck cell, mostly dull brown/olive on the saturated cells (kick red, clap olive); they do not travel between cells, and the pixel count of the layer drops after the first beat (4884 -> 3867 in my samples). Repro: Play on Groove, screenshot (/tmp/rowdy-review/play.png). Fix: spawn balls on hit, then let them arc along the row to the next hit with an eased trajectory and a short trail; use the channel colour with a white highlight so they pop against their own cell; give hot hits (velocity > 0.8) a bigger ball. Cap at ~24 for performance.

6. **Low - Deleting a pattern silently removes its song sections.** Saw: deleting Break took the song from 6 to 5 sections, no confirm and no message beyond the undo. Undo restores both (checked). Fix: say so in the live message and a toast ("Break deleted, 1 song section removed. Undo"), or refuse while used in the song.

7. **Low - Empty or out-of-range tempo is silently clamped.** Saw: clearing the tempo field and tabbing out set 40 (the minimum), not the previous value; 300 became 240. Fix: revert to the last good value on empty, and flash the field (the refusal cue already exists).

8. **Low - Duplicate of a new empty pattern is named "Pattern 5 copy" and new patterns are not added to the song.** Expected for a pattern-only action, but the hint says "Not in the song yet" with no one-click path beside it. Fix: add a "+ Song" button next to that hint (today: click the pattern in the Song palette, which is 1 click and is acceptable, but it is far below the grid).

9. **Low - Channel names truncate in the grid head.** Saw: "Open hat" is cut to "Open ha" next to its sound select (desktop and phone). Fix: widen the head column to fit the longest name, or truncate with an ellipsis and a title.

10. **Low - No tap tempo, no keyboard-shortcut help, no velocity lane quick-paint.** Typical sequencers have tap tempo; there is no list of shortcuts (Space, 1-9, Ctrl+Z, Shift+F10, arrows) anywhere on the page. Fix: add a "Tap" button next to Tempo, and a "?" popover listing the keys.

11. **Low - Pitch/velocity are only editable for existing notes; right-click menu has no velocity or nudge.** Common but not blocking: Copy, Paste, Fill 2/4, Shift left/right, Randomize and Clear exist. Fix: add "Accent every 4" and "Velocity ramp" items.

12. **Low - Sound-off banner stays after sound is on?** Checked: it hides (hidden = true) and the choice persists after reload. No bug. Recorded so it is not re-raised.

What passed: undo/redo (Ctrl+Z, Ctrl+Shift+Z), reload persistence of steps, velocities and mixer, mute/solo (strip dims; solo leaves 8 strips off), tempo/swing/humanize/seed, song drag-reorder, Earlier/Later buttons, loop handles by keyboard, pattern switch during play (jumps cleanly), CSV round trip (207 rows, tempo restored), bad import refused, 4.5:1 text contrast scan found no failing text, focus outlines are 2 px solid everywhere I tabbed, step and slider labels are descriptive (velocity, semitones, chance, hits).

## Gamer check, short

- Feedback: hover lift, press scale .92 on steps and .97 on buttons, seeded knobs with arc, level meters, playhead pulse on the beat. Good.
- Easing and progress: playhead position text ("Groove - 4/16", "Bar 3 - Lift - 5") is clear; song timeline shows a position. Error feel: refusals have a sound cue and text, but empty tempo does not (finding 7).
- Sound (from code): per-strip low-pass, shared echo and reverb sends, master low-pass (0.62), compressor limiter at -14 dB, master 0.85, sound suspended on mute. Tasteful and safe on levels.
- Hierarchy: the grid is the hero and the page reads well at 1280. The receipt round2.png matches what I see; round1.png is an earlier, plainer layout.

## Action counts from rest (desktop; "rest" = page loaded, sound off)

| Action | Actions | Typical sequencer | Verdict |
|---|---|---|---|
| Add a step | 1 click (or Enter) | 1 | ok |
| Remove a step | 1 click | 1 | ok |
| Paint several steps | 1 drag | 1 | ok |
| Change velocity | 1 drag in the lane (first select the channel: +1 click if not selected, or digit key) | 1-2 | ok |
| Other step dials (pitch, gate, chance, ratchet) | 2 (pick dial tab, drag) | 2-3 | ok |
| Change pattern | 1 click on chip | 1 | ok |
| New pattern | 1 (+ New) | 1-2 | ok |
| Clone pattern | 1 (Duplicate) | 2 | ok |
| Change instrument | 1 (select, then pick) = 2 | 2-3 | ok |
| Mute / solo | 1 (also in the mixer) | 1 | ok |
| Set tempo | 1 click + type | 1-2 | ok, no tap tempo |
| Set swing | 1 drag | 1-2 | ok |
| Add pattern to song | 1 click on palette (drag also) | 2-3 | ok, but palette is far from the grid |
| Reorder song | 1 drag, or select + Earlier/Later = 2 | 1-2 | ok |
| Loop range | 1 drag handle, 1 click toggle | 2 | ok |
| Undo / redo | 1 key or button | 1 | ok |
| Export CSV / WAV / MIDI | 3 (scroll, open "Edits" panel, click) | 1-2 (menu) | deeper: finding 1 |
| Import | 3 (open "Edits", Import, choose file) | 2 | deeper: finding 1 |
| Tap tempo | not available | 1 | missing: finding 10 |
| Delete pattern | 1 click, no confirm | 1-2 | ok but see finding 6 |

Nothing important is missing apart from tap tempo and an obvious export entry. Context menu (right-click, long-press, Shift+F10) gives copy, paste, fill, shift, randomize, clear in 2 actions.

## Review fixes

Applied after this review, one commit each ("Rowdy fix: ..."), on branch music-rows. `node modules/rowdy/test_page.js` now runs 197 checks (was 162) and `node modules/rowdy/test_toyview.js` 60, all passing. ToyView (`toyview.src.js`) and its API are unchanged. Screenshots of the fixed page: `receipt/fixed.png` (1280 px, mid-play, balls in flight) and `receipt/fixed-phone.png` (390 px, mid-play, the grid scrolled sideways under the sticky names). Nobody has listened to it or used it on a real phone; every check is in headless Chromium.

| # | Finding | What was done |
|---|---|---|
| 1 | Exports hidden under "Edits" | **Fixed.** An "Export ▾" button in the header, beside undo and redo, opens a menu (`role=menu`) of CSV rows, WAV, MIDI and "Import CSV…". ArrowDown on the button opens it; arrows, Home and End move; Space and Enter choose; Escape closes it and gives the focus back; a click elsewhere closes it. An import from the header reports in a note at the foot of the screen, with Undo. The Edits panel keeps its own copies. Export is now 2 clicks from rest (was 3 plus a scroll), Import 3 (open, Import, pick the file). Five checks. |
| 2 | Reduced motion removes the balls | **Fixed.** With less motion the canvas stays: each struck cell gets a dot in its channel's colour (lifted, with a white ring) that fades out over about two and a half steps by opacity alone. Nothing travels, opens or scales, and `document.getAnimations()` is still empty. Notes skipped by chance get no dot. Three checks (on the cell's centre, same place and size while the opacity falls, none with full motion). |
| 3 | Phone grid cramped | **Mostly fixed.** At 700 px and under: steps are 36 px tall and at least 32 px wide (the piano roll and lane bars follow the same columns), mute and solo are 32 px square, and the channel-name column is sticky while the grid scrolls sideways (it also covers the panel padding and gap round it, so no step shows beside it). The page still never scrolls sideways at 390 px. **Not done:** the 44 px touch guideline (36 by 32 is what was asked), an 8-steps-a-page mode, bigger loop handles (still 12 by 22 px) and taller piano-roll cells (still 16 px). Four checks. |
| 4 | Tab order 600+ stops | **Fixed.** The piano roll is one tab stop with arrows inside (along the steps, wrapping, and up and down the pitches; Home and End; Enter places or removes the note and the focus stays on the cell after the redraw). Its key labels left the tab order. The lane bars are one tab stop too (Left, Right, Home, End move; Up, Down, Page Up, Page Down set the value; before, Left and Right also changed the value). A "Skip to grid" link is the first Tab stop and focuses the grid's step. 156 tab stops on load (was 603). Six checks. **Not done:** a skip link to the song or the mixer. |
| 5 | Balls read as pings | **Fixed.** Each channel's ball is always in flight: it leaves a note as it sounds and flies on an eased arc to the channel's next note, landing as that note sounds; from the last note of the bar it flies on over the bar's end and comes in again from the left, clipped to the steps. Balls are about 10 to 13 px in radius at desktop (11 to 15 at phone width), a little bigger for a harder next hit, in the channel colour lifted 30% towards white with a white highlight, a rim, a soft drop shadow, a four-ball trail and a shadow on the row. Landings get a soft flash, a ring and a burst of seven dots, all sized by velocity (ring radius 16 + 26 × velocity). The positions still come from `FlowCore.visits`; the timing is Rowdy's own, because `FlowCore.whereAt` travels at most half a gap. Bursts are capped at 60. The canvas never takes a click (checked with `elementFromPoint` under a ball). Five checks; the 2.8 position check was rewritten for the whole-gap flight. |
| 6 | Pattern delete silently removes sections | **Fixed.** "Deleted Break and the 1 song section that used it. Undo brings both back." is said aloud and shown in a note at the foot of the screen with an Undo button; the edit row's label names the sections. Two checks. |
| 7 | Empty or out-of-range tempo clamped | **Fixed.** An empty or out-of-range tempo (or seed) goes back to the value it had (not 40 or 240), the box is outlined, the refusal cue plays and the note says the range. A good tempo is now announced, so its edit row is labelled with it (before, it could borrow an older message's label). Two checks. |
| 8 | No "+ Song" beside "Not in the song yet" | **Not done** (not in this round's list). |
| 9 | "Open hat" truncated | **Fixed.** The head column is 262 px at desktop (was 236) and the sound menu 112 px; at phone width the column is 160 px. Checked whole at 1024 and 1400 px and on the phone. Two checks (plus the phone one under 3). |
| 10 | No tap tempo, no shortcut help | **Fixed.** A Tap button beside Tempo, and the T key: the tempo is the average of the last four taps (three gaps); a two-second pause starts over; the tempo follows each tap and is written as one effects row 1.2 s after the last. A "?" button in the header and the ? key open a keyboard shortcuts sheet (a modal dialog listing Space, 1 to 9, arrows, Home and End, Enter, lane and dial keys, Shift+F10, undo and redo, T, ?, Esc); Escape or Close shuts it and the focus goes back. Seven checks. **Not done:** velocity-lane quick paint beyond the drag that already exists. |
| 11 | No accent or velocity ramp in the row menu | **Not done** (not in this round's list). |
| 12 | Sound-off banner | No bug; nothing to do. |

Other changes made along the way: the header's playhead text moved to the first line (beside the name) so the header stays two lines tall at 1280 and 1400 px with the new buttons (the song-drag checks failed when it grew to three); the swing and humanize sliders are 80 px (were 96). Fix 1's commit message says "six new checks"; it added five.

Still open from this review, besides 8 and 11 and the partial items above: at phone width the sticky header is about 210 px of an 844 px screen, because the transport wraps to four lines; making it scroll away (or collapse) on phones would give the grid back a quarter of the screen.
