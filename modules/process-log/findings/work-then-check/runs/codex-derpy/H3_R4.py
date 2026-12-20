def compare_identifier_types_or_text(left: str, right: str) -> int | None:
    """Compare validated identifiers, leaving two numeric identifiers to R3."""
    left_numeric = left.isdigit()
    right_numeric = right.isdigit()
    if left_numeric and right_numeric:
        return None
    if left_numeric != right_numeric:
        return -1 if left_numeric else 1
    return (left > right) - (left < right)
