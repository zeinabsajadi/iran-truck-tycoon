# Game Design Document (MVP 0.1)

## Fantasy
You start with one worn truck and a little cash, and build a haulage business. Every screen answers: which load, at what risk, with what money?

## Core loop
Acquire trucks by negotiation (see NEGOTIATION_SYSTEM.md). Browse market → compare → accept → choose truck → prepare (fuel, service) → depart → resolve events → deliver → settle → invest.

## Pillars
1. Every number has a cause.
2. Trade-offs, not puzzles: the best-paying load is rarely the safest.
3. Never stuck: a solvent path always exists without purchases.

## Systems in MVP and their gameplay consequence
| System | Consequence |
|---|---|
| Truck position | Orders start somewhere. Running empty to a load costs fuel and time. |
| Trailer type | Gates cargo: tipper (ore, aggregates), flatbed (rebar). |
| Health and fuel | Affect consumption, event odds and resale value. |
| Freight advance | Part of the payment arrives at departure to fund the trip. |
| Deadline | Late delivery costs money and reputation. |
| Reputation (0–100) | Gates better contracts. |
| XP and level | Gates truck and trailer purchases. |
| Truck negotiation | Price depends on questions, inspection, arguments and behaviour. |
| Inspection | Costs money and time, removes uncertainty, creates bargaining arguments. |
| Components and defects | Hidden faults cause later costs and events. |
| Pass a day | Advances supply, listings and buyer inquiries. |
| Energy | Limits new trips per real day. Never blocks a trip in progress. |

## Progression
| Level | Title (UI in Persian) | Gate (simulated, to be tuned) |
|---|---|---|
| 1 | Beginner operator | start |
| 2 | Independent owner | 5 deliveries, reputation 30 |
| 3 | Established operator | 20 deliveries, reputation 50 |
| 4–5 | Fleet / company owner | post-MVP (needs drivers and parallel trips) |

In the MVP the player may own up to 3 trucks but runs one trip at a time.

## Events
| Event | Driven by | Example choices |
|---|---|---|
| Tyre damage | tyre condition, road quality, load | repair now / continue at higher risk / go to service point |
| Engine fault | health, distance since service | tow / field repair / limp on |
| Road closure | season, segment tags | wait / detour |
| Traffic delay | segment type, hour | wait / alternate road |
| Weather | season, segment climate tag | stop / continue |
| Fuel shortage | fuel in tank, station density | pay premium / divert |
| Inspection | documents, overload flag | comply / pay fine |
| Return load | stock at destination | accept / decline |

## Currencies
- **Cash (Toman, in-game):** earned by hauling; buys everything that affects business.
- **Coins (premium):** buy energy refills and cosmetic skins. No coin-to-cash conversion in MVP.
- **Energy:** max 100, +1 every 6 real minutes, 10 per trip start (simulated values).

## Out of scope (post-MVP, needs approval)
AI or voice conversations, negotiating freight, repairs or salaries, legal contracts, trailer negotiation, loans and credit, driver hiring, parallel trips, multiplayer, live market between players, fuel quota mechanic, SMS OTP login.
Loans appear in the master system list but not in the MVP brief, so they are deferred.

## Truck negotiation (mandatory)
Sellers are Honest, Ordinary, Opportunistic or Fraudulent. What a seller says is a claim; only inspection, visible facts and later experience are reliable. Resale is never locked; fees, commission, depreciation and buyer behaviour make quick flips usually unprofitable.

Used tractors are bought and sold only through chat negotiation with sellers and buyers who have distinct personalities. The starter truck is granted at creation. Negotiation costs no energy.
