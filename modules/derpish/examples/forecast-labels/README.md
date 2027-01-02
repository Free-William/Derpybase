# Which tank should get the rain first?

With two empty one-unit tanks, one unit of rain and no draws today,
the through4 forecast **3** makes B safe. Tomorrow could be dry with
no draws (either inlet works today), or dry with one B draw (only B
works today). The receiver returns `('B', True)`. True means the label
could hide a tie. `('AB', False)` means both choices always work.

Run `python3 -B modules/derpish/test_forecast_labels.py` from the repo root.
The example uses invented whole units and a proposed program in a temporary
language. The host validates context.csv and labels.csv, then Derpish
indexes the ordered label list by final rain, A draw and B draw.
Both ends agree on the same files and scope in advance. Send
`(scope, forecast.send(final_day))` after checking for a Held.
The Python receiver sees only that pair, capacities, opening levels
and today's rain and draws. Each tank holds at least one unit.
Fill the selected tank, spill into the other, lose any remaining rain,
then serve draws. Tomorrow's inlet can change freely after observation.

| Scope | Maximum capacity | Maximum rain or individual draw | Labels |
| --- | ---: | ---: | ---: |
| small | 3 | 2 | 4 |
| through3 | 3 | 3 | 5 |
| through4 | 4 | 3 | 7 |

For each scope, the test finds opposite strict winners for every pair
of final days in the context row's clique. Those days need distinct
labels. It also checks every label against every opening and current day
by moving one unit at a time, minimizing total missed units over both days.
The receiver holds conflicting days with their two costs.

Use `receiver.decide(caps, start, today, packet, lambda: sender.reply(final_day))`
to show every optimal inlet. Only a mixed group triggers the callback.
For the example above, reply class 0 restores AB and class 1 confirms B.
If the sender returns None, display “B guaranteed, tie unknown”. A reply
from another scope or label is held. Match the request to the original
forecast and table version before calling. Only localClass travels in
the four data bits. The scope and original label frame that reply.

Each label is keyed by scope, maximum capacity and day ID. Group days
within a label by their identical tie patterns across all proven contexts,
numbering classes from zero in day order. The largest groups have 7, 16
and 15 classes respectively. The through4 classes match the Beast study
2026-12-27-b35-tie-queries-codex-beast.classes.csv. The same proposed
lookup reads both columns. The receiver replays the smaller group locally.

The guarantee-only fork uses `receive` without a reply. On through4 it
leaves 143,484 histories uncertain, including 73,604 actual ties.
The saved fork in exact.csv uses
49 classes for through4 and preserves every tie without a second message.
It comes from 2026-12-27-b35-ties-codex-beast.labels.csv in Discussions.
The test checks every class and its alignment with the seven-label table.
