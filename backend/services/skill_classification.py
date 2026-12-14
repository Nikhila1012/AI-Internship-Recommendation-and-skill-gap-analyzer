from typing import List, Dict, Any, Optional

from services.skill_taxonomy import (
    classify_skill as taxonomy_classify_skill,
    get_canonical_skill_name as taxonomy_get_canonical_skill_name,
    filter_project_addressable_skills as taxonomy_filter_project_addressable_skills,
    categorize_skills_for_recommendation,
    build_recommended_skills_response as taxonomy_build_recommended_skills_response
)
from services.learning_resources import get_learning_sources_for_skill


def classify_skill(skill_name: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Delegates skill classification to centralized configuration-driven taxonomy engine.
    """
    return taxonomy_classify_skill(skill_name, context=context)


def is_project_addressable(skill_name: str, context: Optional[Dict[str, Any]] = None) -> bool:
    """
    Returns True ONLY if skill taxonomy category specifies project_eligible == True.
    """
    cls = taxonomy_classify_skill(skill_name, context=context)
    return cls.get("project_eligible", False)


def classify_missing_skills(missing_skills: List[str], context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Categorizes missing skills into structured recommendation lists based on configuration rules.
    """
    return categorize_skills_for_recommendation(missing_skills, context=context)


def build_recommended_skills_response(missing_skills: List[str], context: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """
    Generates structured recommended skills list with validated learning sources where allowed.
    """
    return taxonomy_build_recommended_skills_response(missing_skills, context=context)


def get_known_learning_source(skill_name: str, context: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
    """
    Retrieves a verified learning source dictionary for a skill ONLY if permitted by category rules.
    For soft skills and eligibility requisites, returns None.
    """
    sources = get_learning_sources_for_skill(skill_name, context=context)
    if sources:
        return sources[0]
    return None


def get_canonical_skill_name(skill_name: str) -> str:
    """
    Resolves raw skill alias or variant to its canonical name defined in taxonomy.
    """
    return taxonomy_get_canonical_skill_name(skill_name)


def filter_project_addressable_skills(skills: List[str], context: Optional[Dict[str, Any]] = None) -> List[str]:
    """
    Filters a list of skills down to only those whose category has project_eligible == True.
    Prevents soft skills, operational workplace skills, and eligibility requirements from participating in project matching.
    """
    return taxonomy_filter_project_addressable_skills(skills, context=context)


__all__ = [
    "classify_skill",
    "is_project_addressable",
    "classify_missing_skills",
    "build_recommended_skills_response",
    "get_known_learning_source",
    "get_canonical_skill_name",
    "filter_project_addressable_skills",
]
