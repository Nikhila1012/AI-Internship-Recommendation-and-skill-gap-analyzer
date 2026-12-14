from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, HTTPException, UploadFile, File, Depends
from pydantic import BaseModel
from bson import ObjectId

from database.mongodb import (
    student_profiles_collection,
    internships_collection,
    projects_collection,
    users_collection
)
from services.recommendation import calculate_skill_match, rank_personalized_recommendations
from services.skill_gap import identify_skill_gaps
from services.project_matching import calculate_project_relevance
from services.project_ranking import calculate_project_score
from services.project_recommendation_engine import get_project_recommendations_for_internship
from services.what_if import calculate_what_if_readiness
from services.gemini_service import analyze_resume_file
from services.auth_service import get_current_user, is_profile_complete

router = APIRouter(
    prefix="/student-profiles",
    tags=["Student Profiles"]
)


# -------------------------
# Education
# -------------------------

class Education(BaseModel):
    degree: str
    branch: str
    college: str
    graduation_year: int


# -------------------------
# Project
# -------------------------

class Project(BaseModel):
    title: str
    description: str
    technologies: list[str]
    project_url: Optional[str] = ""


# -------------------------
# Certification
# -------------------------

class Certification(BaseModel):
    name: str
    issuing_organization: Optional[str] = ""
    year: Optional[int] = 2025


# -------------------------
# Experience
# -------------------------

class Experience(BaseModel):
    role: str
    company: str
    duration: str
    description: str
    technologies: list[str]


# -------------------------
# Student Profile
# -------------------------

class StudentProfile(BaseModel):
    name: str
    email: str
    phone: str

    date_of_birth: Optional[str] = ""
    gender: Optional[str] = ""

    city: Optional[str] = ""
    state: Optional[str] = ""
    country: Optional[str] = ""

    linkedin_url: Optional[str] = ""
    github_url: Optional[str] = ""
    portfolio_url: Optional[str] = ""

    career_interests: Optional[list[str]] = []
    preferred_domains: Optional[list[str]] = []
    preferred_internship_type: Optional[str] = ""
    preferred_internship_location: Optional[str] = ""

    education: list[Education] = []
    skills: list[str] = []
    projects: list[Project] = []
    certifications: list[Certification] = []
    experience: list[Experience] = []



def _resolve_profile_id(profile_id: str, current_user: Optional[dict]) -> str:
    """Helper to resolve 'me' or validate user profile ownership."""
    if profile_id == "me":
        if not current_user or "profile_id" not in current_user:
            raise HTTPException(status_code=401, detail="Authentication required.")
        return str(current_user["profile_id"])

    if current_user and current_user.get("role") != "admin":
        user_profile_id = str(current_user.get("profile_id", ""))
        if user_profile_id and profile_id != user_profile_id:
            raise HTTPException(status_code=403, detail="Forbidden. You cannot access another student's profile.")

    return profile_id


# -------------------------
# AUTHENTICATED MY PROFILE ENDPOINTS
# -------------------------

@router.get("/me")
def get_my_student_profile(current_user: dict = Depends(get_current_user)):
    profile_id = current_user.get("profile_id")
    if not profile_id or not ObjectId.is_valid(profile_id):
        raise HTTPException(status_code=404, detail="Student profile link not found.")

    profile = student_profiles_collection.find_one({"_id": ObjectId(profile_id)})
    if profile is None:
        raise HTTPException(status_code=404, detail="Student profile not found.")

    profile["_id"] = str(profile["_id"])
    if "user_id" in profile and isinstance(profile["user_id"], ObjectId):
        profile["user_id"] = str(profile["user_id"])

    profile.setdefault("preferred_domains", [])
    profile["profile_completed"] = is_profile_complete(profile)
    return profile


