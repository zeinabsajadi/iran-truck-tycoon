"""Matched-configuration, resale, part payback and return-load experiments."""

import json
import statistics
import sys
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any

from simulation import dealing, engine, haulage, ownership, trip, valuation
from simulation.content import Content, load
from simulation.errors import RuleError
from simulation.market import Offer
from simulation.state import Game

from . import policies, scenarios
from .report import aggregate, summary
from .runner import Scenario, run


def matched(runs: int) -> dict[str, Any]:
    content = load()
    out: dict[str, Any] = {}
    for model in ("kavir380", "zagros420"):
        for trailer in ("tipper", "flatbed"):
            for parts in ((), scenarios.KIT):
                free, paid = scenarios.matched(model, trailer, parts)
                differences = sum(
                    run(content, free, s)["operating_profit"]
                    != run(content, paid, s)["operating_profit"]
                    for s in range(runs)
                )
                out[f"{model}|{trailer}|{len(parts)} parts"] = {
                    "runs": runs,
                    "different_results": differences,
                }
    return out


def parts(runs: int, models: tuple[str, ...] = ("kavir380", "zagros420")) -> dict[str, Any]:
    content = load()
    out: dict[str, Any] = {}
    for model in models:
        for strategy in scenarios.STRATEGIES:
            plan = policies.Plan(strategy)
            base = [run(content, Scenario(plan, model=model), s) for s in range(runs)]
            for code, spec in content["vehicles"]["parts"].items():
                fitted = [
                    run(content, Scenario(plan, model=model, parts=(code,)), s) for s in range(runs)
                ]
                gain = summary(
                    [
                        b["profit_per_job"] - a["profit_per_job"]
                        for a, b in zip(base, fitted, strict=True)
                    ]
                )
                per_day = (
                    sum(b["profit_per_day"] for b in fitted)
                    / sum(a["profit_per_day"] for a in base)
                    - 1
                )
                out[f"{model}|{strategy}|{code}"] = {
                    "price": spec["cash"],
                    "gain_per_job": gain,
                    "per_day_change": per_day,
                    "payback_jobs": spec["cash"] / gain["mean"]
                    if gain["mean"] > gain["ci95"]
                    else None,
                }
    return out


def flips(runs: int) -> dict[str, Any]:
    """Buy and resell at once, both through the real negotiation."""
    content = load()
    out: dict[str, Any] = {}
    for kind in ("used", "showroom"):
        profits = []
        for seed in range(runs):
            game = engine.new_game(content, seed)
            game.stage = 2
            game.wallet.receive("test_funds", 2_000_000_000)
            try:
                if kind == "used":
                    bought = policies.buy_used(
                        content, game, dealing.used_listings(content, game)[0][0]
                    )
                    if bought is None:
                        continue
                    truck_id, paid = bought
                else:
                    truck_id = ownership.buy_showroom(content, game, "zagros420", "cash").id
                    paid = content["vehicles"]["trucks"]["zagros420"]["showroom_cash"]
                proceeds = policies.sell_truck(content, game, truck_id)
            except RuleError:
                continue
            if proceeds:
                profits.append(float(proceeds - paid))
        out[kind] = {
            "completed": len(profits),
            **summary(profits),
            "profitable_share": sum(p > 0 for p in profits) / len(profits),
        }
    return out


def returns(runs: int, rates: tuple[int, ...]) -> dict[str, Any]:
    """Sensitivity of the return-load decision to the return-load rate."""
    content = load()
    out: dict[str, Any] = {}
    for trailer, lane_id in (("flatbed", "billet_yzd"), ("tipper", "sand_krm")):
        lane = next(x for x in content["world"]["lanes"] if x["id"] == lane_id)
        original = lane["rate"]
        for rate in rates:
            lane["rate"] = rate
            result = aggregate(Scenario(trailer=trailer), runs)
            out[f"{trailer}|{rate}"] = {
                **result[f"return_{trailer}"],
                "per_job": result["profit_per_job"]["mean"],
                "per_day": result["profit_per_day"]["mean"],
            }
        lane["rate"] = original
    return out


