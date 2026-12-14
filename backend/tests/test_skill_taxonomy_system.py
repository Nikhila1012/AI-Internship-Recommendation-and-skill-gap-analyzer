import os
import sys

# Ensure fast deterministic test execution without external API delays
os.environ["GEMINI_API_KEY"] = ""

from services.skill_taxonomy import (
    classify_skill,
    get_canonical_skill_name,
    get_category_rules,
    filter_project_addressable_skills,
    categorize_skills_for_recommendation
)
from services.learning_resources import get_learning_sources_for_skill
from services.project_recommendation_engine import get_project_recommendations_for_internship


def test_a_microsoft_excel():
    """
    TEST A: Microsoft Excel classification & behavior rules.
    Expected: category = operational_workplace, recommended_skill = True, learning_source_allowed = True, project_eligible = False
    """
    res = classify_skill("Microsoft Excel")
    assert res["canonical_skill"] == "Microsoft Excel"
    assert res["category"] == "operational_workplace"
    assert res["recommended_skill"] is True
    assert res["learning_source_allowed"] is True
    assert res["project_eligible"] is False

    # Also test alias 'ms excel'
    res_alias = classify_skill("ms excel")
    assert res_alias["canonical_skill"] == "Microsoft Excel"
    assert res_alias["project_eligible"] is False

    sources = get_learning_sources_for_skill("Microsoft Excel")
    assert len(sources) > 0, "Microsoft Excel should return verified learning sources"
    assert "microsoft.com" in sources[0]["url"].lower()
    print("PASS: TEST A — Microsoft Excel (operational_workplace: recommended=True, learning_allowed=True, project_eligible=False)")


def test_b_communication():
    """
    TEST B: Communication classification & behavior rules.
    Expected: category = soft_skill, recommended_skill = True, learning_source_allowed = False, project_eligible = False
    """
    res = classify_skill("Communication")
    assert res["canonical_skill"] == "Communication"
    assert res["category"] == "soft_skill"
    assert res["recommended_skill"] is True
    assert res["learning_source_allowed"] is False
    assert res["project_eligible"] is False

    # Test alias 'strong written communication'
    res_alias = classify_skill("strong written communication")
    assert res_alias["canonical_skill"] == "Communication"
    assert res_alias["learning_source_allowed"] is False

    sources = get_learning_sources_for_skill("Communication")
    assert sources == [], "Soft skill Communication MUST return 0 learning sources"
    print("PASS: TEST B — Communication (soft_skill: recommended=True, learning_allowed=False, project_eligible=False)")


def test_c_python():
    """
    TEST C: Python classification & behavior rules.
    Expected: category = technical_project_addressable, recommended_skill = True, learning_source_allowed = True, project_eligible = True
    """
    res = classify_skill("Python")
    assert res["canonical_skill"] == "Python"
    assert res["category"] == "technical_project_addressable"
    assert res["recommended_skill"] is True
    assert res["learning_source_allowed"] is True
    assert res["project_eligible"] is True

    sources = get_learning_sources_for_skill("Python")
    assert len(sources) > 0
    assert "python.org" in sources[0]["url"].lower()
    print("PASS: TEST C — Python (technical_project_addressable: recommended=True, learning_allowed=True, project_eligible=True)")


def test_d_btech_eligibility():
    """
    TEST D: B.Tech eligibility classification & behavior rules.
    Expected: category = eligibility_non_skill, recommended_skill = False, learning_source_allowed = False, project_eligible = False
    """
    res = classify_skill("B.Tech")
    assert res["category"] == "eligibility_non_skill"
    assert res["recommended_skill"] is False
    assert res["learning_source_allowed"] is False
    assert res["project_eligible"] is False
    print("PASS: TEST D — B.Tech (eligibility_non_skill: recommended=False, learning_allowed=False, project_eligible=False)")


