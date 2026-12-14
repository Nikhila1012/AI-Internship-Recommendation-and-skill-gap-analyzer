import os
import sys

# Suppress external API calls during testing
os.environ["GEMINI_API_KEY"] = ""

from services.skill_taxonomy import (
    classify_skill,
    get_canonical_skill_name,
    categorize_skills_for_recommendation,
    build_recommended_skills_response,
    filter_project_addressable_skills
)
from services.skill_gap import identify_skill_gaps
from services.recommendation import calculate_skill_match
from services.learning_resources import get_learning_sources_for_skill
from services.project_recommendation_engine import get_project_recommendations_for_internship
from services.what_if import calculate_what_if_readiness


def test_acceptance_a_technical_skill():
    """
    Test A — Technical skill
    Missing: Python.
    Expected:
    - Python appears under Recommended Skills.
    - A learning source appears only if known and appropriate.
    - Python may generate project recommendations.
    """
    student_skills = []
    required_skills = ["Python"]
    context = {"domain": "Software Engineering", "title": "Python Developer Intern"}

    gap = identify_skill_gaps(student_skills, required_skills, context=context)
    assert "Python" in gap["missing_skills"]

    rec_items = build_recommended_skills_response(gap["missing_skills"], context=context)
    rec_skills = [item["skill"] for item in rec_items]
    assert "Python" in rec_skills

    python_item = next(item for item in rec_items if item["skill"] == "Python")
    assert python_item["category"] == "technical_project_addressable"
    assert python_item["project_eligible"] is True
    assert python_item["learning_source_allowed"] is True
    assert len(python_item["learning_sources"]) > 0
    assert "python.org" in python_item["learning_sources"][0]["url"]

    internship = {
        "_id": "int_tech_py",
        "title": "Python Developer Intern",
        "company": "PyCorp",
        "domain": "Software Engineering",
        "required_skills": required_skills,
        "description": "Python backend developer position."
    }
    student = {"name": "Test Student", "skills": student_skills}
    proj_rec = get_project_recommendations_for_internship(student_skills, internship, student)
    assert "Python" in proj_rec["project_addressable_missing_skills"]
    assert len(proj_rec["recommended_projects"]) > 0
    print("PASS: Test A — Technical skill (Python recommended, official docs attached, projects generated)")


def test_acceptance_b_operational_skills():
    """
    Test B — Operational skills
    Missing: Microsoft Excel and Data Entry & Documentation.
    Expected:
    - Both appear under Recommended Skills.
    - Appropriate learning sources appear only if available.
    - Neither automatically generates projects.
    """
    student_skills = []
    required_skills = ["Microsoft Excel", "Data Entry & Documentation"]
    context = {"domain": "Operations", "title": "Operations & Data Entry Intern"}

    gap = identify_skill_gaps(student_skills, required_skills, context=context)
    assert "Microsoft Excel" in gap["missing_skills"]
    assert "Data Entry & Documentation" in gap["missing_skills"]

    rec_items = build_recommended_skills_response(gap["missing_skills"], context=context)
    rec_skills = [item["skill"] for item in rec_items]
    assert "Microsoft Excel" in rec_skills
    assert "Data Entry & Documentation" in rec_skills

    excel_item = next(item for item in rec_items if item["skill"] == "Microsoft Excel")
    assert excel_item["category"] == "operational_workplace"
    assert excel_item["project_eligible"] is False
    assert excel_item["learning_source_allowed"] is True
    assert len(excel_item["learning_sources"]) > 0
    assert "support.microsoft.com" in excel_item["learning_sources"][0]["url"]

    data_entry_item = next(item for item in rec_items if item["skill"] == "Data Entry & Documentation")
    assert data_entry_item["category"] == "operational_workplace"
    assert data_entry_item["project_eligible"] is False
    assert data_entry_item["learning_sources"] == []  # No fabricated source!

    # Neither automatically generates projects
    internship = {
        "_id": "int_ops_excel",
        "title": "Operations & Data Entry Intern",
        "company": "Ops Corp",
        "domain": "Operations",
        "required_skills": required_skills,
        "description": "Office operations and document tracking."
    }
    student = {"name": "Test Student", "skills": student_skills}
    proj_rec = get_project_recommendations_for_internship(student_skills, internship, student)
    assert proj_rec["project_addressable_missing_skills"] == []
    assert proj_rec["recommended_projects"] == []
    print("PASS: Test B — Operational skills (Excel & Data Entry recommended, Excel has official doc, 0 projects generated)")


