import os
import sys
from datetime import datetime
from database.mongodb import internships_collection, projects_collection
from services.internship_ingestion.sync_service import sync_single_source, sync_all_sources
from services.internship_ingestion.normalizer import normalize_internship_item
from services.internship_ingestion.deduplicator import upsert_internship

# Default Fallback Internships Dataset (Demo / Seed fallback)
DEFAULT_INTERNSHIPS = [
    {
        "title": "Machine Learning Engineer Intern",
        "company": "DeepMind Innovations",
        "location": "Bengaluru (Hybrid)",
        "internship_type": "Hybrid",
        "domain": "Machine Learning",
        "required_skills": ["Python", "NumPy", "Pandas", "Scikit-learn", "TensorFlow"],
        "education": "B.Tech / M.Tech in CS or AI",
        "duration": "6 months",
        "description": "Develop predictive ML models, fine-tune neural networks, and assist in deploying computer vision applications."
    },
    {
        "title": "Full Stack Web Developer Intern",
        "company": "CloudScale Systems",
        "location": "Hyderabad (Remote)",
        "internship_type": "Remote",
        "domain": "Full Stack Development",
        "required_skills": ["React", "JavaScript", "TypeScript", "Node.js", "MongoDB", "FastAPI"],
        "education": "B.Tech / B.E in CS / IT",
        "duration": "3 months",
        "description": "Build responsive React UI dashboards, design REST API microservices, and write database schemas."
    },
    {
        "title": "Data Analyst Intern",
        "company": "Analytica Global",
        "location": "Pune",
        "internship_type": "On-site",
        "domain": "Data Analytics",
        "required_skills": ["Python", "SQL", "Pandas", "NumPy", "PowerBI", "Excel"],
        "education": "B.Tech / B.Sc in Statistics / CS",
        "duration": "4 months",
        "description": "Clean raw business datasets, construct interactive PowerBI dashboards, and execute SQL analytical queries."
    },
    {
        "title": "Cybersecurity & SOC Intern",
        "company": "SecureNet Technologies",
        "location": "Bengaluru",
        "internship_type": "On-site",
        "domain": "Cybersecurity",
        "required_skills": ["Networking", "Linux", "Python", "Wireshark", "Penetration Testing"],
        "education": "B.Tech in Cybersecurity / CS",
        "duration": "6 months",
        "description": "Monitor security event logs, perform vulnerability scans, and assist with SOC incident response drills."
    },
    {
        "title": "Cloud Operations & DevOps Intern",
        "company": "Aether Cloud Services",
        "location": "Remote",
        "internship_type": "Remote",
        "domain": "Cloud Computing",
        "required_skills": ["AWS", "Docker", "Kubernetes", "Linux", "Python", "Git"],
        "education": "B.Tech in CS / IT",
        "duration": "6 months",
        "description": "Containerize microservices with Docker, automate CI/CD pipelines, and deploy serverless cloud infrastructure on AWS."
    },
    {
        "title": "AI NLP Engineer Intern",
        "company": "Cognitive AI Labs",
        "location": "Gurugram (Hybrid)",
        "internship_type": "Hybrid",
        "domain": "Artificial Intelligence",
        "required_skills": ["Python", "PyTorch", "Transformers", "NLP", "FastAPI"],
        "education": "B.Tech / M.Tech in CS / Data Science",
        "duration": "6 months",
        "description": "Fine-tune LLM foundation models, extract insights from unstructured text, and build RAG pipelines."
    },
    {
        "title": "Mobile App Developer Intern",
        "company": "Appify Technologies",
        "location": "Mumbai",
        "internship_type": "On-site",
        "domain": "Mobile Development",
        "required_skills": ["React Native", "JavaScript", "TypeScript", "REST APIs", "Git"],
        "education": "B.Tech / BCA / MCA",
        "duration": "3 months",
        "description": "Develop cross-platform iOS and Android applications, integrate REST endpoints, and optimize UI performance."
    },
    {
        "title": "Backend Systems Engineer Intern",
        "company": "FinTech Core Solutions",
        "location": "Bengaluru",
        "internship_type": "On-site",
        "domain": "Backend Engineering",
        "required_skills": ["Java", "Spring Boot", "SQL", "PostgreSQL", "Docker"],
        "education": "B.Tech in Computer Science",
        "duration": "6 months",
        "description": "Build high-throughput microservices, optimize database query latency, and maintain secure financial APIs."
    }
]

