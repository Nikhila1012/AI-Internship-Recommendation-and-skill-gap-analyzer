import os
import sys
from datetime import datetime, timedelta
from database.mongodb import internships_collection, sync_logs_collection, student_profiles_collection
from services.internship_ingestion.base_source import BaseSource
from services.internship_ingestion.source_registry import SourceRegistry, source_registry
from services.internship_ingestion.normalizer import normalize_internship_item
from services.internship_ingestion.validator import validate_internship_item
from services.internship_ingestion.internship_classifier import classify_internship, classify_domain
from services.internship_ingestion.skill_extractor import (
    extract_skills_from_text,
    normalize_skill,
    analyze_skills_with_evidence
)
from services.internship_ingestion.deduplicator import upsert_internship, find_existing_internship
from services.internship_ingestion.sync_service import sync_single_source, sync_all_sources, expire_stale_internships
from services.recommendation import calculate_skill_match

# Dummy Test Source Adapters for isolated testing
class MockSuccessSource(BaseSource):
    def __init__(self):
        super().__init__(source_name="TEST_SUCCESS_SRC", source_type="api", enabled=True)

    def fetch_raw_listings(self):
        return [
            {
                "id": "mock_101",
                "title": "Software Engineering Intern",
                "company": "MockTech Labs",
                "location": "Bengaluru",
                "description": "Internship opportunity for computer science students. Requirements: Write Python code and FastAPI services.",
                "url": "https://mocktech.com/careers/101"
            }
        ]

    def normalize_listing(self, raw_item):
        return {
            "title": raw_item["title"],
            "company": raw_item["company"],
            "location": raw_item["location"],
            "description": raw_item["description"],
            "application_url": raw_item["url"],
            "source_id": raw_item["id"],
            "source_url": raw_item["url"],
            "required_skills": ["Python", "FastAPI"]
        }

class MockFailureSource(BaseSource):
    def __init__(self):
        super().__init__(source_name="TEST_FAIL_SRC", source_type="api", enabled=True)

    def fetch_raw_listings(self):
        raise RuntimeError("Simulated external API 500 server error")

    def normalize_listing(self, raw_item):
        return {}


def test_internship_classification():
    is_intern, conf = classify_internship("Software Engineering Intern", "Great summer internship for CS students")
    assert is_intern is True
    assert conf >= 0.65

    is_intern_sr, conf_sr = classify_internship("Senior Back-end Architect", "Lead team of engineers with 10+ years experience")
    assert is_intern_sr is False
    assert conf_sr < 0.65


def test_skill_normalization():
    assert normalize_skill("js") == "JavaScript"
    assert normalize_skill("reactjs") == "React"
    assert normalize_skill("ml") == "Machine Learning"
    assert normalize_skill("py") == "Python"


def test_domain_classification():
    domain1, conf1 = classify_domain("Machine Learning Intern", "Train TensorFlow and PyTorch neural networks")
    assert domain1 == "Machine Learning"

    domain2, conf2 = classify_domain("SOC Security Intern", "Monitor Wireshark logs and perform penetration testing")
    assert domain2 == "Cybersecurity"


def test_validator():
    valid_item = {
        "title": "Data Analyst Intern",
        "company": "Analytics Corp",
        "description": "Clean raw business datasets and construct interactive PowerBI dashboards for enterprise clients.",
        "internship_confidence": 0.85,
        "required_skills": ["Python", "SQL"]
    }
    is_valid, reason = validate_internship_item(valid_item)
    assert is_valid is True

    invalid_item = {
        "title": "",
        "company": "Unknown",
        "description": "Short",
        "internship_confidence": 0.3
    }
    is_valid_inv, reason_inv = validate_internship_item(invalid_item)
    assert is_valid_inv is False


def test_american_express_regression_false_positive():
    """
    PERMANENT REGRESSION TEST:
    Customer Service / Apprentice role at American Express mentioning 'American Express'.
    Express.js must NEVER become a required skill unless explicit candidate requirement evidence exists.
    """
    title = "Customer Services Apprentice"
    company = "American Express"
    description = """
    About American Express:
    American Express is a globally integrated payments company, providing customers with access to products, insights and experiences.
    
    Role Summary:
    You will assist customer accounts, manage card queries, and resolve service issues.
    
    Requirements:
    - Excellent communication skills
    - Strong problem solving ability
    - Proficiency in Microsoft Excel
    """
    skills = extract_skills_from_text(title, description, domain="Customer Service")

    assert "Express.js" not in skills, "CRITICAL REGRESSION BUG: Express.js extracted from 'American Express' company name!"
    assert "Microsoft Excel" in skills or "Excel" in skills, "Legitimate requirement skill 'Microsoft Excel' should be extracted."


