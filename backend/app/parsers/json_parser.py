
import json

from pathlib import Path
from typing import Any

from backend.app.core.machine import TuringMachine
from backend.app.core.transition import Transition
from backend.app.core.validator import MachineValidator
from backend.app.core.exceptions import MachineParseError
from backend.app.parsers.machine_definition import (
    MachineDefinition
)


class JSONParser:
    """Importa e exporta Máquinas de Turing em JSON."""

    REQUIRED_FIELDS = (
        "estados",
        "alfabeto_entrada",
        "alfabeto_fita",
        "estado_inicial",
        "estados_finais",
        "transicoes",
        "cadeias_teste"
    )

    @classmethod
    def parse(cls, data: Any) -> MachineDefinition:
        """Converte um dicionário em uma definição."""

        if not isinstance(data, dict):
            raise MachineParseError(
                "A raiz do JSON deve ser um objeto."
            )

        cls._validate_required_fields(data)

        states = cls._read_string_list(data, "estados")
        input_alphabet = cls._read_string_list(data, "alfabeto_entrada")
        tape_alphabet = cls._read_string_list(data, "alfabeto_fita")
        final_states = cls._read_string_list(data, "estados_finais")
        test_words = cls._read_string_list(data, "cadeias_teste")

        initial_state = data["estado_inicial"]

        if not isinstance(initial_state, str):
            raise MachineParseError(
                "O campo 'estado_inicial' "
                "deve ser uma string."
            )

        transitions = cls._parse_transitions(data["transicoes"])

        try:
            machine = TuringMachine(
                states=states,
                input_alphabet=input_alphabet,
                tape_alphabet=tape_alphabet,
                initial_state=initial_state,
                final_states=final_states,
                transitions=transitions
            )

        except ValueError as exc:
            raise MachineParseError(
                str(exc)
            ) from exc

        MachineValidator.validate_or_raise(machine)

        return MachineDefinition(
            machine=machine,
            test_words=tuple(test_words)
        )

    @classmethod
    def loads(cls, content: str) -> MachineDefinition:
        """Importa uma definição a partir de JSON textual."""

        if not isinstance(content, str):
            raise MachineParseError(
                "O conteúdo JSON deve ser uma string."
            )

        try:
            data = json.loads(
                content,
                object_pairs_hook=cls._unique_object
            )

        except json.JSONDecodeError as exc:
            raise MachineParseError(
                "JSON inválido: "
                f"linha {exc.lineno}, "
                f"coluna {exc.colno}: {exc.msg}"
            ) from exc

        return cls.parse(data)

    @classmethod
    def load(cls, path: str | Path) -> MachineDefinition:
        """Carrega uma definição de um arquivo."""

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

        return cls.loads(content)

    @staticmethod
    def dump(definition: MachineDefinition, path: str | Path) -> None:
        """Exporta uma definição para um arquivo JSON."""

        path = Path(path)

        content = json.dumps(
            definition.to_dict(),
            indent=2,
            ensure_ascii=False
        )

        try:
            path.write_text(content + "\n", encoding="utf-8")
        except OSError as exc:
            raise MachineParseError(
                f"Não foi possível salvar o arquivo "
                f"{path}: {exc}"
            ) from exc

    @classmethod
    def _validate_required_fields(cls, data: dict) -> None:
        """Verifica a presença dos campos obrigatórios."""

        missing = [
            field
            for field in cls.REQUIRED_FIELDS
            if field not in data
        ]

        if missing:
            raise MachineParseError(
                "Campos obrigatórios ausentes: "
                + ", ".join(missing)
            )

    @staticmethod
    def _read_string_list(data: dict, field: str) -> list[str]:
        """Valida um campo composto por strings."""

        value = data[field]

        if not isinstance(value, list):
            raise MachineParseError(
                f"O campo {field!r} deve ser uma lista."
            )

        for index, item in enumerate(value):
            if not isinstance(item, str):
                raise MachineParseError(
                    f"O elemento {field}[{index}] "
                    "deve ser uma string."
                )

        return value

    @staticmethod
    def _parse_transitions(value: Any) -> list[Transition]:
        """Converte as listas JSON em transições."""

        if not isinstance(value, list):
            raise MachineParseError(
                "O campo 'transicoes' "
                "deve ser uma lista."
            )

        transitions: list[Transition] = []

        for index, item in enumerate(value):
            if not isinstance(item, list):
                raise MachineParseError(
                    f"transicoes[{index}] "
                    "deve ser uma lista."
                )

            if len(item) != 5:
                raise MachineParseError(
                    f"transicoes[{index}] deve possuir "
                    "exatamente cinco elementos."
                )

            if not all(isinstance(element, str) for element in item):
                raise MachineParseError(
                    f"Todos os elementos de "
                    f"transicoes[{index}] "
                    "devem ser strings."
                )

            transition = Transition(
                current_state=item[0],
                read_symbol=item[1],
                next_state=item[2],
                write_symbol=item[3],
                direction=item[4]
            )

            transitions.append(transition)

        return transitions

    @staticmethod
    def _unique_object(pairs: list[tuple[str, Any]]) -> dict:
        """Impede chaves JSON duplicadas."""

        result = {}

        for key, value in pairs:
            if key in result:
                raise MachineParseError(f"Campo JSON duplicado: {key!r}.")

            result[key] = value

        return result
