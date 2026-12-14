import os
import sys
from bson import ObjectId
from database.mongodb import student_profiles_collection, internships_collection
from services.recommendation import rank_personalized_recommendations, calculate_skill_match
from services.internship_taxonomy.domain_matcher import (
    get_selectable_domain_options,
    resolve_domain_node,
    evaluate_internship_domain_relevance
)

def test_selectable_domain_options():
    print("--- 1. Testing Dynamic Selectable Domain Options ---")
    options = get_selectable_domain_options()
    assert len(options) >= 30, f"Expected >= 30 options, got {len(options)}"
    names = [o["name"] for o in options]
    assert "Web Development" in names
    assert "Frontend Development" in names
    assert "Backend Development" in names
    assert "Machine Learning" in names
    assert "Data Science" in names
    assert "Cybersecurity" in names
    assert "Cloud Engineering" in names
    assert "Mobile Development" in names
    print(f"PASS: Selectable options loaded dynamically ({len(options)} options from taxonomy)")

def test_domain_aliases_and_subdomain_relationships():
    print("--- 2. Testing Domain Aliases and Subdomain Hierarchy ---")
    aiml_node = resolve_domain_node("AI/ML")
    assert aiml_node is not None
    assert aiml_node["name"] == "Machine Learning"
    assert aiml_node["subdomain"] == "AI & Data Science"

    cloud_node = resolve_domain_node("Cloud Computing")
    assert cloud_node is not None
    assert cloud_node["name"] == "Cloud Engineering"
    assert cloud_node["subdomain"] == "Cloud & DevOps"

    devops_node = resolve_domain_node("DevOps")
    assert devops_node is not None
    assert devops_node["name"] == "DevOps & SRE"
    assert devops_node["subdomain"] == "Cloud & DevOps"

    web_node = resolve_domain_node("Web Development")
    assert web_node is not None
    assert "Frontend Development" in web_node["related_role_families"]
    assert "Backend Development" in web_node["related_role_families"]
    print("PASS: Aliases and taxonomy relationships resolved successfully")

def test_scenario_a_single_domain():
    print("--- 3. Testing Scenario A: One selected domain (Web Development) ---")
    student = {
        "name": "Alex WebDev",
        "preferred_domains": ["Web Development"],
        "skills": ["HTML", "CSS", "JavaScript", "React"]
    }

    test_internships = [
        {
            "_id": ObjectId(),
            "title": "Frontend Developer Intern",
            "domain": "It Jobs",
            "company": "Tech Corp",
            "required_skills": ["HTML", "CSS", "JavaScript", "React"],
            "description": "Develop client-facing user interfaces using React and modern CSS."
        },
        {
            "_id": ObjectId(),
            "title": "Digital Marketing Intern",
            "domain": "Marketing & Advertising",
            "company": "Growth Agency",
            "required_skills": ["SEO", "Social Media", "Content"],
            "description": "Drive social media campaigns and marketing operations."
        },
        {
            "_id": ObjectId(),
            "title": "Finance & Investment Intern",
            "domain": "Finance & Accounting",
            "company": "Capital Firm",
            "required_skills": ["Financial Analysis", "Accounting"],
            "description": "Support financial modeling and accounting reviews."
        }
    ]

    recs = rank_personalized_recommendations(student, test_internships)

    # Expected: Frontend developer is recommended and ranked high. Marketing and Finance excluded.
    assert len(recs) == 1, f"Expected 1 recommendation, got {len(recs)}"
    assert recs[0]["title"] == "Frontend Developer Intern"
    assert recs[0]["readiness_score"] == 100.0
    assert recs[0]["matched_skills"] == ["HTML", "CSS", "JavaScript", "React"]
    print(f"PASS: Scenario A passed (Frontend recommended, unrelated Finance & Marketing excluded)")

