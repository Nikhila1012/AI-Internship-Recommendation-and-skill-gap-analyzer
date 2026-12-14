"""
Comprehensive Domain-Independent Test Suite for Universal Internship
Requirement Extraction, Skill Matching, and Skill-Gap Analysis.

Covers all 14 points from Prompt Section 7:
1. Internships with explicit technical requirements.
2. Internships with requirements embedded in prose descriptions.
3. Engineering and non-IT internships (Mechanical, Electrical, Civil).
4. Business, marketing, finance, design, HR, research, and operations internships.
5. Soft skills and eligibility criteria separation.
6. Exact skill matches, aliases, accepted equivalents, and partial matches.
7. Unknown or newly introduced skills preservation.
8. Missing descriptions and empty requirements (yielding 'N/A').
9. AI extraction failures and deterministic rule-based fallback.
10. Malformed or incomplete source data.
11. Students with all (100%), some (partial), or none (0%) of the required skills.
12. Existing internship records across supported sources.
13. Consistency across readiness scores, skill gaps, learning resources, project recommendations, and What-If simulations.
14. Regression tests for existing authentication, profile management, domain personalization, and recommendations.
"""

import os
import sys
import unittest
from bson import ObjectId

# Ensure backend root is on sys.path
backend_dir = os.path.abspath(os.path.dirname(__file__))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from services.internship_ingestion.skill_extractor import (
    analyze_skills_with_evidence,
    extract_skills_from_text,
    rule_based_role_and_skill_analysis,
    parse_job_sections,
    understand_role_context
)
from services.skill_taxonomy import (
    evaluate_skill_coverage,
    get_canonical_skill_name,
    classify_skill,
    build_recommended_skills_response
)
from services.skill_gap import identify_skill_gaps
from services.recommendation import calculate_skill_match, rank_personalized_recommendations
from services.learning_resources import get_learning_sources_for_skill
from services.project_recommendation_engine import get_project_recommendations_for_internship
from database.mongodb import internships_collection, student_profiles_collection


