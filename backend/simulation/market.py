"""Stock-driven supply and demand. Offers exist only where goods and need exist."""

from dataclasses import dataclass, field

from .content import Content
from .money import apply_bp, clamp, div_round, round_down
from .rng import between, chance, pick
from .roads import distance


@dataclass(frozen=True)
class Offer:
    id: str
    lane: str
    origin: str
    dest: str
    trailer: str | None  # None: any trailer (local work)
    tonnes: int
    km: int
    price: int  # for the full tonnage
    kind: str  # standard | express | urgent | local
    backhaul: bool
    expires_day: int


@dataclass
class Market:
    seed: int
    source_t: dict[str, int] = field(default_factory=dict)  # by lane id
    dest_t: dict[str, int] = field(default_factory=dict)
    capacity_bp: dict[str, int] = field(default_factory=dict)
    offers: dict[str, Offer] = field(default_factory=dict)
    day: int = -1
    demand_bp: int = 10_000
    express_chance_bp: int | None = None
    urgent_chance_bp: int | None = None
    availability_bp: int = 10_000


def multiplier_bp(content: Content, market: Market, lane: str) -> int:
    stocks = content["world"]["stocks"]
    dest_fill = market.dest_t[lane] * 10_000 // stocks["dest_cap_t"]
    source_fill = market.source_t[lane] * 10_000 // stocks["source_cap_t"]
    scarcity = clamp(10_000 + apply_bp(5_000 - dest_fill, 4_000), 8_500, 12_000)
    backlog = clamp(10_000 + apply_bp(source_fill - 5_000, 2_000), 9_500, 10_500)
    return clamp(apply_bp(scarcity, backlog, market.capacity_bp[lane]), 8_500, 12_000)


def freight_price(
    content: Content, km: int, tonnes: int, rate: int, m_bp: int, *, kind: str
) -> int:
    economy = content["economy"]
    local = kind == "local"
    base = economy["local_handling_fee" if local else "handling_fee"] + tonnes * km * rate
    premium = 10_000
    if kind == "express":
        premium += economy["express_premium_bp"]
    elif kind == "urgent":
        premium += economy["urgent_premium_bp"]
    return round_down(apply_bp(base, m_bp, premium) + 5_000, 10_000)


def _advance_stocks(content: Content, market: Market, day: int) -> None:
    stocks = content["world"]["stocks"]
    for lane in content["world"]["lanes"]:
        key = lane["id"]
        if key not in market.source_t:
            market.source_t[key] = stocks["source_cap_t"] // 2
            market.dest_t[key] = stocks["dest_cap_t"] // 2
            market.capacity_bp[key] = 10_000
        swing = between(70, 130, market.seed, "output", key, day)
        produced = stocks["production_t_per_day"] * swing // 100
        market.source_t[key] = min(stocks["source_cap_t"], market.source_t[key] + produced)
        used = apply_bp(
            stocks["consumption_t_per_day"] * between(70, 130, market.seed, "use", key, day) // 100,
            market.demand_bp,
        )
        market.dest_t[key] = max(0, market.dest_t[key] - used)
        shortage = stocks["dest_cap_t"] - market.dest_t[key]
        hauled = min(apply_bp(shortage, stocks["haulers_bp"]), market.source_t[key])
        market.dest_t[key] += hauled
        market.source_t[key] -= hauled
        drift = between(-200, 200, market.seed, "capacity", key, day)
        pulled = div_round((10_000 - market.capacity_bp[key]), 5)
        market.capacity_bp[key] = clamp(market.capacity_bp[key] + drift + pulled, 9_500, 10_500)


def _publish(content: Content, market: Market, day: int) -> None:
    economy, world = content["economy"], content["world"]
    for lane in world["lanes"]:
        key, seed = lane["id"], market.seed
        if not chance(
            apply_bp(lane["avail_bp"], market.availability_bp) * 100, seed, "avail", key, day
        ):
            continue
        tonnes = pick(economy["offer_tonnes"], seed, "tonnes", key, day)
        shortage = world["stocks"]["dest_cap_t"] - market.dest_t[key]
        if min(market.source_t[key], shortage) < tonnes:
            continue
        kind = "standard"
        express = (
            economy["express_chance_bp"]
            if market.express_chance_bp is None
            else market.express_chance_bp
        )
        urgent = (
            economy["urgent_chance_bp"]
            if market.urgent_chance_bp is None
            else market.urgent_chance_bp
        )
        km = distance(lane["origin"], lane["dest"])
        if not lane["backhaul"]:
            if km <= 450 and chance(urgent * 100, seed, "urgent", key, day):
                kind = "urgent"
            elif chance(express * 100, seed, "express", key, day):
                kind = "express"
        price = freight_price(
            content,
            km,
            tonnes,
            lane["rate"],
            apply_bp(multiplier_bp(content, market, key), market.demand_bp),
            kind=kind,
        )
        offer_id = f"{key}:{day}"
        market.offers[offer_id] = Offer(
            offer_id,
            key,
            lane["origin"],
            lane["dest"],
            lane["trailer"],
            tonnes,
            km,
            price,
            kind,
            lane["backhaul"],
            day + economy["offer_life_days"],
        )


def advance(content: Content, market: Market, day: int) -> None:
    """Bring the market up to ``day``. Idempotent for a day already processed."""
    while market.day < day:
        market.day += 1
        market.offers = {k: o for k, o in market.offers.items() if o.expires_day > market.day}
        _advance_stocks(content, market, market.day)
        _publish(content, market, market.day)


def local_offer(content: Content, market: Market, node: str, payload_t: int) -> Offer:
    """Always available, so there is never a state without work."""
    economy = content["economy"]
    price = freight_price(
        content,
        economy["local_km"],
        payload_t,
        economy["local_rate"],
        market.demand_bp,
        kind="local",
    )
    return Offer(
        f"local:{node}",
        "local",
        node,
        node,
        None,
        payload_t,
        economy["local_km"],
        price,
        "local",
        False,
        market.day + 1,
    )


def take(market: Market, offer: Offer) -> None:
    if offer.kind == "local":
        return
    del market.offers[offer.id]
    market.source_t[offer.lane] = max(0, market.source_t[offer.lane] - offer.tonnes)
    market.dest_t[offer.lane] += offer.tonnes


def give_back(market: Market, offer: Offer) -> None:
    if offer.kind == "local":
        return
    market.source_t[offer.lane] += offer.tonnes
    market.dest_t[offer.lane] = max(0, market.dest_t[offer.lane] - offer.tonnes)
