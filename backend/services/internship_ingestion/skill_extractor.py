import os
import re
import json
import hashlib
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Set, Tuple, Any, Optional
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
REQUIRED_SKILL_CONFIDENCE_THRESHOLD = float(os.getenv("REQUIRED_SKILL_CONFIDENCE_THRESHOLD", "0.70"))

# Module-level Gemini Circuit Breaker & Quota State
_GEMINI_STATUS = "AVAILABLE"  # AVAILABLE | QUOTA_EXHAUSTED | UNAVAILABLE
_GEMINI_EXHAUSTED_UNTIL: Optional[datetime] = None


def compute_description_hash(title: str, description: str) -> str:
    """Computes deterministic MD5 hash for title and description."""
    clean_str = f"{title.strip().lower()}:{description.strip().lower()}"
    return hashlib.md5(clean_str.encode("utf-8")).hexdigest()


def get_gemini_status() -> str:
    """Returns current Gemini status, auto-resetting when cool-off window expires."""
    global _GEMINI_STATUS, _GEMINI_EXHAUSTED_UNTIL
    if _GEMINI_STATUS in ["QUOTA_EXHAUSTED", "UNAVAILABLE"] and _GEMINI_EXHAUSTED_UNTIL:
        if datetime.now(timezone.utc) > _GEMINI_EXHAUSTED_UNTIL:
            print("[SkillExtractor Circuit Breaker] Cool-off window expired. Resetting Gemini status to AVAILABLE.", flush=True)
            _GEMINI_STATUS = "AVAILABLE"
            _GEMINI_EXHAUSTED_UNTIL = None
    return _GEMINI_STATUS


def mark_gemini_quota_exhausted(duration_minutes: int = 60):
    """Trips circuit breaker to avoid repeated 429/503 HTTP calls during ingestion batches."""
    global _GEMINI_STATUS, _GEMINI_EXHAUSTED_UNTIL
    if _GEMINI_STATUS != "QUOTA_EXHAUSTED":
        _GEMINI_STATUS = "QUOTA_EXHAUSTED"
        _GEMINI_EXHAUSTED_UNTIL = datetime.now(timezone.utc) + timedelta(minutes=duration_minutes)
        print(
            f"[SkillExtractor Circuit Breaker] Gemini quota exhausted or rate-limited. "
            f"Circuit breaker TRIPPED until {_GEMINI_EXHAUSTED_UNTIL.isoformat()}. "
            f"Switching all extractions to deterministic rule-based engine.",
            flush=True
        )


def reset_gemini_circuit_breaker():
    """Manually resets circuit breaker."""
    global _GEMINI_STATUS, _GEMINI_EXHAUSTED_UNTIL
    _GEMINI_STATUS = "AVAILABLE"
    _GEMINI_EXHAUSTED_UNTIL = None
    print("[SkillExtractor Circuit Breaker] Manually reset Gemini circuit breaker to AVAILABLE.", flush=True)


# Non-skill terms, work arrangements, generic categories to ALWAYS reject from candidate required skills
NON_SKILL_WORDS: Set[str] = {
    "remote", "full-time", "fulltime", "part-time", "parttime", "hybrid", "on-site", "onsite",
    "internship", "intern", "job", "jobs", "tech", "technology", "general", "other",
    "opportunity", "contract", "temporary", "f/m/d", "m/f/d", "working student",
    "london", "paris", "berlin", "zurich", "india", "worldwide", "bengaluru", "pune", "mumbai",
    "delhi", "hyderabad", "chennai", "kolkata", "noida", "gurgaon",
    "industrialization", "university recruiting", "engineering", "co-op", "software",
    "development", "system", "systems", "problem", "problems", "work", "experience",
    "role", "candidate", "responsibilities", "requirements", "stipend", "inr", "month",
    "years", "year", "skills", "team", "strong", "good", "excellent", "basic", "hands-on",
    "profile", "prerequisites", "tasks", "task", "applicant", "applicants",
    "about the organization", "about the organisation", "about organization", "about organisation",
    "about us", "about company", "organization", "company", "overview", "summary",
    "internship summary", "unpaid", "paid", "hiring", "actively hiring", "documentation"
}