@router.put("/me")
def update_my_student_profile(profile: StudentProfile, current_user: dict = Depends(get_current_user)):
    profile_id = current_user.get("profile_id")
    if not profile_id or not ObjectId.is_valid(profile_id):
        raise HTTPException(status_code=404, detail="Student profile link not found.")

    updated_data = profile.model_dump()
    updated_data["user_id"] = ObjectId(current_user["_id"])

    result = student_profiles_collection.update_one(
        {"_id": ObjectId(profile_id)},
        {"$set": updated_data}
    )

    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Student profile not found.")

    complete_flag = is_profile_complete(updated_data)

    student_profiles_collection.update_one(
        {"_id": ObjectId(profile_id)},
        {"$set": {"profile_completed": complete_flag}}
    )

    users_collection.update_one(
        {"_id": ObjectId(current_user["_id"])},
        {
            "$set": {
                "name": updated_data["name"],
                "email": updated_data["email"],
                "phone": updated_data["phone"],
                "profile_completed": complete_flag,
                "updated_at": datetime.utcnow().isoformat()
            }
        }
    )

    return {
        "message": "Student profile updated successfully",
        "profile_id": str(profile_id),
        "profile_completed": complete_flag
    }


# -------------------------
# Create Student Profile
# -------------------------

@router.post("/")
def create_student_profile(profile: StudentProfile):
    profile_data = profile.model_dump()
    result = student_profiles_collection.insert_one(profile_data)
    return {
        "message": "Student profile created successfully",
        "profile_id": str(result.inserted_id)
    }


@router.get("/{profile_id}")
def get_student_profile(profile_id: str, current_user: Optional[dict] = Depends(get_current_user)):
    target_id = _resolve_profile_id(profile_id, current_user)

    if not ObjectId.is_valid(target_id):
        raise HTTPException(status_code=400, detail="Invalid profile ID")

    profile = student_profiles_collection.find_one({"_id": ObjectId(target_id)})
    if profile is None:
        raise HTTPException(status_code=404, detail="Student profile not found")

    profile["_id"] = str(profile["_id"])
    if "user_id" in profile and isinstance(profile["user_id"], ObjectId):
        profile["user_id"] = str(profile["user_id"])

    profile.setdefault("preferred_domains", [])
    profile["profile_completed"] = is_profile_complete(profile)
    return profile


@router.put("/{profile_id}")
def update_student_profile(profile_id: str, profile: StudentProfile, current_user: Optional[dict] = Depends(get_current_user)):
    target_id = _resolve_profile_id(profile_id, current_user)

    if not ObjectId.is_valid(target_id):
        raise HTTPException(status_code=400, detail="Invalid profile ID")

    updated_data = profile.model_dump()

    result = student_profiles_collection.update_one(
        {"_id": ObjectId(target_id)},
        {"$set": updated_data}
    )

    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Student profile not found")

    complete_flag = is_profile_complete(updated_data)

    student_profiles_collection.update_one(
        {"_id": ObjectId(target_id)},
        {"$set": {"profile_completed": complete_flag}}
    )

    if current_user:
        users_collection.update_one(
            {"_id": ObjectId(current_user["_id"])},
            {"$set": {"profile_completed": complete_flag, "updated_at": datetime.utcnow().isoformat()}}
        )

    return {
        "message": "Student profile updated successfully",
        "profile_id": target_id,
        "profile_completed": complete_flag
    }


@router.delete("/{profile_id}")
def delete_student_profile(profile_id: str, current_user: Optional[dict] = Depends(get_current_user)):
    target_id = _resolve_profile_id(profile_id, current_user)

    if not ObjectId.is_valid(target_id):
        raise HTTPException(status_code=400, detail="Invalid profile ID")

    result = student_profiles_collection.delete_one({"_id": ObjectId(target_id)})

    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Student profile not found")

    return {
        "message": "Student profile deleted successfully",
        "profile_id": target_id
    }


