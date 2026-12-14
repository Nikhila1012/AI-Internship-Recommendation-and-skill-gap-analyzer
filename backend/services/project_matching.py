from services.internship_ingestion.skill_extractor import normalize_skill

def calculate_project_relevance(project_skills, missing_skills):
    project_set = {
        normalize_skill(skill)
        for skill in project_skills if str(skill).strip()
    }

    missing_set = {
        normalize_skill(skill)
        for skill in missing_skills if str(skill).strip()
    }

    covered_skills = project_set.intersection(missing_set)

    if len(missing_set) == 0:
        coverage_score = 0
    else:
        coverage_score = (
            len(covered_skills) / len(missing_set)
        ) * 100

    return {
        "coverage_score": round(coverage_score, 2),
        "covered_skills": list(covered_skills)
    }