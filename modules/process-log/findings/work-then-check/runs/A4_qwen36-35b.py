import re


def tidy(text: str) -> str:
    """Clean up plain text written by people."""
    
    # Split input on "\n"
    lines = text.split('\n')
    
    # Process lines to identify fenced blocks and clean other lines
    cleaned_lines = []
    in_fence = False
    
    for line in lines:
        stripped = line.strip()
        if not in_fence:
            if stripped.startswith('```'):
                in_fence = True
                cleaned_lines.append(line)  # Copy fence line exactly
            else:
                # Clean the line according to rules R2-R10, R12
                cleaned = _clean_line(line)
                cleaned_lines.append(cleaned)
        else:
            # Inside a fenced block
            if stripped.startswith('```'):
                in_fence = False
                cleaned_lines.append(line)  # Copy closing fence line exactly
            else:
                cleaned_lines.append(line)  # Copy content lines exactly
    
    # Now handle R3: blank lines outside fences
    # We need to identify which lines are "blank" for the purpose of R3.
    # Fence lines count as non-blank. Cleaned lines that are empty or only whitespace become blank.
    
    # Let's rebuild with blank line handling
    result_lines = []
    prev_was_blank = False
    
    for i, line in enumerate(cleaned_lines):
        # Determine if this line is "blank" for R3 purposes
        # A line is blank if it's a fence line? No: "Fence lines count as non-blank."
        # So only non-fence lines that are empty/whitespace-only are blank.
        
        # Check if original line was part of a fence block
        # We need to track which indices were in fences. Let's redo the logic more carefully.
        pass
    
    # Let me restart with a cleaner approach: process all lines, mark fence status, then handle blanks.
    
    # First pass: determine fence status for each line and clean non-fence lines
    processed = []  # list of (is_fence_line, cleaned_or_original_text)
    in_fence = False
    
    for line in lines:
        stripped = line.strip()
        if not in_fence:
            if stripped.startswith('```'):
                in_fence = True
                processed.append((True, line))
            else:
                cleaned = _clean_line(line)
                processed.append((False, cleaned))
        else:
            if stripped.startswith('```'):
                in_fence = False
                processed.append((True, line))
            else:
                processed.append((True, line))  # Still in fence, copy exactly
    
    # Second pass: handle blank lines (R3)
    # Blank lines are non-fence lines that are empty after cleaning.
    # Remove leading/trailing blank lines, and collapse runs of blank lines to one.
    
    final_lines = []
    prev_blank = False
    
    for is_fence, text in processed:
        if is_fence:
            # Fence lines are never blank for R3 purposes
            if prev_blank:
                final_lines.append('')  # Insert a blank line before the fence line
            final_lines.append(text)
            prev_blank = False
        else:
            # Check if this cleaned line is blank
            is_blank = (text == '')
            if is_blank:
                if not prev_blank:
                    final_lines.append('')
                prev_blank = True
            else:
                if prev_blank:
                    final_lines.append('')  # Insert blank line before non-blank after blanks
                final_lines.append(text)
                prev_blank = False
    
    # Remove trailing blank lines
    while final_lines and final_lines[-1] == '':
        final_lines.pop()
    
    # Remove leading blank lines
    while final_lines and final_lines[0] == '':
        final_lines.pop(0)
    
    return '\n'.join(final_lines)


def _clean_line(line: str) -> str:
    """Clean a single line according to rules R2, R5-R10, R12."""
    
    # R2: Remove leading and trailing whitespace, collapse internal spaces/tabs to single space
    text = line.strip()
    # Collapse runs of spaces and tabs into single space
    text = re.sub(r'[ \t]+', ' ', text)
    
    if not text:
        return ''
    
    # R4: Handle inline code spans first - split by backtick pairs
    # We need to process the line in segments: code spans and non-code spans.
    # Backticks pair up left to right. A last unpaired backtick is ordinary text.
    
    segments = _split_into_code_and_text(text)
    
    # Process each non-code segment with rules R5-R10, R12
    result_segments = []
    for i, (is_code, content) in enumerate(segments):
        if is_code:
            result_segments.append(content)
        else:
            cleaned = _clean_text_segment(content)
            result_segments.append(cleaned)
    
    return ''.join(result_segments)


