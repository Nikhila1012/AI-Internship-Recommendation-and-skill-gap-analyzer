import sys
import os
import json
from datetime import datetime
from bson import ObjectId

sys.path.insert(0, os.path.abspath('backend'))
from database.mongodb import internships_collection

# 1. Identify the 9 dummy records
query = {
    "title": "DevOps Engineer Intern",
    "company": "Cloud Operations Inc",
    "source.name": "ADMIN_MANUAL",
    "source_type": "manual"
}

dummy_records = list(internships_collection.find(query))
print(f"Identified {len(dummy_records)} dummy ADMIN_MANUAL records for backup.")

if len(dummy_records) != 9:
    print(f"WARNING: Expected 9 records, found {len(dummy_records)}!")

# 2. Serialize and save to backup directory
backup_dir = os.path.abspath("backend/database/backups")
os.makedirs(backup_dir, exist_ok=True)
backup_path = os.path.join(backup_dir, "admin_manual_dummy_backup_20261014.json")

# Convert ObjectIds for JSON serialization
serialized_records = []
for r in dummy_records:
    r_copy = dict(r)
    r_copy["_id"] = str(r_copy["_id"])
    serialized_records.append(r_copy)

with open(backup_path, "w", encoding="utf-8") as f:
    json.dump(serialized_records, f, indent=2, ensure_ascii=False)

print(f"Successfully backed up {len(serialized_records)} records to: {backup_path}")

# Verify file was written
if os.path.exists(backup_path) and os.path.getsize(backup_path) > 0:
    print("Backup verified successfully.")
else:
    raise RuntimeError("Backup file verification failed!")