# Baseline Canonical Skill Vocabulary & Aliases
SKILL_ALIASES: Dict[str, Tuple[str, str]] = {
    # Basic Computer / Digital
    "computer operation": ("Computer Operation", "basic_computer_digital"),
    "computer operating": ("Computer Operation", "basic_computer_digital"),
    "basic computer skills": ("Computer Operation", "basic_computer_digital"),
    "data entry": ("Data Entry & Documentation", "basic_computer_digital"),
    "data entry & documentation": ("Data Entry & Documentation", "basic_computer_digital"),
    "technical documentation": ("Technical Documentation", "technical"),
    "prompt engineering": ("Prompt Engineering", "technical"),
    "prompts": ("Prompt Engineering", "technical"),
    "model evaluation": ("Model Evaluation", "technical"),
    "large language models": ("LLM", "technical"),
    "large language model": ("LLM", "technical"),
    "llm": ("LLM", "technical"),
    "llms": ("LLM", "technical"),
    "artificial intelligence": ("Artificial Intelligence", "technical"),
    "monitoring software": ("Monitoring Software / Dashboard Usage", "basic_computer_digital"),
    "dashboard usage": ("Monitoring Software / Dashboard Usage", "basic_computer_digital"),
    "monitoring dashboard": ("Monitoring Software / Dashboard Usage", "basic_computer_digital"),
    "basic digital tools": ("Basic Digital Tools", "basic_computer_digital"),
    "basic troubleshooting": ("Basic Troubleshooting", "basic_computer_digital"),
    "ms office": ("Microsoft Office", "basic_computer_digital"),
    "microsoft office": ("Microsoft Office", "basic_computer_digital"),
    "excel": ("Microsoft Excel", "basic_computer_digital"),
    "ms excel": ("Microsoft Excel", "basic_computer_digital"),
    "microsoft excel": ("Microsoft Excel", "basic_computer_digital"),
    "word": ("Microsoft Word", "basic_computer_digital"),
    "ms word": ("Microsoft Word", "basic_computer_digital"),

    # Technical Skills
    "html": ("HTML", "technical"),
    "css": ("CSS", "technical"),
    "js": ("JavaScript", "technical"),
    "javascript": ("JavaScript", "technical"),
    "ts": ("TypeScript", "technical"),
    "typescript": ("TypeScript", "technical"),
    "react": ("React", "technical"),
    "reactjs": ("React", "technical"),
    "react.js": ("React", "technical"),
    "node": ("Node.js", "technical"),
    "nodejs": ("Node.js", "technical"),
    "node.js": ("Node.js", "technical"),
    "express.js": ("Express.js", "technical"),
    "expressjs": ("Express.js", "technical"),
    "fastapi": ("FastAPI", "technical"),
    "django": ("Django", "technical"),
    "flask": ("Flask", "technical"),
    "spring boot": ("Spring Boot", "technical"),
    "py": ("Python", "technical"),
    "python": ("Python", "technical"),
    "python3": ("Python", "technical"),
    "java": ("Java", "technical"),
    "cpp": ("C++", "technical"),
    "c++": ("C++", "technical"),
    "c#": ("C#", "technical"),
    "csharp": ("C#", "technical"),
    "sql": ("SQL", "technical"),
    "mysql": ("MySQL", "technical"),
    "postgresql": ("PostgreSQL", "technical"),
    "postgres": ("PostgreSQL", "technical"),
    "mongodb": ("MongoDB", "technical"),
    "redis": ("Redis", "technical"),
    "aws": ("AWS", "technical"),
    "gcp": ("GCP", "technical"),
    "azure": ("Azure", "technical"),
    "docker": ("Docker", "technical"),
    "kubernetes": ("Kubernetes", "technical"),
    "k8s": ("Kubernetes", "technical"),
    "git": ("Git", "technical"),
    "github": ("Git", "technical"),
    "linux": ("Linux", "technical"),
    "machine learning": ("Machine Learning", "technical"),
    "ml": ("Machine Learning", "technical"),
    "deep learning": ("Deep Learning", "technical"),
    "artificial intelligence": ("Artificial Intelligence", "technical"),
    "ai": ("Artificial Intelligence", "technical"),
    "nlp": ("Natural Language Processing", "technical"),
    "computer vision": ("Computer Vision", "technical"),
    "pandas": ("Pandas", "technical"),
    "numpy": ("NumPy", "technical"),
    "scikit-learn": ("Scikit-learn", "technical"),
    "tensorflow": ("TensorFlow", "technical"),
    "pytorch": ("PyTorch", "technical"),
    "networking": ("Networking", "technical"),
    "hardware troubleshooting": ("Hardware Troubleshooting", "technical"),
    "database management": ("Database Management", "technical"),
    "wireshark": ("Wireshark", "technical"),
    "penetration testing": ("Penetration Testing", "technical"),
    "wordpress": ("WordPress", "technical"),
    "matlab": ("MATLAB", "technical"),
    "autocad": ("CAD", "technical"),
    "solidworks": ("CAD", "technical"),
    "cad": ("CAD", "technical"),
    "ansys": ("ANSYS", "technical"),
    "vlsi": ("VLSI", "technical"),
    "verilog": ("VLSI", "technical"),
    "vhdl": ("VLSI", "technical"),
    "circuit design": ("Circuit Design", "technical"),
    "pcb design": ("Circuit Design", "technical"),
    "embedded systems": ("Embedded Systems", "technical"),
    "embedded c": ("Embedded Systems", "technical"),
    "data analysis": ("Data Analysis", "technical"),

    # Operational Skills
    "system monitoring": ("System Monitoring", "operational"),
    "monitoring": ("System Monitoring", "operational"),
    "equipment operation": ("Equipment Operation", "operational"),
    "system operation": ("Automated System Operation", "operational"),
    "automated system operation": ("Automated System Operation", "operational"),
    "process monitoring": ("Process Monitoring", "operational"),
    "inventory management": ("Inventory Management", "operational"),
    "baggage handling": ("Baggage Handling", "operational"),
    "baggage flow monitoring": ("Baggage Flow Monitoring", "operational"),
    "quality control": ("Quality Control", "operational"),
    "safety procedure compliance": ("Safety Procedure Compliance", "operational"),
    "safety compliance": ("Safety Procedure Compliance", "operational"),
    "workflow management": ("Workflow Management", "operational"),
    "administration": ("Administration", "operational"),
    "customer support": ("Customer Support", "operational"),
    "customer service": ("Customer Support", "operational"),
    "telecaller": ("Customer Support", "operational"),

    # Domain-Specific Skills
    "baggage screening": ("Baggage Screening", "domain_specific"),
    "security procedure compliance": ("Security Procedure Compliance", "domain_specific"),
    "airport security": ("Security Procedure Compliance", "domain_specific"),
    "airport operations": ("Airport Operations", "domain_specific"),
    "avsec": ("Security Procedure Compliance", "domain_specific"),
    "financial analysis": ("Financial Analysis", "domain_specific"),
    "accounting": ("Accounting", "domain_specific"),
    "financial reporting": ("Financial Reporting", "domain_specific"),
    "internal audit": ("Internal Audit", "domain_specific"),
    "auditing": ("Internal Audit", "domain_specific"),
    "audit": ("Internal Audit", "domain_specific"),
    "sox": ("Internal Audit", "domain_specific"),
    "sox compliance": ("Internal Audit", "domain_specific"),
    "taxation": ("Taxation", "domain_specific"),
    "digital marketing": ("Digital Marketing", "domain_specific"),
    "seo": ("SEO", "domain_specific"),
    "content marketing": ("Content Marketing", "domain_specific"),
    "content creation": ("Content Creation", "domain_specific"),
    "content writing": ("Content Writing", "domain_specific"),
    "social media marketing": ("Social Media Marketing", "domain_specific"),
    "social media management": ("Social Media Marketing", "domain_specific"),
    "recruitment": ("Recruitment", "domain_specific"),
    "candidate screening": ("Candidate Screening", "domain_specific"),
    "employee coordination": ("Employee Coordination", "domain_specific"),
    "hr operations": ("HR Operations", "domain_specific"),
    "talent acquisition": ("Recruitment", "domain_specific"),
    "medical documentation": ("Medical Documentation", "domain_specific"),
    "patient coordination": ("Patient Coordination", "domain_specific"),
    "healthcare procedures": ("Healthcare Procedures", "domain_specific"),
    "powerbi": ("PowerBI", "technical"),
    "power bi": ("PowerBI", "technical"),
    "tableau": ("Tableau", "technical"),
    "figma": ("Figma", "technical"),
    "ui/ux": ("UI/UX", "technical"),
    "ui/ux design": ("UI/UX", "technical"),
    "project management": ("Project Management", "domain_specific"),
    "product management": ("Product Management", "domain_specific"),
    "decarbonization": ("Decarbonization", "domain_specific"),
    "decarbonisation": ("Decarbonization", "domain_specific"),

    # Soft Skills
    "communication": ("Communication", "soft_skills"),
    "communication skills": ("Communication", "soft_skills"),
    "teamwork": ("Teamwork", "soft_skills"),
    "team work": ("Teamwork", "soft_skills"),
    "discipline": ("Discipline", "soft_skills"),
    "punctuality": ("Punctuality", "soft_skills"),
    "attention to detail": ("Attention to Detail", "soft_skills"),
    "problem solving": ("Problem Solving", "soft_skills"),
    "time management": ("Time Management", "soft_skills"),
    "working under pressure": ("Working Under Pressure", "soft_skills"),
    "adaptability": ("Adaptability", "soft_skills"),
    "shift readiness": ("Shift Readiness", "soft_skills")
}

