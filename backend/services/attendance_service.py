"""
Attendance Service - Core Business Rules for Staff Attendance

MASTER DOCUMENT COMPLIANCE:
- 1 Staff + 1 Shop + 1 Shop Local Date = 1 Attendance Record
- Server UTC timestamp is the only source of truth
- Shop timezone determines local attendance date
- Device/client time is NEVER trusted
- Multiple check-in/check-out cycles allowed within same local date
- Staff cannot edit/delete attendance
- Concurrency protection for simultaneous requests

Schema (attendance collection):
{
    "id": str (UUID),
    "shop_id": str (UUID),
    "staff_id": str (UUID),
    "date": str (shop local date YYYY-MM-DD),
    "first_check_in": str (UTC ISO timestamp),
    "last_check_out": str (UTC ISO timestamp, nullable),
    "check_events": [
        {"time": str (UTC), "type": "in"/"out", "auto": bool}
    ],
    "total_minutes": int,
    "auto_checkout": bool,
    "created_at": str (UTC),
    "updated_at": str (UTC),
    
    # Owner correction audit trail
    "corrections": [
        {
            "field": str,
            "old_value": any,
            "new_value": any,
            "reason": str,
            "corrected_by": str (user_id),
            "corrected_by_name": str,
            "corrected_at": str (UTC)
        }
    ],
    
    # Future GPS readiness (not exposed in current APIs)
    "location_captures": []
}
"""

from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any, List, Tuple
from database import db
import uuid
import logging
from zoneinfo import ZoneInfo

logger = logging.getLogger(__name__)

# Valid IANA timezone names (common ones)
COMMON_TIMEZONES = [
    "Asia/Kolkata",
    "Asia/Dubai",
    "Asia/Singapore",
    "Asia/Tokyo",
    "Europe/London",
    "Europe/Paris",
    "America/New_York",
    "America/Los_Angeles",
    "UTC"
]


