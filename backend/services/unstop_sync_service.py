import re
from datetime import datetime
from typing import Optional, Dict, Any, Tuple, List
from bson import ObjectId

from database.mongodb import (
    application_tracker_collection,
    internships_collection,
    unstop_applications_collection,
    users_collection
)

# Normalization mapping from Unstop stage/status terms to canonical statuses
UNSTOP_TO_CANONICAL_STATUS = {
    # Applied / Submitted
    "applied": "Applied",
    "application_submitted": "Applied",
    "application submitted": "Applied",
    "registered": "Applied",
    "registration_done": "Applied",
    "under_review": "Applied",
    "under review": "Applied",
    "in_review": "Applied",
    "in review": "Applied",
    "submitted": "Applied",
    "pending_review": "Applied",

    # Interview / Shortlisted
    "shortlisted": "Interview",
    "assessment": "Interview",
    "online_test": "Interview",
    "screening": "Interview",
    "round_1": "Interview",
    "round_2": "Interview",
    "round_3": "Interview",
    "technical_round": "Interview",
    "hr_round": "Interview",
    "interview_scheduled": "Interview",
    "interview scheduled": "Interview",
    "interview": "Interview",
    "in_discussion": "Interview",

    # Offer Received
    "offered": "Offer Received",
    "offer_received": "Offer Received",
    "offer received": "Offer Received",
    "offer_extended": "Offer Received",
    "offer extended": "Offer Received",
    "selected": "Offer Received",
    "hired": "Offer Received",
    "accepted": "Offer Received",

    # Rejected
    "rejected": "Rejected",
    "not_selected": "Rejected",
    "not selected": "Rejected",
    "disqualified": "Rejected",
    "unsuccessful": "Rejected",

    # Withdrawn
    "withdrawn": "Withdrawn",
    "cancelled": "Withdrawn",
    "opted_out": "Withdrawn",

    # Saved
    "saved": "Saved",
    "bookmarked": "Saved"
}


def normalize_unstop_status(raw_status: str) -> str:
    """Normalizes an Unstop status string into one of the 6 canonical statuses."""
    if not raw_status or not isinstance(raw_status, str):
        return "Applied"
    cleaned = raw_status.strip().lower().replace("-", "_")
    return UNSTOP_TO_CANONICAL_STATUS.get(cleaned, "Applied")


