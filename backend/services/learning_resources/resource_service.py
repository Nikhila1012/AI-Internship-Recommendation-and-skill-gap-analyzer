import os
import json
import re
from typing import List, Dict, Any, Optional
from services.skill_taxonomy.classifier import classify_skill
from services.skill_taxonomy.normalizer import load_taxonomy_config
from .validator import validate_resource, normalize_resource_url

_RESOURCE_CATALOG_CACHE: Optional[Dict[str, Any]] = None
_RESOLVED_CACHE: Dict[str, List[Dict[str, Any]]] = {}


def load_resource_catalog() -> Dict[str, Any]:
    global _RESOURCE_CATALOG_CACHE
    if _RESOURCE_CATALOG_CACHE is not None:
        return _RESOURCE_CATALOG_CACHE

    catalog_path = os.path.join(os.path.dirname(__file__), "resource_catalog.json")
    try:
        with open(catalog_path, "r", encoding="utf-8") as f:
            _RESOURCE_CATALOG_CACHE = json.load(f)
            return _RESOURCE_CATALOG_CACHE
    except Exception as e:
        print(f"[LearningResourceService] Error loading resource catalog: {e}")
        return {"resources": {}}


def clear_resource_cache() -> None:
    """Clears both the raw catalog and resolved skill caches."""
    global _RESOURCE_CATALOG_CACHE, _RESOLVED_CACHE
    _RESOURCE_CATALOG_CACHE = None
    _RESOLVED_CACHE.clear()


def _sort_and_deduplicate_resources(sources: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Validates, deduplicates, and sorts resources according to the source priority system:
    1. Lower priority number comes first (Priority 1: Official docs, Priority 2: Curated tutorials, Priority 3+: Fallbacks).
    2. Deduplicates by normalized URL.
    """
    seen_urls = set()
    valid_list = []

    for s in sources:
        if not validate_resource(s):
            continue

        norm_url = normalize_resource_url(s.get("url", ""))
        if norm_url in seen_urls:
            continue
        seen_urls.add(norm_url)
        valid_list.append(s)

    # Sort stably by priority (default to 99 if not specified)
    valid_list.sort(key=lambda item: item.get("priority", 99))
    return valid_list


def get_learning_sources_for_skill(
    skill_name: str,
    context: Optional[Dict[str, Any]] = None
) -> List[Dict[str, Any]]:
    """
    Returns verified, prioritized learning resources for a skill based on its taxonomy classification category.

    STRICT RULES:
    1. If taxonomy classification specifies learning_source_allowed == False (e.g. soft skills, eligibility), returns [] immediately.
    2. If category is 'unknown', returns [] immediately. Never fabricates URLs or fake courses.
    3. Retrieves verified multiple learning sources from resource_catalog.json matching canonical name or aliases.
    4. Prioritizes official documentation first, followed by curated community tutorials (MDN, freeCodeCamp),
       then reliable provider fallbacks (GeeksforGeeks, W3Schools, TutorialsPoint).
    5. Deduplicates URLs and caches results for high-performance repeated queries.
    """
    if not skill_name or not str(skill_name).strip():
        return []

    raw_clean = skill_name.strip()
    cache_key = raw_clean.lower()

    if cache_key in _RESOLVED_CACHE:
        return _RESOLVED_CACHE[cache_key]

    cls = classify_skill(raw_clean, context=context)

    # RULE 1: Soft skills, eligibility criteria, and non-learning categories are forbidden from learning sources
    if not cls.get("learning_source_allowed", False):
        _RESOLVED_CACHE[cache_key] = []
        return []

    # RULE 2: Unknown requirements must never receive fabricated learning links
    if cls.get("category") == "unknown":
        _RESOLVED_CACHE[cache_key] = []
        return []

    canonical_skill = cls.get("canonical_skill", raw_clean)
    catalog = load_resource_catalog().get("resources", {})

    raw_lower = raw_clean.lower()
    can_lower = canonical_skill.lower()

    # 1. Exact match on canonical skill or raw skill name
    for key, sources in catalog.items():
        if key.lower() == can_lower or key.lower() == raw_lower:
            resolved = _sort_and_deduplicate_resources(sources)
            _RESOLVED_CACHE[cache_key] = resolved
            return resolved

    # 2. Check taxonomy config aliases for canonical mapping
    taxonomy_cfg = load_taxonomy_config()
    skills_map = taxonomy_cfg.get("skills", {})
    for mapped_skill, data in skills_map.items():
        aliases = [a.lower() for a in data.get("aliases", [])]
        if can_lower in aliases or raw_lower in aliases or mapped_skill.lower() == can_lower:
            for cat_key, sources in catalog.items():
                if cat_key.lower() == mapped_skill.lower():
                    resolved = _sort_and_deduplicate_resources(sources)
                    _RESOLVED_CACHE[cache_key] = resolved
                    return resolved

    # 3. Direct catalog lookup with word-boundary match for multi-word canonicals (>=4 chars)
    for key, sources in catalog.items():
        if len(key) >= 4 and (re.search(rf"\b{re.escape(key.lower())}\b", raw_lower) or re.search(rf"\b{re.escape(key.lower())}\b", can_lower)):
            resolved = _sort_and_deduplicate_resources(sources)
            _RESOLVED_CACHE[cache_key] = resolved
            return resolved

    # No verified resource catalog entry exists for this skill - safe empty return without fabrication
    _RESOLVED_CACHE[cache_key] = []
    return []
