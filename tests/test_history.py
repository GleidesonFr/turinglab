
import pytest

from dataclasses import FrozenInstanceError

from backend.app.core.tape import Tape
from backend.app.core.transition import Transition
from backend.app.core.machine import TuringMachine
from backend.app.core.simulator import TuringSimulator
from backend.app.core.configuration import Configuration
from backend.app.core.execution_mode import ExecutionMode
from backend.app.core.history import ExecutionHistory
from backend.app.core.status import SimulationStatus


@pytest.fixture
def simple_machine():

    return TuringMachine(
        states=["q0", "q1", "q2"],
        input_alphabet=["a"],
        tape_alphabet=["a", "X", "_"],
        initial_state="q0",
        final_states=["q2"],
        transitions=[
            Transition("q0", "a", "q1", "X", "D"),
            Transition("q1", "a", "q1", "a", "D"),
            Transition("q1", "_", "q2", "_", "D")
        ]
    )


@pytest.fixture
def infinite_machine():

    return TuringMachine(
        states=["q0"],
        input_alphabet=["a"],
        tape_alphabet=["a", "_"],
        initial_state="q0",
        final_states=[],
        transitions=[
            Transition("q0", "a", "q0", "a", "D"),
            Transition("q0", "_", "q0", "_", "D")
        ]
    )


def test_initial_configuration():

    tape = Tape("aabb")

    configuration = Configuration.from_tape(
        step=0,
        state="q0",
        tape=tape
    )

    assert configuration.step == 0
    assert configuration.state == "q0"
    assert configuration.head == 0
    assert configuration.read_symbol == "a"
    assert configuration.notation == "[q0]aabb"
    assert configuration.transition is None


def test_configuration_after_movement():

    tape = Tape("aabb")

    tape.write("X")
    tape.move("D")

    configuration = Configuration.from_tape(
        step=1,
        state="q1",
        tape=tape
    )

    assert configuration.head == 1
    assert configuration.notation == "X[q1]abb"


def test_configuration_negative_position():

    tape = Tape("ab")
    tape.move("E")

    configuration = Configuration.from_tape(
        step=1,
        state="q1",
        tape=tape
    )

    assert configuration.head == -1
    assert configuration.left == -1
    assert configuration.read_symbol == "_"
    assert configuration.notation == "[q1]_ab"


def test_configuration_relative_index():

    tape = Tape("ab")

    tape.move("E")
    tape.move("E")

    tape.move("D")
    tape.move("D")

    configuration = Configuration.from_tape(
        step=4,
        state="q0",
        tape=tape
    )

    assert configuration.left == -2
    assert configuration.head == 0
    assert configuration.read_symbol == "a"
    assert configuration.notation == "__[q0]ab"


def test_empty_configuration():

    configuration = Configuration.from_tape(
        step=0,
        state="q0",
        tape=Tape()
    )

    assert configuration.notation == "[q0]_"
    assert configuration.read_symbol == "_"


def test_configuration_immutability():

    configuration = Configuration.from_tape(
        step=0,
        state="q0",
        tape=Tape("ab")
    )

    with pytest.raises(FrozenInstanceError):
        configuration.state = "q99"


def test_configuration_snapshot_independence():

    tape = Tape("ab")

    configuration = Configuration.from_tape(
        step=0,
        state="q0",
        tape=tape
    )

    tape.write("X")
    tape.move("D")

    assert configuration.content == ("a", "b")
    assert configuration.head == 0


def test_configuration_serialization():

    transition = Transition(
        "q0", "a", "q1", "X", "D"
    )

    configuration = Configuration.from_tape(
        step=1,
        state="q1",
        tape=Tape("ab"),
        transition=transition
    )

    data = configuration.to_dict()

    assert data["step"] == 1
    assert data["state"] == "q1"
    assert data["content"] == ["a", "b"]
    assert data["transition"] == transition.to_dict()

    data["content"][0] = "Z"

    assert configuration.content[0] == "a"


