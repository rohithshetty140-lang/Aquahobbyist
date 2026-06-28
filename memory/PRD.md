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

### Priority 3: Dynamic Configuration ✅ COMPLETED (December 2025)
- All hardcoded business logic moved to `business_config` MongoDB collection
- Tank sizes, time slots, product categories configurable via admin UI
- FAQ responses for AI chat editable by Super Admin
- Business info (name, tagline, location, contact) editable
- New frontend page: `/admin/business-config` with tabbed interface
- Accessible via Settings dropdown → Business Config

### Priority 4: Backend Modularization ✅ COMPLETED (December 2025)
- Server.py split from 3800+ lines into 13 modular router files
- Clean separation of concerns by domain
- All APIs maintained with exact same contracts
- Improved maintainability and testability

**Router Structure:**
```
/app/backend/
├── server.py              # Main app (120 lines) - imports all routers
├── auth.py                # JWT and role-based auth
├── database.py            # MongoDB connection, indexes, startup
├── websocket_manager.py   # WebSocket for real-time updates
├── models/
│   └── schemas.py         # All Pydantic models
├── services/
│   └── helpers.py         # Shared utility functions
└── routers/
    ├── auth_router.py     # Login, profile, role management
    ├── booking_router.py  # Bookings, availability, slots
    ├── order_router.py    # Orders, V2 unified orders, payments
    ├── shop_router.py     # Shops, role requests, notifications
    ├── product_router.py  # Products, categories
    ├── config_router.py   # Business config, app settings, UPI
    ├── review_router.py   # Reviews
    ├── chat_router.py     # AI chat
    ├── stats_router.py    # Admin stats, exports
    ├── gallery_router.py  # Photo gallery
    ├── service_router.py  # Services, extra charges
    ├── amc_router.py      # AMC plans
    └── upload_router.py   # File uploads
```

---

## Role Request & Approval Workflow ✅ COMPLETED
- Customers can request Shop Owner or Staff roles
- Shop Admin approves/rejects staff requests
- Super Admin approves/rejects shop registrations
- In-app notifications for all role-related actions

---

## Admin Dashboard UI ✅ COMPLETED
- Grouped navigation: Management, Business, Settings dropdowns
- Role-based visibility (Shop Admin vs Super Admin)
- Business Config accessible via Settings → Business Config

---

## Existing Features (Pre-V2)
- Booking System with slot management
- AMC (Annual Maintenance Contract) plans
- Product Store with cart/checkout
- Gallery/Photos management
- AI Chat with daily limits and FAQ caching

---

## Backlog / Future Tasks (P2+)

### Enhancements
- Notifications pagination
- Rejected role requests cleanup
- Staff Workflow Dashboard UI
- Dashboard Redesigns with KPI cards

### New Features
- Multi-shop support framework
- Loyalty program integration
- WhatsApp API automation
- Advanced Analytics dashboard
- Push notifications
- AI Optimizations (question cache improvements, usage tracking)

---

## Key MongoDB Collections
- `users`: id, phone, name, roles[], associated_shop_id
- `bookings`: Legacy booking records
- `orders`: V2 unified orders (service/product/combined)
- `product_orders`: Legacy product orders
- `products`: Product catalog
- `services`: Service definitions with pricing
- `shops`: Registered shops
- `role_requests`: Role request submissions
- `notifications`: In-app notifications
- `business_config`: Dynamic configuration (type: "business_config")
- `amc_plans`: Annual maintenance contracts
- `reviews`: Customer reviews
- `gallery`: Photo gallery items

---

## Key API Endpoints

### Auth
- POST /api/auth/login
- GET /api/auth/me
- PUT /api/auth/address
- GET /api/auth/roles
- POST /api/auth/switch-role

### Business Config
- GET /api/config/public (no auth)
- GET /api/admin/config/business
- PUT /api/admin/config/business/tank-sizes
- PUT /api/admin/config/business/time-slots
- PUT /api/admin/config/business/categories
- PUT /api/admin/config/business/faq (Super Admin)
- PUT /api/admin/config/business/info

### Orders
- POST /api/orders (legacy)
- POST /api/v2/orders (unified)
- GET /api/admin/orders
- GET /api/v2/admin/orders

### Role Requests
- POST /api/role-requests
- GET /api/role-requests/my
- GET /api/admin/role-requests/shop (Super Admin)
- GET /api/shop-owner/staff-requests
- PATCH /api/admin/role-requests/{id}
- PATCH /api/shop-owner/staff-requests/{id}

---

## Test Credentials
- **Admin Phone**: 9221802706
- **Admin Roles**: customer, shop_admin, super_admin
- See /app/memory/test_credentials.md for details

---

## Deployment
- Frontend: Port 3000 (React)
- Backend: Port 8001 (FastAPI)
- Database: MongoDB via MONGO_URL
- WebSocket: /ws/bookings for real-time updates
