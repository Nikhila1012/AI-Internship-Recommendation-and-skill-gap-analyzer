import os
import json
import re
from typing import List, Dict, Set, Tuple, Any, Optional, Union

from .normalizer import (
    get_canonical_skill_name,
    clean_skill_string,
    load_taxonomy_config
)
from .classifier import classify_skill


def get_direct_equivalences() -> List[Set[str]]:
    """
    Returns list of equivalence sets defined in taxonomy_config.json.
    """
    config = load_taxonomy_config()
    raw_equivs = config.get("direct_equivalences", [])
    equiv_sets = []
    for pair in raw_equivs:
        s = {get_canonical_skill_name(item) for item in pair if str(item).strip()}
        if len(s) >= 2:
            equiv_sets.append(s)
    return equiv_sets


def are_skills_directly_equivalent(skill_a: str, skill_b: str) -> bool:
    """
    Checks if two skill strings resolve to the exact same canonical skill
    or belong to the same explicit direct equivalence set.
    """
    can_a = get_canonical_skill_name(skill_a)
    can_b = get_canonical_skill_name(skill_b)

    if not can_a or not can_b:
        return False

    if can_a.lower() == can_b.lower():
        return True

    for eq_set in get_direct_equivalences():
        if can_a in eq_set and can_b in eq_set:
            return True

    return False


def get_non_interchangeable_rules() -> List[Dict[str, Any]]:
    """
    Returns non-interchangeable rules defined in taxonomy_config.json.
    """
    config = load_taxonomy_config()
    return config.get("non_interchangeable_rules", [])


def check_non_interchangeable_conflict(
    requirement: str,
    student_canonical_set: Set[str]
) -> Optional[str]:
    """
    Checks if student only possesses sibling/related technologies that must NOT
    be treated as satisfying the requirement. Returns human-readable explanation if so.
    """
    can_req = get_canonical_skill_name(requirement)
    rules = get_non_interchangeable_rules()

    for rule in rules:
        group_skills = [get_canonical_skill_name(s) for s in rule.get("skills", [])]
        if can_req in group_skills:
            # Check if student has other skills in this group, but NOT the required skill
            student_group_skills = [s for s in group_skills if s in student_canonical_set and s != can_req]
            if student_group_skills and can_req not in student_canonical_set:
                reason = rule.get(
                    "reason",
                    f"'{can_req}' requires distinct expertise and is not satisfied by related tool(s): {', '.join(student_group_skills)}."
                )
                return reason
    return None


def evaluate_competency_coverage(
    competency_name: str,
    student_canonical_set: Set[str],
    broad_competencies_cfg: Dict[str, Any]
) -> Optional[Dict[str, Any]]:
    """
    Evaluates whether a broad competency is fully or partially covered by component skills.
    Returns coverage dict or None if not a recognized broad competency.
    """
    can_comp = get_canonical_skill_name(competency_name)
    if can_comp not in broad_competencies_cfg:
        return None

    comp_cfg = broad_competencies_cfg[can_comp]
    full_rules = comp_cfg.get("full_rules", [])
    partial_rules = comp_cfg.get("partial_rules", [])

    # Helper to check if a single item is satisfied (either directly or as nested competency)
    def is_item_satisfied(item_name: str) -> Tuple[bool, List[str]]:
        can_item = get_canonical_skill_name(item_name)
        if can_item in student_canonical_set:
            return True, [can_item]
        # Check direct equivalences
        for eq_set in get_direct_equivalences():
            if can_item in eq_set:
                matches = [s for s in eq_set if s in student_canonical_set]
                if matches:
                    return True, matches
        # Check nested broad competency (e.g. Frontend Development within Full Stack Development)
        if can_item != can_comp and can_item in broad_competencies_cfg:
            nested_res = evaluate_competency_coverage(can_item, student_canonical_set, broad_competencies_cfg)
            if nested_res and nested_res["status"] == "FULL":
                return True, nested_res["matched_by"]
        return False, []

    # 1. Check Full Coverage Rules
    for rule in full_rules:
        # Rule with requires_all
        if "requires_all" in rule:
            all_reqs = rule["requires_all"]
            all_matched = True
            matched_items = []
            for item in all_reqs:
                sat, matched_sub = is_item_satisfied(item)
                if not sat:
                    all_matched = False
                    break
                matched_items.extend(matched_sub)
            if all_matched:
                unique_matched = list(dict.fromkeys(matched_items))
                return {
                    "status": "FULL",
                    "coverage_score": 1.0,
                    "reason": f"Broad competency '{can_comp}' fully satisfied by component technologies: {', '.join(unique_matched)}.",
                    "matched_by": unique_matched,
                    "missing_subskills": []
                }

        # Rule with requires_any
        if "requires_any" in rule:
            for item in rule["requires_any"]:
                sat, matched_sub = is_item_satisfied(item)
                if sat:
                    unique_matched = list(dict.fromkeys(matched_sub))
                    return {
                        "status": "FULL",
                        "coverage_score": 1.0,
                        "reason": f"Broad competency '{can_comp}' fully satisfied by framework/tool: {', '.join(unique_matched)}.",
                        "matched_by": unique_matched,
                        "missing_subskills": []
                    }

    # 2. Check Partial Coverage Rules
    for rule in partial_rules:
        matched_items = []
        is_partial_match = False

        if "requires_all" in rule:
            all_reqs = rule["requires_all"]
            all_matched = True
            for item in all_reqs:
                sat, matched_sub = is_item_satisfied(item)
                if not sat:
                    all_matched = False
                    break
                matched_items.extend(matched_sub)
            if all_matched:
                is_partial_match = True

        elif "requires_any" in rule:
            for item in rule["requires_any"]:
                sat, matched_sub = is_item_satisfied(item)
                if sat:
                    is_partial_match = True
                    matched_items.extend(matched_sub)

        if is_partial_match:
            unique_matched = list(dict.fromkeys(matched_items))
            missing_sub = rule.get("missing_subskills", [])
            # Filter out any subskill student already has
            genuine_missing_sub = [
                s for s in missing_sub
                if get_canonical_skill_name(s) not in student_canonical_set
            ]
            return {
                "status": "PARTIAL",
                "coverage_score": rule.get("score", 0.5),
                "reason": rule.get(
                    "reason",
                    f"Broad competency '{can_comp}' partially covered by: {', '.join(unique_matched)}."
                ),
                "matched_by": unique_matched,
                "missing_subskills": genuine_missing_sub if genuine_missing_sub else missing_sub
            }

    # 3. No component match
    return {
        "status": "MISSING",
        "coverage_score": 0.0,
        "reason": f"No component technologies or evidence found for broad competency '{can_comp}'.",
        "matched_by": [],
        "missing_subskills": comp_cfg.get("component_skills", [can_comp])
    }


