# R1: Fenced blocks: a line whose content, after stripping whitespace, starts with ``` opens a fenced block, and the next such line closes it. Fence lines and every line between them are copied exactly as they are, and no other rule touches them. An unclosed fence runs to the end of the text.
# R2: Every other line has its leading and trailing whitespace removed, and each run of spaces or tabs inside it becomes one space: "  a \t b  " -> "a b".
# R3: Blank lines outside fences: each run of blank lines becomes one blank line, and blank lines at the very start and very end of the output are removed. Fence lines count as non-blank.
# R4: Inline code: within a line, text between a pair of backticks, backticks included, is copied unchanged, and rules R5 to R12 never change it or look inside it. Backticks pair up left to right; a last unpaired backtick is ordinary text. Rules R5 to R10 and R12 work on each piece of text between code spans on its own.
# R5: Spaces directly before , . ; : ! ? are removed: "wait , what ?" -> "wait, what?".
# R6: A , ; or : directly followed by a letter gets one space after it: "a,b" -> "a, b". "3:30" and "1,000" are unchanged (a digit follows).
# R7: A run of exactly three dots becomes the ellipsis character "…" (U+2026): "wait ..." -> "wait…" (R5 removed the space). Runs of two or four or more dots are unchanged.
# R8: Two hyphens between two characters that are neither spaces nor hyphens, with or without spaces around them, become " — " (em dash U+2014 with one space each side): "a--b", "a -- b" and "a --b" all become "a — b". Three or more hyphens in a row are unchanged.
# R9: The word "i" on its own becomes "I". "On its own" means each side is the start or end of the text piece, a space, or one of , ; : ! ? ' " — so "i'm" -> "I'm", but "i.e." and "pi" are unchanged.
# R10: A word (ASCII letters only, not touching a letter or apostrophe) immediately repeated after one space, ignoring case, loses the repeat: "the the cat" -> "the cat", "The the" -> "The", "the the the" -> "the". "that that's" is unchanged.
# R11: Sentence starts get a capital: if the character at a sentence start is a lowercase ASCII letter, make it uppercase. Sentence starts are: the first character of a paragraph (a line outside fences that comes first in the output, after a blank line, or after a fence line); the character right after ". ", "! " or "? " on the same line; and the first character of a line when the previous line, in the same paragraph, ends with . ! or ?. A "." does not end a sentence when it ends one of these words: e.g. i.e. etc. vs. Dr. Mr. Ms. (case as written). If a sentence start falls on inline code, nothing changes. R11 applies after R5 to R10 and R12.
# R12: Straight double quotes become curly: a " at the start of its text piece or right after a space, ( or [ becomes “ (U+201C); every other " becomes ” (U+201D).


