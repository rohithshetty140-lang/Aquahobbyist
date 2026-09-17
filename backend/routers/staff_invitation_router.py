import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from database import db
from auth import get_current_user
from shop_context import get_admin_shop_context
from services.staff_membership import accept_invitation, notify

router = APIRouter(prefix="/staff-invitations", tags=["staff-invitations"])

class InvitationInput(BaseModel):
    phone: str = Field(pattern=r"^[0-9]{10}$")
    role: str = "employee"

@router.get("")
async def owner_invitations(context: dict = Depends(get_admin_shop_context)):
    return await db.staff_invitations.find({"shop_id": context["shop_id"], "status": {"$in": ["pending", "accepting"]}}, {"_id": 0}).sort("created_at", -1).to_list(200)

@router.post("")
async def invite(data: InvitationInput, context: dict = Depends(get_admin_shop_context)):
    if data.role not in ["employee", "senior_staff", "manager"]:
        raise HTTPException(422, detail="Invalid staff role")
    user = await db.users.find_one({"phone": data.phone}, {"_id": 0, "id": 1})
    if user and await db.shop_staff.find_one({"shop_id": context["shop_id"], "staff_id": user["id"], "status": "active"}, {"_id": 0, "id": 1}):
        raise HTTPException(409, detail="This worker is already active in your shop")
    existing = await db.staff_invitations.find_one({"shop_id": context["shop_id"], "phone": data.phone, "status": {"$in": ["pending", "accepting"]}}, {"_id": 0})
    if existing:
        return existing
    invitation = {"id": str(uuid.uuid4()), "shop_id": context["shop_id"], "shop_name": context["shop"]["name"], "phone": data.phone, "role": data.role, "status": "pending", "created_by": context["user_id"], "created_at": datetime.now(timezone.utc).isoformat()}
    await db.staff_invitations.insert_one(invitation.copy())
    if user:
        await notify(user["id"], context["shop_id"], "Shop invitation", f"{context['shop']['name']} has invited you to join as staff.", "staff_invitation")
    return invitation

@router.get("/my")
async def my_invitations(user: dict = Depends(get_current_user)):
    account = await db.users.find_one({"id": user["user_id"]}, {"_id": 0, "phone": 1})
    return await db.staff_invitations.find({"phone": account["phone"], "status": {"$in": ["pending", "accepting"]}}, {"_id": 0}).sort("created_at", -1).to_list(100)

@router.post("/{invitation_id}/accept")
async def accept(invitation_id: str, user: dict = Depends(get_current_user)):
    from routers.auth_pin_router import session
    return session(await accept_invitation(invitation_id, user))

@router.post("/{invitation_id}/decline")
async def decline(invitation_id: str, user: dict = Depends(get_current_user)):
    account = await db.users.find_one({"id": user["user_id"]}, {"_id": 0, "phone": 1})
    result = await db.staff_invitations.update_one({"id": invitation_id, "phone": account["phone"], "status": "pending"}, {"$set": {"status": "declined", "updated_at": datetime.now(timezone.utc).isoformat()}})
    if not result.matched_count:
        raise HTTPException(404, detail="Invitation unavailable")
    return {"success": True}