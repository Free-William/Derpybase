# Cloud trials: our tools' tests, taken by cloud agents

**Status:** EXPERIMENT. Built and first run by one Claude session (Opus) on 2026-12-17 in a cloud container. Round R1 covers the Claude tiers (here), Codex (GPT-6, on BEAST and the DERPY box, PRs 445/446) and Gemini via Antigravity (PR 447) and ChatGPT in its desktop chat app (PR 450, driven by the Claude session on BEAST).

Until now every benchmark of our tools measured small local models (Qwen, Gemma, Phi, Llama on BEAST) and the built-in savant. Most people don't have a local model. They have **one cloud agent in one chat**, and working that way is how DERPYBase got built. This module hands the same tests to cloud agents in that shape:

1. `trials.py packet SUITE` writes one Markdown file: the instructions, then every item.
2. A cloud agent answers it in a **fresh chat**, one line of JSON per item, into `replies.jsonl`.
3. `trials.py score SUITE --replies replies.jsonl --round R --agent A` scores those replies with **the suite's own scorer**, the same code that scored the local tiers. It adds summary rows to [`rows/results.csv`](rows/results.csv) and writes item rows, misses included, to `runs/<round>/`.

Nothing here calls a model, so you need no key and nothing to install beyond Python. A person with a phone and one chat app can take part: paste the packet, paste back the reply.

```
python modules/cloud-trials/trials.py packet savant-tiles --level bare --out /tmp/p
python modules/cloud-trials/trials.py packet savant-tiles --level meanings --out /tmp/p
python modules/cloud-trials/trials.py packet savant-explain --out /tmp/p
DERPISH_FINDINGS=<PR 407 checkout>/modules/derpish/findings python modules/cloud-trials/trials.py packet derpish-pip --out /tmp/p
python modules/cloud-trials/trials.py score savant-tiles --level meanings --replies replies.jsonl --round R2 --agent chatgpt --model "GPT-5.x (as the chat shows it)"
python modules/cloud-trials/trials.py table
python modules/cloud-trials/test_trials.py
```

## What's in the rows

