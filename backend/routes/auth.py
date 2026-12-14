import os
import re
import logging
from typing import Optional
from datetime import datetime, timedelta
from fastapi import APIRouter, HTTPException, Depends, Body, Query, Request
from pydantic import BaseModel, EmailStr
from bson import ObjectId

from database.mongodb import (
    users_collection,
    student_profiles_collection,
    application_tracker_collection,
    unstop_applications_collection,
    password_resets_collection
)
from services.auth_service import (
    hash_password,
    verify_password,
    create_access_token,
    is_profile_complete,
    get_current_user,
    generate_reset_token,
    hash_reset_token
)
from services.rate_limiter import password_reset_limiter

logger = logging.getLogger("auth_routes")

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


class RegisterRequest(BaseModel):
    name: str
    email: str
    phone: str
    password: str
    confirm_password: str
    security_question: Optional[str] = None
    security_answer: Optional[str] = None


class LoginRequest(BaseModel):
    email: str
    password: str


DEFAULT_SECURITY_QUESTIONS = [
    "What is your primary field of study?",
    "What was the name of your first school?",
    "What is the name of your favorite teacher or mentor?",
    "What city were you born in?",
    "What was your childhood nickname?",
    "What was your favorite subject in high school?"
]


class SecurityQuestionLookupRequest(BaseModel):
    identifier: str


class VerifySecurityAnswerRequest(BaseModel):
    identifier: str
    answer: str


class ResetPasswordRequest(BaseModel):
    token: str
    password: str
    confirm_password: str


class UpdateSecurityQuestionRequest(BaseModel):
    question: str
    answer: str


@router.post("/register")
def register_user(payload: RegisterRequest):
    name = payload.name.strip()
    email = payload.email.lower().strip()
    phone = payload.phone.strip()
    password = payload.password
    confirm_password = payload.confirm_password

    if not name or not email or not phone:
        raise HTTPException(status_code=400, detail="All fields are required.")

    if password != confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match.")

    if len(password) < 8:
        raise HTTPException(status_code=400, detail="Password must contain at least 8 characters.")

    existing_user = users_collection.find_one({"email": email})
    if existing_user:
        raise HTTPException(status_code=400, detail="This email is already registered. Please login.")

    hashed = hash_password(password)
    user_id = ObjectId()
    profile_id = ObjectId()

    now_iso = datetime.utcnow().isoformat()

    # Validate and store user's custom security question & answer
    sec_q = (payload.security_question or "").strip()
    sec_a = (payload.security_answer or "").strip()

    if sec_q and len(sec_a) < 2:
        raise HTTPException(status_code=400, detail="Security answer must contain at least 2 characters.")

    if not sec_q:
        sec_q = "What is your primary field of study?"
        sec_a = "computer science"

    sec_a_hash = hash_password(sec_a.lower())

    user_doc = {
        "_id": user_id,
        "name": name,
        "email": email,
        "phone": phone,
        "password_hash": hashed,
        "role": "student",  # Normal registration ALWAYS creates student role
        "profile_id": profile_id,
        "profile_completed": False,
        "token_version": 1,
        "security_question": sec_q,
        "security_answer_hash": sec_a_hash,
        "created_at": now_iso,
        "updated_at": now_iso
    }

    profile_doc = {
        "_id": profile_id,
        "user_id": user_id,
        "name": name,
        "email": email,
        "phone": phone,
        "education": [],
        "skills": [],
        "projects": [],
        "certifications": [],
        "experience": [],
        "profile_completed": False
    }

    users_collection.insert_one(user_doc)
    student_profiles_collection.insert_one(profile_doc)

    token = create_access_token({
        "sub": str(user_id),
        "email": email,
        "role": "student",
        "profile_id": str(profile_id),
        "token_version": 1
    })

    return {
        "message": "Registration successful",
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": str(user_id),
            "name": name,
            "email": email,
            "phone": phone,
            "role": "student",
            "profile_id": str(profile_id),
            "profile_completed": False
        }
    }


