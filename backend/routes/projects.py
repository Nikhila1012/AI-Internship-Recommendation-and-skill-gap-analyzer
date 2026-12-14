from fastapi import APIRouter, Depends
from pydantic import BaseModel

from database.mongodb import projects_collection
from services.auth_service import get_current_admin_user

router = APIRouter(
    prefix="/projects",
    tags=["Projects"]
)


class Project(BaseModel):
    title: str
    description: str
    skills: list[str]
    domain: str
    difficulty: str
    technologies: list[str]
    project_type: str
    estimated_duration: str


@router.post("/")
def create_project(
    project: Project,
    admin_user: dict = Depends(get_current_admin_user)
):
    project_data = project.model_dump()
    result = projects_collection.insert_one(project_data)

    return {
        "message": "Project created successfully",
        "project_id": str(result.inserted_id)
    }