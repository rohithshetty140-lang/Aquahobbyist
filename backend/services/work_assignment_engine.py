"""
Work Assignment Engine - Core business logic for work item management.

This engine provides:
1. Work Item creation and lifecycle management
2. Merge suggestions for same customer within time window
3. Staff assignment with availability checking
4. Smart staff recommendations
"""
from database import db
from datetime import datetime, timezone, timedelta
from typing import Optional, List, Dict, Any, Tuple
import uuid
import logging

logger = logging.getLogger(__name__)

# Configuration defaults
DEFAULT_MERGE_WINDOW_DAYS = 3
DEFAULT_MAX_DAILY_JOBS = 8


class WorkAssignmentEngine:
    """Core engine for work item management and assignment."""
    
    @staticmethod
    async def get_merge_window_days() -> int:
        """Get configurable merge window from settings."""
        config = await db.settings.find_one({"type": "work_config"}, {"_id": 0})
        return config.get("merge_window_days", DEFAULT_MERGE_WINDOW_DAYS) if config else DEFAULT_MERGE_WINDOW_DAYS
    
    @staticmethod
    async def create_work_item(
        customer_id: str,
        shop_id: Optional[str] = None,
        booking_ids: Optional[List[str]] = None,
        order_ids: Optional[List[str]] = None,
        amc_visit_ids: Optional[List[str]] = None,
        schedule_date: Optional[str] = None,
        time_slot: Optional[str] = None,
        priority: str = "normal",
        notes: str = "",
        auto_detect_schedule: bool = True
    ) -> Tuple[Dict[str, Any], Optional[Dict[str, Any]]]:
        """
        Create a new work item.
        
        Returns:
            Tuple of (work_item, merge_suggestion) - merge_suggestion is None if no merge suggested
        """
        # Get customer details
        customer = await db.users.find_one({"id": customer_id}, {"_id": 0})
        if not customer:
            raise ValueError(f"Customer not found: {customer_id}")
        
        # Auto-detect schedule from linked tasks
        if auto_detect_schedule and not schedule_date:
            schedule_date, time_slot = await WorkAssignmentEngine._detect_schedule(
                booking_ids or [], order_ids or [], amc_visit_ids or []
            )
        
        # Format customer address
        address_parts = []
        if customer.get("address_line1"):
            address_parts.append(customer["address_line1"])
        if customer.get("address_line2"):
            address_parts.append(customer["address_line2"])
        if customer.get("landmark"):
            address_parts.append(f"Near {customer['landmark']}")
        if customer.get("city"):
            address_parts.append(customer["city"])
        if customer.get("pincode"):
            address_parts.append(customer["pincode"])
        customer_address = ", ".join(address_parts) if address_parts else None
        
        now = datetime.now(timezone.utc).isoformat()
        work_item_id = str(uuid.uuid4())
        
        work_item = {
            "id": work_item_id,
            "customer_id": customer_id,
            "customer_name": customer.get("name", "Unknown"),
            "customer_phone": customer.get("phone", ""),
            "customer_address": customer_address,
            "customer_area": customer.get("pincode", "")[:3] if customer.get("pincode") else None,  # Area code for grouping
            "shop_id": shop_id,
            
            # Task references (IDs only - no duplication)
            "booking_ids": booking_ids or [],
            "order_ids": order_ids or [],
            "amc_visit_ids": amc_visit_ids or [],
            
            # Staff assignments
            "staff_assignments": [],
            
            # Schedule
            "schedule_date": schedule_date,
            "time_slot": time_slot,
            "priority": priority,
            
            # Status
            "status": "created",
            "notes": notes,
            
            # Completion
            "completion_photos": [],
            "completion_notes": "",
            "review_status": None,
            "review_rating": None,
            "review_feedback": None,
            
            # Metadata
            "created_at": now,
            "updated_at": now
        }
        
        # Check for merge suggestions BEFORE inserting
        merge_suggestion = await WorkAssignmentEngine._check_merge_suggestion(
            customer_id, work_item_id, schedule_date
        )
        
        # Insert work item
        await db.work_items.insert_one(work_item)
        work_item.pop("_id", None)
        
        # Update status to pending_assignment
        await WorkAssignmentEngine.update_status(work_item_id, "pending_assignment")
        work_item["status"] = "pending_assignment"
        
        return work_item, merge_suggestion
    
    @staticmethod
    async def _detect_schedule(
        booking_ids: List[str],
        order_ids: List[str],
        amc_visit_ids: List[str]
    ) -> Tuple[Optional[str], Optional[str]]:
        """Detect earliest schedule date from linked tasks."""
        dates = []
        
        # Check bookings
        for bid in booking_ids:
            booking = await db.bookings.find_one({"id": bid}, {"_id": 0, "date": 1, "time_slot": 1})
            if booking and booking.get("date"):
                dates.append((booking["date"], booking.get("time_slot")))
        
        # Check AMC visits (which are also bookings)
        for vid in amc_visit_ids:
            visit = await db.bookings.find_one({"id": vid, "is_amc": True}, {"_id": 0, "date": 1, "time_slot": 1})
            if visit and visit.get("date"):
                dates.append((visit["date"], visit.get("time_slot")))
        
        # Sort by date and return earliest
        if dates:
            dates.sort(key=lambda x: x[0])
            return dates[0]
        
        return None, None
    
    @staticmethod
    async def _check_merge_suggestion(
        customer_id: str,
        new_work_item_id: str,
        schedule_date: Optional[str]
    ) -> Optional[Dict[str, Any]]:
        """Check if there's an existing work item that can be merged."""
        merge_window = await WorkAssignmentEngine.get_merge_window_days()
        
        # Find existing non-closed work items for same customer
        query = {
            "customer_id": customer_id,
            "id": {"$ne": new_work_item_id},
            "status": {"$nin": ["completed", "closed", "cancelled"]}
        }
        
        existing_items = await db.work_items.find(query, {"_id": 0}).to_list(10)
        
        if not existing_items:
            return None
        
        # Find best merge candidate
        best_candidate = None
        best_confidence = 0.0
        
        for item in existing_items:
            confidence = 0.0
            reason_parts = []
            
            # Same customer is base confidence
            confidence += 0.3
            reason_parts.append("Same customer")
            
            # Check date proximity
            if schedule_date and item.get("schedule_date"):
                try:
                    new_date = datetime.strptime(schedule_date, "%Y-%m-%d")
                    existing_date = datetime.strptime(item["schedule_date"], "%Y-%m-%d")
                    day_diff = abs((new_date - existing_date).days)
                    
                    if day_diff == 0:
                        confidence += 0.5
                        reason_parts.append("Same day")
                    elif day_diff <= merge_window:
                        confidence += 0.3 * (1 - day_diff / merge_window)
                        reason_parts.append(f"Within {day_diff} day(s)")
                except ValueError:
                    pass
            
            # Bonus if item is still pending assignment
            if item["status"] == "pending_assignment":
                confidence += 0.2
                reason_parts.append("Target not yet assigned")
            
            if confidence > best_confidence:
                best_confidence = confidence
                best_candidate = {
                    "source_work_item_id": new_work_item_id,
                    "target_work_item_id": item["id"],
                    "reason": " • ".join(reason_parts),
                    "confidence": round(confidence, 2),
                    "suggested_at": datetime.now(timezone.utc).isoformat(),
                    "target_item_summary": {
                        "schedule_date": item.get("schedule_date"),
                        "status": item["status"],
                        "booking_count": len(item.get("booking_ids", [])),
                        "order_count": len(item.get("order_ids", []))
                    }
                }
        
        # Only suggest if confidence > 0.5
        if best_candidate and best_confidence > 0.5:
            # Store suggestion
            await db.merge_suggestions.insert_one(best_candidate)
            best_candidate.pop("_id", None)
            return best_candidate
        
        return None
    
    @staticmethod
    async def merge_work_items(source_id: str, target_id: str, merged_by: str) -> Dict[str, Any]:
        """
        Merge source work item into target.
        Source is marked as merged, target gets all references.
        """
        source = await db.work_items.find_one({"id": source_id}, {"_id": 0})
        target = await db.work_items.find_one({"id": target_id}, {"_id": 0})
        
        if not source:
            raise ValueError(f"Source work item not found: {source_id}")
        if not target:
            raise ValueError(f"Target work item not found: {target_id}")
        
        if source["customer_id"] != target["customer_id"]:
            raise ValueError("Cannot merge work items from different customers")
        
        # Merge task references
        merged_booking_ids = list(set(target.get("booking_ids", []) + source.get("booking_ids", [])))
        merged_order_ids = list(set(target.get("order_ids", []) + source.get("order_ids", [])))
        merged_amc_ids = list(set(target.get("amc_visit_ids", []) + source.get("amc_visit_ids", [])))
        
        # Combine notes
        merged_notes = target.get("notes", "")
        if source.get("notes"):
            merged_notes += f"\n[Merged from {source_id[:8]}]: {source['notes']}"
        
        now = datetime.now(timezone.utc).isoformat()
        
        # Update target
        await db.work_items.update_one(
            {"id": target_id},
            {"$set": {
                "booking_ids": merged_booking_ids,
                "order_ids": merged_order_ids,
                "amc_visit_ids": merged_amc_ids,
                "notes": merged_notes,
                "updated_at": now
            }}
        )
        
        # Mark source as merged (cancelled with reason)
        await db.work_items.update_one(
            {"id": source_id},
            {"$set": {
                "status": "cancelled",
                "cancellation_reason": f"Merged into {target_id}",
                "merged_into": target_id,
                "merged_by": merged_by,
                "merged_at": now,
                "updated_at": now
            }}
        )
        
        # Remove merge suggestion
        await db.merge_suggestions.delete_many({
            "$or": [
                {"source_work_item_id": source_id},
                {"target_work_item_id": source_id}
            ]
        })
        
        # Return updated target
        result = await db.work_items.find_one({"id": target_id}, {"_id": 0})
        return result
    
    @staticmethod
    async def split_work_item(
        work_item_id: str,
        task_ids_to_split: List[str],
        task_type: str,  # booking, order, amc_visit
        split_by: str
    ) -> Dict[str, Any]:
        """
        Split tasks from a work item into a new work item.
        """
        original = await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
        if not original:
            raise ValueError(f"Work item not found: {work_item_id}")
        
        # Determine which IDs to move
        id_field = f"{task_type}_ids" if task_type != "amc_visit" else "amc_visit_ids"
        if task_type == "booking":
            id_field = "booking_ids"
        elif task_type == "order":
            id_field = "order_ids"
        
        current_ids = original.get(id_field, [])
        remaining_ids = [tid for tid in current_ids if tid not in task_ids_to_split]
        
        if not remaining_ids and not any([
            original.get("booking_ids", []) if id_field != "booking_ids" else [],
            original.get("order_ids", []) if id_field != "order_ids" else [],
            original.get("amc_visit_ids", []) if id_field != "amc_visit_ids" else []
        ]):
            raise ValueError("Cannot split: would leave original work item empty")
        
        now = datetime.now(timezone.utc).isoformat()
        
        # Create new work item with split tasks
        new_work_item, _ = await WorkAssignmentEngine.create_work_item(
            customer_id=original["customer_id"],
            shop_id=original.get("shop_id"),
            booking_ids=task_ids_to_split if task_type == "booking" else [],
            order_ids=task_ids_to_split if task_type == "order" else [],
            amc_visit_ids=task_ids_to_split if task_type == "amc_visit" else [],
            notes=f"Split from {work_item_id[:8]} by {split_by}",
            auto_detect_schedule=True
        )
        
        # Update original to remove split tasks
        await db.work_items.update_one(
            {"id": work_item_id},
            {"$set": {id_field: remaining_ids, "updated_at": now}}
        )
        
        return new_work_item
    
    @staticmethod
    async def update_status(work_item_id: str, new_status: str, reason: str = "") -> Dict[str, Any]:
        """Update work item status with validation."""
        from models.work_item import can_transition
        
        work_item = await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
        if not work_item:
            raise ValueError(f"Work item not found: {work_item_id}")
        
        current_status = work_item["status"]
        
        # Allow same status (idempotent)
        if current_status == new_status:
            return work_item
        
        if not can_transition(current_status, new_status):
            raise ValueError(f"Invalid status transition: {current_status} -> {new_status}")
        
        now = datetime.now(timezone.utc).isoformat()
        update_data = {
            "status": new_status,
            "updated_at": now
        }
        
        # Add status-specific updates
        if new_status == "completed":
            update_data["completed_at"] = now
        elif new_status == "cancelled":
            update_data["cancelled_at"] = now
            update_data["cancellation_reason"] = reason
        
        await db.work_items.update_one({"id": work_item_id}, {"$set": update_data})
        
        result = await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
        return result
    
    @staticmethod
    async def get_work_item_with_tasks(work_item_id: str) -> Optional[Dict[str, Any]]:
        """Get work item with hydrated task details."""
        work_item = await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
        if not work_item:
            return None
        
        tasks = []
        
        # Hydrate bookings
        for bid in work_item.get("booking_ids", []):
            booking = await db.bookings.find_one({"id": bid}, {"_id": 0})
            if booking:
                tasks.append({
                    "task_type": "booking",
                    "task_id": bid,
                    "description": f"{booking.get('service_type', 'Service')} - {booking.get('tank_size', '')}",
                    "status": booking.get("status", "unknown"),
                    "scheduled_date": booking.get("date"),
                    "scheduled_time": booking.get("time_slot"),
                    "details": booking
                })
        
        # Hydrate orders
        for oid in work_item.get("order_ids", []):
            order = await db.product_orders.find_one({"id": oid}, {"_id": 0})
            if order:
                item_names = [item.get("name", "") for item in order.get("items", [])[:3]]
                tasks.append({
                    "task_type": "order",
                    "task_id": oid,
                    "description": f"Delivery: {', '.join(item_names)}{'...' if len(order.get('items', [])) > 3 else ''}",
                    "status": order.get("status", "unknown"),
                    "scheduled_date": None,
                    "scheduled_time": None,
                    "details": order
                })
        
        # Hydrate AMC visits
        for vid in work_item.get("amc_visit_ids", []):
            visit = await db.bookings.find_one({"id": vid, "is_amc": True}, {"_id": 0})
            if visit:
                tasks.append({
                    "task_type": "amc_visit",
                    "task_id": vid,
                    "description": f"AMC Visit {visit.get('visit_number', '')} - {visit.get('service_type', '')}",
                    "status": visit.get("status", "unknown"),
                    "scheduled_date": visit.get("date"),
                    "scheduled_time": visit.get("time_slot"),
                    "details": visit
                })
        
        work_item["tasks"] = tasks
        
        # Get customer tanks if available
        tanks = await db.users.find_one({"id": work_item["customer_id"]}, {"_id": 0, "tanks": 1})
        work_item["customer_tanks"] = tanks.get("tanks", []) if tanks else []
        
        return work_item
    
    @staticmethod
    async def get_pending_work_items(
        shop_id: Optional[str] = None,
        status: Optional[str] = None,
        date: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Get work items with optional filters."""
        query = {}
        
        if shop_id:
            query["shop_id"] = shop_id
        
        if status:
            query["status"] = status
        else:
            # Default: exclude closed/cancelled
            query["status"] = {"$nin": ["closed", "cancelled"]}
        
        if date:
            query["schedule_date"] = date
        
        items = await db.work_items.find(query, {"_id": 0}).sort("created_at", -1).to_list(limit)
        return items
    
    @staticmethod
    async def get_daily_planner(date: str, shop_id: Optional[str] = None) -> Dict[str, List[Dict[str, Any]]]:
        """
        Get work items for a specific date grouped by area/location.
        This is the Daily Planner feature.
        """
        query = {
            "schedule_date": date,
            "status": {"$nin": ["closed", "cancelled", "completed"]}
        }
        
        if shop_id:
            query["shop_id"] = shop_id
        
        items = await db.work_items.find(query, {"_id": 0}).to_list(100)
        
        # Group by area (using pincode prefix or full pincode)
        grouped = {}
        unassigned_area = "📍 Unassigned Location"
        
        for item in items:
            # Try to extract area from customer address
            area = item.get("customer_area")
            
            if not area:
                # Try to parse from address
                address = item.get("customer_address", "")
                # Extract pincode if present (6 digits at end)
                import re
                pincode_match = re.search(r'\b\d{6}\b', address)
                if pincode_match:
                    area = pincode_match.group()[:3]  # Use first 3 digits as area
            
            if not area:
                area = unassigned_area
            else:
                area = f"📍 Area {area}"
            
            if area not in grouped:
                grouped[area] = []
            
            # Add task summary to item
            item["task_summary"] = {
                "bookings": len(item.get("booking_ids", [])),
                "orders": len(item.get("order_ids", [])),
                "amc_visits": len(item.get("amc_visit_ids", []))
            }
            
            grouped[area].append(item)
        
        return grouped