def evaluate_skill_coverage(
    student_skills: List[str],
    required_skills: List[str],
    context: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Generalized Skill Equivalence & Skill-Gap Analysis Engine.

    Evaluates requirement coverage across exact matches, canonical aliases,
    direct equivalences, broad competency aggregations, partial coverage, and
    non-interchangeable boundaries.

    Returns:
    - readiness_score: float (0.0 to 100.0) or 'N/A' if 0 validated requirements
    - total_required_skills: int
    - total_student_skills: int
    - matched_skills: List[str] (canonical names of fully covered requirements)
    - partially_covered_skills: List[str] (canonical names of partially covered requirements)
    - missing_skills: List[str] (canonical names of missing requirements and missing subskills)
    - coverage_breakdown: List[Dict[str, Any]] (detailed per-requirement evaluation)
    - recommended_skills: List[str] (canonical skills to recommend)
    - project_addressable_missing_skills: List[str] (only technical/domain project-eligible skills)
    - soft_skills_to_improve: List[str]
    - operational_skills_to_improve: List[str]
    - eligibility_requirements: List[str]
    """
    config = load_taxonomy_config()
    broad_competencies_cfg = config.get("broad_competencies", {})

    # 1. Normalize student skills
    student_canonical_set: Set[str] = set()
    for s in student_skills:
        clean_s = clean_skill_string(s)
        if clean_s:
            student_canonical_set.add(get_canonical_skill_name(clean_s))

    # Also map direct equivalences into student_canonical_set for transparent lookups
    equiv_sets = get_direct_equivalences()
    for eq_set in equiv_sets:
        if student_canonical_set.intersection(eq_set):
            student_canonical_set.update(eq_set)

    # 2. Normalize and filter required skills (deduplicating synonyms within requirements)
    validated_req_map: Dict[str, str] = {}  # canonical -> raw
    eligibility_requirements: List[str] = []

    for raw in required_skills:
        clean_r = clean_skill_string(raw)
        if not clean_r:
            continue

        cls = classify_skill(clean_r, context=context)
        can_name = cls.get("canonical_skill", clean_r)

        if cls.get("category") == "eligibility_non_skill":
            if can_name not in eligibility_requirements:
                eligibility_requirements.append(can_name)
        else:
            # Avoid duplicate requirement entries caused by aliases (e.g. ['React', 'React.js'])
            if can_name not in validated_req_map:
                validated_req_map[can_name] = clean_r

    # 3. Evaluate Coverage for Each Validated Requirement
    coverage_breakdown: List[Dict[str, Any]] = []
    matched_skills: List[str] = []
    partially_covered_skills: List[str] = []
    missing_skills: List[str] = []
    recommended_skills_set: List[str] = []

    for can_req, raw_req in validated_req_map.items():
        cls = classify_skill(can_req, context=context)
        cat = cls.get("category", "unknown")
        proj_eligible = cls.get("project_eligible", False)
        learning_allowed = cls.get("learning_source_allowed", False)
        rec_allowed = cls.get("recommended_skill", True)

        # Case A: Exact or Direct Equivalence Match
        if can_req in student_canonical_set:
            coverage_breakdown.append({
                "requirement": can_req,
                "raw_requirement": raw_req,
                "status": "FULL",
                "coverage_score": 1.0,
                "reason": f"Exact match: student profile confirms validated skill '{can_req}'.",
                "matched_by": [can_req],
                "missing_subskills": [],
                "category": cat,
                "project_eligible": proj_eligible,
                "learning_source_allowed": learning_allowed
            })
            matched_skills.append(can_req)
            continue

        # Case B: Broad Competency Evaluation
        if can_req in broad_competencies_cfg:
            comp_eval = evaluate_competency_coverage(can_req, student_canonical_set, broad_competencies_cfg)
            if comp_eval and comp_eval["status"] == "FULL":
                coverage_breakdown.append({
                    "requirement": can_req,
                    "raw_requirement": raw_req,
                    "status": "FULL",
                    "coverage_score": 1.0,
                    "reason": comp_eval["reason"],
                    "matched_by": comp_eval["matched_by"],
                    "missing_subskills": [],
                    "category": cat,
                    "project_eligible": proj_eligible,
                    "learning_source_allowed": learning_allowed
                })
                matched_skills.append(can_req)
                continue

            elif comp_eval and comp_eval["status"] == "PARTIAL":
                coverage_breakdown.append({
                    "requirement": can_req,
                    "raw_requirement": raw_req,
                    "status": "PARTIAL",
                    "coverage_score": comp_eval["coverage_score"],
                    "reason": comp_eval["reason"],
                    "matched_by": comp_eval["matched_by"],
                    "missing_subskills": comp_eval["missing_subskills"],
                    "category": cat,
                    "project_eligible": proj_eligible,
                    "learning_source_allowed": learning_allowed
                })
                partially_covered_skills.append(can_req)

                # For recommendations: recommend specific missing subskills rather than broad competency
                for sub in comp_eval["missing_subskills"]:
                    can_sub = get_canonical_skill_name(sub)
                    if can_sub not in student_canonical_set and can_sub not in recommended_skills_set:
                        recommended_skills_set.append(can_sub)
                continue

        # Case C: Check Non-Interchangeable Boundary
        non_interchangeable_reason = check_non_interchangeable_conflict(can_req, student_canonical_set)
        if non_interchangeable_reason:
            coverage_breakdown.append({
                "requirement": can_req,
                "raw_requirement": raw_req,
                "status": "MISSING",
                "coverage_score": 0.0,
                "reason": non_interchangeable_reason,
                "matched_by": [],
                "missing_subskills": [can_req],
                "category": cat,
                "project_eligible": proj_eligible,
                "learning_source_allowed": learning_allowed
            })
            missing_skills.append(can_req)
            if rec_allowed and can_req not in recommended_skills_set:
                recommended_skills_set.append(can_req)
            continue

        # Case D: Missing / Unverified Requirement
        is_unknown = (cls.get("classification_source") == "unknown" or cat == "unknown")
        status_label = "UNVERIFIED_MISSING" if is_unknown else "MISSING"
        reason_text = (
            f"Unverified requirement '{can_req}' has no matching evidence in student profile."
            if is_unknown
            else f"Requirement '{can_req}' is missing from student profile."
        )

        coverage_breakdown.append({
            "requirement": can_req,
            "raw_requirement": raw_req,
            "status": status_label,
            "coverage_score": 0.0,
            "reason": reason_text,
            "matched_by": [],
            "missing_subskills": [can_req],
            "category": cat,
            "project_eligible": proj_eligible,
            "learning_source_allowed": learning_allowed
        })
        missing_skills.append(can_req)
        if rec_allowed and can_req not in recommended_skills_set:
            recommended_skills_set.append(can_req)

    # 4. Calculate Readiness Score
    total_validated = len(validated_req_map)
    if total_validated == 0:
        readiness_score: Union[float, str] = "N/A"
    else:
        total_score = sum(item["coverage_score"] for item in coverage_breakdown)
        readiness_score = round((total_score / total_validated) * 100, 2)

    # 5. Segment Recommended Skills by Category Permissions
    project_addressable = []
    soft_skills = []
    operational_skills = []

    for r_skill in recommended_skills_set:
        cls_r = classify_skill(r_skill, context=context)
        r_cat = cls_r.get("category")
        if cls_r.get("project_eligible", False):
            project_addressable.append(r_skill)
        elif r_cat == "soft_skill":
            soft_skills.append(r_skill)
        elif r_cat == "operational_workplace":
            operational_skills.append(r_skill)
        else:
            if cls_r.get("project_eligible", False):
                project_addressable.append(r_skill)
            else:
                operational_skills.append(r_skill)

    # All missing skills (canonical missing + partially covered broad competencies)
    all_gaps = list(dict.fromkeys(missing_skills + partially_covered_skills))

    return {
        "readiness_score": readiness_score,
        "total_required_skills": total_validated,
        "total_student_skills": len(student_canonical_set),
        "matched_skills": matched_skills,
        "partially_covered_skills": partially_covered_skills,
        "missing_skills": all_gaps,
        "coverage_breakdown": coverage_breakdown,
        "recommended_skills": recommended_skills_set,
        "project_addressable_missing_skills": project_addressable,
        "soft_skills_to_improve": soft_skills,
        "operational_skills_to_improve": operational_skills,
        "eligibility_requirements": eligibility_requirements
    }