def test_configuration_string():

    configuration = Configuration.from_tape(
        step=0,
        state="q0",
        tape=Tape("ab")
    )

    assert str(configuration) == "CI 000: [q0]ab"


def test_none_mode(simple_machine):

    simulator = TuringSimulator(simple_machine)

    result = simulator.run("aaa")

    assert result.accepted is True
    assert result.mode == ExecutionMode.NONE
    assert result.history == ()
    assert result.history_complete is False
    assert result.history_truncated is False


def test_normal_mode(simple_machine):

    simulator = TuringSimulator(
        simple_machine,
        mode=ExecutionMode.NORMAL
    )

    result = simulator.run("aaa")

    assert result.accepted is True

    assert len(result.history) == result.steps + 1

    assert all(
        ci.transition is None
        for ci in result.history
    )

    assert result.history_complete is True


def test_trace_mode(simple_machine):

    simulator = TuringSimulator(
        simple_machine,
        mode=ExecutionMode.TRACE
    )

    result = simulator.run("aaa")

    assert result.accepted is True

    assert len(result.history) == result.steps + 1

    assert result.history[0].transition is None

    assert all(
        ci.transition is not None
        for ci in result.history[1:]
    )


def test_history_initial_state(simple_machine):

    simulator = TuringSimulator(
        simple_machine,
        mode=ExecutionMode.TRACE
    )

    simulator.reset("aaa")

    assert len(simulator.history) == 1

    initial = simulator.history.configurations[0]

    assert initial.step == 0
    assert initial.state == "q0"
    assert initial.notation == "[q0]aaa"


def test_history_after_single_step(simple_machine):

    simulator = TuringSimulator(
        simple_machine,
        mode=ExecutionMode.TRACE
    )

    simulator.reset("aaa")
    transition = simulator.step()

    assert len(simulator.history) == 2

    configuration = simulator.history.configurations[-1]

    assert configuration.step == 1
    assert configuration.state == "q1"
    assert configuration.transition == transition
    assert configuration.notation == "X[q1]aa"


def test_history_sequential_steps(simple_machine):

    simulator = TuringSimulator(
        simple_machine,
        mode=ExecutionMode.TRACE
    )

    result = simulator.run("aaaa")

    assert [
        ci.step for ci in result.history
    ] == list(range(result.steps + 1))


def test_history_final_configuration(simple_machine):

    simulator = TuringSimulator(
        simple_machine,
        mode=ExecutionMode.TRACE
    )

    result = simulator.run("aaa")

    final = result.history[-1]

    assert final.step == result.steps
    assert final.state == result.final_state
    assert final.head == result.tape["head"]
    assert list(final.content) == result.tape["content"]


def test_rejected_history(simple_machine):

    simulator = TuringSimulator(
        simple_machine,
        mode=ExecutionMode.NORMAL
    )

    result = simulator.run("")

    assert result.status == SimulationStatus.REJECTED
    assert result.steps == 0
    assert len(result.history) == 1
    assert result.history_complete is True


def test_invalid_input_has_no_history(simple_machine):

    simulator = TuringSimulator(
        simple_machine,
        mode=ExecutionMode.TRACE
    )

    result = simulator.run("abc")

    assert result.status == SimulationStatus.INVALID_INPUT
    assert len(result.history) == 0
    assert result.history_complete is False


def test_history_reset(simple_machine):

    simulator = TuringSimulator(
        simple_machine,
        mode=ExecutionMode.TRACE
    )

    simulator.run("aaaa")
    simulator.reset("a")

    assert len(simulator.history) == 1

    assert (
        simulator.history.configurations[0].notation
        == "[q0]a"
    )


def test_independent_result_histories(simple_machine):

    simulator = TuringSimulator(
        simple_machine,
        mode=ExecutionMode.TRACE
    )

    first = simulator.run("aaaa")
    second = simulator.run("a")

    assert first.history[0].notation == "[q0]aaaa"
    assert second.history[0].notation == "[q0]a"

    assert len(first.history) > len(second.history)


