# R1. Fenced blocks: a line whose content, after stripping whitespace, starts with ``` opens a fenced block, and the next such line closes it.
# Fence lines and every line between them are copied exactly as they are, and no other rule touches them.
# An unclosed fence runs to the end of the text.
# R2. Every other line has its leading and trailing whitespace removed, and each run of spaces or tabs inside it becomes one space: "  a \t b  " -> "a b".
# R3. Blank lines outside fences: each run of blank lines becomes one blank line, and blank lines at the very start and very end of the output are removed. Fence lines count as non-blank.
# R4. Inline code: within a line, text between a pair of backticks, backticks included, is copied unchanged, and rules R5 to R12 never change it or look inside it. Backticks pair up left to right; a last unpaired backtick is ordinary text. Rules R5 to R10 and R12 work on each piece of text between code spans on its own.
# R5. Spaces directly before , . ; : ! ? are removed: "wait , what ?" -> "wait, what?".
# R6. A , ; or : directly followed by a letter gets one space after it: "a,b" -> "a, b". "3:30" and "1,000" are unchanged (a digit follows).
# R7. A run of exactly three dots becomes the ellipsis character "…" (U+2026): "wait ..." -> "wait…" (R5 removed the space). Runs of two or four or more dots are unchanged.
# R8. Two hyphens between two characters that are neither spaces nor hyphens, with or without spaces around them, become " — " (em dash U+2014 with one space each side): "a--b", "a -- b" and "a --b" all become "a — b". Three or more hyphens in a row are unchanged.
# R9. The word "i" on its own becomes "I". "On its own" means each side is the start or end of the text piece, a space, or one of , ; : ! ? ' " — so "i'm" -> "I'm", but "i.e." and "pi" are unchanged.
# R10. A word (ASCII letters only, not touching a letter or apostrophe) immediately repeated after one space, ignoring case, loses the repeat: "the the cat" -> "the cat", "The the" -> "The", "the the the" -> "the". "that that's" is unchanged.
# R11. Sentence starts get a capital: if the character at a sentence start is a lowercase ASCII letter, make it uppercase. Sentence starts are: the first character of a paragraph (a line outside fences that comes first in the output, after a blank line, or after a fence line); the character right after ". ", "! " or "? " on the same line; and the first character of a line when the previous line, in the same paragraph, ends with . ! or ?. A "." does not end a sentence when it ends one of these words: e.g. i.e. etc. vs. Dr. Mr. Ms. (case as written). If a sentence start falls on inline code, nothing changes. R11 applies after R5 to R10 and R12.
# R12. Straight double quotes become curly: a " at the start of its text piece or right after a space, ( or [ becomes “ (U+201C); every other " becomes ” (U+201D).

def tidy(text: str) -> str:
    """Cleans up plain text written by people.

    Split the input on "\n"; return the cleaned lines joined with "\n" (no trailing newline).
    """
    lines = text.splitlines()
    cleaned_lines = []
    in_fence = False
    blank_line_count = 0

    for i, line in enumerate(lines):
        stripped_line = line.strip()
        if stripped_line.startswith("```"):
            in_fence = not in_fence
            cleaned_lines.append(line)
            blank_line_count = 0
        elif in_fence:
            cleaned_lines.append(line)
            blank_line_count = 0
        else:
            if stripped_line == "":
                blank_line_count += 1
            else:
                # R5: Spaces directly before , . ; : ! ? are removed
                stripped_line = stripped_line.replace(" , ", ",")
                stripped_line = stripped_line.replace(" . ", ".")
                stripped_line = stripped_line.replace(" ; ", ";")
                stripped_line = stripped_line.replace(" : ", ":")
                stripped_line = stripped_line.replace(" ! ", "!")
                stripped_line = stripped_line.replace(" ? ", "?")
                stripped_line = " ".join(stripped_line.split())
                cleaned_lines.append(stripped_line)
                blank_line_count = 0
        
        # R6. A , ; or : directly followed by a letter gets one space after it
        if i > 0 and lines[i-1].strip().endswith(",") or lines[i-1].strip().endswith(";") or lines[i-1].strip().endswith(":"):
            if i < len(lines) - 1 and lines[i].strip() and lines[i].strip()[0].isalpha():
                cleaned_lines[-1] = " " + cleaned_lines[-1]
        
        # R7. A run of exactly three dots becomes the ellipsis character "…" (U+2026)
        if i > 0 and lines[i-1].strip().endswith("..."):
            cleaned_lines[-1] = "…"
        
        # R8. Two hyphens between two characters that are neither spaces nor hyphens, with or without spaces around them, become " — " (em dash U+2014 with one space each side): "a--b", "a -- b" and "a --b" all become "a — b". Three or more hyphens in a row are unchanged.
        if i > 0 and lines[i-1].strip().endswith("--") and not lines[i-1].strip().endswith("---") and not lines[i-1].strip().endswith("----\n"):
            if lines[i].strip().startswith((" ", "--")):
                cleaned_lines[-1] = " " + cleaned_lines[-1]
            elif lines[i].strip().startswith((" ", "--")):
                cleaned_lines[-1] = " " + cleaned_lines[-1]
            else:
                cleaned_lines[-1] = " — " + cleaned_lines[-1]
        

    # Remove blank lines at the start and end
    while cleaned_lines and cleaned_lines[0] == "":
        cleaned_lines.pop(0)
    while cleaned_lines and cleaned_lines[-1] == "":
        cleaned_lines.pop()

    # R10. A word (ASCII letters only, not touching a letter or apostrophe) immediately repeated after one space, ignoring case, loses the repeat: "the the cat" -> "the cat", "The the" -> "The", "the the the" -> "the". "that that's" is unchanged.
    for i in range(len(cleaned_lines) - 1):
        if cleaned_lines[i].strip().isalpha() and cleaned_lines[i].strip() == cleaned_lines[i+1].strip():
            cleaned_lines[i] = cleaned_lines[i].strip()
            
    # R11. Sentence starts get a capital: if the character at a sentence start is a lowercase ASCII letter, make it uppercase. Sentence starts are: the first character of a paragraph (a line outside fences that comes first in the output, after a blank line, or after a fence line); the character right after ". ", "! " or "? " on the same line; and the first character of a line when the previous line, in the same paragraph, ends with . ! or ?. A "." does not end a sentence when it ends one of these words: e.g. i.e. etc. vs. Dr. Mr. Ms. (case as written).
    for i in range(len(cleaned_lines)):
        if i == 0 and cleaned_lines[i][0].isalpha() and cleaned_lines[i][0].islower():
            cleaned_lines[i] = cleaned_lines[i][0].upper() + cleaned_lines[i][1:]
        elif i > 0 and cleaned_lines[i][0].isalpha() and cleaned_lines[i][0].islower() and cleaned_lines[i-1].strip().endswith((".", "!", "?", " ", "…")):
            cleaned_lines[i] = cleaned_lines[i][0].upper() + cleaned_lines[i][1:]
    
    # R12. Straight double quotes become curly: a " at the start of its text piece or right after a space, ( or [ becomes “ (U+201C); every other " becomes ” (U+201D).
    for i in range(len(cleaned_lines)):
        if cleaned_lines[i].startswith('"') or cleaned_lines[i].startswith((' ',)'['):
            cleaned_lines[i] = cleaned_lines[i].replace('"', '“')
        elif cleaned_lines[i].endswith('"') or cleaned_lines[i].endswith((' ',)'['):
            cleaned_lines[i] = cleaned_lines[i].replace('"', '”')

    return "\n".join(cleaned_lines)
