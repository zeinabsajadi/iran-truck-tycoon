"""Named scenarios. Every scenario in a group uses the same seeds (common random numbers)."""

from typing import Any

from .policies import Plan
from .runner import Scenario

STRATEGIES = ("careful", "balanced", "aggressive")
KIT = ("eco", "gear", "tyres", "cooling")

# Starting conditions a real save can be in. Nothing else about the market changes during play.
REACHABLE: dict[str, dict[str, object]] = {
    "base": {},
    "worn truck": {"condition": 6500},
    "fresh truck": {"condition": 9200},
    "low cash": {"cash": 10_000_000},
}

# Settings no game rule ever changes. They test how fragile the balance is.
STRESS: dict[str, dict[str, object]] = {
    "express season": {"market": {"express_chance_bp": 5000}},
    "costly days": {"economy": {"road_cost_per_day": 3_500_000}},
    "hot market": {"market": {"demand_bp": 11500}},
    "weak demand": {"market": {"demand_bp": 8500}},
    "few offers": {"market": {"availability_bp": 6000}},
    "many offers": {"market": {"availability_bp": 14000}},
    "fuel -20%": {"economy": {"fuel_price_per_l": 17600}},
    "fuel +20%": {"economy": {"fuel_price_per_l": 26400}},
    "costly repairs": {
        "economy": {
            "repair_cost_per_point": {
                "engine": 1_500_000,
                "gearbox": 1_000_000,
                "chassis": 875_000,
                "tyres": 500_000,
            }
        }
    },
}

# Urgent contracts are not in the MVP. Kept to study their effect; never judged by targets.
EXPERIMENTAL: dict[str, dict[str, object]] = {
    "urgent season": {"market": {"urgent_chance_bp": 6000, "express_chance_bp": 5000}},
}

MARKETS: dict[str, dict[str, object]] = {**REACHABLE, **STRESS, **EXPERIMENTAL}


def strategies(trailer: str = "tipper", **extra: Any) -> dict[str, Scenario]:
    return {s: Scenario(Plan(s), trailer=trailer, **extra) for s in STRATEGIES}


FREE = Plan(buy_truck="cash", buy_parts="cash")
PROGRESSION = {
    "free: nothing": Scenario(Plan(), jobs=60),
    "free: truck + parts": Scenario(FREE, jobs=60),
    "coins: parts": Scenario(Plan(buy_truck="cash", buy_parts="coins"), jobs=60, coins=650),
    "coins: truck": Scenario(Plan(buy_truck="coins", buy_parts="cash"), jobs=60, coins=2500),
    "coins: truck + parts": Scenario(
        Plan(buy_truck="coins", buy_parts="coins"), jobs=60, coins=3150
    ),
    "free: keep both trucks": Scenario(Plan(buy_truck="cash", keep_old_truck=True), jobs=60),
}


def matched(model: str, trailer: str, parts: tuple[str, ...]) -> tuple[Scenario, Scenario]:
    """Same truck, same parts, same conditions: only the coin balance differs."""
    free = Scenario(model=model, trailer=trailer, parts=parts)
    paid = Scenario(model=model, trailer=trailer, parts=parts, coins=5000)
    return free, paid
