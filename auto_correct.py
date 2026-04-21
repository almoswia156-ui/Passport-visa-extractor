import re
import difflib

KNOWN_LABELS = [
    "PASSPORT", "PASSPORT NO", "PASSPORT NUMBER", "DOCUMENT NO",
    "SURNAME", "GIVEN NAME", "GIVEN NAMES", "NAME", "NATIONALITY",
    "DATE OF BIRTH", "BIRTH DATE", "SEX", "DATE OF EXPIRY", "EXPIRY DATE",
    "DATE OF ISSUE", "VISA", "VISA NO", "VISA NUMBER", "ENTRY VISA",
    "REPUBLIC OF IRAQ", "IRAQ", "EVISA", "FULL NAME", "APPLICANT NAME",
    "SINGLE ENTRY", "MULTIPLE ENTRY",
]

CHAR_CONFUSIONS = {
    "0": "O", "1": "I", "5": "S", "8": "B", "|": "I", "€": "C", "§": "S",
}

def normalize_spaces(text: str) -> str:
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{2,}", "\n", text)
    return text.strip()

def fix_common_confusions(text: str) -> str:
    return "".join(CHAR_CONFUSIONS.get(ch, ch) for ch in text)

def fuzzy_match_label(token: str, threshold: float = 0.78) -> str:
    token_up = token.upper().strip()
    if not token_up:
        return token
    matches = difflib.get_close_matches(token_up, KNOWN_LABELS, n=1, cutoff=threshold)
    return matches[0] if matches else token

def correct_line_labels(line: str) -> str:
    raw = line.strip()
    if not raw:
        return raw
    line_fixed = fix_common_confusions(raw)
    parts = re.split(r"(\s+|:|-|/)", line_fixed)
    corrected_parts = []
    temp_phrase = " ".join([p for p in parts if p.strip() and p not in [":", "-", "/"]]).upper()
    whole_match = difflib.get_close_matches(temp_phrase, KNOWN_LABELS, n=1, cutoff=0.82)
    if whole_match:
        return whole_match[0]
    for part in parts:
        if not part.strip() or part in [":", "-", "/"]:
            corrected_parts.append(part)
        else:
            corrected_parts.append(fuzzy_match_label(part))
    return "".join(corrected_parts)

def normalize_passport_number(value: str) -> str:
    if not value:
        return value
    value = value.upper().replace(" ", "").strip()
    value = re.sub(r"(?<=\d)O|O(?=\d)", "0", value)
    value = re.sub(r"(?<=\d)I|I(?=\d)", "1", value)
    return value

def normalize_visa_number(value: str) -> str:
    if not value:
        return value
    value = value.upper().replace(" ", "").strip()
    value = re.sub(r"(?<=\d)O|O(?=\d)", "0", value)
    value = re.sub(r"(?<=\d)I|I(?=\d)", "1", value)
    return value

def normalize_date_string(value: str) -> str:
    if not value:
        return value
    value = value.replace(".", "-").replace("/", "-")
    value = re.sub(r"[^0-9-]", "", value)
    return value

def auto_correct_raw_text(text: str) -> str:
    if not text:
        return ""
    text = normalize_spaces(text)
    corrected_lines = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if len(line) <= 40:
            corrected = correct_line_labels(line)
        else:
            corrected = fix_common_confusions(line)
        corrected_lines.append(corrected)
    return "\n".join(corrected_lines)

def post_correct_fields(fields: dict, document_type: str) -> dict:
    if not fields:
        return fields
    fixed = dict(fields)
    if document_type == "passport":
        if fixed.get("passport_number"):
            fixed["passport_number"] = normalize_passport_number(fixed["passport_number"])
        if fixed.get("birth_date"):
            fixed["birth_date"] = normalize_date_string(fixed["birth_date"])
        if fixed.get("expiry_date"):
            fixed["expiry_date"] = normalize_date_string(fixed["expiry_date"])
    elif document_type == "iraqi_visa_new":
        if fixed.get("passport_number"):
            fixed["passport_number"] = normalize_passport_number(fixed["passport_number"])
        if fixed.get("visa_number"):
            fixed["visa_number"] = normalize_visa_number(fixed["visa_number"])
        if fixed.get("issue_date"):
            fixed["issue_date"] = normalize_date_string(fixed["issue_date"])
        if fixed.get("expiry_date"):
            fixed["expiry_date"] = normalize_date_string(fixed["expiry_date"])
    return fixed
