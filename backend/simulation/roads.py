"""Shortest road distances between nodes."""

from functools import lru_cache

from .content import load


@lru_cache(maxsize=1)
def _table() -> dict[tuple[str, str], int]:
    world = load()["world"]
    nodes = list(world["nodes"])
    far = 10**9
    table = {(a, b): 0 if a == b else far for a in nodes for b in nodes}
    for a, b, km in world["roads"]:
        table[a, b] = table[b, a] = km
    for via in nodes:
        for a in nodes:
            for b in nodes:
                table[a, b] = min(table[a, b], table[a, via] + table[via, b])
    return table


def distance(a: str, b: str) -> int:
    return _table()[a, b]


def has_old_road(a: str, b: str) -> bool:
    return any({a, b} == set(pair) for pair in load()["world"]["old_roads"])
