
import json

import pytest

from pathlib import Path

from backend.app.core.machine import TuringMachine
from backend.app.core.transition import Transition
from backend.app.core.simulator import TuringSimulator
from backend.app.core.execution_mode import ExecutionMode
from backend.app.core.status import SimulationStatus

from backend.app.core.exceptions import (
    MachineParseError,
    MachineValidationError
)

from backend.app.parsers.json_parser import JSONParser
from backend.app.parsers.machine_definition import (
    MachineDefinition
)


@pytest.fixture
def valid_data():

    return {
        "estados": ["q0", "q1", "q2"],
        "alfabeto_entrada": ["a"],
        "alfabeto_fita": ["a", "X", "_"],
        "estado_inicial": "q0",
        "estados_finais": ["q2"],
        "transicoes": [
            ["q0", "a", "q1", "X", "D"],
            ["q1", "a", "q1", "a", "D"],
            ["q1", "_", "q2", "_", "D"]
        ],
        "cadeias_teste": ["a", "aaa", "", "abc"]
    }


def test_parse_valid_dictionary(valid_data):

    definition = JSONParser.parse(valid_data)

    assert isinstance(definition, MachineDefinition)
    assert isinstance(definition.machine, TuringMachine)

    assert definition.machine.initial_state == "q0"
    assert definition.machine.transition_count == 3

    assert definition.test_words == (
        "a", "aaa", "", "abc"
    )


def test_parse_transitions(valid_data):

    definition = JSONParser.parse(valid_data)

    transition = definition.machine.get_transition(
        "q0", "a"
    )

    assert transition == Transition(
        "q0", "a", "q1", "X", "D"
    )


def test_parse_json_string(valid_data):

    definition = JSONParser.loads(
        json.dumps(valid_data)
    )

    assert definition.machine.transition_count == 3


def test_load_json_file(valid_data, tmp_path):

    path = tmp_path / "machine.json"

    path.write_text(
        json.dumps(valid_data),
        encoding="utf-8"
    )

    definition = JSONParser.load(path)

    assert definition.machine.initial_state == "q0"


def test_load_json_with_bom(valid_data, tmp_path):

    path = tmp_path / "machine.json"

    path.write_text(
        json.dumps(valid_data),
        encoding="utf-8-sig"
    )

    definition = JSONParser.load(path)

    assert definition.machine.transition_count == 3


@pytest.mark.parametrize(
    "content",
    [
        "",
        "{",
        '{"estados": }',
        '{"estados": ["q0",]}'
    ]
)
def test_invalid_json(content):

    with pytest.raises(MachineParseError):
        JSONParser.loads(content)


@pytest.mark.parametrize(
    "data",
    [[], None, "invalid", 123]
)
def test_invalid_root(data):

    with pytest.raises(MachineParseError):
        JSONParser.parse(data)


@pytest.mark.parametrize(
    "field",
    JSONParser.REQUIRED_FIELDS
)
def test_missing_required_field(valid_data, field):

    del valid_data[field]

    with pytest.raises(
        MachineParseError,
        match=field
    ):
        JSONParser.parse(valid_data)


@pytest.mark.parametrize(
    "field",
    [
        "estados",
        "alfabeto_entrada",
        "alfabeto_fita",
        "estados_finais",
        "cadeias_teste"
    ]
)
def test_invalid_list_field(valid_data, field):

    valid_data[field] = "invalid"

    with pytest.raises(
        MachineParseError,
        match=field
    ):
        JSONParser.parse(valid_data)


def test_invalid_list_element(valid_data):

    valid_data["estados"].append(123)

    with pytest.raises(MachineParseError):
        JSONParser.parse(valid_data)


def test_invalid_initial_state_type(valid_data):

    valid_data["estado_inicial"] = None

    with pytest.raises(MachineParseError):
        JSONParser.parse(valid_data)


@pytest.mark.parametrize(
    "transition",
    [
        "invalid",
        [],
        ["q0", "a"],
        ["q0", "a", "q1", "X", "D", "extra"],
        ["q0", "a", "q1", 123, "D"]
    ]
)
def test_invalid_transition_structure(
    valid_data,
    transition
):

    valid_data["transicoes"] = [transition]

    with pytest.raises(MachineParseError):
        JSONParser.parse(valid_data)


def test_invalid_transitions_container(valid_data):

    valid_data["transicoes"] = {}

    with pytest.raises(MachineParseError):
        JSONParser.parse(valid_data)


def test_nondeterministic_machine(valid_data):

    valid_data["transicoes"].append(
        ["q0", "a", "q2", "a", "E"]
    )

    with pytest.raises(
        MachineParseError,
        match="determinística"
    ):
        JSONParser.parse(valid_data)


def test_invalid_formal_definition(valid_data):

    valid_data["estado_inicial"] = "q99"

    with pytest.raises(MachineValidationError):
        JSONParser.parse(valid_data)


