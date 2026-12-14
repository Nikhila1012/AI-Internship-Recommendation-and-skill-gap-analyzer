import re
from datetime import datetime
from typing import Dict, Any, Tuple, Optional
from database.mongodb import internships_collection

def normalize_text(text: str) -> str:
    """Normalize string by lowercasing and removing non-alphanumeric characters."""
    if not text:
        return ""
    return re.sub(r'[^a-z0-9]', '', text.lower())

def find_existing_internship(item: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Finds existing MongoDB document matching the item using multi-signal search.
    1. Exact source.name + source.source_id
    2. Exact title + company + location (case insensitive)
    3. Exact application_url (if present)
    4. Normalized compound match
    """
    src = item.get("source", {})
    src_name = src.get("name")
    src_id = src.get("source_id")

    # 1. Match by source name & source_id
    if src_name and src_id:
        existing = internships_collection.find_one({
            "source.name": src_name,
            "source.source_id": src_id
        })
        if existing:
            return existing

    # 2. Match by Application URL if available
    app_url = item.get("application_url", "").strip()
    if app_url and len(app_url) > 10:
        existing = internships_collection.find_one({"application_url": app_url})
        if existing:
            return existing

    # 3. Match by Exact Title + Company + Location
    title = item.get("title", "").strip()
    company = item.get("company", "").strip()
    location = item.get("location", "").strip()

    if title and company:
        query = {
            "title": {"$regex": f"^{re.escape(title)}$", "$options": "i"},
            "company": {"$regex": f"^{re.escape(company)}$", "$options": "i"}
        }
        if location:
            query["location"] = {"$regex": f"^{re.escape(location)}$", "$options": "i"}
        existing = internships_collection.find_one(query)
        if existing:
            return existing

    # 4. Normalized fuzzy compound search across recent documents
    norm_title = normalize_text(title)
    norm_company = normalize_text(company)

    if norm_title and norm_company:
        cursor = internships_collection.find({}, {"title": 1, "company": 1, "location": 1})
        for doc in cursor:
            doc_norm_title = normalize_text(doc.get("title", ""))
            doc_norm_company = normalize_text(doc.get("company", ""))
            if norm_company == doc_norm_company and norm_title == doc_norm_title:
                return internships_collection.find_one({"_id": doc["_id"]})

    return None

def upsert_internship(item: Dict[str, Any]) -> Tuple[str, str]:
    """
    Upserts internship into MongoDB collection.
    Returns ("inserted" | "updated", str(doc_id)).
    """
    now_iso = datetime.utcnow().isoformat()
    existing = find_existing_internship(item)

    if existing:
        doc_id = str(existing["_id"])
        
        # Centralized status evaluation combining existing context & incoming updates
        from services.internship_lifecycle import evaluate_internship_status
        status_info = evaluate_internship_status(item, existing_record=existing)

        # Build update delta
        update_fields: Dict[str, Any] = {
            "is_active": status_info["is_active"],
            "application_status": status_info["application_status"],
            "lifecycle_status": status_info["lifecycle_status"],
            "last_seen_at": now_iso,
            "last_updated_at": now_iso,
            "updated_at": now_iso
        }
        if status_info["deadline"]:
            update_fields["deadline"] = status_info["deadline"]
        if status_info["raw_deadline"]:
            update_fields["raw_deadline"] = status_info["raw_deadline"]
        if status_info["deadline_display"]:
            update_fields["deadline_display"] = status_info["deadline_display"]

        # Merge skills if incoming item has new ones
        existing_skills = set(existing.get("required_skills", []))
        incoming_skills = set(item.get("required_skills", []))
        merged_skills = sorted(list(existing_skills.union(incoming_skills)))
        update_fields["required_skills"] = merged_skills

        # Enrich description if incoming is longer
        if len(item.get("description", "")) > len(existing.get("description", "")):
            update_fields["description"] = item["description"]

        # Transfer structured skill categories, role context & taxonomy fields
        for field_key in [
            "primary_domain", "secondary_domains", "subdomain", "role_family", "role",
            "title_quality", "classification_confidence", "discovery_query", "taxonomy_version",
            "skill_categories", "role_context", "training_provided", "eligibility_requirements",
            "company_technologies", "description_hash", "skill_extraction_version",
            "skill_extraction_status", "skill_extraction_method"
        ]:
            if item.get(field_key):
                update_fields[field_key] = item[field_key]

        # Preserve application URL if missing in existing
        if not existing.get("application_url") and item.get("application_url"):
            update_fields["application_url"] = item["application_url"]

        # Preserve or update posted_at
        if item.get("posted_at"):
            update_fields["posted_at"] = item["posted_at"]

        # Append source metadata to sources list if not present
        sources_list = existing.get("sources", [])
        new_src = item.get("source", {})
        src_exists = any(
            s.get("name") == new_src.get("name") and s.get("source_id") == new_src.get("source_id")
            for s in sources_list if isinstance(s, dict)
        )
        if not src_exists and new_src:
            sources_list.append(new_src)
            update_fields["sources"] = sources_list

        internships_collection.update_one(
            {"_id": existing["_id"]},
            {"$set": update_fields}
        )
        return "updated", doc_id
    else:
        # Insert new internship document
        result = internships_collection.insert_one(item)
        return "inserted", str(result.inserted_id)
