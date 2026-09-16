"""
Staff Availability Engine - Manages staff status, workload, and availability.

Enterprise Features:
1. Track staff availability (free, busy, fully occupied, on leave)
2. Calculate current workload
3. Smart staff recommendations
4. Complete audit trail for assignments
5. Assignment history preservation
"""
from database import db
from datetime import datetime, timezone, timedelta
from typing import Optional, List, Dict, Any, Tuple
from models.work_item import AuditAction
import uuid
import logging

logger = logging.getLogger(__name__)

# Configuration
DEFAULT_MAX_DAILY_JOBS = 8


class StaffAvailabilityEngine:
    """Engine for managing staff availability and smart recommendations."""
    
    # ============== AUDIT HELPERS ==============
    
    @staticmethod
    def create_assignment_history_entry(
        staff_id: str,
        staff_name: str,
        role: str,
        action: str,  # assigned, reassigned, removed
        performed_by_user: Dict[str, Any],
        reason: str = None
    ) -> Dict[str, Any]:
        """Create a staff assignment history entry."""
        return {
            "staff_id": staff_id,
            "staff_name": staff_name,
            "role": role,
            "action": action,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "performed_by": performed_by_user.get("user_id", "system"),
            "performed_by_name": performed_by_user.get("user_name", "System"),
            "reason": reason
        }
    
    @staticmethod
    def create_audit_entry(
        action: str,
        user_id: str,
        user_name: str,
        user_role: str,
        old_value: Any = None,
        new_value: Any = None,
        details: str = None,
        ip_address: str = None,
        user_agent: str = None
    ) -> Dict[str, Any]:
        """Create an audit log entry."""
        return {
            "action": action,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "user_id": user_id,
            "user_name": user_name,
            "user_role": user_role,
            "old_value": old_value,
            "new_value": new_value,
            "details": details,
            "ip_address": ip_address,
            "user_agent": user_agent
        }
    
    # ============== AVAILABILITY ==============
    
    @staticmethod
    async def get_staff_availability(staff_id: str, date: Optional[str] = None) -> Dict[str, Any]:
        """
        Get staff availability status for a specific date.
        """
        from auth import ROLE_EMPLOYEE, ROLE_SHOP_ADMIN
        
        staff = await db.users.find_one({"id": staff_id}, {"_id": 0})
        if not staff:
            raise ValueError(f"Staff not found: {staff_id}")
        
        roles = staff.get("roles", [])
        if ROLE_EMPLOYEE not in roles and ROLE_SHOP_ADMIN not in roles:
            raise ValueError(f"User is not staff: {staff_id}")
        
        availability = await db.staff_availability.find_one({"staff_id": staff_id}, {"_id": 0})
        
        if not availability:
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
        
        check_date = date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
        is_on_leave = await StaffAvailabilityEngine._check_leave(
            availability.get("leave_start"),
            availability.get("leave_end"),
            check_date
        )
        
        if is_on_leave:
            availability["status"] = "on_leave"
            return availability
        
        assigned_count = await StaffAvailabilityEngine._count_assigned_jobs(staff_id, check_date)
        max_jobs = availability.get("max_daily_jobs", DEFAULT_MAX_DAILY_JOBS)
        
        if assigned_count >= max_jobs:
            status = "fully_occupied"
        elif assigned_count >= max_jobs * 0.7:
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
            "status": {"$nin": ["cancelled", "closed"]},
            "is_archived": {"$ne": True}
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
        include_offline: bool = False,
        page: int = 1,
        page_size: int = 50
    ) -> Dict[str, Any]:
        """Get availability status for all staff members with pagination - shop-scoped."""
        from auth import ROLE_EMPLOYEE
        
        # Collect staff IDs for this shop
        staff_ids = set()
        
        if shop_id:
            # Get active staff from shop_staff collection
            shop_staff_records = await db.shop_staff.find(
                {"shop_id": shop_id, "status": "active"},
                {"_id": 0, "staff_id": 1}
            ).to_list(100)
            staff_ids.update(s["staff_id"] for s in shop_staff_records)
            
            # Also include legacy staff with associated_shop_id
            legacy_staff = await db.users.find(
                {"associated_shop_id": shop_id, "roles": ROLE_EMPLOYEE},
                {"_id": 0, "id": 1}
            ).to_list(100)
            staff_ids.update(s["id"] for s in legacy_staff)
            
            if not staff_ids:
                return {
                    "staff": [],
                    "date": date or datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                    "pagination": {
                        "page": page,
                        "page_size": page_size,
                        "total": 0,
                        "total_pages": 1
                    }
                }
            
            query = {"id": {"$in": list(staff_ids)}}
        else:
            # Fallback: all employees (legacy behavior)
            query = {"roles": ROLE_EMPLOYEE}
        
        total = await db.users.count_documents(query)
        skip = (page - 1) * page_size
        
        staff_users = await db.users.find(query, {"_id": 0, "id": 1, "name": 1, "phone": 1}).skip(skip).limit(page_size).to_list(page_size)
        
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
        
        result.sort(key=lambda x: x["available_slots"], reverse=True)
        
        return {
            "staff": result,
            "date": check_date,
            "pagination": {
                "page": page,
                "page_size": page_size,
                "total": total,
                "total_pages": (total + page_size - 1) // page_size if total > 0 else 1
            }
        }
    
    # ============== RECOMMENDATIONS ==============
    
    @staticmethod
    async def get_staff_recommendations(
        work_item_id: str,
        role: str = "service",
        limit: int = 5,
        shop_id: str = None
    ) -> List[Dict[str, Any]]:
        """Get smart staff recommendations for a work item - shop-scoped."""
        from auth import ROLE_EMPLOYEE
        
        work_item = await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
        if not work_item:
            raise ValueError(f"Work item not found: {work_item_id}")
        
        # Use work item's shop_id if not provided
        effective_shop_id = shop_id or work_item.get("shop_id")
        
        schedule_date = work_item.get("schedule_date") or datetime.now(timezone.utc).strftime("%Y-%m-%d")
        customer_id = work_item.get("customer_id")
        customer_area = work_item.get("customer_area")
        
        # Get staff for this shop from shop_staff collection
        staff_ids = set()
        
        if effective_shop_id:
            # Get active staff from shop_staff
            shop_staff_records = await db.shop_staff.find(
                {"shop_id": effective_shop_id, "status": "active"},
                {"_id": 0, "staff_id": 1}
            ).to_list(100)
            staff_ids.update(s["staff_id"] for s in shop_staff_records)
            
            # Also include legacy staff with associated_shop_id
            legacy_staff = await db.users.find(
                {"associated_shop_id": effective_shop_id, "roles": ROLE_EMPLOYEE},
                {"_id": 0, "id": 1}
            ).to_list(100)
            staff_ids.update(s["id"] for s in legacy_staff)
        else:
            # Fallback: all employees (legacy behavior)
            all_staff = await db.users.find(
                {"roles": ROLE_EMPLOYEE},
                {"_id": 0, "id": 1}
            ).to_list(100)
            staff_ids = set(s["id"] for s in all_staff)
        
        if not staff_ids:
            return []
        
        # Get user details for staff
        staff_users = await db.users.find(
            {"id": {"$in": list(staff_ids)}},
            {"_id": 0, "id": 1, "name": 1, "phone": 1}
        ).to_list(100)
        
        recommendations = []
        
        for staff in staff_users:
            try:
                availability = await StaffAvailabilityEngine.get_staff_availability(staff["id"], schedule_date)
                
                if availability.get("status") in ["on_leave", "fully_occupied", "offline"]:
                    continue
                
                score = 0.0
                reasons = []
                
                status = availability.get("status", "unknown")
                if status == "free":
                    score += 50
                    reasons.append("🟢 Available")
                elif status == "busy":
                    score += 20
                    reasons.append("🟡 Busy but available")
                
                assigned = availability.get("assigned_count", 0)
                max_jobs = availability.get("max_daily_jobs", DEFAULT_MAX_DAILY_JOBS)
                workload_ratio = assigned / max_jobs if max_jobs > 0 else 1
                workload_score = (1 - workload_ratio) * 30
                score += workload_score
                if workload_ratio < 0.3:
                    reasons.append(f"Light workload ({assigned}/{max_jobs})")
                
                customer_history = await db.work_items.count_documents({
                    "customer_id": customer_id,
                    "staff_assignments.staff_id": staff["id"],
                    "status": "completed"
                })
                if customer_history > 0:
                    score += min(customer_history * 5, 20)
                    reasons.append(f"Served this customer {customer_history}x before")
                
                staff_current_items = await db.work_items.find({
                    "staff_assignments.staff_id": staff["id"],
                    "schedule_date": schedule_date,
                    "status": {"$nin": ["cancelled", "closed", "completed"]},
                    "is_archived": {"$ne": True}
                }, {"_id": 0, "customer_area": 1}).to_list(10)
                
                if customer_area and any(item.get("customer_area") == customer_area for item in staff_current_items):
                    score += 15
                    reasons.append("Already visiting same area")
                
                same_customer_today = await db.work_items.count_documents({
                    "customer_id": customer_id,
                    "staff_assignments.staff_id": staff["id"],
                    "schedule_date": schedule_date,
                    "id": {"$ne": work_item_id},
                    "is_archived": {"$ne": True}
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
        
        recommendations.sort(key=lambda x: x["score"], reverse=True)
        
        return recommendations[:limit]
    
    # ============== ASSIGNMENT WITH AUDIT ==============
    
    @staticmethod
    async def assign_staff_to_work_item(
        work_item_id: str,
        staff_id: str,
        role: str,
        assigned_by_user: Dict[str, Any],
        expected_version: int = None,
        ip_address: str = None,
        user_agent: str = None,
        shop_id: str = None  # Required for shop_staff validation
    ) -> Dict[str, Any]:
        """Assign a staff member to a work item with full audit trail."""
        work_item = await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
        if not work_item:
            raise ValueError(f"Work item not found: {work_item_id}")
        
        if work_item.get("is_archived"):
            raise ValueError("Cannot assign staff to archived work item")
        
        # Get shop_id from work item if not provided
        work_item_shop_id = work_item.get("shop_id")
        if shop_id and work_item_shop_id and shop_id != work_item_shop_id:
            raise ValueError("Shop ID mismatch with work item")
        
        effective_shop_id = shop_id or work_item_shop_id
        
        # Optimistic locking
        if expected_version is not None:
            current_version = work_item.get("version", 1)
            if current_version != expected_version:
                raise ValueError("Conflict: Work item was modified. Please refresh.")
        
        staff = await db.users.find_one({"id": staff_id}, {"_id": 0})
        if not staff:
            raise ValueError(f"Staff not found: {staff_id}")
        
        # CRITICAL: Validate staff is active in this shop via shop_staff
        if effective_shop_id:
            # First check if ANY shop_staff record exists for this user+shop
            any_shop_staff_record = await db.shop_staff.find_one({
                "shop_id": effective_shop_id,
                "staff_id": staff_id
            }, {"_id": 0, "status": 1})
            
            if any_shop_staff_record:
                # shop_staff record exists - MUST be active, ignore legacy associated_shop_id
                if any_shop_staff_record.get("status") != "active":
                    raise ValueError(f"Staff {staff.get('name', staff_id)} membership is {any_shop_staff_record.get('status')} - cannot assign tasks")
                # Active membership - proceed
            else:
                # No shop_staff record - fall back to legacy associated_shop_id pattern
                legacy_staff = staff.get("associated_shop_id") == effective_shop_id
                if not legacy_staff:
                    raise ValueError(f"Staff {staff.get('name', staff_id)} is not active staff in this shop")
        
        schedule_date = work_item.get("schedule_date") or datetime.now(timezone.utc).strftime("%Y-%m-%d")
        availability = await StaffAvailabilityEngine.get_staff_availability(staff_id, schedule_date)
        
        if availability.get("status") in ["on_leave", "fully_occupied"]:
            raise ValueError(f"Staff is {availability.get('status')} on {schedule_date}")
        
        now = datetime.now(timezone.utc).isoformat()
        
        existing_assignments = work_item.get("staff_assignments", [])
        assignment_history = work_item.get("staff_assignment_history", [])
        
        # Check if already assigned
        existing_assignment = None
        for idx, assignment in enumerate(existing_assignments):
            if assignment.get("staff_id") == staff_id:
                existing_assignment = (idx, assignment)
                break
        
        if existing_assignment:
            idx, old_assignment = existing_assignment
            if old_assignment.get("role") != role:
                # Update role - this is a reassignment
                history_entry = StaffAvailabilityEngine.create_assignment_history_entry(
                    staff_id=staff_id,
                    staff_name=staff.get("name", "Unknown"),
                    role=role,
                    action="reassigned",
                    performed_by_user=assigned_by_user,
                    reason=f"Role changed from {old_assignment.get('role')} to {role}"
                )
                assignment_history.append(history_entry)
                
                existing_assignments[idx]["role"] = role
                existing_assignments[idx]["updated_at"] = now
                
                audit_entry = StaffAvailabilityEngine.create_audit_entry(
                    action=AuditAction.REASSIGNMENT.value,
                    user_id=assigned_by_user.get("user_id", "system"),
                    user_name=assigned_by_user.get("user_name", "System"),
                    user_role=assigned_by_user.get("user_role", "system"),
                    old_value={"staff_id": staff_id, "role": old_assignment.get("role")},
                    new_value={"staff_id": staff_id, "role": role},
                    details=f"Staff {staff.get('name')} role changed to {role}",
                    ip_address=ip_address,
                    user_agent=user_agent
                )
                
                await db.work_items.update_one(
                    {"id": work_item_id},
                    {
                        "$set": {
                            "staff_assignments": existing_assignments,
                            "staff_assignment_history": assignment_history,
                            "updated_at": now
                        },
                        "$push": {"activity_log": audit_entry},
                        "$inc": {"version": 1}
                    }
                )
                
                result = await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
                return result
            else:
                # Already assigned with same role
                return await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
        
        # New assignment
        assignment = {
            "staff_id": staff_id,
            "staff_name": staff.get("name", "Unknown"),
            "staff_phone": staff.get("phone", ""),
            "role": role,
            "status": "assigned",
            "assigned_at": now,
            "assigned_by": assigned_by_user.get("user_id")
        }
        
        existing_assignments.append(assignment)
        
        # Add to history
        history_entry = StaffAvailabilityEngine.create_assignment_history_entry(
            staff_id=staff_id,
            staff_name=staff.get("name", "Unknown"),
            role=role,
            action="assigned",
            performed_by_user=assigned_by_user
        )
        assignment_history.append(history_entry)
        
        # Create audit entry
        audit_entry = StaffAvailabilityEngine.create_audit_entry(
            action=AuditAction.ASSIGNMENT.value,
            user_id=assigned_by_user.get("user_id", "system"),
            user_name=assigned_by_user.get("user_name", "System"),
            user_role=assigned_by_user.get("user_role", "system"),
            old_value=None,
            new_value={"staff_id": staff_id, "staff_name": staff.get("name"), "role": role},
            details=f"Staff {staff.get('name')} assigned as {role}",
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        update_data = {
            "staff_assignments": existing_assignments,
            "staff_assignment_history": assignment_history,
            "updated_at": now
        }
        
        # Auto-advance status if was pending_assignment
        if work_item.get("status") == "pending_assignment":
            update_data["status"] = "assigned"
            
            # Add status change audit to activity_log
            status_audit = StaffAvailabilityEngine.create_audit_entry(
                action=AuditAction.STATUS_CHANGE.value,
                user_id=assigned_by_user.get("user_id", "system"),
                user_name=assigned_by_user.get("user_name", "System"),
                user_role=assigned_by_user.get("user_role", "system"),
                old_value="pending_assignment",
                new_value="assigned",
                details="Status auto-updated on staff assignment",
                ip_address=ip_address,
                user_agent=user_agent
            )
            # Append both audits
            await db.work_items.update_one(
                {"id": work_item_id},
                {
                    "$set": update_data,
                    "$push": {"activity_log": {"$each": [audit_entry, status_audit]}},
                    "$inc": {"version": 1}
                }
            )
        else:
            await db.work_items.update_one(
                {"id": work_item_id},
                {
                    "$set": update_data,
                    "$push": {"activity_log": audit_entry},
                    "$inc": {"version": 1}
                }
            )
        
        result = await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
        
        # Trigger notification
        from services.work_assignment_engine import WorkAssignmentEngine
        await WorkAssignmentEngine._notify(
            result,
            "staff_assigned",
            f"You have been assigned to Work Item {result.get('work_item_number')}",
            notify_customer=True
        )
        
        return result
    
    @staticmethod
    async def remove_staff_from_work_item(
        work_item_id: str,
        staff_id: str,
        removed_by_user: Dict[str, Any],
        reason: str = "",
        expected_version: int = None,
        ip_address: str = None,
        user_agent: str = None
    ) -> Dict[str, Any]:
        """Remove a staff member from a work item with audit trail."""
        work_item = await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
        if not work_item:
            raise ValueError(f"Work item not found: {work_item_id}")
        
        if work_item.get("is_archived"):
            raise ValueError("Cannot modify archived work item")
        
        # Optimistic locking
        if expected_version is not None:
            current_version = work_item.get("version", 1)
            if current_version != expected_version:
                raise ValueError("Conflict: Work item was modified. Please refresh.")
        
        existing_assignments = work_item.get("staff_assignments", [])
        assignment_history = work_item.get("staff_assignment_history", [])
        
        # Find the staff to remove
        removed_staff = None
        new_assignments = []
        for assignment in existing_assignments:
            if assignment.get("staff_id") == staff_id:
                removed_staff = assignment
            else:
                new_assignments.append(assignment)
        
        if not removed_staff:
            return work_item  # Staff wasn't assigned
        
        now = datetime.now(timezone.utc).isoformat()
        
        # Add to history
        history_entry = StaffAvailabilityEngine.create_assignment_history_entry(
            staff_id=staff_id,
            staff_name=removed_staff.get("staff_name", "Unknown"),
            role=removed_staff.get("role", "unknown"),
            action="removed",
            performed_by_user=removed_by_user,
            reason=reason
        )
        assignment_history.append(history_entry)
        
        # Create audit entry
        audit_entry = StaffAvailabilityEngine.create_audit_entry(
            action=AuditAction.UNASSIGNMENT.value,
            user_id=removed_by_user.get("user_id", "system"),
            user_name=removed_by_user.get("user_name", "System"),
            user_role=removed_by_user.get("user_role", "system"),
            old_value={"staff_id": staff_id, "staff_name": removed_staff.get("staff_name"), "role": removed_staff.get("role")},
            new_value=None,
            details=reason or f"Staff {removed_staff.get('staff_name')} removed from work item",
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        update_data = {
            "staff_assignments": new_assignments,
            "staff_assignment_history": assignment_history,
            "updated_at": now
        }
        
        # If no more assignments, revert to pending_assignment
        if not new_assignments and work_item.get("status") == "assigned":
            update_data["status"] = "pending_assignment"
        
        await db.work_items.update_one(
            {"id": work_item_id},
            {
                "$set": update_data,
                "$push": {"activity_log": audit_entry},
                "$inc": {"version": 1}
            }
        )
        
        result = await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
        return result
    
    # ============== STAFF WORK ITEMS ==============
    
    @staticmethod
    async def get_staff_work_items(
        staff_id: str,
        date: Optional[str] = None,
        status: Optional[str] = None,
        page: int = 1,
        page_size: int = 20
    ) -> Dict[str, Any]:
        """Get work items assigned to a specific staff member with pagination."""
        query = {
            "staff_assignments.staff_id": staff_id,
            "is_archived": {"$ne": True}
        }
        
        if date:
            query["schedule_date"] = date
        
        if status:
            query["status"] = status
        else:
            query["status"] = {"$nin": ["cancelled", "closed"]}
        
        total = await db.work_items.count_documents(query)
        skip = (page - 1) * page_size
        
        items = await db.work_items.find(query, {"_id": 0}).sort("schedule_date", 1).skip(skip).limit(page_size).to_list(page_size)
        
        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (total + page_size - 1) // page_size if total > 0 else 1,
            "has_next": page < ((total + page_size - 1) // page_size if total > 0 else 1),
            "has_prev": page > 1
        }
    
    @staticmethod
    async def get_staff_performance(staff_id: str, days: int = 30) -> Dict[str, Any]:
        """Get staff performance metrics."""
        from_date = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d")
        
        completed = await db.work_items.count_documents({
            "staff_assignments.staff_id": staff_id,
            "status": "completed",
            "completed_at": {"$gte": from_date}
        })
        
        total_assigned = await db.work_items.count_documents({
            "staff_assignments.staff_id": staff_id,
            "created_at": {"$gte": from_date}
        })
        
        rated_items = await db.work_items.find({
            "staff_assignments.staff_id": staff_id,
            "review_rating": {"$exists": True, "$ne": None}
        }, {"_id": 0, "review_rating": 1}).to_list(100)
        
        avg_rating = 0
        if rated_items:
            ratings = [item["review_rating"] for item in rated_items if item.get("review_rating")]
            avg_rating = sum(ratings) / len(ratings) if ratings else 0
        
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        todays_tasks = await db.work_items.count_documents({
            "staff_assignments.staff_id": staff_id,
            "schedule_date": today,
            "status": {"$nin": ["cancelled", "closed"]},
            "is_archived": {"$ne": True}
        })
        
        delayed = await db.work_items.count_documents({
            "staff_assignments.staff_id": staff_id,
            "schedule_date": {"$lt": today},
            "status": {"$nin": ["completed", "closed", "cancelled"]},
            "is_archived": {"$ne": True}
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