def _split_into_code_and_text(text: str):
    """Split text into alternating code spans and non-code segments.
    
    Backticks pair up left to right. Returns list of (is_code, content).
    """
    segments = []
    i = 0
    n = len(text)
    
    while i < n:
        if text[i] == '`':
            # Find the closing backtick
            j = i + 1
            found_close = False
            while j < n:
                if text[j] == '`':
                    found_close = True
                    break
                j += 1
            
            if found_close:
                # Code span from i to j (inclusive)
                code_content = text[i:j+1]
                segments.append((True, code_content))
                i = j + 1
            else:
                # Unpaired backtick - treat as ordinary text
                # Find next backtick or end
                k = i + 1
                while k < n and text[k] != '`':
                    k += 1
                if k < n:
                    # There's another backtick, so this one is part of a pair eventually
                    # Actually, let's just collect until we find the next backtick
                    segments.append((False, text[i:k]))
                    i = k
                else:
                    segments.append((False, text[i:]))
                    break
        else:
            # Find next backtick
            j = i + 1
            while j < n and text[j] != '`':
                j += 1
            if j < n:
                segments.append((False, text[i:j]))
                i = j
            else:
                segments.append((False, text[i:]))
                break
    
    return segments


def _clean_text_segment(text: str) -> str:
    """Apply rules R5-R10 and R12 to a non-code text segment."""
    
    # R5: Remove spaces directly before , . ; : ! ?
    text = re.sub(r' +([,.;:!?\])', r'\1', text)
    
    # R6: A , ; or : directly followed by a letter gets one space after it.
    # "a,b" -> "a, b". But "3:30" and "1,000" are unchanged (digit follows).
    # So we need to add a space after , ; : if the next char is a letter and the previous char is not a digit? 
    # Actually, the rule says: directly followed by a letter. The examples show that digits prevent it.
    # Let me re-read: "A , ; or : directly followed by a letter gets one space after it"
    # "3:30" unchanged because '3' follows (digit). "1,000" unchanged because '0' follows.
    # So the condition is: the character AFTER the punctuation must be a letter.
    # But we also need to ensure there wasn't already a space? The rule says "gets one space after it".
    # Let's interpret: if , ; : is immediately followed by a letter (no space in between), insert a space.
    
    text = re.sub(r'([,;:])', lambda m: _r6_replace(m), text)
    
    # R7: A run of exactly three dots becomes ellipsis
    # But we need to be careful not to match inside words or other contexts.
    # "wait ..." -> "wait…" (R5 removed the space before ...)
    # So after R5, "... " might become "..." if there was a space before? No, R5 removes spaces BEFORE punctuation.
    # Let's just match exactly three dots not part of longer dot sequences.
    text = re.sub(r'(?<!\.)\.{3}(?!\.)', '\u2026', text)
    
    # R8: Two hyphens between two characters that are neither spaces nor hyphens, with or without spaces around them
    # become " — " (em dash with one space each side). Three or more hyphens unchanged.
    # Pattern: non-space-non-hyphen char, then optional spaces, then --, then optional spaces, then non-space-non-hyphen char
    text = re.sub(r'([^ \t-])\s*--\s*([^ \t-])', r'\1\u2014\2', text)
    
    # R9: The word "i" on its own becomes "I".
    # "On its own" means each side is start/end of text, space, or , ; : ! ? ' " —
    # We need to be careful with boundaries.
    text = re.sub(r'(?<=[\s,;:!?\u2014\'"\[(])i(?=[\s,;:!?\u2014\'"\]\)]|$)', 'I', text)
    # Also handle start/end of string
    text = re.sub(r'^i(?=\s|,|;|:|!|\?|\u2014|\'|"|\]|$)', 'I', text)
    text = re.sub(r'(?<=\s|,|;|:|!|\?|\u2014|\'|"|\[)i$', 'I', text)
    
    # R10: Repeated word immediately after one space, ignoring case.
    # "the the cat" -> "the cat". Only if separated by exactly one space.
    # We need to match a word followed by exactly one space and then the same word (case-insensitive).
    # A word is ASCII letters only, not touching a letter or apostrophe.
    text = re.sub(r'(?<![a-zA-Z\'])([a-zA-Z]+)\s+\1(?![a-zA-Z\'])', lambda m: _r10_replace(m), text)
    
    # R12: Straight double quotes become curly
    text = _r12_process(text)
    
    return text


def _r6_replace(match):
    """Helper for R6: add space after , ; : if followed by a letter."""
    punct = match.group(0)
    # We need to look ahead in the original string. This is tricky with re.sub.
    # Let's use a different approach: process character by character or use lookahead.
    return punct  # Placeholder, will handle differently


