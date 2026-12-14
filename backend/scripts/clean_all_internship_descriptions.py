import sys
import os
import re

# Add backend directory to sys.path
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from database.mongodb import internships_collection
from services.internship_ingestion.description_cleaner import clean_html_description

def clean_all_descriptions():
    all_internships = list(internships_collection.find({}))
    total = len(all_internships)
    updated_count = 0
    updated_titles = []

    print(f"Scanning {total} internships in database for HTML / escaped HTML content...")

    for item in all_internships:
        doc_id = item["_id"]
        raw_desc = item.get("description", "")
        cleaned_desc = clean_html_description(raw_desc)

        if raw_desc != cleaned_desc:
            internships_collection.update_one(
                {"_id": doc_id},
                {"$set": {"description": cleaned_desc}}
            )
            updated_count += 1
            updated_titles.append(f"{item.get('title')} ({item.get('company')})")

    print(f"Successfully cleaned {updated_count} / {total} internships.")
    for title in updated_titles:
        print(f"  - Updated: {title}")

    # Verification pass: check if any internship still has HTML tags
    remaining_html = []
    for item in internships_collection.find({}):
        desc = item.get("description", "")
        if re.search(r"<[a-zA-Z/][^>]*>", desc) or "&lt;" in desc or "&gt;" in desc:
            remaining_html.append(f"{item.get('title')} ({item.get('company')})")

    if remaining_html:
        print(f"WARNING: {len(remaining_html)} items still have HTML markers:")
        for r in remaining_html:
            print(f"  - {r}")
    else:
        print("VERIFICATION PASSED: 100% of internships now have clean normal content with 0 HTML tags!")

if __name__ == "__main__":
    clean_all_descriptions()
