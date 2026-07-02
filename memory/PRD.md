# Aquaworld Nature Gallery — PRD

## Original Problem Statement
Build a simple, clean, mobile-first application for an aquarium service business, "Aquaworld Nature Gallery" (formerly AquaHobbyist), located in Hiranandani, Thane.

## User Personas
- **Customer**: Books aquarium services, shops for products, views gallery, manages AMC plans
- **Staff/Employee**: Assigned tasks, delivery, service notes
- **Shop Admin**: Manages bookings, products, AMC plans, gallery, shop settings (reschedule, min order, UPI)
- **Super Admin**: Full platform access including role management, shop approvals, AI control, admin access settings

## Core Architecture
- **Frontend**: React + Tailwind CSS + Shadcn UI, deployed on port 3000
- **Backend**: FastAPI + MongoDB (motor), deployed on port 8001
- **Auth**: JWT-based with roles[] array, admin identified by phone number 9221802706
- **AI**: OpenAI GPT-5.2 via emergentintegrations library

---

## V2.0 Architecture - COMPLETED

### Priority 1: Roles System ✅ COMPLETED
- `roles: []` array in users collection (customer, employee, shop_admin, super_admin)
- Dynamic role switcher in header
- JWT tokens include roles and active_role
- Super Admin user management with role assignment
- Backward compatibility with is_admin field

### Priority 2: Unified Order Engine ✅ COMPLETED
- Unified `orders` collection for services, products, and combined orders
- Atomic inventory management (reserve on confirm, restore on cancel)
- Product snapshots at order time
- Staff assignment (service_staff_id, delivery_staff_id)
- Legacy API wrappers maintained for /api/bookings and /api/product_orders

### Priority 3: Dynamic Configuration ✅ COMPLETED
- All hardcoded business logic moved to `business_config` MongoDB collection
- Tank sizes, time slots, product categories configurable via admin UI
- FAQ responses for AI chat editable by Super Admin
- Business info (name, tagline, location, contact) editable
- Frontend page: `/admin/business-config` with tabbed interface

### Priority 4: Backend Modularization ✅ COMPLETED
- Server.py split from 3800+ lines into 13 modular router files
- Clean separation of concerns by domain
- All APIs maintained with exact same contracts

### Priority 5: Role-Based UX & Dashboard Experience ✅ COMPLETED (December 2025)
- **Role-Based Landing**: When active role changes, home page switches:
  - Customer → Customer Home (`/customer`)
  - Employee → Staff Dashboard (`/staff`)
  - Shop Admin → Shop Dashboard (`/shop`)
  - Super Admin → Super Admin Dashboard (`/super-admin`)
- **Role-Specific Navigation**:
  - **Customer**: Book Service, Shop, Gallery, AI, My Orders, My AMC, Profile
  - **Employee**: Assigned Jobs, AMC Visits, Deliveries, Customers, Dashboard
  - **Shop Admin**: Dashboard, Orders, Bookings, Products, Inventory, AMC, Gallery, Users, Staff Requests, Settings
  - **Super Admin**: Dashboard, Shops, Shop Requests, Global Users, Analytics, System Settings
- **Common Header**: Role Switcher, Notification Bell, Profile, Settings (role-based)
- **Settings Cleanup**: Social Links moved from Slots to Shop Settings

### Priority 6: Customer Experience Redesign ✅ COMPLETED & FROZEN (July 2026)
- **CustomerHome Redesign**:
  - Auto-sliding gallery carousel with swipe and pause-on-touch
  - Compact My Activities (max 3, priority-based: Running Booking > Upcoming > AMC > Delivery)
  - Recent Orders section with "Browse Products" CTA
  - Compact Connect With Shop (WhatsApp + Instagram in one row)
  - AI Assistant inline section (not floating)
  - Bottom Nav: Home, Shop, Book, Profile
  - Logout icon in header
- **Shop Page Redesign**:
  - Search bar + Cart + Order History icons in header
  - Shop by Category grid with icons
  - Top Products grid with search filter
  - Minimum order validation with dynamic message
  - Checkout blocked when cart < minimum order value
  - Cart Sheet with proper z-index above BottomNav ✅ TESTED
- **Order History** (`/store/orders`):
  - Filters: All, Active, Delivered, Cancelled
  - Compact order cards with tracking progress
  - Order detail dialog with cancellation option
- **Activity History** (`/activity-history`):
  - Filters: All, Bookings, AMC, Deliveries, Completed, Cancelled
  - Unified view of all customer activities
- **Profile Page Updates**:
  - My Orders REMOVED (Order History now in Shop)
  - Profile card shows Shop Name + Shop ID
  - My Tanks with photo upload to backend
  - My Addresses, Request New Role, Help & Support, Logout
- **Navigation Fixes**:
  - All back buttons use navigate(-1) for proper history
  - No duplicate My Orders buttons

### Priority 7: Unified Work Assignment Engine 🚧 IN PROGRESS (July 2026)

#### Phase A: Backend Core ✅ COMPLETED
The Work Assignment Engine provides a unified operational workflow for managing all customer activities.

