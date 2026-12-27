"""One trip: its legs, pending incident and settlement figures."""

from dataclasses import dataclass, field

from . import roads, travel
from .content import Content
from .errors import require
from .market import Offer
from .money import BP, apply_bp, div_round
from .vehicles import Truck


@dataclass
class Leg:
    km: int
    loaded: bool
    road_bp: int = BP  # fuel factor
    wear_bp: int = BP
    toll_per_km: int = 0


@dataclass
class Trip:
    id: int
    truck_id: int
    offer: Offer
    cargo_t: int
    price: int
    state: str = "prepared"  # prepared | en_route | awaiting_decision | settled | cancelled
    pace: str = "normal"
    route: str = "main"
    reserve: bool = True
    legs: list[Leg] = field(default_factory=list)
    plan: list[tuple[int, int, str]] = field(default_factory=list)
    leg_index: int = 0
    pending: str | None = None
    used_slots: list[str] = field(default_factory=list)
    hazard_bp: int = BP
    speed_bp: int = BP
    delay_empty: int = 0
    delay_loaded: int = 0
    damage_bp: int = 0
    advance_paid: int = 0
    turn: int = 0


@dataclass(frozen=True)
class Result:
    outcome: str  # on_time | late | failed
    gross: int
    commission: int
    penalty: int
    repaid: int
    elapsed_minutes: int
    window_minutes: int


def build_legs(content: Content, truck: Truck, offer: Offer, route: str) -> list[Leg]:
    economy = content["economy"]
    require(route in ("main", "old"), "UNKNOWN_ROUTE", route)
    legs = []
    empty_km = roads.distance(truck.node, offer.origin)
    if empty_km:
        legs.append(Leg(empty_km, False, toll_per_km=economy["toll_per_km"]))
    old = route == "old"
    if old:
        require(roads.has_old_road(offer.origin, offer.dest), "NO_OLD_ROAD")
        factors = content["world"]["old_road"]
        legs.append(
            Leg(
                offer.km,
                True,
                factors["fuel_bp"],
                factors["wear_bp"],
                economy["old_road_toll_per_km"],
            )
        )
    else:
        legs.append(Leg(offer.km, True, toll_per_km=economy["toll_per_km"]))
    return legs


def leg_minutes(content: Content, truck: Truck, leg: Leg, pace: str, speed_bp: int = BP) -> int:
    speed = max(20, apply_bp(travel.speed_kmh(content, truck, pace), speed_bp))
    return travel.driving_minutes(content, leg.km, speed)


@dataclass(frozen=True)
class Quote:
    """The estimate shown to a player, and used by the simulator's policies."""

    price: int
    fuel: int
    toll: int
    service: int
    road: int
    commission: int
    wear: int
    travel_minutes: int
    total_minutes: int
    slack_minutes: int

    @property
    def cash_result(self) -> int:
        return self.price - self.fuel - self.toll - self.service - self.road - self.commission

    @property
    def economic_result(self) -> int:
        return self.cash_result - self.wear


def quote(
    content: Content,
    truck: Truck,
    offer: Offer,
    price: int,
    cargo_t: int,
    pace: str,
    route: str = "main",
) -> Quote:
    economy, model = content["economy"], content["vehicles"]["trucks"][truck.model]
    legs = build_legs(content, truck, offer, route)
    fuel = toll = service = wear = travel_total = loaded_minutes = 0
    wear_per_km = div_round(
        sum(
            economy["repair_cost_per_point"][n] // economy["wear_km_per_point"][n]
            for n in economy["wear_km_per_point"]
        ),
        1,
    )
    for leg in legs:
        ml = travel.fuel_ml(content, truck, leg.km, cargo_t if leg.loaded else 0, pace, leg.road_bp)
        fuel += travel.fuel_cost(content, ml)
        toll += leg.km * leg.toll_per_km
        service += leg.km * economy["service_per_km"]
        wear += apply_bp(
            leg.km * wear_per_km,
            economy["pace"][pace]["wear_bp"],
            model["wear_bp"],
            leg.wear_bp,
            BP if leg.loaded else economy["empty_wear_bp"],
        )
        minutes = leg_minutes(content, truck, leg, pace)
        travel_total += minutes
        if leg.loaded:
            loaded_minutes = minutes
    load = 60 * economy["local_load_hours" if offer.kind == "local" else "load_hours"]
    window = travel.delivery_window(content, offer.km, offer.kind)
    return Quote(
        price,
        fuel,
        toll,
        service,
        travel.road_cost(content, travel_total),
        apply_bp(price, economy["commission_bp"]),
        wear,
        travel_total,
        travel_total + load,
        window - (loaded_minutes + load),
    )


def judge(
    content: Content, price: int, elapsed: int, window: int, damage_bp: int
) -> tuple[str, int, int]:
    """Return (outcome, gross, penalty)."""
    economy = content["economy"]
    over = elapsed - window
    if over > window:
        return "failed", 0, apply_bp(price, economy["fail_penalty_bp"])
    damage = apply_bp(price, damage_bp)
    if over <= 0:
        return "on_time", price, damage
    hours = -(-over // 60)
    rate = min(economy["late_cap_bp"], hours * economy["late_bp_per_hour"])
    return "late", price, apply_bp(price, rate) + damage
