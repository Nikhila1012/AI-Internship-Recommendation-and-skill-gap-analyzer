import os
import secrets
import hashlib
from datetime import datetime, timedelta
from typing import Optional
import jwt
import bcrypt
from fastapi import HTTPException, Security, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from bson import ObjectId
from dotenv import load_dotenv

from database.mongodb import users_collection, student_profiles_collection

load_dotenv()

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "skillgap_ai_secret_jwt_key_2026_super_secure_key_min32bytes")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "1440"))

security_scheme = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    """Hash plain text password using bcrypt."""
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify plain password against hashed password."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except Exception:
        return False


def generate_reset_token() -> str:
    """Generate a cryptographically secure, URL-safe random reset token."""
    return secrets.token_urlsafe(32)


def hash_reset_token(raw_token: str) -> str:
    """
    Hash a raw password reset token using SHA-256 for secure database storage.
    Ensures tokens cannot be read even if the database is inspected.
    """
    return hashlib.sha256(raw_token.strip().encode("utf-8")).hexdigest()


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Generate JWT access token with token_version tracking for session invalidation."""
    to_encode = data.copy()
    now = datetime.utcnow()
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(minutes=JWT_EXPIRE_MINUTES)
    to_encode.update({
        "exp": expire,
        "iat": now
    })
    encoded_jwt = jwt.encode(to_encode, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    return encoded_jwt


def decode_access_token(token: str) -> dict:
    """Decode and validate JWT access token."""
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Session expired. Please log in again.")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid token. Please log in again.")


def is_profile_complete(profile: dict) -> bool:
    """
    Validates backend profile completeness according to Section 8:
    Required fields: Name, Email, Phone, City, State, Country.
    Required Education: At least 1 record with Degree, Branch, College, Graduation Year.
    Required Skills: At least 1 non-empty skill.
    Projects, Experience, Certifications are optional.
    """
    if not profile:
        return False

    name = str(profile.get("name", "")).strip()
    email = str(profile.get("email", "")).strip()
    phone = str(profile.get("phone", "")).strip()

    if not name or not email or not phone:
        return False

    # Check location fields (city, state, country). Safe fallback for legacy seeded documents.
    city = str(profile.get("city", "")).strip()
    state = str(profile.get("state", "")).strip()
    country = str(profile.get("country", "")).strip()

    # If any location field is absent, check if legacy document or require them
    # For strict validation on new/updated documents, require city, state, country
    if not city or not state or not country:
        # Legacy documents created before wizard addition might not have city/state/country yet
        # If legacy profile has education & skills, we allow legacy pass, but require them for complete status if updated
        if "city" not in profile and "state" not in profile and "country" not in profile:
            pass
        else:
            return False

    skills = profile.get("skills", [])
    if not isinstance(skills, list) or len([s for s in skills if str(s).strip()]) == 0:
        return False

    education = profile.get("education", [])
    if not isinstance(education, list) or len(education) == 0:
        return False

    has_valid_edu = False
    for edu in education:
        if isinstance(edu, dict):
            degree = str(edu.get("degree", "")).strip()
            branch = str(edu.get("branch", "")).strip()
            college = str(edu.get("college", "")).strip()
            grad_year = edu.get("graduation_year", 0)
            if degree and branch and college and grad_year:
                has_valid_edu = True
                break

    return has_valid_edu



def get_current_user(auth: Optional[HTTPAuthorizationCredentials] = Security(security_scheme)) -> dict:
    """FastAPI dependency to extract and validate authenticated user from JWT token."""
    if not auth or not auth.credentials:
        raise HTTPException(status_code=401, detail="Authentication token missing. Please log in.")

    payload = decode_access_token(auth.credentials)
    user_id_str = payload.get("sub") or payload.get("user_id")

    if not user_id_str or not ObjectId.is_valid(user_id_str):
        raise HTTPException(status_code=401, detail="Invalid user authentication payload.")

    user = users_collection.find_one({"_id": ObjectId(user_id_str)})
    if not user:
        raise HTTPException(status_code=401, detail="User account not found.")

    # Invalidate sessions issued prior to a password reset
    token_version_in_jwt = payload.get("token_version")
    user_token_version = user.get("token_version", 0)
    if token_version_in_jwt is not None and token_version_in_jwt < user_token_version:
        raise HTTPException(
            status_code=401,
            detail="Session has been invalidated due to a password reset. Please log in again."
        )

    user["_id"] = str(user["_id"])
    if "profile_id" in user and isinstance(user["profile_id"], ObjectId):
        user["profile_id"] = str(user["profile_id"])

    return user


def get_current_admin_user(current_user: dict = Depends(get_current_user)) -> dict:
    """FastAPI dependency requiring 'admin' role authorization."""
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Forbidden. Admin access required.")
    return current_user
