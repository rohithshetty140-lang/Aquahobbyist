"""
Gallery Router - Photo gallery management with tenant isolation
===============================================================

TENANT SECURITY APPLIED:
- All gallery operations are shop-scoped
- CREATE derives shop_id from authorized context
- READ returns only authorized shop's gallery (customer/public views show active shop)
- UPDATE/DELETE validate shop ownership
- Cross-shop gallery access blocked
"""
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form, Request, Header
from database import db
from auth import get_current_user, get_admin_user
from shop_context import get_admin_shop_context, get_optional_shop_context, LEGACY_SHOP_ID
from services.storage_service import put_object, get_storage_path
from datetime import datetime, timezone
from typing import Optional
import uuid
import logging
from starlette.concurrency import run_in_threadpool

logger = logging.getLogger(__name__)
router = APIRouter(tags=["gallery"])


@router.get("/gallery")
async def get_gallery(
    x_shop_id: Optional[str] = Header(None, alias="X-Shop-Id")
):
    """
    Get gallery items - shop-scoped if X-Shop-Id provided.
    
    Public endpoint for customer-facing gallery.
    Returns only the specified shop's gallery items.
    """
    if x_shop_id:
        # Shop-specific gallery
        items = await db.gallery.find(
            {"shop_id": x_shop_id, "is_active": {"$ne": False}, "is_deleted": {"$ne": True}},
            {"_id": 0}
        ).sort([("display_order", 1), ("created_at", -1)]).to_list(100)
    else:
        # All non-legacy galleries (backward compat)
        items = []
    
    return items


@router.post("/admin/gallery")
async def upload_gallery_item(
    request: Request,
    file: UploadFile = File(...),
    notes: str = Form(""),
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Upload a new gallery image - SHOP-SCOPED."""
    shop_id = shop_context["shop_id"]
    user_id = shop_context["user_id"]
    
    # Validate file type
    allowed_types = ["image/jpeg", "image/png", "image/webp", "image/gif"]
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Invalid file type. Only images allowed.")
    
    # Generate unique filename
    ext = file.filename.split(".")[-1] if "." in file.filename else "jpg"
    filename = f"gallery_{uuid.uuid4().hex[:12]}.{ext}"
    content = await file.read(8 * 1024 * 1024 + 1)
    if len(content) > 8 * 1024 * 1024:
        raise HTTPException(413, detail="Image must be no larger than 8 MB")
    try:
        from PIL import Image
        from io import BytesIO
        image = Image.open(BytesIO(content))
        image.verify()
    except Exception:
        raise HTTPException(400, detail="The file is not a valid image")
    
    # Upload to object storage
    storage_path = get_storage_path("gallery", filename)
    result = await run_in_threadpool(put_object, storage_path, content, file.content_type or "image/jpeg")
    
    if not result:
        raise HTTPException(
            status_code=503,
            detail="File storage service unavailable. Please try again later."
        )
    
    logger.info(f"Uploaded gallery image {filename} to object storage for shop {shop_id}")
    
    # Create gallery entry with shop_id
    now = datetime.now(timezone.utc).isoformat()
    item = {
        "id": str(uuid.uuid4()),
        "shop_id": shop_id,  # TENANT ISOLATION
        "filename": filename,
        "storage_path": result.get("path", storage_path),
        "image_url": f"/api/uploads/{filename}",
        "notes": notes,
        "is_active": True,
        "is_deleted": False,
        "display_order": 0,
        "uploaded_by": user_id,
        "created_at": now
    }
    await db.gallery.insert_one(item)
    item.pop("_id", None)
    
    return item


@router.get("/admin/gallery")
async def get_admin_gallery(
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Get all gallery items for admin's shop - TENANT ISOLATED."""
    shop_id = shop_context["shop_id"]
    
    items = await db.gallery.find(
        {"shop_id": shop_id, "is_deleted": {"$ne": True}},  # TENANT FILTER
        {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    
    return items


@router.put("/admin/gallery/{item_id}")
async def update_gallery_item(
    item_id: str,
    update_data: dict,
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Update gallery item notes - TENANT ISOLATED."""
    shop_id = shop_context["shop_id"]
    
    update_fields = {"updated_at": datetime.now(timezone.utc).isoformat()}
    if "notes" in update_data:
        update_fields["notes"] = update_data["notes"]
    if "is_active" in update_data:
        if not isinstance(update_data["is_active"], bool):
            raise HTTPException(422, detail="Active must be true or false")
        update_fields["is_active"] = update_data["is_active"]
    if "display_order" in update_data:
        value = update_data["display_order"]
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise HTTPException(422, detail="Display order must be a non-negative integer")
        update_fields["display_order"] = value
    
    result = await db.gallery.find_one_and_update(
        {"id": item_id, "shop_id": shop_id},  # TENANT FILTER
        {"$set": update_fields},
        return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="Gallery item not found")
    result.pop("_id", None)
    return result


@router.delete("/admin/gallery/{item_id}")
async def delete_gallery_item(
    item_id: str,
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Delete a gallery item - TENANT ISOLATED."""
    shop_id = shop_context["shop_id"]
    
    item = await db.gallery.find_one(
        {"id": item_id, "shop_id": shop_id}  # TENANT FILTER
    )
    if not item:
        raise HTTPException(status_code=404, detail="Gallery item not found")
    
    # Delete from database
    await db.gallery.update_one({"id": item_id, "shop_id": shop_id}, {"$set": {"is_deleted": True, "is_active": False, "updated_at": datetime.now(timezone.utc).isoformat()}})
    
    logger.info(f"Deleted gallery item {item_id} from shop {shop_id}")
    return {"success": True}
