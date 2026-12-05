# Blind blends, round 3: does the wording of "use DERPYBase" matter? (written before any build)

Written on 4 December 2026 at about 20:15 UTC, and pushed before any builder started. Will asked whether we had tried a normal prompt plus a requirement to use DERPYBase, phrased in different ways. We hadn't. In round 2 the blend builders got a firm "build your app on it" plus the four guarantees spelled out.

## What changes

Every builder gets the same normal prompt and budget as round 2's plain arm, and DERPYBase sitting in its folder: the engine, the kernel's README and the finance-close example. **One sentence changes**, word for word:

| Arm | The sentence |
|---|---|
| exclusive | "You must build this app on DERPYBase. Keep all of its business rules, data and history in DERPYBase, and don't add a separate data store or rule logic outside it." |
| prefer | "Prefer DERPYBase over writing your own data and rules layer, unless it gets in your way." |
| appropriate | "Use DERPYBase where appropriate." |
| light | "DERPYBase is available if it's useful." |

Unlike round 2's told and blend arms, **no builder is told the four guarantees**. What the builder learns about them comes only from the kernel's README and the example. The full briefs are in [`briefs/`](briefs/).

## What stays the same as round 2

- **The targets, prompts and builder models:** service desk (Sonnet 5.5), CRM (Haiku 5.5) and GRC (Opus 5.5). So each new arm compares directly with round 2's plain, told and blend builds of the same target by the same model.
- **The checks and scoring rule:** the same domain checks D1 to D6 and guarantee checks G1 to G4 as [round 2](../SCORING.md), scored 1, ½ or 0, tried in the running app where possible. Domain and guarantees are reported separately.
- **The scorers:** the same scorer model per target as round 2 (Opus for service desk, Sonnet for CRM and GRC), working from anonymous folders.

## Added in round 3

- **A consistency anchor.** Each scorer also gets round 2's blend build for that target, unlabelled among the new ones. If its score moves a lot from round 2's, the scorers disagree with each other, and the write-up says so.
- **An adoption measure**, taken by us from the code, not by the scorers: did the build use DERPYBase at all (yes, partly or no)? How many lines of rule rows does it have, and how many lines of app code?
- **Predictions, written down now.** Adoption and domain scores fall from exclusive to light. The light arm may often ignore DERPYBase and look like round 2's plain builds.