def tidy(text: str) -> str:
    """Clean up plain text written by people.

    Splits the input on '\\n', processes each line according to various rules,
    and returns the cleaned lines joined with '\\n' (no trailing newline).

    Rules applied (in order of priority):
    - Fenced blocks (R1): Lines within fenced code blocks are copied exactly.
    - Inline code spans (R4): Backtick-delimited inline code is preserved unchanged.
    - Other cleanup rules (R2, R5, R6, R7, R8, R9, R10, R12): Leading/trailing whitespace removed, runs of spaces/tabs collapsed to single space, spaces before punctuation removed, spaces added after , ; : when followed by a letter, runs of exactly three dots replaced with ellipsis, two hyphens between non-space/non-hyphen characters replaced with em dash, standalone "i" capitalized, and immediately repeated words (ignoring case) reduced to one instance. Straight double quotes are converted to curly quotes.
    - R11: Sentence starts get a capital if they are lowercase ASCII letters.
    - Blank line consolidation (R3): Runs of blank lines outside fences become one blank line; leading/trailing blank lines removed.

    Args:
        text: The input plain text to clean up.

    Returns:
        The cleaned text with lines joined by '\\n'.
    """
    if not text:
        return ""

    lines = text.split("\n")
    
    # First pass: determine fence status and apply R2/R4/R5/R6/R7/R8/R9/R10/R12
    processed_lines = []  # Each element is (is_fence_line, cleaned_or_raw_line)
    in_fence = False

    for line in lines:
        stripped = line.strip()

        if not in_fence and stripped.startswith("```"):
            in_fence = True
            processed_lines.append((True, line))  # fence line, raw
        elif in_fence and stripped.startswith("```"):
            in_fence = False
            processed_lines.append((True, line))  # fence line, raw
        elif in_fence:
            processed_lines.append((True, line))  # inside fence, raw
        else:
            cleaned = _clean_line(line)
            processed_lines.append((False, cleaned))  # outside fence, cleaned

    # Second pass: apply R3 - blank line consolidation
    # A line is "blank" for R3 if it's outside a fence and its cleaned version is empty.
    # Fence lines are always non-blank.
    
    # First, identify which lines are effectively blank (for R3 purposes)
    is_blank = []
    for is_fence_line, content in processed_lines:
        if is_fence_line:
            is_blank.append(False)  # fence lines count as non-blank
        else:
            # Check if the cleaned line is empty
            is_blank.append(content == "")

    # Now consolidate runs of blank lines into single blank lines
    output_segments = []  # List of (is_blank, is_fence, content)
    i = 0
    n = len(is_blank)
    
    while i < n:
        if is_blank[i]:
            j = i
            while j < n and is_blank[j]:
                j += 1
            # Consolidate to one blank line
            output_segments.append((True, False, ""))
            i = j
        else:
            # Non-blank line
            is_fence_line, content = processed_lines[i]
            output_segments.append((False, is_fence_line, content))
            i += 1
    
    # Now apply R11 to the text lines in output_segments
    # We need to identify paragraph boundaries.
    
    paragraph_started = False  # Have we seen any non-blank line in the current paragraph?
    last_line_ended_with_sentence_end = False  # Did the previous line (in the same paragraph) end with . ! or ?
    
    # We need to process each segment.
    for idx, (is_blank_seg, is_fence, content) in enumerate(output_segments):
        if is_blank_seg:
            paragraph_started = False
            last_line_ended_with_sentence_end = False
            continue
        
        if is_fence:
            # Fence lines don't trigger sentence starts, but they are part of the paragraph.
            # They reset the "previous line ended with sentence end" flag because they don't end with . ! ?
            last_line_ended_with_sentence_end = False
            continue
        
        # It's a text line.
        # Check if it's the first text line in its paragraph.
        is_first_text_in_paragraph = not paragraph_started
        
        if is_first_text_in_paragraph:
            # Sentence start at the first character of this line.
            new_content = _apply_r11_to_line(content, is_first=True, prev_ended_with_sentence_end=False)
            output_segments[idx] = (False, False, new_content)
        else:
            # Not the first text line in paragraph.
            # Check if previous line ended with sentence punctuation.
            if last_line_ended_with_sentence_end:
                # Sentence start at the first character of this line.
                new_content = _apply_r11_to_line(content, is_first=True, prev_ended_with_sentence_end=False)
                output_segments[idx] = (False, False, new_content)
            else:
                # No sentence start at the beginning of the line.
                # But there might be sentence starts within the line (after ". ", "! ", "? ").
                new_content = _apply_r11_to_line(content, is_first=False, prev_ended_with_sentence_end=False)
                output_segments[idx] = (False, False, new_content)
        
        # Update paragraph state.
        paragraph_started = True
        
        # Check if this line ends with sentence punctuation.
        stripped_content = content.rstrip()
        if stripped_content and stripped_content[-1] in '.!?':
            if _is_abbreviation_period(stripped_content):
                last_line_ended_with_sentence_end = False
            else:
                last_line_ended_with_sentence_end = True
        else:
            last_line_ended_with_sentence_end = False

    # Now build the final result, removing leading and trailing blank lines
    final_lines = []
    
    # Find first non-blank index
    start_idx = 0
    while start_idx < len(output_segments) and output_segments[start_idx][0]:
        start_idx += 1
    
    # Find last non-blank index
    end_idx = len(output_segments) - 1
    while end_idx >= 0 and output_segments[end_idx][0]:
        end_idx -= 1
    
    if start_idx > end_idx:
        return ""
    
    for idx in range(start_idx, end_idx + 1):
        is_blank_seg, is_fence, content = output_segments[idx]
        if is_blank_seg:
            final_lines.append("")
        else:
            final_lines.append(content)

    return "\n".join(final_lines)