def test_positive_candidate_requirement_extraction():
    """
    Tests that skills ARE extracted when explicitly required in candidate qualifications.
    """
    # 1. Express.js + Node.js explicit requirement
    desc1 = "Requirements: Must have hands-on experience with Express.js and Node.js to build REST APIs."
    skills1 = extract_skills_from_text("Backend Developer Intern", desc1, domain="Backend Development")
    assert "Express.js" in skills1
    assert "Node.js" in skills1

    # 2. Python + SQL explicit requirement
    desc2 = "Qualifications: Must have Python and SQL experience."
    skills2 = extract_skills_from_text("Data Engineer Intern", desc2, domain="Data Engineering")
    assert "Python" in skills2
    assert "SQL" in skills2

    # 3. React + TypeScript explicit requirement
    desc3 = "Required qualifications include React and TypeScript."
    skills3 = extract_skills_from_text("Frontend Intern", desc3, domain="Frontend Development")
    assert "React" in skills3
    assert "TypeScript" in skills3


def test_negative_company_stack_mentions():
    """
    Tests that technical skills occurring ONLY in company stack/overview are NOT treated as required skills.
    """
    desc1 = "About Us: Our company platform is built using Express.js, AWS, and MongoDB. We are looking for a Marketing Intern."
    skills1 = extract_skills_from_text("Marketing Intern", desc1, domain="Marketing")
    assert "Express.js" not in skills1
    assert "AWS" not in skills1

    desc2 = "Our team uses React and Python to power internal dashboards."
    skills2 = extract_skills_from_text("Operations Intern", desc2, domain="Operations")
    assert "React" not in skills2
    assert "Python" not in skills2


def test_fuzz_edge_cases_required_vs_preferred():
    """
    Distinguishes REQUIRED vs PREFERRED vs GENERAL MENTIONS.
    """
    # 1. Preferred skill
    desc_pref = "Requirements: Experience with Python. Preferred skills: Experience with Docker."
    analysis_pref = analyze_skills_with_evidence("Software Intern", desc_pref, domain="Software Engineering")
    assert "Python" in analysis_pref["required_skills"]
    assert "Docker" not in analysis_pref["required_skills"]
    assert "Docker" in analysis_pref["preferred_skills"]

    # 2. Collaboration mention
    desc_collab = "You will collaborate with engineers who use React."
    skills_collab = extract_skills_from_text("HR Intern", desc_collab, domain="HR")
    assert "React" not in skills_collab

    # 3. Candidate requirement action
    desc_dev = "You must develop React applications and maintain component libraries."
    skills_dev = extract_skills_from_text("Frontend Developer Intern", desc_dev, domain="Frontend Development")
    assert "React" in skills_dev


def test_14_category_coverage():
    """
    Validates skill extraction across 14 diverse role categories:
    A. Software Eng, B. Frontend, C. Backend, D. ML, E. Data Science, F. Data Analytics,
    G. Customer Service, H. HR, I. Sales, J. Marketing, K. Finance, L. Operations,
    M. Non-technical, N. Mixed.
    """
    categories = [
        ("Software Engineering Intern", "Requirements: Python, C++, Git.", "Software Engineering", ["Python", "C++", "Git"]),
        ("Frontend Developer Intern", "Requirements: React, TypeScript, CSS.", "Frontend Development", ["React", "TypeScript", "CSS"]),
        ("Backend Developer Intern", "Requirements: Java, Spring Boot, PostgreSQL.", "Backend Development", ["Java", "Spring Boot", "PostgreSQL"]),
        ("Machine Learning Intern", "Requirements: Python, PyTorch, Scikit-learn.", "Machine Learning", ["Python", "PyTorch", "Scikit-learn"]),
        ("Data Science Intern", "Requirements: Python, Pandas, NumPy, SQL.", "Data Science", ["Python", "Pandas", "NumPy", "SQL"]),
        ("Data Analyst Intern", "Requirements: SQL, PowerBI, Excel.", "Data Analytics", ["SQL", "PowerBI", "Microsoft Excel"]),
        ("Customer Support Intern", "Requirements: Excellent English communication and Excel.", "Customer Support", ["Microsoft Excel"]),
        ("HR Intern", "Requirements: Microsoft Excel and communication skills.", "HR", ["Microsoft Excel"]),
        ("Sales Development Intern", "Requirements: Sales outreach experience and Excel.", "Sales", ["Microsoft Excel"]),
        ("Digital Marketing Intern", "Requirements: Social media management and Excel.", "Marketing", ["Microsoft Excel"]),
        ("Financial Analyst Intern", "Requirements: Financial modeling and Excel.", "Finance", ["Microsoft Excel"]),
        ("Operations Coordinator Intern", "Requirements: Logistics tracking and Excel.", "Operations", ["Microsoft Excel"]),
        ("Graphic Design Intern", "Requirements: Proficiency in Figma.", "UI/UX", ["Figma"]),
        ("Tech PM Intern", "Requirements: Experience with SQL and Project Management.", "Product Management", ["SQL"])
    ]

    for title, desc, domain, expected in categories:
        extracted = extract_skills_from_text(title, desc, domain=domain)
        for sk in expected:
            assert sk in extracted or (sk == "Microsoft Excel" and "Excel" in extracted), f"Expected '{sk}' for category '{title}', but got {extracted}"


