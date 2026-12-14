import re
from typing import Tuple, Dict, Any

# Positive Title Keywords
TITLE_INTERN_KEYWORDS = [
    r'\bintern\b', r'\binternship\b', r'\btrainee\b', r'\bapprentice\b',
    r'\bstudent\b', r'\bsummer intern\b', r'\bco-op\b', r'\bcoop\b', r'\bgraduate intern\b',
    r'\bworking student\b', r'\bwerksstudent\b', r'\bpraktikant\b'
]

# Negative Senior/Full-time Signals
NEGATIVE_TITLE_KEYWORDS = [
    r'\bsenior\b', r'\blead\b', r'\bprincipal\b', r'\bdirector\b',
    r'\bvp\b', r'\bhead of\b', r'\bmanager\b', r'\barchitect\b', r'\bstaff\b'
]

# Employment Type Positives
EMPLOYMENT_TYPES = ["internship", "intern", "trainee", "temporary", "contract", "co-op", "apprentice"]

# Domain Keyword Map
DOMAIN_RULES: Dict[str, list] = {
    "Machine Learning": ["machine learning", "ml engineer", "deep learning", "tensorflow", "pytorch", "scikit-learn", "computer vision", "neural networks"],
    "Artificial Intelligence": ["artificial intelligence", "ai intern", "llm", "generative ai", "rag", "langchain", "prompt engineering"],
    "Data Science": ["data science", "data scientist", "predictive modeling", "statistical modeling"],
    "Data Analytics": ["data analyst", "business analyst", "powerbi", "tableau", "sql analyst", "data analytics"],
    "Full Stack Development": ["full stack", "fullstack", "react node", "django react", "mern", "mean stack"],
    "Frontend Development": ["frontend", "front-end", "react", "vue", "angular", "ui developer", "next.js", "web-entwickler"],
    "Backend Development": ["backend", "back-end", "python backend", "java developer", "node.js developer", "fastapi", "django", "express", "spring boot"],
    "Mobile Development": ["mobile", "flutter", "react native", "android", "ios", "swift", "kotlin"],
    "Cybersecurity": ["cybersecurity", "security", "soc analyst", "penetration testing", "infosec", "network security", "wireshark"],
    "Cloud Computing": ["cloud", "aws", "azure", "gcp", "cloud engineer", "serverless"],
    "DevOps": ["devops", "ci/cd", "docker", "kubernetes", "terraform", "site reliability", "ansible"],
    "UI/UX": ["ui/ux", "user experience", "user interface", "figma", "product design"]
}

def classify_internship(
    title: str,
    description: str,
    job_type: str = "",
    min_threshold: float = 0.65
) -> Tuple[bool, float]:
    """
    Multi-signal classification to determine if a job listing is an internship.
    Returns (is_internship, confidence_score).
    """
    title_lower = title.lower() if title else ""
    desc_lower = description.lower() if description else ""
    job_type_lower = job_type.lower() if job_type else ""

    score = 0.0

    # 1. Title Signals (Weight: 0.70 for explicit intern title)
    has_title_intern = any(re.search(pat, title_lower) for pat in TITLE_INTERN_KEYWORDS)
    if has_title_intern:
        score += 0.70

    # 2. Job Type Signal (Weight: 0.35)
    if any(t in job_type_lower for t in EMPLOYMENT_TYPES):
        score += 0.35

    # 3. Description Signals (Weight: 0.20 - 0.30)
    desc_intern_matches = len(re.findall(r'\b(intern|internship|trainee|undergraduate|student|apprentice|praktikant)\b', desc_lower))
    if desc_intern_matches >= 3:
        score += 0.25
    elif desc_intern_matches >= 1:
        score += 0.15

    # 4. Penalty for Senior / Management titles if "intern" is not explicitly in title (Weight: -0.50)
    has_negative_title = any(re.search(pat, title_lower) for pat in NEGATIVE_TITLE_KEYWORDS)
    if has_negative_title and not has_title_intern:
        score -= 0.50

    confidence = round(max(0.0, min(1.0, score)), 2)
    is_internship = confidence >= min_threshold

    return is_internship, confidence

def classify_domain(title: str, description: str, source_domain: str = "") -> Tuple[str, float]:
    """
    Classify internship into standard tech domain using keyword rules.
    """
    if source_domain and source_domain.strip().lower() not in ["other", "general", "software", "tech"]:
        src_clean = source_domain.strip().title()
        for dom in DOMAIN_RULES.keys():
            if dom.lower() in src_clean.lower():
                return dom, 0.95
        return src_clean, 0.85

    combined_text = f"{title} {description}".lower()

    best_domain = "Software Engineering"
    max_matches = 0

    for domain_name, keywords in DOMAIN_RULES.items():
        matches = sum(1 for kw in keywords if re.search(r'\b' + re.escape(kw) + r'\b', combined_text))
        if matches > max_matches:
            max_matches = matches
            best_domain = domain_name

    confidence = 0.90 if max_matches >= 2 else (0.75 if max_matches == 1 else 0.50)
    return best_domain, confidence
