import os
from datetime import datetime, timedelta
from typing import Dict, Any, List
from database.mongodb import sync_logs_collection, internships_collection
from services.internship_ingestion.source_registry import source_registry
from services.internship_ingestion.normalizer import normalize_internship_item
from services.internship_ingestion.validator import validate_internship_item
from services.internship_ingestion.deduplicator import upsert_internship

CONFIDENCE_THRESHOLD = float(os.getenv("INTERNSHIP_CONFIDENCE_THRESHOLD", "0.65"))

def sync_single_source(source_name: str) -> Dict[str, Any]:
    """
    Synchronizes a single internship source adapter with MongoDB.
    Performs Fetch -> Source Extract -> Normalize -> Skill Extract & Evidence Check -> Validate -> Deduplicate -> Upsert.
    """
    source = source_registry.get_source(source_name)
    if not source:
        return {"status": "error", "message": f"Source '{source_name}' not found."}

    if not source.enabled:
        return {"status": "skipped", "message": f"Source '{source_name}' is currently disabled."}

    start_time = datetime.utcnow()
    start_iso = start_time.isoformat()
    source.status = "Syncing"

    fetched_count = 0
    inserted_count = 0
    updated_count = 0
    duplicate_count = 0
    rejected_count = 0

    # Skill Extraction Ingestion Metrics
    with_skills_count = 0
    zero_skills_count = 0
    total_required_skills_extracted = 0
    total_skills_rejected = 0

    errors = []

    try:
        raw_listings = source.fetch_raw_listings()
        fetched_count = len(raw_listings)

        for raw_item in raw_listings:
            try:
                # 1. Source-specific normalize
                mapped_item = source.normalize_listing(raw_item)
                # 2. General schema normalize & common skill extraction + domain validation
                normalized_doc = normalize_internship_item(mapped_item, source.source_name, source.source_type)

                # Track skill metrics
                req_skills = normalized_doc.get("required_skills", [])
                skill_metrics = normalized_doc.get("skill_analysis_metrics", {})
                if req_skills:
                    with_skills_count += 1
                    total_required_skills_extracted += len(req_skills)
                else:
                    zero_skills_count += 1

                total_skills_rejected += skill_metrics.get("rejected", 0)

                # 3. Quality Validation
                is_valid, reason = validate_internship_item(normalized_doc, min_confidence=CONFIDENCE_THRESHOLD)
                if not is_valid:
                    rejected_count += 1
                    continue

                # 4. Upsert with Deduplication
                action, doc_id = upsert_internship(normalized_doc)
                if action == "inserted":
                    inserted_count += 1
                elif action == "updated":
                    updated_count += 1
                    duplicate_count += 1

            except Exception as item_err:
                rejected_count += 1
                errors.append(f"Item error: {str(item_err)}")

        source.status = "Success"
        source.error_message = None

    except Exception as e:
        source.status = "Failed"
        source.error_message = str(e)
        errors.append(f"Global sync error: {str(e)}")

    end_time = datetime.utcnow()
    end_iso = end_time.isoformat()
    source.last_sync_at = end_iso

    # Update source internal metrics
    source.metrics = {
        "total_fetched": fetched_count,
        "total_inserted": inserted_count,
        "total_updated": updated_count,
        "total_duplicates": duplicate_count,
        "total_rejected": rejected_count,
        "internships_with_skills": with_skills_count,
        "internships_with_zero_skills": zero_skills_count,
        "total_required_skills_extracted": total_required_skills_extracted,
        "total_skills_rejected": total_skills_rejected
    }

    log_entry = {
        "source": source.source_name,
        "source_type": source.source_type,
        "started_at": start_iso,
        "completed_at": end_iso,
        "duration_seconds": round((end_time - start_time).total_seconds(), 2),
        "status": source.status.lower(),
        "fetched": fetched_count,
        "inserted": inserted_count,
        "updated": updated_count,
        "duplicates": duplicate_count,
        "rejected": rejected_count,
        "skill_metrics": source.metrics,
        "errors": errors[:10]  # Cap top 10 error strings
    }

    try:
        sync_logs_collection.insert_one(log_entry)
    except Exception as log_err:
        print(f"Sync log creation notice: {log_err}")

    return log_entry

