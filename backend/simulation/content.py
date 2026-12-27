"""Loads and validates the data files. Content is read-only at run time."""

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

CONTENT_DIR = Path(__file__).resolve().parent.parent / "content"
FILES = ("economy", "world", "vehicles", "events", "negotiation")

Content = dict[str, Any]


class ContentError(Exception):
    pass


def _check(condition: bool, message: str) -> None:
    if not condition:
        raise ContentError(message)


def _reject_floats(value: object, path: str) -> None:
    _check(not isinstance(value, float), f"{path}: floating-point values are not allowed")
    if isinstance(value, dict):
        for key, child in value.items():
            _reject_floats(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            _reject_floats(child, f"{path}[{index}]")


def validate(content: Content) -> None:
    _reject_floats(content, "content")
    world, vehicles = content["world"], content["vehicles"]
    nodes = set(world["nodes"])
    for a, b, km in world["roads"]:
        _check({a, b} <= nodes and km > 0, f"bad road {a}-{b}")
    for lane in world["lanes"]:
        _check({lane["origin"], lane["dest"]} <= nodes, f"bad lane {lane['id']}")
        _check(lane["trailer"] in ("tipper", "flatbed"), f"bad trailer {lane['id']}")
    _check(len({lane["id"] for lane in world["lanes"]}) == len(world["lanes"]), "duplicate lane")
    _check(
        set(world["local_nodes"]) == nodes, "every node needs local work, or a truck is stranded"
    )
    for code, part in vehicles["parts"].items():
        _check(part["cash"] > 0 and part["coins"] > 0, f"part {code} needs both prices")
    for event in content["events"]["events"]:
        _check(len(event["options"]) >= 2, f"event {event['code']} needs choices")
        _check(
            any(o["cost"] == 0 for o in event["options"]) or event["code"] == "puncture",
            f"event {event['code']} needs a free option",
        )
    shares = content["negotiation"]["honesty_shares_bp"]
    _check(sum(shares.values()) == 10_000, "honesty shares must total 100%")
    for code, defect in content["negotiation"]["defects"].items():
        _check(defect["component"] in content["economy"]["wear_km_per_point"], f"defect {code}")


@lru_cache(maxsize=1)
def load(directory: Path = CONTENT_DIR) -> Content:
    content = {name: json.loads((directory / f"{name}.json").read_text("utf-8")) for name in FILES}
    validate(content)
    return content
