import re
from typing import Dict, Any, List, Optional, Tuple, Set
from .taxonomy_loader import get_taxonomy, get_taxonomy_domains
from .taxonomy_classifier import classify_internship_taxonomy

# Centralized alias map normalizing common student domain selections to canonical taxonomy nodes
DOMAIN_ALIASES: Dict[str, str] = {
    # AI / ML
    "ai/ml": "Machine Learning",
    "ai / ml": "Machine Learning",
    "aiml": "Machine Learning",
    "ai": "Machine Learning",
    "ml": "Machine Learning",
    "artificial intelligence": "Machine Learning",
    "machine learning": "Machine Learning",
    "artificial intelligence & machine learning": "Machine Learning",
    "ai & machine learning": "Machine Learning",
    "ai & data science": "AI & Data Science",
    # Data
    "data science": "Data Science",
    "data analytics": "Data Analytics",
    "data science & analytics": "Data Science",
    "big data": "Data Analytics",
    # Web & Software
    "web development": "Web Development",
    "web dev": "Web Development",
    "web": "Web Development",
    "frontend": "Frontend Development",
    "frontend development": "Frontend Development",
    "front-end": "Frontend Development",
    "front-end development": "Frontend Development",
    "backend": "Backend Development",
    "backend development": "Backend Development",
    "back-end": "Backend Development",
    "back-end development": "Backend Development",
    "backend engineering": "Backend Development",
    "full stack": "Full Stack Development",
    "full stack development": "Full Stack Development",
    "fullstack": "Full Stack Development",
    "fullstack development": "Full Stack Development",
    "software development": "Software Development",
    "software engineering": "Software Development",
    # Mobile
    "mobile development": "Mobile Development",
    "mobile dev": "Mobile Development",
    "mobile app development": "Mobile Development",
    "android": "Mobile Development",
    "android development": "Mobile Development",
    "ios": "Mobile Development",
    "ios development": "Mobile Development",
    # Cloud & DevOps
    "cloud computing": "Cloud Engineering",
    "cloud engineering": "Cloud Engineering",
    "cloud": "Cloud Engineering",
    "cloud & devops": "Cloud & DevOps",
    "devops": "DevOps & SRE",
    "devops & sre": "DevOps & SRE",
    "sre": "DevOps & SRE",
    "cybersecurity": "Cybersecurity",
    "cyber security": "Cybersecurity",
    "information security": "Cybersecurity",
    "info sec": "Cybersecurity",
    # Design
    "ui/ux": "UI/UX & Product Design",
    "ui/ux design": "UI/UX & Product Design",
    "ui ux": "UI/UX & Product Design",
    "ui/ux & product design": "UI/UX & Product Design",
    "graphic design": "Graphic Design & Motion",
    # Marketing & Business
    "digital marketing": "Digital Marketing & SEO",
    "digital marketing & seo": "Digital Marketing & SEO",
    "finance": "Financial Analysis",
    "financial analysis": "Financial Analysis",
    "investment banking": "Investment Banking & FinTech",
    "human resources": "Recruitment & Talent Acquisition",
    "hr": "Recruitment & Talent Acquisition",
    "sales": "Inside Sales & Lead Generation",
    "customer success": "Customer Success & Support"
}

_TAXONOMY_INDEX: Optional[Dict[str, Any]] = None

def get_taxonomy_index() -> Dict[str, Any]:
    """
    Builds or returns a cached multi-indexed representation of the hierarchical taxonomy.
    Maps lowercase names/aliases of domains, subdomains, and role families.
    """
    global _TAXONOMY_INDEX
    if _TAXONOMY_INDEX is not None:
        return _TAXONOMY_INDEX

    tax = get_taxonomy()
    domains_list = tax.get("domains", [])

    role_families_by_name: Dict[str, Dict[str, Any]] = {}
    subdomains_by_name: Dict[str, Dict[str, Any]] = {}
    domains_by_name: Dict[str, Dict[str, Any]] = {}

    for d in domains_list:
        d_name = d["name"]
        domains_by_name[d_name.lower()] = {
            "name": d_name,
            "type": "domain",
            "parent_domain": d_name,
            "subdomains": [s["name"] for s in d.get("subdomains", [])]
        }

        for s in d.get("subdomains", []):
            s_name = s["name"]
            rf_names = [rf["name"] for rf in s.get("role_families", [])]
            subdomains_by_name[s_name.lower()] = {
                "name": s_name,
                "type": "subdomain",
                "parent_domain": d_name,
                "role_families": rf_names
            }

            for rf in s.get("role_families", []):
                rf_name = rf["name"]
                siblings = [r for r in rf_names if r.lower() != rf_name.lower()]
                role_families_by_name[rf_name.lower()] = {
                    "name": rf_name,
                    "type": "role_family",
                    "subdomain": s_name,
                    "parent_domain": d_name,
                    "related_role_families": rf_names,
                    "keywords": rf.get("keywords", []),
                    "synonyms": rf.get("synonyms", []),
                    "skills": rf.get("skills", [])
                }

    _TAXONOMY_INDEX = {
        "role_families": role_families_by_name,
        "subdomains": subdomains_by_name,
        "domains": domains_by_name
    }
    return _TAXONOMY_INDEX


