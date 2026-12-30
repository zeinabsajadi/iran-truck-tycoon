"""Commands for finding work and running a trip."""

from . import market, progression, roads, travel
from .common import advance_clock, at_truck, award
from .content import Content
from .errors import present, require
from .incidents import definition, probability_ppm, schedule
from .market import Offer
from .money import BP, apply_bp, div_round, round_down
from .rng import chance
from .state import Game
from .trip import Result, Trip, build_legs, judge, leg_minutes
from .vehicles import Truck, wear

CITIES = {"ISF", "YZD", "KRM", "SHZ"}


def _reachable(content: Content, game: Game, truck: Truck, offer: Offer) -> bool:
    if offer.kind not in ("express", "urgent"):
        return True
    economy = content["economy"]
    return bool(
        game.reputation >= economy["express_min_reputation"]
        and roads.distance(truck.node, offer.origin) <= economy["express_reach_km"]
    )


def offers_for(content: Content, game: Game, truck_id: int) -> list[Offer]:
    truck = game.trucks[truck_id]
    # Local yard work needs no trailer, so there is never a state without a job.
    found = [
        o
        for o in game.market.offers.values()
        if o.trailer == truck.trailer and _reachable(content, game, truck, o)
    ]
    if truck.node in content["world"]["local_nodes"]:
        payload = content["vehicles"]["trucks"][truck.model]["payload_t"]
        found.append(market.local_offer(content, game.market, truck.node, payload))
    return found


