"""
Reprocess Empty Internship Requirements Idempotently
Safely inspects existing MongoDB internship documents with empty or missing
required_skills, extracts verified requirements across all 33 domains using
the unified extraction pipeline, and preserves original metadata (sources, URLs, etc.).
"""

import sys
import os
import argparse
from datetime import datetime, timezone

# Ensure backend root is on sys.path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from database.mongodb import internships_collection
from services.internship_ingestion.skill_extractor import analyze_skills_with_evidence

def reprocess_empty_internships(dry_run: bool = False, force_all: bool = False):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

    print("=" * 70)
    print("Idempotent Internship Requirement Extraction & Reprocessing")
    print(f"Mode: {'DRY RUN (No DB Writes)' if dry_run else 'LIVE UPDATE'}")
    print(f"Target: {'ALL Records' if force_all else 'Records with Empty/Missing required_skills'}")
    print("=" * 70, flush=True)

    if force_all:
        query = {"is_active": True}
    else:
        query = {
            "is_active": True,
            "$or": [
                {"required_skills": {"$size": 0}},
                {"required_skills": {"$exists": False}},
                {"required_skills": None}
            ]
        }

    total_target = internships_collection.count_documents(query)
    print(f"Found {total_target} eligible internship records to process.\n", flush=True)

    if total_target == 0:
        print("No eligible records found. Exiting.")
        return

    cursor = internships_collection.find(query)
    processed_count = 0
    updated_count = 0
    now_iso = datetime.now(timezone.utc).isoformat()

    results_by_domain = {}

    for doc in cursor:
        processed_count += 1
        doc_id = doc["_id"]
        title = doc.get("title", "")
        company = doc.get("company", "")
        description = doc.get("description", "")
        domain = doc.get("domain", "")
        source_info = doc.get("source", {})

        # Extract provided skills from raw data if available (e.g., tags from unstop)
        provided_skills = []
        raw_data = doc.get("raw_data") or {}
        if isinstance(raw_data, dict):
            raw_skills = raw_data.get("skills") or raw_data.get("tags") or []
            if isinstance(raw_skills, list):
                provided_skills = [s for s in raw_skills if isinstance(s, str)]

        # Analyze with domain-independent context-aware extraction
        analysis = analyze_skills_with_evidence(
            title=title,
            description=description,
            provided_skills=provided_skills,
            domain=domain
        )

        extracted_skills = analysis.get("required_skills", [])
        role_ctx = analysis.get("role_context", {})
        dom_name = role_ctx.get("industry") or domain or "Uncategorized"

        if dom_name not in results_by_domain:
            results_by_domain[dom_name] = {"processed": 0, "with_skills": 0}
        results_by_domain[dom_name]["processed"] += 1

        if extracted_skills:
            results_by_domain[dom_name]["with_skills"] += 1

        update_fields = {
            "required_skills": extracted_skills,
            "preferred_skills": analysis.get("preferred_skills", []),
            "skill_categories": analysis.get("skill_categories", {}),
            "role_context": role_ctx,
            "training_provided": analysis.get("training_provided", []),
            "eligibility_requirements": analysis.get("eligibility_requirements", []),
            "company_technologies": analysis.get("company_technologies", []),
            "skill_extraction_details": analysis.get("skill_extraction_details", []),
            "skill_analysis_metrics": analysis.get("metrics", {}),
            "requirements_status": "validated" if extracted_skills else "not_available",
            "last_reprocessed_at": now_iso
        }

        if not dry_run:
            internships_collection.update_one(
                {"_id": doc_id},
                {"$set": update_fields}
            )

        updated_count += 1
        status_tag = f"{len(extracted_skills)} skills" if extracted_skills else "0 skills (marked unavail)"
        print(f"[{processed_count}/{total_target}] {title[:32]:<32} @ {company[:20]:<20} -> {status_tag}", flush=True)

    print("\n" + "=" * 70)
    print(f"Reprocessing Complete!")
    print(f"Total Processed: {processed_count}")
    print(f"Total Updated: {updated_count}")
    print("\nBreakdown by Identified Industry / Domain:")
    for d, stats in sorted(results_by_domain.items(), key=lambda x: -x[1]["with_skills"]):
        print(f"  - {d}: {stats['with_skills']}/{stats['processed']} acquired extracted requirements")
    print("=" * 70)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Reprocess empty internship requirements safely.")
    parser.add_argument("--dry-run", action="store_true", help="Do not write updates to MongoDB.")
    parser.add_argument("--force-all", action="store_true", help="Reprocess all active records, not just empty ones.")
    args = parser.parse_args()

    reprocess_empty_internships(dry_run=args.dry_run, force_all=args.force_all)
