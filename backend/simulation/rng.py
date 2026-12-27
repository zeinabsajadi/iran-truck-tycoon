"""Keyed, order-independent randomness: the same key always gives the same roll."""

from collections.abc import Sequence
from hashlib import blake2b


def roll(seed: int, *key: object) -> int:
    """A uniform integer in [0, 1_000_000)."""
    message = "|".join(str(part) for part in (seed, *key)).encode()
    return int.from_bytes(blake2b(message, digest_size=8).digest(), "big") % 1_000_000


def chance(probability_ppm: int, seed: int, *key: object) -> bool:
    return roll(seed, *key) < probability_ppm


def between(low: int, high: int, seed: int, *key: object) -> int:
    return low + roll(seed, *key) * (high - low + 1) // 1_000_000


def pick[T](items: Sequence[T], seed: int, *key: object) -> T:
    if not items:
        raise ValueError("nothing to pick from")
    return items[roll(seed, *key) * len(items) // 1_000_000]


def weighted(weights: dict[str, int], seed: int, *key: object) -> str:
    target = roll(seed, *key) * sum(weights.values()) // 1_000_000
    for name, weight in weights.items():
        target -= weight
        if target < 0:
            return name
    raise ValueError("weights must be positive")
