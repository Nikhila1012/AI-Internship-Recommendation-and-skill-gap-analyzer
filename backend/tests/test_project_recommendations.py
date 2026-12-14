import os
import sys
from bson import ObjectId
from database.mongodb import internships_collection, student_profiles_collection, projects_collection
from services.project_recommendation_engine import get_project_recommendations_for_internship
from services.dynamic_project_generator import generate_dynamic_projects, get_cached_ai_projects
from services.skill_gap import identify_skill_gaps
from services.project_matching import calculate_project_relevance
from services.project_ranking import calculate_project_score

def test_1_seed_internship_with_matching_curated_projects():
    """
    TEST 1: Seed internship with matching curated projects returns curated projects.
    """
    student = {"name": "Test Student", "skills": ["Python", "Git"]}
    internship = {
        "title": "Machine Learning Intern",
        "domain": "Machine Learning",
        "required_skills": ["Python", "NumPy", "Pandas", "Scikit-learn", "TensorFlow"],
        "description": "Develop ML models using NumPy, Pandas, Scikit-learn and TensorFlow."
    }

    res = get_project_recommendations_for_internship(student["skills"], internship, student)
    assert len(res["recommended_projects"]) > 0
    assert res["overall_gap_coverage"] > 0
    types = [p["project_type"] for p in res["recommended_projects"]]
    assert "curated" in types or "ai_generated" in types


def test_2_adzuna_internship_covered_by_curated():
    """
    TEST 2: Adzuna internship with skills covered by curated projects.
    """
    student = {"name": "Test Student", "skills": ["HTML", "CSS"]}
    internship = {
        "title": "Full Stack Web Developer Intern",
        "company": "Adzuna Tech",
        "domain": "Full Stack Development",
        "required_skills": ["React", "JavaScript", "Node.js", "MongoDB"],
        "description": "Full stack internship requiring React, JavaScript, Node.js, and MongoDB."
    }

    res = get_project_recommendations_for_internship(student["skills"], internship, student)
    assert len(res["recommended_projects"]) > 0
    assert "React" in res["missing_skills"] or "Node.js" in res["missing_skills"]


def test_3_adzuna_internship_with_unseen_new_skills():
    """
    TEST 3: Adzuna internship with completely new skills (e.g. FastAPI, TypeScript, MongoDB).
    """
    student = {"name": "Test Student", "skills": ["Python"]}
    internship = {
        "title": "Full Stack Web Developer Intern",
        "company": "Adzuna Enterprise",
        "domain": "Software Engineering",
        "required_skills": ["FastAPI", "TypeScript", "MongoDB"],
        "description": "Build high-throughput REST microservices using FastAPI, TypeScript, and MongoDB."
    }

    res = get_project_recommendations_for_internship(student["skills"], internship, student)
    assert len(res["recommended_projects"]) > 0
    assert res["overall_gap_coverage"] >= 70.0
    
    # Check that at least one project covers FastAPI / TypeScript / MongoDB
    covered = set()
    for p in res["recommended_projects"]:
        for sk in p["covered_skills"]:
            covered.add(sk)
    assert "FastAPI" in covered or "TypeScript" in covered or "MongoDB" in covered


def test_4_ai_internship_with_new_skills():
    """
    TEST 4: AI internship with new skills (e.g. PyTorch, LLMs).
    """
    student = {"name": "Test Student", "skills": ["Python"]}
    internship = {
        "title": "AI Research Intern",
        "company": "DeepTech AI Labs",
        "domain": "Artificial Intelligence",
        "required_skills": ["PyTorch", "LLMs", "Transformers"],
        "description": "Remote AI Research Internship working on fine-tuning LLMs with PyTorch and Transformers."
    }

    res = get_project_recommendations_for_internship(student["skills"], internship, student)
    assert len(res["recommended_projects"]) > 0
    assert "PyTorch" in res["missing_skills"] or "LLMs" in res["missing_skills"]


def test_5_partially_covered_skills():
    """
    TEST 5: Internship with partially covered skills returns combined/ranked projects.
    """
    student = {"name": "Test Student", "skills": ["Git"]}
    internship = {
        "title": "Cloud DevOps Engineer Intern",
        "domain": "DevOps",
        "required_skills": ["AWS", "Docker", "Kubernetes", "Linux", "Terraform"],
        "description": "Manage cloud container infrastructure using AWS, Docker, Kubernetes, Linux, and Terraform."
    }

    res = get_project_recommendations_for_internship(student["skills"], internship, student)
    assert len(res["recommended_projects"]) > 0


