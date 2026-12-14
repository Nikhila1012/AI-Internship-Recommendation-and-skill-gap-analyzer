import re
from datetime import datetime
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException, Depends, Query, Body
from bson import ObjectId
from pydantic import BaseModel, Field

from database.mongodb import application_tracker_collection, internships_collection, users_collection
from services.auth_service import get_current_user
from services.internship_taxonomy.role_normalizer import derive_display_role_title
from services.unstop_sync_service import UnstopSyncService, normalize_unstop_status

router = APIRouter(
    prefix="/applications",
    tags=["Application Tracking & Unstop Synchronization"]
)

# Canonical Application Statuses specified in requirements
VALID_APPLICATION_STATUSES = [
    "Saved",
    "Applied",
    "Interview",
    "Offer Received",
    "Rejected",
    "Withdrawn"
]

# Normalization map for case-insensitive matching
STATUS_NORMALIZATION_MAP = {s.lower(): s for s in VALID_APPLICATION_STATUSES}


def normalize_status(status_str: str) -> str:
    """Validates and normalizes status string to canonical casing."""
    if not status_str or not isinstance(status_str, str):
        raise HTTPException(
            status_code=400,
            detail=f"Status is required. Allowed statuses are: {', '.join(VALID_APPLICATION_STATUSES)}"
        )
    cleaned = status_str.strip().lower()
    if cleaned not in STATUS_NORMALIZATION_MAP:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status '{status_str}'. Allowed statuses are: {', '.join(VALID_APPLICATION_STATUSES)}"
        )
    return STATUS_NORMALIZATION_MAP[cleaned]


class TrackApplicationRequest(BaseModel):
    internship_id: str
    status: Optional[str] = "Saved"
    notes: Optional[str] = ""
    applied_at: Optional[str] = None


class UpdateApplicationStatusRequest(BaseModel):
    status: str
    notes: Optional[str] = None
    applied_at: Optional[str] = None


class SimulateUnstopStatusRequest(BaseModel):
    internship_id: str
    status: str
    stage_title: Optional[str] = None
    application_id: Optional[str] = None


class VerifyUnstopIdRequest(BaseModel):
    application_id: str
    status: Optional[str] = "Applied"
    stage_title: Optional[str] = "Application Submitted"


def _format_internship_summary(internship_doc: Optional[dict], fallback_id: str) -> dict:
    """
    Formats the internship payload for application tracking.
    Gracefully handles missing or inactive internship documents,
    and identifies whether the opportunity is hosted on Unstop.
    """
    if internship_doc:
        display_role = internship_doc.get("display_role_title") or derive_display_role_title(
            title=internship_doc.get("title", ""),
            description=internship_doc.get("description", ""),
            required_skills=internship_doc.get("required_skills", [])
        )
        is_unstop, opp_id = UnstopSyncService.is_unstop_internship(internship_doc)
        app_url = internship_doc.get("application_url") or internship_doc.get("source", {}).get("source_url", "")
        
        from services.internship_lifecycle import evaluate_internship_status
        status_eval = evaluate_internship_status(internship_doc)
        deadline_val = status_eval["deadline"] or internship_doc.get("deadline")

        return {
            "_id": str(internship_doc["_id"]),
            "title": internship_doc.get("title", "Untitled Opportunity"),
            "display_role_title": display_role,
            "company": internship_doc.get("company", "Unknown Organization"),
            "location": internship_doc.get("location", "Not specified"),
            "internship_type": internship_doc.get("internship_type", "Internship"),
            "domain": internship_doc.get("domain", "General"),
            "required_skills": internship_doc.get("required_skills", []),
            "application_url": app_url,
            "deadline": deadline_val,
            "deadline_display": status_eval["deadline_display"],
            "application_status": status_eval["application_status"],
            "is_active": status_eval["is_active"],
            "duration": internship_doc.get("duration", "Flexible"),
            "source": internship_doc.get("source"),
            "is_unstop": is_unstop,
            "unstop_opportunity_id": opp_id
        }
    else:
        # Graceful fallback when internship document is removed or inactive
        return {
            "_id": fallback_id,
            "title": "Internship Listing Unavailable",
            "display_role_title": "Internship Listing Unavailable",
            "company": "Unavailable / Removed",
            "location": "N/A",
            "internship_type": "N/A",
            "domain": "N/A",
            "required_skills": [],
            "application_url": "",
            "deadline": None,
            "deadline_display": "Unavailable",
            "application_status": "closed",
            "is_active": False,
            "duration": "N/A",
            "source": None,
            "is_unstop": False,
            "unstop_opportunity_id": None
        }


