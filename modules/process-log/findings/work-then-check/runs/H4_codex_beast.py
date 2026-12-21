def fenced_lines(text: str):
    """Yield (original line, protected) pairs, including both fence markers."""
    inside = False
    for line in text.split("\n"):
        marker = line.strip().startswith("```")
        yield line, inside or marker
        if marker:
            inside = not inside

import re


def r2(line: str) -> str:
    """Normalize whitespace on a line outside fenced blocks."""
    return re.sub(r"[ \t]+", " ", line)

def collapse_blank_lines(lines):
    """Take (line, protected) pairs, with fence markers and contents protected."""
    result = []
    pending_blank = False
    for line, protected in lines:
        if not protected and not line.strip():
            pending_blank = bool(result)
            continue
        if pending_blank:
            result.append(("", False))
            pending_blank = False
        result.append((line, protected))
    return result

def split_inline_code(line: str) -> list[tuple[bool, str]]:
    """Return (is_code, text) pairs, retaining empty plain pieces at boundaries."""
    pieces = []
    start = 0
    while True:
        left = line.find("`", start)
        if left == -1:
            break
        right = line.find("`", left + 1)
        if right == -1:
            break
        pieces.append((False, line[start:left]))
        pieces.append((True, line[left:right + 1]))
        start = right + 1
    pieces.append((False, line[start:]))
    return pieces

def r5(text: str) -> str:
    import re

    return re.sub(r" +(?=[,.;:!?])", "", text)

def r6(text: str) -> str:
    return "".join(
        " " + char if i and text[i - 1] in ",;:" and char.isalpha() else char
        for i, char in enumerate(text)
    )

def r7(text: str) -> str:
    import re

    return re.sub(r"(?<!\.)\.{3}(?!\.)", "…", text)

def r8(piece: str) -> str:
    import re

    return re.sub(r"(?<=[^ -]) *-- *(?=[^ -])", " — ", piece)

def r9(piece: str) -> str:
    boundaries = " ,;:!?'\"—"
    return "".join(
        "I" if (
            char == "i"
            and (index == 0 or piece[index - 1] in boundaries)
            and (index + 1 == len(piece) or piece[index + 1] in boundaries)
        ) else char
        for index, char in enumerate(piece)
    )

def r10(text: str) -> str:
    import re

    pieces = []
    cursor = 0
    previous = None
    previous_end = -1
    for match in re.finditer(r"[A-Za-z]+", text):
        start, end = match.span()
        if start and (text[start - 1].isalpha() or text[start - 1] == "'"):
            continue
        if end < len(text) and (text[end].isalpha() or text[end] == "'"):
            continue
        word = match.group().lower()
        if word == previous and text[previous_end:start] == " ":
            pieces.append(text[cursor:previous_end])
            cursor = end
        previous = word
        previous_end = end
    pieces.append(text[cursor:])
    return "".join(pieces)

def capitalize_sentences(line: str, sentence_start: bool) -> tuple[str, bool]:
    """Capitalize a cleaned line and return whether the next line starts a sentence."""
    import re

    pieces = re.split(r"(`[^`]*`)", line)
    next_start = False
    for index in range(0, len(pieces), 2):
        piece = pieces[index]
        chars = list(piece)
        if index == 0 and sentence_start and piece and "a" <= piece[0] <= "z":
            chars[0] = piece[0].upper()

        # Match abbreviations before changing the case of any sentence starts.
        exceptions = {
            match.end() - 1
            for match in re.finditer(r"\b(?:e\.g|i\.e|etc|vs|Dr|Mr|Ms)\.", piece)
        }
        for end in re.finditer(r"[.!?](?= |$)", piece):
            if end.start() in exceptions:
                continue
            if end.end() == len(piece):
                next_start = index == len(pieces) - 1
            else:
                start = end.end() + 1
                if start < len(piece) and "a" <= piece[start] <= "z":
                    chars[start] = piece[start].upper()
        pieces[index] = "".join(chars)

    return "".join(pieces), next_start

def r12(piece: str) -> str:
    return "".join(
        char if char != '"' else "“" if i == 0 or piece[i - 1] in " ([" else "”"
        for i, char in enumerate(piece)
    )


def tidy(text: str) -> str:
    output = []
    start = True
    for raw, protected in collapse_blank_lines(fenced_lines(text)):
        if protected or not raw:
            output.append(raw)
            start = True
            continue
        pieces = []
        for code, part in split_inline_code(raw.strip()):
            if not code:
                for step in (r2, r5, r6, r7, r8, r9, r10, r12):
                    part = step(part)
            pieces.append(part)
        line, start = capitalize_sentences(''.join(pieces), start)
        output.append(line)
    return '\n'.join(output)
