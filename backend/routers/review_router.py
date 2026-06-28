"""Review router - Reviews for services and bookings."""
from fastapi import APIRouter, HTTPException, Depends
from database import db
from auth import get_current_user, get_admin_user
from datetime import datetime, timezone
from typing import List
import uuid

router = APIRouter(tags=["reviews"])


@router.post("/reviews")
async def create_review(review_data: dict, current_user: dict = Depends(get_current_user)):
    """Create a general review."""
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    now = datetime.now(timezone.utc).isoformat()
    review = {
        "id": str(uuid.uuid4()),
        "user_id": current_user["user_id"],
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
async def create_booking_review(review_data: dict, current_user: dict = Depends(get_current_user)):
    """Create a review for a specific booking."""
    booking_id = review_data.get("booking_id")
    if not booking_id:
        raise HTTPException(status_code=400, detail="booking_id required")
    
    booking = await db.bookings.find_one({"id": booking_id, "user_id": current_user["user_id"]})
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    if booking["status"] != "completed":
        raise HTTPException(status_code=400, detail="Can only review completed bookings")
    
    # Check if already reviewed
    existing = await db.reviews.find_one({"booking_id": booking_id, "user_id": current_user["user_id"]})
    if existing:
        raise HTTPException(status_code=400, detail="You have already reviewed this booking")
    
    user = await db.users.find_one({"id": current_user["user_id"]}, {"_id": 0})
    now = datetime.now(timezone.utc).isoformat()
    
    review = {
        "id": str(uuid.uuid4()),
        "user_id": current_user["user_id"],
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
async def get_approved_reviews():
    """Get all approved reviews (public)."""
    reviews = await db.reviews.find({"status": "approved"}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return reviews


@router.get("/reviews/mine")
async def get_my_reviews(current_user: dict = Depends(get_current_user)):
    """Get current user's reviews."""
    reviews = await db.reviews.find({"user_id": current_user["user_id"]}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return reviews


@router.get("/reviews/my-reviewed-bookings")
async def get_my_reviewed_bookings(current_user: dict = Depends(get_current_user)):
    """Get booking IDs that user has already reviewed."""
    reviews = await db.reviews.find(
        {"user_id": current_user["user_id"], "booking_id": {"$exists": True}},
        {"_id": 0, "booking_id": 1}
    ).to_list(100)
    return [r["booking_id"] for r in reviews]


@router.get("/admin/reviews")
async def get_all_reviews(current_user: dict = Depends(get_admin_user)):
    """Get all reviews (admin)."""
    reviews = await db.reviews.find({}, {"_id": 0}).sort("created_at", -1).to_list(500)
    return reviews


@router.patch("/admin/reviews/{review_id}")
async def update_review_status(review_id: str, status: str, current_user: dict = Depends(get_admin_user)):
    """Update review status (approve/reject)."""
    if status not in ["approved", "rejected", "pending"]:
        raise HTTPException(status_code=400, detail="Invalid status")
    
    result = await db.reviews.find_one_and_update(
        {"id": review_id},
        {"$set": {"status": status, "updated_at": datetime.now(timezone.utc).isoformat()}},
        return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="Review not found")
    result.pop("_id", None)
    return result
