import re
from typing import Dict, Any, List, Optional, Tuple
from .taxonomy_loader import get_taxonomy_domains, get_taxonomy_version

GENERIC_TITLE_PATTERNS = [
    r'^\s*intern\s*$', r'^\s*internship\s*$', r'^\s*trainee\s*$',
    r'^\s*apprentice\s*$', r'^\s*student\s*$', r'^\s*co-op\s*$', r'^\s*coop\s*$',
    r'^\s*graduate intern\s*$', r'^\s*summer intern\s*$', r'^\s*praktikant\s*$'
]

ROLE_SPECIFIC_KEYWORDS = [
    "developer", "engineer", "analyst", "scientist", "manager", "designer",
    "architect", "specialist", "consultant", "coordinator", "technician",
    "officer", "administrator", "researcher", "executive", "auditor",
    "accountant", "writer", "editor", "lead", "associate", "recruiter"
]

def assess_title_quality(title: str) -> str:
    if not title or not title.strip():
        return "UNCLEAR"

    t_lower = title.strip().lower()
    if any(re.match(pat, t_lower) for pat in GENERIC_TITLE_PATTERNS):
        return "GENERIC"

    if any(kw in t_lower for kw in ROLE_SPECIFIC_KEYWORDS):
        return "ROLE_SPECIFIC"

    if len(title.split()) <= 1:
        return "GENERIC"

    return "ROLE_SPECIFIC"

def classify_internship_taxonomy(
    title: str,
    description: str,
    provided_skills: Optional[List[str]] = None,
    source_domain: str = ""
) -> Dict[str, Any]:
    """
    Hierarchical taxonomy-based classification engine.
    Converts title + description + skills into domain, subdomain, role_family, multi-domain signals,
    title_quality, confidence, and taxonomy_version.
    Preserves exact source title without overwriting.
    """
    version = get_taxonomy_version()
    title_quality = assess_title_quality(title)

    text_to_search = f"{title} {description}".lower()
    if provided_skills:
        text_to_search += " " + " ".join(provided_skills).lower()

    domains = get_taxonomy_domains()

    domain_scores: Dict[str, Tuple[float, Optional[str], Optional[str], Optional[str]]] = {}

    for dom in domains:
        dom_name = dom["name"]
        dom_score = 0.0
        best_sub = None
        best_rf = None
        best_role = None

        if source_domain and source_domain.lower() in dom_name.lower():
            dom_score += 1.5

        for sub in dom.get("subdomains", []):
            sub_name = sub["name"]
            for rf in sub.get("role_families", []):
                rf_name = rf["name"]
                keywords = rf.get("keywords", [])
                synonyms = rf.get("synonyms", [])

                matches = 0
                for kw in keywords:
                    if re.search(r'\b' + re.escape(kw.lower()) + r'\b', text_to_search):
                        matches += 1.0
                        if title and kw.lower() in title.lower():
                            matches += 2.0  # Extra weight for title match

                for syn in synonyms:
                    if re.search(r'\b' + re.escape(syn.lower()) + r'\b', text_to_search):
                        matches += 1.5

                if matches > 0:
                    score = matches
                    if score > dom_score:
                        dom_score = score
                        best_sub = sub_name
                        best_rf = rf_name
                        best_role = rf_name

        if dom_score > 0:
            domain_scores[dom_name] = (dom_score, best_sub, best_rf, best_role)

    if not domain_scores:
        # Check for unknown / emerging role terms in title
        inferred_role = title if title and title_quality == "ROLE_SPECIFIC" else "Emerging Specialist"
        return {
            "primary_domain": "Other / Emerging",
            "secondary_domains": [],
            "subdomain": "Emerging Technologies & Deep Tech",
            "role_family": "Quantum & Frontier Tech",
            "role": inferred_role,
            "title_quality": title_quality,
            "classification_confidence": 0.60,
            "taxonomy_version": version
        }

    sorted_domains = sorted(domain_scores.items(), key=lambda x: x[1][0], reverse=True)
    primary_dom_name, (top_score, top_sub, top_rf, top_role) = sorted_domains[0]

    secondary_domains = []
    for dom_name, (score, _, _, _) in sorted_domains[1:]:
        if score >= top_score * 0.5 and dom_name != primary_dom_name and dom_name != "Other / Emerging":
            secondary_domains.append(dom_name)

    # Calculate confidence based on top score and title quality
    if top_score >= 3.0 or (title_quality == "ROLE_SPECIFIC" and top_score >= 2.0):
        confidence = 0.95
    elif top_score >= 1.5:
        confidence = 0.85
    else:
        confidence = 0.70

    return {
        "primary_domain": primary_dom_name,
        "secondary_domains": secondary_domains,
        "subdomain": top_sub or "General",
        "role_family": top_rf or "General",
        "role": top_role or primary_dom_name,
        "title_quality": title_quality,
        "classification_confidence": confidence,
        "taxonomy_version": version
    }
