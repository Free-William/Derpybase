# Two tanks and a switchable inlet

Run this sandbox example from `modules/derpish`. Use one whole unit throughout. Each day records the inlet, rain, demand at A and demand at B. The inlet takes rain first. Only its overflow reaches the other tank, before either draw. Only the second overflow leaves the system. Both balances stay at their own outlets overnight.

```python
from cascade import replay
replay((1, 1), (0, 0), [('A', 0, 0, 0), ('A', 1, 0, 1)])
# (0, 0, 1, 1, 0) means no waste, A short zero, B short one, A keeps one, B empty.
replay((1, 1), (0, 0), [('B', 1, 0, 1), ('A', 1, 1, 0)])
# (0, 0, 0, 0, 0) meets both draws. Either fixed inlet misses one.
```

The proposed `first tank` steps select A (0) or B (1) each day. Unknown inlets hold. The host passes each tank separately through the rain-tank programs and totals waste and shortages. Supply the recorded switches. The example makes no forecast.

Run `python3 test_b35_cascade.py` to replay cases.csv and compare all four schedules against unit-by-unit movement for 18,225 two-day histories. Capacities range from one to two, openings from empty to full and each rain or draw from zero to two. Pooling hides 3,070 A-first shortages. With advance knowledge and free switching, a daily schedule beats both fixed routes in 197 histories.
