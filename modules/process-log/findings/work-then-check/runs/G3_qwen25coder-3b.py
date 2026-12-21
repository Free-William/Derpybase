import re

def compare_versions(a: str, b: str) -> int:
    # Regular expression to match Semantic Versioning 2.0.0
    version_pattern = re.compile(r'^v?(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?$')

    # Match the version strings
    match_a = version_pattern.match(a)
    match_b = version_pattern.match(b)

    # Raise ValueError if either version string is invalid
    if not match_a or not match_b:
        raise ValueError("Invalid version string")

    # Extract version components
    major_a, minor_a, patch_a, pre_a, build_a = match_a.groups()
    major_b, minor_b, patch_b, pre_b, build_b = match_b.groups()

    # Convert components to integers
    major_a = int(major_a)
    minor_a = int(minor_a)
    patch_a = int(patch_a)
    major_b = int(major_b)
    minor_b = int(minor_b)
    patch_b = int(patch_b)

    # Compare major versions
    if major_a != major_b:
        return major_a - major_b

    # Compare minor versions
    if minor_a != minor_b:
        return minor_a - minor_b

    # Compare patch versions
    if patch_a != patch_b:
        return patch_a - patch_b

    # Compare pre-release identifiers
    if pre_a and pre_b:
        pre_a_list = pre_a.split('-')
        pre_b_list = pre_b.split('-')
        for i in range(max(len(pre_a_list), len(pre_b_list))):
            if i >= len(pre_a_list):
                return 1
            if i >= len(pre_b_list):
                return -1
            if pre_a_list[i] != pre_b_list[i]:
                return (pre_a_list[i] > pre_b_list[i]) - (pre_a_list[i] < pre_b_list[i])

    # Compare build identifiers
    if build_a and build_b:
        build_a_list = build_a.split('+')
        build_b_list = build_b.split('+')
        for i in range(max(len(build_a_list), len(build_b_list))):
            if i >= len(build_a_list):
                return 1
            if i >= len(build_b_list):
                return -1
            if build_a_list[i] != build_b_list[i]:
                return (build_a_list[i] > build_b_list[i]) - (build_a_list[i] < build_b_list[i])

    # If all components are equal, return 0
    return 0

# R8: Hyphens are allowed inside pre-release and build identifiers: "1.0.0-x-y-z.--" is valid, and "1.0.0-x-y" > "1.0.0-x".
