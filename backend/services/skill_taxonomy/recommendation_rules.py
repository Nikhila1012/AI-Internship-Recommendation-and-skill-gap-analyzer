from typing import List, Dict, Any, Optional
from .classifier import classify_skill
from .normalizer import load_taxonomy_config

def get_category_rules(category_key: str) -> Dict[str, Any]:
    """
    Returns the recommendation behavior rules for a specific taxonomy category.
    """
    config = load_taxonomy_config()
    categories = config.get("categories", {})
    if category_key in categories:
        return categories[category_key]
    return {
        "project_eligible": False,
        "learning_source_allowed": False,
        "recommended_skill": True
    }


def filter_project_addressable_skills(
    skills: List[str],
    context: Optional[Dict[str, Any]] = None
) -> List[str]:
    """
    Filters a list of skills down to only those whose category has project_eligible == True.
    Prevents soft skills, operational workplace skills, and eligibility requirements from participating in project matching.
    """
    project_addressable = []
    seen = set()

    for s in skills:
        cls = classify_skill(s, context=context)
        if cls.get("project_eligible", False):
            canonical = cls.get("canonical_skill", s)
            if canonical.lower() not in seen:
                seen.add(canonical.lower())
                project_addressable.append(canonical)

    return project_addressable


def categorize_skills_for_recommendation(
    missing_skills: List[str],
    context: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Categorizes missing skills into structured recommendation output:
    - missing_skills (all missing skills preserved)
    - classified_skills (list of detailed classification objects)
    - recommended_skills (skills with recommended_skill == True)
    - project_addressable_missing_skills (skills with project_eligible == True)
    - soft_skills_to_improve
    - operational_skills_to_improve
    - eligibility_requirements
    """
    classified_list = []
    project_addressable = []
    soft_skills = []
    operational_skills = []
    eligibility_reqs = []
    recommended_skills = []

    seen = set()

    for raw in missing_skills:
        if not str(raw).strip():
            continue
        cls = classify_skill(raw, context=context)
        classified_list.append(cls)

        canonical = cls.get("canonical_skill", raw)
        can_lower = canonical.lower()

        if can_lower in seen:
            continue
        seen.add(can_lower)

        cat = cls.get("category")
        if cat == "eligibility_non_skill" or not cls.get("recommended_skill", True):
            eligibility_reqs.append(canonical)
            continue

        if cls.get("recommended_skill", True):
            recommended_skills.append(canonical)

        if cat in ["technical_project_addressable", "domain_project_addressable"] or cls.get("project_eligible", False):
            project_addressable.append(canonical)
        elif cat == "soft_skill":
            soft_skills.append(canonical)
        elif cat == "operational_workplace":
            operational_skills.append(canonical)
        else:
            # Unknown skill
            if cls.get("project_eligible", False):
                project_addressable.append(canonical)
            else:
                operational_skills.append(canonical)

    genuine_missing_skills = [
        s for s in missing_skills
        if classify_skill(s, context=context).get("category") != "eligibility_non_skill"
    ]

    return {
        "missing_skills": genuine_missing_skills,
        "classified_skills": classified_list,
        "recommended_skills": recommended_skills,
        "project_addressable_missing_skills": project_addressable,
        "soft_skills_to_improve": soft_skills,
        "operational_skills_to_improve": operational_skills,
        "eligibility_requirements": eligibility_reqs
    }


def build_recommended_skills_response(
    missing_skills: List[str],
    context: Optional[Dict[str, Any]] = None
) -> List[Dict[str, Any]]:
    """
    Builds structured recommended_skills list for frontend API responses according to taxonomy permissions:
    [
      {
        "skill": "MongoDB",
        "category": "technical_project_addressable",
        "learning_source_allowed": true,
        "learning_sources": [...],
        "project_eligible": true
      },
      ...
    ]
    """
    from services.learning_resources import get_learning_sources_for_skill

    recommended_items = []
    seen = set()

    for raw in missing_skills:
        if not str(raw).strip():
            continue
        cls = classify_skill(raw, context=context)
        canonical = cls.get("canonical_skill", raw)
        can_lower = canonical.lower()

        # Eligibility criteria and non-recommended items are never recommended
        if cls.get("category") == "eligibility_non_skill" or not cls.get("recommended_skill", True):
            continue

        if can_lower in seen:
            continue
        seen.add(can_lower)

        learning_allowed = cls.get("learning_source_allowed", False)
        sources = []
        if learning_allowed:
            sources = get_learning_sources_for_skill(canonical, context=context)

        recommended_items.append({
            "skill": canonical,
            "category": cls.get("category", "unknown"),
            "learning_source_allowed": learning_allowed,
            "learning_sources": sources,
            "project_eligible": cls.get("project_eligible", False)
        })

    return recommended_items
