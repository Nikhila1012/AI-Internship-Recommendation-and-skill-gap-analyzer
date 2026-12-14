from typing import List, Dict, Any, Optional
from services.skill_taxonomy import (
    evaluate_skill_coverage,
    classify_skill,
    get_canonical_skill_name
)

def identify_skill_gaps(
    student_skills: List[str],
    required_skills: List[str],
    context: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Identifies skill gaps using the centralized generalized equivalence
    and competency coverage engine.
    """
    coverage = evaluate_skill_coverage(student_skills, required_skills, context=context)

    # Build classified_skills objects for the gap breakdown
    classified_skills = []
    seen = set()
    for item in coverage["coverage_breakdown"]:
        req = item["requirement"]
        if item["status"] != "FULL" and req.lower() not in seen:
            seen.add(req.lower())
            cls = classify_skill(req, context=context)
            cls_copy = dict(cls)
            cls_copy["coverage_status"] = item["status"]
            cls_copy["coverage_score"] = item["coverage_score"]
            cls_copy["coverage_reason"] = item["reason"]
            cls_copy["matched_by"] = item["matched_by"]
            cls_copy["missing_subskills"] = item["missing_subskills"]
            classified_skills.append(cls_copy)

    # Also classify any specific recommended missing subskills from partial coverage
    for rec in coverage["recommended_skills"]:
        if rec.lower() not in seen:
            seen.add(rec.lower())
            cls = classify_skill(rec, context=context)
            cls_copy = dict(cls)
            cls_copy["coverage_status"] = "PARTIAL_SUBSKILL"
            cls_copy["coverage_score"] = 0.0
            cls_copy["coverage_reason"] = f"Missing component skill recommended to achieve full competency."
            cls_copy["matched_by"] = []
            cls_copy["missing_subskills"] = [rec]
            classified_skills.append(cls_copy)

    matched_list = coverage["matched_skills"]

    return {
        "readiness_score": coverage["readiness_score"],
        "total_required_skills": coverage["total_required_skills"],
        "matched_skills": len(matched_list),
        "matched_skills_list": matched_list,
        "partially_covered_skills": coverage["partially_covered_skills"],
        "missing_skills": coverage["missing_skills"],
        "classified_skills": classified_skills,
        "recommended_skills": coverage["recommended_skills"],
        "project_addressable_missing_skills": coverage["project_addressable_missing_skills"],
        "soft_skills_to_improve": coverage["soft_skills_to_improve"],
        "operational_skills_to_improve": coverage["operational_skills_to_improve"],
        "eligibility_requirements": coverage["eligibility_requirements"],
        "coverage_breakdown": coverage["coverage_breakdown"]
    }