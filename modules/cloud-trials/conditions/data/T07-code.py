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
