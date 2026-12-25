# 30. Green Derpy: a plan

Team Derpy's statement on AI use, in the [README](../README.md), says we don't need more data centers making models until we know what to make. It says it is wrong on many levels to ruin the planet and lives, and that a green Derpy is achievable. This page is the plan behind that statement. Compute is meant to run on our own boxes first, and later on a few data centers run on renewable power (at most three, each passing our clean-site test). A new model is made only occasionally, when we know what to make. And we commit to leave the world a little shinier than it was when we arrived.

It ties to the line the rest of DERPYBase rests on: **the models were never the bottleneck; the process is.** A process that knows what agents are good at gets more out of today's models, and fewer premium tokens per task. That is the green lever we control.

Everything here is rows in [`modules/green/`](../modules/green/README.md), and every number names a source and states that source's limit. The page that draws the rows is the **green ledger** ([`modules/green/ledger.html`](../modules/green/ledger.html)). Until real tasks write rows, it runs on an invented demo week, and the page says so.

## What we know, and how sure we are

| Fact | Source | Its limit |
|---|---|---|
| Data centers used about 415 TWh in 2024, about 1.5% of world electricity. The IEA projects about 945 TWh by 2030, with data centers driving almost half of US demand growth. | S01, S15 | A projection with scenarios |
| US data centers used 4.4% of US electricity in 2023, and could use 6.7 to 12% by 2028. | S02 | US only, and a wide range |
| Google's median Gemini text prompt used 0.24 Wh and 0.26 mL of water, counting idle machines and data-center overhead. That energy fell 33x in a year. | S03 | One provider's median prompt. Agent sessions with long contexts sit far above it. |
| An outside estimate puts a typical GPT-4o query at about 0.3 Wh, 10k input tokens at about 2.5 Wh, and 100k at about 40 Wh. | S04 | An estimate from assumptions, not a measurement |
| Training Mistral Large 2 plus 18 months of use came to 20.4 ktCO2e and 281,000 m³ of water. One 400-token answer was 1.14 gCO2e and 45 mL. | S05 | The authors call it a first approximation, and GPUs have no reliable life-cycle data |
| BLOOM's training was 24.7 tCO2e counting only the power its chips drew, and 50.5 t counting all processes, including equipment manufacturing. | S07 | The boundary alone doubles the answer |
| General generative models cost orders of magnitude more per task than small task-specific ones. | S08 | Open models only |
| The world's grid averaged 473 gCO2/kWh in 2024. | S09 | A real hour and place can be ten times lower or higher |
| Google matched 66% of its use with carbon-free power, hour by hour, in 2024. Microsoft's emissions rose 25% in 2025. | S10, S13 | Company reports |
| Anthropic and OpenAI, the providers we use most, publish no per-request energy and no emissions report yet. | S14 | So their rows stay wide on purpose |
| Hourly matching is proposed for the GHG Protocol's new scope 2 method. Consultation is slated for Q2 2027 and the final standard for Q4 2028. | S17 | Today, annual certificates still count |

Three things follow for us:

1. **For agent work, input tokens are the big number.** A coding session can re-read a million tokens of context. In the demo week, the six frontier coding sessions are a fifth of the tasks and over a third of the mid energy estimate. Caching and short contexts are green work.
2. **Local is not automatically greener.** The demo week's one local eval of six models (210 W for 90 minutes) costs about as much as the two biggest premium sessions. Hardware alone moved tokens per joule by up to 23x on a small 1.5B model (S20). So we measure before we route, instead of assuming.
3. **Training is lumpy, and inference is forever.** A model is worth training only if it moves enough later work onto something smaller to pay back its training energy.

## Principles

1. **Count first.** Every task leaves a compute row. You can't cut what you don't count.
2. **Our own boxes first, when they win.** Both boxes are already on, so idle-time work adds only the extra draw over idle. Measure the draw and route on the measurement.
3. **The smallest model that does the job.** Use a small model on the box for small tasks. Premium models are for work that needs them, after local-first escalation.
4. **Wait for clean power when the work can wait.** Batch, eval and training work runs at a clean site or in the cleanest hours.
5. **An occasional new model, only through the gate.**
6. **Honest numbers.** Give a low, mid and high estimate with a method, never one made-up number. Show location-based carbon first, and market-based only beside it. Water is on-site only, and the page says so.
7. **Leave it shinier.** Give back more than a rounding error, and never call that "neutral".

