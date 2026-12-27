import pytest

from simulation import engine, haulage, market, travel, trip
from simulation.errors import RuleError
from simulation.incidents import definition, poisson_ppm, probability_ppm

from .conftest import finish, haul


def long_offer(content, game):
    return max(haulage.offers_for(content, game, 1), key=lambda o: o.km)


def quiet_seed(content):
    """A save whose first long trip has no incident."""
    for seed in range(1, 200):
        game = engine.new_game(content, seed)
        offer = long_offer(content, game)
        if offer.kind == "local":
            continue
        haulage.accept(content, game, 1, offer.id)
        haulage.depart(content, game)
        if haulage.advance(content, game) is None:
            return seed
    raise AssertionError("no quiet seed")


def test_quote_matches_what_is_charged(content):
    seed = quiet_seed(content)
    game = engine.new_game(content, seed)
    truck = game.trucks[1]
    offer = long_offer(content, game)
    cargo, price = haulage.terms(content, game, truck, offer)
    estimate = trip.quote(content, truck, offer, price, cargo, "normal")
    cash = game.wallet.cash
    result = haul(content, game, offer=offer)
    totals = game.wallet.totals

    def spent(kind):
        return -sum(
            v for k, v in totals.items() if k.endswith(f":{kind}") and not k.startswith("payable")
        )

    assert spent("fuel") == estimate.fuel
    assert spent("toll") == estimate.toll
    assert spent("road") == estimate.road
    assert spent("service") == estimate.service
    assert result.commission == estimate.commission
    assert game.wallet.cash - cash == estimate.cash_result


def test_same_seed_and_choices_give_the_same_result(content):
    def run():
        game = engine.new_game(content, 77)
        for _ in range(15):
            haul(content, game)
        return game.wallet.cash, game.minute, game.reputation, game.trucks[1].condition

    assert run() == run()


def test_one_active_trip(content, game):
    offers = haulage.offers_for(content, game, 1)
    haulage.accept(content, game, 1, offers[-1].id)
    with pytest.raises(RuleError) as error:
        haulage.accept(content, game, 1, offers[-1].id)
    assert error.value.code == "TRIP_ACTIVE"


@pytest.mark.parametrize(
    "call",
    [
        lambda c, g: haulage.depart(c, g),
        lambda c, g: haulage.advance(c, g),
        lambda c, g: haulage.choose(c, g, "wait"),
        lambda c, g: haulage.cancel(c, g),
    ],
)
def test_invalid_transitions_are_rejected(content, game, call):
    with pytest.raises(RuleError) as error:
        call(content, game)
    assert error.value.code == "STATE_CONFLICT"


def test_cancel_charges_and_returns_the_goods(content, game):
    offer = long_offer(content, game)
    stock = game.market.source_t.get(offer.lane)
    haulage.accept(content, game, 1, offer.id)
    haulage.cancel(content, game)
    assert game.trip is None
    assert game.reputation < content["economy"]["reputation_start"]
    assert game.market.source_t.get(offer.lane) == stock


def test_express_needs_reputation_and_reach(content, game):
    game.market.express_chance_bp = 10_000
    game.reputation = 7_000
    market.advance(content, game.market, 4)
    assert all(o.kind not in ("express", "urgent") for o in haulage.offers_for(content, game, 1))
    assert any(o.kind == "express" for o in game.market.offers.values())


def test_stocks_stay_inside_their_limits_and_price_is_bounded(content, game):
    stocks = content["world"]["stocks"]
    for day in range(1, 400):
        market.advance(content, game.market, day)
        for lane in game.market.source_t:
            assert 0 <= game.market.source_t[lane] <= stocks["source_cap_t"]
            assert 0 <= game.market.dest_t[lane] <= stocks["dest_cap_t"]
            assert 8_500 <= market.multiplier_bp(content, game.market, lane) <= 12_000


def test_repeated_hauling_lowers_the_price_factor(content, game):
    before = market.multiplier_bp(content, game.market, "ore_yzd")
    game.market.dest_t["ore_yzd"] = 230
    assert market.multiplier_bp(content, game.market, "ore_yzd") < before


def test_late_and_failed_boundaries(content):
    assert trip.judge(content, 1_000, 100, 100, 0) == ("on_time", 1_000, 0)
    assert trip.judge(content, 1_000, 101, 100, 0) == ("late", 1_000, 20)
    assert trip.judge(content, 1_000, 200, 100, 0)[0] == "late"
    assert trip.judge(content, 1_000, 201, 100, 0) == ("failed", 0, 100)


def test_express_at_normal_pace_is_late_and_rush_is_not(content, game):
    truck, km = game.trucks[1], 750
    window = travel.delivery_window(content, km, "express")
    for pace, on_time in (("normal", False), ("rush", True)):
        leg = trip.Leg(km, True)
        minutes = trip.leg_minutes(content, truck, leg, pace) + 240
        assert (minutes <= window) is on_time


def test_probability_grows_with_distance_and_wear(content, game):
    assert poisson_ppm(0) == 0
    truck = game.trucks[1]
    event = definition(content, "puncture")
    args = {"pace": "normal", "loaded": True, "hazard_bp": 10_000}
    short = probability_ppm(content, event, truck, 100, **args)
    assert probability_ppm(content, event, truck, 500, **args) > short
    truck.condition["tyres"] = 3_000
    assert probability_ppm(content, event, truck, 100, **args) > short


def test_every_incident_option_is_usable_with_no_money(content):
    for event in content["events"]["events"]:
        for option in event["options"]:
            game = engine.new_game(content, 5, cash=0)
            offer = long_offer(content, game)
            haulage.accept(content, game, 1, offer.id)
            haulage.depart(content, game)
            game.trip.pending, game.trip.state = event["code"], "awaiting_decision"
            haulage.choose(content, game, option["id"])
            finish(content, game)
            game.wallet.reconcile()