def sync_all_sources() -> Dict[str, Any]:
    """
    Executes synchronization pipeline for all active/enabled external sources.
    Safe execution: failure of one source does not crash execution for others.
    """
    results = []
    enabled_sources = source_registry.get_enabled_sources()

    for source in enabled_sources:
        log_res = sync_single_source(source.source_name)
        results.append(log_res)

    expire_stale_internships()

    return {
        "message": "Multi-source synchronization complete",
        "total_sources_processed": len(results),
        "results": results
    }

def expire_stale_internships(stale_days: Optional[int] = None) -> Dict[str, int]:
    """
    Marks internships as inactive (is_active: False) and sets application_status if:
    1. Application deadline has passed (application_status: "expired").
    2. External API listings have not been seen recently in sync cycles (stale/disappeared).
    3. External API listings have a posting date older than the freshness window.
    """
    if stale_days is None:
        try:
            stale_days = int(os.getenv("INTERNSHIP_STALE_DAYS", "14"))
        except ValueError:
            stale_days = 14

    now = datetime.utcnow()
    now_iso = now.isoformat()
    cutoff_iso = (now - timedelta(days=stale_days)).isoformat()

    # 1. Centralized evaluation across all database records
    from services.internship_lifecycle import recalculate_database_internship_statuses
    recalc_metrics = recalculate_database_internship_statuses()

    # 2. Expire external API listings not seen in sync within stale window
    res_stale = internships_collection.update_many(
        {
            "last_seen_at": {"$lt": cutoff_iso},
            "source_type": {"$ne": "manual"},
            "is_active": True
        },
        {"$set": {"is_active": False, "application_status": "closed", "updated_at": now_iso}}
    )

    # 3. Expire listings with posted_at older than max freshness window
    res_posted = internships_collection.update_many(
        {
            "posted_at": {"$ne": None, "$lt": cutoff_iso},
            "source_type": {"$ne": "manual"},
            "is_active": True
        },
        {"$set": {"is_active": False, "application_status": "closed", "updated_at": now_iso}}
    )

    deactivated = {
        "expired_deadlines": recalc_metrics.get("status_distribution", {}).get("expired", 0),
        "recalculated_records": recalc_metrics.get("updated_records", 0),
        "stale_unseen": res_stale.modified_count,
        "old_posting_dates": res_posted.modified_count
    }
    print(f"[Ingestion Janitor] Expired stale internships: {deactivated}", flush=True)
    return deactivated

def deactivate_closed_and_stale_adzuna_internships(max_days_old: int = 30) -> Dict[str, Any]:
    """
    Specifically targets ADZUNA_JOBS to guarantee no closed or unavailable internships appear.
    Marks as inactive:
    - Listings created/posted before the max_days_old window (e.g. 2019-2024 or older than 30 days).
    - Listings whose deadline has passed.
    - Listings not seen in recent sync cycles.
    """
    now = datetime.utcnow()
    now_iso = now.isoformat()
    cutoff_iso = (now - timedelta(days=max_days_old)).isoformat()

    # Deactivate Adzuna listings that have passed deadline or are older than cutoff
    query = {
        "source.name": "ADZUNA_JOBS",
        "is_active": True,
        "$or": [
            {"deadline": {"$ne": None, "$lt": now_iso}},
            {"posted_at": {"$ne": None, "$lt": cutoff_iso}},
            {"last_seen_at": {"$lt": (now - timedelta(days=7)).isoformat()}}
        ]
    }

    result = internships_collection.update_many(
        query,
        {"$set": {"is_active": False, "application_status": "closed", "updated_at": now_iso}}
    )

    print(f"[Adzuna Cleaner] Deactivated {result.modified_count} closed/unavailable Adzuna internships", flush=True)
    return {
        "deactivated_count": result.modified_count,
        "timestamp": now_iso
    }