def _r10_replace(match):
    """Helper for R10: remove repeated word."""
    return match.group(1)


def _r12_process(text: str) -> str:
    """Apply R12: straight double quotes to curly quotes."""
    result = []
    i = 0
    n = len(text)
    
    while i < n:
        if text[i] == '"':
            # Determine if this is an opening or closing quote
            # Opening: at start of text, or right after a space, (, or [
            is_opening = False
            if i == 0:
                is_opening = True
            elif text[i-1] in (' ', '(', '['):
                is_opening = True
            
            if is_opening:
                result.append('\u201C')  # Left double quote
            else:
                result.append('\u201D')  # Right double quote
            i += 1
        else:
            result.append(text[i])
            i += 1
    
    return ''.join(result)


# Let me rewrite _clean_text_segment with a more careful approach for R6 and R9/R10
def _clean_text_segment_v2(text: str) -> str:
    """Apply rules R5-R10 and R12 to a non-code text segment."""
    
    # R5: Remove spaces directly before , . ; : ! ?
    text = re.sub(r' +([,.;:!?\])', r'\1', text)
    
    # R6: A , ; or : directly followed by a letter gets one space after it.
    # Use lookahead to check if next char is a letter
    text = re.sub(r'([,;:])(?=[a-zA-Z])', r'\1 ', text)
    
    # R7: Exactly three dots -> ellipsis
    text = re.sub(r'(?<!\.)\.{3}(?!\.)', '\u2026', text)
    
    # R8: Two hyphens between non-space-non-hyphen chars
    text = re.sub(r'([^ \t-])\s*--\s*([^ \t-])', r'\1\u2014\2', text)
    
    # R9: "i" on its own -> "I"
    # Boundary chars: start/end of string, space, , ; : ! ? ' " —
    boundary = r'(?:(?<=^)|(?<=[\s,;:!?\u2014\'"\[(]))|(?=\s|,|;|:|!|\?|\u2014|\'|"|\]|$))'
    # Simpler approach: use word boundaries but custom ones
    text = re.sub(r'\bi\b', lambda m: _r9_replace(m), text)
    
    # R10: Repeated word
    text = re.sub(r'(?<![a-zA-Z\'])([a-zA-Z]+)\s+\1(?![a-zA-Z\'])', lambda m: m.group(1), text, flags=re.IGNORECASE)
    
    # R12: Double quotes
    text = _r12_process(text)
    
    return text


def _r9_replace(match):
    """Replace standalone 'i' with 'I'."""
    start = match.start()
    end = match.end()
    text = match.string
    
    # Check left boundary
    if start > 0:
        prev_char = text[start - 1]
        if prev_char not in (' ', ',', ';', ':', '!', '?', "'", '"', '\u2014', '[', '('):
            return match.group(0)
    
    # Check right boundary
    if end < len(text):
        next_char = text[end]
        if next_char not in (' ', ',', ';', ':', '!', '?', "'", '"', '\u2014', ']', ')'):
            return match.group(0)
    
    return 'I'


# Let me consolidate and fix the implementation properly.
def tidy(text: str) -> str:
    """Clean up plain text written by people."""
    
    # Split input on "\n"
    lines = text.split('\n')
    
    # First pass: determine fence status for each line and clean non-fence lines
    processed = []  # list of (is_fence_line, cleaned_or_original_text)
    in_fence = False
    
    for line in lines:
        stripped = line.strip()
        if not in_fence:
            if stripped.startswith('```'):
                in_fence = True
                processed.append((True, line))
            else:
                cleaned = _clean_line(line)
                processed.append((False, cleaned))
        else:
            if stripped.startswith('```'):
                in_fence = False
                processed.append((True, line))
            else:
                processed.append((True, line))  # Still in fence, copy exactly
    
    # Second pass: handle blank lines (R3)
    final_lines = []
    prev_blank = False
    
    for is_fence, txt in processed:
        if is_fence:
            # Fence lines are never blank for R3 purposes
            if prev_blank:
                final_lines.append('')  # Insert a blank line before the fence line
            final_lines.append(txt)
            prev_blank = False
        else:
            # Check if this cleaned line is blank
            is_blank = (txt == '')
            if is_blank:
                if not prev_blank:
                    final_lines.append('')
                prev_blank = True
            else:
                if prev_blank:
                    final_lines.append('')  # Insert blank line before non-blank after blanks
                final_lines.append(txt)
                prev_blank = False
    
    # Remove trailing blank lines
    while final_lines and final_lines[-1] == '':
        final_lines.pop()
    
    # Remove leading blank lines
    while final_lines and final_lines[0] == '':
        final_lines.pop(0)
    
    return '\n'.join(final_lines)


