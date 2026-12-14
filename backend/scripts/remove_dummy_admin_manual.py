import sys
import os
import json
from bson import ObjectId

sys.path.insert(0, os.path.abspath('backend'))
from database.mongodb import internships_collection

backup_path = os.path.abspath("backend/database/backups/admin_manual_dummy_backup_20261014.json")
if not os.path.exists(backup_path):
    raise FileNotFoundError(f"Backup file not found at {backup_path}. Aborting removal!")

with open(backup_path, "r", encoding="utf-8") as f:
    backed_up_records = json.load(f)

dummy_ids = [ObjectId(r["_id"]) for r in backed_up_records]
print(f"Loaded {len(dummy_ids)} dummy IDs from backup.")

initial_count = internships_collection.count_documents({})
print(f"Initial internships count in DB: {initial_count}")

# Remove ONLY the exact matching dummy IDs
result = internships_collection.delete_many({"_id": {"$in": dummy_ids}})
print(f"Deleted {result.deleted_count} dummy records.")

post_count = internships_collection.count_documents({})
print(f"Post-removal count: {post_count}")

assert initial_count - post_count == result.deleted_count == 9, "Mismatch in deleted count!"
print("Safely removed the 9 dummy records. All other records are preserved.")
