"""Truck condition, wear, repair and performance parts."""

from dataclasses import dataclass, field

from .content import Content
from .errors import require
from .money import BP, apply_bp, clamp, div_round

COMPONENTS = ("engine", "gearbox", "chassis", "tyres")
NON_USABLE = ("listed", "on_trip")


@dataclass
class Truck:
    id: int
    model: str
    node: str
    condition: dict[str, int]  # hundredths of a point, 0..10_000
    trailer: str | None = "tipper"
    acquired: str = "grant"  # grant | cash | coins | used
    odometer_km: int = 0
    created_day: int = 0
    parts: dict[str, str] = field(default_factory=dict)  # slot -> part code
    defects: list[str] = field(default_factory=list)
    status: str = "idle"

    @property
    def health(self) -> int:
        c = self.condition
        return div_round(4 * c["engine"] + 3 * c["gearbox"] + 3 * c["chassis"], 10)


@dataclass(frozen=True)
class Effects:
    fuel_bp: int
    speed: int
    engine_wear_bp: int
    tyre_wear_bp: int
    tyre_hazard_bp: int
    engine_hazard_bp: int


def effects(content: Content, truck: Truck) -> Effects:
    economy, parts = content["economy"], content["vehicles"]["parts"]
    fuel = engine_wear = tyre_wear = tyre = engine = BP
    speed = 0
    for code in truck.parts.values():
        part = parts[code]
        fuel = apply_bp(fuel, part.get("fuel_bp", BP))
        engine_wear = apply_bp(engine_wear, part.get("engine_wear_bp", BP))
        tyre_wear = apply_bp(tyre_wear, part.get("tyre_wear_bp", BP))
        tyre = apply_bp(tyre, part.get("tyre_hazard_bp", BP))
        engine = apply_bp(engine, part.get("engine_hazard_bp", BP))
        speed += part.get("speed", 0)
    floor = economy["hazard_floor_bp"]
    return Effects(
        fuel_bp=max(fuel, economy["fuel_cap_bp"]),
        speed=speed,
        engine_wear_bp=engine_wear,
        tyre_wear_bp=tyre_wear,
        tyre_hazard_bp=max(tyre, floor),
        engine_hazard_bp=max(engine, floor),
    )


def wear(content: Content, truck: Truck, km: int, *, loaded: bool, pace: str, road_bp: int) -> None:
    economy = content["economy"]
    model = content["vehicles"]["trucks"][truck.model]
    pace_bp = economy["pace"][pace]["wear_bp"]
    load_bp = BP if loaded else economy["empty_wear_bp"]
    part = effects(content, truck)
    for name in COMPONENTS:
        base = div_round(km * 100, economy["wear_km_per_point"][name])
        extra = {"engine": part.engine_wear_bp, "tyres": part.tyre_wear_bp}.get(name, BP)
        loss = apply_bp(base, pace_bp, load_bp, road_bp, model["wear_bp"], extra)
        truck.condition[name] = clamp(truck.condition[name] - loss, 500, BP)
    truck.odometer_km += km


def repair_cost(content: Content, truck: Truck, component: str, target: int) -> int:
    require(component in COMPONENTS, "UNKNOWN_COMPONENT", component)
    require(truck.condition[component] < target <= BP, "NOTHING_TO_REPAIR", component)
    per_point = content["economy"]["repair_cost_per_point"][component]
    return div_round((target - truck.condition[component]) * per_point, 100)


def patch(content: Content, truck: Truck, component: str, target: int) -> tuple[int, int]:
    """A cheaper temporary repair: returns (cost, new condition), restoring only part."""
    full = repair_cost(content, truck, component, target)
    economy = content["economy"]
    gain = apply_bp(target - truck.condition[component], economy["patch_restore_bp"])
    return apply_bp(full, economy["patch_cost_bp"]), truck.condition[component] + gain
