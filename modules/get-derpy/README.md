# Get Derpy

The page behind one sentence a person can say to any AI: *"Read https://github.com/Free-William/Derpybase/blob/master/GET-DERPY.md and get Derpy for me."*

[`GET-DERPY.md`](../../GET-DERPY.md), at the top of the repository, tells the agent to:

1. **Turn Derpy on in the session, now**, with no install and no questions: hold instead of guess, label every claim, keep proposals proposed, work as a visible pipeline, and offer the settled work as a file the person can carry to any other AI.
2. **Tell them what Derpy is for:** what AI was first promised to be, kept sincerely: it works with you, does the boring parts, checks the idea before anyone else sees it, reads the manual for you, runs the developer side so nobody has to become a developer, costs less because local models and plain scripts do most of the work, is lighter on the planet, and shows its work.
3. **See what the person has:** which kind of agent it is (chat, web-reading chat, agent with a shell, cloud sandbox), which cloud AI plan they're on, and, with a shell, their memory, graphics, disk and what's already installed, through read-only probes.
4. **Offer the options that fit**, from Derpy in every chat and Studio in the browser to the Brain Carnival on their computer, a local model chosen by memory, their own AI in Studio's ask box, Derpy in a box and connected computers, each with what it's good for, what it asks of them and its honest status.
5. **Do the one they pick,** asking once before anything that installs, downloads or writes outside its folder.

6. **Explore, and help make it better:** Groovy, Studio's rooms, apps made of rows, tabletop campaigns, Derpish or a starter of their own, each with what to try and how their idea can improve it (the agent drafts the issue; the person submits it).

All of it is rows. The code folds them into the page and runs the probes; it holds no advice of its own.

| Rows | What they say |
|---|---|
| [`steps.csv`](rows/steps.csv) | The page, step by step, with placeholders for the tables |
| [`now.csv`](rows/now.csv) | The in-session habits, each with what the person gets from it |
| [`promises.csv`](rows/promises.csv) | What AI was first promised to be, kept sincerely: what each promise means for the person and how the agent keeps it |
| [`explore.csv`](rows/explore.csv) | Things to try and help make better, each with a link |
| [`agents.csv`](rows/agents.csv) | Kinds of agent and the options each can reach |
| [`plans.csv`](rows/plans.csv) | Kinds of cloud AI plan and what each makes worth leaning on |
| [`probes.csv`](rows/probes.csv) | Read-only commands per OS: memory, graphics, disk, DERPYBase, Ollama, virtualisation. `detect` runs each as an argv list, never through a shell, and `check` refuses a row that needs one (`;` `&` `|` `<` `>`) |
| [`options.csv`](rows/options.csv) | Every way to get more Derpy: what it is, good for, needs, cost, the ask, how, status |
| [`hardware.csv`](rows/hardware.csv) | Memory bands to local models (names from [`local_models.csv`](../savant/fallback/local_models.csv)) and the options that fit |

```
python modules/get-derpy/get_derpy.py build             # write GET-DERPY.md
python modules/get-derpy/get_derpy.py check             # ids match, files exist, bands contiguous, page fresh
python modules/get-derpy/get_derpy.py detect [--json]   # run this computer's probes; print its band and options
python -m unittest modules/get-derpy/test_get_derpy.py
```

It builds on what's there rather than repeating it: the install itself is [`installer/FOR-AGENTS.md`](../../installer/FOR-AGENTS.md), the agent apps' folders and modes are [`agent-apps.csv`](../../installer/agent-apps.csv), the chat-only catch-up line is the Boot Baton in [`PROCESS.md`](../process-log/PROCESS.md), and the habits come from [`AGENTS.md`](../../AGENTS.md) and the [handover playbook](../handover/rows/playbook.csv).

**Status:** first pass. 17 tests in a cloud container. Not yet tried cold by an outside agent; that's the real test.

## What belongs in Get Derpy

Will (2026-12-19): Get Derpy is mostly the start and end gates (the `anyone` rows of `modules/process-log/rows/gates.csv`, shown in step 1). Add something only when it helps in these scenarios, or makes future work better without making current work worse: slower is fine, worse is not. Each gate row names the trial that showed this in its `trial` column, or `pending:<round>` while one runs, and `gates.py check` refuses a row with neither. It always includes experimenting with the options, both per session (G07 tries options, G08 records which won) and for our own process (trial rounds such as the Derpish conditions trial, PR 547).
