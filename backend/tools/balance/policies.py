"""Scripted players. They decide; every price, cost and outcome comes from ``simulation``."""

from dataclasses import dataclass

from simulation import dealing, haulage, market, negotiation, ownership, roads, travel, trip
from simulation.content import Content
from simulation.errors import RuleError
from simulation.market import Offer
from simulation.state import Game
from simulation.vehicles import Truck

CHOICES = {
    "careful": {
        "puncture": "repair",
        "engine_fault": "tow",
        "road_closure": "detour",
        "weather": "stop",
        "traffic": "wait",
        "inspection": "comply",
        "cargo_shift": "secure",
        "fuel_shortage": "wait",
    },
    "balanced": {
        "puncture": "patch",
        "engine_fault": "field",
        "road_closure": "detour",
        "weather": "stop",
        "traffic": "wait",
        "inspection": "comply",
        "cargo_shift": "secure",
        "fuel_shortage": "premium",
    },
    "aggressive": {
        "puncture": "patch",
        "engine_fault": "limp",
        "road_closure": "detour",
        "weather": "drive",
        "traffic": "side_road",
        "inspection": "hurry",
        "cargo_shift": "continue",
        "fuel_shortage": "premium",
    },
}
REPAIR_BELOW = {"careful": (6_800, False), "balanced": (5_800, False), "aggressive": (4_200, True)}
THIN_SLACK_PENALTY_BP = {"careful": 3_000, "balanced": 800, "aggressive": 200}


@dataclass(frozen=True)
class Plan:
    strategy: str = "balanced"
    buy_truck: str | None = None  # cash | coins
    buy_parts: str | None = None  # cash | coins
    keep_old_truck: bool = False
    wait_for_better: bool = False
    force_pace: str | None = None  # experiment: isolate the effect of pace
    switch_margin_bp: int = 2_000  # how much better another truck's job must be to switch


@dataclass(frozen=True)
class Candidate:
    truck_id: int
    offer: Offer
    pace: str
    route: str
    score: int
    fare_km: int


def pace_for(
    content: Content,
    game: Game,
    strategy: str,
    truck_id: int,
    offer: Offer,
    forced: str | None = None,
) -> str:
    if forced:
        return forced
    if strategy == "careful":
        return "careful"
    if strategy == "aggressive":
        return "rush"
    if offer.kind in ("express", "urgent"):
        cargo, price = haulage.terms(content, game, game.trucks[truck_id], offer)
        normal = trip.quote(content, game.trucks[truck_id], offer, price, cargo, "normal")
        return "normal" if normal.slack_minutes >= 60 else "rush"
    return "normal"


def evaluate(
    content: Content,
    game: Game,
    strategy: str,
    truck_id: int,
    offer: Offer,
    forced: str | None = None,
) -> Candidate:
    truck = game.trucks[truck_id]
    cargo, price = haulage.terms(content, game, truck, offer)
    pace = pace_for(content, game, strategy, truck_id, offer, forced)
    fare_km = roads.distance(game.location, truck.node)
    fare = fare_km * content["economy"]["travel_fare_per_km"]
    fare_minutes = travel.driving_minutes(content, fare_km, content["economy"]["travel_speed_kmh"])
    routes = ["main"] + (["old"] if roads.has_old_road(offer.origin, offer.dest) else [])
    best: Candidate | None = None
    for route in routes:
        quote = trip.quote(content, truck, offer, price, cargo, pace, route)
        net = quote.economic_result - fare
        if quote.slack_minutes < 0:
            outcome = trip.judge(content, price, -quote.slack_minutes, 0, 0)
            net -= price - outcome[1] + outcome[2] if outcome[0] != "failed" else price
        elif quote.slack_minutes < 120:
            net -= price * THIN_SLACK_PENALTY_BP[strategy] // 10_000
        score = net * 1440 // (quote.total_minutes + fare_minutes + 720)
        if best is None or score > best.score:
            best = Candidate(truck_id, offer, pace, route, score, fare_km)
    assert best is not None  # noqa: S101 - routes is never empty
    return best


def candidates(content: Content, game: Game, plan: Plan) -> list[Candidate]:
    return [
        evaluate(content, game, plan.strategy, truck.id, offer, plan.force_pace)
        for truck in game.trucks.values()
        if truck.status == "idle"
        for offer in haulage.offers_for(content, game, truck.id)
    ]


def choose_job(content: Content, game: Game, plan: Plan) -> tuple[Candidate, list[Candidate]]:
    found = candidates(content, game, plan)
    waited = 0
    while plan.wait_for_better and waited < 2 and not _good_enough(content, game, found):
        haulage.pass_day(content, game)
        found = candidates(content, game, plan)
        waited += 1
    return pick_best(content, game, plan, found), found


def pick_best(content: Content, game: Game, plan: Plan, found: list[Candidate]) -> Candidate:
    """Prefer the truck the owner is standing next to unless another is clearly better."""
    best = max(found, key=lambda c: c.score)
    here = [c for c in found if c.fare_km == 0]
    if not here or best.fare_km == 0:
        return best
    local = max(here, key=lambda c: c.score)
    needed = local.score + abs(local.score) * plan.switch_margin_bp // 10_000
    return best if best.score > needed else local


def _good_enough(content: Content, game: Game, found: list[Candidate]) -> bool:
    best = max(found, key=lambda c: c.score).offer
    if best.kind in ("express", "urgent"):
        return True
    return best.kind != "local" and market.multiplier_bp(content, game.market, best.lane) >= 10_300


