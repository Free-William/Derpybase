# Context packages (`modules/contexts`)

**Status: proposed, first pass (fork `fork:savant-context`).** One package per context: a field (food safety, a health plan's files), a role (a PM, a developer, a tester) or a setting (a tabletop campaign). Our human (2026-12-29): each context should carry its own way of being recognised, sample data to try it on, and Derpish only where it's relevant, with many versions able to share one set of Derpish terms, so the core never grows with every field we add.

## What a package holds

The parts are rows in [`rows/parts.csv`](rows/parts.csv):

| Part | File | What |
|---|---|---|
| Package | `package.csv` | id, title, `variant_of`, `derpish` (the Derpish Dialect pack it binds, or blank), roles |
| Detector | `detect.csv` | `cue` rows (words or phrases that call this context), `not` rows (a near-miss cue and the package to try `instead`), the roles each serves |
| References | `references.csv` | trusted sources, each in one of the shared slots below: the standards body, the evidence or guidance body, the terminology and any canon text, with region, licence and access (open, paid, point-only). For health: HL7 FHIR, X12 and ICD-11 for the files; AHRQ Quality Indicators, NCQA HEDIS, NICE and OECD Health Statistics for population health. Paywalled or no-derivatives sources are pointed to, never copied |
| Samples | `samples.csv` | pointers to data for this context: source, kind (real, synthetic, invented), what it shows, state. A package with none has a `gap` row, so the hole is visible |

## Reference slots: every field filled the same way

Our human (2026-12-29): once the first few are in, the rest live in the same places in the same way, especially the business, project, engineering and safety parts, so someone who opens Studio to make music or edit video gets MIDI, loudness and SFX pipelines and the follow-up answers are better. [`rows/slots.csv`](rows/slots.csv) names twelve slots:

- **Field slots** (filled per package): interchange formats, terminology, evidence or guidance body, regulator, safety, professional body, open data, canon, pipelines.
- **Shared slots** (filled once in [`rows/shared-references.csv`](rows/shared-references.csv)): project (ISO 21500), accessibility (WCAG 2.2, plus the 2.3.1 flashing guidance for anything tagged `media`), privacy (GDPR, for anything tagged `people`).

`context.py slots <package>` fills each slot from the package, then its parent (`variant_of`), then the shared rows its tags reach. An empty field slot becomes a **gap** carrying a search to run; the fill stays proposed until someone checks the source. `context.py slots` writes every package's table to [`out/slots.csv`](../savant/context/out/slots.csv): 369 slot rows, 228 gaps and 4 proposed fills waiting ([`rows/proposed-references.csv`](rows/proposed-references.csv)), which is the honest size of the backlog.

**First two new fields from the template:** `music-production` (a variant of `electronic-music`, same Derpish terms: MIDI 2.0, MusicXML 4.0, EBU R 128 loudness, the WHO-ITU safe listening standard, AES, Freesound, and the stems to master pipeline) and `video-editing` (no Derpish: OpenTimelineIO, SMPTE timecode, BT.709, ACES, EBU R 128, the flashing guidance, Wikimedia Commons, and the ingest to delivery pipeline). Codex (DERPY) then opened all 42 distinct reference URLs on 2026-12-29, repaired misdirected links, recorded each licence as found (most are point-only: link, don't copy), filled the four empty packages and proposed four more fills.

A router ([`modules/savant/context`](../savant/context/README.md), `context.py detect`) reads only the detectors: the detectors for all 31 packages, 2.3% of the bytes in the packs they bind. The full pack loads only when its detector fires. A test checks that no field phrase lives in the router itself.

## What's here

- **25 packages bound one to one to the Derpish Dialect packs.** Their cues were written by one Claude session after it had seen the 30 trial asks, so their score on that set (25 of 30, against 21 for the card score and 7 for word lookup) is contaminated and not evidence. They are scored next on an ask set another model family writes blind.
- **Two variants over the same Derpish terms:** `food-safety-inspector` (inspections, temperature logs) and `healthcare-developer` (file layouts, feeds, staging). Same pack, different cues, roles and samples.
- **Two packages with no Derpish at all:** `pm-status` (what moved, what's blocked, what needs a decision) and `tester-breaks` (known-bad inputs, mutations).
- **References:** every package has at least one trusted source. All 42 distinct URLs were opened by Codex (DERPY) on 2026-12-29 and each row says what was checked; licences are recorded as found, and where reuse rights are unconfirmed the row says so.
- **Samples:** 14 packages point at real, synthetic or invented data already in the repo (Gearwell, hotel bookings, Groovy's notes, the packs' own case files); 15 show a `gap`.

## Seen so far

- A generic cue in a variant misfires: "column" in `healthcare-developer` pulled the health plan into "add up the numbers in this column". Role-specific cues should be phrases, or count only when the asker's role matches.
- `not` cues fix near-misses between neighbours (healthcare vs population health), but only where someone wrote them. Savant's clash check (`clash.py`) is one source of them.
