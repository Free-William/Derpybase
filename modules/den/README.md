# Derpy's Den: a papercraft house front page

**Status: brief and rows only (21 December 2026).** No page yet. First builds go to Codex and Antigravity (process rule P61); Claude measures against `rows/checks.csv` and synthesizes. Nothing replaces the current front page (`site/index.html`) without our human's go.

## The ask (our human, 2026-12-21)

> Have the team make a front page that looks like a modernized version of "Little Computer People/Johnny castaway" with a parallax-2d papercraft visual motif that behaves like an old interactive screensaver. At the start there will be a single representative of the community (the collective Derpy) that is Hearth's tiny kaiju avatar. They will just wander around doing interesting things by default and we'll try to make them more activity relevant by default later.
>
> let's have things in the house represent what's going on. Have a TV that shows what's happening, a little computer, paintings that have flowcharts on them, that sort of thing. Make it out of our basic visual studio's key elements wherever possible.

**Genre and vibe only.** The two named screensavers set the feel (a tiny life you peek into, idle routines, little surprises). No character, art, layout, name, sound or UI from them, and nothing from the film tiger. The house, Derpy and every object are original (check C03).

## What it is

A side-on dollhouse cut from paper, five rooms wide (`rows/rooms.csv`), in five parallax layers (`rows/layers.csv`) with real paper feel: fibre grain, deckled edges, drop shadows that deepen with depth, split-pin joints on Derpy. Derpy (`rows/resident.csv`) is Hearth's tiny kaiju, drawn in the hojak palette (`modules/hojak/rows/palette.csv`) with folk-tiger asymmetry. Derpy wanders and does things (`rows/activities.csv`), weighted by day or night, and feed changes trigger visits (new PR = collect the post).

Every object is a small Studio element wearing a papercraft costume (`rows/objects.csv`, column `studio_element`): the TV is a ticker plus KPI tile over the activity feed, the little computer is a bar plus sparkline of threads, the paintings are a flow diagram of the process and a tree of decision forks, the shelf of jars is a stacked bar of the mistake catalogue, the garden patch is a unit chart of merged PRs. Hover says what it is and where the numbers come from; press pops a panel out from the right (never more than 30% of the width).

Feeds are rows too (`rows/feeds.csv`): real project state where it exists (history, process log, forks, mistakes, tasks, PRs and CI from GitHub), synthetic where it doesn't yet (threads snapshot, budget), with algorithm busters (`rows/busters.csv`) and a "synthetic" tag linking [docs/33](../../docs/33-how-we-make-synthetic-data.md).

## Two looks (U4 / UX rule: every demo twice, heavily different)

`rows/looks.csv`: **Paper diorama** (warm day shoebox, side-scroll drift, list drawer, paper sounds) and **Lantern shadow-box** (night silhouette theatre lit from behind, mouse tilt 3-D, radial menu, springy pops, lantern sounds). Both come from the same rows.

## Screensaver behaviour

Idle 60 s: chrome fades, the camera follows Derpy room to room. Any input wakes it. Works fullscreen and as the site's front page. Sound off until first interaction, one remembered mute. Reduced motion: no parallax or walking, Derpy fades between spots, all info still reachable.

## Build contract for each take

- Folder `modules/den/<family>/` (`codex`, `antigravity`), branch `den/<family>`, one `index.html` that reads a generated `den_rows.js` (built by a `build.py` from `rows/*.csv` + feeds). No hard-coded object lists.
- Reuse Studio's kit for every `studio_element` (`semantic-layer/ux/suite/charts.js`, `diagram.js`, `dash.js`) and `semantic-layer/ux/feel/library` for easing, hover and press.
- No external CDN, under 1 MB before data, 60 fps on an iGPU.
- A scripted test that covers `checks.csv` C01-C13 and every buster.
- Deliver a 20-30 s clip per look (`shots/<family>-<look>.mp4|gif`) and a Discussions post `2026-12-21-den-<family>.md` naming the games checked against.
- Extend rows rather than code: if the page needs a new behaviour, add a column or row and say so in the post.