def test_acceptance_c_soft_skills():
    """
    Test C — Soft skills
    Missing: Communication, Teamwork, Leadership.
    Expected:
    - All three appear under Recommended Skills.
    - Learning sources are empty.
    - Projects are empty when these are the only missing skills.
    """
    student_skills = []
    required_skills = ["Communication", "Teamwork", "Leadership"]
    context = {"domain": "Business", "title": "Associate Intern"}

    gap = identify_skill_gaps(student_skills, required_skills, context=context)
    assert set(gap["missing_skills"]) == {"Communication", "Teamwork", "Leadership"}

    rec_items = build_recommended_skills_response(gap["missing_skills"], context=context)
    rec_skills = {item["skill"] for item in rec_items}
    assert rec_skills == {"Communication", "Teamwork", "Leadership"}

    for item in rec_items:
        assert item["category"] == "soft_skill"
        assert item["learning_source_allowed"] is False
        assert item["learning_sources"] == [], f"Soft skill {item['skill']} must have 0 learning sources"
        assert item["project_eligible"] is False

    internship = {
        "_id": "int_soft_biz",
        "title": "Associate Intern",
        "company": "Biz Group",
        "domain": "Business",
        "required_skills": required_skills,
        "description": "General business coordination and client meetings."
    }
    student = {"name": "Test Student", "skills": student_skills}
    proj_rec = get_project_recommendations_for_internship(student_skills, internship, student)
    assert proj_rec["project_addressable_missing_skills"] == []
    assert proj_rec["recommended_projects"] == []
    print("PASS: Test C — Soft skills (Communication, Teamwork, Leadership recommended, 0 learning sources, 0 projects)")


def test_acceptance_d_mixed_skills():
    """
    Test D — Mixed skills
    Missing: MongoDB, Microsoft Excel, Communication.
    Expected:
    - All three appear under Recommended Skills.
    - Learning sources follow category permissions.
    - Only MongoDB is eligible for project recommendations.
    """
    student_skills = []
    required_skills = ["MongoDB", "Microsoft Excel", "Communication"]
    context = {"domain": "Information Technology", "title": "IT Assistant Intern"}

    gap = identify_skill_gaps(student_skills, required_skills, context=context)
    assert set(gap["missing_skills"]) == {"MongoDB", "Microsoft Excel", "Communication"}
    assert gap["project_addressable_missing_skills"] == ["MongoDB"]

    rec_items = build_recommended_skills_response(gap["missing_skills"], context=context)
    rec_map = {item["skill"]: item for item in rec_items}
    assert set(rec_map.keys()) == {"MongoDB", "Microsoft Excel", "Communication"}

    # MongoDB: technical_project_addressable, learning_allowed=True, has learning sources, project_eligible=True
    assert rec_map["MongoDB"]["category"] == "technical_project_addressable"
    assert rec_map["MongoDB"]["project_eligible"] is True
    assert rec_map["MongoDB"]["learning_source_allowed"] is True
    assert len(rec_map["MongoDB"]["learning_sources"]) > 0

    # Microsoft Excel: operational_workplace, learning_allowed=True, has learning sources, project_eligible=False
    assert rec_map["Microsoft Excel"]["category"] == "operational_workplace"
    assert rec_map["Microsoft Excel"]["project_eligible"] is False
    assert rec_map["Microsoft Excel"]["learning_source_allowed"] is True
    assert len(rec_map["Microsoft Excel"]["learning_sources"]) > 0

    # Communication: soft_skill, learning_allowed=False, 0 sources, project_eligible=False
    assert rec_map["Communication"]["category"] == "soft_skill"
    assert rec_map["Communication"]["project_eligible"] is False
    assert rec_map["Communication"]["learning_source_allowed"] is False
    assert rec_map["Communication"]["learning_sources"] == []

    # Project recommendation isolation: only MongoDB generates projects
    internship = {
        "_id": "int_mixed_123",
        "title": "IT Assistant Intern",
        "company": "IT Corp",
        "domain": "Information Technology",
        "required_skills": required_skills,
        "description": "IT database maintenance and office reporting."
    }
    student = {"name": "Test Student", "skills": student_skills}
    proj_rec = get_project_recommendations_for_internship(student_skills, internship, student)
    assert proj_rec["project_addressable_missing_skills"] == ["MongoDB"]
    assert len(proj_rec["recommended_projects"]) > 0

    # Verify no recommended project covers Communication or Excel
    for p in proj_rec["recommended_projects"]:
        for c in p.get("covered_skills", []):
            assert c.lower() not in ["communication", "microsoft excel"], f"Skill {c} should not be project-covered"

    print("PASS: Test D — Mixed skills (MongoDB, Excel, Communication all recommended with proper permissions, MongoDB only for projects)")


