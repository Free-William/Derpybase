# Review of R3 (db3a46a7): dlt bridge splits landing output per schema version

How I tested: `dlt` is not installed here. I called the real `landing()` sink with a stand-in `dlt` module (the same trick the new test uses), then ran the real `readers`, `bring_in` and `send_out`. Scripts: `/tmp/r3/h.py` (helpers), `/tmp/r3/a.py`, `/tmp/r3/b.py`; run with `cd /tmp/r3 && python3 -B a.py` (or `b.py`).
`python3 -m unittest test_data_io`: 106 ran, OK, 15 skipped. I did not run any test that needs `dlt`, so the new end-to-end split tests are unverified here. In the tables below, v1 = (fill_id, paid_amt) and v2 = v1 + days_supply.

1. **An older value silently overwrites a newer one when a load returns to an earlier schema.**
   Why it matters: records are grouped by schema version, not by arrival time. A directory is read in file order (`fills`, then `fills__v2`), so a later v1 load is applied before an earlier v2 load. The stored value is wrong, with no hold and no flag.
   Reproduction (`b.py`): land v1 `RX9=1.00`, then v2 `RX0=12.50`, then v1 `RX0=99.00`; plan, approve `fills__v2.fill_id` with attr `fills`, load. Observed: `fills 4 admitted 0 held`, `fills__v2 4 admitted 0 held`, and `RX0 paid_amt=12.50`. The newest value was 99.00.

2. **A new column silently puts new records into a different entity kind.**
   Why it matters: this is the case the change exists for. `fills__v2` is planned as an unrelated stream with kind `fills_v2`. Its declared key is auto-approved (`approved declared`), so with no one deciding anything the data forks into two tables. The store-overlap check in `plan` does not help when the new load holds only new ids, which is normal for incremental loads. The new test avoids this by approving `{"attr": "fills"}` by hand.
   Reproduction (`a.py`, "incremental"): land v1 `RX0`, `bring` with `fills` approved; land v2 `RX1`; plan and load with no approvals. Observed: `fill_id key fills_v2 approved declared`; `fills__v2 fills_v2 1 admitted`; wide tables `fills` = [RX0] and `fills_v2` = [RX1]. `days_supply` stays `proposed`.

3. **A real table named `<table>__v2` is merged with the split file of `<table>`.**
   Why it matters: `__` is dlt's separator for nested tables (`fills` with a list field `v2` gives `fills__v2`), and a user resource can have that name too. If the schemas match, rows of two different tables share one file and stream. If they differ, the real table is renamed to `fills__v2__v2` (from reading the code; not run).
   Reproduction (`a.py`, "child table"): land `fills` v1, then `fills` v2 (`RX1`), then a table named `fills__v2` with the v2 columns (`OTHER`). Observed: stream `fills__v2` holds `['RX1', 'OTHER']`.

4. **Version files are read in text order: `__v10` and `__v11` come before `__v2`.**
   Why it matters: it makes finding 1 worse. Even schema changes that only ever move forward are applied out of order after nine versions, so old values can win. It also changes which stream's terms are prepared first.
   Reproduction (`a.py`, "v10 order"): 11 loads, each adding a column. `readers.open_source(dir)` returns `fills, fills__v10, fills__v11, fills__v2, ... fills__v9`. A wrong stored value from this ordering alone: not reproduced.

5. **A half-written line is still left in place, and the whole directory stays unreadable** (robustness; the appending itself probably predates this change).
   Why it matters: the change treats the damaged file as occupied and writes to `__v2`, so later loads appear to succeed while `plan` on the directory refuses everything.
   Reproduction (`a.py`, "truncated tail"): land v1, append `{"type": "RECORD", "str` to `fills.singer.jsonl`, land v1 again with a new `landing()`. Observed: `fills__v2.singer.jsonl` is created with an unchanged schema, and `open_source` raises `IORefused ... line 3 isn't a JSON message`.

Minor: `_last_schema` in `dlt_bridge.py` is now unused (from reading the code).

## Verdict: changes requested

Findings 1 and 2 produce wrong or forked data without any error. The split needs to keep one logical table identity (same entity kind and carried-over decisions for `__vN`) and keep load order across versions. The version suffix also needs to be one that cannot collide with a real table name.