def coins(runs: int, jobs: int = 700) -> dict[str, Any]:
    """How long a player who never pays takes to earn coin amounts (nothing is spent)."""
    content = load()
    rows = [run(content, Scenario(jobs=jobs), seed) for seed in range(runs)]
    out: dict[str, Any] = {"runs": runs, "jobs": jobs}
    for mark in (150, 200, 650, 2500):
        hit = sorted(r["coin_marks"].get(mark, jobs * 10) for r in rows)
        out[str(mark)] = {
            "p50": hit[len(hit) // 2],
            "p90": hit[int(len(hit) * 0.9)],
            "share": sum(mark in r["coin_marks"] for r in rows) / runs,
        }
    return out


def fleet(runs: int) -> dict[str, Any]:
    """One truck against two, holding the first truck equal. Positions and fares are real."""
    content = load()
    out: dict[str, Any] = {}
    cases = {
        "zagros tipper only": (Scenario(model="zagros420"), None),
        "plus starter flatbed in Yazd": (Scenario(model="zagros420"), ("kavir380", "flatbed")),
        "plus zagros flatbed in Yazd": (Scenario(model="zagros420"), ("zagros420", "flatbed")),
    }
    for name, (scenario, extra) in cases.items():
        rows = [run(content, scenario, seed, second=extra) for seed in range(runs)]
        out[name] = {
            "per_job": summary([r["profit_per_job"] for r in rows]),
            "per_day": summary([r["profit_per_day"] for r in rows]),
            "second_truck_share": sum(r["second_jobs"] for r in rows) / (runs * scenario.jobs),
        }
    return out


def careful_vs_balanced(runs: int = 1200) -> dict[str, Any]:
    """Paired difference per job in the costly-repairs market, on identical seeds."""
    content, out = load(), {}
    for trailer in ("tipper", "flatbed"):
        sc = scenarios.strategies(trailer, **scenarios.MARKETS["costly repairs"])
        out[trailer] = summary(
            [
                float(run(content, sc["careful"], 10_000 + i)["profit_per_job"])
                - float(run(content, sc["balanced"], 10_000 + i)["profit_per_job"])
                for i in range(runs)
            ]
        )
    return out


def fairness(runs: int, windows: tuple[int, ...] = (10, 20, 30, 40, 60)) -> dict[str, Any]:
    """Free and paying player with the same kit, on the same seeds, over growing windows."""
    content = load()
    out: dict[str, Any] = {}
    free_plan = scenarios.PROGRESSION["free: truck + parts"]
    paid_plan = scenarios.PROGRESSION["coins: truck + parts"]
    for jobs in windows:
        free = [run(content, replace(free_plan, jobs=jobs), 10_000 + i) for i in range(runs)]
        paid = [run(content, replace(paid_plan, jobs=jobs), 10_000 + i) for i in range(runs)]

        def mean(rows: list[dict[str, Any]], key: str) -> float:
            return statistics.fmean(float(r[key]) for r in rows)

        def median(rows: list[dict[str, Any]], key: str) -> float:
            return statistics.median(float(r[key]) for r in rows)

        per_job = mean(free, "operating_profit") / jobs
        cash_lead = median(paid, "end_cash") - median(free, "end_cash")
        out[str(jobs)] = {
            "profit_per_job_free": per_job,
            "profit_per_job_paid": mean(paid, "operating_profit") / jobs,
            "profit_lead": mean(paid, "operating_profit") / mean(free, "operating_profit") - 1,
            "cash_median_free": median(free, "end_cash"),
            "cash_median_paid": median(paid, "end_cash"),
            "cash_lead_in_free_jobs": cash_lead / per_job,
            "upgraded_share_free": mean(free, "upgraded_jobs") / jobs,
            "upgraded_share_paid": mean(paid, "upgraded_jobs") / jobs,
        }
    return out


def affordability(runs: int) -> dict[str, Any]:
    """Cash a free player holds at contracts 8 and 18, against what all five parts cost."""
    content = load()
    prices = {code: p["cash"] for code, p in content["vehicles"]["parts"].items()}
    out: dict[str, Any] = {"prices": prices, "all_five": sum(prices.values())}
    for jobs in (8, 18):
        cash = sorted(
            run(content, Scenario(jobs=jobs), 10_000 + i)["end_cash"] for i in range(runs)
        )
        out[f"cash_at_{jobs}"] = {
            "p10": cash[runs // 10],
            "p50": cash[runs // 2],
            "share_affording_all_five": sum(c >= out["all_five"] for c in cash) / runs,
        }
    return out


def pace(runs: int) -> dict[str, Any]:
    """Pace on one identical load, then forced over whole careers with everything else equal."""
    content = load()
    game = engine.new_game(content, 1)
    offer = Offer(
        "x", "ore_yzd", "MINE", "YZD", "tipper", 20, 430, 23_500_000, "standard", False, 9
    )
    out: dict[str, Any] = {"one_load": {}, "forced": {}}
    for name in content["economy"]["pace"]:
        q = trip.quote(content, game.trucks[1], offer, offer.price, 20, name)
        out["one_load"][name] = {
            "travel_minutes": q.travel_minutes,
            "economic_result": q.economic_result,
        }
        result = aggregate(Scenario(policies.Plan(force_pace=name)), runs)
        out["forced"][name] = {
            "per_job": result["profit_per_job"]["mean"],
            "per_day": result["profit_per_day"]["mean"],
            "incidents_per_job": result["incidents_per_job"],
            "bad_outcome_share": result["bad_outcome_share"],
        }
    return out


def skilled_flip(runs: int) -> dict[str, Any]:
    """A patient trader: best-value listing, asks high, haggles, waits for a fair buyer."""
    content = load()
    step = content["negotiation"]["price_step"]
    profits: list[float] = []
    for seed in range(runs):
        game = engine.new_game(content, seed)
        game.stage = 2
        game.wallet.receive("test_funds", 2_000_000_000)
        try:
            listing = max(
                dealing.used_listings(content, game),
                key=lambda kv: (
                    valuation.value(content, kv[1], game.day)
                    - dealing.open_listing(content, game, kv[0]).current
                ),
            )[0]
            bought = policies.buy_used(content, game, listing)
            if bought is None:
                continue
            day = game.day
            proceeds = _patient_sale(content, game, bought[0], step)
        except RuleError:
            continue
        if proceeds:
            idle = content["economy"]["idle_day_cost"] * (game.day - day)
            profits.append(float(proceeds - bought[1] - idle))
    return {
        "completed": len(profits),
        **summary(profits),
        "profitable_share": sum(p > 0 for p in profits) / len(profits),
    }


def _patient_sale(content: Content, game: Game, truck_id: int, step: int) -> int:
    fair = dealing.estimate(content, game, truck_id)
    dealing.list_truck(content, game, truck_id, fair * 115 // 100 // step * step)
    for attempt in range(40):
        key = dealing.next_buyer(content, game, truck_id)
        if key is None:
            haulage.pass_day(content, game)
            continue
        session = game.sessions[key]
        ask = max(session.current + step, session.current * 118 // 100 // step * step)
        while session.state == "active" and session.patience > 1 and ask > session.current:
            dealing.negotiate(content, game, key, session.turn, "offer", ask)
            ask = (ask + session.current) // 2 // step * step
        if session.state == "active":
            dealing.negotiate(content, game, key, session.turn, "accept")
        if session.state == "agreed" and (session.agreed >= fair * 9 // 10 or attempt >= 30):
            return dealing.confirm_sale(content, game, key, session.turn)
        haulage.pass_day(content, game)
    return 0


# The exact sizes used for the committed results.
EXPERIMENTS: dict[str, Callable[[], dict[str, Any]]] = {
    "matched": lambda: matched(150),
    "fairness": lambda: fairness(500),
    "affordability": lambda: affordability(1000),
    "pace": lambda: pace(300),
    "skilled_flip": lambda: skilled_flip(600),
    "flips": lambda: flips(600),
    "fleet": lambda: fleet(500),
    "coins": lambda: coins(20, 1100),
    "returns": lambda: returns(300, (900, 1200, 1500, 1600, 1700, 1900, 2150, 2400)),
    "parts_kavir380": lambda: parts(170, ("kavir380",)),
    "parts_zagros420": lambda: parts(170, ("zagros420",)),
    "careful_vs_balanced_paired": careful_vs_balanced,
}


def main() -> None:
    """python -m tools.balance.experiments NAME [NAME ...]"""
    results = Path(__file__).parent / "results"
    for name in sys.argv[1:] or list(EXPERIMENTS):
        results.joinpath(f"{name}.json").write_text(
            json.dumps(EXPERIMENTS[name](), indent=1), "utf-8"
        )
        print(name, "written")


if __name__ == "__main__":
    main()
