import io
import os
import json
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from pypdf import PdfReader
from bson import ObjectId

from main import app
from database.mongodb import users_collection, student_profiles_collection
from services.gemini_service import (
    extract_project_blocks_from_text,
    fallback_parse_resume_text,
    analyze_resume_file,
    normalize_and_validate_project,
    merge_projects,
    detect_projects_section_in_text,
)

client = TestClient(app)

def make_synthetic_pdf(text: str) -> bytes:
    """Create a minimal valid PDF containing text for test fixtures."""
    safe_text = text.replace('•', '-').replace('\u2022', '-').replace('\x7f', '-')
    safe_text = safe_text.encode('ascii', 'replace').decode('ascii')
    escaped = safe_text.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')
    lines = escaped.splitlines()
    stream_content = "BT\n/F1 12 Tf\n50 750 Td\n15 TL\n"
    for l in lines:
        stream_content += f"({l}) '\n"
    stream_content += "ET\n"
    stream_len = len(stream_content.encode('latin1'))
    pdf = f"""%PDF-1.4
1 0 obj
<< /Type /Catalog /Pages 2 0 R >>
endobj
2 0 obj
<< /Type /Pages /Kids [3 0 R] /Count 1 >>
endobj
3 0 obj
<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>
endobj
4 0 obj
<< /Length {stream_len} >>
stream
{stream_content}endstream
endobj
5 0 obj
<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>
endobj
xref
0 6
0000000000 65535 f 
0000000009 00000 n 
0000000058 00000 n 
0000000115 00000 n 
0000000244 00000 n 
0000000300 00000 n 
trailer
<< /Size 6 /Root 1 0 R >>
startxref
380
%%EOF"""
    return pdf.encode('latin1')


def test_a_multiple_projects():
    """Test A — Multiple projects: Input contains three project titles and their descriptions."""
    text = """
HANUMANTU SAHITHI
sah@example.com | 9876543210
EDUCATION
B.Tech in Computer Science | University | 2026
TECHNICAL SKILLS
Python, Java, React, SQL
PROJECTS
Smart Meal Planner & Grocery Management System
• Developed a web application for personalized meal planning and grocery management.
• Implemented ingredient, recipe, meal-plan, and grocery-list management.
• Designed a responsive interface for desktop and mobile users.
Student Performance Prediction System
• Developed a machine-learning application to analyze and predict student performance.
• Performed data preprocessing, feature selection, model training, and evaluation using Python.
AI-Based Image Classification
• Developed an image-classification model using deep-learning techniques.
• Implemented image preprocessing and model evaluation using standard metrics.
CERTIFICATIONS
Python Certification | 2025
"""
    projects = extract_project_blocks_from_text(text)
    assert len(projects) == 3, f"Expected 3 projects, got {len(projects)}"
    titles = [p["title"] for p in projects]
    assert "Smart Meal Planner & Grocery Management System" in titles
    assert "Student Performance Prediction System" in titles
    assert "AI-Based Image Classification" in titles

    # Verify descriptions are non-empty and capture bullet points
    for p in projects:
        assert len(p["description"]) > 20, f"Description too short for {p['title']}"
    print("PASS: Test A — Multiple projects")


def test_b_different_section_heading():
    """Test B — Different section heading: Input uses 'ACADEMIC PROJECTS'."""
    text = """
JANE DOE
jane@example.com
ACADEMIC PROJECTS
Autonomous Drone Navigation System
• Built an autonomous path planning algorithm in Python and ROS.
• Tested obstacle avoidance in simulated 3D environments.
Healthcare IoT Monitor
• Created wearable vitals tracker using ESP32 and MQTT protocol.
TECHNICAL SKILLS
Python, ROS, C++
"""
    projects = extract_project_blocks_from_text(text)
    assert len(projects) == 2, f"Expected 2 projects, got {len(projects)}"
    assert projects[0]["title"] == "Autonomous Drone Navigation System"
    assert projects[1]["title"] == "Healthcare IoT Monitor"
    print("PASS: Test B — Different section heading")


def test_c_multiline_descriptions():
    """Test C — Multiline descriptions: A project description spans several lines and bullets."""
    text = """
PROJECT EXPERIENCE
Distributed Log Aggregator
• Architected a distributed streaming pipeline that collects, parses, and indexes
  system logs from over 50 servers in real-time.
• Reduced log indexing latency by 45% using Kafka partitions and Redis caching.
  Achieved 99.9% uptime during benchmark testing.
SKILLS
Python, Kafka, Redis
"""
    projects = extract_project_blocks_from_text(text)
    assert len(projects) == 1
    proj = projects[0]
    assert proj["title"] == "Distributed Log Aggregator"
    # Ensure continuation lines are captured in description
    assert "over 50 servers" in proj["description"]
    assert "99.9% uptime" in proj["description"]
    print("PASS: Test C — Multiline descriptions")


