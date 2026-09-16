"""PIN-based Authentication Router for PostgreSQL

MVP Authentication:
- Mobile Number + 4/6 Digit PIN -> Login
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
from sqlalchemy import select, update, and_
from sqlalchemy.ext.asyncio import AsyncSession

from database_pg import AsyncSessionLocal, User

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

# Configuration
JWT_SECRET = os.environ.get("JWT_SECRET", "aquahobbyist_secret_key_2024")
MAX_PIN_ATTEMPTS = 5
LOCKOUT_DURATION_MINUTES = 15
PIN_MIN_LENGTH = 4
PIN_MAX_LENGTH = 6


# ============== Pydantic Models ==============

class RegisterRequest(BaseModel):
    phone: str = Field(..., min_length=10, max_length=15)
    name: str = Field(..., min_length=1, max_length=255)
    pin: str = Field(..., min_length=PIN_MIN_LENGTH, max_length=PIN_MAX_LENGTH)
    city: Optional[str] = "Thane"


class LoginRequest(BaseModel):
    phone: str = Field(..., min_length=10, max_length=15)
    pin: str = Field(..., min_length=PIN_MIN_LENGTH, max_length=PIN_MAX_LENGTH)


class ResetPinRequest(BaseModel):
    phone: str = Field(..., min_length=10, max_length=15)
    new_pin: str = Field(..., min_length=PIN_MIN_LENGTH, max_length=PIN_MAX_LENGTH)
    # In future, add OTP verification field here
    # otp: Optional[str] = None


class ChangePinRequest(BaseModel):
    current_pin: str = Field(..., min_length=PIN_MIN_LENGTH, max_length=PIN_MAX_LENGTH)
    new_pin: str = Field(..., min_length=PIN_MIN_LENGTH, max_length=PIN_MAX_LENGTH)


class UserResponse(BaseModel):
    id: str
    name: str
    phone: str
    city: Optional[str]
    roles: list
    is_admin: bool
    profile_photo_url: Optional[str]


class AuthResponse(BaseModel):
    success: bool
    message: str
    user: Optional[UserResponse] = None
    token: Optional[str] = None


# ============== Helper Functions ==============

async def get_db() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        yield session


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
        "sub": user_id,
        "roles": roles,
        "iat": datetime.now(timezone.utc),
        "exp": datetime.now(timezone.utc) + timedelta(days=30)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


def is_account_locked(locked_until: Optional[datetime]) -> bool:
    """Check if account is currently locked."""
    if locked_until is None:
        return False
    now = datetime.now(timezone.utc)
    if locked_until.tzinfo is None:
        locked_until = locked_until.replace(tzinfo=timezone.utc)
    return now < locked_until


def get_lockout_remaining_minutes(locked_until: datetime) -> int:
    """Get remaining lockout time in minutes."""
    now = datetime.now(timezone.utc)
    if locked_until.tzinfo is None:
        locked_until = locked_until.replace(tzinfo=timezone.utc)
    remaining = (locked_until - now).total_seconds() / 60
    return max(0, int(remaining))


# ============== Endpoints ==============

@router.post("/register", response_model=AuthResponse)
async def register(request: RegisterRequest, db: AsyncSession = Depends(get_db)):
    """Register a new user with phone and PIN."""
    
    # Validate PIN is numeric
    if not request.pin.isdigit():
        raise HTTPException(status_code=400, detail="PIN must contain only digits")
    
    # Check if phone already exists
    result = await db.execute(select(User).where(User.phone == request.phone))
    existing_user = result.scalar_one_or_none()
    
    if existing_user:
        raise HTTPException(status_code=400, detail="Phone number already registered")
    
    # Create new user
    user = User(
        id=str(uuid.uuid4()),
        name=request.name,
        phone=request.phone,
        city=request.city or "Thane",
        pin_hash=hash_pin(request.pin),
        pin_attempts=0,
        is_admin=False,
        roles=["customer"],
        created_at=datetime.now(timezone.utc)
    )
    
    db.add(user)
    await db.commit()
    await db.refresh(user)
    
    # Generate token
    token = generate_token(user.id, user.roles or ["customer"])
    
    return AuthResponse(
        success=True,
        message="Registration successful",
        user=UserResponse(
            id=user.id,
            name=user.name,
            phone=user.phone,
            city=user.city,
            roles=user.roles or ["customer"],
            is_admin=user.is_admin or False,
            profile_photo_url=user.profile_photo_url
        ),
        token=token
    )


@router.post("/login", response_model=AuthResponse)
async def login(request: LoginRequest, db: AsyncSession = Depends(get_db)):
    """Login with phone and PIN."""
    
    # Find user by phone
    result = await db.execute(select(User).where(User.phone == request.phone))
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid phone number or PIN")
    
    # Check if account is locked
    if is_account_locked(user.pin_locked_until):
        remaining = get_lockout_remaining_minutes(user.pin_locked_until)
        raise HTTPException(
            status_code=423,
            detail=f"Account locked due to too many failed attempts. Try again in {remaining} minutes."
        )
    
    # Check if PIN is set
    if not user.pin_hash:
        raise HTTPException(
            status_code=400,
            detail="PIN not set. Please use the reset PIN feature."
        )
    
    # Verify PIN
    if not verify_pin(request.pin, user.pin_hash):
        # Increment failed attempts
        new_attempts = (user.pin_attempts or 0) + 1
        
        if new_attempts >= MAX_PIN_ATTEMPTS:
            # Lock account
            lock_until = datetime.now(timezone.utc) + timedelta(minutes=LOCKOUT_DURATION_MINUTES)
            await db.execute(
                update(User)
                .where(User.id == user.id)
                .values(pin_attempts=new_attempts, pin_locked_until=lock_until)
            )
            await db.commit()
            raise HTTPException(
                status_code=423,
                detail=f"Account locked for {LOCKOUT_DURATION_MINUTES} minutes due to too many failed attempts."
            )
        else:
            await db.execute(
                update(User)
                .where(User.id == user.id)
                .values(pin_attempts=new_attempts)
            )
            await db.commit()
            remaining_attempts = MAX_PIN_ATTEMPTS - new_attempts
            raise HTTPException(
                status_code=401,
                detail=f"Invalid PIN. {remaining_attempts} attempts remaining."
            )
    
    # Successful login - reset attempts and update last login
    await db.execute(
        update(User)
        .where(User.id == user.id)
        .values(
            pin_attempts=0,
            pin_locked_until=None,
            last_login_at=datetime.now(timezone.utc)
        )
    )
    await db.commit()
    
    # Generate token
    token = generate_token(user.id, user.roles or ["customer"])
    
    return AuthResponse(
        success=True,
        message="Login successful",
        user=UserResponse(
            id=user.id,
            name=user.name,
            phone=user.phone,
            city=user.city,
            roles=user.roles or ["customer"],
            is_admin=user.is_admin or False,
            profile_photo_url=user.profile_photo_url
        ),
        token=token
    )


@router.post("/reset-pin", response_model=AuthResponse)
async def reset_pin(request: ResetPinRequest, db: AsyncSession = Depends(get_db)):
    """Reset PIN for a user.
    
    MVP: Direct reset (no OTP verification)
    Future: Add OTP verification before allowing reset
    """
    
    # Validate new PIN is numeric
    if not request.new_pin.isdigit():
        raise HTTPException(status_code=400, detail="PIN must contain only digits")
    
    # Find user by phone
    result = await db.execute(select(User).where(User.phone == request.phone))
    user = result.scalar_one_or_none()
    
    if not user:
        # Don't reveal if phone exists for security
        raise HTTPException(status_code=400, detail="Unable to reset PIN. Please check your phone number.")
    
    # TODO: In future, verify OTP here before proceeding
    # if not verify_otp(request.phone, request.otp):
    #     raise HTTPException(status_code=400, detail="Invalid OTP")
    
    # Update PIN and reset lockout
    await db.execute(
        update(User)
        .where(User.id == user.id)
        .values(
            pin_hash=hash_pin(request.new_pin),
            pin_attempts=0,
            pin_locked_until=None
        )
    )
    await db.commit()
    
    return AuthResponse(
        success=True,
        message="PIN reset successful. You can now login with your new PIN."
    )


@router.post("/change-pin", response_model=AuthResponse)
async def change_pin(
    request: ChangePinRequest,
    user_id: str = None,  # In production, get from JWT token
    db: AsyncSession = Depends(get_db)
):
    """Change PIN for authenticated user."""
    
    # In production, get user_id from JWT token
    # For now, we'll need the user to be identified some other way
    # This endpoint should be protected by authentication middleware
    
    if not user_id:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    # Validate new PIN is numeric
    if not request.new_pin.isdigit():
        raise HTTPException(status_code=400, detail="PIN must contain only digits")
    
    # Find user
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Verify current PIN
    if not user.pin_hash or not verify_pin(request.current_pin, user.pin_hash):
        raise HTTPException(status_code=401, detail="Current PIN is incorrect")
    
    # Update PIN
    await db.execute(
        update(User)
        .where(User.id == user.id)
        .values(pin_hash=hash_pin(request.new_pin))
    )
    await db.commit()
    
    return AuthResponse(
        success=True,
        message="PIN changed successfully"
    )


@router.get("/check-phone/{phone}")
async def check_phone(phone: str, db: AsyncSession = Depends(get_db)):
    """Check if a phone number is registered."""
    
    result = await db.execute(select(User).where(User.phone == phone))
    user = result.scalar_one_or_none()
    
    return {
        "registered": user is not None,
        "has_pin": user.pin_hash is not None if user else False
    }


@router.get("/me")
async def get_current_user(request: Request, db: AsyncSession = Depends(get_db)):
    """Get current authenticated user from token."""
    import jwt
    
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Authorization header required")
    
    token = auth_header.split(" ")[1]
    
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        user_id = payload.get("sub")
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return UserResponse(
        id=user.id,
        name=user.name,
        phone=user.phone,
        city=user.city,
        roles=user.roles or ["customer"],
        is_admin=user.is_admin or False,
        profile_photo_url=user.profile_photo_url
    )


# ============== Legacy Compatibility ==============
# These endpoints maintain backward compatibility with the existing frontend

@router.post("/login-or-register")
async def login_or_register(request: Request, db: AsyncSession = Depends(get_db)):
    """Legacy endpoint: Login existing user or register new one.
    
    This maintains compatibility with the existing frontend that uses
    phone number only for initial auth.
    """
    data = await request.json()
    phone = data.get("phone")
    name = data.get("name", "Customer")
    
    if not phone:
        raise HTTPException(status_code=400, detail="Phone number required")
    
    # Find or create user
    result = await db.execute(select(User).where(User.phone == phone))
    user = result.scalar_one_or_none()
    
    if not user:
        # Create new user without PIN (will need to set PIN later)
        user = User(
            id=str(uuid.uuid4()),
            name=name,
            phone=phone,
            city="Thane",
            is_admin=False,
            roles=["customer"],
            created_at=datetime.now(timezone.utc)
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
    
    # Update last login
    await db.execute(
        update(User)
        .where(User.id == user.id)
        .values(last_login_at=datetime.now(timezone.utc))
    )
    await db.commit()
    
    # Generate token
    token = generate_token(user.id, user.roles or ["customer"])
    
    return {
        "success": True,
        "user": {
            "id": user.id,
            "name": user.name,
            "phone": user.phone,
            "city": user.city,
            "roles": user.roles or ["customer"],
            "is_admin": user.is_admin or False,
            "profile_photo_url": user.profile_photo_url,
            "has_pin": user.pin_hash is not None
        },
        "token": token
    }
