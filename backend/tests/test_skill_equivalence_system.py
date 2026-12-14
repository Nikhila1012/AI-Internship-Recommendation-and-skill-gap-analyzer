"""
Comprehensive Test Suite for Generalized Skill Equivalence and Skill-Gap Analysis System.
Covers all 15 specific requirements from Section 8 of the prompt:
1. Exact skill matches and capitalization variations
2. Aliases and equivalent names
3. Broad competencies covered by multiple existing skills
4. Frameworks or technologies that must remain distinct
5. Partial competency coverage
6. Completely missing skills
7. Technical, domain, operational, and behavioral skills
8. Skills extracted from resumes and manually entered profiles
9. Duplicate and overlapping internship requirements
10. Unknown skills and insufficient evidence
11. Readiness score consistency across recommendation, skill-gap, and what-if
12. Recommended learning resources and project eligibility
13. What-If Simulator calculations
14. Internships with no validated skill requirements (readiness "N/A")
15. Newly encountered skills that are not explicitly listed in taxonomy
"""

import unittest
import sys
import os

# Ensure backend directory is in python path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from services.skill_taxonomy import (
    evaluate_skill_coverage,
    get_canonical_skill_name,
    classify_skill,
    build_recommended_skills_response
)
from services.recommendation import calculate_skill_match
from services.skill_gap import identify_skill_gaps
from services.what_if import calculate_what_if_readiness
from services.project_ranking import calculate_project_score