class AttendanceService:
    """
    Core attendance business rules with concurrency protection.
    All timestamps stored in UTC, local date derived from shop timezone.
    """
    
    # ============== TIMEZONE UTILITIES ==============
    
    @staticmethod
    def get_utc_now() -> datetime:
        """Get current UTC timestamp - the ONLY source of truth."""
        return datetime.now(timezone.utc)
    
    @staticmethod
    def get_utc_now_iso() -> str:
        """Get current UTC timestamp as ISO string."""
        return datetime.now(timezone.utc).isoformat()
    
    @staticmethod
    def get_shop_local_datetime(utc_dt: datetime, shop_timezone: str) -> datetime:
        """Convert UTC datetime to shop local datetime."""
        if not shop_timezone:
            raise ValueError("Shop timezone is required")
        try:
            tz = ZoneInfo(shop_timezone)
            return utc_dt.astimezone(tz)
        except Exception as e:
            logger.error(f"Invalid timezone {shop_timezone}: {e}")
            raise ValueError(f"Invalid shop timezone: {shop_timezone}")
    
    @staticmethod
    def get_shop_local_date(utc_dt: datetime, shop_timezone: str) -> str:
        """Get shop local date (YYYY-MM-DD) from UTC datetime."""
        local_dt = AttendanceService.get_shop_local_datetime(utc_dt, shop_timezone)
        return local_dt.strftime("%Y-%m-%d")
    
    @staticmethod
    def get_local_end_of_day_utc(local_date: str, shop_timezone: str) -> str:
        """
        Get UTC timestamp for 23:59:59 local time on the given date.
        Used for auto-checkout.
        """
        try:
            tz = ZoneInfo(shop_timezone)
            # Parse local date and set to 23:59:59
            local_dt = datetime.strptime(local_date, "%Y-%m-%d")
            local_end = local_dt.replace(hour=23, minute=59, second=59, tzinfo=tz)
            # Convert to UTC
            utc_end = local_end.astimezone(timezone.utc)
            return utc_end.isoformat()
        except Exception as e:
            logger.error(f"Error calculating end of day: {e}")
            raise ValueError(f"Cannot calculate end of day for {local_date}")
    
    # ============== SHOP TIMEZONE MANAGEMENT ==============
    
    @staticmethod
    async def get_shop_timezone(shop_id: str) -> str:
        """Get shop timezone. Raises if not set."""
        shop = await db.shops.find_one(
            {"id": shop_id},
            {"_id": 0, "timezone": 1, "name": 1}
        )
        if not shop:
            raise ValueError(f"Shop not found: {shop_id}")
        
        tz = shop.get("timezone")
        if not tz:
            raise ValueError(f"Shop '{shop.get('name', shop_id)}' does not have timezone configured. Contact shop owner to set timezone.")
        
        return tz
    
    @staticmethod
    async def set_shop_timezone(shop_id: str, timezone_name: str) -> bool:
        """Set shop timezone. Validates IANA timezone name."""
        # Validate timezone
        try:
            ZoneInfo(timezone_name)
        except Exception:
            raise ValueError(f"Invalid timezone: {timezone_name}. Use IANA timezone names like 'Asia/Kolkata'")
        
        result = await db.shops.update_one(
            {"id": shop_id},
            {"$set": {"timezone": timezone_name, "updated_at": AttendanceService.get_utc_now_iso()}}
        )
        return result.modified_count > 0
    
    # ============== ATTENDANCE STATE HELPERS ==============
    
    @staticmethod
    def is_currently_checked_in(check_events: List[Dict]) -> bool:
        """
        Determine if staff is currently checked in based on event history.
        Last event must be 'in' type.
        """
        if not check_events:
            return False
        # Sort by time to ensure correct order
        sorted_events = sorted(check_events, key=lambda e: e.get("time", ""))
        return sorted_events[-1].get("type") == "in"
    
    @staticmethod
    def calculate_total_minutes(check_events: List[Dict]) -> int:
        """
        Calculate total working minutes from all valid IN → OUT pairs.
        Break time is NOT deducted - only actual worked time between pairs.
        """
        if not check_events or len(check_events) < 2:
            return 0
        
        sorted_events = sorted(check_events, key=lambda e: e.get("time", ""))
        total_minutes = 0
        
        i = 0
        while i < len(sorted_events) - 1:
            # Find IN event
            if sorted_events[i].get("type") == "in":
                in_time = datetime.fromisoformat(sorted_events[i]["time"].replace("Z", "+00:00"))
                
                # Find next OUT event
                j = i + 1
                while j < len(sorted_events):
                    if sorted_events[j].get("type") == "out":
                        out_time = datetime.fromisoformat(sorted_events[j]["time"].replace("Z", "+00:00"))
                        duration = (out_time - in_time).total_seconds() / 60
                        total_minutes += int(duration)
                        i = j + 1
                        break
                    j += 1
                else:
                    # No OUT found for this IN
                    i += 1
            else:
                i += 1
        
        return max(0, total_minutes)
    
    # ============== CORE ATTENDANCE OPERATIONS ==============
    
    @staticmethod
    async def check_in(
        staff_id: str,
        shop_id: str,
        staff_name: str = "Unknown"
    ) -> Dict[str, Any]:
        """
        Staff check-in with concurrency protection.
        
        Rules:
        - Server UTC timestamp only
        - Determine local date from shop timezone
        - Create attendance record if not exists
        - First check-in becomes first_check_in
        - Reject if already checked in
        - Multiple IN/OUT cycles allowed
        
        Uses atomic findOneAndUpdate for concurrency safety.
        """
        utc_now = AttendanceService.get_utc_now()
        utc_now_iso = utc_now.isoformat()
        
        # Get shop timezone
        shop_timezone = await AttendanceService.get_shop_timezone(shop_id)
        local_date = AttendanceService.get_shop_local_date(utc_now, shop_timezone)
        
        attendance_id = str(uuid.uuid4())
        
        # Create the check-in event
        check_event = {
            "time": utc_now_iso,
            "type": "in",
            "auto": False
        }
        
        # Atomic upsert with concurrency protection
        # This ensures only one check-in succeeds even with simultaneous requests
        result = await db.attendance.find_one_and_update(
            {
                "shop_id": shop_id,
                "staff_id": staff_id,
                "date": local_date
            },
            {
                "$setOnInsert": {
                    "id": attendance_id,
                    "shop_id": shop_id,
                    "staff_id": staff_id,
                    "staff_name": staff_name,
                    "date": local_date,
                    "first_check_in": utc_now_iso,
                    "auto_checkout": False,
                    "corrections": [],
                    "location_captures": [],
                    "created_at": utc_now_iso
                },
                "$set": {
                    "updated_at": utc_now_iso
                },
                "$push": {
                    "check_events": check_event
                }
            },
            upsert=True,
            return_document=True,
            projection={"_id": 0}
        )
        
        if not result:
            raise ValueError("Failed to create/update attendance record")
        
        # Verify the check-in was valid (not already checked in)
        events = result.get("check_events", [])
        
        # Count consecutive 'in' events at the end
        if len(events) >= 2:
            sorted_events = sorted(events, key=lambda e: e.get("time", ""))
            # If last two events are both 'in', we have a problem
            if len(sorted_events) >= 2 and sorted_events[-1].get("type") == "in" and sorted_events[-2].get("type") == "in":
                # Rollback the invalid check-in
                await db.attendance.update_one(
                    {"id": result["id"]},
                    {"$pop": {"check_events": 1}}  # Remove last event
                )
                raise ValueError("Already checked in. Please check out first.")
        
        return {
            "success": True,
            "message": "Checked in successfully",
            "attendance_id": result.get("id"),
            "date": local_date,
            "check_in_time": utc_now_iso,
            "shop_timezone": shop_timezone,
            "local_time": AttendanceService.get_shop_local_datetime(utc_now, shop_timezone).strftime("%I:%M %p")
        }
    
    @staticmethod
    async def check_out(
        staff_id: str,
        shop_id: str
    ) -> Dict[str, Any]:
        """
        Staff check-out with concurrency protection.
        
        Rules:
        - Must have today's attendance record
        - Must have active check-in (cannot check out without check-in)
        - Reject duplicate checkout
        - Server UTC timestamp only
        - Update last_check_out
        - Calculate total_minutes from all valid IN→OUT pairs
        
        Uses atomic operations for concurrency safety.
        """
        utc_now = AttendanceService.get_utc_now()
        utc_now_iso = utc_now.isoformat()
        
        # Get shop timezone and local date
        shop_timezone = await AttendanceService.get_shop_timezone(shop_id)
        local_date = AttendanceService.get_shop_local_date(utc_now, shop_timezone)
        
        # Find today's attendance
        attendance = await db.attendance.find_one(
            {
                "shop_id": shop_id,
                "staff_id": staff_id,
                "date": local_date
            },
            {"_id": 0}
        )
        
        if not attendance:
            raise ValueError("No attendance record for today. Please check in first.")
        
        # Verify currently checked in
        if not AttendanceService.is_currently_checked_in(attendance.get("check_events", [])):
            raise ValueError("Not currently checked in. Cannot check out.")
        
        # Create checkout event
        check_event = {
            "time": utc_now_iso,
            "type": "out",
            "auto": False
        }
        
        # Atomic update with concurrency protection
        # Use a condition to ensure we only checkout if still checked in
        result = await db.attendance.find_one_and_update(
            {
                "id": attendance["id"],
                # Ensure last event is 'in' (atomic check)
                "check_events": {"$elemMatch": {"$eq": attendance["check_events"][-1]}}
            },
            {
                "$push": {"check_events": check_event},
                "$set": {
                    "last_check_out": utc_now_iso,
                    "updated_at": utc_now_iso
                }
            },
            return_document=True,
            projection={"_id": 0}
        )
        
        if not result:
            # Re-fetch to check state
            current = await db.attendance.find_one({"id": attendance["id"]}, {"_id": 0})
            if current and not AttendanceService.is_currently_checked_in(current.get("check_events", [])):
                raise ValueError("Already checked out or concurrent checkout occurred.")
            raise ValueError("Failed to process checkout. Please try again.")
        
        # Verify checkout was valid (not duplicate)
        events = result.get("check_events", [])
        sorted_events = sorted(events, key=lambda e: e.get("time", ""))
        if len(sorted_events) >= 2 and sorted_events[-1].get("type") == "out" and sorted_events[-2].get("type") == "out":
            # Rollback invalid checkout
            await db.attendance.update_one(
                {"id": result["id"]},
                {"$pop": {"check_events": 1}}
            )
            raise ValueError("Already checked out.")
        
        # Calculate and update total minutes
        total_minutes = AttendanceService.calculate_total_minutes(result.get("check_events", []))
        await db.attendance.update_one(
            {"id": result["id"]},
            {"$set": {"total_minutes": total_minutes}}
        )
        
        return {
            "success": True,
            "message": "Checked out successfully",
            "attendance_id": result.get("id"),
            "date": local_date,
            "check_out_time": utc_now_iso,
            "total_minutes": total_minutes,
            "shop_timezone": shop_timezone,
            "local_time": AttendanceService.get_shop_local_datetime(utc_now, shop_timezone).strftime("%I:%M %p")
        }
    
    @staticmethod
    async def get_my_today(
        staff_id: str,
        shop_id: str
    ) -> Optional[Dict[str, Any]]:
        """
        Get staff's attendance for today.
        Returns None if no attendance record exists.
        """
        utc_now = AttendanceService.get_utc_now()
        shop_timezone = await AttendanceService.get_shop_timezone(shop_id)
        local_date = AttendanceService.get_shop_local_date(utc_now, shop_timezone)
        
        attendance = await db.attendance.find_one(
            {
                "shop_id": shop_id,
                "staff_id": staff_id,
                "date": local_date
            },
            {"_id": 0, "corrections": 0, "location_captures": 0}
        )
        
        if not attendance:
            return {
                "date": local_date,
                "shop_timezone": shop_timezone,
                "has_attendance": False,
                "currently_checked_in": False
            }
        
        return {
            **attendance,
            "shop_timezone": shop_timezone,
            "has_attendance": True,
            "currently_checked_in": AttendanceService.is_currently_checked_in(attendance.get("check_events", []))
        }
    
    @staticmethod
    async def get_my_history(
        staff_id: str,
        shop_id: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        page: int = 1,
        page_size: int = 30
    ) -> Dict[str, Any]:
        """
        Get staff's attendance history for authorized shop.
        """
        query = {
            "shop_id": shop_id,
            "staff_id": staff_id
        }
        
        if start_date:
            query["date"] = {"$gte": start_date}
        if end_date:
            query.setdefault("date", {})
            query["date"]["$lte"] = end_date
        
        total = await db.attendance.count_documents(query)
        skip = (page - 1) * page_size
        
        records = await db.attendance.find(
            query,
            {"_id": 0, "corrections": 0, "location_captures": 0}
        ).sort("date", -1).skip(skip).limit(page_size).to_list(page_size)
        
        return {
            "records": records,
            "pagination": {
                "page": page,
                "page_size": page_size,
                "total": total,
                "total_pages": (total + page_size - 1) // page_size if total > 0 else 1
            }
        }
    
    @staticmethod
    async def get_shop_attendance(
        shop_id: str,
        date: Optional[str] = None,
        staff_id: Optional[str] = None,
        page: int = 1,
        page_size: int = 50
    ) -> Dict[str, Any]:
        """
        Owner view of shop attendance.
        """
        shop_timezone = await AttendanceService.get_shop_timezone(shop_id)
        
        # Default to today
        if not date:
            utc_now = AttendanceService.get_utc_now()
            date = AttendanceService.get_shop_local_date(utc_now, shop_timezone)
        
        query = {"shop_id": shop_id, "date": date}
        if staff_id:
            query["staff_id"] = staff_id
        
        total = await db.attendance.count_documents(query)
        skip = (page - 1) * page_size
        
        records = await db.attendance.find(
            query,
            {"_id": 0}
        ).sort([("staff_name", 1), ("first_check_in", 1)]).skip(skip).limit(page_size).to_list(page_size)
        
        # Hydrate staff names if missing
        for record in records:
            if not record.get("staff_name"):
                staff = await db.users.find_one(
                    {"id": record.get("staff_id")},
                    {"_id": 0, "name": 1}
                )
                if staff:
                    record["staff_name"] = staff.get("name", "Unknown")
        
        return {
            "date": date,
            "shop_timezone": shop_timezone,
            "records": records,
            "summary": {
                "total_records": total,
                "checked_in_count": len([r for r in records if AttendanceService.is_currently_checked_in(r.get("check_events", []))]),
                "checked_out_count": len([r for r in records if r.get("last_check_out")])
            },
            "pagination": {
                "page": page,
                "page_size": page_size,
                "total": total,
                "total_pages": (total + page_size - 1) // page_size if total > 0 else 1
            }
        }
    
    # ============== OWNER CORRECTION ==============
    
    @staticmethod
    async def correct_attendance(
        attendance_id: str,
        shop_id: str,
        field: str,
        new_value: Any,
        reason: str,
        corrected_by: str,
        corrected_by_name: str
    ) -> Dict[str, Any]:
        """
        Owner/Admin attendance correction with full audit trail.
        
        Rules:
        - Validate attendance belongs to authorized shop
        - Require correction reason
        - Retain original value
        - Record correction history
        - Never silently overwrite
        
        Correctable fields: first_check_in, last_check_out, total_minutes
        """
        CORRECTABLE_FIELDS = ["first_check_in", "last_check_out", "total_minutes"]
        
        if field not in CORRECTABLE_FIELDS:
            raise ValueError(f"Cannot correct field '{field}'. Correctable fields: {CORRECTABLE_FIELDS}")
        
        if not reason or not reason.strip():
            raise ValueError("Correction reason is required")
        
        # Find attendance with shop validation
        attendance = await db.attendance.find_one(
            {"id": attendance_id, "shop_id": shop_id},
            {"_id": 0}
        )
        
        if not attendance:
            raise ValueError("Attendance record not found or unauthorized")
        
        old_value = attendance.get(field)
        
        # Create correction entry
        correction_entry = {
            "field": field,
            "old_value": old_value,
            "new_value": new_value,
            "reason": reason.strip(),
            "corrected_by": corrected_by,
            "corrected_by_name": corrected_by_name,
            "corrected_at": AttendanceService.get_utc_now_iso()
        }
        
        # Apply correction with audit trail
        await db.attendance.update_one(
            {"id": attendance_id},
            {
                "$set": {
                    field: new_value,
                    "updated_at": AttendanceService.get_utc_now_iso()
                },
                "$push": {"corrections": correction_entry}
            }
        )
        
        return {
            "success": True,
            "message": f"Corrected {field}",
            "attendance_id": attendance_id,
            "correction": correction_entry
        }
    
    # ============== AUTO-CHECKOUT SERVICE ==============
    
    @staticmethod
    async def auto_checkout_open_attendance(
        shop_id: str,
        local_date: str
    ) -> Dict[str, Any]:
        """
        Auto-checkout all open attendance records for a shop on a given date.
        
        Called at 23:59:59 shop local time.
        
        Rules:
        - Find open attendance (currently checked in)
        - Create final checkout at exactly local 23:59:59 (as UTC)
        - Append out event with auto=true
        - Set auto_checkout=true
        - Not create second attendance record
        - Do nothing if already checked out
        
        Returns count of auto-checkouts processed.
        """
        shop_timezone = await AttendanceService.get_shop_timezone(shop_id)
        
        # Get UTC time for local 23:59:59
        auto_checkout_utc = AttendanceService.get_local_end_of_day_utc(local_date, shop_timezone)
        
        # Find all open attendance for this date
        open_attendance = await db.attendance.find(
            {
                "shop_id": shop_id,
                "date": local_date,
                "auto_checkout": {"$ne": True}
            },
            {"_id": 0}
        ).to_list(1000)
        
        processed = 0
        skipped = 0
        
        for attendance in open_attendance:
            events = attendance.get("check_events", [])
            
            # Check if currently checked in
            if not AttendanceService.is_currently_checked_in(events):
                skipped += 1
                continue
            
            # Create auto-checkout event
            auto_event = {
                "time": auto_checkout_utc,
                "type": "out",
                "auto": True
            }
            
            # Update attendance
            events.append(auto_event)
            total_minutes = AttendanceService.calculate_total_minutes(events)
            
            await db.attendance.update_one(
                {"id": attendance["id"]},
                {
                    "$push": {"check_events": auto_event},
                    "$set": {
                        "last_check_out": auto_checkout_utc,
                        "total_minutes": total_minutes,
                        "auto_checkout": True,
                        "updated_at": auto_checkout_utc
                    }
                }
            )
            processed += 1
        
        return {
            "shop_id": shop_id,
            "date": local_date,
            "processed": processed,
            "skipped": skipped,
            "auto_checkout_time_utc": auto_checkout_utc
        }