def test_acceptance_e_eligibility_requirements():
    """
    Test E — Eligibility requirements
    Requirements include B.Tech, MCA, or Any Graduate.
    Expected:
    - These are not treated as missing skills.
    - No project or learning source is generated for them.
    """
    student_skills = []
    required_skills = ["B.Tech", "MCA", "Any Graduate"]
    context = {"domain": "General", "title": "Graduate Apprentice"}

    gap = identify_skill_gaps(student_skills, required_skills, context=context)
    assert gap["missing_skills"] == [], "Eligibility criteria must NOT be treated as missing skills"
    assert gap["project_addressable_missing_skills"] == []
    assert set(gap["eligibility_requirements"]) == {"B.Tech", "MCA", "Any Graduate"}

    rec_items = build_recommended_skills_response(gap["missing_skills"], context=context)
    assert rec_items == [], "Eligibility criteria must NOT appear as Recommended Skills"

    internship = {
        "_id": "int_grad_appr",
        "title": "Graduate Apprentice",
        "company": "General Corp",
        "domain": "General",
        "required_skills": required_skills,
        "description": "Apprenticeship for B.Tech/MCA/Any Graduate candidates."
    }
    student = {"name": "Test Student", "skills": student_skills}
    proj_rec = get_project_recommendations_for_internship(student_skills, internship, student)
    assert proj_rec["project_addressable_missing_skills"] == []
    assert proj_rec["recommended_projects"] == []
    print("PASS: Test E — Eligibility requirements (B.Tech, MCA, Any Graduate excluded from missing skills, recommended skills, and projects)")


def test_acceptance_f_unknown_skill():
    """
    Test F — Unknown skill
    Expected:
    - A genuine unknown requirement remains visible in the Skill Gap.
    - It is not automatically assigned project eligibility.
    - No fabricated learning source is returned.
    """
    student_skills = []
    unknown_term = "Autonomous Drone Fleet Telemetry Protocol"
    required_skills = ["Python", unknown_term]
    context = {"domain": "Robotics", "title": "Drone Systems Intern"}

    gap = identify_skill_gaps(student_skills, required_skills, context=context)
    assert unknown_term in gap["missing_skills"], "Unknown skill must remain visible in the Skill Gap"

    rec_items = build_recommended_skills_response(gap["missing_skills"], context=context)
    unknown_item = next(item for item in rec_items if item["skill"] == unknown_term.title())
    assert unknown_item["category"] == "unknown"
    assert unknown_item["project_eligible"] is False, "Unknown skill MUST NOT be assumed project_eligible"
    assert unknown_item["learning_source_allowed"] is False
    assert unknown_item["learning_sources"] == [], "Unknown skill MUST NOT fabricate learning sources"

    internship = {
        "_id": "int_unknown_skill",
        "title": "Drone Systems Intern",
        "company": "AeroTech",
        "domain": "Robotics",
        "required_skills": required_skills,
        "description": "Drone software and telemetry development."
    }
    student = {"name": "Test Student", "skills": student_skills}
    proj_rec = get_project_recommendations_for_internship(student_skills, internship, student)
    # Python is addressable, unknown skill is not
    assert proj_rec["project_addressable_missing_skills"] == ["Python"]
    assert unknown_term not in proj_rec["project_addressable_missing_skills"]
    print("PASS: Test F — Unknown skill (visible in gap, not project_eligible, 0 fabricated sources)")


