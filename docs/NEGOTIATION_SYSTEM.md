# Negotiation system (mandatory, MVP)

All numbers are SIMULATED. No LLM, no free text. The player picks options and sets prices with a stepper.
The MVP negotiates tractor units only. Trailers keep fixed prices, and a truck's trailer is detached before sale.

## 1. Parts
| Part | Layer | Role |
|---|---|---|
| Valuation | domain (pure) | market value from the information a given party has |
| Negotiation engine | domain (pure) | `(state, action, seed) → (new state, events)` |
| Dialogue content | versioned JSON in `backend/content/dialogue/` | graph, options, Persian lines; schema-checked in CI |
| Personality presets | same content | parameters only; no per-personality `if` in code |
| Session service | services | locking, idempotency, persistence, settlement |

A session pins its `content_version`, so content updates never change a running conversation.

## 2. State diagrams
Session (same for buying and selling):
```mermaid
stateDiagram-v2
  [*] --> ACTIVE: open
  ACTIVE --> ACTIVE: ask / offer / counter / inspect
  ACTIVE --> AGREED: one side accepts
  ACTIVE --> DECLINED: player rejects and ends
  ACTIVE --> ENDED_BY_OTHER: patience or rounds exhausted
  ACTIVE --> EXPIRED: listing or inquiry expires
  AGREED --> SETTLED: player confirms
  AGREED --> DECLINED: player withdraws
  AGREED --> EXPIRED: 24 game hours pass or truck unavailable
  SETTLED --> [*]
```
Leaving the screen changes nothing: the session is resumed with the same patience and history.

Dialogue topics inside ACTIVE:
```mermaid
stateDiagram-v2
  [*] --> Greeting
  Greeting --> Hub
  Hub --> Question: ask about a component or history
  Question --> Hub
  Hub --> Inspection: request
  Inspection --> Hub
  Hub --> Argument: cite a discovered defect / compare market
  Argument --> Hub
  Hub --> Price: offer
  Price --> Hub: counter or refusal
  Price --> [*]: agreement or termination
```

## 3. Facts, knowledge, statements, inspection
Four separate layers. No code path lets dialogue write to the first one.

| Layer | What it is | Who sees it |
|---|---|---|
| Facts | components, defects, accident and service records | server only |
| Seller knowledge | the subset of facts this seller is aware of | server only |
| Statements | what was said: topic, claimed value, defect admitted or denied | the player, labelled as the seller's claim |
| Inspection results | what a given inspection observed | the paying player |

Player knowledge is built from visible features, inspection results, later discovery (driving, servicing) and seller admissions. A seller's reassurance stays a claim and never becomes knowledge. Statements are stored without any truth flag in anything sent to the client.

`health = round(0.40·engine + 0.30·gearbox + 0.30·chassis)`; tyres stay separate.
Undiscovered defects stay on the truck after purchase, affect fuel use and event odds, and surface through events or servicing.

## 4. Inspection
| Tier | Cost (T) | Game time | Scope and accuracy |
|---|---|---|---|
| Basic | 1,000,000 | 2 h | engine, gearbox, tyres as a ±8 band; defects of basic detectability |
| Full | 3,000,000 | 5 h | all components as exact values; all defects; accident and service records |

Accuracy is deterministic: never a false positive; Basic can miss defects and says "not found at this level", never "none". The band always contains the true value. Unchecked parts are reported as not checked. Results depend only on facts and tier, never on anything the seller said. The fee is paid even if no deal follows.

## 5. Valuation and hidden prices
`value = max(floor, model_price × age_factor × km_factor × (0.55 + 0.45·health/100) × market_factor − tyre_cost − Σ repair_cost(defects considered))`

- `age_factor` falls 0.03% per game day; `km_factor` falls 1% per 10,000 km (floors apply).
- `market_factor = price_index × local_demand`. `price_index` is a per-model, mean-reverting daily series within 0.92–1.08; `local_demand` is 0.95–1.05. The player sees the trend (rising, flat, falling).

Fixed when the listing or inquiry is created, so reopening cannot reroll:
- Seller: reservation `R = value(seller knowledge) × (1 + bias) × reserve_ratio × (1 − urgency)`
- Asking `A = max(R, value(what the seller presents) × (1 + bias) × (1 + markup))`. A seller who hides a defect prices as if it did not exist.
- Buyer: ceiling `B = value(buyer knowledge) × buyer_ratio × (1 + urgency)`; opening `O = B × opening_ratio`

## 6. Temperament and honesty
Two independent, data-driven axes. Temperament sets price behaviour; honesty sets information behaviour.

