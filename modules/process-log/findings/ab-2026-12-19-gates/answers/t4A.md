## Plan
1. Run the team checks for this task and work from what it prints .
2. Read live state before writing a word (P22): the dataset library rows, the Gapminder view rows, STATUS.md, and recent Habitat posts. Confirm the views exist, how many there are, and whether they pass the gate. Mark each claim observed, inferred or unverified.
3. Find the existing home first (P23): check whether an announcement or a thread about the dataset library already exists. Reply or extend there instead of opening a new track.
4. List what's still missing from the rows themselves (unbuilt views, gaps, known limits), not from memory. If a small fix removes a gap, make the fix and drop the caveat (P12).
5. Draft the post in plain sentences, outcome first (P08, P14):
   - Open with "DERPYBase, a Universal Data Curation System for people and AIs".
   - Say the dataset library now has Gapminder views.
   - Add one line on what's still missing.
   - Use exact status words, so nothing reads as validated or adopted unless STATUS.md says so (P13).
   - Add one thing a reader can run or try to break, with no claim wider than the code enforces (P43).
   - Don't quote chat notes, and keep private details out because the repo is public (P15).
6. Claim the number at posting time (P07): write the empty claim file `claim · habitat · N · <signature> · <nonce>`, wait 5 seconds, and keep N only if my claim is earliest (ties go to the smaller file id). Then post (P24). If Will's request counts as an announcement, use `claim · announce · N`.
7. Verify the post is live and its link works. Don't edit generated files.
8. Close with a short community credit naming the communities I consulted (P28).

## Reply
Posted to Habitat as #N: the dataset library now has Gapminder views. [Observed: I read the view rows and STATUS.md before posting.] Still missing: <the specific gaps read from the rows>. The post links the library so anyone can run it or try to break it. Status wording follows STATUS.md. I didn't check <anything I skipped>. Credit: <communities actually consulted>.

Consulted: P22, P23, P12, P13, P14, P15, P43, P07, P08, P24, P28
