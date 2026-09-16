# Matsya - PRD

## Current Status: ATTENDANCE BACKEND PHASE 1 COMPLETE
**Date:** September 2026  
**App Name:** Matsya (formerly Aquaworld Nature Gallery)

---

## Completed Implementation

### STAFF ATTENDANCE - PHASE 1 BACKEND (September 2026) ✅

#### Schema/Model
- **shops.timezone**: Added IANA timezone field (e.g., "Asia/Kolkata")
- **attendance collection**: Full attendance document structure
  - `id`, `shop_id`, `staff_id`, `date` (shop local)
  - `first_check_in`, `last_check_out` (UTC)
  - `check_events[]` - Array of {time: UTC, type: "in"/"out", auto: bool}
  - `total_minutes` - Calculated from IN→OUT pairs
  - `auto_checkout` - Flag for system auto-checkout
  - `corrections[]` - Owner correction audit trail
  - `location_captures[]` - Future GPS readiness (not exposed)

#### Unique Index
- `(shop_id, staff_id, date)` - Ensures exactly 1 record per staff+shop+date

#### APIs (attendance_router.py)
| Endpoint | Method | Access | Purpose |
|----------|--------|--------|---------|
| `/api/attendance/check-in` | POST | Staff | Server-time check-in |
| `/api/attendance/check-out` | POST | Staff | Server-time check-out |
| `/api/attendance/my/today` | GET | Staff | View today's attendance |
| `/api/attendance/my/history` | GET | Staff | View attendance history |
| `/api/attendance` | GET | Owner | View shop attendance |
| `/api/attendance/{id}` | GET | Owner | View attendance detail |
| `/api/attendance/{id}/correct` | PATCH | Owner | Correct with audit |
| `/api/attendance/shop/timezone` | GET/PATCH | Owner | Manage timezone |
| `/api/attendance/admin/auto-checkout` | POST | Admin | Manual trigger |

#### Business Rules Implemented
- Server UTC timestamp is ONLY source of truth
- Device/client time NEVER trusted
- Shop timezone determines local attendance date
- Multiple IN→OUT cycles = 1 attendance record
- Duplicate check-in rejected
- Check-out without check-in rejected
- Concurrency protection via atomic MongoDB operations
- Auto-checkout service function ready (scheduler not implemented)

#### Correction Audit
- Owner-only corrections
- Stores: field, old_value, new_value, reason, corrected_by, corrected_at (UTC)
- Staff cannot edit/delete attendance

#### Tests: 20/20 PASS
- Shop timezone setup
- Check-in creates record
- Duplicate check-in rejected
- Check-out without check-in rejected
- Normal IN→OUT flow
- Multiple cycles one record
- Cross-shop access blocked
- Staff cannot correct
- Owner correction with audit
- Super admin access

### TASK ASSIGNMENT UI & CORE WORKFLOW (September 2026) ✅

#### Status Workflow
- Assigned → In Progress → Completed
- Assigned → In Progress → Not Completed (requires reason)
- Not Completed → Assigned (can be reassigned/retried)

#### Not Completed Reasons (per master spec)
- Customer unavailable
- Customer requested reschedule
- Required material/product unavailable
- Access/site issue
- Other (requires explanation)

#### Backend Changes
- `work_item.py`: Added `NOT_COMPLETED` status to WorkItemStatus enum
- `staff_availability_engine.py`: Fixed inactive staff bypass security bug
  - When shop_staff record exists, status MUST be 'active'
  - Legacy associated_shop_id only used when NO shop_staff record exists
- Staff recommendations now shop-scoped via shop_staff collection

#### Frontend: Staff Task App (`StaffTaskApp.jsx`)
- Bottom navigation: Home, Tasks, Profile
- Home tab: Welcome card with pending/in-progress/completed counts
- Tasks tab: Task list with status badges, customer name, date/time
- Task detail dialog: Customer info, Tank info, Notes, Status actions
- Status update: Start Work, Mark Completed, Not Completed (with reason form)

#### Tests
- 68/68 backend tests passing (30 shop_context + 17 staff_integration + 6 staff_management + 15 task_workflow)
- test_task_assignment_workflow.py: Full workflow coverage

### STAFF MANAGEMENT FOUNDATION (September 2026) ✅

#### Data Model
- **shop_staff collection**: Shop-specific staff memberships
  - `id`, `shop_id`, `staff_id`, `role`, `status`, `created_at`, `updated_at`, `created_by`
  - Unique compound index on (shop_id, staff_id)
  - Status values: pending, active, inactive
  - Role values: employee, senior_staff, manager

