import os
import sys
import unittest
from datetime import datetime
from bson import ObjectId
from fastapi.testclient import TestClient

backend_dir = os.path.abspath(os.path.dirname(__file__))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from main import app
from database.mongodb import (
    users_collection,
    student_profiles_collection,
    internships_collection,
    application_tracker_collection,
    unstop_applications_collection
)
from services.auth_service import create_access_token, hash_password
from services.unstop_sync_service import UnstopSyncService

client = TestClient(app)


class TestUnstopApplicationSync(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Clean up any leftover test data
        cls.email_student_1 = "unstop_sync_student1@example.com"
        cls.email_student_2 = "unstop_sync_student2@example.com"
        users_collection.delete_many({"email": {"$in": [cls.email_student_1, cls.email_student_2]}})

        cls.user_1_id = ObjectId()
        cls.profile_1_id = ObjectId()
        cls.user_2_id = ObjectId()
        cls.profile_2_id = ObjectId()

        now_iso = datetime.utcnow().isoformat()

        # Student 1
        users_collection.insert_one({
            "_id": cls.user_1_id,
            "name": "Aarav Sharma",
            "email": cls.email_student_1,
            "phone": "9876543210",
            "password_hash": hash_password("SecretPass123!"),
            "role": "student",
            "profile_id": cls.profile_1_id,
            "profile_completed": True,
            "created_at": now_iso,
            "updated_at": now_iso
        })
        student_profiles_collection.insert_one({
            "_id": cls.profile_1_id,
            "user_id": cls.user_1_id,
            "name": "Aarav Sharma",
            "email": cls.email_student_1,
            "phone": "9876543210",
            "city": "Delhi",
            "state": "Delhi",
            "country": "India",
            "education": [{"degree": "B.Tech", "branch": "Computer Science", "college": "DTU", "graduation_year": 2026}],
            "skills": ["Python", "Machine Learning", "FastAPI"],
            "profile_completed": True
        })

        # Student 2
        users_collection.insert_one({
            "_id": cls.user_2_id,
            "name": "Priya Patel",
            "email": cls.email_student_2,
            "phone": "9876543211",
            "password_hash": hash_password("SecretPass123!"),
            "role": "student",
            "profile_id": cls.profile_2_id,
            "profile_completed": True,
            "created_at": now_iso,
            "updated_at": now_iso
        })
        student_profiles_collection.insert_one({
            "_id": cls.profile_2_id,
            "user_id": cls.user_2_id,
            "name": "Priya Patel",
            "email": cls.email_student_2,
            "phone": "9876543211",
            "city": "Ahmedabad",
            "state": "Gujarat",
            "country": "India",
            "education": [{"degree": "B.Tech", "branch": "Information Technology", "college": "Nirma", "graduation_year": 2026}],
            "skills": ["React", "TypeScript", "Node.js"],
            "profile_completed": True
        })

        # Unstop Internship 1
        cls.unstop_opp_id_1 = "1631526"
        cls.unstop_internship_id_1 = ObjectId()
        cls.original_unstop_url_1 = f"https://unstop.com/internships/software-engineer-intern-tech-corp-{cls.unstop_opp_id_1}"
        internships_collection.insert_one({
            "_id": cls.unstop_internship_id_1,
            "title": "Software Engineer Intern",
            "display_role_title": "Software Engineer Intern",
            "company": "Tech Corp Solutions",
            "location": "Bengaluru, Karnataka",
            "internship_type": "On-site",
            "domain": "Technology",
            "required_skills": ["Python", "FastAPI", "MongoDB"],
            "duration": "6 months",
            "description": "Join our engineering team to build scalable microservices.",
            "application_url": cls.original_unstop_url_1,
            "source": {
                "name": "UNSTOP_JOBS",
                "source_id": cls.unstop_opp_id_1,
                "source_url": cls.original_unstop_url_1
            },
            "is_active": True,
            "created_at": now_iso,
            "updated_at": now_iso
        })

        # Non-Unstop Internship 2
        cls.non_unstop_internship_id = ObjectId()
        internships_collection.insert_one({
            "_id": cls.non_unstop_internship_id,
            "title": "Data Analyst Intern",
            "display_role_title": "Data Analyst Intern",
            "company": "Global Analytics Partners",
            "location": "Remote",
            "internship_type": "Remote",
            "domain": "Data Science",
            "required_skills": ["Python", "SQL", "Tableau"],
            "duration": "3 months",
            "description": "Analyze datasets and prepare executive dashboards.",
            "application_url": "https://example.com/apply/data-analyst",
            "source": {
                "name": "ADZUNA_JOBS",
                "source_id": "adzuna_998877",
                "source_url": "https://adzuna.com/jobs/998877"
            },
            "is_active": True,
            "created_at": now_iso,
            "updated_at": now_iso
        })

        cls.token_1 = create_access_token({"sub": str(cls.user_1_id), "email": cls.email_student_1, "role": "student"})
        cls.token_2 = create_access_token({"sub": str(cls.user_2_id), "email": cls.email_student_2, "role": "student"})
        cls.headers_1 = {"Authorization": f"Bearer {cls.token_1}"}
        cls.headers_2 = {"Authorization": f"Bearer {cls.token_2}"}

    @classmethod
    def tearDownClass(cls):
        users_collection.delete_many({"_id": {"$in": [cls.user_1_id, cls.user_2_id]}})
        student_profiles_collection.delete_many({"user_id": {"$in": [cls.user_1_id, cls.user_2_id]}})
        internships_collection.delete_many({"_id": {"$in": [cls.unstop_internship_id_1, cls.non_unstop_internship_id]}})
        application_tracker_collection.delete_many({"user_id": {"$in": [cls.user_1_id, cls.user_2_id]}})
        unstop_applications_collection.delete_many({"unstop_opportunity_id": cls.unstop_opp_id_1})

    def setUp(self):
        # Reset tracker and unstop collection before each test
        application_tracker_collection.delete_many({"user_id": {"$in": [self.user_1_id, self.user_2_id]}})
        unstop_applications_collection.delete_many({"unstop_opportunity_id": self.unstop_opp_id_1})

    def test_01_original_unstop_link_preserved(self):
        """Verify the original Unstop application link is strictly preserved and returned."""
        res = client.get(f"/internships/{str(self.unstop_internship_id_1)}")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["application_url"], self.original_unstop_url_1)
        self.assertEqual(data["source"]["name"], "UNSTOP_JOBS")
        self.assertEqual(data["source"]["source_id"], self.unstop_opp_id_1)

    def test_02_apply_button_click_does_not_falsely_assume_applied(self):
        """Verify that viewing details or accessing Apply link does NOT assume student applied."""
        # Student has not tracked or applied yet
        status_res = client.get(f"/applications/{str(self.unstop_internship_id_1)}", headers=self.headers_1)
        self.assertEqual(status_res.status_code, 200)
        self.assertFalse(status_res.json()["tracked"])

        # Access internship details
        detail_res = client.get(f"/internships/{str(self.unstop_internship_id_1)}")
        self.assertEqual(detail_res.status_code, 200)

        # Confirm status remains untracked (NOT falsely marked as applied)
        status_after = client.get(f"/applications/{str(self.unstop_internship_id_1)}", headers=self.headers_1)
        self.assertFalse(status_after.json()["tracked"])

    def test_03_manual_status_is_marked_unverified_never_externally_verified(self):
        """Verify that manually entered statuses are clearly distinguished and never marked as verified."""
        # Student manually marks status as 'Applied'
        patch_res = client.patch(
            f"/applications/{str(self.unstop_internship_id_1)}/status",
            json={"status": "Applied", "notes": "Applied on Unstop manually"},
            headers=self.headers_1
        )
        self.assertEqual(patch_res.status_code, 200)
        app_data = patch_res.json()["application"]

        self.assertEqual(app_data["status"], "Applied")
        self.assertEqual(app_data["status_source"], "MANUAL")
        self.assertFalse(app_data["is_verified"])
        self.assertEqual(app_data["sync_status"], "MANUAL")
        self.assertIn("self-reported", app_data["sync_message"].lower())

    def test_04_automatic_sync_when_student_applies_on_unstop(self):
        """Verify that when student applies on Unstop, sync retrieves and marks status as verified."""
        # 1. Simulate student applying on Unstop
        unstop_app_id = f"UNS-{self.unstop_opp_id_1}-9921"
        UnstopSyncService.record_unstop_application(
            unstop_opportunity_id=self.unstop_opp_id_1,
            student_email=self.email_student_1,
            status="APPLICATION_SUBMITTED",
            stage_title="Round 1 Application Review",
            application_id=unstop_app_id
        )

        # 2. Trigger synchronization on website
        sync_res = client.post(
            f"/applications/{str(self.unstop_internship_id_1)}/sync-unstop",
            headers=self.headers_1
        )
        self.assertEqual(sync_res.status_code, 200)
        sync_json = sync_res.json()
        self.assertTrue(sync_json["success"])

        app_data = sync_json["application"]
        self.assertEqual(app_data["status"], "Applied")
        self.assertEqual(app_data["status_source"], "UNSTOP_SYNC")
        self.assertTrue(app_data["is_verified"])
        self.assertEqual(app_data["sync_status"], "SYNCHRONIZED")
        self.assertEqual(app_data["unstop_application_id"], unstop_app_id)
        self.assertIsNotNone(app_data["applied_at"])
        self.assertIsNotNone(app_data["last_synced_at"])

    def test_05_unstop_status_progression_sync(self):
        """Verify that when Unstop advances status (Applied -> Interview -> Offer Received), website synchronizes."""
        # Initial status on Unstop: Interview
        unstop_app_id = f"UNS-{self.unstop_opp_id_1}-7712"
        UnstopSyncService.record_unstop_application(
            unstop_opportunity_id=self.unstop_opp_id_1,
            student_email=self.email_student_1,
            status="SHORTLISTED",
            stage_title="Technical Interview Round 1",
            application_id=unstop_app_id
        )

        sync_1 = client.post(f"/applications/{str(self.unstop_internship_id_1)}/sync-unstop", headers=self.headers_1)
        self.assertEqual(sync_1.status_code, 200)
        self.assertEqual(sync_1.json()["application"]["status"], "Interview")
        self.assertTrue(sync_1.json()["application"]["is_verified"])

        # Advance status on Unstop: Offer Received
        UnstopSyncService.record_unstop_application(
            unstop_opportunity_id=self.unstop_opp_id_1,
            student_email=self.email_student_1,
            status="OFFER_EXTENDED",
            stage_title="Official Offer Letter Issued",
            application_id=unstop_app_id
        )

        sync_2 = client.post(f"/applications/{str(self.unstop_internship_id_1)}/sync-unstop", headers=self.headers_1)
        self.assertEqual(sync_2.status_code, 200)
        self.assertEqual(sync_2.json()["application"]["status"], "Offer Received")
        self.assertTrue(sync_2.json()["application"]["is_verified"])
        self.assertEqual(sync_2.json()["application"]["status_source"], "UNSTOP_SYNC")

    def test_06_realtime_unstop_webhook_synchronization(self):
        """Verify incoming Unstop status webhook immediately updates student website tracker."""
        webhook_payload = {
            "unstop_opportunity_id": self.unstop_opp_id_1,
            "student_email": self.email_student_1,
            "status": "INTERVIEW_SCHEDULED",
            "stage_title": "HR Screening & Technical Discussion",
            "application_id": f"UNS-{self.unstop_opp_id_1}-WH01"
        }

        wh_res = client.post("/applications/webhook/unstop", json=webhook_payload)
        self.assertEqual(wh_res.status_code, 200)
        self.assertTrue(wh_res.json()["updated_tracker"])
        self.assertEqual(wh_res.json()["status"], "Interview")

        # Verify reflected in student tracker
        get_res = client.get(f"/applications/{str(self.unstop_internship_id_1)}", headers=self.headers_1)
        self.assertEqual(get_res.status_code, 200)
        app = get_res.json()["application"]
        self.assertEqual(app["status"], "Interview")
        self.assertTrue(app["is_verified"])
        self.assertEqual(app["status_source"], "UNSTOP_SYNC")

    def test_07_sync_across_tracker_cards_and_details_page(self):
        """Verify that synchronized status is consistent across all pages via tracker, status-map, and details."""
        # 1. Update on Unstop to 'Interview'
        UnstopSyncService.record_unstop_application(
            unstop_opportunity_id=self.unstop_opp_id_1,
            student_email=self.email_student_1,
            status="INTERVIEW",
            stage_title="Round 2 Panel Interview"
        )
        client.post(f"/applications/{str(self.unstop_internship_id_1)}/sync-unstop", headers=self.headers_1)

        # 2. Check Application Tracker Page list endpoint
        list_res = client.get("/applications/", headers=self.headers_1)
        self.assertEqual(list_res.status_code, 200)
        tracker_item = next(it for it in list_res.json()["items"] if it["internship_id"] == str(self.unstop_internship_id_1))
        self.assertEqual(tracker_item["status"], "Interview")
        self.assertTrue(tracker_item["is_verified"])

        # 3. Check status-map endpoint (used by internship cards on Finder & Dashboard)
        map_res = client.get("/applications/status-map", headers=self.headers_1)
        self.assertEqual(map_res.status_code, 200)
        status_map = map_res.json()["status_map"]
        details_map = map_res.json()["details_map"]
        self.assertEqual(status_map[str(self.unstop_internship_id_1)], "Interview")
        self.assertTrue(details_map[str(self.unstop_internship_id_1)]["is_verified"])

        # 4. Check single internship details status endpoint
        detail_status_res = client.get(f"/applications/{str(self.unstop_internship_id_1)}", headers=self.headers_1)
        self.assertEqual(detail_status_res.status_code, 200)
        self.assertEqual(detail_status_res.json()["status"], "Interview")
        self.assertTrue(detail_status_res.json()["is_verified"])

    def test_08_duplicate_application_prevention(self):
        """Verify duplicate application records are strictly prevented for the same student and internship."""
        # Repeatedly sync, save, and update
        for _ in range(3):
            client.post("/applications/", json={"internship_id": str(self.unstop_internship_id_1), "status": "Saved"}, headers=self.headers_1)
            client.post(f"/applications/{str(self.unstop_internship_id_1)}/sync-unstop", headers=self.headers_1)

        count = application_tracker_collection.count_documents({
            "user_id": self.user_1_id,
            "internship_id": self.unstop_internship_id_1
        })
        self.assertEqual(count, 1, f"Expected strictly 1 tracking document, found {count}")

    def test_09_student_data_isolation_security(self):
        """Verify student B cannot view, modify, or leak Student A's application status."""
        # Student A is synced with 'Offer Received'
        UnstopSyncService.record_unstop_application(
            unstop_opportunity_id=self.unstop_opp_id_1,
            student_email=self.email_student_1,
            status="OFFERED"
        )
        client.post(f"/applications/{str(self.unstop_internship_id_1)}/sync-unstop", headers=self.headers_1)

        # Student B checks this internship
        res_b = client.get(f"/applications/{str(self.unstop_internship_id_1)}", headers=self.headers_2)
        self.assertEqual(res_b.status_code, 200)
        self.assertFalse(res_b.json()["tracked"])
        self.assertIsNone(res_b.json()["status"])

        # Student B checks their tracker list
        list_b = client.get("/applications/", headers=self.headers_2)
        self.assertEqual(list_b.json()["total"], 0)

        # Student B tracking their own status does not alter Student A
        client.post("/applications/", json={"internship_id": str(self.unstop_internship_id_1), "status": "Saved"}, headers=self.headers_2)
        check_a = client.get(f"/applications/{str(self.unstop_internship_id_1)}", headers=self.headers_1).json()
        check_b = client.get(f"/applications/{str(self.unstop_internship_id_1)}", headers=self.headers_2).json()
        self.assertEqual(check_a["status"], "Offer Received")
        self.assertEqual(check_b["status"], "Saved")

    def test_10_unverified_unstop_opportunity_message_and_manual_fallback(self):
        """Verify that when no Unstop application exists, system shows clear unverified notice and allows manual update."""
        # Student has saved internship, but has NOT applied on Unstop
        client.post("/applications/", json={"internship_id": str(self.unstop_internship_id_1), "status": "Saved"}, headers=self.headers_1)

        # Student clicks 'Sync with Unstop'
        sync_res = client.post(f"/applications/{str(self.unstop_internship_id_1)}/sync-unstop", headers=self.headers_1)
        self.assertEqual(sync_res.status_code, 200)
        res_data = sync_res.json()
        self.assertFalse(res_data["success"])
        self.assertEqual(res_data["sync_result"]["sync_status"], "VERIFICATION_UNAVAILABLE")
        self.assertIn("No submitted application found on Unstop", res_data["sync_result"]["sync_message"])

        # Student updates manually to 'Applied'
        manual_res = client.patch(
            f"/applications/{str(self.unstop_internship_id_1)}/status",
            json={"status": "Applied"},
            headers=self.headers_1
        )
        self.assertEqual(manual_res.status_code, 200)
        self.assertEqual(manual_res.json()["application"]["status"], "Applied")
        self.assertFalse(manual_res.json()["application"]["is_verified"])
        self.assertEqual(manual_res.json()["application"]["status_source"], "MANUAL")


if __name__ == "__main__":
    unittest.main()
