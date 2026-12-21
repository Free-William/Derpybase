import re

def tidy(text: str) -> str:
    """
    Cleans up plain text written by people.
    """
    lines = text.splitlines()
    cleaned_lines = []
    in_fence = False
    fence_lines = []

    for i, line in enumerate(lines):
        line = line.strip()
        if line.startswith("```"):
            in_fence = True
            fence_lines.append((i, line))
            cleaned_lines.append(line)
        elif in_fence:
            fence_lines.append((i, line))
            cleaned_lines.append(line)
        else:
            # R2: Remove whitespace and normalize spaces
            line = re.sub(r'\s+', ' ', line)
            line = line.strip()
            if line:
                cleaned_lines.append(line)

    # R3: Handle blank lines outside fences
    final_lines = []
    for i, line in enumerate(cleaned_lines):
        if line:
            final_lines.append(line)
    
    # R12: Straight double quotes become curly
    curly_lines = []
    for line in final_lines:
        curly_lines.append(re.sub(r'"', '“', line))
        curly_lines.append(re.sub(r'”', '”', line))

    # R11: Capitalize sentence starts
    capitalized_lines = []
    for i, line in enumerate(curly_lines):
        if i == 0 and line and line[0].islower() and (i == 0 or (i > 0 and (cleaned_lines[i-1] == "" or cleaned_lines[i-1].startswith("```")))):
            capitalized_lines.append(line.capitalize())
        elif i > 0 and (cleaned_lines[i-1] == "" or cleaned_lines[i-1].startswith("```")) and line and line[0].islower():
            capitalized_lines.append(line.capitalize())
        else:
            capitalized_lines.append(line)

    # R5, R6, R7, R8, R9, R10
    final_result = []
    for line in capitalized_lines:
        line = re.sub(r'\s[,.;?!]', ' ', line)
        line = re.sub(r'[,;:]\s+[a-zA-Z]', r'\1 ', line)
        line = re.sub(r'\.{3,}', '…', line)
        line = re.sub(r'--+\s+', ' — ', line)
        line = re.sub(r'i', 'I', line)
        line = re.sub(r'(\w)\s+\1', r'\1', line)
        final_result.append(line)

    # Remove leading/trailing blank lines
    final_result = [line for line in final_result if line]

    return "\n".join(final_result)