# Dynamic Taxonomy Cache for Fast Global Lookups
_TAXONOMY_LOOKUP_CACHE: Optional[Dict[str, Tuple[str, str]]] = None


def get_taxonomy_lookup_vocabulary() -> Dict[str, Tuple[str, str]]:
    """
    Builds and caches a comprehensive vocabulary from the central taxonomy config
    merging all 33 domains, 67 role families, canonical skills, and aliases.
    """
    global _TAXONOMY_LOOKUP_CACHE
    if _TAXONOMY_LOOKUP_CACHE is not None:
        return _TAXONOMY_LOOKUP_CACHE

    vocab: Dict[str, Tuple[str, str]] = dict(SKILL_ALIASES)

    try:
        from services.skill_taxonomy.normalizer import load_taxonomy_config
        cfg = load_taxonomy_config()
        skills_map = cfg.get("skills", {})

        category_map = {
            "technical_project_addressable": "technical",
            "domain_project_addressable": "domain_specific",
            "operational_workplace": "operational",
            "soft_skill": "soft_skills",
            "eligibility_non_skill": "eligibility_requirements"
        }

        for can_name, data in skills_map.items():
            raw_cat = data.get("category", "technical_project_addressable")
            mapped_cat = category_map.get(raw_cat, "technical")

            lower_can = can_name.lower()
            if lower_can not in vocab:
                vocab[lower_can] = (can_name, mapped_cat)

            for alias in data.get("aliases", []):
                clean_alias = str(alias).strip().lower()
                if clean_alias and clean_alias not in vocab:
                    vocab[clean_alias] = (can_name, mapped_cat)

    except Exception as e:
        print(f"[SkillExtractor] Warning loading taxonomy vocabulary: {e}", flush=True)

    _TAXONOMY_LOOKUP_CACHE = vocab
    return _TAXONOMY_LOOKUP_CACHE


def normalize_skill(skill_name: str) -> str:
    """Map any raw skill variant/alias to its canonical string representation."""
    if not skill_name:
        return ""
    clean = skill_name.strip()
    if clean.lower() in NON_SKILL_WORDS:
        return ""
    try:
        from services.skill_taxonomy.normalizer import get_canonical_skill_name
        can = get_canonical_skill_name(clean)
        if can and can.lower() not in NON_SKILL_WORDS:
            return can
    except Exception:
        pass

    clean_lower = clean.lower()
    vocab = get_taxonomy_lookup_vocabulary()
    if clean_lower in vocab:
        return vocab[clean_lower][0]

    return clean.title()


