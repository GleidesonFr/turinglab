
import pytest

from backend.app.core.machine import TuringMachine
from backend.app.core.transition import Transition
from backend.app.core.simulator import TuringSimulator
from backend.app.core.status import SimulationStatus
from backend.app.core.exceptions import MachineValidationError


@pytest.fixture
def anbn_machine():
    """Máquina que reconhece a^n b^n, com n >= 1."""

    return TuringMachine(
        states=["q0", "q1", "q2", "q3", "q4"],
        input_alphabet=["a", "b"],
        tape_alphabet=["a", "b", "X", "Y", "_"],
        initial_state="q0",
        final_states=["q4"],
        transitions=[
            Transition("q0", "a", "q1", "X", "D"),
            Transition("q0", "X", "q0", "X", "D"),
            Transition("q0", "Y", "q3", "Y", "D"),

            Transition("q1", "a", "q1", "a", "D"),
            Transition("q1", "Y", "q1", "Y", "D"),
            Transition("q1", "b", "q2", "Y", "E"),

            Transition("q2", "a", "q2", "a", "E"),
            Transition("q2", "X", "q2", "X", "E"),
            Transition("q2", "Y", "q2", "Y", "E"),
            Transition("q2", "_", "q0", "_", "D"),

            Transition("q3", "Y", "q3", "Y", "D"),
            Transition("q3", "_", "q4", "_", "D")
        ]
    )


@pytest.fixture
def infinite_machine():
    """Máquina que se move indefinidamente à direita."""

    return TuringMachine(
        states=["q0", "q1"],
        input_alphabet=["a"],
        tape_alphabet=["a", "_"],
        initial_state="q0",
        final_states=["q1"],
        transitions=[
            Transition("q0", "a", "q0", "a", "D"),
            Transition("q0", "_", "q0", "_", "D")
        ]
    )


@pytest.mark.parametrize(
    "word",
    ["ab", "aabb", "aaabbb", "aaaabbbb", "aaaaabbbbb"]
)
def test_accepted_words(anbn_machine, word):
    simulator = TuringSimulator(anbn_machine)

    result = simulator.run(word)

    assert result.status == SimulationStatus.ACCEPTED
    assert result.accepted is True
    assert result.halted is True
    assert result.final_state == "q4"


@pytest.mark.parametrize(
    "word",
    ["", "a", "b", "ba", "aab", "abb", "abab", "aaabbbb"]
)
def test_rejected_words(anbn_machine, word):
    simulator = TuringSimulator(anbn_machine)

    result = simulator.run(word)

    assert result.status == SimulationStatus.REJECTED
    assert result.accepted is False
    assert result.halted is True


@pytest.mark.parametrize(
    "word",
    ["abc", "X", "a_b", "123"]
)
def test_invalid_input(anbn_machine, word):
    simulator = TuringSimulator(anbn_machine)

    result = simulator.run(word)

    assert result.status == SimulationStatus.INVALID_INPUT
    assert result.accepted is None
    assert result.halted is False
    assert result.steps == 0


def test_single_step(anbn_machine):
    simulator = TuringSimulator(anbn_machine)

    simulator.reset("aabb")

    transition = simulator.step()

    assert transition is not None
    assert transition.current_state == "q0"
    assert transition.next_state == "q1"

    assert simulator.current_state == "q1"
    assert simulator.steps == 1

    assert simulator.tape.head == 1
    assert simulator.tape.get_content() == [
        "X", "a", "b", "b"
    ]


def test_initial_configuration(anbn_machine):
    simulator = TuringSimulator(anbn_machine)

    simulator.reset("aabb")

    assert simulator.current_state == "q0"
    assert simulator.steps == 0
    assert simulator.tape.head == 0
    assert simulator.status == SimulationStatus.RUNNING
    assert simulator.last_transition is None


def test_manual_execution(anbn_machine):
    simulator = TuringSimulator(anbn_machine)

    simulator.reset("aabb")

    while not simulator.finished:
        simulator.step()

    result = simulator.get_result()

    assert result.accepted is True
    assert result.final_state == "q4"


def test_resume_execution(anbn_machine):
    simulator = TuringSimulator(anbn_machine)

    simulator.reset("aabb")
    simulator.step()
    simulator.step()

    result = simulator.resume()

    assert result.accepted is True
    assert result.steps > 2


def test_step_after_completion(anbn_machine):
    simulator = TuringSimulator(anbn_machine)

    result = simulator.run("ab")

    previous_steps = result.steps
    previous_tape = simulator.tape.snapshot()

    transition = simulator.step()

    assert transition is None
    assert simulator.steps == previous_steps
    assert simulator.tape.snapshot() == previous_tape


def test_final_tape_content(anbn_machine):
    simulator = TuringSimulator(anbn_machine)

    result = simulator.run("aabb")

    content = "".join(result.tape["content"])

    assert content.strip("_") == "XXYY"


def test_left_expansion_during_execution(anbn_machine):
    simulator = TuringSimulator(anbn_machine)

    result = simulator.run("ab")

    assert result.accepted is True
    assert result.tape["left"] == -1


