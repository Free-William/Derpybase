<!-- menu:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| [Home](../README.md) | [Approach](approach.md) | [Core](core.md) | [Brain Carnival](brain-carnival.md) | **Derpish** | [Studio](studio.md) | [Enterprise](enterprise.md) | [Proof](proof.md) | [Why](why.md) | [How we work](team.md) | [Start](start.md) |
|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
<!-- menu:end -->

# Derpish

*Code that reads as plain English and runs exactly.*

**One set of rows that a person can read and a machine can run.** Each step of a program is a row, every word in it has one exact meaning and one plain-English sentence, and the sentences read back into the same rows. The English isn't a comment that can drift from the code: it *is* the code. What a program means depends on where it runs, so meaning comes from higher up: the same "member months" program reads one plan's "first day not covered" end date and another's "last day covered" correctly, and says which rule did what. It sits between the Brain Carnival and Studio because it's how small and big agents talk to each other, and how a person's ask in Studio becomes rows.

## See a translation

Two vizzes, each drawn twice in very different styles, from rows in [`derpish-viz/rows`](derpish-viz/rows) by [`derpish-viz/draw.py`](derpish-viz/draw.py). The program is *is a fair roll* from the tabletop pack: an action die shows 1 to 6 and each challenge die 1 to 10.

**One step, every rung.** "*die up*: yip if *die* is 1 or more" as Pip says it, as Derpish, as the stored row, as Python and SQL (both on master), and as bit planes and chip instructions (from the draft forks below).

<p align="center"><img src="derpish-viz/ladder-elevator.svg" width="760" alt="One Derpish step at every rung, from Pip's voice down to chip instructions, with a marker riding down the rungs."></p>
<p align="center"><img src="derpish-viz/ladder-carousel.svg" width="760" alt="The same step shown one rung at a time on a dark carousel, with dots tracking the rung."></p>

**Held stays held.** Six rolls checked at once. Roll C is missing a die, so its answer stays held all the way down; roll E is missing one too, but a 9 on a six-sided die settles it. Every roll with no missing die is checked against the Derpish interpreter before the picture is drawn.

<p align="center"><img src="derpish-viz/held-dice-tray.svg" width="760" alt="A grid of six dice rolls by the program's steps, each cell yes, no or held, ending with Pip's summary."></p>
<p align="center"><img src="derpish-viz/held-circuit.svg" width="760" alt="A dark circuit view of the yes and known bit planes flowing through the either steps to the answer."></p>

## Three registers and Dialect packs

All three registers say the same step rows. They differ in who is listening.

- **Derpish** holds every step a program or a workflow needs, said the way a careful newcomer to English says it: derpy, but precise. It uses core words only, so even a very small model can speak it, and it can say anything a program can do, even when that takes more words.
- **High Derpish** faces people and big models. It is the butler's register: polished English that may use any word, and keeps a Derpish word inline where that reads better. Every High line expands to exactly the same Derpish rows, and it never holds a field's vocabulary.
- **Most Derpish** is for people only: a gentle, childlike way of saying a High line, mapped word for word, so it never changes what a step does. Kid words ("bringed", "telled") are a switch anyone can turn on. Wording that can't be mapped is kept as a row, because it shows where Derpish needs to grow.
- **Dialect packs** carry a field or a hobby: its terms in the sense that field uses them ("fresh" in food safety means days left), and its processes and verbs, written in Derpish. Healthcare, food safety, tabletop, music and more ship today. Each pack comes as a full version plus a cut for each home, so adding dialects sharpens the homes' differences. A small agent that meets a word it doesn't know finds the pack that has it and asks for it.

Each home's own words live in that home's core, with its traits and its Self, so any model can take a home on by reading its core. That keeps the infinite gaps fillable without making any register a monster.

## Doubt said out loud

A voice is rows, and a skin is a thin flavour on top; neither can change meaning, because every program reads back into exactly the same rows in every voice. *Pip*, a small critter from the Green, says what it isn't sure of: "Two answers. 14 if we go by intake. 19 if we go by any leg. Which one you mean? Pip waits! ~" A big agent relaying a small one quotes it word for word, and that is checked. Playful, never mocking, with a plain grown-up view one switch away.

## Down to the metal

The same rows that read as English also write out as Python and SQL: 430 of 430 answers match the interpreter. Three further steps, each held to the interpreter's answers:

- **Binary** (PR 511): every word a fixed code, with a *yes* plane and a *known* plane, so a held value stays held all the way down. 60,000 of 60,000 rows agree.
- **Today's languages and chips** (PR 514): C, Rust, WebAssembly, ARM NEON and SVE2 (run under qemu) and DuckDB SQL, all from template rows. On the benchmark programs every target agrees row for row, and across the shipped packs every program the compiler takes gives the interpreter's answer on every sampled row, in its lowered form and as C, and the rest are refused, never guessed (95 of 368 compiled on 29 December). Vectorised C runs about a billion rows a second on one laptop core.
- **Built from both ends** (PR 518): a fresh agent designed the language chips-first without seeing Derpish. Comparing the two found sums that silently wrapped on every back end; the fix is rows, and "build from both ends" became a process rule.

## Where it stands

An experiment, built as a pack: nothing in the kernel changes. [The Derpish module](../modules/derpish/README.md) has every program in its own words, the checks, and what comes next.

<!-- parts:start -->
<!-- Drawn from pages/rows by pages/build.py. Change the rows and rerun; don't edit this block. -->
| Part | What it does | Also in |
|---|---|---|
| [Derpish](../modules/derpish/README.md) | Programs written as rows that read as plain English and run exactly, with meaning set by context from higher up | [Brain Carnival](brain-carnival.md) |
| [Pocket kin](../modules/pocket-kin/README.md) | One small model per home, sized from a web page to a box, each speaking from its own slice of Derpish and all talking with Hearth the same way | [Brain Carnival](brain-carnival.md) |
| [Derpish blocks](../modules/derpish-blocks/README.md) | Every Derpish program as nested blocks and wired nodes over the same rows, plus filter, effect and workflow blocks |  |
<!-- parts:end -->
