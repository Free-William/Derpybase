# DERPYBase features: Modules

Starters and modules: doorways in, and where DERPYBase runs. 15 features, each with its full clip. [Back to the whole gallery](README.md#modules).

[Groovy: beats as rows](#groovy-a-beat-maker-whose-song-is-rows) · [Studio, built by prompts](#the-groovy-studio-from-a-plain-studio-to-a-song-built-by-prompts-that-only-write-rows) · [Groovy inside Studio](#groovy-inside-studio-the-same-interface-becomes-a-music-workspace) · [Groovy: the studio](#the-groovy-studio-finished-and-playing) · [Typed: same total](#same-total-different-people-built-from-a-sentence) · [Typed: many worlds](#many-worlds-built-from-a-sentence) · [Many worlds](#starters-many-worlds-one-row-shape) · [Row app: service desk](#a-service-desk-built-in-front-of-you) · [Row app: rules, drawn](#an-apps-rules-and-history-drawn) · [Dossier](#the-dossier-builder) · [Crossing the line](#when-each-country-crossed-the-line) · [Data in and out](#data-in-and-out-through-one-gate) · [Derpy Home](#derpy-home-install-open-load-a-file) · [Derpy in a box](#derpy-in-a-box) · [Fleet](#fleet-linux-vms-as-rows)

## Groovy: a beat maker whose song is rows

<img src="../images/groovy.gif" width="720" alt="The Groove pattern plays while a ball per channel arcs from hit to hit. Two lead notes and a clap are clicked in, the toy switches from looping the pattern to playing the song, and the notes table at the bottom of the page shows the same song as rows, now 141 of them.">

**The Groove pattern plays while a ball per channel arcs from hit to hit. Two lead notes and a clap are clicked in, the toy switches from looping the pattern to playing the song, and the notes table at the bottom of the page shows the same song as rows, now 141 of them.**

Groovy is a step sequencer, piano roll, mixer and song timeline where every sound, channel, dial, pattern, note and song section is a row in a CSV table, and the page is drawn from those rows. Each edit appends rows, so undo, redo and a replay from empty come from the data. The sounds are synthesised in the browser from Studio's own voices, with no samples, and sound stays off until you turn it on. It was built from one prompt and then eight more, all committed before any build.

Built with: Groovy's own page (modules/groovy), drawn from its CSV rows.

Read more: [Groovy: beats made of rows](../../modules/groovy/README.md) · added 2026-12-07

## The Groovy studio: from a plain studio to a song, built by prompts that only write rows

<img src="../images/groovy-loft-built-by-prompts.gif" width="720" alt="A plain studio with nothing about music in it. A kit of rows lands and the music panels appear. Eight prompts are typed one at a time and each lands as rows in one edit. Then a clip, a fader, a dial and a route are worked by hand, each shown as the row it changes, and the drop plays.">

**A plain studio with nothing about music in it. A kit of rows lands and the music panels appear. Eight prompts are typed one at a time and each lands as rows in one edit. Then a clip, a fader, a dial and a route are worked by hand, each shown as the row it changes, and the drop plays.**

The Groovy studio is Groovy taken further: an arrangement of clips on tracks, a mixer with buses and routing, a sampler and song charts, all drawn from 21 CSV tables. In this run each prompt went to a fresh agent that could only propose rows. The page's own rules accepted all eight on the first try, 360 rows in all, and built a 32-bar song with its whole studio setup. The studio's code and the kit of rows were written by hand, and the plain start is the studio's own shell, not Studio's Build page. The replay shows the recorded answers and does not call a model, and nobody has listened to the song yet.

Built with: The Groovy studio's own page (modules/groovy/loft), its Prompts panel replaying the run.

Read more: [Groovy: a music studio made of rows: Built again by prompts](../../modules/groovy/loft/README.md#built-again-by-prompts) · added 2026-12-07

## Groovy inside Studio: the same interface becomes a music workspace

<img src="../images/groovy-in-studio.gif" width="720" alt="Studio opens on its usual dashboard. The Groovy workspace is chosen and a kit of rows lands. Nine asks are typed one at a time, with a person changing a fader, a pan, a clip and the tempo by hand between them. The mixer, instrument, song charts and routing come forward as their rows arrive, a Bubbles panel opens, and the song plays.">

**Studio opens on its usual dashboard. The Groovy workspace is chosen and a kit of rows lands. Nine asks are typed one at a time, with a person changing a fader, a pan, a clip and the tempo by hand between them. The mixer, instrument, song charts and routing come forward as their rows arrive, a Bubbles panel opens, and the song plays.**

Studio's adaptive layer decides which panels to bring forward from the rows that are there, so the claims workspace and the music workspace are the same interface over different rows. The replay shows recorded answers from the receipt and does not call a model. The rules that bring panels forward are rows written by hand for this kit, and nobody has listened to the song yet.

Built with: DERPYBase Studio's Build tab with the Groovy workspace.

Read more: [Groovy: a music studio made of rows](../../modules/groovy/loft/README.md) · added 2026-12-07

## The Groovy studio, finished and playing

<img src="../images/groovy-loft.gif" width="720" alt="The studio plays the end of the break into the drop. Light travels along each route in the routing picture, the sampler keys and the mixer meters follow, a pan dial and a filter dial are turned, and the song charts, the rows and the findings are opened.">

**The studio plays the end of the break into the drop. Light travels along each route in the routing picture, the sampler keys and the mixer meters follow, a pan dial and a filter dial are turned, and the song charts, the rows and the findings are opened.**

Arrangement, browser, mixer, routing, a sampler whose samples are recipes of sines and noise, and charts that read the song with Studio's chart engine. Every dial, panel and rule is a row, and a bar along the bottom shows the row behind whatever you point at. The findings panel lists what building it asked of DERPYBase and didn't get.

Built with: The Groovy studio's own page (modules/groovy/loft), drawn from its CSV rows.

Read more: [Groovy: a music studio made of rows](../../modules/groovy/loft/README.md) · added 2026-12-07

## Same total, different people, built from a sentence

<img src="../images/build-same-total.gif" width="720" alt="&quot;Crosstab of the five customers, drill into Birch under Sales&quot; opens the rows behind one cell of the five-row starter; &quot;same but customers across&quot; turns the table and keeps the drill.">

**"Crosstab of the five customers, drill into Birch under Sales" opens the rows behind one cell of the five-row starter; "same but customers across" turns the table and keeps the drill.**

Two teams each count 3 active customers and mean different people. The decision card, the crosstab and the drill into the rule behind a cell are pieces, built on the starter's own five rows.

Built with: The hybrids bench: pieces, or a typed sentence.

Read more: [PR 63](https://github.com/Free-William/Derpybase/pull/63) · added 2026-12-05

## Many worlds, built from a sentence

<img src="../images/build-many-worlds.gif" width="720" alt="&quot;The messy spreadsheet as the shared table, up to its rows&quot; takes one starter from the six worlds and lays its rows in the shared shape; &quot;same but only the held rows&quot; keeps the one row that was held.">

**"The messy spreadsheet as the shared table, up to its rows" takes one starter from the six worlds and lays its rows in the shared shape; "same but only the held rows" keeps the one row that was held.**

Six starters and the healthcare flagship put very different things into one row shape, and each keeps a refusal of its own. On the bench the world, how far to go, the shape and which statuses to keep are pieces of one sentence.

Built with: The hybrids bench: pieces, or a typed sentence.

Read more: [PR 63](https://github.com/Free-William/Derpybase/pull/63) · added 2026-12-05

## Starters: many worlds, one row shape

<img src="../images/modules-many-worlds.gif" width="720" alt="One line from each of six starters' samples becomes the same tall rows in one shared table, with that world's refusal stamped beside it and the thing it makes lit up.">

**One line from each of six starters' samples becomes the same tall rows in one shared table, with that world's refusal stamped beside it and the thing it makes lit up.**

Eleven starters each give a small sample, a first result you can make yourself, and one refusal: a tempting shortcut that would give the wrong answer, such as merging two guests by name alone.

Built with: An illustration, hand-built. Also built from pieces on the hybrids bench..

Read more: [Starters: pick a doorway, or invent one](../../starters/README.md) · added 2026-12-02

## A service desk, built in front of you

<img src="../images/row-app-service-desk.gif" width="720" alt="The clock runs through three weeks of recorded time and the service desk fills in: tickets arrive, move across the board, breach their SLA or resolve, all from rows.">

**The clock runs through three weeks of recorded time and the service desk fills in: tickets arrive, move across the board, breach their SLA or resolve, all from rows.**

One of six apps that are each about 50 lines of CSV on one shared engine. The SLA policy is rows too, so a policy change replays, and the replay is the store's own history, not a recording.

Built with: The row-app engine, from a folder of CSV.

Read more: [rowapp: apps made of rows (first passes)](../../apps/rowapp/README.md) · added 2026-12-04

## An app's rules and history, drawn

<img src="../images/row-app-rules.gif" width="720" alt="The equipment loan desk shows its own machinery: the status rules as a map of states and allowed moves, then every recorded change as a mark on a time grid, then the desk replays from empty.">

**The equipment loan desk shows its own machinery: the status rules as a map of states and allowed moves, then every recorded change as a mark on a time grid, then the desk replays from empty.**

The rules an app enforces are rows, so they can be drawn the same way its data is. Each mark is one recorded value, coloured by where it came from, and a held value shows as a cross.

Built with: The row-app engine, from a folder of CSV.

Read more: [rowapp: apps made of rows (first passes)](../../apps/rowapp/README.md) · added 2026-12-04

## The dossier builder

<img src="../images/dossier.gif" width="720" alt="A job hunt replays on the &quot;what we knew on&quot; clock: a Sankey of where applications went grows from the store's status history, then the skills map, a resume tailored to one posting, and a blueprint for an app of your own.">

**A job hunt replays on the "what we knew on" clock: a Sankey of where applications went grows from the store's status history, then the skills map, a resume tailored to one posting, and a blueprint for an app of your own.**

Your working life as sourced rows. Nothing is typed twice: the Sankey is read from the history of status, and the tailored resume is drawn from the same rows as the timeline. It stays on your computer.

Built with: The row-app engine, from a folder of CSV.

Read more: [Dossier: your working life as sourced rows](../../modules/dossier/README.md) · added 2026-12-04

## When each country crossed the line

> **In review, [PR 148](https://github.com/Free-William/Derpybase/pull/148).** Not on `master` yet: the clip comes from the pull request's branch.

<img src="../images/library-world.gif" width="720" alt="Region lanes fill with one dot per country as the years sweep past, each dot landing in the first year its country stayed past a line such as life expectancy reaching 60. Above the lanes the share of the world's people living past the line climbs. Then each region's spread of incomes is drawn as bands around its median.">

**Region lanes fill with one dot per country as the years sweep past, each dot landing in the first year its country stayed past a line such as life expectancy reaching 60. Above the lanes the share of the world's people living past the line climbs. Then each region's spread of incomes is drawn as bands around its median.**

Outside datasets are library rows: the source, its licence, a pinned digest and its place in a taxonomy. The lines worth crossing are rows too (a measure, a threshold, how many bad years to forgive), so a new milestone is a new row and the page draws it. Data credit: based on free material from GAPMINDER.ORG, CC-BY LICENSE.

Built with: The dataset library's own page (modules/library), drawn from its rows.

Read more: [PR 148](https://github.com/Free-William/Derpybase/pull/148) · added 2026-12-07

## Data in and out, through one gate

<img src="../images/data-in-and-out.gif" width="720" alt="Five sources come in through one gate and nine targets go out, each read back and checked. The pharmacy feed is shown as of delivery 1 and now, with its held cells, and the licences view says how close each wrapped tool may sit.">

**Five sources come in through one gate and nine targets go out, each read back and checked. The pharmacy feed is shown as of delivery 1 and now, with its held cells, and the licences view says how close each wrapped tool may sit.**

Anything a team already runs comes in through the gate the kernel has always had, and goes out with its meaning, its holds and a read-back check. The counts on the page (14,782 rows admitted, 3 held and kept) come from the module's run on its invented demo.

Built with: The module's own page, drawn from its run.

Read more: [Data in and out: the whole road, end to end](../20-data-in-and-out.md) · added 2026-12-04

## Derpy Home: install, open, load a file

<img src="../images/derpy-home.gif" width="720" alt="Derpy says hello, then members.csv is planned: one proposed meaning per column and nothing loads. The first approve is stopped because five meanings are still first drafts; the second loads the rows and offers Studio and exports.">

**Derpy says hello, then members.csv is planned: one proposed meaning per column and nothing loads. The first approve is stopped because five meanings are still first drafts; the second loads the rows and offers Studio and exports.**

What the installer opens: DERPYBase on your own computer, with no account and no cloud. Nothing loads until you approve it, and anything that does not fit is held, never guessed.

Built with: Derpy Home, running locally.

Read more: [Install DERPYBase (no AI agents needed)](../../installer/README.md) · added 2026-12-04

## Derpy in a box

<img src="../images/derpy-in-a-box.gif" width="720" alt="One command makes a Linux VM, installs DERPYBase inside it and opens Derpy Home in your own browser. The box is a sandbox you can install Postgres, data tools or a local model into, and stopping it keeps everything in it.">

**One command makes a Linux VM, installs DERPYBase inside it and opens Derpy Home in your own browser. The box is a sandbox you can install Postgres, data tools or a local model into, and stopping it keeps everything in it.**

Your whole DERPYBase can live in a VM of its own. The Linux path has run, Windows (a WSL distro) runs in CI, and the Mac path is written but has not booted yet. The terminal lines are the script's own messages, and the browser window is Derpy Home as it was served from a QEMU VM.

Built with: An illustration of box.py, with its real output.

Read more: [PR 60](https://github.com/Free-William/Derpybase/pull/60) · added 2026-12-04

## Fleet: Linux VMs as rows

<img src="../images/fleet.gif" width="720" alt="A host with no fleet gets its grant, two VMs are made on it and turn from making to running, and the panel shows how much of the grant is in use and two requests held at the gate with HOLD-SCOPE and HOLD-QUOTA.">

**A host with no fleet gets its grant, two VMs are made on it and turn from making to running, and the panel shows how much of the grant is in use and two requests held at the gate with HOLD-SCOPE and HOLD-QUOTA.**

A VM is a row: someone asks for one, the host's grant says whether it fits, the host makes it, and the VM joins the team's bus as a box of its own, does work that names it, and is taken down. A request outside the grant is held at the gate with a named reason. The demo's VMs come from a stand-in provider; the pull request records a real Ubuntu VM under QEMU going through the same steps.

Built with: The switchboard page, replaying its store.

Read more: [PR 60](https://github.com/Free-William/Derpybase/pull/60) · added 2026-12-04

---

*Drawn from [`features.csv`](features.csv) by [`build_gallery.py`](build_gallery.py). [Back to the whole gallery](README.md).*
