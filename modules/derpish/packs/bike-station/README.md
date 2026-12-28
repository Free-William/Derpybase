# Pairing at a bike station

Use the three programs in `business/bike station` once per station. Each line gives whole dock capacity (at least one), opening bikes and three consecutive intervals. The v2 fields rain1 through rain3 count returns and demand1 through demand3 count hires. Carry bikes forward. Never share docks between stations.

This example asks what is possible when order within an interval is free. Pair as many returns and hires as possible first. At a full station hire before returning, otherwise return before hiring. Each pair restores the opening count. Apply the remaining events and carry the result to the next interval. A recorded order takes precedence and falls outside this example.

With one empty dock and two returns and two hires in interval one, return, hire, return, hire serves everyone and leaves zero bikes. Unused intervals take zeroes. Batching both returns first refuses one and misses one hire. Run `python3 test_b35_bike_station.py` from modules/derpish to compare both minima separately over 61,731 paths.
