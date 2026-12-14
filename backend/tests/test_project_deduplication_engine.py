import sys
import os
import unittest
from typing import List, Dict, Any

# Ensure backend root is on sys.path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

from bson import ObjectId
from database.mongodb import internships_collection, student_profiles_collection, projects_collection
from services.project_deduplication import (
    are_projects_near_duplicates,
    deduplicate_and_diversify_projects,
    compute_string_similarity,
    extract_core_concept
)
from services.project_ranking import calculate_project_score
from services.project_matching import calculate_project_relevance
from services.project_recommendation_engine import get_project_recommendations_for_internship
from services.dynamic_project_generator import fallback_generate_dynamic_projects, select_best_domain_blueprints


class TestProjectDeduplicationEngine(unittest.TestCase):

    def setUp(self):
        self.student_skills = ["Python", "SQL", "Git"]

    # -------------------------------------------------------------------------
    # TEST 1: Exact Duplicate Titles
    # -------------------------------------------------------------------------
    def test_01_exact_duplicate_titles(self):
        p1 = {
            "project_id": "proj_1",
            "title": "Medical Image Analysis System",
            "problem_statement": "Detecting pulmonary nodules in chest X-rays.",
            "description": "Deep learning convolutional neural network pipeline.",
            "technologies": ["Python", "PyTorch", "OpenCV"],
            "skills": ["Deep Learning", "Computer Vision"],
            "covered_skills": ["Deep Learning"],
            "final_score": 85.0
        }
        p2 = {
            "project_id": "proj_2",
            "title": "Medical Image Analysis System",
            "problem_statement": "Automating diagnostic radiograph scanning.",
            "description": "Image classifier using pre-trained convolutional layers.",
            "technologies": ["Python", "TensorFlow"],
            "skills": ["Deep Learning", "Computer Vision"],
            "covered_skills": ["Deep Learning"],
            "final_score": 80.0
        }

        is_dup, score, reason = are_projects_near_duplicates(p1, p2)
        self.assertTrue(is_dup, "Exact duplicate titles must be rejected")
        self.assertEqual(score, 1.0)

        # In deduplication, only the higher-scoring project should be kept
        accepted = deduplicate_and_diversify_projects([p1, p2], missing_skills=["Deep Learning"])
        self.assertEqual(len(accepted), 1)
        self.assertEqual(accepted[0]["project_id"], "proj_1")

    # -------------------------------------------------------------------------
    # TEST 2: Different Titles with Nearly Identical Descriptions
    # -------------------------------------------------------------------------
    def test_02_different_titles_nearly_identical_descriptions(self):
        p1 = {
            "project_id": "proj_1",
            "title": "RAG Knowledge Management Service",
            "problem_statement": "Employees waste hours searching internal PDFs for policy answers.",
            "description": "Build an enterprise document search engine using LangChain vector embeddings, ChromaDB semantic search, and streaming LLM responses with citations.",
            "technologies": ["Python", "LangChain", "LLM", "ChromaDB"],
            "skills": ["LLM", "Prompt Engineering"],
            "covered_skills": ["LLM"],
            "final_score": 88.0
        }
        p2 = {
            "project_id": "proj_2",
            "title": "Document Intelligence Assistant",
            "problem_statement": "Employees waste hours searching internal PDFs for policy answers.",
            "description": "Build an enterprise document search engine using LangChain vector embeddings, ChromaDB semantic search, and streaming LLM responses with citations.",
            "technologies": ["Python", "LangChain", "LLM", "ChromaDB"],
            "skills": ["LLM", "Prompt Engineering"],
            "covered_skills": ["LLM"],
            "final_score": 82.0
        }

        is_dup, score, reason = are_projects_near_duplicates(p1, p2)
        self.assertTrue(is_dup, f"Near-identical descriptions should be detected as duplicates. Reason: {reason}")
        self.assertGreaterEqual(score, 0.70)

        accepted = deduplicate_and_diversify_projects([p1, p2], missing_skills=["LLM"])
        self.assertEqual(len(accepted), 1)
        self.assertEqual(accepted[0]["project_id"], "proj_1")

    # -------------------------------------------------------------------------
    # TEST 3: Same Technologies but Genuinely Different Objectives
    # -------------------------------------------------------------------------
    def test_03_same_technologies_different_objectives(self):
        # Both use Python, LLM, FastAPI, Docker
        p_rag = {
            "project_id": "proj_rag",
            "title": "Enterprise Document Intelligence & RAG Knowledge Engine",
            "problem_statement": "Enterprise teams struggle to extract accurate, grounded insights from massive unstructured documentation, resulting in hallucinated answers.",
            "description": "Architect a production-ready Retrieval-Augmented Generation (RAG) system utilizing vector embeddings, semantic hybrid search, and hallucination guardrails.",
            "key_features": ["Hybrid vector retrieval with ChromaDB", "Citation verification highlighting source passages", "Hallucination guardrail validation"],
            "technologies": ["Python", "LangChain", "LLM", "FastAPI", "Docker"],
            "skills": ["LLM", "Prompt Engineering", "Artificial Intelligence"],
            "covered_skills": ["LLM"],
            "final_score": 90.0
        }
        p_agent = {
            "project_id": "proj_agent",
            "title": "Autonomous Multi-Agent Market Intelligence Assistant",
            "problem_statement": "Financial analysts spend countless hours manually collecting, synthesizing, and summarizing financial news, SEC filings, and quarterly earnings data.",
            "description": "Develop a multi-agent system where specialized AI agents collaborate to plan research tasks, execute web search tools, summarize market trends, and produce structured analytical reports.",
            "key_features": ["Stateful multi-agent graph orchestration", "Automated query planning and web scraping agent", "JSON schema validation for reports"],
            "technologies": ["Python", "LangChain", "LLM", "FastAPI", "Docker"],
            "skills": ["LLM", "Prompt Engineering", "Artificial Intelligence"],
            "covered_skills": ["LLM"],
            "final_score": 88.0
        }

        is_dup, score, reason = are_projects_near_duplicates(p_rag, p_agent)
        self.assertFalse(is_dup, f"Projects with different problems must NOT be rejected simply for sharing tech! Score: {score}, reason: {reason}")

        accepted = deduplicate_and_diversify_projects([p_rag, p_agent], missing_skills=["LLM"])
        self.assertEqual(len(accepted), 2, "Both genuinely distinct projects must be accepted")

    # -------------------------------------------------------------------------
    # TEST 4: Overlapping Skills but Distinct Functionality
    # -------------------------------------------------------------------------
    def test_04_overlapping_skills_distinct_functionality(self):
        p_churn = {
            "project_id": "proj_churn",
            "title": "Customer Churn & Lifetime Value Early-Warning System",
            "problem_statement": "SaaS businesses lose significant recurring revenue because customer churn signals are detected too late to intervene.",
            "description": "Develop an end-to-end predictive machine learning pipeline that ingests customer usage metrics, identifies at-risk accounts, and suggests retention actions.",
            "key_features": ["Automated feature engineering pipeline", "XGBoost classification model", "SHAP explainability breakdown"],
            "technologies": ["Python", "Pandas", "Scikit-learn", "XGBoost"],
            "skills": ["Machine Learning", "Python", "Data Analytics"],
            "covered_skills": ["Machine Learning", "Data Analytics"],
            "final_score": 86.0
        }
        p_bi = {
            "project_id": "proj_bi",
            "title": "Executive Sales & Revenue Performance Analytics Platform",
            "problem_statement": "Business leadership lacks real-time visibility into multi-channel sales performance and pipeline conversion bottlenecks.",
            "description": "Construct an enterprise business intelligence platform that extracts transactional data, performs dimensional modeling, and renders executive KPI dashboards.",
            "key_features": ["Star-schema dimensional modeling", "Automated SQL aggregation jobs", "Interactive PowerBI executive dashboard"],
            "technologies": ["Python", "SQL", "Pandas", "PowerBI"],
            "skills": ["Data Analytics", "SQL", "Python"],
            "covered_skills": ["Data Analytics"],
            "final_score": 84.0
        }

        is_dup, score, reason = are_projects_near_duplicates(p_churn, p_bi)
        self.assertFalse(is_dup, f"Predictive Churn vs Executive BI are distinct functionality! Reason: {reason}")

        accepted = deduplicate_and_diversify_projects([p_churn, p_bi], missing_skills=["Machine Learning", "Data Analytics"])
        self.assertEqual(len(accepted), 2)

    # -------------------------------------------------------------------------
    # TEST 5: Deduplication Across Curated and AI-Generated Projects
    # -------------------------------------------------------------------------
    def test_05_curated_vs_ai_generated_deduplication(self):
        curated_proj = {
            "project_id": "curated_rag_1",
            "title": "Enterprise Document Intelligence & RAG Knowledge Engine",
            "problem_statement": "Enterprise teams struggle to extract accurate insights from massive documentation.",
            "description": "Architect a production-ready RAG system utilizing vector embeddings and semantic hybrid search.",
            "technologies": ["Python", "LangChain", "LLM", "ChromaDB"],
            "skills": ["LLM", "Prompt Engineering"],
            "covered_skills": ["LLM"],
            "project_type": "curated",
            "final_score": 85.0
        }
        ai_proj = {
            "project_id": "ai_rag_2",
            "title": "Enterprise Document Intelligence & RAG Knowledge Engine",
            "problem_statement": "Enterprise teams struggle to extract accurate insights from massive documentation.",
            "description": "Architect a production-ready RAG system utilizing vector embeddings and semantic hybrid search.",
            "technologies": ["Python", "LangChain", "LLM", "ChromaDB"],
            "skills": ["LLM", "Prompt Engineering"],
            "covered_skills": ["LLM"],
            "project_type": "ai_generated",
            "final_score": 85.0
        }

        # They are duplicates
        is_dup, _, _ = are_projects_near_duplicates(curated_proj, ai_proj)
        self.assertTrue(is_dup)

        # On score tie, curated must win
        accepted = deduplicate_and_diversify_projects([ai_proj, curated_proj], missing_skills=["LLM"])
        self.assertEqual(len(accepted), 1)
        self.assertEqual(accepted[0]["project_id"], "curated_rag_1")
        self.assertEqual(accepted[0]["project_type"], "curated")

    # -------------------------------------------------------------------------
    # TEST 6: Strict Preservation of Existing Ranking Formula (50/25/15/10)
    # -------------------------------------------------------------------------
    def test_06_preserve_ranking_formula(self):
        # coverage_score = 100
        # project_domain = "Machine Learning", internship_domain = "Machine Learning" -> domain_score = 100
        # project_skills = ["Python", "TensorFlow"], student_skills = ["Python"] -> compat = 50%
        # difficulty = "Intermediate" -> 80
        # Expected:
        # 100 * 0.50 = 50
        # 100 * 0.25 = 25
        # 50 * 0.15 = 7.5
        # 80 * 0.10 = 8.0
        # Total = 50 + 25 + 7.5 + 8.0 = 90.5
        score_res = calculate_project_score(
            coverage_score=100.0,
            project_domain="Machine Learning",
            internship_domain="Machine Learning",
            project_skills=["Python", "TensorFlow"],
            student_skills=["Python"],
            project_difficulty="Intermediate"
        )

        self.assertEqual(score_res["final_score"], 90.5)
        self.assertEqual(score_res["skill_gap_score"], 100.0)
        self.assertEqual(score_res["domain_score"], 100)
        self.assertEqual(score_res["compatibility_score"], 50.0)
        self.assertEqual(score_res["difficulty_score"], 80)

    # -------------------------------------------------------------------------
    # TEST 7: Correct Missing-Skill Coverage After Deduplication
    # -------------------------------------------------------------------------
    def test_07_correct_missing_skill_coverage_after_dedup(self):
        # Missing skills: ["LLM", "Prompt Engineering", "Docker"]
        # Project 1 covers ["LLM", "Prompt Engineering"]
        # Project 2 (duplicate of Project 1) covers ["LLM"]
        # Project 3 (distinct) covers ["Docker"]
        p1 = {
            "project_id": "p1",
            "title": "Enterprise Document Intelligence & RAG Knowledge Engine",
            "problem_statement": "Unstructured document querying problem.",
            "description": "RAG pipeline using LangChain and ChromaDB.",
            "covered_skills": ["LLM", "Prompt Engineering"],
            "skills": ["LLM", "Prompt Engineering"],
            "technologies": ["Python", "LangChain", "LLM"],
            "final_score": 90.0
        }
        p2 = {
            "project_id": "p2",
            "title": "Enterprise Document Intelligence & RAG Knowledge Engine",
            "problem_statement": "Unstructured document querying problem.",
            "description": "RAG pipeline using LangChain and ChromaDB.",
            "covered_skills": ["LLM"],
            "skills": ["LLM"],
            "technologies": ["Python", "LangChain", "LLM"],
            "final_score": 85.0
        }
        p3 = {
            "project_id": "p3",
            "title": "Automated Multi-Stage Cloud CI/CD Pipeline & Kubernetes GitOps",
            "problem_statement": "Manual cloud deployment drift and downtime.",
            "description": "GitOps automated deployment pipeline with containerization.",
            "covered_skills": ["Docker"],
            "skills": ["Docker", "Kubernetes"],
            "technologies": ["Docker", "AWS", "Linux"],
            "final_score": 80.0
        }

        accepted = deduplicate_and_diversify_projects([p1, p2, p3], missing_skills=["LLM", "Prompt Engineering", "Docker"])
        self.assertEqual(len(accepted), 2)
        titles = [p["title"] for p in accepted]
        self.assertIn("Enterprise Document Intelligence & RAG Knowledge Engine", titles)
        self.assertIn("Automated Multi-Stage Cloud CI/CD Pipeline & Kubernetes GitOps", titles)

        # Coverage must be (3 / 3) * 100 = 100.0%
        covered = set()
        for p in accepted:
            covered.update(p["covered_skills"])
        coverage_pct = round((len(covered.intersection({"llm", "prompt engineering", "docker"})) / 3) * 100, 2)
        # using normalized strings
        norm_covered = {s.lower() for s in covered}
        norm_missing = {"llm", "prompt engineering", "docker"}
        self.assertEqual(len(norm_covered.intersection(norm_missing)), 3)

    # -------------------------------------------------------------------------
    # TEST 8: Recommendations Across Multiple Domains
    # -------------------------------------------------------------------------
    def test_08_multi_domain_recommendations(self):
        domains_to_test = [
            ("Computer Science & IT", ["LLM", "Prompt Engineering"]),
            ("Deep Learning", ["Computer Vision", "PyTorch"]),
            ("Cloud Computing", ["Docker", "Kubernetes", "AWS"]),
            ("Cybersecurity", ["Cybersecurity", "Networking"]),
            ("Data Analytics", ["SQL", "PowerBI"]),
            ("Finance", ["Financial Modeling"])
        ]

        for domain, missing in domains_to_test:
            blueprints = select_best_domain_blueprints(domain, missing)
            self.assertTrue(len(blueprints) >= 1, f"Should have blueprints for {domain}")

            generated = fallback_generate_dynamic_projects(
                missing_skills=missing,
                domain=domain,
                internship_title=f"Sample {domain} Intern"
            )
            self.assertTrue(len(generated) >= 1, f"Failed to generate project for {domain}")
            first_proj = generated[0]
            self.assertTrue(bool(first_proj.get("problem_statement")), f"Empty problem_statement in {domain}")
            self.assertTrue(bool(first_proj.get("key_features")), f"Empty key_features in {domain}")
            self.assertTrue(bool(first_proj.get("recommendation_reason")), f"Empty recommendation_reason in {domain}")
            self.assertFalse("Portfolio Service with" in first_proj.get("title"), f"Found cookie cutter title in {domain}")

    # -------------------------------------------------------------------------
    # TEST 9: Scenarios Where Fewer Than 5 Distinct Projects Exist
    # -------------------------------------------------------------------------
    def test_09_fewer_than_five_distinct_projects(self):
        # When only 2 distinct projects are available, deduplicate_and_diversify_projects
        # must return exactly 2 projects without inventing duplicate copies.
        cand1 = {
            "project_id": "c1",
            "title": "Enterprise Document Intelligence & RAG Knowledge Engine",
            "problem_statement": "Unstructured knowledge retrieval challenge.",
            "description": "RAG pipeline architecture.",
            "covered_skills": ["LLM"],
            "technologies": ["Python", "LLM"],
            "final_score": 88.0
        }
        cand2 = {
            "project_id": "c2",
            "title": "Autonomous Multi-Agent Market Intelligence Assistant",
            "problem_statement": "Automated market research challenge.",
            "description": "Multi-agent coordination architecture.",
            "covered_skills": ["LLM"],
            "technologies": ["Python", "LLM"],
            "final_score": 84.0
        }

        accepted = deduplicate_and_diversify_projects([cand1, cand2], missing_skills=["LLM"], max_projects=5)
        self.assertEqual(len(accepted), 2, "Must return exactly 2 distinct projects without padding with duplicates")


if __name__ == "__main__":
    unittest.main()
