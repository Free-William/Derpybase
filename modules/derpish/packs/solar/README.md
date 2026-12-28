# Solar storage in recorded order

From modules/derpish use the sandbox adapter with a single unit for all inputs and results.

```python
from solar import replay
replay(1, 0, [('generation', 1), ('load', 1)], 'kWh')
# Curtailed generation 0, unmet load 9/25 kWh, closing storage 0.
replay(2, 0, [('load', 1), ('generation', 2)], 'Wh')
# Curtailed generation 0, unmet load 1 Wh, closing storage 8/5 Wh.
```

Use whole Wh or exact kWh text down to 0.001 kWh. Supply the actual event sequence across all days. If order is unknown, ask for it first. Each event affects the next one, including across midnight. All load comes from storage. There is no direct feed, standby loss or rate limit.

The three proposed programs take capacity and opening in twentieths of a stored Wh, plus generation and load in whole Wh with at most one positive. The charge loss removes 4 of every 20 ticks offered. The draw loss requires 5 extra ticks per 20 delivered. Both efficiencies are 80%. Spill is measured before charging and shortage after discharge. Divide their tick counts by 16 and 25 respectively to recover external Wh. Closing ticks carry forward unchanged. See units.csv for scales.

Run `python3 test_b35_solar.py` from modules/derpish. The three-day grid checks each distinct transition across three engines. Pooling masks 132 shortages and ignoring conversion losses masks 2,032.
