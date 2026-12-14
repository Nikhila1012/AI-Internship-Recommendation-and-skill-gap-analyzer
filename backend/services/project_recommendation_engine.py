import os
from typing import List, Dict, Any
from database.mongodb import projects_collection
from services.skill_gap import identify_skill_gaps
from services.project_matching import calculate_project_relevance
from services.project_ranking import calculate_project_score
from services.internship_ingestion.skill_extractor import normalize_skill
from services.dynamic_project_generator import generate_dynamic_projects
from services.internship_taxonomy.role_normalizer import derive_display_role_title
from services.skill_classification import is_project_addressable
from services.project_deduplication import deduplicate_and_diversify_projects

DYNAMIC_PROJECT_COVERAGE_THRESHOLD = float(os.getenv("DYNAMIC_PROJECT_COVERAGE_THRESHOLD", "0.70"))

def get_project_recommendations_for_internship(
    student_skills: List[str],
    internship: Dict[str, Any],
    student: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Unified, Context-Aware Project Recommendation Engine with Multi-Factor Deduplication.

    Flow:
    1. Calculate canonical skill gap (missing_skills & project_addressable_missing_skills).
    2. Match MongoDB projects ONLY against project_addressable_missing_skills.
    3. Score and rank matching projects using strict formula (50% coverage, 25% domain, 15% compatibility, 10% difficulty).
    4. Check if top project coverage meets threshold (>= 70%) for project-addressable gaps.
    5. If coverage is insufficient, generate dynamic AI projects ONLY for uncovered project-addressable skills.
    6. Apply reusable multi-factor deduplication and diversity selection across all candidates.
    7. Return ranked, distinct, complementary portfolio projects with real-world problem statements and deliverables.
    """
    required_skills = internship.get("required_skills", [])
    raw_title = internship.get("title", "")
    description = internship.get("description", "")

    display_role_title = internship.get("display_role_title") or derive_display_role_title(
        title=raw_title,
        description=description,
        required_skills=required_skills
    )

    # 1. Canonical Skill Gap Calculation
    context = {"domain": internship.get("domain", ""), "title": raw_title}
    skill_gap = identify_skill_gaps(student_skills, required_skills, context=context)

    missing_skills = skill_gap.get("missing_skills", [])
    project_addressable_missing = skill_gap.get("project_addressable_missing_skills", [])
    soft_skills_to_improve = skill_gap.get("soft_skills_to_improve", [])
    operational_skills_to_improve = skill_gap.get("operational_skills_to_improve", [])
    eligibility_requirements = skill_gap.get("eligibility_requirements", [])
    matched_skills_list = skill_gap.get("matched_skills_list", [])

    # If no project-addressable skills are missing, no projects should be recommended
    if not project_addressable_missing:
        return {
            "student_name": student.get("name", "Student"),
            "internship_id": str(internship.get("_id", "")),
            "internship_title": raw_title,
            "display_role_title": display_role_title,
            "company": internship.get("company", ""),
            "required_skills": required_skills,
            "matched_skills": matched_skills_list,
            "missing_skills": missing_skills,
            "project_addressable_missing_skills": [],
            "soft_skills_to_improve": soft_skills_to_improve,
            "operational_skills_to_improve": operational_skills_to_improve,
            "eligibility_requirements": eligibility_requirements,
            "recommended_projects": [],
            "overall_gap_coverage": 100.0,
            "diversity_note": ""
        }

    missing_norm_set = set(normalize_skill(s) for s in project_addressable_missing if s.strip())

    # 2. Search MongoDB projects collection for matching projects
    db_projects = list(projects_collection.find())
    scored_projects = []
    all_covered_skills = set()

    for proj in db_projects:
        # Filter project skills to project-addressable ones
        proj_skills = [s for s in proj.get("skills", []) if is_project_addressable(s)]

        relevance = calculate_project_relevance(
            proj_skills,
            project_addressable_missing
        )

        if relevance["coverage_score"] > 0:
            ranking = calculate_project_score(
                relevance["coverage_score"],
                proj.get("domain", ""),
                internship.get("domain", ""),
                proj_skills,
                student_skills,
                proj.get("difficulty", "")
            )

            raw_type = str(proj.get("project_type", "curated")).strip().lower()
            proj_type = "ai_generated" if raw_type == "ai_generated" else "curated"

            rec_reason = proj.get("recommendation_reason")
            if not rec_reason:
                rec_reason = f"Recommended to bridge your technical skill gap in {', '.join(relevance['covered_skills'])} for the {display_role_title} role."

            prob_stmt = proj.get("problem_statement") or proj.get("objective") or proj.get("description", "")
            key_feats = proj.get("key_features")
            if not key_feats:
                key_feats = [
                    f"Core practical implementation using {', '.join(proj_skills[:3])}",
                    "End-to-end integration and automated test suite",
                    "Production-ready modular architecture and deployment scripts"
                ]

            scored_projects.append({
                "project_id": str(proj["_id"]),
                "title": proj.get("title", ""),
                "problem_statement": prob_stmt,
                "description": proj.get("description", ""),
                "key_features": key_feats,
                "domain": proj.get("domain", ""),
                "difficulty": proj.get("difficulty", "Intermediate"),
                "technologies": proj.get("technologies", proj_skills),
                "skills": proj_skills,
                "project_type": proj_type,
                "estimated_duration": proj.get("estimated_duration", "2 - 3 weeks"),
                "coverage_score": relevance["coverage_score"],
                "covered_skills": relevance["covered_skills"],
                "final_score": ranking["final_score"],
                "domain_score": ranking["domain_score"],
                "compatibility_score": ranking["compatibility_score"],
                "difficulty_score": ranking["difficulty_score"],
                "recommendation_reason": rec_reason
            })
            for sk in relevance["covered_skills"]:
                all_covered_skills.add(normalize_skill(sk))

    # 3. Evaluate coverage ratio of project-addressable missing skills
    covered_intersection = all_covered_skills.intersection(missing_norm_set)
    coverage_ratio = (len(covered_intersection) / len(missing_norm_set)) if missing_norm_set else 1.0

    # 4. Dynamic AI Generation if coverage ratio < threshold (70%)
    if coverage_ratio < DYNAMIC_PROJECT_COVERAGE_THRESHOLD:
        uncovered_skills = [s for s in project_addressable_missing if normalize_skill(s) not in all_covered_skills]

        if uncovered_skills:
            ai_generated_projects = generate_dynamic_projects(
                internship_title=raw_title,
                domain=internship.get("domain", "Computer Science & IT"),
                description=description,
                required_skills=required_skills,
                student_skills=student_skills,
                missing_skills=uncovered_skills
            )

            for proj in ai_generated_projects:
                proj_skills = [s for s in proj.get("skills", []) if is_project_addressable(s)]

                relevance = calculate_project_relevance(
                    proj_skills,
                    project_addressable_missing
                )

                if relevance["coverage_score"] > 0:
                    ranking = calculate_project_score(
                        relevance["coverage_score"],
                        proj.get("domain", ""),
                        internship.get("domain", ""),
                        proj_skills,
                        student_skills,
                        proj.get("difficulty", "")
                    )

                    rec_reason = proj.get("recommendation_reason")
                    if not rec_reason:
                        rec_reason = f"AI-designed project to target your missing skills ({', '.join(relevance['covered_skills'])}) for {display_role_title}."

                    prob_stmt = proj.get("problem_statement") or proj.get("description", "")
                    key_feats = proj.get("key_features") or [
                        f"Targeted deliverable covering {', '.join(relevance['covered_skills'])}",
                        "Practical architecture with deployment-ready configuration",
                        "Comprehensive test assertions and validation pipeline"
                    ]

                    scored_projects.append({
                        "project_id": str(proj.get("_id", "ai_generated")),
                        "title": proj.get("title", ""),
                        "problem_statement": prob_stmt,
                        "description": proj.get("description", ""),
                        "key_features": key_feats,
                        "domain": proj.get("domain", ""),
                        "difficulty": proj.get("difficulty", "Intermediate"),
                        "technologies": proj.get("technologies", proj_skills),
                        "skills": proj_skills,
                        "project_type": "ai_generated",
                        "estimated_duration": proj.get("estimated_duration", "2 - 3 weeks"),
                        "coverage_score": relevance["coverage_score"],
                        "covered_skills": relevance["covered_skills"],
                        "final_score": ranking["final_score"],
                        "domain_score": ranking["domain_score"],
                        "compatibility_score": ranking["compatibility_score"],
                        "difficulty_score": ranking["difficulty_score"],
                        "recommendation_reason": rec_reason
                    })

    # 5. Multi-Factor Deduplication and Diversity Selection
    top_projects = deduplicate_and_diversify_projects(
        candidate_projects=scored_projects,
        missing_skills=project_addressable_missing,
        max_projects=5,
        similarity_threshold=0.65
    )

    top_covered = set()
    for p in top_projects:
        for sk in p.get("covered_skills", []):
            top_covered.add(normalize_skill(sk))

    overall_coverage = round((len(top_covered.intersection(missing_norm_set)) / len(missing_norm_set)) * 100, 2) if missing_norm_set else 100.0

    diversity_note = ""
    if len(top_projects) < 5 and len(top_projects) > 0:
        diversity_note = f"Showing {len(top_projects)} distinct high-impact projects that specifically target your verified technical skill gaps without duplicate or redundant assignments."

    return {
        "student_name": student.get("name", "Student"),
        "internship_id": str(internship.get("_id", "")),
        "internship_title": raw_title,
        "display_role_title": display_role_title,
        "company": internship.get("company", ""),
        "required_skills": required_skills,
        "matched_skills": matched_skills_list,
        "missing_skills": missing_skills,
        "project_addressable_missing_skills": project_addressable_missing,
        "soft_skills_to_improve": soft_skills_to_improve,
        "operational_skills_to_improve": operational_skills_to_improve,
        "eligibility_requirements": eligibility_requirements,
        "recommended_projects": top_projects,
        "overall_gap_coverage": overall_coverage,
        "diversity_note": diversity_note
    }