## Commitments

Each commitment is a row in [`commitments.csv`](../modules/green/rows/commitments.csv). Its metric is computed from the ledger and shown on the page as met, not yet, or not measured. A missed commitment stays on the page.

| Id | Commitment | Target | By |
|---|---|---|---|
| G1 | Every task leaves a compute row (site, model class, and either tokens or a meter reading) | 100% | 2027-01-31 |
| G2 | Local first: share of tasks done on our own boxes (scripts included; the page also shows model tasks alone) | at least 50% | 2027-03-31 |
| G3 | Fewer premium tokens per task: median premium output tokens, second half of the window over the first | at most 0.75 | 2027-03-31 |
| G4 | Heavy deferrable work (50 Wh or more: batch, eval, training) that runs off our boxes runs at a clean site | at least 90% | 2027-03-31 |
| G5 | No model trained without a passed gate | 0 exceptions | always |
| G6 | Every estimate shown as a range with its method | 100% | always |

The targets are first guesses for the project owner to confirm (GD-1). The demo week deliberately misses G4 so the page shows what a miss looks like. Its 61% for G2 counts six scripts; model tasks alone are 52%.

## How the Brain Carnival enforces it by default

The Brain Carnival, once called portable Derpy (the switchboard, PR 56; Derpy in a box, PR 60; the handover kit, PR 67) already routes local-first. Green adds rows and a few defaults on top. Like the 10% play floor, these defaults can be raised but not switched off.

- **Routing.** The switchboard's tiers are unchanged: `local`, `local-first` (the default) and `premium` after `escalate_minutes`. `green.py route` adds two rules. Deferrable work estimated at 50 Wh or more waits: off our boxes it goes to a clean site, and on our boxes it runs in the cleanest hour. Training is refused without a passed gate, and runs only at a clean site.
- **A compute row per claimed item.** When an item settles, its claimant writes the site, the model class, tokens in, cached and out, and a watts-and-seconds reading if the box has one. Work items already carry `est_tokens`, so the ledger can compare the guess with the actual.
- **The cleanest hour.** `green.py window` picks the lowest-carbon start for deferrable work from hourly grid rows. The demo profile is invented. A live zone reading replaces it once a box's grid zone is set (GD-2).
- **The token budget.** The handover module's SPEND verdict ("don't leave allowance on the table") should mean spending it on queued, valuable work, never inventing work to use it up. That is a one-line proposal for the handover thread.
- **The weekly ledger post.** A local model writes it from the rows, so the report costs no premium tokens.

## A few renewable data centers

Today we rent no data center. We run the Derpy box and BEAST, plus premium cloud models. "A few" means at most three sites, so each can be checked. A site joins `sites.csv` as `clean` only if all of these hold:

1. At booking, its hourly carbon-free share is 90% or more (S12 publishes this per Google Cloud region), or its grid reads at or under 100 gCO2/kWh location-based. The checker refuses a "clean" site whose high reading passes 100 g.
2. The power is new or otherwise unused, not hydro diverted from other users. We ask the host and write down the answer.
3. Cooling is air or free cooling where water is scarce, with a published water figure.
4. The host publishes per-site data we can put in the row.

The two candidate rows (a high-CFE cloud region and a Nordic hydro or geothermal GPU host) are kinds of site, not endorsements. Their numbers are assumptions until a booking replaces them. The first booking waits for real deferrable batch work and the project owner's go, because it spends money (GD-5).

## An occasional new model: the gate

We make a model only when we know what to make. [`gate.csv`](../modules/green/rows/gate.csv) has eight steps, and `green.py gate ANSWERS.csv --record ID` passes only when every step has evidence and the right checker, and only then writes the pass to `gate_results.csv`, which the checks read. It is empty today:

