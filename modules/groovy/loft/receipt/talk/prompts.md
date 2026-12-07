# Groovy, built by talking: the second script, written down first

Will (2026-12-07): "On Groovy, let's make the script more natural with more human questions initially. [...] Have
the initial descriptions be a bit more vague and allow for some correction."

This file was written and committed before any of these asks was run. The first script
([`../prompts.md`](../prompts.md)) reads like a specification: each prompt says exactly what to build. This one reads
like a person who is not sure what a studio needs. They ask, look at what came back, and correct it.

## What is the same

The rules of the run are the first script's, word for word: a fresh agent per ask, rows only, through the page's own
gate, in order, each on top of the last, refusals kept, nothing fixed by hand afterwards. The start is the first run's
empty studio with its music panels taken out ([`empty/`](empty/)). The first run is kept as it is, beside this one.

## What is different

Will, a minute later: "I think with a human you'd get more iteration when we don't get what we want, so first we'd
ask for the Digital Audio Workstation...it wouldn't have all the features, we'd ask for more, describe things more
vaguely, that sort of thing."

- The studio itself is asked for. The kit that lands first brings the sounds, the rules, the dials and the effect
  kinds, and only two panels: the rows and the prompts. There is no arrangement, mixer, instrument, routing or chart
  panel until an answer adds its `panels` row. (The page can draw those panels; a panel shows because its row is
  there. The panels' code was not written by these asks.)
- The asks are vague on purpose. Where an ask leaves a choice open, the agent makes it, and the choice is on the
  record whether or not it was a good one.
- Some asks correct the answer before them. The agent that gets a correction sees the studio as the earlier answer
  left it and nothing else: not the earlier ask, not who answered it.
- The person does not know the studio's words. An agent has to work out which rows a plain sentence means.

## The prompts

1. **A workstation.** Can you make me a digital audio workstation in here? Nothing fancy to start, just somewhere I
   can lay these loops out in time.

2. **Where do I mix.** Okay. Everything's the same volume though. Where do I mix?

3. **The drums as one thing.** The drums are kind of in each other's way. Can I treat them as one thing? And is
   there a way to make stuff sound like it's in a room, not just dry?

4. **Make it a song.** Can you turn these loops into an actual song? A minute or so. Start small and let it build.

5. **Too much too soon.** It all comes in too fast. Can the start be emptier? And I'd like a part in the middle
   where the drums drop out for a bit.

6. **An electric piano.** Is there something like an electric piano in here? That warm, bell-ish sound. And
   somewhere I can tweak it.

7. **Softer, and give it a part.** Nice, but it's a bit harsh. Can it be softer? And it isn't playing anything yet.
   Could it play along with the chords?

8. **Something soft underneath.** What about something soft underneath it all, kind of glassy and slow? Mostly in
   the quiet parts.

9. **A big moment.** I want a big moment near the end where everything hits at once, with a new tune on top.

10. **Build up to it.** The big moment just sort of arrives. Can it build up to it? Like the bass getting brighter
    on the way in.

11. **Grittier and wider.** Could the drums be a bit grittier, and the piano a bit wider?

12. **Where does the sound go.** I've lost track of what's plugged into what. Can I see where the sound goes? And
    some charts of the whole song would be nice.

13. **Not that one.** The charts are great. The plugged-in picture is more than I wanted though, I only wanted to
    check the drums go through the room. Can you take that one away again?

14. **Faster.** Can the whole thing go a bit faster? It drags.

15. **An ending.** How do I make it end? It just stops.

16. **What have I got.** Where can I see all the sounds and loops I've got? And can I open a piece of music from a
    file?

17. **Bubbles.** Can you pull one of those moving bubble things in here?

## Written after the run began

Asks 1 to 12 and the bubbles ask were committed before any was run. Four were not.

- Ask 13 was added after ask 12's answer came back with two panels, on Will's note the same hour that the interface
  an answer brings should be offered as a best guess ("let me know if you had something else in mind"). It is the
  person saying they had something else in mind.
- Asks 14 and 15 came from the team, who read the draft while it ran (Habitat 584) and named what a beginner would
  ask that the script did not: can it go faster, and how does it end. Their other ideas (splitting asks 3 and 12,
  hearing one sound alone, answers that miss on purpose) would mean running the earlier asks again and are kept for
  a third script.
- Ask 16 was added when the run was otherwise done: nobody had asked for the browser, so the built studio had no way
  to open a score. A person would notice and ask.
- The bubbles ask had been run twice before its last run, as ask 13 and then as ask 16 (accepted on the first try both
  times). Those answers were set aside each time an ask was added before it, and it was run again by a fresh agent on
  top of everything before it. It is ask 17.
