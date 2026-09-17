"""Product router - Products, categories, inventory with TENANT SECURITY."""
from fastapi import APIRouter, HTTPException, Depends, Header
from typing import Optional
from database import db
from auth import get_current_user, get_admin_user
from shop_context import get_shop_context, get_admin_shop_context, LEGACY_SHOP_ID
from datetime import datetime, timezone
import uuid
from models.product_config import ProductInput, CategoryInput
from routers.service_router import validated

router = APIRouter(tags=["products"])


@router.get("/products")
async def get_products(x_shop_id: Optional[str] = Header(None, alias="X-Shop-Id")):
    """Get all active products - SHOP-SCOPED if header provided."""
    query = {"is_active": True}
    
    # If shop_id provided, filter by shop
    if x_shop_id:
        query["shop_id"] = x_shop_id
    else:
        # Exclude legacy shop from public queries
        return []
    disabled = await db.categories.find({"shop_id": x_shop_id, "is_active": False}, {"_id": 0, "id": 1, "name": 1}).to_list(1000)
    if disabled:
        query["$nor"] = [{"category_id": {"$in": [c["id"] for c in disabled]}}, {"category": {"$in": [c["name"] for c in disabled]}}]
    
    products = await db.products.find(query, {"_id": 0}).to_list(500)
    return products


@router.get("/products/{product_id}")
async def get_product(
    product_id: str,
    x_shop_id: Optional[str] = Header(None, alias="X-Shop-Id")
):
    """Get a specific product - validates shop context if provided."""
    if not x_shop_id:
        raise HTTPException(400, detail="Select a shop")
    query = {"id": product_id, "is_active": True}
    if x_shop_id:
        query["shop_id"] = x_shop_id
    
    product = await db.products.find_one(query, {"_id": 0})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@router.get("/admin/products")
async def get_all_products(shop_context: dict = Depends(get_admin_shop_context)):
    """Get all products for admin's shop - ENFORCES SHOP ISOLATION."""
    shop_id = shop_context["shop_id"]
    
    products = await db.products.find(
        {"shop_id": shop_id},
        {"_id": 0}
    ).to_list(500)
    return products


@router.post("/admin/products")
async def create_product(
    product_data: dict,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Create a new product - SCOPED TO ADMIN'S SHOP."""
    shop_id = shop_context["shop_id"]
    now = datetime.now(timezone.utc).isoformat()
    product_data = validated(ProductInput, product_data)
    category = await db.categories.find_one({"id": product_data.get("category_id"), "shop_id": shop_id, "is_active": True}, {"_id": 0})
    if not category:
        raise HTTPException(422, detail="Select an active category from this shop")
    product_data["category"] = category["name"]
    
    product = {
        "id": str(uuid.uuid4()),
        "shop_id": shop_id,  # TENANT ISOLATION
        "name": product_data.get("name"),
        "price": product_data.get("price", 0),
        "description": product_data.get("description", ""),
        "image_url": product_data.get("image_url", ""),
        "stock": product_data.get("stock", 0),
        "category": product_data.get("category", "general"),
        "category_id": category["id"],
        "is_active": product_data["is_active"],
        "created_at": now,
        "updated_at": now
    }
    await db.products.insert_one(product)
    product.pop("_id", None)
    return product


@router.put("/admin/products/{product_id}")
async def update_product(
    product_id: str,
    product_data: dict,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Update a product - ENFORCES SHOP ISOLATION."""
    shop_id = shop_context["shop_id"]
    
    # Verify product belongs to this shop
    existing = await db.products.find_one(
        {"id": product_id, "shop_id": shop_id},
        {"_id": 0}
    )
    if not existing:
        raise HTTPException(status_code=404, detail="Product not found")
    product_data = validated(ProductInput, {**existing, **product_data})
    if product_data.get("category_id"):
        category = await db.categories.find_one({"id": product_data["category_id"], "shop_id": shop_id}, {"_id": 0})
        if not category or (not category.get("is_active", True) and existing.get("category_id") != category["id"]):
            raise HTTPException(422, detail="Select an active category from this shop")
        product_data["category"] = category["name"]
    
    update_fields = {k: v for k, v in product_data.items() if v is not None and k not in ["id", "_id", "shop_id"]}
    update_fields["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    result = await db.products.find_one_and_update(
        {"id": product_id, "shop_id": shop_id},  # TENANT FILTER
        {"$set": update_fields},
        return_document=True
    )
    if result:
        result.pop("_id", None)
    return result


@router.delete("/admin/products/{product_id}")
async def delete_product(
    product_id: str,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Soft delete a product - ENFORCES SHOP ISOLATION."""
    shop_id = shop_context["shop_id"]
    
    result = await db.products.update_one(
        {"id": product_id, "shop_id": shop_id},  # TENANT FILTER
        {"$set": {"is_active": False, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Product not found")
    return {"success": True}


@router.get("/categories")
async def get_categories(x_shop_id: Optional[str] = Header(None, alias="X-Shop-Id")):
    """Get all categories - SHOP-SCOPED if header provided."""
    query = {"is_active": {"$ne": False}}
    if x_shop_id:
        query["shop_id"] = x_shop_id
    else:
        return []
    
    categories = await db.categories.find(query, {"_id": 0}).to_list(100)
    return categories


@router.post("/admin/categories")
async def create_category(
    category_data: dict,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Create a category - SCOPED TO ADMIN'S SHOP."""
    shop_id = shop_context["shop_id"]
    now = datetime.now(timezone.utc).isoformat()
    category_data = validated(CategoryInput, category_data)
    if await db.categories.find_one({"shop_id": shop_id, "name_key": category_data["name"].casefold()}, {"_id": 0, "id": 1}):
        raise HTTPException(409, detail="This category already exists")
    
    category = {
        "id": str(uuid.uuid4()),
        "shop_id": shop_id,  # TENANT ISOLATION
        "name": category_data.get("name"),
        "name_key": category_data["name"].casefold(),
        "sort_order": category_data.get("sort_order", 0),
        "is_active": category_data["is_active"],
        "created_at": now,
        "updated_at": now
    }
    await db.categories.insert_one(category)
    category.pop("_id", None)
    return category


@router.get("/admin/categories")
async def list_admin_categories(context: dict = Depends(get_admin_shop_context)):
    return await db.categories.find({"shop_id": context["shop_id"]}, {"_id": 0}).sort([("sort_order", 1), ("name", 1)]).to_list(1000)


@router.put("/admin/categories/{category_id}")
async def update_category(category_id: str, data: CategoryInput, context: dict = Depends(get_admin_shop_context)):
    sid = context["shop_id"]
    current = await db.categories.find_one({"id": category_id, "shop_id": sid}, {"_id": 0})
    if not current:
        raise HTTPException(404, detail="Category not found")
    if await db.categories.find_one({"shop_id": sid, "name_key": data.name.casefold(), "id": {"$ne": category_id}}, {"_id": 0, "id": 1}):
        raise HTTPException(409, detail="This category already exists")
    fields = {**data.model_dump(), "name_key": data.name.casefold(), "updated_at": datetime.now(timezone.utc).isoformat()}
    result = await db.categories.find_one_and_update({"id": category_id, "shop_id": sid}, {"$set": fields}, projection={"_id": 0}, return_document=True)
    await db.products.update_many({"shop_id": sid, "category_id": category_id}, {"$set": {"category": data.name}})
    return result
