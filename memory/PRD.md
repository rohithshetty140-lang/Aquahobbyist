# Matsya - PRD

## Current Status: LOGIN FLOW CORRECTED
**Date:** December 2025  
**App Name:** Matsya (formerly Aquaworld Nature Gallery)

---

## Completed Implementation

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

### PHASE 1: Multi-Shop (COMPLETE)
- Customer can view connected shops
- Customer can select/change current shop
- Customer can browse and connect to new shops
- Shop context visible in header and profile
- Shop-specific data filtering ready
- Removed hardcoded "Aquaworld Nature Gallery / AQ001"

### PHASE 2: 4-Digit PIN Login (COMPLETE)  
- Phone → 4-digit PIN → Login flow
- PIN stored hashed (bcrypt)
- Rate limiting: 5 attempts max
- Account lockout: 15 minutes
- PIN reset functionality
- Legacy phone-only login preserved for existing users

### PHASE 3: Matsya Branding (COMPLETE)
- App name changed to "Matsya"
- LoginPage, HomePage, ProfilePage updated
- CommonHeader default title updated
- Page title updated
- Export filenames updated

---

## API Endpoints

### Multi-Shop (shop_router.py)
- `GET /api/customer/shops` - Get customer's connected shops
- `POST /api/customer/shops/connect` - Connect to a shop
- `POST /api/customer/shops/disconnect` - Disconnect from shop
- `POST /api/customer/shops/switch` - Switch current shop
- `GET /api/customer/current-shop` - Get current shop context

### PIN Authentication (auth_pin_router.py)
- `POST /api/auth/register` - Register with PIN
- `POST /api/auth/login/pin` - Login with PIN
- `POST /api/auth/reset-pin` - Reset PIN
- `GET /api/auth/check-phone/{phone}` - Check registration status

---

## Core Architecture
- **Frontend**: React + Tailwind CSS + Shadcn UI, deployed on port 3000
- **Backend**: FastAPI + MongoDB (motor), deployed on port 8001
- **Auth**: JWT-based with PIN authentication
- **Database**: MongoDB (PostgreSQL migration paused)

---

## Test Credentials
- **Test User**: Phone 9999000011, PIN 5678
- **Admin**: Phone 9221802706 (no PIN, legacy login)

---

## Backlog / Future Tasks

### NOT TO BE STARTED:
- PostgreSQL migration (explicitly paused)
- OTP/SMS integration
- Razorpay payment integration
- FCM push notifications
- AI features

### Potential Improvements:
- Forgot PIN with OTP verification
- Tank photo management
- Shop search and discovery
- Order tracking improvements
