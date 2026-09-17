# PIN authentication regression plan
Use existing custom JWT/PIN integration, not email/cookie endpoints from generic playbook examples.
- Confirm Mongo unique phone and TTL rate-limit indexes. Never print secret hashes.
- Register new test phone with distinct real test name, exact four digits and BOTH recovery answers. Blank names, missing questions, invalid PIN length and duplicate registration must fail.
- Returning login requires only phone/PIN and returns that account's own name; no name or secret answers from check-phone.
- Four incorrect attempts lock the account for 15 minutes. Test only isolated QA users. Separate recovery counter also locks after four errors.
- Wrong answer cannot reset. Normalized case/whitespace answers can reset, old PIN fails and new PIN works. Old JWT fails on /auth/me and privileged dependencies after reset.
- No unauthenticated direct reset or old /auth/login bypass. Existing registered users cannot be claimed by /register; legacy recovery setup requires successful PIN/session and current PIN.
- Existing real user recovery answers must NOT be set to test values. Existing super-admin PIN is user-provided in test_credentials.md. No blanket hash resets.
- UI desktop1920x800 and mobile390x844; new name, PIN, confirm, questions; returning login; forgot PIN. No hardcoded name/number or exposed hashes. API validation errors render as text.