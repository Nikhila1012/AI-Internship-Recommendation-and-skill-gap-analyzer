from datetime import datetime
from bson import ObjectId
from database.mongodb import users_collection, student_profiles_collection
from services.auth_service import hash_password, is_profile_complete


def migrate_existing_profiles():
    print("Migrating and linking existing profiles to user accounts...")
    now_iso = datetime.now().isoformat()
    rahul_pid = ObjectId("6ab0b7f79a6cd25f0d962b79")
    rahul_profile = student_profiles_collection.find_one({"_id": rahul_pid})

    if rahul_profile:
        rahul_complete = is_profile_complete(rahul_profile)
        student_profiles_collection.update_one(
            {"_id": rahul_pid},
            {"$set": {"profile_completed": rahul_complete}}
        )

        existing_rahul = users_collection.find_one({"email": "rahul@example.com"})
        if not existing_rahul:
            uid = ObjectId()
            users_collection.insert_one({
                "_id": uid,
                "name": rahul_profile.get("name", "Rahul"),
                "email": "rahul@example.com",
                "phone": rahul_profile.get("phone", "9876543210"),
                "password_hash": hash_password("rahul1234"),
                "role": "student",
                "profile_id": rahul_pid,
                "profile_completed": rahul_complete,
                "created_at": now_iso,
                "updated_at": now_iso
            })
            student_profiles_collection.update_one({"_id": rahul_pid}, {"$set": {"user_id": uid}})
            print("Successfully linked existing Rahul profile to user rahul@example.com")

    existing_admin = users_collection.find_one({"email": "admin@example.com"})
    if not existing_admin:
        admin_uid = ObjectId()
        admin_pid = ObjectId()
        users_collection.insert_one({
            "_id": admin_uid,
            "name": "System Administrator",
            "email": "admin@example.com",
            "phone": "9999999999",
            "password_hash": hash_password("admin1234"),
            "role": "admin",
            "profile_id": admin_pid,
            "profile_completed": True,
            "created_at": now_iso,
            "updated_at": now_iso
        })
        student_profiles_collection.insert_one({
            "_id": admin_pid,
            "user_id": admin_uid,
            "name": "System Administrator",
            "email": "admin@example.com",
            "phone": "9999999999",
            "education": [{"degree": "M.Tech", "branch": "Computer Science", "college": "IIT", "graduation_year": 2024}],
            "skills": ["Python", "FastAPI", "MongoDB", "React", "System Architecture"],
            "projects": [],
            "certifications": [],
            "experience": [],
            "profile_completed": True
        })
        print("Successfully created admin user admin@example.com")


if __name__ == "__main__":
    migrate_existing_profiles()
