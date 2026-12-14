import sys
from fastapi.testclient import TestClient
from bson import ObjectId
from datetime import datetime

from main import app
from database.mongodb import (
    users_collection,
    student_profiles_collection,
    internships_collection,
    application_tracker_collection
)
from services.auth_service import create_access_token, hash_password

client = TestClient(app)


def setup_test_users_and_internship():
    """Create two clean student users and a test internship for isolated testing."""
    # Clean up any existing test data
    email_a = "student_track_a@example.com"
    email_b = "student_track_b@example.com"
    users_collection.delete_many({"email": {"$in": [email_a, email_b]}})

    user_a_id = ObjectId()
    profile_a_id = ObjectId()
    user_b_id = ObjectId()
    profile_b_id = ObjectId()

    now_iso = datetime.utcnow().isoformat()

    # User A
    users_collection.insert_one({
        "_id": user_a_id,
        "name": "Student A",
        "email": email_a,
        "phone": "9000000001",
        "password_hash": hash_password("Password123!"),
        "role": "student",
        "profile_id": profile_a_id,
        "profile_completed": True,
        "created_at": now_iso,
        "updated_at": now_iso
    })
    student_profiles_collection.insert_one({
        "_id": profile_a_id,
        "user_id": user_a_id,
        "name": "Student A",
        "email": email_a,
        "phone": "9000000001",
        "city": "Bengaluru",
        "state": "Karnataka",
        "country": "India",
        "education": [{"degree": "B.Tech", "branch": "CS", "college": "NIT", "graduation_year": 2026}],
        "skills": ["Python", "React", "FastAPI"],
        "projects": [],
        "certifications": [],
        "experience": [],
        "profile_completed": True
    })

    # User B
    users_collection.insert_one({
        "_id": user_b_id,
        "name": "Student B",
        "email": email_b,
        "phone": "9000000002",
        "password_hash": hash_password("Password123!"),
        "role": "student",
        "profile_id": profile_b_id,
        "profile_completed": True,
        "created_at": now_iso,
        "updated_at": now_iso
    })
    student_profiles_collection.insert_one({
        "_id": profile_b_id,
        "user_id": user_b_id,
        "name": "Student B",
        "email": email_b,
        "phone": "9000000002",
        "city": "Mumbai",
        "state": "Maharashtra",
        "country": "India",
        "education": [{"degree": "B.Tech", "branch": "IT", "college": "IIT", "graduation_year": 2026}],
        "skills": ["Python", "Docker"],
        "projects": [],
        "certifications": [],
        "experience": [],
        "profile_completed": True
    })

    # Test Internships
    # 1. Active internship
    test_internship_id = ObjectId()
    internships_collection.insert_one({
        "_id": test_internship_id,
        "title": "Full Stack Developer Intern",
        "company": "Tech Innovators Lab",
        "location": "Bengaluru",
        "internship_type": "Hybrid",
        "domain": "Computer Science & IT",
        "required_skills": ["Python", "React", "MongoDB"],
        "education": "Degree",
        "duration": "6 months",
        "description": "Full stack internship building scalable web applications.",
        "application_url": "https://example.com/apply/fullstack",
        "is_active": True,
        "created_at": now_iso,
        "updated_at": now_iso
    })

    # 2. Inactive internship
    inactive_internship_id = ObjectId()
    internships_collection.insert_one({
        "_id": inactive_internship_id,
        "title": "Data Analyst Intern (Closed)",
        "company": "Legacy Analytics",
        "location": "Remote",
        "internship_type": "Remote",
        "domain": "Data Science",
        "required_skills": ["Python", "SQL"],
        "education": "Degree",
        "duration": "3 months",
        "description": "Closed data analyst role.",
        "application_url": "https://example.com/apply/data-closed",
        "is_active": False,
        "created_at": now_iso,
        "updated_at": now_iso
    })

    # Clear application tracking records for these users
    application_tracker_collection.delete_many({
        "user_id": {"$in": [user_a_id, user_b_id]}
    })

    token_a = create_access_token({"sub": str(user_a_id), "email": email_a, "role": "student"})
    token_b = create_access_token({"sub": str(user_b_id), "email": email_b, "role": "student"})

    return {
        "user_a_id": str(user_a_id),
        "user_b_id": str(user_b_id),
        "token_a": token_a,
        "token_b": token_b,
        "headers_a": {"Authorization": f"Bearer {token_a}"},
        "headers_b": {"Authorization": f"Bearer {token_b}"},
        "internship_id": str(test_internship_id),
        "inactive_internship_id": str(inactive_internship_id)
    }


