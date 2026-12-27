"""Reputation, stages and earned coins."""

from .content import Content
from .money import apply_bp


def update_reputation(content: Content, reputation: int, score_key: str) -> int:
    economy = content["economy"]
    difference = economy[score_key] - reputation
    step = apply_bp(abs(difference), economy["reputation_alpha_bp"])
    return reputation + (step if difference >= 0 else -step)


def stage(content: Content, current: int, deliveries: int, reputation: int, revenue: int) -> int:
    """Stages never go backwards."""
    economy = content["economy"]
    if (
        current < 2
        and deliveries >= economy["stage2_deliveries"]
        and (reputation >= economy["stage2_reputation"])
    ):
        current = 2
    if (
        current == 2
        and deliveries >= economy["stage3_deliveries"]
        and (revenue >= economy["stage3_revenue"])
    ):
        current = 3
    return current
