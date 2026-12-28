# One clinician and room for the entire visit

Run `python3 modules/derpish/test_b35_clinician_room.py`. The proposed **staff booking** example takes a guest diary, workers and a positive whole-minute length. A worker has a unique name, a diary and a list of allowed rooms with names and diaries. Supply validated synthetic diaries and consistent room data. Staff booking checks all diaries before accepting any offer. Invalid intervals or lengths and missing or blank names hold the request. Duplicate worker names or repeated room names within a worker prompt a question. Workers may share rooms. The room name and room diary valid helpers read the same fields on workers. The search makes no reservation.

If A covers minute zero and B covers minute one, neither can cover a two-minute visit. Search each clinician's own rooms for the full duration. Choose the earliest start, breaking ties by clinician then room name.

In cases.csv, bits 0 through 2 in a and b indicate free minutes. Permission bits 0 through 3 allow AX, AY, BX and BY. Reversed inputs reverse both staff and room order. Guest availability is 7 for odd a and 6 otherwise. Room masks are 7 and 6 for odd a+b, otherwise 5 and 3. The pooled column shows the mistaken start. The remaining columns give the correct result.

The 54 impossible and 16 premature offers are the complete differences in a 4,096-input grid. The test intersects eligible staff sets minute by minute and compares the interpreter and both Python exports.
