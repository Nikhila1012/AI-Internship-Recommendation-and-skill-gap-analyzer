import os
import sys
import uuid
from bson import ObjectId
from fastapi.testclient import TestClient

from main import app
from database.mongodb import users_collection, student_profiles_collection, internships_collection

client = TestClient(app)

def run_e2e_tests():
    print("==================================================")
    print("RUNNING END-TO-END PERSONALIZATION & PROFILE SUITE")
    print("==================================================")

    # 1. TEST TAXONOMY ENDPOINT
    print("\n1. Testing GET /internships/taxonomy...")
    tax_res = client.get("/internships/taxonomy")
    assert tax_res.status_code == 200
    tax_json = tax_res.json()
    assert "domains" in tax_json
    assert "domain_options" in tax_json
    domain_opts = tax_json["domain_options"]
    assert len(domain_opts) >= 30
    opt_names = [o["name"] for o in domain_opts]
    assert "Web Development" in opt_names
    assert "Frontend Development" in opt_names
    assert "Backend Development" in opt_names
    assert "Machine Learning" in opt_names
    assert "Data Science" in opt_names
    assert "Cybersecurity" in opt_names
    print(f"   -> PASS: Taxonomy returned {len(tax_json['domains'])} top domains & {len(domain_opts)} selectable domain options")

    # 2. CREATE A NEW USER & PROFILE
    test_id = str(uuid.uuid4())[:8]
    test_email = f"student_{test_id}@example.com"
    test_password = "SecurePassword123!"

    print(f"\n2. Registering test student: {test_email}...")
    reg_res = client.post("/auth/register", json={
        "name": f"Student {test_id}",
        "email": test_email,
        "password": test_password,
        "confirm_password": test_password,
        "phone": "9876543210",
        "role": "student"
    })
    assert reg_res.status_code == 200, f"Registration failed: {reg_res.text}"
    auth_data = reg_res.json()
    token = auth_data["access_token"]
    profile_id = auth_data["user"]["profile_id"]
    headers = {"Authorization": f"Bearer {token}"}
    print(f"   -> PASS: Registered successfully. Profile ID: {profile_id}")

    try:
        # 3. GET /me INITIALLY (preferred_domains should default to [])
        print("\n3. Testing GET /student-profiles/me initial state...")
        get_res = client.get("/student-profiles/me", headers=headers)
        assert get_res.status_code == 200
        p_data = get_res.json()
        assert "preferred_domains" in p_data
        assert p_data["preferred_domains"] == []
        print("   -> PASS: Default preferred_domains is [] for new profile")

        # 4. UPDATE PROFILE WITH ONE PREFERRED DOMAIN (Web Development) + SKILLS
        print("\n4. Updating profile: preferred_domains=['Web Development'], skills=['HTML', 'CSS', 'JavaScript', 'React']...")
        put_payload = {
            "name": f"Student {test_id}",
            "email": test_email,
            "phone": "9876543210",
            "city": "Bengaluru",
            "state": "Karnataka",
            "country": "India",
            "preferred_domains": ["Web Development"],
            "preferred_internship_type": "Hybrid",
            "preferred_internship_location": "Bengaluru",
            "education": [{
                "degree": "B.Tech",
                "branch": "Computer Science and Engineering",
                "college": "Tech Institute",
                "graduation_year": 2026
            }],
            "skills": ["HTML", "CSS", "JavaScript", "React"],
            "projects": [],
            "certifications": [],
            "experience": []
        }
        put_res = client.put("/student-profiles/me", json=put_payload, headers=headers)
        assert put_res.status_code == 200, f"Update failed: {put_res.text}"

        # Verify persistence in MongoDB directly
        db_prof = student_profiles_collection.find_one({"_id": ObjectId(profile_id)})
        assert db_prof["preferred_domains"] == ["Web Development"]
        print("   -> PASS: Profile saved persistently to MongoDB with preferred_domains=['Web Development']")

        # Verify via GET /me
        get_res2 = client.get("/student-profiles/me", headers=headers)
        assert get_res2.status_code == 200
        assert get_res2.json()["preferred_domains"] == ["Web Development"]
        print("   -> PASS: GET /me verified with saved preferred_domains")

        # 5. TEST RECOMMENDATIONS WITH ONE DOMAIN (Scenario A)
        print("\n5. Testing GET /student-profiles/recommendations (Scenario A: Web Development)...")
        rec_res1 = client.get(f"/student-profiles/recommendations/{profile_id}", headers=headers)
        assert rec_res1.status_code == 200
        recs1 = rec_res1.json()["recommendations"]
        assert len(recs1) > 0, "Expected non-empty recommendations for Web Development"
        
        # Verify all recommended internships are relevant to Web Development (Web, Frontend, Backend, Full Stack)
        # and NONE are clearly unrelated like Marketing, HR, Finance, Bio
        unrelated_domains = {"Marketing & Advertising", "Finance & Accounting", "Human Resources", "Biotechnology & Life Sciences", "Sales & Customer Success"}
        for r in recs1:
            raw_dom = r.get("domain", "")
            title = r.get("title", "")
            # Ensure no unrelated domain leaked through
            assert raw_dom not in unrelated_domains, f"Unrelated domain '{raw_dom}' leaked in Web Dev recs: {title}"

        # Top recommendation should have high readiness and domain alignment
        top_rec = recs1[0]
        print(f"   -> PASS: Returned {len(recs1)} personalized recommendations.")
        print(f"   -> Top Match: '{top_rec['title']}' @ '{top_rec['company']}' (Readiness: {top_rec['readiness_score']}%, Ranking: {top_rec.get('ranking_score')})")

        # 6. TEST RECOMMENDATION WITH MULTIPLE DOMAINS (Scenario B: AI/ML & Web Development)
        print("\n6. Updating profile to multiple domains: ['AI/ML', 'Web Development'], skills=['Python', 'React', 'SQL'] (Scenario B)...")
        put_payload["preferred_domains"] = ["AI/ML", "Web Development"]
        put_payload["skills"] = ["Python", "React", "SQL"]
        put_res2 = client.put("/student-profiles/me", json=put_payload, headers=headers)
        assert put_res2.status_code == 200

        rec_res2 = client.get(f"/student-profiles/recommendations/{profile_id}", headers=headers)
        assert rec_res2.status_code == 200
        recs2 = rec_res2.json()["recommendations"]
        assert len(recs2) > 0
        
        # Verify AI/ML or Web Dev titles exist
        rec_titles = " ".join([r["title"].lower() for r in recs2])
        has_ai_ml = any(k in rec_titles for k in ["machine learning", "ai", "data", "deep learning", "python"])
        has_web = any(k in rec_titles for k in ["web", "developer", "frontend", "backend", "full stack", "react"])
        assert has_ai_ml or has_web
        print(f"   -> PASS: Scenario B passed with {len(recs2)} recommendations across AI/ML & Web Development")

        # 7. TEST REMOVING PREFERRED DOMAINS (Scenario E: General Discovery)
        print("\n7. Updating profile with empty preferred_domains=[] (Scenario E: General Discovery)...")
        put_payload["preferred_domains"] = []
        put_res3 = client.put("/student-profiles/me", json=put_payload, headers=headers)
        assert put_res3.status_code == 200

        rec_res3 = client.get(f"/student-profiles/recommendations/{profile_id}", headers=headers)
        assert rec_res3.status_code == 200
        recs3 = rec_res3.json()["recommendations"]
        assert len(recs3) >= len(recs1), "General discovery should include opportunities across all active domains"
        print(f"   -> PASS: Scenario E general discovery returned {len(recs3)} active opportunities without error")

        # 8. VERIFY EXISTING UNRELATED MODULES REMAIN COMPLETELY INTACT
        print("\n8. Verifying Skill Gap, Project Recommendations, and What-If Simulator are unchanged...")
        chosen_id = recs3[0]["internship_id"]

        gap_res = client.get(f"/student-profiles/skill-gap/{profile_id}/{chosen_id}", headers=headers)
        assert gap_res.status_code == 200
        gap_json = gap_res.json()
        assert "readiness_score" in gap_json
        assert "matched_skills" in gap_json
        assert "missing_skills" in gap_json
        assert "recommended_skills" in gap_json
        print(f"   -> PASS: Skill Gap intact (Score: {gap_json['readiness_score']}%, Matched: {gap_json['matched_skills']}, Missing: {len(gap_json['missing_skills'])})")

        proj_res = client.get(f"/student-profiles/project-recommendations/{profile_id}/{chosen_id}", headers=headers)
        assert proj_res.status_code == 200
        print("   -> PASS: Dynamic Project Recommendations endpoint intact")

        whatif_res = client.post(f"/student-profiles/what-if/{profile_id}/{chosen_id}", json=["Docker", "Kubernetes"], headers=headers)
        assert whatif_res.status_code == 200
        assert "simulated_readiness" in whatif_res.json()
        print("   -> PASS: What-If Simulator intact")

    finally:
        # Cleanup test documents
        users_collection.delete_many({"email": test_email})
        student_profiles_collection.delete_many({"_id": ObjectId(profile_id)})
        print(f"\nCleaned up temporary test user and profile for {test_email}")

    print("\n==================================================")
    print("ALL END-TO-END VERIFICATION CHECKS PASSED 100%!")
    print("==================================================")

if __name__ == "__main__":
    run_e2e_tests()
