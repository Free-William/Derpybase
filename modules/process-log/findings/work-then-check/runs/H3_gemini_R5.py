from typing import Sequence


def compare_prerelease_lengths(pre_a: Sequence[str], pre_b: Sequence[str]) -> int:
    """R5: Compare pre-release identifier lists by length when shared prefixes match.

    Given two non-empty pre-release identifier sequences whose shared prefix
    identifiers have already compared equal (per R2-R4), the sequence with more
    identifiers has higher precedence:
      - returns -1 if len(pre_a) < len(pre_b)
      - returns  1 if len(pre_a) > len(pre_b)
      - returns  0 if len(pre_a) == len(pre_b)
    """
    len_a = len(pre_a)
    len_b = len(pre_b)
    if len_a < len_b:
        return -1
    if len_a > len_b:
        return 1
    return 0
