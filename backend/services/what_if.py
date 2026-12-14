from typing import List, Dict, Any, Union
from services.skill_taxonomy import evaluate_skill_coverage

def calculate_what_if_readiness(
    student_skills: List[str],
    required_skills: List[str],
    additional_skills: List[str],
    context: Dict[str, Any] = None
) -> Dict[str, Any]:
    """
    Calculates simulated readiness and skill-gap delta when student acquires additional skills.
    Uses the centralized generalized equivalence and competency coverage engine.
    """
    current_eval = evaluate_skill_coverage(student_skills, required_skills, context=context)
    combined_skills = list(student_skills) + list(additional_skills)
    simulated_eval = evaluate_skill_coverage(combined_skills, required_skills, context=context)

    # If no validated requirements exist, readiness is "N/A"
    if current_eval["total_required_skills"] == 0:
        return {
            "current_readiness": "N/A",
            "simulated_readiness": "N/A",
            "improvement": 0.0,
            "newly_matched_skills": [],
            "remaining_missing_skills": []
        }

    curr_score = current_eval["readiness_score"]
    sim_score = simulated_eval["readiness_score"]

    curr_val = curr_score if isinstance(curr_score, (int, float)) else 0.0
    sim_val = sim_score if isinstance(sim_score, (int, float)) else 0.0
    improvement = round(sim_val - curr_val, 2)

    # Newly matched: requirements whose coverage improved or became fully covered
    curr_matched_set = set(current_eval["matched_skills"])
    sim_matched_set = set(simulated_eval["matched_skills"])
    newly_matched = list(sim_matched_set - curr_matched_set)

    # Also detect partial coverage improvements
    curr_part_set = set(current_eval["partially_covered_skills"])
    sim_part_set = set(simulated_eval["partially_covered_skills"])
    newly_partial = list(sim_part_set - curr_part_set)
    for p in newly_partial:
        if p not in newly_matched:
            newly_matched.append(p)

    return {
        "current_readiness": curr_score,
        "simulated_readiness": sim_score,
        "improvement": improvement,
        "newly_matched_skills": newly_matched,
        "remaining_missing_skills": simulated_eval["missing_skills"]
    }