def test_step_limit(infinite_machine):
    simulator = TuringSimulator(
        infinite_machine,
        max_steps=100
    )

    result = simulator.run("a")

    assert result.status == (
        SimulationStatus.STEP_LIMIT_REACHED
    )

    assert result.steps == 100
    assert result.accepted is None
    assert result.halted is False
    assert simulator.finished is True


def test_accept_at_exact_step_limit():
    machine = TuringMachine(
        states=["q0", "q1"],
        input_alphabet=["a"],
        tape_alphabet=["a", "_"],
        initial_state="q0",
        final_states=["q1"],
        transitions=[
            Transition("q0", "a", "q1", "a", "D")
        ]
    )

    simulator = TuringSimulator(
        machine,
        max_steps=1
    )

    result = simulator.run("a")

    assert result.status == SimulationStatus.ACCEPTED
    assert result.steps == 1


def test_reject_at_exact_step_limit():
    machine = TuringMachine(
        states=["q0", "q1"],
        input_alphabet=["a"],
        tape_alphabet=["a", "_"],
        initial_state="q0",
        final_states=[],
        transitions=[
            Transition("q0", "a", "q1", "a", "D")
        ]
    )

    simulator = TuringSimulator(
        machine,
        max_steps=1
    )

    result = simulator.run("a")

    assert result.status == SimulationStatus.REJECTED
    assert result.steps == 1


def test_initial_state_is_final():
    machine = TuringMachine(
        states=["q0"],
        input_alphabet=["a"],
        tape_alphabet=["a", "_"],
        initial_state="q0",
        final_states=["q0"],
        transitions=[]
    )

    simulator = TuringSimulator(machine)

    result = simulator.run("")

    assert result.accepted is True
    assert result.steps == 0


def test_missing_initial_transition():
    machine = TuringMachine(
        states=["q0", "q1"],
        input_alphabet=["a"],
        tape_alphabet=["a", "_"],
        initial_state="q0",
        final_states=["q1"],
        transitions=[]
    )

    simulator = TuringSimulator(machine)

    result = simulator.run("a")

    assert result.accepted is False
    assert result.steps == 0


def test_invalid_machine():
    machine = TuringMachine(
        states=["q0"],
        input_alphabet=["a"],
        tape_alphabet=["a", "_"],
        initial_state="q99",
        final_states=[],
        transitions=[]
    )

    with pytest.raises(MachineValidationError):
        TuringSimulator(machine)


@pytest.mark.parametrize(
    "max_steps",
    [0, -1, None, 1.5, True]
)
def test_invalid_max_steps(
    anbn_machine,
    max_steps
):
    with pytest.raises(ValueError):
        TuringSimulator(
            anbn_machine,
            max_steps=max_steps
        )


def test_invalid_word_type(anbn_machine):
    simulator = TuringSimulator(anbn_machine)

    with pytest.raises(TypeError):
        simulator.run(123)


def test_run_many(anbn_machine):
    simulator = TuringSimulator(anbn_machine)

    words = ["ab", "aabb", "abab", "abc", ""]

    results = simulator.run_many(words)

    assert len(results) == 5

    assert [
        result.status for result in results
    ] == [
        SimulationStatus.ACCEPTED,
        SimulationStatus.ACCEPTED,
        SimulationStatus.REJECTED,
        SimulationStatus.INVALID_INPUT,
        SimulationStatus.REJECTED
    ]


def test_independent_simulations(anbn_machine):
    simulator = TuringSimulator(anbn_machine)

    first = simulator.run("aabb")
    second = simulator.run("ab")

    assert first.word == "aabb"
    assert second.word == "ab"

    assert "".join(
        first.tape["content"]
    ).strip("_") == "XXYY"

    assert "".join(
        second.tape["content"]
    ).strip("_") == "XY"


def test_result_serialization(anbn_machine):
    simulator = TuringSimulator(anbn_machine)

    result = simulator.run("ab")
    data = result.to_dict()

    assert data["word"] == "ab"
    assert data["status"] == "accepted"
    assert data["accepted"] is True
    assert data["halted"] is True
    assert data["final_state"] == "q4"

    assert isinstance(data["steps"], int)
    assert isinstance(data["tape"], dict)


def test_result_serialization_independence(anbn_machine):
    simulator = TuringSimulator(anbn_machine)

    result = simulator.run("ab")
    data = result.to_dict()

    data["tape"]["cells"][0] = "Z"

    assert result.tape["cells"][0] == "X"


def test_large_valid_word(anbn_machine):
    simulator = TuringSimulator(
        anbn_machine,
        max_steps=100000
    )

    word = ("a" * 100) + ("b" * 100)

    result = simulator.run(word)

    assert result.accepted is True
    assert result.steps > 10000

    assert "".join(
        result.tape["content"]
    ).strip("_") == (
        ("X" * 100) + ("Y" * 100)
    )


def test_large_infinite_execution(infinite_machine):
    simulator = TuringSimulator(
        infinite_machine,
        max_steps=100000
    )

    result = simulator.run("a")

    assert result.status == (
        SimulationStatus.STEP_LIMIT_REACHED
    )

    assert result.steps == 100000
    assert result.tape["head"] == 100000
    assert result.tape["right"] == 100000
    assert result.accepted is None