def test_scenario_b_multiple_domains():
    print("--- 4. Testing Scenario B: Multiple selected domains (AI/ML and Web Development) ---")
    student = {
        "name": "Jordan Multi",
        "preferred_domains": ["AI/ML", "Web Development"],
        "skills": ["Python", "React", "SQL"]
    }

    test_internships = [
        {
            "_id": ObjectId(),
            "title": "Machine Learning Engineer Intern",
            "domain": "Machine Learning",
            "company": "AI Labs",
            "required_skills": ["Python", "SQL", "Machine Learning"],
            "description": "Develop predictive ML pipelines and query database features."
        },
        {
            "_id": ObjectId(),
            "title": "React Frontend Developer Intern",
            "domain": "It Jobs",
            "company": "WebWorks",
            "required_skills": ["React", "JavaScript"],
            "description": "Build high performance React web apps."
        },
        {
            "_id": ObjectId(),
            "title": "HR Operations Intern",
            "domain": "Human Resources",
            "company": "HR Corp",
            "required_skills": ["Recruitment", "Communication"],
            "description": "Assist talent acquisition and scheduling."
        }
    ]

    recs = rank_personalized_recommendations(student, test_internships)
    assert len(recs) == 2, f"Expected 2 recommendations (ML + React), got {len(recs)}"
    titles = [r["title"] for r in recs]
    assert "Machine Learning Engineer Intern" in titles
    assert "React Frontend Developer Intern" in titles
    assert "HR Operations Intern" not in titles
    print("PASS: Scenario B passed (Both AI/ML and Web Development opportunities included, HR excluded)")

def test_scenario_c_strong_domain_with_missing_skills():
    print("--- 5. Testing Scenario C: Strong domain match with missing skills ---")
    student = {
        "name": "Sam Backend",
        "preferred_domains": ["Backend Development"],
        "skills": ["Python", "SQL"]
    }

    internship = {
        "_id": ObjectId(),
        "title": "Backend Developer Intern",
        "domain": "Backend Engineering",
        "company": "Serverless Co",
        "required_skills": ["Python", "FastAPI", "MongoDB"],
        "description": "Architect scalable backend microservices using Python and FastAPI with MongoDB."
    }

    recs = rank_personalized_recommendations(student, [internship])
    assert len(recs) == 1, "Internship in preferred domain should be recommended even with skill gaps"
    rec = recs[0]
    assert rec["title"] == "Backend Developer Intern"
    assert "Python" in rec["matched_skills"]
    assert "FastAPI" in rec["missing_skills"]
    assert "MongoDB" in rec["missing_skills"]
    assert rec["readiness_score"] < 100.0
    print(f"PASS: Scenario C passed (Recommended despite gaps; missing skills: {rec['missing_skills']})")

def test_scenario_d_skills_match_but_domain_does_not():
    print("--- 6. Testing Scenario D: Skills match but domain does not (Sales Job with Python/SQL) ---")
    student = {
        "name": "Taylor DataScientist",
        "preferred_domains": ["Data Science"],
        "skills": ["Python", "SQL"]
    }

    sales_internship = {
        "_id": ObjectId(),
        "title": "Inside Sales & Business Representative Intern",
        "domain": "Sales & Customer Success",
        "company": "Cold Outreach Inc",
        "required_skills": ["Sales", "Communication", "Lead Generation"],
        "description": "Cold calling and outbound sales leads. Basic familiarity with Python or SQL spreadsheets is a minor bonus."
    }

    recs = rank_personalized_recommendations(student, [sales_internship])
    assert len(recs) == 0, "Sales internship must NOT be recommended to a Data Science student"
    print("PASS: Scenario D passed (Incidental skill mention in Sales job does NOT rank or recommend)")

