import re
from typing import Dict, Any

_INVALID_DOMAINS = {"example.com", "placeholder", "localhost", "test.com", "fake.com"}

def validate_resource(resource: Dict[str, Any]) -> bool:
    """
    Validates a learning resource dictionary object.
    Rejects invalid, missing, malformed, or placeholder resource URLs.
    """
    if not isinstance(resource, dict):
        return False

    title = str(resource.get("title", "")).strip()
    url = str(resource.get("url", "")).strip()
    platform = str(resource.get("platform", "")).strip()

    if not title or not url or not platform:
        return False

    # Must start with http:// or https://
    if not (url.startswith("http://") or url.startswith("https://")):
        return False

    # Check for placeholder or dummy URLs
    url_lower = url.lower()
    for inv in _INVALID_DOMAINS:
        if inv in url_lower:
            return False

    return True

def normalize_resource_url(url: str) -> str:
    """
    Normalizes a resource URL for deduplication.
    Removes trailing slashes and handles case insensitivity.
    """
    url_clean = str(url).strip()
    return re.sub(r"/+$", "", url_clean.lower())
