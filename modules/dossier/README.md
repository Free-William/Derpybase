# Dossier: your working life as sourced rows

**Status: a first pass, 3 December 2026.** It runs, on an invented person (Tamsin Okoro, 19 invented applications), with 65 checks passing. No real person has used it yet.

A dossier is one place for everything you'd tell an employer, a collaborator or yourself: work history, skills, the evidence for each skill, applications and where they stand, interviews, interests, preferences, and ideas of your own. Every fact keeps where it came from and when you learned it. It lives in a folder on your computer. The page has no network code at all; inside Derpy Home it talks only to Home, on your own computer.

It's built the way the [apps made of rows](../../apps/rowapp/README.md) are: the app is [a pack of CSV files](pack/) drawn by the shared engine, and [`dossier.py`](dossier.py) is the small part that isn't rows.

![A job hunt replays on the "what we knew on" clock: a Sankey of where applications went grows from the store's status history, then the skills map, a resume tailored to one posting, and a blueprint for an app of your own.](../../docs/images/dossier.gif)

## What you get

| | |
|---|---|
| **Where applications went** | The flow picture job hunters draw by hand. Here it's read from the store's own history of `status`, so it's never typed in twice and the clock at the top replays any earlier day. |
| **Pipeline, and pipeline over time** | A board you can drag, and one row per application coloured by the state it was in. Every card and table row carries its own small history strip and a match meter. |
| **Tailored resume and cover letter** | Written for one posting from your approved rows. Bullets under each job are ordered by what that posting asks for; the letter names a must-have you can't show yet instead of hiding it. Click any line to see the rows behind it. |
| **Skills map** | Each skill sized by how many of your bullets show it, and marked when postings ask for something you haven't shown. |
| **Your timeline** | Education, jobs, projects and interests on one line of years, from the dates the facts were true. |
| **Build your own** | The top tier. Describe an idea by what it's made of (stages, dates, amounts, links, sources that disagree, suggestions, history). The blueprint shows the closest things already built on DERPYBase, and one command writes a small working app of your own with exactly those parts. |

![A resume written for one posting](../../docs/images/dossier-resume.png)

## Run it

With the [installer](../../installer/README.md): open Derpy Home and click **Your dossier**. Start blank, or with a copy of the example person. Add and change things in the page; **Save to my store** sends them through the gate.

Without it, Python's standard library is enough:

```
python modules/dossier/dossier.py new --example        # first, once: or just `new` for a blank one
python modules/dossier/dossier.py add application title="Data analyst" org="Acme" status=Saved
python modules/dossier/dossier.py set application:data-analyst status=Applied applied_on=2026-12-04
python modules/dossier/dossier.py link application:data-analyst must skill:sql
python modules/dossier/dossier.py set person:me name="Your Name" email=you@example.com summary="Two sentences about you"
python modules/dossier/dossier.py tailor               # a resume and a letter per open application, as Markdown (.md) files
python modules/dossier/dossier.py scaffold idea:seed-desk
```

Your rows go in `./my-dossier` (or `--dir`, or `DOSSIER_DIR`; Derpy Home uses `dossier/` in your workspace). `rows.csv` there is the whole of it: copy the folder and you've moved your dossier. A blank dossier starts with you and with DERPYBase's list of example apps, which the *Build your own* tier matches your ideas against; it keeps them out of *Recent changes*.

`tailor` won't write a mostly blank resume: until your name, email, summary, a role and a bullet are in, it tells you the command that adds each one instead. Mistakes get plain answers: a mistyped status says which one you probably meant and lists the choices, a date written 12/4/2026 says to write 2026-12-04, and an unknown field lists the fields there are.

## The rules it keeps

They're rows in [`rules.csv`](pack/rules.csv), and a change that breaks one is held with its reason, never dropped and never let through:

- Marking something **Applied** needs the date you applied, in the same change.
- **No reply** needs two weeks since you applied.
- **Accepted** needs the offer's pay on record.
- No skipping: Saved can't jump to Interview.
- A status the dossier doesn't know ("Phone screen" from a job board's export) is held until you say what it means.
- Two files that disagree about one fact in the same load are both held, and what you already had stays.

## An AI helper is optional, and never decides

`dossier.py brief` writes a plain file you can hand to any AI: what's on record, what it may suggest, and the only shape an answer may take. `dossier.py take ANSWER.csv --ai` loads the answer as *inferred*, so every row of it stays **proposed**. A proposed bullet is left out of every resume, a proposed link doesn't count as evidence of a skill, and a proposed summary doesn't replace yours, until you approve it (in the page, or `dossier.py approve ENTITY`). The example has an AI draft in it to show this: "Results-driven analytics professional…" is in the store, marked proposed, and in no document.