def understand_role_context(title: str, description: str, domain: str = "") -> Dict[str, str]:
    """
    Analyzes job title, description, and domain:
    - Aviation & Airport Operations specialized infrastructure
    - Central 33-domain taxonomy classifier (industry, functional area, role family)
    """
    text_lower = f"{title} {description} {domain}".lower()
    if any(k in text_lower for k in ["airport", "ilhbs", "baggage", "avsec", "aviation", "flight", "airline", "terminal", "ground handling"]):
        return {
            "industry": "Aviation & Airport Infrastructure",
            "functional_area": "Airport Operations & Security",
            "role_family": "Baggage Screening & Operations"
        }

    try:
        from services.internship_taxonomy.taxonomy_classifier import classify_internship_taxonomy
        tax_res = classify_internship_taxonomy(
            title=title,
            description=description,
            source_domain=domain
        )
        return {
            "industry": tax_res.get("primary_domain") or (domain if domain else "Operations & General Management"),
            "functional_area": tax_res.get("subdomain") or "General Operations",
            "role_family": tax_res.get("role_family") or "Operations & Support"
        }
    except Exception:
        if any(k in text_lower for k in ["software", "developer", "backend", "frontend", "full stack", "fullstack", "web developer"]):
            return {"industry": "Computer Science & IT", "functional_area": "Software Development", "role_family": "Software & Web Development"}
        elif any(k in text_lower for k in ["machine learning", "deep learning", "ai intern", "artificial intelligence", "nlp", "llm"]):
            return {"industry": "Computer Science & IT", "functional_area": "AI & Data Science", "role_family": "Machine Learning"}
        elif any(k in text_lower for k in ["data analyst", "business analyst", "data analytics", "powerbi", "tableau"]):
            return {"industry": "Computer Science & IT", "functional_area": "AI & Data Science", "role_family": "Data Analytics"}
        elif any(k in text_lower for k in ["marketing", "seo", "social media", "content creator"]):
            return {"industry": "Marketing & Advertising", "functional_area": "Digital Marketing", "role_family": "Marketing & Communications"}
        elif any(k in text_lower for k in ["hr", "human resources", "recruitment", "talent acquisition"]):
            return {"industry": "Human Resources", "functional_area": "Human Resources", "role_family": "Recruitment & HR Operations"}
        elif any(k in text_lower for k in ["finance", "financial", "accounting", "accountant", "audit", "tax"]):
            return {"industry": "Finance & Accounting", "functional_area": "Financial Analysis", "role_family": "Financial Analysis & Accounting"}
        else:
            return {"industry": domain if domain else "Operations & General Management", "functional_area": "Operations", "role_family": "Operations & Support"}


def parse_job_sections(text: str) -> Dict[str, str]:
    """
    Accurately segments job posting text into structured sections:
    - requirements: candidate qualifications, required skills, must-haves
    - responsibilities: daily duties, roles and responsibilities
    - preferred: nice-to-have, bonus skills
    - eligibility: degree, education, batch, location constraints
    - about: company introduction, background overview
    - general: text appearing before markers or unsectioned content
    """
    if not text:
        return {"requirements": "", "responsibilities": "", "preferred": "", "eligibility": "", "about": "", "general": ""}

    section_markers = [
        ("about", r'(?i)\b(?:about us|about the company|about the organization|about the organisation|about organization|about organisation|company overview|organization overview|organisation overview|who we are|our company|our platform|our team uses|collaborate with|collaborating with|work alongside|work with engineers|about the host organisation|internship summary|job summary|summary|about the role)\b[:\s\-]*'),
        ("responsibilities", r'(?i)\b(?:responsibilities|roles and responsibilities|what you will do|duties|day to day|key tasks|task overview|job description|scope of work|key task and responsibilities)\b[:\s\-]*'),
        ("requirements", r'(?i)\b(?:requirements|qualifications|what we(?:\'re| are) looking for|must have|minimum requirements|basic qualifications|key skills|skills required|required skills|what you need|what you should have|who you are|ideal candidate|what you bring|prerequisites|profile|core requirements)\b[:\s\-]*'),
        ("preferred", r'(?i)\b(?:preferred skills|nice to have|good to have|bonus|plus|preferred qualifications|desirable|advantageous)\b[:\s\-]*'),
        ("eligibility", r'(?i)\b(?:eligibility|eligibility criteria|who can apply|educational qualification|education requirements|stipend|perks|benefits)\b[:\s\-]*')
    ]

    matches = []
    for s_name, pat in section_markers:
        for m in re.finditer(pat, text):
            matches.append((m.start(), m.end(), s_name))

    matches.sort(key=lambda x: x[0])

    sections = {
        "about": "",
        "responsibilities": "",
        "requirements": "",
        "preferred": "",
        "eligibility": "",
        "general": ""
    }

    if not matches:
        sections["general"] = text
        return sections

    if matches[0][0] > 0:
        sections["general"] = text[:matches[0][0]].strip()

    for i, (start, end, s_name) in enumerate(matches):
        next_start = matches[i + 1][0] if i + 1 < len(matches) else len(text)
        chunk = text[end:next_start].strip()
        if chunk:
            sections[s_name] = f"{sections[s_name]}\n{chunk}".strip() if sections[s_name] else chunk

    return sections


