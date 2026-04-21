from preprocessing import generate_variants
from ocr_engine import run_multi_ocr, score_ocr_text
from extract_passport import extract_passport_fields
from extract_iraqi_visa import extract_iraqi_visa_fields
from auto_correct import auto_correct_raw_text, post_correct_fields
from learning_engine import apply_learning
from utils import normalize_text, clean_lines

def detect_document_type_from_text(text: str) -> dict:
    t = normalize_text(text).lower()
    passport_keywords = ["passport", "p<", "surname", "given name", "nationality", "جواز", "رقم الجواز", "passport no", "document no"]
    iraqi_visa_keywords = ["iraq", "republic of iraq", "entry visa", "evisa", "العراق", "جمهورية العراق", "سمة الدخول", "تأشيرة"]
    passport_hits = sum(1 for k in passport_keywords if k in t)
    visa_hits = sum(1 for k in iraqi_visa_keywords if k in t)
    if passport_hits > visa_hits and passport_hits >= 2:
        return {"document_type": "passport", "passport_hits": passport_hits, "visa_hits": visa_hits}
    if visa_hits > passport_hits and visa_hits >= 2:
        return {"document_type": "iraqi_visa_new", "passport_hits": passport_hits, "visa_hits": visa_hits}
    if "p<" in t or "<<<<<<<<" in t:
        return {"document_type": "passport", "passport_hits": passport_hits + 2, "visa_hits": visa_hits}
    return {"document_type": "unknown", "passport_hits": passport_hits, "visa_hits": visa_hits}

def compute_confidence(fields: dict, document_type: str) -> tuple[int, str]:
    score = 0
    if document_type == "passport":
        weights = {"full_name": 20, "passport_number": 20, "nationality": 10, "birth_date": 15, "expiry_date": 15, "sex": 5, "surname": 5, "given_names": 5}
    elif document_type == "iraqi_visa_new":
        weights = {"visa_number": 20, "full_name": 20, "passport_number": 20, "nationality": 10, "issue_date": 10, "expiry_date": 10, "entry_type": 5, "duration": 5}
    else:
        weights = {}
    for key, weight in weights.items():
        if fields.get(key):
            score += weight
    score = min(score, 100)
    if score >= 75:
        level = "high"
    elif score >= 45:
        level = "medium"
    else:
        level = "low"
    return score, level

def process_single_ocr_result(ocr_item: dict) -> dict:
    raw_text = ocr_item.get("text", "") or ""
    corrected_text = auto_correct_raw_text(raw_text)
    detection = detect_document_type_from_text(corrected_text)

    passport_result = post_correct_fields(extract_passport_fields(corrected_text), "passport")
    passport_result = apply_learning(passport_result)

    visa_result = post_correct_fields(extract_iraqi_visa_fields(corrected_text), "iraqi_visa_new")

    passport_score, passport_level = compute_confidence(passport_result, "passport")
    visa_score, visa_level = compute_confidence(visa_result, "iraqi_visa_new")

    return {
        "variant": ocr_item.get("variant"),
        "psm": ocr_item.get("psm"),
        "raw_text": raw_text,
        "corrected_text": corrected_text,
        "ocr_quality_score": score_ocr_text(corrected_text),
        "detected_document_type": detection["document_type"],
        "detection_meta": detection,
        "passport_result": passport_result,
        "passport_confidence_score": passport_score,
        "passport_confidence_level": passport_level,
        "visa_result": visa_result,
        "visa_confidence_score": visa_score,
        "visa_confidence_level": visa_level
    }

def choose_best_final_result(processed_results: list[dict]) -> dict:
    best = None
    best_total = -1
    for item in processed_results:
        detected_type = item["detected_document_type"]
        ocr_quality = item["ocr_quality_score"]
        if detected_type == "passport":
            structured_score = item["passport_confidence_score"]
            fields = item["passport_result"]
            doc_type = "passport"
        elif detected_type == "iraqi_visa_new":
            structured_score = item["visa_confidence_score"]
            fields = item["visa_result"]
            doc_type = "iraqi_visa_new"
        else:
            if item["passport_confidence_score"] >= item["visa_confidence_score"]:
                structured_score = item["passport_confidence_score"]
                fields = item["passport_result"]
                doc_type = "passport"
            else:
                structured_score = item["visa_confidence_score"]
                fields = item["visa_result"]
                doc_type = "iraqi_visa_new"
        total_score = structured_score + ocr_quality
        if total_score > best_total:
            best_total = total_score
            best = {
                "document_type": doc_type,
                "confidence_score": structured_score,
                "confidence_level": "high" if structured_score >= 75 else "medium" if structured_score >= 45 else "low",
                "source_variant": item["variant"],
                "source_psm": item["psm"],
                "fields": fields,
                "raw_text": item["raw_text"],
                "corrected_text": item["corrected_text"],
                "raw_lines": clean_lines(item["corrected_text"]),
                "debug": {
                    "ocr_quality_score": ocr_quality,
                    "structured_score": structured_score,
                    "detected_document_type": detected_type,
                    "document_votes": item["detection_meta"]
                }
            }
    return best

def run_document_pipeline(image_path: str, document_hint: str | None = None) -> dict:
    variants = generate_variants(image_path)
    lang_key = "visa_iraq" if document_hint == "iraqi_visa_new" else "passport_default"
    ocr_results = run_multi_ocr(variants, lang_key=lang_key)
    processed_results = [process_single_ocr_result(item) for item in ocr_results]
    final_result = choose_best_final_result(processed_results)
    final_result["debug"]["ocr_attempts"] = [
        {
            "variant": x["variant"],
            "psm": x["psm"],
            "ocr_quality_score": x["ocr_quality_score"],
            "detected_document_type": x["detected_document_type"],
            "passport_confidence_score": x["passport_confidence_score"],
            "visa_confidence_score": x["visa_confidence_score"]
        }
        for x in processed_results
    ]
    return final_result
