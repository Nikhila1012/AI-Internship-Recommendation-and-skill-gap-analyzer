import os
import sys
import unittest
from datetime import datetime, timedelta
from bson import ObjectId
from fastapi.testclient import TestClient

from main import app
from database.mongodb import users_collection, student_profiles_collection, password_resets_collection
from services.auth_service import hash_password, verify_password, hash_reset_token, create_access_token
from services.rate_limiter import password_reset_limiter

client = TestClient(app)


class TestSecurityQuestionPasswordRecovery(unittest.TestCase):

    def setUp(self):
        password_reset_limiter.reset()

        self.test_email = "security_qa_tester@example.com"
        self.test_name = "QA Test Student"
        self.original_password = "OriginalPassword123!"
        self.new_password = "BrandNewSecurePassword456!"
        self.security_question = "What was the name of your first school?"
        self.security_answer = "Oakridge High"

        # Clean existing test data
        users_collection.delete_many({"email": self.test_email})
        student_profiles_collection.delete_many({"email": self.test_email})
        password_resets_collection.delete_many({"email": self.test_email})

        # Insert test user with known security question and hashed answer
        self.user_id = ObjectId()
        self.profile_id = ObjectId()
        users_collection.insert_one({
            "_id": self.user_id,
            "name": self.test_name,
            "email": self.test_email,
            "phone": "9876543210",
            "password_hash": hash_password(self.original_password),
            "role": "student",
            "profile_id": self.profile_id,
            "profile_completed": True,
            "token_version": 1,
            "security_question": self.security_question,
            "security_answer_hash": hash_password(self.security_answer.lower()),
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat()
        })

    def tearDown(self):
        users_collection.delete_many({"email": self.test_email})
        student_profiles_collection.delete_many({"email": self.test_email})
        password_resets_collection.delete_many({"email": self.test_email})
        password_reset_limiter.reset()

    def test_01_get_predefined_security_questions(self):
        """API returns standard list of security questions."""
        res = client.get("/auth/security-questions")
        self.assertEqual(res.status_code, 200)
        questions = res.json()["questions"]
        self.assertIsInstance(questions, list)
        self.assertTrue(len(questions) >= 5)
        self.assertIn("What is your primary field of study?", questions)

    def test_02_lookup_nonexistent_account(self):
        """Looking up unknown email returns 404."""
        res = client.post("/auth/security-question/lookup", json={"identifier": "nonexistent_qa_user@example.com"})
        self.assertEqual(res.status_code, 404)
        self.assertIn("No registered account found", res.json()["detail"])

    def test_03_lookup_valid_account_returns_question(self):
        """Looking up valid email returns the configured security question without revealing answer."""
        res = client.post("/auth/security-question/lookup", json={"identifier": self.test_email})
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["question"], self.security_question)
        self.assertEqual(data["identifier"], self.test_email)
        self.assertNotIn("security_answer", str(data).lower())

    def test_04_verify_security_answer_wrong_answer_rejected(self):
        """Supplying wrong security answer triggers 400 Bad Request."""
        res = client.post("/auth/security-question/verify", json={
            "identifier": self.test_email,
            "answer": "Completely Wrong Answer"
        })
        self.assertEqual(res.status_code, 400)
        self.assertIn("Incorrect answer", res.json()["detail"])

    def test_05_verify_security_answer_success_and_token_generation(self):
        """Correct security answer (case-insensitive) issues single-use reset token."""
        # Test with varied casing and whitespace
        res = client.post("/auth/security-question/verify", json={
            "identifier": self.test_email,
            "answer": "  oakridge high  "
        })
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data["success"])
        self.assertIn("reset_token", data)
        raw_token = data["reset_token"]

        # Verify token in MongoDB
        record = password_resets_collection.find_one({"token_hash": hash_reset_token(raw_token)})
        self.assertIsNotNone(record)
        self.assertEqual(record["email"], self.test_email)
        self.assertFalse(record["used"])

    def test_06_password_validation_on_reset(self):
        """Enforces matching passwords and minimum 8 characters."""
        # Obtain valid token
        verify_res = client.post("/auth/security-question/verify", json={
            "identifier": self.test_email,
            "answer": self.security_answer
        })
        token = verify_res.json()["reset_token"]

        # Mismatched passwords
        res_mismatch = client.post("/auth/reset-password", json={
            "token": token,
            "password": "Password123!",
            "confirm_password": "DifferentPassword123!"
        })
        self.assertEqual(res_mismatch.status_code, 400)
        self.assertIn("do not match", res_mismatch.json()["detail"])

        # Short password
        res_short = client.post("/auth/reset-password", json={
            "token": token,
            "password": "short",
            "confirm_password": "short"
        })
        self.assertEqual(res_short.status_code, 400)
        self.assertIn("at least 8 characters", res_short.json()["detail"])

    def test_07_successful_password_reset_and_immediate_token_invalidation(self):
        """Full reset flow updates password in DB and immediately invalidates reset token."""
        verify_res = client.post("/auth/security-question/verify", json={
            "identifier": self.test_email,
            "answer": self.security_answer
        })
        token = verify_res.json()["reset_token"]

        # Reset password
        reset_res = client.post("/auth/reset-password", json={
            "token": token,
            "password": self.new_password,
            "confirm_password": self.new_password
        })
        self.assertEqual(reset_res.status_code, 200)
        self.assertIn("successfully", reset_res.json()["message"].lower())

        # Verify token is now marked used in DB
        record = password_resets_collection.find_one({"token_hash": hash_reset_token(token)})
        self.assertTrue(record["used"])

        # Attempt to reuse the same token must fail
        reuse_res = client.post("/auth/reset-password", json={
            "token": token,
            "password": "AnotherPassword999!",
            "confirm_password": "AnotherPassword999!"
        })
        self.assertEqual(reuse_res.status_code, 400)
        self.assertIn("already been used", reuse_res.json()["detail"])

    def test_08_login_with_new_password_and_session_invalidation(self):
        """Old password fails, new password succeeds, and existing JWT sessions are invalidated."""
        # 1. Login with original password to get an active token
        login_before = client.post("/auth/login", json={"email": self.test_email, "password": self.original_password})
        self.assertEqual(login_before.status_code, 200)
        old_jwt = login_before.json()["access_token"]

        # 2. Reset password using security question
        verify_res = client.post("/auth/security-question/verify", json={
            "identifier": self.test_email,
            "answer": self.security_answer
        })
        token = verify_res.json()["reset_token"]

        client.post("/auth/reset-password", json={
            "token": token,
            "password": self.new_password,
            "confirm_password": self.new_password
        })

        # 3. Old JWT session must be revoked
        me_res = client.get("/auth/me", headers={"Authorization": f"Bearer {old_jwt}"})
        self.assertEqual(me_res.status_code, 401)

        # 4. Login with old password fails
        old_login = client.post("/auth/login", json={"email": self.test_email, "password": self.original_password})
        self.assertEqual(old_login.status_code, 401)

        # 5. Login with new password succeeds
        new_login = client.post("/auth/login", json={"email": self.test_email, "password": self.new_password})
        self.assertEqual(new_login.status_code, 200)

    def test_09_rate_limiting_on_security_question_verification(self):
        """Too many wrong attempts within sliding window triggers 429 Too Many Requests."""
        for _ in range(5):
            res = client.post("/auth/security-question/verify", json={
                "identifier": self.test_email,
                "answer": "wrong_guess"
            })
            self.assertEqual(res.status_code, 400)

        # 6th attempt should be rate limited
        blocked_res = client.post("/auth/security-question/verify", json={
            "identifier": self.test_email,
            "answer": "wrong_guess"
        })
        self.assertEqual(blocked_res.status_code, 429)
        self.assertIn("Too many failed attempts", blocked_res.json()["detail"])

    def test_10_update_security_question_authenticated(self):
        """Authenticated user can update their security question and answer, and use the new answer for recovery."""
        login_res = client.post("/auth/login", json={"email": self.test_email, "password": self.original_password})
        jwt_token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {jwt_token}"}

        # Update security question
        new_q = "What city were you born in?"
        new_a = "San Francisco"
        update_res = client.put("/auth/security-question", json={
            "question": new_q,
            "answer": new_a
        }, headers=headers)
        self.assertEqual(update_res.status_code, 200)

        # Verify lookup returns new question
        lookup_res = client.post("/auth/security-question/lookup", json={"identifier": self.test_email})
        self.assertEqual(lookup_res.json()["question"], new_q)

        # Old answer must fail
        old_verify = client.post("/auth/security-question/verify", json={
            "identifier": self.test_email,
            "answer": self.security_answer
        })
        self.assertEqual(old_verify.status_code, 400)

        # New answer must succeed
        new_verify = client.post("/auth/security-question/verify", json={
            "identifier": self.test_email,
            "answer": new_a
        })
        self.assertEqual(new_verify.status_code, 200)
        self.assertTrue(new_verify.json()["success"])


if __name__ == "__main__":
    unittest.main()
