"""Matched-configuration, resale, part payback and return-load experiments."""

import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from simulation import dealing, engine, ownership
from simulation.content import load
from simulation.errors import RuleError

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


# The exact sizes used for the committed results.
EXPERIMENTS: dict[str, Callable[[], dict[str, Any]]] = {
    "matched": lambda: matched(150),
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
