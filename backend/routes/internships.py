import re
import math
import time
from datetime import datetime, timezone
from typing import Optional, List
from fastapi import APIRouter, HTTPException, Depends, Query, UploadFile, File
from bson import ObjectId
from pydantic import BaseModel
from database.mongodb import internships_collection, sync_logs_collection
from services.auth_service import get_current_admin_user, get_current_user
from services.internship_ingestion.source_registry import source_registry
from services.internship_ingestion.sync_service import sync_single_source, sync_all_sources
from services.internship_ingestion.normalizer import normalize_internship_item
from services.internship_ingestion.deduplicator import upsert_internship
from services.internship_ingestion.description_cleaner import clean_html_description

router = APIRouter(
    prefix="/internships",
    tags=["Internships"]
)

class InternshipSchema(BaseModel):
    title: str
    company: str
    location: str
    internship_type: str
    domain: str
    required_skills: List[str]
    education: Optional[str] = "Degree"
    duration: Optional[str] = "3 - 6 months"
    description: str
    application_url: Optional[str] = ""
    deadline: Optional[str] = None

# -------------------------------------------------------------
# PUBLIC / STUDENT INTERNSHIP FINDER ENDPOINTS
# -------------------------------------------------------------

@router.get("/taxonomy")
def get_internship_taxonomy():
    """Returns the full hierarchical internship taxonomy configuration for frontend filtering."""
    from services.internship_taxonomy.taxonomy_loader import get_taxonomy
    from services.internship_taxonomy.domain_matcher import get_selectable_domain_options
    tax_data = dict(get_taxonomy())
    tax_data["domain_options"] = get_selectable_domain_options()
    return tax_data

