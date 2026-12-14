"""
Comprehensive Test Suite for Internship Deadline Validation and Lifecycle System
Covers all requirements:
1. Past deadline (expired)
2. Deadline today before closing time (open)
3. Deadline today after closing time (expired)
4. Future deadline (open)
5. Missing or invalid deadlines (unknown, not active)
6. Explicitly closed internships (closed, even if future deadline)
7. Extended or reopened deadlines confirmed by source (open)
8. Conflicting source status and deadline values
9. Timezone and date-boundary behavior (end-of-day date-only vs exact datetime)
10. Existing expired records after database synchronization (deduplication preservation)
11. Consistency across Dashboard, Internship Finder, recommendations, and Internship Details
"""

import sys
import os
from datetime import datetime, timedelta, timezone

# Ensure backend root is on path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from services.internship_lifecycle import (
    parse_deadline,
    evaluate_internship_status,
    is_open_for_applications,
    get_active_internships_query,
    get_local_now,
    APP_TIMEZONE,
)
from services.internship_ingestion.normalizer import normalize_internship_item
from services.recommendation import rank_personalized_recommendations


def test_1_deadline_in_the_past():
    """Requirement 6.1: A deadline in the past must be evaluated as expired and not active."""
    # Past date-only: 17 October 2026 (when current time is 26 October 2026)
    item = {
        "title": "Backend Intern",
        "company": "Past Corp",
        "deadline": "2026-10-17",
        "is_active": True,  # source claimed active
    }
    eval_res = evaluate_internship_status(item)
    assert eval_res["application_status"] == "expired", f"Expected 'expired', got {eval_res['application_status']}"
    assert eval_res["is_active"] is False, f"Expected is_active=False, got {eval_res['is_active']}"
    assert not is_open_for_applications(item), "Should not be open for applications"

    # Past datetime
    item_dt = {
        "title": "Backend Intern",
        "company": "Past Corp",
        "deadline": (get_local_now() - timedelta(days=2)).isoformat(),
        "is_active": True,
    }
    eval_dt = evaluate_internship_status(item_dt)
    assert eval_dt["application_status"] == "expired"
    assert eval_dt["is_active"] is False
    print("[PASS] Test 1 Passed: Past deadline correctly evaluated as expired")


def test_2_deadline_today_before_closing_time():
    """Requirement 6.2: A deadline today before its closing time is open."""
    now = get_local_now()
    future_today = now + timedelta(hours=3)
    item = {
        "title": "Today Morning Intern",
        "company": "Open Today Inc",
        "deadline": future_today.isoformat(),
    }
    eval_res = evaluate_internship_status(item)
    assert eval_res["application_status"] == "open", f"Expected 'open', got {eval_res['application_status']}"
    assert eval_res["is_active"] is True
    assert is_open_for_applications(item)
    print("[PASS] Test 2 Passed: Today's deadline before closing time is open")


def test_3_deadline_today_after_closing_time():
    """Requirement 6.3: A deadline today after its closing time is expired."""
    now = get_local_now()
    past_today = now - timedelta(hours=2)
    item = {
        "title": "Today Closed Intern",
        "company": "Closed Today Inc",
        "deadline": past_today.isoformat(),
    }
    eval_res = evaluate_internship_status(item)
    assert eval_res["application_status"] == "expired", f"Expected 'expired', got {eval_res['application_status']}"
    assert eval_res["is_active"] is False
    assert not is_open_for_applications(item)
    print("[PASS] Test 3 Passed: Today's deadline after closing time is expired")


def test_4_future_deadline():
    """Requirement 6.4: A future deadline is open and active."""
    now = get_local_now()
    future_date = (now + timedelta(days=15)).strftime("%Y-%m-%d")
    item = {
        "title": "Future Intern",
        "company": "Future Corp",
        "deadline": future_date,
    }
    eval_res = evaluate_internship_status(item)
    assert eval_res["application_status"] == "open", f"Expected 'open', got {eval_res['application_status']}"
    assert eval_res["is_active"] is True
    assert is_open_for_applications(item)
    print("[PASS] Test 4 Passed: Future deadline is open and active")


def test_5_missing_or_invalid_deadlines():
    """Requirement 6.5: Missing or invalid deadlines must be treated as unknown, not active or expired."""
    test_cases = [
        {"deadline": None},
        {"deadline": ""},
        {"deadline": "   "},
        {"deadline": "not-a-valid-date-ever"},
        {"deadline": "TBD"},
    ]
    for case in test_cases:
        item = {
            "title": "Unknown Deadline Intern",
            "company": "Mystery Corp",
            "is_active": True,  # should not trick into active
            **case
        }
        eval_res = evaluate_internship_status(item)
        assert eval_res["application_status"] == "unknown", f"Expected 'unknown' for {case}, got {eval_res['application_status']}"
        assert eval_res["is_active"] is False, f"Expected is_active=False for {case}, got {eval_res['is_active']}"
        assert not is_open_for_applications(item), f"Should not be open for applications: {case}"
    print("[PASS] Test 5 Passed: Missing or invalid deadlines treated as unknown (never active)")


