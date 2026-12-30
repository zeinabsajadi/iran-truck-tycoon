"""Plays one save and collects metrics."""

from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from simulation import dealing, engine, haulage, ownership, roads
from simulation.content import Content
from simulation.state import Account, Game

from . import policies

OPERATING = (
    "fuel",
    "toll",
    "road",
    "service",
    "incident",
    "repair",
    "idle_day",
    "fare",
    "cancel_penalty",
    "inspection",
)


@dataclass(frozen=True)
class Scenario:
    plan: policies.Plan = field(default_factory=policies.Plan)
    jobs: int = 40
    cash: int | None = None
    trailer: str = "tipper"
    model: str = "kavir380"
    parts: tuple[str, ...] = ()
    condition: int | None = None
    coins: int = 0
    market: dict[str, int] = field(default_factory=dict)
    economy: dict[str, int] = field(default_factory=dict)


def setup(content: Content, scenario: Scenario, seed: int) -> Game:
    """Initial conditions only; everything after this goes through game commands."""
    game = engine.new_game(
        content,
        seed,
        Account(bought=scenario.coins),
        cash=scenario.cash,
        market_settings=scenario.market,
    )
    truck = game.trucks[1]
    truck.model = scenario.model
    truck.trailer = scenario.trailer
    if scenario.trailer == "flatbed":
        truck.node = game.location = "YZD"
    if scenario.condition is not None:
        truck.condition = {k: scenario.condition for k in truck.condition}
    for code in scenario.parts:
        game.cash_parts.add(code)
        truck.parts[content["vehicles"]["parts"][code]["slot"]] = code
    return game


def spent(game: Game, kind: str) -> int:
    totals = game.wallet.totals
    return (
        -totals.get(f"cash:{kind}", 0)
        - totals.get(f"escrow:{kind}", 0)
        + totals.get(f"payable:{kind}", 0)
    )


def net_worth(content: Content, game: Game) -> int:
    economy = content["economy"]
    trucks = sum(dealing.estimate(content, game, t) for t in game.trucks)
    trailers = len(game.spare_trailers) + sum(t.trailer is not None for t in game.trucks.values())
    resale = economy["trailer_price"] * economy["trailer_resale_bp"] // 10_000
    return int(game.wallet.cash - game.wallet.payable + trucks + trailers * resale)


def restore_cost(content: Content, conditions: dict[int, dict[str, int]]) -> int:
    """What it would cost to repair these conditions to new, at the production repair prices."""
    per_point = content["economy"]["repair_cost_per_point"]
    return sum(
        (10_000 - level) * per_point[name] // 100
        for truck in conditions.values()
        for name, level in truck.items()
    )


