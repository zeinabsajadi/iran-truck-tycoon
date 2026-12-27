import pytest

from simulation import engine, haulage
from simulation.errors import RuleError
from simulation.finance import Wallet

from .conftest import finish, haul


def wallet(cash=0, debt=0):
    w = Wallet()
    w.opening(cash)
    if debt:
        w.spend("x", 0)
        saved, w.cash = w.cash, 0
        w.cash = saved
        w.charge("setup", cash + debt)
        w.receive("refill", cash)
    return w


def settle(w, gross, commission=0, penalty=0, advance=0):
    return w.settle(
        gross=gross, commission=commission, penalty=penalty, advance=advance, repayment_bp=3000
    )


def test_repayment_is_30_percent_of_gross():
    w = wallet(cash=0, debt=1_000)
    w.advance(300)
    w.charge("fuel", 300)
    assert settle(w, gross=1_000, commission=80, advance=300) == 300
    assert (w.cash, w.payable, w.escrow) == (1_000 - 80 - 300 - 300, 700, 0)


def test_repayment_never_takes_existing_cash_or_exceeds_what_is_left():
    w = wallet(cash=500, debt=1_000)
    w.advance(300)
    w.charge("fuel", 300)
    assert settle(w, gross=1_000, commission=80, penalty=500, advance=300) == 120
    assert w.cash == 500


def test_unused_advance_is_paid_out_once():
    w = wallet()
    w.advance(300)
    w.charge("fuel", 100)
    settle(w, gross=1_000, advance=300)
    assert (w.cash, w.escrow) == (900, 0)


def test_failed_contract_turns_the_spent_advance_into_cash_then_debt():
    w = wallet(cash=150)
    w.advance(300)
    w.charge("fuel", 250)
    settle(w, gross=0, penalty=100, advance=300)
    assert (w.cash, w.payable, w.escrow) == (0, 200, 0)
    w.reconcile()


def test_mandatory_spending_uses_escrow_then_cash_then_debt():
    w = wallet(cash=50)
    w.advance(100)
    w.charge("fuel", 200)
    assert (w.escrow, w.cash, w.payable) == (0, 0, 50)
    w.reconcile()


def test_voluntary_spending_cannot_create_debt():
    w = wallet(cash=10)
    with pytest.raises(RuleError) as error:
        w.spend("repair", 11)
    assert error.value.code == "INSUFFICIENT_FUNDS"
    assert (w.cash, w.payable) == (10, 0)


def test_sale_proceeds_clear_debt_first():
    w = wallet(debt=400)
    w.receive("truck_sale", 1_000)
    assert w.repay_from_sale() == 400
    assert (w.cash, w.payable) == (600, 0)


def test_advance_cannot_be_used_to_shop(content, game):
    offer = haulage.offers_for(content, game, 1)[-1]
    game.wallet.spend("drain", game.wallet.cash)
    haulage.accept(content, game, 1, offer.id)
    haulage.depart(content, game)
    with pytest.raises(RuleError):
        game.wallet.spend("repair", 1)


def test_recovery_from_zero_cash_and_large_debt(content):
    game = engine.new_game(content, 11, cash=0)
    game.wallet.charge("earlier_bad_luck", 30_000_000)
    for _ in range(25):
        assert haulage.offers_for(content, game, 1), "there is always a job"
        offers = haulage.offers_for(content, game, 1)
        haul(content, game, offer=max(offers, key=lambda o: o.price))
        game.wallet.reconcile()
    assert game.wallet.payable == 0
    assert game.wallet.cash > 0


def test_departure_is_never_blocked_by_money(content):
    game = engine.new_game(content, 3, cash=0)
    offer = haulage.offers_for(content, game, 1)[-1]
    haulage.accept(content, game, 1, offer.id)
    haulage.depart(content, game)
    assert game.trip.state == "en_route"
    finish(content, game)


def test_one_idle_day_is_one_charge_and_no_road_expense(content, game):
    before = game.minute
    haulage.pass_day(content, game)
    assert game.minute == before + 1440
    assert game.wallet.totals["cash:idle_day"] == -content["economy"]["idle_day_cost"]
    assert "cash:road" not in game.wallet.totals


def test_cannot_pass_a_day_during_a_trip(content, game):
    haulage.accept(content, game, 1, haulage.offers_for(content, game, 1)[-1].id)
    with pytest.raises(RuleError) as error:
        haulage.pass_day(content, game)
    assert error.value.code == "TRIP_ACTIVE"


def test_trip_pays_road_expense_and_no_idle_charge(content, game):
    haul(content, game)
    assert not any(key.endswith(":idle_day") for key in game.wallet.totals)
    assert any(key.endswith(":road") for key in game.wallet.totals)
