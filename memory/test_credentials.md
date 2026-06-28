# Aquaworld Nature Gallery - Test Credentials

## Admin Account (Super Admin)
- **Phone**: 9221802706
- **Name**: Admin Test (or any name)
- **Roles**: customer, shop_admin, super_admin

## Customer Account (for testing role requests)
- **Phone**: 9876543210 (or any 10-digit number except 9221802706)
- **Name**: Any name
- **Roles**: customer (initially)

## Notes
- Login is phone-based with name (no password)
- Admin phone is configured in backend/.env as ADMIN_PHONE
- New users automatically get ["customer"] role
- Admin users get ["customer", "shop_admin", "super_admin"] roles
- To test staff request flow:
  1. Login as customer (any non-admin phone)
  2. Go to Profile → Request Shop Owner
  3. Login as admin, go to Admin → Shops → Approve
  4. New shop owner can now receive staff requests