# Default Projects Catalog
DEFAULT_PROJECTS = [
    {
        "title": "AI-Based Image Classification System",
        "description": "Build an image classification system using deep learning, CNN architectures, and data preprocessing techniques.",
        "skills": ["Python", "NumPy", "TensorFlow", "Scikit-learn", "OpenCV"],
        "domain": "Machine Learning",
        "difficulty": "Intermediate",
        "technologies": ["Python", "TensorFlow", "NumPy", "OpenCV"],
        "project_type": "Deep Learning",
        "estimated_duration": "4 weeks"
    },
    {
        "title": "Sales Data Analytics Platform",
        "description": "Analyze sales data, clean raw transactions, identify revenue trends, and generate visual business reports.",
        "skills": ["Python", "Pandas", "NumPy", "SQL", "PowerBI"],
        "domain": "Data Analytics",
        "difficulty": "Beginner",
        "technologies": ["Python", "Pandas", "NumPy", "SQL"],
        "project_type": "Data Analysis",
        "estimated_duration": "3 weeks"
    },
    {
        "title": "Customer Churn Prediction System",
        "description": "Build a machine learning pipeline that predicts customer churn risk using classification models.",
        "skills": ["Python", "Pandas", "Scikit-learn", "NumPy", "Seaborn"],
        "domain": "Machine Learning",
        "difficulty": "Intermediate",
        "technologies": ["Python", "Pandas", "Scikit-learn", "NumPy"],
        "project_type": "Machine Learning",
        "estimated_duration": "4 weeks"
    },
    {
        "title": "Medical Image Analysis & Diagnosis System",
        "description": "Develop a deep learning system for automated anomaly detection in medical imaging dataset.",
        "skills": ["Python", "NumPy", "TensorFlow", "Scikit-learn", "PyTorch"],
        "domain": "Deep Learning",
        "difficulty": "Advanced",
        "technologies": ["Python", "TensorFlow", "PyTorch", "NumPy"],
        "project_type": "Deep Learning",
        "estimated_duration": "6 weeks"
    },
    {
        "title": "Full-Stack E-Commerce Microservices",
        "description": "Design and build a scalable full-stack e-commerce web application with product catalogs and cart management.",
        "skills": ["React", "JavaScript", "TypeScript", "Node.js", "FastAPI", "MongoDB"],
        "domain": "Full Stack Development",
        "difficulty": "Intermediate",
        "technologies": ["React", "TypeScript", "FastAPI", "MongoDB"],
        "project_type": "Web Development",
        "estimated_duration": "5 weeks"
    },
    {
        "title": "Automated Cloud CI/CD Pipeline & Infrastructure",
        "description": "Build Docker container deployment pipelines with GitHub Actions and AWS ECS automation.",
        "skills": ["AWS", "Docker", "Kubernetes", "Linux", "Git"],
        "domain": "Cloud Computing",
        "difficulty": "Advanced",
        "technologies": ["Docker", "AWS", "Kubernetes", "Git"],
        "project_type": "DevOps",
        "estimated_duration": "4 weeks"
    }
]

def backfill_existing_schema():
    """Ensure older MongoDB documents have all new schema attributes safely preserved."""
    now_iso = datetime.utcnow().isoformat()
    cursor = internships_collection.find()
    updated_count = 0

    for doc in cursor:
        fields_to_set = {}
        if "source_type" not in doc:
            fields_to_set["source_type"] = "demo"
        if "source" not in doc:
            fields_to_set["source"] = {
                "name": "DEMO_SEED",
                "source_id": str(doc["_id"]),
                "source_url": doc.get("application_url", "")
            }
        if "sources" not in doc:
            fields_to_set["sources"] = [{
                "name": doc.get("source", {}).get("name", "DEMO_SEED"),
                "source_id": str(doc["_id"]),
                "source_url": doc.get("application_url", "")
            }]
        if "is_active" not in doc:
            fields_to_set["is_active"] = True
        if "internship_confidence" not in doc:
            fields_to_set["internship_confidence"] = 1.0
        if "application_url" not in doc:
            fields_to_set["application_url"] = ""

        if fields_to_set:
            internships_collection.update_one({"_id": doc["_id"]}, {"$set": fields_to_set})
            updated_count += 1

    if updated_count > 0:
        print(f"Backfilled schema for {updated_count} existing internship documents.")

def run_ingestion():
    print("==================================================")
    print("  AUTOMATED MULTI-SOURCE INGESTION & SEED SYSTEM  ")
    print("==================================================")

    # 1. Backfill schema for any pre-existing MongoDB documents
    backfill_existing_schema()

    # 2. If no internships exist in database at all, populate demo seed dataset safely
    if internships_collection.count_documents({}) == 0:
        print("\nDatabase empty. Seeding initial demo internships dataset...")
        for item in DEFAULT_INTERNSHIPS:
            norm_doc = normalize_internship_item(item, source_name="DEMO_SEED", source_type="demo")
            upsert_internship(norm_doc)

    # 4. Seed project catalog if empty
    print("\nEnsuring Projects Catalog data...")
    for proj in DEFAULT_PROJECTS:
        query = {"title": proj["title"]}
        existing_proj = projects_collection.find_one(query)
        if not existing_proj:
            projects_collection.insert_one(proj)

    # 5. Execute live multi-source synchronization
    print("\nTriggering live API sync for external sources...")
    sync_res = sync_all_sources()

    print("\n==================================================")
    print("             DATA INGESTION SUMMARY               ")
    print("==================================================")
    print(f"Total Internships In DB : {internships_collection.count_documents({})}")
    print(f"Active Internships      : {internships_collection.count_documents({'is_active': True})}")
    print(f"Projects In Catalog     : {projects_collection.count_documents({})}")
    print("Ingestion Pipeline Executed Successfully!")
    print("==================================================")

if __name__ == "__main__":
    run_ingestion()