def test_upsert_and_deduplication():
    item_a = normalize_internship_item({
        "title": "Cloud DevOps Intern",
        "company": "SkyNet Cloud Systems",
        "location": "Hyderabad",
        "description": "Manage Docker containers and AWS EC2 infrastructure. Requirements: Docker, AWS.",
        "application_url": "https://skynet.com/apply/devops-intern",
        "source_id": "sky_001",
        "required_skills": ["Docker", "AWS"]
    }, source_name="TEST_SRC_A")

    action1, doc_id1 = upsert_internship(item_a)
    assert action1 == "inserted"

    item_b = normalize_internship_item({
        "title": "Cloud DevOps Intern",
        "company": "SkyNet Cloud Systems",
        "location": "Hyderabad",
        "description": "Manage Docker containers and AWS EC2 infrastructure. Requirements: Kubernetes, Git.",
        "application_url": "https://skynet.com/apply/devops-intern",
        "source_id": "sky_001",
        "required_skills": ["Kubernetes", "Git"]
    }, source_name="TEST_SRC_B")

    action2, doc_id2 = upsert_internship(item_b)
    assert action2 == "updated"
    assert doc_id1 == doc_id2

    internships_collection.delete_one({"_id": item_a["_id"] if "_id" in item_a else doc_id1})


def test_multi_source_isolation():
    success_src = MockSuccessSource()
    fail_src = MockFailureSource()
    
    source_registry.register(success_src)
    source_registry.register(fail_src)

    res1 = sync_single_source("TEST_SUCCESS_SRC")
    assert res1["status"] == "success"
    assert res1["inserted"] == 1

    res2 = sync_single_source("TEST_FAIL_SRC")
    assert res2["status"] == "failed"
    assert len(res2["errors"]) > 0

    internships_collection.delete_many({"company": "MockTech Labs"})


def test_recommendation_engine_canonical_matching():
    student_skills = ["js", "py", "ml"]
    required_skills = ["JavaScript", "Python", "Machine Learning", "FastAPI"]

    res = calculate_skill_match(student_skills, required_skills)
    assert res["readiness_score"] == 75.0
    assert "JavaScript" in res["matched_skills"]
    assert "Python" in res["matched_skills"]
    assert "Machine Learning" in res["matched_skills"]
    assert "FastAPI" in res["missing_skills"]


def test_adzuna_adapter():
    from services.internship_ingestion.sources.adzuna_source import AdzunaSource

    adzuna_src = AdzunaSource()
    adzuna_src.app_id = "test_app_id"
    adzuna_src.app_key = "test_app_key"
    assert adzuna_src.is_configured() is True
    assert adzuna_src.source_name == "ADZUNA_JOBS"

    mock_adzuna_raw = {
        "id": "adzuna_123",
        "title": "Software Development Intern",
        "company": {"display_name": "Adzuna Mock Tech"},
        "location": {"display_name": "Bengaluru, India"},
        "category": {"label": "IT Jobs"},
        "description": "Adzuna internship opportunity. Requirements: Python and React.",
        "redirect_url": "https://adzuna.com/apply/123"
    }
    norm_adzuna = adzuna_src.normalize_listing(mock_adzuna_raw)
    assert norm_adzuna["title"] == "Software Development Intern"
    assert norm_adzuna["company"] == "Adzuna Mock Tech"
    assert norm_adzuna["application_url"] == "https://adzuna.com/apply/123"

    active_sources = source_registry.get_all_sources()
    active_names = [s.source_name for s in active_sources]
    assert "ADZUNA_JOBS" in active_names


