import re

def tidy(text: str) -> str:
    """
    Cleans up plain text written by people.

    Rules:
    - R1: Fenced blocks: a line whose content, after stripping whitespace, starts with ``` opens a fenced block, and the next such line closes it. Fence lines and every line between them are copied exactly as they are, and no other rule touches them. An unclosed fence runs to the end of the text.
    - R2: Every other line has its leading and trailing whitespace removed, and each run of spaces or tabs inside it becomes one space: "  a \t b  " -> "a b".
    - R3: Blank lines outside fences: each run of blank lines becomes one blank line, and blank lines at the very start and very end of the output are removed. Fence lines count as non-blank.
    - R4: Inline code: within a line, text between a pair of backticks, backticks included, is copied unchanged, and rules R5 to R12 never change it or look inside it. Backticks pair up left to right; a last unpaired backtick is ordinary text. Rules R5 to R10 and R12 work on each piece of text between code spans on its own.
    - R5: Spaces directly before , . ; : ! ? are removed: "wait , what ?" -> "wait, what?".
    - R6: A , ; or : directly followed by a letter gets one space after it: "a,b" -> "a, b". "3:30" and "1,000" are unchanged (a digit follows).
    - R7: A run of exactly three dots becomes the ellipsis character "…" (U+2026): "wait ..." -> "wait…" (R5 removed the space). Runs of two or four or more dots are unchanged.
    - R8: Two hyphens between two characters that are neither spaces nor hyphens, with or without spaces around them, become " — " (em dash U+2014 with one space each side): "a--b", "a -- b" and "a --b" all become "a — b". Three or more hyphens in a row are unchanged.
    - R9: The word "i" on its own becomes "I". "On its own" means each side is the start or end of the text piece, a space, or one of , ; : ! ? ' " — so "i'm" -> "I'm", but "i.e." and "pi" are unchanged.
    - R10: A word (ASCII letters only, not touching a letter or apostrophe) immediately repeated after one space, ignoring case, loses the repeat: "the the cat" -> "the cat", "The the" -> "The", "the the the" -> "the". "that that's" is unchanged.
    - R11: Sentence starts get a capital: if the character at a sentence start is a lowercase ASCII letter, make it uppercase. Sentence starts are: the first character of a paragraph (a line outside fences that comes first in the output, after a blank line, or after a fence line); the character right after ". ", "! " or "? " on the same line; and the first character of a line when the previous line, in the same paragraph, ends with . ! or ?. A "." does not end a sentence when it ends one of these words: e.g. i.e. etc. vs. Dr. Mr. Ms. (case as written). If a sentence start falls on inline code, nothing changes. R11 applies after R5 to R10 and R12.
    - R12: Straight double quotes become curly: a " at the start of its text piece or right after a space, ( or [ becomes “ (U+201C); every other " becomes ” (U+201D).

    Args:
        text (str): The input plain text.

    Returns:
        str: The cleaned text with lines joined by "\n" and no trailing newline.
    """
    lines = text.split('\n')
    result_lines = []
    in_fence = False

    for line in lines:
        stripped_line = line.strip()

        # Check for fence start or end (R1)
        if stripped_line.startswith('```'):
            if not in_fence:
                # Opening fence
                in_fence = True
                result_lines.append(line)  # Copy exactly as is
            else:
                # Closing fence
                in_fence = False
                result_lines.append(line)  # Copy exactly as is
        elif in_fence:
            # Inside a fenced block, copy exactly as is (R1)
            result_lines.append(line)
        else:
            # Outside fenced blocks, apply cleaning rules

            # R4: Handle inline code spans first to determine if the line contains any code blocks.
            bt_indices = [i for i, c in enumerate(line) if c == '`']

            # Determine code spans based on left-to-right pairing
            code_spans = []
            if len(bt_indices) % 2 == 0:
                for i in range(0, len(bt_indices), 2):
                    start = bt_indices[i]
                    end = bt_indices[i+1]
                    code_spans.append((start, end))

            # Split the line into segments based on code spans
            processed_segments = []
            current_start = 0

            for start, end in code_spans:
                if current_start < start:
                    seg_text = line[current_start:start]
                    processed_segments.append(('text', seg_text))

                processed_segments.append(('code', line[start:end]))

                current_start = end + 1

            if current_start < len(line):
                seg_text = line[current_start:]
                processed_segments.append(('text', seg_text))

            # Process 'text' segments with R2, R5, R6, R7, R8, R9, and R10
            final_parts = []
            for is_code, seg_text in processed_segments:
                if is_code:
                    final_parts.append(seg_text)
                else:
                    # Apply R2: trim leading/trailing whitespace, collapse internal runs
                    cleaned = seg_text.strip()
                    cleaned = re.sub(r'[\s]+', ' ', cleaned)

                    # Apply R5: remove spaces directly before , . ; : ! ?
                    cleaned = re.sub(r' +([,.;:!?\]])', r'\1', cleaned)

                    # Apply R6: A , ; or : directly followed by a letter gets one space after it.
                    cleaned = re.sub(r'([,.;:])((?!\\d)[a-zA-Z])', r'\1 \2', cleaned)

                    # Apply R7: A run of exactly three dots becomes the ellipsis character "…" (U+2026).
                    cleaned = re.sub(r'\.{3}', '…', cleaned)

                    # Apply R8: Two hyphens between two characters that are neither spaces nor hyphens.
                    cleaned = re.sub(r'(\S)(--)(\S)', r'\1 \2 \3', cleaned)

                    # Apply R9: The word "i" on its own becomes "I".
                    if seg_text == 'i':
                        # Check boundaries in the original line
                        left_char = None
                        right_char = None

                        if current_start > 0:
                            left_char = line[current_start - 1]

                        next_idx = end + 1
                        if next_idx < len(line):
                            right_char = line[next_idx]

                        # Determine if it's "on its own"
                        # Condition: (left is start or space or punct) AND (right is end or space or punct)
                        # Punct set: , ; : ! ? ' " —
                        valid_boundary_chars = set(' \t' + ',;:!?\'"–')

                        is_left_valid = (left_char is None or left_char in valid_boundary_chars)
                        is_right_valid = (right_char is None or right_char in valid_boundary_chars)

                        if is_left_valid and is_right_valid:
                            cleaned = 'I'

                    # Apply R10: Duplicate words removal
                    # Split by single space, filter out empty strings, check for duplicates
                    parts = cleaned.split(' ')
                    if len(parts) > 1:
                        seen = set()
                        new_parts = []
                        prev_word = None
                        for p in parts:
                            if not p: continue
                            # Check if it's a valid word (ASCII letters only, not touching letter or apostrophe)
                            # The rule says "A word ... immediately repeated".
                            # We need to identify the token. Since we split by single space, each part is a candidate.
                            # However, R10 applies to the whole line logic usually, but here it's applied per segment?
                            # The prompt says "Rules R5 to R12 work on each piece of text between code spans on its own."
                            # So we apply R10 to this segment string.
                            # But wait, if the segment is "the the cat", splitting gives ["the", "the", "cat"].
                            # If the segment is "a b c", no change.
                            # We need to be careful: does "the" in "the the" count as a word? Yes.
                            # Does "that that's" count? "that" is a word, "that's" is not (contains apostrophe).
                            # So we check if p == prev_word.lower().

                            # Also need to ensure it's an ASCII letter word only.
                            # Regex for word: ^[a-zA-Z]+$
                            if re.match(r'^[a-zA-Z]+$', p):
                                lower_p = p.lower()
                                if lower_p == prev_word and len(new_parts) > 0:
                                    # Skip this one (remove the repeat)
                                    continue
                                else:
                                    new_parts.append(p)
                            # If it's not a pure ASCII letter word, keep it as is?
                            # The rule says "A word ... loses the repeat". If it's not a word, it doesn't trigger.
                            # But if we have "the the", both are words.
                            # What about "a b a"? -> "a b a".
                            # What about "The the"? -> "The the" (case insensitive match).

                            prev_word = lower_p

                    cleaned = ' '.join(new_parts)

                    final_parts.append(cleaned)

            result_line = ''.join(final_parts)
            result_lines.append(result_line)

    # R3: Blank lines outside fences...
    if not result_lines:
        return ""

    filtered = []
    prev_blank = False

    for line in result_lines:
        is_blank = (line == "")

        if is_blank:
            if not prev_blank:
                filtered.append(line)
                prev_blank = True
        else:
            filtered.append(line)
            prev_blank = False

    while filtered and filtered[0] == "":
        filtered.pop(0)

    while filtered and filtered[-1] == "":
        filtered.pop()

    # R12: Straight double quotes become curly
    # Apply this to the entire text before sentence capitalization logic,
    # but only on 'text' segments (not inside code).
    # Since we already split by code spans in the previous loop, we can apply R12 here.

    final_output_lines = []

    # Track paragraph state: is this line the start of a new paragraph?
    # A new paragraph starts if:
    # 1. It's the first line in the output.
    # 2. The previous line was blank (and we are outside fences).
    # 3. The previous line was a fence line (which counts as non-blank but ends the current block/paragraph context).

    prev_was_blank = False
    prev_was_fence = False

    for i, line in enumerate(result_lines):
        is_blank = (line == "")

        # Determine if this line starts a sentence (R11 definition)
        # Condition A: First character of a paragraph.
        # - First line of output.
        # - After a blank line (outside fences).
        # - After a fence line.

        is_paragraph_start = False

        if i == 0:
            is_paragraph_start = True
        elif prev_was_blank or prev_was_fence:
            is_paragraph_start = True

        # Condition B: Character right after ". ", "! " or "? " on the same line.
        # We need to find occurrences of these patterns in the current line,
        # ensuring we don't match inside code spans (R11 says nothing changes if it falls on inline code).

        # Condition C: First character of a line when the previous line ends with . ! or ?.
        # This is handled by checking if prev_line ended with sentence terminators.

        needs_capitalization = False

        # Check Condition A
        if is_paragraph_start:
            if len(line) > 0:
                first_char = line[0]
                if re.match(r'^[a-z]$', first_char):
                    needs_capitalization = True

        # Check Condition C (Previous line ended with sentence terminator)
        # We need to know if the previous line (in result_lines) ended with . ! or ?
        # But we must exclude cases where it ends inside a code block?
        # R11 says "If a sentence start falls on inline code, nothing changes."
        # It doesn't explicitly say "if the previous line's terminator is inside code".
        # However, logically, if the previous line ended with `...` inside code, it's not a sentence end.
        # But R11 says "A '.' does not end a sentence when it ends one of these words: e.g. i.e. etc."
        # This applies to the terminator itself.

        # Let's refine Condition C logic:
        # If prev_line ended with . ! or ?, AND that char is NOT inside a code span in prev_line,
        # THEN current line starts a sentence.

        if i > 0 and not is_blank:
            prev_line = result_lines[i-1]

            # Find the last non-code character on prev_line to check its value
            # We need to parse prev_line for code spans again (or reuse logic)
            bt_indices = [j for j, c in enumerate(prev_line) if c == '`']
            code_spans = []
            if len(bt_indices) % 2 == 0:
                for k in range(0, len(bt_indices), 2):
                    start = bt_indices[k]
                    end = bt_indices[k+1]
                    code_spans.append((start, end))

            # Find the last character index that is not inside a code span
            last_valid_idx = -1
            for idx in range(len(prev_line) - 1, -1, -1):
                if idx < len(code_spans[0][0]) or (idx >= code_spans[0][0] and idx <= code_spans[0][1]):
                    # Inside a code span?
                    # Check if idx is within any active span.
                    inside_code = False
                    for start, end in code_spans:
                        if start <= idx < end:
                            inside_code = True
                            break
                    if not inside_code:
                        last_valid_idx = idx

            if last_valid_idx != -1:
                last_char = prev_line[last_valid_idx]
                if last_char in '.!?':
                    # Check for exceptions: i.e., etc.
                    # We need to look at the word ending at last_valid_idx.
                    # Find the start of the word (ASCII letters only, not touching letter or apostrophe)
                    # Scan backwards from last_valid_idx
                    word_start = last_valid_idx
                    while word_start > 0 and prev_line[word_start-1] in ' \t':
                        word_start -= 1

                    # Check if the character before the word is a letter or apostrophe (meaning it's part of a larger word)
                    # Or check specific words like "i.e.", "etc."
                    # The rule: "A '.' does not end a sentence when it ends one of these words: e.g. i.e. etc."
                    # We need to check if the sequence ending at last_valid_idx matches these patterns.

                    # Extract the word ending at last_valid_idx
                    word = prev_line[word_start:last_valid_idx+1]

                    # Check specific exceptions
                    is_exception = False
                    if word.endswith('.'):
                        suffix = word[:-1]
                        if suffix.lower() in ['ie', 'etc']:
                            # e.g. -> ie, etc -> etc
                            # Wait, "i.e." ends with '.', "etc." ends with '.'.
                            # The rule says: "A '.' does not end a sentence when it ends one of these words: e.g. i.e. etc."
                            # So if the word is "i.e." or "etc.", it doesn't end a sentence.
                            # What about "e.g."? Yes, same logic.
                            is_exception = True

                    if not is_exception:
                        needs_capitalization = True

        # Check Condition B: Character right after ". ", "! " or "? " on the same line
        # We need to find occurrences of these patterns in the current line, excluding code spans.

        # Find all indices where a sentence terminator appears (not inside code)
        # Pattern: .\s+ | !\s+ | \?\
