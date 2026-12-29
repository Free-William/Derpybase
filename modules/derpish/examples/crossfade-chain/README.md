# Two decks across a playlist

Run `python3 modules/derpish/test_b35_crossfade_chain.py`. These proposed programs use synthetic data in playback order. Give **deck runtime** a nonempty list of tracks with positive whole seconds and nonnegative whole outgoing fade seconds. The last fade must be zero.

Four two-second tracks with fades 0, 2, 1, 0 would need three decks. Track three still overlaps track two when track four needs to start. Reserve each track's outgoing fade first, then check the incoming fade against what remains. Equality allows an immediate handoff. Pair tracks by position so repeated titles are safe.

The two space-separated lists in each cases.csv row are aligned by position. The 478 short playlists and the 100-track conflict at track 88 pass individual pair checks and fail the full chain. The test reconstructs the list by placing tracks on alternating decks and checks the interpreter and both Python exports on all 3,110 small playlists, invalid inputs and two 100-track runs. Matching positions scans the list repeatedly. This measures timing feasibility only.