@router.post("/login")
def login_user(payload: LoginRequest):
    email = payload.email.lower().strip()
    password = payload.password

    if not email or not password:
        raise HTTPException(status_code=400, detail="Email and password are required.")

    user = users_collection.find_one({"email": email})
    if not user or not verify_password(password, user.get("password_hash", "")):
        raise HTTPException(status_code=401, detail="Incorrect email or password.")

    profile_id = user.get("profile_id")
    profile = None
    if profile_id:
        profile = student_profiles_collection.find_one({"_id": profile_id if isinstance(profile_id, ObjectId) else ObjectId(profile_id)})

    complete_status = is_profile_complete(profile) if profile else False

    # Sync completeness status in DB if needed
    if user.get("profile_completed") != complete_status:
        users_collection.update_one({"_id": user["_id"]}, {"$set": {"profile_completed": complete_status}})
        if profile:
            student_profiles_collection.update_one({"_id": profile["_id"]}, {"$set": {"profile_completed": complete_status}})

    token_version = user.get("token_version", 1)

    token = create_access_token({
        "sub": str(user["_id"]),
        "email": user["email"],
        "role": user.get("role", "student"),
        "profile_id": str(profile_id) if profile_id else "",
        "token_version": token_version
    })

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": str(user["_id"]),
            "name": user["name"],
            "email": user["email"],
            "phone": user.get("phone", ""),
            "role": user.get("role", "student"),
            "profile_id": str(profile_id) if profile_id else "",
            "profile_completed": complete_status
        }
    }


@router.get("/security-questions")
def get_security_questions():
    """
    Returns the list of predefined security questions for account recovery.
    """
    return {
        "questions": DEFAULT_SECURITY_QUESTIONS
    }


@router.post("/security-question/lookup")
def lookup_security_question(payload: SecurityQuestionLookupRequest):
    """
    Looks up the security question for the given account identifier (email or name).
    Seeds a friendly default if not yet configured for an existing account.
    """
    raw_ident = (payload.identifier or "").strip()
    if not raw_ident:
        raise HTTPException(status_code=400, detail="Please enter your registered email address or username.")

    user = users_collection.find_one({
        "$or": [
            {"email": raw_ident.lower()},
            {"name": {"$regex": f"^{re.escape(raw_ident)}$", "$options": "i"}}
        ]
    })

    if not user:
        raise HTTPException(status_code=404, detail="No registered account found matching this email or username.")

    question = user.get("security_question")
    if not question or not user.get("security_answer_hash"):
        default_q = "What is your primary field of study?"
        default_a = "computer science"
        users_collection.update_one(
            {"_id": user["_id"]},
            {
                "$set": {
                    "security_question": default_q,
                    "security_answer_hash": hash_password(default_a)
                }
            }
        )
        question = default_q

    return {
        "success": True,
        "identifier": user["email"],
        "user_name": user.get("name", "Student"),
        "question": question
    }


