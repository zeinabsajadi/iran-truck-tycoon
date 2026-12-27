import json

import pytest

from simulation import dealing, negotiation
from simulation.errors import RuleError
from simulation.negotiation import Facts
from simulation.vehicles import COMPONENTS, Truck

from .conftest import unlock

M = 1_000_000


def truck(defects=("oil_leak", "frame_crack"), engine=6_300):
    condition = {"engine": engine, "gearbox": 7_100, "chassis": 7_900, "tyres": 6_600}
    return Truck(5, "kavir380", "YZD", condition, None, "used", 200_000, 0, {}, list(defects))


def buy(content, honesty="ordinary", temperament="dealer", seed=3, **kwargs):
    return negotiation.open_buy(
        content, Facts.of(truck(**kwargs)), seed, 0, temperament=temperament, honesty=honesty
    )


def act(content, session, choice, amount=None):
    negotiation.act(content, session, session.turn, choice, amount)


def play_all_questions(content, session):
    for component in COMPONENTS:
        if f"ask:{component}" in negotiation.choices(content, session):
            act(content, session, f"ask:{component}")


def test_worked_price_sequence(content):
    session = buy(content, temperament="owner", defects=())
    session.current, session.reservation = 220 * M, 184 * M
    for offer, expected in ((170, 208), (190, 202), (196, 200)):
        act(content, session, "offer", offer * M)
        assert (session.state, session.current) == ("active", expected * M)
    act(content, session, "offer", 198 * M)
    assert (session.state, session.agreed) == ("agreed", 198 * M)


@pytest.mark.parametrize("honesty", ["honest", "ordinary", "opportunistic"])
def test_only_fraudulent_sellers_state_falsehoods(content, honesty):
    for seed in range(150):
        session = buy(content, honesty, "owner", seed)
        play_all_questions(content, session)
        defects = content["negotiation"]["defects"]
        for statement in session.statements:
            assert statement.claim != "deny"
            if statement.claim == "unknown":
                assert not any(
                    defects[d]["component"] == statement.component for d in session.seller_knowledge
                )
            if statement.claim == "admit":
                assert statement.defect in session.facts.truck.defects


def test_fraudulent_seller_denies_and_can_be_confronted(content):
    session = buy(content, "fraudulent")
    act(content, session, "ask:engine")
    assert session.statements[-1].claim == "deny"
    assert "oil_leak" not in session.known
    act(content, session, "inspect:full")
    assert "confront:engine" in negotiation.choices(content, session)
    before = session.current
    act(content, session, "confront:engine")
    assert session.current < before


def test_honesty_levels_differ_on_the_same_truck(content):
    said = {}
    for honesty in ("honest", "ordinary", "opportunistic", "fraudulent"):
        session = buy(content, honesty)
        at_open = len(session.statements)
        play_all_questions(content, session)
        said[honesty] = (
            at_open,
            next(s.claim for s in session.statements if s.component == "engine"),
        )
    assert said["honest"] == (2, "admit")
    assert said["ordinary"] == (0, "admit")
    assert said["opportunistic"] == (0, "evade")
    assert said["fraudulent"] == (0, "deny")


def test_dialogue_and_inspection_never_change_the_truck(content):
    vehicle = truck()
    snapshot = (dict(vehicle.condition), list(vehicle.defects))
    session = negotiation.open_buy(content, Facts.of(vehicle), 1, 0, honesty="fraudulent")
    play_all_questions(content, session)
    act(content, session, "inspect:full")
    act(content, session, "offer", 1 * M)
    assert (vehicle.condition, vehicle.defects) == snapshot
    assert (session.facts.truck.condition, session.facts.truck.defects) == snapshot


def test_basic_inspection_can_miss_but_never_invents(content):
    session = buy(content, defects=("oil_leak", "injector", "frame_crack"))
    act(content, session, "inspect:basic")
    seen = negotiation.report(content, session)
    assert seen["defects"] == ["oil_leak"]
    assert "chassis" not in seen["components"]
    low, high = seen["components"]["engine"]
    assert low <= 6_300 <= high and high - low == 800
    act(content, session, "inspect:full")
    full = negotiation.report(content, session)
    assert set(full["defects"]) == {"oil_leak", "injector", "frame_crack"}
    assert full["components"]["engine"] == [6_300, 6_300]