def get_selectable_domain_options() -> List[Dict[str, Any]]:
    """
    Dynamically generates the complete, categorized list of selectable career domains
    from the central taxonomy config for frontend selection.
    Includes role families, key subdomains, and top-level domains.
    """
    tax = get_taxonomy()
    options: List[Dict[str, Any]] = []
    seen: Set[str] = set()

    # Curated priority ordering for common student domains
    priority_order = [
        "Web Development", "Frontend Development", "Backend Development",
        "Full Stack Development", "Mobile Development", "Machine Learning",
        "Data Science", "Data Analytics", "Cybersecurity",
        "Cloud Engineering", "DevOps & SRE", "UI/UX & Product Design"
    ]

    for d in tax.get("domains", []):
        d_name = d["name"]
        for s in d.get("subdomains", []):
            s_name = s["name"]
            for rf in s.get("role_families", []):
                rf_name = rf["name"]
                if rf_name.lower() in seen:
                    continue
                seen.add(rf_name.lower())

                # Display label enhancement for common industry acronyms
                display_label = rf_name
                if rf_name == "Machine Learning":
                    display_label = "AI/ML (Machine Learning)"
                elif rf_name == "Cloud Engineering":
                    display_label = "Cloud Computing (Cloud Engineering)"
                elif rf_name == "DevOps & SRE":
                    display_label = "DevOps (DevOps & SRE)"

                options.append({
                    "id": rf_name.lower().replace(" ", "-").replace("&", "and").replace("/", "-"),
                    "name": rf_name,
                    "display_name": display_label,
                    "category": s_name,
                    "parent_domain": d_name,
                    "type": "role_family"
                })

    # Sort options: priority items first, then alphabetical by name
    def sort_key(opt: Dict[str, Any]):
        name = opt["name"]
        if name in priority_order:
            return (0, priority_order.index(name))
        return (1, name)

    options.sort(key=sort_key)
    return options


def resolve_domain_node(domain_str: str) -> Optional[Dict[str, Any]]:
    """
    Resolves any domain/subdomain/alias query string into its canonical taxonomy node.
    """
    if not domain_str or not domain_str.strip():
        return None

    clean = domain_str.strip().lower()
    index = get_taxonomy_index()

    # 1. Check alias dictionary
    if clean in DOMAIN_ALIASES:
        canonical_name = DOMAIN_ALIASES[clean]
        clean = canonical_name.lower()

    # 2. Check role families
    if clean in index["role_families"]:
        return index["role_families"][clean]

    # 3. Check subdomains
    if clean in index["subdomains"]:
        sub_info = index["subdomains"][clean]
        return {
            "name": sub_info["name"],
            "type": "subdomain",
            "subdomain": sub_info["name"],
            "parent_domain": sub_info["domain"],
            "related_role_families": sub_info["role_families"]
        }

    # 4. Check top-level domains
    if clean in index["domains"]:
        dom_info = index["domains"][clean]
        return {
            "name": dom_info["name"],
            "type": "domain",
            "subdomain": None,
            "parent_domain": dom_info["name"],
            "related_role_families": []
        }

    # 5. Fuzzy / substring match in role families
    for rf_key, rf_info in index["role_families"].items():
        if clean in rf_key or rf_key in clean:
            return rf_info

    # 6. Fallback generic node
    return {
        "name": domain_str.strip(),
        "type": "custom",
        "subdomain": None,
        "parent_domain": domain_str.strip(),
        "related_role_families": []
    }


