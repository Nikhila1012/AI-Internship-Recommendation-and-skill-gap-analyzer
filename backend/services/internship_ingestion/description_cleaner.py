import html
import re

def clean_html_description(text: str) -> str:
    """
    Cleans raw HTML, escaped HTML, and HTML entities from job descriptions,
    returning clean, structured, readable normal content.
    Preserves section paragraphs, bullet lists (•), and natural formatting.
    """
    if not text or not isinstance(text, str):
        return ""

    # 1. Decode entities (handle double escaping like &amp;lt;p&amp;gt;)
    cleaned = html.unescape(text)
    cleaned = html.unescape(cleaned)

    # 2. Fix corrupted unicode replacement characters
    cleaned = re.sub(r'([a-zA-Z])\ufffd([a-zA-Z])', r"\1'\2", cleaned)
    cleaned = cleaned.replace('\ufffd', ' - ')

    # 3. Check for HTML tags
    if re.search(r'<[a-zA-Z/][^>]*>', cleaned):
        # Format block elements with linebreaks
        cleaned = re.sub(r'</?(?:h[1-6]|p|div|section|article|header|footer)[^>]*>', '\n\n', cleaned, flags=re.I)
        cleaned = re.sub(r'<br\s*/?>', '\n', cleaned, flags=re.I)
        cleaned = re.sub(r'<hr\s*/?>', '\n\n', cleaned, flags=re.I)
        cleaned = re.sub(r'</?(?:ul|ol)[^>]*>', '\n\n', cleaned, flags=re.I)
        cleaned = re.sub(r'<li[^>]*>', '\n• ', cleaned, flags=re.I)
        cleaned = re.sub(r'</li>', '', cleaned, flags=re.I)
        # Inline tags: strip tag keeping inner text
        cleaned = re.sub(r'</?(?:b|strong|i|em|u|span|a|code)[^>]*>', '', cleaned, flags=re.I)
        # Strip any other remaining tags
        cleaned = re.sub(r'<[^>]+>', '', cleaned)

    # 4. Final entity unescape
    cleaned = html.unescape(cleaned)

    # 5. Normalize whitespace line by line
    lines = [re.sub(r'[ \t]+', ' ', line).strip() for line in cleaned.split('\n')]
    result = '\n'.join(lines)
    result = re.sub(r'\n{3,}', '\n\n', result).strip()
    return result

def strip_html_to_plain_text(text: str) -> str:
    """
    Strips all HTML and collapses into a clean single-line plain text snippet.
    """
    cleaned = clean_html_description(text)
    return re.sub(r'\s+', ' ', cleaned).strip()
