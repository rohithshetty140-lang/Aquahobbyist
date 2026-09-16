"""Emergent Object Storage Service

Provides persistent file storage using Emergent's object storage API.
This replaces ephemeral pod-local storage for production deployments.
"""

import os
import requests
import logging
from typing import Optional, Tuple

logger = logging.getLogger(__name__)

# Storage configuration
STORAGE_BASE = (os.environ.get("INTEGRATION_PROXY_URL") or "").strip() or "https://integrations.emergentagent.com"
STORAGE_URL = STORAGE_BASE.rstrip("/") + "/objstore/api/v1/storage"
EMERGENT_KEY = os.environ.get("EMERGENT_LLM_KEY")
APP_NAME = "matsya"

# Module-level storage key (initialized once)
_storage_key: Optional[str] = None
_storage_initialized: bool = False


def init_storage(force: bool = False) -> Optional[str]:
    """Initialize storage and get a reusable storage key.
    
    Args:
        force: If True, reinitializes even if already initialized
        
    Returns:
        Storage key string, or None if initialization fails
    """
    global _storage_key, _storage_initialized
    
    if _storage_key and not force:
        return _storage_key
    
    if not EMERGENT_KEY:
        logger.warning("EMERGENT_LLM_KEY not set, object storage unavailable")
        return None
    
    try:
        resp = requests.post(
            f"{STORAGE_URL}/init",
            json={"emergent_key": EMERGENT_KEY},
            timeout=30
        )
        resp.raise_for_status()
        _storage_key = resp.json()["storage_key"]
        _storage_initialized = True
        logger.info("Emergent object storage initialized successfully")
        return _storage_key
    except Exception as e:
        logger.error(f"Failed to initialize object storage: {e}")
        _storage_initialized = False
        return None


def put_object(path: str, data: bytes, content_type: str) -> Optional[dict]:
    """Upload a file to object storage.
    
    Args:
        path: Storage path (without leading slash), e.g., "matsya/uploads/image.jpg"
        data: File content as bytes
        content_type: MIME type of the file
        
    Returns:
        Dict with path, size, etag on success, None on failure
    """
    key = init_storage()
    if not key:
        return None
    
    try:
        resp = requests.put(
            f"{STORAGE_URL}/objects/{path}",
            headers={"X-Storage-Key": key, "Content-Type": content_type},
            data=data,
            timeout=120
        )
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 404:
            # Storage key might be stale, try reinitializing once
            key = init_storage(force=True)
            if key:
                try:
                    resp = requests.put(
                        f"{STORAGE_URL}/objects/{path}",
                        headers={"X-Storage-Key": key, "Content-Type": content_type},
                        data=data,
                        timeout=120
                    )
                    resp.raise_for_status()
                    return resp.json()
                except Exception:
                    pass
        logger.error(f"Failed to upload to object storage: {e}")
        return None
    except Exception as e:
        logger.error(f"Failed to upload to object storage: {e}")
        return None


def get_object(path: str) -> Optional[Tuple[bytes, str]]:
    """Download a file from object storage.
    
    Args:
        path: Storage path of the file
        
    Returns:
        Tuple of (content_bytes, content_type), or None on failure
    """
    key = init_storage()
    if not key:
        return None
    
    try:
        resp = requests.get(
            f"{STORAGE_URL}/objects/{path}",
            headers={"X-Storage-Key": key},
            timeout=60
        )
        resp.raise_for_status()
        return resp.content, resp.headers.get("Content-Type", "application/octet-stream")
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 404:
            # Try reinitializing storage key once
            key = init_storage(force=True)
            if key:
                try:
                    resp = requests.get(
                        f"{STORAGE_URL}/objects/{path}",
                        headers={"X-Storage-Key": key},
                        timeout=60
                    )
                    resp.raise_for_status()
                    return resp.content, resp.headers.get("Content-Type", "application/octet-stream")
                except Exception:
                    pass
        logger.error(f"Failed to download from object storage: {e}")
        return None
    except Exception as e:
        logger.error(f"Failed to download from object storage: {e}")
        return None


def is_storage_available() -> bool:
    """Check if object storage is available and initialized."""
    return _storage_initialized and _storage_key is not None


def get_storage_path(prefix: str, filename: str) -> str:
    """Generate a storage path with app prefix.
    
    Args:
        prefix: Path prefix (e.g., "uploads", "gallery")
        filename: The filename
        
    Returns:
        Full storage path like "matsya/uploads/filename.jpg"
    """
    return f"{APP_NAME}/{prefix}/{filename}"


# MIME type mapping
MIME_TYPES = {
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "png": "image/png",
    "gif": "image/gif",
    "webp": "image/webp",
    "pdf": "application/pdf",
    "json": "application/json",
    "csv": "text/csv",
    "txt": "text/plain"
}


def get_mime_type(filename: str, default: str = "application/octet-stream") -> str:
    """Get MIME type from filename extension."""
    if "." in filename:
        ext = filename.rsplit(".", 1)[-1].lower()
        return MIME_TYPES.get(ext, default)
    return default
