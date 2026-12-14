import re
from typing import Dict

SKILL_CANONICAL_MAP: Dict[str, str] = {
    "react.js": "React",
    "react js": "React",
    "reactjs": "React",
    "node.js": "Node.js",
    "node js": "Node.js",
    "nodejs": "Node.js",
    "vue.js": "Vue.js",
    "vue js": "Vue.js",
    "vuejs": "Vue.js",
    "next.js": "Next.js",
    "next js": "Next.js",
    "nextjs": "Next.js",
    "express.js": "Express.js",
    "express js": "Express.js",
    "expressjs": "Express.js",
    "mongo db": "MongoDB",
    "mongodb": "MongoDB",
    "power bi": "PowerBI",
    "powerbi": "PowerBI",
    "ui ux": "UI/UX",
    "ui/ux": "UI/UX",
    "ml": "Machine Learning",
    "ai": "Artificial Intelligence",
    "nlp": "Natural Language Processing",
    "cv": "Computer Vision",
    "aws": "AWS",
    "gcp": "GCP",
    "rest api": "REST API",
    "restful api": "REST API"
}

def normalize_role_name(raw_name: str) -> str:
    if not raw_name:
        return "General Intern"
    clean = raw_name.strip()
    return clean.title()

def normalize_domain_name(raw_domain: str) -> str:
    if not raw_domain:
        return "Computer Science & IT"
    clean = raw_domain.strip().title()
    return clean

def normalize_skill_canonical(raw_skill: str) -> str:
    if not raw_skill:
        return ""
    clean = raw_skill.strip().lower()
    if clean in SKILL_CANONICAL_MAP:
        return SKILL_CANONICAL_MAP[clean]
    return raw_skill.strip().title()

GENERIC_TITLES = {
    "intern", "internship", "apprentice", "trainee", "graduate trainee",
    "student intern", "student", "co-op", "coop", "graduate intern",
    "summer intern", "praktikant"
}

EVIDENCE_ROLE_MAP = [
    (r'\b(baggage handling|ilhbs|baggage system|baggage)\b', "Baggage Handling System"),
    (r'\b(machine learning|deep learning|tensorflow|pytorch|ml)\b', "Machine Learning"),
    (r'\b(data science|data analyst|data analytics|pandas|tableau|power bi)\b', "Data Science & Analytics"),
    (r'\b(financial analysis|financial modeling|investment|finance|accounting)\b', "Finance & Investment"),
    (r'\b(software development|software engineer|backend|frontend|full stack|web developer|fastapi|django|react|node)\b', "Software Development"),
    (r'\b(cybersecurity|network security|information security|penetration testing)\b', "Cybersecurity"),
    (r'\b(cloud|devops|aws|azure|docker|kubernetes)\b', "Cloud & DevOps"),
    (r'\b(mobile development|android|ios|flutter|react native)\b', "Mobile Development"),
    (r'\b(ui/ux|user experience|user interface|figma|graphic design)\b', "UI/UX Design"),
    (r'\b(digital marketing|seo|social media|content marketing)\b', "Digital Marketing"),
    (r'\b(human resources|hr|recruiting|talent acquisition)\b', "Human Resources")
]

def derive_display_role_title(
    title: str,
    description: str = "",
    required_skills: list = None,
    tax_result: dict = None
) -> str:
    """
    Derives display_role_title without overwriting original title.
    - If title is specific, returns title as-is.
    - If title is generic (e.g., Apprentice, Intern), checks description/skills for strong evidence.
    - If sufficient evidence exists, generates derived title (e.g., 'Baggage Handling System Apprentice').
    - If evidence is insufficient, returns original title. Never guesses.
    """
    if not title or not title.strip():
        return "Intern"

    clean_title = title.strip()
    lower_title = clean_title.lower()

    # If title is not generic, return as-is
    is_generic = lower_title in GENERIC_TITLES or any(lower_title == g for g in GENERIC_TITLES)
    if not is_generic and len(clean_title.split()) > 1:
        # Check if title is just "Student Intern" or similar generic multi-word
        if lower_title not in GENERIC_TITLES:
            return clean_title

    # Search description, required skills, and taxonomy for evidence
    search_text = f"{clean_title} {description} "
    if required_skills:
        search_text += " ".join(required_skills)
    search_text = search_text.lower()

    derived_prefix = None
    for pattern, prefix in EVIDENCE_ROLE_MAP:
        if re.search(pattern, search_text):
            derived_prefix = prefix
            break

    if derived_prefix:
        # Combine prefix with generic title if appropriate (e.g. "Baggage Handling System Apprentice", "Finance & Investment Intern")
        if lower_title in ["apprentice", "trainee", "graduate trainee"]:
            generic_suffix = clean_title.title()
        else:
            generic_suffix = "Intern"
        return f"{derived_prefix} {generic_suffix}"

    # If no specific evidence, return original title
    return clean_title

