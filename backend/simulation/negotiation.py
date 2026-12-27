"""Deterministic negotiation for buying and selling used trucks.

This module receives ``Facts``, a frozen copy of a truck, so dialogue cannot change a vehicle.
Four layers stay separate: facts, seller knowledge, statements and inspection results.
"""

from dataclasses import dataclass, field

from .content import Content
from .errors import RuleError, present, require
from .money import BP, apply_bp, round_down, round_up
from .rng import chance, pick, roll, weighted
from .valuation import value
from .vehicles import COMPONENTS, Truck

EVADE_THRESHOLD = 8_000_000
CITE_PASS_BP = 8_000
CLUES = {
    "dealer": "چند تا کامیون فروخته.",
    "owner": "می‌گه خودش باهاش کار کرده.",
    "impatient": "انگار عجله داره.",
    "overconfident": "خیلی از ماشینش تعریف می‌کنه.",
    "cautious": "با حوصله جواب می‌ده.",
    "hard_bargainer": "اهل چونه‌زدنه.",
}


@dataclass(frozen=True)
class Facts:
    truck: Truck  # a private copy, never the live vehicle

    @staticmethod
    def of(truck: Truck) -> "Facts":
        return Facts(
            Truck(
                truck.id,
                truck.model,
                truck.node,
                dict(truck.condition),
                truck.trailer,
                truck.acquired,
                truck.odometer_km,
                truck.created_day,
                dict(truck.parts),
                list(truck.defects),
                truck.status,
            )
        )


@dataclass(frozen=True)
class Statement:
    component: str
    claim: str  # admit | deny | unknown | evade
    defect: str | None = None


@dataclass
class Session:
    kind: str  # buy | sell
    seed: int
    facts: Facts
    day: int
    counterpart: str  # temperament (buy) or buyer type (sell); never shown
    honesty: str  # buy only; never shown
    params: Content
    market_bp: int
    state: str = "active"  # active | agreed | settled | declined | ended | expired
    turn: int = 0
    patience: int = 0
    offers_used: int = 0
    current: int = 0
    previous: int = 0
    last_offer: int = 0
    reservation: int = 0  # seller floor or buyer ceiling; never shown
    agreed: int = 0
    seller_knowledge: frozenset[str] = frozenset()
    known: set[str] = field(default_factory=set)  # defects the player knows
    statements: list[Statement] = field(default_factory=list)
    cited: set[str] = field(default_factory=set)
    inspected_tier: int = 0
    messages: list[tuple[str, str, bool]] = field(default_factory=list)
    buyer_found: tuple[str, ...] = ()
    concealed_found: bool = False
    expires_minute: int = 0


def _say(
    content: Content,
    session: Session,
    key: str,
    *,
    part: str = "",
    price: int = 0,
    claim: bool = False,
) -> None:
    lines = content["negotiation"]["lines"][key]
    text = pick(lines, session.seed, "line", key, session.turn)
    part_fa = content["negotiation"]["parts_fa"].get(part, part)
    session.messages.append(("other", text.format(part=part_fa, price=f"{price:,}"), claim))


def _defects(content: Content) -> Content:
    return dict(content["negotiation"]["defects"])


def open_buy(
    content: Content,
    facts: Facts,
    seed: int,
    day: int,
    *,
    market_bp: int = BP,
    temperament: str | None = None,
    honesty: str | None = None,
) -> Session:
    config = content["negotiation"]
    temperament = temperament or pick(sorted(config["temperaments"]), seed, "temperament")
    honesty = honesty or weighted(config["honesty_shares_bp"], seed, "honesty")
    params = config["temperaments"][temperament]
    truck = facts.truck
    knowledge = frozenset(
        code
        for code in truck.defects
        if params["knows_all"] or chance(500_000, seed, "knows", code)
    )
    visible = {code for code in truck.defects if _defects(content)[code]["visible"]}
    step = config["price_step"]
    bias = BP + params["bias_bp"]
    own = apply_bp(value(content, truck, day, market_bp=market_bp, known_defects=knowledge), bias)
    reservation = round_up(apply_bp(own, params["reserve_bp"], BP - params["urgency_bp"]), step)
    presented = knowledge | visible if honesty == "honest" else visible
    shown = apply_bp(value(content, truck, day, market_bp=market_bp, known_defects=presented), bias)
    asking = max(reservation, round_up(apply_bp(shown, BP + params["markup_bp"]), step))
    session = Session(
        "buy",
        seed,
        facts,
        day,
        temperament,
        honesty,
        params,
        market_bp,
        patience=params["patience"],
        current=asking,
        previous=asking,
        reservation=reservation,
        seller_knowledge=knowledge,
        known=set(visible),
    )
    _say(content, session, "greet")
    if honesty == "honest":
        for code in sorted(knowledge):
            component = _defects(content)[code]["component"]
            session.known.add(code)
            session.statements.append(Statement(component, "admit", code))
            _say(content, session, "volunteer", part=component, claim=True)
    return session