def test_6_explicitly_closed_internships():
    """Requirement 6.6: An explicitly closed internship must be closed even if deadline is in the future."""
    now = get_local_now()
    future_date = (now + timedelta(days=30)).strftime("%Y-%m-%d")

    closed_variants = [
        {"application_status": "closed"},
        {"status": "closed"},
        {"is_active": False},
        {"raw_status": "inactive"},
        {"reg_status": "closed"},
    ]

    for variant in closed_variants:
        item = {
            "title": "Closed Early Intern",
            "company": "Full Seats Corp",
            "deadline": future_date,  # future deadline!
            **variant
        }
        eval_res = evaluate_internship_status(item)
        assert eval_res["application_status"] == "closed", f"Expected 'closed' for {variant}, got {eval_res['application_status']}"
        assert eval_res["is_active"] is False
        assert not is_open_for_applications(item)
    print("[PASS] Test 6 Passed: Explicitly closed internships are closed despite future deadline")


def test_7_extended_or_reopened_deadlines():
    """Requirement 6.7: Extended or reopened deadlines confirmed by source are classified as open."""
    now = get_local_now()
    past_date = (now - timedelta(days=5)).strftime("%Y-%m-%d")
    extended_future_date = (now + timedelta(days=10)).strftime("%Y-%m-%d")

    # Case A: Existing record was expired, incoming update has extended future deadline
    existing_record = {
        "_id": "dummy_id_1",
        "title": "Dev Intern",
        "company": "Tech Corp",
        "deadline": past_date,
        "application_status": "expired",
        "is_active": False,
    }

    incoming_update = {
        "title": "Dev Intern",
        "company": "Tech Corp",
        "deadline": extended_future_date,
        "is_active": True,
    }

    eval_res = evaluate_internship_status(incoming_update, existing_record=existing_record)
    assert eval_res["application_status"] == "open", f"Expected 'open' after extension, got {eval_res['application_status']}"
    assert eval_res["is_active"] is True

    # Case B: Reopened flag / status confirmed by source
    reopened_item = {
        "title": "Dev Intern",
        "company": "Tech Corp",
        "deadline": extended_future_date,
        "application_status": "reopened",
    }
    eval_re = evaluate_internship_status(reopened_item)
    assert eval_re["application_status"] == "open"
    assert eval_re["is_active"] is True
    print("[PASS] Test 7 Passed: Extended or reopened deadlines successfully recognized as open")


def test_8_conflicting_source_status_and_deadline():
    """Requirement 6.8: Conflicting source status and deadline values handled correctly."""
    now = get_local_now()

    # Conflict 1: Source says active=True / status="open", but deadline has passed without extension
    conflict_past = {
        "title": "Stale Listing",
        "company": "Lag Corp",
        "is_active": True,
        "application_status": "open",
        "deadline": (now - timedelta(days=3)).strftime("%Y-%m-%d"),
    }
    eval_1 = evaluate_internship_status(conflict_past)
    assert eval_1["application_status"] == "expired", "Passed deadline must take precedence over optimistic active source flag"
    assert eval_1["is_active"] is False

    # Conflict 2: Source says closed, but deadline is in future -> Must respect closed status
    conflict_future_closed = {
        "title": "Early Filled Position",
        "company": "Rapid Corp",
        "is_active": False,
        "status": "closed",
        "deadline": (now + timedelta(days=20)).strftime("%Y-%m-%d"),
    }
    eval_2 = evaluate_internship_status(conflict_future_closed)
    assert eval_2["application_status"] == "closed", "Explicit closed status must take precedence over future deadline"
    assert eval_2["is_active"] is False
    print("[PASS] Test 8 Passed: Conflicting source status and deadline values handled accurately")


def test_9_timezone_and_date_boundary_behavior():
    """Requirement 6.9: Date-only deadline expires at end-of-day (23:59:59.999999) in applicable timezone."""
    now = get_local_now()
    today_str = now.strftime("%Y-%m-%d")

    # Date-only for today: Should still be OPEN at any time before 23:59:59.999999 today
    parsed_dt, is_date_only, is_parseable = parse_deadline(today_str)
    assert is_parseable is True
    assert is_date_only is True
    assert parsed_dt.hour == 23 and parsed_dt.minute == 59 and parsed_dt.second == 59

    item_today = {"deadline": today_str}
    eval_today = evaluate_internship_status(item_today)
    assert eval_today["application_status"] == "open", "Date-only deadline for today should remain open until end-of-day"
    assert eval_today["is_active"] is True

    # Date-only for yesterday: Must be EXPIRED
    yesterday_str = (now - timedelta(days=1)).strftime("%Y-%m-%d")
    item_yesterday = {"deadline": yesterday_str}
    eval_yest = evaluate_internship_status(item_yesterday)
    assert eval_yest["application_status"] == "expired"
    assert eval_yest["is_active"] is False

    # Datetime with timezone offset:
    two_hours_ago = now - timedelta(hours=2)
    dt_str = two_hours_ago.isoformat()
    parsed_exact, is_date_only_exact, is_parseable_exact = parse_deadline(dt_str)
    assert is_parseable_exact is True
    assert is_date_only_exact is False
    eval_exact = evaluate_internship_status({"deadline": dt_str})
    assert eval_exact["application_status"] == "expired"
    assert eval_exact["is_active"] is False
    print("[PASS] Test 9 Passed: Timezone and end-of-day date-boundary behavior validated")


