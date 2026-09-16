"""PIN-based Authentication Router for MongoDB

MVP Authentication:
- Mobile Number + 4 Digit PIN -> Login
- PIN stored hashed (bcrypt)
- Rate limiting on failed attempts
- Temporary lockout after repeated failures
- Forgot/Reset PIN mechanism (ready for OTP later)
"""

import os
import uuid
import bcrypt
from datetime import datetime, timezone, timedelta
from typing import Optional

from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel, Field
from database import db

router = APIRouter(prefix="/api/auth", tags=["PIN Authentication"])

# Configuration
JWT_SECRET = os.environ.get("JWT_SECRET", "aquahobbyist_secret_key_2024")
MAX_PIN_ATTEMPTS = 5
LOCKOUT_DURATION_MINUTES = 15
PIN_LENGTH = 4


# ============== Pydantic Models ==============

class RegisterRequest(BaseModel):
    phone: str = Field(..., min_length=10, max_length=15)
    name: str = Field(..., min_length=1, max_length=255)
    pin: str = Field(..., min_length=PIN_LENGTH, max_length=6)
    city: Optional[str] = "Thane"


class PinLoginRequest(BaseModel):
    phone: str = Field(..., min_length=10, max_length=15)
    pin: str = Field(..., min_length=PIN_LENGTH, max_length=6)


class ResetPinRequest(BaseModel):
    phone: str = Field(..., min_length=10, max_length=15)
    new_pin: str = Field(..., min_length=PIN_LENGTH, max_length=6)


class AuthResponse(BaseModel):
    success: bool
    message: str
    user: Optional[dict] = None
    token: Optional[str] = None


# ============== Helper Functions ==============

