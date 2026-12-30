"""Trucks, trailers, parts, repairs and coins."""

from .common import advance_clock, at_truck, get_truck
from .content import Content
from .errors import require
from .money import BP, apply_bp
from .state import Account, Game
from .vehicles import Truck, patch, repair_cost


def can_purchase(game: Game) -> None:
    require(game.stage >= 2, "STAGE_TOO_LOW")
    require(game.wallet.payable == 0, "PAYABLE_OUTSTANDING")


def has_room(content: Content, game: Game) -> None:
    require(len(game.trucks) < content["economy"]["garage_limit"], "GARAGE_FULL")


def add_truck(
    game: Game,
    model: str,
    node: str,
    condition: dict[str, int],
    *,
    acquired: str,
    odometer_km: int = 0,
    trailer: str | None = None,
    defects: tuple[str, ...] = (),
) -> Truck:
    truck = Truck(
        game.next_truck_id,
        model,
        node,
        dict(condition),
        trailer,
        acquired,
        odometer_km,
        game.day,
        {},
        list(defects),
    )
    game.trucks[truck.id] = truck
    game.next_truck_id += 1
    game.history.append((game.minute, "acquired", f"{model}:{acquired}", truck.id))
    return truck


def spend_coins(account: Account, amount: int) -> None:
    """Coins earned in play are used before bought ones."""
    require(amount >= 0 and account.coins >= amount, "INSUFFICIENT_COINS")
    from_earned = min(account.earned, amount)
    account.earned -= from_earned
    account.bought -= amount - from_earned


def buy_showroom(content: Content, game: Game, model: str, pay_with: str) -> Truck:
    spec = content["vehicles"]["trucks"].get(model, {})
    require("showroom_cash" in spec, "NOT_IN_SHOWROOM", model)
    require(game.stage >= 2, "STAGE_TOO_LOW")
    has_room(content, game)
    starter: Truck | None = None
    if pay_with == "cash":
        can_purchase(game)
        game.wallet.spend("truck_purchase", spec["showroom_cash"])
    else:
        require(pay_with == "coins", "BAD_PAYMENT", pay_with)
        require(all(t.acquired != "coins" for t in game.trucks.values()), "ALREADY_OWNED")
        # Checked before any coins move: with a coin truck the gifted starter cannot be sold,
        # so a save that already sold it cannot take one.
        starter = next((t for t in game.trucks.values() if t.acquired == "grant"), None)
        require(starter is not None, "STARTER_SOLD")
        if not game.account.coin_truck:  # a later save claims its right for free
            spend_coins(game.account, spec["showroom_coins"])
            game.account.coin_truck = True
        if starter is not None and starter.id in game.listings:  # a pending sale is withdrawn
            del game.listings[starter.id]
            starter.status = "idle"
    condition = {
        name: content["vehicles"]["showroom_condition"]
        for name in ("engine", "gearbox", "chassis", "tyres")
    }
    return add_truck(game, model, game.location, condition, acquired=pay_with)


def buy_trailer(content: Content, game: Game, kind: str) -> None:
    require(kind in ("tipper", "flatbed"), "UNKNOWN_TRAILER", kind)
    can_purchase(game)
    game.wallet.spend("trailer_purchase", content["economy"]["trailer_price"])
    game.spare_trailers.append((kind, game.location))


def _trailer_free(game: Game, truck_id: int) -> None:
    """An accepted load was checked against this truck's trailer, so it may not change."""
    require(not (game.trip and game.trip.truck_id == truck_id), "TRUCK_BUSY", "load accepted")


def couple(game: Game, truck_id: int, kind: str) -> None:
    truck = at_truck(game, truck_id)
    _trailer_free(game, truck_id)
    require((kind, truck.node) in game.spare_trailers, "NO_TRAILER_HERE", kind)
    game.spare_trailers.remove((kind, truck.node))
    if truck.trailer:
        game.spare_trailers.append((truck.trailer, truck.node))
    truck.trailer = kind


