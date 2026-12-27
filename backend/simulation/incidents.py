"""Which incidents can happen on a leg, and how likely they are."""

from decimal import Context, Decimal

from .content import Content
from .money import BP
from .rng import between
from .vehicles import Truck, effects

_CONTEXT = Context(prec=28)


def poisson_ppm(rate_ppm: int) -> int:
    """P(at least one) for an expected count of ``rate_ppm`` / 1e6, without floats."""
    exponent = _CONTEXT.divide(Decimal(-rate_ppm), Decimal(1_000_000))
    return 1_000_000 - int(_CONTEXT.multiply(_CONTEXT.exp(exponent), Decimal(1_000_000)))


def probability_ppm(
    content: Content,
    event: Content,
    truck: Truck,
    km: int,
    *,
    pace: str,
    loaded: bool,
    hazard_bp: int,
) -> int:
    economy, model = content["economy"], content["vehicles"]["trucks"][truck.model]
    rate = event["lambda_ppm_per_100km"] * km // 100
    driver = event.get("driver")
    if driver:
        shortfall = max(0, event["threshold"] - truck.condition[driver])
        rate = rate * (BP + event["slope_bp"] * shortfall // event["threshold"]) // BP
    if event["kind"] == "major":
        rate = rate * economy["pace"][pace]["hazard_bp"] // BP
        rate = rate * model["hazard_bp"] // BP
        rate = rate * (BP if loaded else economy["empty_wear_bp"]) // BP
        part = effects(content, truck)
        rate = rate * (part.tyre_hazard_bp if driver == "tyres" else part.engine_hazard_bp) // BP
        defects = content["negotiation"]["defects"]
        for code in truck.defects:
            if defects[code]["component"] == driver:
                rate = rate * 11_500 // BP
        rate = rate * hazard_bp // BP
    return poisson_ppm(rate)


def schedule(
    content: Content, seed: int, trip_id: int, leg_count: int
) -> list[tuple[int, int, str]]:
    """Fixed positions for every possible incident; whether it happens is decided on arrival."""
    plan = [
        (leg, between(0, 999_999, seed, "position", trip_id, leg, event["code"]), event["code"])
        for leg in range(leg_count)
        for event in content["events"]["events"]
    ]
    return sorted(plan)


def definition(content: Content, code: str) -> Content:
    return next(e for e in content["events"]["events"] if e["code"] == code)
