"""The runner must use production commands and count costs honestly."""

from tools.balance import runner
from tools.balance.policies import Plan
from tools.balance.runner import Scenario, run
from tools.balance.scenarios import EXPERIMENTAL, REACHABLE, STRESS


def test_runs_are_reproducible(content):
    scenario = Scenario(Plan(buy_truck="cash", buy_parts="cash"), jobs=45)
    assert run(content, scenario, 3) == run(content, scenario, 3)


def test_selling_a_truck_does_not_hide_its_wear(content):
    """Regression: the sold starter's wear once vanished from the costs."""
    trade_up = run(content, Scenario(Plan(buy_truck="cash"), jobs=45), 2)
    stay = run(content, Scenario(Plan(), jobs=45), 2)
    assert any(what == "sold" for _, what, _ in trade_up["history"])
    assert trade_up["wear_added"] > 0 and stay["wear_added"] >= 0


def test_extra_coins_change_nothing_unless_spent(content):
    free = run(content, Scenario(), 5)
    paid = run(content, Scenario(coins=5_000), 5)
    assert free["operating_profit"] == paid["operating_profit"]


def test_coin_parts_move_to_the_upgraded_truck(content, monkeypatch):
    """Regression: coin parts stayed on the parked starter, distorting spender results."""
    games = []
    original = runner.setup

    def remember(*args):
        games.append(original(*args))
        return games[-1]

    monkeypatch.setattr(runner, "setup", remember)
    scenario = Scenario(Plan(buy_truck="coins", buy_parts="coins"), jobs=20, coins=3_150)
    run(content, scenario, 10_001)

    parts = {t.model: set(t.parts.values()) for t in games[0].trucks.values()}
    assert parts["zagros420"] == {"eco", "gear", "tyres", "cooling"}
    assert parts["kavir380"] == set()


def test_default_scenarios_exclude_experimental_markets():
    assert not set(EXPERIMENTAL) & (set(REACHABLE) | set(STRESS))
    assert all("urgent_chance_bp" not in str(v) for v in (*REACHABLE.values(), *STRESS.values()))