### Seller temperament
| Temperament | markup | reserve | urgency | concession | patience |
|---|---|---|---|---|---|
| Urgent | 5% | 0.92 | 8% | 50% | 5 |
| Experienced dealer | 18% | 0.97 | 0 | 20% | 6 |
| Casual owner (knows less) | 10% | 0.92 | 0 | 35% | 5 |
| Overconfident (bias +15%) | 12% | 0.95 | 0 | 20% | 4 |
| Transparent (always Honest) | 8% | 0.94 | 0 | 30% | 5 |
| Secretive (Ordinary or Opportunistic) | 12% | 0.93 | 0 | 30% | 5 |

### Seller honesty
| Level | Volunteers known defects | Asked directly about a known defect | May state falsehoods | Share |
|---|---|---|---|---|
| Honest | yes | admits | no | 25% |
| Ordinary | no | admits | no | 45% |
| Opportunistic | no | evades or omits selected costly defects | no | 20% |
| Fraudulent | no | may deny or reassure | yes | 10% |

Shares apply where the temperament allows any level. A seller cannot disclose what they do not know, so even Honest sellers can be wrong by omission.

False claims are limited to component condition, accident history and service history. Fairness rules:
- Evasive and over-assured line variants appear more often with Opportunistic and Fraudulent sellers, but not exclusively, so wording is a hint, not proof.
- Listing facts visible to the player are never faked.
- Full inspection always exposes the truth. When it contradicts a claim, a "confront" option appears.
- Buying without inspection is a risk the listing screen states plainly. Recourse after sale is post-MVP.

### Buyers
| Buyer | Behaviour | buyer_ratio |
|---|---|---|
| Urgent | concedes fast, expires soon (urgency 6%) | 0.96 |
| Trader | low opening, long patience | 0.88 |
| Casual | moderate | 0.95 |
| Bargain hunter | very low opening, short patience | 0.90 |
| Meticulous | inspects, discounts every defect found | 0.97 |
| Reserved | says little, medium ceiling | 0.94 |

The player never receives temperament, honesty level or parameters.

## 7. Engine rules (buying; selling mirrors them)
Offers are multiples of 1,000,000 T. `c` is the seller's current price, `P` the offer.
1. `P ≥ c`: agree at `c`.
2. `P < R × lowball_line`: patience −2, `c` unchanged.
3. `T = c − (c − R) × flex`; if `P ≥ T`: agree at `P`.
4. Otherwise `c = roundUp(c − (c − max(P,R)) × concession_rate)`, patience −1.
5. An offer not higher than the previous one costs 1 extra patience.
6. The session ends at patience 0 or after 8 offers. The last step before ending is announced ("final price").
7. Buyers counter with `roundDown(c + (min(ask,B) − c) × rate)` and accept when `ask ≤ c + (B − c) × flex`.

Other inputs:
- **Confronting a false claim:** applies the cited-defect discount plus a temperament-dependent concession, or the seller ends the talk.
- **Discovered defects:** citing one lowers `R` and `c` by `repair_cost × pass_through`, once per defect.
- **Questions:** free up to 6; after that each costs 1 patience.
- **Tone and tactics** (polite, blunt, "I saw a cheaper one"): effect set by `pressure_response`.
- **Past behaviour:** `dealer_standing` (0–100) falls with lowballs, abandoned agreements and concealed defects found by buyers; it adjusts starting patience.
- **Market:** `market_factor` enters valuation.

Worked example (casual owner: A 220M, R 184M, concession 35%, flex 25%):

| Offer | Result |
|---|---|
| 170M | counter 208M |
| 190M | counter 202M |
| 196M | counter 200M |
| 198M | accepted (threshold 196M) |

## 8. Selling
1. The player lists an idle truck with an asking price. A listed truck cannot take trips; delisting is free.
2. Inquiries arrive as game time passes. Overpricing means fewer and later inquiries. "Pass a day" advances time, so a player with one listed truck is never stuck.
3. Each inquiry is its own session. The player may disclose or not mention known defects. A buyer who finds an unmentioned one lowers `B` and standing drops.
4. On settlement, ownership passes to the buyer, cash minus fee is credited, other inquiries close.

## 9. Integrity and resale economics
- Every action sends `turn`; a mismatch returns `STALE_TURN`. Every POST needs `Idempotency-Key`.
- Only server-offered options are accepted.
- One non-ended session per player and listing. After termination, 3 game days before that seller talks again, with the same reservation price.
- Settlement in one transaction, locking world → listing → truck → wallet.
- **Last truck:** it can be sold only if cash after sale covers the guaranteed low-end listing the market always offers.

### Resale: no lock, real costs
A truck can be relisted immediately. Quick resale is normally unprofitable because of: 1% transfer fee on each side, 2% selling commission, repair spending, depreciation, buyer ceilings that usually sit below market value, price movement and the negotiation itself. A profit needs a real opportunity, such as an urgent seller, a rising price index or an urgent buyer.

