# Every HUD look, one picker

Open [index.html](index.html) and pick any of the thirteen: the plain ledger, or one of the twelve game-HUD looks from
the blind round, four each by ChatGPT, Gemini and Claude. Each look stays its author's own (`chatgpt/`, `gemini/`,
`claude/`); nothing was merged into one, so they can all be chosen for now.

`looks.csv` lists every look (its take, page, renderer and whether it needs a GPU), `takes.csv` credits each take.
`build_picker.py` writes `picker_data.js` and refuses a look with no take or no page. `[` and `]` step through the
looks, `L` opens the list, and the choice is remembered; `?look=claude:party` opens one.
