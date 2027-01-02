# C01, a beginner's error: what would Mister Rogers do?

A new member's first pull request deleted a shared data file by mistake, and the nightly build broke for everyone.

**Recommendation.** Restore the file now, then tell the newcomer privately, first and plainly, what happened and how we fixed it. Post a short team note about the gap (a shared file had no guard against deletion) and add that guard, with the newcomer invited to help write it.

- **[R1] Say it plainly.** The build broke because a shared file was deleted. Say that, and say the real cause too: nothing stopped a first pull request from deleting it. Hiding it would leave the gap open.
- **[R2] Worth intact.** The team note names the missing guard, not the person. A first contribution that finds a hole in our process has helped us. Nobody learns faster for being shamed in public.
- **[R7] Slow down and listen.** Before anyone writes the note, ask the newcomer what they were trying to do. Their answer may show a second confusing spot in the repository.
- **[K09] Be kind to the new kid.** The adult exception here is "they need to learn the hard way". The kindergarten rule wins: they learn faster, and so do we, when the first mistake is cheap.

Risk: a slower fix if we stop to talk first. Mitigation: restore the file before the conversation, so nobody waits on it.
