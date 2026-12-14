import os
import json
import re
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from dotenv import load_dotenv

from database.mongodb import projects_collection
from services.internship_ingestion.skill_extractor import normalize_skill
from services.skill_classification import is_project_addressable, classify_skill
from services.project_deduplication import are_projects_near_duplicates

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
DYNAMIC_PROJECT_COVERAGE_THRESHOLD = float(os.getenv("DYNAMIC_PROJECT_COVERAGE_THRESHOLD", "0.70"))


class GeneratedProjectSchema(BaseModel):
    title: str = Field(..., description="Action-oriented, specific buildable project title")
    problem_statement: str = Field(..., description="The real-world problem being solved")
    description: str = Field(..., description="2-3 sentence project summary explaining key architecture and features")
    key_features: List[str] = Field(..., description="3-5 concrete deliverables and functional capabilities")
    skills: List[str] = Field(..., description="Target skills demonstrated by this project")
    domain: str = Field(..., description="Technology domain")
    difficulty: str = Field(default="Intermediate", description="Beginner, Intermediate, or Advanced")
    technologies: List[str] = Field(..., description="Specific tools, libraries, and frameworks used")
    project_type: str = Field(default="ai_generated", description="Always 'ai_generated'")
    estimated_duration: str = Field(default="2 - 3 weeks", description="Estimated completion duration")
    covered_skills: List[str] = Field(default=[], description="Specific missing skills addressed by this project")
    recommendation_reason: Optional[str] = Field(default=None, description="Clear explanation of why this project is recommended")


