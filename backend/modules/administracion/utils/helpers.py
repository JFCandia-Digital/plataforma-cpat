import re
from html import unescape


def strip_html(html_content: str) -> str:
    """Convierte contenido HTML en texto plano limpio."""
    text = re.sub(r"<(br|\/p|\/div)\s*\/?>", " ", html_content, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    return " ".join(unescape(text).split()).strip()
