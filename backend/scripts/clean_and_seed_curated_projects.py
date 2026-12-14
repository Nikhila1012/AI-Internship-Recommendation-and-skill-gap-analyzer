import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

from database.mongodb import projects_collection

BENCHMARK_PROJECTS = [
    {
        "title": "Enterprise Document Intelligence & RAG Knowledge Engine",
        "problem_statement": "Enterprise teams struggle to extract accurate, grounded insights from massive unstructured documentation, resulting in hallucinated answers and lost productivity.",
        "description": "Architect a production-ready Retrieval-Augmented Generation (RAG) system utilizing vector embeddings, semantic hybrid search, and hallucination guardrails to query organizational knowledge bases.",
        "key_features": [
            "Hybrid dense and sparse vector retrieval with ChromaDB",
            "Dynamic prompt templating with hallucination check guardrails",
            "Citation verification highlighting source passages",
            "REST API endpoints with streaming token responses"
        ],
        "technologies": ["Python", "LangChain", "LLM", "ChromaDB", "FastAPI", "Docker"],
        "skills": ["LLM", "Prompt Engineering", "Artificial Intelligence", "Python", "FastAPI", "RAG", "Machine Learning"],
        "domain": "Computer Science & IT",
        "difficulty": "Intermediate",
        "estimated_duration": "3 - 4 weeks",
        "project_type": "curated"
    },
    {
        "title": "Autonomous Multi-Agent Market Intelligence Assistant",
        "problem_statement": "Financial analysts spend countless hours manually collecting, synthesizing, and summarizing financial news, SEC filings, and quarterly earnings data.",
        "description": "Develop a multi-agent system where specialized AI agents collaborate to plan research tasks, execute web search tools, summarize market trends, and produce structured analytical reports.",
        "key_features": [
            "Stateful multi-agent graph orchestration with tool calling",
            "Automated query planning and web scraping agent",
            "JSON schema validation for structured financial reports",
            "Human-in-the-loop review workflow"
        ],
        "technologies": ["Python", "LangChain", "LLM", "Pydantic", "Streamlit"],
        "skills": ["LLM", "Prompt Engineering", "Artificial Intelligence", "Python"],
        "domain": "Computer Science & IT",
        "difficulty": "Advanced",
        "estimated_duration": "3 - 4 weeks",
        "project_type": "curated"
    },
    {
        "title": "Medical Diagnostic Image Anomaly Detection System",
        "problem_statement": "Radiologists face diagnostic fatigue when reviewing hundreds of high-resolution chest X-rays and MRI scans daily, increasing the risk of missed abnormalities.",
        "description": "Build a deep learning vision pipeline that classifies chest radiography scans, detects pulmonary lesions, and highlights suspicious regions using Grad-CAM attention heatmaps.",
        "key_features": [
            "Convolutional neural network transfer learning with ResNet/EfficientNet",
            "Grad-CAM visual explainability heatmap overlay",
            "ROC-AUC evaluation and confusion matrix diagnostics",
            "DICOM image preprocessing and normalization"
        ],
        "technologies": ["Python", "PyTorch", "TensorFlow", "OpenCV", "NumPy", "Scikit-learn"],
        "skills": ["Deep Learning", "Machine Learning", "Computer Vision", "Python", "PyTorch", "TensorFlow", "OpenCV"],
        "domain": "Deep Learning",
        "difficulty": "Advanced",
        "estimated_duration": "3 - 4 weeks",
        "project_type": "curated"
    },
    {
        "title": "Customer Churn & Lifetime Value Early-Warning System",
        "problem_statement": "SaaS businesses lose significant recurring revenue because customer churn signals are detected too late to intervene with proactive customer success measures.",
        "description": "Develop an end-to-end predictive machine learning pipeline that ingests customer usage metrics, identifies at-risk accounts before cancellation, and suggests retention actions.",
        "key_features": [
            "Automated feature engineering and missing data imputation pipeline",
            "Gradient boosting predictive model (XGBoost/LightGBM) with hyperparameter tuning",
            "SHAP model explainability breakdown for individual customer risk factors",
            "Interactive retention dashboard for customer success managers"
        ],
        "technologies": ["Python", "Pandas", "Scikit-learn", "XGBoost", "NumPy", "Seaborn", "Streamlit"],
        "skills": ["Machine Learning", "Python", "Pandas", "Scikit-learn", "NumPy", "Data Analytics"],
        "domain": "Machine Learning",
        "difficulty": "Intermediate",
        "estimated_duration": "2 - 3 weeks",
        "project_type": "curated"
    },
    {
        "title": "Executive Sales & Revenue Performance Analytics Platform",
        "problem_statement": "Business leadership lacks real-time visibility into multi-channel sales performance, regional margin trends, and pipeline conversion bottlenecks.",
        "description": "Construct an enterprise business intelligence platform that extracts transactional data, performs dimensional modeling, and renders executive KPI dashboards.",
        "key_features": [
            "Star-schema dimensional data modeling and SQL aggregation queries",
            "Automated data validation and cleaning pipeline",
            "Interactive PowerBI / Dash dashboard with drill-down filters",
            "Automated monthly executive summary report generation"
        ],
        "technologies": ["Python", "SQL", "Pandas", "NumPy", "PowerBI", "PostgreSQL"],
        "skills": ["Data Analytics", "SQL", "Python", "Pandas", "PowerBI", "Business Analytics"],
        "domain": "Data Analytics",
        "difficulty": "Intermediate",
        "estimated_duration": "2 - 3 weeks",
        "project_type": "curated"
    },
    {
        "title": "Scalable Multi-Tenant E-Commerce Microservices Platform",
        "problem_statement": "Monolithic retail platforms suffer from database contention and service downtime during high-traffic promotional events.",
        "description": "Architect a modern microservices-based full-stack e-commerce web application featuring independent product catalog, order processing, and user authentication services.",
        "key_features": [
            "Modular REST API microservices with JWT authentication and RBAC",
            "Responsive React storefront with shopping cart and checkout state management",
            "Optimistic UI updates and real-time inventory counter",
            "Comprehensive integration tests with PyTest and Jest"
        ],
        "technologies": ["React", "TypeScript", "FastAPI", "Node.js", "MongoDB", "Redis", "Docker"],
        "skills": ["React", "JavaScript", "TypeScript", "FastAPI", "Node.js", "MongoDB", "Python"],
        "domain": "Full Stack Development",
        "difficulty": "Advanced",
        "estimated_duration": "3 - 4 weeks",
        "project_type": "curated"
    },
    {
        "title": "Automated Multi-Stage Cloud CI/CD Pipeline & Kubernetes GitOps",
        "problem_statement": "Engineering teams face frequent deployment failures and configuration drift when deploying applications manually across staging and production clusters.",
        "description": "Implement a production-grade GitOps continuous integration and continuous deployment (CI/CD) pipeline that automates testing, container image building, security scanning, and Kubernetes deployment.",
        "key_features": [
            "Automated GitHub Actions workflow for linting, unit testing, and Docker image tagging",
            "Trivy container vulnerability scanning and security gates",
            "ArgoCD GitOps continuous deployment to multi-node Kubernetes cluster",
            "Prometheus and Grafana infrastructure monitoring with custom alerting rules"
        ],
        "technologies": ["AWS", "Docker", "Kubernetes", "Linux", "Git", "GitHub Actions", "Terraform"],
        "skills": ["DevOps", "Docker", "Kubernetes", "AWS", "CI/CD", "Linux", "Git", "Deployment"],
        "domain": "Cloud Computing",
        "difficulty": "Advanced",
        "estimated_duration": "3 - 4 weeks",
        "project_type": "curated"
    },
    {
        "title": "Automated Web Vulnerability Scanner & Security Posture Auditor",
        "problem_statement": "Web applications frequently harbor undiscovered security flaws such as SQL injection, broken authentication, and exposed sensitive headers that expose organizations to cyber attacks.",
        "description": "Build an automated security auditing engine that inspects target web applications for common OWASP Top 10 vulnerabilities, misconfigurations, and outdated dependencies.",
        "key_features": [
            "Asynchronous port scanning and HTTP header security auditing",
            "Automated SQL injection and Cross-Site Scripting (XSS) payload testing heuristics",
            "SSL/TLS certificate cipher suite and validity inspection",
            "Structured executive PDF report generation with CVSS risk scoring"
        ],
        "technologies": ["Python", "Linux", "Networking", "REST APIs", "Docker", "PyTest"],
        "skills": ["Cybersecurity", "Networking", "Python", "Linux", "Security"],
        "domain": "Cybersecurity",
        "difficulty": "Intermediate",
        "estimated_duration": "2 - 3 weeks",
        "project_type": "curated"
    },
    {
        "title": "Quantitative Portfolio Optimization & Risk Modeling Suite",
        "problem_statement": "Investment analysts need rigorous quantitative frameworks to evaluate risk-adjusted asset returns and stress-test portfolios against historical market crashes.",
        "description": "Develop a financial analytics application that ingests equity market data, optimizes asset allocation using modern portfolio theory, and conducts Monte Carlo value-at-risk (VaR) simulations.",
        "key_features": [
            "Automated Yahoo Finance / AlphaVantage market data ingestion pipeline",
            "Markowitz efficient frontier mean-variance portfolio optimizer",
            "Monte Carlo Value-at-Risk (VaR) and Conditional VaR simulation engine",
            "Interactive risk-return visualization dashboard"
        ],
        "technologies": ["Python", "Pandas", "NumPy", "Scikit-learn", "Financial Modeling", "Streamlit"],
        "skills": ["Financial Modeling", "Python", "Pandas", "NumPy", "Data Analytics"],
        "domain": "Finance",
        "difficulty": "Advanced",
        "estimated_duration": "3 - 4 weeks",
        "project_type": "curated"
    },
    {
        "title": "Cross-Platform Design System & Interactive Component Library",
        "problem_statement": "Product teams waste development cycles re-implementing inconsistent UI components across web and mobile surfaces without accessibility standards.",
        "description": "Create an accessible, modular design system in Figma accompanied by an interactive React component library documented with Storybook.",
        "key_features": [
            "Complete atomic design token architecture (typography, color palettes, spacing, elevation)",
            "WCAG 2.1 AA compliant accessible components with keyboard navigation",
            "Storybook interactive component playground with state knobs",
            "Automated visual regression test suite"
        ],
        "technologies": ["Figma", "React", "TypeScript", "CSS", "Storybook"],
        "skills": ["UI/UX Design", "Figma", "Graphic Design", "Typography", "CSS", "React"],
        "domain": "Creative & Design",
        "difficulty": "Intermediate",
        "estimated_duration": "2 - 3 weeks",
        "project_type": "curated"
    },
    {
        "title": "Offline-First Smart Habit & Productivity Mobile App",
        "problem_statement": "Mobile users frequently lose task synchronization when transitioning through poor connectivity zones, causing frustration and data loss.",
        "description": "Build a cross-platform mobile application utilizing an offline-first SQLite synchronization architecture, biometric authentication, and interactive progress analytics.",
        "key_features": [
            "Offline-first local database persistence with background cloud synchronization",
            "Biometric authentication (FaceID/Fingerprint)",
            "Interactive weekly habit streak visualization charts",
            "Local push notification scheduling engine"
        ],
        "technologies": ["React Native", "TypeScript", "SQLite", "Chart.js"],
        "skills": ["Mobile Development", "React Native", "TypeScript", "JavaScript"],
        "domain": "Mobile Development",
        "difficulty": "Intermediate",
        "estimated_duration": "3 - 4 weeks",
        "project_type": "curated"
    }
]

def clean_and_seed():
    print("Purging stale cookie-cutter ai_generated and near-duplicate projects...")
    # Delete old cookie-cutter projects with template titles
    res_del = projects_collection.delete_many({
        "$or": [
            {"title": {"$regex": "Portfolio Service with", "$options": "i"}},
            {"title": {"$regex": "Predictive Intelligence Dashboard", "$options": "i"}},
            {"title": {"$regex": "Data Analytics Engine using", "$options": "i"}},
            {"title": "Medical Image Analysis & Diagnosis System"}  # Near-duplicate of Medical Image Analysis System
        ]
    })
    print(f"Deleted {res_del.deleted_count} stale/duplicate projects.")

    # Upsert benchmark curated projects
    upserted_count = 0
    for proj in BENCHMARK_PROJECTS:
        result = projects_collection.update_one(
            {"title": proj["title"]},
            {"$set": proj},
            upsert=True
        )
        upserted_count += 1

    print(f"Upserted {upserted_count} benchmark curated projects.")
    total = projects_collection.count_documents({})
    print(f"Total projects in DB now: {total}")

if __name__ == "__main__":
    clean_and_seed()