@router.get("/")
def get_internships(
    search: Optional[str] = None,
    domain: Optional[str] = None,
    subdomain: Optional[str] = None,
    role_family: Optional[str] = None,
    internship_type: Optional[str] = None,
    location: Optional[str] = None,
    source_type: Optional[str] = None,
    active_only: bool = True,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=0),
    unpaginated: bool = False
):
    start_t = time.time()
    if not isinstance(page, int):
        page = getattr(page, "default", 1) if getattr(page, "default", 1) is not ... else 1
    if not isinstance(limit, int):
        limit = getattr(limit, "default", 20) if getattr(limit, "default", 20) is not ... else 20

    conditions: List[dict] = []

    if active_only:
        now_utc = datetime.now(timezone.utc)
        now_iso = now_utc.isoformat()
        conditions.append({"is_active": True})
        # Strictly exclude expired, closed, and unknown application statuses
        conditions.append({
            "application_status": {"$nin": ["expired", "closed", "unknown"]}
        })
        conditions.append({
            "$or": [
                {"application_status": {"$in": ["open", "extended"]}},
                {"deadline": {"$gte": now_iso[:10]}}
            ]
        })

    if domain and domain.strip() not in ["All", "All Domains"]:
        conditions.append({
            "$or": [
                {"domain": {"$regex": re.escape(domain.strip()), "$options": "i"}},
                {"primary_domain": {"$regex": re.escape(domain.strip()), "$options": "i"}}
            ]
        })

    if subdomain and subdomain.strip() not in ["All", "All Subdomains"]:
        conditions.append({"subdomain": {"$regex": re.escape(subdomain.strip()), "$options": "i"}})

    if role_family and role_family.strip() not in ["All", "All Role Families"]:
        conditions.append({"role_family": {"$regex": re.escape(role_family.strip()), "$options": "i"}})

    if internship_type and internship_type.strip() not in ["All", "All Types"]:
        conditions.append({"internship_type": {"$regex": re.escape(internship_type.strip()), "$options": "i"}})

    if location and location.strip() not in ["All", "All Locations"]:
        conditions.append({"location": {"$regex": re.escape(location.strip()), "$options": "i"}})

    if source_type and source_type.strip() not in ["All", "All Sources"]:
        s_clean = source_type.strip().upper()
        if "ADZUNA" in s_clean:
            conditions.append({
                "$or": [
                    {"source.name": {"$regex": "adzuna", "$options": "i"}},
                    {"source_type": {"$regex": "adzuna", "$options": "i"}}
                ]
            })
        elif "DEMO" in s_clean or "SEED" in s_clean:
            conditions.append({
                "$or": [
                    {"source.name": {"$regex": "demo", "$options": "i"}},
                    {"source_type": "demo"}
                ]
            })
        elif "UNSTOP" in s_clean:
            conditions.append({
                "$or": [
                    {"source.name": {"$regex": "unstop", "$options": "i"}},
                    {"source_type": {"$regex": "unstop", "$options": "i"}}
                ]
            })
        else:
            regex_src = {"$regex": re.escape(source_type.strip()), "$options": "i"}
            conditions.append({
                "$or": [
                    {"source.name": regex_src},
                    {"source_type": regex_src}
                ]
            })

    if search:
        clean_search = re.escape(search.strip())
        regex = {"$regex": clean_search, "$options": "i"}
        conditions.append({
            "$or": [
                {"title": regex},
                {"company": regex},
                {"description": regex},
                {"required_skills": regex},
                {"location": regex},
                {"domain": regex}
            ]
        })

    query: dict = {"$and": conditions} if conditions else {}
    total = internships_collection.count_documents(query)

    if unpaginated or limit == 0:
        cursor = internships_collection.find(query)
        pages = 1
    else:
        skip = (page - 1) * limit
        cursor = internships_collection.find(query).skip(skip).limit(limit)
        pages = math.ceil(total / limit) if total > 0 else 1

    from services.internship_taxonomy.role_normalizer import derive_display_role_title
    from services.internship_lifecycle import evaluate_internship_status

    now_dt = datetime.now(timezone.utc)
    raw_items = list(cursor)
    items = []

    for item in raw_items:
        item["_id"] = str(item["_id"])
        
        # Centralized lifecycle evaluation
        status_eval = evaluate_internship_status(item, current_time=now_dt)
        item["is_active"] = status_eval["is_active"]
        item["application_status"] = status_eval["application_status"]
        item["deadline_display"] = status_eval["deadline_display"]
        if status_eval["deadline"]:
            item["deadline"] = status_eval["deadline"]
        if status_eval["raw_deadline"]:
            item["raw_deadline"] = status_eval["raw_deadline"]

        item.setdefault("application_url", item.get("source", {}).get("source_url", ""))
        item["description"] = clean_html_description(item.get("description", ""))
        if not item.get("display_role_title"):
            item["display_role_title"] = derive_display_role_title(
                title=item.get("title", ""),
                description=item.get("description", ""),
                required_skills=item.get("required_skills", [])
            )

        # Enforce that active_only strictly excludes non-open opportunities
        if active_only and (not item["is_active"] or item["application_status"] != "open"):
            continue

        items.append(item)

    duration_ms = round((time.time() - start_t) * 1000, 2)
    # Fast MongoDB response log
    print(f"[Catalog API] Returned {len(items)} items (total: {total}, page: {page}/{pages}) in {duration_ms}ms (No Gemini calls)", flush=True)

    if unpaginated or limit == 0:
        return items

    return {
        "items": items,
        "total": total,
        "page": page,
        "limit": limit,
        "pages": pages
    }

@router.get("/{internship_id}")
def get_internship_by_id(internship_id: str):
    from services.internship_taxonomy.role_normalizer import derive_display_role_title
    from services.internship_lifecycle import evaluate_internship_status

    if not ObjectId.is_valid(internship_id):
        raise HTTPException(status_code=400, detail="Invalid internship ID format.")

    internship = internships_collection.find_one({"_id": ObjectId(internship_id)})
    if not internship:
        raise HTTPException(status_code=404, detail="Internship not found.")

    internship["_id"] = str(internship["_id"])
    internship.setdefault("source_type", "demo")
    internship.setdefault("application_url", internship.get("source", {}).get("source_url", ""))

    # Centralized lifecycle and deadline evaluation
    status_eval = evaluate_internship_status(internship)
    internship["is_active"] = status_eval["is_active"]
    internship["application_status"] = status_eval["application_status"]
    internship["deadline_display"] = status_eval["deadline_display"]
    if status_eval["deadline"]:
        internship["deadline"] = status_eval["deadline"]
    if status_eval["raw_deadline"]:
        internship["raw_deadline"] = status_eval["raw_deadline"]

    internship["description"] = clean_html_description(internship.get("description", ""))

    if not internship.get("display_role_title"):
        internship["display_role_title"] = derive_display_role_title(
            title=internship.get("title", ""),
            description=internship.get("description", ""),
            required_skills=internship.get("required_skills", [])
        )

    return internship

