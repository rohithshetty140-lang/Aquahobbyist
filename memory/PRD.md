# AquaHobbyist - Product Requirements Document

## Original Problem Statement
Build a mobile-first aquarium service booking app for "AquaHobbyist" in Thane with:
- Two roles: User (Customer) and Admin (Business Owner)
- User features: Login, Book Service, Ask AI, Set Address for Service
- Admin features: Manage bookings, reviews, services & pricing, slot availability
- Calm, minimal UI with aquatic color palette
- No in-app payments, no product selling, no vendor dashboards

## User Personas
1. **Customer** - Aquarium hobbyist needing setup/maintenance services
2. **Admin (Business Owner)** - Manages bookings, reviews, pricing, and availability (phone: 9221802706)

## Core Requirements (Static)
- JWT-based authentication with phone number
- Service booking with date/time selection
- AI fish care assistant (OpenAI GPT-5.2) - limited to 3 questions/day
- Review system with admin approval
- Mobile-first responsive design
- Dynamic service pricing by admin
- Admin-controlled slot availability

## What's Been Implemented

### Phase 1 - MVP (Jan 15, 2026)
- ✅ User login (name/phone/city) with underwater background
- ✅ Home page with 3 options + social media links
- ✅ Book Service wizard (3-step)
- ✅ Ask AI chat interface with FAQ and daily limits
- ✅ Review system tied to completed bookings
- ✅ Admin dashboard (stats, booking/review management)

### Phase 2 - My Bookings & Address (Jan 15, 2026)
- ✅ My Bookings section with upcoming/past separation
- ✅ User reschedule and cancel functionality
- ✅ User address management page
- ✅ Address auto-applied to bookings

### Phase 3 - Admin Dynamic Pricing (Jan 15, 2026)
- ✅ Admin can create/edit/delete services
- ✅ Dynamic pricing based on tank size
- ✅ Optional extra charges

### Phase 4 - Slot Management & Export (Jan 16, 2026)
- ✅ Admin can set working days (Monday-Sunday)
- ✅ Admin can define time slots per day
- ✅ Admin can block specific dates (holidays, etc.)
- ✅ Customer calendar respects admin availability in real-time
- ✅ Export to Excel (CSV) for booking data

## Prioritized Backlog

### P0 (Critical)
- None remaining

### P1 (High)
- Push/SMS notifications for booking status changes
- Email confirmations for bookings

### P2 (Medium)
- Data retention policies (auto-delete AI chat history, archive old bookings)
- User data export/delete for compliance
- Map/location integration for service addresses
- Prevent booking without saved address

## Architecture
- **Backend**: FastAPI + MongoDB + JWT Auth
- **Frontend**: React + Tailwind + Shadcn UI
- **AI**: OpenAI GPT-5.2 via Emergent LLM Key
- **Fonts**: Outfit (headings) + DM Sans (body)

## Key Endpoints
- `/api/auth/login` - User login
- `/api/bookings` - User bookings CRUD
- `/api/admin/bookings` - Admin booking management
- `/api/admin/services` - Admin service pricing
- `/api/admin/slots` - Admin slot settings
- `/api/slot-settings` - Public slot settings for calendar
- `/api/availability` - Get available slots for a date
- `/api/admin/export/bookings` - Export bookings to CSV
- `/api/chat` - AI chat with daily limits

## Database Collections
- `users` - User accounts with address
- `bookings` - Service bookings
- `reviews` - Customer reviews
- `services` - Service definitions with pricing
- `extra_charges` - Optional add-ons
- `settings` - App settings (slots, social links)
- `chat_history` - AI conversation logs
- `ai_usage` - Daily AI usage tracking

## Next Tasks
1. Add notification system for booking updates
2. Add email confirmation flow
3. Implement data retention policies
