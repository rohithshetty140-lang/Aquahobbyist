# AquaHobbyist - Product Requirements Document

## Original Problem Statement
Build a mobile-first aquarium service booking app for Thane with:
- Two roles: User (Customer) and Admin
- User features: Login, Book Service, Ask AI, Give Review
- Admin features: Manage bookings and reviews
- Calm, minimal UI with aquatic color palette

## User Personas
1. **Customer** - Aquarium hobbyist needing setup/maintenance services
2. **Admin (Business Owner)** - Manages bookings and reviews (phone: 9999999999)

## Core Requirements (Static)
- JWT-based authentication with phone number
- Service booking with date/time selection
- AI fish care assistant (OpenAI GPT-5.2)
- Review system with admin approval
- Mobile-first responsive design

## What's Been Implemented (Jan 15, 2026)
### Phase 1 - MVP
- ✅ User login (name/phone/city)
- ✅ Home page with 3 options
- ✅ Book Service wizard (3-step)
- ✅ Ask AI chat interface
- ✅ Give Review with star rating
- ✅ Admin dashboard (stats, booking/review management)

### Phase 2 - My Bookings (Jan 15, 2026)
- ✅ My Bookings section in Book Service page
- ✅ Upcoming/Past bookings separation
- ✅ User reschedule functionality
- ✅ User cancel functionality
- ✅ Status badges and booking details display

## Prioritized Backlog
### P0 (Critical)
- None remaining

### P1 (High)
- Push/SMS notifications for booking status changes
- Email confirmations for bookings

### P2 (Medium)
- Booking history export
- Admin availability management
- Service pricing configuration

## Architecture
- **Backend**: FastAPI + MongoDB + JWT Auth
- **Frontend**: React + Tailwind + Shadcn UI
- **AI**: OpenAI GPT-5.2 via Emergent LLM Key
- **Fonts**: Outfit (headings) + DM Sans (body)

## Next Tasks
1. Add notification system for booking updates
2. Add email confirmation flow