@router.get("/recommendation/{profile_id}/{internship_id}")
def get_internship_recommendation(
    profile_id: str,
    internship_id: str,
    current_user: Optional[dict] = Depends(get_current_user)
):
    target_id = _resolve_profile_id(profile_id, current_user)

    if not ObjectId.is_valid(target_id):
        raise HTTPException(status_code=400, detail="Invalid profile ID")

    if not ObjectId.is_valid(internship_id):
        raise HTTPException(status_code=400, detail="Invalid internship ID")

    student = student_profiles_collection.find_one({"_id": ObjectId(target_id)})
    if student is None:
        raise HTTPException(status_code=404, detail="Student profile not found")

    internship = internships_collection.find_one({"_id": ObjectId(internship_id)})
    if internship is None:
        raise HTTPException(status_code=404, detail="Internship not found")

    from services.internship_taxonomy.role_normalizer import derive_display_role_title
    from services.skill_taxonomy import build_recommended_skills_response

    context = {"domain": internship.get("domain", ""), "title": internship.get("title", "")}

    gap_result = identify_skill_gaps(
        student.get("skills", []),
        internship.get("required_skills", []),
        context=context
    )

    display_role_title = internship.get("display_role_title") or derive_display_role_title(
        title=internship.get("title", ""),
        description=internship.get("description", ""),
        required_skills=internship.get("required_skills", [])
    )

    match_result = calculate_skill_match(
        student.get("skills", []),
        internship.get("required_skills", []),
        context=context
    )

    recommended_skills_items = build_recommended_skills_response(
        gap_result.get("recommended_skills", gap_result["missing_skills"]),
        context=context
    )

    total_req_skills = match_result.get("total_required_skills", len(internship.get("required_skills", [])))

    return {
        "student_name": student.get("name", "Student"),
        "internship_id": str(internship["_id"]),
        "internship_title": internship.get("title", ""),
        "display_role_title": display_role_title,
        "company": internship.get("company", ""),
        "readiness_score": match_result["readiness_score"],
        "total_required_skills": total_req_skills,
        "requirements_status": "validated" if total_req_skills > 0 else "unavailable",
        "matched_skills": match_result["matched_skills"],
        "partially_covered_skills": match_result.get("partially_covered_skills", []),
        "missing_skills": gap_result["missing_skills"],
        "recommended_skills": recommended_skills_items,
        "project_addressable_missing_skills": gap_result.get("project_addressable_missing_skills", []),
        "soft_skills_to_improve": gap_result.get("soft_skills_to_improve", []),
        "operational_skills_to_improve": gap_result.get("operational_skills_to_improve", []),
        "eligibility_requirements": gap_result.get("eligibility_requirements", []),
        "coverage_breakdown": match_result.get("coverage_breakdown", [])
    }


@router.get("/recommendations/{profile_id}")
def get_all_recommendations(profile_id: str, current_user: Optional[dict] = Depends(get_current_user)):
    target_id = _resolve_profile_id(profile_id, current_user)

    if not ObjectId.is_valid(target_id):
        raise HTTPException(status_code=400, detail="Invalid profile ID")

    student = student_profiles_collection.find_one({"_id": ObjectId(target_id)})
    if student is None:
        raise HTTPException(status_code=404, detail="Student profile not found")

    # Strictly query active internships from verified sources: Adzuna, Himalayas, and Unstop
    from services.internship_lifecycle import evaluate_internship_status

    now_utc = datetime.now(timezone.utc)
    now_iso = now_utc.isoformat()
    active_source_query = {
        "is_active": True,
        "application_status": {"$nin": ["expired", "closed", "unknown"]},
        "source.name": {"$regex": "adzuna|himalayas|unstop", "$options": "i"},
        "$or": [
            {"application_status": {"$in": ["open", "extended"]}},
            {"deadline": {"$gte": now_iso[:10]}}
        ]
    }
    raw_internships = list(internships_collection.find(active_source_query))

    # In-memory validation strictly ensures no expired deadlines are included
    internships = []
    for item in raw_internships:
        status_eval = evaluate_internship_status(item, current_time=now_utc)
        if status_eval["is_active"] and status_eval["application_status"] == "open":
            item["is_active"] = True
            item["application_status"] = "open"
            item["deadline_display"] = status_eval["deadline_display"]
            if status_eval["deadline"]:
                item["deadline"] = status_eval["deadline"]
            internships.append(item)

    recommendations = rank_personalized_recommendations(student, internships)

    sources_summary = {
        "total": len(recommendations),
        "adzuna": sum(1 for r in recommendations if "adzuna" in (r.get("source") or "").lower()),
        "unstop": sum(1 for r in recommendations if "unstop" in (r.get("source") or "").lower()),
    }

    return {
        "student_name": student.get("name", "Student"),
        "total_internships": len(recommendations),
        "sources_summary": sources_summary,
        "recommendations": recommendations
    }


