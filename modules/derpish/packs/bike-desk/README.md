# Bike desk

Run `python3 modules/derpish/test_b35_bike_desk.py` from the repository root.

Use **free time** in **business/thing time** with a booking in `thing` and dated repairs in `shop`. Each row carries a bike ID and whole start and end ticks on the same timeline. Use consistent bike IDs and include all three fields. An absent bike field, null ID or empty string holds the check with “bike ID is missing”, even for an empty shop or a repair outside the booking. Zero is a valid ID. Text IDs are compared as supplied, including spaces. Supply repairs relevant to this desk. Every interval must be valid, even for another bike.

A booking for bike 1 from 2 to 5 can start when a repair ends at 2. It can finish when another starts at 5. A repair from 4 to 7 on bike 1 holds that booking with “bike under repair”. The same repair on bike 2 leaves it free. A start at or after the end holds with “start must be before end”.

The result is True when this repair check passes. Loan availability and duplicate-loan checks remain separate. The rows add up one result per repair so a malformed interval cannot vanish during filtering. The tests compare 1,250 combinations to the shared ticks of two ranges, then check empty and mixed lists.

These proposed programs use existing words on synthetic rows. No booking is written.
