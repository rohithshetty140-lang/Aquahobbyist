"""
Work Assignment Engine - Core business logic for work item management.

Enterprise Features:
1. Human-readable sequential IDs (WI-000001)
2. Optimistic locking for concurrent edits
3. Complete audit trail for all actions
4. Soft delete (archive only)
5. Unique constraint: One booking/order/AMC per active work item
6. Notification triggers
7. Backward compatible - no changes to existing modules
"""
from database import db
from datetime import datetime, timezone, timedelta
from typing import Optional, List, Dict, Any, Tuple
from models.work_item import (
    AuditAction, WorkItemStatus, can_transition, format_work_item_number
)
import uuid
import logging

logger = logging.getLogger(__name__)

# Configuration defaults
DEFAULT_MERGE_WINDOW_DAYS = 3
DEFAULT_MAX_DAILY_JOBS = 8


class WorkAssignmentEngine:
    """Core engine for work item management and assignment."""
    
    # ============== SEQUENTIAL ID GENERATION ==============
    
    @staticmethod
    async def get_next_work_item_number() -> Tuple[int, str]:
        """
        Get next sequential work item number (atomic operation).
        Returns: (sequence_number, formatted_id like 'WI-000001')
        """
        result = await db.counters.find_one_and_update(
            {"_id": "work_item_number"},
            {"$inc": {"seq": 1}},
            upsert=True,
            return_document=True
        )
        seq = result["seq"]
        return seq, format_work_item_number(seq)
    
    # ============== AUDIT TRAIL ==============
    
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
    
    @staticmethod
    async def add_audit_entry(work_item_id: str, entry: Dict[str, Any]):
        """Add audit entry to work item's activity log."""
        await db.work_items.update_one(
            {"id": work_item_id},
            {
                "$push": {"activity_log": entry},
                "$set": {"updated_at": datetime.now(timezone.utc).isoformat()}
            }
        )
    
    # ============== VALIDATION ==============
    
    @staticmethod
    async def validate_unique_task_assignment(
        booking_ids: List[str] = None,
        order_ids: List[str] = None,
        amc_visit_ids: List[str] = None,
        exclude_work_item_id: str = None
    ) -> Tuple[bool, str]:
        """
        Validate that tasks are not already assigned to another ACTIVE work item.
        
        Returns:
            (is_valid, error_message)
        """
        booking_ids = booking_ids or []
        order_ids = order_ids or []
        amc_visit_ids = amc_visit_ids or []
        
        # Query for active work items (not archived, not cancelled/closed)
        active_statuses = ["created", "pending_assignment", "assigned", "confirmed", "in_progress", "waiting_customer"]
        
        for bid in booking_ids:
            query = {
                "booking_ids": bid,
                "is_archived": {"$ne": True},
                "status": {"$in": active_statuses}
            }
            if exclude_work_item_id:
                query["id"] = {"$ne": exclude_work_item_id}
            
            existing = await db.work_items.find_one(query, {"_id": 0, "work_item_number": 1})
            if existing:
                return False, f"Booking {bid} already belongs to Work Item {existing.get('work_item_number', existing.get('id', '')[:8])}"
        
        for oid in order_ids:
            query = {
                "order_ids": oid,
                "is_archived": {"$ne": True},
                "status": {"$in": active_statuses}
            }
            if exclude_work_item_id:
                query["id"] = {"$ne": exclude_work_item_id}
            
            existing = await db.work_items.find_one(query, {"_id": 0, "work_item_number": 1})
            if existing:
                return False, f"Order {oid} already belongs to Work Item {existing.get('work_item_number', existing.get('id', '')[:8])}"
        
        for vid in amc_visit_ids:
            query = {
                "amc_visit_ids": vid,
                "is_archived": {"$ne": True},
                "status": {"$in": active_statuses}
            }
            if exclude_work_item_id:
                query["id"] = {"$ne": exclude_work_item_id}
            
            existing = await db.work_items.find_one(query, {"_id": 0, "work_item_number": 1})
            if existing:
                return False, f"AMC Visit {vid} already belongs to Work Item {existing.get('work_item_number', existing.get('id', '')[:8])}"
        
        return True, ""
    
    # ============== CONFIGURATION ==============
    
    @staticmethod
    async def get_merge_window_days() -> int:
        """Get configurable merge window from settings."""
        config = await db.settings.find_one({"type": "work_config"}, {"_id": 0})
        return config.get("merge_window_days", DEFAULT_MERGE_WINDOW_DAYS) if config else DEFAULT_MERGE_WINDOW_DAYS
    
    # ============== WORK ITEM CRUD ==============
    
    @staticmethod
    async def create_work_item(
        customer_id: str,
        created_by_user: Dict[str, Any],  # {user_id, user_name, user_role}
        shop_id: Optional[str] = None,
        booking_ids: Optional[List[str]] = None,
        order_ids: Optional[List[str]] = None,
        amc_visit_ids: Optional[List[str]] = None,
        schedule_date: Optional[str] = None,
        time_slot: Optional[str] = None,
        priority: str = "normal",
        notes: str = "",
        auto_detect_schedule: bool = True,
        ip_address: str = None,
        user_agent: str = None
    ) -> Tuple[Dict[str, Any], Optional[Dict[str, Any]]]:
        """
        Create a new work item with enterprise features.
        
        Returns:
            Tuple of (work_item, merge_suggestion)
        """
        booking_ids = booking_ids or []
        order_ids = order_ids or []
        amc_visit_ids = amc_visit_ids or []
        
        # Validate unique task assignment
        is_valid, error_msg = await WorkAssignmentEngine.validate_unique_task_assignment(
            booking_ids, order_ids, amc_visit_ids
        )
        if not is_valid:
            raise ValueError(error_msg)
        
        # Get customer details
        customer = await db.users.find_one({"id": customer_id}, {"_id": 0})
        if not customer:
            raise ValueError(f"Customer not found: {customer_id}")
        
        # Auto-detect schedule from linked tasks
        if auto_detect_schedule and not schedule_date:
            schedule_date, time_slot = await WorkAssignmentEngine._detect_schedule(
                booking_ids, order_ids, amc_visit_ids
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
        
        # Generate IDs
        now = datetime.now(timezone.utc).isoformat()
        work_item_id = str(uuid.uuid4())
        seq_num, work_item_number = await WorkAssignmentEngine.get_next_work_item_number()
        
        # Create audit entry for creation
        creation_audit = WorkAssignmentEngine.create_audit_entry(
            action=AuditAction.CREATED.value,
            user_id=created_by_user.get("user_id", "system"),
            user_name=created_by_user.get("user_name", "System"),
            user_role=created_by_user.get("user_role", "system"),
            new_value={
                "customer_id": customer_id,
                "booking_ids": booking_ids,
                "order_ids": order_ids,
                "amc_visit_ids": amc_visit_ids
            },
            details=f"Work Item {work_item_number} created",
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        work_item = {
            "id": work_item_id,
            "work_item_number": work_item_number,
            "sequence_number": seq_num,
            "customer_id": customer_id,
            "customer_name": customer.get("name", "Unknown"),
            "customer_phone": customer.get("phone", ""),
            "customer_address": customer_address,
            "customer_area": customer.get("pincode", "")[:3] if customer.get("pincode") else None,
            "shop_id": shop_id,
            
            # Task references (IDs only - no duplication)
            "booking_ids": booking_ids,
            "order_ids": order_ids,
            "amc_visit_ids": amc_visit_ids,
            
            # Staff assignments
            "staff_assignments": [],
            "staff_assignment_history": [],
            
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
            
            # Enterprise fields
            "version": 1,  # Optimistic locking
            "is_archived": False,  # Soft delete
            "activity_log": [creation_audit],  # Timeline
            
            # Metadata
            "created_by": created_by_user.get("user_id"),
            "created_at": now,
            "updated_at": now
        }
        
        # Assignment is manual. Never create merge suggestions for new work.
        merge_suggestion = None
        
        # Insert work item
        await db.work_items.insert_one(work_item)
        work_item.pop("_id", None)
        
        # Update status to pending_assignment
        await WorkAssignmentEngine.update_status(
            work_item_id, 
            "pending_assignment",
            created_by_user,
            ip_address=ip_address,
            user_agent=user_agent
        )
        work_item["status"] = "pending_assignment"
        
        # Trigger notification for shop admin
        await WorkAssignmentEngine._notify(
            work_item,
            "work_item_created",
            f"New Work Item {work_item_number} created for {customer.get('name', 'customer')}"
        )
        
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
        
        # Find existing non-closed, non-archived work items for same customer
        query = {
            "customer_id": customer_id,
            "id": {"$ne": new_work_item_id},
            "status": {"$nin": ["completed", "closed", "cancelled"]},
            "is_archived": {"$ne": True}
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
                    else:
                        # Beyond merge window - don't suggest merge
                        continue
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
                    "target_work_item_number": item.get("work_item_number", item["id"][:8]),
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
    
    # ============== OPTIMISTIC LOCKING ==============
    
    @staticmethod
    async def check_version(work_item_id: str, expected_version: int) -> Tuple[bool, int]:
        """
        Check if the work item version matches expected.
        Returns: (is_match, current_version)
        """
        work_item = await db.work_items.find_one({"id": work_item_id}, {"_id": 0, "version": 1})
        if not work_item:
            raise ValueError(f"Work item not found: {work_item_id}")
        
        current_version = work_item.get("version", 1)
        return current_version == expected_version, current_version
    
    @staticmethod
    async def increment_version(work_item_id: str) -> int:
        """Increment work item version and return new version."""
        result = await db.work_items.find_one_and_update(
            {"id": work_item_id},
            {"$inc": {"version": 1}},
            return_document=True
        )
        return result.get("version", 1) if result else 1
    
    # ============== MERGE OPERATIONS ==============
    
    @staticmethod
    async def merge_work_items(
        source_id: str,
        target_id: str,
        merged_by_user: Dict[str, Any],
        ip_address: str = None,
        user_agent: str = None
    ) -> Dict[str, Any]:
        """
        Merge source work item into target.
        Source is archived (soft deleted), target gets all references.
        """
        source = await db.work_items.find_one({"id": source_id}, {"_id": 0})
        target = await db.work_items.find_one({"id": target_id}, {"_id": 0})
        
        if not source:
            raise ValueError(f"Source work item not found: {source_id}")
        if not target:
            raise ValueError(f"Target work item not found: {target_id}")
        
        if source["customer_id"] != target["customer_id"]:
            raise ValueError("Cannot merge work items from different customers")
        
        if source.get("is_archived"):
            raise ValueError("Source work item is already archived")
        
        # Merge task references
        merged_booking_ids = list(set(target.get("booking_ids", []) + source.get("booking_ids", [])))
        merged_order_ids = list(set(target.get("order_ids", []) + source.get("order_ids", [])))
        merged_amc_ids = list(set(target.get("amc_visit_ids", []) + source.get("amc_visit_ids", [])))
        
        # Combine notes
        merged_notes = target.get("notes", "")
        if source.get("notes"):
            merged_notes += f"\n[Merged from {source.get('work_item_number', source_id[:8])}]: {source['notes']}"
        
        now = datetime.now(timezone.utc).isoformat()
        
        # Create audit entries
        merge_audit_target = WorkAssignmentEngine.create_audit_entry(
            action=AuditAction.MERGE.value,
            user_id=merged_by_user.get("user_id", "system"),
            user_name=merged_by_user.get("user_name", "System"),
            user_role=merged_by_user.get("user_role", "system"),
            old_value={
                "booking_ids": target.get("booking_ids", []),
                "order_ids": target.get("order_ids", []),
                "amc_visit_ids": target.get("amc_visit_ids", [])
            },
            new_value={
                "booking_ids": merged_booking_ids,
                "order_ids": merged_order_ids,
                "amc_visit_ids": merged_amc_ids,
                "merged_from": source.get("work_item_number", source_id[:8])
            },
            details=f"Merged {source.get('work_item_number', source_id[:8])} into this work item",
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        # Update target
        await db.work_items.update_one(
            {"id": target_id},
            {
                "$set": {
                    "booking_ids": merged_booking_ids,
                    "order_ids": merged_order_ids,
                    "amc_visit_ids": merged_amc_ids,
                    "notes": merged_notes,
                    "updated_at": now
                },
                "$push": {"activity_log": merge_audit_target},
                "$inc": {"version": 1}
            }
        )
        
        # Archive source (soft delete)
        archive_audit = WorkAssignmentEngine.create_audit_entry(
            action=AuditAction.ARCHIVE.value,
            user_id=merged_by_user.get("user_id", "system"),
            user_name=merged_by_user.get("user_name", "System"),
            user_role=merged_by_user.get("user_role", "system"),
            old_value={"status": source["status"]},
            new_value={"merged_into": target.get("work_item_number", target_id[:8])},
            details=f"Archived - merged into {target.get('work_item_number', target_id[:8])}",
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        await db.work_items.update_one(
            {"id": source_id},
            {
                "$set": {
                    "status": "cancelled",
                    "is_archived": True,
                    "archive_reason": f"Merged into {target.get('work_item_number', target_id[:8])}",
                    "merged_into": target_id,
                    "merged_by": merged_by_user.get("user_id"),
                    "merged_at": now,
                    "updated_at": now
                },
                "$push": {"activity_log": archive_audit},
                "$inc": {"version": 1}
            }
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
        split_by_user: Dict[str, Any],
        ip_address: str = None,
        user_agent: str = None
    ) -> Dict[str, Any]:
        """
        Split tasks from a work item into a new work item.
        """
        original = await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
        if not original:
            raise ValueError(f"Work item not found: {work_item_id}")
        
        if original.get("is_archived"):
            raise ValueError("Cannot split archived work item")
        
        # Determine which IDs to move
        if task_type == "booking":
            id_field = "booking_ids"
        elif task_type == "order":
            id_field = "order_ids"
        else:
            id_field = "amc_visit_ids"
        
        current_ids = original.get(id_field, [])
        remaining_ids = [tid for tid in current_ids if tid not in task_ids_to_split]
        
        # Check we're not leaving original empty
        remaining_total = (
            len(remaining_ids if id_field == "booking_ids" else original.get("booking_ids", [])) +
            len(remaining_ids if id_field == "order_ids" else original.get("order_ids", [])) +
            len(remaining_ids if id_field == "amc_visit_ids" else original.get("amc_visit_ids", []))
        )
        
        if remaining_total == 0:
            raise ValueError("Cannot split: would leave original work item empty")
        
        now = datetime.now(timezone.utc).isoformat()
        
        # Create new work item with split tasks
        new_work_item, _ = await WorkAssignmentEngine.create_work_item(
            customer_id=original["customer_id"],
            created_by_user=split_by_user,
            shop_id=original.get("shop_id"),
            booking_ids=task_ids_to_split if task_type == "booking" else [],
            order_ids=task_ids_to_split if task_type == "order" else [],
            amc_visit_ids=task_ids_to_split if task_type == "amc_visit" else [],
            notes=f"Split from {original.get('work_item_number', work_item_id[:8])}",
            auto_detect_schedule=True,
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        # Update original to remove split tasks
        split_audit = WorkAssignmentEngine.create_audit_entry(
            action=AuditAction.SPLIT.value,
            user_id=split_by_user.get("user_id", "system"),
            user_name=split_by_user.get("user_name", "System"),
            user_role=split_by_user.get("user_role", "system"),
            old_value={id_field: current_ids},
            new_value={
                id_field: remaining_ids,
                "split_to": new_work_item.get("work_item_number")
            },
            details=f"Split {len(task_ids_to_split)} {task_type}(s) to {new_work_item.get('work_item_number')}",
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        await db.work_items.update_one(
            {"id": work_item_id},
            {
                "$set": {id_field: remaining_ids, "updated_at": now},
                "$push": {"activity_log": split_audit},
                "$inc": {"version": 1}
            }
        )
        
        return new_work_item
    
    # ============== STATUS MANAGEMENT ==============
    
    @staticmethod
    async def update_status(
        work_item_id: str,
        new_status: str,
        updated_by_user: Dict[str, Any],
        reason: str = "",
        expected_version: int = None,
        ip_address: str = None,
        user_agent: str = None
    ) -> Dict[str, Any]:
        """Update work item status with validation and audit."""
        work_item = await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
        if not work_item:
            raise ValueError(f"Work item not found: {work_item_id}")
        
        if work_item.get("is_archived"):
            raise ValueError("Cannot update archived work item")
        
        # Optimistic locking check
        if expected_version is not None:
            current_version = work_item.get("version", 1)
            if current_version != expected_version:
                raise ValueError(f"Conflict: Work item was modified. Expected version {expected_version}, current {current_version}. Please refresh.")
        
        current_status = work_item["status"]
        
        # Allow same status (idempotent)
        if current_status == new_status:
            return work_item
        
        if not can_transition(current_status, new_status):
            raise ValueError(f"Invalid status transition: {current_status} -> {new_status}")
        
        now = datetime.now(timezone.utc).isoformat()
        
        # Create audit entry
        status_audit = WorkAssignmentEngine.create_audit_entry(
            action=AuditAction.STATUS_CHANGE.value,
            user_id=updated_by_user.get("user_id", "system"),
            user_name=updated_by_user.get("user_name", "System"),
            user_role=updated_by_user.get("user_role", "system"),
            old_value=current_status,
            new_value=new_status,
            details=reason or f"Status changed from {current_status} to {new_status}",
            ip_address=ip_address,
            user_agent=user_agent
        )
        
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
        
        await db.work_items.update_one(
            {"id": work_item_id},
            {
                "$set": update_data,
                "$push": {"activity_log": status_audit},
                "$inc": {"version": 1}
            }
        )
        
        result = await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
        
        # Trigger notifications
        await WorkAssignmentEngine._notify(
            result,
            "status_changed",
            f"Work Item {result.get('work_item_number')} status: {new_status}"
        )
        
        return result
    
    # ============== SOFT DELETE / ARCHIVE ==============
    
    @staticmethod
    async def archive_work_item(
        work_item_id: str,
        archived_by_user: Dict[str, Any],
        reason: str = "",
        ip_address: str = None,
        user_agent: str = None
    ) -> Dict[str, Any]:
        """Archive a work item (soft delete)."""
        work_item = await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
        if not work_item:
            raise ValueError(f"Work item not found: {work_item_id}")
        
        if work_item.get("is_archived"):
            return work_item  # Already archived
        
        now = datetime.now(timezone.utc).isoformat()
        
        archive_audit = WorkAssignmentEngine.create_audit_entry(
            action=AuditAction.ARCHIVE.value,
            user_id=archived_by_user.get("user_id", "system"),
            user_name=archived_by_user.get("user_name", "System"),
            user_role=archived_by_user.get("user_role", "system"),
            old_value={"is_archived": False},
            new_value={"is_archived": True},
            details=reason or "Work item archived",
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        await db.work_items.update_one(
            {"id": work_item_id},
            {
                "$set": {
                    "is_archived": True,
                    "archived_at": now,
                    "archived_by": archived_by_user.get("user_id"),
                    "archive_reason": reason,
                    "updated_at": now
                },
                "$push": {"activity_log": archive_audit},
                "$inc": {"version": 1}
            }
        )
        
        result = await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
        return result
    
    @staticmethod
    async def restore_work_item(
        work_item_id: str,
        restored_by_user: Dict[str, Any],
        ip_address: str = None,
        user_agent: str = None
    ) -> Dict[str, Any]:
        """Restore an archived work item."""
        work_item = await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
        if not work_item:
            raise ValueError(f"Work item not found: {work_item_id}")
        
        if not work_item.get("is_archived"):
            return work_item  # Not archived
        
        now = datetime.now(timezone.utc).isoformat()
        
        restore_audit = WorkAssignmentEngine.create_audit_entry(
            action=AuditAction.RESTORE.value,
            user_id=restored_by_user.get("user_id", "system"),
            user_name=restored_by_user.get("user_name", "System"),
            user_role=restored_by_user.get("user_role", "system"),
            old_value={"is_archived": True},
            new_value={"is_archived": False},
            details="Work item restored from archive",
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        await db.work_items.update_one(
            {"id": work_item_id},
            {
                "$set": {
                    "is_archived": False,
                    "restored_at": now,
                    "restored_by": restored_by_user.get("user_id"),
                    "updated_at": now
                },
                "$push": {"activity_log": restore_audit},
                "$inc": {"version": 1}
            }
        )
        
        result = await db.work_items.find_one({"id": work_item_id}, {"_id": 0})
        return result
    
    # ============== HYDRATION ==============
    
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
    
    # ============== QUERIES ==============
    
    @staticmethod
    async def get_pending_work_items(
        shop_id: Optional[str] = None,
        status: Optional[str] = None,
        date: Optional[str] = None,
        include_archived: bool = False,
        page: int = 1,
        page_size: int = 20,
        sort_by: str = "created_at",
        sort_order: int = -1
    ) -> Dict[str, Any]:
        """Get work items with pagination and filters."""
        query = {}
        
        if shop_id:
            query["shop_id"] = shop_id
        
        if status:
            query["status"] = status
        else:
            query["status"] = {"$nin": ["closed", "cancelled"]}
        
        if date:
            query["schedule_date"] = date
        
        if not include_archived:
            query["is_archived"] = {"$ne": True}
        
        # Count total
        total = await db.work_items.count_documents(query)
        
        # Calculate pagination
        skip = (page - 1) * page_size
        total_pages = (total + page_size - 1) // page_size if total > 0 else 1
        
        # Fetch items
        items = await db.work_items.find(query, {"_id": 0}).sort(sort_by, sort_order).skip(skip).limit(page_size).to_list(page_size)
        
        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_prev": page > 1
        }
    
    @staticmethod
    async def search_work_items(
        search_query: str,
        filters: Dict[str, Any] = None,
        page: int = 1,
        page_size: int = 20,
        sort_by: str = "created_at",
        sort_order: int = -1
    ) -> Dict[str, Any]:
        """Search work items with text search and filters."""
        query = {"is_archived": {"$ne": True}}
        
        # Add text search
        if search_query:
            query["$or"] = [
                {"work_item_number": {"$regex": search_query, "$options": "i"}},
                {"customer_name": {"$regex": search_query, "$options": "i"}},
                {"customer_phone": {"$regex": search_query, "$options": "i"}},
                {"notes": {"$regex": search_query, "$options": "i"}}
            ]
        
        # Add filters
        if filters:
            if filters.get("shop_id"):
                query["shop_id"] = filters["shop_id"]
            if filters.get("status"):
                query["status"] = filters["status"]
            if filters.get("priority"):
                query["priority"] = filters["priority"]
            if filters.get("date_from"):
                query["schedule_date"] = {"$gte": filters["date_from"]}
            if filters.get("date_to"):
                if "schedule_date" in query:
                    query["schedule_date"]["$lte"] = filters["date_to"]
                else:
                    query["schedule_date"] = {"$lte": filters["date_to"]}
            if filters.get("staff_id"):
                query["staff_assignments.staff_id"] = filters["staff_id"]
            if filters.get("customer_id"):
                query["customer_id"] = filters["customer_id"]
        
        # Count total
        total = await db.work_items.count_documents(query)
        
        # Calculate pagination
        skip = (page - 1) * page_size
        total_pages = (total + page_size - 1) // page_size if total > 0 else 1
        
        # Fetch items
        items = await db.work_items.find(query, {"_id": 0}).sort(sort_by, sort_order).skip(skip).limit(page_size).to_list(page_size)
        
        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_prev": page > 1
        }
    
    @staticmethod
    async def get_daily_planner(
        date: str,
        shop_id: Optional[str] = None,
        page: int = 1,
        page_size: int = 50
    ) -> Dict[str, Any]:
        """
        Get daily planner view - work items grouped by area/location.
        """
        query = {
            "schedule_date": date,
            "status": {"$nin": ["closed", "cancelled", "completed"]},
            "is_archived": {"$ne": True}
        }
        
        if shop_id:
            query["shop_id"] = shop_id
        
        # Get total count
        total = await db.work_items.count_documents(query)
        
        # Paginate
        skip = (page - 1) * page_size
        items = await db.work_items.find(query, {"_id": 0}).skip(skip).limit(page_size).to_list(page_size)
        
        # Group by area
        grouped = {}
        unassigned_area = "📍 Unassigned Location"
        
        for item in items:
            area = item.get("customer_area")
            
            if not area:
                import re
                address = item.get("customer_address", "")
                pincode_match = re.search(r'\b\d{6}\b', address)
                if pincode_match:
                    area = pincode_match.group()[:3]
            
            if not area:
                area = unassigned_area
            else:
                area = f"📍 Area {area}"
            
            if area not in grouped:
                grouped[area] = []
            
            item["task_summary"] = {
                "bookings": len(item.get("booking_ids", [])),
                "orders": len(item.get("order_ids", [])),
                "amc_visits": len(item.get("amc_visit_ids", []))
            }
            
            grouped[area].append(item)
        
        # Calculate stats
        assigned_count = sum(1 for items in grouped.values() for item in items if item.get("staff_assignments"))
        pending_count = total - assigned_count
        
        return {
            "date": date,
            "areas": grouped,
            "summary": {
                "total_work_items": total,
                "assigned": assigned_count,
                "pending_assignment": pending_count,
                "areas_count": len(grouped)
            },
            "pagination": {
                "page": page,
                "page_size": page_size,
                "total": total,
                "total_pages": (total + page_size - 1) // page_size if total > 0 else 1
            }
        }
    
    # ============== NOTIFICATIONS ==============
    
    @staticmethod
    async def _notify(
        work_item: Dict[str, Any],
        event_type: str,
        message: str,
        notify_customer: bool = False
    ):
        """
        Create notifications for work item events.
        """
        now = datetime.now(timezone.utc).isoformat()
        notifications = []
        
        # Notify assigned staff
        for assignment in work_item.get("staff_assignments", []):
            notifications.append({
                "id": str(uuid.uuid4()),
                "user_id": assignment["staff_id"],
                "type": event_type,
                "title": f"Work Item {work_item.get('work_item_number', '')}",
                "message": message,
                "work_item_id": work_item["id"],
                "read": False,
                "created_at": now
            })
        
        # Notify shop admin (get from settings or use default)
        admin_phone = "9221802706"  # Default admin
        config = await db.settings.find_one({"type": "app_config"}, {"_id": 0})
        if config:
            admin_phone = config.get("admin_phone", admin_phone)
        
        admin = await db.users.find_one({"phone": admin_phone}, {"_id": 0, "id": 1})
        if admin:
            notifications.append({
                "id": str(uuid.uuid4()),
                "user_id": admin["id"],
                "type": event_type,
                "title": f"Work Item {work_item.get('work_item_number', '')}",
                "message": message,
                "work_item_id": work_item["id"],
                "read": False,
                "created_at": now
            })
        
        # Notify customer only for customer-visible events
        if notify_customer and work_item.get("customer_id"):
            customer_events = ["status_changed", "staff_assigned", "completed"]
            if event_type in customer_events:
                notifications.append({
                    "id": str(uuid.uuid4()),
                    "user_id": work_item["customer_id"],
                    "type": event_type,
                    "title": "Service Update",
                    "message": message,
                    "work_item_id": work_item["id"],
                    "read": False,
                    "created_at": now
                })
        
        # Insert all notifications
        if notifications:
            await db.notifications.insert_many(notifications)
