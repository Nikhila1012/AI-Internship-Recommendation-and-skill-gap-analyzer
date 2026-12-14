import os
from dotenv import load_dotenv
from pymongo import MongoClient, ASCENDING, DESCENDING

load_dotenv()

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017/")

client = MongoClient(MONGODB_URI)

db = client["internship_recommendation_db"]

internships_collection = db["internships"]
student_profiles_collection = db["student_profiles"]
projects_collection = db["projects"]
users_collection = db["users"]

# New ingestion & monitoring collections
sync_logs_collection = db["internship_sync_logs"]
source_configs_collection = db["internship_source_configs"]

# Student Application Status Tracking collection
application_tracker_collection = db["application_tracker"]

# Unstop Application Records collection (simulates/records Unstop external application state)
unstop_applications_collection = db["unstop_applications"]


# Password Reset Tokens collection
password_resets_collection = db["password_resets"]


def init_indexes():
    """Create indexes for optimized lookup and deduplication."""
    try:
        # Compound source index
        internships_collection.create_index(
            [("source.name", ASCENDING), ("source.source_id", ASCENDING)],
            name="source_name_id_idx",
            sparse=True
        )
        # Deduplication search compound index
        internships_collection.create_index(
            [("title", ASCENDING), ("company", ASCENDING), ("location", ASCENDING)],
            name="title_company_location_idx"
        )
        # Filtering indexes
        internships_collection.create_index("application_url", name="app_url_idx", sparse=True)
        internships_collection.create_index("is_active", name="is_active_idx")
        internships_collection.create_index("application_status", name="app_status_idx")
        internships_collection.create_index(
            [("is_active", ASCENDING), ("application_status", ASCENDING)],
            name="active_app_status_idx"
        )
        internships_collection.create_index("domain", name="domain_idx")
        internships_collection.create_index("location", name="location_idx")
        internships_collection.create_index("internship_type", name="type_idx")
        internships_collection.create_index("source_type", name="source_type_idx")
        internships_collection.create_index("required_skills", name="req_skills_idx")
        internships_collection.create_index(
            [("is_active", ASCENDING), ("domain", ASCENDING)],
            name="active_domain_idx"
        )

        # Sync log indexes
        sync_logs_collection.create_index([("started_at", DESCENDING)], name="sync_started_idx")

        # Application tracker compound unique index on student user ID and internship ID
        application_tracker_collection.create_index(
            [("user_id", ASCENDING), ("internship_id", ASCENDING)],
            name="user_internship_unique_idx",
            unique=True
        )
        application_tracker_collection.create_index(
            [("user_id", ASCENDING), ("status", ASCENDING)],
            name="user_status_idx"
        )
        application_tracker_collection.create_index(
            [("user_id", ASCENDING), ("updated_at", DESCENDING)],
            name="user_updated_at_idx"
        )
        application_tracker_collection.create_index(
            [("unstop_application_id", ASCENDING)],
            name="unstop_app_id_idx",
            sparse=True
        )
        application_tracker_collection.create_index(
            [("user_id", ASCENDING), ("is_verified", ASCENDING)],
            name="user_verified_idx"
        )

        # Unstop applications indexes
        unstop_applications_collection.create_index(
            [("unstop_opportunity_id", ASCENDING), ("student_email", ASCENDING)],
            name="unstop_opp_email_idx",
            unique=True
        )
        unstop_applications_collection.create_index(
            [("application_id", ASCENDING)],
            name="unstop_application_id_unique_idx",
            unique=True
        )
        unstop_applications_collection.create_index(
            [("unstop_opportunity_id", ASCENDING), ("student_user_id", ASCENDING)],
            name="unstop_opp_user_idx"
        )

        # Password Reset Token indexes
        password_resets_collection.create_index(
            "token_hash",
            name="reset_token_hash_unique_idx",
            unique=True
        )
        password_resets_collection.create_index(
            [("email", ASCENDING), ("used", ASCENDING)],
            name="reset_email_used_idx"
        )
        password_resets_collection.create_index(
            [("user_id", ASCENDING), ("used", ASCENDING)],
            name="reset_user_id_used_idx"
        )
        password_resets_collection.create_index(
            "expires_at",
            name="reset_expires_at_idx"
        )
    except Exception as e:
        print(f"MongoDB index creation notice: {e}")


# Run index initialization
init_indexes()
