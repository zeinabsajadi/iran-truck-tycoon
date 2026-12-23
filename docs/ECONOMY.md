# Economy

**Every value in this file is SIMULATED development data.** None is a real Iranian price, tariff, distance or capacity.

## World (fictional sites, real hub cities)
| Node | Type | Near |
|---|---|---|
| Sample iron mine (fictional) | mine | Kerman |
| Sample steel plant (fictional) | factory | Yazd |
| Sample terminal (fictional) | logistics terminal | Isfahan |
| Sample aggregate quarry (fictional) | quarry | Isfahan |

Chain: mine → ore → plant → rebar → terminal, Shiraz, Kerman. Quarry → gravel → Isfahan city (short haul).

Road distances (unverified approximations, km): Isfahan–Yazd 320, Yazd–Kerman 370, Isfahan–Shiraz 480, Yazd–Shiraz 440, Shiraz–Kerman 570. Verify before release (task WLD-03).

## Supply and demand
Per game day, for each site and cargo:
- source stock += output, capped by storage
- consumer stock −= consumption, floored at 0
- haulable tonnes = min(source surplus, destination deficit) minus tonnes already on open orders

Orders are cut from haulable tonnes, so no stock means no order. Accepting reserves stock; cancel or failure returns it.

`scarcity = clamp(1 + 0.6 × (0.5 − destination_fill), 0.8, 1.3)`

## Formulas
- `revenue = tonnes × km × base_rate × scarcity`
- `L_per_100 = (32 + 0.6 × load_t) × (1 + (100 − health) × 0.002) × route_factor`
- `fuel_cost = L_per_100 × km / 100 × fuel_price` (only litres actually bought hit the ledger)
- `commission = revenue × 9%`
- `maintenance_reserve = km × 2,500`; `depreciation = km × model_price × 1% / 10,000` (200 T/km for a 200M truck, same curve as resale valuation; **estimates, not ledger entries**)
- `advance = revenue × 40%` at departure; the rest at delivery
- Lateness: 2% of revenue per started game hour, capped at 30%

Two profit figures are always shown separately:
- **Cash result:** what the ledger records.
- **Economic profit:** cash result minus wear reserve and depreciation.

## Worked example
22 t ore, mine → plant, 390 km, health 80, route factor 1.05, base rate 1,500 T/t·km, scarcity 1.0, fuel 3,000 T/L, tolls 300,000.

| Line | Toman |
|---|---|
| Revenue | 12,870,000 |
| Fuel (192.498 L) | −577,493 |
| Tolls | −300,000 |
| Commission | −1,158,300 |
| **Cash result** | **10,834,207** |
| Maintenance reserve | −975,000 |
| Depreciation (200M truck) | −78,000 |
| **Economic profit** | **9,781,207** |

With an empty return (fuel 408,845, tolls 300,000, wear 1,053,000): **8,019,362**.

## Tuning warning
Here fuel is under 5% of revenue, so fuel decisions barely matter. These constants are a starting point only. The Phase 6 simulator must run many trips and tune until the targets hold:
- a careless player can lose money on some contracts
- first truck upgrade after about 10–15 trips
- no reachable state without an affordable job

## Used-truck market
Formulas: NEGOTIATION_SYSTEM.md sections 5 and 7. Simulated scale: tractors 150–350 million T, against roughly 10 million T cash result per long haul. This is game scale, not real Iranian prices.
- Ledger: purchase price, sale price, 1% transfer fee per side, 2% sale commission, inspection fee, repairs. Valuations are not ledger entries.
- No resale lock. Resale economics and the price index: NEGOTIATION_SYSTEM.md sections 5 and 9.
- The market always holds at least one low-end listing (solvency floor for selling the last truck).
- Listings refresh and expire by game days.
- Simulator targets: naive quick resale loses on average; a good negotiator saves about 5–12% against the asking price; inspection pays off on average for poor trucks and not for every truck.

## Safety nets
- A short local job that needs no upfront cash is always generated.
- If cash cannot cover a mandatory mid-trip cost, it is recorded as a carrier claim and deducted from the final payment. Balances never go negative.