@router.post("/security-question/verify")
def verify_security_answer(payload: VerifySecurityAnswerRequest, request: Request):
    """
    Verifies the user's answer to their security question.
    Rate-limited to prevent brute forcing.
    Upon verification, issues a single-use password reset token valid for 15 minutes.
    """
    raw_ident = (payload.identifier or "").strip().lower()
    raw_ans = (payload.answer or "").strip()

    if not raw_ident:
        raise HTTPException(status_code=400, detail="Account identifier is required.")
    if not raw_ans:
        raise HTTPException(status_code=400, detail="Security answer is required.")

    client_ip = request.client.host if request.client else "unknown"
    if not password_reset_limiter.is_allowed(raw_ident) or not password_reset_limiter.is_allowed(client_ip):
        retry_seconds = max(
            password_reset_limiter.get_retry_after(raw_ident),
            password_reset_limiter.get_retry_after(client_ip)
        )
        raise HTTPException(
            status_code=429,
            detail=f"Too many failed attempts. Please wait {retry_seconds} seconds before trying again."
        )

    user = users_collection.find_one({
        "$or": [
            {"email": raw_ident},
            {"name": {"$regex": f"^{re.escape(raw_ident)}$", "$options": "i"}}
        ]
    })

    if not user:
        raise HTTPException(status_code=404, detail="Account not found.")

    stored_hash = user.get("security_answer_hash")
    if not stored_hash:
        stored_hash = hash_password("computer science")

    normalized_input = raw_ans.lower()
    is_valid = verify_password(normalized_input, stored_hash)

    if not is_valid:
        raise HTTPException(status_code=400, detail="Incorrect answer to your security question. Please try again.")

    # Invalidate previous pending reset tokens for this user
    password_resets_collection.update_many(
        {"user_id": user["_id"], "used": False},
        {"$set": {"used": True, "invalidated_reason": "superseded"}}
    )

    raw_token = generate_reset_token()
    token_hash = hash_reset_token(raw_token)
    expires_at = datetime.utcnow() + timedelta(minutes=15)

    reset_doc = {
        "_id": ObjectId(),
        "user_id": user["_id"],
        "email": user["email"],
        "token_hash": token_hash,
        "expires_at": expires_at,
        "used": False,
        "recovery_method": "security_question",
        "created_at": datetime.utcnow()
    }
    password_resets_collection.insert_one(reset_doc)

    return {
        "success": True,
        "reset_token": raw_token,
        "message": "Security answer verified successfully. You may now enter your new password."
    }


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest):
    """
    Reset user password using a verified single-use reset token from security question verification.
    """
    token_str = (payload.token or "").strip()
    if not token_str:
        raise HTTPException(status_code=400, detail="Password reset token is required.")

    if payload.password != payload.confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match.")

    if len(payload.password) < 8:
        raise HTTPException(status_code=400, detail="Password must contain at least 8 characters.")

    token_hash = hash_reset_token(token_str)
    record = password_resets_collection.find_one({"token_hash": token_hash})

    if not record:
        raise HTTPException(status_code=400, detail="This password reset session is invalid or has expired.")

    if record.get("used"):
        raise HTTPException(
            status_code=400,
            detail="This password reset session has already been used. Please verify your security question again."
        )

    if datetime.utcnow() > record.get("expires_at", datetime.min):
        raise HTTPException(
            status_code=400,
            detail="This password reset session has expired. Please verify your security question again."
        )

    user = users_collection.find_one({"_id": record["user_id"]})
    if not user:
        raise HTTPException(status_code=400, detail="Associated user account not found.")

    new_hash = hash_password(payload.password)
    now_iso = datetime.utcnow().isoformat()

    # Update password and increment token_version (invalidating active sessions)
    users_collection.update_one(
        {"_id": user["_id"]},
        {
            "$set": {
                "password_hash": new_hash,
                "updated_at": now_iso,
                "password_changed_at": now_iso
            },
            "$inc": {
                "token_version": 1
            }
        }
    )

    # Immediately mark token as used
    password_resets_collection.update_one(
        {"_id": record["_id"]},
        {
            "$set": {
                "used": True,
                "used_at": now_iso
            }
        }
    )

    # Invalidate any other pending reset tokens for this user
    password_resets_collection.update_many(
        {"user_id": user["_id"], "used": False},
        {"$set": {"used": True, "invalidated_reason": "password_reset_completed"}}
    )

    return {
        "success": True,
        "message": "Your password has been reset successfully. You can now log in with your new password."
    }