def incident_choice(strategy: str, code: str, truck: Truck) -> str:
    if code == "engine_fault" and strategy == "careful" and truck.condition["engine"] >= 7_000:
        return "field"
    if code == "engine_fault" and strategy == "aggressive" and truck.condition["engine"] < 4_000:
        return "field"
    return CHOICES[strategy][code]


def maintain(content: Content, game: Game, strategy: str) -> None:
    threshold, patched = REPAIR_BELOW[strategy]
    for truck in list(game.trucks.values()):
        if truck.status != "idle" or truck.node != game.location:
            continue
        for component, level in list(truck.condition.items()):
            if level < threshold:
                try:
                    ownership.repair(content, game, truck.id, component, patched=patched)
                except RuleError:
                    pass  # cannot afford it yet


def shop(content: Content, game: Game, plan: Plan) -> None:
    if game.stage < 2:
        return
    if plan.buy_parts:
        _buy_parts(content, game, plan.buy_parts)
    if plan.buy_truck:
        _buy_truck(content, game, plan)


def _buy_parts(content: Content, game: Game, pay: str) -> None:
    for code in ("eco", "gear", "tyres", "cooling"):
        price = content["vehicles"]["parts"][code]["cash"]
        if code in ownership.owned_parts(game):
            continue
        if pay == "cash" and game.wallet.cash < price + 25_000_000:
            continue
        try:
            ownership.buy_part(content, game, code, pay)
        except RuleError:
            continue
    best = max(game.trucks.values(), key=lambda t: (t.model == "zagros420", -t.id))
    _strip_other_trucks(game, best.id)
    for code in sorted(ownership.owned_parts(game)):
        if best.status == "idle" and code not in best.parts.values():
            try:
                ownership.fit_part(content, game, best.id, code)
            except RuleError:
                pass


def _strip_other_trucks(game: Game, keep: int) -> None:
    """A part is one object: take it off other trucks first. Only possible where they stand."""
    for truck in game.trucks.values():
        if truck.id != keep and truck.status == "idle" and truck.node == game.location:
            for slot in list(truck.parts):
                ownership.remove_part(game, truck.id, slot)


def _buy_truck(content: Content, game: Game, plan: Plan) -> None:
    pay = plan.buy_truck or "cash"
    if not any(t.model == "zagros420" for t in game.trucks.values()):
        price = content["vehicles"]["trucks"]["zagros420"]["showroom_cash"]
        if pay == "cash" and game.wallet.cash < price + 15_000_000:
            return
        try:
            new = ownership.buy_showroom(content, game, "zagros420", pay)
        except RuleError:
            return
        old = game.trucks[min(game.trucks)]
        if plan.keep_old_truck:
            try:
                ownership.buy_trailer(content, game, "flatbed")
                ownership.couple(game, new.id, "flatbed")
            except RuleError:
                _move_trailer(game, old.id, new.id)
        else:
            _move_trailer(game, old.id, new.id)
    if not plan.keep_old_truck:
        _sell_old(content, game)


def _move_trailer(game: Game, old: int, new: int) -> None:
    truck = game.trucks[old]
    kind = truck.trailer
    if kind and truck.node == game.trucks[new].node == game.location:
        ownership.uncouple(game, old)
        ownership.couple(game, new, kind)


def _sell_old(content: Content, game: Game) -> None:
    """Trade up: sell the old tractor, which has no trailer, through real negotiation."""
    old = [t for t in game.trucks.values() if t.model == "kavir380" and t.status == "idle"]
    if not old:
        return
    try:
        ownership.can_sell(game, old[0].id)
        sell_truck(content, game, old[0].id)
    except RuleError:
        return


def sell_truck(content: Content, game: Game, truck_id: int, *, basis: int | None = None) -> int:
    """List at 108% of the known value; counter once, then accept."""
    step = content["negotiation"]["price_step"]
    fair = dealing.estimate(content, game, truck_id)
    dealing.list_truck(content, game, truck_id, fair * 108 // 100 // step * step)
    for _ in range(20):
        key = dealing.next_buyer(content, game, truck_id)
        if key is None:
            haulage.pass_day(content, game)
            continue
        session = game.sessions[key]
        if session.state == "active" and session.offers_used == 0:
            counter = max(session.current + step, session.current * 104 // 100 // step * step)
            dealing.negotiate(content, game, key, session.turn, "offer", counter)
        if session.state == "active":
            dealing.negotiate(content, game, key, session.turn, "accept")
        if session.state == "agreed":
            return dealing.confirm_sale(content, game, key, session.turn, basis=basis)
        haulage.pass_day(content, game)
    dealing.delist(game, truck_id)
    return 0


def buy_used(content: Content, game: Game, listing_id: str) -> tuple[int, int] | None:
    """Inspect, argue every fault, then offer upwards. Returns (truck id, total paid)."""
    step = content["negotiation"]["price_step"]
    session = dealing.open_listing(content, game, listing_id)
    dealing.negotiate(content, game, listing_id, session.turn, "inspect:full")
    for choice in negotiation.choices(content, session):
        if choice.startswith("cite:") and session.state == "active":
            dealing.negotiate(content, game, listing_id, session.turn, choice)
    offer = session.current * 85 // 100 // step * step
    while session.state == "active":
        dealing.negotiate(content, game, listing_id, session.turn, "offer", offer)
        offer = (offer + session.current) // 2 // step * step + step
    if session.state != "agreed":
        return None
    before = game.wallet.cash
    truck = dealing.confirm_purchase(content, game, listing_id, session.turn)
    return truck.id, before - game.wallet.cash
