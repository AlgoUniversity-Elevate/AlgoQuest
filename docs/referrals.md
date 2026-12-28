# Referral Programme

The `referrals` app provides tracked referral links, signup attribution, basic abuse checks, and an idempotent reward ledger.

## How It Works

1. **Code & Link (`GET /api/referrals/me/`)**
   - Returns the authenticated user's unique 8-character referral code, tracked signup link (`/signup?ref=<CODE>`), referral stats, attributions, and reward ledger entries.
2. **Signup Attribution (`POST /api/auth/signup`)**
   - The frontend reads `?ref=<CODE>` from the URL on signup and forwards it as `referral_code` in the signup payload (the backend also accepts `?ref=` as a query parameter).
   - `attribute_referral` validates the code, blocks self-referrals (`self_referral`), and prevents duplicate attribution (`already_attributed`).
3. **Reward Crediting (`credit_referral_for_paid_enrollment`)**
   - Connected to `Enrollment` `post_save` in `referrals/apps.py`.
   - **Paid enrollments only:** Rewards are credited **only when `enrollment.amount > 0`** and `enrollment.status` is `'active'` or `'completed'`.
   - **OSS enroll path note:** The current OSS self-enrollment endpoint (`POST /api/enrollments/`) creates enrollments with `amount=0` (`status='active'`), so it does **not** trigger referral rewards. Paid enrollment flows (e.g., payment gateway webhooks or admin/order-backed enrollments with `amount > 0`) are required for a referral to convert and credit `RewardLedgerEntry`.
   - `RewardLedgerEntry` has a `OneToOneField` on `ReferralAttribution` and runs inside `transaction.atomic()` with `select_for_update()`, ensuring each referred user can credit their referrer at most once.