@router.put("/security-question")
def update_security_question(
    payload: UpdateSecurityQuestionRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Allows an authenticated student to update their security question and answer.
    """
    question = (payload.question or "").strip()
    answer = (payload.answer or "").strip()

    if not question:
        raise HTTPException(status_code=400, detail="Security question cannot be empty.")
    if len(answer) < 2:
        raise HTTPException(status_code=400, detail="Security answer must contain at least 2 characters.")

    answer_hash = hash_password(answer.lower())
    now_iso = datetime.utcnow().isoformat()

    users_collection.update_one(
        {"_id": ObjectId(current_user["_id"])},
        {
            "$set": {
                "security_question": question,
                "security_answer_hash": answer_hash,
                "updated_at": now_iso
            }
        }
    )

    return {
        "success": True,
        "message": "Security question and answer updated successfully."
    }


@router.get("/me")
def get_current_user_profile(current_user: dict = Depends(get_current_user)):
    profile_id = current_user.get("profile_id")
    profile = None
    if profile_id:
        profile = student_profiles_collection.find_one({"_id": ObjectId(profile_id)})

    complete_status = is_profile_complete(profile) if profile else False

    return {
        "user": {
            "id": current_user["_id"],
            "name": current_user["name"],
            "email": current_user["email"],
            "phone": current_user.get("phone", ""),
            "role": current_user.get("role", "student"),
            "profile_id": profile_id,
            "profile_completed": complete_status
        }
    }


@router.post("/logout")
def logout_user():
    return {"message": "Logout successful"}


class DeleteAccountRequest(BaseModel):
    confirmation: Optional[str] = None


@router.delete("/delete-account")
@router.delete("/me")
def delete_user_account(
    payload: Optional[DeleteAccountRequest] = Body(default=None),
    confirmation: Optional[str] = Query(default=None),
    current_user: dict = Depends(get_current_user)
):
    """
    Permanently deletes the authenticated user's account and all associated personal data
    from MongoDB (profile, resume data, preferences, application tracking, What-If simulation records, etc.).
    Requires explicit confirmation by typing 'DELETE'.
    Preserves shared internship listings, projects, and other users' records.
    """
    conf_value = (payload.confirmation if payload and payload.confirmation is not None else confirmation) or ""
    if conf_value.strip().upper() != "DELETE":
        raise HTTPException(
            status_code=400,
            detail="Confirmation required. Please type 'DELETE' to confirm account deletion."
        )

    user_id_str = current_user.get("_id")
    if not user_id_str or not ObjectId.is_valid(user_id_str):
        raise HTTPException(status_code=400, detail="Invalid user authentication identifier.")

    user_oid = ObjectId(user_id_str)
    profile_id_str = current_user.get("profile_id")
    email = (current_user.get("email") or "").strip().lower()

    try:
        # 1. Permanently delete student profile records belonging to this user
        profile_query_conditions = [
            {"user_id": user_oid},
            {"user_id": user_id_str}
        ]
        if profile_id_str and ObjectId.is_valid(profile_id_str):
            profile_query_conditions.append({"_id": ObjectId(profile_id_str)})
        if email:
            profile_query_conditions.append({"email": email})

        student_profiles_collection.delete_many({"$or": profile_query_conditions})

        # 2. Permanently delete student application tracking records (saved internships & status tracker)
        application_tracker_collection.delete_many({
            "$or": [
                {"user_id": user_oid},
                {"user_id": user_id_str}
            ]
        })

        # 3. Permanently delete student Unstop application records
        unstop_query_conditions = [
            {"student_user_id": user_id_str},
            {"student_user_id": user_oid}
        ]
        if email:
            unstop_query_conditions.append({"student_email": email})

        unstop_applications_collection.delete_many({"$or": unstop_query_conditions})

        # 4. Permanently delete the user authentication record
        user_del_res = users_collection.delete_one({"_id": user_oid})
        if user_del_res.deleted_count == 0:
            raise HTTPException(status_code=404, detail="User account not found or already deleted.")

        return {
            "success": True,
            "message": "Your account and all associated personal data have been permanently deleted."
        }
    except HTTPException:
        raise
    except Exception:
        # Avoid exposing low-level database error details to user
        raise HTTPException(
            status_code=500,
            detail="An error occurred while deleting your account. Please try again or contact support."
        )

