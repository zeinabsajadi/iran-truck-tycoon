# API contract (draft, `/api/v1`)

The OpenAPI schema generated from code becomes authoritative once built.

Rules:
- Bearer access token, except register, login, refresh.
- Every POST that moves money, energy or game state requires `Idempotency-Key`. Same key and body returns the stored response; a different body returns 409.
- Money is an integer field ending in `_toman`.
- Errors: `{"error":{"code":"TRAILER_INCOMPATIBLE","message_fa":"…","details":{}}}`
- Lists use cursor pagination.

| Method and path | Purpose |
|---|---|
| GET /health | service and database status, no auth (FND-01, implemented) |
| POST /auth/register, /auth/login, /auth/refresh, /auth/logout | session |
| POST /player | create character, world, starter truck |
| GET /me | profile, balances, energy, clock, active trip |
| GET /world/map | nodes and segments |
| GET /market/orders?origin=&cargo= | available orders with estimates |
| GET /market/orders/{id} | details and per-truck eligibility |
| POST /market/orders/{id}/accept | `{truck_id}`; creates a trip |
| POST /trips/{id}/cancel | before departure, with penalty |
| POST /trips/reposition | empty move `{truck_id, to_node}` |
| POST /trips/{id}/refuel | `{millilitres}` |
| POST /trips/{id}/depart | costs energy, pays advance |
| POST /trips/{id}/advance | runs to next event or arrival |
| POST /trips/{id}/events/{eventId}/choose | `{option}` |
| GET /trips/{id}, /trips/{id}/result | state and settlement |
| GET /trucks, /trucks/{id} | garage |
| POST /trailers/buy, /trucks/{id}/attach, /trucks/{id}/detach | trailers |
| POST /trucks/{id}/maintenance | `{kind}` |
| GET /ledger | entries |
| GET /achievements | progress |
| GET /shop/products | catalog |
| POST /shop/energy-refill | spend coins |
| POST /purchases/intents | `{sku}` returns `developer_payload` |
| POST /purchases/verify | `{intent_id, original_json, signature}` |
| GET /purchases/pending | recovery |

Example estimate block on an order:
```json
{"revenue_toman":12870000,"fuel_est_toman":577493,"tolls_toman":300000,
 "commission_toman":1158300,"cash_result_est_toman":10834207,
 "wear_est_toman":1053000,"economic_profit_est_toman":9781207,
 "distance_m":390000,"duration_minutes":420,"risk":"medium"}
```

## Truck market and negotiation
Seller messages carry `claim: true` when they assert something about condition. There is no truth field.

| Method and path | Purpose |
|---|---|
| GET /truck-market/listings, /truck-market/listings/{id} | visible facts, asking price, condition ranges |
| GET /sellers/{id} | public profile |
| POST /truck-market/listings/{id}/negotiation | open or resume |
| GET /negotiations/{id} | transcript, state, options |
| POST /negotiations/{id}/actions | `{turn, option_id, amount_toman?}`, including accept, reject, leave |
| POST /negotiations/{id}/inspection | `{turn, tier}` |
| GET /trucks/{id}/inspections | stored reports |
| POST /negotiations/{id}/settle | `{turn}` completes purchase or sale |
| POST /trucks/{id}/listing | `{asking_toman}` |
| PATCH, DELETE /sale-listings/{id} | reprice, delist |
| GET /sale-listings/{id} | listing with inquiries |
| POST /inquiries/{id}/negotiation | open or resume with a buyer |
| GET /sales/{id} | sale report |
| POST /clock/advance-day | pass a game day |

All POST, PATCH and DELETE calls here need `Idempotency-Key`.

Request:
```json
{"turn":4,"option_id":"offer","amount_toman":190000000}
```
Response:
```json
{"state":"ACTIVE","turn":5,"mood":"calm",
 "price":{"current_toman":202000000,"previous_toman":208000000},
 "offers_left":6,
 "messages":[{"speaker":"player","text_fa":"…","amount_toman":190000000},
             {"speaker":"counterparty","text_fa":"…"}],
 "options":[{"id":"ask.engine","text_fa":"…"},{"id":"offer","input":"price","step_toman":1000000}]}
```
Errors: `STALE_TURN`, `OPTION_NOT_ALLOWED`, `LISTING_UNAVAILABLE`, `INSUFFICIENT_FUNDS`, `SELLER_COOLDOWN`, `TRUCK_BUSY`, `LAST_TRUCK_FLOOR`.
`mood` is a coarse hint (calm, irritated, leaving), never the patience number.
