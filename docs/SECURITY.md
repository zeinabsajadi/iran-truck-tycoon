# Security

- Argon2 password hashing; rate limits on login, register, verify (PostgreSQL or per-process cache in MVP).
- Every query is scoped to the authenticated player; tests try cross-player access.
- Serializers whitelist fields. No endpoint accepts a balance, price or outcome.
- Refresh tokens rotate; reuse revokes the family. CSRF protection on the cookie refresh route. CORS limited to the web origin and the Capacitor origin.
- Trip seeds never leave the server.
- Secrets only in environment variables; `.env` and keystores are git-ignored. Myket access token stays on the server.
- Django admin cannot edit ledger rows; corrections are new compensating entries.

## Purchases
States: CREATED → SUBMITTED → VERIFIED → FULFILLED → CONSUMED, or REJECTED; VERIFY_RETRY when Myket is unreachable.

1. Server creates an intent with a random developer payload.
2. Plugin starts the purchase.
3. Server checks the RSA signature over the exact original JSON, then package, SKU, state and payload, then calls Myket's server API.
4. One transaction: insert purchase (unique token hash), credit wallet, write ledger.
5. Client consumes only after success. On every app start, unconsumed purchases are resent; step 4 is idempotent.

Never deliver while unverified. "Pending" here means our own retry state.

Documented server check (https://myket.ir/kb/en/pages/verification-of-in-app-purchases-on-the-server/): GET with header `X-Access-Token` to
`https://developer.myket.ir/api/applications/{package}/purchases/products/{sku}/tokens/{token}`; `purchaseState` 0 means success.
Third-party code mentions a newer POST verify route under `/api/partners/`. **Unconfirmed**; check the developer panel before Phase 9.

## Needed from the owner for production billing
Myket developer account, final package name, app registered, product SKUs and prices, RSA public key, access token, a test device with Myket signed in.

## Negotiation
Reservation prices, personality data, seeds and undiscovered defects are never serialised. Actions are checked against server-offered options and `turn`. Settlement is one locked, idempotent transaction. Details: NEGOTIATION_SYSTEM.md section 9.
