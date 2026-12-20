def collapse_blank_lines(lines):
    """Accept (line, protected) pairs, with fence delimiters also protected."""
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
