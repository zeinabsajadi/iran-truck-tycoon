# Database (PostgreSQL)

Conventions: UUID keys, `created_at/updated_at` in UTC, money `bigint` Toman, weight `int` kg, volume `int` litres, distance `int` metres, fuel `int` mL.

| Table | Main columns | Constraints and indexes |
|---|---|---|
| account | username, password_hash | unique lower(username) |
| world_instance | clock_minutes, seed, version | |
| player | account, world, name, home_city, level, xp, reputation, dealer_standing, energy, energy_updated_at | unique account; 0≤energy≤max; 0≤reputation≤100 |
| province / city | name_fa, code, lat, lng, province | unique code |
| site | city, kind, name_fa, is_fictional | |
| road_segment | from_node, to_node, distance_m, road_class, climate_tag, toll | unique (from,to); from≠to; distance>0 |
| cargo_type | code, category, density, load_min, unload_min, fragility, base_rate | unique code |
| trailer_type / cargo_trailer | code, payload_kg, volume_l / cargo, trailer_type | unique pair |
| site_cargo | site, cargo, role, daily_qty, capacity | unique (site,cargo,role) |
| site_stock | world, site_cargo, qty_kg, as_of_minutes | unique (world,site_cargo); qty≥0 |
| truck_model | code, payload, tank_ml, base_consumption, price | unique code |
| truck | owner_player (nullable = NPC), world, model, location_node, engine, gearbox, chassis, tyre, odometer_m, fuel_ml, status, acquired_price, acquired_minutes, acquired_odometer_m | components 0–100; fuel≥0; health is derived |
| trailer | player, type, location_node, truck (nullable) | unique truck where not null |
| freight_order | world, origin, destination, cargo, weight_kg, price, deadline_minutes, risk, status | index (world,status); weight>0 |
| trip | order (nullable for empty move), player, truck, trailer, status, segment_index, seed, quote jsonb | one active per truck; one active per player (partial unique) |
| trip_event | trip, segment, event_type, options jsonb, chosen, outcome jsonb | unique (trip,segment,event_type) |
| wallet | player, currency (CASH, COIN), balance | unique (player,currency); balance≥0 |
| ledger_entry | txn_id, player, currency, type, amount (signed), balance_after, ref_type, ref_id, description, created_at | amount≠0; unique (player,type,ref_type,ref_id); index (player,created_at); trigger blocks UPDATE/DELETE |
| idempotency_key | player, key, request_hash, response, status | unique (player,key) |
| product | sku, kind, quantity, active | unique sku |
| purchase_intent | player, product, developer_payload, status | unique payload |
| purchase | intent, token_hash, order_id, original_json, signature, status, verified_at, fulfilled_at, consumed_at | unique token_hash |
| maintenance_record | truck, kind, cost, odometer_m | |
| truck_defect | truck, code, component, severity, repair_cost, inspect_tier, repaired_at | index truck |
| truck_history | truck, kind (ACCIDENT, SERVICE), at_minutes, odometer_m, detail | index truck |
| defect_knowledge | player, defect, source | unique (player,defect) |
| npc_party | world, role (SELLER, BUYER), name, avatar, city, blurb, personality_code, params jsonb (server only) | |
| truck_listing | world, truck, seller_npc or seller_player, asking, hidden_reserve (NPC only), status, expires_minutes | one open listing per truck (partial unique) |
| buyer_inquiry | listing, buyer_npc, hidden_ceiling, opening, status, expires_minutes | unique (listing,buyer_npc) |
| negotiation_session | player, kind (BUY, SELL), listing, inquiry, state, turn, patience, offers_used, current_price, agreed_price, seed, content_version, cooldown_until | one non-ended session per (player,listing,inquiry); one SETTLED per listing |
| negotiation_message | session, turn, speaker, option_id, text_key, variant, amount | unique (session,turn,speaker); append-only |
| inspection | player, truck, tier, fee, snapshot jsonb, at_minutes | unique (player,truck,tier) |
| achievement / player_achievement | code / player, achievement | unique pair |

Order states: available → accepted → in_progress → delivered | failed; available/accepted → cancelled.
Trip states: preparing → en_route ⇄ awaiting_decision → delivered | failed; preparing → cancelled.

Province and city are tables, not enums, so nationwide expansion is data only.

## Negotiation relationships
```mermaid
erDiagram
  PLAYER ||--o{ TRUCK : owns
  TRUCK ||--o{ TRUCK_DEFECT : has
  TRUCK ||--o{ TRUCK_HISTORY : has
  PLAYER ||--o{ DEFECT_KNOWLEDGE : holds
  TRUCK_DEFECT ||--o{ DEFECT_KNOWLEDGE : "known through"
  TRUCK ||--o{ TRUCK_LISTING : "offered in"
  NPC_PARTY ||--o{ TRUCK_LISTING : sells
  TRUCK_LISTING ||--o{ BUYER_INQUIRY : receives
  NPC_PARTY ||--o{ BUYER_INQUIRY : makes
  TRUCK_LISTING ||--o{ NEGOTIATION_SESSION : "negotiated in"
  BUYER_INQUIRY o|--o| NEGOTIATION_SESSION : opens
  PLAYER ||--o{ NEGOTIATION_SESSION : joins
  NEGOTIATION_SESSION ||--o{ NEGOTIATION_MESSAGE : contains
  PLAYER ||--o{ INSPECTION : pays
  TRUCK ||--o{ INSPECTION : of
  NEGOTIATION_SESSION ||--o{ LEDGER_ENTRY : settles
```
Ledger types added: TRUCK_PURCHASE, TRUCK_SALE, TRANSFER_FEE, INSPECTION_FEE. `LEDGER_ENTRY` links through `ref_type`/`ref_id`, not a foreign key.

## Facts, knowledge and statements
| Table | Columns | Rules |
|---|---|---|
| seller_knowledge | listing, defect | what this seller knows; server only |
| seller_statement | session, turn, topic, claim_code, defect (nullable) | append-only; no truth column; never updates truck tables |
| market_price | world, model, game_day, index_bp | unique (world,model,game_day) |

`npc_party.params` includes temperament and honesty level. `inspection.snapshot` stores observed values, bands and unchecked parts. Ledger type added: SALE_COMMISSION. `truck.acquired_*` columns are kept for history only; they restrict nothing.
