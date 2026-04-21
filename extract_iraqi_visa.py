import re
from utils import normalize_text, clean_lines, find_value_after_label, COUNTRY_ALIASES, extract_date_from_value, DATE_PATTERNS, normalize_date

VISA_FIELD_LABELS = {
    "visa_number": ["visa no", "visa number", "entry visa no", "visa #", "رقم التأشيرة", "رقم الفيزا", "سمة الدخول", "رقم السمة", "reference no", "application no", "ref no"],
    "full_name": ["name", "full name", "applicant name", "traveller name", "اسم", "الاسم", "اسم المسافر", "اسم مقدم الطلب"],
    "passport_number": ["passport no", "passport number", "document no", "رقم الجواز", "رقم السفر", "رقم الوثيقة"],
    "nationality": ["nationality", "citizenship", "الجنسية"],
    "issue_date": ["date of issue", "issue date", "issued on", "تاريخ الاصدار", "تاريخ الإصدار", "تاريخ المنح"],
    "expiry_date": ["expiry date", "date of expiry", "valid until", "valid to", "تاريخ الانتهاء", "انتهاء", "صالح لغاية", "غاية"],
    "entry_type": ["single entry", "multiple entry", "entry type", "دخول مرة واحدة", "دخول متعدد", "نوع الدخول", "عدد الدخول"],
    "duration": ["duration", "مدة الاقامة", "مدة الإقامة", "stay", "period of stay"]
}

PASSPORT_NUMBER_PATTERNS = [
    r"\b[A-Z]{1,3}\d{5,9}\b",
    r"\b\d{7,9}\b",
    r"\b[A-Z0-9]{6,12}\b",
]
VISA_NUMBER_PATTERNS = [
    r"\b[A-Z]{0,3}\d{5,12}\b",
    r"\b\d{6,12}\b",
    r"\b[A-Z0-9]{6,15}\b",
]

def extract_passport_number_from_text(lines: list[str]) -> str | None:
    raw = find_value_after_label(lines, VISA_FIELD_LABELS["passport_number"])
    if raw:
        raw = raw.upper()
        for pattern in PASSPORT_NUMBER_PATTERNS:
            m = re.search(pattern, raw)
            if m:
                return m.group(0)
    joined = "\n".join(lines).upper()
    candidates = []
    for pattern in PASSPORT_NUMBER_PATTERNS:
        for m in re.finditer(pattern, joined):
            value = m.group(0)
            if len(value) >= 6 and not value.isalpha():
                candidates.append(value)
    candidates = sorted(set(candidates), key=lambda x: (-len(x), x))
    return candidates[0] if candidates else None

def extract_visa_number(lines: list[str], passport_number: str | None = None) -> str | None:
    raw = find_value_after_label(lines, VISA_FIELD_LABELS["visa_number"])
    if raw:
        upper = raw.upper()
        for pattern in VISA_NUMBER_PATTERNS:
            m = re.search(pattern, upper)
            if m:
                value = m.group(0)
                if value != passport_number:
                    return value
    joined = "\n".join(lines).upper()
    candidates = []
    for pattern in VISA_NUMBER_PATTERNS:
        for m in re.finditer(pattern, joined):
            value = m.group(0)
            if passport_number and value == passport_number:
                continue
            candidates.append(value)
    candidates = sorted(set(candidates), key=lambda x: (abs(len(x)-9), -len(x)))
    return candidates[0] if candidates else None