@router.post("/admin/cleanup-stale")
def cleanup_stale_internships_endpoint(admin_user: dict = Depends(get_current_admin_user)):
    """
    Deactivates closed, expired, and unavailable external internships (including Adzuna and expired deadlines).
    Also recalculates all database records using centralized lifecycle validation.
    """
    from services.internship_lifecycle import recalculate_database_internship_statuses
    from services.internship_ingestion.sync_service import expire_stale_internships, deactivate_closed_and_stale_adzuna_internships
    recalc_res = recalculate_database_internship_statuses()
    res_stale = expire_stale_internships()
    res_adzuna = deactivate_closed_and_stale_adzuna_internships()
    return {
        "message": "Cleanup and status recalculation of stale and closed internships completed.",
        "recalculation": recalc_res,
        "expired_metrics": res_stale,
        "adzuna_cleanup": res_adzuna
    }

@router.post("/admin/recalculate-status")
def recalculate_status_endpoint(admin_user: dict = Depends(get_current_admin_user)):
    """
    Admin endpoint to recalculate effective status of all internship records.
    """
    from services.internship_lifecycle import recalculate_database_internship_statuses
    return recalculate_database_internship_statuses()

# -------------------------------------------------------------
# ADMIN INTERNSHIP MANAGEMENT ENDPOINTS
# -------------------------------------------------------------

@router.post("/")
def create_internship(
    internship: InternshipSchema,
    admin_user: dict = Depends(get_current_admin_user)
):
    from services.internship_lifecycle import evaluate_internship_status

    now_iso = datetime.now(timezone.utc).isoformat()
    doc = internship.model_dump()

    # Validate deadline & lifecycle status
    status_eval = evaluate_internship_status(doc)

    doc_id = ObjectId()
    doc["_id"] = doc_id
    doc["source_type"] = "manual"
    doc["source"] = {
        "name": "ADMIN_MANUAL",
        "source_id": str(doc_id),
        "source_url": doc.get("application_url", "")
    }
    doc["sources"] = [doc["source"]]
    doc["internship_confidence"] = 1.0
    doc["is_active"] = status_eval["is_active"]
    doc["application_status"] = status_eval["application_status"]
    doc["lifecycle_status"] = status_eval["lifecycle_status"]
    doc["deadline_display"] = status_eval["deadline_display"]
    if status_eval["deadline"]:
        doc["deadline"] = status_eval["deadline"]
    if status_eval["raw_deadline"]:
        doc["raw_deadline"] = status_eval["raw_deadline"]

    doc["first_seen_at"] = now_iso
    doc["last_seen_at"] = now_iso
    doc["last_updated_at"] = now_iso
    doc["created_at"] = now_iso
    doc["updated_at"] = now_iso

    result = internships_collection.insert_one(doc)

    return {
        "message": "Internship added successfully",
        "internship_id": str(result.inserted_id),
        "status": status_eval["application_status"]
    }

@router.put("/{internship_id}")
def update_internship(
    internship_id: str,
    internship: InternshipSchema,
    admin_user: dict = Depends(get_current_admin_user)
):
    from services.internship_lifecycle import evaluate_internship_status

    if not ObjectId.is_valid(internship_id):
        raise HTTPException(status_code=400, detail="Invalid internship ID")

    now_iso = datetime.now(timezone.utc).isoformat()
    updated_data = internship.model_dump()
    status_eval = evaluate_internship_status(updated_data)

    updated_data["is_active"] = status_eval["is_active"]
    updated_data["application_status"] = status_eval["application_status"]
    updated_data["lifecycle_status"] = status_eval["lifecycle_status"]
    updated_data["deadline_display"] = status_eval["deadline_display"]
    if status_eval["deadline"]:
        updated_data["deadline"] = status_eval["deadline"]
    if status_eval["raw_deadline"]:
        updated_data["raw_deadline"] = status_eval["raw_deadline"]

    updated_data["last_updated_at"] = now_iso
    updated_data["updated_at"] = now_iso

    result = internships_collection.update_one(
        {"_id": ObjectId(internship_id)},
        {"$set": updated_data}
    )

    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Internship not found")

    return {
        "message": "Internship updated successfully",
        "internship_id": internship_id,
        "status": status_eval["application_status"]
    }