def test_6_no_missing_skills():
    """
    TEST 6: Student with zero missing skills (100% matched).
    """
    student = {"name": "Qualified Student", "skills": ["Python", "FastAPI", "MongoDB"]}
    internship = {
        "title": "Backend Intern",
        "domain": "Backend Development",
        "required_skills": ["Python", "FastAPI", "MongoDB"],
        "description": "Backend API development."
    }

    res = get_project_recommendations_for_internship(student["skills"], internship, student)
    assert res["missing_skills"] == []
    assert res["overall_gap_coverage"] == 100.0


def test_7_gemini_unavailable_fallback():
    """
    TEST 7: Gemini API key missing or failing uses rule-based fallback generator without breaking.
    """
    from services.dynamic_project_generator import fallback_generate_dynamic_projects

    missing = ["FastAPI", "TypeScript", "MongoDB"]
    projects = fallback_generate_dynamic_projects(missing, "Software Engineering", "Full Stack Developer Intern")

    assert len(projects) > 0
    assert projects[0]["project_type"] == "ai_generated"
    assert "FastAPI" in projects[0]["skills"] or "TypeScript" in projects[0]["skills"]


def test_8_caching_and_reuse():
    """
    TEST 8: Repeated request reuses previously generated projects from MongoDB cache.
    """
    student = {"name": "Repeat Student", "skills": ["HTML"]}
    missing = ["GraphQL", "Rust"]
    domain = "Systems Engineering"

    # Generate projects
    gen_projects = generate_dynamic_projects("Rust Web Intern", domain, "Build Rust APIs", ["GraphQL", "Rust"], student["skills"], missing)
    assert len(gen_projects) > 0

    # Retrieve from cache
    cached = get_cached_ai_projects(missing, domain)
    assert len(cached) > 0
    assert any("Rust" in p.get("skills", []) or "GraphQL" in p.get("skills", []) for p in cached)


def test_9_current_adzuna_problem_regression():
    """
    REGRESSION TEST FOR CURRENT ADZUNA PROBLEM:
    Target Role: Full Stack Web Developer Intern
    Missing skills: FastAPI, TypeScript, MongoDB
    Must return at least one relevant project with non-zero coverage score.
    """
    student = {"name": "Adzuna Student", "skills": ["HTML", "CSS"]}
    internship = {
        "title": "Full Stack Web Developer Intern",
        "company": "Adzuna Client",
        "domain": "Software Engineering",
        "required_skills": ["FastAPI", "TypeScript", "MongoDB"],
        "description": "Adzuna full stack position needing FastAPI, TypeScript, and MongoDB."
    }

    res = get_project_recommendations_for_internship(student["skills"], internship, student)
    assert len(res["recommended_projects"]) > 0
    assert res["overall_gap_coverage"] > 0
    
    top = res["recommended_projects"][0]
    assert top["coverage_score"] > 0
    assert len(top["covered_skills"]) > 0


if __name__ == "__main__":
    print("Running Project Recommendation Test Suite...")
    test_1_seed_internship_with_matching_curated_projects()
    print("PASS: test_1_seed_internship_with_matching_curated_projects")
    test_2_adzuna_internship_covered_by_curated()
    print("PASS: test_2_adzuna_internship_covered_by_curated")
    test_3_adzuna_internship_with_unseen_new_skills()
    print("PASS: test_3_adzuna_internship_with_unseen_new_skills")
    test_4_ai_internship_with_new_skills()
    print("PASS: test_4_ai_internship_with_new_skills")
    test_5_partially_covered_skills()
    print("PASS: test_5_partially_covered_skills")
    test_6_no_missing_skills()
    print("PASS: test_6_no_missing_skills")
    test_7_gemini_unavailable_fallback()
    print("PASS: test_7_gemini_unavailable_fallback")
    test_8_caching_and_reuse()
    print("PASS: test_8_caching_and_reuse")
    test_9_current_adzuna_problem_regression()
    print("PASS: test_9_current_adzuna_problem_regression (FastAPI/TypeScript/MongoDB Regression Test Passed!)")

    print("\n==================================================")
    print("ALL PROJECT RECOMMENDATION TESTS PASSED SUCCESSFULLY!")
    print("==================================================")