def hash_pin(pin: str) -> str:
    """Hash PIN using bcrypt."""
    return bcrypt.hashpw(pin.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')


def verify_pin(pin: str, pin_hash: str) -> bool:
    """Verify PIN against hash."""
    try:
        return bcrypt.checkpw(pin.encode('utf-8'), pin_hash.encode('utf-8'))
    except Exception:
        return False


def generate_token(user_id: str, roles: list) -> str:
    """Generate JWT token."""
    import jwt
    payload = {
        "user_id": user_id,
        "roles": roles,
        "iat": datetime.now(timezone.utc),
        "exp": datetime.now(timezone.utc) + timedelta(days=30)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


def is_account_locked(locked_until) -> bool:
    """Check if account is currently locked."""
    if locked_until is None:
        return False
    
    now = datetime.now(timezone.utc)
    
    # Handle different formats
    if isinstance(locked_until, str):
        try:
            locked_until = datetime.fromisoformat(locked_until.replace('Z', '+00:00'))
        except ValueError:
            return False
    
    if locked_until.tzinfo is None:
        locked_until = locked_until.replace(tzinfo=timezone.utc)
    
    return now < locked_until


def get_lockout_remaining_minutes(locked_until) -> int:
    """Get remaining lockout time in minutes."""
    now = datetime.now(timezone.utc)
    
    if isinstance(locked_until, str):
        try:
            locked_until = datetime.fromisoformat(locked_until.replace('Z', '+00:00'))
        except ValueError:
            return 0
    
    if locked_until.tzinfo is None:
        locked_until = locked_until.replace(tzinfo=timezone.utc)
    
    remaining = (locked_until - now).total_seconds() / 60
    return max(0, int(remaining))


def sanitize_user(user: dict) -> dict:
    """Remove sensitive fields from user document."""
    if not user:
        return None
    return {
        "id": user.get("id"),
        "name": user.get("name"),
        "phone": user.get("phone"),
        "city": user.get("city"),
        "roles": user.get("roles", ["customer"]),
        "is_admin": user.get("is_admin", False),
        "profile_photo_url": user.get("profile_photo_url"),
        "has_pin": bool(user.get("pin_hash"))
    }


# ============== Endpoints ==============

@router.post("/register", response_model=AuthResponse)
async def register(request: RegisterRequest):
    """Register a new user with phone and PIN."""
    
    # Validate PIN is numeric
    if not request.pin.isdigit():
        raise HTTPException(status_code=400, detail="PIN must contain only digits")
    
    if len(request.pin) != PIN_LENGTH:
        raise HTTPException(status_code=400, detail=f"PIN must be exactly {PIN_LENGTH} digits")
    
    # Check if phone already exists
    existing_user = await db.users.find_one({"phone": request.phone})
    
    if existing_user:
        # If user exists but has no PIN, allow setting PIN
        if not existing_user.get("pin_hash"):
            await db.users.update_one(
                {"id": existing_user["id"]},
                {
                    "$set": {
                        "pin_hash": hash_pin(request.pin),
                        "pin_attempts": 0,
                        "pin_locked_until": None,
                        "updated_at": datetime.now(timezone.utc).isoformat()
                    }
                }
            )
            updated_user = await db.users.find_one({"id": existing_user["id"]}, {"_id": 0})
            token = generate_token(updated_user["id"], updated_user.get("roles", ["customer"]))
            
            return AuthResponse(
                success=True,
                message="PIN set successfully",
                user=sanitize_user(updated_user),
                token=token
            )
        else:
            raise HTTPException(status_code=400, detail="Phone number already registered")
    
    # Create new user
    user_id = str(uuid.uuid4())
    new_user = {
        "id": user_id,
        "name": request.name,
        "phone": request.phone,
        "city": request.city or "Thane",
        "pin_hash": hash_pin(request.pin),
        "pin_attempts": 0,
        "pin_locked_until": None,
        "is_admin": False,
        "roles": ["customer"],
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.users.insert_one(new_user)
    
    # Generate token
    token = generate_token(user_id, ["customer"])
    
    # Remove _id for response
    new_user.pop("_id", None)
    
    return AuthResponse(
        success=True,
        message="Registration successful",
        user=sanitize_user(new_user),
        token=token
    )


@router.post("/login/pin", response_model=AuthResponse)
async def login_with_pin(request: PinLoginRequest):
    """Login with phone and PIN."""
    
    # Find user by phone
    user = await db.users.find_one({"phone": request.phone}, {"_id": 0})
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid phone number or PIN")
    
    # Check if account is locked
    if is_account_locked(user.get("pin_locked_until")):
        remaining = get_lockout_remaining_minutes(user.get("pin_locked_until"))
        raise HTTPException(
            status_code=423,
            detail=f"Account locked due to too many failed attempts. Try again in {remaining} minutes."
        )
    
    # Check if PIN is set
    if not user.get("pin_hash"):
        raise HTTPException(
            status_code=400,
            detail="PIN not set. Please register or reset your PIN."
        )
    
    # Verify PIN
    if not verify_pin(request.pin, user["pin_hash"]):
        # Increment failed attempts
        new_attempts = (user.get("pin_attempts") or 0) + 1
        
        if new_attempts >= MAX_PIN_ATTEMPTS:
            # Lock account
            lock_until = datetime.now(timezone.utc) + timedelta(minutes=LOCKOUT_DURATION_MINUTES)
            await db.users.update_one(
                {"id": user["id"]},
                {"$set": {"pin_attempts": new_attempts, "pin_locked_until": lock_until.isoformat()}}
            )
            raise HTTPException(
                status_code=423,
                detail=f"Account locked for {LOCKOUT_DURATION_MINUTES} minutes due to too many failed attempts."
            )
        else:
            await db.users.update_one(
                {"id": user["id"]},
                {"$set": {"pin_attempts": new_attempts}}
            )
            remaining_attempts = MAX_PIN_ATTEMPTS - new_attempts
            raise HTTPException(
                status_code=401,
                detail=f"Invalid PIN. {remaining_attempts} attempts remaining."
            )
    
    # Successful login - reset attempts and update last login
    await db.users.update_one(
        {"id": user["id"]},
        {
            "$set": {
                "pin_attempts": 0,
                "pin_locked_until": None,
                "last_login_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    
    # Generate token
    token = generate_token(user["id"], user.get("roles", ["customer"]))
    
    return AuthResponse(
        success=True,
        message="Login successful",
        user=sanitize_user(user),
        token=token
    )


@router.post("/reset-pin", response_model=AuthResponse)
async def reset_pin(request: ResetPinRequest):
    """Reset PIN for a user.
    
    MVP: Direct reset (no OTP verification)
    Future: Add OTP verification before allowing reset
    """
    
    # Validate new PIN is numeric
    if not request.new_pin.isdigit():
        raise HTTPException(status_code=400, detail="PIN must contain only digits")
    
    if len(request.new_pin) != PIN_LENGTH:
        raise HTTPException(status_code=400, detail=f"PIN must be exactly {PIN_LENGTH} digits")
    
    # Find user by phone
    user = await db.users.find_one({"phone": request.phone})
    
    if not user:
        # Don't reveal if phone exists for security
        raise HTTPException(status_code=400, detail="Unable to reset PIN. Please check your phone number.")
    
    # TODO: In future, verify OTP here before proceeding
    # if not verify_otp(request.phone, request.otp):
    #     raise HTTPException(status_code=400, detail="Invalid OTP")
    
    # Update PIN and reset lockout
    await db.users.update_one(
        {"id": user["id"]},
        {
            "$set": {
                "pin_hash": hash_pin(request.new_pin),
                "pin_attempts": 0,
                "pin_locked_until": None,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    
    return AuthResponse(
        success=True,
        message="PIN reset successful. You can now login with your new PIN."
    )


@router.get("/check-phone/{phone}")
async def check_phone(phone: str):
    """Check if a phone number is registered and has PIN."""
    
    user = await db.users.find_one({"phone": phone}, {"_id": 0, "id": 1, "pin_hash": 1})
    
    return {
        "registered": user is not None,
        "has_pin": bool(user.get("pin_hash")) if user else False
    }
