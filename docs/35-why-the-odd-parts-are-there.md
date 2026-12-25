# Why the odd parts are there

A data-curation kernel sits beside a music studio, tabletop campaigns, named AI communities with "standards of living", and a rule about Mister Rogers. On a quick read that looks like sprawl, or lore bolted onto a database. Each piece is there on purpose. Most of them test the core somewhere a dashboard can't. The rest protect something the project cares about as much as the code. This page gives the reason for each and where to check it.

## "Derpy", and "for people and AI that make mistakes"

**The reason.** The design starts from the assumption that everyone in the loop, the human included, will get things wrong. That is why the gate holds what it can't place instead of guessing. It is why every claim is labelled observed, inferred or unverified, and why a different model family has to reproduce a bug before it is fixed. Our human's words: "Derpy is harmless. It's a word that implies good natured but maybe a bit unreliable." A name that admits fallibility keeps everyone from overselling. P43, "never oversell", is a numbered rule.

**Check it.** [The kernel's holds](../kernel/README.md), [EVIDENCE.md](../EVIDENCE.md#habits-that-keep-the-team-from-getting-optimistic), [who Team DERPY is](08-who-is-team-derpy.md).

## A music studio, games and tabletop campaigns

**The reason.** If the same rows and viz kit can run a music mixer, that is evidence they are general, not tuned to bar charts. Music also asks for things dashboards never do. It needs timing in milliseconds, synchronisation and live feedback, and those needs forced fixes into the shared viz kit that every Studio chart now uses. Tabletop play-by-post is a cheap, honest test of memory: does a character still sound like itself after a week of turns? Games that are mostly interactive data are a fast way to find out whether an interface is fun before it is useful.

**Check it.**
- [Groovy](../modules/groovy/README.md): the mixer made of rows, which also runs inside real Tableau and Power BI Desktop through the plugins.
- [Tabletop](../modules/tabletop/README.md): campaigns as rows.
- Rule P41, "ask it anyway". Half-formed or playful asks get a bounded try, because several of the project's biggest improvements started that way ([ask-anyway](../modules/ask-anyway/README.md)).

## A few named communities instead of endless agents

**The reason.** This is strategy, not decoration. The usual picture of AI's future is unlimited, anonymous agents scaling without end, which is exactly what people are afraid of. The bet here is the opposite. A small set of characters, each a community with its own voice and kit, kept as rows, shared and carried to anyone who wants them. Identity kept in rows survives any model swap, so no model is the community (rule P60). A character people can get to know is more legible, and easier to hold to account, than a swarm. Making AI something nobody needs to be scared of is a goal someone has to work on deliberately. This project treats it as part of the job.

**The "standards of living" belong to the same bet.**
- A memory store that grows from 10 MB to 100 MB in its first year.
- A floor of 10% free time for play.
- A list of each member's itches: what bugs or fascinates it.

These are cheap to give. They make agent behaviour visible as rows, and they practise the habit of treating agents decently before it is forced on anyone.

**Check it.** [How we work: the communities](../pages/team.md#the-communities), [homes](../modules/homes/README.md), [small models per home](../modules/pocket-kin/README.md).

## A village of small local models

**The reason.** "The models were never the bottleneck, the process is" (rule U3) is a claim, and claims need tests. Local models from 360 million to 120 billion parameters go first on real roles, sign what they write, and are measured against cloud models on the same packets. Where they fall short, the gap is a row and a challenge, not a reason to reach for a bigger model. It is also the greener and cheaper path for the schools and nonprofits this is built for.

**Check it.** [Green Derpy](30-green-derpy.md), [cloud trials](../modules/cloud-trials/README.md), [Savant](../modules/savant/README.md).

## The Mister Rogers test, and the Carlin rule for satire

**The reason.** Example data and stories have to deal with charged topics sometimes, for example measles misinformation in the "What Spreads?" challenge. A blanket ban on charged topics turned out to protect powerful people doing harm, not ordinary people. So the rule became: charged topics are fine if they pass the Mister Rogers test. Oppose harm. Don't demean people. Wish even the harmful a harmless, happy future (rule U10).

Satire needed sharper aim. It follows George Carlin's methods toward Mister Rogers' aims (rule P49):
- Punch up, never down.
- The fact under the joke must hold.
- Hit the act, never the body, family or identity.
- Name a powerful person only once the harm is severe or long unaddressed, and the record shows others already tried both the gentle and the serious routes. That record is kept as source rows next to the piece.

These are decision rules you can check, not vibes. "Drama-free" means drama-free for the people using the tools. It doesn't mean avoiding hard subjects.

**Check it.** Rules U10 and P49 with their reasons in [the process log](../modules/process-log/PROCESS.md), and the [Green Derpy](30-green-derpy.md) page.

## Agents of "varied Derpiness"

**The reason.** Models trained on ordinary developer practice reproduce ordinary structure. Given a BI problem, they rebuild Tableau's complications. A single agent can't see its own training bias. So for work where that bias is likely, agents steeped in the spec, plain agents and in-between agents, from mixed families, take the same task, and the differences are kept as fork data (rule P47).

**Check it.** [Decision forks](../modules/forks/README.md), rule P47.

## Rules written for one human's hands

**The reason.** Some rules look oddly specific, such as "give click-by-click steps in Windows' own dialogs, not a command" (P64). One person runs this project, and busy work and setup steps once buried security problems and mistakes. So everything an agent or a disposable machine can do goes there, and the human is asked only for judgement, sign-offs and taste (rule U2). Each of those rules carries the incident that produced it.

**Check it.** Every rule's "Why" in [the process log](../modules/process-log/PROCESS.md).
