import pytest

from simulation import dealing, engine, haulage, ownership, valuation
from simulation.errors import RuleError
from simulation.state import Account
from simulation.vehicles import wear

from .conftest import haul, unlock

SHOWROOM = "zagros420"


def code_of(call):
    with pytest.raises(RuleError) as error:
        call()
    return error.value.code


def sell(content, game, truck_id, asking_share=80):
    """Sell through the real negotiation by accepting the first buyer's offer."""
    asking = dealing.estimate(content, game, truck_id) * asking_share // 100
    dealing.list_truck(content, game, truck_id, asking // 1_000_000 * 1_000_000)
    for _ in range(40):
        key = dealing.next_buyer(content, game, truck_id)
        if key:
            break
        haulage.pass_day(content, game)
    session = game.sessions[key]
    dealing.negotiate(content, game, key, session.turn, "accept")
    return dealing.confirm_sale(content, game, key, session.turn)


def test_purchases_need_stage_two_and_no_debt(content, game):
    assert code_of(lambda: ownership.buy_showroom(content, game, SHOWROOM, "cash")) == (
        "STAGE_TOO_LOW"
    )
    unlock(game)
    game.wallet.spend("drain", game.wallet.cash)
    game.wallet.charge("bad_day", 1)
    game.wallet.receive("x", 10**9)
    assert code_of(lambda: ownership.buy_showroom(content, game, SHOWROOM, "cash")) == (
        "PAYABLE_OUTSTANDING"
    )


def test_garage_holds_three(content, game):
    unlock(game)
    ownership.buy_showroom(content, game, SHOWROOM, "cash")
    ownership.buy_showroom(content, game, SHOWROOM, "cash")
    assert code_of(lambda: ownership.buy_showroom(content, game, SHOWROOM, "cash")) == (
        "GARAGE_FULL"
    )


def test_both_currencies_give_the_identical_truck(content):
    made = []
    for pay in ("cash", "coins"):
        game = engine.new_game(content, 1, Account(bought=2_500))
        unlock(game)
        t = ownership.buy_showroom(content, game, SHOWROOM, pay)
        made.append((t.model, t.condition, t.odometer_km, t.parts, t.defects, t.trailer))
    assert made[0] == made[1]


def test_coin_truck_adds_cannot_be_sold_and_returns_after_a_new_save(content):
    account = Account(bought=2_500)
    game = engine.new_game(content, 1, account)
    unlock(game)
    coin = ownership.buy_showroom(content, game, SHOWROOM, "coins")
    assert len(game.trucks) == 2 and account.coins == 0
    assert code_of(lambda: ownership.can_sell(game, coin.id)) == "COIN_TRUCK_UNSELLABLE"
    later = engine.new_game(content, 2, account)
    unlock(later)
    ownership.buy_showroom(content, later, SHOWROOM, "coins")
    assert account.coins == 0 and len(later.trucks) == 2


def test_original_rule_keeps_one_non_coin_truck(content):
    game = engine.new_game(content, 1, Account(bought=2_500))
    unlock(game)
    ownership.buy_showroom(content, game, SHOWROOM, "coins")
    assert code_of(lambda: ownership.can_sell(game, 1)) == "MUST_KEEP_TRUCK"
    ownership.buy_showroom(content, game, SHOWROOM, "cash")
    ownership.can_sell(game, 1)


def test_keep_any_rule_turns_coins_into_game_money(content):
    """Why the proposed rule was not adopted: the free starter becomes cash for coins."""
    gained = {}
    for rule in ("keep_non_coin", "keep_any"):
        game = engine.new_game(content, 1, Account(bought=2_500), sale_rule=rule)
        unlock(game, 0)
        ownership.buy_showroom(content, game, SHOWROOM, "coins")
        before = game.wallet.cash
        try:
            sell(content, game, 1)
        except RuleError as error:
            assert error.code == "MUST_KEEP_TRUCK"
        gained[rule] = game.wallet.cash - before
        assert [t.acquired for t in game.trucks.values()].count("coins") == 1
    assert gained["keep_non_coin"] == 0
    assert gained["keep_any"] > 100_000_000


def test_selling_a_bought_truck(content, game):
    unlock(game)
    second = ownership.buy_showroom(content, game, SHOWROOM, "cash")
    cash = game.wallet.cash
    proceeds = sell(content, game, second.id)
    assert second.id not in game.trucks
    assert game.wallet.cash == cash + proceeds
    assert proceeds < content["vehicles"]["trucks"][SHOWROOM]["showroom_cash"]
    game.wallet.reconcile()


def test_listed_truck_cannot_work(content, game):
    unlock(game)
    second = ownership.buy_showroom(content, game, SHOWROOM, "cash")
    dealing.list_truck(content, game, second.id, 200_000_000)
    offer = haulage.offers_for(content, game, second.id)[-1]
    assert code_of(lambda: haulage.accept(content, game, second.id, offer.id)) == "TRUCK_BUSY"


def test_relisting_cannot_reset_a_buyer(content, game):
    unlock(game)
    second = ownership.buy_showroom(content, game, SHOWROOM, "cash")
    fair = dealing.estimate(content, game, second.id) // 1_000_000 * 1_000_000
    for _ in range(20):
        dealing.list_truck(content, game, second.id, fair)
        key = dealing.next_buyer(content, game, second.id)
        if key:
            break
        dealing.delist(game, second.id)
        haulage.pass_day(content, game)
    session = game.sessions[key]
    dealing.negotiate(content, game, key, 0, "offer", 900_000_000)
    patience = session.patience
    dealing.delist(game, second.id)
    dealing.list_truck(content, game, second.id, fair)
    assert dealing.next_buyer(content, game, second.id) == key
    assert game.sessions[key].patience == patience


def test_tractor_without_trailer_still_has_work(content, game):
    """Regression: selling the only coupled truck must never strand a save."""
    unlock(game)
    second = ownership.buy_showroom(content, game, SHOWROOM, "cash")
    assert second.trailer is None
    offers = haulage.offers_for(content, game, second.id)
    assert [o.kind for o in offers] == ["local"]
    haul(content, game, second.id, offers[0])


def test_trailer_moves_between_trucks_at_the_same_place(content, game):
    unlock(game)
    ownership.buy_trailer(content, game, "flatbed")
    ownership.couple(game, 1, "flatbed")
    assert game.spare_trailers == [("tipper", "MINE")]
    ownership.sell_trailer(content, game, "tipper", "MINE")
    assert game.spare_trailers == []


def test_parts_behave_the_same_however_they_were_paid_for(content):
    results = {}
    for pay in ("cash", "coins"):
        game = engine.new_game(content, 1, Account(bought=200))
        unlock(game)
        ownership.buy_part(content, game, "eco", pay)
        before = valuation.value(content, game.trucks[1], game.day)
        ownership.fit_part(content, game, 1, "eco")
        assert valuation.value(content, game.trucks[1], game.day) == before
        second = ownership.buy_showroom(content, game, SHOWROOM, "cash")
        with pytest.raises(RuleError, match="PART_IN_USE"):
            ownership.fit_part(content, game, second.id, "eco")
        ownership.remove_part(game, 1, "engine")
        ownership.fit_part(content, game, second.id, "eco")
        results[pay] = (second.parts, ownership.owned_parts(game))
    assert results["cash"] == results["coins"]


def test_coins_are_spent_earned_first_and_never_become_money(content):
    account = Account(earned=100, bought=500)
    game = engine.new_game(content, 1, account)
    cash = game.wallet.cash
    ownership.buy_cosmetic(content, game, "rims_classic")
    assert (account.earned, account.bought) == (0, 480)
    assert game.wallet.cash == cash
    assert code_of(lambda: ownership.spend_coins(account, 481)) == "INSUFFICIENT_COINS"


def test_achievements_pay_once_per_account(content):
    account = Account()
    for seed in (1, 2):
        haul(content, engine.new_game(content, seed, account))
    assert account.achievements >= {"first_delivery"}
    assert account.earned == 50 + account.milestones * 30


def test_repair_costs_cash_takes_time_and_patch_restores_less(content, game):
    start = game.trucks[1].condition["tyres"]
    cost = ownership.repair(content, game, 1, "tyres", patched=True)
    assert game.trucks[1].condition["tyres"] == start + (10_000 - start) // 2
    full = ownership.repair(content, game, 1, "tyres")
    assert cost < full * 2 and game.minute == 2 * content["economy"]["repair_minutes"]


def test_resale_value_falls_with_use_and_faults(content, game):
    t = game.trucks[1]
    base = valuation.value(content, t, 0)
    assert 200_000_000 < base < 240_000_000
    assert valuation.value(content, t, 100) < base
    assert valuation.value(content, t, 0, known_defects=["oil_leak"]) == base - 12_000_000
    t.odometer_km += 50_000
    assert valuation.value(content, t, 0) < base


@pytest.mark.parametrize("node", ["ISF", "YZD", "KRM", "SHZ", "MINE", "SAND", "QRY"])
def test_a_truck_delivered_anywhere_has_work(content, game, node):
    """Regression: a showroom truck bought at the quarry once had no job at all."""
    unlock(game)
    haulage.travel_to(content, game, node)
    truck = ownership.buy_showroom(content, game, SHOWROOM, "cash")
    assert haulage.offers_for(content, game, truck.id)


def test_uncouple_leaves_the_trailer_in_place(content, game):
    ownership.uncouple(game, 1)
    assert game.trucks[1].trailer is None and game.spare_trailers == [("tipper", "MINE")]
    assert code_of(lambda: ownership.uncouple(game, 1)) == "NO_TRAILER_HERE"


@pytest.mark.parametrize(("part", "component"), [("tyres", "tyres"), ("cooling", "engine")])
def test_protective_parts_slow_the_wear_they_claim_to(content, game, part, component):
    """Regression: with only an incident-odds effect these parts never repaid their price."""
    other = engine.new_game(content, game.seed)
    other.trucks[1].parts[content["vehicles"]["parts"][part]["slot"]] = part
    for save in (game, other):
        wear(content, save.trucks[1], 2_000, loaded=True, pace="normal", road_bp=10_000)
    assert other.trucks[1].condition[component] > game.trucks[1].condition[component]
