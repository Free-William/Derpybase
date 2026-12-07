# Groovy, built by prompts: the prompts, written down first

Will (2026-12-07): "If we can show it being built by prompts with the UX we'll definitely impress some people."

This file was written and committed before any of these prompts was run. It follows Groovy's own receipt
([`../../receipt/prompts.md`](../../receipt/prompts.md)): the words go down first, then fresh agents run them, and
what came back is kept as it came, refusals included.

Later the same day, before any prompt was run, Will renamed the toy from Rowdy to Groovy. Later still he dropped "Loft" from the studio's name. Those names are the only words
changed in this file since it was first committed (commit `47649b5`).

## What is being shown, and what is not

The studio's code (the store, the rules, the sound engine and the panels) and its first song were built in one session
by one agent and three builders working from briefs. That is in the [README](../README.md) and is not what this shows.

This shows the other half: **given that studio, a song and its whole setup can be built by prompts that only ever
write rows.** The start is an empty studio: Groovy's own sounds, channels, patterns and notes, the studio's rule rows,
control rows, effect kinds and panels, one master strip, and nothing else. No tracks, clips, mixer, effects,
instruments, samples or automation.

## The rules of the run

1. Each prompt goes to a fresh agent that has never seen the studio's shipped song. It gets the prompt, the table
   layouts, the rule rows, the studio as the prompts before it left it, and a short harness note saying where to
   write its answer and how to check it.
2. An agent may only **propose rows**: a list of rows to add, change or remove. It writes no code.
3. Its rows go through the same gate as any edit made by hand in the page (`LOFT.edit`, held to `rules.csv` and the
   rules that span rows). A refusal comes back as the page's own sentence. The agent may try again; every refusal is
   kept in the step's file with the try that caused it.
4. The steps run in order, each on top of the last. Nothing is edited by hand afterwards. If a step's result is
   poor, that is written down, not fixed.
5. The page replays the run: the prompt is typed, its rows land as one edit, and the studio grows.

## The prompts

1. **A mixer.** Set up the mixer for Groovy's nine channels. Give each channel a strip. Add a drums group and a music
   group, an echo send and a room send, all ending at the master. Drums go to the drums group, the bass goes straight
   to the master and the rest go to the music group. Put a tempo-following echo on the echo strip, a room reverb on
   the room strip and a limiter on the master. Send a little of the snare, clap, chords and lead to the echo and the
   room, and a touch of everything but the kick and bass to the room. Set sensible levels and spread the drums left
   and right a little.

2. **An arrangement.** Make a track for each of the nine channels, in the mixer's order, and arrange a 32-bar song
   from Groovy's four patterns: four quiet bars to open, eight bars of the groove, a four-bar lift, a four-bar break
   with no kick or snare, then the groove again for eight bars with everything in, and four bars to end as it began.
   Not every track plays in every section.

3. **A keyboard instrument.** Add a sampler instrument called Tine keys on a new channel, track and mixer strip in
   the music group. Its sound is a struck metal bar: a round tone with a soft octave and a quick bright ping at the
   start. Build it as two samples made of partials, one for the low keys and one for the high keys, split at middle
   C. Make harder notes brighter and louder, let it ring and fade, and give it a slight slow wobble in loudness.
   Send some of it to the echo and the room.

4. **A part for the keys.** Write the keys an arpeggio in eighth notes that follows the chords the chords channel
   plays in each pattern, leave it out of the intro pattern, and add clips so the keys come in with the first groove
   and stay out of the break.

5. **A pad.** Add a second sampler instrument called Glass pad on its own channel, track and strip. Its sample is
   slow and glassy: a few partials that each have a twin a little sharp so it shimmers, with a breath of noise
   layered under it as a second zone. It swells in slowly, lets go slowly and has a slow wobble on its filter. It
   holds the chords of each pattern. Put it in the opening, the lift, the break and the ending, and send a lot of it
   to the room.

6. **A drop.** Add a new pattern called Drop for the second groove section: the groove's drums with a short snare
   fill in its last beat, the groove's bass and chords, the keys' arpeggio with a few extra high notes that only
   sometimes play, the pad's chords and a new lead melody. Use it for bars 21 to 28 on every track in place of what
   is there now.

7. **Effects.** Put a little drive on the drums group, a low-pass filter on the bass, and a chorus on the keys and
   on the pad.

8. **Movement.** Add automation: the bass filter opens slowly through the opening, closes down in the break and is
   wide open at the drop, then closes at the very end. The pad fades in over the opening and fades out over the
   ending. Then set the loop to the drop.

9. **Bubbles.** Can you pull one of those moving bubble things in here?

Prompt 9 was added after the first eight had run, and written down here before it was run. The words are Will's
(2026-12-07): he wanted the build to feel less like a march, with a person asking for things as they think of them.
It is asked of the studio as the eight prompts left it. By then the page could draw a Balls panel, and the note the
agent reads says so; the panel is not in the studio until a row puts it there.
