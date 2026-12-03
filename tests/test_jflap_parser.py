
import pytest

from pathlib import Path

from backend.app.core.transition import Transition
from backend.app.core.simulator import TuringSimulator
from backend.app.core.execution_mode import ExecutionMode
from backend.app.core.status import SimulationStatus

from backend.app.core.exceptions import (
    MachineParseError,
    MachineValidationError
)

from backend.app.parsers.jflap_parser import JFLAPParser
from backend.app.parsers.json_parser import JSONParser


@pytest.fixture
def valid_xml():

    return """
    <structure>
        <type>turing</type>
        <automaton>

            <state id="0" name="q0">
                <initial/>
            </state>

            <state id="1" name="q1"/>

            <state id="2" name="q2">
                <final/>
            </state>

            <transition>
                <from>0</from>
                <to>1</to>
                <read>a</read>
                <write>X</write>
                <move>R</move>
            </transition>

            <transition>
                <from>1</from>
                <to>1</to>
                <read>a</read>
                <write>a</write>
                <move>R</move>
            </transition>

            <transition>
                <from>1</from>
                <to>2</to>
                <read/>
                <write/>
                <move>R</move>
            </transition>

        </automaton>
    </structure>
    """


def test_load_valid_xml(valid_xml):

    definition = JFLAPParser.loads(
        valid_xml,
        input_alphabet=["a"]
    )

    assert definition.machine.states == frozenset(
        ["q0", "q1", "q2"]
    )

    assert definition.machine.initial_state == "q0"
    assert definition.machine.final_states == frozenset(
        ["q2"]
    )

    assert definition.machine.transition_count == 3


def test_explicit_input_alphabet(valid_xml):

    definition = JFLAPParser.loads(
        valid_xml,
        input_alphabet=["a"]
    )

    assert definition.machine.input_alphabet == (
        frozenset(["a"])
    )

    assert definition.machine.tape_alphabet == (
        frozenset(["a", "X", "_"])
    )


def test_unused_input_symbol(valid_xml):

    definition = JFLAPParser.loads(
        valid_xml,
        input_alphabet=["a", "b"]
    )

    assert "b" in definition.machine.tape_alphabet

    result = TuringSimulator(
        definition.machine
    ).run("b")

    assert result.status == SimulationStatus.REJECTED


def test_test_words_preserved(valid_xml):

    definition = JFLAPParser.loads(
        valid_xml,
        input_alphabet=["a"],
        test_words=["a", "", "aaa", "a"]
    )

    assert definition.test_words == (
        "a", "", "aaa", "a"
    )


def test_default_test_words(valid_xml):

    definition = JFLAPParser.loads(
        valid_xml,
        input_alphabet=["a"]
    )

    assert definition.test_words == ()


def test_right_direction(valid_xml):

    definition = JFLAPParser.loads(
        valid_xml,
        input_alphabet=["a"]
    )

    assert definition.machine.get_transition(
        "q0", "a"
    ) == Transition(
        "q0", "a", "q1", "X", "D"
    )


def test_left_direction(valid_xml):

    xml = valid_xml.replace(
        "<move>R</move>",
        "<move>L</move>"
    )

    definition = JFLAPParser.loads(
        xml,
        input_alphabet=["a"]
    )

    assert definition.machine.get_transition(
        "q0", "a"
    ).direction == "E"


def test_blank_read_and_write(valid_xml):

    definition = JFLAPParser.loads(
        valid_xml,
        input_alphabet=["a"]
    )

    transition = definition.machine.get_transition(
        "q1", "_"
    )

    assert transition is not None
    assert transition.read_symbol == "_"
    assert transition.write_symbol == "_"


def test_blank_alphabet_uniqueness(valid_xml):

    definition = JFLAPParser.loads(
        valid_xml,
        input_alphabet=["a"]
    )

    assert definition.to_dict()[
        "alfabeto_fita"
    ].count("_") == 1


@pytest.mark.parametrize(
    "direction",
    ["S", "X", "", "D", "E"]
)
def test_unsupported_direction(valid_xml, direction):

    xml = valid_xml.replace(
        "<move>R</move>",
        f"<move>{direction}</move>"
    )

    with pytest.raises(
        MachineParseError,
        match="não suportado"
    ):
        JFLAPParser.loads(
            xml,
            input_alphabet=["a"]
        )


