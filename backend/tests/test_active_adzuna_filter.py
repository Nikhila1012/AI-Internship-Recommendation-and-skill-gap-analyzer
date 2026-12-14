import os
import sys
from datetime import datetime, timedelta, timezone
from services.internship_ingestion.sources.adzuna_source import AdzunaSource
from services.internship_ingestion.normalizer import normalize_internship_item
from services.internship_ingestion.sync_service import expire_stale_internships, deactivate_closed_and_stale_adzuna_internships
from routes.internships import get_internships
from database.mongodb import internships_collection

def test_adzuna_freshness_configuration():
    src = AdzunaSource()
    assert src.max_days_old == 30
    assert hasattr(src, "verify_listing_availability")

def test_adzuna_normalization_deadline_and_active():
    src = AdzunaSource()
    now_utc = datetime.now(timezone.utc)
    recent_created = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")

    mock_raw = {
        "id": "adzuna_test_active_999",
        "title": "Cloud Engineer Intern",
        "company": {"display_name": "Active Cloud Corp"},
        "location": {"display_name": "Bengaluru, India"},
        "category": {"label": "IT Jobs"},
        "description": "Active internship opportunity. Skills: Python, AWS, Docker.",
        "redirect_url": "https://adzuna.com/apply/active_999",
        "created": recent_created
    }

    norm = src.normalize_listing(mock_raw)
    assert norm["posted_at"] == recent_created
    assert norm["deadline"] is not None
    # Deadline should be roughly 30 days in the future
    deadline_dt = datetime.fromisoformat(norm["deadline"])
    assert deadline_dt > now_utc

    full_norm = normalize_internship_item(norm, source_name="ADZUNA_JOBS", source_type="api")
    assert full_norm["is_active"] is True
    assert full_norm["posted_at"] == recent_created

def test_expired_deadline_marked_inactive():
    src = AdzunaSource()
    # 60 days ago
    past_created = (datetime.now(timezone.utc) - timedelta(days=60)).strftime("%Y-%m-%dT%H:%M:%SZ")
    past_deadline = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()

    mock_raw = {
        "id": "adzuna_test_expired_888",
        "title": "Expired Engineer Intern",
        "company": {"display_name": "Expired Corp"},
        "location": {"display_name": "Bengaluru, India"},
        "category": {"label": "IT Jobs"},
        "description": "Expired internship. Skills: C++, Java.",
        "redirect_url": "https://adzuna.com/apply/expired_888",
        "created": past_created,
        "deadline": past_deadline
    }

    norm = src.normalize_listing(mock_raw)
    norm["deadline"] = past_deadline  # Past deadline
    full_norm = normalize_internship_item(norm, source_name="ADZUNA_JOBS", source_type="api")
    assert full_norm["is_active"] is False

def test_catalog_query_active_filtering():
    # Calling get_internships with active_only=True should only return documents where is_active is True
    res = get_internships(source_type="Adzuna", active_only=True, limit=50)
    for item in res["items"]:
        assert item.get("is_active") is True, f"Item {item.get('_id')} is marked inactive but returned in active catalog!"
        if item.get("deadline"):
            # Ensure deadline is not in the past
            now_iso = datetime.utcnow().isoformat()
            assert item["deadline"] >= now_iso, f"Item {item.get('_id')} has expired deadline {item['deadline']}!"

if __name__ == "__main__":
    test_adzuna_freshness_configuration()
    print("PASS: test_adzuna_freshness_configuration")
    test_adzuna_normalization_deadline_and_active()
    print("PASS: test_adzuna_normalization_deadline_and_active")
    test_expired_deadline_marked_inactive()
    print("PASS: test_expired_deadline_marked_inactive")
    test_catalog_query_active_filtering()
    print("PASS: test_catalog_query_active_filtering")
    print("\nALL ADZUNA ACTIVE FILTERING TESTS PASSED!")
