import re


def compare_versions(a: str, b: str) -> int:
    def parse_version(version_str: str):
        # Strip surrounding whitespace
        version_str = version_str.strip()
        if not version_str:
            raise ValueError("Empty version string")

        # Split into pre-release and build metadata parts
        if '+' in version_str:
            main_part, build_part = version_str.split('+', 1)
        else:
            main_part = version_str
            build_part = None

        # Check for hyphen (pre-release) or plus (build) at the start of main_part
        if '-' in main_part:
            pre_release_part, _ = main_part.split('-', 1)
        else:
            pre_release_part = None

        # Parse MAJOR.MINOR.PATCH
        parts = pre_release_part.split('.') if pre_release_part else []
        major, minor, patch = map(int, parts[:3])

        # Validate MAJOR.MINOR.PATCH
        if len(parts) < 3:
            raise ValueError("Missing MAJOR.MINOR or PATCH")

        # Check for leading zeros in MAJOR, MINOR, PATCH
        for part in [major, minor, patch]:
            s = str(part)
            if len(s) > 1 and s[0] == '0':
                raise ValueError(f"Leading zero in {part}")

        # Parse pre-release identifiers
        pre_release_identifiers = []
        if pre_release_part:
            pre_release_parts = pre_release_part.split('.')
            for i, ident in enumerate(pre_release_parts):
                if not ident:
                    raise ValueError("Empty identifier in pre-release")

                # Check for non-ASCII characters
                if not all(c.isascii() for c in ident):
                    raise ValueError(f"Non-ASCII character in pre-release identifier {ident}")

                # Determine if numeric or alphanumeric
                is_numeric = ident.isdigit()

                # Validate leading zeros in numeric identifiers
                if is_numeric and len(ident) > 1 and ident[0] == '0':
                    raise ValueError(f"Leading zero in numeric pre-release identifier {ident}")

                pre_release_identifiers.append({
                    'value': ident,
                    'is_numeric': is_numeric
                })

        # Parse build metadata (ignored for precedence but must be valid)
        build_identifiers = []
        if build_part:
            build_parts = build_part.split('.')
            for i, ident in enumerate(build_parts):
                if not ident:
                    raise ValueError("Empty identifier in build metadata")

                # Check for non-ASCII characters
                if not all(c.isascii() for c in ident):
                    raise ValueError(f"Non-ASCII character in build identifier {ident}")

                # Build identifiers can be numeric or alphanumeric, no leading zero restriction
                is_numeric = ident.isdigit()
                build_identifiers.append({
                    'value': ident,
                    'is_numeric': is_numeric
                })

        return {
            'major': major,
            'minor': minor,
            'patch': patch,
            'pre_release': pre_release_identifiers,
            'build': build_identifiers
        }

    def compare_identifiers(id1: dict, id2: dict) -> int:
        # Numeric always has lower precedence than alphanumeric
        if id1['is_numeric'] and not id2['is_numeric']:
            return -1
        if not id1['is_numeric'] and id2['is_numeric']:
            return 1

        # Both numeric or both alphanumeric
        val1 = int(id1['value']) if id1['is_numeric'] else id1['value']
        val2 = int(id2['value']) if id2['is_numeric'] else id2['value']

        if id1['is_numeric']:
            # Compare numerically
            if val1 < val2:
                return -1
            elif val1 > val2:
                return 1
        else:
            # Compare lexically in ASCII order
            if val1 < val2:
                return -1
            elif val1 > val2:
                return 1

        return 0

    def compare_pre_release(pre1, pre2) -> int:
        # If one has no pre-release and the other does, the one without is greater
        if not pre1 and pre2:
            return 1
        if pre1 and not pre2:
            return -1

        # Compare identifiers one by one
        max_len = max(len(pre1), len(pre2))
        for i in range(max_len):
            if i >= len(pre1):
                # pre1 is shorter, so it's greater (more identifiers means lower precedence)
                return 1
            if i >= len(pre2):
                # pre2 is shorter, so it's greater
                return -1

            cmp = compare_identifiers(pre1[i], pre2[i])
            if cmp != 0:
                return cmp

        # If all shared identifiers are equal, the version with more pre-release identifiers is greater
        # But we already handled length differences above. This case means they are identical.
        return 0

    try:
        parsed_a = parse_version(a)
        parsed_b = parse_version(b)
    except ValueError as e:
        raise ValueError(str(e))

    # Compare MAJOR.MINOR.PATCH
    if parsed_a['major'] != parsed_b['major']:
        return -1 if parsed_a['major'] < parsed_b['major'] else 1
    if parsed_a['minor'] != parsed_b['minor']:
        return -1 if parsed_a['minor'] < parsed_b['minor'] else 1
    if parsed_a['patch'] != parsed_b['patch']:
        return -1 if parsed_a['patch'] < parsed_b['patch'] else 1

    # Compare pre-release
    cmp_pre = compare_pre_release(parsed_a['pre_release'], parsed_b['pre_release'])
    if cmp_pre != 0:
        return cmp_pre

    # Build metadata is ignored for precedence
    return 0
