import pytest

from simulation import engine, haulage
from simulation.content import load
from simulation.incidents import definition


@pytest.fixture
def content():
    return load()


@pytest.fixture
def game(content):
    return engine.new_game(content, 1)


def finish(content, game, pick=0):
    """Run the active trip to the end, taking the given option at each incident."""
    while True:
        code = haulage.advance(content, game)
        if code is None:
            return game.last_result
        options = definition(content, code)["options"]
        haulage.choose(content, game, options[min(pick, len(options) - 1)]["id"])


def haul(content, game, truck_id=None, offer=None, **depart):
    truck_id = truck_id or min(game.trucks)
    offer = offer or haulage.offers_for(content, game, truck_id)[-1]
    haulage.accept(content, game, truck_id, offer.id)
    haulage.depart(content, game, **depart)
    return finish(content, game)


def unlock(game, cash=1_000_000_000):
    """Put a save at stage 2 with money, through the ledger."""
    game.stage = 2
    game.wallet.receive("test_funds", cash)
