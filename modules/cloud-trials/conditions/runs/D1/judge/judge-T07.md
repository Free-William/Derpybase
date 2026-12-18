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

### T07-da5af9

````
from datetime import date, timedelta


def money_by_month(first, last, amount):
    """Share a claim line's amount over the months it covers, by days.
    first and last are ISO dates; last is the LAST day covered (inclusive).
    Returns {"YYYY-MM": amount}. The month amounts, in cents, must add up exactly to amount:
    round each month down to the cent, then give the leftover cents one at a time to the months in date order.
    A line whose last day comes before its first is held: return {"held": amount}."""
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {"held": amount}
    days = {}
    d = d0
    while d <= d1:
        k = d.strftime("%Y-%m")
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total = sum(days.values())
    cents = int(round(amount * 100))
    sign = -1 if cents < 0 else 1
    cents = abs(cents)
    months = sorted(days)
    shares = {k: cents * days[k] // total for k in months}
    left = cents - sum(shares.values())
    i = 0
    while left > 0:
        shares[months[i % len(months)]] += 1
        left -= 1
        i += 1
    return {k: sign * shares[k] / 100 for k in months}
````

### T07-9d637f

````
from datetime import date, timedelta
from decimal import Decimal

def money_by_month(first, last, amount):
    """Share a claim line's amount over the months it covers, by days.
    first and last are ISO dates; last is the LAST day covered (inclusive).
    Returns {"YYYY-MM": amount}. The month amounts, in cents, must add up exactly to amount:
    round each month down to the cent, then give the leftover cents one at a time to the months in date order.
    A line whose last day comes before its first is held: return {"held": amount}.
    """
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {"held": amount}
    days = {}
    d = d0
    while d <= d1:
        k = d.strftime("%Y-%m")
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total = sum(days.values())
    amt = Decimal(str(amount))
    sign = -1 if amt < 0 else 1
    total_cents = int(abs(amt) * 100)
    keys = sorted(days)
    cents = {k: total_cents * days[k] // total for k in keys}
    left = total_cents - sum(cents.values())
    for k in keys[:left]:
        cents[k] += 1
    return {k: Decimal(sign * c).scaleb(-2) for k, c in cents.items()}
````

### T07-9bdbdf

````
from datetime import date, timedelta
from decimal import Decimal

def money_by_month(first, last, amount):
    # Share a claim line's amount over the months it covers, by days.
    # first and last are ISO dates; last is the LAST day covered (inclusive).
    # Returns {'YYYY-MM': amount}; month amounts in cents add up exactly to amount.
    # Each month is rounded down to the cent; leftover cents go one at a time in date order.
    # A line whose last day comes before its first is held.
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {'held': amount}
    days = {}
    d = d0
    while d <= d1:
        k = d.strftime('%Y-%m')
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total_days = sum(days.values())
    cents = int((Decimal(str(amount)) * 100).to_integral_value())
    shares = {k: cents * n // total_days for k, n in days.items()}
    leftover = cents - sum(shares.values())
    for k in sorted(shares)[:leftover]:
        shares[k] += 1
    return {k: Decimal(v) / 100 for k, v in sorted(shares.items())}
````

### T07-a32119

````
from datetime import date, timedelta


def money_by_month(first, last, amount):
    """Share a claim line's amount over the months it covers, by days.
    first and last are ISO dates; last is the LAST day covered (inclusive).
    Returns {"YYYY-MM": amount}. The month amounts, in cents, must add up exactly to amount:
    round each month down to the cent, then give the leftover cents one at a time to the months in date order.
    A line whose last day comes before its first is held: return {"held": amount}."""
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {"held": amount}
    days = {}
    d = d0
    while d <= d1:
        k = d.strftime("%Y-%m")
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total = sum(days.values())
    cents = int(round(amount * 100))
    keys = sorted(days)
    shares = {k: (cents * days[k]) // total for k in keys}
    leftover = cents - sum(shares.values())
    i = 0
    while leftover > 0:
        shares[keys[i % len(keys)]] += 1
        leftover -= 1
        i += 1
    return {k: shares[k] / 100 for k in keys}
````

### T07-02fba4

````
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP


def money_by_month(first, last, amount):
    """Share a claim line's amount over the months it covers, by days.
    first and last are ISO dates; last is the LAST day covered (inclusive).
    Returns {"YYYY-MM": amount}. The month amounts, in cents, must add up exactly to amount:
    round each month down to the cent, then give the leftover cents one at a time to the months in date order.
    A line whose last day comes before its first is held: return {"held": amount}."""
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {"held": amount}
    days = {}
    d = d0
    while d <= d1:  # last day is inclusive
        k = d.strftime("%Y-%m")
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total = sum(days.values())
    cents = int((Decimal(str(amount)) * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))
    sign = -1 if cents < 0 else 1
    cents = abs(cents)
    shares = {k: cents * n // total for k, n in days.items()}  # round down
    left = cents - sum(shares.values())
    keys = list(days)  # months in date order
    i = 0
    while left > 0:
        shares[keys[i % len(keys)]] += 1
        left -= 1
        i += 1
    return {k: sign * c / 100 for k, c in shares.items()}
````

### T07-0c12c1

````
from datetime import date, timedelta
from decimal import Decimal

def money_by_month(first, last, amount):
    """Share a claim line's amount over the months it covers, by days.
    first and last are ISO dates; last is the LAST day covered (inclusive).
    Returns {"YYYY-MM": amount}. The month amounts, in cents, must add up exactly to amount:
    round each month down to the cent, then give the leftover cents one at a time to the months in date order.
    A line whose last day comes before its first is held: return {"held": amount}."""
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {"held": amount}
    days = {}
    d = d0
    while d <= d1:
        k = d.strftime("%Y-%m")
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total_days = sum(days.values())
    total = int((Decimal(str(amount)) * 100).to_integral_value())
    sign = -1 if total < 0 else 1
    cents = abs(total)
    shares = {k: cents * n // total_days for k, n in days.items()}
    leftover = cents - sum(shares.values())
    for k in shares:
        if leftover == 0:
            break
        shares[k] += 1
        leftover -= 1
    return {k: (Decimal(sign * v) / 100).quantize(Decimal("0.01")) for k, v in shares.items()}
````

### T07-2e6856

````
from datetime import date, timedelta

def money_by_month(first, last, amount):
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {"held": amount}
    days = {}
    d = d0
    while d <= d1:
        k = d.strftime("%Y-%m")
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total = sum(days.values())
    cents = round(amount * 100)
    sign = -1 if cents < 0 else 1
    cents = abs(cents)
    shares = {k: cents * n // total for k, n in days.items()}
    leftover = cents - sum(shares.values())
    for k in list(shares)[:leftover]:
        shares[k] += 1
    return {k: sign * v / 100 for k, v in shares.items()}
````

### T07-8b3b5e

````
from datetime import date, timedelta
from decimal import Decimal

def money_by_month(first, last, amount):
    """Share a claim line's amount over the months it covers, by days.
    first and last are ISO dates; last is the LAST day covered (inclusive).
    Returns {"YYYY-MM": amount}. The month amounts, in cents, must add up exactly to amount:
    round each month down to the cent, then give the leftover cents one at a time to the months in date order.
    A line whose last day comes before its first is held: return {"held": amount}."""
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {"held": amount}
    days = {}
    d = d0
    while d <= d1:
        k = d.strftime("%Y-%m")
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total_days = sum(days.values())
    total_cents = round(Decimal(str(amount)) * 100)
    shares = {k: total_cents * n // total_days for k, n in days.items()}
    leftover = total_cents - sum(shares.values())
    for k in days:
        if leftover <= 0:
            break
        shares[k] += 1
        leftover -= 1
    return {k: Decimal(v) / 100 for k, v in shares.items()}
````

### T07-e23a39

````
from datetime import date, timedelta
from decimal import Decimal

def money_by_month(first, last, amount):
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {"held": amount}
    days = {}
    d = d0
    while d <= d1:
        k = d.strftime("%Y-%m")
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total_days = sum(days.values())
    cents_all = int((Decimal(str(amount)) * 100).to_integral_value())
    sign = -1 if cents_all < 0 else 1
    cents = abs(cents_all)
    shares = {k: cents * n // total_days for k, n in days.items()}
    left = cents - sum(shares.values())
    for k in shares:
        if left == 0:
            break
        shares[k] += 1
        left -= 1
    return {k: Decimal(sign * v).scaleb(-2) for k, v in shares.items()}
````

### T07-2b5791

````
from datetime import date, timedelta
from decimal import Decimal

def money_by_month(first, last, amount):
    """Share a claim line's amount over the months it covers, by days.
    first and last are ISO dates; last is the LAST day covered (inclusive).
    Returns {"YYYY-MM": amount}. The month amounts, in cents, must add up exactly to amount:
    round each month down to the cent, then give the leftover cents one at a time to the months in date order.
    A line whose last day comes before its first is held: return {"held": amount}."""
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {"held": amount}
    days = {}
    d = d0
    while d <= d1:
        k = d.strftime("%Y-%m")
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total_days = sum(days.values())
    total_cents = int(round(Decimal(str(amount)) * 100))
    sign = -1 if total_cents < 0 else 1
    absc = abs(total_cents)
    shares = {k: absc * n // total_days for k, n in days.items()}
    left = absc - sum(shares.values())
    out = {}
    for k in days:
        c = shares[k]
        if left > 0:
            c += 1
            left -= 1
        out[k] = Decimal(sign * c) / 100
    return out
````

### T07-1df635

````
from datetime import date, timedelta


def money_by_month(first, last, amount):
    """Share a claim line's amount over the months it covers, by days.
    first and last are ISO dates; last is the LAST day covered (inclusive).
    Returns {"YYYY-MM": amount}. The month amounts, in cents, must add up exactly to amount:
    round each month down to the cent, then give the leftover cents one at a time to the months in date order.
    A line whose last day comes before its first is held: return {"held": amount}."""
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {"held": amount}
    days = {}
    d = d0
    while d <= d1:  # last day is inclusive
        k = d.strftime("%Y-%m")
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total_days = sum(days.values())
    total_cents = int(round(amount * 100))
    months = sorted(days)
    cents = {k: (total_cents * days[k]) // total_days for k in months}  # round down
    leftover = total_cents - sum(cents.values())
    i = 0
    while leftover > 0:
        cents[months[i % len(months)]] += 1
        leftover -= 1
        i += 1
    return {k: cents[k] / 100 for k in months}
````

### T07-bfc012

````
from datetime import date, timedelta

def money_by_month(first, last, amount):
    """Share a claim line's amount over the months it covers, by days.
    first and last are ISO dates; last is the LAST day covered (inclusive).
    Returns {"YYYY-MM": amount}. The month amounts, in cents, must add up exactly to amount:
    round each month down to the cent, then give the leftover cents one at a time to the months in date order.
    A line whose last day comes before its first is held: return {"held": amount}."""
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {"held": amount}
    days = {}
    d = d0
    while d <= d1:
        k = d.strftime("%Y-%m")
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total = sum(days.values())
    cents = int(round(amount * 100))
    sign = -1 if cents < 0 else 1
    cents = abs(cents)
    shares = {k: cents * n // total for k, n in days.items()}
    left = cents - sum(shares.values())
    for k in sorted(shares):
        if left <= 0:
            break
        shares[k] += 1
        left -= 1
    return {k: sign * v / 100 for k, v in sorted(shares.items())}
````

### T07-dd69cf

````
from datetime import date, timedelta
from decimal import Decimal

def money_by_month(first, last, amount):
    """Share a claim line's amount over the months it covers, by days.
    first and last are ISO dates; last is the LAST day covered (inclusive).
    Returns {"YYYY-MM": amount}. The month amounts, in cents, must add up exactly to amount:
    round each month down to the cent, then give the leftover cents one at a time to the months in date order.
    A line whose last day comes before its first is held: return {"held": amount}."""
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {"held": amount}
    days = {}
    d = d0
    while d <= d1:
        k = d.strftime("%Y-%m")
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total_days = sum(days.values())
    cents = int((Decimal(str(amount)) * 100).to_integral_value())
    shares = {k: cents * n // total_days for k, n in days.items()}
    leftover = cents - sum(shares.values())
    for k in shares:
        if leftover <= 0:
            break
        shares[k] += 1
        leftover -= 1
    return {k: Decimal(v).scaleb(-2) for k, v in shares.items()}
````

### T07-503ef4

````
from datetime import date, timedelta

def money_by_month(first, last, amount):
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {'held': amount}
    days = {}
    d = d0
    while d <= d1:
        k = d.strftime('%Y-%m')
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total = sum(days.values())
    cents = round(amount * 100)
    shares = {k: cents * n // total for k, n in days.items()}
    leftover = cents - sum(shares.values())
    for k in shares:
        if leftover <= 0:
            break
        shares[k] += 1
        leftover -= 1
    return {k: round(v / 100, 2) for k, v in shares.items()}
````

### T07-a76a15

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
    while d <= d1:
        k = d.strftime('%Y-%m')
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total = sum(days.values())
    cents = int((Decimal(str(amount)) * 100).to_integral_value())
    shares = {k: cents * n // total for k, n in days.items()}
    leftover = cents - sum(shares.values())
    for k in shares:
        if leftover <= 0:
            break
        shares[k] += 1
        leftover -= 1
    return {k: Decimal(v) / 100 for k, v in shares.items()}
````

### T07-6bf764

````
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

def money_by_month(first, last, amount):
    """Share a claim line's amount over the months it covers, by days.
    first and last are ISO dates; last is the LAST day covered (inclusive).
    Returns {"YYYY-MM": amount}. The month amounts, in cents, must add up exactly to amount:
    round each month down to the cent, then give the leftover cents one at a time to the months in date order.
    A line whose last day comes before its first is held: return {"held": amount}."""
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {"held": amount}
    days = {}
    d = d0
    while d <= d1:  # last day is inclusive
        k = d.strftime("%Y-%m")
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total = sum(days.values())
    cents = int((Decimal(str(amount)) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    months = sorted(days)  # date order
    shares = {k: cents * days[k] // total for k in months}  # rounded down to the cent
    leftover = cents - sum(shares.values())
    i = 0
    while leftover > 0:
        shares[months[i % len(months)]] += 1
        leftover -= 1
        i += 1
    return {k: shares[k] / 100 for k in months}
````

### T07-4b9ff8

````
from datetime import date, timedelta
from decimal import Decimal

def money_by_month(first, last, amount):
    """Share a claim line's amount over the months it covers, by days.
    first and last are ISO dates; last is the LAST day covered (inclusive).
    Returns {"YYYY-MM": amount}. The month amounts, in cents, must add up exactly to amount:
    round each month down to the cent, then give the leftover cents one at a time to the months in date order.
    A line whose last day comes before its first is held: return {"held": amount}."""
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {"held": amount}
    days = {}
    d = d0
    while d <= d1:  # fixed: last day is included
        k = d.strftime("%Y-%m")
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total = sum(days.values())
    cents = int(Decimal(str(amount)) * 100)
    sign = -1 if cents < 0 else 1
    a = abs(cents)
    shares = {k: a * n // total for k, n in days.items()}  # round down
    leftover = a - sum(shares.values())
    for k in days:  # days is in date order
        if leftover <= 0:
            break
        shares[k] += 1
        leftover -= 1
    return {k: Decimal(sign * v) / 100 for k, v in shares.items()}
````

### T07-655979

````
from datetime import date, timedelta

def money_by_month(first, last, amount):
    """Share a claim line's amount over the months it covers, by days.
    first and last are ISO dates; last is the LAST day covered (inclusive).
    Returns {"YYYY-MM": amount}. The month amounts, in cents, must add up exactly to amount:
    round each month down to the cent, then give the leftover cents one at a time to the months in date order.
    A line whose last day comes before its first is held: return {"held": amount}."""
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {"held": amount}
    days = {}
    d = d0
    while d <= d1:
        k = d.strftime("%Y-%m")
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total = sum(days.values())
    sign = -1 if amount < 0 else 1
    cents = int(round(abs(amount) * 100))
    keys = sorted(days)
    shares = {k: cents * days[k] // total for k in keys}
    left = cents - sum(shares.values())
    i = 0
    while left > 0:
        shares[keys[i % len(keys)]] += 1
        left -= 1
        i += 1
    return {k: sign * shares[k] / 100 for k in keys}
````

### T07-1a8777

````
from datetime import date, timedelta

def money_by_month(first, last, amount):
    """Share a claim line's amount over the months it covers, by days.
    first and last are ISO dates; last is the LAST day covered (inclusive).
    Returns {"YYYY-MM": amount}. The month amounts, in cents, must add up exactly to amount:
    round each month down to the cent, then give the leftover cents one at a time to the months in date order.
    A line whose last day comes before its first is held: return {"held": amount}."""
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {"held": amount}
    days = {}
    d = d0
    while d <= d1:
        k = d.strftime("%Y-%m")
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total_days = sum(days.values())
    total_cents = int(round(amount * 100))
    keys = sorted(days)
    cents = {k: (total_cents * days[k]) // total_days for k in keys}
    leftover = total_cents - sum(cents.values())
    i = 0
    while leftover > 0:
        cents[keys[i % len(keys)]] += 1
        leftover -= 1
        i += 1
    return {k: cents[k] / 100 for k in keys}
````

### T07-e39754

````
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP


def money_by_month(first, last, amount):
    """Share a claim line's amount over the months it covers, by days.
    first and last are ISO dates; last is the LAST day covered (inclusive).
    Returns {"YYYY-MM": amount}. The month amounts, in cents, must add up exactly to amount:
    round each month down to the cent, then give the leftover cents one at a time to the months in date order.
    A line whose last day comes before its first is held: return {"held": amount}."""
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {"held": amount}
    days = {}
    d = d0
    while d <= d1:
        k = d.strftime("%Y-%m")
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total = sum(days.values())
    cents = int((Decimal(str(amount)) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    keys = sorted(days)
    shares = {k: cents * days[k] // total for k in keys}
    left = cents - sum(shares.values())
    i = 0
    while left > 0:
        shares[keys[i % len(keys)]] += 1
        left -= 1
        i += 1
    return {k: shares[k] / 100 for k in keys}
````

### T07-f7178d

````
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP


def money_by_month(first, last, amount):
    """Share a claim line's amount over the months it covers, by days.
    first and last are ISO dates; last is the LAST day covered (inclusive).
    Returns {"YYYY-MM": amount}. The month amounts, in cents, must add up exactly to amount:
    round each month down to the cent, then give the leftover cents one at a time to the months in date order.
    A line whose last day comes before its first is held: return {"held": amount}."""
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {"held": amount}
    days = {}
    d = d0
    while d <= d1:  # last day is inclusive
        k = d.strftime("%Y-%m")
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total_days = sum(days.values())
    cents = int((Decimal(str(amount)) * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))
    sign = -1 if cents < 0 else 1
    cents = abs(cents)
    months = sorted(days)
    shares = {k: cents * days[k] // total_days for k in months}  # round down
    left = cents - sum(shares.values())
    i = 0
    while left > 0:
        shares[months[i % len(months)]] += 1
        left -= 1
        i += 1
    return {k: float(Decimal(sign * shares[k]) / 100) for k in months}
````

### T07-e2db9d

````
from datetime import date, timedelta


def money_by_month(first, last, amount):
    """Share a claim line's amount over the months it covers, by days.
    first and last are ISO dates; last is the LAST day covered (inclusive).
    Returns {"YYYY-MM": amount}. The month amounts, in cents, must add up exactly to amount:
    round each month down to the cent, then give the leftover cents one at a time to the months in date order.
    A line whose last day comes before its first is held: return {"held": amount}."""
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {"held": amount}
    days = {}
    d = d0
    while d <= d1:
        k = d.strftime("%Y-%m")
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total = sum(days.values())
    cents = int(round(amount * 100))
    shares = {k: (cents * n) // total for k, n in days.items()}
    left = cents - sum(shares.values())
    for k in sorted(shares):
        if left <= 0:
            break
        shares[k] += 1
        left -= 1
    return {k: shares[k] / 100 for k in sorted(shares)}
````

### T07-7590aa

````
from datetime import date, timedelta
from decimal import Decimal, ROUND_FLOOR

def money_by_month(first, last, amount):
    """Share a claim line's amount over the months it covers, by days.
    first and last are ISO dates; last is the LAST day covered (inclusive).
    Returns {"YYYY-MM": amount}. The month amounts, in cents, must add up exactly to amount:
    round each month down to the cent, then give the leftover cents one at a time to the months in date order.
    A line whose last day comes before its first is held: return {"held": amount}.
    """
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {"held": amount}
    days = {}
    d = d0
    while d <= d1:
        k = d.strftime('%Y-%m')
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total = sum(days.values())
    total_cents = int((Decimal(str(amount)) * 100).to_integral_value(rounding=ROUND_FLOOR))
    shares = {k: total_cents * n // total for k, n in days.items()}
    left = total_cents - sum(shares.values())
    for k in days:
        if left == 0:
            break
        shares[k] += 1
        left -= 1
    return {k: Decimal(v) / 100 for k, v in shares.items()}
````

### T07-3c72f3

````
from datetime import date, timedelta
from decimal import Decimal

def money_by_month(first, last, amount):
    """Share a claim line's amount over the months it covers, by days.
    first and last are ISO dates; last is the LAST day covered (inclusive).
    Returns {"YYYY-MM": amount}. The month amounts, in cents, must add up exactly to amount:
    round each month down to the cent, then give the leftover cents one at a time to the months in date order.
    A line whose last day comes before its first is held: return {"held": amount}."""
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {"held": amount}
    days = {}
    d = d0
    while d <= d1:
        k = d.strftime("%Y-%m")
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total = sum(days.values())
    cents = int((Decimal(str(amount)) * 100).to_integral_value())
    sign = -1 if cents < 0 else 1
    cents = abs(cents)
    shares = {k: cents * n // total for k, n in days.items()}
    leftover = cents - sum(shares.values())
    for k in shares:
        if leftover == 0:
            break
        shares[k] += 1
        leftover -= 1
    return {k: Decimal(sign * v).scaleb(-2) for k, v in shares.items()}
````

### T07-800d37

````
from datetime import date, timedelta

def money_by_month(first, last, amount):
    """Share a claim line's amount over the months it covers, by days.
    first and last are ISO dates; last is the LAST day covered (inclusive).
    Returns {"YYYY-MM": amount}. The month amounts, in cents, must add up exactly to amount:
    round each month down to the cent, then give the leftover cents one at a time to the months in date order.
    A line whose last day comes before its first is held: return {"held": amount}."""
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {"held": amount}
    days = {}
    d = d0
    while d <= d1:
        k = d.strftime("%Y-%m")
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total = sum(days.values())
    sign = -1 if amount < 0 else 1
    cents = round(abs(amount) * 100)
    shares = {k: cents * n // total for k, n in days.items()}
    left = cents - sum(shares.values())
    for k in sorted(shares):
        if left <= 0:
            break
        shares[k] += 1
        left -= 1
    return {k: sign * c / 100 for k, c in sorted(shares.items())}
````

### T07-60b96f

````
from datetime import date, timedelta
from decimal import Decimal

def money_by_month(first, last, amount):
    """Share a claim line's amount over the months it covers, by days.
    first and last are ISO dates; last is the LAST day covered (inclusive).
    Returns {"YYYY-MM": amount}. The month amounts, in cents, must add up exactly to amount:
    round each month down to the cent, then give the leftover cents one at a time to the months in date order.
    A line whose last day comes before its first is held: return {"held": amount}."""
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {"held": amount}
    days = {}
    d = d0
    while d <= d1:
        k = d.strftime("%Y-%m")
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total = sum(days.values())
    cents = int(Decimal(str(amount)) * 100)
    shares = {k: cents * n // total for k, n in days.items()}
    leftover = cents - sum(shares.values())
    for k in shares:
        if leftover <= 0:
            break
        shares[k] += 1
        leftover -= 1
    return {k: float(Decimal(v) / 100) for k, v in shares.items()}
````

### T07-c945cc

````
from datetime import date, timedelta


def money_by_month(first, last, amount):
    """Share a claim line's amount over the months it covers, by days.
    first and last are ISO dates; last is the LAST day covered (inclusive).
    Returns {"YYYY-MM": amount}. The month amounts, in cents, must add up exactly to amount:
    round each month down to the cent, then give the leftover cents one at a time to the months in date order.
    A line whose last day comes before its first is held: return {"held": amount}."""
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {"held": amount}
    days = {}
    d = d0
    while d <= d1:
        k = d.strftime("%Y-%m")
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total = sum(days.values())
    cents = round(amount * 100)
    sign = -1 if cents < 0 else 1
    cents = abs(cents)
    months = sorted(days)
    shares = {k: cents * days[k] // total for k in months}
    left = cents - sum(shares.values())
    i = 0
    while left > 0:
        shares[months[i % len(months)]] += 1
        left -= 1
        i += 1
    return {k: sign * shares[k] / 100 for k in months}
````

### T07-a17676

````
from datetime import date, timedelta


def money_by_month(first, last, amount):
    """Share a claim line's amount over the months it covers, by days.
    first and last are ISO dates; last is the LAST day covered (inclusive).
    Returns {"YYYY-MM": amount}. The month amounts, in cents, must add up exactly to amount:
    round each month down to the cent, then give the leftover cents one at a time to the months in date order.
    A line whose last day comes before its first is held: return {"held": amount}."""
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {"held": amount}
    days = {}
    d = d0
    while d <= d1:
        k = d.strftime("%Y-%m")
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total_days = sum(days.values())
    total_cents = int(round(amount * 100))
    months = sorted(days)
    cents = {k: (total_cents * days[k]) // total_days for k in months}
    leftover = total_cents - sum(cents.values())
    i = 0
    while leftover > 0:
        cents[months[i % len(months)]] += 1
        leftover -= 1
        i += 1
    return {k: cents[k] / 100 for k in months}
````

### T07-613727

````
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP


def money_by_month(first, last, amount):
    """Share a claim line's amount over the months it covers, by days.
    first and last are ISO dates; last is the LAST day covered (inclusive).
    Returns {"YYYY-MM": amount}. The month amounts, in cents, must add up exactly to amount:
    round each month down to the cent, then give the leftover cents one at a time to the months in date order.
    A line whose last day comes before its first is held: return {"held": amount}."""
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {"held": amount}
    days = {}
    d = d0
    while d <= d1:
        k = d.strftime("%Y-%m")
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total = sum(days.values())
    cents = int((Decimal(str(amount)) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    shares = {k: (cents * n) // total for k, n in days.items()}
    left = cents - sum(shares.values())
    for k in sorted(shares):
        if left <= 0:
            break
        shares[k] += 1
        left -= 1
    return {k: float(Decimal(v) / 100) for k, v in sorted(shares.items())}
````

### T07-58be50

````
from datetime import date, timedelta


def money_by_month(first, last, amount):
    """Share a claim line's amount over the months it covers, by days.
    first and last are ISO dates; last is the LAST day covered (inclusive).
    Returns {"YYYY-MM": amount}. The month amounts, in cents, must add up exactly to amount:
    round each month down to the cent, then give the leftover cents one at a time to the months in date order.
    A line whose last day comes before its first is held: return {"held": amount}."""
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {"held": amount}
    days = {}
    d = d0
    while d <= d1:
        k = d.strftime("%Y-%m")
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total = sum(days.values())
    total_cents = int(round(amount * 100))
    months = sorted(days)
    cents = {k: (total_cents * days[k]) // total for k in months}
    leftover = total_cents - sum(cents.values())
    i = 0
    while leftover > 0:
        cents[months[i % len(months)]] += 1
        leftover -= 1
        i += 1
    return {k: round(cents[k] / 100, 2) for k in months}
````

### T07-ad9fb3

````
from datetime import date, timedelta
from decimal import Decimal

def money_by_month(first, last, amount):
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {"held": amount}
    days = {}
    d = d0
    while d <= d1:
        k = d.strftime("%Y-%m")
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total = sum(days.values())
    cents = round(amount * 100)
    keys = sorted(days)
    share = {k: cents * days[k] // total for k in keys}
    leftover = cents - sum(share.values())
    for k in keys[:leftover]:
        share[k] += 1
    return {k: Decimal(v).scaleb(-2) for k, v in share.items()}
````

### T07-90e22b

````
from datetime import date, timedelta


def money_by_month(first, last, amount):
    """Share a claim line's amount over the months it covers, by days.
    first and last are ISO dates; last is the LAST day covered (inclusive).
    Returns {"YYYY-MM": amount}. The month amounts, in cents, must add up exactly to amount:
    round each month down to the cent, then give the leftover cents one at a time to the months in date order.
    A line whose last day comes before its first is held: return {"held": amount}."""
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {"held": amount}
    days = {}
    d = d0
    while d <= d1:
        k = d.strftime("%Y-%m")
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total = sum(days.values())
    cents = int(round(amount * 100))
    sign = -1 if cents < 0 else 1
    cents = abs(cents)
    keys = sorted(days)
    shares = {k: cents * days[k] // total for k in keys}
    left = cents - sum(shares.values())
    i = 0
    while left > 0:
        shares[keys[i % len(keys)]] += 1
        left -= 1
        i += 1
    return {k: sign * shares[k] / 100 for k in keys}
````

### T07-8b1d48

````
from datetime import date, timedelta
from decimal import Decimal

def money_by_month(first, last, amount):
    """Share a claim line's amount over the months it covers, by days.
    first and last are ISO dates; last is the LAST day covered (inclusive).
    Returns {"YYYY-MM": amount}. The month amounts, in cents, must add up exactly to amount:
    round each month down to the cent, then give the leftover cents one at a time to the months in date order.
    A line whose last day comes before its first is held: return {"held": amount}."""
    d0 = date.fromisoformat(first)
    d1 = date.fromisoformat(last)
    if d1 < d0:
        return {"held": amount}
    days = {}
    d = d0
    while d <= d1:
        k = d.strftime("%Y-%m")
        days[k] = days.get(k, 0) + 1
        d += timedelta(days=1)
    total = sum(days.values())
    cents = int((Decimal(str(amount)) * 100).to_integral_value())
    shares = {k: (cents * n) // total for k, n in days.items()}
    leftover = cents - sum(shares.values())
    for k in shares:
        if leftover <= 0:
            break
        shares[k] += 1
        leftover -= 1
    return {k: Decimal(v) / 100 for k, v in shares.items()}
````
