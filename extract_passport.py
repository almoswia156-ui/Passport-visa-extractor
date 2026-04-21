import re
from utils import normalize_text, clean_lines, find_value_after_label, COUNTRY_ALIASES, DATE_PATTERNS, normalize_date, extract_all_dates

FIELD_LABELS = {
    "passport_number": ["passport no", "passport number", "document no", "document number", "no. du passeport", "numero de passeport", "паспорт", "رقم الجواز", "جواز", "travel document no", "doc no"],
    "surname": ["surname", "family name", "last name", "nom", "اللقب", "surname/"],
    "given_names": ["given name", "given names", "first name", "name", "prenom", "forename", "الاسم", "الاسم الشخصي"],
    "nationality": ["nationality", "nationalite", "гражданство", "الجنسية"],
    "birth_date": ["date of birth", "birth date", "dob", "date de naissance", "تاريخ الميلاد", "الميلاد"],
    "expiry_date": ["date of expiry", "expiry date", "expiration date", "valid until", "date d'expiration", "تاريخ الانتهاء", "انتهاء", "expiry"],
    "issue_date": ["date of issue", "issue date", "date de delivrance", "تاريخ الاصدار", "تاريخ الإصدار"],
    "sex": ["sex", "gender", "sexe", "الجنس"]
}

PASSPORT_NUMBER_PATTERNS = [
    r"\b[A-Z]{1,3}\d{5,9}\b",
    r"\b\d{7,9}\b",
    r"\b[A-Z0-9]{6,12}\b",
]

def extract_passport_number(lines: list[str]) -> str | None:
    raw = find_value_after_label(lines, FIELD_LABELS["passport_number"])
    if raw:
        raw = raw.upper().strip()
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

def is_probable_name_line(line: str) -> bool:
    line_clean = line.strip()
    if len(line_clean) < 3:
        return False
    if sum(ch.isdigit() for ch in line_clean) > 2:
        return False
    alpha_chars = sum(ch.isalpha() for ch in line_clean)
    return alpha_chars >= max(4, len(line_clean) // 2)

def extract_name(lines: list[str]) -> dict:
    surname = find_value_after_label(lines, FIELD_LABELS["surname"])
    given = find_value_after_label(lines, FIELD_LABELS["given_names"])
    if surname or given:
        full = " ".join(x for x in [given, surname] if x)
        return {"surname": surname, "given_names": given, "full_name": full.strip() if full else None}
    candidates = []
    for line in lines:
        if is_probable_name_line(line):
            lower = line.lower()
            blocked = ["passport", "nationality", "birth", "expiry", "issue", "الجنسية", "تاريخ", "رقم", "document", "date"]
            if not any(b in lower for b in blocked):
                candidates.append(line.strip())
    best = sorted(candidates, key=lambda x: (-len(x.split()), -len(x)))
    full_name = best[0] if best else None
    return {"surname": None, "given_names": None, "full_name": full_name}

def extract_nationality(lines: list[str]) -> str | None:
    raw = find_value_after_label(lines, FIELD_LABELS["nationality"])
    if raw:
        upper = raw.upper().strip()
        for k, v in COUNTRY_ALIASES.items():
            if k in upper or k in raw:
                return v
        return raw
    text = " ".join(lines).upper()
    for k, v in COUNTRY_ALIASES.items():
        if k in text:
            return v
    return None

def extract_sex(lines: list[str]) -> str | None:
    raw = find_value_after_label(lines, FIELD_LABELS["sex"])
    if raw:
        raw = raw.strip().upper()
        if raw.startswith("M"):
            return "M"
        if raw.startswith("F"):
            return "F"
    text = " ".join(lines).upper()
    if re.search(r"\bSEX[:\s\-]*M\b", text):
        return "M"
    if re.search(r"\bSEX[:\s\-]*F\b", text):
        return "F"
    return None

def extract_labeled_date(lines: list[str], field_key: str) -> str | None:
    raw = find_value_after_label(lines, FIELD_LABELS[field_key])
    if not raw:
        return None
    for pattern in DATE_PATTERNS:
        m = re.search(pattern, raw)
        if m:
            return normalize_date(m.group(1))
    return normalize_date(raw)

def extract_birth_and_expiry(lines: list[str]) -> tuple[str | None, str | None]:
    birth = extract_labeled_date(lines, "birth_date")
    expiry = extract_labeled_date(lines, "expiry_date")
    if birth or expiry:
        return birth, expiry
    dates = extract_all_dates("\n".join(lines))
    if not dates:
        return None, None
    sorted_dates = sorted(dates)
    birth = sorted_dates[0] if sorted_dates else None
    expiry = sorted_dates[-1] if len(sorted_dates) > 1 else None
    return birth, expiry

def extract_passport_fields(raw_text: str) -> dict:
    text = normalize_text(raw_text)
    lines = clean_lines(text)
    name_data = extract_name(lines)
    passport_number = extract_passport_number(lines)
    nationality = extract_nationality(lines)
    sex = extract_sex(lines)
    birth_date, expiry_date = extract_birth_and_expiry(lines)
    return {
        "document_type": "passport",
        "full_name": name_data.get("full_name"),
        "surname": name_data.get("surname"),
        "given_names": name_data.get("given_names"),
        "passport_number": passport_number,
        "nationality": nationality,
        "birth_date": birth_date,
        "sex": sex,
        "expiry_date": expiry_date,
        "raw_lines": lines
    }