def test_history_truncation(infinite_machine):

    simulator = TuringSimulator(
        infinite_machine,
        max_steps=100,
        mode=ExecutionMode.TRACE,
        max_history_cells=10
    )

    result = simulator.run("a")

    assert result.steps == 100
    assert result.history_truncated is True
    assert result.history_complete is False
    assert result.configuration_count == 4

    assert simulator.history.stored_cells == 10

    assert result.status == (
        SimulationStatus.STEP_LIMIT_REACHED
    )


def test_truncation_does_not_prevent_acceptance(
    simple_machine
):

    simulator = TuringSimulator(
        simple_machine,
        mode=ExecutionMode.TRACE,
        max_history_cells=3
    )

    result = simulator.run("aaa")

    assert result.accepted is True
    assert result.history_truncated is True
    assert result.configuration_count == 1


def test_history_budget_reset(simple_machine):

    simulator = TuringSimulator(
        simple_machine,
        mode=ExecutionMode.TRACE,
        max_history_cells=10
    )

    simulator.run("aaaaaaaaaa")

    assert simulator.history.truncated is True

    simulator.reset("a")

    assert simulator.history.truncated is False
    assert simulator.history.stored_cells == 1


def test_result_history_serialization(simple_machine):

    simulator = TuringSimulator(
        simple_machine,
        mode=ExecutionMode.TRACE
    )

    result = simulator.run("aaa")
    data = result.to_dict()

    assert data["mode"] == "trace"
    assert data["history_complete"] is True

    assert (
        data["configuration_count"]
        == result.steps + 1
    )

    assert data["history"][0]["notation"] == "[q0]aaa"


@pytest.mark.parametrize(
    "mode",
    [
        ExecutionMode.NONE,
        ExecutionMode.NORMAL,
        ExecutionMode.TRACE
    ]
)
def test_modes_do_not_change_result(simple_machine, mode):

    baseline = TuringSimulator(simple_machine).run("aaaa")

    simulator = TuringSimulator(
        simple_machine,
        mode=mode
    )

    result = simulator.run("aaaa")

    assert result.status == baseline.status
    assert result.steps == baseline.steps
    assert result.tape == baseline.tape
    assert result.final_state == baseline.final_state


@pytest.mark.parametrize(
    "max_cells",
    [0, -1, None, True, 1.5]
)
def test_invalid_history_budget(max_cells):

    with pytest.raises(ValueError):
        ExecutionHistory(max_cells=max_cells)


def test_invalid_execution_mode():

    with pytest.raises(ValueError):
        ExecutionHistory(mode="invalid")


def test_manual_configuration_without_history(
    simple_machine
):

    simulator = TuringSimulator(simple_machine)

    simulator.reset("aaa")
    simulator.step()

    configuration = simulator.get_configuration()

    assert configuration.notation == "X[q1]aa"
    assert len(simulator.history) == 0


def test_no_duplicate_configuration_after_completion(
    simple_machine
):

    simulator = TuringSimulator(
        simple_machine,
        mode=ExecutionMode.TRACE
    )

    result = simulator.run("aaa")

    count = len(simulator.history)

    simulator.step()
    simulator.resume()

    assert len(simulator.history) == count
    assert count == result.steps + 1


def test_large_execution_with_limited_history(
    infinite_machine
):

    simulator = TuringSimulator(
        infinite_machine,
        max_steps=100000,
        mode=ExecutionMode.TRACE,
        max_history_cells=10000
    )

    result = simulator.run("a")

    assert result.steps == 100000

    assert result.status == (
        SimulationStatus.STEP_LIMIT_REACHED
    )

    assert result.history_truncated is True
    assert result.history_complete is False

    assert result.configuration_count == 140

    assert simulator.history.stored_cells == 9870

    assert result.tape["head"] == 100000
