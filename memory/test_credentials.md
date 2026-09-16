# Test Credentials for Matsya App

## PIN-Authenticated Users

### Test User 1 (for PIN testing)
- **Phone:** 9999000011
- **Name:** PIN Test User
- **PIN:** 5678
- **City:** Mumbai
- **Roles:** customer

### Admin User
- **Phone:** 9221802706
- **Name:** Admin
- **PIN:** Not set (uses legacy phone-only login)
- **Roles:** customer, shop_admin

## Legacy Phone-Only Users
These users can login without PIN using the old auth flow:
- Phone: 9221802706 (Admin)
- Phone: 8888777766

## Notes
- PIN is 4 digits only
- Lockout after 5 failed attempts (15 minutes)
- PIN reset available via `/api/auth/reset-pin`