def test_scenario_e_no_preferred_domain_selected():
    print("--- 7. Testing Scenario E: No preferred domain selected (General Discovery) ---")
    student = {
        "name": "New Student",
        "preferred_domains": [],
        "skills": ["Python"]
    }

    test_internships = [
        {
            "_id": ObjectId(),
            "title": "Python Scripting Intern",
            "domain": "It Jobs",
            "company": "Tooling Corp",
            "required_skills": ["Python"],
            "description": "Write internal Python automation scripts."
        },
        {
            "_id": ObjectId(),
            "title": "Marketing Intern",
            "domain": "Marketing & Advertising",
            "company": "Promo Ltd",
            "required_skills": ["Marketing"],
            "description": "General marketing support."
        }
    ]

    recs = rank_personalized_recommendations(student, test_internships)
    assert len(recs) == 2, f"Expected 2 general recommendations, got {len(recs)}"
    assert recs[0]["title"] == "Python Scripting Intern"
    print("PASS: Scenario E passed (General discovery preserved without empty results)")

def test_scenario_f_profile_update_persistence():
    print("--- 8. Testing Scenario F: Dynamic profile update persistence ---")
    test_profile_id = ObjectId()
    doc = {
        "_id": test_profile_id,
        "name": "Dynamic Student",
        "email": "dynamic@test.com",
        "phone": "9999999999",
        "city": "Bengaluru",
        "state": "Karnataka",
        "country": "India",
        "skills": ["Python"],
        "preferred_domains": ["Backend Development"],
        "education": [{"degree": "B.Tech", "branch": "CSE", "college": "Univ", "graduation_year": 2026}],
        "profile_completed": True
    }
    student_profiles_collection.insert_one(doc)

    try:
        # 1. Fetch recommendations with Backend Development
        loaded = student_profiles_collection.find_one({"_id": test_profile_id})
        assert loaded["preferred_domains"] == ["Backend Development"]

        backend_item = {
            "_id": ObjectId(),
            "title": "Backend Intern",
            "domain": "Backend Engineering",
            "company": "BE Inc",
            "required_skills": ["Python"],
            "description": "Python APIs"
        }
        recs1 = rank_personalized_recommendations(loaded, [backend_item])
        assert len(recs1) == 1

        # 2. Update profile to Cybersecurity
        student_profiles_collection.update_one(
            {"_id": test_profile_id},
            {"$set": {"preferred_domains": ["Cybersecurity"]}}
        )
        updated = student_profiles_collection.find_one({"_id": test_profile_id})
        assert updated["preferred_domains"] == ["Cybersecurity"]

        # Backend item should now be excluded since Cybersecurity is the preferred domain
        recs2 = rank_personalized_recommendations(updated, [backend_item])
        assert len(recs2) == 0

        # A Cybersecurity item should now match!
        cyber_item = {
            "_id": ObjectId(),
            "title": "SOC Security Intern",
            "domain": "Cybersecurity",
            "company": "CyberSec Global",
            "required_skills": ["Python", "Network Security"],
            "description": "Threat analysis and Python scripts"
        }
        recs3 = rank_personalized_recommendations(updated, [backend_item, cyber_item])
        assert len(recs3) == 1
        assert recs3[0]["title"] == "SOC Security Intern"
        print("PASS: Scenario F passed (Profile updates immediately take effect on recommendations)")

    finally:
        student_profiles_collection.delete_one({"_id": test_profile_id})

if __name__ == "__main__":
    print("\n==================================================")
    print("RUNNING PERSONALIZED RECOMMENDATION TEST SUITE")
    print("==================================================")
    test_selectable_domain_options()
    test_domain_aliases_and_subdomain_relationships()
    test_scenario_a_single_domain()
    test_scenario_b_multiple_domains()
    test_scenario_c_strong_domain_with_missing_skills()
    test_scenario_d_skills_match_but_domain_does_not()
    test_scenario_e_no_preferred_domain_selected()
    test_scenario_f_profile_update_persistence()
    print("\n==================================================")
    print("ALL 8 PERSONALIZED RECOMMENDATION TESTS PASSED!")
    print("==================================================")