@router.delete("/{internship_id}")
def delete_internship(
    internship_id: str,
    admin_user: dict = Depends(get_current_admin_user)
):
    if not ObjectId.is_valid(internship_id):
        raise HTTPException(status_code=400, detail="Invalid internship ID")

    result = internships_collection.delete_one({"_id": ObjectId(internship_id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Internship not found")

    return {
        "message": "Internship deleted successfully",
        "internship_id": internship_id
    }

# -------------------------------------------------------------
# ADMIN MULTI-SOURCE INGESTION & MONITORING ENDPOINTS
# -------------------------------------------------------------

@router.get("/admin/sources")
def get_sources_status(admin_user: dict = Depends(get_current_admin_user)):
    """Returns all source adapter configurations and sync metrics."""
    sources = source_registry.get_all_sources()
    return [s.get_config() for s in sources]

@router.post("/admin/sources/{source_name}/toggle")
def toggle_source(source_name: str, enabled: bool = Query(...), admin_user: dict = Depends(get_current_admin_user)):
    """Enables or disables an internship source adapter."""
    success = source_registry.set_source_enabled(source_name, enabled)
    if not success:
        raise HTTPException(status_code=404, detail=f"Source '{source_name}' not found.")
    return {
        "message": f"Source '{source_name}' {'enabled' if enabled else 'disabled'} successfully.",
        "source_name": source_name,
        "enabled": enabled
    }

@router.post("/admin/sync")
def sync_all_sources_endpoint(admin_user: dict = Depends(get_current_admin_user)):
    """Triggers multi-source synchronization for all enabled external sources."""
    res = sync_all_sources()
    return res

@router.post("/admin/sync/{source_name}")
def sync_single_source_endpoint(source_name: str, admin_user: dict = Depends(get_current_admin_user)):
    """Triggers synchronization for a specific internship source adapter."""
    res = sync_single_source(source_name)
    return res

@router.get("/admin/sync-history")
def get_sync_history(limit: int = 20, admin_user: dict = Depends(get_current_admin_user)):
    """Returns recent ingestion sync execution logs."""
    logs = list(sync_logs_collection.find().sort("started_at", -1).limit(limit))
    for log in logs:
        log["_id"] = str(log["_id"])
    return logs

@router.post("/admin/reprocess-skills")
def reprocess_skills_endpoint(admin_user: dict = Depends(get_current_admin_user)):
    """Triggers background reprocessing of all stored internship skills."""
    from scripts.reprocess_internships import reprocess_all_internships
    reprocess_all_internships()

@router.post("/admin/reclassify")
def reclassify_internships_endpoint(admin_user: dict = Depends(get_current_admin_user)):
    """
    Admin endpoint to reclassify all active internships using the latest taxonomy configuration.
    Preserves original source titles, application URLs, and required skills.
    """
    from services.internship_taxonomy.taxonomy_classifier import classify_internship_taxonomy
    cursor = internships_collection.find({"is_active": True})
    updated_count = 0
    for doc in cursor:
        tax_res = classify_internship_taxonomy(
            title=doc.get("title", ""),
            description=doc.get("description", ""),
            provided_skills=doc.get("required_skills", []),
            source_domain=doc.get("domain", "")
        )
        update_fields = {
            "primary_domain": tax_res["primary_domain"],
            "secondary_domains": tax_res["secondary_domains"],
            "subdomain": tax_res["subdomain"],
            "role_family": tax_res["role_family"],
            "role": tax_res["role"],
            "title_quality": tax_res["title_quality"],
            "classification_confidence": tax_res["classification_confidence"],
            "taxonomy_version": tax_res["taxonomy_version"],
            "domain": tax_res["primary_domain"],
            "last_updated_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat()
        }
        internships_collection.update_one({"_id": doc["_id"]}, {"$set": update_fields})
        updated_count += 1

    return {
        "message": f"Successfully reclassified {updated_count} internships using active taxonomy v1.0",
        "reclassified_count": updated_count
    }
    return {"message": "Skill reprocessing completed successfully."}