def test_invalid_direction(valid_data):

    valid_data["transicoes"][0][4] = "S"

    with pytest.raises(MachineValidationError):
        JSONParser.parse(valid_data)


def test_missing_file(tmp_path):

    path = tmp_path / "missing.json"

    with pytest.raises(MachineParseError):
        JSONParser.load(path)


def test_invalid_file_encoding(tmp_path):

    path = tmp_path / "invalid.json"

    path.write_bytes(b"\xff\xfe\xff")

    with pytest.raises(MachineParseError):
        JSONParser.load(path)


def test_duplicate_json_key():

    content = (
        '{"estado_inicial": "q0", '
        '"estado_inicial": "q99"}'
    )

    with pytest.raises(
        MachineParseError,
        match="duplicado"
    ):
        JSONParser.loads(content)


def test_empty_test_words(valid_data):

    valid_data["cadeias_teste"] = []

    definition = JSONParser.parse(valid_data)

    assert definition.test_words == ()


def test_preserve_empty_word(valid_data):

    definition = JSONParser.parse(valid_data)

    assert "" in definition.test_words


def test_preserve_word_order(valid_data):

    valid_data["cadeias_teste"] = [
        "aaa", "", "a", "aaa"
    ]

    definition = JSONParser.parse(valid_data)

    assert definition.test_words == (
        "aaa", "", "a", "aaa"
    )


def test_export_definition(valid_data):

    definition = JSONParser.parse(valid_data)

    exported = definition.to_dict()

    assert set(exported["estados"]) == set(
        valid_data["estados"]
    )

    assert exported["transicoes"] == (
        valid_data["transicoes"]
    )

    assert exported["cadeias_teste"] == (
        valid_data["cadeias_teste"]
    )


def test_dump_json_file(valid_data, tmp_path):

    definition = JSONParser.parse(valid_data)

    path = tmp_path / "exported.json"

    JSONParser.dump(definition, path)

    assert path.exists()

    exported = json.loads(
        path.read_text(encoding="utf-8")
    )

    assert exported["estado_inicial"] == "q0"


def test_round_trip(valid_data, tmp_path):

    original = JSONParser.parse(valid_data)

    path = tmp_path / "round_trip.json"

    JSONParser.dump(original, path)

    imported = JSONParser.load(path)

    assert original.to_dict() == imported.to_dict()


def test_simulator_integration(valid_data):

    definition = JSONParser.parse(valid_data)

    simulator = TuringSimulator(
        definition.machine,
        mode=ExecutionMode.TRACE
    )

    results = simulator.run_many(
        list(definition.test_words)
    )

    assert [
        result.status for result in results
    ] == [
        SimulationStatus.ACCEPTED,
        SimulationStatus.ACCEPTED,
        SimulationStatus.REJECTED,
        SimulationStatus.INVALID_INPUT
    ]

    assert results[0].history_complete is True
    assert results[1].history_complete is True


def test_load_anbn_example():

    project_root = Path(__file__).resolve().parents[1]

    path = project_root / "examples" / "anbn.json"

    definition = JSONParser.load(path)

    simulator = TuringSimulator(
        definition.machine,
        mode=ExecutionMode.TRACE
    )

    results = simulator.run_many(
        list(definition.test_words)
    )

    assert len(results) == 10

    assert [
        result.status for result in results
    ] == [
        SimulationStatus.ACCEPTED,
        SimulationStatus.ACCEPTED,
        SimulationStatus.ACCEPTED,
        SimulationStatus.ACCEPTED,
        SimulationStatus.REJECTED,
        SimulationStatus.REJECTED,
        SimulationStatus.REJECTED,
        SimulationStatus.REJECTED,
        SimulationStatus.REJECTED,
        SimulationStatus.INVALID_INPUT
    ]


def test_parse_error_serialization():

    error = MachineParseError("JSON inválido")

    assert error.to_dict() == {
        "type": "machine_parse_error",
        "message": "JSON inválido"
    }


def test_large_json_machine():

    total_states = 10000

    data = {
        "estados": [
            f"q{i}" for i in range(total_states)
        ],
        "alfabeto_entrada": ["a"],
        "alfabeto_fita": ["a", "_"],
        "estado_inicial": "q0",
        "estados_finais": ["q9999"],
        "transicoes": [
            [
                f"q{i}",
                "a",
                f"q{i + 1}",
                "a",
                "D"
            ]
            for i in range(total_states - 1)
        ],
        "cadeias_teste": ["a" * 9999]
    }

    content = json.dumps(data)

    definition = JSONParser.loads(content)

    assert len(definition.machine.states) == 10000

    assert definition.machine.transition_count == 9999

    simulator = TuringSimulator(
        definition.machine
    )

    result = simulator.run(
        definition.test_words[0]
    )

    assert result.accepted is True
    assert result.steps == 9999
    assert result.final_state == "q9999"
