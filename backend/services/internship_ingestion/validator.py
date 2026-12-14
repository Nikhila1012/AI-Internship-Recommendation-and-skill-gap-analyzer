from typing import Dict, Any, Tuple

def validate_internship_item(
    item: Dict[str, Any],
    min_confidence: float = 0.65
) -> Tuple[bool, str]:
    """
    Validates a normalized internship document before database insertion.
    Rejects incomplete or low-confidence listings and sanity checks required skills.
    """
    title = str(item.get("title", "")).strip()
    company = str(item.get("company", "")).strip()
    description = str(item.get("description", "")).strip()
    conf = float(item.get("internship_confidence", 0.0))
    required_skills = item.get("required_skills", [])

    if not title:
        return False, "Missing title"

    if not company:
        return False, "Missing company name"

    if len(title) < 3 or len(company) < 2:
        return False, "Title or company name too short"

    if not description or len(description) < 20:
        return False, "Description too short or missing"

    if conf < min_confidence:
        return False, f"Internship confidence score ({conf}) below required threshold ({min_confidence})"

    # Sanity check required skills list format if present
    if not isinstance(required_skills, list):
        return False, "Invalid required_skills format (must be a list)"

    return True, "Valid"
