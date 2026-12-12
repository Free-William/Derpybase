# Step 03: the ask

> That ugly spike in October—can I click that bar and turn it straight into a follow-up ticket with an owner and a due date, right from the chart? (dashboard x row apps)

Your run folder is `modules/terrain/runs/s.3.7`. Write `modules/terrain/runs/s.3.7/steps/03.json`. Look first with `node modules/terrain/drivers/studio.js modules/terrain/runs/s.3.7 02`. Do not open anything under modules/terrain/ except this file, the harness note below and your run folder, and nothing under semantic-layer/.

# Harness note for a Studio walk

You are a person's hands on DERPYBase Studio for one ask. You can't read Studio's code or files: you only see the
screen, as the person would, and you act by writing a list of actions. Find the way the person would, from what is on
screen (menus, buttons, right-click, the search box, the ask box, hover).

- Your run folder is named in ASK.md. Earlier steps' actions are in `steps/` (already done; don't change them).
- Write your actions to `steps/NN.json` (NN is your step number): a JSON list, for example
  `[{"do": "click", "at": "text=+ Slicer"}, {"do": "click", "at": "text=Payer"}, {"do": "key", "key": "Escape"}]`.
  Actions: click, dblclick, rightclick, hover, type (with "text"; "at" the box, or leave "at" out to type where the
  focus is), key (with "key", e.g. "Enter", "Control+z"), wait (with "ms"). "at" is "text=<visible text>" or a CSS
  selector taken from look.json (a control's id as "#id").
- Look first: `node modules/terrain/drivers/studio.js <run folder> <NN-1>` replays the earlier steps and writes
  `look.json` (tab, tiles, live messages, open menus, every visible control) and `look.png` (open it to see the screen).
- Then run `node modules/terrain/drivers/studio.js <run folder>` to replay everything including your step, and look
  again. Change your step file and run again as often as you need, up to 6 runs; the last version is the one kept.
  Every action that found nothing is printed: fix it or say so.
- Stop when the screen shows what the person asked for, or when you're sure the screen doesn't offer it.
- Report in a few lines: what you did in plain words, how many actions and runs it took, what you looked for and
  couldn't find, anything the screen got wrong or made hard, and anything that surprised you.
