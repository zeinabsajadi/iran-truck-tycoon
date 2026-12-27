"""One valuation used for listings, buyer ceilings, resale and depreciation estimates."""

from collections.abc import Iterable

from .content import Content
from .money import BP, apply_bp
from .vehicles import Truck


def value(
    content: Content,
    truck: Truck,
    day: int,
    *,
    market_bp: int = BP,
    known_defects: Iterable[str] | None = None,
) -> int:
    """Fitted parts are deliberately ignored: they return to the locker on sale."""
    ref = content["vehicles"]["trucks"][truck.model]["ref_value"]
    age = max(6_000, BP - 3 * max(0, day - truck.created_day))
    used = max(5_000, BP - truck.odometer_km // 100)
    condition = 5_500 + apply_bp(4_500, truck.health)
    gross = apply_bp(ref, age, used, condition, market_bp)
    tyres = (BP - truck.condition["tyres"]) * 2_000
    known = truck.defects if known_defects is None else known_defects
    defects = sum(content["negotiation"]["defects"][code]["repair_cost"] for code in known)
    return int(max(apply_bp(ref, 2_500), gross - tyres - defects))


def depreciation_per_km(content: Content, model: str) -> int:
    """1% of reference value per 10,000 km."""
    return int(content["vehicles"]["trucks"][model]["ref_value"]) // 1_000_000