def open_sell(
    content: Content,
    facts: Facts,
    seed: int,
    day: int,
    asking: int,
    *,
    player_known: set[str],
    disclosed: set[str],
    market_bp: int = BP,
    buyer: str | None = None,
) -> Session:
    config = content["negotiation"]
    buyer = buyer or weighted({k: v["weight"] for k, v in config["buyers"].items()}, seed, "buyer")
    params = config["buyers"][buyer]
    truck = facts.truck
    visible = {code for code in truck.defects if _defects(content)[code]["visible"]}
    found = set(truck.defects) if params["inspects"] else set()
    ceiling = round_down(
        apply_bp(
            value(
                content, truck, day, market_bp=market_bp, known_defects=visible | disclosed | found
            ),
            params["ratio_bp"],
            BP + params["urgency_bp"],
        ),
        config["price_step"],
    )
    opening = round_down(apply_bp(ceiling, params["opening_bp"]), config["price_step"])
    session = Session(
        "sell",
        seed,
        facts,
        day,
        buyer,
        "",
        params,
        market_bp,
        patience=params["patience"],
        current=opening,
        previous=opening,
        last_offer=asking,
        reservation=ceiling,
        known=set(player_known),
        buyer_found=tuple(sorted(found)),
        concealed_found=bool((found & player_known) - disclosed - visible),
    )
    _say(content, session, "buyer_greet")
    for code in session.buyer_found:
        _say(content, session, "buyer_found", part=_defects(content)[code]["component"])
    _say(content, session, "buyer_counter", price=opening)
    return session


def choices(content: Content, session: Session) -> list[str]:
    if session.state == "agreed":
        return ["withdraw"]
    if session.state != "active":
        return []
    result = ["offer", "accept", "decline"]
    if session.kind == "sell":
        return result
    asked = {s.component for s in session.statements}
    result += [f"ask:{c}" for c in COMPONENTS if c not in asked]
    if session.inspected_tier < 1:
        result.append("inspect:basic")
    if session.inspected_tier < 2:
        result.append("inspect:full")
    result += [f"cite:{d}" for d in sorted(session.known - session.cited)]
    truthful = {_defects(content)[d]["component"] for d in session.known}
    result += [
        f"confront:{s.component}"
        for s in session.statements
        if s.claim == "deny" and s.component in truthful
    ]
    return result


def _guard(content: Content, session: Session, turn: int, choice: str) -> None:
    require(turn == session.turn, "STALE_TURN", f"expected {session.turn}")
    require(choice in choices(content, session), "OPTION_NOT_ALLOWED", choice)


def act(
    content: Content, session: Session, turn: int, choice: str, amount: int | None = None
) -> None:
    """Apply one choice. Inspections are paid by the caller before calling this."""
    _guard(content, session, turn, choice)
    verb, _, argument = choice.partition(":")
    if verb == "offer":
        amount = present(amount, "AMOUNT_REQUIRED")
        step = content["negotiation"]["price_step"]
        require(amount > 0 and amount % step == 0, "BAD_AMOUNT", str(amount))
        (_offer_buy if session.kind == "buy" else _offer_sell)(content, session, amount)
    elif verb == "accept":
        _agree(content, session, session.current)
    elif verb in ("decline", "withdraw"):
        session.state = "declined"
    elif verb == "ask":
        _answer(content, session, argument)
    elif verb == "inspect":
        session.inspected_tier = 1 if argument == "basic" else 2
        session.known |= set(report(content, session)["defects"])
    elif verb in ("cite", "confront"):
        _discount(content, session, verb, argument)
    else:  # pragma: no cover - choices() cannot offer anything else
        raise RuleError("OPTION_NOT_ALLOWED", choice)
    session.turn += 1


def _answer(content: Content, session: Session, component: str) -> None:
    defects = _defects(content)
    known = sorted(d for d in session.seller_knowledge if defects[d]["component"] == component)
    if not known:
        session.statements.append(Statement(component, "unknown"))
        _say(content, session, "unknown", part=component, claim=True)
        return
    costly = max(defects[d]["repair_cost"] for d in known) >= EVADE_THRESHOLD
    if session.honesty == "fraudulent":
        session.statements.append(Statement(component, "deny"))
        _say(content, session, "deny", part=component, claim=True)
    elif session.honesty == "opportunistic" and costly:
        session.statements.append(Statement(component, "evade"))
        _say(content, session, "evade", part=component)
    else:
        for code in known:
            session.known.add(code)
            session.statements.append(Statement(component, "admit", code))
        _say(content, session, "admit", part=component, claim=True)


