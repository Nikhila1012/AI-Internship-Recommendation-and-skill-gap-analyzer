import re
from datetime import datetime, date, time, timezone, timedelta
from typing import Dict, Any, Optional, Tuple, List
from dateutil import parser as dateutil_parser

# Known date formats to support explicitly
DATE_ONLY_PATTERNS = [
    re.compile(r"^\d{4}-\d{2}-\d{2}$"),                     # 2026-10-26
    re.compile(r"^\d{1,2}[/-]\d{1,2}[/-]\d{4}$"),           # 26/10/2026, 26-10-2026, 10/26/2026
    re.compile(r"^\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4}$", re.IGNORECASE),  # 17 October 2026, 17 Oct 2026
    re.compile(r"^(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+\d{4}$", re.IGNORECASE)  # October 17, 2026
]

INVALID_DEADLINE_STRINGS = {
    "", "none", "null", "undefined", "tbd", "asap", "rolling", "open", "n/a", "na", "-", "--"
}

EXPLICIT_CLOSED_STATUSES = {
    "closed", "finished", "expired", "inactive", "archived", "ended", "cancelled", "completed"
}

EXPLICIT_OPEN_STATUSES = {
    "open", "active", "started", "live", "running", "published"
}

REOPENED_OR_EXTENDED_STATUSES = {
    "reopened", "extended", "re-opened"
}


def get_applicable_timezone() -> timezone:
    """
    Returns the system's local timezone (or UTC if unavailable).
    """
    try:
        local_tz = datetime.now().astimezone().tzinfo
        if local_tz is not None:
            return local_tz
    except Exception:
        pass
    return timezone.utc


APP_TIMEZONE = get_applicable_timezone()


def get_local_now() -> datetime:
    """
    Returns current datetime in the applicable timezone.
    """
    return datetime.now(get_applicable_timezone())


def is_date_only_format(val_str: str) -> bool:
    """
    Checks if a string represents a date without an explicit time component.
    """
    s = val_str.strip()
    for pat in DATE_ONLY_PATTERNS:
        if pat.match(s):
            return True
    # If no 'T' or ':' is present, treat as date-only
    if "T" not in s and ":" not in s:
        return True
    return False


def parse_deadline(
    raw_val: Any,
    default_tz: Optional[timezone] = None
) -> Tuple[Optional[datetime], bool, bool]:
    """
    Parses any raw deadline input into a timezone-aware datetime.

    Returns:
        (parsed_datetime, is_date_only, is_parseable)
        - parsed_datetime: Timezone-aware datetime or None if unparseable/missing.
        - is_date_only: True if input specified only a date (no time component).
        - is_parseable: True if valid date was successfully extracted.
    """
    if default_tz is None:
        default_tz = get_applicable_timezone()

    if raw_val is None:
        return None, False, False

    # Already a datetime object
    if isinstance(raw_val, datetime):
        if raw_val.tzinfo is None:
            dt = raw_val.replace(tzinfo=default_tz)
        else:
            dt = raw_val
        is_date_only = (raw_val.hour == 0 and raw_val.minute == 0 and raw_val.second == 0 and raw_val.microsecond == 0)
        return dt, is_date_only, True

    # Date object (without time)
    if isinstance(raw_val, date) and not isinstance(raw_val, datetime):
        # By definition date-only; will expire at end-of-day in applicable tz
        dt = datetime.combine(raw_val, time(23, 59, 59, 999999), tzinfo=default_tz)
        return dt, True, True

    # Numeric timestamp (seconds or milliseconds)
    if isinstance(raw_val, (int, float)):
        try:
            ts = float(raw_val)
            if ts > 1e11:  # milliseconds
                ts /= 1000.0
            dt = datetime.fromtimestamp(ts, tz=default_tz)
            return dt, False, True
        except Exception:
            return None, False, False

    # String representation
    s = str(raw_val).strip()
    if s.lower() in INVALID_DEADLINE_STRINGS:
        return None, False, False

    # Check for pure timestamp as string
    if s.isdigit():
        try:
            ts = float(s)
            if ts > 1e11:
                ts /= 1000.0
            dt = datetime.fromtimestamp(ts, tz=default_tz)
            return dt, False, True
        except Exception:
            return None, False, False

    date_only = is_date_only_format(s)

    try:
        # Standard ISO or textual parse via dateutil
        parsed_dt = dateutil_parser.parse(s)
        if parsed_dt.tzinfo is None:
            parsed_dt = parsed_dt.replace(tzinfo=default_tz)

        if date_only:
            # Set to end of day in the parsed/applicable timezone
            parsed_dt = datetime.combine(parsed_dt.date(), time(23, 59, 59, 999999), tzinfo=parsed_dt.tzinfo)

        return parsed_dt, date_only, True
    except Exception:
        return None, False, False


