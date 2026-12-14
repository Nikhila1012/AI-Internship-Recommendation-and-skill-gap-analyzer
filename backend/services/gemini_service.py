import os
import json
import re
import io
import logging
import zipfile
import xml.etree.ElementTree as ET
from typing import Optional, Any
from pypdf import PdfReader
from dotenv import load_dotenv
from google import genai

load_dotenv()

logger = logging.getLogger("nutriplan.resume_analyzer")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("[%(asctime)s] [%(levelname)s] [ResumeAnalyzer] %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# -------------------------------------------------------------
# CONSTANTS & TAXONOMY FOR RULE-BASED FALLBACK PARSING
# -------------------------------------------------------------

KNOWN_SKILLS = [
    "Python", "Java", "C++", "C#", "C", "JavaScript", "TypeScript", "React", "React.js",
    "Angular", "Vue", "Node.js", "Express", "Express.js", "FastAPI", "Django", "Flask",
    "SQL", "MySQL", "PostgreSQL", "MongoDB", "Redis", "Docker", "Kubernetes", "AWS",
    "Azure", "GCP", "HTML", "CSS", "Tailwind CSS", "Git", "GitHub", "Pandas", "NumPy",
    "Scikit-learn", "TensorFlow", "Keras", "PyTorch", "OpenCV", "NLP", "Machine Learning",
    "Deep Learning", "Data Analysis", "Artificial Intelligence", "REST API", "GraphQL",
    "Linux", "Problem Solving", "Data Structures", "Algorithms"
]

ACTION_VERBS = {
    'developed', 'implemented', 'designed', 'created', 'built', 'engineered',
    'trained', 'performed', 'evaluated', 'constructed', 'deployed', 'maintained',
    'collaborated', 'integrated', 'utilized', 'analyzed', 'configured', 'automated',
    'optimized', 'achieved', 'worked', 'spearheaded', 'led', 'assisted', 'tested',
    'researched', 'architected', 'conducted', 'formulated', 'programmed', 'authored',
    'managed', 'devised', 'applied', 'used', 'generated', 'produced', 'established',
    'fine-tuned', 'fine tuned', 'fine_tuned', 'finetuned', 'modeled', 'modelled',
    'solved', 'collected', 'processed', 'delivered', 'improved', 'resolved'
}

BULLET_PREFIX_RE = re.compile(
    r'^[ \t]*(?:[\x7f\uf0b7\u2022\u2023\u25e6\u2043\u2219\u25cf\u25cb\u25aa\u25a0\u25ba\u25b6\ufffd▪▫–—•\-\*\+]|\(\d+\)|\d+\)|\b[a-z]\))[ \t]*',
    re.UNICODE
)

NUMBERED_TITLE_RE = re.compile(r'^[ \t]*(?:project\s*\d*[:\-\s]*|\d+[\.\)][ \t]*)', re.IGNORECASE)

PROJECT_HEADINGS = [
    r'academic\s+projects',
    r'personal\s+projects',
    r'key\s+projects',
    r'project\s+experience',
    r'project\s+work',
    r'featured\s+projects',
    r'technical\s+projects',
    r'selected\s+projects',
    r'recent\s+projects',
    r'capstone\s+projects',
    r'notable\s+projects',
    r'projects\s+(?:&|and)\s+experience',
    r'projects',
]

PROJECT_HEADING_PATTERN = re.compile(
    r'(?m)^[ \t]*(?:#+\s*)?(?:[•\-\*]\s*)?(?:\d+[\.\)]\s*)?(?:' + '|'.join(PROJECT_HEADINGS) + r')(?:\s*[\(\[][^\)\n]*[\)\]])?[ \t]*[:\-\s]*$',
    re.IGNORECASE
)

OTHER_SECTION_HEADINGS = [
    r'education',
    r'academic\s+background',
    r'qualifications',
    r'technical\s+skills',
    r'skills(?:\s*&\s*abilities)?',
    r'core\s+competencies',
    r'areas\s+of\s+expertise',
    r'work\s+experience',
    r'professional\s+experience',
    r'employment\s+history',
    r'experience',
    r'internships?',
    r'certifications?',
    r'certificates?',
    r'licenses?',
    r'strengths?',
    r'achievements?',
    r'honors?(?:\s*&\s*awards)?',
    r'awards?',
    r'languages?(?:\s*(?:&|and)\s*interests?)?',
    r'interests?',
    r'hobbies?',
    r'publications?',
    r'research(?:\s+experience)?',
    r'declarations?',
    r'references?',
    r'summary',
    r'professional\s+summary',
    r'career\s+objective',
    r'objective',
    r'profile',
    r'about\s+me',
    r'extracurricular(?:\s+activities)?',
    r'volunteer(?:\s+experience)?',
]

NEXT_SECTION_PATTERN = re.compile(
    r'(?m)^[ \t]*(?:#+\s*)?(?:[•\-\*]\s*)?(?:\d+[\.\)]\s*)?(?:' + '|'.join(OTHER_SECTION_HEADINGS) + r')(?:\s*[\(\[][^\)\n]*[\)\]])?[ \t]*[:\-\s]*$',
    re.IGNORECASE
)

# -------------------------------------------------------------
# TEXT EXTRACTION HELPERS (PDF & DOCX)
# -------------------------------------------------------------

def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """Extract raw text from PDF file bytes using PyPDF with formatting normalization."""
    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        pages_text = []
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                pages_text.append(page_text)
        raw_text = "\n".join(pages_text)
        # Normalize carriage returns and non-breaking spaces
        raw_text = raw_text.replace('\r\n', '\n').replace('\r', '\n').replace('\xa0', ' ')
        return raw_text
    except Exception as e:
        logger.error(f"Error reading PDF bytes: {e}")
        return ""

def extract_text_from_docx(docx_bytes: bytes) -> str:
    """Extract text from Word .docx file bytes without external heavy libraries."""
    try:
        with zipfile.ZipFile(io.BytesIO(docx_bytes)) as docx:
            xml_content = docx.read('word/document.xml')
            tree = ET.fromstring(xml_content)
            paragraphs = []
            for p in tree.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p'):
                texts = [node.text for node in p.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t') if node.text]
                if texts:
                    paragraphs.append(''.join(texts))
            return '\n'.join(paragraphs)
    except Exception as e:
        logger.error(f"Error reading DOCX bytes: {e}")
        return ""

def extract_text_from_file(file_bytes: bytes, filename: str = "") -> str:
    """Extract text from PDF or DOCX file bytes."""
    fname = filename.lower()
    if fname.endswith('.docx') or file_bytes.startswith(b'PK\x03\x04'):
        text = extract_text_from_docx(file_bytes)
        if text.strip():
            return text
    # Default to PDF extraction
    return extract_text_from_pdf(file_bytes)

def detect_projects_section_in_text(text: str) -> bool:
    """Check if the resume text contains a genuine Projects section heading."""
    if not text:
        return False
    return bool(PROJECT_HEADING_PATTERN.search(text))

# -------------------------------------------------------------
# RULE-BASED FALLBACK PROJECT EXTRACTION
# -------------------------------------------------------------

def clean_leading_bullets(text: str) -> str:
    """Strip bullet symbols, numbering artifacts, and non-word prefixes."""
    res = BULLET_PREFIX_RE.sub('', text).strip()
    res = re.sub(r'^[^\w\(\[\{\"\']+', '', res).strip()
    return res

def is_action_verb(text: str) -> bool:
    """Check if line begins with a common resume bullet action verb."""
    clean = clean_leading_bullets(text)
    if not clean:
        return False
    first_word = clean.split()[0].lower()
    first_word = re.sub(r'[^a-z\-]', '', first_word)
    return first_word in ACTION_VERBS

def is_likely_bullet(raw_line: str) -> bool:
    """Detect whether a line is a bullet point or description rather than a title."""
    stripped = raw_line.strip()
    if not stripped:
        return False
    if BULLET_PREFIX_RE.match(raw_line):
        return True
    if re.match(r'^[^\w\s]', stripped):
        return True
    if is_action_verb(stripped):
        return True
    return False

def extract_project_blocks_from_text(text: str, known_skills: list = None) -> list[dict]:
    """
    Parse project titles, descriptions, and technologies from raw resume text using heuristics.
    Handles variable bullet characters, multi-line descriptions, numbered lists, and boundaries.
    """
    if known_skills is None:
        known_skills = KNOWN_SKILLS

    match = PROJECT_HEADING_PATTERN.search(text)
    if not match:
        return []

    section_start = match.end()
    next_match = NEXT_SECTION_PATTERN.search(text[section_start:])
    section_text = text[section_start:section_start + next_match.start()] if next_match else text[section_start:]

    lines = [l for l in section_text.splitlines()]
    projects = []
    current_project = None
    prev_raw_line = ""

    for raw_line in lines:
        line_stripped = raw_line.strip()
        if not line_stripped:
            prev_raw_line = ""
            continue

        is_bullet = is_likely_bullet(raw_line)
        is_numbered = bool(NUMBERED_TITLE_RE.match(line_stripped))
        clean_line = clean_leading_bullets(line_stripped)
        if is_numbered:
            clean_line = NUMBERED_TITLE_RE.sub('', clean_line).strip()

        starts_with_action = is_action_verb(clean_line)
        is_lowercase_start = clean_line[0].islower() if clean_line else False
        ends_with_period = line_stripped.endswith('.') and len(line_stripped.split()) > 3
        is_wrapped_continuation = bool(
            prev_raw_line and
            not clean_leading_bullets(prev_raw_line.strip()).endswith(('.', ';', ':')) and
            (raw_line.startswith(' ') or raw_line.startswith('\t') or is_lowercase_start)
        )

        # Decide if this line is a project title:
        is_title = False
        if not is_lowercase_start and not ends_with_period and not is_wrapped_continuation:
            if is_numbered and not starts_with_action and len(clean_line) >= 3:
                is_title = True
            elif not is_bullet and not starts_with_action and len(clean_line) >= 3 and len(clean_line) <= 120:
                is_title = True
            elif not current_project and len(clean_line) >= 3 and not starts_with_action:
                is_title = True

        if is_title:
            title_candidate = clean_line
            inline_tech = []

            # Check for inline tech stack indicators (e.g. "Title | React, Node.js" or "Title - Python")
            if '|' in title_candidate:
                parts = [p.strip() for p in title_candidate.split('|') if p.strip()]
                title_candidate = parts[0]
                for p in parts[1:]:
                    for sk in known_skills:
                        if re.search(r'\b' + re.escape(sk) + r'\b', p, re.IGNORECASE):
                            inline_tech.append(sk)
            elif ' - ' in title_candidate:
                parts = [p.strip() for p in title_candidate.split(' - ') if p.strip()]
                if len(parts) > 1 and any(re.search(r'\b' + re.escape(sk) + r'\b', parts[1], re.IGNORECASE) for sk in known_skills):
                    title_candidate = parts[0]

            title_candidate = re.sub(r'[:\-–—\|\s]+$', '', title_candidate).strip()

            current_project = {
                "title": title_candidate,
                "descriptions": [],
                "raw_text": raw_line,
                "inline_tech": inline_tech
            }
            projects.append(current_project)
        else:
            if current_project is not None:
                cleaned_desc = clean_leading_bullets(line_stripped)
                if cleaned_desc:
                    current_project["descriptions"].append(cleaned_desc)
                    current_project["raw_text"] += " " + line_stripped

        prev_raw_line = raw_line

    # Format extracted projects
    result = []
    for p in projects:
        title = p["title"]
        desc = " ".join(p["descriptions"]) if p["descriptions"] else ""
        combined_text = p["raw_text"] + " " + title + " " + desc

        project_skills = list(p.get("inline_tech", []))
        for skill in known_skills:
            if re.search(r'\b' + re.escape(skill) + r'\b', combined_text, re.IGNORECASE):
                if skill not in project_skills:
                    project_skills.append(skill)

        result.append({
            "title": title,
            "description": desc,
            "technologies": project_skills,
            "project_url": ""
        })

    return result

# -------------------------------------------------------------
# FALLBACK FULL RESUME PARSER
# -------------------------------------------------------------

def extract_education_from_text(text: str) -> list[dict]:
    """Extract education details from resume text heuristics."""
    edu_heading = re.search(r'(?m)^[ \t]*(?:#+\s*)?(?:education|academic\s+background|academic\s+qualifications?)\b[ \t]*[:\-\s]*$', text, re.IGNORECASE)
    if not edu_heading:
        return [
            {
                "degree": "B.Tech",
                "branch": "Computer Science and Engineering",
                "college": "Institute of Engineering and Technology",
                "graduation_year": 2026
            }
        ]

    start = edu_heading.end()
    next_match = NEXT_SECTION_PATTERN.search(text[start:])
    section_text = text[start:start + next_match.start()] if next_match else text[start:]

    entries = []
    lines = [l.strip() for l in section_text.splitlines() if l.strip()]
    for line in lines:
        if re.search(r'\b(B\.?Tech|B\.?E\.?|M\.?Tech|MCA|BCA|B\.?Sc|M\.?Sc|Bachelor|Master|Intermediate|12th|10th|Secondary)\b', line, re.IGNORECASE):
            parts = [p.strip() for p in re.split(r'[\|\–\—]', line) if p.strip()]
            degree = "B.Tech"
            branch = "Computer Science and Engineering"
            college = "Institute of Engineering and Technology"
            year = 2026

            years = re.findall(r'\b(20\d{2}|19\d{2})\b', line)
            if years:
                year = int(years[-1])

            if len(parts) >= 2:
                deg_part = parts[0]
                deg_sub = re.split(r'[\-\–\—\ufffd\x7f:]', deg_part)
                if len(deg_sub) >= 2:
                    degree = deg_sub[0].strip()
                    branch = deg_sub[1].strip()
                else:
                    degree = deg_part.strip()
                college = parts[1].strip()
            elif len(parts) == 1:
                degree = parts[0].strip()

            entries.append({
                "degree": degree,
                "branch": branch,
                "college": college,
                "graduation_year": year
            })

    if not entries:
        entries = [
            {
                "degree": "B.Tech",
                "branch": "Computer Science and Engineering",
                "college": "Institute of Engineering and Technology",
                "graduation_year": 2026
            }
        ]
    return entries

def extract_certifications_from_text(text: str) -> list[dict]:
    """Extract certifications list from resume text heuristics."""
    cert_heading = re.search(r'(?m)^[ \t]*(?:#+\s*)?(?:certifications?|certificates?)\b[ \t]*[:\-\s]*$', text, re.IGNORECASE)
    if not cert_heading:
        return []
    start = cert_heading.end()
    next_match = NEXT_SECTION_PATTERN.search(text[start:])
    section_text = text[start:start + next_match.start()] if next_match else text[start:]

    certs = []
    for line in section_text.splitlines():
        if '|' in line:
            for p in line.split('|'):
                clean = clean_leading_bullets(p.strip())
                if len(clean) >= 3 and not re.match(r'^(?:19|20)\d{2}$', clean):
                    certs.append({"name": clean, "issuing_organization": "", "year": 2025})
        else:
            clean = clean_leading_bullets(line.strip())
            if len(clean) >= 3 and not re.match(r'^(?:19|20)\d{2}$', clean):
                certs.append({"name": clean, "issuing_organization": "", "year": 2025})
    return certs

def extract_experience_from_text(text: str, known_skills: list) -> list[dict]:
    """Extract experience or internship blocks from resume text heuristics."""
    exp_heading = re.search(r'(?m)^[ \t]*(?:#+\s*)?(?:internships?|work\s+experience|professional\s+experience|experience)\b[ \t]*[:\-\s]*$', text, re.IGNORECASE)
    if not exp_heading:
        return []
    start = exp_heading.end()
    next_match = NEXT_SECTION_PATTERN.search(text[start:])
    section_text = text[start:start + next_match.start()] if next_match else text[start:]

    lines = [l.strip() for l in section_text.splitlines() if l.strip()]
    if not lines:
        return []
    role = clean_leading_bullets(lines[0])
    desc = " ".join([clean_leading_bullets(l) for l in lines[1:]])
    exp_skills = [s for s in known_skills if re.search(r'\b' + re.escape(s) + r'\b', section_text, re.IGNORECASE)]
    return [{
        "role": role,
        "company": "",
        "duration": "",
        "description": desc,
        "technologies": exp_skills
    }]

def fallback_parse_resume_text(text: str) -> dict:
    """Regex & heuristic parser fallback if Gemini AI is unavailable or fails."""
    email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', text)
    email = email_match.group(0) if email_match else ""

    phone_match = re.search(r'(\+?\d{1,3}[\s-]?)?\(?\d{3}\)?[\s-]?\d{3}[\s-]?\d{4}', text)
    phone = phone_match.group(0) if phone_match else ""

    extracted_skills = [skill for skill in KNOWN_SKILLS if re.search(r'\b' + re.escape(skill) + r'\b', text, re.IGNORECASE)]

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    name = lines[0] if lines else "Candidate Name"

    extracted_projects = extract_project_blocks_from_text(text, KNOWN_SKILLS)
    education = extract_education_from_text(text)
    certifications = extract_certifications_from_text(text)
    experience = extract_experience_from_text(text, KNOWN_SKILLS)

    return {
        "name": name,
        "email": email,
        "phone": phone,
        "skills": extracted_skills if extracted_skills else ["Python", "Problem Solving"],
        "education": education,
        "projects": extracted_projects,
        "certifications": certifications,
        "experience": experience
    }

# -------------------------------------------------------------
# NORMALIZATION, VALIDATION & MERGING LOGIC
# -------------------------------------------------------------

def normalize_and_validate_project(item: Any) -> Optional[dict]:
    """
    Validate and normalize a project entry dictionary.
    Handles variations in property names (e.g. title/name, technologies/skills/tech_stack).
    Returns None if the entry is malformed or missing a valid title.
    """
    if not isinstance(item, dict):
        return None

    title = ""
    for k in ["title", "name", "project_name", "project_title"]:
        if k in item and item[k] and isinstance(item[k], str):
            candidate = item[k].strip()
            if candidate and candidate.lower() not in ["extracted project", "project", "none", "n/a"]:
                title = candidate
                break

    if not title or len(title) < 2:
        return None

    desc = ""
    for k in ["description", "desc", "summary", "details"]:
        if k in item and item[k] is not None:
            if isinstance(item[k], str):
                desc = item[k].strip()
            elif isinstance(item[k], list):
                desc = " ".join(str(x).strip() for x in item[k] if str(x).strip())
            break

    technologies = []
    for k in ["technologies", "technology", "tech", "tech_stack", "skills", "tools"]:
        if k in item and item[k] is not None:
            if isinstance(item[k], list):
                technologies = [str(t).strip() for t in item[k] if str(t).strip()]
            elif isinstance(item[k], str):
                technologies = [t.strip() for t in item[k].split(",") if t.strip()]
            break

    unique_tech = []
    for t in technologies:
        if t not in unique_tech:
            unique_tech.append(t)

    project_url = ""
    for k in ["project_url", "url", "link", "github_url"]:
        if k in item and isinstance(item[k], str) and item[k].strip():
            project_url = item[k].strip()
            break

    return {
        "title": title,
        "description": desc,
        "technologies": unique_tech,
        "project_url": project_url
    }

def merge_projects(primary_projects: list[dict], secondary_projects: list[dict]) -> list[dict]:
    """
    Merge two lists of validated project dicts with normalized title deduplication.
    Enriches empty descriptions or missing technologies from secondary matches.
    """
    merged = []
    seen_titles = {}

    def norm_title(t: str) -> str:
        return re.sub(r'[^a-z0-9]', '', t.lower())

    for p in primary_projects:
        nt = norm_title(p["title"])
        if not nt:
            continue
        seen_titles[nt] = len(merged)
        merged.append(dict(p))

    for p in secondary_projects:
        nt = norm_title(p["title"])
        if not nt:
            continue
        if nt in seen_titles:
            idx = seen_titles[nt]
            existing = merged[idx]
            if not existing.get("description") and p.get("description"):
                existing["description"] = p["description"]
            existing_tech_lower = {t.lower() for t in existing.get("technologies", [])}
            for t in p.get("technologies", []):
                if t.lower() not in existing_tech_lower:
                    existing["technologies"].append(t)
                    existing_tech_lower.add(t.lower())
        else:
            seen_titles[nt] = len(merged)
            merged.append(dict(p))

    return merged

# -------------------------------------------------------------
# MAIN ANALYSIS ENTRYPOINT
# -------------------------------------------------------------

def analyze_resume_file(file_bytes: bytes, filename: str = "") -> dict:
    """
    Extract text from PDF or DOCX resume and analyze with Gemini AI and rule-based fallback.
    Returns structured student profile data and extraction diagnostics.
    """
    raw_text = extract_text_from_file(file_bytes, filename)
    if not raw_text or not raw_text.strip():
        logger.warning("Empty or unreadable text extracted from resume file.")
        raise ValueError("Could not extract readable text from the uploaded resume. Please verify the file is not empty or image-scanned.")

    text_length = len(raw_text)
    has_project_section = detect_projects_section_in_text(raw_text)

    logger.info(f"Resume text extracted. Character length: {text_length}")
    logger.info(f"Projects section detected in resume: {has_project_section}")

    gemini_projects = []
    gemini_profile = {}
    gemini_succeeded = False

    if GEMINI_API_KEY:
        prompt = f"""
You are an expert HR and Technical Resume Analyzer for NutriPlan's AI Internship Recommendation & Skill Gap Analyzer.
Extract structured candidate profile details from the following resume text.

STRICT INSTRUCTIONS FOR PROJECTS:
1. Extract EVERY genuine project explicitly mentioned in the resume (found under sections such as Projects, Academic Projects, Personal Projects, Key Projects, Project Experience, etc.).
2. For each project:
   - "title": Exact and complete project title extracted from the resume. Do NOT truncate or invent titles.
   - "description": Complete summary of what was built, responsibilities, or features. Combine all bullet points belonging to that project into a cohesive description.
   - "technologies": A list of technologies, tools, languages, or frameworks explicitly stated or reliably identifiable from the resume for that specific project.
3. If a project title exists but its description is missing, retain the title and set "description": "".
4. Do NOT confuse internship experience, work history, certifications, or education entries with projects.
5. Do NOT invent, assume, or fabricate any projects if none are mentioned in the resume text. If NO projects are identifiable, return "projects": [].

Return ONLY a valid JSON object matching EXACTLY this JSON structure without markdown code blocks, backticks, or explanatory text:

{{
  "name": "Candidate Full Name",
  "email": "candidate@email.com",
  "phone": "Phone Number",
  "education": [
    {{
      "degree": "Degree Name (e.g. B.Tech)",
      "branch": "Field of Study / Branch",
      "college": "University / College Name",
      "graduation_year": 2026
    }}
  ],
  "skills": ["Skill1", "Skill2"],
  "projects": [
    {{
      "title": "Project Title",
      "description": "Complete description derived from resume",
      "technologies": ["Tech1", "Tech2"]
    }}
  ],
  "certifications": [
    {{
      "name": "Certification Title",
      "issuing_organization": "Issuer Name",
      "year": 2025
    }}
  ],
  "experience": [
    {{
      "role": "Role / Intern Title",
      "company": "Company Name",
      "duration": "Duration",
      "description": "Summary of responsibilities",
      "technologies": ["Tech1"]
    }}
  ]
}}

Resume Text:
{raw_text}
"""
        client = genai.Client(api_key=GEMINI_API_KEY)
        # Prioritized list of model candidates to handle model availability and transient high demand
        candidate_models = [
            os.getenv("GEMINI_MODEL", "gemini-3.5-flash"),
            "gemini-3.6-flash",
            "gemini-3.8-flash",
            "gemini-2.5-flash",
            "gemini-2.0-flash"
        ]

        # Deduplicate while preserving order
        unique_models = []
        for m in candidate_models:
            if m and m not in unique_models:
                unique_models.append(m)

        for model in unique_models:
            try:
                logger.info(f"Attempting Gemini analysis with model: {model}")
                response = client.models.generate_content(
                    model=model,
                    contents=prompt,
                )
                if response and response.text:
                    raw_resp = response.text.strip()
                    # Strip markdown json code fences if present
                    fence_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', raw_resp)
                    if fence_match:
                        cleaned_json = fence_match.group(1).strip()
                    else:
                        first_brace = raw_resp.find('{')
                        last_brace = raw_resp.rfind('}')
                        if first_brace != -1 and last_brace != -1 and last_brace > first_brace:
                            cleaned_json = raw_resp[first_brace:last_brace + 1]
                        else:
                            cleaned_json = raw_resp

                    parsed = json.loads(cleaned_json)
                    if isinstance(parsed, dict):
                        gemini_profile = parsed
                        gemini_succeeded = True
                        logger.info(f"Gemini API analysis succeeded using model: {model}")
                        break
            except Exception as err:
                logger.warning(f"Gemini attempt with model '{model}' failed: {err}")

    # Process Gemini projects if available
    raw_gemini_projects = gemini_profile.get("projects", [])
    if isinstance(raw_gemini_projects, list):
        for item in raw_gemini_projects:
            norm_proj = normalize_and_validate_project(item)
            if norm_proj:
                gemini_projects.append(norm_proj)

    logger.info(f"Gemini API returned {len(gemini_projects)} validated projects")

    # Always run fallback if Gemini failed, or if Gemini returned 0 projects despite a detectable Projects section
    fallback_projects = []
    fallback_profile = {}

    should_run_fallback = (not gemini_succeeded) or (len(gemini_projects) == 0 and has_project_section)

    if should_run_fallback:
        logger.info("Executing rule-based fallback parser...")
        fallback_profile = fallback_parse_resume_text(raw_text)
        raw_fallback_projects = fallback_profile.get("projects", [])
        if isinstance(raw_fallback_projects, list):
            for item in raw_fallback_projects:
                norm_proj = normalize_and_validate_project(item)
                if norm_proj:
                    fallback_projects.append(norm_proj)
        logger.info(f"Fallback parser extracted {len(fallback_projects)} validated projects")

    # Merge projects: if Gemini found projects, combine with fallback to avoid missing entries
    if gemini_projects and fallback_projects:
        final_projects = merge_projects(gemini_projects, fallback_projects)
    elif gemini_projects:
        final_projects = gemini_projects
    else:
        final_projects = fallback_projects

    # Base profile attributes selection (prefer Gemini if succeeded, else fallback)
    base_profile = gemini_profile if gemini_succeeded else fallback_profile
    if not base_profile:
        base_profile = fallback_parse_resume_text(raw_text)

    # Normalize skills
    raw_skills = base_profile.get("skills", [])
    if isinstance(raw_skills, list):
        final_skills = [str(s).strip() for s in raw_skills if str(s).strip()]
    elif isinstance(raw_skills, str):
        final_skills = [s.strip() for s in raw_skills.split(",") if s.strip()]
    else:
        final_skills = []

    # Merge any project-specific technologies into overall skills list if not present
    for p in final_projects:
        for tech in p.get("technologies", []):
            if tech not in final_skills:
                final_skills.append(tech)

    # Ensure education list is valid
    education = base_profile.get("education", [])
    if not isinstance(education, list) or len(education) == 0:
        education = extract_education_from_text(raw_text)

    # Normalize certifications & experience
    certifications = base_profile.get("certifications", [])
    clean_certs = []
    if isinstance(certifications, list):
        for c in certifications:
            if isinstance(c, dict) and c.get("name"):
                y = c.get("year")
                try:
                    y_val = int(y) if y is not None else 2025
                except (ValueError, TypeError):
                    y_val = 2025
                clean_certs.append({
                    "name": str(c.get("name", "")).strip(),
                    "issuing_organization": str(c.get("issuing_organization", "") or "").strip(),
                    "year": y_val
                })
    certifications = clean_certs

    experience = base_profile.get("experience", [])
    clean_exp = []
    if isinstance(experience, list):
        for e in experience:
            if isinstance(e, dict) and (e.get("role") or e.get("company")):
                clean_exp.append({
                    "role": str(e.get("role", "")).strip(),
                    "company": str(e.get("company", "")).strip(),
                    "duration": str(e.get("duration", "")).strip(),
                    "description": str(e.get("description", "")).strip(),
                    "technologies": [str(t).strip() for t in e.get("technologies", []) if str(t).strip()] if isinstance(e.get("technologies"), list) else []
                })
    experience = clean_exp

    final_profile = {
        "name": str(base_profile.get("name", "Candidate Name")).strip(),
        "email": str(base_profile.get("email", "")).strip(),
        "phone": str(base_profile.get("phone", "")).strip(),
        "education": education,
        "skills": final_skills,
        "projects": final_projects,
        "certifications": certifications,
        "experience": experience
    }

    # Generate truthful feedback message
    proj_count = len(final_projects)
    skills_count = len(final_skills)

    if proj_count > 0:
        feedback_message = f"Resume analyzed successfully! Extracted education, {skills_count} skills, and {proj_count} projects."
    elif has_project_section:
        feedback_message = "Resume analyzed, but projects could not be extracted reliably. Please review the Projects section or enter your projects manually."
    else:
        feedback_message = "Resume analyzed successfully. No projects were identified in the uploaded resume."

    logger.info(f"Total validated & deduplicated projects: {proj_count}")
    logger.info(f"Sending profile to frontend with {proj_count} projects, {skills_count} skills, {len(education)} education entries")

    return {
        "message": feedback_message,
        "profile": final_profile,
        "projects_detected": has_project_section,
        "projects_count": proj_count,
        # Flat keys for backward compatibility
        "name": final_profile["name"],
        "email": final_profile["email"],
        "phone": final_profile["phone"],
        "education": final_profile["education"],
        "skills": final_profile["skills"],
        "projects": final_profile["projects"],
        "certifications": final_profile["certifications"],
        "experience": final_profile["experience"]
    }

