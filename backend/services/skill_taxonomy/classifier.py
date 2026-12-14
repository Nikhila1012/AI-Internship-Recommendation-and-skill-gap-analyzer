import re
from typing import Dict, Any, Optional
from .normalizer import clean_skill_string, get_canonical_skill_name, load_taxonomy_config

def classify_skill(skill_name: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Centralized Configuration-Driven Skill Taxonomy Classifier.
    Transforms any raw skill into a structured classification result containing:
    - raw_skill
    - canonical_skill
    - category
    - project_eligible
    - learning_source_allowed
    - recommended_skill
    - classification_confidence
    - classification_source
    """
    raw_clean = clean_skill_string(skill_name)
    if not raw_clean:
        return {
            "skill": "",
            "canonical_skill": "",
            "category": "eligibility_non_skill",
            "project_eligible": False,
            "learning_source_allowed": False,
            "recommended_skill": False,
            "classification_confidence": 1.0,
            "classification_source": "empty_input"
        }

    config = load_taxonomy_config()
    categories_cfg = config.get("categories", {})
    skills_map = config.get("skills", {})
    patterns_list = config.get("patterns", [])
    unknown_fallback = config.get("unknown_fallback", {
        "category": "unknown",
        "project_eligible": False,
        "learning_source_allowed": False,
        "recommended_skill": True,
        "classification_confidence": 0.40,
        "classification_source": "unknown"
    })

    lower_raw = raw_clean.lower()
    canonical_skill = get_canonical_skill_name(raw_clean)
    lower_canonical = canonical_skill.lower()

    # 1. Exact Match in Taxonomy Config
    if canonical_skill in skills_map:
        cat_key = skills_map[canonical_skill].get("category")
        cat_rules = categories_cfg.get(cat_key, {})
        return {
            "skill": raw_clean,
            "canonical_skill": canonical_skill,
            "category": cat_key,
            "project_eligible": cat_rules.get("project_eligible", False),
            "learning_source_allowed": cat_rules.get("learning_source_allowed", False),
            "recommended_skill": cat_rules.get("recommended_skill", True),
            "classification_confidence": 1.0,
            "classification_source": "taxonomy_exact"
        }

    # 2. Alias Match in Taxonomy Config
    for c_name, data in skills_map.items():
        aliases = [a.lower() for a in data.get("aliases", [])]
        if lower_raw in aliases or lower_canonical in aliases:
            cat_key = data.get("category")
            cat_rules = categories_cfg.get(cat_key, {})
            return {
                "skill": raw_clean,
                "canonical_skill": c_name,
                "category": cat_key,
                "project_eligible": cat_rules.get("project_eligible", False),
                "learning_source_allowed": cat_rules.get("learning_source_allowed", False),
                "recommended_skill": cat_rules.get("recommended_skill", True),
                "classification_confidence": 0.95,
                "classification_source": "taxonomy_alias"
            }

    # 3. Regex Pattern Match in Taxonomy Config
    for pat_item in patterns_list:
        pattern = pat_item.get("pattern", "")
        cat_key = pat_item.get("category", "")
        if pattern and re.search(pattern, lower_raw):
            cat_rules = categories_cfg.get(cat_key, {})
            return {
                "skill": raw_clean,
                "canonical_skill": canonical_skill,
                "category": cat_key,
                "project_eligible": cat_rules.get("project_eligible", False),
                "learning_source_allowed": cat_rules.get("learning_source_allowed", False),
                "recommended_skill": cat_rules.get("recommended_skill", True),
                "classification_confidence": 0.80,
                "classification_source": "taxonomy_pattern"
            }

    # 4. Safe Unknown Fallback
    # For any requirement not matching known taxonomy config:
    # - Preserved in the Skill Gap as a genuine validated requirement
    # - NOT automatically assumed technical or project-addressable (project_eligible: False)
    # - NOT automatically attached to unverified learning sources (learning_source_allowed: False)
    # - Projects NOT generated until reliably classified in taxonomy
    # - Status and confidence recorded for transparency
    return {
        "skill": raw_clean,
        "canonical_skill": canonical_skill,
        "category": unknown_fallback.get("category", "unknown"),
        "project_eligible": unknown_fallback.get("project_eligible", False),
        "learning_source_allowed": unknown_fallback.get("learning_source_allowed", False),
        "recommended_skill": unknown_fallback.get("recommended_skill", True),
        "classification_confidence": unknown_fallback.get("classification_confidence", 0.40),
        "classification_source": unknown_fallback.get("classification_source", "unknown")
    }
