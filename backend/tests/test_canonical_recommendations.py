import os
import sys
os.environ["GEMINI_API_KEY"] = ""

from services.skill_classification import (
    classify_skill,
    is_project_addressable,
    classify_missing_skills,
    get_known_learning_source
)
from services.skill_gap import identify_skill_gaps
from services.project_recommendation_engine import get_project_recommendations_for_internship
from services.internship_taxonomy.role_normalizer import derive_display_role_title


def test_1_soft_skill_only():
    student_skills = ["Python"]
    required_skills = ["Python", "Communication"]
    internship = {
        "_id": "test_id_1",
        "title": "Software Intern",
        "company": "Tech Corp",
        "domain": "Software Engineering",
        "required_skills": required_skills,
        "description": "Software engineering intern position requiring communication."
    }
    student = {"name": "Test Student", "skills": student_skills}

    gap = identify_skill_gaps(student_skills, required_skills)
    assert "Communication" in gap["missing_skills"], "Communication must remain in missing_skills"
    assert gap["project_addressable_missing_skills"] == [], "Communication is soft skill, project_addressable must be empty"
    assert "Communication" in gap["soft_skills_to_improve"]

    rec = get_project_recommendations_for_internship(student_skills, internship, student)
    assert rec["recommended_projects"] == [], "Soft skill Communication must NOT produce project recommendations"
    assert get_known_learning_source("Communication") is None, "Soft skill must have NO learning source attached"
    print("PASS: TEST 1 — SOFT SKILL ONLY (Communication produces 0 projects and 0 learning sources)")


def test_2_multiple_soft_skills():
    student_skills = []
    required_skills = ["Communication", "Teamwork", "Leadership"]
    internship = {
        "_id": "test_id_2",
        "title": "Management Intern",
        "company": "Biz Corp",
        "domain": "Management",
        "required_skills": required_skills,
        "description": "General management internship requiring leadership and teamwork."
    }
    student = {"name": "Test Student", "skills": student_skills}

    gap = identify_skill_gaps(student_skills, required_skills)
    assert len(gap["missing_skills"]) == 3
    assert gap["project_addressable_missing_skills"] == []
    assert set(gap["soft_skills_to_improve"]) == {"Communication", "Teamwork", "Leadership"}

    rec = get_project_recommendations_for_internship(student_skills, internship, student)
    assert rec["recommended_projects"] == []
    for s in required_skills:
        assert get_known_learning_source(s) is None, f"{s} must have no learning source"
    print("PASS: TEST 2 — MULTIPLE SOFT SKILLS (Communication, Teamwork, Leadership produce 0 projects & 0 learning sources)")


def test_3_technical_skill():
    student_skills = ["HTML", "CSS"]
    required_skills = ["HTML", "CSS", "MongoDB"]
    internship = {
        "_id": "test_id_3",
        "title": "Full Stack Developer Intern",
        "company": "Data Corp",
        "domain": "Full Stack Development",
        "required_skills": required_skills,
        "description": "Full stack web developer building MongoDB web applications."
    }
    student = {"name": "Test Student", "skills": student_skills}

    gap = identify_skill_gaps(student_skills, required_skills)
    assert gap["project_addressable_missing_skills"] == ["MongoDB"]

    rec = get_project_recommendations_for_internship(student_skills, internship, student)
    assert len(rec["recommended_projects"]) > 0, "Technical skill MongoDB should produce project recommendations"

    src = get_known_learning_source("MongoDB")
    assert src is not None, "MongoDB should have known learning source"
    assert "mongodb.com" in src["url"]
    print(f"PASS: TEST 3 — TECHNICAL SKILL (MongoDB produces projects & known source: {src['url']})")


def test_4_mixed_skills():
    student_skills = ["HTML", "CSS"]
    required_skills = ["HTML", "CSS", "MongoDB", "Communication", "Teamwork"]
    internship = {
        "_id": "test_id_4",
        "title": "Full Stack Intern",
        "company": "Web Inc",
        "domain": "Full Stack Development",
        "required_skills": required_skills,
        "description": "Full stack internship requiring MongoDB, Communication, and Teamwork."
    }
    student = {"name": "Test Student", "skills": student_skills}

    gap = identify_skill_gaps(student_skills, required_skills)
    assert set(gap["missing_skills"]) == {"MongoDB", "Communication", "Teamwork"}
    assert gap["project_addressable_missing_skills"] == ["MongoDB"]
    assert set(gap["soft_skills_to_improve"]) == {"Communication", "Teamwork"}

    rec = get_project_recommendations_for_internship(student_skills, internship, student)
    assert len(rec["recommended_projects"]) > 0
    # Check projects cover ONLY MongoDB, never Communication or Teamwork
    for proj in rec["recommended_projects"]:
        for sk in proj.get("covered_skills", []):
            assert sk.lower() not in ["communication", "teamwork"], f"Project covered skill {sk} should not be soft skill"

    assert get_known_learning_source("Communication") is None
    assert get_known_learning_source("Teamwork") is None
    assert get_known_learning_source("MongoDB") is not None
    print("PASS: TEST 4 — MIXED SKILLS (MongoDB isolated for projects, soft skills isolated for skills to improve without sources)")