def test_d_no_projects():
    """Test D — No projects: Input contains education, skills, and certifications but no project section."""
    text = """
ALEX SMITH
alex@example.com
CAREER OBJECTIVE
Enthusiastic developer seeking entry-level software position.
EDUCATION
B.Tech in Information Technology | Tech College | 2025
SKILLS
Python, SQL, HTML, CSS
CERTIFICATIONS
AWS Certified Cloud Practitioner | 2024
LANGUAGES
English, Spanish
"""
    assert not detect_projects_section_in_text(text)
    projects = extract_project_blocks_from_text(text)
    assert projects == []

    parsed = fallback_parse_resume_text(text)
    assert parsed["projects"] == []
    print("PASS: Test D — No projects")


def test_e_gemini_unavailable():
    """Test E — Gemini unavailable: Fallback parser extracts identifiable projects."""
    text = """
PROJECTS
Campus Event Ticketing App
• Developed full-stack event registration portal with React and FastAPI.
• Integrated QR code ticket generation and check-in scanner.
SKILLS
React, FastAPI, Python
"""
    pdf_bytes = make_synthetic_pdf(text)
    with patch("services.gemini_service.GEMINI_API_KEY", ""):
        result = analyze_resume_file(pdf_bytes, filename="resume.pdf")
        assert result["projects_count"] >= 1
        assert result["projects"][0]["title"] == "Campus Event Ticketing App"
    print("PASS: Test E — Gemini unavailable")


def test_f_gemini_returns_invalid_json():
    """Test F — Gemini returns invalid JSON: Fallback extraction runs without crashing."""
    text = """
PROJECTS
Smart Traffic Signal Controller
• Implemented computer vision vehicle density detector using OpenCV.
SKILLS
Python, OpenCV
"""
    pdf_bytes = make_synthetic_pdf(text)
    mock_response = MagicMock()
    mock_response.text = "This is not valid JSON at all: {broken: json..."

    with patch("services.gemini_service.GEMINI_API_KEY", "dummy_key"):
        with patch("google.genai.Client") as mock_client_cls:
            mock_client = MagicMock()
            mock_client.models.generate_content.return_value = mock_response
            mock_client_cls.return_value = mock_client

            result = analyze_resume_file(pdf_bytes, filename="resume.pdf")
            assert result["projects_count"] == 1
            assert result["projects"][0]["title"] == "Smart Traffic Signal Controller"
    print("PASS: Test F — Gemini returns invalid JSON")


def test_g_gemini_returns_zero_projects_despite_detectable_section():
    """Test G — Gemini returns zero projects despite a detectable Projects section: Fallback is attempted."""
    text = """
PROJECTS
Financial Fraud Detection Engine
• Built XGBoost classification model to identify fraudulent transactions.
SKILLS
Python, Scikit-learn
"""
    pdf_bytes = make_synthetic_pdf(text)
    mock_response = MagicMock()
    mock_response.text = json.dumps({
        "name": "Test Candidate",
        "skills": ["Python"],
        "education": [],
        "projects": [], # Gemini mistakenly returned 0 projects
        "certifications": [],
        "experience": []
    })

    with patch("services.gemini_service.GEMINI_API_KEY", "dummy_key"):
        with patch("google.genai.Client") as mock_client_cls:
            mock_client = MagicMock()
            mock_client.models.generate_content.return_value = mock_response
            mock_client_cls.return_value = mock_client

            result = analyze_resume_file(pdf_bytes, filename="resume.pdf")
            # Should have triggered fallback and recovered the project
            assert result["projects_count"] == 1
            assert result["projects"][0]["title"] == "Financial Fraud Detection Engine"
    print("PASS: Test G — Gemini returns zero projects despite detectable Projects section")


def test_h_invalid_project_entry():
    """Test H — Invalid project entry: One project entry is malformed, while two others are valid."""
    raw_projects = [
        {"title": "Valid Project Alpha", "description": "Good description", "technologies": ["Python"]},
        {"invalid_field": 12345}, # Malformed entry missing title
        {"title": "Valid Project Beta", "description": "Another good description", "technologies": ["React"]},
        "just a string instead of dict", # Non-dict entry
    ]

    valid = []
    for item in raw_projects:
        norm = normalize_and_validate_project(item)
        if norm:
            valid.append(norm)

    assert len(valid) == 2
    assert valid[0]["title"] == "Valid Project Alpha"
    assert valid[1]["title"] == "Valid Project Beta"
    print("PASS: Test H — Invalid project entry")


def test_i_duplicate_project():
    """Test I — Duplicate project: Gemini and fallback return the same project. Only one is retained."""
    primary = [
        {"title": "Smart Meal Planner", "description": "Web app for meal planning", "technologies": ["React"]},
        {"title": "Student Predictor", "description": "ML predictor", "technologies": ["Python"]}
    ]
    secondary = [
        # Same project title with minor casing/punctuation difference
        {"title": "Smart Meal Planner!", "description": "Web app for meal planning and grocery lists", "technologies": ["Node.js"]},
        {"title": "Image Classifier", "description": "CNN model", "technologies": ["PyTorch"]}
    ]

    merged = merge_projects(primary, secondary)
    assert len(merged) == 3 # Smart Meal Planner, Student Predictor, Image Classifier
    titles = [p["title"] for p in merged]
    assert titles[0] == "Smart Meal Planner"
    # Technologies from secondary should be merged
    assert "Node.js" in merged[0]["technologies"]
    assert "React" in merged[0]["technologies"]
    print("PASS: Test I — Duplicate project")


