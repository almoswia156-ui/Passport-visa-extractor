import pytesseract
from utils import extract_all_dates

LANG_MAP = {
    "passport_default": "eng+ara+rus+fra+spa+chi_sim",
    "visa_iraq": "eng+ara"
}
PSM_MODES = [6, 11, 12]

def run_multi_ocr(image_variants, lang_key="passport_default"):
    results = []
    lang = LANG_MAP[lang_key]
    for variant_name, image in image_variants.items():
        for psm in PSM_MODES:
            config = f'--oem 3 --psm {psm}'
            try:
                text = pytesseract.image_to_string(image, lang=lang, config=config)
                results.append({"variant": variant_name, "psm": psm, "text": text.strip(), "score": len(text.strip())})
            except Exception as e:
                results.append({"variant": variant_name, "psm": psm, "text": "", "score": 0, "error": str(e)})
    results.sort(key=lambda x: x["score"], reverse=True)
    return results

def score_ocr_text(text: str) -> int:
    if not text:
        return 0
    score = 0
    lines = [x for x in text.splitlines() if x.strip()]
    score += min(len(text) // 40, 15)
    score += min(len(lines), 10)
    lowered = text.lower()
    if "p<" in lowered:
        score += 15
    if "passport" in lowered:
        score += 8
    for kw in ["iraq", "republic of iraq", "entry visa", "evisa", "العراق", "جمهورية العراق"]:
        if kw in lowered:
            score += 6
    dates = extract_all_dates(text)
    score += min(len(dates) * 4, 12)
    return score