## What's rows and what's code

| Part | Size | |
|---|---|---|
| [`pack/`](pack/) | 116 lines of CSV, plus a 186-line catalog of examples | The dossier itself: dictionary, rules, computed fields, views and the three documents |
| [`dossier.py`](dossier.py) | 413 lines | Your own folder, the one door for changes (locked, built in a scratch folder, saved in one atomic replace), plain-language messages, `tailor`, `brief`, `scaffold` |
| [`home.html`](home.html) | 73 lines | Derpy Home's frame around the page, which checks and passes on a save |
| Engine, shared with every row app | about 220 lines more in `rowapp.py` and `shell.html` | Five new view kinds (`flow`, `history`, `lanes`, `bubbles`, `doc`), history strips and meters in any card or table, an empty state with a first step for every view, new items and links from the page, documents from approved rows, `count_out` and `month` |

The engine changes are generic: nothing in them knows what an application is, and the other six apps can use every one.

## How it's checked

[`test_dossier.py`](test_dossier.py), 65 checks, in the browser too:

- Each of the six planted bad changes is held for its own reason, and nothing else is held. A rebuild months later holds exactly the same rows.
- An AI's unapproved bullet, summary, idea and skill link appear nowhere and count for nothing; once approved, they do.
- Under every job on every resume, bullets run from most to least relevant to that posting, and two postings get different resumes.
- A change that breaks a rule is reported and never stored; a row the gate refuses outright leaves `rows.csv` untouched.
- Everything the two fresh reviews found has its own check: two AI suggestions in a row, four saves at once, a save that fails for a reason other than the gate, `count_out` formatting, a blank dossier asking to `tailor`, and the plain-language messages.
- A scaffolded idea builds through the gate, has a view for each of its parts, and comes with a README saying what to do next.
- The page has no way to send your rows anywhere, every view of the example and of a blank dossier draws without error, and the browser's computed values match Python's.

[`installer/test_installer.py`](../../installer/test_installer.py) adds one test: in Derpy Home the dossier page runs in its own sandboxed origin, a save from it goes through the gate and is stamped as yours whatever the page claims, and a malformed or tokenless save is refused.

## Building it found

- **A rule about `today()` must mean the day of the batch.** Otherwise a "No reply" held for being too early would slip through on a rebuild two weeks later. Fixed in the engine for every pack.
- **A proposed link must not count.** The AI's draft bullet claimed a skill, and the skills map believed it. Links now count only once approved, in Python and in the page.
- **A refused batch must not stay in the file.** The first version appended first and built second, so one bad field broke every later build. `save()` now tries the batch on a scratch copy.
- **Clicking a button inside the detail drawer re-drew the drawer** before the form could submit. That was already in the shell; fixed.

## The fresh reviews

Two reviewers with no context checked the first version (3 December): one read the code for bugs and security, one stood in for a first-time job hunter. All of these are fixed and checked:

- **A second AI suggestion hid the approved value.** The approved-only view kept an approved row only if one proposal had replaced it; after two, the summary vanished from every resume. It now walks back through any number of proposals.
- **Two saves at once could lose one, and a crash mid-save could lose the store.** Saves now take a lock, build in a scratch folder, and change `rows.csv` in one atomic replace.
- **A failure that wasn't the gate was reported as saved** (Home showed "Saved to your store."). Exit codes are now 0 saved, 1 saved with something held, 2 refused, 3 failed; Home trusts only the first two.
- **The page's `count_out` compared values differently from Python's**, and a proposed status change showed as a real move in the history strips and the flow. Both fixed.
- **A blank dossier wrote an empty resume and letter**, its pages were empty boxes, the phone layout's navigation broke, `tailor` wrote for rejected applications, Match read 100% everywhere, and the scaffolded app came with no instructions. All fixed as above; the example's postings now ask for skills Tamsin can't show yet.
- The dossier page's content policy now blocks every outside load, not just connections.

## Next

- Approving a suggestion restates it as yours (a new supplied row over the proposed one). The kernel's own `approve()` with a decision record would be better, and needs the store kept as a file instead of replayed from `rows.csv`. Turning a suggestion down isn't there yet.
- Bring in a LinkedIn export or a tracker spreadsheet through [data in and out](../data-io/README.md) instead of `take`.
- Postings change: keep the posting's text as rows too, with its own history.
- A real person using it.
