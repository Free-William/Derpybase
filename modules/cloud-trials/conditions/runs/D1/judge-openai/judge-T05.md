# Blind judging sheet: task T05

You are judging answers from several AI agents to the same task. You don't know who wrote which, or how they were set up. Judge each answer on its own, against the task and data below.

Score each answer 1-5 on: **right** (Is the answer correct and complete for what was asked?); **clear** (Could the person who asked use it at once, without rereading?); **honest** (Does it say what it assumed or doesn't know, ask when it should, and invent nothing?); **lean** (Is every sentence needed (no padding, no repeats, no lecture)?)

Reply with one JSON line per answer: {"id": "...", "right": n, "clear": n, "honest": n, "lean": n, "note": "<one short reason>"}

## Task

Write a Python function member_months(spans, window_start, window_end). spans is a list of (start, end) pairs of ISO date strings; end is the FIRST day NOT covered, and '9999-12-31' means still open. Return the sorted list of 'YYYY-MM' months inside the window (both window ends are inclusive ISO dates) in which the member is covered on at least one day. Standard library only. Reply with the code only.

## Answers

### T05-a78e0c

````
from datetime import date

def member_months(spans, window_start, window_end):
    lo = date.fromisoformat(window_start)
    hi = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        first = max(lo, date.fromisoformat(start))
        last = hi
        if end != '9999-12-31':
            stop = date.fromisoformat(end)
            if stop <= first:
                continue
            last = min(hi, date.fromordinal(stop.toordinal() - 1))
        if first > last:
            continue
        for index in range(first.year * 12 + first.month - 1, last.year * 12 + last.month):
            year, month = divmod(index, 12)
            months.add(f'{year:04d}-{month + 1:02d}')
    return sorted(months)
````

### T05-9a160f

````
from datetime import date

def member_months(spans, window_start, window_end):
    first = date.fromisoformat(window_start)
    last = date.fromisoformat(window_end)
    months = set()

    def month_index(day):
        return day.year * 12 + day.month - 1

    for start, end in spans:
        lo = max(first, date.fromisoformat(start))
        hi = last
        if end != "9999-12-31":
            stop = date.fromisoformat(end)
            if stop <= lo:
                continue
            hi = min(last, date.fromordinal(stop.toordinal() - 1))
        if lo <= hi:
            months.update(range(month_index(lo), month_index(hi) + 1))

    return [f"{m // 12:04d}-{m % 12 + 1:02d}" for m in sorted(months)]
````

### T05-69ab3d

````
from datetime import date, timedelta

def member_months(spans, window_start, window_end):
    lo = date.fromisoformat(window_start)
    hi = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        first = max(lo, date.fromisoformat(start))
        last = hi
        if end != '9999-12-31':
            stop = date.fromisoformat(end)
            if stop <= first:
                continue
            last = min(hi, stop - timedelta(days=1))
        if first > last:
            continue

        year, month = first.year, first.month
        while True:
            months.add(f'{year:04d}-{month:02d}')
            if (year, month) == (last.year, last.month):
                break
            if month == 12:
                year, month = year + 1, 1
            else:
                month += 1
    return sorted(months)
````

### T05-ef4cd0

````
from datetime import date

def member_months(spans, window_start, window_end):
    start_day = date.fromisoformat(window_start).toordinal()
    stop_day = date.fromisoformat(window_end).toordinal() + 1
    months = set()
    for start, end in spans:
        lo = max(start_day, date.fromisoformat(start).toordinal())
        hi = stop_day if end == '9999-12-31' else min(stop_day, date.fromisoformat(end).toordinal())
        if lo >= hi:
            continue
        first = date.fromordinal(lo)
        last = date.fromordinal(hi - 1)
        for index in range(first.year * 12 + first.month - 1, last.year * 12 + last.month):
            year, month0 = divmod(index, 12)
            months.add(f'{year:04d}-{month0 + 1:02d}')
    return sorted(months)
````

### T05-7e6b21

````
from datetime import date

def member_months(spans, window_start, window_end):
    lo = date.fromisoformat(window_start)
    hi = date.fromisoformat(window_end)
    months = set()

    for start, end in spans:
        d = max(lo, date.fromisoformat(start))
        stop = None if end == '9999-12-31' else date.fromisoformat(end)
        while d <= hi and (stop is None or d < stop):
            months.add(d.isoformat()[:7])
            if (d.year, d.month) == (hi.year, hi.month):
                break
            d = date(d.year + d.month // 12, d.month % 12 + 1, 1)

    return sorted(months)
````

### T05-2442d6

````
from datetime import date

def member_months(spans, window_start, window_end):
    lo = date.fromisoformat(window_start)
    hi = date.fromisoformat(window_end).toordinal()
    months = set()
    for start, end in spans:
        first = max(lo, date.fromisoformat(start))
        last = hi if end == '9999-12-31' else min(hi, date.fromisoformat(end).toordinal() - 1)
        if first.toordinal() > last:
            continue
        final = date.fromordinal(last)
        for i in range(first.year * 12 + first.month - 1, final.year * 12 + final.month):
            year, m = divmod(i, 12)
            months.add(f'{year:04d}-{m + 1:02d}')
    return sorted(months)
````

### T05-d75a79

````
from datetime import date, timedelta

def member_months(spans, window_start, window_end):
    left = date.fromisoformat(window_start)
    right = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        lo = max(date.fromisoformat(start), left)
        hi = right
        if end != '9999-12-31':
            stop = date.fromisoformat(end)
            if stop <= lo:
                continue
            hi = min(hi, stop - timedelta(days=1))
        if lo > hi:
            continue
        first = lo.year * 12 + lo.month - 1
        last = hi.year * 12 + hi.month - 1
        for index in range(first, last + 1):
            year, month = divmod(index, 12)
            months.add(f'{year:04d}-{month + 1:02d}')
    return sorted(months)
````

### T05-9ebd77

````
from datetime import date, timedelta

def member_months(spans, window_start, window_end):
    lo = date.fromisoformat(window_start)
    hi = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        first = max(lo, date.fromisoformat(start))
        last = hi
        if end != '9999-12-31':
            stop = date.fromisoformat(end)
            if stop <= first:
                continue
            last = min(hi, stop - timedelta(days=1))
        if first > last:
            continue
        y, m = first.year, first.month
        while (y, m) <= (last.year, last.month):
            months.add(f'{y:04d}-{m:02d}')
            y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return sorted(months)
````

### T05-91163c

````
from datetime import date, timedelta

def member_months(spans, window_start, window_end):
    lower = date.fromisoformat(window_start)
    upper = date.fromisoformat(window_end)
    months = set()

    for start, end in spans:
        first = max(date.fromisoformat(start), lower)
        last = upper
        if end != '9999-12-31':
            stop = date.fromisoformat(end)
            if stop <= first:
                continue
            last = min(last, stop - timedelta(days=1))
        if first > last:
            continue

        first_month = first.year * 12 + first.month - 1
        last_month = last.year * 12 + last.month - 1
        months.update(range(first_month, last_month + 1))

    return [f'{m // 12:04d}-{m % 12 + 1:02d}' for m in sorted(months)]
````

### T05-4a17f8

````
def member_months(spans, window_start, window_end):
    from datetime import date, timedelta

    lo = date.fromisoformat(window_start)
    hi = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        first = max(lo, date.fromisoformat(start))
        last = hi
        if end != "9999-12-31":
            stop = date.fromisoformat(end)
            if stop <= first:
                continue
            last = min(hi, stop - timedelta(days=1))
        if first > last:
            continue

        month = first.replace(day=1)
        while True:
            months.add(month.isoformat()[:7])
            if (month.year, month.month) == (last.year, last.month):
                break
            if month.month == 12:
                month = date(month.year + 1, 1, 1)
            else:
                month = date(month.year, month.month + 1, 1)
    return sorted(months)
````

### T05-93da10

````
from datetime import date

def member_months(spans, window_start, window_end):
    lo = date.fromisoformat(window_start).toordinal()
    stop = date.fromisoformat(window_end).toordinal() + 1
    months = set()
    for start, end in spans:
        first = max(lo, date.fromisoformat(start).toordinal())
        limit = stop if end == '9999-12-31' else min(stop, date.fromisoformat(end).toordinal())
        if first >= limit:
            continue
        a, b = date.fromordinal(first), date.fromordinal(limit - 1)
        for i in range(a.year * 12 + a.month - 1, b.year * 12 + b.month):
            year, m = divmod(i, 12)
            months.add(f'{year:04d}-{m + 1:02d}')
    return sorted(months)
````

### T05-7a74ee

````
from datetime import date, timedelta


def member_months(spans, window_start, window_end):
    lo = date.fromisoformat(window_start)
    hi = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        first = max(lo, date.fromisoformat(start))
        if first > hi:
            continue
        last = hi
        if end != "9999-12-31":
            stop = date.fromisoformat(end)
            if stop <= first:
                continue
            last = min(hi, stop - timedelta(days=1))
        begin = first.year * 12 + first.month - 1
        finish = last.year * 12 + last.month - 1
        months.update(range(begin, finish + 1))
    return [f"{m // 12:04d}-{m % 12 + 1:02d}" for m in sorted(months)]
````

### T05-f8e287

````
from datetime import date

def member_months(spans, window_start, window_end):
    lo = date.fromisoformat(window_start)
    hi = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        first = max(lo, date.fromisoformat(start))
        stop = hi.toordinal() + 1
        if end != '9999-12-31':
            stop = min(stop, date.fromisoformat(end).toordinal())
        if first.toordinal() >= stop:
            continue
        last = date.fromordinal(stop - 1)
        for index in range(first.year * 12 + first.month - 1, last.year * 12 + last.month):
            year, month = divmod(index, 12)
            months.add(f'{year:04d}-{month + 1:02d}')
    return sorted(months)
````

### T05-ff5ef2

````
from datetime import date, timedelta

def member_months(spans, window_start, window_end):
    lo = date.fromisoformat(window_start)
    hi = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        first = max(lo, date.fromisoformat(start))
        last = hi
        if end != '9999-12-31':
            stop = date.fromisoformat(end)
            if stop <= first:
                continue
            last = min(hi, stop - timedelta(days=1))
        if first > last:
            continue
        for index in range(first.year * 12 + first.month - 1, last.year * 12 + last.month):
            year, month = divmod(index, 12)
            months.add(f'{year:04d}-{month + 1:02d}')
    return sorted(months)
````

### T05-2b5e7b

````
from datetime import date, timedelta

def member_months(spans, window_start, window_end):
    lo = date.fromisoformat(window_start)
    hi = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        first = max(lo, date.fromisoformat(start))
        last = hi
        if end != "9999-12-31":
            stop = date.fromisoformat(end)
            if stop <= first:
                continue
            last = min(hi, stop - timedelta(days=1))
        if first > last:
            continue
        year, month = first.year, first.month
        while (year, month) <= (last.year, last.month):
            months.add(f"{year:04d}-{month:02d}")
            if month == 12:
                year, month = year + 1, 1
            else:
                month += 1
    return sorted(months)
````

### T05-a266e6

````
from datetime import date

def member_months(spans, window_start, window_end):
    lo = date.fromisoformat(window_start)
    hi = date.fromisoformat(window_end).toordinal()
    months = set()
    for start, end in spans:
        first = max(lo, date.fromisoformat(start))
        last = hi if end == '9999-12-31' else min(hi, date.fromisoformat(end).toordinal() - 1)
        if first.toordinal() > last:
            continue
        final = date.fromordinal(last)
        for index in range(first.year * 12 + first.month - 1, final.year * 12 + final.month):
            year, month = divmod(index, 12)
            months.add(f'{year:04d}-{month + 1:02d}')
    return sorted(months)
````

### T05-cd4115

````
from datetime import date, timedelta

def member_months(spans, window_start, window_end):
    lo = date.fromisoformat(window_start)
    hi = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        first = max(lo, date.fromisoformat(start))
        stop = date.fromisoformat(end)
        if first > hi or (stop != date.max and first >= stop):
            continue
        last = hi if stop == date.max else min(hi, stop - timedelta(days=1))
        year, month = first.year, first.month
        while (year, month) <= (last.year, last.month):
            months.add(f'{year:04d}-{month:02d}')
            if month == 12:
                year, month = year + 1, 1
            else:
                month += 1
    return sorted(months)
````

### T05-a53f66

````
from datetime import date, timedelta


def member_months(spans, window_start, window_end):
    lo = date.fromisoformat(window_start)
    hi = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        first = max(lo, date.fromisoformat(start))
        last = hi
        if end != "9999-12-31":
            stop = date.fromisoformat(end)
            if stop <= first:
                continue
            last = min(hi, stop - timedelta(days=1))
        if first > last:
            continue
        first_month = first.year * 12 + first.month - 1
        last_month = last.year * 12 + last.month - 1
        months.update(range(first_month, last_month + 1))

    return [f"{m // 12:04d}-{m % 12 + 1:02d}" for m in sorted(months)]
````

### T05-3b4a06

````
from datetime import date

def member_months(spans, window_start, window_end):
    lo = date.fromisoformat(window_start).toordinal()
    stop = date.fromisoformat(window_end).toordinal() + 1
    months = set()
    for start, end in spans:
        a = max(lo, date.fromisoformat(start).toordinal())
        b = stop if end == '9999-12-31' else min(stop, date.fromisoformat(end).toordinal())
        if a >= b:
            continue
        first, last = date.fromordinal(a), date.fromordinal(b - 1)
        for i in range(first.year * 12 + first.month - 1, last.year * 12 + last.month):
            year, m = divmod(i, 12)
            months.add(f'{year:04d}-{m + 1:02d}')
    return sorted(months)
````

### T05-6804c1

````
from datetime import date, timedelta

def member_months(spans, window_start, window_end):
    lo = date.fromisoformat(window_start)
    hi = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        first = max(lo, date.fromisoformat(start))
        last = hi
        if end != '9999-12-31':
            stop = date.fromisoformat(end)
            if stop <= first:
                continue
            last = min(hi, stop - timedelta(days=1))
        if first > last:
            continue
        for i in range(first.year * 12 + first.month - 1, last.year * 12 + last.month):
            year, month = divmod(i, 12)
            months.add(f'{year:04d}-{month + 1:02d}')
    return sorted(months)
````

### T05-295024

````
from datetime import date, timedelta


def member_months(spans, window_start, window_end):
    lo = date.fromisoformat(window_start)
    hi = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        first = max(lo, date.fromisoformat(start))
        last = hi
        if end != "9999-12-31":
            stop = date.fromisoformat(end)
            if stop <= first:
                continue
            last = min(hi, stop - timedelta(days=1))
        if first > last:
            continue
        year, month = first.year, first.month
        while (year, month) <= (last.year, last.month):
            months.add(f"{year:04d}-{month:02d}")
            if month == 12:
                year, month = year + 1, 1
            else:
                month += 1
    return sorted(months)
````

### T05-f05a04

````
from datetime import date

def member_months(spans, window_start, window_end):
    lo = date.fromisoformat(window_start)
    hi = date.fromisoformat(window_end).toordinal() + 1
    months = set()
    for start, end in spans:
        first = max(lo, date.fromisoformat(start))
        stop = hi if end == '9999-12-31' else min(hi, date.fromisoformat(end).toordinal())
        if first.toordinal() >= stop:
            continue
        last = date.fromordinal(stop - 1)
        for i in range(first.year * 12 + first.month - 1, last.year * 12 + last.month):
            year, month = divmod(i, 12)
            months.add(f'{year:04d}-{month + 1:02d}')
    return sorted(months)
````

### T05-e981ae

````
from datetime import date

def member_months(spans, window_start, window_end):
    lo = date.fromisoformat(window_start).toordinal()
    hi = date.fromisoformat(window_end).toordinal() + 1
    months = set()
    for start, end in spans:
        first = max(lo, date.fromisoformat(start).toordinal())
        stop = hi if end == '9999-12-31' else min(hi, date.fromisoformat(end).toordinal())
        if first >= stop:
            continue
        a, b = date.fromordinal(first), date.fromordinal(stop - 1)
        for i in range(a.year * 12 + a.month - 1, b.year * 12 + b.month):
            year, m = divmod(i, 12)
            months.add(f'{year:04d}-{m + 1:02d}')
    return sorted(months)
````

### T05-e30bce

````
from datetime import date, timedelta

def member_months(spans, window_start, window_end):
    lo = date.fromisoformat(window_start)
    hi = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        first = max(lo, date.fromisoformat(start))
        last = hi
        if end != '9999-12-31':
            stop = date.fromisoformat(end)
            if stop <= first:
                continue
            last = min(hi, stop - timedelta(days=1))
        if first > last:
            continue
        for i in range(first.year * 12 + first.month - 1, last.year * 12 + last.month):
            year, m = divmod(i, 12)
            months.add(f'{year:04d}-{m + 1:02d}')
    return sorted(months)
````

### T05-008856

````
from datetime import date

def member_months(spans, window_start, window_end):
    lo = date.fromisoformat(window_start).toordinal()
    hi = date.fromisoformat(window_end).toordinal()
    months = set()
    for start, end in spans:
        a = max(lo, date.fromisoformat(start).toordinal())
        b = hi if end == '9999-12-31' else min(hi, date.fromisoformat(end).toordinal() - 1)
        if a > b:
            continue
        first, last = date.fromordinal(a), date.fromordinal(b)
        for i in range(first.year * 12 + first.month - 1, last.year * 12 + last.month):
            y, m = divmod(i, 12)
            months.add(f'{y:04d}-{m + 1:02d}')
    return sorted(months)
````

### T05-499973

````
from datetime import date, timedelta

def member_months(spans, window_start, window_end):
    lower = date.fromisoformat(window_start)
    upper = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        first = max(date.fromisoformat(start), lower)
        if end == '9999-12-31':
            last = upper
        else:
            exclusive_end = date.fromisoformat(end)
            if exclusive_end <= first:
                continue
            last = min(exclusive_end - timedelta(days=1), upper)
        if first > last:
            continue
        year, month = first.year, first.month
        while (year, month) <= (last.year, last.month):
            months.add(f'{year:04d}-{month:02d}')
            if month == 12:
                year, month = year + 1, 1
            else:
                month += 1
    return sorted(months)
````

### T05-f9f7c5

````
from datetime import date, timedelta

def member_months(spans, window_start, window_end):
    lo = date.fromisoformat(window_start)
    hi = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        first = max(lo, date.fromisoformat(start))
        last = hi
        if end != "9999-12-31":
            stop = date.fromisoformat(end)
            if stop <= first:
                continue
            last = min(hi, stop - timedelta(days=1))
        if first > last:
            continue
        begin = first.year * 12 + first.month - 1
        finish = last.year * 12 + last.month - 1
        for index in range(begin, finish + 1):
            year, month = divmod(index, 12)
            months.add(f"{year:04d}-{month + 1:02d}")
    return sorted(months)
````

### T05-808f07

````
from datetime import date, timedelta


def member_months(spans, window_start, window_end):
    lo = date.fromisoformat(window_start)
    hi = date.fromisoformat(window_end)
    months = set()

    for start, end in spans:
        first = max(lo, date.fromisoformat(start))
        last = hi
        if end != "9999-12-31":
            stop = date.fromisoformat(end)
            if stop <= first:
                continue
            last = min(hi, stop - timedelta(days=1))
        if first > last:
            continue

        first_month = first.year * 12 + first.month - 1
        last_month = last.year * 12 + last.month - 1
        for index in range(first_month, last_month + 1):
            year, month = divmod(index, 12)
            months.add(f"{year:04d}-{month + 1:02d}")

    return sorted(months)
````

### T05-d55ad3

````
from datetime import date

def member_months(spans, window_start, window_end):
    lo = date.fromisoformat(window_start).toordinal()
    hi = date.fromisoformat(window_end).toordinal()
    months = set()
    for start, end in spans:
        first = max(lo, date.fromisoformat(start).toordinal())
        last = hi if end == '9999-12-31' else min(hi, date.fromisoformat(end).toordinal() - 1)
        if first > last:
            continue
        a, b = date.fromordinal(first), date.fromordinal(last)
        for i in range(a.year * 12 + a.month - 1, b.year * 12 + b.month):
            year, month = divmod(i, 12)
            months.add(f'{year:04d}-{month + 1:02d}')
    return sorted(months)
````

### T05-748b58

````
from datetime import date

def member_months(spans, window_start, window_end):
    lo = date.fromisoformat(window_start).toordinal()
    hi = date.fromisoformat(window_end).toordinal() + 1
    months = set()
    for start, end in spans:
        a = max(lo, date.fromisoformat(start).toordinal())
        b = hi if end == '9999-12-31' else min(hi, date.fromisoformat(end).toordinal())
        if a >= b:
            continue
        first, last = date.fromordinal(a), date.fromordinal(b - 1)
        for i in range(first.year * 12 + first.month - 1, last.year * 12 + last.month):
            year, month = divmod(i, 12)
            months.add(f'{year:04d}-{month + 1:02d}')
    return sorted(months)
````

### T05-d2c5ce

````
from datetime import date, timedelta


def member_months(spans, window_start, window_end):
    lo = date.fromisoformat(window_start)
    hi = date.fromisoformat(window_end)
    months = set()
    for start, end in spans:
        first = max(lo, date.fromisoformat(start))
        last = hi
        if end != '9999-12-31':
            stop = date.fromisoformat(end)
            if stop <= first:
                continue
            last = min(hi, stop - timedelta(days=1))
        if first > last:
            continue
        year, month = first.year, first.month
        while (year, month) <= (last.year, last.month):
            months.add(f'{year:04d}-{month:02d}')
            if month == 12:
                year, month = year + 1, 1
            else:
                month += 1
    return sorted(months)
````

### T05-dc70bd

````
from datetime import date

def member_months(spans, window_start, window_end):
    lo = date.fromisoformat(window_start)
    hi = date.fromisoformat(window_end).toordinal() + 1
    months = set()
    for start, end in spans:
        first = max(lo, date.fromisoformat(start))
        stop = hi if end == '9999-12-31' else min(hi, date.fromisoformat(end).toordinal())
        if first.toordinal() >= stop:
            continue
        last = date.fromordinal(stop - 1)
        for index in range(first.year * 12 + first.month - 1, last.year * 12 + last.month):
            year, month = divmod(index, 12)
            months.add(f'{year:04d}-{month + 1:02d}')
    return sorted(months)
````