def test_acceptance_g_no_missing_skills():
    """
    Test G — No missing skills
    Expected:
    - No unnecessary Recommended Skills section.
    - Readiness follows the existing correct calculation rules (100%).
    """
    student_skills = ["Python", "FastAPI", "SQL"]
    required_skills = ["Python", "FastAPI", "SQL"]
    context = {"domain": "Software Engineering", "title": "Backend Intern"}

    gap = identify_skill_gaps(student_skills, required_skills, context=context)
    assert gap["missing_skills"] == []
    assert gap["matched_skills"] == 3

    rec_items = build_recommended_skills_response(gap["missing_skills"], context=context)
    assert rec_items == [], "When no skills are missing, recommended skills MUST be empty"

    match = calculate_skill_match(student_skills, required_skills)
    assert match["readiness_score"] == 100.0
    assert match["missing_skills"] == []
    print("PASS: Test G — No missing skills (empty recommendations, 100% readiness score)")


def test_acceptance_h_internship_switching():
    """
    Test H — Internship switching
    Expected:
    - Recommendations, skills, and resources refresh for the selected internship.
    - No stale recommendations from previous internship remain.
    """
    student_skills = ["Python"]

    internship_1 = {
        "_id": "int_111",
        "title": "Data Analyst Intern",
        "company": "Analytics Lab",
        "domain": "Data Analytics",
        "required_skills": ["Python", "Microsoft Excel", "Power BI"],
        "description": "Excel reporting and Power BI dashboards."
    }

    internship_2 = {
        "_id": "int_222",
        "title": "Frontend Intern",
        "company": "Design Studio",
        "domain": "Frontend Development",
        "required_skills": ["React", "CSS", "Communication"],
        "description": "React web interfaces."
    }

    # Evaluate Internship 1
    gap_1 = identify_skill_gaps(student_skills, internship_1["required_skills"], context={"domain": internship_1["domain"], "title": internship_1["title"]})
    rec_items_1 = build_recommended_skills_response(gap_1["missing_skills"], context={"domain": internship_1["domain"], "title": internship_1["title"]})
    skills_1 = {item["skill"] for item in rec_items_1}
    assert skills_1 == {"Microsoft Excel", "Power BI"}
    assert "React" not in skills_1
    assert "Communication" not in skills_1

    # Evaluate Internship 2 (Switching)
    gap_2 = identify_skill_gaps(student_skills, internship_2["required_skills"], context={"domain": internship_2["domain"], "title": internship_2["title"]})
    rec_items_2 = build_recommended_skills_response(gap_2["missing_skills"], context={"domain": internship_2["domain"], "title": internship_2["title"]})
    skills_2 = {item["skill"] for item in rec_items_2}
    assert skills_2 == {"React", "CSS", "Communication"}
    assert "Microsoft Excel" not in skills_2
    assert "Power BI" not in skills_2

    print("PASS: Test H — Internship switching (Recommendations refresh per internship without crosstalk)")


def test_what_if_compatibility():
    """
    Test What-If simulator compatibility with technical, domain, operational, and soft skills.
    """
    student_skills = []
    required_skills = ["Python", "Microsoft Excel", "Communication"]

    # Simulating gaining Communication (soft skill) improves readiness
    res_comm = calculate_what_if_readiness(student_skills, required_skills, ["Communication"])
    assert res_comm["current_readiness"] == 0.0
    assert res_comm["simulated_readiness"] == 33.33
    assert res_comm["newly_matched_skills"] == ["Communication"]

    # Simulating gaining Microsoft Excel (operational) improves readiness
    res_excel = calculate_what_if_readiness(student_skills, required_skills, ["Microsoft Excel"])
    assert res_excel["simulated_readiness"] == 33.33
    assert res_excel["newly_matched_skills"] == ["Microsoft Excel"]

    # Simulating gaining Python (technical) improves readiness
    res_py = calculate_what_if_readiness(student_skills, required_skills, ["Python"])
    assert res_py["simulated_readiness"] == 33.33

    print("PASS: What-If compatibility (Supported for technical, operational, and soft skills)")


if __name__ == "__main__":
    print("\n==================================================")
    print("RUNNING ALL ACCEPTANCE TESTS (TEST A THROUGH TEST H)")
    print("==================================================")
    test_acceptance_a_technical_skill()
    test_acceptance_b_operational_skills()
    test_acceptance_c_soft_skills()
    test_acceptance_d_mixed_skills()
    test_acceptance_e_eligibility_requirements()
    test_acceptance_f_unknown_skill()
    test_acceptance_g_no_missing_skills()
    test_acceptance_h_internship_switching()
    test_what_if_compatibility()
    print("==================================================")
    print("ALL ACCEPTANCE TESTS (A THROUGH H) PASSED!")
    print("==================================================\n")