@pytest.mark.parametrize(
    "content",
    ["", "<structure>", "<invalid"]
)
def test_invalid_xml(content):

    with pytest.raises(MachineParseError):

        JFLAPParser.loads(
            content,
            input_alphabet=["a"]
        )


def test_invalid_root():

    with pytest.raises(
        MachineParseError,
        match="raiz"
    ):
        JFLAPParser.loads(
            "<invalid/>",
            input_alphabet=["a"]
        )


@pytest.mark.parametrize(
    "machine_type",
    ["fa", "pda", "grammar"]
)
def test_wrong_automaton_type(
    valid_xml,
    machine_type
):

    xml = valid_xml.replace(
        "<type>turing</type>",
        f"<type>{machine_type}</type>"
    )

    with pytest.raises(MachineParseError):

        JFLAPParser.loads(
            xml,
            input_alphabet=["a"]
        )


def test_missing_initial_state(valid_xml):

    xml = valid_xml.replace("<initial/>", "")

    with pytest.raises(
        MachineParseError,
        match="estado inicial"
    ):
        JFLAPParser.loads(
            xml,
            input_alphabet=["a"]
        )


def test_multiple_initial_states(valid_xml):

    xml = valid_xml.replace(
        '<state id="1" name="q1"/>',
        '<state id="1" name="q1">'
        '<initial/></state>'
    )

    with pytest.raises(
        MachineParseError,
        match="estado inicial"
    ):
        JFLAPParser.loads(
            xml,
            input_alphabet=["a"]
        )


def test_duplicate_state_id(valid_xml):

    xml = valid_xml.replace(
        'id="1" name="q1"',
        'id="0" name="q1"'
    )

    with pytest.raises(
        MachineParseError,
        match="Identificador"
    ):
        JFLAPParser.loads(
            xml,
            input_alphabet=["a"]
        )


def test_duplicate_state_name(valid_xml):

    xml = valid_xml.replace(
        'name="q1"',
        'name="q0"'
    )

    with pytest.raises(
        MachineParseError,
        match="Nome de estado"
    ):
        JFLAPParser.loads(
            xml,
            input_alphabet=["a"]
        )


def test_unknown_origin_state(valid_xml):

    xml = valid_xml.replace(
        "<from>0</from>",
        "<from>99</from>"
    )

    with pytest.raises(
        MachineParseError,
        match="estado de origem"
    ):
        JFLAPParser.loads(
            xml,
            input_alphabet=["a"]
        )


def test_unknown_destination_state(valid_xml):

    xml = valid_xml.replace(
        "<to>2</to>",
        "<to>99</to>"
    )

    with pytest.raises(
        MachineParseError,
        match="estado de destino"
    ):
        JFLAPParser.loads(
            xml,
            input_alphabet=["a"]
        )


def test_missing_read_element(valid_xml):

    xml = valid_xml.replace(
        "<read>a</read>",
        ""
    )

    with pytest.raises(
        MachineParseError,
        match="<read>"
    ):
        JFLAPParser.loads(
            xml,
            input_alphabet=["a"]
        )


def test_multitape_machine(valid_xml):

    xml = valid_xml.replace(
        "<type>turing</type>",
        "<type>turing</type><tapes>2</tapes>"
    )

    with pytest.raises(
        MachineParseError,
        match="multifita"
    ):
        JFLAPParser.loads(
            xml,
            input_alphabet=["a"]
        )


def test_multitape_transition(valid_xml):

    xml = valid_xml.replace(
        "<read>a</read>",
        '<read tape="1">a</read>'
        '<read tape="2">b</read>'
    )

    with pytest.raises(MachineParseError):

        JFLAPParser.loads(
            xml,
            input_alphabet=["a"]
        )


def test_invalid_tape_attribute(valid_xml):

    xml = valid_xml.replace(
        "<read>a</read>",
        '<read tape="2">a</read>'
    )

    with pytest.raises(
        MachineParseError,
        match="multifita"
    ):
        JFLAPParser.loads(
            xml,
            input_alphabet=["a"]
        )


def test_nondeterministic_machine(valid_xml):

    extra_transition = """
    <transition>
        <from>0</from>
        <to>2</to>
        <read>a</read>
        <write>a</write>
        <move>L</move>
    </transition>
    """

    xml = valid_xml.replace(
        "</automaton>",
        extra_transition + "</automaton>"
    )

    with pytest.raises(
        MachineParseError,
        match="determinística"
    ):
        JFLAPParser.loads(
            xml,
            input_alphabet=["a"]
        )


