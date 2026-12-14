from typing import List, Dict, Any, Union, Optional
from services.skill_taxonomy import evaluate_skill_coverage
from services.internship_taxonomy.domain_matcher import evaluate_internship_domain_relevance

def calculate_skill_match(
    student_skills: List[str],
    required_skills: List[str],
    context: Dict[str, Any] = None
) -> Dict[str, Any]:
    """
    Calculates skill match and readiness score using the centralized
    generalized equivalence and competency coverage engine.

    Returns:
    - readiness_score: float (0.0 to 100.0) or 'N/A' if no validated requirements
    - matched_skills: List[str]
    - missing_skills: List[str]
    - partially_covered_skills: List[str]
    - total_required_skills: int
    - coverage_breakdown: List[Dict[str, Any]]
    """
    coverage = evaluate_skill_coverage(student_skills, required_skills, context=context)

    return {
        "readiness_score": coverage["readiness_score"],
        "matched_skills": coverage["matched_skills"],
        "missing_skills": coverage["missing_skills"],
        "partially_covered_skills": coverage.get("partially_covered_skills", []),
        "total_required_skills": coverage.get("total_required_skills", 0),
        "coverage_breakdown": coverage.get("coverage_breakdown", [])
    }


def rank_personalized_recommendations(
    student: Dict[str, Any],
    internships: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """
    Ranks internships using a transparent combination of:
    1. Selected preferred domain(s) relevance (exact matches & valid taxonomy subdomain relationships).
    2. Validated student skill coverage (computed via centralized skill equivalence engine).
    3. Competency alignment and existing recommendation signals.

    If student has preferred_domains:
    - Unrelated domains (relevance < 0.70) are excluded from personalized results.
    - Sibling/subdomain-aligned opportunities are appropriately included.
    - Rankings reflect domain priority combined with skill readiness.

    If student has NO preferred_domains:
    - Preserves general discovery behavior across all active internships.
    """
    raw_preferred = student.get("preferred_domains", [])
    preferred_domains = [str(d).strip() for d in raw_preferred if str(d).strip()] if isinstance(raw_preferred, list) else []
    student_skills = student.get("skills", [])
    if not isinstance(student_skills, list):
        student_skills = []

    recommendations: List[Dict[str, Any]] = []

    for internship in internships:
        # 1. Domain Relevance Evaluation
        domain_relevance, domain_reason, int_cls = evaluate_internship_domain_relevance(
            preferred_domains,
            internship
        )

        # When preferred domains are selected, exclude clearly unrelated domains
        if preferred_domains and domain_relevance < 0.70:
            continue

        # 2. Skill Match Evaluation (using centralized equivalence engine)
        context = {
            "domain": internship.get("domain", ""),
            "title": internship.get("title", "")
        }
        skill_res = calculate_skill_match(
            student_skills,
            internship.get("required_skills", []),
            context=context
        )

        readiness_score = skill_res["readiness_score"]
        matched_skills = skill_res["matched_skills"]
        missing_skills = skill_res["missing_skills"]
        partially_covered = skill_res.get("partially_covered_skills", [])

        # 3. Transparent Ranking Score Calculation
        if preferred_domains:
            readiness_num = readiness_score if isinstance(readiness_score, (int, float)) else 0.0
            # Weight: 50% Domain Relevance + 50% Skill Readiness
            # Ensures higher readiness score within the domain ranks higher, without distortion from raw requirement counts.
            ranking_score = round((domain_relevance * 50.0) + (readiness_num * 0.50), 2)
        else:
            # Backward-compatible general discovery ranking
            ranking_score = readiness_score if isinstance(readiness_score, (int, float)) else -1.0

        from services.internship_lifecycle import evaluate_internship_status
        status_eval = evaluate_internship_status(internship)

        display_title = internship.get("display_role_title") or internship.get("title", "")
        recommendations.append({
            "internship_id": str(internship["_id"]),
            "title": display_title,
            "company": internship.get("company", ""),
            "location": internship.get("location", ""),
            "domain": internship.get("domain", ""),
            "source": internship.get("source", {}).get("name", "ADZUNA_JOBS"),
            "application_url": internship.get("application_url", ""),
            "is_active": status_eval["is_active"],
            "application_status": status_eval["application_status"],
            "deadline": status_eval["deadline"],
            "deadline_display": status_eval["deadline_display"],
            "posted_at": internship.get("posted_at"),
            "readiness_score": readiness_score,
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "partially_covered_skills": partially_covered,
            "ranking_score": ranking_score,
            "domain_match_reason": domain_reason
        })

    # Sort primarily by ranking_score descending, then readiness_score descending,
    # followed by higher matched count and lower missing count as transparent tie-breakers
    def _sort_key(item: Dict[str, Any]):
        r_score = item.get("ranking_score")
        r_val = r_score if isinstance(r_score, (int, float)) else -1.0
        read_score = item.get("readiness_score")
        read_val = read_score if isinstance(read_score, (int, float)) else -1.0
        matched_count = len(item.get("matched_skills", []))
        missing_count = len(item.get("missing_skills", []))
        return (r_val, read_val, matched_count, -missing_count)

    recommendations.sort(key=_sort_key, reverse=True)
    return recommendations