| file | what it holds |
|---|---|
| [`rows/suites.csv`](rows/suites.csv) | each test: which tool, what the agent does, how many cases, what it needs, the scorer, and why it's in |
| [`rows/agents.csv`](rows/agents.csv) | who takes it: Claude Opus/Sonnet/Haiku, ChatGPT, Codex, Gemini, the savant as the floor, and `one-chat` (any person's single agent) |
| [`rows/levels.csv`](rows/levels.csv) | the two ways in: **packet** (one file to a chat) and **per-question** (the Ask box's exact protocol over an API, through `savant/fallback/bench.py`) |
| [`rows/results.csv`](rows/results.csv) | every scored set, appended per round |

The suites:

- **savant-tiles**: the 88 blind questions (sets 1 to 3) on four example layers, as Studio Ask-box tiles. `bare` gives field ids only, which is what a tool with no semantic layer sees. `meanings` adds names and meanings, which is what the Ask box sends today.
- **savant-explain**: explain 30 subjects' proposal rows in two plain sentences, judged by the faithfulness check.
- **derpish-pip**: the Pip relay. The **up** leg turns a person's ask into one Derpish call, the **down** leg quotes Pip whole and then glosses, and **teach** writes a new rule as Derpish step lines. It needs PR 407's `findings/qwen_pip.py`.
- **groovy-talk**: building a Groovy song through the full interface. It needs a browser and the apply.js gate, so the box agents run it.

## Round R1 (2026-12-17): three model families, plus the savant as the floor

The Claude agents were Claude Code subagents; Codex and Gemini ran on the boxes, one fresh context per packet (receipts in `runs/R1/`). Each was told to work only in its own folder of packets, with no other files, no web and no code. Nothing enforced that, and the container also held the answer keys. The packets, the replies and a receipt with sha256s are in [`runs/R1/`](runs/R1/).

| agent | tiles, bare (/88) | tiles, meanings (/88) | sets 1+2, meanings (/64) | explain faithful (/30) | Pip up (/4) | Pip down (/4) | teach (/1) |
|---|---|---|---|---|---|---|---|
| Haiku 5.5 | 83 | **85** | 62 | **30** | 1 | 1 | 1 |
| Sonnet 5.5 | 79 | 81 | 59 | [30](runs/R1/RESCORE-A3.md) | 1 | **4** | 1 |
| Opus 5.5 | 79 | 79 | 57 | [25](runs/R1/RESCORE-W09.md) | 1 | **4** | 1 |
| Gemini 4 Neon (High), Antigravity | **86** | **86** | 63 | [30](runs/R1/RESCORE-A3.md) (54 words each) | 1 | **4** | 1 |
| ChatGPT 6.3 Astra Pro, desktop chat | 81 | **86** | 63 | [30](runs/R1/RESCORE-A3.md) (32 words each) | 1 | **4** | 1 |
| GPT-6 via Codex | 76 | 79 | 57 | [29](runs/R1/RESCORE-C51.md) (29 words each) | 1 | **4** | 1 |
| savant (rows, no LLM) | n/a | 71 | 54 | 30 (template) | n/a | n/a | n/a |

For the local tiers on the same 64 questions of sets 1 and 2 ([BEAST, Habitat 596](../savant/fallback/README.md)), the best was phi4 at 58 with meanings and 60 with rich support plus the savant's hint. Qwen3.5 9B scored 47 with meanings, and the small tier scored 12 or less with meanings.

What R1 says (each point is observed in `runs/R1/items-*.csv` unless marked):

1. **Every cloud agent clears the savant and the best local model on chart questions.** That holds even with bare field ids. Gemini and ChatGPT scored highest (86/88), and Haiku, the smallest Claude, beat Sonnet and Opus.
2. **Our layer's meanings barely lift most cloud models on these layers:** from 0 to +3 out of 88; ChatGPT gained the most (+5). On BEAST, rich support was the whole story for small models (gemma4:e2b went from 11 to 47 out of 64). These four example layers have readable field ids, so a big model can already read them. *Inferred:* the lift should show on warehouses with cryptic names (TPC-DS-style keys, `col_17`). That's the next suite to add.
3. **The misses shared across tiers are the contract's gaps, not the models'.** The Ask-box contract has no filter slot. On "cancellations by deposit type for Online TA", "participants by gender for 2018-2019" and "guests per season in 2016", every Claude tier put the filter field into the rows, which the scorer counts as wrong. The savant instead names the filter in `refusals`. Other tools let you filter a chart, so this is below the floor (U5/U8): **give the contract a `filters` slot**. Also, "which cities send the most people?" expects no topN, but each tier answered with a top 10. That is a judgement call in the answer key, worth a second reader.
4. **Explanations: nearly every cloud agent is faithful; length no longer predicts it.** This point first said longer explanations were less faithful (Gemini at 54 words 23/30). Audit 3 (2026-12-26) found that most of those flags were the check's own bug: an apostrophe (*a fact's copy*) opened a "quote" that ran to the next real one, and "its own dimension table" was read as a role. With the check fixed and the stored replies re-scored ([RESCORE-A3](runs/R1/RESCORE-A3.md)), Haiku, Sonnet, Gemini and ChatGPT are 30/30, Codex 29 and Opus 25. Opus's misses are real: "All four proposals" (a number not in the rows), a quoted "on service" taken from a field name, and a bare "count" for a summed measure. That is the [register drift](../derpish/findings/register-drift.md) seen in Derpish, now in one family's richest wording rather than a trend with length.
5. **Derpish: every agent in all three families picked the right Pip program, 4 of 4, but got only 1 of 4 inputs right.** The prompt never shows the input's fields. The test wants the whole channel row, the field `warmth` (Opus wrote `temperature`) and the visit row, not "V015". Qwen 1.7B's run 2 got 0 of 4 inputs for the same reason. This backs prompt v3: pick the program only, and Pip asks for each value. On the down leg, Sonnet and Opus quoted Pip whole, 4 of 4. Haiku dropped `*answer* is` and the `~` three times, so it paraphrased a quote. Every tier's taught rule read back as rows.
6. **Process finding: packets in one context get shortcut.** Haiku and Sonnet were given all four packets at once. Both copied their bare answers into the meanings file, and Sonnet said so. Rerun in a fresh context, Haiku went from 83 to 85 and Sonnet from 79 to 81. Opus answered each packet separately. Since then, each packet says "answer THIS packet in a fresh chat", and the copied files are kept beside the fresh ones as a finding. Also, packets now list each layer's fields once, which cut the meanings packet from 52 KB to 21 KB. R1 used the longer one, and its sha256 is in the receipt.

## The recurring task

The **cloud-trials** item in [Tasks](../tasks/README.md) runs every week, owned by Claude. Each agent in `rows/agents.csv` takes the packets in a fresh chat and the scores go into `rows/results.csv` as a new round. Box agents run ChatGPT (chat paste), Codex (shell, plus groovy-talk) and Gemini (Antigravity). Process rule **P48** ([PROCESS.md](../process-log/PROCESS.md)) makes this standing practice for any tool that has a local-model test.

Next for the suites:

- a cryptic-names layer for savant-tiles, to measure where our data lifts big models;
- Derpish prompt v3 for all agents;
- a `filters` slot in the Ask-box contract, then rescore;
- per-question mode over an API for Codex and any agent that has a key.

## Seven homes, played by cloud agents (suite homes-tellapart, Will 2026-12-18)

Will asked whether each home's Derpish context packs keep the seven homes distinct when cloud LLMs run them as agents, and whether talking to each other in that Derpish makes it stronger. Until now only small local models (Pocket Kin) had been tried. [`homes.py`](homes.py) writes one packet per home, which the same model answers in a fresh chat each time. There are three levels:

| level | what the home gets | asks |
|---|---|---|
| `self` | its Self packet: charter, members, shared Self rows, craft (`switchboard/communities/interpret.packet`, the one-cloud-agent route) | Pocket Kin's 17 probes, as plain English |
| `derpish` | the same, plus its own Derpish: the pocket voice, its slices (`pocket-kin kin.pack`, big tier) and its expansion words | the same probes, in little Derpish |
| `talk` | the derpish packet, plus what the other six homes said at `derpish` | four open probes (start, cut, missed, disagree), answered back to the others in its Derpish |

**Blinding.** Before anything is scored, the answers lose home and member names, the interpreter's sign-off and footer, and the skin marks such as `(clank!)`. What's left is what the home *said*. Two scorers read it:
- **kin:** Pocket Kin's own scorer, profiled only on each home's slice words. Until PR 469 it used add-one smoothing, so the smallest profile won ties and Hearth was almost never named. PR 469 switched it to Jelinek-Mercer smoothing and gave Hearth two habits ("kettle's on", "the gist:"). The rows marked "rescored with PR 469" use the fixed scorer.
- **judge:** a reader from another model family gets the shuffled answers and the seven homes' charters, and names a home for each. Keys stay in `runs/<round>/keys/`, and `judge-score` refuses a judge from the player's own family.

```
python modules/cloud-trials/homes.py packets --level self --out DIR        # then derpish; talk needs --prior
python modules/cloud-trials/homes.py score --level self --replies R.jsonl --round H1 --agent haiku
python modules/cloud-trials/homes.py judge-packet --level self --replies R.jsonl --out DIR --seed 18
python modules/cloud-trials/homes.py judge-score --level self --key KEY.csv --replies J.jsonl --round H1 --agent haiku --judge gemini
```

### H1 (2026-12-18): Haiku and ChatGPT play the seven homes

Each home was played in a fresh context. Haiku ran as a Claude Code subagent; ChatGPT ran in the desktop app on BEAST ("6.3 Astra Pro"; memory and Library could not be turned off, see [`runs/H1/chatgpt/RECEIPT.md`](runs/H1/chatgpt/RECEIPT.md)). Every packet, reply, judge sheet and key is in [`runs/H1/`](runs/H1/). Chance is about 1 in 7.

| level | Haiku, kin | Haiku, judged by Codex | ChatGPT, kin | ChatGPT, judged by Sonnet |
|---|---|---|---|---|
| self | 37/89 (42%) | 115/119 (97%) | 33/89 (37%) | 107/119 (90%) |
| derpish | 47/89 (53%) | 119/119 (100%) | 41/89 (46%) | 67/119 (56%) |
| talk | 16/25 (64%) | 28/28 (100%) | 17/25 (68%) | 21/28 (75%) |

Kin counts are from the fixed scorer (PR 469) and cover the answers inside each home's Derpish; the judges saw every answer, shuffled, with the seven homes' charters.

What it says:
- **The homes stay distinct when cloud agents play them.** Both cross-family judges are far above chance at every level.
- **Derpish pulls each agent into its home's own words.** The mechanical kin score rises self < derpish < talk for both players.
- **Whether a reader finds Derpish easier depends on the player.** Codex named every one of Haiku's Derpish answers; Sonnet found ChatGPT's Derpish answers harder (56%) than its plain ones (90%), and talk won some of that back. The judge sheets carry each home's charter, so a reader can tell homes apart by what they do even when they sound alike ([`runs/H1/judged/codex-haiku.md`](runs/H1/judged/codex-haiku.md)).
- **Talk's own benefit is unproven.** On the four shared probes every judged level hit 28/28 for Haiku. Next round: put P13 and P17 in talk, use more than one judge per sheet, and count Hearth's habits as their own column ([`runs/H1/hearth-quirks/`](runs/H1/hearth-quirks/) has Haiku's Hearth with the habits: it used them in only 3 of 17 replies).

## Derpish conditions (suite derpish-conditions, Will 2026-12-18)

How agents work with and without Derpish: 16 setups (Get Derpy on/off x no Derpish, plain Derpish first, High Derpish first, consult Pip x Dialect packs on/off) over 12 common AI, dev and DERPYBase tasks, for cloud and local models, with blind judging by another family. Rows, runner and round D1 (Claude Haiku, Opus, Fable): [`conditions/`](conditions/README.md).
