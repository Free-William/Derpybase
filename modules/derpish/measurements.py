"""Validate source readings before passing them to the BI pack."""
from decimal import Decimal, InvalidOperation


def measurement(site, reading):
    """Only null denotes absence. Preserve the source decimal, including trailing zeros."""
    if reading is None:
        return {"site": site, "value": None, "present": False}
    if type(reading) in (str, int, Decimal):
        try:
            value = Decimal(reading)
        except InvalidOperation:
            pass
        else:
            if value.is_finite():
                return {"site": site, "value": value, "present": True}
    raise ValueError(f"invalid decimal reading at {site!r}: {reading!r}")
