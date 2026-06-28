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

## V2.0 Architecture - Priority 1: Roles System (COMPLETED)

### Role Constants
- `customer` - Default for all users
- `employee` - Staff members
- `shop_admin` - Shop management access
- `super_admin` - Full system access including role management

### Features Implemented
1. **User Schema**: Added `roles: []` array to users collection
2. **JWT Token**: Includes `roles` and `active_role` in payload
3. **Permission Middleware**: get_current_user, get_admin_user, get_staff_user, get_super_admin
4. **Role Switcher UI**: Dropdown in header for users with multiple roles
5. **User Management Page**: Super admin can view all users and assign roles
6. **Backward Compatibility**: `is_admin` field still works

---

## V2.0 Architecture - Priority 2: Unified Order Engine (COMPLETED)

### Order Types
- `service` - Service-only order (booking)
- `product` - Product-only order
- `combined` - Service + Products in one order

### Order Lifecycle
`requested` → `confirmed` → `in_progress` → `completed`
`cancelled` (requires cancellation_reason, restores inventory)

### Features Implemented
1. **Unified `orders` Collection**: Single collection for all order types
2. **Inventory Automation**: Stock reserved on confirm, restored on cancel, atomic operations
3. **Product Snapshots**: Immutable record at order time
4. **Staff Assignment**: service_staff_id, delivery_staff_id
5. **Slot Double-Booking Prevention**: Checks both legacy bookings and V2 orders

---

## Role Request & Approval Workflow (COMPLETED)

### New Collections
- **`role_requests`**: Stores role request submissions with status (pending/approved/rejected)
- **`shops`**: Stores registered businesses with owner_id, status
- **`notifications`**: In-app notifications for users

### Customer Profile - Request New Role
- **Shop Owner Request**: Submit business details (name, address, phone, GST) → Super Admin review
- **Staff Request**: Search and select shop → Shop Owner review

### Shop Owner Dashboard
- **Staff Requests page** (`/admin/staff-requests`): View pending requests, approve/reject with remarks

### Super Admin Dashboard
- **Shop Requests page** (`/admin/shop-requests`): View business registrations, approve/reject
- On approval: shop status → active, user gets `shop_admin` role, linked to shop

### Notifications
- In-app notification bell in header
- Notifications sent on:
  - Request approval/rejection
  - New staff request (to shop owner)
  - New shop registration (to super admins)

### New API Endpoints
- `GET /api/shops` - List active shops
- `GET /api/shops/search?q=` - Search shops by name
- `POST /api/role-requests` - Create role request
- `GET /api/role-requests/my` - User's requests
- `GET /api/admin/role-requests/shop` - Shop_admin requests (Super Admin)
- `GET /api/shop-owner/staff-requests` - Staff requests for shop owner
- `PATCH /api/admin/role-requests/{id}` - Review shop request (Super Admin)
- `PATCH /api/shop-owner/staff-requests/{id}` - Review staff request
- `GET /api/notifications` - User's notifications
- `GET /api/notifications/unread-count` - Unread count
- `PATCH /api/notifications/{id}/read` - Mark read
- `POST /api/notifications/mark-all-read` - Mark all read

### New Frontend Pages
- `/profile` - User profile with role request section
- `/admin/staff-requests` - Staff requests management
- `/admin/shop-requests` - Shop registrations (Super Admin)

---

## Existing Features (Pre-V2)

### Booking System
- Service type + tank size selection
- Date/time slot selection with calendar
- Slot locking, Admin actions, WebSocket real-time updates

### AMC (Annual Maintenance Contract)
- Admin creates AMC plans, auto-links to customer on login

### Shop / Product Store
- Admin CRUD products, Customer cart/checkout, UPI payment flow

### Gallery / Photos
- Admin upload, Customer grid gallery

### AI Chat (Ask AI)
- OpenAI GPT-5.2 integration, daily limits, FAQ caching

---

## Backlog / Future Tasks

### Priority 3: Dynamic Configuration (NEXT)
- Move ALL hardcoded business logic to DB
- Remove hardcoded values

### Priority 4: Backend Modularization
- Refactor server.py (~3400 lines) into /routers, /models, /services
- Keep all existing APIs unchanged

### Future (P2+)
- Staff Workflow Dashboard UI
- Dashboard Redesigns with KPI cards
- Notification Engine (push notifications)
- AI Optimizations
- Multi-shop support
- Loyalty program
- WhatsApp automation
- Analytics dashboard

---

## Admin Dashboard UI (COMPLETED)

### Grouped Navigation
Admin Dashboard buttons are now grouped into 3 dropdown menus:
- **Management**: Products, AMC Plans, Staff Requests, All Users
- **Business**: Pricing, Slots, Gallery
- **Settings**: Shop Settings + Super Admin section (Shop Registrations)

### Role-Based Settings Page
- **Shop Admin sees**: Reschedule Restriction, Shop Settings (min order), UPI Payment Settings
- **Super Admin sees** (additional): Admin Access (phone config), AI Assistant Settings (enable/limit)
- Super Admin only sections marked with purple styling and "Super Admin Only" badges

---

## MongoDB Indexes
- Users: phone, roles, id, associated_shop_id
- Bookings: user_id, status, date, date+time_slot
- Orders: user_id, status, order_type, created_at, staff assignments
- Products: id, is_active, category
- AMC Plans: customer_phone, customer_id, status
- Shops: id, owner_id, status, name (text)
- Role Requests: user_id, status, requested_role, target_shop_id
- Notifications: user_id, read, created_at