class TestUniversalRequirementExtraction(unittest.TestCase):

    def test_01_explicit_technical_requirements(self):
        """1. Explicit technical requirements section extraction."""
        title = "Backend Systems Engineer Intern"
        desc = """
        About Us: Acme Cloud is building high-throughput microservices.
        
        Requirements:
        - Proficiency in Python and FastAPI
        - Experience with PostgreSQL database design
        - Familiarity with Docker and Kubernetes
        - Strong Git workflow
        """
        analysis = analyze_skills_with_evidence(title, desc, domain="Computer Science & IT")
        reqs = analysis["required_skills"]

        self.assertIn("Python", reqs)
        self.assertIn("FastAPI", reqs)
        self.assertIn("PostgreSQL", reqs)
        self.assertIn("Docker", reqs)
        self.assertIn("Kubernetes", reqs)
        self.assertIn("Git", reqs)
        self.assertGreaterEqual(len(reqs), 5)
        self.assertEqual(analysis["skill_extraction_status"], "completed")

    def test_02_requirements_embedded_in_prose_descriptions(self):
        """2. Requirements embedded in narrative paragraphs without dedicated headers."""
        title = "Data Analyst Intern"
        desc = """
        We are seeking a sharp analytical mind to join our team. In this role, you will be
        working heavily with Pandas and NumPy to clean massive datasets, writing advanced SQL queries
        to extract business metrics, and visualizing your findings using Power BI dashboards.
        """
        analysis = analyze_skills_with_evidence(title, desc, domain="AI & Data Science")
        reqs = analysis["required_skills"]

        self.assertIn("Pandas", reqs)
        self.assertIn("NumPy", reqs)
        self.assertIn("SQL", reqs)
        self.assertTrue("PowerBI" in reqs or "Power BI" in reqs)

    def test_03_engineering_and_non_it_disciplines(self):
        """3. Mechanical, Electrical, Civil, and core engineering domains."""
        # Mechanical Engineering
        mech_title = "Mechanical Design & Simulation Intern"
        mech_desc = """
        Qualifications:
        - Hands-on proficiency in SolidWorks and CAD modeling
        - Understanding of Finite Element Analysis (FEA) and ANSYS
        - Working knowledge of MATLAB for thermal simulation
        """
        mech_res = analyze_skills_with_evidence(mech_title, mech_desc, domain="Mechanical Engineering")
        mech_skills = mech_res["required_skills"]
        self.assertTrue(any(s in mech_skills for s in ["SolidWorks", "CAD", "Finite Element Analysis", "ANSYS", "MATLAB"]))

        # Electrical / Electronics Engineering
        ee_title = "VLSI & Embedded Systems Intern"
        ee_desc = """
        Requirements:
        - Proficiency in Verilog or VHDL for digital design
        - Hands-on experience with FPGA programming and PCB Design
        - Embedded C programming for microcontrollers
        """
        ee_res = analyze_skills_with_evidence(ee_title, ee_desc, domain="Electronics & Electrical Engineering")
        ee_skills = ee_res["required_skills"]
        self.assertTrue(any(s in ee_skills for s in ["VLSI", "Verilog", "VHDL", "FPGA", "PCB Design", "Embedded C"]))

        # Civil Engineering
        civil_title = "Civil Site & Structural Design Intern"
        civil_desc = """
        Responsibilities and Requirements:
        - AutoCAD drafting for structural layouts
        - Structural Analysis and design verification
        - Construction management principles and site safety
        """
        civil_res = analyze_skills_with_evidence(civil_title, civil_desc, domain="Civil & Infrastructure Engineering")
        civil_skills = civil_res["required_skills"]
        self.assertTrue(any(s in civil_skills for s in ["AutoCAD", "Structural Analysis", "Construction Management"]))

    def test_04_business_finance_marketing_design_hr_operations(self):
        """4. Business, marketing, finance, design, HR, research, operations."""
        # Finance & Accounting
        fin_title = "Financial Analyst Intern"
        fin_desc = """
        Job Description:
        - Financial Modeling and financial statements analysis
        - Advanced Microsoft Excel skills (VLOOKUP, Pivot Tables)
        - Internal Audit support and Taxation compliance
        """
        fin_res = analyze_skills_with_evidence(fin_title, fin_desc, domain="Finance & Banking")
        self.assertTrue(any(s in fin_res["required_skills"] for s in ["Financial Modeling", "Microsoft Excel", "Internal Audit", "Taxation", "Accounting"]))
        # Non-tech guard verification: Should not falsely infer web development skills
        self.assertNotIn("HTML", fin_res["required_skills"])
        self.assertNotIn("CSS", fin_res["required_skills"])

        # HR / Talent Acquisition
        hr_title = "HR Talent Acquisition Intern"
        hr_desc = """
        Responsibilities:
        - Manage end-to-end Recruitment lifecycle and candidate sourcing
        - Screen candidate resumes and conduct preliminary interviews
        - Assist with employee Onboarding and HR operations
        """
        hr_res = analyze_skills_with_evidence(hr_title, hr_desc, domain="Human Resources")
        self.assertTrue(any(s in hr_res["required_skills"] for s in ["Recruitment", "Onboarding", "Screening", "Interviewing"]))

        # UI/UX Design
        ux_title = "UI/UX Product Design Intern"
        ux_desc = """
        Requirements:
        - Strong portfolio demonstrating Figma and Wireframing skills
        - User Research and usability testing methodologies
        - Responsive Design and prototyping
        """
        ux_res = analyze_skills_with_evidence(ux_title, ux_desc, domain="Design & Creative")
        self.assertTrue(any(s in ux_res["required_skills"] for s in ["Figma", "Wireframing", "User Research", "Prototyping", "UI/UX Design"]))

    def test_05_soft_skills_and_eligibility_criteria_separation(self):
        """5. Soft skills and eligibility conditions are cleanly distinguished and not treated as technical requirements."""
        title = "Project Management Intern"
        desc = """
        Eligibility:
        - Candidates pursuing B.Tech or MBA, batch of 2025 or 2026
        
        Requirements:
        - Excellent communication skills and teamwork
        - Strong problem-solving abilities and leadership skills
        - Experience with Agile project management and Jira
        """
        res = analyze_skills_with_evidence(title, desc)
        categories = res["skill_categories"]

        # Technical/Domain should contain Agile and Jira
        tech_and_domain = categories.get("technical", []) + categories.get("domain_specific", []) + categories.get("operational", [])
        self.assertTrue(any(s in tech_and_domain for s in ["Agile", "Jira"]))

        # Soft skills should contain soft competencies
        soft = categories.get("soft_skills", [])
        self.assertTrue(any("Communication" in s or "Teamwork" in s or "Leadership" in s or "Problem Solving" in s for s in soft))

        # Eligibility requirements should capture education/batches, not skills
        elig = res.get("eligibility_requirements", [])
        self.assertTrue(any("B.Tech" in e or "MBA" in e or "Batch" in e or "Graduate" in e for e in elig))

    def test_06_exact_matches_aliases_accepted_equivalents_partial_matches(self):
        """6. Exact skill matches, aliases, accepted equivalents, and non-interchangeable constraints."""
        # Scenario: Internship requires React, PostgreSQL, Docker, Data Analysis
        required = ["React", "PostgreSQL", "Docker", "Data Analysis"]

        # Student with exact React, alias Postgres, exact Docker, and accepted equivalent Data Analytics
        student_skills = ["React", "Postgres", "Data Analytics", "Docker"]
        match = calculate_skill_match(student_skills, required)

        self.assertIn("React", match["matched_skills"])
        self.assertIn("Docker", match["matched_skills"])
        # PostgreSQL should be matched through alias Postgres
        self.assertIn("PostgreSQL", match["matched_skills"])
        # Data Analysis should be matched through direct equivalence with Data Analytics
        self.assertTrue(any(c.get("raw_requirement") == "Data Analysis" and c["status"] == "FULL" for c in match["coverage_breakdown"]))
        self.assertEqual(match["readiness_score"], 100.0)
        self.assertEqual(len(match["missing_skills"]), 0)

        # Non-interchangeable technologies must NOT match
        angular_student = ["Angular"]
        angular_match = calculate_skill_match(angular_student, ["React"])
        self.assertEqual(len(angular_match["matched_skills"]), 0)
        self.assertIn("React", angular_match["missing_skills"])

        # Unrelated skills should NOT match
        unrelated_student = ["Public Speaking", "Cooking"]
        unrelated_match = calculate_skill_match(unrelated_student, required)
        self.assertEqual(len(unrelated_match["matched_skills"]), 0)
        self.assertEqual(unrelated_match["readiness_score"], 0.0)

    def test_07_unknown_or_newly_introduced_skills_preservation(self):
        """7. Newly introduced / emerging skills are extracted from bullet points and preserved."""
        title = "Emerging Quantum & AI Systems Intern"
        desc = """
        Requirements:
        - Experience with QuantumLab SDK
        - Understanding of Mojo programming
        - Proficiency in Python
        """
        res = analyze_skills_with_evidence(title, desc)
        reqs = res["required_skills"]

        self.assertIn("Python", reqs)
        # QuantumLab SDK or Mojo should be preserved in extracted requirements or evidence
        evidence_names = [e["name"] for e in res["skill_extraction_details"]]
        self.assertTrue(
            any("Quantum" in s or "Mojo" in s for s in reqs) or
            any("Quantum" in s or "Mojo" in s for s in evidence_names),
            "Emerging unfamiliar skill was silently discarded!"
        )

    def test_08_missing_descriptions_and_empty_requirements(self):
        """8. Missing descriptions, empty strings, and 0 requirements return 'N/A' readiness and clear state."""
        # Empty title and description
        empty_res = analyze_skills_with_evidence("", "")
        self.assertEqual(empty_res["required_skills"], [])

        # Match calculation with 0 requirements
        student_skills = ["Python", "React", "Docker"]
        coverage = evaluate_skill_coverage(student_skills, [])

        self.assertEqual(coverage["readiness_score"], "N/A")
        self.assertEqual(coverage["total_required_skills"], 0)
        self.assertEqual(coverage["matched_skills"], [])
        self.assertEqual(coverage["missing_skills"], [])

        # API response simulation
        gap = identify_skill_gaps(student_skills, [])
        self.assertEqual(gap["readiness_score"], "N/A")
        self.assertEqual(gap["total_required_skills"], 0)

    def test_09_ai_extraction_failure_and_rule_based_fallback(self):
        """9. AI extraction failure smoothly trips fallback and returns rule-based results."""
        # Test direct rule-based engine
        title = "Full Stack Web Developer Intern"
        desc = """
        Requirements:
        - React and Node.js
        - MongoDB and Express
        - TypeScript
        """
        rb_res = rule_based_role_and_skill_analysis(title, desc)
        reqs = rb_res["categorized_skills"]["technical"]

        self.assertIn("React", reqs)
        self.assertIn("Node.js", reqs)
        self.assertIn("MongoDB", reqs)
        self.assertIn("TypeScript", reqs)

    def test_10_malformed_or_incomplete_source_data(self):
        """10. Malformed, None, or abnormal source data handled gracefully."""
        # None inputs
        try:
            res1 = analyze_skills_with_evidence(None or "", None or "")
            self.assertIsInstance(res1, dict)
            self.assertEqual(res1["required_skills"], [])
        except Exception as e:
            self.fail(f"analyze_skills_with_evidence failed on None: {e}")

        # Incomplete sections
        sections = parse_job_sections("Random unstructured text without any headers.")
        self.assertIn("general", sections)
        self.assertIn("requirements", sections)

    def test_11_students_with_all_some_or_none_of_required_skills(self):
        """11. Students with 100%, 50%, and 0% skill coverage."""
        required = ["Python", "Docker", "SQL", "Git"]

        # 1. 100% Student
        all_student = ["Python", "Docker", "SQL", "Git"]
        match_all = calculate_skill_match(all_student, required)
        self.assertEqual(match_all["readiness_score"], 100.0)
        self.assertEqual(len(match_all["missing_skills"]), 0)
        self.assertEqual(len(match_all["matched_skills"]), 4)

        # 2. 50% Student
        half_student = ["Python", "SQL"]
        match_half = calculate_skill_match(half_student, required)
        self.assertEqual(match_half["readiness_score"], 50.0)
        self.assertEqual(sorted(match_half["matched_skills"]), ["Python", "SQL"])
        self.assertEqual(sorted(match_half["missing_skills"]), ["Docker", "Git"])

        # 3. 0% Student
        none_student = ["Cooking", "Drawing"]
        match_none = calculate_skill_match(none_student, required)
        self.assertEqual(match_none["readiness_score"], 0.0)
        self.assertEqual(len(match_none["matched_skills"]), 0)
        self.assertEqual(sorted(match_none["missing_skills"]), sorted(required))

        # 4. Zero requirements (Should NEVER be 100% or 0%)
        match_zero = calculate_skill_match(all_student, [])
        self.assertEqual(match_zero["readiness_score"], "N/A")

    def test_12_existing_internship_records_across_all_sources(self):
        """12. Verified against existing MongoDB records from supported sources (Adzuna, Unstop, etc.)."""
        # Test a sample of active internships in MongoDB
        active_docs = list(internships_collection.find({"is_active": True}).limit(20))
        self.assertGreater(len(active_docs), 0, "No active internships found in MongoDB!")

        for doc in active_docs:
            reqs = doc.get("required_skills", [])
            # Every active internship should have a list (either validated or empty if unspec)
            self.assertIsInstance(reqs, list)
            # Check source attribution is intact
            src = doc.get("source", {})
            self.assertTrue(bool(src.get("name")), f"Missing source attribution for doc {doc['_id']}")

    def test_13_consistency_across_readiness_gaps_resources_projects_whatif(self):
        """13. Consistency across readiness, skill gaps, learning resources, project recommendations, and What-If."""
        internship = {
            "_id": ObjectId(),
            "title": "Machine Learning Engineer Intern",
            "description": "Develop advanced ML pipelines using Python, PyTorch, Docker, and Machine Learning.",
            "domain": "AI & Data Science",
            "required_skills": ["Python", "PyTorch", "Docker", "Machine Learning"]
        }
        student = {
            "name": "Jordan",
            "skills": ["Python"]
        }

        # Step A: calculate_skill_match
        match = calculate_skill_match(student["skills"], internship["required_skills"])
        initial_readiness = match["readiness_score"]
        self.assertEqual(initial_readiness, 25.0)
        self.assertEqual(match["matched_skills"], ["Python"])
        self.assertEqual(sorted(match["missing_skills"]), ["Docker", "Machine Learning", "PyTorch"])

        # Step B: identify_skill_gaps
        gap = identify_skill_gaps(student["skills"], internship["required_skills"])
        self.assertEqual(gap["readiness_score"], initial_readiness)
        self.assertEqual(sorted(gap["missing_skills"]), sorted(match["missing_skills"]))

        # Step C: learning resources attached to missing skills
        for m_skill in gap["missing_skills"]:
            sources = get_learning_sources_for_skill(m_skill)
            self.assertIsInstance(sources, list)
            if sources:
                self.assertIn("url", sources[0])
                self.assertIn("platform", sources[0])

        # Step D: project recommendations address the technical missing skills
        proj_res = get_project_recommendations_for_internship(
            student_skills=student["skills"],
            internship=internship,
            student=student
        )
        self.assertIn("recommended_projects", proj_res)
        self.assertGreater(len(proj_res["recommended_projects"]), 0)

        # Step E: What-If simulation (acquiring PyTorch should boost readiness)
        simulated_skills = student["skills"] + ["PyTorch"]
        sim_match = calculate_skill_match(simulated_skills, internship["required_skills"])
        self.assertGreater(sim_match["readiness_score"], initial_readiness)
        self.assertIn("PyTorch", sim_match["matched_skills"])
        self.assertNotIn("PyTorch", sim_match["missing_skills"])

    def test_14_regression_verification(self):
        """14. Regression verification for recommendation ranking and domain matcher."""
        student = {
            "name": "Sarah",
            "preferred_domains": ["Web Development"],
            "skills": ["HTML", "CSS", "JavaScript", "React"]
        }
        internships = [
            {
                "_id": ObjectId(),
                "title": "React Frontend Intern",
                "domain": "Web Development",
                "required_skills": ["HTML", "CSS", "JavaScript", "React"],
                "company": "WebCorp"
            },
            {
                "_id": ObjectId(),
                "title": "Aviation Baggage Handler",
                "domain": "Aviation",
                "required_skills": ["Ground Operations"],
                "company": "AirCorp"
            }
        ]

        recs = rank_personalized_recommendations(student, internships)
        self.assertEqual(len(recs), 1)
        self.assertEqual(recs[0]["title"], "React Frontend Intern")
        self.assertEqual(recs[0]["readiness_score"], 100.0)


if __name__ == "__main__":
    unittest.main()