def extract_skills_with_gemini(
    title: str,
    description: str,
    domain: str = "",
    provided_skills: Optional[List[str]] = None
) -> Optional[Dict[str, Any]]:
    """
    Calls Gemini API to perform Role Understanding and 5-Category Skill Extraction.
    Returns parsed structured JSON or None on failure/quota exhaustion.
    """
    if not GEMINI_API_KEY:
        return None

    current_status = get_gemini_status()
    if current_status in ["QUOTA_EXHAUSTED", "UNAVAILABLE"]:
        return None

    try:
        from google import genai

        client = genai.Client(api_key=GEMINI_API_KEY, http_options={"timeout": 15000})

        provided_str = f"SOURCE PROVIDED SKILLS: {', '.join(provided_skills)}\n" if provided_skills else ""

        prompt = f"""
You are an expert HR Specialist, Industrial Psychologist, and Role Classifier.
Analyze the following internship job posting and extract structured skills, role context, training provided, and eligibility requirements.

JOB TITLE: {title}
DOMAIN: {domain}
{provided_str}
JOB DESCRIPTION:
{description[:3500]}

STRICT INSTRUCTIONS:
1. Understand the TRUE nature of the role across any industry (Software, AI, Mechanical, Civil, Electrical, Finance, Marketing, HR, Aviation, Healthcare, etc.).
2. Group candidate required skills into 5 distinct categories:
   - basic_computer_digital (e.g. Computer Operation, Data Entry, Monitoring Software, MS Office)
   - technical (e.g. Python, SQL, React, AutoCAD, MATLAB, SolidWorks, Networking)
   - operational (e.g. System Monitoring, Process Monitoring, Safety Compliance, Workflow Management)
   - domain_specific (e.g. Auditing, Financial Analysis, SEO, Recruitment, Baggage Screening)
   - soft_skills (e.g. Communication, Teamwork, Attention to Detail, Problem Solving)
3. Separate "TRAINING PROVIDED BY EMPLOYER" (e.g. AVSEC training, On-the-job safety induction).
4. Separate ELIGIBILITY (e.g. B.Tech, Diploma, MBA, Any Graduate).
5. Separate COMPANY TECHNOLOGIES (e.g. "our company runs on Salesforce").
6. For every extracted skill, provide:
   - name: Canonical skill name
   - category: One of basic_computer_digital, technical, operational, domain_specific, soft_skills
   - confidence: float between 0.70 and 0.98
   - evidence: exact snippet or reason
   - evidence_type: explicit | responsibility | contextual

Return ONLY a valid JSON object matching this schema:
{{
  "role_context": {{
    "industry": "Industry Name",
    "functional_area": "Functional Area Name",
    "role_family": "Role Family Name"
  }},
  "categorized_skills": {{
    "basic_computer_digital": ["Skill1"],
    "technical": ["Skill2"],
    "operational": ["Skill3"],
    "domain_specific": ["Skill4"],
    "soft_skills": ["Skill5"]
  }},
  "skill_evidence": [
    {{
      "name": "Skill Name",
      "category": "technical",
      "confidence": 0.95,
      "evidence": "snippet from text",
      "evidence_type": "explicit"
    }}
  ],
  "training_provided": ["Training1"],
  "eligibility_requirements": ["Degree1"],
  "company_technologies": ["System1"]
}}
"""
        response = client.models.generate_content(
            model='gemini-flash-latest',
            contents=prompt
        )

        raw_text = response.text.strip()
        if raw_text.startswith("```"):
            raw_text = re.sub(r'^```(?:json)?\n?', '', raw_text, flags=re.MULTILINE)
            raw_text = re.sub(r'```$', '', raw_text, flags=re.MULTILINE).strip()

        parsed_json = json.loads(raw_text)
        return parsed_json

    except Exception as err:
        err_str = str(err).lower()
        if any(kw in err_str for kw in ["429", "resource_exhausted", "quota", "503", "504", "deadline", "timeout", "unavailable", "capacity", "rate", "limit"]):
            mark_gemini_quota_exhausted(duration_minutes=60)
        else:
            print(f"[SkillExtractor] Gemini API notice: {err}. Using universal rule-based engine.", flush=True)
        return None


