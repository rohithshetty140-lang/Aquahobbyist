"""
Staff Availability Engine - Manages staff status, workload, and availability.

Features:
1. Track staff availability (free, busy, fully occupied, on leave)
2. Calculate current workload
3. Smart staff recommendations based on:
   - Availability
   - Current workload
   - Location proximity (future-ready)
   - Customer history
"""
from database import db
from datetime import datetime, timezone, timedelta
from typing import Optional, List, Dict, Any, Tuple
import logging

logger = logging.getLogger(__name__)

# Configuration
DEFAULT_MAX_DAILY_JOBS = 8


class StaffAvailabilityEngine:
    """Engine for managing staff availability and smart recommendations."""
    
    @staticmethod
    async def get_staff_availability(staff_id: str, date: Optional[str] = None) -> Dict[str, Any]:
        """
        Get staff availability status for a specific date.
        
        Returns:
            Dict with status, assigned_count, max_jobs, availability details
        """
        from auth import ROLE_EMPLOYEE, ROLE_SHOP_ADMIN
        
        # Get staff user
        staff = await db.users.find_one({"id": staff_id}, {"_id": 0})
        if not staff:
            raise ValueError(f"Staff not found: {staff_id}")
        
        # Verify is staff
        roles = staff.get("roles", [])
        if ROLE_EMPLOYEE not in roles and ROLE_SHOP_ADMIN not in roles:
            raise ValueError(f"User is not staff: {staff_id}")
        
        # Get or create staff availability record
        availability = await db.staff_availability.find_one({"staff_id": staff_id}, {"_id": 0})
        
        if not availability:
            # Initialize default availability
            availability = {
                "staff_id": staff_id,
                "status": "free",
                "max_daily_jobs": DEFAULT_MAX_DAILY_JOBS,
                "leave_start": None,
                "leave_end": None,
                "current_location": None,
                "notes": "",
                "created_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
            await db.staff_availability.insert_one(availability)
            availability.pop("_id", None)
        
        # Check if on leave
        check_date = date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
        is_on_leave = await StaffAvailabilityEngine._check_leave(
            availability.get("leave_start"),
            availability.get("leave_end"),
            check_date
        )
        
        if is_on_leave:
            availability["status"] = "on_leave"
            return availability
        
        # Count assigned work items for the date
        assigned_count = await StaffAvailabilityEngine._count_assigned_jobs(staff_id, check_date)
        max_jobs = availability.get("max_daily_jobs", DEFAULT_MAX_DAILY_JOBS)
        
        # Calculate status based on workload
        if assigned_count >= max_jobs:
            status = "fully_occupied"
        elif assigned_count >= max_jobs * 0.7:  # 70% threshold
            status = "busy"
        else:
            status = "free"
        
        availability["status"] = status
        availability["assigned_count"] = assigned_count
        availability["available_slots"] = max(0, max_jobs - assigned_count)
        availability["staff_name"] = staff.get("name", "Unknown")
        availability["staff_phone"] = staff.get("phone", "")
        
        return availability
    
    @staticmethod
    async def _check_leave(leave_start: Optional[str], leave_end: Optional[str], check_date: str) -> bool:
        """Check if staff is on leave for given date."""
        if not leave_start:
            return False
        
        try:
            check = datetime.strptime(check_date, "%Y-%m-%d")
            start = datetime.strptime(leave_start, "%Y-%m-%d")
            end = datetime.strptime(leave_end, "%Y-%m-%d") if leave_end else start
            
            return start <= check <= end
        except ValueError:
            return False
    
    @staticmethod
    async def _count_assigned_jobs(staff_id: str, date: str) -> int:
        """Count work items assigned to staff for a specific date."""
        count = await db.work_items.count_documents({
            "staff_assignments.staff_id": staff_id,
            "schedule_date": date,
            "status": {"$nin": ["cancelled", "closed"]}
        })
        return count
    
    @staticmethod
    async def update_availability(
        staff_id: str,
        status: Optional[str] = None,
        leave_start: Optional[str] = None,
        leave_end: Optional[str] = None,
        max_daily_jobs: Optional[int] = None,
        current_location: Optional[Dict[str, float]] = None,
        notes: Optional[str] = None
    ) -> Dict[str, Any]:
        """Update staff availability settings."""
        update_fields = {"updated_at": datetime.now(timezone.utc).isoformat()}
        
        if status is not None:
            valid_statuses = ["free", "busy", "fully_occupied", "on_leave", "offline"]
            if status not in valid_statuses:
                raise ValueError(f"Invalid status. Must be one of: {valid_statuses}")
            update_fields["status"] = status
        
        if leave_start is not None:
            update_fields["leave_start"] = leave_start
        
        if leave_end is not None:
            update_fields["leave_end"] = leave_end
        
        if max_daily_jobs is not None:
            if max_daily_jobs < 1:
                raise ValueError("max_daily_jobs must be at least 1")
            update_fields["max_daily_jobs"] = max_daily_jobs
        
        if current_location is not None:
            update_fields["current_location"] = current_location
        
        if notes is not None:
            update_fields["notes"] = notes
        
        result = await db.staff_availability.find_one_and_update(
            {"staff_id": staff_id},
            {"$set": update_fields},
            upsert=True,
            return_document=True
        )
        result.pop("_id", None)
        return result
    
    @staticmethod
    async def get_all_staff_status(
        shop_id: Optional[str] = None,
        date: Optional[str] = None,
        include_offline: bool = False
    ) -> List[Dict[str, Any]]:
        """Get availability status for all staff members."""
        from auth import ROLE_EMPLOYEE
        
        # Get all staff users
        query = {"roles": ROLE_EMPLOYEE}
        if shop_id:
            query["associated_shop_id"] = shop_id
        
        staff_users = await db.users.find(query, {"_id": 0, "id": 1, "name": 1, "phone": 1}).to_list(100)
        
        result = []
        check_date = date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
        
        for staff in staff_users:
            try:
                availability = await StaffAvailabilityEngine.get_staff_availability(staff["id"], check_date)
                
                if not include_offline and availability.get("status") == "offline":
                    continue
                
                result.append({
                    "staff_id": staff["id"],
                    "staff_name": staff.get("name", "Unknown"),
                    "staff_phone": staff.get("phone", ""),
                    "status": availability.get("status", "unknown"),
                    "assigned_count": availability.get("assigned_count", 0),
                    "available_slots": availability.get("available_slots", DEFAULT_MAX_DAILY_JOBS),
                    "max_daily_jobs": availability.get("max_daily_jobs", DEFAULT_MAX_DAILY_JOBS)
                })
            except Exception as e:
                logger.error(f"Error getting availability for {staff['id']}: {e}")
        
        # Sort by available slots (most available first)
        result.sort(key=lambda x: x["available_slots"], reverse=True)
        
        return result
    
    @staticmethod
    async def get_staff_recommendations(
        work_item_id: str,
        role: str = "service",  # service, delivery, both
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Get smart staff recommendations for a work item.
        
        Ranking factors:
        1. Availability (not on leave, not fully occupied)
        2. Current workload (prefer less busy)
        3. Customer history (bonus if served this customer before)
        4. Location proximity (future: GPS-based)
        """
        from auth import ROLE_EMPLOYEE
        
        work_item = await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
        if not work_item:
            raise ValueError(f"Work item not found: {work_item_id}")
        
        schedule_date = work_item.get("schedule_date") or datetime.now(timezone.utc).strftime("%Y-%m-%d")
        customer_id = work_item.get("customer_id")
        customer_area = work_item.get("customer_area")
        
        # Get all available staff
        query = {"roles": ROLE_EMPLOYEE}
        staff_users = await db.users.find(query, {"_id": 0, "id": 1, "name": 1, "phone": 1}).to_list(100)
        
        recommendations = []
        
        for staff in staff_users:
            try:
                availability = await StaffAvailabilityEngine.get_staff_availability(staff["id"], schedule_date)
                
                # Skip unavailable staff
                if availability.get("status") in ["on_leave", "fully_occupied", "offline"]:
                    continue
                
                score = 0.0
                reasons = []
                
                # Base score for being available
                status = availability.get("status", "unknown")
                if status == "free":
                    score += 50
                    reasons.append("🟢 Available")
                elif status == "busy":
                    score += 20
                    reasons.append("🟡 Busy but available")
                
                # Workload score (prefer less loaded staff)
                assigned = availability.get("assigned_count", 0)
                max_jobs = availability.get("max_daily_jobs", DEFAULT_MAX_DAILY_JOBS)
                workload_ratio = assigned / max_jobs if max_jobs > 0 else 1
                workload_score = (1 - workload_ratio) * 30
                score += workload_score
                if workload_ratio < 0.3:
                    reasons.append(f"Light workload ({assigned}/{max_jobs})")
                
                # Customer history bonus
                customer_history = await db.work_items.count_documents({
                    "customer_id": customer_id,
                    "staff_assignments.staff_id": staff["id"],
                    "status": "completed"
                })
                if customer_history > 0:
                    score += min(customer_history * 5, 20)  # Max 20 points
                    reasons.append(f"Served this customer {customer_history}x before")
                
                # Location proximity (future: use GPS)
                # For now, use area code matching
                staff_current_items = await db.work_items.find({
                    "staff_assignments.staff_id": staff["id"],
                    "schedule_date": schedule_date,
                    "status": {"$nin": ["cancelled", "closed", "completed"]}
                }, {"_id": 0, "customer_area": 1}).to_list(10)
                
                if customer_area and any(item.get("customer_area") == customer_area for item in staff_current_items):
                    score += 15
                    reasons.append("Already visiting same area")
                
                # Same customer visit bonus
                same_customer_today = await db.work_items.count_documents({
                    "customer_id": customer_id,
                    "staff_assignments.staff_id": staff["id"],
                    "schedule_date": schedule_date,
                    "id": {"$ne": work_item_id}
                })
                if same_customer_today > 0:
                    score += 25
                    reasons.append("Already visiting same customer today")
                
                recommendations.append({
                    "staff_id": staff["id"],
                    "staff_name": staff.get("name", "Unknown"),
                    "staff_phone": staff.get("phone", ""),
                    "status": status,
                    "score": round(score, 1),
                    "reasons": reasons,
                    "assigned_today": assigned,
                    "available_slots": availability.get("available_slots", 0)
                })
                
            except Exception as e:
                logger.error(f"Error evaluating staff {staff['id']}: {e}")
        
        # Sort by score descending
        recommendations.sort(key=lambda x: x["score"], reverse=True)
        
        return recommendations[:limit]
    
    @staticmethod
    async def assign_staff_to_work_item(
        work_item_id: str,
        staff_id: str,
        role: str = "service",
        assigned_by: str = None
    ) -> Dict[str, Any]:
        """Assign a staff member to a work item."""
        # Verify work item exists
        work_item = await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
        if not work_item:
            raise ValueError(f"Work item not found: {work_item_id}")
        
        # Verify staff exists and is available
        staff = await db.users.find_one({"id": staff_id}, {"_id": 0})
        if not staff:
            raise ValueError(f"Staff not found: {staff_id}")
        
        schedule_date = work_item.get("schedule_date") or datetime.now(timezone.utc).strftime("%Y-%m-%d")
        availability = await StaffAvailabilityEngine.get_staff_availability(staff_id, schedule_date)
        
        if availability.get("status") in ["on_leave", "fully_occupied"]:
            raise ValueError(f"Staff is {availability.get('status')} on {schedule_date}")
        
        now = datetime.now(timezone.utc).isoformat()
        
        # Check if already assigned
        existing_assignments = work_item.get("staff_assignments", [])
        for assignment in existing_assignments:
            if assignment.get("staff_id") == staff_id:
                # Update role if different
                if assignment.get("role") != role:
                    assignment["role"] = role
                    assignment["updated_at"] = now
                    await db.work_items.update_one(
                        {"id": work_item_id},
                        {"$set": {"staff_assignments": existing_assignments, "updated_at": now}}
                    )
                return await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
        
        # Add new assignment
        assignment = {
            "staff_id": staff_id,
            "staff_name": staff.get("name", "Unknown"),
            "staff_phone": staff.get("phone", ""),
            "role": role,
            "status": "assigned",
            "assigned_at": now,
            "assigned_by": assigned_by
        }
        
        existing_assignments.append(assignment)
        
        # Update work item
        update_data = {
            "staff_assignments": existing_assignments,
            "updated_at": now
        }
        
        # Auto-advance status if was pending_assignment
        if work_item.get("status") == "pending_assignment":
            update_data["status"] = "assigned"
        
        await db.work_items.update_one({"id": work_item_id}, {"$set": update_data})
        
        result = await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
        return result
    
    @staticmethod
    async def remove_staff_from_work_item(work_item_id: str, staff_id: str) -> Dict[str, Any]:
        """Remove a staff member from a work item."""
        work_item = await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
        if not work_item:
            raise ValueError(f"Work item not found: {work_item_id}")
        
        existing_assignments = work_item.get("staff_assignments", [])
        new_assignments = [a for a in existing_assignments if a.get("staff_id") != staff_id]
        
        now = datetime.now(timezone.utc).isoformat()
        update_data = {
            "staff_assignments": new_assignments,
            "updated_at": now
        }
        
        # If no more assignments, revert to pending_assignment
        if not new_assignments and work_item.get("status") == "assigned":
            update_data["status"] = "pending_assignment"
        
        await db.work_items.update_one({"id": work_item_id}, {"$set": update_data})
        
        result = await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
        return result
    
    @staticmethod
    async def get_staff_work_items(
        staff_id: str,
        date: Optional[str] = None,
        status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get work items assigned to a specific staff member."""
        query = {"staff_assignments.staff_id": staff_id}
        
        if date:
            query["schedule_date"] = date
        
        if status:
            query["status"] = status
        else:
            # Default: active items only
            query["status"] = {"$nin": ["cancelled", "closed"]}
        
        items = await db.work_items.find(query, {"_id": 0}).sort("schedule_date", 1).to_list(100)
        return items
    
    @staticmethod
    async def get_staff_performance(staff_id: str, days: int = 30) -> Dict[str, Any]:
        """Get staff performance metrics."""
        from_date = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d")
        
        # Completed work items
        completed = await db.work_items.count_documents({
            "staff_assignments.staff_id": staff_id,
            "status": "completed",
            "completed_at": {"$gte": from_date}
        })
        
        # Total assigned
        total_assigned = await db.work_items.count_documents({
            "staff_assignments.staff_id": staff_id,
            "created_at": {"$gte": from_date}
        })
        
        # Average rating
        rated_items = await db.work_items.find({
            "staff_assignments.staff_id": staff_id,
            "review_rating": {"$exists": True, "$ne": None}
        }, {"_id": 0, "review_rating": 1}).to_list(100)
        
        avg_rating = 0
        if rated_items:
            ratings = [item["review_rating"] for item in rated_items if item.get("review_rating")]
            avg_rating = sum(ratings) / len(ratings) if ratings else 0
        
        # Today's tasks
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        todays_tasks = await db.work_items.count_documents({
            "staff_assignments.staff_id": staff_id,
            "schedule_date": today,
            "status": {"$nin": ["cancelled", "closed"]}
        })
        
        # Delayed jobs (past schedule_date but not completed)
        delayed = await db.work_items.count_documents({
            "staff_assignments.staff_id": staff_id,
            "schedule_date": {"$lt": today},
            "status": {"$nin": ["completed", "closed", "cancelled"]}
        })
        
        return {
            "staff_id": staff_id,
            "period_days": days,
            "jobs_completed": completed,
            "total_assigned": total_assigned,
            "completion_rate": round(completed / total_assigned * 100, 1) if total_assigned > 0 else 0,
            "average_rating": round(avg_rating, 1),
            "todays_tasks": todays_tasks,
            "delayed_jobs": delayed
        }