@router.get("/skill-gap/{profile_id}/{internship_id}")
def get_skill_gap(
    profile_id: str,
    internship_id: str,
    current_user: Optional[dict] = Depends(get_current_user)
):
    from services.internship_taxonomy.role_normalizer import derive_display_role_title

    target_id = _resolve_profile_id(profile_id, current_user)

    if not ObjectId.is_valid(target_id):
        raise HTTPException(status_code=400, detail="Invalid profile ID")

    if not ObjectId.is_valid(internship_id):
        raise HTTPException(status_code=400, detail="Invalid internship ID")

    student = student_profiles_collection.find_one({"_id": ObjectId(target_id)})
    if student is None:
        raise HTTPException(status_code=404, detail="Student profile not found")

    internship = internships_collection.find_one({"_id": ObjectId(internship_id)})
    if internship is None:
        raise HTTPException(status_code=404, detail="Internship not found")

    from services.learning_resources import get_learning_sources_for_skill

    result = identify_skill_gaps(
        student.get("skills", []),
        internship.get("required_skills", []),
        context={"domain": internship.get("domain", ""), "title": internship.get("title", "")}
    )

    display_role_title = internship.get("display_role_title") or derive_display_role_title(
        title=internship.get("title", ""),
        description=internship.get("description", ""),
        required_skills=internship.get("required_skills", [])
    )

    from services.skill_taxonomy import build_recommended_skills_response
    context = {"domain": internship.get("domain", ""), "title": internship.get("title", "")}

    recommended_skills_items = build_recommended_skills_response(
        result.get("recommended_skills", result["missing_skills"]),
        context=context
    )

    classified_with_sources = []
    for cls_item in result.get("classified_skills", []):
        item_copy = dict(cls_item)
        item_copy["learning_sources"] = get_learning_sources_for_skill(
            item_copy.get("canonical_skill", item_copy.get("skill", "")),
            context=context
        )
        classified_with_sources.append(item_copy)

    return {
        "student_name": student.get("name", "Student"),
        "internship_id": str(internship["_id"]),
        "internship_title": internship.get("title", ""),
        "display_role_title": display_role_title,
        "company": internship.get("company", ""),
        "readiness_score": result.get("readiness_score"),
        "total_required_skills": result["total_required_skills"],
        "requirements_status": "validated" if result.get("total_required_skills", 0) > 0 else "unavailable",
        "matched_skills": result["matched_skills"],
        "matched_skills_list": result.get("matched_skills_list", []),
        "partially_covered_skills": result.get("partially_covered_skills", []),
        "missing_skills": result["missing_skills"],
        "recommended_skills": recommended_skills_items,
        "classified_skills": classified_with_sources,
        "project_addressable_missing_skills": result.get("project_addressable_missing_skills", []),
        "soft_skills_to_improve": result.get("soft_skills_to_improve", []),
        "operational_skills_to_improve": result.get("operational_skills_to_improve", []),
        "eligibility_requirements": result.get("eligibility_requirements", []),
        "coverage_breakdown": result.get("coverage_breakdown", [])
    }


@router.get("/project-recommendations/{profile_id}/{internship_id}")
def get_project_recommendations(
    profile_id: str,
    internship_id: str,
    current_user: Optional[dict] = Depends(get_current_user)
):
    target_id = _resolve_profile_id(profile_id, current_user)

    if not ObjectId.is_valid(target_id):
        raise HTTPException(status_code=400, detail="Invalid profile ID")

    if not ObjectId.is_valid(internship_id):
        raise HTTPException(status_code=400, detail="Invalid internship ID")

    student = student_profiles_collection.find_one({"_id": ObjectId(target_id)})
    if student is None:
        raise HTTPException(status_code=404, detail="Student profile not found")

    internship = internships_collection.find_one({"_id": ObjectId(internship_id)})
    if internship is None:
        raise HTTPException(status_code=404, detail="Internship not found")

    return get_project_recommendations_for_internship(
        student_skills=student.get("skills", []),
        internship=internship,
        student=student
    )


