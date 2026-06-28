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
│   └── NotificationBell.jsx    # Notifications popup
└── pages/
    ├── HomePage.jsx            # Customer Home
    ├── StaffDashboard.jsx      # Employee Dashboard
    ├── ShopDashboard.jsx       # Shop Admin Dashboard
    ├── SuperAdminDashboard.jsx # Super Admin Dashboard
    ├── BusinessConfigPage.jsx  # Config management
    └── AdminSettingsPage.jsx   # Settings with Social Links
```

## Backend Architecture
```
/app/backend/
├── server.py              # Main app (120 lines) - imports all routers
├── auth.py                # JWT and role-based auth
├── database.py            # MongoDB connection
├── websocket_manager.py   # WebSocket for real-time updates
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
    └── upload_router.py   # File uploads
```

---

## Key MongoDB Collections
- `users`: id, phone, name, roles[], associated_shop_id
- `bookings`: Legacy booking records with assigned_staff_id
- `orders`: V2 unified orders (service/product/combined)
- `product_orders`: Legacy product orders
- `products`: Product catalog with stock
- `services`: Service definitions with pricing
- `shops`: Registered shops
- `role_requests`: Role request submissions
- `notifications`: In-app notifications
- `business_config`: Dynamic configuration
- `settings`: type: social_links (whatsapp_number, whatsapp_link, instagram_link)

---

## Key API Endpoints

### Auth & Roles
- POST /api/auth/login
- GET /api/auth/me
- GET /api/auth/roles (returns dashboards with paths)
- POST /api/auth/switch-role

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

### Enhancements
- Notifications pagination
- Rejected role requests cleanup
- SuperAdminDashboard: fetch real shop count instead of hardcoded "1"
- ShopDashboard: create dedicated /api/shop/dashboard-summary to reduce N+1 calls

### New Features
- Multi-shop support framework
- Loyalty program integration
- WhatsApp API automation
- Advanced Analytics dashboard
- Push notifications

---

## Deployment
- Frontend: Port 3000 (React)
- Backend: Port 8001 (FastAPI)
- Database: MongoDB via MONGO_URL
- WebSocket: /ws/bookings for real-time updates