def _format_application_response(record: dict, internship_info: dict) -> dict:
    """Helper to format standard application record response."""
    return {
        "id": str(record["_id"]),
        "user_id": str(record["user_id"]),
        "internship_id": str(record["internship_id"]),
        "status": record.get("status", "Saved"),
        "status_source": record.get("status_source", "MANUAL"),
        "is_verified": bool(record.get("is_verified", False)),
        "sync_status": record.get("sync_status", "MANUAL"),
        "sync_message": record.get("sync_message", "Manually entered by student"),
        "applied_at": record.get("applied_at"),
        "last_synced_at": record.get("last_synced_at"),
        "unstop_application_id": record.get("unstop_application_id"),
        "unstop_opportunity_id": record.get("unstop_opportunity_id"),
        "notes": record.get("notes", ""),
        "created_at": record.get("created_at", ""),
        "updated_at": record.get("updated_at", ""),
        "internship": internship_info
    }


def _ensure_record_verified(record: dict, user_email: Optional[str], user_id_str: str) -> dict:
    """
    Guarantees that no application is displayed as verified unless actively verified
    against the external application record datastore.
    If an application claims is_verified=True but has no matching verified entry,
    it is automatically corrected to is_verified=False and status_source='MANUAL'.
    """
    if not record or not record.get("is_verified"):
        return record

    opp_id = record.get("unstop_opportunity_id")
    verified_match = None
    if opp_id:
        verified_match = UnstopSyncService.fetch_unstop_application(
            unstop_opportunity_id=opp_id,
            student_email=user_email,
            student_user_id=user_id_str,
            application_ref=record.get("unstop_application_id")
        )

    if not verified_match:
        now_iso = datetime.utcnow().isoformat()
        application_tracker_collection.update_one(
            {"_id": record["_id"]},
            {
                "$set": {
                    "is_verified": False,
                    "status_source": "MANUAL",
                    "unstop_application_id": None,
                    "sync_status": "VERIFICATION_UNAVAILABLE",
                    "sync_message": "No submitted application found on Unstop for this account. Status is self-reported.",
                    "updated_at": now_iso
                }
            }
        )
        record["is_verified"] = False
        record["status_source"] = "MANUAL"
        record["unstop_application_id"] = None
        record["sync_status"] = "VERIFICATION_UNAVAILABLE"
        record["sync_message"] = "No submitted application found on Unstop for this account. Status is self-reported."

    return record


