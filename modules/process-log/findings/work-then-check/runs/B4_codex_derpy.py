import re


def tidy(text: str) -> str:
    lines = []
    fenced = False
    pending_blank = False
    capitalize = True
    abbreviation = re.compile(r"(?<!\w)(?:e\.g|i\.e|etc|vs|Dr|Mr|Ms)\.$")
    repeated = re.compile(
        r"(?<![^\W\d_])(?<!')([A-Za-z]+)(?: (?ai:\1)(?![^\W\d_])(?!'))+"
    )
    boundary = r"""[ ,;:!?'"—]"""

    for raw in text.split("\n"):
        line = raw.strip()
        if line.startswith("```"):
            if pending_blank:
                lines.append("")
                pending_blank = False
            lines.append(raw)
            fenced = not fenced
            capitalize = True
            continue
        if fenced:
            lines.append(raw)
            continue
        if not line:
            pending_blank = bool(lines)
            capitalize = True
            continue
        if pending_blank:
            lines.append("")
            pending_blank = False

        pieces = re.split(r"(`[^`]*`)", line)
        for index in range(0, len(pieces), 2):
            piece = re.sub(r"[ \t]+", " ", pieces[index])
            piece = re.sub(r" (?=[,.;:!?])", "", piece)
            piece = "".join(
                ch + " " if ch in ",;:" and piece[i + 1:i + 2].isalpha() else ch
                for i, ch in enumerate(piece)
            )
            piece = re.sub(r"(?<!\.)\.{3}(?!\.)", "…", piece)
            piece = re.sub(r"(?<=[^ -]) *-- *(?=[^ -])", " — ", piece)
            piece = re.sub(rf"(?<![^{boundary[1:-1]}])i(?=$|{boundary})", "I", piece)
            piece = repeated.sub(r"\1", piece)
            piece = re.sub(r'(^|[ (\[])"', r"\1“", piece).replace('"', "”")

            starts = [0] if index == 0 and capitalize else []
            for stop in re.finditer(r"[.!?] ", piece):
                if not abbreviation.search(piece, max(0, stop.start() - 3), stop.start() + 1):
                    starts.append(stop.end())
            letters = list(piece)
            for pos in starts:
                if pos < len(piece) and "a" <= piece[pos] <= "z":
                    letters[pos] = piece[pos].upper()
            pieces[index] = "".join(letters)
            if index == len(pieces) - 1:
                capitalize = piece.endswith((".", "!", "?")) and not abbreviation.search(piece)
        lines.append("".join(pieces))

    return "\n".join(lines).rstrip("\n")