def _is_abbreviation_period(line: str) -> bool:
    """Check if the last period in the line ends an abbreviation."""
    # Find the last period
    last_dot = line.rfind('.')
    if last_dot == -1:
        return False
    
    # Check if it's the last character
    if last_dot != len(line) - 1:
        return False
    
    # Check what precedes the period
    if last_dot == 0:
        return False
    
    prev_char = line[last_dot - 1]
    
    # If preceded by a space, it's not an abbreviation (e.g., "word .")
    if prev_char == ' ':
        return False
    
    # Check for known abbreviations
    # i.e. etc. Dr. Mr. Ms.
    # We can check the word before the period.
    # Find the start of the word before the period.
    start = last_dot - 1
    while start >= 0 and line[start].isalpha():
        start -= 1
    word = line[start + 1:last_dot]
    
    if word.lower() in ['i', 'e', 'dr', 'mr', 'ms']:
        return True
    
    return False


def _apply_r11_to_line(line: str, is_first: bool, prev_ended_with_sentence_end: bool) -> str:
    """Apply R11 to a single line of text."""
    
    # Split the line into segments of non-backtick text and backtick code spans
    parts = []  # list of (is_code, content)
    i = 0
    n = len(line)
    
    while i < n:
        if line[i] == '`':
            j = i + 1
            while j < n and line[j] != '`':
                j += 1
            
            if j < n:
                code_span = line[i:j+1]
                parts.append((True, code_span))
                i = j + 1
            else:
                parts.append((False, '`'))
                i += 1
        else:
            start = i
            while i < n and line[i] != '`':
                i += 1
            if i > start:
                parts.append((False, line[start:i]))
    
    result_parts = []
    
    # Track if we are at a sentence start within the line.
    # For is_first=True, the first character of the line (if non-code) is a sentence start.
    # For within-line, we look for ". ", "! ", "? " followed by a lowercase letter.
    
    # We need to process each non-code part and check for sentence starts.
    
    # First, handle the beginning of the line if is_first is True.
    # Find the first non-code character in the line.
    if is_first:
        # Check if the first character of the line (if non-code) is a lowercase letter.
        # We need to find the first non-code segment and check its first character.
        for idx, (is_code, content) in enumerate(parts):
            if not is_code:
                if content and content[0].islower() and content[0].isascii():
                    # Check if it's a sentence start.
                    # If prev_ended_with_sentence_end is True, then this is a sentence start.
                    # Or if is_first is True (which it is), then this is the first character of a paragraph.
                    # So yes, it's a sentence start.
                    result_parts.append(content[0].upper())
                    result_parts.append(content[1:])
                else:
                    result_parts.append(content)
                break
            else:
                result_parts.append(content)
        else:
            # All parts are code? No, that's not possible if is_first is True and we have text.
            # But if the line is all code, then no sentence start.
            pass
        
        # Now process the rest of the line for within-line sentence starts.
        # We need to track if we've seen a sentence end (". ", "! ", "? ") in the non-code parts.
        # Let's do this in a single pass over the parts.
        
        # Reset result_parts and rebuild.
        result_parts = []
        saw_sentence_end = False  # Have we seen ". ", "! ", or "? " in the current paragraph context?
        
        for idx, (is_code, content) in enumerate(parts):
            if is_code:
                result_parts.append(content)
                # Code spans don't affect sentence end detection.
                continue
            
            # Non-code part.
            # Check for within-line sentence starts.
            # We need to find all occurrences of ". ", "! ", "? " followed by a lowercase letter.
            
            new_content = []
            i = 0
            while i < len(content):
                if content[i] in '.!?':
                    # Check if followed by space and then a lowercase letter.
                    if i + 1 < len(content) and content[i+1] == ' ':
                        if i + 2 < len(content) and content[i+2].islower() and content[i+2].isascii():
                            # Check if this period is part of an abbreviation.
                            if not _is_abbreviation_period_at(content, i):
                                # Capitalize the next letter.
                                new_content.append(content[i])
                                new_content.append(' ')
                                new_content.append(content[i+2].upper())
                                i += 3
                                saw_sentence_end = True
                                continue
                            else:
                                # It's an abbreviation, so no sentence end.
                                new_content.append(content[i])
                                new_content.append(' ')
                                i += 2
                                continue
                        else:
                            new_content.append(content[i])
                            i += 1
                    else:
                        new_content.append(content[i])
                        i += 1
                else:
                    new_content.append(content[i])
                    i += 1
            
            result_parts.append(''.join(new_content))
        
        return ''.join(result_parts)
    
    else:
        # Not the first line in paragraph.
        # Check if prev_ended_with_sentence_end is True.
        if prev_ended_with_sentence_end:
            # Sentence start at the first character of this line.
            for idx, (is_code, content) in enumerate(parts):
                if not is_code:
                    if content and content[0].islower() and content[0].isascii():
                        result_parts.append(content[0].upper())
                        result_parts.append(content[1:])
                    else:
                        result_parts.append(content)
                    break
                else:
                    result_parts.append(content)
        else:
            # No sentence start at the beginning.
            for idx, (is_code, content) in enumerate(parts):
                result_parts.append(content)
        
        # Now process within-line sentence starts.
        new_result_parts = []
        saw_sentence_end = False
        
        for idx, part in enumerate(result_parts):
            is_code, content = part
            if is_code:
                new_result_parts.append(content)
                continue
            
            new_content = []
            i = 0
            while i < len(content):
                if content[i] in '.!?':
                    if i + 1 < len(content) and content[i+1] == ' ':
                        if i + 2 < len(content) and content[i+2].islower() and content[i+2].isascii():
                            if not _is_abbreviation_period_at(content, i):
                                new_content.append(content[i])
                                new_content.append(' ')
                                new_content.append(content[i+2].upper())
                                i += 3
                                saw_sentence_end = True
                                continue
                            else:
                                new_content.append(content[i])
                                new_content.append(' ')
                                i += 2
                                continue
                        else:
                            new_content.append(content[i])
                            i += 1
                    else:
                        new_content.append(content[i])
                        i += 1
                else:
                    new_content.append(content[i])
                    i += 1
            
            new_result_parts.append(''.join(new_content))
        
        return ''.join(new_result_parts)


