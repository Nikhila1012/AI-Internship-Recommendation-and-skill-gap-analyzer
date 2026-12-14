import os
import json
import re
from typing import Dict, Any, Optional

_TAXONOMY_CONFIG_CACHE: Optional[Dict[str, Any]] = None

def load_taxonomy_config() -> Dict[str, Any]:
    global _TAXONOMY_CONFIG_CACHE
    if _TAXONOMY_CONFIG_CACHE is not None:
        return _TAXONOMY_CONFIG_CACHE

    config_path = os.path.join(os.path.dirname(__file__), "taxonomy_config.json")
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            _TAXONOMY_CONFIG_CACHE = json.load(f)
            return _TAXONOMY_CONFIG_CACHE
    except Exception as e:
        print(f"[SkillTaxonomyNormalizer] Error loading taxonomy config: {e}")
        return {"categories": {}, "skills": {}, "patterns": [], "unknown_fallback": {}}


def reload_taxonomy_config() -> Dict[str, Any]:
    global _TAXONOMY_CONFIG_CACHE
    _TAXONOMY_CONFIG_CACHE = None
    return load_taxonomy_config()


def clean_skill_string(raw_skill: str) -> str:
    """
    Cleans raw skill text: trims whitespace, normalizes spaces, strips quotes and unnecessary punctuation.
    """
    if not raw_skill:
        return ""
    clean = str(raw_skill).strip()
    clean = re.sub(r'[\"\']', '', clean)
    clean = re.sub(r'\s+', ' ', clean)
    return clean.strip()


def get_canonical_skill_name(raw_skill: str) -> str:
    """
    Normalizes any raw skill string into its canonical representation defined in taxonomy_config.json.
    If no alias match exists, returns the cleaned title-cased skill string.
    """
    cleaned = clean_skill_string(raw_skill)
    if not cleaned:
        return ""

    lower_skill = cleaned.lower()
    config = load_taxonomy_config()
    skills_map = config.get("skills", {})

    # 1. Exact match with canonical skill name (case insensitive)
    for canonical_name in skills_map:
        if canonical_name.lower() == lower_skill:
            return canonical_name

    # 2. Exact match with skill aliases (prioritizing longer aliases first)
    all_alias_pairs = []
    for canonical_name, data in skills_map.items():
        for alias in data.get("aliases", []):
            all_alias_pairs.append((alias.lower(), canonical_name))
    
    all_alias_pairs.sort(key=lambda x: len(x[0]), reverse=True)

    for alias_lower, canonical_name in all_alias_pairs:
        if alias_lower == lower_skill:
            return canonical_name

    # 3. Whole-word boundary / substring alias match (longest first)
    for alias_lower, canonical_name in all_alias_pairs:
        if len(alias_lower) >= 3:
            pattern = rf"(?:\b|^){re.escape(alias_lower)}(?:\b|$)"
            if re.search(pattern, lower_skill):
                return canonical_name

    # 4. Direct equivalences check
    for pair in config.get("direct_equivalences", []):
        if len(pair) == 2:
            a, b = pair[0], pair[1]
            if lower_skill == a.lower():
                return a
            if lower_skill == b.lower():
                return a

    # Fallback to cleaned title-cased skill
    return cleaned.title()