#### Backend APIs (/api/staff)
**Owner Operations** (uses get_admin_shop_context):
- `GET /api/staff` - List staff for shop
- `POST /api/staff` - Add existing user as staff
- `GET /api/staff/{id}` - View staff details with work stats
- `PATCH /api/staff/{id}/activate` - Activate staff
- `PATCH /api/staff/{id}/deactivate` - Deactivate staff
- `GET /api/staff/validate/{staff_id}` - Validate staff for task assignment

**Staff Operations** (uses get_staff_shop_context):
- `GET /api/staff/my/membership` - View own memberships
- `GET /api/staff/my/tasks` - View assigned tasks
- `GET /api/staff/my/tasks/{id}` - View task detail
- `PATCH /api/staff/my/tasks/{id}/status` - Update task status

#### Frontend Pages
- `/shop/staff` - StaffManagementPage (Owner: list, add, activate/deactivate)
- `/staff` - StaffTaskApp (Staff: home, tasks, profile)

#### Security
- Cross-shop access blocked (403)
- Global user identity preserved (no permanent shop_id on users)
- Staff assignment validation via shop_staff collection
- Inactive staff cannot be assigned tasks
- Same tank usable with multiple shops

### LOGIN PAGE CORRECTIONS (December 2025) ✅
1. **Single Page Progressive Login**
   - Phone input always visible
   - PIN/registration fields reveal on SAME page (no page navigation)
   - Existing user: Phone → PIN boxes appear
   - New user: Phone → Name, City, Create PIN, Confirm PIN appear

2. **PIN Input UX**
   - 4 digit PIN only
   - Auto-focus between boxes
   - Backspace moves focus back
   - Paste support for 4-digit PINs

3. **Branding**
   - App name: Matsya
   - Tagline: India's Home for Aquarium Lovers | Aapke Paas Ki Dukaan Se

### PHASE 0: Shop Context Migration (COMPLETE)
- 258 shop-scoped records migrated to Legacy/System shop
- 25 MongoDB indexes created
- shop_staff and tank_shop_notes collections created
- Backups in /app/mongodb_backup/

### PHASE 1: Tenant Security (COMPLETE)
- Central tenant authorization in shop_context.py
- 30/30 unit tests + 36 API regression tests passing
- Cross-shop access blocked for all endpoints
- Legacy shop protected from non-super-admins

### PHASE 2: 4-Digit PIN Login (COMPLETE)  
- Phone → 4-digit PIN → Login flow
- PIN stored hashed (bcrypt)
- Rate limiting: 5 attempts max
- Account lockout: 15 minutes

---

## API Endpoints

### Staff Management (staff_router.py)
- `GET /api/staff` - List shop staff
- `POST /api/staff` - Add staff (phone, role)
- `GET /api/staff/{id}` - Staff details
- `PATCH /api/staff/{id}/activate` - Activate
- `PATCH /api/staff/{id}/deactivate` - Deactivate
- `GET /api/staff/validate/{staff_id}` - Validate for assignment
- `GET /api/staff/my/membership` - Own memberships
- `GET /api/staff/my/tasks` - Assigned tasks
- `PATCH /api/staff/my/tasks/{id}/status` - Update task status

### Multi-Shop (shop_router.py)
- `GET /api/customer/shops` - Get customer's connected shops
- `POST /api/customer/shops/connect` - Connect to a shop
- `POST /api/customer/shops/disconnect` - Disconnect from shop
- `POST /api/customer/shops/switch` - Switch current shop

### PIN Authentication (auth_pin_router.py)
- `POST /api/auth/register` - Register with PIN
- `POST /api/auth/login/pin` - Login with PIN
- `POST /api/auth/reset-pin` - Reset PIN
- `GET /api/auth/check-phone/{phone}` - Check registration status

---

## Core Architecture
- **Frontend**: React + Tailwind CSS + Shadcn UI, port 3000
- **Backend**: FastAPI + MongoDB (motor), port 8001
- **Auth**: JWT-based with PIN authentication
- **Database**: MongoDB (PostgreSQL migration paused)
- **Tenant Security**: Central authorization via shop_context.py

---

## Test Credentials
See `/app/memory/test_credentials.md` for complete credentials

---

## Backlog / Future Tasks

### NOT TO BE STARTED:
- PostgreSQL migration (explicitly paused)
- OTP/SMS integration (MSG91)
- Razorpay payment integration
- FCM push notifications
- AI features
- Attendance module
- Marketplace

### Open Issues:
- Minimum product order amount save (not reproduced)

### Potential Improvements:
- Forgot PIN with OTP verification
- Tank photo management
- Shop search and discovery
- Order tracking improvements
