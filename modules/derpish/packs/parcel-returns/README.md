# Which parcel scans agree?

Run the proposed `parcel outcome` on one validated parcel history in the
sandbox. Each row has an integer `minute` and a `state` of `sent`, `delivered`
or `returned`. Validate that vocabulary before use. The reason labels cover
only these three states. This example does no grouping or raw input validation.

At the greatest minute, repeated identical states agree. A delivery and a
return at that minute give a disagree hold naming both states in either order
of arrival. Call `latest scans` on the same history for all supporting rows,
including their minutes and repeats. Earlier disagreements expire when a later
minute establishes agreement. Empty input gives a missing hold.

The cases encode minute-state pairs separated by pipes. The 1,555 histories
cover zero through four scans over two minutes. Picking the last scan would
silently resolve all 882 conflicts. Run `python3 modules/derpish/test_b35_parcel_returns.py`
from the repository root to check the interpreter and both Python exports.
