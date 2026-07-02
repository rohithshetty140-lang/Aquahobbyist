"""Work Item models and schemas for the Unified Work Assignment Engine."""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from enum import Enum


class WorkItemStatus(str, Enum):
    """Work Item lifecycle statuses."""
    CREATED = "created"
    PENDING_ASSIGNMENT = "pending_assignment"
    ASSIGNED = "assigned"
    CONFIRMED = "confirmed"
    IN_PROGRESS = "in_progress"
    WAITING_CUSTOMER = "waiting_customer"
    COMPLETED = "completed"
    REVIEW_PENDING = "review_pending"
    CLOSED = "closed"
    CANCELLED = "cancelled"


class WorkItemPriority(str, Enum):
    """Work item priority levels."""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class StaffStatus(str, Enum):
    """Staff availability status."""
    FREE = "free"
    BUSY = "busy"
    FULLY_OCCUPIED = "fully_occupied"
    ON_LEAVE = "on_leave"
    OFFLINE = "offline"


class StaffAssignment(BaseModel):
    """Staff assignment within a work item."""
    staff_id: str
    staff_name: str
    staff_phone: str
    role: str = "service"  # service, delivery, both
    assigned_at: str
    status: str = "assigned"  # assigned, confirmed, started, completed


class TaskReference(BaseModel):
    """Reference to an existing task (booking, order, AMC visit)."""
    task_type: str  # booking, order, amc_visit, delivery
    task_id: str
    description: str
    status: str
    scheduled_date: Optional[str] = None
    scheduled_time: Optional[str] = None


class WorkItemCreate(BaseModel):
    """Schema for creating a work item."""
    customer_id: str
    shop_id: Optional[str] = None
    booking_ids: Optional[List[str]] = []
    order_ids: Optional[List[str]] = []
    amc_visit_ids: Optional[List[str]] = []
    schedule_date: Optional[str] = None
    time_slot: Optional[str] = None
    priority: str = "normal"
    notes: Optional[str] = ""


class WorkItemUpdate(BaseModel):
    """Schema for updating a work item."""
    status: Optional[str] = None
    priority: Optional[str] = None
    schedule_date: Optional[str] = None
    time_slot: Optional[str] = None
    notes: Optional[str] = None
    staff_assignments: Optional[List[Dict[str, Any]]] = None


class StaffAssignmentRequest(BaseModel):
    """Schema for assigning staff to work item."""
    staff_id: str
    role: str = "service"  # service, delivery, both


class MergeSuggestion(BaseModel):
    """Suggestion to merge work items."""
    source_work_item_id: str
    target_work_item_id: str
    reason: str
    confidence: float  # 0.0 to 1.0
    suggested_at: str


class StaffAvailabilityUpdate(BaseModel):
    """Schema for updating staff availability."""
    status: Optional[str] = None
    leave_start: Optional[str] = None
    leave_end: Optional[str] = None
    max_daily_jobs: Optional[int] = None
    current_location: Optional[Dict[str, float]] = None  # Future: GPS
    notes: Optional[str] = None


class WorkItemResponse(BaseModel):
    """Response schema for work item."""
    id: str
    customer_id: str
    customer_name: str
    customer_phone: str
    customer_address: Optional[str] = None
    shop_id: Optional[str] = None
    
    # Task references (not duplicated data)
    booking_ids: List[str] = []
    order_ids: List[str] = []
    amc_visit_ids: List[str] = []
    
    # Hydrated task details (loaded on demand)
    tasks: Optional[List[Dict[str, Any]]] = None
    
    # Assignment
    staff_assignments: List[Dict[str, Any]] = []
    
    # Schedule
    schedule_date: Optional[str] = None
    time_slot: Optional[str] = None
    priority: str = "normal"
    
    # Status
    status: str = "created"
    notes: str = ""
    
    # Completion
    completion_photos: List[str] = []
    review_status: Optional[str] = None
    
    # Metadata
    created_at: str
    updated_at: str


# Status transition rules
VALID_STATUS_TRANSITIONS = {
    WorkItemStatus.CREATED: [WorkItemStatus.PENDING_ASSIGNMENT, WorkItemStatus.CANCELLED],
    WorkItemStatus.PENDING_ASSIGNMENT: [WorkItemStatus.ASSIGNED, WorkItemStatus.CANCELLED],
    WorkItemStatus.ASSIGNED: [WorkItemStatus.CONFIRMED, WorkItemStatus.PENDING_ASSIGNMENT, WorkItemStatus.CANCELLED],
    WorkItemStatus.CONFIRMED: [WorkItemStatus.IN_PROGRESS, WorkItemStatus.ASSIGNED, WorkItemStatus.CANCELLED],
    WorkItemStatus.IN_PROGRESS: [WorkItemStatus.WAITING_CUSTOMER, WorkItemStatus.COMPLETED, WorkItemStatus.CANCELLED],
    WorkItemStatus.WAITING_CUSTOMER: [WorkItemStatus.IN_PROGRESS, WorkItemStatus.COMPLETED, WorkItemStatus.CANCELLED],
    WorkItemStatus.COMPLETED: [WorkItemStatus.REVIEW_PENDING],
    WorkItemStatus.REVIEW_PENDING: [WorkItemStatus.CLOSED],
    WorkItemStatus.CLOSED: [],
    WorkItemStatus.CANCELLED: []
}


def can_transition(current_status: str, new_status: str) -> bool:
    """Check if status transition is valid."""
    try:
        current = WorkItemStatus(current_status)
        new = WorkItemStatus(new_status)
        return new in VALID_STATUS_TRANSITIONS.get(current, [])
    except ValueError:
        return False
