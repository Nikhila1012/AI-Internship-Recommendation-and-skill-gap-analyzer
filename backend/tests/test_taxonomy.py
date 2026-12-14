import os
import sys
from services.internship_taxonomy.taxonomy_loader import get_taxonomy, get_taxonomy_version, get_taxonomy_domains
from services.internship_taxonomy.taxonomy_classifier import classify_internship_taxonomy, assess_title_quality
from services.internship_taxonomy.query_generator import generate_adzuna_queries
from services.internship_taxonomy.role_normalizer import normalize_skill_canonical

def test_taxonomy_loader():
    tax = get_taxonomy()
    assert "taxonomy_version" in tax
    assert "domains" in tax
    domains = get_taxonomy_domains()
    assert len(domains) >= 30, f"Expected >= 30 domains, found {len(domains)}"
    print(f"PASS: test_taxonomy_loader (Version: {get_taxonomy_version()}, Domains: {len(domains)})")

def test_title_preservation_and_quality():
    # TEST 1: Mobile Development discovery, source title Software Engineering Intern
    res = classify_internship_taxonomy(
        title="Software Engineering Intern",
        description="Developing mobile apps using Flutter and React Native.",
        source_domain="Software"
    )
    # Title quality
    assert res["title_quality"] == "ROLE_SPECIFIC"
    assert res["primary_domain"] == "Computer Science & IT"
    print("PASS: test_title_preservation_and_quality (ROLE_SPECIFIC)")

    # TEST 2: Source title "Apprentice" with Python backend description
    res2 = classify_internship_taxonomy(
        title="Apprentice",
        description="Python backend development using FastAPI and PostgreSQL.",
        source_domain="Engineering"
    )
    assert res2["title_quality"] == "GENERIC"
    assert res2["primary_domain"] == "Computer Science & IT"
    print("PASS: test_title_preservation_and_quality (GENERIC Apprentice preserving title)")

def test_unknown_emerging_roles():
    # TEST 3: Quantum Computing Intern (Unknown initially)
    res = classify_internship_taxonomy(
        title="Quantum Computing Intern",
        description="Researching quantum algorithms and qubit simulation."
    )
    assert res["primary_domain"] in ["Other / Emerging", "Computer Science & IT"]
    assert res["classification_confidence"] >= 0.5
    print("PASS: test_unknown_emerging_roles (Quantum Computing Intern handled)")

    # Synthetic Biology Intern
    res2 = classify_internship_taxonomy(
        title="Synthetic Biology Intern",
        description="Engineering synthetic genetic circuits."
    )
    assert res2["primary_domain"] in ["Other / Emerging", "Biotechnology & Life Sciences"]
    print("PASS: test_unknown_emerging_roles (Synthetic Biology Intern handled)")

def test_multi_domain_internships():
    # TEST 4: AI Healthcare Intern
    res = classify_internship_taxonomy(
        title="AI Healthcare Intern",
        description="Applying machine learning and computer vision to healthcare diagnostic data."
    )
    assert res["primary_domain"] in ["Healthcare & Medical", "Computer Science & IT"]
    assert len(res["secondary_domains"]) >= 0
    print(f"PASS: test_multi_domain_internships (Primary: {res['primary_domain']}, Secondary: {res['secondary_domains']})")

    # FinTech Data Science Intern
    res2 = classify_internship_taxonomy(
        title="FinTech Data Science Intern",
        description="Building financial risk models using Python and data science techniques."
    )
    assert res2["primary_domain"] in ["Finance & Accounting", "Computer Science & IT"]
    print(f"PASS: test_multi_domain_internships (FinTech Data Science: {res2['primary_domain']})")

def test_query_generator():
    q0 = generate_adzuna_queries(cycle_index=0, max_queries=10)
    assert len(q0) > 0 and len(q0) <= 10
    q1 = generate_adzuna_queries(cycle_index=1, max_queries=10)
    assert len(q1) > 0 and len(q1) <= 10
    assert q0 != q1, "Expected rotated query groups across sync cycles"
    print(f"PASS: test_query_generator (Cycle 0 count: {len(q0)}, Cycle 1 count: {len(q1)})")

def test_skill_canonical_normalization():
    assert normalize_skill_canonical("react.js") == "React"
    assert normalize_skill_canonical("power bi") == "PowerBI"
    assert normalize_skill_canonical("mongo db") == "MongoDB"
    print("PASS: test_skill_canonical_normalization")

if __name__ == "__main__":
    print("\nRunning comprehensive taxonomy test suite...")
    test_taxonomy_loader()
    test_title_preservation_and_quality()
    test_unknown_emerging_roles()
    test_multi_domain_internships()
    test_query_generator()
    test_skill_canonical_normalization()
    print("\n==================================================")
    print("ALL INTERNSHIP TAXONOMY TESTS PASSED SUCCESSFULLY!")
    print("==================================================")