def test_5_operational_skills():
    student_skills = []
    required_skills = ["System Monitoring", "Documentation", "Communication"]
    internship = {
        "_id": "test_id_5",
        "title": "Operations Intern",
        "company": "Ops Corp",
        "domain": "IT Operations",
        "required_skills": required_skills,
        "description": "IT operations monitoring and process compliance."
    }
    student = {"name": "Test Student", "skills": student_skills}

    gap = identify_skill_gaps(student_skills, required_skills)
    assert gap["project_addressable_missing_skills"] == []

    rec = get_project_recommendations_for_internship(student_skills, internship, student)
    assert rec["recommended_projects"] == [], "Operational/soft skills must not generate software projects"
    print("PASS: TEST 5 — OPERATIONAL SKILLS (System Monitoring, Documentation, Communication produce 0 software projects)")


def test_6_eligibility_requirements():
    student_skills = []
    required_skills = ["B.Tech", "MCA", "Any Graduate"]
    internship = {
        "_id": "test_id_6",
        "title": "Graduate Trainee",
        "company": "Edu Corp",
        "domain": "General",
        "required_skills": required_skills,
        "description": "Graduate trainee opening for B.Tech / MCA candidates."
    }
    student = {"name": "Test Student", "skills": student_skills}

    gap = identify_skill_gaps(student_skills, required_skills)
    assert gap["project_addressable_missing_skills"] == []

    rec = get_project_recommendations_for_internship(student_skills, internship, student)
    assert rec["recommended_projects"] == []
    print("PASS: TEST 6 — ELIGIBILITY REQUIREMENTS (B.Tech, MCA, Any Graduate produce 0 software projects)")


def test_7_title_generic_with_evidence():
    src_title = "Apprentice"
    desc = "Responsible for Adani ILHBS baggage handling system operations and baggage sorting."
    derived = derive_display_role_title(src_title, desc)
    assert src_title == "Apprentice", "Original source title must be preserved"
    assert derived == "Baggage Handling System Apprentice", f"Derived title expected 'Baggage Handling System Apprentice', got '{derived}'"
    print(f"PASS: TEST 7 — TITLE GENERIC WITH EVIDENCE (Source: '{src_title}', Derived: '{derived}')")


def test_8_title_already_specific():
    src_title = "Machine Learning Intern"
    desc = "Build deep learning models using PyTorch."
    derived = derive_display_role_title(src_title, desc)
    assert src_title == "Machine Learning Intern"
    assert derived == "Machine Learning Intern", f"Specific title should remain unchanged, got '{derived}'"
    print(f"PASS: TEST 8 — TITLE ALREADY SPECIFIC (Source: '{src_title}', Derived: '{derived}')")


def test_9_title_generic_without_evidence():
    src_title = "Intern"
    desc = "General office duties and administrative support."
    derived = derive_display_role_title(src_title, desc)
    assert src_title == "Intern"
    assert derived == "Intern", f"Generic title without evidence must remain original title, got '{derived}'"
    print(f"PASS: TEST 9 — TITLE GENERIC WITHOUT EVIDENCE (Source: '{src_title}', Derived: '{derived}')")


def test_10_internship_switching_isolation():
    student_skills = ["Python"]

    internship_A = {
        "_id": "internship_A_123",
        "title": "Machine Learning Intern",
        "company": "AI Labs",
        "domain": "Machine Learning",
        "required_skills": ["Python", "PyTorch"],
        "description": "PyTorch ML internship."
    }

    internship_B = {
        "_id": "internship_B_456",
        "title": "Frontend Intern",
        "company": "Web Studio",
        "domain": "Frontend Development",
        "required_skills": ["React", "CSS"],
        "description": "React frontend position."
    }

    student = {"name": "Test Student", "skills": student_skills}

    rec_A = get_project_recommendations_for_internship(student_skills, internship_A, student)
    rec_B = get_project_recommendations_for_internship(student_skills, internship_B, student)

    assert rec_A["internship_id"] == "internship_A_123"
    assert rec_B["internship_id"] == "internship_B_456"
    assert rec_A["internship_title"] == "Machine Learning Intern"
    assert rec_B["internship_title"] == "Frontend Intern"
    assert set(rec_A["project_addressable_missing_skills"]) == {"PyTorch"}
    assert set(rec_B["project_addressable_missing_skills"]) == {"React", "CSS"}
    print("PASS: TEST 10 — INTERNSHIP SWITCHING ISOLATION (Internship A and B data strictly isolated by ID)")


if __name__ == "__main__":
    print("\n==================================================")
    print("RUNNING CANONICAL SYSTEM ACCEPTANCE TEST SUITE")
    print("==================================================")
    test_1_soft_skill_only()
    test_2_multiple_soft_skills()
    test_3_technical_skill()
    test_4_mixed_skills()
    test_5_operational_skills()
    test_6_eligibility_requirements()
    test_7_title_generic_with_evidence()
    test_8_title_already_specific()
    test_9_title_generic_without_evidence()
    test_10_internship_switching_isolation()
    print("\n==================================================")
    print("ALL 10 CANONICAL ACCEPTANCE TESTS PASSED SUCCESSFULLY!")
    print("==================================================")
