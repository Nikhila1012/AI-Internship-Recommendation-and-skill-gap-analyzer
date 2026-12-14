import os
import sys
from datetime import datetime
from typing import Dict, Any, List

# Add parent backend directory to path if needed
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from database.mongodb import internships_collection
from services.internship_ingestion.skill_extractor import analyze_skills_with_evidence

def reprocess_all_internships() -> Dict[str, Any]:
    """
    Safely reprocesses all existing internship documents in MongoDB using the hardened,
    context-aware skill extraction and validation pipeline.

    Preserves: title, company, location, description, application_url, source metadata.
    Updates: required_skills, preferred_skills, skill_analysis_metrics, updated_at.
    """
    cursor = internships_collection.find({})
    total_docs = 0
    reprocessed_docs = 0
    with_skills_count = 0
    zero_skills_count = 0
    total_skills_accepted = 0
    total_skills_rejected = 0

    reprocessed_details = []

    for doc in cursor:
        total_docs += 1
        doc_id = doc["_id"]
        title = doc.get("title", "")
        company = doc.get("company", "")
        description = doc.get("description", "")
        domain = doc.get("domain", "")
        raw_existing_skills = doc.get("required_skills", [])

        # Run hardened skill extraction & evidence analysis
        analysis = analyze_skills_with_evidence(
            title=title,
            description=description,
            provided_skills=raw_existing_skills,
            domain=domain
        )

        new_required = analysis["required_skills"]
        new_preferred = analysis["preferred_skills"]
        metrics = analysis["metrics"]
        rejected = analysis["rejected_skills"]

        if new_required:
            with_skills_count += 1
            total_skills_accepted += len(new_required)
        else:
            zero_skills_count += 1

        total_skills_rejected += len(rejected)

        now_iso = datetime.utcnow().isoformat()

        # Update MongoDB document preserving all original core fields
        internships_collection.update_one(
            {"_id": doc_id},
            {
                "$set": {
                    "required_skills": new_required,
                    "preferred_skills": new_preferred,
                    "skill_analysis_metrics": metrics,
                    "last_updated_at": now_iso,
                    "updated_at": now_iso
                }
            }
        )
        reprocessed_docs += 1

        # Collect sample output details for reporting
        if len(reprocessed_details) < 15:
            reprocessed_details.append({
                "id": str(doc_id),
                "title": title,
                "company": company,
                "old_skills": raw_existing_skills,
                "new_required_skills": new_required,
                "rejected_skills_count": len(rejected)
            })

    report = {
        "status": "success",
        "total_documents_found": total_docs,
        "total_documents_reprocessed": reprocessed_docs,
        "internships_with_at_least_one_skill": with_skills_count,
        "internships_with_zero_skills": zero_skills_count,
        "total_skills_accepted": total_skills_accepted,
        "total_skills_rejected": total_skills_rejected,
        "sample_reprocessed_items": reprocessed_details
    }

    return report

if __name__ == "__main__":
    print("Starting MongoDB Internship Skill Reprocessing Migration...")
    report = reprocess_all_internships()
    print("\n================ MIGRATION REPORT ================")
    print(f"Total Documents Found:       {report['total_documents_found']}")
    print(f"Total Documents Reprocessed: {report['total_documents_reprocessed']}")
    print(f"Internships with Skills:     {report['internships_with_at_least_one_skill']}")
    print(f"Internships with 0 Skills:   {report['internships_with_zero_skills']}")
    print(f"Total Skills Accepted:       {report['total_skills_accepted']}")
    print(f"Total Skills Rejected:       {report['total_skills_rejected']}")
    print("==================================================\n")
