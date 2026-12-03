
import pytest

from backend.app.core.machine import TuringMachine
from backend.app.core.transition import Transition
from backend.app.core.validator import MachineValidator
from backend.app.core.exceptions import MachineValidationError

def create_machine(**overrides):
    """Cria uma máquina válida com alterações opcionais."""

    data = {
        "states": ["q0", "q1", "q2"],
        "input_alphabet": ["a", "b"],
        "tape_alphabet": ["a", "b", "X", "_"],
        "initial_state": "q0",
        "final_states": ["q2"],
        "transitions": [
            Transition("q0", "a", "q1", "X", "D"),
            Transition("q1", "b", "q2", "b", "D")
        ]
    }

    data.update(overrides)

    return TuringMachine(**data)

def test_valid_machine():
    machine = create_machine()

    result = MachineValidator.validate(machine)

    assert result.valid is True
    assert result.errors == ()

def test_empty_states():
    machine = create_machine(states=[])

    result = MachineValidator.validate(machine)

    assert result.valid is False

    assert any(
        "conjunto de estados não pode ser vazio" in error
        for error in result.errors
    )

def test_invalid_initial_state():
    machine = create_machine(
        initial_state="q99"
    )

    result = MachineValidator.validate(machine)

    assert result.valid is False

    assert any(
        "estado inicial" in error
        for error in result.errors
    )

def test_invalid_final_state():
    machine = create_machine(
        final_states=["q99"]
    )

    result = MachineValidator.validate(machine)

    assert result.valid is False

    assert any(
        "estado final" in error
        for error in result.errors
    )

def test_empty_final_states():
    machine = create_machine(final_states=[])

    assert MachineValidator.validate(machine).valid

def test_initial_state_is_final():
    machine = create_machine(
        final_states=["q0"]
    )

    assert MachineValidator.validate(machine).valid

def test_empty_input_alphabet():
    machine = create_machine(
        input_alphabet=[]
    )

    assert MachineValidator.validate(machine).valid

def test_input_alphabet_not_subset():
    machine = create_machine(
        input_alphabet=["a", "b", "c"]
    )

    result = MachineValidator.validate(machine)

    assert result.valid is False

    assert any(
        "símbolo de entrada 'c'" in error
        for error in result.errors
    )

def test_missing_blank_symbol():
    machine = create_machine(
        tape_alphabet=["a", "b", "X"]
    )

    result = MachineValidator.validate(machine)

    assert result.valid is False

    assert any(
        "deve pertencer ao alfabeto da fita" in error
        for error in result.errors
    )

def test_blank_in_input_alphabet():
    machine = create_machine(
        input_alphabet=["a", "b", "_"]
    )

    result = MachineValidator.validate(machine)

    assert result.valid is False

    assert any(
        "não pode pertencer ao alfabeto de entrada"
        in error
        for error in result.errors
    )

def test_invalid_transition_origin():
    machine = create_machine(
        transitions=[
            Transition("q99", "a", "q1", "X", "D")
        ]
    )

    result = MachineValidator.validate(machine)

    assert result.valid is False

    assert any(
        "Estado de origem" in error
        for error in result.errors
    )

def test_invalid_transition_destination():
    machine = create_machine(
        transitions=[
            Transition("q0", "a", "q99", "X", "D")
        ]
    )

    result = MachineValidator.validate(machine)

    assert result.valid is False

    assert any(
        "Estado de destino" in error
        for error in result.errors
    )

def test_invalid_read_symbol():
    machine = create_machine(
        transitions=[
            Transition("q0", "Z", "q1", "X", "D")
        ]
    )

    result = MachineValidator.validate(machine)

    assert result.valid is False

    assert any(
        "Símbolo de leitura" in error
        for error in result.errors
    )

def test_invalid_write_symbol():
    machine = create_machine(
        transitions=[
            Transition("q0", "a", "q1", "Z", "D")
        ]
    )

    result = MachineValidator.validate(machine)

    assert result.valid is False

    assert any(
        "Símbolo de escrita" in error
        for error in result.errors
    )

@pytest.mark.parametrize(
    "direction",
    ["L", "R", "S", "", None]
)
def test_invalid_direction(direction):
    machine = create_machine(
        transitions=[
            Transition(
                "q0", "a", "q1", "X", direction
            )
        ]
    )

    result = MachineValidator.validate(machine)

    assert result.valid is False

    assert any(
        "Direção inválida" in error
        for error in result.errors
    )

@pytest.mark.parametrize(
    "symbol",
    ["", "AB", None, 10]
)
def test_invalid_alphabet_symbol(symbol):
    machine = create_machine(
        tape_alphabet=[
            "a", "b", "X", "_", symbol
        ]
    )

    result = MachineValidator.validate(machine)

    assert result.valid is False

    assert any(
        "Símbolo inválido" in error
        for error in result.errors
    )

@pytest.mark.parametrize(
    "state",
    ["", "   ", None, 10]
)
def test_invalid_state_name(state):
    machine = create_machine(
        states=["q0", "q1", "q2", state]
    )

    result = MachineValidator.validate(machine)

    assert result.valid is False

    assert any(
        "Nome de estado inválido" in error
        for error in result.errors
    )

def test_machine_without_transitions():
    machine = create_machine(
        transitions=[]
    )

    assert MachineValidator.validate(machine).valid

def test_multiple_validation_errors():
    machine = create_machine(
        initial_state="q99",
        final_states=["q50"],
        tape_alphabet=["a"],
        transitions=[
            Transition("q0", "b", "q80", "Z", "S")
        ]
    )

    result = MachineValidator.validate(machine)

    assert result.valid is False
    assert len(result.errors) == 8

def test_validation_result_serialization():
    machine = create_machine()

    result = MachineValidator.validate(machine)

    assert result.to_dict() == {
        "valid": True,
        "errors": []
    }

def test_validate_or_raise_valid_machine():
    machine = create_machine()

    MachineValidator.validate_or_raise(machine)

def test_validate_or_raise_invalid_machine():
    machine = create_machine(
        initial_state="q99"
    )

    with pytest.raises(
        MachineValidationError
    ) as exc_info:

        MachineValidator.validate_or_raise(machine)

    assert len(exc_info.value.errors) == 1

def test_validation_exception_serialization():
    error = MachineValidationError(
        ["Erro de teste"]
    )

    assert error.to_dict() == {
        "type": "machine_validation_error",
        "errors": ["Erro de teste"]
    }

def test_large_machine_validation():
    total_states = 10000

    machine = TuringMachine(
        states=[
            f"q{i}" for i in range(total_states)
        ],
        input_alphabet=["a"],
        tape_alphabet=["a", "_"],
        initial_state="q0",
        final_states=["q9999"],
        transitions=[
            Transition(
                f"q{i}",
                "a",
                f"q{i + 1}",
                "a",
                "D"
            )
            for i in range(total_states - 1)
        ]
    )

    result = MachineValidator.validate(machine)

    assert result.valid is True
    assert len(result.errors) == 0