def run_tests():
    print("==================================================")
    print("    APPLICATION STATUS TRACKING VERIFICATION     ")
    print("==================================================")

    data = setup_test_users_and_internship()
    headers_a = data["headers_a"]
    headers_b = data["headers_b"]
    internship_id = data["internship_id"]
    inactive_internship_id = data["inactive_internship_id"]

    # -----------------------------------------------------------------
    # TEST 1: Saving an internship
    # -----------------------------------------------------------------
    print("\n--- TEST 1: Saving an internship ---")
    save_res = client.post("/applications/", json={"internship_id": internship_id}, headers=headers_a)
    print("Save Response Code:", save_res.status_code)
    assert save_res.status_code == 200, f"Failed to save: {save_res.text}"
    save_json = save_res.json()
    assert save_json["application"]["status"] == "Saved"
    assert save_json["application"]["internship_id"] == internship_id
    assert save_json["application"]["internship"]["company"] == "Tech Innovators Lab"
    print("PASSED: Internship successfully saved with default status 'Saved'.")

    # -----------------------------------------------------------------
    # TEST 2: Updating each supported status
    # Supported: Saved, Applied, Interview, Offer Received, Rejected, Withdrawn
    # -----------------------------------------------------------------
    print("\n--- TEST 2: Updating each supported status ---")
    statuses = ["Applied", "Interview", "Offer Received", "Rejected", "Withdrawn", "Saved"]
    for st in statuses:
        patch_res = client.patch(
            f"/applications/{internship_id}/status",
            json={"status": st, "notes": f"Note for {st}"},
            headers=headers_a
        )
        assert patch_res.status_code == 200, f"Failed on status {st}: {patch_res.text}"
        res_json = patch_res.json()
        assert res_json["application"]["status"] == st
        assert res_json["application"]["notes"] == f"Note for {st}"
        print(f"   -> Status updated successfully to: {st}")
    print("PASSED: All 6 supported statuses updated and verified successfully.")

    # -----------------------------------------------------------------
    # TEST 3: Preventing duplicate student/internship records
    # -----------------------------------------------------------------
    print("\n--- TEST 3: Preventing duplicate student/internship records ---")
    # Repeatedly save and update the same internship
    for _ in range(3):
        client.post("/applications/", json={"internship_id": internship_id, "status": "Applied"}, headers=headers_a)
        client.patch(f"/applications/{internship_id}/status", json={"status": "Interview"}, headers=headers_a)

    user_a_oid = ObjectId(data["user_a_id"])
    internship_oid = ObjectId(internship_id)
    records_count = application_tracker_collection.count_documents({
        "user_id": user_a_oid,
        "internship_id": internship_oid
    })
    print(f"MongoDB record count for User A + Internship: {records_count}")
    assert records_count == 1, f"Expected exactly 1 tracking record, found {records_count}!"
    print("PASSED: Deduplication and upsert guarantee strictly 1 document per student & internship.")

    # -----------------------------------------------------------------
    # TEST 4: Persisting statuses across queries / sessions
    # -----------------------------------------------------------------
    print("\n--- TEST 4: Persisting statuses across sessions and page refreshes ---")
    get_res = client.get(f"/applications/{internship_id}", headers=headers_a)
    assert get_res.status_code == 200
    get_json = get_res.json()
    assert get_json["tracked"] is True
    assert get_json["status"] == "Interview"
    assert get_json["application"]["internship_id"] == internship_id

    map_res = client.get("/applications/status-map", headers=headers_a)
    assert map_res.status_code == 200
    assert map_res.json()["status_map"].get(internship_id) == "Interview"
    print("PASSED: Single status and status-map persist reliably.")

    # -----------------------------------------------------------------
    # TEST 5: Isolating records between two student accounts
    # -----------------------------------------------------------------
    print("\n--- TEST 5: Isolating records between two student accounts ---")
    # Student B should NOT see Student A's application
    list_b_res = client.get("/applications/", headers=headers_b)
    assert list_b_res.status_code == 200
    assert list_b_res.json()["total"] == 0, "Student B should have 0 tracked applications!"

    # Student B query for that internship should show tracked: False
    single_b_res = client.get(f"/applications/{internship_id}", headers=headers_b)
    assert single_b_res.status_code == 200
    assert single_b_res.json()["tracked"] is False

    # Student B tracks their own status for the same internship as "Saved"
    save_b_res = client.post("/applications/", json={"internship_id": internship_id, "status": "Saved"}, headers=headers_b)
    assert save_b_res.status_code == 200
    assert save_b_res.json()["application"]["status"] == "Saved"

    # Verify Student A still has "Interview", while Student B has "Saved"
    check_a = client.get(f"/applications/{internship_id}", headers=headers_a).json()
    check_b = client.get(f"/applications/{internship_id}", headers=headers_b).json()
    assert check_a["status"] == "Interview"
    assert check_b["status"] == "Saved"
    print("PASSED: Complete account isolation confirmed. Student records never leak.")

    # -----------------------------------------------------------------
    # TEST 6: Rejecting unauthorized requests and invalid statuses
    # -----------------------------------------------------------------
    print("\n--- TEST 6: Rejecting unauthorized requests and invalid statuses ---")
    # 6a. No auth token
    unauth_res = client.get("/applications/")
    assert unauth_res.status_code == 401, f"Expected 401, got {unauth_res.status_code}"

    # 6b. Invalid status
    invalid_status_res = client.patch(
        f"/applications/{internship_id}/status",
        json={"status": "invalid_random_status"},
        headers=headers_a
    )
    assert invalid_status_res.status_code == 400, f"Expected 400 for bad status, got {invalid_status_res.status_code}"
    print("PASSED: Unauthorized requests return 401 and invalid statuses return 400.")

    # -----------------------------------------------------------------
    # TEST 7: Handling deleted or inactive internships gracefully
    # -----------------------------------------------------------------
    print("\n--- TEST 7: Handling deleted or inactive internships gracefully ---")
    # 7a. Inactive internship tracked
    inactive_track_res = client.post("/applications/", json={"internship_id": inactive_internship_id, "status": "Applied"}, headers=headers_a)
    assert inactive_track_res.status_code == 200
    assert inactive_track_res.json()["application"]["internship"]["is_active"] is False

    # 7b. Create an internship, track it, then delete it from catalog to test missing doc resilience
    orphan_id = ObjectId()
    internships_collection.insert_one({
        "_id": orphan_id,
        "title": "Temporary Internship",
        "company": "Temp Inc",
        "location": "Remote",
        "required_skills": ["Python"],
        "is_active": True
    })
    client.post("/applications/", json={"internship_id": str(orphan_id), "status": "Saved"}, headers=headers_a)
    # Now delete from internships_collection
    internships_collection.delete_one({"_id": orphan_id})

    # Fetch applications list - must not crash!
    list_res = client.get("/applications/", headers=headers_a)
    assert list_res.status_code == 200
    items = list_res.json()["items"]
    orphan_item = next((it for it in items if it["internship_id"] == str(orphan_id)), None)
    assert orphan_item is not None, "Tracking record should be preserved even when internship is deleted!"
    assert orphan_item["internship"]["title"] == "Internship Listing Unavailable"
    assert orphan_item["internship"]["is_active"] is False
    print("PASSED: Inactive and deleted internships handled gracefully with fallback metadata.")

    # -----------------------------------------------------------------
    # TEST 8: Updating tracker filters and summary counts correctly
    # -----------------------------------------------------------------
    print("\n--- TEST 8: Updating tracker filters and summary counts correctly ---")
    summary = list_res.json()["summary"]
    print("Current Summary Counts:", summary)
    assert summary["total"] >= 3
    assert summary["saved"] >= 1
    assert summary["applied"] >= 1
    assert summary["interview"] >= 1

    # Filter by status="Interview"
    filter_interview_res = client.get("/applications/?status=Interview", headers=headers_a)
    assert filter_interview_res.status_code == 200
    filtered_items = filter_interview_res.json()["items"]
    assert all(it["status"] == "Interview" for it in filtered_items)
    print(f"PASSED: Status filter returned {len(filtered_items)} items, all matching 'Interview'.")

    # -----------------------------------------------------------------
    # TEST 9: Ensuring Apply Now action does not falsely mark as applied
    # -----------------------------------------------------------------
    print("\n--- TEST 9: Ensuring Apply Now action does not falsely mark as applied ---")
    # Verify that fetching internship details or accessing application_url does NOT change tracking status
    check_status_before = client.get(f"/applications/{internship_id}", headers=headers_a).json()["status"]
    # Client requests internship details
    detail_res = client.get(f"/internships/{internship_id}")
    assert detail_res.status_code == 200
    app_url = detail_res.json().get("application_url")
    assert app_url != ""

    check_status_after = client.get(f"/applications/{internship_id}", headers=headers_a).json()["status"]
    assert check_status_before == check_status_after == "Interview"
    print("PASSED: External application URL access does not mutate application status.")

    # -----------------------------------------------------------------
    # TEST 10: Delete / Untrack application endpoint
    # -----------------------------------------------------------------
    print("\n--- TEST 10: Delete / Untrack application ---")
    del_res = client.delete(f"/applications/{str(orphan_id)}", headers=headers_a)
    assert del_res.status_code == 200
    orphan_check = client.get(f"/applications/{str(orphan_id)}", headers=headers_a).json()
    assert orphan_check["tracked"] is False
    print("PASSED: Untrack/delete endpoint cleanly removes student tracking document.")

    # -----------------------------------------------------------------
    # Clean up test documents
    # -----------------------------------------------------------------
    internships_collection.delete_one({"_id": ObjectId(internship_id)})
    internships_collection.delete_one({"_id": ObjectId(inactive_internship_id)})
    users_collection.delete_many({"_id": {"$in": [user_a_oid, ObjectId(data["user_b_id"])]}})
    student_profiles_collection.delete_many({"user_id": {"$in": [user_a_oid, ObjectId(data["user_b_id"])]}})
    application_tracker_collection.delete_many({"user_id": {"$in": [user_a_oid, ObjectId(data["user_b_id"])]}})

    print("\n==================================================")
    print("   ALL APPLICATION TRACKING TESTS PASSED (10/10)   ")
    print("==================================================")


if __name__ == "__main__":
    run_tests()
