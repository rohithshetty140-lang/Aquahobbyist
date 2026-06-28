"""Gallery router - Photo gallery management."""
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form
from database import db, UPLOAD_DIR
from auth import get_current_user, get_admin_user
from datetime import datetime, timezone
import uuid
import aiofiles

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
    """Upload a new gallery image."""
    # Validate file type
    allowed_types = ["image/jpeg", "image/png", "image/webp", "image/gif"]
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Invalid file type. Only images allowed.")
    
    # Generate unique filename
    ext = file.filename.split(".")[-1] if "." in file.filename else "jpg"
    filename = f"gallery_{uuid.uuid4().hex[:12]}.{ext}"
    filepath = UPLOAD_DIR / filename
    
    # Save file
    async with aiofiles.open(filepath, 'wb') as f:
        content = await file.read()
        await f.write(content)
    
    # Create gallery entry
    now = datetime.now(timezone.utc).isoformat()
    item = {
        "id": str(uuid.uuid4()),
        "filename": filename,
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
    """Delete a gallery item."""
    item = await db.gallery.find_one({"id": item_id})
    if not item:
        raise HTTPException(status_code=404, detail="Gallery item not found")
    
    # Delete file
    filepath = UPLOAD_DIR / item.get("filename", "")
    if filepath.exists():
        filepath.unlink()
    
    # Delete from database
    await db.gallery.delete_one({"id": item_id})
    
    return {"success": True}
