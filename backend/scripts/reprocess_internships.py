import sys
from datetime import datetime, timezone
from database.mongodb import internships_collection
from services.internship_ingestion.skill_extractor import analyze_skills_with_evidence

def reprocess_all_internships():
    """
    Reprocesses all active internships in MongoDB with the new generalized 5-category,
    role-context-aware skill extraction engine. Updates required_skills, skill_categories,
    role_context, training_provided, eligibility_requirements, and company_technologies.
    """
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    print("[Reprocess] Starting reprocessing of all active internships in MongoDB...", flush=True)

    cursor = internships_collection.find({"is_active": True})
    total_count = internships_collection.count_documents({"is_active": True})
    
    processed = 0
    updated = 0

    for doc in cursor:
        doc_id = doc["_id"]
        title = doc.get("title", "")
        company = doc.get("company", "")
        description = doc.get("description", "")
        domain = doc.get("domain", "")

        # Re-run context-aware skill extraction
        skill_analysis = analyze_skills_with_evidence(
            title=title,
            description=description,
            provided_skills=doc.get("required_skills", []),
            domain=domain
        )

        update_fields = {
            "required_skills": skill_analysis["required_skills"],
            "preferred_skills": skill_analysis["preferred_skills"],
            "skill_categories": skill_analysis.get("skill_categories", {}),
            "role_context": skill_analysis.get("role_context", {}),
            "training_provided": skill_analysis.get("training_provided", []),
            "eligibility_requirements": skill_analysis.get("eligibility_requirements", []),
            "company_technologies": skill_analysis.get("company_technologies", []),
            "skill_extraction_details": skill_analysis.get("skill_extraction_details", []),
            "skill_analysis_metrics": skill_analysis["metrics"],
            "last_reprocessed_at": datetime.now(timezone.utc).isoformat()
        }

        result = internships_collection.update_one(
            {"_id": doc_id},
            {"$set": update_fields}
        )

        processed += 1
        if result.modified_count > 0:
            updated += 1

        print(f"[{processed}/{total_count}] Reprocessed: '{title}' @ '{company}' -> {len(skill_analysis['required_skills'])} Required Skills", flush=True)

    print(f"\n[Reprocess Complete] Total Processed: {processed}, Modified: {updated}", flush=True)

if __name__ == "__main__":
    reprocess_all_internships()
