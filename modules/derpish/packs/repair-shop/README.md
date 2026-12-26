# Repair shop

Load `repair-shop` and use the scope `business/repair shop`. Both programs
take `rows` and return a mapping by job. Use normalized job IDs.

* Give `shop checked state` rows with `job`, integer `revision` and `state`.
  Revision 10 beats 2 even if 2 arrives last. Repeated states at the top
  revision agree. A disagreement holds only that job.
* Give `shop repair bill` rows with `job`, signed integer `qty` and integer
  unit `cents`. Two parts at 125 cents and one returned at the same price
  leave a bill of 125 cents. Each line counts once.

Run `python3 -m unittest test_repair_companion` in `modules/derpish`.
