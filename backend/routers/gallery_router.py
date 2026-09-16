"""Gallery router - Photo gallery management with Emergent Object Storage."""
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form
from database import db
from auth import get_current_user, get_admin_user
from services.storage_service import put_object, get_storage_path
from datetime import datetime, timezone
import uuid
import logging

logger = logging.getLogger(__name__)
router = APIRouter(tags=["gallery"])


@router.get("/gallery")
async def get_gallery():
    """Get all gallery items (public)."""
    items = await db.gallery.find({}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return items


@router.post("/admin/gallery")
async def upload_gallery_item(
    file: UploadFile = File(...),
    notes: str = Form(""),
    current_user: dict = Depends(get_admin_user)
):
    """Upload a new gallery image to Emergent Object Storage."""
    # Validate file type
    allowed_types = ["image/jpeg", "image/png", "image/webp", "image/gif"]
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Invalid file type. Only images allowed.")
    
    # Generate unique filename
    ext = file.filename.split(".")[-1] if "." in file.filename else "jpg"
    filename = f"gallery_{uuid.uuid4().hex[:12]}.{ext}"
    content = await file.read()
    
    # Upload to object storage
    storage_path = get_storage_path("gallery", filename)
    result = put_object(storage_path, content, file.content_type or "image/jpeg")
    
    if not result:
        raise HTTPException(
            status_code=503,
            detail="File storage service unavailable. Please try again later."
        )
    
    logger.info(f"Uploaded gallery image {filename} to object storage")
    
    # Create gallery entry
    now = datetime.now(timezone.utc).isoformat()
    item = {
        "id": str(uuid.uuid4()),
        "filename": filename,
        "storage_path": result.get("path", storage_path),
        "image_url": f"/api/uploads/{filename}",
        "notes": notes,
        "uploaded_by": current_user["user_id"],
        "created_at": now
    }
    await db.gallery.insert_one(item)
    item.pop("_id", None)
    
    return item


@router.put("/admin/gallery/{item_id}")
async def update_gallery_item(item_id: str, update_data: dict, current_user: dict = Depends(get_admin_user)):
    """Update gallery item notes."""
    update_fields = {"updated_at": datetime.now(timezone.utc).isoformat()}
    if "notes" in update_data:
        update_fields["notes"] = update_data["notes"]
    
    result = await db.gallery.find_one_and_update(
        {"id": item_id},
        {"$set": update_fields},
        return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="Gallery item not found")
    result.pop("_id", None)
    return result


@router.delete("/admin/gallery/{item_id}")
async def delete_gallery_item(item_id: str, current_user: dict = Depends(get_admin_user)):
    """Delete a gallery item.
    
    Note: Object storage doesn't support delete, so we only remove the DB reference.
    The file remains in storage but becomes inaccessible.
    """
    item = await db.gallery.find_one({"id": item_id})
    if not item:
        raise HTTPException(status_code=404, detail="Gallery item not found")
    
    # Delete from database (soft delete - storage has no delete API)
    await db.gallery.delete_one({"id": item_id})
    
    logger.info(f"Deleted gallery item {item_id} (storage file remains)")
    return {"success": True}