# High-quality distinct project blueprint templates across role families
DOMAIN_BLUEPRINTS = {
    "ai_llm": [
        {
            "blueprint_id": "rag_knowledge_engine",
            "title_template": "Enterprise Document Intelligence & RAG Knowledge Engine",
            "problem": "Enterprise teams struggle to extract accurate, grounded insights from massive unstructured documentation, resulting in hallucinated answers and lost productivity.",
            "description": "Architect a production-ready Retrieval-Augmented Generation (RAG) system utilizing vector embeddings, semantic hybrid search, and hallucination guardrails to query organizational knowledge bases.",
            "features": [
                "Hybrid dense and sparse vector retrieval with ChromaDB/FAISS",
                "Dynamic prompt templating with hallucination check guardrails",
                "Citation verification highlighting source passages",
                "REST API endpoints with streaming token responses"
            ],
            "default_tech": ["Python", "LangChain", "LLM", "ChromaDB", "FastAPI", "Docker"],
            "difficulty": "Intermediate",
            "duration": "3 - 4 weeks"
        },
        {
            "blueprint_id": "multi_agent_orchestrator",
            "title_template": "Autonomous Multi-Agent Task Orchestration & Workflow Engine",
            "problem": "Complex business analysis tasks requiring sequential research, tool usage, and verification cannot be solved reliably with single-prompt LLM calls.",
            "description": "Develop a multi-agent system where specialized AI agents collaborate to plan research tasks, execute web search tools, summarize market trends, and produce structured analytical reports.",
            "features": [
                "Stateful multi-agent graph orchestration with dynamic tool calling",
                "Automated query planning and web scraping agent",
                "JSON schema validation for structured analytical reports",
                "Human-in-the-loop review workflow"
            ],
            "default_tech": ["Python", "LangChain", "LLM", "Pydantic", "FastAPI"],
            "difficulty": "Advanced",
            "duration": "3 - 4 weeks"
        },
        {
            "blueprint_id": "prompt_eval_studio",
            "title_template": "LLM Prompt Evaluation & Adversarial Red-Teaming Studio",
            "problem": "Deploying generative AI applications into production risks severe brand damage from prompt injections, jailbreaks, toxicity, and silent model drift.",
            "description": "Build an automated testing and benchmarking suite that stresses LLM prompts against adversarial jailbreaks, measures hallucination rates, and tracks regression metrics across model versions.",
            "features": [
                "Automated adversarial prompt perturbation test runner",
                "Multi-metric evaluation framework (toxicity, factual accuracy, latency)",
                "Side-by-side model response comparison dashboard",
                "Automated CI/CD regression test reporter"
            ],
            "default_tech": ["Python", "Prompt Engineering", "LLM", "PyTest", "FastAPI"],
            "difficulty": "Intermediate",
            "duration": "2 - 3 weeks"
        }
    ],
    "machine_learning": [
        {
            "blueprint_id": "predictive_ml_pipeline",
            "title_template": "Production Predictive ML Pipeline & Model Monitoring Service",
            "problem": "Machine learning models degrade silently in production when underlying data distributions shift, leading to bad business decisions.",
            "description": "Develop an end-to-end predictive machine learning platform featuring automated feature engineering, model training with hyperparameter tuning, and real-time concept drift detection.",
            "features": [
                "Automated feature store and data preprocessing pipeline",
                "Cross-validated ensemble modeling with SHAP explainability",
                "Real-time concept drift detection (KS test) and metric logging",
                "RESTful prediction API with sub-50ms inference latency"
            ],
            "default_tech": ["Python", "Scikit-learn", "Pandas", "NumPy", "FastAPI", "Docker"],
            "difficulty": "Intermediate",
            "duration": "3 - 4 weeks"
        },
        {
            "blueprint_id": "vision_defect_detection",
            "title_template": "Real-Time Visual Defect Detection & Quality Assurance Pipeline",
            "problem": "Manual visual inspection on production lines suffers from human fatigue and high error rates, allowing defective products to reach customers.",
            "description": "Build a computer vision pipeline that processes high-speed video frames, detects visual surface defects, and highlights anomaly bounding boxes with confidence scores.",
            "features": [
                "Convolutional neural network transfer learning with ResNet/YOLO",
                "Grad-CAM visual explainability heatmap overlay",
                "Real-time defect alert trigger with webhook notifications",
                "Inference benchmarking dashboard with GPU acceleration support"
            ],
            "default_tech": ["Python", "OpenCV", "PyTorch", "NumPy", "Docker"],
            "difficulty": "Advanced",
            "duration": "3 - 4 weeks"
        }
    ],
    "data_analytics": [
        {
            "blueprint_id": "executive_bi_platform",
            "title_template": "Executive KPI Analytics Platform & Revenue Intelligence Engine",
            "problem": "Business leaders lack unified visibility across distributed sales and revenue streams, causing delayed strategic responses.",
            "description": "Construct an enterprise business intelligence platform that extracts transactional data, performs dimensional modeling, and renders executive KPI dashboards.",
            "features": [
                "Star-schema dimensional data modeling and SQL aggregation queries",
                "Automated data validation and anomaly detection pipeline",
                "Interactive BI dashboard with multi-dimensional slice-and-dice filters",
                "Automated monthly executive summary report generation"
            ],
            "default_tech": ["Python", "SQL", "Pandas", "PowerBI", "PostgreSQL"],
            "difficulty": "Intermediate",
            "duration": "2 - 3 weeks"
        }
    ],
    "devops_cloud": [
        {
            "blueprint_id": "gitops_cicd_pipeline",
            "title_template": "Automated Multi-Stage Cloud CI/CD Pipeline & GitOps Orchestrator",
            "problem": "Engineering teams face frequent deployment failures and configuration drift when deploying applications manually across staging and production clusters.",
            "description": "Implement a production-grade GitOps continuous integration and continuous deployment (CI/CD) pipeline that automates testing, container image building, security scanning, and Kubernetes deployment.",
            "features": [
                "Automated GitHub Actions workflow for linting, testing, and container tagging",
                "Trivy container security vulnerability scanner and automated quality gates",
                "GitOps automated continuous deployment to multi-node Kubernetes cluster",
                "Prometheus and Grafana infrastructure monitoring with custom alerting rules"
            ],
            "default_tech": ["AWS", "Docker", "Kubernetes", "Linux", "Git", "GitHub Actions"],
            "difficulty": "Advanced",
            "duration": "3 - 4 weeks"
        }
    ],
    "cybersecurity": [
        {
            "blueprint_id": "security_scanner",
            "title_template": "Automated Web Application Vulnerability Scanner & Security Auditor",
            "problem": "Modern web applications frequently expose unauthenticated endpoints and misconfigurations that expose organizations to cyber attacks.",
            "description": "Build an automated security auditing engine that inspects target web applications for common OWASP Top 10 vulnerabilities, misconfigurations, and outdated dependencies.",
            "features": [
                "Asynchronous port scanning and HTTP header security auditing",
                "Automated SQL injection and Cross-Site Scripting (XSS) payload testing heuristics",
                "SSL/TLS certificate cipher suite and validity inspection",
                "Structured executive PDF report generation with CVSS risk scoring"
            ],
            "default_tech": ["Python", "Linux", "Networking", "REST APIs", "Docker"],
            "difficulty": "Intermediate",
            "duration": "2 - 3 weeks"
        }
    ],
    "web_software": [
        {
            "blueprint_id": "collaborative_workspace",
            "title_template": "High-Concurrency Collaborative Workspace & Real-Time Sync Service",
            "problem": "Distributed teams lack low-latency collaborative document editing tools with conflict-free offline synchronization.",
            "description": "Architect a modern real-time collaborative workspace featuring WebSocket bidirectional state synchronization, optimistic UI updates, and role-based access control.",
            "features": [
                "WebSocket bidirectional event pipeline with conflict resolution",
                "Optimistic UI updates and offline cache synchronization",
                "Modular REST API microservices with JWT authentication and RBAC",
                "Comprehensive integration test suite with Jest and PyTest"
            ],
            "default_tech": ["React", "TypeScript", "FastAPI", "Node.js", "MongoDB", "WebSockets"],
            "difficulty": "Intermediate",
            "duration": "3 - 4 weeks"
        }
    ]
}


