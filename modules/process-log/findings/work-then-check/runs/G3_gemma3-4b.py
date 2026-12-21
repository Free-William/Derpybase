# compare_versions.py

# compare_versions.py

# R1. A version is MAJOR.MINOR.PATCH, three non-negative integers compared numerically in that order: "1.10.0" > "1.9.0".
# R2. An optional pre-release follows a hyphen, made of dot-separated identifiers: "1.0.0-alpha.1". A version with a pre-release is lower than the same version without one: "1.0.0-alpha" < "1.0.0".
# R3. Pre-release identifiers are compared one by one from left to right; identifiers made only of digits are compared numerically: "1.0.0-alpha.2" < "1.0.0-alpha.10".
# R4. Identifiers with letters or hyphens are compared lexically in ASCII order, and a numeric identifier always has lower precedence than an alphanumeric one: "1.0.0-1" < "1.0.0-alpha", "1.0.0-alpha.1" < "1.0.0-alpha.beta".
# R5. If all shared identifiers are equal, the version with more pre-release identifiers is greater: "1.0.0-alpha" < "1.0.0-alpha.1".
# R6. Optional build metadata follows a plus sign ("1.0.0+build.5", "1.0.0-rc.1+exp.sha.5114f85") and is ignored for precedence: "1.0.0+a" and "1.0.0+b" compare equal (0).
# R7. Invalid versions raise ValueError: missing parts ("1.0"), leading zeros in MAJOR/MINOR/PATCH or in numeric pre-release identifiers ("01.0.0", "1.0.0-01"), empty identifiers ("1.0.0-alpha..1", "1.0.0-", "1.0.0+"), characters other than ASCII letters, digits and hyphen in identifiers ("1.0.0-al_pha"), surrounding whitespace.
# R8. Hyphens are allowed inside pre-release and build identifiers: "1.0.0-x-y-z.--" is valid, and "1.0.0-x-y" > "1.0.0-x".

def compare_versions(a: str, b: str) -> int:
    """
    Compares two Semantic Versioning version strings and returns -1 if a < b,
    0 if they have equal precedence, and 1 if a > b.
    """
    try:
        a_list = [int(x) for x in a.split('.')]
        b_list = [int(x) for x in b.split('.')]
    except ValueError:
        raise ValueError("Invalid version format")

    pre_a = None
    pre_b = None

    i = 0
    while i < len(a_list) and i < len(b_list):
        if '-' in a_list[i]:
            pre_a = a_list[i]
            a_list[i] = 0
        if '-' in b_list[i]:
            pre_b = b_list[i]
            b_list[i] = 0
        i += 1

    a_val = a_list[0] if a_list else 0
    b_val = b_list[0] if b_list else 0

    if a_val < b_val:
        return -1
    elif a_val > b_val:
        return 1

    if pre_a is not None and pre_b is not None:
        if pre_a < pre_b:
            return -1
        elif pre_a > pre_b:
            return 1
    elif pre_a is not None:
        return -1
    elif pre_b is not None:
        return 1

    return 0
