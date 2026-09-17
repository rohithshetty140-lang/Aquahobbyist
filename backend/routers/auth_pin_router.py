"""Mobile/PIN authentication, explicit onboarding and answer-verified recovery."""
import hashlib
import unicodedata
import uuid
from datetime import datetime, timezone, timedelta
import bcrypt
import jwt
from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel, Field, ConfigDict
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError
from database import db
from auth import get_current_user, JWT_SECRET

router = APIRouter(prefix="/api/auth", tags=["PIN Authentication"])
MAX_PIN_ATTEMPTS = 4
LOCKOUT_DURATION_MINUTES = 15
PIN_LENGTH = 4


class Mobile(BaseModel):
    phone: str = Field(pattern=r"^[0-9]{10}$")


class RecoveryAnswers(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    favourite_colour: str = Field(min_length=2, max_length=100)
    mother_name: str = Field(min_length=2, max_length=150)


class RegisterRequest(Mobile, RecoveryAnswers):
    name: str = Field(min_length=2, max_length=100)
    pin: str = Field(pattern=r"^[0-9]{4}$")
    city: str = Field(default="", max_length=100)


class PinLoginRequest(Mobile):
    pin: str = Field(pattern=r"^[0-9]{4}$")


class ResetPinRequest(Mobile, RecoveryAnswers):
    new_pin: str = Field(pattern=r"^[0-9]{4}$")


class SetupRequest(RecoveryAnswers):
    name: str = Field(min_length=2, max_length=100)
    current_pin: str = Field(pattern=r"^[0-9]{4}$")


def hash_pin(pin: str) -> str:
    return bcrypt.hashpw(pin.encode(), bcrypt.gensalt()).decode()


def verify_pin(pin: str, pin_hash: str) -> bool:
    try:
        return bcrypt.checkpw(pin.encode(), pin_hash.encode())
    except (ValueError, TypeError, AttributeError):
        return False


def answer_digest(answer):
    normalized = " ".join(unicodedata.normalize("NFKC", answer).casefold().split())
    return hashlib.sha256(normalized.encode()).hexdigest()


def sanitize_user(user):
    hidden = {"_id", "pin_hash", "password_hash", "recovery_hashes", "pin_attempts", "pin_locked_until", "recovery_attempts", "recovery_locked_until"}
    return {**{k: v for k, v in user.items() if k not in hidden}, "has_pin": bool(user.get("pin_hash")), "recovery_configured": bool(user.get("recovery_hashes"))}


def generate_token(user_id, roles, token_version=0, last_active_role=None):
    active = last_active_role if last_active_role in roles else next((r for r in ["super_admin", "shop_admin", "employee", "customer"] if r in roles), "customer")
    return jwt.encode({"user_id": user_id, "roles": roles, "active_role": active, "token_version": token_version,
        "iat": datetime.now(timezone.utc), "exp": datetime.now(timezone.utc) + timedelta(days=7)}, JWT_SECRET, algorithm="HS256")


def is_account_locked(value):
    if not value:
        return False
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00")) if isinstance(value, str) else value
    return parsed.replace(tzinfo=timezone.utc) > datetime.now(timezone.utc) if parsed.tzinfo is None else parsed > datetime.now(timezone.utc)


async def reserve_attempt(user, prefix="pin"):
    """Reserve an attempt atomically, including concurrent requests; lock on the fourth."""
    now = datetime.now(timezone.utc)
    locked = prefix + "_locked_until"
    attempts = prefix + "_attempts"
    if user.get(attempts) is None:
        await db.users.update_one({"id": user["id"], attempts: None}, {"$set": {attempts: 0}})
    if is_account_locked(user.get(locked)):
        raise HTTPException(423, detail="Too many attempts. Please wait 15 minutes before trying again.")
    if user.get(locked):
        await db.users.update_one({"id": user["id"], locked: user[locked]}, {"$set": {attempts: 0, locked: None}})
    updated = await db.users.find_one_and_update(
        {"id": user["id"], "$or": [{attempts: {"$lt": MAX_PIN_ATTEMPTS}}, {attempts: {"$exists": False}}]},
        {"$inc": {attempts: 1}}, projection={"_id": 0, attempts: 1}, return_document=ReturnDocument.AFTER)
    if not updated:
        raise HTTPException(423, detail="Too many attempts. Please wait 15 minutes before trying again.")
    count = updated[attempts]
    if count >= MAX_PIN_ATTEMPTS:
        await db.users.update_one({"id": user["id"], attempts: {"$gte": MAX_PIN_ATTEMPTS}}, {"$set": {locked: (now + timedelta(minutes=15)).isoformat()}})
    return count


async def throttle(request, action):
    # Mongo-backed per-connection throttling; never trust a client-supplied IP header.
    bucket = int(datetime.now(timezone.utc).timestamp()) // 60
    key = f"{action}:{request.client.host}:{bucket}"
    result = await db.auth_rate_limits.find_one_and_update({"id": key}, {"$inc": {"count": 1}, "$setOnInsert": {"expires_at": datetime.now(timezone.utc) + timedelta(minutes=2)}}, upsert=True, return_document=True)
    if result["count"] > 60:
        raise HTTPException(429, detail="Too many requests. Please try again shortly.")


def session(user):
    return {"success": True, "message": "Signed in", "user": sanitize_user(user), "token": generate_token(user["id"], user.get("roles", ["customer"]), user.get("token_version", 0), user.get("last_active_role"))}


@router.post("/register")
async def register(data: RegisterRequest, request: Request):
    await throttle(request, "register")
    if await db.users.find_one({"phone": data.phone}, {"_id": 0, "id": 1}):
        raise HTTPException(409, detail="This number is already registered. Sign in with your PIN.")
    user = {"id": str(uuid.uuid4()), "phone": data.phone, "name": data.name, "city": data.city, "roles": ["customer"], "is_admin": False,
        "pin_hash": hash_pin(data.pin), "recovery_hashes": {"colour": hash_pin(answer_digest(data.favourite_colour)), "mother": hash_pin(answer_digest(data.mother_name))},
        "pin_attempts": 0, "recovery_attempts": 0, "pin_locked_until": None, "recovery_locked_until": None, "token_version": 0,
        "created_at": datetime.now(timezone.utc).isoformat()}
    try:
        await db.users.insert_one(user.copy())
    except DuplicateKeyError:
        raise HTTPException(409, detail="This number is already registered. Sign in with your PIN.")
    return session(user)


@router.post("/login/pin")
async def login_with_pin(data: PinLoginRequest, request: Request):
    await throttle(request, "login")
    user = await db.users.find_one({"phone": data.phone}, {"_id": 0})
    if not user or not user.get("pin_hash"):
        raise HTTPException(401, detail="Invalid mobile number or PIN")
    count = await reserve_attempt(user)
    if not verify_pin(data.pin, user["pin_hash"]):
        raise HTTPException(423 if count == MAX_PIN_ATTEMPTS else 401, detail="Too many attempts. Please wait 15 minutes or use Forgot PIN." if count == MAX_PIN_ATTEMPTS else f"Incorrect PIN. {MAX_PIN_ATTEMPTS - count} attempts remaining.")
    await db.users.update_one({"id": user["id"]}, {"$set": {"pin_attempts": 0, "pin_locked_until": None, "last_login_at": datetime.now(timezone.utc).isoformat()}})
    return session(user)


@router.post("/recovery/setup")
async def setup_recovery(data: SetupRequest, current_user: dict = Depends(get_current_user)):
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    count = await reserve_attempt(user)
    if not verify_pin(data.current_pin, user.get("pin_hash")):
        raise HTTPException(423 if count == 4 else 401, detail="Current PIN is incorrect")
    hashes = {"colour": hash_pin(answer_digest(data.favourite_colour)), "mother": hash_pin(answer_digest(data.mother_name))}
    updated = await db.users.find_one_and_update({"id": user["id"]}, {"$set": {"name": data.name, "recovery_hashes": hashes, "recovery_attempts": 0, "recovery_locked_until": None, "pin_attempts": 0, "pin_locked_until": None, "updated_at": datetime.now(timezone.utc).isoformat()}}, projection={"_id": 0}, return_document=True)
    return session(updated)


@router.post("/reset-pin")
async def reset_pin(data: ResetPinRequest, request: Request):
    await throttle(request, "recovery")
    user = await db.users.find_one({"phone": data.phone}, {"_id": 0})
    if not user or not user.get("recovery_hashes"):
        raise HTTPException(400, detail="Recovery is unavailable or the details do not match. Existing accounts must first set recovery answers while signed in.")
    count = await reserve_attempt(user, "recovery")
    colour = verify_pin(answer_digest(data.favourite_colour), user["recovery_hashes"].get("colour"))
    mother = verify_pin(answer_digest(data.mother_name), user["recovery_hashes"].get("mother"))
    if not (colour and mother):
        raise HTTPException(423 if count == 4 else 400, detail="Recovery answers do not match." if count < 4 else "Too many recovery attempts. Please wait 15 minutes.")
    await db.users.update_one({"id": user["id"]}, {"$set": {"pin_hash": hash_pin(data.new_pin), "pin_attempts": 0, "pin_locked_until": None, "recovery_attempts": 0, "recovery_locked_until": None, "updated_at": datetime.now(timezone.utc).isoformat()}, "$inc": {"token_version": 1}})
    return {"success": True, "message": "PIN reset. Sign in with your new PIN."}


@router.get("/check-phone/{phone}")
async def check_phone(phone: str, request: Request):
    await throttle(request, "check")
    if not phone.isdigit() or len(phone) != 10:
        raise HTTPException(422, detail="Enter a 10-digit mobile number")
    user = await db.users.find_one({"phone": phone}, {"_id": 0, "id": 1, "pin_hash": 1})
    return {"registered": bool(user), "has_pin": bool(user and user.get("pin_hash"))}