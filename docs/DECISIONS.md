# Decision log

| ID | Decision | Status |
|---|---|---|
| D-01 | Use **Nuxt 4** (4.7.x), not Nuxt 3. Nuxt 3 reached end of life on 2026-07-31 and gets no security patches (https://nuxt.com/raw/docs/4.x/community/roadmap.md). | **Approved** (stable, compatible releases) |
| D-02 | Game time advances only through player actions (BitLife style). No waiting in real time, no Celery. Energy regenerates in real time, computed on read. | **Approved** |
| D-03 | Static SPA (`ssr: false`). | Default |
| D-04 | Django 5.2 LTS (supported to April 2028); move to 6.2 LTS after its April 2027 release. PostgreSQL 16+. | Default |
| D-05 | Money is BIGINT whole Toman. Ratios are Decimal. Round half-up once per ledger line. | Default |
| D-06 | Single-entry append-only ledger with cached balances and a reconciliation check. | Default |
| D-07 | Auth: username and password. Short-lived access token plus rotating refresh token (httpOnly cookie on web, secure storage on Android). | Default |
| D-08 | No purchases in the web PWA. The shop there points to the Android app. | Default |
| D-09 | Coins buy energy and cosmetics only. No coin-to-cash. | Default |
| D-10 | Capacitor 9 (GA 2026-11-30): Node 24, minimum Android 8. It is only weeks old, so the Phase 1 spike must confirm the Myket SDK builds with it. Fallback: Capacitor 8 (minimum Android 7). | Default, gated on spike |
| D-11 | Myket dependency is the `ir.myket:billing` line, not the old JitPack `myket-billing-client` repository, which is archived. Exact version pinned after reading the current official page in the spike. | Default |
| D-12 | Sand and gravel is short-haul (quarry to nearby city). Long-distance gravel would be economically implausible. | Default |
| D-13 | A pure economy engine is built before the freight market, because market cards need cost and profit estimates. | Default |
| D-14 | Tests are written in every phase. Phase 11 is hardening, not first testing. | Default |
| D-15 | Truck negotiation is in the MVP. | **Decided by owner** |
| D-16 | Deterministic engine; dialogue and personalities are versioned data; no LLM or free text. | Owner requirement |
| D-17 | Negotiation replaces fixed-price truck buying and instant selling. Trailers stay fixed-price. | **Approved** |
| D-18 | A "pass a day" action advances game time (depends on D-02). | **Approved** |
| D-19 | Superseded by D-22. | Rejected by owner |
| D-20 | Superseded by D-23. | Rejected by owner |
| D-21 | A listed truck cannot haul; negotiation costs no energy; sessions persist. | **Approved** |
| D-22 | Four seller honesty levels, separate from temperament. Dialogue never changes truck facts. | **Owner decision** |
| D-23 | No resale lock; economic friction only. Any future lock needs a stated reason and approval. | **Owner decision** |
| D-24 | Inspection accuracy is deterministic (no false positives; Basic is banded and can miss). | Default, needs review |
| D-25 | Depreciation estimate uses the same curve as resale valuation (replaces 1,500 T/km). | Default |
| D-26 | FND-01 installs no `django.contrib.auth`. PLY-01 must add the custom user model before any auth migration. | Default |