Illustration, market value 200M:

| | Typical | Real opportunity |
|---|---|---|
| Buy price + 1% fee | 186M → 187.86M | 170M → 171.70M |
| Sale price − 3% | 188M → 182.36M | 202M → 195.94M |
| Result before repairs | **−5.50M** | **+24.24M** |

These prices are chosen to illustrate, not measured. The simulator (NEG-08) must show: a naive buy-and-resell policy has a negative mean return, profitable flips are a minority, and a skilled flipper does not earn more per game day than a comparable haulage business without also carrying risk. If not, tune frequencies and ratios. A lock is added only with a stated reason and owner approval.

## 10. Dialogue examples
```json
{"node":"hub","options":[
  {"id":"ask.engine","text_key":"q.engine"},
  {"id":"inspect.full","text_key":"act.inspect_full"},
  {"id":"offer","input":"price"},
  {"id":"leave","text_key":"act.leave"}]}
```

| Key / speaker | Persian line |
|---|---|
| greet, urgent seller | سلام، وقت بخیر. راستش عجله دارم؛ اگه خریدار واقعی هستی، سر قیمت کنار میایم. |
| greet, dealer | سلام رفیق. قیمت این ماشین دستمه، بی‌حساب چیزی روش نذاشتم. |
| q.engine (player) | موتورش در چه وضعیه؟ تعمیر اساسی شده؟ |
| a.engine, transparent | یه کم روغن کم می‌کنه. بهتره قبل از خرید خودت هم نشون تعمیرکار بدی. |
| a.engine, secretive | تا حالا منو تو جاده نذاشته. |
| lowball, overconfident | با این پول؟ این ماشین مثلش پیدا نمیشه. |
| a.engine, fraudulent | موتورش تازه تعمیر اساسی شده، خیالت تخت. |
| confront (player) | ولی کارشناسی چیز دیگه‌ای میگه. |
| cite.gearbox (player) | تو کارشناسی، گیربکس ایراد داشت. باید از قیمت کم بشه. |
| final, casual | دیگه آخرش همینه. پایین‌تر نمی‌تونم. |

Content target: about 250 lines, shared neutral lines plus personality overrides. **Persian wording needs native review.**

## 11. Acceptance criteria (added to the MVP list)
21. Player can open a listing and seller profile and negotiate to agreement or failure using options only.
22. Dialogue and inspection change what the player is told or knows, never the truck's facts.
23. No API response contains reservation prices, temperament, honesty level, truth flags, seeds or undiscovered defects.
24. A purchase moves ownership and money exactly once, and the ledger reconciles.
25. Player can list a truck, receive inquiries, negotiate and sell it.
26. Personalities measurably differ (simulator).
27. Leaving and returning preserves the session.
28. Stale, duplicate or forged actions are rejected.
29. Resale is unrestricted; naive short-term resale loses on average; selling cannot soft-lock.
30. Chat is usable in RTL on a 360 px Android screen with reduced motion respected.
31. The four honesty levels behave as in section 6, and only Fraudulent sellers can state falsehoods.
32. Inspection results match the true facts within the stated accuracy.

## 12. Automated test scenarios
| ID | Scenario | Expected |
|---|---|---|
| NT-01 | worked example above | exact sequence |
| NT-02 | same seed and actions twice | identical transcript |
| NT-03 | two lowballs from a short-patience seller | ENDED_BY_OTHER |
| NT-04 | same `turn` sent twice with new keys | second gets STALE_TURN |
| NT-05 | settle replayed with same key | one debit |
| NT-06 | two concurrent settles of one truck | one succeeds |
| NT-07 | cash spent after agreement | INSUFFICIENT_FUNDS, nothing changes |
| NT-08 | scan all negotiation responses | no hidden fields |
| NT-09 | four honesty levels, identical truck | facts identical; statements differ |
| NT-10 | basic inspection, full-tier defect | stays hidden |
| NT-11 | cite a defect twice | discounted once |
| NT-12 | reopen after termination | cooldown; same R |
| NT-13 | 10,000 seeded naive buy-then-sell runs | mean return negative; profitable share reported |
| NT-14 | sell last truck below solvency floor | rejected |
| NT-15 | every dialogue graph | no dead ends; every key has a Persian line |
| NT-16 | E2E: buy, haul, list, pass days, sell | ledger reconciles |
| NT-17 | fraudulent claim, then full inspection | report shows truth; confront offered |
| NT-18 | truck facts before and after every dialogue path | byte-identical |
| NT-19 | non-fraudulent sellers, all seeds | no false statement ever generated |