def run(
    content: Content, scenario: Scenario, seed: int, second: tuple[str, str] | None = None
) -> dict[str, Any]:
    if scenario.economy:
        content = {**content, "economy": {**content["economy"], **scenario.economy}}
    game = setup(content, scenario, seed)
    if second:  # an initial condition: a second truck already owned and parked in Yazd
        model, trailer = second
        ownership.add_truck(
            game, model, "YZD", dict(game.trucks[1].condition), acquired="cash", trailer=trailer
        )
    second_jobs = incidents = upgraded_jobs = 0
    strategy = scenario.plan.strategy
    start_cash, start_worth = game.wallet.cash, net_worth(content, game)
    seen: dict[int, dict[str, int]] = {t: dict(v.condition) for t, v in game.trucks.items()}
    outcomes: Counter[str] = Counter()
    commission = penalty = kms = 0
    reached: dict[str, int | None] = {"stage2": None, "stage3": None, "zagros": None, "parts": None}
    returns = {"tipper": [0, 0], "flatbed": [0, 0]}  # offered, rejected
    ever_debt, delivered_before, stalled, idle_jobs = False, False, False, 0
    last: dict[int, dict[str, int]] = dict(seen)
    coin_marks: dict[int, int] = {}  # coins held -> first contract at which reached
    for job in range(1, scenario.jobs + 1):
        policies.maintain(content, game, strategy)
        policies.shop(content, game, scenario.plan)
        for truck_id, owned in game.trucks.items():
            seen.setdefault(truck_id, dict(owned.condition))
        chosen, found = policies.choose_job(content, game, scenario.plan)
        truck = game.trucks[chosen.truck_id]
        second_jobs += second is not None and truck.id != 1
        nearby = [
            c
            for c in found
            if c.truck_id == truck.id
            and c.offer.backhaul
            and roads.distance(truck.node, c.offer.origin) <= 60
        ]
        if delivered_before and nearby and truck.trailer:
            returns[truck.trailer][0] += 1
            returns[truck.trailer][1] += not chosen.offer.backhaul
        if truck.node != game.location:
            haulage.travel_to(content, game, truck.node)
        available = [
            o for o in haulage.offers_for(content, game, truck.id) if o.id == chosen.offer.id
        ]
        offer = available[0] if available else haulage.offers_for(content, game, truck.id)[-1]
        haulage.accept(content, game, truck.id, offer.id)
        haulage.depart(
            content,
            game,
            chosen.pace,
            chosen.route if available else "main",
            reserve=strategy != "aggressive",
        )
        kms += sum(leg.km for leg in game.trip.legs) if game.trip else 0
        while (code := haulage.advance(content, game)) is not None:
            choice = policies.incident_choice(strategy, code, game.trucks[truck.id])
            haulage.choose(content, game, choice)
            incidents += 1
        result = game.last_result
        assert result is not None  # noqa: S101
        outcomes[result.outcome] += 1
        upgraded_jobs += truck.model == "zagros420"
        commission += result.commission
        penalty += result.penalty
        delivered_before = True
        ever_debt |= game.wallet.payable > 0
        for mark in (150, 200, 650, 2500):
            if game.account.earned >= mark:
                coin_marks.setdefault(mark, job)
        idle_jobs = idle_jobs + 1 if game.wallet.payable > 0 and game.wallet.cash == 0 else 0
        stalled |= idle_jobs >= 15
        game.wallet.reconcile()
        last.update({t: dict(v.condition) for t, v in game.trucks.items()})
        if reached["stage2"] is None and game.stage >= 2:
            reached["stage2"] = job
        if reached["stage3"] is None and game.stage >= 3:
            reached["stage3"] = job
        if reached["zagros"] is None and any(
            t.model == "zagros420" and scenario.model != t.model for t in game.trucks.values()
        ):
            reached["zagros"] = job
        if reached["parts"] is None and {"eco", "gear", "tyres", "cooling"} <= (
            ownership.owned_parts(game)
        ):
            reached["parts"] = job
    operating = sum(spent(game, k) for k in OPERATING) + commission + penalty
    days = max(1, game.minute) / 1440  # reporting only, never used for money
    # Deferred repairs are a real cost: without this, skipping maintenance looks profitable.
    # A sold truck keeps the wear it had when last seen, so selling cannot hide it.
    final = {t: dict(game.trucks[t].condition) if t in game.trucks else last[t] for t in seen}
    wear_added = restore_cost(content, final) - restore_cost(content, seen)
    profit = game.revenue - operating - wear_added
    return {
        "seed": seed,
        "start_cash": start_cash,
        "end_cash": game.wallet.cash,
        "coins": game.account.coins,
        "start_net_worth": start_worth,
        "net_worth": net_worth(content, game),
        "revenue": game.revenue,
        "expenses": operating,
        "wear_added": wear_added,
        "operating_profit": profit,
        "debt": game.wallet.payable,
        "completed": game.deliveries,
        "failed": game.failures,
        "late": outcomes["late"],
        "profit_per_job": profit / scenario.jobs,
        "profit_per_day": profit / days,
        "days": days,
        "history": [(m // 1440, what, detail) for m, what, detail, _ in game.history],
        "parts_spent": -game.wallet.totals.get("cash:part_purchase", 0),
        "returns": returns,
        "ever_debt": ever_debt,
        "stalled": stalled,
        "km": kms,
        "coin_marks": coin_marks,
        "second_jobs": second_jobs,
        "incidents": incidents,
        "upgraded_jobs": upgraded_jobs,
        **reached,
    }