def _is_abbreviation_period_at(line: str, pos: int) -> bool:
    """Check if the period at pos in line is part of an abbreviation."""
    # Look back to find the word before the period.
    start = pos - 1
    while start >= 0 and line[start].isalpha():
        start -= 1
    word = line[start + 1:pos]
    
    if word.lower() in ['i', 'e', 'dr', 'mr', 'ms']:
        return True
    
    return False


def _clean_line(line: str) -> str:
    """Clean a single line of text outside of fenced blocks.

    Applies R2, R4, R5, R6, R7, R8, R9, R10, and R12: strips leading/trailing whitespace, collapses runs of spaces/tabs to single space,
    preserves inline code spans (backtick-delimited content), removes spaces before punctuation, adds a space after , ; : when followed by a letter,
    replaces runs of exactly three dots with the ellipsis character, replaces two hyphens between non-space/non-hyphen characters with an em dash,
    capitalizes standalone "i", reduces immediately repeated words (ignoring case) to one instance, and converts straight double quotes to curly quotes.

    Args:
        line: The raw line to clean.

    Returns:
        The cleaned line with inline code preserved.
    """
    
    # Split the line into segments of non-backtick text and backtick code spans
    parts = []  # list of (is_code, content)
    i = 0
    n = len(line)
    
    while i < n:
        if line[i] == '`':
            # Start of potential code span
            j = i + 1
            while j < n and line[j] != '`':
                j += 1
            
            if j < n:
                # Found closing backtick
                code_span = line[i:j+1]
                parts.append((True, code_span))
                i = j + 1
            else:
                # No closing backtick found, treat this backtick as ordinary text
                parts.append((False, '`'))
                i += 1
        else:
            # Collect non-backtick characters until next backtick or end
            start = i
            while i < n and line[i] != '`':
                i += 1
            if i > start:
                parts.append((False, line[start:i]))
    
    # Now clean each non-code segment according to R2, R5, R6, R7, R8, R9, R10, and R12
    cleaned_parts = []
    for is_code, content in parts:
        if is_code:
            cleaned_parts.append(content)
        else:
            cleaned_parts.append(_clean_text_piece(content))
    
    return ''.join(cleaned_parts)