@router.post("/what-if/{profile_id}/{internship_id}")
def what_if_simulator(
    profile_id: str,
    internship_id: str,
    additional_skills: list[str],
    current_user: Optional[dict] = Depends(get_current_user)
):
    target_id = _resolve_profile_id(profile_id, current_user)

    if not ObjectId.is_valid(target_id):
        raise HTTPException(status_code=400, detail="Invalid profile ID")

    if not ObjectId.is_valid(internship_id):
        raise HTTPException(status_code=400, detail="Invalid internship ID")

    student = student_profiles_collection.find_one({"_id": ObjectId(target_id)})
    if student is None:
        raise HTTPException(status_code=404, detail="Student profile not found")

    internship = internships_collection.find_one({"_id": ObjectId(internship_id)})
    if internship is None:
        raise HTTPException(status_code=404, detail="Internship not found")

    result = calculate_what_if_readiness(
        student.get("skills", []),
        internship.get("required_skills", []),
        additional_skills
    )

    return {
        "student_name": student.get("name", "Student"),
        "internship_title": internship.get("title", ""),
        "current_skills": student.get("skills", []),
        "simulated_additional_skills": additional_skills,
        "current_readiness": result["current_readiness"],
        "simulated_readiness": result["simulated_readiness"],
        "improvement": result["improvement"],
        "newly_matched_skills": result["newly_matched_skills"],
        "remaining_missing_skills": result["remaining_missing_skills"]
    }


@router.post("/what-if-project/{profile_id}/{internship_id}/{project_id}")
def what_if_project_simulator(
    profile_id: str,
    internship_id: str,
    project_id: str,
    current_user: Optional[dict] = Depends(get_current_user)
):
    target_id = _resolve_profile_id(profile_id, current_user)

    if not ObjectId.is_valid(target_id):
        raise HTTPException(status_code=400, detail="Invalid profile ID")

    if not ObjectId.is_valid(internship_id):
        raise HTTPException(status_code=400, detail="Invalid internship ID")

    if not ObjectId.is_valid(project_id):
        raise HTTPException(status_code=400, detail="Invalid project ID")

    student = student_profiles_collection.find_one({"_id": ObjectId(target_id)})
    if student is None:
        raise HTTPException(status_code=404, detail="Student profile not found")

    internship = internships_collection.find_one({"_id": ObjectId(internship_id)})
    if internship is None:
        raise HTTPException(status_code=404, detail="Internship not found")

    project = projects_collection.find_one({"_id": ObjectId(project_id)})
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    additional_skills = project.get("skills", [])

    result = calculate_what_if_readiness(
        student.get("skills", []),
        internship.get("required_skills", []),
        additional_skills
    )

    return {
        "student_name": student.get("name", "Student"),
        "internship_title": internship.get("title", ""),
        "project_title": project.get("title", ""),
        "project_skills": project.get("skills", []),
        "current_readiness": result["current_readiness"],
        "simulated_readiness": result["simulated_readiness"],
        "improvement": result["improvement"],
        "newly_matched_skills": result["newly_matched_skills"],
        "remaining_missing_skills": result["remaining_missing_skills"]
    }


@router.post("/analyze-resume")
async def analyze_resume(file: UploadFile = File(...)):
    filename = file.filename.lower()
    if not (filename.endswith('.pdf') or filename.endswith('.docx')):
        raise HTTPException(status_code=400, detail="Supported resume formats are PDF (.pdf) and Word (.docx).")

    contents = await file.read()
    try:
        analysis_result = analyze_resume_file(contents, filename=file.filename)
        return analysis_result
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Resume analysis failed: {str(e)}")