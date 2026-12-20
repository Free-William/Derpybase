def compare_shared_identifiers(left, right, compare_other):
    """Compare the shared prefix of two validated pre-release identifier lists."""
    for a, b in zip(left, right):
        if a == b:
            continue
        if a.isdigit() and b.isdigit():
            # Valid numeric identifiers have no leading zeros.
            return -1 if (len(a), a) < (len(b), b) else 1
        return compare_other(a, b)
    return 0
