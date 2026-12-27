"""Helpers shared by the command modules."""

from . import market
from .content import Content
from .errors import require
from .state import Game
from .vehicles import Truck


def advance_clock(content: Content, game: Game, minutes: int) -> None:
    require(minutes >= 0, "TIME_CANNOT_GO_BACK")
    game.minute += minutes
    game.wallet.clock = game.minute
    market.advance(content, game.market, game.day)


def get_truck(game: Game, truck_id: int) -> Truck:
    require(truck_id in game.trucks, "NO_SUCH_TRUCK", str(truck_id))
    return game.trucks[truck_id]


def idle_truck(game: Game, truck_id: int) -> Truck:
    truck = get_truck(game, truck_id)
    require(truck.status == "idle", "TRUCK_BUSY", truck.status)
    return truck


def at_truck(game: Game, truck_id: int) -> Truck:
    truck = idle_truck(game, truck_id)
    require(truck.node == game.location, "NOT_AT_TRUCK", truck.node)
    return truck


def award(content: Content, game: Game, code: str) -> None:
    """Achievements pay coins once per account, across all saves."""
    if code not in game.account.achievements:
        game.account.achievements.add(code)
        game.account.earned += content["vehicles"]["achievements"][code]
