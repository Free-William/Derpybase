def compare_core(a: str, b: str) -> int:
    """Compare validated MAJOR.MINOR.PATCH strings of arbitrary digit length."""
    for left, right in zip(a.split("."), b.split(".")):
        if len(left) != len(right):
            return 1 if len(left) > len(right) else -1
        if left != right:
            return 1 if left > right else -1
    return 0