def get_cached_ai_projects(missing_skills: List[str], domain: str) -> List[Dict[str, Any]]:
    """
    Search MongoDB for previously generated AI projects that cover the requested missing skills.
    Only returns high-quality projects that are not stale cookie-cutter templates.
    """
    addressable_missing = [s for s in missing_skills if is_project_addressable(s)]
    if not addressable_missing:
        return []

    norm_missing = set(normalize_skill(s) for s in addressable_missing if s.strip())

    cursor = projects_collection.find({"project_type": "ai_generated"})
    matching_cached = []

    for doc in cursor:
        title = doc.get("title", "")
        # Skip legacy cookie-cutter titles
        if "portfolio service with" in title.lower() or "predictive intelligence dashboard" in title.lower():
            continue

        proj_skills = [s for s in doc.get("skills", []) if is_project_addressable(s)]
        norm_proj_skills = set(normalize_skill(s) for s in proj_skills if s.strip())

        covered = norm_proj_skills.intersection(norm_missing)
        if len(covered) > 0:
            doc_copy = dict(doc)
            doc_copy["_id"] = str(doc["_id"])
            doc_copy["skills"] = proj_skills
            doc_copy["covered_skills"] = list(covered)
            # Ensure required fields exist
            if not doc_copy.get("problem_statement"):
                doc_copy["problem_statement"] = doc_copy.get("description", "")
            if not doc_copy.get("key_features"):
                doc_copy["key_features"] = [
                    f"Core implementation of {', '.join(proj_skills[:3])}",
                    "End-to-end testing and input validation suite",
                    "Modular architecture with deployment configuration"
                ]
            matching_cached.append(doc_copy)

    return matching_cached