def _clean_line(line: str) -> str:
    """Clean a single line according to rules R2, R5-R10, R12."""
    
    # R2: Remove leading and trailing whitespace, collapse internal spaces/tabs to single space
    text = line.strip()
    text = re.sub(r'[ \t]+', ' ', text)
    
    if not text:
        return ''
    
    # R4: Handle inline code spans first - split by backtick pairs
    segments = _split_into_code_and_text(text)
    
    # Process each non-code segment with rules R5-R10, R12
    result_segments = []
    for is_code, content in segments:
        if is_code:
            result_segments.append(content)
        else:
            cleaned = _clean_text_segment_v2(content)
            result_segments.append(cleaned)
    
    return ''.join(result_segments)


def _split_into_code_and_text(text: str):
    """Split text into alternating code spans and non-code segments."""
    segments = []
    i = 0
    n = len(text)
    
    while i < n:
        if text[i] == '`':
            # Find the closing backtick
            j = i + 1
            found_close = False
            while j < n:
                if text[j] == '`':
                    found_close = True
                    break
                j += 1
            
            if found_close:
                code_content = text[i:j+1]
                segments.append((True, code_content))
                i = j + 1
            else:
                # Unpaired backtick - collect until next backtick or end
                k = i + 1
                while k < n and text[k] != '`':
                    k += 1
                if k < n:
                    segments.append((False, text[i:k]))
                    i = k
                else:
                    segments.append((False, text[i:]))
                    break
        else:
            # Find next backtick
            j = i + 1
            while j < n and text[j] != '`':
                j += 1
            if j < n:
                segments.append((False, text[i:j]))
                i = j
            else:
                segments.append((False, text[i:]))
                break
    
    return segments


def _clean_text_segment_v2(text: str) -> str:
    """Apply rules R5-R10 and R12 to a non-code text segment."""
    
    # R5: Remove spaces directly before , . ; : ! ?
    text = re.sub(r' +([,.;:!?\])', r'\1', text)
    
    # R6: A , ; or : directly followed by a letter gets one space after it.
    text = re.sub(r'([,;:])(?=[a-zA-Z])', r'\1 ', text)
    
    # R7: Exactly three dots -> ellipsis
    text = re.sub(r'(?<!\.)\.{3}(?!\.)', '\u2026', text)
    
    # R8: Two hyphens between non-space-non-hyphen chars
    text = re.sub(r'([^ \t-])\s*--\s*([^ \t-])', r'\1\u2014\2', text)
    
    # R9: "i" on its own -> "I"
    text = re.sub(r'\bi\b', _r9_replace, text)
    
    # R10: Repeated word (case-insensitive), separated by exactly one space
    text = re.sub(r'(?<![a-zA-Z\'])([a-zA-Z]+)\s+\1(?![a-zA-Z\'])', lambda m: m.group(1), text, flags=re.IGNORECASE)
    
    # R12: Double quotes
    text = _r12_process(text)
    
    return text


def _r9_replace(match):
    """Replace standalone 'i' with 'I'."""
    start = match.start()
    end = match.end()
    txt = match.string
    
    # Check left boundary
    if start > 0:
        prev_char = txt[start - 1]
        if prev_char not in (' ', ',', ';', ':', '!', '?', "'", '"', '\u2014', '[', '('):
            return match.group(0)
    
    # Check right boundary
    if end < len(txt):
        next_char = txt[end]
        if next_char not in (' ', ',', ';', ':', '!', '?', "'", '"', '\u2014', ']', ')'):
            return match.group(0)
    
    return 'I'


def _r12_process(text: str) -> str:
    """Apply R12: straight double quotes to curly quotes."""
    result = []
    i = 0
    n = len(text)
    
    while i < n:
        if text[i] == '"':
            is_opening = False
            if i == 0:
                is_opening = True
            elif text[i-1] in (' ', '(', '['):
                is_opening = True
            
            if is_opening:
                result.append('\u201C')
            else:
                result.append('\u201D')
            i += 1
        else:
            result.append(text[i])
            i += 1
    
    return ''.join(result)