def _discount(content: Content, session: Session, verb: str, argument: str) -> None:
    defects = _defects(content)
    if verb == "cite":
        codes = [argument]
    else:
        codes = sorted(
            d for d in session.known - session.cited if defects[d]["component"] == argument
        )
        session.statements = [
            s for s in session.statements if not (s.component == argument and s.claim == "deny")
        ]
        session.statements.append(Statement(argument, "admit"))
    step = content["negotiation"]["price_step"]
    for code in codes:
        cut = round_down(apply_bp(defects[code]["repair_cost"], CITE_PASS_BP), step)
        session.cited.add(code)
        if code not in session.seller_knowledge:
            session.reservation = max(step, session.reservation - cut)
        session.previous = session.current
        session.current = max(session.reservation, session.current - cut)
    _say(content, session, "cite" if verb == "cite" else "confront")


def _agree(content: Content, session: Session, price: int) -> None:
    session.state, session.agreed = "agreed", price
    session.previous, session.current = session.current, price
    _say(content, session, "agree")


def _spend_patience(content: Content, session: Session, amount: int) -> None:
    session.patience = max(0, session.patience - amount)
    if session.state == "active" and (
        session.patience == 0 or session.offers_used >= content["negotiation"]["max_offers"]
    ):
        session.state = "ended"
        _say(content, session, "end")


def _offer_buy(content: Content, session: Session, offer: int) -> None:
    params, floor, step = session.params, session.reservation, content["negotiation"]["price_step"]
    repeated = bool(session.last_offer) and offer <= session.last_offer
    session.offers_used += 1
    session.last_offer = offer
    if offer >= session.current:
        _agree(content, session, session.current)
        return
    cost = 1 if repeated else 0
    if offer < apply_bp(floor, params["lowball_bp"]):
        _say(content, session, "lowball")
        _spend_patience(content, session, cost + 2)
        return
    threshold = session.current - apply_bp(session.current - floor, params["flex_bp"])
    if offer >= floor and offer >= threshold:
        _agree(content, session, offer)
        return
    drop = apply_bp(session.current - max(offer, floor), params["concession_bp"])
    session.previous = session.current
    session.current = max(floor, round_up(session.current - drop, step))
    _say(
        content, session, "final" if session.current == floor else "counter", price=session.current
    )
    _spend_patience(content, session, cost + 1)


def _offer_sell(content: Content, session: Session, ask: int) -> None:
    params, ceiling, step = (
        session.params,
        session.reservation,
        content["negotiation"]["price_step"],
    )
    repeated = session.offers_used > 0 and ask >= session.last_offer
    session.offers_used += 1
    session.last_offer = ask
    if ask <= session.current:
        _agree(content, session, session.current)
        return
    cost = 1 if repeated else 0
    if ask > apply_bp(ceiling, 2 * BP - params["lowball_bp"]):
        _say(content, session, "lowball")
        _spend_patience(content, session, cost + 2)
        return
    threshold = session.current + apply_bp(ceiling - session.current, params["flex_bp"])
    if ask <= ceiling and ask <= threshold:
        _agree(content, session, ask)
        return
    rise = apply_bp(min(ask, ceiling) - session.current, params["concession_bp"])
    session.previous = session.current
    session.current = min(ceiling, round_down(session.current + rise, step))
    _say(content, session, "buyer_counter", price=session.current)
    _spend_patience(content, session, cost + 1)


def report(content: Content, session: Session) -> Content:
    """What the paid inspection observed. Deterministic; never reports a fault that is absent."""
    if not session.inspected_tier:
        return {"components": {}, "defects": []}
    tier = "basic" if session.inspected_tier == 1 else "full"
    spec = content["negotiation"]["inspection"][tier]
    truck, width = session.facts.truck, spec["band"]
    components = {}
    for name in spec["components"]:
        true = truck.condition[name]
        low = true // width * width if width else true
        components[name] = [low, min(BP, low + width)]
    found = sorted(
        d
        for d in truck.defects
        if _defects(content)[d]["component"] in spec["components"]
        and _defects(content)[d]["tier"] <= spec["tier"]
    )
    return {"components": components, "defects": found}


def public_view(content: Content, session: Session) -> Content:
    """The only representation that may leave the server. No hidden attribute appears."""
    share = session.patience * 10 // max(1, session.params["patience"])
    return {
        "kind": session.kind,
        "state": session.state,
        "turn": session.turn,
        "clue": CLUES.get(session.counterpart, "") if session.kind == "buy" else "",
        "price": {"current": session.current, "previous": session.previous},
        "offers_left": content["negotiation"]["max_offers"] - session.offers_used,
        "mood": "calm" if share > 6 else "irritated" if share > 2 else "leaving",
        "messages": [{"speaker": s, "text_fa": t, "claim": c} for s, t, c in session.messages],
        "known_defects": sorted(session.known),
        "inspection": report(content, session),
        "choices": choices(content, session),
    }


def listing_seed(seed: int, listing_id: str) -> int:
    return roll(seed, "listing", listing_id)