**New Collections:**
- `work_items` - Central work unit referencing bookings, orders, AMC visits
- `staff_availability` - Staff status, workload, leave tracking
- `merge_suggestions` - Suggested work item merges for same customer

**Work Item Model:**
```
{
  id, customer_id, customer_name, customer_phone, customer_address, customer_area,
  shop_id,
  booking_ids: [],      // References only - no data duplication
  order_ids: [],        // References only
  amc_visit_ids: [],    // References only
  staff_assignments: [{staff_id, staff_name, role, status, assigned_at}],
  schedule_date, time_slot, priority (low/normal/high/urgent),
  status (created → pending_assignment → assigned → confirmed → in_progress → completed → review_pending → closed),
  completion_photos: [], completion_notes, review_status, review_rating,
  created_at, updated_at
}
```

**Status Flow:**
```
Created → Pending Assignment → Assigned → Confirmed → In Progress → Completed → Review Pending → Closed
                                  ↓
                              Cancelled
```

**Key Features Implemented:**
1. **Work Item CRUD** - Create, list, update with status validation
2. **Merge Logic** - Auto-suggest merge for same customer within configurable window (default 3 days)
3. **Split Logic** - Split tasks from one work item into a new one
4. **Staff Availability Engine** - Track free/busy/fully_occupied/on_leave status
5. **Smart Staff Recommendations** - Score based on availability, workload, customer history, location
6. **Multi-Staff Assignment** - Assign multiple staff with different roles (service, delivery)
7. **Daily Planner** - Group work items by area/location for route planning
8. **Staff Dashboard APIs** - Get assigned work, start/complete work, view performance

**New API Endpoints:**
```
# Work Items
POST   /api/work-items                    # Create work item
GET    /api/work-items                    # List with filters
GET    /api/work-items/merge-suggestions  # Get merge suggestions
GET    /api/work-items/{id}               # Get with task hydration
PATCH  /api/work-items/{id}               # Update
PATCH  /api/work-items/{id}/status        # Update status
POST   /api/work-items/merge              # Execute merge
POST   /api/work-items/{id}/split         # Split tasks

# Staff Assignment
GET    /api/work-items/{id}/staff-recommendations  # Smart recommendations
POST   /api/work-items/{id}/assign                 # Assign staff
DELETE /api/work-items/{id}/assign/{staff_id}      # Remove staff

# Staff Availability
GET    /api/staff/availability                    # All staff status
GET    /api/staff/{id}/availability               # Single staff
PATCH  /api/staff/{id}/availability               # Update (leave, max jobs)
GET    /api/staff/{id}/performance                # Performance metrics

# Daily Planner
GET    /api/daily-planner?date=YYYY-MM-DD         # Grouped by area

# Staff Dashboard
GET    /api/staff/my-work                         # Assigned work items
GET    /api/staff/my-work/{id}                    # Detail view
PATCH  /api/staff/my-work/{id}/start              # Start work
PATCH  /api/staff/my-work/{id}/complete           # Complete work
GET    /api/staff/my-availability                 # My availability
GET    /api/staff/my-performance                  # My performance

# Configuration
GET    /api/work-config                           # Engine config
PUT    /api/work-config                           # Update config
```

**Backend Files Created:**
- `/app/backend/models/work_item.py` - Pydantic models and status transitions
- `/app/backend/services/work_assignment_engine.py` - Core business logic
- `/app/backend/services/staff_availability_engine.py` - Staff management
- `/app/backend/routers/work_item_router.py` - API endpoints

#### Phase B: Shop Dashboard Redesign 🔜 NEXT
- Replace separate booking/order thinking with Work Items
- Today's Work Queue with status filters
- Daily Planner with area grouping
- Staff assignment UI with recommendations
- Pending Reviews section

#### Phase C: Staff Dashboard Redesign 🔜 UPCOMING
- Unified work cards instead of separate bookings/orders
- Customer context view (tank, history, notes)
- Completion workflow with photo upload

#### Phase D: Review & Polish 🔜 FUTURE
- Review workflow automation
- Performance metrics visualization
- Testing all flows

---

## Frontend Architecture
```
/app/frontend/src/
├── App.js                      # Routes with role-based landing
├── context/
│   └── AuthContext.jsx         # Auth + role management
├── components/
│   ├── CommonHeader.jsx        # Shared header for all dashboards
│   ├── RoleSwitcher.jsx        # Role switching dropdown
│   ├── NotificationBell.jsx    # Notifications popup
│   └── customer/               # Customer module components
│       ├── BottomNav.jsx       # Home, Shop, Book, Profile
│       ├── MyActivities.jsx    # Active activities (max 3)
│       ├── RecentOrders.jsx    # Last 2 orders
│       ├── ShopGalleryCarousel.jsx # Auto-sliding gallery
│       ├── AIAssistantPill.jsx # AI section (inline)
│       └── ConnectWithShop.jsx # WhatsApp + Instagram
└── pages/
    ├── CustomerHome.jsx        # Customer Home (redesigned)
    ├── CustomerProfilePage.jsx # Profile with tanks, addresses
    ├── ShopPage.jsx            # Shop with categories, cart
    ├── OrderHistoryPage.jsx    # /store/orders
    ├── ActivityHistoryPage.jsx # /activity-history
    ├── StaffDashboard.jsx      # Employee Dashboard
    ├── ShopDashboard.jsx       # Shop Admin Dashboard
    ├── SuperAdminDashboard.jsx # Super Admin Dashboard
    ├── BusinessConfigPage.jsx  # Config management
    └── AdminSettingsPage.jsx   # Settings with Social Links
```

