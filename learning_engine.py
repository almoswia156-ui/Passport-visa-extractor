import json
import os

DB_PATH = "learning_db.json"

def load_db():
    if not os.path.exists(DB_PATH):
        return {"names": {}, "passport_patterns": []}
    with open(DB_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

def save_db(db):
    with open(DB_PATH, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)

def save_feedback(original, corrected):
    db = load_db()
    if original and corrected:
        db["names"][original.lower()] = corrected
    save_db(db)

def apply_learning(field_data):
    db = load_db()
    name = field_data.get("full_name")
    if name:
        key = name.lower()
        if key in db["names"]:
            field_data["full_name"] = db["names"][key]
            field_data["corrected_by_ai"] = True
    return field_data
