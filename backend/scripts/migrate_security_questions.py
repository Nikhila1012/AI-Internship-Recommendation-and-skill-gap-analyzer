import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.mongodb import users_collection
from services.auth_service import hash_password

def migrate():
    default_question = "What is your primary field of study?"
    default_answer = "computer science"
    answer_hash = hash_password(default_answer)

    result = users_collection.update_many(
        {"security_question": {"$exists": False}},
        {
            "$set": {
                "security_question": default_question,
                "security_answer_hash": answer_hash
            }
        }
    )
    print(f"Successfully seeded security questions for {result.modified_count} users.")

    # Also verify all users now have security questions
    total_users = users_collection.count_documents({})
    users_with_sq = users_collection.count_documents({"security_question": {"$exists": True}})
    print(f"Total users: {total_users}, Users with security questions: {users_with_sq}")

if __name__ == "__main__":
    migrate()