def sell_trailer(content: Content, game: Game, kind: str, node: str) -> None:
    require((kind, node) in game.spare_trailers, "NO_TRAILER_HERE", kind)
    game.spare_trailers.remove((kind, node))
    economy = content["economy"]
    game.wallet.receive(
        "trailer_sale", apply_bp(economy["trailer_price"], economy["trailer_resale_bp"])
    )
    game.wallet.repay_from_sale()


def repair(
    content: Content, game: Game, truck_id: int, component: str, *, patched: bool = False
) -> int:
    truck = at_truck(game, truck_id)
    if patched:
        cost, condition = patch(content, truck, component, BP)
    else:
        cost, condition = repair_cost(content, truck, component, BP), BP
    game.wallet.spend("repair", cost)
    truck.condition[component] = condition
    advance_clock(content, game, content["economy"]["repair_minutes"])
    return cost


def repair_defect(content: Content, game: Game, truck_id: int, code: str) -> int:
    truck = at_truck(game, truck_id)
    require(
        code in truck.defects and code in game.known_defects.get(truck_id, set()),
        "UNKNOWN_DEFECT",
        code,
    )
    cost = int(content["negotiation"]["defects"][code]["repair_cost"])
    game.wallet.spend("repair", cost)
    truck.defects.remove(code)
    game.known_defects[truck_id].discard(code)
    advance_clock(content, game, content["economy"]["repair_minutes"])
    return cost


def owned_parts(game: Game) -> set[str]:
    return game.cash_parts | game.account.parts


def buy_part(content: Content, game: Game, code: str, pay_with: str) -> None:
    require(code in content["vehicles"]["parts"], "UNKNOWN_PART", code)
    require(code not in owned_parts(game), "ALREADY_OWNED", code)
    can_purchase(game)
    part = content["vehicles"]["parts"][code]
    if pay_with == "cash":
        game.wallet.spend("part_purchase", part["cash"])
        game.cash_parts.add(code)
    else:
        require(pay_with == "coins", "BAD_PAYMENT", pay_with)
        spend_coins(game.account, part["coins"])
        game.account.parts.add(code)


def fit_part(content: Content, game: Game, truck_id: int, code: str) -> None:
    """A part is one physical object: it is fitted to at most one truck at a time."""
    truck = at_truck(game, truck_id)
    require(code in owned_parts(game), "NOT_OWNED", code)
    require(all(code not in t.parts.values() for t in game.trucks.values()), "PART_IN_USE", code)
    truck.parts[content["vehicles"]["parts"][code]["slot"]] = code
    advance_clock(content, game, content["economy"]["part_fit_minutes"])


def remove_part(game: Game, truck_id: int, slot: str) -> None:
    truck = at_truck(game, truck_id)
    require(slot in truck.parts, "NO_PART", slot)
    del truck.parts[slot]


def buy_cosmetic(content: Content, game: Game, code: str) -> None:
    require(code in content["vehicles"]["cosmetics"], "UNKNOWN_ITEM", code)
    require(code not in game.account.cosmetics, "ALREADY_OWNED", code)
    spend_coins(game.account, content["vehicles"]["cosmetics"][code])
    game.account.cosmetics.add(code)


def can_sell(game: Game, truck_id: int) -> None:
    truck = get_truck(game, truck_id)
    require(truck.acquired != "coins", "COIN_TRUCK_UNSELLABLE")
    require(
        truck.acquired != "grant" or all(t.acquired != "coins" for t in game.trucks.values()),
        "STARTER_LOCKED",
    )
    require(
        truck.status != "on_trip" and not (game.trip and game.trip.truck_id == truck_id),
        "TRUCK_BUSY",
        truck.status,
    )
    others = [
        t
        for t in game.trucks.values()
        if t.id != truck_id and (game.sale_rule == "keep_any" or t.acquired != "coins")
    ]
    require(bool(others), "MUST_KEEP_TRUCK")


def uncouple(game: Game, truck_id: int) -> None:
    truck = at_truck(game, truck_id)
    _trailer_free(game, truck_id)
    require(truck.trailer is not None, "NO_TRAILER_HERE")
    game.spare_trailers.append((truck.trailer or "", truck.node))
    truck.trailer = None
