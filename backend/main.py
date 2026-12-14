import asyncio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database.mongodb import client

from routes.auth import router as auth_router
from routes.internships import router as internship_router
from routes.student_profiles import router as student_profile_router
from routes.projects import router as project_router
from routes.applications import router as application_router
from services.internship_ingestion.scheduler import periodic_sync_worker


app = FastAPI(
    title="AI Internship Recommendation & Skill Gap Analyzer",
    version="1.0.0"
)

# CORS Middleware Configuration
origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Router Registrations
app.include_router(auth_router)
app.include_router(internship_router)
app.include_router(student_profile_router)
app.include_router(project_router)
app.include_router(application_router)


@app.on_event("startup")
async def startup_event():
    """Start background periodic ingestion sync worker and recalculate status on startup."""
    from services.internship_lifecycle import recalculate_database_internship_statuses
    try:
        recalculate_database_internship_statuses()
    except Exception as e:
        print(f"[Startup Warning] Could not recalculate internship statuses: {e}")
    asyncio.create_task(periodic_sync_worker())


@app.get("/")
def home():
    return {
        "message": "AI Internship Recommendation & Skill Gap Analyzer API"
    }


@app.get("/test-db")
def test_database():
    try:
        client.admin.command("ping")
        return {
            "message": "MongoDB connected successfully"
        }
    except Exception as e:
        return {
            "error": str(e)
        }