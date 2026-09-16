"""Upload router - File/image upload handling with Emergent Object Storage."""
from fastapi import APIRouter, HTTPException, UploadFile, File
from fastapi.responses import Response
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
    content = await file.read()
    
    # Upload to object storage
    storage_path = get_storage_path("uploads", filename)
    result = put_object(storage_path, content, file.content_type or "image/jpeg")
    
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
    storage_path = get_storage_path("uploads", filename)
    result = get_object(storage_path)
    
    if not result:
        raise HTTPException(status_code=404, detail="File not found")
    
    content, content_type = result
    return Response(content=content, media_type=content_type)
