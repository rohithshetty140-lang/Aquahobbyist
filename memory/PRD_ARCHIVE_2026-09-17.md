# Matsya - PRD

## Current Status: BUSINESS HUB & CUSTOMER WORKSPACE COMPLETE
**Date:** September 2026  
**App Name:** Matsya (formerly Aquaworld Nature Gallery)

---

## Completed Implementation

### BUSINESS HUB ENHANCEMENT (September 2026) ✅

#### Gallery Added to Business Hub
- Added Gallery card to Business Hub (position: after Payments)
- Route: `/admin/gallery`
- Purpose: Upload images for customer home auto-sliding gallery
- Description: "Upload images for customer home auto-sliding gallery"

#### Business Hub Cards (10 sections)
| Card | Status | Route |
|------|--------|-------|
| Shop Information | Coming Soon | - |
| Services | Available | `/admin/pricing` |
| AMC Plans | Available | `/admin/amc` |
| Staff Management | Available | `/shop/staff` |
| Staff Attendance | Available | `/shop/attendance` |
| Business Operations | Available | `/admin/slots` |
| UPI / Payment Settings | Available | `/admin/settings` |
| **Gallery** | **Available** | `/admin/gallery` |
| Social Links | Coming Soon | - |
| Customer Export | Coming Soon | - |
| AI Services | Coming Soon | - |

---

### CUSTOMER WORKSPACE (September 2026) ✅

#### Summary
- Created simplified Customer Workspace per blueprint
- Shows ONLY: Customer Name, Selected Tank, Tank Photo, Tank Size, Tank Type, Livestock, Customer Note (read-only), Shop Note (editable)
- Does NOT show: Service History, AMC History, Timeline, Analytics

#### New Files
- `/app/frontend/src/components/work/CustomerWorkspace.jsx`

#### Data Display
| Field | Source | Editable |
|-------|--------|----------|
| Customer Name | Work Item | No |
| Customer Phone | Work Item | No |
| Tank Photo | Tank | No |
| Tank Name | Tank | No |
| Tank Size | Tank | No |
| Tank Type | Tank (Optional) | No |
| Livestock | Tank (Optional) | No |
| Customer Note | Tank | No (View Only) |
| Shop Note | tank_shop_notes | Yes (Owner) |

#### API Integration
- `GET /api/tanks/{tank_id}` - Fetch tank details
- `GET /api/tanks/{tank_id}/shop-notes` - Get shop note
- `PUT /api/tanks/{tank_id}/shop-notes` - Update shop note

---

### PHASE 1: Owner Attendance View (September 2026) ✅

#### Summary
- Created `/shop/attendance` page for Shop Owners to view staff attendance reports
- Shows daily attendance summary (Present/Absent/Half Day/Late)
- Individual staff cards with Check In/Out times and working hours
- Date navigation with calendar picker
- Shop timezone display

#### New Files
- `/app/frontend/src/pages/OwnerAttendancePage.jsx`

#### Modified Files
- `/app/frontend/src/App.js` - Added `/shop/attendance` route
- `/app/frontend/src/pages/BusinessPage.jsx` - Split Staff card into Staff Management and Staff Attendance

#### API Integration
| Endpoint | Purpose |
|----------|---------|
| `GET /api/attendance` | Fetch shop attendance for date |
| `GET /api/staff` | Fetch staff list for shop |

#### Verification
- Owner Attendance page loads ✅
- Staff attendance cards display ✅
- Check In/Out times in shop timezone ✅
- Summary stats calculate correctly ✅
- Backend tests: 51/51 PASS

---

### PHASE 2: Gallery Shop Context (September 2026) ✅

#### Summary
- Updated ShopGalleryCarousel to pass shop context via X-Shop-Id header
- Gallery now fetches shop-specific images on Customer Home

#### Modified Files
- `/app/frontend/src/components/customer/ShopGalleryCarousel.jsx`

---

### STAFF ATTENDANCE UI FIX (September 2026) ✅

#### Root Cause Analysis
The "0h 0m" issue was NOT a bug - the displayed values were correct:
1. **API responses were correct** - The backend properly returns UTC timestamps, `total_minutes`, `currently_checked_in`, `shop_timezone`, and `check_events[]`
2. **The 0h 1m was accurate** - Multiple rapid automated check-in/out cycles (1-2 seconds each) accumulated ~1 minute total
3. **Frontend issue identified**: Old code used browser timezone for display, not shop timezone

