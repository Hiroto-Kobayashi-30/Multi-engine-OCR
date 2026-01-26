import re
import math

def clean_text_artifacts(text: str) -> str:
    """Clean OCR artifacts and fix common formatting issues."""
    # Remove Docling GLYPH artifacts
    text = re.sub(r"GLYPH&lt;.*?&gt;", "", text)
    # Decode HTML entities
    text = text.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    # Fix common OCR misreads
    text = re.sub(r"\bDean\s+s\s+List\b", "Dean’s List", text, flags=re.IGNORECASE)
    # Normalize spacing and line breaks
    text = re.sub(r"[ \t]{2,}", " ", text)        # collapse multiple spaces
    text = re.sub(r"\n{3,}", "\n\n", text)        # collapse >2 newlines to 2
    text = re.sub(r" +\n", "\n", text)            # remove spaces before newline
    return text.strip()

def reposition_contact_block(text: str) -> str:
    """
    Detects the main contact info block (name + phone + email [+ link]) 
    and moves it to the top of the document.
    """
    # Normalize separators and whitespace
    text = text.replace("¦", "|")
    text = re.sub(r"[ \t]{2,}", " ", text)
    
    # Split into sections based on potential headers (e.g., starting with ##)
    # or just look at lines
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    if not lines:
        return text

    contact_block = []
    contact_keywords = re.compile(
        r"(linkedin|github|email|phone|\+?\d{2,}|@|street|avenue|road|drive|lane|pvt|gmail|\.com|https?://)",
        re.IGNORECASE,
    )

    # Search for contact info at the bottom (common in Docling OCR)
    found_at_bottom = False
    for i in range(len(lines) - 1, -1, -1):
        if contact_keywords.search(lines[i]):
            contact_block.insert(0, lines[i])
            found_at_bottom = True
        elif contact_block:
            break

    if found_at_bottom and contact_block:
        remaining_lines = lines[: len(lines) - len(contact_block)]
        # Heuristic: Include name if just above contact block
        if remaining_lines and re.match(r"^[A-Z][a-z]+\s+[A-Z][a-z]+$", remaining_lines[-1]):
            contact_block.insert(0, remaining_lines.pop())
        
        rebuilt = contact_block + [""] + remaining_lines
        text = "\n".join(rebuilt)

    # Secondary check/format for specific sections
    text = re.sub(r"(?<!\n)(## )", r"\n\1", text)
    text = re.sub(r"(\.)(\s*)(?=[A-Z][a-z])", r"\1\n", text)
    text = re.sub(r"(\))\s+(?=[A-Z])", r"\1\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()

def clean_nans(obj):
    """Recursively clean NaN and Inf values for JSON serialization."""
    if isinstance(obj, float) and (math.isnan(obj) or math.isinf(obj)):
        return None
    elif isinstance(obj, dict):
        return {k: clean_nans(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [clean_nans(v) for v in obj]
    return obj