def is_probable_name_line(line: str) -> bool:
    if len(line.strip()) < 3:
        return False
    if sum(ch.isdigit() for ch in line) > 2:
        return False
    alpha = sum(ch.isalpha() for ch in line)
    return alpha >= max(4, len(line) // 2)

def extract_full_name(lines: list[str]) -> str | None:
    raw = find_value_after_label(lines, VISA_FIELD_LABELS["full_name"])
    if raw and is_probable_name_line(raw):
        return raw.strip()
    candidates = []
    blocked = ["visa", "passport", "nationality", "issue", "expiry", "duration", "رقم", "الجنسية", "تاريخ", "الانتهاء", "الإصدار", "الدخول"]
    for line in lines:
        lower = line.lower()
        if is_probable_name_line(line) and not any(b in lower for b in blocked):
            candidates.append(line.strip())
    candidates = sorted(candidates, key=lambda x: (-len(x.split()), -len(x)))
    return candidates[0] if candidates else None

def extract_nationality(lines: list[str]) -> str | None:
    raw = find_value_after_label(lines, VISA_FIELD_LABELS["nationality"])
    if raw:
        upper = raw.upper()
        for k, v in COUNTRY_ALIASES.items():
            if k in upper or k in raw:
                return v
        return raw.strip()
    text = " ".join(lines).upper()
    for k, v in COUNTRY_ALIASES.items():
        if k in text:
            return v
    return None

def extract_entry_type(lines: list[str]) -> str | None:
    raw = find_value_after_label(lines, VISA_FIELD_LABELS["entry_type"])
    if raw:
        r = raw.lower()
        if "single" in r or "مرة واحدة" in raw:
            return "single"
        if "multiple" in r or "متعدد" in raw:
            return "multiple"
        return raw.strip()
    text = " ".join(lines).lower()
    if "single entry" in text or "دخول مرة واحدة" in text:
        return "single"
    if "multiple entry" in text or "دخول متعدد" in text:
        return "multiple"
    return None

def extract_duration(lines: list[str]) -> str | None:
    raw = find_value_after_label(lines, VISA_FIELD_LABELS["duration"])
    if raw:
        return raw.strip()
    text = " ".join(lines)
    m = re.search(r"\b(\d{1,3})\s*(day|days|يوم|يوماً|يوما)\b", text, flags=re.IGNORECASE)
    if m:
        return m.group(0)
    return None

def extract_issue_and_expiry(lines: list[str]) -> tuple[str | None, str | None]:
    issue_raw = find_value_after_label(lines, VISA_FIELD_LABELS["issue_date"])
    expiry_raw = find_value_after_label(lines, VISA_FIELD_LABELS["expiry_date"])
    issue_date = extract_date_from_value(issue_raw) if issue_raw else None
    expiry_date = extract_date_from_value(expiry_raw) if expiry_raw else None
    if issue_date or expiry_date:
        return issue_date, expiry_date
    text = "\n".join(lines)
    found = []
    for pattern in DATE_PATTERNS:
        for m in re.findall(pattern, text):
            norm = normalize_date(m)
            if norm and norm not in found:
                found.append(norm)
    if not found:
        return None, None
    found = sorted(found)
    issue_date = found[0] if found else None
    expiry_date = found[-1] if len(found) > 1 else None
    return issue_date, expiry_date

def detect_iraqi_visa_document(lines: list[str]) -> bool:
    text = " ".join(lines).lower()
    keywords = ["iraq", "republic of iraq", "entry visa", "evisa", "العراق", "جمهورية العراق", "سمة الدخول", "تأشيرة"]
    hits = sum(1 for k in keywords if k in text)
    return hits >= 2

def extract_iraqi_visa_fields(raw_text: str) -> dict:
    text = normalize_text(raw_text)
    lines = clean_lines(text)
    passport_number = extract_passport_number_from_text(lines)
    visa_number = extract_visa_number(lines, passport_number=passport_number)
    full_name = extract_full_name(lines)
    nationality = extract_nationality(lines)
    issue_date, expiry_date = extract_issue_and_expiry(lines)
    entry_type = extract_entry_type(lines)
    duration = extract_duration(lines)
    return {
        "document_type": "iraqi_visa_new",
        "is_iraqi_visa_like": detect_iraqi_visa_document(lines),
        "visa_number": visa_number,
        "full_name": full_name,
        "passport_number": passport_number,
        "nationality": nationality,
        "issue_date": issue_date,
        "expiry_date": expiry_date,
        "entry_type": entry_type,
        "duration": duration,
        "raw_lines": lines
    }
