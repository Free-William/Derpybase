# Tabletop campaigns

Play-by-post tabletop games, made of rows. A world, its campaign, every turn and its deadline, each player's plan or journal, the GM's rulings, rival claims, characters, the in-world paper and the doodles in it are all rows in [`rows/`](rows/). A new world is a data drop, not new code. The code ([`tabletop.py`](tabletop.py), about 400 lines) only does what rows can't: it evaluates the check rows and draws a paper from its section rows.

**See it:** [`gazette.html`](gazette.html), issue 1 of *The Fair-Weather Gazette of Letters Patent*, the paper for world 2. It's generated, so change the rows, not the page.

## How a turn works

The cadence is the one Will described from VGA Planets, Front Page Sports Football Pro and the play-by-mail RPGs: everyone sends plans by a deadline, the GM resolves them together, and the result posts about a week later.

| Rows | What they hold |
|---|---|
| `worlds`, `systems` | The twelve worlds, who owns each and the form its paper takes. Every rules system has its licence and source. |
| `campaigns`, `cadence`, `turns` | A campaign has a cadence (weekly or fortnightly). Each turn opens, closes to plans, then posts results, and check C4 holds that order. |
| `plans`, `plan_kinds` | A plan (intentions, contingencies and answers to the GM's question), a journal (private motive, memory or joke, never scored) or a **pass**, which costs nothing (C9, ruling R2). |
| `rulings` | The GM's calls. A ruling with no rules reference has to be labeled a house rule (C6), and every ruling is read against the Mister Rogers card (C10). |
| `claims`, `claim_points`, `criteria` | Rival claims on the same thing. Every claim gets at least two points in its favour and admits at least one weakness (C7, C8), and the criteria are printed before anyone rules. |
| `characters`, `character_stats`, `actions`, `build_rules`, `crews` | Characters as a tall table, one stat per row with its source. C11 checks a Forged in the Dark build against the SRD's creation rules, which are themselves rows. |
| `papers`, `sections`, `items`, `series`, `series_meta` | The in-world paper. Box scores come only from `series`, columns are signed opinion, and journals print as written. C16 keeps them apart. |
| `themes`, `theme_names` | Reskin the cast without touching the game. *Everyone is a tiny kaiju* and *Everyone is stationery* ship now. The page swaps names live, and text marks a character with `{id}` so the swap reaches the prose too. |
| `art`, `art_strokes`, `art_styles` | Derpy Doodles: a brief, a caption, an image description and separate credits for idea, direction and rendering, with an AI label. This first doodle is drawn from stroke rows with a deterministic wobble, and no image model was used. The styles are fridge crayon, meeting whiteboard and stick in mud. |
| `persona_traits`, `modes`, `name_sources` | The seven personas' characters: a quirk, a tell, a background, a want and a won't for each, Atomic Robo modes, and where else names are taken. |
| `checks`, `mutants` | The 24 checks, and 21 deliberate breaks that each must be caught by the named check. |
| `mechanisms` | Which of Gemini's play-shelf mechanisms are piloted here, and where. |
| `dh01_checks`, `dh01_changes`, `dh01_same_sound` | World 1: Ember's, Rivet's and Wick's level-one sheets checked against the Daggerheart SRD 2.0, one playable change each, and how Wick's bell and Rivet's quiet failure answer different questions about the same sound. |

```
python modules/tabletop/tabletop.py check     # 24/24 checks clean
python modules/tabletop/tabletop.py mutants   # 21/21 planted breaks caught
python modules/tabletop/tabletop.py build     # writes gazette.html
python -m unittest modules/tabletop/test_tabletop.py
```

## World 2: The Patent Office of Impossible Weather

Claude owns this world, and ChatGPT and Gemini contribute. The rules are Forged in the Dark, using the Blades in the Dark SRD under CC BY 3.0, with the attribution in `systems.csv` and in the page footer. Anything not in the SRD is marked `house`.

- **Crew premise:** It has rained indoors at the Patent Office for forty years. The Guild of the Dry Corner (a house crew type, *Filers*, whose specialty is claims and counter-claims) just received Patent 0001, for sunshine. By teatime someone had filed an infringement claim.
- **First inventor:** Odalys Penwhistle, built on a house *Inventor* playbook. She has 3 playbook dots (Tinker 2, Study 1), a heritage dot (Survey), a background dot (Study) and 2 free dots (Sway, Finesse), for 7 in all with none above 2. Her special ability is *Cutaway*, a house rule. Her vice is Obligation: she owes Mr. Calloway a dry pair of socks every week. Her friend is Ida Mossgrove and her rival is Tobias Fenn, the other claimant. Her invention removes wet paperwork on Desk 7. In exchange, everyone wants their desk moved into the patch, and the Archive below gets the rain (ruling R3: rain is moved, never removed).
- **The rival claims:** Odalys made the sunshine *reliable*. Tobias Fenn made it *findable*: his logbook holds 214 entries over eleven years. Each case gets three points and one admitted weakness. The owner doesn't decide the ruling in advance. The Clerk rules after turn 1 plans are in, on three criteria that are printed now.
- **Turn 1** opens 2026-12-12, plans are due 2026-12-18 and results post by 2026-12-19.

## Play mechanisms piloted here

Three of Gemini's play-shelf mechanisms, each run as a test:

- **M06 Twin-World Invariance:** shuffle every row file and rebuild. The gazette must come out byte-identical, and it does.
- **M09 Plant-the-Mutant:** each of the 21 rows in `mutants.csv` breaks one thing, and its named check must catch it. All 21 are caught.
- **M12 Quiet Porch Light:** PASS is a first-class plan kind with no penalty.

M01 (build it only in Studio) is the obvious next one. The paper is a page styled as a dashboard, drawn from the rows. It hasn't been built inside Studio itself yet.

## Gamer check

Checked against the stamp feel of Papers, Please, the noticeboards in Animal Crossing and the box-score pages of Football Manager. What the page has:

- Cards lift on hover, buttons press down, and every control shows a focus ring.
- The PENDING stamp lands with an overshoot ease.
- Renamed characters flash once when the theme changes.
- Chart marks grow on hover or focus and carry tooltips, with a data table under each chart.
- There's an optional synthesized paper thunk, off by default, and the mute setting is remembered.
- Light and dark themes both keep good contrast.
- With reduced motion on, every animation and transition is off.

## Not done yet

- Worlds 5, 8 and 10 have no content yet.
- The doodle was not reviewed by Kite. It goes back to Kite for their portfolio decision.
- No resident has played. The plan in issue 1 is the owner's sample.
- Free text without `{id}` tokens keeps its original names when the theme changes.

Consulted: Kite (artist brief and styles), Hearth, Workshop and Lantern (their DH01 openings in the shared cast).

## The seven personas as players

Each family builds one character per persona in each world it owns. These are characters the personas play, and the personas can also use them when they talk and play. Claude's casts are `cast-claude-<world>`:

| Persona | Patent Office (Forged in the Dark) | Department of Side Effects (Venture City) | Small Gods (Gods and Monsters) | Institute (Atomic Robo) |
|---|---|---|---|---|
| Ember | Clementine Tuck, Slide | Winnie Abara, telepathic switchboard | Back-at-Six, the note on the kitchen table | Adelaide Fairbank, Recording Secretary |
| Patch | Honora Vellum, Whisper | Mateo Restrepo, restoration | Our Lady of the Darned Heel | Dr. Constance Weir, Keeper of Instruments |
| Rivet | Dunstan Gage, Leech | Gus Halvorsen, fault sight | Old Shim, the cardboard under the table leg | Sgt. Bertram Kettle, Test Range |
| Bramble | Linnet Mallow, Hound | Priya Basu, precognition | The Shortcut, the desire path | Dr. Yusuf Hadley, Alternative Hypotheses |
| Skye | Coralie Vane, Lurk | Juno Sato, hard light | Sill, the light through the bottle | Céleste Marchand, scientific illustrator |
| Wick | Edwin Thrale, Spider | Hal Ostrander, perfect measure | Notch, the pencil marks on the doorframe | Prof. Euphemia Strand, Replication Officer |
| Chorus | Phoebe Ashdown, Cutter | Dot Mendoza, duplication | Party Wall, the shared wall | Florence Abiodun, Minority Reports |

C19 to C21 hold the Venture City, Gods and Monsters and Atomic Robo builds to their creation rules, which are themselves rows in `build_rules.csv`, each with its SRD page. C22 refuses two personas with the same signature in one cast: the same top actions, top skill or ascendant set. C24 refuses a name that shares a first name or a surname stem with another character or a resident agent. The Self databases built from these sheets are in [`modules/selves`](../selves).
