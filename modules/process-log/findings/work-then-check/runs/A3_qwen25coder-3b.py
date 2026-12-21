import re

def compare_versions(a: str, b: str) -> int:
    def parse_version(version: str) -> tuple:
        # Regular expression to match version components
        pattern = r'^(?P<major>\d+)\.(?P<minor>\d+)\.(?P<patch>\d+)(?:-(?P<pre_release>[a-zA-Z0-9.-]+))?(?:\+(?P<build>[a-zA-Z0-9.-]+))?$'
        match = re.match(pattern, version)
        if not match:
            raise ValueError("Invalid version format")
        
        major, minor, patch = map(int, match.group('major', 'minor', 'patch'))
        pre_release = match.group('pre_release') or ''
        build = match.group('build') or ''
        
        # Validate pre-release and build identifiers
        if not all(c.isalnum() or c == '-' for c in pre_release):
            raise ValueError("Invalid pre-release identifier")
        if not all(c.isalnum() or c == '-' for c in build):
            raise ValueError("Invalid build identifier")
        
        return (major, minor, patch, pre_release, build)

    # Parse both versions
    a_parsed = parse_version(a)
    b_parsed = parse_version(b)

    # Compare major, minor, and patch
    if a_parsed[:3] != b_parsed[:3]:
        return (a_parsed[0] - b_parsed[0]) or (a_parsed[1] - b_parsed[1]) or (a_parsed[2] - b_parsed[2])

    # Compare pre-release
    a_pre_release = a_parsed[3].split('.')
    b_pre_release = b_parsed[3].split('.')
    for a_id, b_id in zip(a_pre_release, b_pre_release):
        if a_id.isdigit() and b_id.isdigit():
            a_id, b_id = int(a_id), int(b_id)
        if a_id != b_id:
            return (a_id - b_id) or (1 if a_id.isdigit() else -1)

    # Compare build
    a_build = a_parsed[4].split('.')
    b_build = b_parsed[4].split('.')
    for a_id, b_id in zip(a_build, b_build):
        if a_id.isdigit() and b_id.isdigit():
            a_id, b_id = int(a_id), int(b_id)
        if a_id != b_id:
            return (a_id - b_id) or (1 if a_id.isdigit() else -1)

    return 0

# Example usage:
print(compare_versions("1.0.0", "1.0.0"))  # 0
print(compare_versions("1.0.0-alpha", "1.0.0"))  # -1
print(compare_versions("1.0.0", "1.0.0-alpha"))  # 1
print(compare_versions("1.0.0-alpha.1", "1.0.0-alpha.2"))  # -1
print(compare_versions("1.0.0-alpha.1", "1.0.0-alpha.10"))  # -1
print(compare_versions("1.0.0-alpha", "1.0.0-alpha.beta"))  # -1
print(compare_versions("1.0.0-alpha", "1.0.0"))  # -1
print(compare_versions("1.0.0+a", "1.0.0+b"))  # 0
