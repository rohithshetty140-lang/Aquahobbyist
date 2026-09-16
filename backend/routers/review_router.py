"""
Review Router - Reviews for services and bookings with tenant isolation
=======================================================================

TENANT SECURITY APPLIED:
- Reviews are shop-scoped through their associated bookings
- CREATE derives shop_id from the booking's shop
- Public approved reviews show by shop context
- Admin views are shop-isolated
- Cross-shop review access blocked
"""
from fastapi import APIRouter, HTTPException, Depends, Request, Header
from database import db
from auth import get_current_user, get_admin_user
from shop_context import get_admin_shop_context, get_shop_context, LEGACY_SHOP_ID
from datetime import datetime, timezone
from typing import Optional
import uuid

router = APIRouter(tags=["reviews"])


@router.post("/reviews")
async def create_review(
    review_data: dict,
    request: Request,
    shop_context: dict = Depends(get_shop_context)
):
    """Create a general review - SHOP-SCOPED."""
    user_id = shop_context["user_id"]
    shop_id = shop_context["shop_id"]
    
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    now = datetime.now(timezone.utc).isoformat()
    review = {
        "id": str(uuid.uuid4()),
        "shop_id": shop_id,  # TENANT ISOLATION
        "user_id": user_id,
        "user_name": user["name"],
        "rating": review_data.get("rating", 5),
        "feedback": review_data.get("feedback", ""),
        "status": "pending",
        "created_at": now,
        "updated_at": now
    }
    await db.reviews.insert_one(review)
    review.pop("_id", None)
    return review


@router.post("/reviews/booking")
async def create_booking_review(
    review_data: dict,
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """Create a review for a specific booking - inherits shop_id from booking."""
    user_id = current_user["user_id"]
    booking_id = review_data.get("booking_id")
    
    if not booking_id:
        raise HTTPException(status_code=400, detail="booking_id required")
    
    # Booking must belong to user
    booking = await db.bookings.find_one(
        {"id": booking_id, "user_id": user_id},
        {"_id": 0, "status": 1, "shop_id": 1}
    )
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    if booking["status"] != "completed":
        raise HTTPException(status_code=400, detail="Can only review completed bookings")
    
    # Check if already reviewed
    existing = await db.reviews.find_one({"booking_id": booking_id, "user_id": user_id})
    if existing:
        raise HTTPException(status_code=400, detail="You have already reviewed this booking")
    
    user = await db.users.find_one({"id": user_id}, {"_id": 0, "name": 1})
    now = datetime.now(timezone.utc).isoformat()
    
    review = {
        "id": str(uuid.uuid4()),
        "shop_id": booking.get("shop_id"),  # Inherit from booking
        "user_id": user_id,
        "user_name": user["name"],
        "booking_id": booking_id,
        "rating": review_data.get("rating", 5),
        "feedback": review_data.get("feedback", ""),
        "status": "pending",
        "created_at": now,
        "updated_at": now
    }
    await db.reviews.insert_one(review)
    review.pop("_id", None)
    return review


@router.get("/reviews/approved")
async def get_approved_reviews(
    x_shop_id: Optional[str] = Header(None, alias="X-Shop-Id")
):
    """
    Get approved reviews - shop-scoped if X-Shop-Id provided.
    
    Public endpoint for displaying reviews on shop page.
    """
    query = {"status": "approved"}
    if x_shop_id:
        query["shop_id"] = x_shop_id
    else:
        query["shop_id"] = {"$ne": LEGACY_SHOP_ID}
    
    reviews = await db.reviews.find(query, {"_id": 0}).sort("created_at", -1).to_list(100)
    return reviews


@router.get("/reviews/mine")
async def get_my_reviews(
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """Get current user's reviews."""
    user_id = current_user["user_id"]
    
    reviews = await db.reviews.find(
        {"user_id": user_id},
        {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    return reviews


@router.get("/reviews/my-reviewed-bookings")
async def get_my_reviewed_bookings(
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """Get booking IDs that user has already reviewed."""
    user_id = current_user["user_id"]
    
    reviews = await db.reviews.find(
        {"user_id": user_id, "booking_id": {"$exists": True}},
        {"_id": 0, "booking_id": 1}
    ).to_list(100)
    return [r["booking_id"] for r in reviews]


@router.get("/admin/reviews")
async def get_all_reviews(
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Get all reviews for admin's shop - TENANT ISOLATED."""
    shop_id = shop_context["shop_id"]
    
    reviews = await db.reviews.find(
        {"shop_id": shop_id},  # TENANT FILTER
        {"_id": 0}
    ).sort("created_at", -1).to_list(500)
    return reviews


@router.patch("/admin/reviews/{review_id}")
async def update_review_status(
    review_id: str,
    status: str,
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Update review status (approve/reject) - TENANT ISOLATED."""
    shop_id = shop_context["shop_id"]
    
    if status not in ["approved", "rejected", "pending"]:
        raise HTTPException(status_code=400, detail="Invalid status")
    
    result = await db.reviews.find_one_and_update(
        {"id": review_id, "shop_id": shop_id},  # TENANT FILTER
        {"$set": {"status": status, "updated_at": datetime.now(timezone.utc).isoformat()}},
        return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="Review not found")
    result.pop("_id", None)
    return result


@router.delete("/admin/reviews/{review_id}")
async def delete_review(
    review_id: str,
    request: Request,
    shop_context: dict = Depends(get_admin_shop_context)
):
    """Delete a review - TENANT ISOLATED."""
    shop_id = shop_context["shop_id"]
    
    result = await db.reviews.delete_one(
        {"id": review_id, "shop_id": shop_id}  # TENANT FILTER
    )
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Review not found")
    
    return {"success": True}
