"""Product router - Products, categories, inventory."""
from fastapi import APIRouter, HTTPException, Depends
from database import db
from auth import get_current_user, get_admin_user
from datetime import datetime, timezone
import uuid

router = APIRouter(tags=["products"])


@router.get("/products")
async def get_products():
    """Get all active products (public)."""
    products = await db.products.find({"is_active": True}, {"_id": 0}).to_list(500)
    return products


@router.get("/products/{product_id}")
async def get_product(product_id: str):
    """Get a specific product."""
    product = await db.products.find_one({"id": product_id}, {"_id": 0})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@router.get("/admin/products")
async def get_all_products(current_user: dict = Depends(get_admin_user)):
    """Get all products including inactive (admin)."""
    products = await db.products.find({}, {"_id": 0}).to_list(500)
    return products


@router.post("/admin/products")
async def create_product(product_data: dict, current_user: dict = Depends(get_admin_user)):
    """Create a new product."""
    now = datetime.now(timezone.utc).isoformat()
    product = {
        "id": str(uuid.uuid4()),
        "name": product_data.get("name"),
        "price": product_data.get("price", 0),
        "description": product_data.get("description", ""),
        "image_url": product_data.get("image_url", ""),
        "stock": product_data.get("stock", 0),
        "category": product_data.get("category", "general"),
        "is_active": True,
        "created_at": now,
        "updated_at": now
    }
    await db.products.insert_one(product)
    product.pop("_id", None)
    return product


@router.put("/admin/products/{product_id}")
async def update_product(product_id: str, product_data: dict, current_user: dict = Depends(get_admin_user)):
    """Update a product."""
    update_fields = {k: v for k, v in product_data.items() if v is not None and k not in ["id", "_id"]}
    update_fields["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    result = await db.products.find_one_and_update(
        {"id": product_id},
        {"$set": update_fields},
        return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="Product not found")
    result.pop("_id", None)
    return result


@router.delete("/admin/products/{product_id}")
async def delete_product(product_id: str, current_user: dict = Depends(get_admin_user)):
    """Soft delete a product (set inactive)."""
    result = await db.products.update_one(
        {"id": product_id},
        {"$set": {"is_active": False, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Product not found")
    return {"success": True}


@router.get("/products/categories/list")
async def get_product_categories():
    """Get distinct product categories."""
    categories = await db.products.distinct("category", {"is_active": True})
    return categories
