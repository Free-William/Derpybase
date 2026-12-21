import re

def tidy(text: str) -> str:
    """
    Cleans up plain text written by people.
    Split the input on "\n"; return the cleaned lines joined with "\n" (no trailing newline).
    """
    lines = text.splitlines()
    in_fence = False
    fence_lines = []
    cleaned_lines = []
    code_spans = []
    comma_after = {}
    blank_lines = []

    for line in lines:
        line = line.strip()
        if line.startswith("```"):
            if not in_fence:
                in_fence = True
                fence_lines.append(line)
                code_spans.append([])
            else:
                in_fence = False
        elif in_fence:
            code_spans[-1].append(line)
        else:
            if line:
                # R2: Every other line has its leading and trailing whitespace removed, and each run of spaces or tabs inside it becomes one space
                line = line.replace(" +", " ").replace("\t", " ").replace("  ", " ")
                
                # R5: Spaces directly before , . ; : ! ? are removed
                line = re.sub(r"[,.;\?!\s]", "", line)
                
                # R6: A , ; or : directly followed by a letter gets one space after it
                if line.endswith(",") or line.endswith(";") or line.endswith(":"):
                    if len(line) > 0 and line[-1] in "abcdefghijklmnopqrstuvwxyz":
                        line = line[:-1] + " "
                
                cleaned_lines.append(line)
            else:
                blank_lines.append(line)

    # Handle R3: Blank lines outside fences
    cleaned_lines = [line for line in cleaned_lines if line]
    blank_lines = [line for line in blank_lines if line]

    # Combine cleaned lines and blank lines
    all_lines = cleaned_lines + blank_lines

    # Remove trailing blank lines
    while all_lines and not all_lines[-1]:
        all_lines.pop()

    # R7: A run of exactly three dots becomes the ellipsis character "…" (U+2026)
    cleaned_lines = [re.sub(r"\.{3,}", "…", line) for line in cleaned_lines]

    # R8: Two hyphens between two characters that are neither spaces nor hyphens, with or without spaces around them, become " — " (em dash U+2014 with one space each side)
    cleaned_lines = [re.sub(r"([-—])([a-zA-Z])", r" \1 \2", line) for line in cleaned_lines]
    cleaned_lines = [re.sub(r"([-—])\s([a-zA-Z])", r" \1 \2", line) for line in cleaned_lines]
    cleaned_lines = [re.sub(r"([a-zA-Z])\s([-—])", r" \1 \2", line) for line in cleaned_lines]
    cleaned_lines = [re.sub(r"([a-zA-Z])\s([-—])", r" \1 \2", line) for line in cleaned_lines]

    # R9: The word "i" on its own becomes "I". "On its own" means each side is the start or end of the text piece, a space, or one of , ; : ! ? ' " — so "i'm" -> "I'm", but "i.e." and "pi" are unchanged.
    cleaned_lines = [re.sub(r"i([.,!?']?\s|^)", "I", line) for line in cleaned_lines]
    cleaned_lines = [re.sub(r"([.,!?']?\s|$)i", "I", line) for line in cleaned_lines]

    # R10: A word (ASCII letters only, not touching a letter or apostrophe) immediately repeated after one space, ignoring case, loses the repeat: "the the cat" -> "the cat", "The the" -> "The", "the the the" -> "the". "that that's" is unchanged.
    cleaned_lines = [re.sub(r"(\w)\1\s", r"\1", line) for line in cleaned_lines]

    # R11: Sentence starts get a capital: if the character at a sentence start is a lowercase ASCII letter, make it uppercase. Sentence starts are: the first character of a paragraph (a line outside fences that comes first in the output, after a blank line, or after a fence line); the character right after ". ", "! " or "? " on the same line; and the first character of a line when the previous line, in the same paragraph, ends with . ! or ?. A "." does not end a sentence when it ends one of these words: e.g. i.e. etc. vs. Dr. Mr. Ms. (case as written). If a sentence start falls on inline code, nothing changes.
    cleaned_lines = []
    for line in cleaned_lines:
        if line:
            if line[0].islower() and 'a' <= line[0] <= 'z':
                line = line[0].upper() + line[1:]
            cleaned_lines.append(line)
        else:
            cleaned_lines.append(line)
    
    return "\n".join(cleaned_lines)