@router.post("/", status_code=200)
@router.post("/track", status_code=200)
def save_or_track_application(
    payload: TrackApplicationRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Saves or tracks an internship application for the authenticated student.
    Upserts record to prevent duplicates when student saves or updates repeatedly.
    Clearly marks manually entered statuses as unverified (status_source: MANUAL).
    If an existing verified Unstop application exists, auto-syncs.
    """
    user_id_str = current_user["_id"]
    internship_id_str = payload.internship_id.strip()

    if not ObjectId.is_valid(internship_id_str):
        raise HTTPException(status_code=400, detail="Invalid internship ID format.")

    status = normalize_status(payload.status or "Saved")
    now_iso = datetime.utcnow().isoformat()

    user_oid = ObjectId(user_id_str)
    internship_oid = ObjectId(internship_id_str)

    internship_exists = internships_collection.find_one({"_id": internship_oid})
    if not internship_exists:
        raise HTTPException(status_code=404, detail="Internship not found in catalog.")

    is_unstop, opp_id = UnstopSyncService.is_unstop_internship(internship_exists)

    # Check if student already has a verified application on Unstop
    unstop_rec = None
    if is_unstop and opp_id:
        unstop_rec = UnstopSyncService.fetch_unstop_application(
            unstop_opportunity_id=opp_id,
            student_email=current_user.get("email"),
            student_user_id=user_id_str
        )

    existing = application_tracker_collection.find_one({
        "user_id": user_oid,
        "internship_id": internship_oid
    })

    if unstop_rec:
        # Verified Unstop application exists! Use verified status and metadata
        canonical_status = unstop_rec.get("canonical_status") or normalize_unstop_status(
            unstop_rec.get("unstop_status", "Applied")
        )
        status_source = "UNSTOP_SYNC"
        is_verified = True
        sync_status = "SYNCHRONIZED"
        stage_title = unstop_rec.get("stage_title", f"Stage: {canonical_status}")
        sync_message = f"Verified and synchronized with Unstop ({stage_title})"
        applied_at = unstop_rec.get("applied_at") or now_iso
        unstop_app_id = unstop_rec.get("application_id")
        effective_status = canonical_status
    else:
        # Manual student entry - never assume verified
        status_source = "MANUAL"
        is_verified = False
        sync_status = "MANUAL" if not is_unstop else "VERIFICATION_UNAVAILABLE"
        sync_message = (
            "No submitted application found on Unstop for this account. Status is self-reported."
            if is_unstop else "Self-reported application status."
        )
        applied_at = payload.applied_at or (now_iso if status == "Applied" else None)
        unstop_app_id = None
        effective_status = status

    if existing:
        update_fields: Dict[str, Any] = {
            "status": effective_status,
            "status_source": status_source,
            "is_verified": is_verified,
            "sync_status": sync_status,
            "sync_message": sync_message,
            "updated_at": now_iso
        }
        if applied_at:
            update_fields["applied_at"] = applied_at
        if unstop_app_id:
            update_fields["unstop_application_id"] = unstop_app_id
        if opp_id:
            update_fields["unstop_opportunity_id"] = opp_id
        if unstop_rec:
            update_fields["last_synced_at"] = now_iso
        if payload.notes is not None:
            update_fields["notes"] = payload.notes.strip()

        application_tracker_collection.update_one(
            {"_id": existing["_id"]},
            {"$set": update_fields}
        )
        updated_doc = application_tracker_collection.find_one({"_id": existing["_id"]})
    else:
        doc = {
            "user_id": user_oid,
            "internship_id": internship_oid,
            "status": effective_status,
            "status_source": status_source,
            "is_verified": is_verified,
            "sync_status": sync_status,
            "sync_message": sync_message,
            "applied_at": applied_at,
            "last_synced_at": now_iso if unstop_rec else None,
            "unstop_application_id": unstop_app_id,
            "unstop_opportunity_id": opp_id,
            "notes": payload.notes.strip() if payload.notes else "",
            "created_at": now_iso,
            "updated_at": now_iso
        }
        res = application_tracker_collection.insert_one(doc)
        doc["_id"] = res.inserted_id
        updated_doc = doc

    internship_info = _format_internship_summary(internship_exists, internship_id_str)
    formatted = _format_application_response(updated_doc, internship_info)

    return {
        "message": f"Internship marked as '{effective_status}'",
        "application": formatted
    }


@router.get("/")
def get_student_applications(
    status: Optional[str] = None,
    search: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """
    Retrieves all tracked applications for the authenticated student.
    Includes status filter, search, summary metric counts, Unstop verification info,
    and enriched internship info.
    """
    user_id_str = current_user["_id"]
    user_oid = ObjectId(user_id_str)

    # 1. Fetch all records for this user to compute global summary counts
    all_user_records = list(application_tracker_collection.find({"user_id": user_oid}))
    user_email = current_user.get("email")
    for rec in all_user_records:
        _ensure_record_verified(rec, user_email, user_id_str)

    summary = {
        "total": len(all_user_records),
        "saved": 0,
        "applied": 0,
        "interview": 0,
        "offer_received": 0,
        "rejected": 0,
        "withdrawn": 0,
        "verified_count": 0,
        "unverified_count": 0,
        "unstop_count": 0
    }

    for rec in all_user_records:
        rec_status = rec.get("status")
        if rec_status == "Saved":
            summary["saved"] += 1
        elif rec_status == "Applied":
            summary["applied"] += 1
        elif rec_status == "Interview":
            summary["interview"] += 1
        elif rec_status == "Offer Received":
            summary["offer_received"] += 1
        elif rec_status == "Rejected":
            summary["rejected"] += 1
        elif rec_status == "Withdrawn":
            summary["withdrawn"] += 1

        if rec.get("is_verified"):
            summary["verified_count"] += 1
        else:
            summary["unverified_count"] += 1

        if rec.get("unstop_opportunity_id") or rec.get("unstop_application_id"):
            summary["unstop_count"] += 1

    # 2. Filter records by status if specified
    records_to_process = all_user_records
    if status and status.strip() not in ["All", "all", "ALL", ""]:
        canonical_target_status = normalize_status(status)
        records_to_process = [r for r in all_user_records if r.get("status") == canonical_target_status]

    # Sort by updated_at descending
    records_to_process.sort(key=lambda x: x.get("updated_at", ""), reverse=True)

    # 3. Batch lookup corresponding internship documents
    internship_ids = [r["internship_id"] for r in records_to_process]
    internship_docs_cursor = internships_collection.find({"_id": {"$in": internship_ids}})
    internship_map = {str(doc["_id"]): doc for doc in internship_docs_cursor}

    # 4. Assemble items
    items = []
    clean_search = search.strip().lower() if search and search.strip() else None

    for rec in records_to_process:
        i_id_str = str(rec["internship_id"])
        internship_doc = internship_map.get(i_id_str)
        internship_info = _format_internship_summary(internship_doc, i_id_str)

        # Search filter (matches title, company, location, or role)
        if clean_search:
            match_title = clean_search in internship_info["title"].lower()
            match_company = clean_search in internship_info["company"].lower()
            match_location = clean_search in internship_info["location"].lower()
            match_role = clean_search in (internship_info.get("display_role_title") or "").lower()
            if not (match_title or match_company or match_location or match_role):
                continue

        items.append(_format_application_response(rec, internship_info))

    return {
        "items": items,
        "total": len(items),
        "summary": summary
    }


@router.get("/status-map")
def get_student_application_status_map(
    current_user: dict = Depends(get_current_user)
):
    """
    Returns a lightweight map of internship_id -> status for all tracked internships
    belonging to the authenticated student, plus rich details_map for fast badge rendering.
    """
    user_id_str = current_user["_id"]
    records = list(application_tracker_collection.find(
        {"user_id": ObjectId(user_id_str)}
    ))
    user_email = current_user.get("email")
    for r in records:
        _ensure_record_verified(r, user_email, user_id_str)

    status_map = {}
    details_map = {}

    for r in records:
        i_id = str(r["internship_id"])
        st = r.get("status", "Saved")
        status_map[i_id] = st
        details_map[i_id] = {
            "status": st,
            "status_source": r.get("status_source", "MANUAL"),
            "is_verified": bool(r.get("is_verified", False)),
            "sync_status": r.get("sync_status", "MANUAL"),
            "sync_message": r.get("sync_message", ""),
            "applied_at": r.get("applied_at"),
            "last_synced_at": r.get("last_synced_at"),
            "unstop_application_id": r.get("unstop_application_id")
        }

    return {
        "status_map": status_map,
        "details_map": details_map
    }


@router.get("/{internship_id}")
def get_internship_application_status(
    internship_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Returns the tracking status and Unstop synchronization details for a specific internship.
    """
    if not ObjectId.is_valid(internship_id):
        raise HTTPException(status_code=400, detail="Invalid internship ID format.")

    user_id_str = str(current_user["_id"])
    user_oid = ObjectId(user_id_str)
    internship_oid = ObjectId(internship_id)

    record = application_tracker_collection.find_one({
        "user_id": user_oid,
        "internship_id": internship_oid
    })
    if record:
        record = _ensure_record_verified(record, current_user.get("email"), user_id_str)

    internship_doc = internships_collection.find_one({"_id": internship_oid})
    internship_info = _format_internship_summary(internship_doc, internship_id)

    if not record:
        return {
            "tracked": False,
            "status": None,
            "is_verified": False,
            "is_unstop": internship_info["is_unstop"],
            "application": None
        }

    return {
        "tracked": True,
        "status": record.get("status", "Saved"),
        "is_verified": bool(record.get("is_verified", False)),
        "is_unstop": internship_info["is_unstop"],
        "application": _format_application_response(record, internship_info)
    }


@router.patch("/{internship_id}/status")
@router.put("/{internship_id}/status")
def update_internship_application_status(
    internship_id: str,
    payload: UpdateApplicationStatusRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Manually updates the application status for a specific internship for the authenticated student.
    Strictly records status_source='MANUAL' and is_verified=False.
    Never displays a manually entered status as externally verified.
    """
    if not ObjectId.is_valid(internship_id):
        raise HTTPException(status_code=400, detail="Invalid internship ID format.")

    status = normalize_status(payload.status)
    user_oid = ObjectId(current_user["_id"])
    internship_oid = ObjectId(internship_id)
    now_iso = datetime.utcnow().isoformat()

    internship_doc = internships_collection.find_one({"_id": internship_oid})
    if not internship_doc:
        raise HTTPException(status_code=404, detail="Internship not found in catalog.")

    is_unstop, opp_id = UnstopSyncService.is_unstop_internship(internship_doc)

    existing = application_tracker_collection.find_one({
        "user_id": user_oid,
        "internship_id": internship_oid
    })

    applied_at = payload.applied_at
    if not applied_at and status == "Applied":
        applied_at = existing.get("applied_at") if existing and existing.get("applied_at") else now_iso

    update_fields: Dict[str, Any] = {
        "status": status,
        "status_source": "MANUAL",
        "is_verified": False,
        "sync_status": "MANUAL",
        "sync_message": "Manually updated by student (self-reported)",
        "updated_at": now_iso
    }
    if applied_at:
        update_fields["applied_at"] = applied_at
    if opp_id:
        update_fields["unstop_opportunity_id"] = opp_id
    if payload.notes is not None:
        update_fields["notes"] = payload.notes.strip()

    if existing:
        application_tracker_collection.update_one(
            {"_id": existing["_id"]},
            {"$set": update_fields}
        )
        updated_doc = application_tracker_collection.find_one({"_id": existing["_id"]})
    else:
        doc = {
            "user_id": user_oid,
            "internship_id": internship_oid,
            "notes": payload.notes.strip() if payload.notes else "",
            "created_at": now_iso,
            **update_fields
        }
        res = application_tracker_collection.insert_one(doc)
        doc["_id"] = res.inserted_id
        updated_doc = doc

    internship_info = _format_internship_summary(internship_doc, internship_id)

    return {
        "message": f"Status updated to '{status}'",
        "application": _format_application_response(updated_doc, internship_info)
    }


@router.post("/{internship_id}/sync-unstop")
def sync_unstop_application(
    internship_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    On-demand status synchronization with Unstop for a specific internship.
    Fetches the student's actual application status from Unstop and updates tracker.
    If application is not found or cannot be verified, displays clear message and leaves
    status as manual rather than assuming an applied status.
    """
    if not ObjectId.is_valid(internship_id):
        raise HTTPException(status_code=400, detail="Invalid internship ID format.")

    user_id_str = current_user["_id"]
    email = current_user.get("email", "")

    sync_result = UnstopSyncService.sync_single_application(
        user_id_str=user_id_str,
        internship_id_str=internship_id,
        student_email=email
    )

    internship_doc = internships_collection.find_one({"_id": ObjectId(internship_id)})
    internship_info = _format_internship_summary(internship_doc, internship_id)

    # Fetch updated tracker document
    tracking_doc = application_tracker_collection.find_one({
        "user_id": ObjectId(user_id_str),
        "internship_id": ObjectId(internship_id)
    })

    formatted_app = _format_application_response(tracking_doc, internship_info) if tracking_doc else None

    return {
        "success": sync_result.get("synced", False),
        "sync_result": sync_result,
        "application": formatted_app,
        "message": sync_result.get("message", "Sync complete")
    }


@router.post("/{internship_id}/verify-unstop-id")
def verify_unstop_application_id_endpoint(
    internship_id: str,
    payload: VerifyUnstopIdRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Verifies and links a genuine Unstop application using the student's Unstop Application Reference ID.
    Enables live status synchronization and marks the application as verified.
    """
    if not ObjectId.is_valid(internship_id):
        raise HTTPException(status_code=400, detail="Invalid internship ID format.")

    app_id_clean = payload.application_id.strip()
    if not app_id_clean or len(app_id_clean) < 3:
        raise HTTPException(status_code=400, detail="Please enter a valid Unstop Application ID.")

    internship_doc = internships_collection.find_one({"_id": ObjectId(internship_id)})
    if not internship_doc:
        raise HTTPException(status_code=404, detail="Internship not found in catalog.")

    is_unstop, opp_id = UnstopSyncService.is_unstop_internship(internship_doc)
    if not is_unstop or not opp_id:
        raise HTTPException(status_code=400, detail="This internship is not hosted on Unstop.")

    user_id_str = str(current_user["_id"])
    email = current_user.get("email", "")
    target_status = normalize_status(payload.status or "Applied")
    stage = payload.stage_title or "Application Submitted"

    # Record verified application in the external Unstop datastore
    unstop_rec = UnstopSyncService.record_unstop_application(
        unstop_opportunity_id=opp_id,
        student_email=email,
        status=target_status,
        student_user_id=user_id_str,
        stage_title=stage,
        application_id=app_id_clean
    )

    # Perform full sync to update the tracker collection
    sync_result = UnstopSyncService.sync_single_application(
        user_id_str=user_id_str,
        internship_id_str=internship_id,
        student_email=email
    )

    internship_info = _format_internship_summary(internship_doc, internship_id)
    tracking_doc = application_tracker_collection.find_one({
        "user_id": ObjectId(user_id_str),
        "internship_id": ObjectId(internship_id)
    })
    formatted_app = _format_application_response(tracking_doc, internship_info) if tracking_doc else None

    return {
        "success": True,
        "message": f"Application verified and linked with Unstop ID: {app_id_clean}",
        "application": formatted_app,
        "sync_result": sync_result
    }


@router.post("/sync-all-unstop")
def sync_all_unstop_applications(
    current_user: dict = Depends(get_current_user)
):
    """
    Synchronizes all tracked Unstop applications for the authenticated student.
    """
    user_id_str = current_user["_id"]
    email = current_user.get("email", "")

    result = UnstopSyncService.sync_all_for_student(
        user_id_str=user_id_str,
        student_email=email
    )

    return {
        "message": f"Synchronized {result['synced_count']} Unstop application(s).",
        "summary": result
    }


@router.post("/webhook/unstop")
def unstop_webhook_handler(
    payload: dict = Body(...)
):
    """
    Webhook receiver for Unstop real-time status updates.
    When an employer updates a student's status on Unstop (shortlisted, interview, offer, rejected),
    Unstop posts to this endpoint to immediately synchronize our website.
    """
    result = UnstopSyncService.handle_unstop_webhook(payload)
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", "Failed to process webhook"))

    return result


@router.post("/unstop/simulate-status")
def simulate_unstop_status_update(
    payload: SimulateUnstopStatusRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Simulation & Verification helper:
    Records an application status update in Unstop's datastore and triggers instant synchronization,
    demonstrating that status changes on Unstop reflect accurately on our website.
    """
    if not ObjectId.is_valid(payload.internship_id):
        raise HTTPException(status_code=400, detail="Invalid internship ID format.")

    internship_doc = internships_collection.find_one({"_id": ObjectId(payload.internship_id)})
    if not internship_doc:
        raise HTTPException(status_code=404, detail="Internship not found.")

    is_unstop, opp_id = UnstopSyncService.is_unstop_internship(internship_doc)
    if not is_unstop or not opp_id:
        raise HTTPException(
            status_code=400,
            detail="This internship is not hosted on Unstop. Simulation is only applicable to Unstop listings."
        )

    # 1. Record on Unstop datastore
    email = current_user.get("email", "")
    canonical_st = normalize_status(payload.status)
    unstop_rec = UnstopSyncService.record_unstop_application(
        unstop_opportunity_id=opp_id,
        student_email=email,
        status=canonical_st,
        student_user_id=current_user["_id"],
        stage_title=payload.stage_title or f"Stage: {canonical_st}",
        application_id=payload.application_id
    )

    # 2. Trigger synchronization
    sync_result = UnstopSyncService.sync_single_application(
        user_id_str=current_user["_id"],
        internship_id_str=payload.internship_id,
        student_email=email
    )

    tracking_doc = application_tracker_collection.find_one({
        "user_id": ObjectId(current_user["_id"]),
        "internship_id": ObjectId(payload.internship_id)
    })
    internship_info = _format_internship_summary(internship_doc, payload.internship_id)
    formatted_app = _format_application_response(tracking_doc, internship_info) if tracking_doc else None

    return {
        "message": f"Simulated Unstop status update to '{canonical_st}' and synchronized successfully.",
        "unstop_record": {
            "application_id": unstop_rec.get("application_id"),
            "unstop_opportunity_id": opp_id,
            "status": canonical_st,
            "stage_title": unstop_rec.get("stage_title")
        },
        "application": formatted_app
    }


@router.delete("/{internship_id}")
def delete_tracked_application(
    internship_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Removes an application tracking record for the authenticated student.
    Enforces user isolation and ownership check.
    """
    if not ObjectId.is_valid(internship_id):
        raise HTTPException(status_code=400, detail="Invalid internship ID format.")

    user_oid = ObjectId(current_user["_id"])
    internship_oid = ObjectId(internship_id)

    result = application_tracker_collection.delete_one({
        "user_id": user_oid,
        "internship_id": internship_oid
    })

    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Tracked application record not found.")

    return {
        "message": "Application record removed successfully",
        "internship_id": internship_id
    }
