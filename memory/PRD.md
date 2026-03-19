# Aquaworld Nature Gallery — PRD

## Original Problem Statement
Build a simple, clean, mobile-first application for an aquarium service business, "Aquaworld Nature Gallery" (formerly AquaHobbyist), located in Hiranandani, Thane.

## User Personas
- **Customer**: Books aquarium services, shops for products, views gallery, manages AMC plans
- **Admin (Business Owner)**: Manages bookings, products, AMC plans, gallery, settings, pricing, and slots

## Core Architecture
- **Frontend**: React + Tailwind CSS + Shadcn UI, deployed on port 3000
- **Backend**: FastAPI + MongoDB (motor), deployed on port 8001
- **Auth**: JWT-based, admin identified by phone number 9221802706
- **AI**: OpenAI GPT-5.2 via emergentintegrations library

## What's Been Implemented

### Authentication & Users
- Phone + name login, JWT tokens
- Admin auto-detection by phone number
- Address management with mandatory validation for bookings

### Booking System
- Service type (setup/maintenance) + tank size selection
- Date/time slot selection with calendar
- Slot locking to prevent double bookings
- Admin actions: Confirm, Reschedule, Cancel for both "requested" and "rescheduled" statuses
- WebSocket real-time updates
- Post-booking shop prompt ("Add products for this service")

### AMC (Annual Maintenance Contract)
- Admin creates AMC plans with any phone number (works even if customer hasn't registered)
- Auto-links AMC to customer on first login
- Auto-generates visit bookings with configurable intervals
- Admin can edit plan (name, status, notes) and manually complete visits
- Customer view in Book Service → AMC tab showing plan details, visits, schedule

### Shop / Product Store
- Admin: CRUD products with image uploads, stock management
- Customer: Browse products, cart, checkout flow
- "My Orders" toggle to view order history
- Min order value enforcement
- UPI payment flow (admin QR + manual verification)

### Product Orders
- Admin dashboard Orders tab with Confirm/Ship/Deliver/Cancel actions
- Payment verification (verify/reject) for UPI payments
- Customer order tracking with status badges

### Gallery / Photos
- Admin: Upload photos with notes/descriptions, edit/delete
- Customer: Grid gallery with lazy loading, skeleton loaders, lightbox view
- Homepage "Photos" section links to gallery

### AI Chat (Ask AI)
- OpenAI GPT-5.2 integration via emergentintegrations
- Daily usage limits, FAQ caching
- Chat history persistence

### Admin Features
- Dashboard with stats (bookings, pending, reviews, users)
- Responsive header with scrollable navigation buttons
- Export bookings to CSV
- Day-wise slot management
- Dynamic service pricing (setup/maintenance per tank size)
- Extra charges management
- Application settings (admin phone, AI config, reschedule restrictions, min order value)
- UPI payment settings (enable/disable, UPI ID, phone, QR code upload)
- Sticky save button in settings
- Gallery management

### Homepage
- 5 sections in order: Book Service, Shop, Ask AI, Set Address, Photos
- Each with colored icon and description
- Social links (WhatsApp, Instagram)
- Branding: "Aquaworld Nature Gallery • Professional Aquarium Service — Hiranandani, Thane"

## Database Collections
- users, bookings, reviews, services, blocked_slots, slot_locks, settings
- products, product_orders, amc_plans, gallery, ai_usage, chat_history

## Key API Endpoints
- Auth: POST /api/auth/login, GET /api/auth/me
- Bookings: POST /api/bookings, GET /api/my-bookings, PATCH /api/admin/bookings/{id}
- AMC: POST /api/admin/amc, GET /api/admin/amc, PUT /api/admin/amc/{id}, POST /api/admin/amc/{id}/complete-visit, GET /api/my-amc
- Products: GET /api/products, POST /api/admin/products
- Orders: POST /api/orders, GET /api/orders, GET /api/admin/orders
- Gallery: GET /api/gallery, POST /api/admin/gallery, PUT /api/admin/gallery/{id}, DELETE /api/admin/gallery/{id}
- Settings: GET /api/admin/config, PUT /api/admin/config, GET/PUT /api/admin/upi-settings
- WebSocket: /ws/bookings

## Backlog / Future Tasks
- P2: Refactor server.py (2200+ lines) into modular structure (/routers, /models, /services)
- P2: Fix placeholder social media links
- P3: Push notifications / SMS confirmations
- P3: Map/location pin integration for service addresses
- P3: Data retention policies