def test_10_deduplication_preserves_expired_status():
    """Requirement 6.10: Deduplication engine does not overwrite expired records with default active."""
    now = get_local_now()
    past_date = (now - timedelta(days=7)).strftime("%Y-%m-%d")

    existing_record = {
        "_id": "existing_mongo_id_101",
        "title": "Frontend Developer Intern",
        "company": "Design Studio",
        "location": "Remote",
        "domain": "Web Development",
        "deadline": past_date,
        "raw_deadline": past_date,
        "application_status": "expired",
        "lifecycle_status": "published",
        "is_active": False,
    }

    # Incoming sync item without extension
    incoming_item = {
        "title": "Frontend Developer Intern",
        "company": "Design Studio",
        "location": "Remote",
        "domain": "Web Development",
        "deadline": past_date,
        "is_active": True,  # source scraper defaulted to True
    }

    # Status evaluation with existing record context
    merged_eval = evaluate_internship_status(incoming_item, existing_record=existing_record)
    assert merged_eval["is_active"] is False, "Merged record must NOT be revived to active"
    assert merged_eval["application_status"] == "expired", "Merged record must retain expired status"

    # Also test normalization layer
    normalized = normalize_internship_item(incoming_item, source_name="SCRAPER", source_type="api")
    assert normalized["is_active"] is False
    assert normalized["application_status"] == "expired"
    print("[PASS] Test 10 Passed: Deduplication and sync cycles preserve expired status without reactivation")


def test_11_recommendation_and_query_consistency():
    """Requirement 6.11: Consistency across Recommendation Engine, Active Queries, and Filters."""
    now = get_local_now()

    # Centralized MongoDB query filter test
    active_query = get_active_internships_query()
    assert active_query["is_active"] is True
    assert "$nin" in active_query["application_status"]
    assert "expired" in active_query["application_status"]["$nin"]
    assert "closed" in active_query["application_status"]["$nin"]

    # Recommendation service ranking test
    sample_recommendations = [
        {
            "internship_id": "int_active_1",
            "title": "AI Research Intern",
            "company": "DeepMind Partner",
            "deadline": (now + timedelta(days=14)).isoformat(),
            "match_score": 95.0,
            "required_skills": ["Python", "PyTorch"],
        },
        {
            "internship_id": "int_expired_2",
            "title": "NLP Intern",
            "company": "Old Corp",
            "deadline": (now - timedelta(days=5)).isoformat(),
            "match_score": 90.0,
            "required_skills": ["Python", "Transformers"],
        },
        {
            "internship_id": "int_unknown_3",
            "title": "Robotics Intern",
            "company": "Unknown Corp",
            "deadline": None,
            "match_score": 85.0,
            "required_skills": ["ROS", "C++"],
        }
    ]

    ranked = rank_personalized_recommendations(sample_recommendations)
    assert len(ranked) == 3

    # Check active item
    item_active = next(r for r in ranked if r["internship_id"] == "int_active_1")
    assert item_active["is_active"] is True
    assert item_active["application_status"] == "open"
    assert "deadline_display" in item_active

    # Check expired item
    item_expired = next(r for r in ranked if r["internship_id"] == "int_expired_2")
    assert item_expired["is_active"] is False
    assert item_expired["application_status"] == "expired"

    # Check unknown item
    item_unknown = next(r for r in ranked if r["internship_id"] == "int_unknown_3")
    assert item_unknown["is_active"] is False
    assert item_unknown["application_status"] == "unknown"

    # Filtered active-only list should contain only int_active_1
    active_only = [r for r in ranked if r.get("is_active") and r.get("application_status") == "open"]
    assert len(active_only) == 1
    assert active_only[0]["internship_id"] == "int_active_1"

    print("[PASS] Test 11 Passed: Recommendation ranking and active filtering are 100% consistent")


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("RUNNING INTERNSHIP DEADLINE VALIDATION TEST SUITE")
    print("=" * 60 + "\n")

    test_1_deadline_in_the_past()
    test_2_deadline_today_before_closing_time()
    test_3_deadline_today_after_closing_time()
    test_4_future_deadline()
    test_5_missing_or_invalid_deadlines()
    test_6_explicitly_closed_internships()
    test_7_extended_or_reopened_deadlines()
    test_8_conflicting_source_status_and_deadline()
    test_9_timezone_and_date_boundary_behavior()
    test_10_deduplication_preserves_expired_status()
    test_11_recommendation_and_query_consistency()

    print("\n" + "=" * 60)
    print("ALL 11 DEADLINE VALIDATION TESTS PASSED SUCCESSFULLY!")
    print("=" * 60 + "\n")