def _clean_text_piece(text: str) -> str:
    """Clean a text piece (outside of inline code) according to R2, R5, R6, R7, R8, R9, R10, and R12."""
    
    # R2: Strip leading/trailing whitespace and collapse runs of spaces/tabs to single space
    text = text.strip()
    import re
    text = re.sub(r'[ \t]+', ' ', text)
    
    if not text:
        return text
    
    # R12: Straight double quotes become curly
    # We need to process the text and replace " with “ or ” based on context.
    # A " at the start of its text piece or right after a space, ( or [ becomes “
    # Every other " becomes ”
    
    new_text = []
    i = 0
    n = len(text)
    
    while i < n:
        if text[i] == '"':
            # Check context
            is_opening = False
            
            # Is it at the start of the text piece?
            if i == 0:
                is_opening = True
            else:
                prev_char = text[i-1]
                if prev_char in (' ', '(', '['):
                    is_opening = True
            
            if is_opening:
                new_text.append('“')
            else:
                new_text.append('”')
            i += 1
        else:
            new_text.append(text[i])
            i += 1
    
    text = ''.join(new_text)
    
    # R7: A run of exactly three dots becomes the ellipsis character "…"
    # We need to be careful not to replace inside words or other contexts.
    # The rule says "A run of exactly three dots".
    # Let's use regex to find runs of exactly three dots that are not part of a longer run.
    # But we must ensure they are not adjacent to letters? No, the rule doesn't say that.
    # However, R5 removes spaces before punctuation, so "..." might be surrounded by spaces or nothing.
    # Let's replace runs of exactly three dots with ellipsis.
    # We need to match \.{3} but not \.{4} or more.
    # Using regex: (?<!\.)\.{3}(?!\.)
    text = re.sub(r'(?<!\.)\.{3}(?!\.)', '…', text)
    
    # R8: Two hyphens between two characters that are neither spaces nor hyphens, with or without spaces around them, become " — "
    # Pattern: (\S)-{2}(\S) where the chars are not spaces or hyphens.
    # Actually, the rule says "between two characters that are neither spaces nor hyphens".
    # So we look for (char1)--(char2) where char1 and char2 are not space/hyphen.
    # And there can be spaces around the hyphens? "with or without spaces around them".
    # This means the pattern is: (\S)\s*--\s*(\S) where \S is not a space or hyphen.
    # But we must ensure it's exactly two hyphens, not three or more.
    # Let's use regex: (?<=[^\s-])\s*--\s*(?=[^\s-])
    # And replace with " — ".
    text = re.sub(r'(?<=[^\s-])\s*--\s*(?=[^\s-])', ' — ', text)
    
    # R5: Spaces directly before , . ; : ! ? are removed
    text = re.sub(r'\s+([,.;:!?\u2014])', r'\1', text)
    
    # R6: A , ; or : directly followed by a letter gets one space after it
    # "a,b" -> "a, b". But "3:30" is unchanged.
    # So we need to check if the character after the punctuation is a letter.
    text = re.sub(r'([,;:])\s*([a-zA-Z])', r'\1 \2', text)
    
    # R9: The word "i" on its own becomes "I".
    # "On its own" means each side is the start or end of the text piece, a space, or one of , ; : ! ? ' " —
    # We can use regex with lookbehind and lookahead.
    # Pattern: (?<=[\s,.;:!?'"\u2014]|^)\bi\b(?=[\s,.;:!?'"\u2014]|$)
    # But we need to be careful with word boundaries.
    text = re.sub(r'(?<=[\s,.;:!?\u2019\u201D\u201C\u2014\'\" ]|^)\bi\b(?=[\s,.;:!?\u2019\u201D\u201C\u2014\'\" ]|$)', 'I', text)
    # Note: \b might not work perfectly with unicode punctuation. Let's use explicit lookbehind/ahead.
    # Actually, let's do it manually to be safe.
    
    # R10: A word (ASCII letters only, not touching a letter or apostrophe) immediately repeated after one space, ignoring case, loses the repeat.
    # "the the cat" -> "the cat".
    # We need to find patterns like (\b[a-zA-Z]+\b)\s+\1\b where the match is case-insensitive.
    # But we must ensure it's not part of a larger word.
    # Let's use regex with case-insensitive flag and backreference.
    text = re.sub(r'\b([a-zA-Z]+)\s+\1\b', lambda m: m.group(1), text, flags=re.IGNORECASE)
    
    return text
