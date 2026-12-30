import ast
import copy
from pathlib import Path

import pytest

from simulation import engine, market, rng
from simulation.content import ContentError, load, validate
from simulation.money import apply_bp, div_round, round_down, round_up

PACKAGE = Path(__file__).resolve().parents[1]
ALLOWED = {
    "dataclasses",
    "decimal",
    "functools",
    "hashlib",
    "json",
    "pathlib",
    "typing",
    "collections",
    "simulation",
}


def sources():
    return [p for p in PACKAGE.glob("*.py")]


@pytest.mark.parametrize("path", sources(), ids=lambda p: p.name)
def test_domain_imports_only_the_standard_library(path):
    for node in ast.walk(ast.parse(path.read_text("utf-8"))):
        names = []
        if isinstance(node, ast.Import):
            names = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            names = [node.module or ""]
        for name in names:
            assert name.split(".")[0] in ALLOWED, f"{path.name} imports {name}"


@pytest.mark.parametrize("path", sources(), ids=lambda p: p.name)
def test_domain_has_no_floating_point(path):
    for node in ast.walk(ast.parse(path.read_text("utf-8"))):
        assert not (isinstance(node, ast.Constant) and isinstance(node.value, float))
        assert not (
            isinstance(node, ast.BinOp)
            and isinstance(node.op, ast.Div)
            and path.name != "content.py"
        ), f"{path.name}:{node.lineno} true division"
        assert not (isinstance(node, ast.Name) and node.id == "float" and path.name != "content.py")


@pytest.mark.parametrize(("n", "d", "expected"), [(5, 2, 3), (-5, 2, -2), (4, 3, 1), (0, 7, 0)])
def test_rounding(n, d, expected):
    assert div_round(n, d) == expected


def test_ratios_round_once_and_steps():
    assert apply_bp(1001, 5000, 5000) == 250
    assert round_up(1001, 500) == 1500
    assert round_down(1499, 500) == 1000
    with pytest.raises(ValueError):
        div_round(1, 0)


def test_rolls_are_reproducible_and_keyed():
    assert rng.roll(1, "a", 2) == rng.roll(1, "a", 2)
    assert rng.roll(1, "a", 2) != rng.roll(2, "a", 2)
    assert 0 <= rng.roll(9, "x") < 1_000_000
    assert rng.roll(7, "position", 3) == 0 or rng.roll(7, "position", 3) > 0


def test_content_is_valid():
    validate(load())


@pytest.mark.parametrize(
    ("path", "bad"),
    [
        (("economy", "start_cash"), 1.5),
        (("negotiation", "honesty_shares_bp", "honest"), 1),
        (("vehicles", "parts", "eco", "cash"), 0),
    ],
)
def test_bad_content_is_rejected(path, bad):
    broken = copy.deepcopy(load())
    target = broken
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = bad
    with pytest.raises(ContentError):
        validate(broken)


def test_default_content_never_offers_urgent_contracts(content):
    game = engine.new_game(content, 1)
    for day in range(1, 300):
        market.advance(content, game.market, day)
        assert all(offer.kind != "urgent" for offer in game.market.offers.values())
