import sys
from fastapi.testclient import TestClient
from main import app
from database.mongodb import users_collection, student_profiles_collection, internships_collection
from bson import ObjectId

client = TestClient(app)

def run_tests():
    print("==================================================")
    print("      AUTHENTICATION & SECURITY TEST PIPELINE     ")
    print("==================================================")

    # 1. TEST REGISTRATION
    test_email = "test_student_2026@example.com"
    users_collection.delete_many({"email": test_email})

    reg_payload = {
        "name": "Test Student 2026",
        "email": test_email,
        "phone": "9876543210",
        "password": "Password123!",
        "confirm_password": "Password123!"
    }

    reg_res = client.post("/auth/register", json=reg_payload)
    print("1. Registration Response:", reg_res.status_code)
    assert reg_res.status_code == 200, f"Registration failed: {reg_res.text}"
    reg_json = reg_res.json()
    token = reg_json["access_token"]
    user_id = reg_json["user"]["id"]
    profile_id = reg_json["user"]["profile_id"]
    print(f"   -> Created User ID: {user_id}, Linked Profile ID: {profile_id}")
    assert reg_json["user"]["profile_completed"] == False

    headers = {"Authorization": f"Bearer {token}"}

    # 2. TEST LOGIN
    login_res = client.post("/auth/login", json={"email": test_email, "password": "Password123!"})
    print("2. Login Response:", login_res.status_code)
    assert login_res.status_code == 200, f"Login failed: {login_res.text}"

    # 3. TEST GET /auth/me
    me_res = client.get("/auth/me", headers=headers)
    print("3. GET /auth/me Response:", me_res.status_code)
    assert me_res.status_code == 200
    assert me_res.json()["user"]["profile_completed"] == False

    # 4. TEST INCOMPLETE PROFILE PROTECTED ACCESS PREVENTED ON FRONTEND / BACKEND ME ROUTE
    get_profile_res = client.get("/student-profiles/me", headers=headers)
    print("4. GET /student-profiles/me Response:", get_profile_res.status_code)
    assert get_profile_res.status_code == 200

    # 5. UPDATE PROFILE via /student-profiles/me (UPDATE, NO DUPLICATE PROFILES)
    update_payload = {
        "name": "Test Student 2026 Updated",
        "email": test_email,
        "phone": "9876543210",
        "city": "Bengaluru",
        "state": "Karnataka",
        "country": "India",
        "education": [
            {
                "degree": "B.Tech",
                "branch": "Computer Science and Engineering",
                "college": "National Institute of Technology",
                "graduation_year": 2026
            }
        ],
        "skills": ["Python", "FastAPI", "MongoDB", "React", "TypeScript", "SQL"],
        "projects": [
            {
                "title": "E-Commerce System",
                "description": "Full stack application built with React and FastAPI.",
                "technologies": ["React", "FastAPI"],
                "project_url": "https://github.com/username/ecommerce"
            }
        ],
        "certifications": [],
        "experience": []
    }

    put_res = client.put("/student-profiles/me", json=update_payload, headers=headers)
    print("5. PUT /student-profiles/me Response:", put_res.status_code)
    assert put_res.status_code == 200
    put_json = put_res.json()
    print("   -> Profile Complete Status:", put_json["profile_completed"])
    assert put_json["profile_completed"] == True

    # Check MongoDB document counts (Must be 1 user and 1 profile for this email)
    user_docs_count = users_collection.count_documents({"email": test_email})
    prof_docs_count = student_profiles_collection.count_documents({"_id": ObjectId(profile_id)})
    print(f"   -> MongoDB Check: User Docs = {user_docs_count}, Profile Docs = {prof_docs_count}")
    assert user_docs_count == 1 and prof_docs_count == 1

    # 6. TEST RECOMMENDATIONS, SKILL GAP, PROJECTS, WHAT-IF ALGORITHMS FOR THIS AUTHENTICATED USER
    rec_res = client.get(f"/student-profiles/recommendations/{profile_id}", headers=headers)
    print("6. GET Recommendations Response:", rec_res.status_code)
    assert rec_res.status_code == 200
    recs = rec_res.json()["recommendations"]
    print(f"   -> Total Internships Recommended: {len(recs)}, Top Score: {recs[0]['readiness_score']}%")

    internship_id = recs[0]["internship_id"]

    gap_res = client.get(f"/student-profiles/skill-gap/{profile_id}/{internship_id}", headers=headers)
    print("7. GET Skill Gap Response:", gap_res.status_code)
    assert gap_res.status_code == 200

    proj_res = client.get(f"/student-profiles/project-recommendations/{profile_id}/{internship_id}", headers=headers)
    print("8. GET Project Recommendations Response:", proj_res.status_code)
    assert proj_res.status_code == 200

    whatif_res = client.post(f"/student-profiles/what-if/{profile_id}/{internship_id}", json=["TensorFlow", "Docker"], headers=headers)
    print("9. POST What-If Simulator Response:", whatif_res.status_code)
    assert whatif_res.status_code == 200

    # 7. TEST STUDENT ACCESS DENIED TO ADMIN ROUTE
    admin_action_res = client.post("/internships/", json={
        "title": "Unauthorized Test Internship",
        "company": "Fake Corp",
        "location": "Remote",
        "internship_type": "Remote",
        "domain": "Software",
        "required_skills": ["Python"],
        "education": "B.Tech",
        "duration": "3 months",
        "description": "Unauthorized attempt"
    }, headers=headers)
    print("10. Student Attempt Admin POST /internships/ Status:", admin_action_res.status_code)
    assert admin_action_res.status_code == 403, "Student should be denied admin access!"

    # 8. TEST ADMIN USER ACCESS
    admin_login_res = client.post("/auth/login", json={"email": "admin@example.com", "password": "admin1234"})
    assert admin_login_res.status_code == 200
    admin_token = admin_login_res.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    admin_create_res = client.post("/internships/", json={
        "title": "DevOps Engineer Intern",
        "company": "Cloud Operations Inc",
        "location": "Bengaluru",
        "internship_type": "Hybrid",
        "domain": "Cloud Computing",
        "required_skills": ["AWS", "Docker", "Kubernetes", "Linux"],
        "education": "B.Tech",
        "duration": "6 months",
        "description": "Cloud infrastructure automation internship."
    }, headers=admin_headers)
    print("11. Admin POST /internships/ Response:", admin_create_res.status_code)
    assert admin_create_res.status_code == 200

    # Clean up test artifact from collection
    test_internship_id = admin_create_res.json().get("internship_id")
    if test_internship_id:
        internships_collection.delete_one({"_id": ObjectId(test_internship_id)})

    print("\n==================================================")
    print("     ALL VERIFICATION TESTS PASSED SUCCESSFULLY!  ")
    print("==================================================")

if __name__ == "__main__":
    run_tests()
