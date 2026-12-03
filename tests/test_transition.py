
import pytest

from dataclasses import FrozenInstanceError

from backend.app.core.transition import Transition


def test_create_transition():
    transition = Transition("q0", "a", "q1", "X", "D")

    assert transition.current_state == "q0"
    assert transition.read_symbol == "a"
    assert transition.next_state == "q1"
    assert transition.write_symbol == "X"
    assert transition.direction == "D"


def test_transition_key():
    transition = Transition("q0", "a", "q1", "X", "D")

    assert transition.key == ("q0", "a")


def test_transition_to_dict():
    transition = Transition("q0", "a", "q1", "X", "D")

    assert transition.to_dict() == {
        "current_state": "q0",
        "read_symbol": "a",
        "next_state": "q1",
        "write_symbol": "X",
        "direction": "D"
    }


def test_transition_string():
    transition = Transition("q0", "a", "q1", "X", "D")

    assert str(transition) == "δ(q0, a) = (q1, X, D)"


def test_transition_immutability():
    transition = Transition("q0", "a", "q1", "X", "D")

    with pytest.raises(FrozenInstanceError):
        transition.next_state = "q2"


def test_transition_equality():
    t1 = Transition("q0", "a", "q1", "X", "D")
    t2 = Transition("q0", "a", "q1", "X", "D")

    assert t1 == t2
