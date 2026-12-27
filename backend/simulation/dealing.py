"""The used-truck market and selling, built on the negotiation engine."""

from . import negotiation, valuation
from .common import advance_clock, award, get_truck, idle_truck
from .content import Content
from .errors import present, require
from .money import apply_bp
from .negotiation import Facts, Session
from .ownership import add_truck, can_purchase, can_sell, has_room
from .rng import between, chance, pick, roll
from .state import Game, Listing
from .vehicles import COMPONENTS, Truck

LISTING_DAYS = 3


def market_bp(game: Game, model: str, day: int) -> int:
    """A per-model price index that moves every three days within 0.92..1.08."""
    return between(9_200, 10_800, game.seed, "index", model, day // LISTING_DAYS)


def used_listings(content: Content, game: Game) -> list[tuple[str, Truck]]:
    period = game.day // LISTING_DAYS
    found = []
    for index in range(3):
        listing_id = f"used:{period}:{index}"
        if listing_id not in game.sold_listings:
            found.append((listing_id, used_truck(content, game.seed, listing_id, game.day)))
    return found


def used_truck(content: Content, seed: int, listing_id: str, day: int) -> Truck:
    model = "zagros420" if chance(200_000, seed, listing_id, "model") else "kavir380"
    node = pick(["ISF", "YZD", "KRM", "SHZ"], seed, listing_id, "node")
    condition = {n: between(5_500, 9_000, seed, listing_id, n) for n in COMPONENTS}
    defects = [
        code
        for code in sorted(content["negotiation"]["defects"])
        if chance(200_000, seed, listing_id, code)
    ]
    odometer = between(100, 400, seed, listing_id, "km") * 1000
    return Truck(0, model, node, condition, None, "used", odometer, day, {}, defects)


def open_listing(content: Content, game: Game, listing_id: str) -> Session:
    """Reopening returns the same session. After a failed talk, wait for the cooldown."""
    require(game.stage >= 2, "STAGE_TOO_LOW")
    listing = present(
        dict(used_listings(content, game)).get(listing_id), "LISTING_UNAVAILABLE", listing_id
    )
    cooldown = content["negotiation"]["cooldown_days"]
    session = game.sessions.get(listing_id)
    if session is not None:
        finished = session.state in ("ended", "declined", "expired")
        if not finished or game.day < session.expires_minute // 1440 + cooldown:
            return session
    seed = negotiation.listing_seed(game.seed, listing_id)
    session = negotiation.open_buy(
        content,
        Facts.of(listing),
        seed,
        listing.created_day,
        market_bp=market_bp(game, listing.model, listing.created_day),
    )
    session.expires_minute = game.minute
    game.sessions[listing_id] = session
    return session


def negotiate(
    content: Content, game: Game, key: str, turn: int, choice: str, amount: int | None = None
) -> Session:
    require(key in game.sessions, "NO_SUCH_NEGOTIATION", key)
    session = game.sessions[key]
    require(turn == session.turn, "STALE_TURN", f"expected {session.turn}")
    require(choice in negotiation.choices(content, session), "OPTION_NOT_ALLOWED", choice)
    minutes = 0
    if choice.startswith("inspect:"):
        spec = content["negotiation"]["inspection"][choice.split(":")[1]]
        game.wallet.spend("inspection", spec["cost"])
        minutes = spec["minutes"]
    negotiation.act(content, session, turn, choice, amount)
    session.expires_minute = game.minute
    if minutes:
        advance_clock(content, game, minutes)
    return session


def _agreed(content: Content, game: Game, key: str, turn: int, kind: str) -> Session:
    require(key in game.sessions, "NO_SUCH_NEGOTIATION", key)
    session = game.sessions[key]
    require(session.kind == kind and turn == session.turn, "STALE_TURN")
    require(session.state == "agreed", "STATE_CONFLICT", session.state)
    lifetime = content["negotiation"]["agreement_hours"] * 60
    if game.minute - session.expires_minute > lifetime:
        session.state = "expired"
        require(False, "AGREEMENT_EXPIRED")
    return session


def confirm_purchase(content: Content, game: Game, key: str, turn: int) -> Truck:
    session = _agreed(content, game, key, turn, "buy")
    require(key not in game.sold_listings, "LISTING_UNAVAILABLE", key)
    can_purchase(game)
    has_room(content, game)
    fee = apply_bp(session.agreed, content["economy"]["transfer_bp"])
    game.wallet.spend("truck_purchase", session.agreed + fee)
    facts = session.facts.truck
    truck = add_truck(
        game,
        facts.model,
        facts.node,
        facts.condition,
        acquired="used",
        odometer_km=facts.odometer_km,
        defects=tuple(facts.defects),
    )
    game.known_defects[truck.id] = set(session.known)
    game.sold_listings.add(key)
    session.state = "settled"
    session.turn += 1
    return truck


def estimate(content: Content, game: Game, truck_id: int) -> int:
    """Value based only on what the player knows."""
    truck = get_truck(game, truck_id)
    return valuation.value(
        content,
        truck,
        game.day,
        market_bp=market_bp(game, truck.model, game.day),
        known_defects=game.known_defects.get(truck_id, set()),
    )


def list_truck(
    content: Content, game: Game, truck_id: int, asking: int, disclose: set[str] | None = None
) -> None:
    truck = idle_truck(game, truck_id)
    can_sell(game, truck_id)
    step = content["negotiation"]["price_step"]
    require(asking > 0 and asking % step == 0, "BAD_AMOUNT", str(asking))
    known = game.known_defects.get(truck_id, set())
    require((disclose or set()) <= known, "UNKNOWN_DEFECT")
    truck.status = "listed"
    game.listings[truck_id] = Listing(asking, set(disclose or set()))


def delist(game: Game, truck_id: int) -> None:
    require(truck_id in game.listings, "NOT_LISTED")
    del game.listings[truck_id]
    game.trucks[truck_id].status = "idle"  # talks are kept: relisting cannot reset them


def next_buyer(content: Content, game: Game, truck_id: int) -> str | None:
    """At most one new buyer per day; overpricing makes buyers rarer."""
    require(truck_id in game.listings, "NOT_LISTED")
    listing, truck = game.listings[truck_id], game.trucks[truck_id]
    key = f"sale:{truck_id}:{game.day}"
    existing = game.sessions.get(key)
    if existing is not None:
        seen = existing.facts.truck
        if seen.condition == truck.condition and seen.defects == truck.defects:
            return key
        del game.sessions[key]
    fair = estimate(content, game, truck_id)
    ppm = 800_000 if listing.asking <= fair else 500_000
    if listing.asking > apply_bp(fair, 11_500):
        ppm = 200_000
    if not chance(ppm, game.seed, "buyer", truck_id, game.day):
        return None
    index = market_bp(game, truck.model, game.day)
    session = negotiation.open_sell(
        content,
        Facts.of(truck),
        roll(game.seed, "sale", truck_id, game.day),
        game.day,
        listing.asking,
        player_known=game.known_defects.get(truck_id, set()),
        disclosed=listing.disclosed,
        market_bp=index,
    )
    session.expires_minute = game.minute
    listing.inquiries += 1
    if session.concealed_found and not listing.penalised:
        game.reputation = max(0, game.reputation - 500)
        listing.penalised = True
    game.sessions[key] = session
    return key


def confirm_sale(
    content: Content, game: Game, key: str, turn: int, *, basis: int | None = None
) -> int:
    session = _agreed(content, game, key, turn, "sell")
    truck_id = session.facts.truck.id
    require(truck_id in game.listings, "NOT_LISTED")
    can_sell(game, truck_id)
    truck, economy = game.trucks[truck_id], content["economy"]
    fees = apply_bp(session.agreed, economy["transfer_bp"] + economy["sale_commission_bp"])
    proceeds = session.agreed - fees
    game.wallet.receive("truck_sale", proceeds)
    game.wallet.repay_from_sale()
    if basis is not None and proceeds > basis:
        award(content, game, "first_resale_profit")
    if truck.trailer:
        game.spare_trailers.append((truck.trailer, truck.node))
    del game.trucks[truck_id]  # fitted parts simply return to the locker
    del game.listings[truck_id]
    game.known_defects.pop(truck_id, None)
    game.history.append((game.minute, "sold", truck.model, truck_id))
    for other in [
        k
        for k, s in game.sessions.items()
        if s.kind == "sell" and s.facts.truck.id == truck_id and k != key
    ]:
        del game.sessions[other]
    session.state = "settled"
    session.turn += 1
    return proceeds
