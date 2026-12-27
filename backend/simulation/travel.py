"""Time, fuel and deadline formulas."""

from .content import Content
from .money import BP, apply_bp, div_round
from .vehicles import Truck, effects


def speed_kmh(content: Content, truck: Truck, pace: str) -> int:
    return int(content["economy"]["pace"][pace]["speed"]) + effects(content, truck).speed


def driving_minutes(content: Content, km: int, speed: int) -> int:
    """Driving plus a rest after every full nine hours at the wheel."""
    drive = div_round(km * 60, speed)
    rest = drive // 540 * content["economy"]["rest_hours_per_9h_driving"] * 60
    return int(drive + rest)


def fuel_ml(
    content: Content, truck: Truck, km: int, load_t: int, pace: str, road_bp: int = BP
) -> int:
    vehicles = content["vehicles"]
    model = vehicles["trucks"][truck.model]
    per_100_x100 = (
        model["empty_l_per_100km"] * 100 + vehicles["load_l_per_tonne_100km_x100"] * load_t
    )
    base = div_round(per_100_x100 * km * 1000, 100 * 100)
    engine_penalty = BP + (BP - truck.condition["engine"]) // 4
    return apply_bp(
        base,
        content["economy"]["pace"][pace]["fuel_bp"],
        engine_penalty,
        effects(content, truck).fuel_bp,
        road_bp,
    )


def fuel_cost(content: Content, ml: int) -> int:
    return div_round(ml * content["economy"]["fuel_price_per_l"], 1000)


def road_cost(content: Content, minutes: int) -> int:
    """Driver food and lodging, pro rata. Charged only for time travelling."""
    return div_round(minutes * content["economy"]["road_cost_per_day"], 1440)


def delivery_window(content: Content, km: int, kind: str) -> int:
    economy = content["economy"]
    load = economy["local_load_hours" if kind == "local" else "load_hours"] * 60
    if kind == "express":
        return int(driving_minutes(content, km, economy["express_speed_kmh"]) + load)
    if kind == "urgent":
        return int(driving_minutes(content, km, economy["urgent_speed_kmh"]) + load)
    normal = driving_minutes(content, km, economy["pace"]["normal"]["speed"]) + load
    grace = economy["standard_grace_minutes"]
    if kind == "local":
        grace += economy["local_grace_minutes"]
    return int(apply_bp(normal, economy["standard_window_bp"]) + grace)
