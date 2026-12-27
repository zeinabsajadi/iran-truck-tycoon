"""Whole economic journeys, and a random-command search for broken invariants."""

import pytest

from simulation import dealing, engine, haulage, ownership, rng
from simulation.errors import RuleError
from simulation.state import Account

from .conftest import finish, haul


def test_from_new_save_to_a_second_truck_and_back(content):
    game = engine.new_game(content, 4)
    while game.stage < 2 or game.wallet.cash < 360_000_000:
        offers = haulage.offers_for(content, game, 1)
        haul(content, game, offer=max(offers, key=lambda o: o.price))
    second = ownership.buy_showroom(content, game, "zagros420", "cash")
    ownership.buy_trailer(content, game, "flatbed")
    ownership.couple(game, second.id, "flatbed")
    haulage.pass_day(content, game)
    offers = haulage.offers_for(content, game, second.id)
    haul(content, game, second.id, offers[-1])
    game.wallet.reconcile()
    assert game.deliveries > 8 and len(game.trucks) == 2


@pytest.mark.parametrize("seed", range(60))
def test_random_commands_never_break_the_books(content, seed):
    game = engine.new_game(content, seed, Account(bought=3_000), cash=seed * 25_000_000)
    game.stage = 2
    nodes = sorted(content["world"]["nodes"])

    def random_truck(step):
        return rng.pick(sorted(game.trucks), seed, step, "truck")

    def trip_step(step):
        if game.trip is None:
            truck = random_truck(step)
            haulage.accept(
                content,
                game,
                truck,
                rng.pick(haulage.offers_for(content, game, truck), seed, step, "offer").id,
            )
        elif game.trip.state == "prepared":
            if step % 7 == 0:
                haulage.cancel(content, game)
            else:
                haulage.depart(content, game, rng.pick(["careful", "normal", "rush"], seed, step))
        else:
            finish(content, game, pick=step % 3)

    def talk(step):
        listings = dealing.used_listings(content, game)
        if not listings:
            return
        key = rng.pick(listings, seed, step, "listing")[0]
        session = dealing.open_listing(content, game, key)
        options = [
            o
            for o in ("ask:engine", "inspect:basic", "offer", "accept")
            if o in __import__("simulation").negotiation.choices(content, session)
        ]
        if not options:
            return
        choice = rng.pick(options, seed, step, "choice")
        dealing.negotiate(
            content, game, key, session.turn, choice, session.current if choice == "offer" else None
        )
        if session.state == "agreed":
            dealing.confirm_purchase(content, game, key, session.turn)

    def sell_step(step):
        if not game.listings:
            truck = random_truck(step)
            fair = dealing.estimate(content, game, truck) // 1_000_000 * 1_000_000
            dealing.list_truck(content, game, truck, fair)
            return
        truck = sorted(game.listings)[0]
        key = dealing.next_buyer(content, game, truck)
        if key is None:
            haulage.pass_day(content, game)
            return
        session = game.sessions[key]
        if session.state == "active":
            dealing.negotiate(content, game, key, session.turn, "accept")
        dealing.confirm_sale(content, game, key, session.turn)

    commands = [
        trip_step,
        trip_step,
        trip_step,
        talk,
        talk,
        talk,
        sell_step,
        sell_step,
        lambda s: haulage.pass_day(content, game),
        lambda s: haulage.travel_to(content, game, rng.pick(nodes, seed, s, "node")),
        lambda s: ownership.repair(content, game, random_truck(s), "engine"),
        lambda s: ownership.buy_showroom(
            content, game, "zagros420", rng.pick(["cash", "coins"], seed, s)
        ),
        lambda s: ownership.buy_part(content, game, "tyres", "cash"),
        lambda s: dealing.list_truck(content, game, random_truck(s), 150_000_000),
        lambda s: dealing.delist(game, random_truck(s)),
    ]
    minute = 0
    for step in range(120):
        try:
            rng.pick(commands, seed, step, "command")(step)
        except RuleError:
            pass
        wallet = game.wallet
        wallet.reconcile()
        assert min(wallet.cash, wallet.payable, wallet.escrow, game.account.coins) >= 0
        assert game.minute >= minute
        minute = game.minute
        assert 1 <= len(game.trucks) <= 3
        assert any(t.acquired != "coins" for t in game.trucks.values())
        assert sum(t.status == "on_trip" for t in game.trucks.values()) <= 1
        assert wallet.escrow == 0 or game.trip is not None
