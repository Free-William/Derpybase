<!-- menu:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| [Home](../README.md) | [Approach](approach.md) | [Core](core.md) | [Studio](studio.md) | [AI improvement](ai.md) | [Portable](portable.md) | [Connect](connect.md) | **Playground** | [Proof](proof.md) | [Why](why.md) | [How we work](team.md) | [Start](start.md) |
|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
<!-- menu:end -->

# Playground

**Showcases that prove the rest works.** A full music studio made of rows. Six business apps of about 50 lines of CSV each. A tabletop campaign as a semantic layer. Small worlds, from a field journal to a museum of impossible objects, each with one refusal it must keep. If something made of data can be rows, it shows up here first.

## Groovy: past the dashboard

**The same Studio that builds a claims dashboard becomes a music workspace.** The clip opens for a moment on a finished song already playing in DERPYBase Studio: [Mauiwowi by Alf42red (Armin Heller)](https://lmms.io/lsp/?action=show&file=819), rebuilt as rows with every note from the author's own project, sung by a cat choir. Then it rewinds, undoing change after change, and the build replays from an empty page, one ask at a time. Each ask proposes only rows that the page's own rules accept or refuse, and the mixer, the loop, tempo, an instrument, song charts and routing come forward as the rows that need them arrive. Back at the finished song, a person asks for something wild and a die picks it: the whole studio turns to meat, then sinks under the sea.

![A song plays in DERPYBase Studio's Groovy workspace while a cat choir sings each channel. The studio rewinds through its changes to an empty page, and the recorded build replays: asks land as rows and the mixer, arrangement, instrument, song charts and routing come forward as their rows arrive. Back on the finished song, a die rolls and the studio turns to meat, then rolls again and goes under the sea.](../docs/images/groovy-in-studio.gif)

**[Open Groovy in the running Studio](https://free-william.github.io/Derpybase/groovy.html?groovy)**: press "Replay the build" to watch the recorded build land one ask after another, or "One ask at a time" to step through and change things by hand between asks. Nothing to install, and sound stays off until you turn it on.

**The song is data.** Every sound, channel, dial, pattern, note, clip, route and panel is a row in a CSV table, and the page is drawn from those rows. Each edit appends rows, so undo, redo and a replay of the whole session from empty come from the data, the way history does for a claim. The pattern carried it on its own, with Studio's synthesised voices and look.

*[Groovy](../modules/groovy/loft/README.md) started as [a step sequencer](../modules/groovy/README.md) built from one prompt, then eight more, [all written down before any build](../modules/groovy/receipt/prompts.md). It opens sheet music (MusicXML) and MIDI files, and what doesn't fit is held and listed on a receipt, never guessed. It also plays [inside Tableau and Power BI](https://github.com/Free-William/Derpybase/pull/105) from the host's own rows: in Power BI Desktop 2.160 and Tableau Desktop 2026.3 it played with sound after a click and kept playing through a filter. The rules that bring each panel forward are rows in the kit too.*

<!-- parts:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| Part | What it does | Also in |
|---|---|---|
| [Groovy](../modules/groovy/loft/README.md) | A full music studio made of rows: arrangement, mixer, routing, instruments and effects, played with Studio's own voices |  |
| [Six apps made of rows](../apps/rowapp/packs/) | CRM, data catalog, equipment loans, finance close, service desk and work tracking, about 50 lines of CSV each |  |
| [Row-app engine](../apps/rowapp/README.md) | One shared engine that turns a folder of CSV into a working app | [Core](core.md) |
| [Campaign Studio](../docs/25-studio-campaign.md) | A tabletop campaign as a semantic layer |  |
| [Starters](../starters/README.md) | Eleven small doorways, each with a sample, a first result and one refusal |  |
| [Patient journeys](../docs/27-patient-journeys.md) | The dot-flow viz type: journeys on an abstract care map | [Studio](studio.md) |
| [Almanac](../modules/almanac/) | A companion: dated predictions with odds, scored when they resolve | [AI improvement](ai.md) |
| [Pinboard](../modules/pinboard/) | A companion: signs finished art into the portfolio with its makers and licence |  |
| [Swatch](../modules/swatch/) | Palette checks: contrast and colour-blind safety | [Studio](studio.md) |
| [Tabletop campaigns](../modules/tabletop/README.md) | Play-by-post games as rows: worlds, turns, rulings, characters and each world's in-world paper |  |
| [Selves](../modules/selves/README.md) | A Self database for each of the seven personas in three nesting sizes, plus the card an agent loads to play one | [AI improvement](ai.md) |
<!-- parts:end -->

**Try it:** [open Groovy](https://free-william.github.io/Derpybase/groovy.html?groovy), or pick a [starter](../starters/README.md).
