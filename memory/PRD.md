# Aquaworld Nature Gallery — PRD

## Original Problem Statement
Build a simple, clean, mobile-first application for an aquarium service business, "Aquaworld Nature Gallery" (formerly AquaHobbyist), located in Hiranandani, Thane.

## User Personas
- **Customer**: Books aquarium services, shops for products, views gallery, manages AMC plans
- **Staff/Employee**: Assigned tasks, delivery, service notes (future)
- **Shop Admin**: Manages bookings, products, AMC plans, gallery, settings, pricing, slots, users
- **Super Admin**: Full access including user role management

## Core Architecture
- **Frontend**: React + Tailwind CSS + Shadcn UI, deployed on port 3000
- **Backend**: FastAPI + MongoDB (motor), deployed on port 8001
- **Auth**: JWT-based with roles[] array, admin identified by phone number 9221802706
- **AI**: OpenAI GPT-5.2 via emergentintegrations library

## V2.0 Architecture - Priority 1: Roles System (COMPLETED)

### Role Constants
- `customer` - Default for all users
- `employee` - Staff members (future dashboard)
- `shop_admin` - Shop management access
- `super_admin` - Full system access including role management

### Role Features Implemented
1. **User Schema**: Added `roles: []` array to users collection
2. **JWT Token**: Includes `roles` and `active_role` in payload
3. **Permission Middleware**: 
   - `get_current_user` - Any authenticated user
   - `get_admin_user` - Requires shop_admin or super_admin
   - `get_staff_user` - Requires employee, shop_admin, or super_admin
   - `get_super_admin` - Requires super_admin only
4. **Role Switcher UI**: Dropdown in header for users with multiple roles
5. **User Management Page**: Super admin can view all users and assign roles
6. **Backward Compatibility**: `is_admin` field still works

### New API Endpoints
- `GET /api/auth/roles` - Get user's roles and available dashboards
- `POST /api/auth/switch-role` - Switch active role, get new token
- `GET /api/admin/users` - List all users with roles (admin only)
- `PATCH /api/admin/users/{id}/roles` - Assign roles (super admin only)

## What's Been Implemented

### Authentication & Users
- Phone + name login, JWT tokens with roles
- Admin auto-detection by phone number
- Address management with mandatory validation for bookings
- Role-based access control
- Dynamic role switcher for multi-role users

### Booking System
- Service type (setup/maintenance) + tank size selection
- Date/time slot selection with calendar
- Slot locking to prevent double bookings
- Admin actions: Confirm, Reschedule, Cancel
- WebSocket real-time updates
- Post-booking shop prompt

### AMC (Annual Maintenance Contract)
- Admin creates AMC plans with any phone number
- Auto-links AMC to customer on first login
- Auto-generates visit bookings with configurable intervals

### Shop / Product Store
- Admin: CRUD products with image uploads, stock management
- Customer: Browse products, cart, checkout flow
- UPI payment flow (admin QR + manual verification)

### Gallery / Photos
- Admin: Upload photos with notes/descriptions
- Customer: Grid gallery with lazy loading

### AI Chat (Ask AI)
- OpenAI GPT-5.2 integration via emergentintegrations
- Daily usage limits, FAQ caching

## Backlog / Future Tasks

### Priority 2: Unified Order Engine (NEXT)
- Single `orders` collection for Services, Products, Combos
- Inventory automation (auto-reduce stock, restore on cancel)
- Product snapshots at order time
- Staff assignment

### Priority 3: Dynamic Configuration
- Move ALL hardcoded business logic to DB
- Add MongoDB indexes for performance
- Remove hardcoded values

### Priority 4: Backend Modularization
- Refactor server.py (~2600 lines) into /routers, /models, /services
- Keep all existing APIs unchanged

### Future (P2+)
- Staff Workflow & Dashboard
- Dashboard Redesigns with KPI cards
- Notification Engine
- AI Optimizations
- Multi-shop support
- Loyalty program
- WhatsApp automation
- Analytics dashboard
