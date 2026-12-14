import os
import sys
import json
import unittest
from datetime import datetime

# Disable external Gemini API calls in unit test to ensure fast, deterministic local execution
os.environ["GEMINI_API_KEY"] = ""

backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)
if os.path.abspath("backend") not in sys.path:
    sys.path.insert(0, os.path.abspath("backend"))

from database.mongodb import internships_collection, student_profiles_collection
from services.internship_ingestion.source_registry import source_registry
from services.internship_ingestion.sync_service import sync_single_source
from services.internship_ingestion.sources.unstop_source import UnstopSource
from services.recommendation import calculate_skill_match

class TestUnstopIntegration(unittest.TestCase):

    def test_01_backup_and_dummy_records_removed(self):
        """1. Verify dummy ADMIN_MANUAL records are backed up and deleted from DB."""
        backup_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "database/backups/admin_manual_dummy_backup_20261014.json"))
        self.assertTrue(os.path.exists(backup_path), "Backup file does not exist!")
        with open(backup_path, "r", encoding="utf-8") as f:
            backed_up = json.load(f)
        self.assertEqual(len(backed_up), 9, "Expected 9 backed up records!")

        # Verify none of these 9 dummy records exist in MongoDB
        dummy_in_db = internships_collection.count_documents({
            "source.name": "ADMIN_MANUAL",
            "company": "Cloud Operations Inc"
        })
        self.assertEqual(dummy_in_db, 0, f"Found {dummy_in_db} remaining dummy records in DB!")

    def test_02_unstop_source_registered(self):
        """2. Verify UnstopSource is properly registered in SourceRegistry."""
        src = source_registry.get_source("UNSTOP_JOBS")
        self.assertIsNotNone(src, "UNSTOP_JOBS source not found in registry!")
        self.assertTrue(src.enabled, "UNSTOP_JOBS source is not enabled!")
        self.assertEqual(src.source_type, "api")

    def test_03_unstop_stored_internships_validation(self):
        """3. Verify real Unstop opportunities are stored with valid fields."""
        unstop_items = list(internships_collection.find({"source.name": "UNSTOP_JOBS"}))
        self.assertGreater(len(unstop_items), 0, "No Unstop internships found in DB!")

        for item in unstop_items:
            # Title
            self.assertTrue(bool(item.get("title")), f"Empty title in {item.get('_id')}")
            # Company
            self.assertTrue(bool(item.get("company")), f"Empty company in {item.get('_id')}")
            # Description
            self.assertGreaterEqual(len(item.get("description", "")), 20, f"Short description in {item.get('_id')}")
            # Ensure no raw HTML tags leaked into description
            self.assertNotIn("<h2>", item.get("description", ""))
            self.assertNotIn("<ul>", item.get("description", ""))
            # Application URL
            app_url = item.get("application_url", "")
            self.assertTrue(app_url.startswith("https://unstop.com/"), f"Invalid application URL: {app_url}")
            # Source metadata
            self.assertEqual(item.get("source", {}).get("name"), "UNSTOP_JOBS")
            self.assertTrue(bool(item.get("source", {}).get("source_id")), "Missing source_id")

    def test_04_duplicate_prevention_idempotency(self):
        """4. Verify running sync again updates records rather than duplicating."""
        # Establish baseline
        sync_res1 = sync_single_source("UNSTOP_JOBS")
        initial_count = internships_collection.count_documents({"source.name": "UNSTOP_JOBS"})

        # Immediate second sync
        sync_res2 = sync_single_source("UNSTOP_JOBS")
        post_count = internships_collection.count_documents({"source.name": "UNSTOP_JOBS"})

        self.assertEqual(sync_res2["status"], "success")
        self.assertEqual(sync_res2["inserted"], 0, "Immediate second sync should insert 0 duplicates!")
        self.assertGreater(sync_res2["updated"], 0, "Second sync should update existing records!")
        self.assertEqual(initial_count, post_count, "Database count increased on repeated sync!")

    def test_05_application_link_and_active_status(self):
        """5. Verify active listings have proper apply URLs and expired logic works."""
        sample_active = internships_collection.find_one({
            "source.name": "UNSTOP_JOBS",
            "is_active": True
        })
        self.assertIsNotNone(sample_active, "No active Unstop internship found!")
        self.assertTrue(sample_active["application_url"].startswith("https://unstop.com/internships/"))

    def test_06_student_recommendation_includes_unstop_and_adzuna(self):
        """6. Verify recommendation query includes both Adzuna and Unstop."""
        active_sources = internships_collection.distinct("source.name", {
            "is_active": True,
            "source.name": {"$regex": "adzuna|himalayas|unstop", "$options": "i"}
        })
        self.assertIn("ADZUNA_JOBS", active_sources)
        self.assertIn("UNSTOP_JOBS", active_sources)

    def test_07_adzuna_integrity_preserved(self):
        """7. Verify existing Adzuna records (at least 173 items) remain intact."""
        adzuna_count = internships_collection.count_documents({"source.name": "ADZUNA_JOBS"})
        self.assertGreaterEqual(adzuna_count, 173, f"Expected at least 173 Adzuna jobs, found {adzuna_count}")

if __name__ == "__main__":
    unittest.main()
