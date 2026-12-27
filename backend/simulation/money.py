"""Integer arithmetic for money and ratios. Ratios are basis points (10_000 = 1)."""

BP = 10_000


def div_round(numerator: int, denominator: int) -> int:
    """Divide, rounding half up (towards +infinity on ties)."""
    if denominator <= 0:
        raise ValueError("denominator must be positive")
    return (2 * numerator + denominator) // (2 * denominator)


def apply_bp(amount: int, *ratios: int) -> int:
    """Multiply by several basis-point ratios, rounding once at the end."""
    numerator, denominator = amount, 1
    for ratio in ratios:
        numerator *= ratio
        denominator *= BP
    return div_round(numerator, denominator)


def clamp(value: int, low: int, high: int) -> int:
    return max(low, min(high, value))


def round_up(value: int, step: int) -> int:
    return -(-value // step) * step


def round_down(value: int, step: int) -> int:
    return value // step * step