def select_best_domain_blueprints(domain: str, missing_skills: List[str]) -> List[Dict[str, Any]]:
    """Selects appropriate blueprint family based on domain and missing skills."""
    norm_skills_lower = [s.lower() for s in missing_skills]
    domain_lower = domain.lower()

    if any(k in norm_skills_lower for k in ["llm", "prompt engineering", "langchain", "rag", "artificial intelligence", "genai"]) or "llm" in domain_lower or "artificial intelligence" in domain_lower:
        return DOMAIN_BLUEPRINTS["ai_llm"]
    elif any(k in norm_skills_lower for k in ["computer vision", "opencv", "deep learning", "pytorch", "tensorflow", "yolo"]):
        return DOMAIN_BLUEPRINTS["machine_learning"]
    elif any(k in norm_skills_lower for k in ["machine learning", "scikit-learn", "data science"]) or "machine learning" in domain_lower:
        return DOMAIN_BLUEPRINTS["machine_learning"]
    elif any(k in norm_skills_lower for k in ["docker", "kubernetes", "aws", "ci/cd", "devops", "linux", "git"]) or "cloud" in domain_lower or "devops" in domain_lower:
        return DOMAIN_BLUEPRINTS["devops_cloud"]
    elif any(k in norm_skills_lower for k in ["cybersecurity", "networking", "security", "penetration testing"]) or "cyber" in domain_lower:
        return DOMAIN_BLUEPRINTS["cybersecurity"]
    elif any(k in norm_skills_lower for k in ["sql", "powerbi", "pandas", "data analytics", "business analytics"]) or "analytics" in domain_lower or "data" in domain_lower:
        return DOMAIN_BLUEPRINTS["data_analytics"]
    else:
        return DOMAIN_BLUEPRINTS["web_software"]


