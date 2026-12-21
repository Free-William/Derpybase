def compare_versions(a: str, b: str) -> int:
    """
    Compare two Semantic Versioning 2.0.0 version strings.
    
    Returns:
        -1 if a < b
         0 if a == b
         1 if a > b
    
    A version is MAJOR.MINOR.PATCH, three non-negative integers compared numerically in that order.
    """
    # Validate and parse both versions
    a_parsed = _parse_version(a)
    b_parsed = _parse_version(b)
    
    a_base, a_pre = a_parsed
    b_base, b_pre = b_parsed
    
    # Compare MAJOR.MINOR.PATCH numerically
    for i in range(3):
        a_val = int(a_base[i]) if i < len(a_base) else 0
        b_val = int(b_base[i]) if i < len(b_base) else 0
        
        if a_val < b_val:
            return -1
        elif a_val > b_val:
            return 1
    
    # Base versions are equal, compare pre-release
    return _compare_pre_release(a_pre, b_pre)


def _parse_version(version: str):
    """
    Parse and validate a version string.
    
    Returns:
        (base_parts, pre_release_string_or_None)
        
    Raises ValueError for invalid versions per R7.
    """
    # Check for surrounding whitespace
    if version != version.strip():
        raise ValueError(f"Version has surrounding whitespace: '{version}'")
    
    # Split off build metadata first (everything after '+')
    if '+' in version:
        idx = version.index('+')
        base_with_pre = version[:idx]
        build_meta = version[idx + 1:]
        # Build metadata can be empty? SemVer says it's ignored, but let's check validity.
        # Actually, "1.0.0+" is invalid per R7 (empty identifiers after +).
        if not build_meta:
            raise ValueError(f"Empty build metadata in version: '{version}'")
        # Validate build metadata identifiers: only ASCII letters, digits, hyphens
        for ident in build_meta.split('.'):
            if not ident:
                raise ValueError(f"Empty identifier in build metadata of version: '{version}'")
            if not all(c.isascii() and (c.isalnum() or c == '-') for c in ident):
                raise ValueError(f"Invalid characters in build metadata of version: '{version}'")
    else:
        base_with_pre = version
    
    # Split off pre-release (everything after '-')
    if '-' in base_with_pre:
        idx = base_with_pre.index('-')
        base_str = base_with_pre[:idx]
        pre_str = base_with_pre[idx + 1:]
        
        # Validate pre-release is not empty
        if not pre_str:
            raise ValueError(f"Empty pre-release identifier in version: '{version}'")
        
        # Validate each pre-release identifier
        for ident in pre_str.split('.'):
            if not ident:
                raise ValueError(f"Empty identifier in pre-release of version: '{version}'")
            if not all(c.isascii() and (c.isalnum() or c == '-') for c in ident):
                raise ValueError(f"Invalid characters in pre-release identifier of version: '{version}'")
            
            # Check for leading zeros in numeric identifiers
            if ident.isdigit():
                if len(ident) > 1 and ident[0] == '0':
                    raise ValueError(f"Leading zero in numeric pre-release identifier in version: '{version}'")
    else:
        base_str = base_with_pre
        pre_str = None
    
    # Validate base (MAJOR.MINOR.PATCH)
    parts = base_str.split('.')
    if len(parts) != 3:
        raise ValueError(f"Version must have exactly three parts (MAJOR.MINOR.PATCH): '{version}'")
    
    for i, part in enumerate(parts):
        if not part:
            raise ValueError(f"Empty MAJOR/MINOR/PATCH part in version: '{version}'")
        # Check that it's a valid non-negative integer (only digits)
        if not part.isdigit():
            raise ValueError(f"MAJOR/MINOR/PATCH must be non-negative integers: '{version}'")
        # Check for leading zeros
        if len(part) > 1 and part[0] == '0':
            raise ValueError(f"Leading zero in MAJOR/MINOR/PATCH in version: '{version}'")
    
    return (parts, pre_str)


def _compare_pre_release(a_pre, b_pre):
    """
    Compare two pre-release strings according to SemVer 2.0.0 rules.
    
    Rules:
    - A version with no pre-release has higher precedence than one with a pre-release.
    - If both have pre-release, compare dot-separated identifiers left to right.
    - Numeric identifiers are compared as integers.
    - Alphanumeric identifiers are compared lexically (ASCII sort order).
    - Numeric identifiers always have lower precedence than alphanumeric.
    """
    # If neither has a pre-release, they are equal
    if a_pre is None and b_pre is None:
        return 0
    
    # A version with pre-release has lower precedence than one without
    if a_pre is not None and b_pre is None:
        return -1
    if a_pre is None and b_pre is not None:
        return 1
    
    # Both have pre-release, compare identifiers
    a_ids = a_pre.split('.')
    b_ids = b_pre.split('.')
    
    for i in range(max(len(a_ids), len(b_ids))):
        # If one has fewer identifiers, the shorter one has lower precedence (R5)
        if i >= len(a_ids):
            return -1
        if i >= len(b_ids):
            return 1
        
        a_id = a_ids[i]
        b_id = b_ids[i]
        
        # Check if both are numeric (only digits)
        a_is_num = a_id.isdigit() and len(a_id) > 0
        b_is_num = b_id.isdigit() and len(b_id) > 0
        
        if a_is_num and b_is_num:
            # Compare as integers
            a_val = int(a_id)
            b_val = int(b_id)
            if a_val < b_val:
                return -1
            elif a_val > b_val:
                return 1
        elif a_is_num and not b_is_num:
            # Numeric identifiers always have lower precedence than alphanumeric
            return -1
        elif not a_is_num and b_is_num:
            return 1
        else:
            # Both are alphanumeric, compare lexically
            if a_id < b_id:
                return -1
            elif a_id > b_id:
                return 1
    
    return 0