#### Changes Made (Frontend Only)
**File Modified:** `/app/frontend/src/pages/StaffTaskApp.jsx`

**Fixes Applied:**
1. **Shop timezone display**: Added `formatTimeInShopTz()` using `toLocaleTimeString()` with shop's IANA timezone
2. **Check-Out display logic**: Shows "--:--" only when `last_check_out` is null OR currently checked in
3. **Working hours when checked in**: Added `elapsedMinutes` state with 60-second interval to show real-time elapsed time including current session
4. **Attendance History expandable**: Days with multiple events (>2) now show expand/collapse chevron
5. **Event list view**: Expanded days show all `check_events[]` with In/Out icons and timestamps in shop timezone

#### API Response Fields Used by UI
| Field | Usage |
|-------|-------|
| `first_check_in` | First check-in time (UTC ISO) |
| `last_check_out` | Last check-out time (UTC ISO) |
| `total_minutes` | Accumulated working minutes from completed IN→OUT pairs |
| `currently_checked_in` | Boolean - determines button state and Check Out display |
| `shop_timezone` | IANA timezone (e.g., "Asia/Kolkata") for display conversion |
| `check_events[]` | Array of {time, type, auto} for expanded history view |
| `has_attendance` | Boolean - whether attendance record exists for today |

#### Display Behavior
| State | Check In | Check Out | Working | Button |
|-------|----------|-----------|---------|--------|
| Before any check-in | --:-- | --:-- | 0h 0m | Check In |
| After check-in (working) | 05:15 AM | --:-- | elapsed | Check Out |
| After check-out | 05:15 AM | 06:30 PM | total | Check In |
| Multiple cycles | first_check_in | last_check_out | sum of all pairs | Based on status |

#### Verification Results
| Test | Result |
|------|--------|
| A. Before check-in state | ✅ PASS |
| B. Check-in shows correct time | ✅ PASS |
| C. While checked in, Check Out = "--:--" | ✅ PASS |
| D. Check-out shows actual time | ✅ PASS |
| E. Second check-in works | ✅ PASS |
| F. Second check-out works | ✅ PASS |
| G. Working hours calculation | ✅ PASS |
| H. 7-day history loads | ✅ PASS |
| I. Multiple events expandable | ✅ PASS |
| J. UTC → Asia/Kolkata display | ✅ PASS |
| K. Logout/login persistence | ✅ PASS |
| Frontend build | ✅ PASS |
| Backend tests (attendance) | 21/21 PASS |
| Backend tests (staff) | 6/6 PASS |
| Backend tests (shop_context) | 30/30 PASS |
| Total backend tests | 56 PASS, 1 SKIP |

#### Not Changed
- ❌ Backend attendance architecture
- ❌ Check events storage
- ❌ UTC timestamp storage
- ❌ Auto-checkout logic
- ❌ Owner corrections/audit
- ❌ Total minutes calculation
- ❌ Shop timezone storage

#### Not Implemented (Out of Scope)
- Owner Attendance UI
- Role switcher
- Notifications
- Weekly summary
- Social Links
- Shop Information
- Customer Export

---

### STAFF UI FIX: Navigation, Profile, Attendance (September 2026) ✅

#### Summary
- Fixed Staff role experience with proper navigation, Profile, and Attendance UI
- Connected existing attendance backend to Staff Profile
- Ensured logout works correctly and protected routes remain secure
- Staff cannot access Shop Owner Business pages (security intact)

#### Root Cause of Missing Profile/Logout
- Profile tab already existed in `StaffTaskApp.jsx` but was minimal
- Logout button was present but Profile lacked Attendance functionality
- Navigation (Home | Tasks | Profile) was already implemented
- Staff users with multiple roles land on Customer home by default (active role = customer)
- Direct navigation to `/staff` works correctly for Staff users

#### Modified Files
- `/app/frontend/src/pages/StaffTaskApp.jsx` - Enhanced Profile tab with:
  - Staff profile card with name and phone
  - Assigned Shop display
  - Today's Attendance section (Check In/Out times, Working hours)
  - Check In / Check Out buttons
  - Attendance status badge (Currently Working / Checked Out)
  - Attendance History (expandable, last 7 days)
  - My Shops memberships list
  - Help & Support link
  - Logout button

