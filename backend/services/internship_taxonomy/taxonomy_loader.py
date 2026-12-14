import os
import json
from typing import Dict, Any, List, Optional

_TAXONOMY_CACHE: Optional[Dict[str, Any]] = None

def get_config_path() -> str:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_dir, "taxonomy_config.json")

def load_taxonomy_config(force_reload: bool = False) -> Dict[str, Any]:
    global _TAXONOMY_CACHE
    if _TAXONOMY_CACHE is not None and not force_reload:
        return _TAXONOMY_CACHE

    config_path = get_config_path()
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Taxonomy configuration file not found at {config_path}")

    with open(config_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    _TAXONOMY_CACHE = data
    return data

def get_taxonomy() -> Dict[str, Any]:
    return load_taxonomy_config()

def get_taxonomy_version() -> str:
    config = load_taxonomy_config()
    return config.get("taxonomy_version", "1.0")

def get_taxonomy_domains() -> List[Dict[str, Any]]:
    config = load_taxonomy_config()
    return config.get("domains", [])

def get_domain_names() -> List[str]:
    domains = get_taxonomy_domains()
    return [d["name"] for d in domains if "name" in d]
