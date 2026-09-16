# Matsya - PRD

## Current Status: STAFF MANAGEMENT FOUNDATION COMPLETE
**Date:** September 2026  
**App Name:** Matsya (formerly Aquaworld Nature Gallery)

---

## Completed Implementation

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
- `/staff/my-tasks` - StaffDashboardPage (Staff: tasks, memberships)

#### Security
- Cross-shop access blocked (403)
- Global user identity preserved (no permanent shop_id on users)
- Staff assignment validation via shop_staff collection
- Same tank usable with multiple shops

#### Tests
- 17/17 backend integration tests passing
- Unit tests in test_staff_management.py
- Integration tests in test_staff_integration.py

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