#### Data Test IDs Added
- `profile-card` - Profile card container
- `profile-name` - Staff name display
- `assigned-shop-card` - Assigned shop card
- `attendance-card` - Today's attendance section
- `first-checkin-time` - First check-in time display
- `last-checkout-time` - Last check-out time display
- `working-hours` - Working hours display
- `check-in-btn` - Check In button
- `check-out-btn` - Check Out button
- `attendance-status-badge` - Current status badge
- `toggle-history-btn` - Attendance history toggle
- `attendance-history-card` - History section
- `history-record-{id}` - Individual history records
- `memberships-card` - Shop memberships card
- `help-card` - Help section
- `logout-btn` - Logout button

#### Attendance API Integration
| Action | API Endpoint | Method |
|--------|-------------|--------|
| Check In | `/api/attendance/check-in` | POST |
| Check Out | `/api/attendance/check-out` | POST |
| Today's Status | `/api/attendance/my/today` | GET |
| History | `/api/attendance/my/history` | GET |

#### Verification Results
| Test | Result |
|------|--------|
| Staff login → accessible via `/staff` | ✅ PASS |
| Home tab shows welcome + task stats | ✅ PASS |
| Tasks tab shows assigned tasks | ✅ PASS |
| Profile tab shows full profile | ✅ PASS |
| Check In works | ✅ PASS |
| Check Out works | ✅ PASS |
| Attendance history loads | ✅ PASS |
| Logout works (clears session) | ✅ PASS |
| After logout → login page | ✅ PASS |
| Protected `/staff` blocked after logout | ✅ PASS |
| Staff blocked from Business Hub | ✅ PASS |
| Staff blocked from Shop Dashboard | ✅ PASS |
| Staff blocked from Admin Pricing | ✅ PASS |
| Frontend build | ✅ PASS |
| Backend regression (57 tests) | 57/57 PASS |

#### Security Verification
- Staff can only access `/staff`, `/staff/my-tasks`
- Staff cannot access `/shop`, `/shop/business`, `/admin/*` routes
- Logout properly clears localStorage token and auth state
- Protected routes redirect to `/login` after logout

#### Not Implemented (Out of Scope)
- Owner Attendance UI
- Social Links migration
- Shop Information editor
- Customer Export
- Customers workspace
- Categories
- Product Requests
- Razorpay
- AI entitlement

---

### PHASE A: BUSINESS HUB & NAVIGATION (September 2026) ✅

#### Summary
- Created `/shop/business` Business Hub page for Shop Owners
- Mobile-friendly card-based interface for all business management features
- Added Business Hub navigation from Shop Dashboard
- Reused existing management pages - NO new backend/data changes

#### New Files
- `/app/frontend/src/pages/BusinessPage.jsx` - Business Hub page

#### Modified Files
- `/app/frontend/src/App.js` - Added `/shop/business` protected route
- `/app/frontend/src/pages/ShopDashboard.jsx` - Added Business Hub navigation button

#### Business Hub Cards (9 sections)
| Card | Status | Route | Description |
|------|--------|-------|-------------|
| Shop Information | Coming Soon | - | Placeholder (future Phase) |
| Services | Available | `/admin/pricing` | Manage services, pricing, extra charges |
| AMC Plans | Available | `/admin/amc` | Annual maintenance contracts |
| Staff & Attendance | Partial | `/shop/staff` | Staff management available, Owner Attendance UI pending |
| Business Operations | Available | `/admin/slots` | Working days, time slots, booking rules |
| UPI / Payment Settings | Available | `/admin/settings` | Shop-specific UPI configuration |
| Social Links | Coming Soon | - | Placeholder (migration pending) |
| Customer Export | Coming Soon | - | Placeholder (future Phase) |
| AI Services | Coming Soon | - | Placeholder (future Phase) |

#### Quick Overview Section
- 4 quick stat cards with navigation to Services, AMC, Staff, Working Days

#### Data Test IDs Added
- `business-page` - Page container
- `business-section-{id}` - Each business card (shop-info, services, amc, staff, operations, payments, social, export, ai)
- `quick-stat-services`, `quick-stat-amc`, `quick-stat-staff`, `quick-stat-slots` - Quick stat cards
- `nav-business-hub` - Business Hub navigation button on Shop Dashboard

