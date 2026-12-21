from __future__ import annotations


def _parse_core(version: str) -> tuple[int, int, int]:
    """Parse a MAJOR.MINOR.PATCH version string into three non-negative integers."""
    if not isinstance(version, str):
        raise ValueError(f"Invalid version: {version!r}")
    parts = version.split(".")
    if len(parts) != 3:
        raise ValueError(f"Invalid version: {version!r}")
    numbers: list[int] = []
    for part in parts:
        if not part or not part.isascii() or not part.isdigit():
            raise ValueError(f"Invalid version: {version!r}")
        if len(part) > 1 and part[0] == "0":
            raise ValueError(f"Invalid version: {version!r}")
        numbers.append(int(part))
    return numbers[0], numbers[1], numbers[2]


def compare_versions(a: str, b: str) -> int:
    """Compare two MAJOR.MINOR.PATCH version strings numerically (R1)."""
    core_a = _parse_core(a)
    core_b = _parse_core(b)
    if core_a < core_b:
        return -1
    if core_a > core_b:
        return 1
    return 0
