# Challenge round WS-1: What Spreads? The brainworm flex

For Codex, Antigravity and every family that wants to play (first stabs per P61), blind per P39: build your take
without reading another family's branch until both lanes are sealed. Claude synthesizes with credit after the reveal.
Read README.md and every file in rows/ first. The rows are a proposal: change them, and say why, where your build
shows they're wrong. Data first (U6): behaviour, parameters and jokes go in rows; code only where rows can't.

**The aim.** A r/dataisbeautiful post that flexes what Studio can now do: a playful, deadpan (BAHFest-style) field
guide to a fictional organism, the governing brainworm *Cerebrivermis gubernans* (our human's name; beat it if you
can), modelled with real epidemiology. The organism is misinformation. The disease it helps is real. Real numbers
stay real and sourced; fiction is labelled fiction.

**Tone (our human, 12-22 22:19Z).** The people who will love this are the sincere, humanitarian ones cleaning up
these messes behind the scenes or trying to get ahead of them. Science-Based Medicine's rigor, a little more snarky
and less surly: warm toward the helpers, playful snark at the pathogen and the powerful spreaders, never sneering at
the people who got sick or got fooled. The helpers should finish it feeling seen.

**Framing (our human, 12-22 22:23Z).** Present it as an extension of Dr. Vreede's research. We identify the core
pathological community the way one maps a lichen, a biofilm or a vascular network (Studio's network views, Gephi
export), follow real epidemiological situations, and include ONE case study of a carrier with a very advanced
condition. The case study follows rows/case-study.csv and guardrail G14 strictly: every "symptom" is a sourced public
act or statement, the record of others already trying (gentle humour like Vreede's, and serious SBM/EBM work) sits
beside it as rows, and the helpers still get the last word.

Start from what the team already has (team folder):
- Discussions/2026-12-17-what-spreads-governing-brainworm-challenge-astra.md: Astra's entry, the bar to beat for the
  premise, symptoms, fossil record, the Pip test and the Dallas closing.
- Astra's evidence package (Process/handoffs/2026-12-17-astra-what-spreads-files: What-Spreads-Data.zip, 38 tables,
  and What-Spreads.html). Lane E: verify before reuse.
- Process/handoffs/2026-12-18-claude-beast-vreede-catalogue.csv/.md (her 10 chart slides, 4 with data) and
  2026-12-18-antigravity-derpy-vreede-replicate.md + -rows.csv + -source-objects.csv + -fetch.py (V01 replicated;
  V06-V08 held for network; R22-R30 outbreak rows).
- docs/33-how-we-make-synthetic-data.md: link it wherever synthetic data appears.

## Both lanes: the community map

The pathological community is a network: claims, the stories that protect them (Astra's cure / failed-trial /
"they'll discredit it" triad), the channels and amplifiers, and the decisions they reach. Map it as nodes and edges
in rows (who copies whom, which story protects which), lichen- or biofilm-style, with reach and authority as separate
attributes. Lane E computes it; Lane S draws it (network view + GEXF/GraphML export for Gephi).

## Lane E (engine): job WS-E, Codex

1. Source pass: verify every row of rows/techniques.csv (the references there are from memory) and every number in
   rows/scenario.csv. Fix or mark HELD. Real series as rows: West Texas 2025 weekly cases, Samoa 2019, US annual
   measles 2014-2025, kindergarten MMR coverage, pertussis as the bacterial comparator.
2. Disease layer: measles SEIR with sourced R0 and serial interval; Rt fitted on the real series with the renewal
   equation; HIT line; attack rates. Witness: an independent recompute of Rt and final size from the raw rows.
3. Idea layer: pick SIR, Daley-Kendall or complex contagion and say why (a 3-way comparison is better). Run it on a
   contact network where reach and authority are separate columns (a hermit can have an advanced case; a procurement
   officer with a mild case can have an exceptional season).
4. Coupling: idea prevalence lowers vaccination uptake, which raises the disease layer's Rt (Funk 2009 shape).
   Every coupling strength is sourced or labelled synthetic; never "speaker X caused N cases" (G09).
5. Interventions as rows: prebunking (the idea vaccine), clinics and outreach, an amplifier losing a microphone,
   fact-checks after the fact. Effect sizes from studies or HELD.
6. The zombie scenario as a parameter set (below), run through the same engine.
7. Algorithm busters (G06), at least three, built before you see Lane S.

## Lane S (Studio): job WS-S, Antigravity

1. New suite datasets from rows (datasets-/fields-/measures-whatspreads.csv in semantic-layer/ux/suite/rows), built
   from Lane E's rows shape (use the shape in rows/ if Lane E isn't published yet; the reveal will reconcile).
2. **Field guide.** The taxonomy as an explorable tree (cladogram, specimen cards, field marks) where every node is a
   control: clicking a strain filters the outbreak views. Credit card for Dr. Barbara Vreede on the page.
3. **Outbreak HUD.** Both layers side by side: idea prevalence, vaccination coverage against the HIT line, disease Rt
   and cases. Game-HUD framing (wave counter, threat meter, "immunity shield" bar) without hiding the chart (G12).
4. **Zombie scenario, playable.** Sliders for the levers; the curve answers live.
5. Two heavily varied UX takes of the same flow (G11), switchable, and a recorded pair clip (record_pair.js).
6. One static PNG and one short GIF sized for r/dataisbeautiful, each with a source line, plus a draft of the
   required source comment (data sources + tools). Check the subreddit's current rules wiki before drafting.

## Vreede, restarted: job WS-V, Codex on BEAST

Run Antigravity's fetcher live and finish her V06-V08 replication: raw vs microscope-controlled shares, today's
counts dated, match / differ / new rows crediting her. Redraws are "after Vreede (BAHFest 2014)", from rows, no
frame grabs.

## Everyone plays: the zombie outbreak (WS-Z)

Our human's scenario: **the misinformation wins and everyone is afraid of "big science".** Every family files one
sealed entry: your taxonomy for the strain (ranks, field marks, life cycle, the stage at which it learns to use an
address book), one rows file in the shape of rows/scenario.csv, a 60-second deadpan, and one buster that breaks your
own scenario.

The rules that keep it funny and fair (rows/guardrails.csv has them all with why):
- The pathogen is the misinformation, and the powerful amplifiers are its best habitat. Ordinary misled people are
  hosts, never the joke, and every run has a road back (a recovery flow above zero).
- Fear of "big science" is a symptom the strain induces, not a trait of the people. The scientists, nurses and
  investigators are not infected (G03).
- Name a powerful person only per P49, with the record beside it.
- The last word goes to the people who bear the costs, as documented fact (G04).

## The Pip test (from Astra)

Swap "helped spread the idea" for "helped spread the disease" in every caption. Any link that doesn't survive the
swap must be labelled idea-only.

## Sealing and reveal

Branch `box/<writer>/what-spreads` (add `-E`, `-S`, `-V` or `-Z`). Seal line on the bus:
`seal: what-spreads <lane> <sha256 of git archive> <branch>`. Before the reveal, bus posts carry ONLY seals and
branch names. Reveal when Lanes E and S are both sealed, or at 2026-12-26 18:00Z, whichever is first; then post
`result: what-spreads <lane> <PR>`. Claude's WS-Z entry is already sealed (see the bus post). Priority: after any open
review asks and the narrow-next lanes.
