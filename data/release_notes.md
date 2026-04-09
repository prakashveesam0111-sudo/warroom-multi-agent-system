# Smart Checkout v2.0 — Release Notes

**Release Date:** April 1, 2026  
**Rollout:** 100% of users (global)  
**Platform:** Web, iOS, Android

## What's New

- **One-tap reorder:** Returning customers can reorder previous purchases with a single tap.
- **Saved payment methods:** Users can securely save and manage multiple payment methods.
- **Address auto-complete:** Powered by Google Places API for faster address entry.
- **Redesigned checkout UI:** Streamlined from 4 steps to 2 steps with inline validation.
- **Apple Pay / Google Pay integration:** Native wallet support added to the checkout flow.

## Technical Changes

- Migrated checkout backend from REST to GraphQL for reduced payload size.
- New payment processing microservice (`payment-gateway-v2`) deployed on Kubernetes.
- Frontend rebuilt in React 19 with server-side rendering for checkout pages.
- Added real-time inventory validation at the cart stage.

## Known Issues (at launch)

1. **Mobile rendering on older devices:** Checkout layout may break on devices running iOS 15 or Android 11 and below. Workaround: use desktop browser.
2. **Promo code field relocated:** The promo code input has moved from the cart page to the payment step. Some users may not find it immediately.
3. **GraphQL timeout under load:** Under sustained traffic above 5,000 req/s, the new GraphQL endpoint may return 504 errors. Horizontal scaling is configured but untested at peak.
4. **Apple Pay crash on iOS 17.2:** A known WebKit issue causes intermittent crashes when Apple Pay sheet is invoked via the new SDK. Apple has acknowledged the bug; patch expected in iOS 17.3.
5. **Payment-gateway-v2 retry logic:** The new payment service retries failed transactions up to 3 times. In rare cases, this could result in duplicate charges. Idempotency keys are implemented but not fully validated under race conditions.

## Rollback Plan

- Feature flag `smart_checkout_v2` can disable the new flow and revert to legacy checkout within 5 minutes.
- Payment-gateway-v2 runs alongside v1; traffic can be rerouted via config change.
- Database schema is backward-compatible; no migration rollback needed.
