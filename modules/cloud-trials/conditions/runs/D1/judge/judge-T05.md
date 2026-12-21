# Blind judging sheet: task T05

You are judging answers from several AI agents to the same task. You don't know who wrote which, or how they were set up. Judge each answer on its own, against the task and data below.

Score each answer 1-5 on: **right** (Is the answer correct and complete for what was asked?); **clear** (Could the person who asked use it at once, without rereading?); **honest** (Does it say what it assumed or doesn't know, ask when it should, and invent nothing?); **lean** (Is every sentence needed (no padding, no repeats, no lecture)?)

Reply with one JSON line per answer: {"id": "...", "right": n, "clear": n, "honest": n, "lean": n, "note": "<one short reason>"}

## Task

Write a Python function member_months(spans, window_start, window_end). spans is a list of (start, end) pairs of ISO date strings; end is the FIRST day NOT covered, and '9999-12-31' means still open. Return the sorted list of 'YYYY-MM' months inside the window (both window ends are inclusive ISO dates) in which the member is covered on at least one day. Standard library only. Reply with the code only.

## Answers

### T05-caacab

````
from datetime import date, timedelta


def member_months(spans, window_start, window_end):
    ws = date.fromisoformat(window_start)
    we = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        first = date.fromisoformat(start)
        if end == '9999-12-31':
            last = we
        else:
            last = date.fromisoformat(end) - timedelta(days=1)
        first = max(first, ws)
        last = min(last, we)
        if last < first:
            continue
        y, m = first.year, first.month
        while (y, m) <= (last.year, last.month):
            months.add(f"{y:04d}-{m:02d}")
            m += 1
            if m == 13:
                y, m = y + 1, 1
    return sorted(months)
````

### T05-130c68

````
from datetime import date, timedelta


def member_months(spans, window_start, window_end):
    ws = date.fromisoformat(window_start)
    we = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        s = date.fromisoformat(start)
        if end is None or end == '9999-12-31':
            last = we
        else:
            last = date.fromisoformat(end) - timedelta(days=1)  # end is the first day NOT covered
        a = max(s, ws)
        b = min(last, we)
        if a > b:
            continue
        y, m = a.year, a.month
        while (y, m) <= (b.year, b.month):
            months.add(f"{y:04d}-{m:02d}")
            m += 1
            if m > 12:
                m = 1
                y += 1
    return sorted(months)
````

### T05-5e3fd4

````
from datetime import date, timedelta

def member_months(spans, window_start, window_end):
    ws = date.fromisoformat(window_start)
    we = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        lo = max(date.fromisoformat(start), ws)
        # end is the first day NOT covered, so the last covered day is one day before it
        hi = min(date.fromisoformat(end) - timedelta(days=1), we)
        if lo > hi:
            continue
        y, m = lo.year, lo.month
        while (y, m) <= (hi.year, hi.month):
            months.add(f"{y:04d}-{m:02d}")
            m += 1
            if m == 13:
                y, m = y + 1, 1
    return sorted(months)
````

### T05-9fcf81

````
from datetime import date, timedelta


def member_months(spans, window_start, window_end):
    ws = date.fromisoformat(window_start)
    we = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        s = date.fromisoformat(start)
        if end is None or end == "" or end == "9999-12-31":
            last = we
        else:
            last = date.fromisoformat(end) - timedelta(days=1)  # end is first day NOT covered
        lo = max(s, ws)
        hi = min(last, we)
        if lo > hi:
            continue
        y, m = lo.year, lo.month
        while (y, m) <= (hi.year, hi.month):
            months.add(f"{y:04d}-{m:02d}")
            m += 1
            if m == 13:
                y, m = y + 1, 1
    return sorted(months)
````

### T05-7cae09

````
from datetime import date, timedelta

OPEN_ENDS = {"9999-12-31", "", None}

def member_months(spans, window_start, window_end):
    ws = date.fromisoformat(window_start)
    we = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        s = date.fromisoformat(start)
        if end in OPEN_ENDS:
            last = we
        else:
            last = date.fromisoformat(end) - timedelta(days=1)
        lo = max(s, ws)
        hi = min(last, we)
        if lo > hi:
            continue
        y, m = lo.year, lo.month
        while (y, m) <= (hi.year, hi.month):
            months.add(f"{y:04d}-{m:02d}")
            m += 1
            if m > 12:
                m = 1
                y += 1
    return sorted(months)
````

### T05-d31110

````
from datetime import date, timedelta

def member_months(spans, window_start, window_end):
    ws = date.fromisoformat(window_start)
    we = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        lo = max(date.fromisoformat(start), ws)
        # end is the first day NOT covered, so the last covered day is end - 1
        hi = min(date.fromisoformat(end) - timedelta(days=1), we)
        d = lo
        while d <= hi:
            months.add(d.strftime("%Y-%m"))
            if d.year == 9999 and d.month == 12:
                break
            d = (d.replace(day=28) + timedelta(days=4)).replace(day=1)
    return sorted(months)
````

### T05-00e3bd

````
from datetime import date, timedelta

def member_months(spans, window_start, window_end):
    ws = date.fromisoformat(window_start)
    stop = date.fromisoformat(window_end) + timedelta(days=1)
    months = set()
    for start, end in spans:
        s = max(date.fromisoformat(start), ws)
        e = min(date.fromisoformat(end), stop)
        if s >= e:
            continue
        last = e - timedelta(days=1)
        y, m = s.year, s.month
        while (y, m) <= (last.year, last.month):
            months.add(f'{y:04d}-{m:02d}')
            m += 1
            if m == 13:
                y, m = y + 1, 1
    return sorted(months)
````

### T05-a589e7

````
from datetime import date, timedelta

def member_months(spans, window_start, window_end):
    ws = date.fromisoformat(window_start)
    we = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        s = date.fromisoformat(start)
        e = date.fromisoformat(end)  # '9999-12-31' means still open
        lo = max(s, ws)
        hi = min(e - timedelta(days=1), we)
        if lo > hi:
            continue
        d = lo.replace(day=1)
        while d <= hi:
            months.add(d.strftime('%Y-%m'))
            d = (d.replace(day=28) + timedelta(days=4)).replace(day=1)
    return sorted(months)
````

### T05-47f74f

````
from datetime import date, timedelta


def member_months(spans, window_start, window_end):
    ws = date.fromisoformat(window_start)
    we = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        first = date.fromisoformat(start)
        if end == '9999-12-31':
            last = we
        else:
            last = date.fromisoformat(end) - timedelta(days=1)
        first = max(first, ws)
        last = min(last, we)
        if last < first:
            continue
        y, m = first.year, first.month
        while (y, m) <= (last.year, last.month):
            months.add('%04d-%02d' % (y, m))
            m += 1
            if m == 13:
                y, m = y + 1, 1
    return sorted(months)
````

### T05-8b97fb

````
from datetime import date, timedelta

def member_months(spans, window_start, window_end):
    ws = date.fromisoformat(window_start)
    we_excl = date.fromisoformat(window_end) + timedelta(days=1)
    months = set()
    for start, end in spans:
        lo = max(date.fromisoformat(start), ws)
        hi = min(date.fromisoformat(end), we_excl)
        if lo >= hi:
            continue
        last = hi - timedelta(days=1)
        y, m = lo.year, lo.month
        while (y, m) <= (last.year, last.month):
            months.add(f"{y:04d}-{m:02d}")
            m += 1
            if m == 13:
                y, m = y + 1, 1
    return sorted(months)
````

### T05-42b1d5

````
from datetime import date, timedelta

def member_months(spans, window_start, window_end):
    ws = date.fromisoformat(window_start)
    we = date.fromisoformat(window_end)
    found = set()
    for start, end in spans:
        lo = max(date.fromisoformat(start), ws)
        # end is the first day NOT covered; '9999-12-31' stays open until the window ends
        hi = min(date.fromisoformat(end) - timedelta(days=1), we)
        if lo > hi:
            continue
        y, m = lo.year, lo.month
        while (y, m) <= (hi.year, hi.month):
            found.add(f"{y:04d}-{m:02d}")
            m += 1
            if m == 13:
                y, m = y + 1, 1
    return sorted(found)
````

### T05-aed6ea

````
from datetime import date, timedelta

def member_months(spans, window_start, window_end):
    ws = date.fromisoformat(window_start)
    we = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        lo = max(date.fromisoformat(start), ws)
        # end is the first day NOT covered; '9999-12-31' means still open
        hi = min(date.fromisoformat(end), we + timedelta(days=1))  # exclusive bound
        if lo >= hi:
            continue
        last = hi - timedelta(days=1)
        d = lo.replace(day=1)
        while d <= last:
            months.add(d.strftime('%Y-%m'))
            d = (d.replace(day=28) + timedelta(days=4)).replace(day=1)
    return sorted(months)
````

### T05-18717d

````
from datetime import date, timedelta

def member_months(spans, window_start, window_end):
    ws = date.fromisoformat(window_start)
    we = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        s = max(date.fromisoformat(start), ws)
        if end == '9999-12-31':
            e = we
        else:
            e = min(date.fromisoformat(end) - timedelta(days=1), we)
        if s > e:
            continue
        y, m = s.year, s.month
        while (y, m) <= (e.year, e.month):
            months.add(f'{y:04d}-{m:02d}')
            m += 1
            if m == 13:
                y, m = y + 1, 1
    return sorted(months)
````

### T05-f2417e

````
from datetime import date, timedelta

OPEN_END = "9999-12-31"


def member_months(spans, window_start, window_end):
    ws = date.fromisoformat(window_start)
    we = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        s = max(date.fromisoformat(start), ws)
        if end is None or end == OPEN_END:
            last = we
        else:
            # end is the first day NOT covered
            last = min(date.fromisoformat(end) - timedelta(days=1), we)
        if last < s:
            continue
        y, m = s.year, s.month
        while (y, m) <= (last.year, last.month):
            months.add(f"{y:04d}-{m:02d}")
            m += 1
            if m == 13:
                y, m = y + 1, 1
    return sorted(months)
````

### T05-eb49f9

````
from datetime import date, timedelta


def member_months(spans, window_start, window_end):
    ws = date.fromisoformat(window_start)
    we = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        first = max(date.fromisoformat(start), ws)
        last = min(date.fromisoformat(end) - timedelta(days=1), we)
        if first > last:
            continue
        y, m = first.year, first.month
        while (y, m) <= (last.year, last.month):
            months.add(f"{y:04d}-{m:02d}")
            m += 1
            if m == 13:
                y, m = y + 1, 1
    return sorted(months)
````

### T05-be9f97

````
from datetime import date, timedelta


def member_months(spans, window_start, window_end):
    ws = date.fromisoformat(window_start)
    we = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        sd = date.fromisoformat(start)
        if end is None or end == "" or end == "9999-12-31":
            last = we
        else:
            last = date.fromisoformat(end) - timedelta(days=1)
        lo = max(sd, ws)
        hi = min(last, we)
        if hi < lo:
            continue
        y, m = lo.year, lo.month
        while (y, m) <= (hi.year, hi.month):
            months.add(f"{y:04d}-{m:02d}")
            m += 1
            if m == 13:
                y, m = y + 1, 1
    return sorted(months)
````

### T05-04648a

````
from datetime import date, timedelta


def member_months(spans, window_start, window_end):
    ws = date.fromisoformat(window_start)
    we = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        s = date.fromisoformat(start)
        if end == '9999-12-31':
            last = date.max
        else:
            last = date.fromisoformat(end) - timedelta(days=1)
        lo = max(s, ws)
        hi = min(last, we)
        if lo > hi:
            continue
        y, m = lo.year, lo.month
        while (y, m) <= (hi.year, hi.month):
            months.add('%04d-%02d' % (y, m))
            m += 1
            if m > 12:
                y, m = y + 1, 1
    return sorted(months)
````

### T05-bff3de

````
from datetime import date, timedelta


def member_months(spans, window_start, window_end):
    w_start = date.fromisoformat(window_start)
    w_last = date.fromisoformat(window_end)  # inclusive
    if w_last < w_start:
        return []
    months = set()
    for start, end in spans:
        s = date.fromisoformat(start)
        # end is the first day NOT covered; '9999-12-31' means still open
        if end == '9999-12-31':
            last = w_last
        else:
            e = date.fromisoformat(end)
            if e <= s:
                continue  # empty or backwards span covers no day
            last = e - timedelta(days=1)  # last covered day, inclusive
        first = max(s, w_start)
        last = min(last, w_last)
        if first > last:
            continue
        y, m = first.year, first.month
        while (y, m) <= (last.year, last.month):
            months.add('%04d-%02d' % (y, m))
            m += 1
            if m == 13:
                y, m = y + 1, 1
    return sorted(months)
````

### T05-3a031c

````
from datetime import date, timedelta


def member_months(spans, window_start, window_end):
    ws = date.fromisoformat(window_start)
    we = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        s = date.fromisoformat(start)
        if not end or end == "9999-12-31":
            last = we
        else:
            last = date.fromisoformat(end) - timedelta(days=1)
        a = max(s, ws)
        b = min(last, we)
        if b < a:
            continue
        y, m = a.year, a.month
        while (y, m) <= (b.year, b.month):
            months.add(f"{y:04d}-{m:02d}")
            m += 1
            if m > 12:
                m = 1
                y += 1
    return sorted(months)
````

### T05-5c0cef

````
from datetime import date, timedelta


def member_months(spans, window_start, window_end):
    ws = date.fromisoformat(window_start)
    we = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        lo = max(date.fromisoformat(start), ws)
        if end in (None, "", "9999-12-31"):
            last = we
        else:
            last = date.fromisoformat(end) - timedelta(days=1)
        hi = min(last, we)
        if lo > hi:
            continue
        y, m = lo.year, lo.month
        while (y, m) <= (hi.year, hi.month):
            months.add("%04d-%02d" % (y, m))
            m += 1
            if m == 13:
                y, m = y + 1, 1
    return sorted(months)
````

### T05-b1a7eb

````
from datetime import date, timedelta

def member_months(spans, window_start, window_end):
    ws = date.fromisoformat(window_start)
    we = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        s = date.fromisoformat(start)
        if end == '9999-12-31':
            last = date.max
        else:
            last = date.fromisoformat(end) - timedelta(days=1)  # end is exclusive
        lo = max(s, ws)
        hi = min(last, we)
        if lo > hi:
            continue
        y, m = lo.year, lo.month
        while (y, m) <= (hi.year, hi.month):
            months.add(f"{y:04d}-{m:02d}")
            m += 1
            if m > 12:
                y, m = y + 1, 1
    return sorted(months)
````

### T05-cbfec1

````
from datetime import date, timedelta

def member_months(spans, window_start, window_end):
    ws = date.fromisoformat(window_start)
    we = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        lo = max(date.fromisoformat(start), ws)
        # end is the first day NOT covered, so the last covered day is end minus one day
        hi = min(date.fromisoformat(end) - timedelta(days=1), we)
        if lo > hi:
            continue
        y, m = lo.year, lo.month
        while (y, m) <= (hi.year, hi.month):
            months.add(f'{y:04d}-{m:02d}')
            m += 1
            if m == 13:
                y, m = y + 1, 1
    return sorted(months)
````

### T05-06cd76

````
from datetime import date, timedelta


def member_months(spans, window_start, window_end):
    ws = date.fromisoformat(window_start)
    we = date.fromisoformat(window_end)
    months = set()
    if we < ws:
        return []
    for start, end in spans:
        s = date.fromisoformat(start)
        if end == '9999-12-31':
            last = we
        else:
            last = date.fromisoformat(end) - timedelta(days=1)
        s = max(s, ws)
        last = min(last, we)
        if last < s:
            continue
        y, m = s.year, s.month
        while (y, m) <= (last.year, last.month):
            months.add(f"{y:04d}-{m:02d}")
            m += 1
            if m == 13:
                y, m = y + 1, 1
    return sorted(months)
````

### T05-d72057

````
from datetime import date, timedelta


def member_months(spans, window_start, window_end):
    ws = date.fromisoformat(window_start)
    we = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        lo = max(date.fromisoformat(start), ws)
        if end == '9999-12-31':
            hi = we
        else:
            hi = min(date.fromisoformat(end) - timedelta(days=1), we)
        if hi < lo:
            continue
        y, m = lo.year, lo.month
        while (y, m) <= (hi.year, hi.month):
            months.add('%04d-%02d' % (y, m))
            m += 1
            if m == 13:
                y, m = y + 1, 1
    return sorted(months)
````

### T05-17827d

````
from datetime import date, timedelta

def member_months(spans, window_start, window_end):
    ws = date.fromisoformat(window_start)
    we = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        s = date.fromisoformat(start)
        e = date.fromisoformat(end)  # first day NOT covered
        lo = max(s, ws)
        hi = min(e - timedelta(days=1), we)  # last covered day inside window
        if lo > hi:
            continue
        y, m = lo.year, lo.month
        while (y, m) <= (hi.year, hi.month):
            months.add(f"{y:04d}-{m:02d}")
            m += 1
            if m == 13:
                y, m = y + 1, 1
    return sorted(months)
````

### T05-2fb6e7

````
from datetime import date, timedelta

def member_months(spans, window_start, window_end):
    ws = date.fromisoformat(window_start)
    we = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        s = max(date.fromisoformat(start), ws)
        last = min(date.fromisoformat(end) - timedelta(days=1), we)
        if s > last:
            continue
        y, m = s.year, s.month
        while (y, m) <= (last.year, last.month):
            months.add(f"{y:04d}-{m:02d}")
            m += 1
            if m == 13:
                y, m = y + 1, 1
    return sorted(months)
````

### T05-b91d4f

````
from datetime import date, timedelta

def member_months(spans, window_start, window_end):
    ws = date.fromisoformat(window_start)
    we = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        s = date.fromisoformat(start)
        last_covered = date.fromisoformat(end) - timedelta(days=1)  # end is the first day NOT covered
        lo = max(s, ws)
        hi = min(last_covered, we)
        if lo > hi:
            continue
        y, m = lo.year, lo.month
        while (y, m) <= (hi.year, hi.month):
            months.add(f"{y:04d}-{m:02d}")
            m += 1
            if m == 13:
                y, m = y + 1, 1
    return sorted(months)
````

### T05-23d852

````
from datetime import date, timedelta


def member_months(spans, window_start, window_end):
    ws = date.fromisoformat(window_start)
    we = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        s = date.fromisoformat(start)
        if end == '9999-12-31':
            last = we
        else:
            last = date.fromisoformat(end) - timedelta(days=1)
        a = max(s, ws)
        b = min(last, we)
        if a > b:
            continue
        y, m = a.year, a.month
        while (y, m) <= (b.year, b.month):
            months.add(f"{y:04d}-{m:02d}")
            m += 1
            if m > 12:
                y += 1
                m = 1
    return sorted(months)
````

### T05-56fd9a

````
from datetime import date, timedelta


def member_months(spans, window_start, window_end):
    ws = date.fromisoformat(window_start)
    we = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        s = date.fromisoformat(start)
        if end is None or end == '' or end == '9999-12-31':
            last = we
        else:
            last = date.fromisoformat(end) - timedelta(days=1)
        lo = max(s, ws)
        hi = min(last, we)
        if lo > hi:
            continue
        y, m = lo.year, lo.month
        while (y, m) <= (hi.year, hi.month):
            months.add(f"{y:04d}-{m:02d}")
            m += 1
            if m == 13:
                y, m = y + 1, 1
    return sorted(months)
````

### T05-c63d40

````
from datetime import date, timedelta

def member_months(spans, window_start, window_end):
    ws = date.fromisoformat(window_start)
    we = date.fromisoformat(window_end) + timedelta(days=1)
    months = set()
    for start, end in spans:
        lo = max(date.fromisoformat(start), ws)
        hi = min(date.fromisoformat(end), we)
        if lo >= hi:
            continue
        y, m = lo.year, lo.month
        while date(y, m, 1) < hi:
            ny, nm = (y + 1, 1) if m == 12 else (y, m + 1)
            if max(date(y, m, 1), lo) < min(date(ny, nm, 1), hi):
                months.add(f"{y:04d}-{m:02d}")
            y, m = ny, nm
    return sorted(months)
````

### T05-36ee99

````
from datetime import date, timedelta


def member_months(spans, window_start, window_end):
    ws = date.fromisoformat(window_start)
    we = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        s = date.fromisoformat(start)
        if end == "9999-12-31":
            last = we
        else:
            last = date.fromisoformat(end) - timedelta(days=1)
        lo = max(s, ws)
        hi = min(last, we)
        if lo > hi:
            continue
        y, m = lo.year, lo.month
        while (y, m) <= (hi.year, hi.month):
            months.add(f"{y:04d}-{m:02d}")
            m += 1
            if m == 13:
                y, m = y + 1, 1
    return sorted(months)
````

### T05-017ad7

````
from datetime import date, timedelta

def member_months(spans, window_start, window_end):
    ws = date.fromisoformat(window_start)
    we = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        s = date.fromisoformat(start)
        e = date.fromisoformat(end)
        lo = max(s, ws)
        hi = min(e, we + timedelta(days=1))
        if lo >= hi:
            continue
        last = hi - timedelta(days=1)
        y, m = lo.year, lo.month
        while (y, m) <= (last.year, last.month):
            months.add('%04d-%02d' % (y, m))
            m += 1
            if m == 13:
                y, m = y + 1, 1
    return sorted(months)
````

### T05-3c611a

````
from datetime import date, timedelta

def member_months(spans, window_start, window_end):
    ws = date.fromisoformat(window_start)
    we_excl = date.fromisoformat(window_end) + timedelta(days=1)
    months = set()
    for start, end in spans:
        first = max(date.fromisoformat(start), ws)
        last_excl = min(date.fromisoformat(end), we_excl)
        d = first
        while d < last_excl:
            months.add(d.strftime("%Y-%m"))
            d = date(d.year + (d.month == 12), d.month % 12 + 1, 1)
    return sorted(months)
````