class TestSkillEquivalenceSystem(unittest.TestCase):

    def test_01_exact_matches_and_capitalization_variations(self):
        """1. Exact skill matches and capitalization variations."""
        student_skills = ["python", "JAVA", "c++", "React"]
        required_skills = ["Python", "java", "C++", "REACT"]

        result = evaluate_skill_coverage(student_skills, required_skills)
        self.assertEqual(result["readiness_score"], 100.0)
        self.assertEqual(len(result["matched_skills"]), 4)
        self.assertEqual(len(result["missing_skills"]), 0)
        self.assertEqual(len(result["recommended_skills"]), 0)
        print("PASS: Scenario 1 - Exact skill matches and capitalization variations")

    def test_02_aliases_and_equivalent_names(self):
        """2. Aliases and equivalent names across languages, tools, and paradigms."""
        student_skills = ["reactjs", "k8s", "ms excel", "oop", "dsa", "nodejs"]
        required_skills = [
            "React",
            "Kubernetes",
            "Microsoft Excel",
            "Object-Oriented Programming",
            "Data Structures",
            "Node.js"
        ]

        result = evaluate_skill_coverage(student_skills, required_skills)
        self.assertEqual(result["readiness_score"], 100.0)
        self.assertEqual(len(result["matched_skills"]), 6)
        self.assertEqual(len(result["missing_skills"]), 0)
        print("PASS: Scenario 2 - Aliases and equivalent names")

    def test_03_broad_competencies_covered_by_multiple_skills(self):
        """3. Broad competencies covered by multiple existing skills (e.g. Frontend Development)."""
        # Case 3A: HTML + CSS + JavaScript fully satisfies Frontend Development
        student_skills = ["HTML", "CSS", "JavaScript"]
        required_skills = ["Frontend Development"]
        res_a = evaluate_skill_coverage(student_skills, required_skills)
        self.assertEqual(res_a["readiness_score"], 100.0)
        self.assertIn("Frontend Development", res_a["matched_skills"])
        self.assertNotIn("Frontend Development", res_a["recommended_skills"])

        # Case 3B: Modern framework (React) satisfies Frontend Development
        res_b = evaluate_skill_coverage(["React"], ["Frontend Development"])
        self.assertEqual(res_b["readiness_score"], 100.0)
        self.assertIn("Frontend Development", res_b["matched_skills"])
        self.assertNotIn("Frontend Development", res_b["recommended_skills"])

        # Case 3C: Flutter + Dart satisfies Cross-Platform Mobile Development
        res_c = evaluate_skill_coverage(["Flutter", "Dart"], ["Cross-Platform Mobile Development"])
        self.assertEqual(res_c["readiness_score"], 100.0)
        self.assertIn("Cross-Platform Mobile Development", res_c["matched_skills"])

        # Case 3D: TensorFlow satisfies Deep Learning
        res_d = evaluate_skill_coverage(["TensorFlow"], ["Deep Learning"])
        self.assertEqual(res_d["readiness_score"], 100.0)
        self.assertIn("Deep Learning", res_d["matched_skills"])
        print("PASS: Scenario 3 - Broad competencies covered by multiple existing skills")

    def test_04_frameworks_and_technologies_must_remain_distinct(self):
        """4. Frameworks or technologies that must remain distinct (non-interchangeable)."""
        # 4A: React does NOT satisfy Next.js, Angular, or Vue
        res_react = evaluate_skill_coverage(["React"], ["Next.js", "Angular", "Vue.js"])
        self.assertEqual(res_react["readiness_score"], 0.0)
        self.assertEqual(len(res_react["matched_skills"]), 0)
        self.assertEqual(len(res_react["missing_skills"]), 3)

        # 4B: Docker does NOT satisfy Kubernetes
        res_docker = evaluate_skill_coverage(["Docker"], ["Kubernetes"])
        self.assertEqual(res_docker["readiness_score"], 0.0)
        self.assertIn("Kubernetes", res_docker["missing_skills"])

        # 4C: Git does NOT satisfy CI/CD
        res_git = evaluate_skill_coverage(["Git"], ["CI/CD"])
        self.assertEqual(res_git["readiness_score"], 0.0)
        self.assertIn("CI/CD", res_git["missing_skills"])

        # 4D: Python does NOT satisfy Machine Learning
        res_py = evaluate_skill_coverage(["Python"], ["Machine Learning"])
        self.assertEqual(res_py["readiness_score"], 0.0)
        self.assertIn("Machine Learning", res_py["missing_skills"])

        # 4E: Language does NOT satisfy Unit Testing or Debugging
        res_testing = evaluate_skill_coverage(["Python", "Java"], ["Unit Testing", "Debugging"])
        self.assertEqual(res_testing["readiness_score"], 0.0)
        self.assertIn("Unit Testing", res_testing["missing_skills"])
        self.assertIn("Debugging", res_testing["missing_skills"])

        # 4F: Excel does NOT satisfy Machine Learning or Data Science
        res_excel = evaluate_skill_coverage(["Microsoft Excel"], ["Machine Learning", "Data Science"])
        self.assertEqual(res_excel["readiness_score"], 0.0)
        self.assertIn("Machine Learning", res_excel["missing_skills"])
        print("PASS: Scenario 4 - Frameworks and technologies that must remain distinct")

    def test_05_partial_competency_coverage(self):
        """5. Partial competency coverage and evidence-based subskill recommendations."""
        # Student has HTML and CSS, but missing JavaScript
        res_front = evaluate_skill_coverage(["HTML", "CSS"], ["Frontend Development"])
        self.assertEqual(res_front["readiness_score"], 50.0)
        self.assertIn("Frontend Development", res_front["partially_covered_skills"])
        # Should recommend specific missing subskill (JavaScript)
        self.assertIn("JavaScript", res_front["recommended_skills"])

        # Student has React (frontend) for Full Stack Development
        res_fullstack = evaluate_skill_coverage(["React"], ["Full Stack Development"])
        self.assertEqual(res_fullstack["readiness_score"], 50.0)
        self.assertIn("Full Stack Development", res_fullstack["partially_covered_skills"])
        # Should recommend backend components
        self.assertTrue(any(s in res_fullstack["recommended_skills"] for s in ["Node.js", "Backend Development"]))

        # Student has Dart (missing Flutter for mobile app development)
        res_mobile = evaluate_skill_coverage(["Dart"], ["Mobile Application Development"])
        self.assertEqual(res_mobile["readiness_score"], 50.0)
        self.assertIn("Flutter", res_mobile["recommended_skills"])
        print("PASS: Scenario 5 - Partial competency coverage")

    def test_06_completely_missing_skills(self):
        """6. Completely missing skills."""
        student_skills = ["Python", "FastAPI"]
        required_skills = ["Kubernetes", "AWS"]

        res = evaluate_skill_coverage(student_skills, required_skills)
        self.assertEqual(res["readiness_score"], 0.0)
        self.assertEqual(len(res["matched_skills"]), 0)
        self.assertEqual(set(res["missing_skills"]), {"Kubernetes", "AWS"})
        self.assertEqual(set(res["recommended_skills"]), {"Kubernetes", "AWS"})
        print("PASS: Scenario 6 - Completely missing skills")

    def test_07_technical_domain_operational_and_behavioral_skills(self):
        """7. Skills across all four categories handled with distinct permissions."""
        reqs = ["Python", "Financial Modeling", "Microsoft Excel", "Communication"]
        # Student has none
        gap = identify_skill_gaps([], reqs)

        # Technical (Python) -> project_eligible: True, learning_source_allowed: True
        self.assertIn("Python", gap["project_addressable_missing_skills"])

        # Domain (Financial Modeling) -> project_eligible: True, learning_source_allowed: True
        self.assertIn("Financial Modeling", gap["project_addressable_missing_skills"])

        # Operational (Excel) -> project_eligible: False, learning_source_allowed: True
        self.assertNotIn("Microsoft Excel", gap["project_addressable_missing_skills"])
        self.assertIn("Microsoft Excel", gap["operational_skills_to_improve"])

        # Behavioral (Communication) -> project_eligible: False, learning_source_allowed: False
        self.assertNotIn("Communication", gap["project_addressable_missing_skills"])
        self.assertIn("Communication", gap["soft_skills_to_improve"])

        # Check recommended skills response permissions
        rec_items = build_recommended_skills_response(gap["recommended_skills"])
        rec_map = {item["skill"]: item for item in rec_items}

        self.assertTrue(rec_map["Python"]["project_eligible"])
        self.assertTrue(rec_map["Python"]["learning_source_allowed"])
        self.assertGreater(len(rec_map["Python"]["learning_sources"]), 0)

        self.assertFalse(rec_map["Microsoft Excel"]["project_eligible"])
        self.assertTrue(rec_map["Microsoft Excel"]["learning_source_allowed"])
        self.assertGreater(len(rec_map["Microsoft Excel"]["learning_sources"]), 0)

        self.assertFalse(rec_map["Communication"]["project_eligible"])
        self.assertFalse(rec_map["Communication"]["learning_source_allowed"])
        self.assertEqual(len(rec_map["Communication"]["learning_sources"]), 0)
        print("PASS: Scenario 7 - Technical, domain, operational, and behavioral skills")

    def test_08_resume_and_manually_entered_skills(self):
        """8. Skills extracted from resumes and manually entered profiles."""
        # Simulated profile skills combining resume extraction & manual entry
        profile_skills = [
            "python",  # raw lowercase
            "React.js",  # version alias
            "Core Java",  # manual phrasing
            "AWS",
            "communication skills"  # behavioral phrasing
        ]
        requirements = ["Python", "React", "Java", "AWS", "Communication"]

        eval_res = evaluate_skill_coverage(profile_skills, requirements)
        self.assertEqual(eval_res["readiness_score"], 100.0)
        self.assertEqual(len(eval_res["matched_skills"]), 5)
        self.assertEqual(len(eval_res["missing_skills"]), 0)
        print("PASS: Scenario 8 - Resume and manually entered skills")

    def test_09_duplicate_and_overlapping_internship_requirements(self):
        """9. Duplicate and overlapping internship requirements."""
        # Internship lists React multiple times under different aliases
        reqs = ["React", "react.js", "ReactJS", "Frontend Development"]
        student = ["React"]

        eval_res = evaluate_skill_coverage(student, reqs)
        # React is 1 unique requirement, Frontend Development is 2nd unique requirement (fully covered by React)
        self.assertEqual(eval_res["readiness_score"], 100.0)
        self.assertEqual(eval_res["total_required_skills"], 2)
        self.assertEqual(len(eval_res["missing_skills"]), 0)
        self.assertEqual(len(eval_res["recommended_skills"]), 0)
        print("PASS: Scenario 9 - Duplicate and overlapping internship requirements")

    def test_10_unknown_skills_and_insufficient_evidence(self):
        """10. Unknown skills and insufficient evidence."""
        unknown_req = "Quantum Hyperthreading Paradigm"
        eval_res = evaluate_skill_coverage(["Python"], [unknown_req])

        self.assertEqual(eval_res["readiness_score"], 0.0)
        self.assertIn(unknown_req, eval_res["missing_skills"])

        # Check breakdown status is UNVERIFIED_MISSING
        breakdown = eval_res["coverage_breakdown"][0]
        self.assertEqual(breakdown["status"], "UNVERIFIED_MISSING")

        # Must not fabricate learning sources or mark project eligible
        rec_items = build_recommended_skills_response([unknown_req])
        self.assertEqual(len(rec_items), 1)
        self.assertFalse(rec_items[0]["project_eligible"])
        self.assertFalse(rec_items[0]["learning_source_allowed"])
        self.assertEqual(len(rec_items[0]["learning_sources"]), 0)
        print("PASS: Scenario 10 - Unknown skills and insufficient evidence")

    def test_11_readiness_score_consistency(self):
        """11. Readiness score consistency across recommendation.py, skill_gap.py, and what_if.py."""
        student = ["Python", "SQL"]
        reqs = ["Python", "SQL", "Docker", "Kubernetes"]

        # 1. Recommendation endpoint service
        rec_res = calculate_skill_match(student, reqs)
        # 2. Skill Gap endpoint service
        gap_res = identify_skill_gaps(student, reqs)
        # 3. What-If simulator (with 0 additional skills)
        whatif_res = calculate_what_if_readiness(student, reqs, [])

        self.assertEqual(rec_res["readiness_score"], 50.0)
        self.assertEqual(gap_res["readiness_score"], 50.0)
        self.assertEqual(whatif_res["current_readiness"], 50.0)
        self.assertEqual(whatif_res["simulated_readiness"], 50.0)
        self.assertEqual(whatif_res["improvement"], 0.0)

        # Matched skills count must match
        self.assertEqual(len(rec_res["matched_skills"]), 2)
        self.assertEqual(gap_res["matched_skills"], 2)
        print("PASS: Scenario 11 - Readiness score consistency")

    def test_12_recommended_learning_resources_and_project_eligibility(self):
        """12. Recommended learning resources and project eligibility."""
        missing = ["MongoDB", "Communication", "Microsoft Excel"]
        rec_items = build_recommended_skills_response(missing)

        for item in rec_items:
            if item["skill"] == "MongoDB":
                self.assertTrue(item["project_eligible"])
                self.assertTrue(item["learning_source_allowed"])
                self.assertTrue(any("mongodb.com" in s["url"] for s in item["learning_sources"]))
            elif item["skill"] == "Communication":
                self.assertFalse(item["project_eligible"])
                self.assertFalse(item["learning_source_allowed"])
                self.assertEqual(len(item["learning_sources"]), 0)
            elif item["skill"] == "Microsoft Excel":
                self.assertFalse(item["project_eligible"])
                self.assertTrue(item["learning_source_allowed"])
                self.assertTrue(any("microsoft.com" in s["url"] for s in item["learning_sources"]))
        print("PASS: Scenario 12 - Recommended learning resources and project eligibility")

    def test_13_what_if_simulator_calculations(self):
        """13. What-If Simulator calculations across technical, operational, and soft skills."""
        student = ["HTML", "CSS"]
        reqs = ["Frontend Development", "Docker", "Communication"]

        # Current readiness:
        # Frontend Development: 0.5 (HTML+CSS partial)
        # Docker: 0.0
        # Communication: 0.0
        # Total: (0.5 + 0 + 0) / 3 * 100 = 16.67%
        whatif_initial = calculate_what_if_readiness(student, reqs, [])
        self.assertEqual(whatif_initial["current_readiness"], 16.67)

        # Simulate adding JavaScript: Frontend Development becomes 1.0 full
        # Total: (1.0 + 0 + 0) / 3 * 100 = 33.33%
        whatif_js = calculate_what_if_readiness(student, reqs, ["JavaScript"])
        self.assertEqual(whatif_js["simulated_readiness"], 33.33)
        self.assertEqual(whatif_js["improvement"], 16.66)
        self.assertIn("Frontend Development", whatif_js["newly_matched_skills"])

        # Simulate adding Communication (soft skill)
        # Total: (0.5 + 0 + 1.0) / 3 * 100 = 50.0%
        whatif_comm = calculate_what_if_readiness(student, reqs, ["Communication"])
        self.assertEqual(whatif_comm["simulated_readiness"], 50.0)
        self.assertIn("Communication", whatif_comm["newly_matched_skills"])
        print("PASS: Scenario 13 - What-If Simulator calculations")

    def test_14_internships_with_no_validated_skill_requirements(self):
        """14. Internships with no validated skill requirements yield 'N/A' readiness."""
        student = ["Python", "React"]

        # Case 14A: Completely empty requirements
        res_empty = calculate_skill_match(student, [])
        self.assertEqual(res_empty["readiness_score"], "N/A")
        self.assertEqual(res_empty["total_required_skills"], 0)

        gap_empty = identify_skill_gaps(student, [])
        self.assertEqual(gap_empty["readiness_score"], "N/A")
        self.assertEqual(gap_empty["total_required_skills"], 0)

        whatif_empty = calculate_what_if_readiness(student, [], ["Docker"])
        self.assertEqual(whatif_empty["current_readiness"], "N/A")
        self.assertEqual(whatif_empty["simulated_readiness"], "N/A")
        self.assertEqual(whatif_empty["improvement"], 0.0)

        # Case 14B: Only non-skill eligibility requirements (e.g. B.Tech, MCA)
        elig_only = ["B.Tech", "MCA", "Graduation Year"]
        res_elig = calculate_skill_match(student, elig_only)
        self.assertEqual(res_elig["readiness_score"], "N/A")

        gap_elig = identify_skill_gaps(student, elig_only)
        self.assertEqual(gap_elig["readiness_score"], "N/A")
        self.assertEqual(len(gap_elig["eligibility_requirements"]), 3)
        self.assertEqual(len(gap_elig["missing_skills"]), 0)
        print("PASS: Scenario 14 - Internships with no validated skill requirements")

    def test_15_newly_encountered_skills_dynamically_handled(self):
        """15. Newly encountered skills that are not explicitly listed in existing taxonomy."""
        new_tech_skill = "Mojo Programming Language"
        new_unknown_skill = "Quantum Entanglement Synthesizer"

        student = ["Python"]
        reqs = ["Python", new_tech_skill, new_unknown_skill]

        res = evaluate_skill_coverage(student, reqs)
        # 1 out of 3 matched -> 33.33%
        self.assertEqual(res["readiness_score"], 33.33)
        self.assertEqual(len(res["matched_skills"]), 1)
        self.assertIn("Python", res["matched_skills"])
        self.assertEqual(len(res["missing_skills"]), 2)

        # Preserved in recommended skills without crashing
        self.assertIn(get_canonical_skill_name(new_tech_skill), res["recommended_skills"])
        self.assertIn(get_canonical_skill_name(new_unknown_skill), res["recommended_skills"])
        print("PASS: Scenario 15 - Newly encountered skills dynamically handled")


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("RUNNING GENERALIZED SKILL EQUIVALENCE ACCEPTANCE TEST SUITE")
    print("=" * 60)
    suite = unittest.TestLoader().loadTestsFromTestCase(TestSkillEquivalenceSystem)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    if result.wasSuccessful():
        print("\n" + "=" * 60)
        print("ALL 15 SKILL EQUIVALENCE TEST SCENARIOS PASSED SUCCESSFULLY!")
        print("=" * 60)
    else:
        sys.exit(1)