def terms(content: Content, game: Game, truck: Truck, offer: Offer) -> tuple[int, int]:
    """(cargo tonnes, price) for this truck, including shipper trust."""
    cargo = min(offer.tonnes, content["vehicles"]["trucks"][truck.model]["payload_t"])
    trust = min(900, game.trust.get(offer.dest, 0) // 5 * 300)
    price = apply_bp(div_round(offer.price * cargo, offer.tonnes), BP + trust)
    return cargo, round_down(price, 10_000)


def accept(content: Content, game: Game, truck_id: int, offer_id: str) -> Trip:
    require(game.trip is None, "TRIP_ACTIVE")
    truck = at_truck(game, truck_id)
    offer = present(
        next((o for o in offers_for(content, game, truck_id) if o.id == offer_id), None),
        "OFFER_UNAVAILABLE",
        offer_id,
    )
    cargo, price = terms(content, game, truck, offer)
    market.take(game.market, offer)
    game.trip = Trip(game.next_trip_id, truck_id, offer, cargo, price)
    game.next_trip_id += 1
    return game.trip


def cancel(content: Content, game: Game) -> None:
    trip = present(game.trip, "STATE_CONFLICT")
    require(trip.state == "prepared", "STATE_CONFLICT")
    economy = content["economy"]
    game.wallet.charge("cancel_penalty", apply_bp(trip.price, economy["cancel_penalty_bp"]))
    game.reputation = progression.update_reputation(content, game.reputation, "score_cancel")
    market.give_back(game.market, trip.offer)
    game.trip = None


def depart(
    content: Content, game: Game, pace: str = "normal", route: str = "main", reserve: bool = True
) -> None:
    """Never blocked by lack of money: the advance pays first, then cash, then debt."""
    trip = present(game.trip, "STATE_CONFLICT")
    require(trip.state == "prepared", "STATE_CONFLICT")
    economy = content["economy"]
    require(pace in economy["pace"], "UNKNOWN_PACE", pace)
    truck = game.trucks[trip.truck_id]
    require(trip.offer.kind == "local" or truck.trailer == trip.offer.trailer, "TRAILER_MISMATCH")
    trip.pace, trip.route, trip.reserve = pace, route, reserve
    trip.legs = build_legs(content, truck, trip.offer, route)
    trip.advance_paid = apply_bp(trip.price, economy["advance_bp"])
    game.wallet.advance(trip.advance_paid)
    for leg in trip.legs:
        ml = travel.fuel_ml(
            content, truck, leg.km, trip.cargo_t if leg.loaded else 0, pace, leg.road_bp
        )
        game.wallet.charge("fuel", travel.fuel_cost(content, ml))
        game.wallet.charge("toll", leg.km * leg.toll_per_km)
    trip.plan = schedule(content, game.seed, trip.id, len(trip.legs))
    trip.state, truck.status = "en_route", "on_trip"
    trip.turn += 1


def _finish_leg(content: Content, game: Game, trip: Trip) -> None:
    leg = trip.legs[trip.leg_index]
    wear(
        content,
        game.trucks[trip.truck_id],
        leg.km,
        loaded=leg.loaded,
        pace=trip.pace,
        road_bp=leg.wear_bp,
    )
    trip.leg_index += 1


def advance(content: Content, game: Game) -> str | None:
    """Run until the next incident (returns its code) or arrival (returns None)."""
    trip = present(game.trip, "STATE_CONFLICT")
    require(trip.state == "en_route", "STATE_CONFLICT")
    truck = game.trucks[trip.truck_id]
    trip.turn += 1
    while trip.plan:
        leg_index, _, code = trip.plan.pop(0)
        while trip.leg_index < leg_index:
            _finish_leg(content, game, trip)
        event = definition(content, code)
        if (
            event["kind"] in trip.used_slots
            or (event.get("rush_only") and trip.pace != "rush")
            or (event.get("no_reserve_only") and trip.reserve)
        ):
            continue
        leg = trip.legs[leg_index]
        ppm = probability_ppm(
            content,
            event,
            truck,
            leg.km,
            pace=trip.pace,
            loaded=leg.loaded,
            hazard_bp=trip.hazard_bp,
        )
        if chance(ppm, game.seed, "event", trip.id, leg_index, code):
            trip.used_slots.append(event["kind"])
            trip.pending, trip.state = code, "awaiting_decision"
            return code
    while trip.leg_index < len(trip.legs):
        _finish_leg(content, game, trip)
    _settle(content, game, trip)
    return None


def choose(content: Content, game: Game, option_id: str) -> None:
    trip = present(game.trip, "STATE_CONFLICT")
    require(trip.state == "awaiting_decision", "STATE_CONFLICT")
    pending = present(trip.pending, "STATE_CONFLICT")
    options = definition(content, pending)["options"]
    option = present(
        next((o for o in options if o["id"] == option_id), None), "OPTION_NOT_ALLOWED", option_id
    )
    truck = game.trucks[trip.truck_id]
    leg = trip.legs[trip.leg_index]
    game.wallet.charge("incident", option["cost"])
    minutes = option["minutes"]
    for name, floor in option.get("set_min", {}).items():
        truck.condition[name] = max(truck.condition[name], floor)
    for name, delta in option.get("add", {}).items():
        truck.condition[name] = max(500, min(BP, truck.condition[name] + delta))
    trip.hazard_bp = apply_bp(trip.hazard_bp, option.get("hazard_bp", BP))
    if "speed_bp" in option:
        remaining = trip.legs[trip.leg_index :]
        minutes += (
            sum(
                leg_minutes(content, truck, r, trip.pace, option["speed_bp"])
                - leg_minutes(content, truck, r, trip.pace)
                for r in remaining
            )
            // 2
        )
    extra_km = option.get("extra_km", 0)
    if extra_km:
        ml = travel.fuel_ml(content, truck, extra_km, trip.cargo_t if leg.loaded else 0, trip.pace)
        game.wallet.charge("fuel", travel.fuel_cost(content, ml))
        game.wallet.charge("toll", extra_km * leg.toll_per_km)
        leg.km += extra_km
    if chance(option.get("damage_chance_bp", 0) * 100, game.seed, "damage", trip.id):
        trip.damage_bp = option["damage_bp"]
    if leg.loaded:
        trip.delay_loaded += minutes
    else:
        trip.delay_empty += minutes
    trip.pending, trip.state = None, "en_route"
    trip.turn += 1


def _settle(content: Content, game: Game, trip: Trip) -> None:
    economy, truck = content["economy"], game.trucks[trip.truck_id]
    empty = trip.delay_empty + sum(
        leg_minutes(content, truck, leg, trip.pace) for leg in trip.legs if not leg.loaded
    )
    loaded = trip.delay_loaded + sum(
        leg_minutes(content, truck, leg, trip.pace) for leg in trip.legs if leg.loaded
    )
    local = trip.offer.kind == "local"
    load = 60 * economy["local_load_hours" if local else "load_hours"]
    game.wallet.charge("road", travel.road_cost(content, empty + loaded))
    game.wallet.charge("service", sum(leg.km for leg in trip.legs) * economy["service_per_km"])
    window = travel.delivery_window(content, trip.offer.km, trip.offer.kind)
    outcome, gross, penalty = judge(content, trip.price, loaded + load, window, trip.damage_bp)
    commission = apply_bp(gross, economy["commission_bp"])
    repaid = game.wallet.settle(
        gross=gross,
        commission=commission,
        penalty=penalty,
        advance=trip.advance_paid,
        repayment_bp=economy["repayment_bp"],
    )
    truck.node = game.location = trip.offer.dest
    truck.status = "idle"
    game.reputation = progression.update_reputation(content, game.reputation, f"score_{outcome}")
    game.revenue += gross
    _record_progress(content, game, trip, outcome)
    game.last_result = Result(outcome, gross, commission, penalty, repaid, loaded + load, window)
    game.trip = None
    advance_clock(content, game, empty + loaded + load)
    game.stage = progression.stage(
        content, game.stage, game.deliveries, game.reputation, game.revenue
    )


def _record_progress(content: Content, game: Game, trip: Trip, outcome: str) -> None:
    if outcome == "failed":
        game.failures += 1
        game.on_time_streak = 0
        return
    game.deliveries += 1
    award(content, game, "first_delivery")
    game.cities |= CITIES & {trip.offer.origin, trip.offer.dest}
    if game.cities == CITIES:
        award(content, game, "all_cities")
    loaded_km = trip.offer.km
    game.clean_km = 0 if "major" in trip.used_slots else game.clean_km + loaded_km
    if game.clean_km >= 10_000:
        award(content, game, "clean_10000km")
    if outcome != "on_time":
        game.on_time_streak = 0
        return
    game.on_time_streak += 1
    game.trust[trip.offer.dest] = game.trust.get(trip.offer.dest, 0) + 1
    if game.on_time_streak >= 10:
        award(content, game, "ten_on_time")
    economy, account = content["economy"], game.account
    account.km_on_time += loaded_km
    reached = account.km_on_time // economy["coin_per_km_milestone"]
    account.earned += (reached - account.milestones) * economy["coin_milestone_reward"]
    account.milestones = reached


def pass_day(content: Content, game: Game) -> None:
    """One idle day. Road expenses are never charged for the same period."""
    require(game.trip is None, "TRIP_ACTIVE")
    game.wallet.charge("idle_day", content["economy"]["idle_day_cost"])
    advance_clock(content, game, 1440)


def travel_to(content: Content, game: Game, node: str) -> None:
    """The owner goes to another city by bus. Mandatory, so it can never strand a player."""
    require(game.trip is None, "TRIP_ACTIVE")
    require(node in content["world"]["nodes"], "UNKNOWN_NODE", node)
    km = roads.distance(game.location, node)
    if not km:
        return
    economy = content["economy"]
    game.wallet.charge("fare", km * economy["travel_fare_per_km"])
    game.location = node
    advance_clock(content, game, travel.driving_minutes(content, km, economy["travel_speed_kmh"]))