def extract_deadline_and_status_fields(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extracts all possible deadline, status, and extension fields from a document or payload.
    Identifies fields from various adapters (Unstop, Adzuna, Excel, Arbeitnow, Admin).
    """
    regn_reqs = data.get("regnRequirements") or {} if isinstance(data.get("regnRequirements"), dict) else {}
    source_meta = data.get("source") or {} if isinstance(data.get("source"), dict) else {}

    # 1. Deadline candidate fields
    raw_deadline = (
        data.get("deadline") or
        data.get("closing_date") or
        data.get("expiry_date") or
        data.get("end_date") or
        data.get("application_deadline") or
        data.get("last_date") or
        regn_reqs.get("end_regn_dt") or
        source_meta.get("deadline") or
        data.get("raw_deadline")
    )

    # 2. Status candidate fields
    raw_status = (
        data.get("application_status") or
        data.get("status") or
        regn_reqs.get("reg_status") or
        data.get("reg_status") or
        data.get("registration_status") or
        data.get("lifecycle_status")
    )

    # 3. Explicit is_active flag (if explicitly provided as boolean)
    explicit_is_active: Optional[bool] = None
    if "is_active" in data and isinstance(data["is_active"], bool):
        explicit_is_active = data["is_active"]

    # 4. Extension / Reopened flags
    is_extended = bool(
        data.get("is_extended") or
        data.get("extended") or
        data.get("deadline_extended") or
        regn_reqs.get("is_extended")
    )
    is_reopened = bool(
        data.get("is_reopened") or
        data.get("reopened") or
        regn_reqs.get("is_reopened")
    )

    # 5. Extended / Reopened deadline (if specified separately)
    extended_deadline = (
        data.get("extended_deadline") or
        data.get("reopened_deadline") or
        data.get("new_deadline")
    )

    return {
        "raw_deadline": raw_deadline,
        "raw_status": raw_status,
        "explicit_is_active": explicit_is_active,
        "is_extended": is_extended,
        "is_reopened": is_reopened,
        "extended_deadline": extended_deadline
    }


def format_display_date(dt: Optional[datetime], is_date_only: bool = False) -> Optional[str]:
    """
    Formats a datetime into a user-friendly display string.
    """
    if dt is None:
        return None
    if is_date_only or (dt.hour == 23 and dt.minute == 59 and dt.second == 59):
        return dt.strftime("%d %b %Y")
    return dt.strftime("%d %b %Y, %I:%M %p")


def evaluate_internship_status(
    internship: Dict[str, Any],
    current_time: Optional[datetime] = None,
    tz: Optional[timezone] = None,
    existing_record: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Centralized validation function that determines whether an internship is open for applications.
    
    Rules enforced:
    - Compares deadlines against current date/time using the correct timezone.
    - If only a date is available, treats deadline as expired once that date has passed in the applicable timezone (end of day).
    - An internship whose deadline has passed must NOT be classified as active unless reliable source data confirms extension or reopening.
    - Missing, invalid, or unparseable deadlines are treated as UNKNOWN (not automatically active or expired).
    - Distinguishes lifecycle status from application status.
    - If source explicitly indicates applications are closed, respects that even if deadline is missing.
    - Periodic synchronization does NOT overwrite a valid expired status with a default active status.
    """
    if tz is None:
        tz = get_applicable_timezone()

    if current_time is None:
        current_time = datetime.now(tz)
    elif current_time.tzinfo is None:
        current_time = current_time.replace(tzinfo=tz)

    extracted = extract_deadline_and_status_fields(internship)
    raw_deadline = extracted["raw_deadline"]
    raw_status = str(extracted["raw_status"]).strip().lower() if extracted["raw_status"] is not None else ""
    explicit_is_active = extracted["explicit_is_active"]
    is_extended = extracted["is_extended"]
    is_reopened = extracted["is_reopened"]
    extended_deadline_raw = extracted["extended_deadline"]

    # Consider existing record context to prevent sync overwriting valid expired/closed status
    if existing_record and not is_extended and not is_reopened:
        existing_status = existing_record.get("application_status")
        if existing_status in ["expired", "closed"] and not raw_deadline:
            # Retain existing expired/closed status
            return {
                "is_active": False,
                "application_status": existing_status,
                "lifecycle_status": existing_record.get("lifecycle_status", "archived"),
                "deadline": existing_record.get("deadline"),
                "raw_deadline": existing_record.get("raw_deadline"),
                "deadline_display": existing_record.get("deadline_display"),
                "is_deadline_passed": True if existing_status == "expired" else None,
                "is_extended_or_reopened": False,
                "status_reason": f"Preserved {existing_status} status from existing catalog record"
            }

    # 1. Check if source status confirms extension or reopening
    if raw_status in REOPENED_OR_EXTENDED_STATUSES:
        if "reopened" in raw_status:
            is_reopened = True
        if "extended" in raw_status:
            is_extended = True

    # 2. Parse the effective deadline (use extended deadline if available)
    target_deadline_raw = extended_deadline_raw if (is_extended or is_reopened) and extended_deadline_raw else raw_deadline
    parsed_dt, is_date_only, is_parseable = parse_deadline(target_deadline_raw, default_tz=tz)

    normalized_deadline: Optional[str] = None
    if parsed_dt is not None:
        normalized_deadline = parsed_dt.isoformat()

    display_date = format_display_date(parsed_dt, is_date_only)

    # 3. Check for explicit closed signals from the source
    if raw_status in EXPLICIT_CLOSED_STATUSES or explicit_is_active is False:
        # If source explicitly closed applications, respect that even if deadline was future or missing
        return {
            "is_active": False,
            "application_status": "closed",
            "lifecycle_status": "archived" if raw_status == "archived" else "published",
            "deadline": normalized_deadline,
            "raw_deadline": str(raw_deadline) if raw_deadline is not None else None,
            "deadline_display": display_date,
            "is_deadline_passed": (parsed_dt < current_time) if parsed_dt else None,
            "is_extended_or_reopened": False,
            "status_reason": "Source explicitly indicated applications are closed"
        }

    # 4. If deadline is parseable: evaluate against current_time
    if is_parseable and parsed_dt is not None:
        # Convert parsed_dt to same timezone as current_time for clean comparison
        parsed_in_tz = parsed_dt.astimezone(current_time.tzinfo)

        if parsed_in_tz < current_time:
            # Deadline in the past!
            # Check if reliable source data confirms it was extended or reopened
            if is_extended or is_reopened:
                # If an extended deadline was provided and has also passed, it's expired
                if extended_deadline_raw:
                    ext_dt, _, ext_valid = parse_deadline(extended_deadline_raw, default_tz=tz)
                    if ext_valid and ext_dt and ext_dt.astimezone(current_time.tzinfo) >= current_time:
                        return {
                            "is_active": True,
                            "application_status": "open",
                            "lifecycle_status": "published",
                            "deadline": ext_dt.isoformat(),
                            "raw_deadline": str(extended_deadline_raw),
                            "deadline_display": format_display_date(ext_dt),
                            "is_deadline_passed": False,
                            "is_extended_or_reopened": True,
                            "status_reason": "Deadline extended by source to future date"
                        }
                    else:
                        return {
                            "is_active": False,
                            "application_status": "expired",
                            "lifecycle_status": "published",
                            "deadline": normalized_deadline,
                            "raw_deadline": str(raw_deadline) if raw_deadline is not None else None,
                            "deadline_display": display_date,
                            "is_deadline_passed": True,
                            "is_extended_or_reopened": True,
                            "status_reason": "Extended deadline has also passed"
                        }
                else:
                    # Explicit reopening without specific end date: applications are open
                    return {
                        "is_active": True,
                        "application_status": "open",
                        "lifecycle_status": "published",
                        "deadline": normalized_deadline,
                        "raw_deadline": str(raw_deadline) if raw_deadline is not None else None,
                        "deadline_display": display_date,
                        "is_deadline_passed": True,
                        "is_extended_or_reopened": True,
                        "status_reason": "Source confirmed applications reopened"
                    }

            # Standard expired case
            return {
                "is_active": False,
                "application_status": "expired",
                "lifecycle_status": "published",
                "deadline": normalized_deadline,
                "raw_deadline": str(raw_deadline) if raw_deadline is not None else None,
                "deadline_display": display_date,
                "is_deadline_passed": True,
                "is_extended_or_reopened": False,
                "status_reason": f"Application deadline passed on {display_date}"
            }
        else:
            # Deadline is in the future!
            return {
                "is_active": True,
                "application_status": "open",
                "lifecycle_status": "published",
                "deadline": normalized_deadline,
                "raw_deadline": str(raw_deadline) if raw_deadline is not None else None,
                "deadline_display": display_date,
                "is_deadline_passed": False,
                "is_extended_or_reopened": is_extended or is_reopened,
                "status_reason": f"Applications open until {display_date}"
            }

    # 5. Deadline is missing, invalid, or unparseable:
    # Requirement: "Treat missing, invalid, or unparseable deadlines as unknown, not automatically active or expired."
    # "Avoid treating missing source status as proof that applications are open."
    # "Do not invent deadlines or assume that unknown deadlines are active."

    # Check if reliable source registration status explicitly confirms live applications:
    source_reg_status = (
        internship.get("regnRequirements", {}).get("reg_status") if isinstance(internship.get("regnRequirements"), dict) else None
    ) or internship.get("reg_status") or internship.get("registration_status")

    if source_reg_status and str(source_reg_status).strip().lower() in {"started", "live"}:
        return {
            "is_active": True,
            "application_status": "open",
            "lifecycle_status": "published",
            "deadline": None,
            "raw_deadline": str(raw_deadline) if raw_deadline is not None else None,
            "deadline_display": "Open / Rolling",
            "is_deadline_passed": None,
            "is_extended_or_reopened": is_extended or is_reopened,
            "status_reason": "Verified live source registration with unspecified deadline"
        }

    # Default for missing/invalid deadline without explicit live source proof: UNKNOWN
    return {
        "is_active": False,
        "application_status": "unknown",
        "lifecycle_status": "published" if explicit_is_active is not False else "archived",
        "deadline": None,
        "raw_deadline": str(raw_deadline) if raw_deadline is not None else None,
        "deadline_display": "Deadline Unspecified",
        "is_deadline_passed": None,
        "is_extended_or_reopened": is_extended or is_reopened,
        "status_reason": "Missing, invalid, or unparseable deadline"
    }



def is_open_for_applications(
    internship: Dict[str, Any],
    current_time: Optional[datetime] = None,
    tz: Optional[timezone] = None
) -> bool:
    """
    Centralized boolean helper determining whether an internship is currently open for applications.
    Returns True if open, False if expired, closed, or unknown.
    """
    res = evaluate_internship_status(internship, current_time=current_time, tz=tz)
    return res["is_active"] is True and res["application_status"] == "open"


def get_active_internships_query(now_iso: Optional[str] = None) -> Dict[str, Any]:
    """
    Generates a robust MongoDB query filter that strictly excludes expired,
    closed, and unknown opportunities from active queries.
    """
    if now_iso is None:
        now_iso = datetime.now(timezone.utc).isoformat()

    return {
        "is_active": True,
        "application_status": {"$in": ["open", "extended"]},
        "$or": [
            {"deadline": None},
            {"deadline": {"$gte": now_iso[:10]}}
        ]
    }


def recalculate_database_internship_statuses(
    collection=None,
    dry_run: bool = False
) -> Dict[str, Any]:
    """
    Reviews all existing internship records in the database, recalculates
    their effective status using the centralized validation logic, and updates
    stale statuses.
    
    Preserves historical records and does NOT delete any internship documents.
    """
    if collection is None:
        from database.mongodb import internships_collection
        collection = internships_collection

    now_dt = datetime.now(timezone.utc)
    now_iso = now_dt.isoformat()

    cursor = collection.find({})
    total_processed = 0
    updated_count = 0
    counts = {
        "open": 0,
        "expired": 0,
        "closed": 0,
        "unknown": 0
    }

    for doc in cursor:
        total_processed += 1
        status_info = evaluate_internship_status(doc, current_time=now_dt)
        app_status = status_info["application_status"]
        counts[app_status] = counts.get(app_status, 0) + 1

        # Check if status has changed or fields are missing
        needs_update = (
            doc.get("is_active") != status_info["is_active"] or
            doc.get("application_status") != status_info["application_status"] or
            doc.get("deadline_display") != status_info["deadline_display"] or
            (status_info["deadline"] and doc.get("deadline") != status_info["deadline"]) or
            ("raw_deadline" not in doc and status_info["raw_deadline"])
        )

        if needs_update and not dry_run:
            update_fields = {
                "is_active": status_info["is_active"],
                "application_status": status_info["application_status"],
                "lifecycle_status": status_info["lifecycle_status"],
                "deadline_display": status_info["deadline_display"],
                "last_status_audit_at": now_iso
            }
            if status_info["deadline"]:
                update_fields["deadline"] = status_info["deadline"]
            if status_info["raw_deadline"]:
                update_fields["raw_deadline"] = status_info["raw_deadline"]

            collection.update_one(
                {"_id": doc["_id"]},
                {"$set": update_fields}
            )
            updated_count += 1

    summary = {
        "total_processed": total_processed,
        "updated_records": updated_count,
        "status_distribution": counts,
        "active_opportunities": counts.get("open", 0),
        "timestamp": now_iso,
        "dry_run": dry_run
    }
    print(f"[Status Janitor] Recalculated {total_processed} internships: {summary}", flush=True)
    return summary

