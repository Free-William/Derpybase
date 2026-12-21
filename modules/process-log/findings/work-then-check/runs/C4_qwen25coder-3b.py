import re

def tidy(text: str) -> str:
    # Split the text into lines
    lines = text.split('\n')
    
    # Initialize a list to hold the cleaned lines
    cleaned_lines = []
    
    # Initialize a flag to track if we are inside a fenced block
    in_fence = False
    
    # Initialize a flag to track if we are inside a blank line
    in_blank_line = False
    
    # Iterate over each line
    for line in lines:
        # Strip leading and trailing whitespace
        stripped_line = line.strip()
        
        # Check if the line is a fenced block
        if stripped_line.startswith('```'):
            # Toggle the in_fence flag
            in_fence = not in_fence
        elif in_fence:
            # If we are inside a fenced block, add the line as is
            cleaned_lines.append(line)
        else:
            # If we are not inside a fenced block, process the line
            # Remove leading and trailing whitespace
            cleaned_line = stripped_line.strip()
            # Remove any leading or trailing punctuation
            cleaned_line = re.sub(r'^[^\w\s]+|[^\w\s]+$', '', cleaned_line)
            # Remove extra spaces and tabs
            cleaned_line = re.sub(r'\s+', ' ', cleaned_line)
            # Check for inline code spans
            cleaned_line = re.sub(r'`(.*?)`', r'\1', cleaned_line)
            # Remove spaces directly before , . ; : ! ? and replace with a single space
            cleaned_line = re.sub(r'(?<!\s)([,.;:!?\s])', r' \1', cleaned_line)
            # Check for exactly three dots and replace with the ellipsis character
            cleaned_line = re.sub(r'...$', '…', cleaned_line)
            # Check for two hyphens between two characters that are neither spaces nor hyphens
            cleaned_line = re.sub(r'(?<!\s)(--)(?!\s)', ' — ', cleaned_line)
            # Check if the line is "i" on its own and replace it with "I"
            if cleaned_line == 'i':
                cleaned_line = 'I'
            # Check for a word (ASCII letters only, not touching a letter or apostrophe) immediately repeated after one space
            cleaned_line = re.sub(r'(\b\w+\b) \1', r'\1', cleaned_line, flags=re.IGNORECASE)
            # Check if the line is a sentence start and apply R11
            if cleaned_line and cleaned_line[0].islower() and cleaned_line[0] not in '.,!?':
                cleaned_line = cleaned_line[0].upper() + cleaned_line[1:]
            # Check if the line is a sentence start and apply R12
            if cleaned_line and cleaned_line[0] == '"':
                cleaned_line = '“' + cleaned_line[1:] if cleaned_line[1] != ' ' else '“' + cleaned_line[2:]
            # Add the cleaned line to the list
            cleaned_lines.append(cleaned_line)
    
    # Remove leading and trailing blank lines
    cleaned_lines = [line for line in cleaned_lines if line.strip()]
    
    # Join the cleaned lines with a newline character
    return '\n'.join(cleaned_lines)
