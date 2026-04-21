import argparse
import json
from pipeline import run_document_pipeline

def print_result(result: dict):
    print("=" * 60)
    print("DOCUMENT TYPE:", result["document_type"])
    print("CONFIDENCE:", result["confidence_score"], result["confidence_level"])
    print("SOURCE:", result["source_variant"], "PSM:", result["source_psm"])
    print("-" * 60)
    print(json.dumps(result["fields"], ensure_ascii=False, indent=2))
    print("-" * 60)
    print("DEBUG:")
    print(json.dumps(result["debug"], ensure_ascii=False, indent=2))

def main():
    parser = argparse.ArgumentParser(description="Local passport + Iraqi visa extractor v2")
    parser.add_argument("--image", required=True, help="Path to image file")
    parser.add_argument("--hint", choices=["passport", "iraqi_visa_new"], default=None, help="Optional document hint")
    parser.add_argument("--save-json", default=None, help="Optional path to save final JSON")
    args = parser.parse_args()
    result = run_document_pipeline(args.image, document_hint=args.hint)
    print_result(result)
    if args.save_json:
        with open(args.save_json, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"Saved JSON to: {args.save_json}")

if __name__ == "__main__":
    main()
