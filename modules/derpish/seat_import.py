"""Read original CSV tokens for the sandbox ticketing example."""


def read_counts(source):
    """Bind only ASCII digit strings in range. Keep rejected tokens for Held."""
    def count(token):
        if isinstance(token, str) and token.isascii() and token.isdecimal():
            digits = token.lstrip("0") or "0"
            if len(digits) <= 19 and int(digits) < 2**63:
                return int(digits)
        return token

    return {field: count(source.get(field)) for field in ("size", "booked", "cancelled")}
