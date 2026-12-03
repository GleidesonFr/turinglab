
from pathlib import Path
from xml.etree.ElementTree import Element, ParseError

from defusedxml import ElementTree as ET
from defusedxml.common import DefusedXmlException

from backend.app.core.exceptions import MachineParseError
from backend.app.parsers.json_parser import JSONParser
from backend.app.parsers.machine_definition import (
    MachineDefinition
)


class JFLAPParser:
    """
    Importa Máquinas de Turing determinísticas
    de uma única fita no formato JFLAP.
    """

    DIRECTION_MAP = {
        "L": "E",
        "R": "D"
    }

    BLANK = "_"

    @classmethod
    def loads(
        cls,
        content: str,
        input_alphabet: list[str],
        test_words: list[str] | None = None
    ) -> MachineDefinition:
        """Importa uma definição a partir de XML textual."""

        if not isinstance(content, str):
            raise MachineParseError(
                "O conteúdo JFLAP deve ser uma string."
            )

        content = content.lstrip("\ufeff \t\r\n")

        cls._validate_string_list(
            input_alphabet,
            "alfabeto de entrada"
        )

        if test_words is None:
            test_words = []

        cls._validate_string_list(
            test_words,
            "cadeias de teste"
        )

        try:
            root = ET.fromstring(
                content,
                forbid_dtd=True,
                forbid_entities=True,
                forbid_external=True
            )

        except (ParseError, DefusedXmlException) as exc:
            raise MachineParseError(
                f"XML JFLAP inválido ou inseguro: {exc}"
            ) from exc

        automaton = cls._get_automaton(root)

        states_map, initial, finals = (
            cls._parse_states(automaton)
        )

        transitions, tape_symbols = (
            cls._parse_transitions(
                automaton,
                states_map
            )
        )

        tape_symbols.update(input_alphabet)
        tape_symbols.add(cls.BLANK)

        data = {
            "estados": list(states_map.values()),
            "alfabeto_entrada": input_alphabet,
            "alfabeto_fita": sorted(tape_symbols),
            "estado_inicial": initial,
            "estados_finais": finals,
            "transicoes": transitions,
            "cadeias_teste": test_words
        }

        return JSONParser.parse(data)

    @classmethod
    def load(
        cls,
        path: str | Path,
        input_alphabet: list[str],
        test_words: list[str] | None = None
    ) -> MachineDefinition:
        """Importa uma máquina de um arquivo .jff."""

        path = Path(path)

        try:
            content = path.read_text(
                encoding="utf-8-sig"
            )

        except (OSError, UnicodeError) as exc:
            raise MachineParseError(
                f"Não foi possível ler o arquivo "
                f"{path}: {exc}"
            ) from exc

        return cls.loads(
            content=content,
            input_alphabet=input_alphabet,
            test_words=test_words
        )

    @staticmethod
    def _validate_string_list(
        value: list[str],
        field: str
    ) -> None:
        """Valida os argumentos externos ao XML."""

        if not isinstance(value, list):
            raise MachineParseError(
                f"O campo {field} deve ser uma lista."
            )

        if not all(
            isinstance(item, str)
            for item in value
        ):
            raise MachineParseError(
                f"Todos os elementos de {field} "
                "devem ser strings."
            )

    @classmethod
    def _get_automaton(
        cls,
        root: Element
    ) -> Element:
        """Verifica o tipo e a estrutura da máquina."""

        if root.tag != "structure":
            raise MachineParseError(
                "A raiz do arquivo JFLAP deve "
                "ser <structure>."
            )

        machine_type = root.findtext("type")

        if (
            machine_type is None
            or machine_type.strip() != "turing"
        ):
            raise MachineParseError(
                "O arquivo deve representar "
                "uma Máquina de Turing."
            )

        for tapes in root.iter("tapes"):

            if (tapes.text or "").strip() != "1":
                raise MachineParseError(
                    "Máquinas multifita não "
                    "são suportadas."
                )

        automata = root.findall("automaton")

        if len(automata) != 1:
            raise MachineParseError(
                "O arquivo deve possuir exatamente "
                "um elemento <automaton>."
            )

        automaton = automata[0]

        if (
            list(root.iter("block"))
            or list(root.iter("automaton")) != automata
        ):
            raise MachineParseError(
                "Máquinas com blocos ou autômatos "
                "aninhados não são suportadas."
            )

        allowed_tags = {"state", "transition", "note"}

        for child in automaton:
            if child.tag not in allowed_tags:
                raise MachineParseError(
                    f"Elemento JFLAP não suportado: "
                    f"{child.tag!r}."
                )

        return automaton

    @staticmethod
    def _parse_states(
        automaton: Element
    ) -> tuple[dict[str, str], str, list[str]]:
        """Extrai estados, estado inicial e finais."""

        states_map: dict[str, str] = {}
        names: set[str] = set()

        initials: list[str] = []
        finals: list[str] = []

        for state in automaton.findall("state"):

            state_id = state.get("id")
            name = state.get("name")

            if (
                state_id is None
                or not state_id.strip()
            ):
                raise MachineParseError(
                    "Estado sem identificador válido."
                )

            if name is None or not name.strip():
                raise MachineParseError(
                    f"Estado {state_id!r} "
                    "sem nome válido."
                )

            if state_id in states_map:
                raise MachineParseError(
                    f"Identificador de estado "
                    f"duplicado: {state_id!r}."
                )

            if name in names:
                raise MachineParseError(
                    f"Nome de estado "
                    f"duplicado: {name!r}."
                )

            states_map[state_id] = name
            names.add(name)

            if state.find("initial") is not None:
                initials.append(name)

            if state.find("final") is not None:
                finals.append(name)

        if not states_map:
            raise MachineParseError(
                "Nenhum estado encontrado."
            )

        if len(initials) != 1:
            raise MachineParseError(
                "A máquina deve possuir exatamente "
                "um estado inicial."
            )

        return states_map, initials[0], finals

    @classmethod
    def _parse_transitions(
        cls,
        automaton: Element,
        states_map: dict[str, str]
    ) -> tuple[list[list[str]], set[str]]:
        """Extrai e converte as transições JFLAP."""

        transitions: list[list[str]] = []
        tape_symbols: set[str] = set()

        for index, transition in enumerate(
            automaton.findall("transition")
        ):

            origin = cls._read_element(
                transition, "from", index
            ).strip()

            destination = cls._read_element(
                transition, "to", index
            ).strip()

            if origin not in states_map:
                raise MachineParseError(
                    f"Transição {index}: "
                    f"estado de origem {origin!r} "
                    "inexistente."
                )

            if destination not in states_map:
                raise MachineParseError(
                    f"Transição {index}: "
                    f"estado de destino {destination!r} "
                    "inexistente."
                )

            read_symbol = cls._read_element(
                transition, "read", index
            )

            write_symbol = cls._read_element(
                transition, "write", index
            )

            if read_symbol == "":
                read_symbol = cls.BLANK

            if write_symbol == "":
                write_symbol = cls.BLANK

            direction = cls._read_element(
                transition, "move", index
            ).strip().upper()

            if direction not in cls.DIRECTION_MAP:
                raise MachineParseError(
                    f"Transição {index}: "
                    f"movimento {direction!r} "
                    "não suportado. Utilize L ou R."
                )

            tape_symbols.add(read_symbol)
            tape_symbols.add(write_symbol)

            transitions.append([
                states_map[origin],
                read_symbol,
                states_map[destination],
                write_symbol,
                cls.DIRECTION_MAP[direction]
            ])

        return transitions, tape_symbols

    @staticmethod
    def _read_element(
        parent: Element,
        tag: str,
        index: int
    ) -> str:
        """Lê um elemento obrigatório da transição."""

        elements = parent.findall(tag)

        if len(elements) != 1:
            raise MachineParseError(
                f"Transição {index}: esperado exatamente "
                f"um elemento <{tag}>. "
                "Máquinas multifita não são suportadas."
            )

        element = elements[0]

        tape_number = element.get("tape")

        if tape_number not in (None, "1"):
            raise MachineParseError(
                f"Transição {index}: "
                "máquinas multifita não são suportadas."
            )

        if len(element):
            raise MachineParseError(
                f"Transição {index}: "
                f"elemento <{tag}> possui "
                "estrutura não suportada."
            )

        return element.text or ""
