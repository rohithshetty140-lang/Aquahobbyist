# Aquaworld Nature Gallery - Test Credentials

## Admin Account (Super Admin)
- **Phone**: 9221802706
- **Name**: Admin Test (or any name)
- **Roles**: customer, shop_admin, super_admin

## Customer Account
- **Phone**: Any 10-digit number (except 9221802706)
- **Name**: Any name
- **Roles**: customer

## Notes
- Login is phone-based with name
- Admin phone is configured in backend/.env as ADMIN_PHONE
- New users automatically get ["customer"] role
- Admin users get ["customer", "shop_admin", "super_admin"] roles
