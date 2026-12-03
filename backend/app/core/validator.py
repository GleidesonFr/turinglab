
from dataclasses import dataclass

from backend.app.core.machine import TuringMachine
from backend.app.core.exceptions import MachineValidationError

@dataclass(frozen=True, slots=True)
class ValidationResult:
    """Representa o resultado de uma validação."""

    errors: tuple[str, ...] = ()

    @property
    def valid(self) -> bool:
        """Indica se nenhum erro foi encontrado."""
        return not self.errors

    def to_dict(self) -> dict:
        """Retorna o resultado em formato serializável."""
        return {
            "valid": self.valid,
            "errors": list(self.errors)
        }

class MachineValidator:
    """
    Validador formal de uma Máquina de Turing
    Determinística.
    """

    @classmethod
    def validate(
        cls,
        machine: TuringMachine
    ) -> ValidationResult:
        """Executa todas as validações formais."""

        errors: list[str] = []

        cls._validate_states(machine, errors)
        cls._validate_alphabets(machine, errors)
        cls._validate_transitions(machine, errors)

        return ValidationResult(
            errors=tuple(errors)
        )

    @classmethod
    def validate_or_raise(
        cls,
        machine: TuringMachine
    ) -> None:
        """Lança uma exceção caso a máquina seja inválida."""

        result = cls.validate(machine)

        if not result.valid:
            raise MachineValidationError(
                list(result.errors)
            )

    @staticmethod
    def _validate_states(
        machine: TuringMachine,
        errors: list[str]
    ) -> None:
        """Valida os estados da máquina."""

        if not machine.states:
            errors.append(
                "O conjunto de estados não pode ser vazio."
            )

        for state in sorted(machine.states, key=repr):
            if (
                not isinstance(state, str)
                or not state.strip()
            ):
                errors.append(
                    f"Nome de estado inválido: {state!r}."
                )

        if machine.initial_state not in machine.states:
            errors.append(
                f"O estado inicial "
                f"{machine.initial_state!r} não pertence "
                "ao conjunto de estados."
            )

        invalid_final_states = (
            machine.final_states - machine.states
        )

        for state in sorted(
            invalid_final_states,
            key=repr
        ):
            errors.append(
                f"O estado final {state!r} não pertence "
                "ao conjunto de estados."
            )

    @staticmethod
    def _validate_alphabets(
        machine: TuringMachine,
        errors: list[str]
    ) -> None:
        """Valida os alfabetos e o símbolo branco."""

        for symbol in sorted(
            machine.input_alphabet,
            key=repr
        ):
            if (
                not isinstance(symbol, str)
                or len(symbol) != 1
            ):
                errors.append(
                    f"Símbolo inválido no alfabeto "
                    f"de entrada: {symbol!r}."
                )

        for symbol in sorted(
            machine.tape_alphabet,
            key=repr
        ):
            if (
                not isinstance(symbol, str)
                or len(symbol) != 1
            ):
                errors.append(
                    f"Símbolo inválido no alfabeto "
                    f"da fita: {symbol!r}."
                )

        missing_symbols = (
            machine.input_alphabet
            - machine.tape_alphabet
        )

        for symbol in sorted(
            missing_symbols,
            key=repr
        ):
            errors.append(
                f"O símbolo de entrada {symbol!r} "
                "não pertence ao alfabeto da fita."
            )

        if machine.blank_symbol not in machine.tape_alphabet:
            errors.append(
                f"O símbolo branco "
                f"{machine.blank_symbol!r} deve pertencer "
                "ao alfabeto da fita."
            )

        if machine.blank_symbol in machine.input_alphabet:
            errors.append(
                f"O símbolo branco "
                f"{machine.blank_symbol!r} não pode pertencer "
                "ao alfabeto de entrada."
            )

    @staticmethod
    def _validate_transitions(
        machine: TuringMachine,
        errors: list[str]
    ) -> None:
        """Valida cada transição da função delta."""

        for transition in machine.transitions:

            prefix = (
                f"Transição {transition.key}: "
            )

            if transition.current_state not in machine.states:
                errors.append(
                    prefix
                    + f"Estado de origem "
                    f"{transition.current_state!r} inexistente."
                )

            if transition.next_state not in machine.states:
                errors.append(
                    prefix
                    + f"Estado de destino "
                    f"{transition.next_state!r} inexistente."
                )

            if transition.read_symbol not in machine.tape_alphabet:
                errors.append(
                    prefix
                    + f"Símbolo de leitura "
                    f"{transition.read_symbol!r} "
                    "ausente no alfabeto da fita."
                )

            if transition.write_symbol not in machine.tape_alphabet:
                errors.append(
                    prefix
                    + f"Símbolo de escrita "
                    f"{transition.write_symbol!r} "
                    "ausente no alfabeto da fita."
                )

            if transition.direction not in ("E", "D"):
                errors.append(
                    prefix
                    + f"Direção inválida "
                    f"{transition.direction!r}. "
                    "Utilize E ou D."
                )