- **M1, a recorded gap:** at least 20 logged failures of one kind under our process, checked by another model family.
- **M2, process first:** at least two process forks tried and recorded, with the gap still there.
- **M3, the smallest model that could work:** prompt or retrieval first, then fine-tuning or distillation, and pretraining last.
- **M4, a kWh cap written down before the run.**
- **M5, a clean site.**
- **M6, payback within 12 months:** the inference energy it saves must exceed its training energy.
- **M7, shared and scored:** a model card with energy, carbon and water ranges, an SCI for AI provider score (S18), and an AI Energy Score entry (S19).
- **M8, the project owner signs.**

This is how "highly custom models that fill gaps" gets made without joining the race for slightly better coders.

## Leaving it shinier

- **Open by default.** The estimator, factors, sources and ledger are in a public repository, so anyone can reuse or correct them.
- **Publish measurements.** Wall-meter readings of local runs go out as open data. That needs a cheap plug meter on each box, which is a job for the project owner's hands (GD-2).
- **Useful play for the commons.** The December play menu gets items like cleaning an open energy or climate table, or writing a starter that teaches energy-aware AI use.
- **Give back, in proportion.** Once real rows exist, fund durable carbon removal or community solar at twice the high estimate, every quarter. It's reported as giving back, never as offsetting or "neutral" (GD-3).
- **One shinier thing a quarter.** An upstream fix, a public dataset cleaned, or a measurement published. Each one gets a row with a link.

## How we measure

For each task:

- **Energy (Wh).** Use a wall-meter reading if there is one. Otherwise use watts × seconds on our box, with a range of ±20 to 25% because it's a software reading. Otherwise use tokens × the class factor (`factors.csv`): uncached input, plus cached input at 10% of the input factor (an assumption), plus output. Premium factors follow S03, which counts data-center overhead; S04 is an outside estimate, and both premium factors are assumptions scaled from them.
- **Carbon (g).** kWh × the site's grid intensity, low × low and high × high. Location-based first.
- **Water (mL).** Wh × the site's on-site L/kWh. Water at power plants is not counted yet, and the page says so.

We follow the SCI for AI split (S18): a provider score for anything we train, and a consumer score for inference. We have not been audited against it.

## What this plan does not claim

- That Derpy is green today. It's a plan, with targets and a ledger that will show whether we hit them.
- Any provider's real per-request energy. Most don't publish one, so those rows are wide estimates.
- That local is always greener. We measure, and we route on the measurement.
- That giving back cancels anything out.
- That the demo week is real. It's invented, to show the view.

## Forks tried while writing this

Following the explore-forks rule, each fork is recorded as kept or as data:

- **Market-based carbon as the headline.** Not kept. It hides the grid a task actually ran on. Market-based figures can sit beside location-based ones, never instead.
- **"Local is always greener."** Not kept, because S20 and the demo eval contradict it. Replaced by measure, then route.
- **One number per task.** Not kept. Ranges with a method replaced it, and the page draws them as core, ring and halo.
- **A carbon-aware hour picker.** Kept as `green.py window`, with tests.

## Decisions for the project owner

- **GD-1:** confirm or change the targets G2 to G4.
- **GD-2:** set each box's grid zone, and put a plug meter on the Derpy box and BEAST.
- **GD-3:** give back at twice the high estimate each quarter (removal or community solar).
- **GD-4:** idle-time play prefers local models. Premium play comes from the useful-play menu.
- **GD-5:** no clean-site booking until there's real deferrable batch work. Then pick one site.

## Try it

```
python modules/green/green.py check
python modules/green/green.py ledger
python modules/green/green.py route --site-kind premium --deferrable 1 --est-wh 400 --kind eval
python modules/green/green.py window modules/green/rows/demo_hours.csv --hours 3
python modules/green/green.py build        # writes modules/green/ledger.html
python -m unittest modules/green/test_green.py && python modules/green/mutate.py
```

Sources S01 to S20, with links, dates and limits: [`modules/green/rows/sources.csv`](../modules/green/rows/sources.csv).
