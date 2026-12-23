# Architecture

Modular monolith. One Django API, one Nuxt static SPA, one PostgreSQL. No Redis or Celery in the MVP.

```mermaid
flowchart LR
  PWA[Nuxt SPA / PWA] -->|HTTPS JSON| API[Django + DRF]
  APK[Capacitor Android: same SPA] -->|HTTPS JSON| API
  APK --> BRIDGE[Kotlin billing plugin] --> MYKET[Myket app]
  API --> DB[(PostgreSQL)]
  API -->|verify purchase| MAPI[Myket developer API]
```

## Frontend
- Nuxt 4 (pending approval, D-01), `ssr: false`, `nuxi generate`, so web and Android ship the same files.
- TypeScript strict, Tailwind, Pinia. Types generated from the OpenAPI schema.
- The client renders server state. It never computes money.
- Fonts, icons and images are bundled. No third-party CDN at runtime.

## Backend layers
`api (DRF views, serializers) → services (transactions, locking) → domain (pure Python rules) → models`
`domain` imports no Django, takes plain data and a seed, and is unit tested without a database.

| App | Owns | May depend on |
|---|---|---|
| core | health check, shared infrastructure | - |
| accounts | auth, sessions | - |
| players | character, profile, game clock, energy | accounts |
| world | provinces, cities, sites, road segments | - |
| cargo | cargo types, compatibility | - |
| industries | production, consumption, stock | world, cargo |
| vehicles | models, truck instances, components, defects, trailers, maintenance | players, cargo |
| marketplace | valuation, listings, inquiries, inspections | vehicles, players, world |
| negotiation | engine, sessions, personalities, dialogue content, settlement | marketplace, vehicles, wallet, players |
| freight | order generation, acceptance | industries, vehicles |
| trips | trip state machine | freight, vehicles, events, economy |
| events | event definitions, odds, choices | world |
| economy | pricing and cost formulas (pure) | - |
| wallet | balances, ledger, idempotency | players |
| purchases | products, intents, verification | wallet |
| progression | XP, reputation, achievements | players |

`routes` from the brief is folded into `world`: it has no rules of its own.

## Key mechanisms
- **World instance:** reference data is shared; stock, orders and market state belong to a `WorldInstance`. One per player now; multiplayer can later share one.
- **Game clock:** integer minutes per world. It advances only through player actions (D-02).
- **Determinism:** each trip stores a secret seed. Each roll is HMAC(seed, segment, roll name), so retrying cannot reroll an outcome.
- **Concurrency:** state changes run in one transaction, lock the world row first, then trip/truck, then wallet (fixed order to avoid deadlocks). Vehicle sales lock world → listing → truck → wallet.
- **Negotiation:** a pure engine plus versioned dialogue content, described in NEGOTIATION_SYSTEM.md. The chat UI only renders server messages and options.

## Repository layout
```
backend/   config/  apps/<name>/{domain,services,api,models,migrations,tests}
frontend/  app/{pages,components,composables,stores,assets}  public/  tests/
mobile/    capacitor.config.ts  android/  (Kotlin plugin: MyketBilling)
docs/      infra/{docker-compose.yml,nginx/}  .github/workflows/
```

## Screens and navigation
Bottom tabs: Home, Market, Garage, Map, More.

| # | Screen | Route | Reached from |
|---|---|---|---|
| 1 | Splash | / | launch |
| 2 | Onboarding | /onboarding | splash, first run |
| 3 | Character creation (and account) | /create | onboarding |
| 4 | Home | /home | tab |
| 5 | Profile | /profile | home header |
| 6 | Map | /map | tab |
| 7 | Market | /market | tab |
| 8 | Order details | /market/:id | market, map |
| 9 | Garage | /garage | tab |
| 10 | Vehicle details | /garage/:id | garage |
| 11 | Trip preparation | /trips/:id/prepare | accepted order |
| 12 | Trip simulation | /trips/:id | preparation, home |
| 13 | Travel event | sheet over 12 | trip |
| 14 | Delivery result | /trips/:id/result | trip |
| 15 | Ledger | /ledger | home balance, More |
| 16 | Maintenance | /garage/:id/service | vehicle |
| 17 | Shop | /shop | More, coin/energy chips |
| 18 | Purchase sheet | sheet over 17 | shop |
| 19 | Settings | /settings | More |

The used-truck market is a segment of the Market tab (loads | trucks).

| # | Screen | Route | Reached from |
|---|---|---|---|
| 20 | Vehicle listing details | /trucks-market/:id | market |
| 21 | Seller profile | /sellers/:id | listing |
| 22 | Negotiation chat (seller) | /negotiations/:id | listing |
| 23 | Counteroffer | sheet over chat | chat |
| 24 | Inspection report | /negotiations/:id/report | chat, vehicle |
| 25 | Negotiation success | /negotiations/:id/success | chat |
| 26 | Negotiation failure | /negotiations/:id/failed | chat |
| 27 | Sale listing | /garage/:id/sell | vehicle |
| 28 | Buyer negotiation chat | /negotiations/:id | sale listing |
| 29 | Sale completion report | /sales/:id | chat |

Screens 22 and 28 share one component.