def fallback_generate_dynamic_projects(
    missing_skills: List[str],
    domain: str,
    internship_title: str
) -> List[Dict[str, Any]]:
    """
    Robust rule-based project generator using distinct, domain-specific blueprints.
    Guarantees skill-grounded, non-empty, buildable portfolio projects with genuine real-world problems.
    Generates distinct complementary projects with NO cookie-cutter repetition.
    """
    addressable_missing = [s for s in missing_skills if is_project_addressable(s)]
    if not addressable_missing:
        return []

    canonical_missing = [normalize_skill(s) for s in addressable_missing if normalize_skill(s)]
    if not canonical_missing:
        canonical_missing = addressable_missing

    blueprints = select_best_domain_blueprints(domain, canonical_missing)
    generated = []

    for i, bp in enumerate(blueprints[:2]):
        # Merge missing skills into technologies and skills list
        combined_tech = list(dict.fromkeys(canonical_missing + bp["default_tech"]))
        combined_skills = list(dict.fromkeys(canonical_missing + [bp["default_tech"][0]]))

        covered = [s for s in canonical_missing if s in combined_skills or s in combined_tech]
        if not covered:
            covered = canonical_missing

        rec_reason = f"Directly addresses your missing skill gaps ({', '.join(covered)}) by implementing {bp['title_template']} in {domain}."

        proj_doc = {
            "title": bp["title_template"],
            "problem_statement": bp["problem"],
            "description": bp["description"],
            "key_features": bp["features"],
            "skills": combined_skills,
            "domain": domain.strip().title() if domain else "Computer Science & IT",
            "difficulty": bp["difficulty"],
            "technologies": combined_tech,
            "project_type": "ai_generated",
            "estimated_duration": bp["duration"],
            "covered_skills": covered,
            "recommendation_reason": rec_reason,
            "source": "domain_blueprint_engine",
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        generated.append(proj_doc)

    return generated


def generate_dynamic_projects(
    internship_title: str,
    domain: str,
    description: str,
    required_skills: List[str],
    student_skills: List[str],
    missing_skills: List[str]
) -> List[Dict[str, Any]]:
    """
    Generates targeted, buildable portfolio projects ONLY for project-addressable candidate missing skills.
    Checks MongoDB cache first, calls Gemini API if key is present, and falls back to rule-based blueprints.
    Saves valid generated projects to MongoDB `projects` collection for future reuse and What-If compatibility.
    Rejects projects that only address soft or operational skills.
    """
    addressable_missing = [s for s in missing_skills if is_project_addressable(s)]
    if not addressable_missing:
        return []

    norm_missing = [normalize_skill(s) for s in addressable_missing if normalize_skill(s)]
    if not norm_missing:
        norm_missing = addressable_missing

    # 1. Check MongoDB for existing cached high-quality AI-generated projects
    cached = get_cached_ai_projects(norm_missing, domain)
    if cached:
        return cached

    # 2. Attempt Gemini API Generation if Key is Configured
    if GEMINI_API_KEY:
        try:
            from google import genai

            client = genai.Client(api_key=GEMINI_API_KEY)

            prompt = f"""
You are an expert Technical Mentor and Career Portfolio Project Designer.
Generate 1-2 practical, realistic, buildable portfolio projects for a student aiming for the following internship role:

Role Title: {internship_title}
Domain: {domain}
Internship Context: {description[:800]}
Validated Required Skills: {required_skills}
Student's Current Skills: {student_skills}
Student's Missing Technical/Domain Skill Gaps: {norm_missing}

STRICT REQUIREMENTS:
1. Each generated project MUST explicitly solve a distinct real-world problem and address: {norm_missing}.
2. Provide a concrete 'problem_statement' describing the specific real-world industry problem.
3. Provide 3-4 specific 'key_features' (deliverables and architectural components).
4. Provide a 'recommendation_reason' explaining why this project bridges their specific skill gap.
5. Do NOT generate vague or cookie-cutter titles like "Learn FastAPI" or "Portfolio Service with X". Use specific descriptive titles (e.g., "Enterprise Document Intelligence & RAG Knowledge Engine").
6. Do NOT recommend projects for soft skills or behavioral traits. Focus strictly on technical capabilities.
7. Return ONLY a valid JSON array of project objects matching this exact structure:

[
  {{
    "title": "Descriptive Project Title",
    "problem_statement": "The specific real-world problem being solved...",
    "description": "2-3 sentence project description explaining architecture and key features",
    "key_features": [
      "Key deliverable 1",
      "Key deliverable 2",
      "Key deliverable 3"
    ],
    "skills": {json.dumps(norm_missing)},
    "domain": "{domain}",
    "difficulty": "Intermediate",
    "technologies": {json.dumps(norm_missing)},
    "project_type": "ai_generated",
    "estimated_duration": "2 - 3 weeks",
    "covered_skills": {json.dumps(norm_missing)},
    "recommendation_reason": "Addresses your missing skill gap in..."
  }}
]
"""
            response = client.models.generate_content(
                model='gemini-flash-latest',
                contents=prompt,
            )

            raw_text = response.text.strip()
            if raw_text.startswith("```"):
                raw_text = re.sub(r'^```(?:json)?\n?', '', raw_text, flags=re.MULTILINE)
                raw_text = re.sub(r'```$', '', raw_text, flags=re.MULTILINE).strip()

            parsed_list = json.loads(raw_text)
            if isinstance(parsed_list, dict):
                parsed_list = [parsed_list]

            validated_projects = []
            for item in parsed_list:
                try:
                    validated = GeneratedProjectSchema(**item)
                    proj_dict = validated.model_dump()

                    # Sanitize skills: ensure no soft or operational skills remain
                    filtered_skills = [s for s in proj_dict.get("skills", []) if is_project_addressable(s)]
                    filtered_covered = [s for s in proj_dict.get("covered_skills", []) if is_project_addressable(s)]

                    if not filtered_skills or not filtered_covered:
                        continue

                    proj_dict["skills"] = filtered_skills
                    proj_dict["covered_skills"] = filtered_covered
                    proj_dict["generated_for_skills"] = sorted(norm_missing)
                    proj_dict["generated_for_domain"] = domain
                    proj_dict["source"] = "gemini"
                    proj_dict["created_at"] = datetime.utcnow().isoformat()
                    validated_projects.append(proj_dict)
                except Exception as val_err:
                    print(f"[DynamicProjectGenerator] Validation warning for item: {val_err}")

            if validated_projects:
                inserted_projects = []
                for p in validated_projects:
                    db_doc = dict(p)
                    res = projects_collection.insert_one(db_doc)
                    db_doc["_id"] = str(res.inserted_id)
                    inserted_projects.append(db_doc)
                return inserted_projects

        except Exception as gem_err:
            print(f"[DynamicProjectGenerator] Gemini API call failed: {gem_err}. Using blueprint fallback generator.")

    # 3. Fallback Blueprint Generator Execution
    fallback_projects = fallback_generate_dynamic_projects(norm_missing, domain, internship_title)
    inserted_fallback = []
    for p in fallback_projects:
        db_doc = dict(p)
        res = projects_collection.insert_one(db_doc)
        db_doc["_id"] = str(res.inserted_id)
        inserted_fallback.append(db_doc)

    return inserted_fallback
