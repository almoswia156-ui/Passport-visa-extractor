import re
from datetime import datetime

DATE_PATTERNS = [
    r"\b(\d{2}[./-]\d{2}[./-]\d{4})\b",
    r"\b(\d{4}[./-]\d{2}[./-]\d{2})\b",
    r"\b(\d{2}[./-]\d{2}[./-]\d{2})\b",
]

COUNTRY_ALIASES = {
    "CHN": "China",
    "KAZ": "Kazakhstan",
    "SDN": "Sudan",
    "EGY": "Egypt",
    "IRQ": "Iraq",
    "DZA": "Algeria",
    "PAK": "Pakistan",
    "VEN": "Venezuela",
    "CHINA": "China",
    "KAZAKHSTAN": "Kazakhstan",
    "SUDAN": "Sudan",
    "EGYPT": "Egypt",
    "IRAQ": "Iraq",
    "ALGERIA": "Algeria",
    "PAKISTAN": "Pakistan",
    "VENEZUELA": "Venezuela",
    "الصين": "China",
    "كازاخستان": "Kazakhstan",
    "السودان": "Sudan",
    "مصر": "Egypt",
    "العراق": "Iraq",
    "الجزائر": "Algeria",
    "باكستان": "Pakistan",
    "فنزويلا": "Venezuela",
}

def normalize_text(text: str) -> str:
    if not text:
        return ""
    replacements = {
        "«": "<", "»": "<", "|": "I", "§": "S", "€": "C",
        "‘": "'", "’": "'", "“": '"', "”": '"',
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{2,}", "\n", text)
    text = re.sub(r"[^\w\s:/<\-.#]", " ", text, flags=re.UNICODE)
    return text.strip()

def clean_lines(text: str) -> list[str]:
    lines = []
    for line in text.splitlines():
        line = re.sub(r"\s+", " ", line).strip()
        if len(line) >= 2:
            lines.append(line)
    return lines

def normalize_date(date_str: str) -> str | None:
    if not date_str:
        return None
    date_str = date_str.replace(".", "-").replace("/", "-").strip()
    formats = ["%d-%m-%Y", "%Y-%m-%d", "%d-%m-%y", "%y-%m-%d"]
    for fmt in formats:
        try:
            dt = datetime.strptime(date_str, fmt)
            if dt.year < 1930:
                dt = dt.replace(year=dt.year + 2000)
            return dt.strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None

def extract_all_dates(text: str) -> list[str]:
    found = []
    for pattern in DATE_PATTERNS:
        for match in re.findall(pattern, text):
            norm = normalize_date(match)
            if norm:
                found.append(norm)
    unique = []
    for d in found:
        if d not in unique:
            unique.append(d)
    return unique

def find_value_after_label(lines: list[str], labels: list[str]) -> str | None:
    lowered = [line.lower() for line in lines]
    for i, line in enumerate(lowered):
        for label in labels:
            if label in line:
                original = lines[i]
                m = re.search(rf"{re.escape(label)}\s*[:\-#]?\s*(.+)$", line, flags=re.IGNORECASE)
                if m:
                    value = original[m.start(1):].strip()
                    if value and len(value) >= 2:
                        return value
                if i + 1 < len(lines):
                    nxt = lines[i + 1].strip()
                    if nxt and len(nxt) >= 2:
                        return nxt
    return None

def extract_date_from_value(value: str) -> str | None:
    if not value:
        return None
    for pattern in DATE_PATTERNS:
        m = re.search(pattern, value)
        if m:
            return normalize_date(m.group(1))
    return normalize_date(value)