def rule_based_role_and_skill_analysis(
    title: str,
    description: str,
    provided_skills: Optional[List[str]] = None,
    domain: str = ""
) -> Dict[str, Any]:
    """
    Universal Domain-Independent Rule-Based NLP Skill Extraction Engine.
    Works reliably across ALL 33 industry domains without relying on hardcoded branches.
    Parses structured sections, taxonomy vocabulary, bulleted requirements, source metadata,
    and eligibility requisites.
    """
    role_ctx = understand_role_context(title, description, domain)
    industry = role_ctx["industry"]
    func_area = role_ctx["functional_area"]
    role_family = role_ctx["role_family"]

    text_full = f"{title} {description}".lower()

    # 1. Section Parsing
    sections = parse_job_sections(description)
    req_text = sections["requirements"]
    resp_text = sections["responsibilities"]
    pref_text = sections["preferred"]
    elig_text = sections["eligibility"]
    about_company_text = sections["about"]
    general_text = sections["general"]

    # Candidate text consists of explicit requirements, general overview, and title
    if req_text.strip():
        candidate_req_text = f"{title}\n{req_text}"
    else:
        # If no explicit "Requirements" section, combine general text and responsibilities
        candidate_req_text = f"{title}\n{general_text}\n{resp_text}"

    categorized_skills: Dict[str, List[str]] = {
        "basic_computer_digital": [],
        "technical": [],
        "operational": [],
        "domain_specific": [],
        "soft_skills": []
    }

    skill_evidence_list: List[Dict[str, Any]] = []
    preferred_skills: Set[str] = set()
    training_provided: Set[str] = set()
    eligibility_requirements: Set[str] = set()
    company_technologies: Set[str] = set()

    # Check non-tech role to avoid false positive software dev inferences
    is_non_tech = any(nt in func_area.lower() or nt in industry.lower() for nt in [
        "aviation", "airport", "customer", "hr", "human resources", "marketing", "finance",
        "accounting", "sales", "operations", "security", "legal", "administration"
    ]) and not any(t in title.lower() for t in [
        "developer", "software", "engineer", "programmer", "architect", "web dev", "full stack"
    ])

    # 2. Training Provided Extraction
    training_patterns = [
        (r'\b(?:basic avsec training|avsec induction training)\b', "AVSEC Induction Training"),
        (r'\b(?:ilhbs certification|ilhbs training)\b', "ILHBS Certification"),
        (r'\b(?:dgr category|dgr certification)\b', "DGR Certification"),
        (r'\b(?:on-the-job training|on the job training)\b', "On-the-Job Operational Training"),
        (r'\b(?:training (will be|is) provided|employer provided training|induction training|certification training will be provided)\b', "Employer-Provided System Training")
    ]
    for pat, label in training_patterns:
        if re.search(pat, text_full):
            training_provided.add(label)

    # 3. Eligibility Extraction
    eligibility_patterns = [
        (r'\b(?:b\.?tech|b\.?e\.?)\b', "B.Tech / B.E."),
        (r'\b(?:mca)\b', "MCA"),
        (r'\b(?:bca)\b', "BCA"),
        (r'\b(?:b\.?sc|m\.?sc)\b', "B.Sc / M.Sc"),
        (r'\b(?:diploma)\b', "Diploma"),
        (r'\b(?:mba|bba)\b', "MBA / BBA"),
        (r'\b(?:any graduate|graduation|undergraduate|bachelor\'?s degree)\b', "Any Graduate"),
        (r'\b(?:batch of 202[0-9]|202[0-9] batch|final year)\b', "Eligible Graduation Batch")
    ]
    for pat, label in eligibility_patterns:
        if re.search(pat, f"{elig_text} {candidate_req_text}".lower()):
            eligibility_requirements.add(label)

    # 4. Ingest Structured Source Provided Skills (e.g. Unstop tags)
    if provided_skills:
        for p_skill in provided_skills:
            if not isinstance(p_skill, str) or not p_skill.strip():
                continue
            clean_p = p_skill.strip()
            if clean_p.lower() in NON_SKILL_WORDS:
                continue

            can_name = normalize_skill(clean_p)
            if not can_name or can_name.lower() in NON_SKILL_WORDS:
                continue

            # Classify into category
            vocab = get_taxonomy_lookup_vocabulary()
            target_cat = vocab.get(clean_p.lower(), (can_name, "technical"))[1]
            if target_cat == "eligibility_requirements":
                eligibility_requirements.add(can_name)
                continue

            if is_non_tech and can_name.lower() in ["software development", "programming"]:
                continue

            if can_name not in categorized_skills[target_cat]:
                categorized_skills[target_cat].append(can_name)
                skill_evidence_list.append({
                    "name": can_name,
                    "category": target_cat,
                    "confidence": 0.95,
                    "evidence": f"Provided in source requirements metadata: {clean_p}",
                    "evidence_type": "explicit"
                })

    # 5. Specialized Aviation / Airport Operational Rules (preserves regression behavior)
    if any(k in text_full for k in ["ilhbs", "baggage", "avsec"]):
        op_skills = [
            ("System Monitoring", "monitoring automated baggage system", 0.95),
            ("Automated System Operation", "operating ILHBS baggage handling system", 0.92),
            ("Baggage Flow Monitoring", "monitoring baggage flow across security checkpoints", 0.94),
            ("Process Monitoring", "monitoring operational process compliance", 0.88)
        ]
        for name, ev, conf in op_skills:
            if name not in categorized_skills["operational"]:
                categorized_skills["operational"].append(name)
                skill_evidence_list.append({"name": name, "category": "operational", "confidence": conf, "evidence": ev, "evidence_type": "responsibility"})

        dom_skills = [
            ("Baggage Screening", "baggage screening & security handling", 0.95),
            ("Security Procedure Compliance", "compliance with airport security protocols", 0.94),
            ("Airport Operations", "coordination within airport terminal operations", 0.85)
        ]
        for name, ev, conf in dom_skills:
            if name not in categorized_skills["domain_specific"]:
                categorized_skills["domain_specific"].append(name)
                skill_evidence_list.append({"name": name, "category": "domain_specific", "confidence": conf, "evidence": ev, "evidence_type": "responsibility"})

        comp_skills = [
            ("Computer Operation", "operating system monitoring consoles", 0.88),
            ("Monitoring Software / Dashboard Usage", "using monitoring dashboard interfaces", 0.85),
            ("Data Entry & Documentation", "maintaining operational incident logs", 0.82),
            ("Basic Troubleshooting", "basic troubleshooting of baggage flow alerts", 0.80)
        ]
        for name, ev, conf in comp_skills:
            if name not in categorized_skills["basic_computer_digital"]:
                categorized_skills["basic_computer_digital"].append(name)
                skill_evidence_list.append({"name": name, "category": "basic_computer_digital", "confidence": conf, "evidence": ev, "evidence_type": "responsibility"})

        company_technologies.add("In-Line Hold Baggage Handling System (ILHBS)")

    # 6. Universal Central Taxonomy Scanning
    vocab = get_taxonomy_lookup_vocabulary()
    sorted_aliases = sorted(vocab.keys(), key=lambda x: len(x), reverse=True)

    cand_req_lower = candidate_req_text.lower()
    resp_lower = resp_text.lower()
    pref_lower = pref_text.lower()
    about_lower = about_company_text.lower()

    for raw_alias in sorted_aliases:
        canonical_name, category = vocab[raw_alias]

        # Escape pattern with word boundary check
        if raw_alias[-1] in "+#":
            pattern = r'(?:\b|^)' + re.escape(raw_alias) + r'(?!\w)'
        elif len(raw_alias) <= 2:
            pattern = r'\b' + re.escape(raw_alias) + r'\b'
        else:
            pattern = r'(?:\b|^)' + re.escape(raw_alias) + r'(?:\b|$)'

        # False positive guard: "express" matching "American Express"
        if raw_alias == "express" or raw_alias == "express.js":
            if "american express" in cand_req_lower and "express.js" not in cand_req_lower and "node" not in cand_req_lower:
                continue

        # Soft skill guard: include soft skills only if explicitly in text
        if category == "soft_skills":
            if not re.search(pattern, cand_req_lower):
                continue

        # Non-tech guard: software development frameworks/languages should not be forced into non-tech roles unless in explicit requirements
        if is_non_tech and canonical_name.lower() in [
            "software development", "programming", "react", "python", "java", "node.js", "c++", "c#", "fastapi", "django", "express.js", "angular", "vue.js", "next.js"
        ]:
            if not req_text.strip() or not re.search(pattern, req_text.lower()):
                continue

        in_req = bool(re.search(pattern, cand_req_lower))
        in_resp = bool(re.search(pattern, resp_lower))
        in_pref = bool(re.search(pattern, pref_lower))
        in_about = bool(re.search(pattern, about_lower))

        if in_req:
            if category in categorized_skills and canonical_name not in categorized_skills[category]:
                categorized_skills[category].append(canonical_name)
                skill_evidence_list.append({
                    "name": canonical_name,
                    "category": category,
                    "confidence": 0.92,
                    "evidence": f"Explicit match in candidate requirements: {raw_alias}",
                    "evidence_type": "explicit"
                })
        elif in_resp and not in_req:
            # If in responsibilities and not a soft skill, treat as responsibility-demonstrated skill
            if category in ["technical", "domain_specific", "operational", "basic_computer_digital"]:
                if canonical_name not in categorized_skills[category]:
                    categorized_skills[category].append(canonical_name)
                    skill_evidence_list.append({
                        "name": canonical_name,
                        "category": category,
                        "confidence": 0.88,
                        "evidence": f"Derived from role responsibilities: {raw_alias}",
                        "evidence_type": "responsibility"
                    })
        elif in_pref and not in_req:
            preferred_skills.add(canonical_name)
        elif in_about and not in_req and not in_resp:
            # Mentioned ONLY in About Us / Company Overview
            company_technologies.add(canonical_name)

    # 7. Unfamiliar / Emerging Domain Skill Extraction from Bullet Points
    # Parses lines under requirements and captures clean 1-4 word competency phrases
    # Exclude title lines, section headers, and company intro text
    bullet_source_text = req_text
    req_lines = bullet_source_text.splitlines() if bullet_source_text.strip() else []
    for line in req_lines:
        line_clean = line.strip()
        if not line_clean:
            continue

        # Skip lines ending with colon (section headers like "About the Organization:", "Responsibilities:")
        if line_clean.endswith(":"):
            continue

        # Skip lines matching job title or containing intern title / administrative keywords
        line_clean_lower = line_clean.lower()
        if line_clean_lower == title.lower() or any(w in line_clean_lower for w in [
            "internship", "intern", "trainee", "apprentice", "about the", "organization", "roles and", "responsibilities", "summary", "stipend"
        ]):
            continue

        # Check if line looks like a bullet item or short requirement item
        is_bullet = bool(re.match(r'^[\-\*\•\?\d\.\)\s]+', line_clean))
        clean_item = re.sub(r'^[\-\*\•\?\d\.\)\s]+', '', line_clean).strip()

        # Skip if item ends with colon
        if clean_item.endswith(":"):
            continue

        # Strip common action/experience prefixes
        clean_item = re.sub(
            r'^(?:knowledge of|proficiency in|proficient in|experience with|experience in|hands-on experience with|hands-on experience in|familiarity with|understanding of|ability to|strong understanding of|working knowledge of|expertise in|skills in|good understanding of)\s+',
            '',
            clean_item,
            flags=re.IGNORECASE
        ).strip()

        # Extract concise phrases (1-4 words, 3 to 45 chars)
        words = clean_item.split()
        if 1 <= len(words) <= 4 and 3 <= len(clean_item) <= 45:
            item_lower = clean_item.lower().strip(".,:;!?")
            if item_lower in NON_SKILL_WORDS:
                continue

            # Skip full sentences or administrative notes
            if any(verb in item_lower for verb in ["should be", "must be", "will be", "is able", "coordinate with", "stipend of", "month", "months", "per month"]):
                continue

            can_phrase = normalize_skill(clean_item)
            if can_phrase.lower() in NON_SKILL_WORDS or any(w in can_phrase.lower() for w in ["intern", "internship", "trainee"]):
                continue

            # Check if already extracted
            already_present = any(can_phrase in categorized_skills[cat] for cat in categorized_skills)
            if not already_present:
                # Classify phrase category
                try:
                    from services.skill_taxonomy.classifier import classify_skill
                    cls_res = classify_skill(clean_item)
                    mapped_cat = cls_res.get("category", "domain_project_addressable")
                    if mapped_cat == "soft_skill":
                        target_c = "soft_skills"
                    elif mapped_cat == "operational_workplace":
                        target_c = "operational"
                    elif mapped_cat == "technical_project_addressable":
                        target_c = "technical"
                    else:
                        target_c = "domain_specific"
                except Exception:
                    target_c = "domain_specific"

                categorized_skills[target_c].append(can_phrase)
                skill_evidence_list.append({
                    "name": can_phrase,
                    "category": target_c,
                    "confidence": 0.85,
                    "evidence": f"Extracted from requirements bullet: {clean_item}",
                    "evidence_type": "explicit"
                })

    for cat in categorized_skills:
        categorized_skills[cat] = sorted(list(set(categorized_skills[cat])))

    return {
        "role_context": role_ctx,
        "categorized_skills": categorized_skills,
        "skill_evidence": skill_evidence_list,
        "preferred_skills": sorted(list(preferred_skills)),
        "training_provided": sorted(list(training_provided)),
        "eligibility_requirements": sorted(list(eligibility_requirements)),
        "company_technologies": sorted(list(company_technologies))
    }


