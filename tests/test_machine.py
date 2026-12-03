
import pytest

from backend.app.core.machine import TuringMachine
from backend.app.core.transition import Transition


@pytest.fixture
def machine():
    return TuringMachine(
        states=["q0", "q1", "q2"],
        input_alphabet=["a"],
        tape_alphabet=["a", "_"],
        initial_state="q0",
        final_states=["q2"],
        transitions=[
            Transition("q0", "a", "q1", "a", "D"),
            Transition("q1", "a", "q1", "a", "D"),
            Transition("q1", "_", "q2", "_", "D")
        ]
    )


def test_machine_creation(machine):
    assert machine.states == frozenset(
        ["q0", "q1", "q2"]
    )

    assert machine.input_alphabet == frozenset(["a"])
    assert machine.tape_alphabet == frozenset(["a", "_"])
    assert machine.initial_state == "q0"
    assert machine.final_states == frozenset(["q2"])
    assert machine.blank_symbol == "_"


def test_transition_count(machine):
    assert machine.transition_count == 3


def test_get_transition(machine):
    transition = machine.get_transition("q0", "a")

    assert transition is not None
    assert transition.next_state == "q1"
    assert transition.write_symbol == "a"
    assert transition.direction == "D"


def test_missing_transition(machine):
    assert machine.get_transition("q0", "_") is None


def test_has_transition(machine):
    assert machine.has_transition("q1", "a") is True
    assert machine.has_transition("q0", "_") is False


def test_final_state(machine):
    assert machine.is_final_state("q2") is True
    assert machine.is_final_state("q0") is False


@pytest.mark.parametrize("word", ["a", "aa", "aaaa", ""])
def test_valid_word(machine, word):
    assert machine.is_valid_word(word) is True


@pytest.mark.parametrize("word", ["b", "ab", "_", "X"])
def test_invalid_word(machine, word):
    assert machine.is_valid_word(word) is False


def test_transitions_property(machine):
    transitions = machine.transitions

    assert isinstance(transitions, tuple)
    assert len(transitions) == 3


def test_nondeterministic_machine():
    with pytest.raises(
        ValueError,
        match="determinística"
    ):
        TuringMachine(
            states=["q0", "q1", "q2"],
            input_alphabet=["a"],
            tape_alphabet=["a", "_"],
            initial_state="q0",
            final_states=["q2"],
            transitions=[
                Transition("q0", "a", "q1", "a", "D"),
                Transition("q0", "a", "q2", "a", "E")
            ]
        )


def test_large_transition_function():
    total_states = 10000

    states = [
        f"q{i}"
        for i in range(total_states)
    ]

    transitions = [
        Transition(
            f"q{i}",
            "a",
            f"q{i + 1}",
            "a",
            "D"
        )
        for i in range(total_states - 1)
    ]

    machine = TuringMachine(
        states=states,
        input_alphabet=["a"],
        tape_alphabet=["a", "_"],
        initial_state="q0",
        final_states=["q9999"],
        transitions=transitions
    )

    assert machine.transition_count == 9999

    transition = machine.get_transition("q9998", "a")

    assert transition is not None
    assert transition.next_state == "q9999"

    assert machine.is_final_state("q9999") is True
    assert machine.get_transition("q9999", "a") is None
