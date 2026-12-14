import os
os.environ["TESTING"] = "true"
os.environ["DISABLE_PERIODIC_SYNC"] = "true"

from fastapi.testclient import TestClient
from bson import ObjectId
from main import app
from database.mongodb import (
    users_collection,
    student_profiles_collection,
    application_tracker_collection,
    unstop_applications_collection,
    internships_collection,
    projects_collection
)

client = TestClient(app)

def run_deletion_tests():
    print("==================================================================")
    print("      PERMANENT ACCOUNT DELETION VERIFICATION PIPELINE           ")
    print("==================================================================")

    test_email = "test_permanent_del_2026@example.com"
    other_email = "other_preserved_user_2026@example.com"

    # Cleanup any previous test artifacts
    users_collection.delete_many({"email": {"$in": [test_email, other_email]}})
    student_profiles_collection.delete_many({"email": {"$in": [test_email, other_email]}})
    application_tracker_collection.delete_many({"notes": "deletion_test_record"})
    unstop_applications_collection.delete_many({"student_email": {"$in": [test_email, other_email]}})

    # 1. REGISTER THE TARGET USER FOR DELETION
    reg_res = client.post("/auth/register", json={
        "name": "Target Deletion User",
        "email": test_email,
        "phone": "+919999900001",
        "password": "Password123!",
        "confirm_password": "Password123!"
    })
    assert reg_res.status_code == 200, f"Registration failed: {reg_res.text}"
    reg_data = reg_res.json()
    token = reg_data["access_token"]
    user_id = reg_data["user"]["id"]
    profile_id = reg_data["user"]["profile_id"]
    headers = {"Authorization": f"Bearer {token}"}
    print(f"1. Target user registered -> User ID: {user_id}, Profile ID: {profile_id}")

    # 2. POPULATE PERSONAL DATA IN PROFILE
    put_profile_res = client.put("/student-profiles/me", json={
        "name": "Target Deletion User",
        "email": test_email,
        "phone": "+919999900001",
        "city": "Mumbai",
        "state": "Maharashtra",
        "country": "India",
        "education": [{
            "degree": "B.Tech",
            "branch": "Information Technology",
            "college": "IIT Bombay",
            "graduation_year": 2026
        }],
        "skills": ["Python", "FastAPI", "React", "Docker"],
        "projects": [{
            "title": "Private Research Project",
            "description": "Confidential personal project",
            "technologies": ["Python", "MongoDB"]
        }],
        "certifications": [],
        "experience": [],
        "preferred_domains": ["Software Development", "Cloud Computing"]
    }, headers=headers)
    assert put_profile_res.status_code == 200
    print("2. Profile populated with personal records, skills, and preferences.")

    # 3. CREATE SHARED INTERNSHIP AND OTHER PRESERVED USER
    shared_internship_oid = ObjectId()
    internships_collection.insert_one({
        "_id": shared_internship_oid,
        "title": "Shared Data Science Intern",
        "company": "Preserved Global Tech",
        "location": "Bengaluru",
        "internship_type": "Hybrid",
        "domain": "Data Science",
        "required_skills": ["Python", "Machine Learning"],
        "is_active": True
    })

    # Track application for target user
    app_track_res = client.post("/applications/track", json={
        "internship_id": str(shared_internship_oid),
        "status": "Applied",
        "notes": "deletion_test_record"
    }, headers=headers)
    assert app_track_res.status_code == 200
    print("3. Application tracking record created for target student.")

    # Insert Unstop record for target user
    unstop_applications_collection.insert_one({
        "unstop_opportunity_id": "OPP-998877",
        "student_email": test_email,
        "student_user_id": user_id,
        "application_id": "UNS-DEL-001",
        "unstop_status": "Shortlisted",
        "canonical_status": "Interview"
    })
    print("4. External Unstop simulated application record created.")

    # Create OTHER user who must remain completely unaffected
    other_reg_res = client.post("/auth/register", json={
        "name": "Preserved Other User",
        "email": other_email,
        "phone": "+918888800002",
        "password": "Password123!",
        "confirm_password": "Password123!"
    })
    assert other_reg_res.status_code == 200
    other_user_id = other_reg_res.json()["user"]["id"]
    other_profile_id = other_reg_res.json()["user"]["profile_id"]
    print(f"5. Other user created to test isolation -> User ID: {other_user_id}")

    # Track application for other user
    other_headers = {"Authorization": f"Bearer {other_reg_res.json()['access_token']}"}
    client.post("/applications/track", json={
        "internship_id": str(shared_internship_oid),
        "status": "Saved",
        "notes": "other_user_saved_record"
    }, headers=other_headers)

    # 4. VERIFY PRE-DELETION DATABASE STATE
    assert users_collection.count_documents({"_id": ObjectId(user_id)}) == 1
    assert student_profiles_collection.count_documents({"_id": ObjectId(profile_id)}) == 1
    assert application_tracker_collection.count_documents({"user_id": ObjectId(user_id)}) == 1
    assert unstop_applications_collection.count_documents({"student_user_id": user_id}) == 1
    print("6. Pre-deletion verification passed: Target user records are present in all collections.")

    # 5. TEST NEGATIVE CASES
    # Negative Case A: Unauthenticated request
    unauth_res = client.request("DELETE", "/auth/delete-account", json={"confirmation": "DELETE"})
    print("7. Negative Test (Unauthenticated):", unauth_res.status_code)
    assert unauth_res.status_code == 401

    # Negative Case B: Incorrect confirmation text ("REMOVE")
    wrong_conf_res = client.request("DELETE", "/auth/delete-account", json={"confirmation": "REMOVE"}, headers=headers)
    print("8. Negative Test (Incorrect confirmation 'REMOVE'):", wrong_conf_res.status_code)
    assert wrong_conf_res.status_code == 400
    assert "DELETE" in wrong_conf_res.json()["detail"]

    # Negative Case C: Empty confirmation text
    empty_conf_res = client.request("DELETE", "/auth/delete-account", json={"confirmation": ""}, headers=headers)
    print("9. Negative Test (Empty confirmation):", empty_conf_res.status_code)
    assert empty_conf_res.status_code == 400

    # Negative Case D: Lowercase 'delete' is accepted case-insensitively or rejected?
    # Our implementation uses conf_value.strip().upper() == "DELETE" which accepts "delete" or "DELETE"
    # Verify that records still exist after negative tests
    assert users_collection.count_documents({"_id": ObjectId(user_id)}) == 1
    assert student_profiles_collection.count_documents({"_id": ObjectId(profile_id)}) == 1
    assert application_tracker_collection.count_documents({"user_id": ObjectId(user_id)}) == 1
    print("10. Verified that target user records remain untouched after failed/cancelled attempts.")

    # 6. TEST SUCCESSFUL PERMANENT ACCOUNT DELETION
    del_res = client.request("DELETE", "/auth/delete-account", json={"confirmation": "DELETE"}, headers=headers)
    print("11. Permanent Deletion Response:", del_res.status_code, del_res.json())
    assert del_res.status_code == 200
    assert del_res.json()["success"] == True

    # 7. VERIFY DATABASE CLEANLINESS - TARGET USER DATA COMPLETELY GONE
    target_user_in_db = users_collection.find_one({"_id": ObjectId(user_id)})
    target_prof_in_db = student_profiles_collection.find_one({"_id": ObjectId(profile_id)})
    target_apps_in_db = list(application_tracker_collection.find({"user_id": ObjectId(user_id)}))
    target_unstop_in_db = list(unstop_applications_collection.find({
        "$or": [{"student_user_id": user_id}, {"student_email": test_email}]
    }))

    print(f"12. Post-deletion DB check for target user:")
    print(f"    - users_collection: {target_user_in_db}")
    print(f"    - student_profiles_collection: {target_prof_in_db}")
    print(f"    - application_tracker_collection count: {len(target_apps_in_db)}")
    print(f"    - unstop_applications_collection count: {len(target_unstop_in_db)}")

    assert target_user_in_db is None, "User document still exists in users_collection!"
    assert target_prof_in_db is None, "Profile still exists in student_profiles_collection!"
    assert len(target_apps_in_db) == 0, "Tracker records still exist in application_tracker_collection!"
    assert len(target_unstop_in_db) == 0, "Unstop records still exist in unstop_applications_collection!"

    # 8. VERIFY PRESERVED DATA & ISOLATION
    other_user_in_db = users_collection.find_one({"_id": ObjectId(other_user_id)})
    other_prof_in_db = student_profiles_collection.find_one({"_id": ObjectId(other_profile_id)})
    other_apps_in_db = list(application_tracker_collection.find({"user_id": ObjectId(other_user_id)}))
    shared_internship_in_db = internships_collection.find_one({"_id": shared_internship_oid})

    assert other_user_in_db is not None, "Other user was accidentally deleted!"
    assert other_prof_in_db is not None, "Other profile was accidentally deleted!"
    assert len(other_apps_in_db) == 1, "Other user's application was accidentally deleted!"
    assert shared_internship_in_db is not None, "Shared internship was accidentally deleted!"
    print("13. Isolation verified: Other user's records and shared internship are 100% intact.")

    # 9. VERIFY POST-DELETION SESSION INVALIDATION
    # Subsequent calls with deleted user's token must fail with 401
    post_del_me = client.get("/auth/me", headers=headers)
    print("14. Access with deleted user token GET /auth/me:", post_del_me.status_code)
    assert post_del_me.status_code == 401

    post_del_prof = client.get("/student-profiles/me", headers=headers)
    print("15. Access with deleted user token GET /student-profiles/me:", post_del_prof.status_code)
    assert post_del_prof.status_code == 401

    # Login with deleted credentials must fail
    post_del_login = client.post("/auth/login", json={"email": test_email, "password": "Password123!"})
    print("16. Login attempt with deleted credentials:", post_del_login.status_code)
    assert post_del_login.status_code == 401

    # Clean up other test user & shared internship
    users_collection.delete_one({"_id": ObjectId(other_user_id)})
    student_profiles_collection.delete_one({"_id": ObjectId(other_profile_id)})
    application_tracker_collection.delete_many({"user_id": ObjectId(other_user_id)})
    internships_collection.delete_one({"_id": shared_internship_oid})

    print("\n==================================================================")
    print("      ALL PERMANENT DELETION TESTS PASSED SUCCESSFULLY!          ")
    print("==================================================================")

if __name__ == "__main__":
    run_deletion_tests()
