"""Creating a save. All other commands live in haulage, ownership and dealing."""

from typing import Any

from . import market
from .content import Content
from .market import Market
from .ownership import add_truck
from .state import Account, Game


def new_game(
    content: Content,
    seed: int,
    account: Account | None = None,
    *,
    cash: int | None = None,
    sale_rule: str = "keep_non_coin",
    market_settings: dict[str, int] | None = None,
) -> Game:
    starter = content["vehicles"]["starter"]
    game = Game(
        seed,
        account or Account(),
        sale_rule,
        market=Market(seed, **dict[str, Any](market_settings or {})),
    )
    game.wallet.opening(content["economy"]["start_cash"] if cash is None else cash)
    game.reputation = content["economy"]["reputation_start"]
    game.location = starter["node"]
    add_truck(
        game,
        starter["model"],
        starter["node"],
        starter["condition"],
        acquired="grant",
        odometer_km=starter["odometer_km"],
        trailer=starter["trailer"],
    )
    market.advance(content, game.market, 0)
    return game