#### Verification Results
| Test | Result |
|------|--------|
| `/shop/business` loads for Shop Owner | ✅ PASS |
| Business Hub button on `/shop` | ✅ PASS |
| Services card → `/admin/pricing` | ✅ PASS |
| Staff card → `/shop/staff` | ✅ PASS |
| AMC card → `/admin/amc` | ✅ PASS |
| Operations card → `/admin/slots` | ✅ PASS |
| Payments card → `/admin/settings` | ✅ PASS |
| Placeholder cards don't navigate | ✅ PASS |
| `/admin` redirects to `/shop` | ✅ PASS |
| `/admin/*` pages still work | ✅ PASS |
| Shop dashboard intact | ✅ PASS |
| Mobile responsive layout | ✅ PASS |
| Frontend build | ✅ PASS |
| Shop context tests | 30/30 PASS |

#### Not Implemented (Out of Scope)
- Shop Information editor
- Owner Attendance UI
- Social Links migration
- Customer Export
- AI Services entitlement
- Customers workspace
- Categories
- Product Requests
- Razorpay integration
- Database/schema changes

---

### UPI SETTINGS PHASE 1 (September 2026) ✅

#### Summary
- Migrated UPI settings from global to shop-scoped architecture
- Each shop now has isolated UPI payment configuration
- NO global fallback for security - shops must configure their own UPI
- Preserved global UPI as backup (not deleted)

#### Document Structure
```json
{
  "type": "upi_settings",
  "shop_id": "<shop_id>",
  "upi_enabled": true,
  "upi_id": "...",
  "upi_number": "...",
  "upi_qr_url": "..."
}
```

#### Index Created
- `upi_settings_shop_unique_idx`: Unique on (type, shop_id) for upi_settings

#### API Changes
| Endpoint | Before | After |
|----------|--------|-------|
| `GET /api/admin/upi-settings` | Global UPI | Shop-scoped via `get_admin_shop_context` |
| `PUT /api/admin/upi-settings` | Global UPI | Shop-scoped, shop_id from context |
| `GET /api/config/public` | Global UPI | Shop-scoped if X-Shop-Id provided |

