"""Authentication, JWT, and role-based access control."""
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from datetime import datetime, timezone
from database import db
import jwt
import os
import logging

logger = logging.getLogger(__name__)

JWT_SECRET = os.environ.get('JWT_SECRET', 'aquahobbyist_secret')
JWT_ALGORITHM = "HS256"
ADMIN_PHONE = os.environ.get('ADMIN_PHONE', '9221802706')

security = HTTPBearer()

# ============== ROLE CONSTANTS ==============
ROLE_CUSTOMER = "customer"
ROLE_EMPLOYEE = "employee"
ROLE_SHOP_ADMIN = "shop_admin"
ROLE_SUPER_ADMIN = "super_admin"

ALL_ROLES = [ROLE_CUSTOMER, ROLE_EMPLOYEE, ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN]


def get_default_roles(phone: str) -> list:
    """Determine default roles for a phone number."""
    if phone == ADMIN_PHONE:
        return [ROLE_CUSTOMER, ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN]
    return [ROLE_CUSTOMER]


def create_token(user_id: str, phone: str, is_admin: bool, roles: list = None, active_role: str = None) -> str:
    """Create JWT token with role information."""
    payload = {
        "user_id": user_id,
        "phone": phone,
        "is_admin": is_admin,
        "roles": roles or [ROLE_CUSTOMER],
        "active_role": active_role or (roles[0] if roles else ROLE_CUSTOMER),
        "exp": datetime.now(timezone.utc).timestamp() + 86400 * 7  # 7 days
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Get current authenticated user from JWT."""
    payload = decode_token(credentials.credentials)
    # Backward compat: if no roles in token, derive from is_admin
    if "roles" not in payload:
        if payload.get("is_admin"):
            payload["roles"] = [ROLE_CUSTOMER, ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN]
        else:
            payload["roles"] = [ROLE_CUSTOMER]
    return payload


async def get_admin_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Require shop_admin or super_admin role."""
    payload = decode_token(credentials.credentials)
    roles = payload.get("roles", [])
    # Backward compat
    if not roles and payload.get("is_admin"):
        roles = [ROLE_CUSTOMER, ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN]
    if ROLE_SHOP_ADMIN not in roles and ROLE_SUPER_ADMIN not in roles:
        if not payload.get("is_admin"):
            raise HTTPException(status_code=403, detail="Admin access required")
    payload["roles"] = roles
    return payload


async def get_staff_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Require employee, shop_admin, or super_admin role."""
    payload = decode_token(credentials.credentials)
    roles = payload.get("roles", [])
    if not roles and payload.get("is_admin"):
        roles = [ROLE_CUSTOMER, ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN]
    if not any(r in roles for r in [ROLE_EMPLOYEE, ROLE_SHOP_ADMIN, ROLE_SUPER_ADMIN]):
        if not payload.get("is_admin"):
            raise HTTPException(status_code=403, detail="Staff access required")
    payload["roles"] = roles
    return payload


async def get_super_admin(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Require super_admin role only."""
    payload = decode_token(credentials.credentials)
    roles = payload.get("roles", [])
    if ROLE_SUPER_ADMIN not in roles:
        # Backward compat: check is_admin + phone
        if not payload.get("is_admin"):
            raise HTTPException(status_code=403, detail="Super admin access required")
    payload["roles"] = roles
    return payload


def has_role(user: dict, role: str) -> bool:
    """Check if user has a specific role."""
    return role in user.get("roles", [])