def test_invalid_input_alphabet(valid_xml):

    with pytest.raises(MachineValidationError):

        JFLAPParser.loads(
            valid_xml,
            input_alphabet=["a", "_"]
        )


def test_multiple_character_symbol(valid_xml):

    xml = valid_xml.replace(
        "<read>a</read>",
        "<read>ab</read>"
    )

    with pytest.raises(MachineValidationError):

        JFLAPParser.loads(
            xml,
            input_alphabet=["a"]
        )


def test_invalid_alphabet_type(valid_xml):

    with pytest.raises(MachineParseError):

        JFLAPParser.loads(
            valid_xml,
            input_alphabet="a"
        )


def test_invalid_test_words_type(valid_xml):

    with pytest.raises(MachineParseError):

        JFLAPParser.loads(
            valid_xml,
            input_alphabet=["a"],
            test_words=[123]
        )


def test_unsafe_xml_dtd():

    content = """
    <!DOCTYPE structure [
        <!ENTITY example "unsafe">
    ]>
    <structure>
        <type>turing</type>
        <automaton/>
    </structure>
    """

    with pytest.raises(
        MachineParseError,
        match="inseguro"
    ):
        JFLAPParser.loads(
            content,
            input_alphabet=["a"]
        )


def test_missing_file(tmp_path):

    with pytest.raises(MachineParseError):

        JFLAPParser.load(
            tmp_path / "missing.jff",
            input_alphabet=["a"]
        )


def test_load_jflap_file(valid_xml, tmp_path):

    path = tmp_path / "machine.jff"

    path.write_text(
        valid_xml,
        encoding="utf-8"
    )

    definition = JFLAPParser.load(
        path,
        input_alphabet=["a"]
    )

    assert definition.machine.transition_count == 3


def test_jflap_to_json(valid_xml):

    original = JFLAPParser.loads(
        valid_xml,
        input_alphabet=["a"],
        test_words=["a", "aaa", ""]
    )

    imported = JSONParser.parse(
        original.to_dict()
    )

    assert original.to_dict() == imported.to_dict()


def test_simulator_integration(valid_xml):

    definition = JFLAPParser.loads(
        valid_xml,
        input_alphabet=["a"],
        test_words=["a", "aaa", "", "abc"]
    )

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

    assert results[1].steps == 4
    assert results[1].history_complete is True


def test_leading_whitespace_before_xml_declaration(valid_xml):

    definition = JFLAPParser.loads(
        "\n\t" + valid_xml.replace("\n    <structure>", "<?xml version=\"1.0\"?><structure>", 1),
        input_alphabet=["a"]
    )

    assert definition.machine.transition_count == 3


def test_load_example():

    project_root = Path(__file__).resolve().parents[1]

    definition = JFLAPParser.load(
        project_root / "examples" / "simple.jff",
        input_alphabet=["a"]
    )

    result = TuringSimulator(
        definition.machine
    ).run("aaa")

    assert result.accepted is True
    assert result.steps == 4


def test_large_jflap_machine():

    total_states = 10000

    states = []

    for i in range(total_states):

        initial = "<initial/>" if i == 0 else ""

        final = (
            "<final/>"
            if i == total_states - 1
            else ""
        )

        states.append(
            f'<state id="{i}" name="q{i}">'
            f'{initial}{final}'
            f'</state>'
        )

    transitions = [
        (
            "<transition>"
            f"<from>{i}</from>"
            f"<to>{i + 1}</to>"
            "<read>a</read>"
            "<write>a</write>"
            "<move>R</move>"
            "</transition>"
        )
        for i in range(total_states - 1)
    ]

    content = (
        "<structure>"
        "<type>turing</type>"
        "<automaton>"
        + "".join(states)
        + "".join(transitions)
        + "</automaton>"
        "</structure>"
    )

    definition = JFLAPParser.loads(
        content,
        input_alphabet=["a"]
    )

    assert len(definition.machine.states) == 10000

    assert definition.machine.transition_count == 9999

    simulator = TuringSimulator(
        definition.machine
    )

    result = simulator.run("a" * 9999)

    assert result.accepted is True
    assert result.steps == 9999
    assert result.final_state == "q9999"