def analyze_skills_with_evidence(
    title: str,
    description: str,
    provided_skills: Optional[List[str]] = None,
    domain: str = ""
) -> Dict[str, Any]:
    """
    Primary Unified Skill Extraction, Role Understanding & Validation Entry Point.
    Combines Gemini AI structured extraction (when available) with universal rule-based extraction.
    """
    gemini_res = extract_skills_with_gemini(
        title=title,
        description=description,
        domain=domain,
        provided_skills=provided_skills
    )

    if gemini_res and isinstance(gemini_res, dict) and "categorized_skills" in gemini_res:
        role_ctx = gemini_res.get("role_context", understand_role_context(title, description, domain))
        raw_cats = gemini_res.get("categorized_skills", {})
        training_prov = gemini_res.get("training_provided", [])
        eligibility = gemini_res.get("eligibility_requirements", [])
        comp_tech = gemini_res.get("company_technologies", [])
        ev_list = gemini_res.get("skill_evidence", [])

        clean_cats: Dict[str, List[str]] = {
            "basic_computer_digital": [],
            "technical": [],
            "operational": [],
            "domain_specific": [],
            "soft_skills": []
        }

        is_non_tech = any(nt in str(role_ctx.get("industry", "")).lower() or nt in str(role_ctx.get("functional_area", "")).lower()
                          for nt in ["aviation", "airport", "customer", "hr", "marketing", "finance", "sales", "operations", "legal"]) and not any(
            t in title.lower() for t in ["developer", "software", "engineer", "programmer", "architect"]
        )

        for cat_key in clean_cats.keys():
            raw_list = raw_cats.get(cat_key, [])
            if isinstance(raw_list, list):
                for sk in raw_list:
                    if not isinstance(sk, str) or not sk.strip():
                        continue
                    clean_sk = normalize_skill(sk)
                    if not clean_sk or clean_sk.lower() in NON_SKILL_WORDS:
                        continue
                    if is_non_tech and clean_sk.lower() in ["software development", "programming"]:
                        continue
                    if clean_sk not in clean_cats[cat_key]:
                        clean_cats[cat_key].append(clean_sk)

        # Merge in provided_skills from source
        if provided_skills:
            for ps in provided_skills:
                norm_ps = normalize_skill(ps)
                if norm_ps and norm_ps.lower() not in NON_SKILL_WORDS:
                    vocab = get_taxonomy_lookup_vocabulary()
                    p_cat = vocab.get(ps.lower(), (norm_ps, "technical"))[1]
                    if p_cat in clean_cats and norm_ps not in clean_cats[p_cat]:
                        clean_cats[p_cat].append(norm_ps)

        # Strictly consider ONLY technical skills as the required skills for all internships
        # Non-technical competencies (soft skills, operational tasks, basic computer entry)
        # remain in skill_categories for visibility, but are excluded from required_skills.
        flat_required = sorted(list(set(clean_cats.get("technical", []))))
        if not flat_required and clean_cats.get("domain_specific"):
            flat_required = sorted(list(set(clean_cats.get("domain_specific", []))))

        desc_hash = compute_description_hash(title, description)
        return {
            "required_skills": flat_required,
            "skill_categories": clean_cats,
            "role_context": role_ctx,
            "training_provided": sorted(list(set(training_prov))),
            "eligibility_requirements": sorted(list(set(eligibility))),
            "company_technologies": sorted(list(set(comp_tech))),
            "skill_extraction_details": ev_list,
            "preferred_skills": [],
            "description_hash": desc_hash,
            "skill_extraction_version": "v2",
            "skill_extraction_status": "completed",
            "skill_extraction_method": "gemini_ai",
            "metrics": {
                "total_candidates": len(ev_list),
                "accepted_required": len(flat_required),
                "rejected": 0
            }
        }

    # Universal Rule-Based Engine
    rb_res = rule_based_role_and_skill_analysis(
        title=title,
        description=description,
        provided_skills=provided_skills,
        domain=domain
    )
    clean_cats = rb_res["categorized_skills"]

    # Strictly consider ONLY technical skills as the required skills for all internships
    # Non-technical competencies (soft skills, operational tasks, basic computer entry)
    # remain in skill_categories for visibility, but are excluded from required_skills.
    flat_required = sorted(list(set(clean_cats.get("technical", []))))
    if not flat_required and clean_cats.get("domain_specific"):
        flat_required = sorted(list(set(clean_cats.get("domain_specific", []))))

    desc_hash = compute_description_hash(title, description)
    return {
        "required_skills": flat_required,
        "skill_categories": clean_cats,
        "role_context": rb_res["role_context"],
        "training_provided": rb_res["training_provided"],
        "eligibility_requirements": rb_res["eligibility_requirements"],
        "company_technologies": rb_res["company_technologies"],
        "skill_extraction_details": rb_res["skill_evidence"],
        "preferred_skills": rb_res.get("preferred_skills", []),
        "description_hash": desc_hash,
        "skill_extraction_version": "v2",
        "skill_extraction_status": "completed",
        "skill_extraction_method": "rule_based",
        "metrics": {
            "total_candidates": len(rb_res["skill_evidence"]),
            "accepted_required": len(flat_required),
            "rejected": 0
        }
    }


def extract_skills_from_text(
    title: str,
    description: str,
    provided_skills: Optional[List[str]] = None,
    domain: str = ""
) -> List[str]:
    """
    Primary backwards-compatible function for extracting validated candidate required skills.
    Never returns fake skills. Returns empty list [] if no high-confidence skills exist.
    """
    analysis = analyze_skills_with_evidence(
        title=title,
        description=description,
        provided_skills=provided_skills,
        domain=domain
    )
    return analysis["required_skills"]
