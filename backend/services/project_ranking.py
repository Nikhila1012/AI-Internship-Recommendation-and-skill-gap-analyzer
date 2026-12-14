from services.internship_ingestion.skill_extractor import normalize_skill

def calculate_project_score(
    coverage_score,
    project_domain,
    internship_domain,
    project_skills,
    student_skills,
    project_difficulty
):

    # 1. Skill-gap coverage
    skill_gap_component = coverage_score * 0.50

    # 2. Domain relevance
    if project_domain.lower().strip() == internship_domain.lower().strip():
        domain_score = 100
    else:
        domain_score = 0

    domain_component = domain_score * 0.25

    # 3. Existing skill compatibility
    project_skills_set = {
        normalize_skill(skill)
        for skill in project_skills if str(skill).strip()
    }

    student_skills_set = {
        normalize_skill(skill)
        for skill in student_skills if str(skill).strip()
    }

    existing_skill_matches = (
        project_skills_set.intersection(student_skills_set)
    )

    if len(project_skills_set) == 0:
        compatibility_score = 0
    else:
        compatibility_score = (
            len(existing_skill_matches)
            / len(project_skills_set)
        ) * 100

    compatibility_component = compatibility_score * 0.15

    # 4. Difficulty suitability
    difficulty = project_difficulty.lower().strip()

    if difficulty == "beginner":
        difficulty_score = 100
    elif difficulty == "intermediate":
        difficulty_score = 80
    elif difficulty == "advanced":
        difficulty_score = 60
    else:
        difficulty_score = 50

    difficulty_component = difficulty_score * 0.10

    final_score = (
        skill_gap_component
        + domain_component
        + compatibility_component
        + difficulty_component
    )

    return {
        "final_score": round(final_score, 2),
        "skill_gap_score": round(coverage_score, 2),
        "domain_score": domain_score,
        "compatibility_score": round(
            compatibility_score, 2
        ),
        "difficulty_score": difficulty_score
    }