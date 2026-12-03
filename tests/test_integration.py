
from itertools import product
from pathlib import Path

import pytest

from backend.app.core.machine import TuringMachine
from backend.app.core.transition import Transition
from backend.app.core.simulator import TuringSimulator
from backend.app.core.execution_mode import ExecutionMode
from backend.app.core.status import SimulationStatus

from backend.app.parsers.json_parser import JSONParser
from backend.app.parsers.jflap_parser import JFLAPParser


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def anbn_machine():

    return JSONParser.load(
        ROOT / "examples" / "anbn.json"
    ).machine


@pytest.fixture
def parity_machine():
    """Reconhece palavras com quantidade par de 1."""

    return TuringMachine(
        states=["even", "odd", "accept"],
        input_alphabet=["0", "1"],
        tape_alphabet=["0", "1", "_"],
        initial_state="even",
        final_states=["accept"],
        transitions=[
            Transition(
                "even", "0", "even", "0", "D"
            ),
            Transition(
                "even", "1", "odd", "1", "D"
            ),
            Transition(
                "odd", "0", "odd", "0", "D"
            ),
            Transition(
                "odd", "1", "even", "1", "D"
            ),
            Transition(
                "even", "_", "accept", "_", "D"
            )
        ]
    )


@pytest.fixture
def palindrome_machine():
    """Reconhece palíndromos sobre {a, b}, incluindo ε."""

    transitions = [
        Transition("q0", "a", "seek_a", "X", "D"),
        Transition("q0", "b", "seek_b", "X", "D"),

        Transition("q0", "X", "q0", "X", "D"),
        Transition("q0", "_", "accept", "_", "D"),

        Transition("seek_a", "_", "match_a", "_", "E"),
        Transition("seek_b", "_", "match_b", "_", "E"),

        Transition("match_a", "X", "match_a", "X", "E"),
        Transition("match_b", "X", "match_b", "X", "E"),

        Transition("match_a", "a", "return", "X", "E"),
        Transition("match_b", "b", "return", "X", "E"),

        Transition("match_a", "_", "accept", "_", "D"),
        Transition("match_b", "_", "accept", "_", "D"),

        Transition("return", "_", "q0", "_", "D")
    ]

    for state, direction in [
        ("seek_a", "D"),
        ("seek_b", "D"),
        ("return", "E")
    ]:

        for symbol in ["a", "b", "X"]:

            transitions.append(
                Transition(
                    state,
                    symbol,
                    state,
                    symbol,
                    direction
                )
            )

    return TuringMachine(
        states=[
            "q0",
            "seek_a",
            "seek_b",
            "match_a",
            "match_b",
            "return",
            "accept"
        ],
        input_alphabet=["a", "b"],
        tape_alphabet=["a", "b", "X", "_"],
        initial_state="q0",
        final_states=["accept"],
        transitions=transitions
    )


def generate_words(alphabet: str, max_length: int):
    """Gera todas as cadeias até determinado tamanho."""

    for length in range(max_length + 1):

        for symbols in product(
            alphabet,
            repeat=length
        ):

            yield "".join(symbols)


def test_exhaustive_anbn_recognition(anbn_machine):

    simulator = TuringSimulator(anbn_machine)

    tested = 0

    for word in generate_words("ab", 8):

        half = len(word) // 2

        expected = (
            half > 0
            and len(word) % 2 == 0
            and word == "a" * half + "b" * half
        )

        result = simulator.run(word)

        assert result.accepted == expected, (
            f"Resultado incorreto para {word!r}"
        )

        tested += 1

    assert tested == 511


def test_exhaustive_binary_parity(parity_machine):

    simulator = TuringSimulator(parity_machine)

    tested = 0

    for word in generate_words("01", 10):

        expected = word.count("1") % 2 == 0

        result = simulator.run(word)

        assert result.accepted == expected, (
            f"Resultado incorreto para {word!r}"
        )

        tested += 1

    assert tested == 2047


def test_exhaustive_palindrome_recognition(
    palindrome_machine
):

    simulator = TuringSimulator(
        palindrome_machine
    )

    tested = 0

    for word in generate_words("ab", 8):

        expected = word == word[::-1]

        result = simulator.run(word)

        assert result.accepted == expected, (
            f"Resultado incorreto para {word!r}"
        )

        tested += 1

    assert tested == 511


def test_trace_consistency(anbn_machine):

    simulator = TuringSimulator(
        anbn_machine,
        mode=ExecutionMode.TRACE
    )

    result = simulator.run("aaaabbbb")

    assert result.accepted is True
    assert result.history_complete is True

    for previous, current in zip(
        result.history,
        result.history[1:]
    ):

        transition = current.transition

        assert transition is not None

        assert (
            transition.current_state
            == previous.state
        )

        assert (
            transition.read_symbol
            == previous.read_symbol
        )

        assert (
            transition.next_state
            == current.state
        )

        expected_head = previous.head + (
            1 if transition.direction == "D" else -1
        )

        assert current.head == expected_head

        written_index = previous.head - current.left

        assert (
            current.content[written_index]
            == transition.write_symbol
        )

        assert current.step == previous.step + 1


def test_json_jflap_equivalence(tmp_path):

    original = JFLAPParser.load(
        ROOT / "examples" / "simple.jff",
        input_alphabet=["a"],
        test_words=["a", "aa", "aaa", "", "b"]
    )

    path = tmp_path / "converted.json"

    JSONParser.dump(original, path)

    imported = JSONParser.load(path)

    first = TuringSimulator(
        original.machine,
        mode=ExecutionMode.TRACE
    )

    second = TuringSimulator(
        imported.machine,
        mode=ExecutionMode.TRACE
    )

    for word in original.test_words:

        assert (
            first.run(word).to_dict()
            == second.run(word).to_dict()
        )


def test_large_palindrome(palindrome_machine):

    half = "abba" * 20

    word = half + "a" + half[::-1]

    simulator = TuringSimulator(
        palindrome_machine,
        max_steps=100000
    )

    result = simulator.run(word)

    assert result.accepted is True
    assert result.steps > 10000


def test_infinite_bidirectional_execution():

    machine = TuringMachine(
        states=["left", "right"],
        input_alphabet=["a"],
        tape_alphabet=["a", "_"],
        initial_state="left",
        final_states=[],
        transitions=[
            Transition(
                "left", "a", "right", "a", "E"
            ),
            Transition(
                "right", "_", "left", "_", "D"
            )
        ]
    )

    simulator = TuringSimulator(
        machine,
        max_steps=100000
    )

    result = simulator.run("a")

    assert result.status == (
        SimulationStatus.STEP_LIMIT_REACHED
    )

    assert result.steps == 100000
    assert result.tape["head"] == 0
    assert result.tape["left"] == -1
    assert result.tape["right"] == 0

    assert result.accepted is None


def test_initial_acceptance_with_trace():

    machine = TuringMachine(
        states=["accept"],
        input_alphabet=["a"],
        tape_alphabet=["a", "_"],
        initial_state="accept",
        final_states=["accept"],
        transitions=[]
    )

    simulator = TuringSimulator(
        machine,
        mode=ExecutionMode.TRACE
    )

    result = simulator.run("aaa")

    assert result.accepted is True
    assert result.steps == 0
    assert result.configuration_count == 1
    assert result.history_complete is True
