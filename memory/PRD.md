# AquaHobbyist - Product Requirements Document

## Original Problem Statement
Build a mobile-first aquarium service booking app for "AquaHobbyist" in Thane with:
- Two roles: User (Customer) and Admin (Business Owner)
- User features: Login, Book Service, Ask AI, Set Address, Shop
- Admin features: Manage bookings, reviews, services, pricing, slots, products, app settings
- Real-time booking updates with WebSocket
- No double bookings (slot locking mechanism)
- No hardcoding - all admin-controlled

## User Personas
1. **Customer** - Aquarium hobbyist needing setup/maintenance services or products
2. **Admin (Business Owner)** - Phone configurable from Admin Settings

## Core Requirements (Static)
- JWT-based authentication with phone number
- Service booking with date/time selection and slot locking
- AI fish care assistant (OpenAI GPT-5.2) - admin-controlled limits
- Review system with admin approval
- Mobile-first responsive design
- Dynamic service pricing by admin
- Admin-controlled slot availability (day-wise)
- Product store with in-app ordering

## What's Been Implemented

### Phase 1 - MVP (Jan 15, 2026)
- ✅ User login (name/phone/city) with underwater background
- ✅ Home page with 4 options + social media links
- ✅ Book Service wizard (3-step)
- ✅ Ask AI chat interface with FAQ and admin-controlled limits
- ✅ Review system tied to completed bookings
- ✅ Admin dashboard (stats, booking/review management)

### Phase 2 - My Bookings & Address (Jan 15, 2026)
- ✅ My Bookings section with upcoming/past separation
- ✅ User reschedule and cancel functionality
- ✅ User address management page (mandatory for booking)
- ✅ Address auto-applied to bookings

### Phase 3 - Admin Controls (Jan 16, 2026)
- ✅ Day-wise slot management
- ✅ Admin-controlled AI limits (enable/disable, daily limit)
- ✅ Admin-controlled reschedule restrictions (12/24/48/72h)
- ✅ Admin phone configurable from settings
- ✅ Export to Excel feature

### Phase 4 - Real-Time & Shop (Jan 18, 2026)
- ✅ WebSocket for real-time booking updates
- ✅ Auto-refresh every 10 seconds
- ✅ Manual refresh buttons
- ✅ Slot locking mechanism (no double bookings)
- ✅ Product store with admin management
- ✅ Image upload for products (camera/gallery)
- ✅ In-app product ordering (no WhatsApp)
- ✅ Minimum order value for product-only orders
- ✅ Combined service + product checkout

## Key Technical Concepts
- **Frontend:** React, React Router, Tailwind CSS, Shadcn UI, axios, WebSocket
- **Backend:** FastAPI, MongoDB (with motor), Pydantic, JWT, WebSocket
- **Real-time:** WebSocket connection manager for broadcast
- **Slot Locking:** MongoDB atomic operations with slot_locks collection
- **Integrations:** OpenAI GPT-5.2 via Emergent LLM Key

## Database Collections
- `users` - User accounts with address
- `bookings` - Service bookings
- `reviews` - Customer reviews
- `services` - Service definitions with pricing
- `extra_charges` - Optional add-ons
- `settings` - App settings (slots, social, config)
- `slot_locks` - Atomic slot locks to prevent double booking
- `products` - Product inventory
- `product_orders` - Product orders
- `chat_history` - AI conversation logs
- `ai_usage` - Daily AI usage tracking

## Key Endpoints
- `/api/auth/login` - User login
- `/api/bookings` - User bookings CRUD
- `/api/admin/bookings` - Admin booking management
- `/api/admin/slots` - Day-wise slot settings
- `/api/admin/config` - App configuration
- `/api/admin/products` - Product management
- `/api/orders` - Product orders
- `/api/upload/image` - Image upload
- `/ws/bookings` - WebSocket for real-time updates

## Admin Configurable Settings
- Admin phone number
- AI enabled/disabled
- AI daily question limit (0 = unlimited)
- Reschedule restriction enabled/disabled
- Reschedule restriction hours (12/24/48/72)
- Minimum product order value

## Prioritized Backlog

### P1 (High)
- Push/SMS notifications for booking status changes
- Email confirmations for bookings

### P2 (Medium)
- Data retention policies
- Map/location integration for addresses
- Order tracking for products

## Next Tasks
1. Add notification system for booking/order updates
2. Add email confirmation flow
3. Implement data retention policies

