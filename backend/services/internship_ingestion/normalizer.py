from datetime import datetime
from typing import Dict, Any, List
from services.internship_ingestion.skill_extractor import analyze_skills_with_evidence
from services.internship_ingestion.internship_classifier import classify_internship, classify_domain
from services.internship_taxonomy.taxonomy_classifier import classify_internship_taxonomy
from services.internship_taxonomy.role_normalizer import derive_display_role_title
from services.internship_ingestion.description_cleaner import clean_html_description
from services.internship_lifecycle import evaluate_internship_status

def normalize_internship_item(
    raw_data: Dict[str, Any],
    source_name: str,
    source_type: str = "api"
) -> Dict[str, Any]:
    """
    Normalizes any input payload into the standard MongoDB Internship schema.
    Applies taxonomy classification, context-aware skill extraction, and domain validation.
    """
    now_iso = datetime.utcnow().isoformat()

    title = str(raw_data.get("title", "")).strip()
    company = str(raw_data.get("company", "")).strip()
    location = str(raw_data.get("location", "Remote")).strip()
    internship_type = str(raw_data.get("internship_type", "Full-Time")).strip()
    education = str(raw_data.get("education", "B.Tech / B.E / MCA / Any Degree")).strip()
    duration = str(raw_data.get("duration", "3 - 6 months")).strip()
    description = clean_html_description(str(raw_data.get("description", "")).strip())
    application_url = str(raw_data.get("application_url", "")).strip()
    source_id = str(raw_data.get("source_id", "")).strip()
    source_url = str(raw_data.get("source_url", application_url)).strip()
    discovery_query = str(raw_data.get("discovery_query", "internship")).strip()

    raw_skills = raw_data.get("required_skills", [])
    if isinstance(raw_skills, str):
        raw_skills = [raw_skills]

    raw_domain = raw_data.get("domain", "")

    # Taxonomy Classification
    tax_res = classify_internship_taxonomy(
        title=title,
        description=description,
        provided_skills=raw_skills,
        source_domain=raw_domain
    )

    domain = tax_res["primary_domain"]

    # Classify internship suitability using work arrangement and raw employment type signals
    emp_signal = f"{raw_data.get('employment_type', '')} {internship_type}".strip()
    is_intern, conf = classify_internship(title, description, emp_signal)

    # Context-aware required skill extraction & evidence analysis
    skill_analysis = analyze_skills_with_evidence(
        title=title,
        description=description,
        provided_skills=raw_skills,
        domain=domain
    )

    required_skills = skill_analysis["required_skills"]
    preferred_skills = skill_analysis["preferred_skills"]

    # Derive display role title while preserving original title
    display_role_title = derive_display_role_title(
        title=title,
        description=description,
        required_skills=required_skills,
        tax_result=tax_res
    )

    # Handle source metadata block
    source_meta = {
        "name": source_name,
        "source_id": source_id if source_id else f"{company}_{title}_{location}".replace(" ", "_"),
        "source_url": source_url
    }

    # Deadline, Status & Lifecycle processing via centralized validator
    posted_at = raw_data.get("posted_at") or raw_data.get("created", None)
    status_info = evaluate_internship_status(raw_data)

    deadline = status_info["deadline"]
    raw_deadline = status_info["raw_deadline"]
    deadline_display = status_info["deadline_display"]
    is_active = status_info["is_active"]
    application_status = status_info["application_status"]
    lifecycle_status = status_info["lifecycle_status"]

    return {
        "title": title,
        "display_role_title": display_role_title,
        "company": company,
        "location": location if location else "Remote",
        "internship_type": internship_type if internship_type else "Full-Time",
        "domain": domain,
        "primary_domain": tax_res["primary_domain"],
        "secondary_domains": tax_res["secondary_domains"],
        "subdomain": tax_res["subdomain"],
        "role_family": tax_res["role_family"],
        "role": tax_res["role"],
        "title_quality": tax_res["title_quality"],
        "classification_confidence": tax_res["classification_confidence"],
        "taxonomy_version": tax_res["taxonomy_version"],
        "discovery_query": discovery_query,
        "required_skills": required_skills,
        "preferred_skills": preferred_skills,
        "skill_categories": skill_analysis.get("skill_categories", {}),
        "role_context": skill_analysis.get("role_context", {}),
        "training_provided": skill_analysis.get("training_provided", []),
        "eligibility_requirements": skill_analysis.get("eligibility_requirements", []),
        "company_technologies": skill_analysis.get("company_technologies", []),
        "skill_extraction_details": skill_analysis.get("skill_extraction_details", []),
        "description_hash": skill_analysis.get("description_hash", ""),
        "skill_extraction_version": skill_analysis.get("skill_extraction_version", "v2"),
        "skill_extraction_status": skill_analysis.get("skill_extraction_status", "completed"),
        "skill_extraction_method": skill_analysis.get("skill_extraction_method", "rule_based"),
        "skill_analysis_metrics": skill_analysis["metrics"],
        "education": education,
        "duration": duration,
        "description": description,
        "application_url": application_url if application_url else source_url,
        "posted_at": posted_at,
        "deadline": deadline,
        "raw_deadline": raw_deadline,
        "deadline_display": deadline_display,
        "source": source_meta,
        "sources": [source_meta],
        "source_type": source_type,
        "internship_confidence": conf,
        "domain_confidence": tax_res["classification_confidence"],
        "is_active": is_active,
        "application_status": application_status,
        "lifecycle_status": lifecycle_status,
        "first_seen_at": now_iso,
        "last_seen_at": now_iso,
        "last_updated_at": now_iso,
        "created_at": now_iso,
        "updated_at": now_iso
    }