def evaluate_internship_domain_relevance(
    preferred_domains: List[str],
    internship: Dict[str, Any]
) -> Tuple[float, str, Dict[str, Any]]:
    """
    Evaluates how relevant an internship is to a student's preferred domains.

    Returns:
    - relevance_score: float (0.0 to 1.0)
    - match_reason: human-readable explanation
    - classification: Dict containing primary_domain, subdomain, role_family
    """
    # If student has not selected preferred domains, preserve general discovery
    if not preferred_domains:
        return 1.0, "General discovery active (no preferred domain filter)", {}

    title = str(internship.get("title", "")).strip()
    description = str(internship.get("description", "")).strip()
    required_skills = internship.get("required_skills", [])
    raw_domain = str(internship.get("domain", "")).strip()

    # Obtain or compute hierarchical taxonomy classification
    classified_primary = internship.get("primary_domain")
    classified_subdomain = internship.get("subdomain")
    classified_rf = internship.get("role_family")

    if not classified_primary or not classified_rf:
        cls = classify_internship_taxonomy(
            title=title,
            description=description,
            provided_skills=required_skills,
            source_domain=raw_domain
        )
        classified_primary = cls["primary_domain"]
        classified_subdomain = cls["subdomain"]
        classified_rf = cls["role_family"]
        secondary_domains = cls.get("secondary_domains", [])
    else:
        secondary_domains = internship.get("secondary_domains", [])

    int_classification = {
        "primary_domain": classified_primary,
        "subdomain": classified_subdomain,
        "role_family": classified_rf,
        "raw_domain": raw_domain
    }

    # Normalize raw domain as well
    resolved_raw = resolve_domain_node(raw_domain)

    best_score = 0.0
    best_reason = f"Unrelated to selected domains: {', '.join(preferred_domains)}"

    for pref in preferred_domains:
        if not pref or not pref.strip():
            continue

        node = resolve_domain_node(pref)
        if not node:
            continue

        node_name = node["name"]
        node_type = node.get("type", "role_family")
        node_subdomain = node.get("subdomain")
        node_parent_domain = node.get("parent_domain")
        related_rfs = [r.lower() for r in node.get("related_role_families", [])]

        score = 0.0
        reason = ""

        # Case 1: Direct match on Role Family or Raw Domain or Title Role
        title_lower = title.lower()
        node_name_lower = node_name.lower()

        is_direct_rf = (
            classified_rf and classified_rf.lower() == node_name_lower
        )
        is_direct_raw = (
            resolved_raw and resolved_raw["name"].lower() == node_name_lower
        ) or (node_name_lower in raw_domain.lower())

        is_title_match = (
            re.search(r'\b' + re.escape(node_name_lower) + r'\b', title_lower) is not None
            or any(kw.lower() in title_lower for kw in node.get("keywords", []) if len(kw) > 3)
        )

        if is_direct_rf or is_direct_raw or is_title_match:
            score = 1.0
            reason = f"Direct match with preferred domain '{node_name}'"

        # Case 2: Subdomain / Sibling Role Family relationship (e.g. Web Dev -> Frontend or Backend)
        elif node_subdomain and classified_subdomain and classified_subdomain.lower() == node_subdomain.lower():
            score = 0.85
            reason = f"Taxonomy subdomain relationship: '{classified_rf or raw_domain}' aligned under '{node_subdomain}'"

        elif classified_rf and classified_rf.lower() in related_rfs:
            score = 0.85
            reason = f"Taxonomy sibling relationship: '{classified_rf}' aligned with '{node_name}'"

        elif resolved_raw and resolved_raw.get("subdomain") and node_subdomain and resolved_raw["subdomain"].lower() == node_subdomain.lower():
            score = 0.85
            reason = f"Taxonomy subdomain relationship: raw domain '{raw_domain}' aligned under '{node_subdomain}'"

        # Case 3: If user selected a Subdomain directly (e.g. "Software Development")
        elif node_type == "subdomain" and (
            (classified_subdomain and classified_subdomain.lower() == node_name_lower) or
            (resolved_raw and resolved_raw.get("subdomain", "").lower() == node_name_lower)
        ):
            score = 1.0
            reason = f"Direct match with preferred subdomain '{node_name}'"

        # Case 4: If user selected a Top-Level Domain (e.g. "Computer Science & IT")
        elif node_type == "domain" and (
            (classified_primary and classified_primary.lower() == node_name_lower) or
            (node_name_lower in [sd.lower() for sd in secondary_domains]) or
            (resolved_raw and resolved_raw.get("parent_domain", "").lower() == node_name_lower)
        ):
            score = 1.0
            reason = f"Direct match with preferred parent domain '{node_name}'"

        # Case 5: Broad parent domain alignment (same broad field like CS, but different specialized subdomain)
        elif node_parent_domain and classified_primary and classified_primary.lower() == node_parent_domain.lower():
            # If student specifically wanted e.g. Web Development, a pure hardware/cloud role only gets weak domain signal (0.35)
            score = 0.35
            reason = f"Broad parent domain alignment under '{node_parent_domain}'"

        if score > best_score:
            best_score = score
            best_reason = reason

    return best_score, best_reason, int_classification
