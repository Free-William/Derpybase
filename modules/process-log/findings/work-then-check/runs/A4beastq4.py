import re

def tidy(text: str) -> str:
    lines = text.split('\n')

    def process_line(line):
        # Handle inline code spans first to protect them from other rules
        # We will reconstruct the line by processing non-code parts and inserting code parts back

        # Find all code spans (backticks included)
        # A code span is a sequence of characters between backticks, including the backticks themselves
        # Backticks pair up left to right; an unpaired backtick is ordinary text

        # Strategy: split by code spans, process the gaps, then rejoin with original code spans
        # But we need to handle nested or overlapping? The problem says "pair up left to right", so no nesting.

        # Let's find all matches of `...`
        # We'll use a regex that captures backtick-delimited text

        # Pattern: backticks followed by any characters until the next backtick
        # But we need to be careful about the boundaries for R5-R12

        # Approach:
        # 1. Identify all code spans and their positions.
        # 2. Split the line into segments: [text, code, text, code, ...]
        # 3. Process each text segment with R5-R10, R12 (but not R11 which is paragraph-level)
        # 4. Rejoin

        # Find all backtick spans
        # We need to handle the case where there are no backticks

        code_spans = []
        i = 0
        while i < len(line):
            if line[i] == '`':
                start = i
                i += 1
                end = i
                while end < len(line) and line[end] != '`':
                    end += 1
                code_spans.append((start, end + 1)) # end+1 is the index after the closing backtick
                i = end + 1
            else:
                i += 1

        # Split line into parts based on code spans
        # parts will be a list of (is_code, text)
        parts = []
        current_start = 0
        for start, end in code_spans:
            if start > current_start:
                parts.append((False, line[current_start:start]))
            parts.append((True, line[start:end]))
            current_start = end

        if current_start < len(line):
            parts.append((False, line[current_start:]))

        # Process non-code parts with R5-R10 and R12
        processed_parts = []
        for is_code, text in parts:
            if is_code:
                processed_parts.append(text)
            else:
                # Apply R5-R10 and R12 to this text piece
                # Note: R11 is paragraph-level, so we don't apply it here.

                # R4 says rules R5-R12 never change or look inside code spans.
                # So we only process the non-code parts.

                # R5: Spaces directly before , . ; : ! ? are removed
                # "wait , what ?" -> "wait, what?"
                # We need to remove space if followed by one of these punctuation marks

                # R6: A , ; or : directly followed by a letter gets one space after it
                # "a,b" -> "a, b". But "3:30" unchanged.

                # R7: Run of exactly three dots becomes ellipsis
                # "wait ..." -> "wait…" (R5 removed the space first)

                # R8: Two hyphens between two characters that are neither spaces nor hyphens, with or without spaces around them, become " — "
                # "a--b", "a -- b" and "a --b" all become "a — b". Three or more hyphens unchanged.

                # R9: The word "i" on its own becomes "I".
                # "On its own" means each side is the start or end of the text piece, a space, or one of , ; : ! ? ' " —
                # "i'm" -> "I'm", but "i.e." and "pi" are unchanged.

                # R10: A word (ASCII letters only, not touching a letter or apostrophe) immediately repeated after one space, ignoring case, loses the repeat.
                # "the the cat" -> "the cat", "The the" -> "The", "the the the" -> "the". "that that's" unchanged.

                # R12: Straight double quotes become curly
                # a " at the start of its text piece or right after a space, ( or [ becomes “; every other " becomes ”

                processed_text = text

                # Apply R5 first: remove space before , . ; : ! ?
                # But wait, R6 says if comma is followed by letter, add space.
                # Order matters? The problem lists R5 to R12. Usually order of application matters.
                # Let's assume sequential application as listed.

                # R5: remove space before , . ; : ! ?
                # We can use regex: \s+([,.;:!?) -> but only one space? "run of spaces"?
                # "Spaces directly before" implies any run of spaces? Or just one?
                # Example: "wait , what ?" -> "wait, what?"
                # If we have "a  , b", should it be "a, b"? Yes.
                processed_text = re.sub(r'\s+([,.;:!?)', r'\1', processed_text)

                # R6: A , ; or : directly followed by a letter gets one space after it
                # But only if the next char is a letter (ASCII).
                # "a,b" -> "a, b". "3:30" unchanged.
                # We need to check if the character immediately after is an ASCII letter.
                # Regex: ([,:;])\s*(\w) -> but \w includes underscore and digits? No, we want only letters.
                # Actually, R6 says "directly followed by a letter". So no space in between?
                # "a,b" -> "a, b". There is no space in input.
                # So: ([,:;])([a-zA-Z]) -> add space between them.
                processed_text = re.sub(r'([,:;])([a-zA-Z])', r'\1 \2', processed_text)

                # R7: Run of exactly three dots becomes ellipsis
                # "wait ..." -> "wait…" (R5 removed the space).
                # So we look for ... and replace with …
                # But only if it's exactly three.
                processed_text = re.sub(r'\.{3}', '…', processed_text)

                # R8: Two hyphens between two characters that are neither spaces nor hyphens, with or without spaces around them, become " — "
                # "a--b", "a -- b" and "a --b" all become "a — b". Three or more hyphens unchanged.
                # This is tricky. We need to match a pattern like: char1 -- char2 where char1 and char2 are not space or hyphen.
                # And there can be spaces around the --.
                # Pattern: (\S|[^ \-]) -- ([^ \-]\S) -> but this might be complex.
                # Let's think of the structure:
                # It could be "a--b", "a -- b", "a --b".
                # The core is "--" surrounded by non-space, non-hyphen characters on both sides.
                # But what if there are multiple spaces? "a   --   b"?
                # The rule says "with or without spaces around them".
                # So we can have: (non-space-non-hyphen) + (spaces?) + "--" + (spaces?) + (non-space-non-hyphen)
                # But the result is always " — " with exactly one space each side.
                # So we replace the whole match with " — ".
                # The characters on the outside must not be spaces or hyphens.
                # Let's try: (\S[^ \-]*\S|--) -- ([^ \-]\S) -> no.
                # Better: capture the left char, then optional spaces, then --, then optional spaces, then right char.
                # But the left char must not be space or hyphen. Same for right.
                # Regex: (\S)(\s*--\s*)(\S) -> but this allows the outer chars to be anything non-space?
                # Wait, "neither spaces nor hyphens". So \S is enough? No, \S includes hyphen.
                # We need [^ \-].
                # Pattern: ([^ \-])(\s*--\s*)([^ \-]) -> replace with " — "
                # But what if there are more than two hyphens? "a---b" should be unchanged.
                # Our pattern requires exactly "--". So "---" won't match because it's not "--" surrounded by non-hyphen on both sides?
                # Actually, in "a---b", we have "a" then "--" then "-" then "b". The middle part is "--" but the right side of the first "--" is "-", which is a hyphen.
                # So it won't match. Correct.
                processed_text = re.sub(r'([^ \-])(\s*--\s*)([^ \-])', r'\1 — \3', processed_text)

                # R9: The word "i" on its own becomes "I".
                # "On its own" means each side is the start or end of the text piece, a space, or one of , ; : ! ? ' " —
                # So we look for "i" surrounded by these delimiters.
                # Delimiters: start/end of string, space, comma, semicolon, colon, exclamation, question, single quote, double quote, em dash.
                # We need to replace "i" with "I" if it is bounded by these.
                # But note: "i'm" -> "I'm". Here ' is a delimiter. So "i" followed by ' is okay?
                # Wait, "i'm" means the word is "i" and then apostrophe. The rule says "each side is ... or one of ...".
                # So if we have " i ", it becomes " I ".
                # If we have " i'm ", does it become " I'm "?
                # The rule says "the word 'i' on its own". In "i'm", the word is "i" followed by apostrophe.
                # But the example says "i'm" -> "I'm". So yes, if bounded by delimiters.
                # What about "i.e."? Here "i" is followed by "." which is a delimiter. And preceded by start of string or space?
                # If it's at start: "i.e." -> "I.e."? But the example says unchanged.
                # Why? Because "i.e." is an abbreviation. The rule says "word (ASCII letters only, not touching a letter or apostrophe)".
                # Wait, R9 doesn't say "word". It says "the word 'i' on its own".
                # But the example "i.e." unchanged suggests that "i" is not considered "on its own" if followed by "."?
                # Or maybe because "i.e." is a single token?
                # Let's re-read: "each side is the start or end of the text piece, a space, or one of , ; : ! ? ' " —".
                # In "i.e.", the first char is 'i'. The next char is '.'. '.' is in the delimiter list.
                # So why unchanged?
                # Maybe because "i" is not considered a word by itself?
                # Or maybe the rule implies that the delimiter must be adjacent to the "i", but if there's a dot, it's part of the token?
                # Actually, the example says "i.e." and "pi" are unchanged.
                # "pi" is not "i". So "pi" is fine.
                # "i.e.": here we have "i" followed by ".". '.' is a delimiter.
                # Perhaps the rule requires that the "i" is surrounded by delimiters, but if it's at the start and followed by '.', is that allowed?
                # The example says unchanged. So maybe the condition is stricter?
                # Or maybe "i.e." is treated as a single unit?
                # Let's look at the delimiter list again: , ; : ! ? ' " —
                # '.' is NOT in the delimiter list!
                # Ah, I missed that. The list does not include dot.
                # So "i.e." -> 'i' followed by '.', and '.' is not a delimiter. So it doesn't match.
                # What about " i "? 'i' surrounded by spaces. Space is in the list. So it matches.
                # What about " i, "? 'i' followed by ','. ',' is in the list. Preceded by space. Matches.
                # So we need to find "i" such that:
                # - preceded by start of text or a delimiter from { , ; : ! ? ' " — } or space
                # - followed by end of text or a delimiter from { , ; : ! ? ' " — } or space
                # But wait, the list includes space? "a space, or one of ...". Yes.
                # So we can use regex to match "i" with optional delimiters around it.
                # Pattern: (?<=[^ \-]|^)(i)(?=[^ \-]|$) -> but this is for boundaries.
                # We need to ensure the characters immediately adjacent are in the allowed set.
                # Allowed adjacent chars: start, end, space, comma, semicolon, colon, exclamation, question, single quote, double quote, em dash.
                # Let's define a regex that matches "i" if the char before is in allowed or it's start, and char after is in allowed or it's end.
                # But we need to be careful not to match inside words like "this".
                # Actually, the rule says "the word 'i' on its own".
                # So we are looking for the substring "i" that is bounded by delimiters.
                # We can use a regex that captures the context.
                # Pattern: (^|[\s,:;!?'"—])(i)([\s,:;!?'"—]|$)
                # But this might match multiple times? No, we replace "i" with "I".
                # However, we need to make sure we don't match "i" that is part of a larger word like "this".
                # The regex above ensures that the characters immediately adjacent are delimiters.
                # But what if we have " i"? Preceded by space, followed by nothing (end). Matches.
                # What about "i "? Preceded by nothing (start), followed by space. Matches.
                # What about " i, "? Preceded by space, followed by comma. Matches.
                # What about "i.e."? Preceded by start, followed by '.'. '.' is not in the allowed set. So no match. Correct.
                # What about "pi"? Preceded by 'p' (not allowed), followed by nothing. No match. Correct.
                # What about "I'm"? We are looking for lowercase "i". "I" is already uppercase.
                # What about "i'm"? Preceded by start, followed by '.'. '.' is not in the set?
                # Wait, the set includes single quote ' and double quote ". But not apostrophe?
                # The problem says: ", ; : ! ? ' " —". It lists single quote. Does it list apostrophe?
                # Usually apostrophe is different from single quote in ASCII.
                # In Python, "'" is single quote (apostrophe).
                # So if the input is "i'm", the char after 'i' is "'". Which is in the set.
                # So "i'm" should match? The example says "i'm" -> "I'm". Yes.
                # So we need to include apostrophe in the allowed set?
                # The problem statement lists: ", ; : ! ? ' " —". This includes single quote.
                # In ASCII, single quote is 39, which is used for apostrophe.
                # So yes, it matches.

                # But wait, what if we have "i" followed by a space and then another word?
                # " i ". Matches.
                # What if we have "i" followed by a comma? "i,". Matches.

                # One issue: overlapping matches? No, "i" is one char.
                # But what if we have "ii"?
                # First "i": preceded by start, followed by 'i'. 'i' is not in the set. So no match for first "i".
                # Second "i": preceded by 'i', followed by end. No match.
                # So "ii" remains "ii". Correct? The rule says "the word 'i' on its own".
                # "ii" is not a single word "i".

                # Another issue: what if we have " i i "? Two separate "i"s. Both should become "I".
                # Our regex will match both.

                # Regex construction:
                # We want to match "i" if the character before is in {start, space, , ; : ! ? ' " —}
                # and the character after is in {end, space, , ; : ! ? ' " —}.
                # But we need to handle the boundaries carefully.
                # Let's use a lookahead/lookbehind.
                # Lookbehind: (^|[\s,:;!?'"—])
                # Lookahead: ([\s,:;!?'"—]|$)
                # But this might match "i" if it is part of a larger word?
                # No, because the lookbehind/lookahead check the immediate character.
                # If we have "this", 'h' is not in the