class UnstopSyncService:
    """
    Manages synchronization between student applications on our platform
    and their official application lifecycle on Unstop.
    """

    @staticmethod
    def extract_unstop_opportunity_id(internship: dict) -> Optional[str]:
        """
        Extracts Unstop Opportunity ID from source metadata or application URL.
        """
        if not internship:
            return None

        # 1. From source metadata
        src = internship.get("source") or {}
        if src.get("name") == "UNSTOP_JOBS" and src.get("source_id"):
            return str(src["source_id"]).strip()

        # 2. From application_url
        app_url = internship.get("application_url") or src.get("source_url") or ""
        if "unstop.com" in app_url:
            # Pattern 1: unstop.com/internships/<slug>-<id>
            match = re.search(r"unstop\.com/internships/[a-zA-Z0-9_\-]+-(\d+)", app_url)
            if match:
                return match.group(1)
            # Pattern 2: unstop.com/o/<id> or unstop.com/opportunity/<id> or /internships/<id>
            match = re.search(r"unstop\.com/(?:internships|opportunity|o)/(\d+)", app_url)
            if match:
                return match.group(1)
            # Pattern 3: trailing digits
            match = re.search(r"-(\d{5,9})(?:[/?#]|$)", app_url)
            if match:
                return match.group(1)

        return None

    @classmethod
    def is_unstop_internship(cls, internship: dict) -> Tuple[bool, Optional[str]]:
        """
        Determines if an internship listing is sourced from or hosted on Unstop.
        """
        opp_id = cls.extract_unstop_opportunity_id(internship)
        if opp_id:
            return True, opp_id

        src = internship.get("source") or {}
        if src.get("name") == "UNSTOP_JOBS":
            return True, str(src.get("source_id", ""))

        app_url = internship.get("application_url") or src.get("source_url") or ""
        if "unstop.com" in app_url:
            return True, None

        return False, None

    @classmethod
    def record_unstop_application(
        cls,
        unstop_opportunity_id: str,
        student_email: str,
        status: str = "Applied",
        student_user_id: Optional[str] = None,
        stage_title: Optional[str] = None,
        application_id: Optional[str] = None,
        applied_at: Optional[str] = None
    ) -> dict:
        """
        Registers or updates an application record in the Unstop Application datastore.
        This represents the external source of truth on the Unstop portal.
        """
        now_iso = datetime.utcnow().isoformat()
        clean_email = student_email.strip().lower()
        opp_id_str = str(unstop_opportunity_id).strip()
        canonical_status = normalize_unstop_status(status)

        if not application_id:
            application_id = f"UNS-{opp_id_str}-{abs(hash(clean_email)) % 100000:05d}"

        if not applied_at:
            applied_at = now_iso

        existing = unstop_applications_collection.find_one({
            "unstop_opportunity_id": opp_id_str,
            "student_email": clean_email
        })

        history_entry = {
            "status": canonical_status,
            "raw_status": status,
            "stage_title": stage_title or f"Stage: {canonical_status}",
            "timestamp": now_iso
        }

        if existing:
            history = existing.get("history", [])
            history.append(history_entry)
            update_fields = {
                "unstop_status": status,
                "canonical_status": canonical_status,
                "stage_title": stage_title or existing.get("stage_title", f"Stage: {canonical_status}"),
                "last_updated_at": now_iso,
                "history": history
            }
            if application_id:
                update_fields["application_id"] = application_id
            if student_user_id:
                update_fields["student_user_id"] = str(student_user_id)

            unstop_applications_collection.update_one(
                {"_id": existing["_id"]},
                {"$set": update_fields}
            )
            return unstop_applications_collection.find_one({"_id": existing["_id"]})
        else:
            doc = {
                "unstop_opportunity_id": opp_id_str,
                "student_email": clean_email,
                "student_user_id": str(student_user_id) if student_user_id else None,
                "application_id": application_id,
                "unstop_status": status,
                "canonical_status": canonical_status,
                "stage_title": stage_title or f"Application {canonical_status}",
                "applied_at": applied_at,
                "last_updated_at": now_iso,
                "history": [history_entry]
            }
            res = unstop_applications_collection.insert_one(doc)
            doc["_id"] = res.inserted_id
            return doc

    @classmethod
    def fetch_unstop_application(
        cls,
        unstop_opportunity_id: str,
        student_email: Optional[str] = None,
        student_user_id: Optional[str] = None,
        application_ref: Optional[str] = None
    ) -> Optional[dict]:
        """
        Looks up a student's application status on Unstop.
        Matches by (opportunity_id + email), or (opportunity_id + user_id), or application_id.
        """
        opp_id_str = str(unstop_opportunity_id).strip()

        # 1. Match by application reference ID if provided
        if application_ref and application_ref.strip():
            found = unstop_applications_collection.find_one({
                "application_id": application_ref.strip()
            })
            if found:
                return found

        # 2. Match by email + opportunity ID
        if student_email and student_email.strip():
            found = unstop_applications_collection.find_one({
                "unstop_opportunity_id": opp_id_str,
                "student_email": student_email.strip().lower()
            })
            if found:
                return found

        # 3. Match by user ID + opportunity ID
        if student_user_id and str(student_user_id).strip():
            found = unstop_applications_collection.find_one({
                "unstop_opportunity_id": opp_id_str,
                "student_user_id": str(student_user_id).strip()
            })
            if found:
                return found

        return None

    @classmethod
    def sync_single_application(
        cls,
        user_id_str: str,
        internship_id_str: str,
        student_email: str
    ) -> Dict[str, Any]:
        """
        Performs full status synchronization with Unstop for an individual student internship.
        Strictly guarantees:
        - Prevents duplicate application tracking records.
        - Does NOT assume clicking 'Apply Now' means applied.
        - Clearly distinguishes verified Unstop sync from manual entry.
        - Never displays manual status as externally verified.
        """
        if not ObjectId.is_valid(user_id_str) or not ObjectId.is_valid(internship_id_str):
            return {
                "synced": False,
                "is_unstop": False,
                "error": "Invalid user ID or internship ID"
            }

        user_oid = ObjectId(user_id_str)
        internship_oid = ObjectId(internship_id_str)
        now_iso = datetime.utcnow().isoformat()

        internship_doc = internships_collection.find_one({"_id": internship_oid})
        if not internship_doc:
            return {
                "synced": False,
                "is_unstop": False,
                "error": "Internship not found in catalog"
            }

        is_unstop, opp_id = cls.is_unstop_internship(internship_doc)
        if not is_unstop or not opp_id:
            return {
                "synced": False,
                "is_unstop": False,
                "reason": "NOT_UNSTOP_HOSTED",
                "message": "This opportunity is not hosted on Unstop. Automatic synchronization is unavailable."
            }

        existing_track = application_tracker_collection.find_one({
            "user_id": user_oid,
            "internship_id": internship_oid
        })

        # Query Unstop datastore for official application record
        unstop_record = cls.fetch_unstop_application(
            unstop_opportunity_id=opp_id,
            student_email=student_email,
            student_user_id=user_id_str
        )

        if unstop_record:
            # Verified application found on Unstop!
            canonical_status = unstop_record.get("canonical_status") or normalize_unstop_status(
                unstop_record.get("unstop_status", "Applied")
            )
            applied_at = unstop_record.get("applied_at") or (
                existing_track.get("applied_at") if existing_track else now_iso
            )
            stage_title = unstop_record.get("stage_title") or f"Stage: {canonical_status}"
            app_ref_id = unstop_record.get("application_id", f"UNS-{opp_id}")

            update_fields: Dict[str, Any] = {
                "status": canonical_status,
                "status_source": "UNSTOP_SYNC",
                "is_verified": True,
                "sync_status": "SYNCHRONIZED",
                "sync_message": f"Verified and synchronized with Unstop ({stage_title})",
                "last_synced_at": now_iso,
                "applied_at": applied_at,
                "unstop_application_id": app_ref_id,
                "unstop_opportunity_id": opp_id,
                "updated_at": now_iso
            }

            if existing_track:
                application_tracker_collection.update_one(
                    {"_id": existing_track["_id"]},
                    {"$set": update_fields}
                )
                rec_id = str(existing_track["_id"])
                created_at = existing_track.get("created_at", now_iso)
                notes = existing_track.get("notes", "")
            else:
                # Student applied on Unstop; automatically create their tracking record
                doc = {
                    "user_id": user_oid,
                    "internship_id": internship_oid,
                    "notes": "",
                    "created_at": applied_at,
                    **update_fields
                }
                res = application_tracker_collection.insert_one(doc)
                rec_id = str(res.inserted_id)
                created_at = applied_at
                notes = ""

            return {
                "synced": True,
                "is_unstop": True,
                "is_verified": True,
                "status": canonical_status,
                "status_source": "UNSTOP_SYNC",
                "sync_status": "SYNCHRONIZED",
                "sync_message": f"Verified and synchronized with Unstop ({stage_title})",
                "last_synced_at": now_iso,
                "applied_at": applied_at,
                "unstop_application_id": app_ref_id,
                "application_id": rec_id,
                "message": f"Application status successfully synchronized with Unstop: '{canonical_status}'"
            }
        else:
            # No application record found on Unstop for this student
            # CRITICAL RULE: Do NOT assume clicking Apply Now means applied.
            # Do NOT mark as verified. Display clear unverified state and allow manual update.
            if existing_track:
                update_fields = {
                    "is_verified": False,
                    "status_source": "MANUAL",
                    "unstop_application_id": None,
                    "sync_status": "VERIFICATION_UNAVAILABLE",
                    "sync_message": "No submitted application found on Unstop for this account. Status is self-reported.",
                    "last_synced_at": now_iso
                }
                application_tracker_collection.update_one(
                    {"_id": existing_track["_id"]},
                    {"$set": update_fields}
                )
                current_status = existing_track.get("status", "Saved")
                rec_id = str(existing_track["_id"])
            else:
                current_status = None
                rec_id = None

            return {
                "synced": False,
                "is_unstop": True,
                "is_verified": False,
                "status": current_status,
                "status_source": "MANUAL" if existing_track else None,
                "sync_status": "VERIFICATION_UNAVAILABLE",
                "sync_message": "No submitted application found on Unstop for this account. Apply on Unstop using the official link, or update your status manually.",
                "last_synced_at": now_iso,
                "application_id": rec_id,
                "message": "No application found on Unstop for this student account. Automatic sync is unavailable."
            }

    @classmethod
    def sync_all_for_student(
        cls,
        user_id_str: str,
        student_email: str
    ) -> Dict[str, Any]:
        """
        Synchronizes all tracked Unstop applications for the authenticated student.
        """
        if not ObjectId.is_valid(user_id_str):
            return {"total_checked": 0, "synced_count": 0, "results": []}

        user_oid = ObjectId(user_id_str)
        tracked_records = list(application_tracker_collection.find({"user_id": user_oid}))

        results = []
        synced_count = 0
        unverified_count = 0

        for rec in tracked_records:
            internship_id_str = str(rec["internship_id"])
            sync_res = cls.sync_single_application(
                user_id_str=user_id_str,
                internship_id_str=internship_id_str,
                student_email=student_email
            )
            results.append({
                "internship_id": internship_id_str,
                **sync_res
            })
            if sync_res.get("synced"):
                synced_count += 1
            else:
                unverified_count += 1

        return {
            "total_checked": len(tracked_records),
            "synced_count": synced_count,
            "unverified_count": unverified_count,
            "results": results
        }

    @classmethod
    def handle_unstop_webhook(cls, event_data: dict) -> Dict[str, Any]:
        """
        Handles incoming real-time status update events from Unstop.
        When an employer reviews, shortlists, interviews, offers, or rejects a student on Unstop,
        Unstop posts to our webhook and the student's status on our website updates immediately.
        """
        opp_id = str(event_data.get("unstop_opportunity_id") or event_data.get("opportunity_id") or "").strip()
        student_email = str(event_data.get("student_email") or event_data.get("email") or "").strip().lower()
        raw_status = event_data.get("status") or event_data.get("application_status") or "Applied"
        stage_title = event_data.get("stage_title") or event_data.get("stage") or f"Stage: {raw_status}"
        application_id = event_data.get("application_id")

        if not opp_id or not student_email:
            return {"success": False, "error": "Missing unstop_opportunity_id or student_email"}

        canonical_status = normalize_unstop_status(raw_status)
        now_iso = datetime.utcnow().isoformat()

        # 1. Update/Record in Unstop Application datastore
        unstop_doc = cls.record_unstop_application(
            unstop_opportunity_id=opp_id,
            student_email=student_email,
            status=raw_status,
            stage_title=stage_title,
            application_id=application_id,
            applied_at=event_data.get("applied_at")
        )

        # 2. Locate student account in our system
        student_user = users_collection.find_one({"email": student_email})
        if not student_user:
            return {
                "success": True,
                "recorded_in_unstop": True,
                "updated_tracker": False,
                "notice": "Student account not registered on local platform yet; saved in Unstop registry."
            }

        user_oid = student_user["_id"]

        # 3. Locate matching internship document in catalog
        internship_doc = internships_collection.find_one({
            "$or": [
                {"source.source_id": opp_id},
                {"application_url": {"$regex": f"unstop\\.com/.*{opp_id}"}}
            ]
        })

        if not internship_doc:
            return {
                "success": True,
                "recorded_in_unstop": True,
                "updated_tracker": False,
                "notice": "Internship with specified Unstop opportunity ID not found in local catalog."
            }

        internship_oid = internship_doc["_id"]

        # 4. Upsert student's application tracking record
        existing = application_tracker_collection.find_one({
            "user_id": user_oid,
            "internship_id": internship_oid
        })

        applied_at = unstop_doc.get("applied_at") or now_iso
        update_fields = {
            "status": canonical_status,
            "status_source": "UNSTOP_SYNC",
            "is_verified": True,
            "sync_status": "SYNCHRONIZED",
            "sync_message": f"Real-time sync from Unstop: {stage_title}",
            "last_synced_at": now_iso,
            "applied_at": applied_at,
            "unstop_application_id": unstop_doc.get("application_id"),
            "unstop_opportunity_id": opp_id,
            "updated_at": now_iso
        }

        if existing:
            application_tracker_collection.update_one(
                {"_id": existing["_id"]},
                {"$set": update_fields}
            )
            app_id = str(existing["_id"])
        else:
            doc = {
                "user_id": user_oid,
                "internship_id": internship_oid,
                "notes": "",
                "created_at": applied_at,
                **update_fields
            }
            res = application_tracker_collection.insert_one(doc)
            app_id = str(res.inserted_id)

        return {
            "success": True,
            "recorded_in_unstop": True,
            "updated_tracker": True,
            "application_id": app_id,
            "status": canonical_status,
            "stage_title": stage_title,
            "message": f"Webhook processed: student status synchronized to '{canonical_status}'"
        }
