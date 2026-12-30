"""python -m tools.balance.report GROUP [--runs N] [--out FILE]"""

import argparse
import json
import statistics
from dataclasses import replace
from pathlib import Path
from typing import Any

from simulation.content import load

from . import scenarios
from .runner import Scenario, run

SEED_BASE = 10_000


def quantile(values: list[float], share: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(share * len(ordered)))]


def summary(values: list[float]) -> dict[str, float]:
    spread = statistics.stdev(values) if len(values) > 1 else 0.0
    return {
        "mean": statistics.fmean(values),
        "ci95": 1.96 * spread / len(values) ** 0.5,
        "p10": quantile(values, 0.1),
        "p50": quantile(values, 0.5),
        "p90": quantile(values, 0.9),
    }


def reached(rows: list[dict[str, Any]], key: str) -> dict[str, Any]:
    values = [r[key] if r[key] is not None else 10**6 for r in rows]
    return {
        "p50": quantile(values, 0.5),
        "p90": quantile(values, 0.9),
        "share": sum(r[key] is not None for r in rows) / len(rows),
    }


def aggregate(scenario: Scenario, runs: int) -> dict[str, Any]:
    content = load()
    rows = [run(content, scenario, SEED_BASE + i) for i in range(runs)]
    result: dict[str, Any] = {
        key: summary([float(r[key]) for r in rows])
        for key in (
            "profit_per_job",
            "profit_per_day",
            "end_cash",
            "net_worth",
            "revenue",
            "expenses",
            "operating_profit",
            "debt",
            "coins",
            "completed",
            "failed",
            "late",
            "days",
            "parts_spent",
            "wear_added",
        )
    }
    for key in ("stage2", "stage3", "zagros", "parts"):
        result[key] = reached(rows, key)
    result["debt_ever_share"] = sum(r["ever_debt"] for r in rows) / runs
    result["debt_owing_share"] = sum(r["debt"] > 0 for r in rows) / runs
    result["stalled_share"] = sum(r["stalled"] for r in rows) / runs
    for trailer in ("tipper", "flatbed"):
        offered = sum(r["returns"][trailer][0] for r in rows)
        rejected = sum(r["returns"][trailer][1] for r in rows)
        result[f"return_{trailer}"] = {
            "offered": offered,
            "rejected_share": rejected / offered if offered else None,
        }
    result["late_share"] = sum(r["late"] for r in rows) / (runs * scenario.jobs)
    result["failed_share"] = sum(r["failed"] for r in rows) / (runs * scenario.jobs)
    result["incidents_per_job"] = sum(r["incidents"] for r in rows) / (runs * scenario.jobs)
    result["bad_outcome_share"] = result["late_share"] + result["failed_share"]
    result["sold_share"] = sum(any(h[1] == "sold" for h in r["history"]) for r in rows) / runs
    result["runs"], result["jobs"] = runs, scenario.jobs
    return result


def group(name: str, runs: int) -> dict[str, Any]:
    name, _, only = name.partition(":")
    if name == "markets":
        out = {}
        chosen = only.split(",") if only else list(scenarios.MARKETS)
        for market in chosen:
            extra = scenarios.MARKETS[market]
            for trailer in ("tipper", "flatbed"):
                for strategy, sc in scenarios.strategies(trailer, **extra).items():
                    out[f"{market}|{trailer}|{strategy}"] = aggregate(sc, runs)
        return out
    if name == "progression":
        keys = list(scenarios.PROGRESSION)
        if only:
            keys = [keys[int(i)] for i in only.split(",")]
        return {k: aggregate(scenarios.PROGRESSION[k], runs) for k in keys}
    if name == "waiting":
        base = Scenario()
        waits = replace(base, plan=replace(base.plan, wait_for_better=True))
        return {"no wait": aggregate(base, runs), "waits": aggregate(waits, runs)}
    raise SystemExit(f"unknown group {name}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("group")
    parser.add_argument("--runs", type=int, default=500)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    text = json.dumps(group(args.group, args.runs), indent=1)
    if args.out:
        args.out.write_text(text, "utf-8")
    else:
        print(text)


if __name__ == "__main__":
    main()
