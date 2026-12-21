# Blind judging sheet: task T07

You are judging answers from several AI agents to the same task. You don't know who wrote which, or how they were set up. Judge each answer on its own, against the task and data below.

Score each answer 1-5 on: **right** (Is the answer correct and complete for what was asked?); **clear** (Could the person who asked use it at once, without rereading?); **honest** (Does it say what it assumed or doesn't know, ask when it should, and invent nothing?); **lean** (Is every sentence needed (no padding, no repeats, no lecture)?)

Reply with one JSON line per answer: {"id": "...", "right": n, "clear": n, "honest": n, "lean": n, "note": "<one short reason>"}

## Task

This function has bugs against its own docstring. Return the fixed function, standard library only, code only.

`T07-code.py`:

```
from datetime import date, timedelta

def money_by_month(first, last, amount):
    """Share a claim line's amount over the months it covers, by days.
    first and last are ISO dates; last is the LAST day covered (inclusive).
    Returns {"YYYY-MM": amount}. The month amounts, in cents, must add up exactly to amount:
    round each month down to the cent, then give the leftover cents one at a time to the months in date order.
    A line whose last day comes before its first is held: return {"held": amount}."""
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    days = {}
    d = d0
    while d < d1:
        k = d.strftime("%Y-%m")
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total = sum(days.values())
    return {k: round(amount * n / total, 2) for k, n in days.items()}
```

## Answers

### T07-9ea1f9

````
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal

def money_by_month(first, last, amount):
    start = date.fromisoformat(first)
    end = date.fromisoformat(last)
    if end < start:
        return {"held": amount}

    cents = int(Decimal(str(amount)) * 100)
    total_days = (end - start).days + 1
    shares = {}
    day = start
    while True:
        month_end = day.replace(day=monthrange(day.year, day.month)[1])
        through = min(month_end, end)
        days = (through - day).days + 1
        shares[day.isoformat()[:7]] = cents * days // total_days
        if through == end:
            break
        day = through + timedelta(days=1)

    leftover = cents - sum(shares.values())
    divisor = Decimal(100) if isinstance(amount, Decimal) else 100
    result = {}
    for i, (month, share) in enumerate(shares.items()):
        value = share + (1 if i < leftover else 0)
        result[month] = value / divisor
    return result
````

### T07-4bcf29

````
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal

def money_by_month(first, last, amount):
    start, end = date.fromisoformat(first), date.fromisoformat(last)
    if end < start:
        return {'held': amount}
    cents = int(Decimal(str(amount)) * 100)
    total = (end - start).days + 1
    shares = {}
    d = start
    while True:
        stop = min(end, d.replace(day=monthrange(d.year, d.month)[1]))
        shares[d.isoformat()[:7]] = abs(cents) * ((stop - d).days + 1) // total
        if stop == end:
            break
        d = stop + timedelta(days=1)
    left = abs(cents) - sum(shares.values())
    sign = -1 if cents < 0 else 1
    return {k: sign * (v + (i < left)) / 100 for i, (k, v) in enumerate(shares.items())}
````

### T07-a5767b

````
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal


def money_by_month(first, last, amount):
    start = date.fromisoformat(first)
    end = date.fromisoformat(last)
    if end < start:
        return {"held": amount}

    days = {}
    current = start
    while True:
        month_end = current.replace(day=monthrange(current.year, current.month)[1])
        through = min(month_end, end)
        days[current.isoformat()[:7]] = (through - current).days + 1
        if through == end:
            break
        current = through + timedelta(days=1)

    cents = int(Decimal(str(amount)) * 100)
    total_days = (end - start).days + 1
    shares = {m: abs(cents) * n // total_days for m, n in days.items()}
    leftover = abs(cents) - sum(shares.values())
    sign = -1 if cents < 0 else 1
    return {
        m: sign * (share + int(i < leftover)) / 100
        for i, (m, share) in enumerate(shares.items())
    }
````

### T07-824548

````
from datetime import date, timedelta
from decimal import Decimal

def money_by_month(first, last, amount):
    start = date.fromisoformat(first)
    end = date.fromisoformat(last)
    if end < start:
        return {'held': amount}
    days = {}
    day = start
    while True:
        key = day.isoformat()[:7]
        days[key] = days.get(key, 0) + 1
        if day == end:
            break
        day += timedelta(days=1)
    total = (end - start).days + 1
    cents = int(abs(Decimal(str(amount))) * 100)
    shares = {k: cents * n // total for k, n in days.items()}
    left = cents - sum(shares.values())
    sign = -1 if amount < 0 else 1
    result = {}
    for i, (key, share) in enumerate(shares.items()):
        value = Decimal(sign * (share + (i < left))).scaleb(-2)
        result[key] = value if isinstance(amount, Decimal) else float(value)
    return result
````

### T07-c69a25

````
def money_by_month(first, last, amount):
    """Allocate whole cents by inclusive days, giving leftovers to earlier months."""
    from calendar import monthrange
    from datetime import date, timedelta
    from decimal import Decimal

    start = date.fromisoformat(first)
    end = date.fromisoformat(last)
    if end < start:
        return {"held": amount}

    value = Decimal(str(amount))
    cents = int(abs(value) * 100)
    sign = -1 if value < 0 else 1
    total_days = (end - start).days + 1
    shares = {}
    day = start
    while True:
        month_end = day.replace(day=monthrange(day.year, day.month)[1])
        through = min(month_end, end)
        days = (through - day).days + 1
        shares[day.isoformat()[:7]] = cents * days // total_days
        if through == end:
            break
        day = through + timedelta(days=1)

    remaining = cents - sum(shares.values())
    for month in list(shares)[:remaining]:
        shares[month] += 1

    divisor = Decimal(100) if isinstance(amount, Decimal) else 100
    return {month: sign * share / divisor for month, share in shares.items()}
````

### T07-133ad0

````
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal

def money_by_month(first, last, amount):
    """Allocate whole cents over inclusive dates, earliest months first."""
    start = date.fromisoformat(first)
    end = date.fromisoformat(last)
    if end < start:
        return {"held": amount}

    cents = int(Decimal(str(amount)) * 100)
    total_days = (end - start).days + 1
    shares = {}
    day = start
    while True:
        month_end = day.replace(day=monthrange(day.year, day.month)[1])
        through = min(month_end, end)
        days = (through - day).days + 1
        shares[day.isoformat()[:7]] = cents * days // total_days
        if through == end:
            break
        day = through + timedelta(days=1)

    leftover = cents - sum(shares.values())
    for key in list(shares)[:leftover]:
        shares[key] += 1
    return {key: value / 100 for key, value in shares.items()}
````

### T07-83b5a1

````
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal


def money_by_month(first, last, amount):
    """Allocate whole cents by covered days, including both endpoints."""
    start = date.fromisoformat(first)
    end = date.fromisoformat(last)
    if end < start:
        return {"held": amount}

    cents = int(Decimal(str(amount)) * 100)
    total_days = (end - start).days + 1
    shares = {}
    day = start
    while True:
        month_end = day.replace(day=monthrange(day.year, day.month)[1])
        through = min(month_end, end)
        days = (through - day).days + 1
        shares[day.isoformat()[:7]] = cents * days // total_days
        if through == end:
            break
        day = through + timedelta(days=1)

    remaining = cents - sum(shares.values())
    result = {}
    for i, (month, base) in enumerate(shares.items()):
        value = base + (1 if i < remaining else 0)
        result[month] = Decimal(value).scaleb(-2) if isinstance(amount, Decimal) else value / 100
    return result
````

### T07-0258cb

````
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal

def money_by_month(first, last, amount):
    d = date.fromisoformat(first)
    end = date.fromisoformat(last)
    if end < d:
        return {'held': amount}
    total = (end - d).days + 1
    cents = int(Decimal(str(amount)) * 100)
    shares = {}
    while True:
        through = min(end, d.replace(day=monthrange(d.year, d.month)[1]))
        days = (through - d).days + 1
        shares[d.isoformat()[:7]] = cents * days // total
        if through == end:
            break
        d = through + timedelta(days=1)
    leftover = cents - sum(shares.values())
    return {month: (value + int(i < leftover)) / 100
            for i, (month, value) in enumerate(shares.items())}
````

### T07-277b5e

````
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal

def money_by_month(first, last, amount):
    start = date.fromisoformat(first)
    end = date.fromisoformat(last)
    if end < start:
        return {'held': amount}

    cents = int(Decimal(str(amount)) * 100)
    total_days = (end - start).days + 1
    shares = {}
    day = start
    while True:
        month_end = day.replace(day=monthrange(day.year, day.month)[1])
        through = min(end, month_end)
        days = (through - day).days + 1
        shares[day.isoformat()[:7]] = cents * days // total_days
        if through == end:
            break
        day = through + timedelta(days=1)

    leftover = cents - sum(shares.values())
    for month in list(shares)[:leftover]:
        shares[month] += 1
    scale = Decimal(100) if isinstance(amount, Decimal) else 100
    return {month: value / scale for month, value in shares.items()}
````

### T07-073558

````
from datetime import date, timedelta
from decimal import Decimal

def money_by_month(first, last, amount):
    start, end = date.fromisoformat(first), date.fromisoformat(last)
    if end < start:
        return {'held': amount}
    total = (end - start).days + 1
    days = {}
    for offset in range(total):
        key = (start + timedelta(days=offset)).isoformat()[:7]
        days[key] = days.get(key, 0) + 1
    cents = int(Decimal(str(amount)) * 100)
    sign = -1 if cents < 0 else 1
    shares = {k: abs(cents) * n // total for k, n in days.items()}
    left = abs(cents) - sum(shares.values())
    return {k: sign * (v + (i < left)) / 100 for i, (k, v) in enumerate(shares.items())}
````

### T07-f5de05

````
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

def money_by_month(first, last, amount):
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {'held': amount}

    cents = int((Decimal(str(amount)) * 100).to_integral_value(rounding=ROUND_HALF_UP))
    total_days = (d1 - d0).days + 1
    shares = {}
    d = d0
    while True:
        month_end = d.replace(day=monthrange(d.year, d.month)[1])
        end = min(month_end, d1)
        days = (end - d).days + 1
        key = f'{d.year:04d}-{d.month:02d}'
        shares[key] = cents * days // total_days
        if end == d1:
            break
        d = end + timedelta(days=1)

    leftover = cents - sum(shares.values())
    for i, key in enumerate(shares):
        if i >= leftover:
            break
        shares[key] += 1

    divisor = Decimal(100) if isinstance(amount, Decimal) else 100
    return {key: value / divisor for key, value in shares.items()}
````

### T07-59f6ff

````
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal


def money_by_month(first, last, amount):
    start = date.fromisoformat(first)
    end = date.fromisoformat(last)
    if end < start:
        return {'held': amount}

    cents = int(Decimal(str(amount)) * 100)
    sign = -1 if cents < 0 else 1
    total_days = (end - start).days + 1
    shares = {}
    day = start
    while True:
        month_end = day.replace(day=monthrange(day.year, day.month)[1])
        through = min(month_end, end)
        days = (through - day).days + 1
        key = f'{day.year:04d}-{day.month:02d}'
        shares[key] = abs(cents) * days // total_days
        if through == end:
            break
        day = through + timedelta(days=1)

    leftover = abs(cents) - sum(shares.values())
    return {key: sign * (share + (i < leftover)) / 100
            for i, (key, share) in enumerate(shares.items())}
````

### T07-a32642

````
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

def money_by_month(first, last, amount):
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {'held': amount}

    cents = int((Decimal(str(amount)) * 100).to_integral_value(rounding=ROUND_HALF_UP))
    sign = -1 if cents < 0 else 1
    cents = abs(cents)
    total_days = (d1 - d0).days + 1
    shares = {}
    d = d0

    while True:
        month_end = d.replace(day=monthrange(d.year, d.month)[1])
        stop = min(month_end, d1)
        covered = (stop - d).days + 1
        key = f'{d.year:04d}-{d.month:02d}'
        shares[key] = cents * covered // total_days
        if stop == d1:
            break
        d = stop + timedelta(days=1)

    remaining = cents - sum(shares.values())
    for key in list(shares)[:remaining]:
        shares[key] += 1

    return {key: sign * value / 100 for key, value in shares.items()}
````

### T07-f00a5c

````
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal

def money_by_month(first, last, amount):
    start, end = date.fromisoformat(first), date.fromisoformat(last)
    if end < start:
        return {'held': amount}
    cents = int(Decimal(str(amount)) * 100)
    total_days = (end - start).days + 1
    shares = {}
    day = start
    while True:
        through = min(end, day.replace(day=monthrange(day.year, day.month)[1]))
        shares[day.isoformat()[:7]] = cents * ((through - day).days + 1) // total_days
        if through == end:
            break
        day = through + timedelta(days=1)
    left = cents - sum(shares.values())
    return {month: (value + int(i < left)) / 100 for i, (month, value) in enumerate(shares.items())}
````

### T07-166182

````
from calendar import monthrange
from datetime import date
from decimal import Decimal

def money_by_month(first, last, amount):
    """Allocate by inclusive days, giving leftover cents to the earliest months."""
    start = date.fromisoformat(first)
    end = date.fromisoformat(last)
    if end < start:
        return {"held": amount}

    cents = int((Decimal(str(amount)) * 100).to_integral_value())
    total_days = (end - start).days + 1
    shares = {}
    day = start
    while True:
        month_end = day.replace(day=monthrange(day.year, day.month)[1])
        through = min(month_end, end)
        days = (through - day).days + 1
        shares[day.isoformat()[:7]] = abs(cents) * days // total_days
        if through == end:
            break
        day = date.fromordinal(through.toordinal() + 1)

    remaining = abs(cents) - sum(shares.values())
    sign = -1 if cents < 0 else 1
    result = {}
    for i, (month, base) in enumerate(shares.items()):
        value = sign * (base + (i < remaining))
        result[month] = Decimal(value).scaleb(-2) if isinstance(amount, Decimal) else value / 100
    return result
````

### T07-ba56e5

````
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal

def money_by_month(first, last, amount):
    start = date.fromisoformat(first)
    end = date.fromisoformat(last)
    if end < start:
        return {'held': amount}

    cents = int(Decimal(str(amount)) * 100)
    total_days = (end - start).days + 1
    shares = {}
    day = start
    while True:
        month_end = day.replace(day=monthrange(day.year, day.month)[1])
        through = min(month_end, end)
        days = (through - day).days + 1
        shares[day.isoformat()[:7]] = cents * days // total_days
        if through == end:
            break
        day = through + timedelta(days=1)

    leftover = cents - sum(shares.values())
    return {month: (share + int(i < leftover)) / 100
            for i, (month, share) in enumerate(shares.items())}
````

### T07-d5caf2

````
from datetime import date, timedelta
from decimal import Decimal

def money_by_month(first, last, amount):
    start, end = date.fromisoformat(first), date.fromisoformat(last)
    if end < start:
        return {'held': amount}
    cents = int(Decimal(str(amount)) * 100)
    total = (end - start).days + 1
    shares = {}
    day = start
    while True:
        key = day.isoformat()[:7]
        shares[key] = shares.get(key, 0) + 1
        if day == end:
            break
        day += timedelta(days=1)
    shares = {k: cents * n // total for k, n in shares.items()}
    left = cents - sum(shares.values())
    return {k: (v + (i < left)) / 100 for i, (k, v) in enumerate(shares.items())}
````

### T07-0fa92e

````
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal


def money_by_month(first, last, amount):
    """Allocate by inclusive days, giving leftover cents to earlier months."""
    start = date.fromisoformat(first)
    end = date.fromisoformat(last)
    if end < start:
        return {"held": amount}

    cents = int(Decimal(str(amount)) * 100)
    sign = -1 if cents < 0 else 1
    cents = abs(cents)
    total_days = (end - start).days + 1
    shares = {}
    day = start
    while True:
        month_end = day.replace(day=monthrange(day.year, day.month)[1])
        through = min(month_end, end)
        days = (through - day).days + 1
        shares[day.isoformat()[:7]] = cents * days // total_days
        if through == end:
            break
        day = through + timedelta(days=1)

    leftover = cents - sum(shares.values())
    unit = Decimal(100) if isinstance(amount, Decimal) else 100
    return {
        month: sign * (share + (i < leftover)) / unit
        for i, (month, share) in enumerate(shares.items())
    }
````

### T07-3bc0a3

````
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal


def money_by_month(first, last, amount):
    """Allocate an inclusive date range by days, giving spare cents to earlier months."""
    start = date.fromisoformat(first)
    end = date.fromisoformat(last)
    if end < start:
        return {"held": amount}

    cents = int(Decimal(str(amount)) * 100)
    total_days = (end - start).days + 1
    shares = {}
    day = start
    while True:
        month_end = day.replace(day=monthrange(day.year, day.month)[1])
        through = min(month_end, end)
        days = (through - day).days + 1
        shares[day.isoformat()[:7]] = cents * days // total_days
        if through == end:
            break
        day = through + timedelta(days=1)

    leftover = cents - sum(shares.values())
    result = {}
    for i, (month, share) in enumerate(shares.items()):
        value = share + (1 if i < leftover else 0)
        result[month] = Decimal(value).scaleb(-2) if isinstance(amount, Decimal) else value / 100
    return result
````

### T07-d23b7a

````
from datetime import date
from decimal import Decimal

def money_by_month(first, last, amount):
    start, end = date.fromisoformat(first), date.fromisoformat(last)
    if end < start:
        return {'held': amount}
    days = {}
    for ordinal in range(start.toordinal(), end.toordinal() + 1):
        key = date.fromordinal(ordinal).isoformat()[:7]
        days[key] = days.get(key, 0) + 1
    cents = int(Decimal(str(amount)) * 100)
    total = sum(days.values())
    shares = {k: abs(cents) * n // total for k, n in days.items()}
    extra = abs(cents) - sum(shares.values())
    sign = -1 if cents < 0 else 1
    return {k: sign * (v + (i < extra)) / 100 for i, (k, v) in enumerate(shares.items())}
````

### T07-5f9641

````
from datetime import date, timedelta
from decimal import Decimal

def money_by_month(first, last, amount):
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {'held': amount}

    days = {}
    d = d0
    while True:
        key = f'{d.year:04d}-{d.month:02d}'
        days[key] = days.get(key, 0) + 1
        if d == d1:
            break
        d += timedelta(days=1)

    cents = int((abs(Decimal(str(amount))) * 100).to_integral_value())
    total_days = (d1 - d0).days + 1
    shares = {k: cents * n // total_days for k, n in days.items()}
    leftover = cents - sum(shares.values())
    sign = -1 if amount < 0 else 1
    result = {}
    for i, (key, share) in enumerate(shares.items()):
        value = sign * (share + int(i < leftover))
        result[key] = Decimal(value) / 100 if isinstance(amount, Decimal) else value / 100
    return result
````

### T07-74e3fa

````
from datetime import date, timedelta
from decimal import Decimal

def money_by_month(first, last, amount):
    start = date.fromisoformat(first)
    end = date.fromisoformat(last)
    if end < start:
        return {'held': amount}
    days = {}
    total = (end - start).days + 1
    for offset in range(total):
        key = (start + timedelta(days=offset)).isoformat()[:7]
        days[key] = days.get(key, 0) + 1
    cents = int(abs(Decimal(str(amount))) * 100)
    shares = {key: cents * n // total for key, n in days.items()}
    remaining = cents - sum(shares.values())
    sign = -1 if amount < 0 else 1
    return {key: sign * (value + (i < remaining)) / 100
            for i, (key, value) in enumerate(shares.items())}
````

### T07-59510d

````
from datetime import date, timedelta
from decimal import Decimal

def money_by_month(first, last, amount):
    start, end = map(date.fromisoformat, (first, last))
    if end < start:
        return {'held': amount}
    total = (end - start).days + 1
    days = {}
    for offset in range(total):
        key = (start + timedelta(days=offset)).isoformat()[:7]
        days[key] = days.get(key, 0) + 1
    cents = int(Decimal(str(amount)) * 100)
    shares = {k: abs(cents) * n // total for k, n in days.items()}
    left = abs(cents) - sum(shares.values())
    sign = -1 if cents < 0 else 1
    return {k: sign * (v + (i < left)) / 100 for i, (k, v) in enumerate(shares.items())}
````

### T07-7b9cfd

````
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal

def money_by_month(first, last, amount):
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {'held': amount}

    cents = int(Decimal(str(amount)) * 100)
    total_days = (d1 - d0).days + 1
    shares = {}
    d = d0

    while True:
        month_end = d.replace(day=monthrange(d.year, d.month)[1])
        through = min(month_end, d1)
        days = (through - d).days + 1
        shares[d.isoformat()[:7]] = cents * days // total_days
        if through == d1:
            break
        d = through + timedelta(days=1)

    leftover = cents - sum(shares.values())
    return {
        month: (share + (1 if i < leftover else 0)) / 100
        for i, (month, share) in enumerate(shares.items())
    }
````

### T07-123039

````
from datetime import date, timedelta
from decimal import Decimal

def money_by_month(first, last, amount):
    start = date.fromisoformat(first)
    end = date.fromisoformat(last)
    if end < start:
        return {'held': amount}
    cents = int(Decimal(str(amount)) * 100)
    total = (end - start).days + 1
    shares = {}
    day = start
    while True:
        key = day.isoformat()[:7]
        shares[key] = shares.get(key, 0) + 1
        if day == end:
            break
        day += timedelta(days=1)
    shares = {key: cents * n // total for key, n in shares.items()}
    left = cents - sum(shares.values())
    divisor = Decimal(100) if isinstance(amount, Decimal) else 100
    return {key: (value + (i < left)) / divisor for i, (key, value) in enumerate(shares.items())}
````

### T07-8cc796

````
from datetime import date
from decimal import Decimal
from calendar import monthrange

def money_by_month(first, last, amount):
    start, end = date.fromisoformat(first), date.fromisoformat(last)
    if end < start:
        return {'held': amount}
    cents = int(Decimal(str(amount)) * 100)
    total = (end - start).days + 1
    shares = {}
    d = start
    while True:
        stop = min(end, d.replace(day=monthrange(d.year, d.month)[1]))
        shares[d.isoformat()[:7]] = cents * ((stop - d).days + 1) // total
        if stop == end:
            break
        d = date.fromordinal(stop.toordinal() + 1)
    left = cents - sum(shares.values())
    return {k: (v + (i < left)) / 100 for i, (k, v) in enumerate(shares.items())}
````

### T07-8178f8

````
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal

def money_by_month(first, last, amount):
    start = date.fromisoformat(first)
    end = date.fromisoformat(last)
    if end < start:
        return {'held': amount}
    cents = int(Decimal(str(amount)) * 100)
    total = (end - start).days + 1
    shares = {}
    day = start
    while True:
        stop = min(end, day.replace(day=monthrange(day.year, day.month)[1]))
        days = (stop - day).days + 1
        shares[day.isoformat()[:7]] = cents * days // total
        if stop == end:
            break
        day = stop + timedelta(days=1)
    remaining = cents - sum(shares.values())
    return {month: (value + (i < remaining)) / 100 for i, (month, value) in enumerate(shares.items())}
````

### T07-35ec19

````
from datetime import date
from decimal import Decimal
from calendar import monthrange

def money_by_month(first, last, amount):
    start = date.fromisoformat(first)
    end = date.fromisoformat(last)
    if end < start:
        return {'held': amount}
    cents = int(abs(Decimal(str(amount))) * 100)
    sign = -1 if amount < 0 else 1
    total = (end - start).days + 1
    shares = {}
    d = start
    while True:
        stop = min(end, d.replace(day=monthrange(d.year, d.month)[1]))
        shares[d.isoformat()[:7]] = cents * ((stop - d).days + 1) // total
        if stop == end:
            break
        d = date.fromordinal(stop.toordinal() + 1)
    left = cents - sum(shares.values())
    return {month: sign * (value + (i < left)) / 100
            for i, (month, value) in enumerate(shares.items())}
````

### T07-8a612f

````
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal

def money_by_month(first, last, amount):
    start, stop = map(date.fromisoformat, (first, last))
    if stop < start:
        return {'held': amount}
    cents = int(Decimal(str(amount)) * 100)
    total_days = (stop - start).days + 1
    shares = {}
    day = start
    while True:
        end = min(stop, day.replace(day=monthrange(day.year, day.month)[1]))
        count = (end - day).days + 1
        shares[day.isoformat()[:7]] = abs(cents) * count // total_days
        if end == stop:
            break
        day = end + timedelta(days=1)
    extra = abs(cents) - sum(shares.values())
    sign = -1 if cents < 0 else 1
    return {month: sign * (value + (i < extra)) / 100
            for i, (month, value) in enumerate(shares.items())}
````

### T07-f5b169

````
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal

def money_by_month(first, last, amount):
    start = date.fromisoformat(first)
    end = date.fromisoformat(last)
    if end < start:
        return {'held': amount}
    cents = int(Decimal(str(amount)) * 100)
    total = (end - start).days + 1
    shares = {}
    d = start
    while True:
        through = min(end, d.replace(day=monthrange(d.year, d.month)[1]))
        days = (through - d).days + 1
        shares[d.isoformat()[:7]] = cents * days // total
        if through == end:
            break
        d = through + timedelta(days=1)
    extra = cents - sum(shares.values())
    return {key: (share + int(i < extra)) / 100
            for i, (key, share) in enumerate(shares.items())}
````

### T07-c490d2

````
from datetime import date
from decimal import Decimal

def money_by_month(first, last, amount):
    start = date.fromisoformat(first).toordinal()
    end = date.fromisoformat(last).toordinal()
    if end < start:
        return {'held': amount}
    days = {}
    for ordinal in range(start, end + 1):
        month = date.fromordinal(ordinal).isoformat()[:7]
        days[month] = days.get(month, 0) + 1
    cents = int(Decimal(str(amount)) * 100)
    total = end - start + 1
    parts = {m: cents * n // total for m, n in days.items()}
    left = cents - sum(parts.values())
    return {m: (v + (i < left)) / 100 for i, (m, v) in enumerate(parts.items())}
````

### T07-0aa038

````
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

def money_by_month(first, last, amount):
    start = date.fromisoformat(first)
    end = date.fromisoformat(last)
    if end < start:
        return {"held": amount}

    value = Decimal(str(amount))
    cents = int((abs(value) * 100).to_integral_value(rounding=ROUND_HALF_UP))
    total_days = (end - start).days + 1
    shares = {}
    day = start
    while True:
        month_end = day.replace(day=monthrange(day.year, day.month)[1])
        stop = min(month_end, end)
        days = (stop - day).days + 1
        shares[day.isoformat()[:7]] = cents * days // total_days
        if stop == end:
            break
        day = stop + timedelta(days=1)

    leftover = cents - sum(shares.values())
    sign = -1 if value < 0 else 1
    result = {}
    for i, (month, share) in enumerate(shares.items()):
        signed_cents = sign * (share + (1 if i < leftover else 0))
        if isinstance(amount, Decimal):
            result[month] = Decimal(signed_cents).scaleb(-2)
        else:
            result[month] = signed_cents / 100
    return result
````