def test_e_unknown_skill():
    """
    TEST E: Unknown skill handling.
    Expected: No unsafe automatic project recommendation (project_eligible = False, classification_source = 'unknown')
    """
    res = classify_skill("Specialized Enterprise Platform X99")
    assert res["category"] == "unknown"
    assert res["project_eligible"] is False, "Unknown skill MUST NOT be automatically marked project_eligible"
    assert res["learning_source_allowed"] is False, "Unknown skill MUST NOT attach unverified learning sources"
    assert res["classification_source"] == "unknown"

    sources = get_learning_sources_for_skill("Specialized Enterprise Platform X99")
    assert sources == [], "Unknown skill MUST NOT return fake learning sources"
    print("PASS: TEST E — Unknown Skill (safe fallback: project_eligible=False, learning_allowed=False, classification_source='unknown')")


def test_f_mixed_python_communication_excel():
    """
    TEST F: Mixed input (Python + Communication + Microsoft Excel)
    Expected:
    - Recommended Skills: Python, Communication, Microsoft Excel
    - Learning sources: Python (yes), Communication (none), Microsoft Excel (yes)
    - Project-addressable: Python ONLY (Microsoft Excel and Communication MUST NOT enter project matching)
    """
    missing = ["Python", "Communication", "Microsoft Excel"]
    cat_res = categorize_skills_for_recommendation(missing)

    assert set(cat_res["recommended_skills"]) == {"Python", "Communication", "Microsoft Excel"}
    assert cat_res["project_addressable_missing_skills"] == ["Python"]
    assert "Communication" in cat_res["soft_skills_to_improve"]
    assert "Microsoft Excel" in cat_res["operational_skills_to_improve"]

    python_src = get_learning_sources_for_skill("Python")
    comm_src = get_learning_sources_for_skill("Communication")
    excel_src = get_learning_sources_for_skill("Microsoft Excel")

    assert len(python_src) > 0, "Python should have learning source"
    assert comm_src == [], "Communication MUST have 0 learning sources"
    assert len(excel_src) > 0, "Microsoft Excel should have learning source"

    student = {"name": "Test Student", "skills": []}
    internship = {
        "_id": "test_mixed_1",
        "title": "Data Analyst Intern",
        "company": "Corp X",
        "domain": "Software Engineering",
        "required_skills": missing,
        "description": "Position requiring Python, Communication, and Microsoft Excel."
    }

    rec = get_project_recommendations_for_internship(student["skills"], internship, student)
    assert rec["project_addressable_missing_skills"] == ["Python"]

    # Verify no project claims to cover Communication or Microsoft Excel
    for proj in rec["recommended_projects"]:
        for covered in proj.get("covered_skills", []):
            assert covered.lower() not in ["communication", "microsoft excel"], f"Project covered skill '{covered}' is not project eligible"

    print("PASS: TEST F — Mixed Python + Communication + Microsoft Excel (Python isolated for projects; Communication & Excel excluded from project matching)")


def test_alias_normalization():
    """
    TEST: Centralized Alias Normalization.
    """
    assert get_canonical_skill_name("mongo db") == "MongoDB"
    assert get_canonical_skill_name("reactjs") == "React"
    assert get_canonical_skill_name("good communication") == "Communication"
    assert get_canonical_skill_name("ms excel") == "Microsoft Excel"
    assert get_canonical_skill_name("ml") == "Machine Learning"
    print("PASS: TEST — Alias Normalization ('mongo db'->'MongoDB', 'reactjs'->'React', 'ms excel'->'Microsoft Excel')")


if __name__ == "__main__":
    print("\n==================================================")
    print("RUNNING CONFIGURATION-DRIVEN TAXONOMY TEST SUITE")
    print("==================================================")
    test_a_microsoft_excel()
    test_b_communication()
    test_c_python()
    test_d_btech_eligibility()
    test_e_unknown_skill()
    test_f_mixed_python_communication_excel()
    test_alias_normalization()
    print("\n==================================================")
    print("ALL TAXONOMY CONFIGURATION TESTS PASSED SUCCESSFULLY!")
    print("==================================================")