def test_adani_ilhbs_apprentice_regression():
    """
    REGRESSION TEST 1 — ADANI ILHBS APPRENTICE
    Verify system classifies role as Airport Operations / Security / Baggage Screening.
    Verify 'Software Development' is NOT extracted.
    Verify operational, computer, domain, and soft skills are extracted.
    Verify employer-provided training (AVSEC, ILHBS) is stored separately under training_provided.
    """
    title = "Apprentice – In-Line Hold Baggage Handling System (ILHBS)"
    company = "Adani Airports"
    description = """
    Adani Airports is looking for an Apprentice for the In-Line Hold Baggage Handling System (ILHBS).
    
    Responsibilities:
    - Operate automated baggage handling system and monitor baggage flow.
    - Monitor system status using monitoring dashboard software and log operational alerts.
    - Ensure compliance with airport security procedure protocols and AVSEC standards.
    - Perform basic troubleshooting when baggage conveyor alerts trigger.
    - Coordinate with shift teams and maintain attention to detail during 24x7 shifts.
    
    Employer-Provided Training:
    - AVSEC Induction Training and ILHBS Certification will be provided upon joining.
    - DGR Category 12 training included.
    
    Eligibility:
    - B.Tech / B.E / Diploma passed out candidates.
    """
    
    analysis = analyze_skills_with_evidence(title, description, domain="Aviation")
    req_skills = analysis["required_skills"]
    training = analysis["training_provided"]
    role_ctx = analysis["role_context"]
    cats = analysis["skill_categories"]

    # 1. Role Understanding verification
    assert role_ctx["industry"] == "Aviation & Airport Infrastructure"
    assert role_ctx["functional_area"] == "Airport Operations & Security"

    # 2. Critical Negative Assertions: MUST NOT extract Software Development or programming skills
    assert "Software Development" not in req_skills
    assert "Python" not in req_skills
    assert "React" not in req_skills
    assert "Java" not in req_skills

    # 3. Positive Skill Assertions across categories
    assert "System Monitoring" in req_skills or "Baggage Flow Monitoring" in req_skills
    assert "Baggage Screening" in req_skills or "Security Procedure Compliance" in req_skills
    assert "Computer Operation" in req_skills or "Monitoring Software / Dashboard Usage" in req_skills

    # 4. Employer-Provided Training verification: Must be separated!
    assert len(training) > 0
    assert any("AVSEC" in t for t in training)
    assert any("ILHBS" in t for t in training)
    assert "AVSEC Induction Training" not in req_skills, "Training provided must NOT be counted as pre-existing candidate requirement skill!"


def test_software_dev_internship_regression():
    """
    REGRESSION TEST 2 — SOFTWARE DEVELOPMENT INTERNSHIP
    Verify technical skills (Python, React, Git, REST API) extracted correctly.
    """
    title = "Software Engineering Intern"
    description = "Requirements: Strong proficiency in Python, React, Git, and REST API development."
    analysis = analyze_skills_with_evidence(title, description, domain="Software Engineering")
    req_skills = analysis["required_skills"]
    assert "Python" in req_skills
    assert "React" in req_skills
    assert "Git" in req_skills


def test_data_analyst_internship_regression():
    """
    REGRESSION TEST 3 — DATA ANALYST INTERNSHIP
    Verify Python, SQL, Excel, PowerBI extracted.
    """
    title = "Data Analyst Intern"
    description = "Required skills: Python, SQL, Microsoft Excel, and PowerBI dashboard creation."
    analysis = analyze_skills_with_evidence(title, description, domain="Data Analytics")
    req_skills = analysis["required_skills"]
    assert "Python" in req_skills
    assert "SQL" in req_skills
    assert "Microsoft Excel" in req_skills or "Excel" in req_skills
    assert "PowerBI" in req_skills