def test_j_frontend_mapping():
    """Test J — Frontend mapping: The backend returns projects adhering to expected schema."""
    text = """
PROJECTS
E-Commerce Recommendation System
• Built collaborative filtering engine using Python and Pandas.
SKILLS
Python, Pandas
"""
    pdf_bytes = make_synthetic_pdf(text)
    with patch("services.gemini_service.GEMINI_API_KEY", ""):
        res = client.post(
            "/student-profiles/analyze-resume",
            files={"file": ("resume.pdf", pdf_bytes, "application/pdf")}
        )
        assert res.status_code == 200, res.text
        data = res.json()
        assert "profile" in data
        assert "projects" in data["profile"]
        projects = data["profile"]["projects"]
        assert len(projects) == 1
        proj = projects[0]
        # Schema verification
        assert "title" in proj and isinstance(proj["title"], str)
        assert "description" in proj and isinstance(proj["description"], str)
        assert "technologies" in proj and isinstance(proj["technologies"], list)
        assert proj["title"] == "E-Commerce Recommendation System"
    print("PASS: Test J — Frontend mapping")


def test_k_profile_persistence():
    """Test K — Profile persistence: Student confirms extracted projects and saves the profile."""
    # Register/login student
    test_email = "persistence_test_student@example.com"
    users_collection.delete_many({"email": test_email})

    reg_payload = {
        "name": "Persistence Tester",
        "email": test_email,
        "phone": "9876543210",
        "password": "Password123!",
        "confirm_password": "Password123!"
    }
    reg_res = client.post("/auth/register", json=reg_payload)
    assert reg_res.status_code == 200
    token = reg_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Save profile with extracted projects
    update_payload = {
        "name": "Persistence Tester",
        "email": test_email,
        "phone": "9876543210",
        "city": "Hyderabad",
        "state": "Telangana",
        "country": "India",
        "education": [
            {
                "degree": "B.Tech",
                "branch": "Computer Science",
                "college": "GMRIT",
                "graduation_year": 2026
            }
        ],
        "skills": ["Python", "FastAPI"],
        "projects": [
            {
                "title": "Smart Meal Planner & Grocery Management System",
                "description": "Full stack personalized meal planning web application.",
                "technologies": ["React", "Python"],
                "project_url": "https://github.com/test/meal-planner"
            },
            {
                "title": "Student Performance Prediction System",
                "description": "Machine learning prediction tool.",
                "technologies": ["Python", "Scikit-learn"],
                "project_url": ""
            }
        ],
        "certifications": [],
        "experience": []
    }

    put_res = client.put("/student-profiles/me", json=update_payload, headers=headers)
    assert put_res.status_code == 200

    # Re-fetch profile to verify persistence
    get_res = client.get("/student-profiles/me", headers=headers)
    assert get_res.status_code == 200
    fetched_profile = get_res.json()
    assert len(fetched_profile["projects"]) == 2
    assert fetched_profile["projects"][0]["title"] == "Smart Meal Planner & Grocery Management System"
    assert fetched_profile["projects"][1]["title"] == "Student Performance Prediction System"
    print("PASS: Test K — Profile persistence")


def test_l_existing_projects_not_overwritten():
    """Test L — Existing projects: Student already has manually entered projects and new resume has no projects."""
    existing_projects = [
        {"title": "Manual Portfolio Website", "description": "Built using Next.js", "technologies": ["Next.js"]}
    ]
    extracted_projects = [] # No projects in newly uploaded resume

    # Merging logic simulates frontend state update
    existing_non_empty = [p for p in existing_projects if p.get("title")]
    existing_titles = {p["title"].strip().lower() for p in existing_non_empty}
    new_to_add = [p for p in extracted_projects if p.get("title") and p["title"].strip().lower() not in existing_titles]
    final_projects = existing_non_empty + new_to_add if (existing_non_empty or new_to_add) else existing_projects

    assert len(final_projects) == 1
    assert final_projects[0]["title"] == "Manual Portfolio Website"
    print("PASS: Test L — Existing projects not overwritten")


def run_all_tests():
    print("==================================================")
    print("  AUTOMATED TESTS FOR RESUME PROJECT EXTRACTION  ")
    print("==================================================")
    test_a_multiple_projects()
    test_b_different_section_heading()
    test_c_multiline_descriptions()
    test_d_no_projects()
    test_e_gemini_unavailable()
    test_f_gemini_returns_invalid_json()
    test_g_gemini_returns_zero_projects_despite_detectable_section()
    test_h_invalid_project_entry()
    test_i_duplicate_project()
    test_j_frontend_mapping()
    test_k_profile_persistence()
    test_l_existing_projects_not_overwritten()
    print("==================================================")
    print("      ALL TESTS A THROUGH L PASSED SUCCESSFULLY!  ")
    print("==================================================")

if __name__ == "__main__":
    run_all_tests()
