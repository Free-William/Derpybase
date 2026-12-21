import re

def tidy(text: str) -> str:
    # Fenced blocks
    text = re.sub(r'```(.*?)```', lambda m: m.group(1), text, flags=re.DOTALL)

    # Remove leading and trailing whitespace and replace multiple spaces with one
    text = re.sub(r'\s+', ' ', text)

    # Blank lines outside fences
    text = re.sub(r'\n\n+', '\n', text)
    text = text.strip()

    # Inline code
    text = re.sub(r'`(.*?)`', r'`\1`', text)

    # Remove spaces directly before punctuation
    text = re.sub(r'(\s+)([,.;:!?\'])', r'\2', text)

    # Add space after , ; or : if followed by a letter
    text = re.sub(r'([,.;:](?=\w))', r'\1 ', text)

    # Replace three dots with ellipsis
    text = re.sub(r'...(?!\w)', '…', text)

    # Replace two hyphens with em dash
    text = re.sub(r'--(?=\w)', '—', text)

    # Capitalize sentence starts
    text = re.sub(r'(?<!\w)([a-z])', lambda m: m.group(1).upper(), text)

    # Replace "i" on its own with "I"
    text = re.sub(r'\bi\b', 'I', text)

    # Remove repeated words
    text = re.sub(r'\b(\w+)\s+\1\b', r'\1', text, flags=re.IGNORECASE)

    return text
