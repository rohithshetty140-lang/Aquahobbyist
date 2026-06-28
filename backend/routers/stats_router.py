"""Stats router - Admin statistics, exports, customer activity."""
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
from database import db
from auth import get_admin_user
from datetime import datetime, timezone
import io
import csv

router = APIRouter(tags=["stats"])


@router.get("/admin/stats")
async def get_admin_stats(current_user: dict = Depends(get_admin_user)):
    """Get admin dashboard statistics."""
    # Booking stats
    total_bookings = await db.bookings.count_documents({})
    pending_bookings = await db.bookings.count_documents({"status": {"$in": ["requested", "rescheduled"]}})
    confirmed_bookings = await db.bookings.count_documents({"status": "confirmed"})
    completed_bookings = await db.bookings.count_documents({"status": "completed"})
    
    # Review stats
    total_reviews = await db.reviews.count_documents({})
    pending_reviews = await db.reviews.count_documents({"status": "pending"})
    
    # User stats
    total_users = await db.users.count_documents({})
    
    # Product order stats
    total_orders = await db.product_orders.count_documents({})
    pending_orders = await db.product_orders.count_documents({"status": "pending"})
    
    # V2 order stats
    v2_orders = await db.orders.count_documents({})
    
    return {
        "bookings": {
            "total": total_bookings,
            "pending": pending_bookings,
            "confirmed": confirmed_bookings,
            "completed": completed_bookings
        },
        "reviews": {
            "total": total_reviews,
            "pending": pending_reviews
        },
        "users": total_users,
        "orders": {
            "total": total_orders,
            "pending": pending_orders,
            "v2_total": v2_orders
        }
    }


@router.get("/admin/export/bookings")
async def export_bookings(current_user: dict = Depends(get_admin_user)):
    """Export bookings to CSV."""
    bookings = await db.bookings.find({}, {"_id": 0}).sort("created_at", -1).to_list(10000)
    
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Header
    writer.writerow([
        "ID", "Customer Name", "Phone", "Service Type", "Tank Size",
        "Date", "Time Slot", "Status", "Price Range", "Final Price",
        "Service Address", "Notes", "Created At"
    ])
    
    # Data rows
    for b in bookings:
        writer.writerow([
            b.get("id", ""),
            b.get("user_name", ""),
            b.get("user_phone", ""),
            b.get("service_type", ""),
            b.get("tank_size", ""),
            b.get("date", ""),
            b.get("time_slot", ""),
            b.get("status", ""),
            b.get("price_range", ""),
            b.get("final_price", ""),
            b.get("service_address", ""),
            b.get("notes", ""),
            b.get("created_at", "")
        ])
    
    output.seek(0)
    
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode('utf-8')),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=bookings_{datetime.now().strftime('%Y%m%d')}.csv"}
    )


@router.get("/admin/customer-activity")
async def get_customer_activity(current_user: dict = Depends(get_admin_user)):
    """Get customer activity - bookings and orders grouped by customer."""
    # Get all unique customers with bookings
    bookings = await db.bookings.find({}, {"_id": 0}).sort("created_at", -1).to_list(1000)
    orders = await db.product_orders.find({}, {"_id": 0}).sort("created_at", -1).to_list(1000)
    
    # Group by phone
    customers = {}
    
    for b in bookings:
        phone = b.get("user_phone")
        if phone not in customers:
            customers[phone] = {
                "phone": phone,
                "name": b.get("user_name", ""),
                "bookings": [],
                "orders": []
            }
        customers[phone]["bookings"].append(b)
    
    for o in orders:
        phone = o.get("user_phone")
        if phone not in customers:
            customers[phone] = {
                "phone": phone,
                "name": o.get("user_name", ""),
                "bookings": [],
                "orders": []
            }
        customers[phone]["orders"].append(o)
    
    # Convert to list and sort by activity
    result = list(customers.values())
    result.sort(key=lambda x: len(x["bookings"]) + len(x["orders"]), reverse=True)
    
    return result[:100]  # Top 100 most active customers