#### Security
- shop_id derived from authorized context (NEVER from request body)
- Owner can only access their own shop's UPI
- Cross-shop access blocked (returns 403)
- Missing UPI returns "not configured" (NOT another shop's UPI)
- New field `upi_configured` indicates if shop has UPI set up

#### Migration Results
| Shop | UPI Status | Source |
|------|------------|--------|
| ABC Test Shop 1 | ✅ Configured | Migrated from global (phone match) |
| TEST Shop 6660 | ✅ Configured | Created via admin |

#### Global UPI Status
- **Preserved as backup** (not deleted)
- **NOT used as fallback** - shops without UPI return "not configured"

#### Files Changed
- `/app/backend/routers/config_router.py` - Shop-scoped UPI endpoints
- `/app/frontend/src/pages/AdminSettingsPage.jsx` - Uses shop context
- `/app/frontend/src/pages/ShopPage.jsx` - Sends X-Shop-Id for checkout

#### Test Results
- Shop context: 30/30 PASS
- Staff management: 6/6 PASS
- Cross-shop UPI isolation: PASS
- UPI admin access control: PASS

---

### ADMIN DASHBOARD DECOMMISSION + SLOTS FIX (September 2026) ✅

#### Summary
- Decommissioned legacy `/admin` dashboard route (now redirects to `/shop`)
- Fixed slots to use shop context in customer booking flow
- Shop-specific slots now take priority over global fallback

#### Route Changes
| Route | Before | After |
|-------|--------|-------|
| `/admin` | `AdminDashboard.jsx` | `Navigate to="/shop"` (redirect) |
| `/admin/*` | Functional pages | **UNCHANGED** - still accessible |
| `/shop` | `ShopDashboard.jsx` | **UNCHANGED** - primary owner landing |

#### Back Button Updates (10 pages)
All admin page back buttons now navigate to `/shop` instead of `/admin`:
- AdminUsersPage, AdminSettingsPage, AdminGalleryPage
- BusinessConfigPage, AdminPricingPage, AdminProductsPage
- StaffRequestsPage, ShopRequestsPage, AdminSlotPage, AdminAmcPage

#### SuperAdminDashboard
- Analytics Dashboard link changed from `/admin` to `/super-admin`

#### Slots Shop-Context Fix
| Change | Description |
|--------|-------------|
| BookServicePage.jsx | Now sends `X-Shop-Id` header when fetching slot settings |
| booking_router.py | Improved fallback logic - excludes shop-specific docs when getting global |
| Priority | Shop-specific slots ALWAYS take priority over global fallback |

#### AdminDashboard.jsx Status
- **Still exists in codebase** (not deleted)
- **Not accessible** via `/admin` route (redirects)
- **Can be safely deleted** in future cleanup phase
- No remaining imports/references block deletion

---

### SHOP CONFIG PHASE 1 (September 2026) ✅

#### Summary
- Fixed timezone permission: Super Admin only can modify shop timezone
- Created shop_config foundation for shop-specific operational settings
- Migrated shop-specific values from global app_config/business_config
- Updated consumers to use shop-specific settings

#### Timezone Permission Fix
| Change | Before | After |
|--------|--------|-------|
| PATCH timezone | Owner via `get_admin_shop_context` | Super Admin via `get_super_admin` |
| GET timezone | Owner | Owner (unchanged) |
| Endpoint | `/api/attendance/shop/timezone` | `/api/attendance/shop/{shop_id}/timezone` |

#### shop_config Collection (settings type: "shop_config")
| Field | Type | Description |
|-------|------|-------------|
| type | string | Always "shop_config" |
| shop_id | string | Shop UUID |
| tank_sizes | array | Available tank size options |
| min_product_order_value | number | Minimum product order amount |
| reschedule_restriction_enabled | boolean | Enable reschedule time limit |
| reschedule_restriction_hours | number | Hours before booking |
| faq_responses | object | Shop-specific AI/FAQ context |

#### APIs (shop_config_router.py)
| Endpoint | Method | Access | Purpose |
|----------|--------|--------|---------|
| `/api/shop-config/public` | GET | Public | Get public config (tank_sizes, min_order) |
| `/api/shop-config` | GET | Owner | Get full shop config |
| `/api/shop-config` | PUT | Owner | Update shop config |
| `/api/shop-config/tank-sizes` | PUT | Owner | Update tank sizes |
| `/api/shop-config/order-settings` | PUT | Owner | Update min order value |
| `/api/shop-config/reschedule-settings` | PUT | Owner | Update reschedule rules |
| `/api/shop-config/faq-responses` | PUT | Owner | Update FAQ responses |

#### Migration
- Created unique index: `shop_config_unique_idx` on (type, shop_id)
- Migrated 2 active shops from global config
- Preserved global app_config/business_config for fallback
- Migration log: `/app/mongodb_backup/phase1_migration_log.json`

#### Updated Consumers
| Consumer | Change |
|----------|--------|
| order_router.py | Uses `get_shop_min_order_value(shop_id)` |
| booking_router.py | Uses `get_shop_reschedule_settings(shop_id)` |
| chat_router.py | Uses `get_shop_faq_responses(shop_id)` |
| config_router.py | `/config/public` supports X-Shop-Id header |

#### Fallback Behavior
- If no shop_config exists, falls back to global app_config/business_config
- Gradual migration: consumers prefer shop_config, fallback to global

#### Tests
- Attendance tests: 21/21 PASS (including new timezone permission tests)
- Shop context tests: 30/30 PASS
- Staff management tests: 6/6 PASS

#### Files Changed
- `/app/backend/routers/attendance_router.py` - Timezone permission fix
- `/app/backend/routers/shop_config_router.py` - NEW
- `/app/backend/routers/order_router.py` - Uses shop min order
- `/app/backend/routers/booking_router.py` - Uses shop reschedule settings
- `/app/backend/routers/chat_router.py` - Uses shop FAQ responses
- `/app/backend/routers/config_router.py` - X-Shop-Id support
- `/app/backend/server.py` - Registered shop_config_router
- `/app/backend/tests/test_attendance.py` - Updated timezone tests
- `/app/backend/migrations/phase1_shop_config_migration.py` - NEW

---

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
