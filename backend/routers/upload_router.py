"""Upload router - File/image upload handling with Emergent Object Storage."""
from fastapi import APIRouter, HTTPException, UploadFile, File
from fastapi.responses import Response
from fastapi.responses import FileResponse
from starlette.concurrency import run_in_threadpool
from database import db, UPLOAD_DIR
from services.storage_service import (
    put_object, get_object, get_storage_path
)
import uuid
import logging

logger = logging.getLogger(__name__)
router = APIRouter(tags=["upload"])


@router.post("/upload/image")
async def upload_image(file: UploadFile = File(...)):
    """Upload an image file to Emergent Object Storage."""
    allowed_types = ["image/jpeg", "image/png", "image/webp", "image/gif"]
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Invalid file type. Only images allowed.")
    
    # Generate unique filename
    ext = file.filename.split(".")[-1] if "." in file.filename else "jpg"
    filename = f"upload_{uuid.uuid4().hex[:12]}.{ext}"
    content = await file.read(5 * 1024 * 1024 + 1)
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(413, detail="Image must be no larger than 5 MB")
    try:
        from PIL import Image
        from io import BytesIO
        image = Image.open(BytesIO(content))
        image.verify()
    except Exception:
        raise HTTPException(400, detail="The file is not a valid image")
    
    # Upload to object storage
    storage_path = get_storage_path("uploads", filename)
    result = await run_in_threadpool(put_object, storage_path, content, file.content_type or "image/jpeg")
    
    if not result:
        raise HTTPException(
            status_code=503,
            detail="File storage service unavailable. Please try again later."
        )
    
    logger.info(f"Uploaded {filename} to object storage")
    return {
        "url": f"/api/uploads/{filename}",
        "filename": filename,
        "storage_path": result.get("path", storage_path)
    }


@router.get("/uploads/{filename}")
async def get_upload(filename: str):
    """Serve an uploaded file from Emergent Object Storage."""
    if '/' in filename or '\\' in filename or filename.startswith('.'):
        raise HTTPException(404, detail="File not found")
    # Preserve legacy local originals; new uploads always use persistent storage.
    local = UPLOAD_DIR / filename
    if local.is_file():
        return FileResponse(local)
    record = await db.gallery.find_one({"filename": filename}, {"_id": 0, "storage_path": 1, "is_deleted": 1})
    if record and record.get("is_deleted"):
        raise HTTPException(404, detail="File not found")
    storage_path = record.get("storage_path") if record else None
    storage_path = storage_path or get_storage_path("gallery" if filename.startswith('gallery_') else "uploads", filename)
    result = await run_in_threadpool(get_object, storage_path)
    
    if not result:
        raise HTTPException(status_code=404, detail="File not found")
    
    content, content_type = result
    return Response(content=content, media_type=content_type, headers={"Cache-Control": "public, max-age=300", "X-Content-Type-Options": "nosniff"})