## Backend Architecture
```
/app/backend/
├── server.py              # Main app - imports all routers
├── auth.py                # JWT and role-based auth
├── database.py            # MongoDB connection + indexes
├── websocket_manager.py   # WebSocket for real-time updates
├── models/
│   ├── schemas.py         # Pydantic models for existing features
│   └── work_item.py       # Work Item models and status transitions
├── services/
│   ├── helpers.py         # Shared helpers (slots, pricing)
│   ├── work_assignment_engine.py   # Work Item business logic
│   └── staff_availability_engine.py # Staff management
└── routers/
    ├── auth_router.py     # Login, profile, role management
    ├── booking_router.py  # Bookings, availability, staff assignments
    ├── order_router.py    # Orders, V2 unified orders, payments
    ├── shop_router.py     # Shops, role requests, notifications
    ├── product_router.py  # Products, categories
    ├── config_router.py   # Business config, social links, UPI
    ├── review_router.py   # Reviews
    ├── chat_router.py     # AI chat
    ├── stats_router.py    # Admin stats, exports
    ├── gallery_router.py  # Photo gallery
    ├── service_router.py  # Services, extra charges
    ├── amc_router.py      # AMC plans
    ├── upload_router.py   # File uploads
    └── work_item_router.py # Work Assignment Engine APIs
```

---

## Key MongoDB Collections
- `users`: id, phone, name, roles[], associated_shop_id
- `user_tanks`: user_id, name, size, fish, plants, filter, lights, notes, image_url (max 10 per user)
- `bookings`: Legacy booking records with assigned_staff_id
- `orders`: V2 unified orders (service/product/combined)
- `product_orders`: Legacy product orders
- `products`: Product catalog with stock
- `services`: Service definitions with pricing
- `shops`: Registered shops
- `role_requests`: Role request submissions
- `notifications`: In-app notifications
- `business_config`: Dynamic configuration (min_product_order_value, etc.)
- `settings`: type: social_links, work_config, app_config
- `work_items`: Unified work units (Priority 7) - references bookings, orders, AMC visits
- `staff_availability`: Staff status, workload, leave tracking
- `merge_suggestions`: Suggested work item merges

---

## Key API Endpoints

### Auth & Roles
- POST /api/auth/login
- GET /api/auth/me
- GET /api/auth/roles (returns dashboards with paths)
- POST /api/auth/switch-role

### My Tanks (Customer)
- GET /api/auth/tanks - Get user's tanks (max 10)
- POST /api/auth/tanks - Add tank with photo
- PUT /api/auth/tanks/{tank_id} - Update tank
- DELETE /api/auth/tanks/{tank_id} - Delete tank
- GET /api/admin/user/{user_id}/tanks - Admin view of user's tanks

### Dashboard-Specific
- GET /api/staff/assigned-bookings (Employee)
- GET /api/v2/staff/orders (Employee)
- GET /api/admin/stats (Shop/Super Admin)
- GET /api/admin/role-requests/shop (Super Admin)

### Social Links
- GET /api/settings/social (supports whatsapp_number, whatsapp_link, instagram_link)
- PUT /api/admin/settings/social

---

## Test Credentials
- **Admin Phone**: 9221802706
- **Admin Roles**: customer, shop_admin, super_admin
- See /app/memory/test_credentials.md for details

---

## Backlog / Future Tasks (P2+)

### Phase 2 - Dashboard Redesigns (Next Priority)
- Redesign Shop Admin Dashboard
- Redesign Staff Dashboard
- Redesign Super Admin Dashboard

### Enhancements
- Notifications pagination
- Rejected role requests cleanup
- SuperAdminDashboard: fetch real shop count instead of hardcoded "1"
- ShopDashboard: create dedicated /api/shop/dashboard-summary to reduce N+1 calls
- MyActivities/ActivityHistoryPage: share API calls via react-query or shared hook
- ShopPage: extract cart/checkout dialogs into separate components (921 lines)

### New Features
- Multi-shop support framework
- Loyalty program integration
- WhatsApp API automation
- Advanced Analytics dashboard
- Push notifications
- Gallery full-screen viewer with video support
- Gallery management with categories, expiry, priority

---

## Deployment
- Frontend: Port 3000 (React)
- Backend: Port 8001 (FastAPI)
- Database: MongoDB via MONGO_URL
- WebSocket: /ws/bookings for real-time updates