def test_citing_a_fault_lowers_the_price_once(content):
    session = buy(content, temperament="owner")
    act(content, session, "inspect:full")
    code = sorted(session.known)[0]
    before = session.current
    act(content, session, f"cite:{code}")
    assert session.current <= before
    with pytest.raises(RuleError) as error:
        act(content, session, f"cite:{code}")
    assert error.value.code == "OPTION_NOT_ALLOWED"


def test_known_fault_is_not_discounted_twice_from_the_floor(content):
    session = buy(content)  # a dealer knows every fault, so the floor already includes it
    act(content, session, "inspect:full")
    floor = session.reservation
    act(content, session, "cite:oil_leak")
    assert session.reservation == floor


def test_lowballs_end_the_talk_and_it_stays_ended(content):
    session = buy(content, temperament="impatient")
    while session.state == "active":
        act(content, session, "offer", 1 * M)
    assert session.state == "ended"
    assert negotiation.choices(content, session) == []


@pytest.mark.parametrize(
    ("choice", "amount", "code"),
    [
        ("offer", None, "AMOUNT_REQUIRED"),
        ("offer", 1_500_000, "BAD_AMOUNT"),
        ("offer", -M, "BAD_AMOUNT"),
        ("cite:oil_leak", None, "OPTION_NOT_ALLOWED"),
    ],
)
def test_bad_actions_are_rejected_without_changes(content, choice, amount, code):
    session = buy(content, "ordinary")
    with pytest.raises(RuleError) as error:
        act(content, session, choice, amount)
    assert error.value.code == code
    assert (session.turn, session.offers_used) == (0, 0)


def test_stale_turn_is_rejected(content):
    session = buy(content)
    act(content, session, "ask:engine")
    with pytest.raises(RuleError) as error:
        negotiation.act(content, session, 0, "ask:gearbox")
    assert error.value.code == "STALE_TURN"


def test_same_seed_and_choices_give_the_same_conversation(content):
    def run():
        session = buy(content, "opportunistic", seed=9)
        play_all_questions(content, session)
        act(content, session, "offer", 100 * M)
        return session.messages, session.current, session.reservation

    assert run() == run()


def test_public_view_hides_the_secrets(content):
    session = buy(content, "fraudulent", "hard_bargainer")
    act(content, session, "ask:engine")
    view = negotiation.public_view(content, session)
    text = json.dumps(view, ensure_ascii=False)
    for secret in (
        "fraudulent",
        "hard_bargainer",
        "reservation",
        "seller_knowledge",
        "patience",
        "honesty",
        "oil_leak",
        "frame_crack",
        str(session.reservation),
    ):
        assert secret not in text


def test_reopening_keeps_the_conversation(content, game):
    unlock(game)
    key = dealing.used_listings(content, game)[0][0]
    first = dealing.open_listing(content, game, key)
    dealing.negotiate(content, game, key, 0, "ask:engine")
    again = dealing.open_listing(content, game, key)
    assert again is first and again.turn == 1


def test_inspection_is_paid_and_needs_cash(content, game):
    unlock(game, 0)
    game.wallet.spend("drain", game.wallet.cash)
    key = dealing.used_listings(content, game)[0][0]
    dealing.open_listing(content, game, key)
    with pytest.raises(RuleError) as error:
        dealing.negotiate(content, game, key, 0, "inspect:full")
    assert error.value.code == "INSUFFICIENT_FUNDS"
    assert game.sessions[key].inspected_tier == 0


def test_buyer_who_inspects_finds_a_concealed_fault(content):
    vehicle = truck()
    kwargs = {"player_known": {"oil_leak"}, "buyer": "meticulous"}
    hidden = negotiation.open_sell(
        content, Facts.of(vehicle), 1, 0, 200 * M, disclosed=set(), **kwargs
    )
    told = negotiation.open_sell(
        content, Facts.of(vehicle), 1, 0, 200 * M, disclosed={"oil_leak"}, **kwargs
    )
    assert hidden.concealed_found and not told.concealed_found


def test_buyer_never_pays_above_the_ceiling(content):
    for seed in range(200):
        session = negotiation.open_sell(
            content, Facts.of(truck()), seed, 0, 900 * M, player_known=set(), disclosed=set()
        )
        ask = 400
        while session.state == "active":
            act(content, session, "offer", ask * M)
            ask -= 25
        if session.state == "agreed":
            assert session.agreed <= session.reservation