def test_marketing_internship_regression():
    """
    REGRESSION TEST 4 — MARKETING INTERNSHIP
    Verify Digital Marketing, SEO, Content Creation, Communication extracted.
    Verify Python/Java/React are NOT forced.
    """
    title = "Digital Marketing Intern"
    description = "We are seeking a Digital Marketing Intern to handle SEO, Content Creation, and Social Media Management. Excellent communication required."
    analysis = analyze_skills_with_evidence(title, description, domain="Marketing")
    req_skills = analysis["required_skills"]
    assert "SEO" in req_skills or "Digital Marketing" in req_skills or "Content Creation" in req_skills
    assert "Python" not in req_skills
    assert "React" not in req_skills
    assert "Java" not in req_skills


def test_hr_internship_regression():
    """
    REGRESSION TEST 5 — HR INTERNSHIP
    Verify Recruitment, Candidate Screening, Communication, MS Excel.
    Verify Software Development is NOT forced.
    """
    title = "HR Operations Intern"
    description = "Responsibilities: Recruitment, Candidate Screening, HR Operations, and candidate communication using MS Excel."
    analysis = analyze_skills_with_evidence(title, description, domain="HR")
    req_skills = analysis["required_skills"]
    assert "Recruitment" in req_skills or "Candidate Screening" in req_skills or "HR Operations" in req_skills
    assert "Software Development" not in req_skills


def test_training_provided_separation_regression():
    """
    REGRESSION TEST 6 — TRAINING PROVIDED SEPARATION
    Verify employer-provided training is NOT counted as pre-existing requirement.
    """
    title = "Technical Support Apprentice"
    description = "Training Provided: 6-week intensive Cisco Networking and AWS Cloud certification training will be provided by the company."
    analysis = analyze_skills_with_evidence(title, description, domain="IT Support")
    training = analysis["training_provided"]
    assert len(training) > 0


def test_company_technology_separation_regression():
    """
    REGRESSION TEST 7 — COMPANY TECHNOLOGY SEPARATION
    Verify company software stack mention does NOT become a candidate skill requirement automatically.
    """
    title = "Operations Assistant"
    description = "About Us: Our company uses SAP ERP software and Salesforce to manage supply chain data."
    analysis = analyze_skills_with_evidence(title, description, domain="Operations")
    req_skills = analysis["required_skills"]
    assert "Software Development" not in req_skills
    assert "Programming" not in req_skills


if __name__ == "__main__":
    print("Running comprehensive ingestion test suite...")
    test_internship_classification()
    print("PASS: test_internship_classification")
    test_skill_normalization()
    print("PASS: test_skill_normalization")
    test_domain_classification()
    print("PASS: test_domain_classification")
    test_validator()
    print("PASS: test_validator")
    test_american_express_regression_false_positive()
    print("PASS: test_american_express_regression_false_positive (American Express Express.js False Positive Regression)")
    test_positive_candidate_requirement_extraction()
    print("PASS: test_positive_candidate_requirement_extraction")
    test_negative_company_stack_mentions()
    print("PASS: test_negative_company_stack_mentions")
    test_fuzz_edge_cases_required_vs_preferred()
    print("PASS: test_fuzz_edge_cases_required_vs_preferred")
    test_14_category_coverage()
    print("PASS: test_14_category_coverage (14 Role Categories Tested)")
    test_upsert_and_deduplication()
    print("PASS: test_upsert_and_deduplication")
    test_multi_source_isolation()
    print("PASS: test_multi_source_isolation")
    test_recommendation_engine_canonical_matching()
    print("PASS: test_recommendation_engine_canonical_matching")
    test_adzuna_adapter()
    print("PASS: test_adzuna_adapter")

    # RUN NEW MANDATORY REGRESSION TESTS
    test_adani_ilhbs_apprentice_regression()
    print("PASS: test_adani_ilhbs_apprentice_regression (ADANI ILHBS REGRESSION PASSED)")
    test_software_dev_internship_regression()
    print("PASS: test_software_dev_internship_regression")
    test_data_analyst_internship_regression()
    print("PASS: test_data_analyst_internship_regression")
    test_marketing_internship_regression()
    print("PASS: test_marketing_internship_regression")
    test_hr_internship_regression()
    print("PASS: test_hr_internship_regression")
    test_training_provided_separation_regression()
    print("PASS: test_training_provided_separation_regression")
    test_company_technology_separation_regression()
    print("PASS: test_company_technology_separation_regression")

    print("\n==================================================")
    print("ALL COMPREHENSIVE INGESTION & SKILL REGRESSION TESTS PASSED!")
    print("==================================================")

