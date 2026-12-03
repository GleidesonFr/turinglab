
from backend.app.core.configuration import Configuration
from backend.app.core.transition import Transition
from backend.app.core.result import SimulationResult
from backend.app.core.status import SimulationStatus
from backend.app.parsers.machine_definition import (
    MachineDefinition
)


class TerminalPresenter:
    """Responsável pela apresentação dos dados no terminal."""

    WIDTH = 70

    STATUS_LABELS = {
        SimulationStatus.RUNNING: "EM EXECUÇÃO",
        SimulationStatus.ACCEPTED: "ACEITA",
        SimulationStatus.REJECTED: "REJEITADA",
        SimulationStatus.INVALID_INPUT: "ENTRADA INVÁLIDA",
        SimulationStatus.STEP_LIMIT_REACHED: "INCONCLUSIVA"
    }

    @classmethod
    def separator(cls, character: str = "-") -> None:
        print(character * cls.WIDTH)

    @classmethod
    def header(cls, title: str) -> None:
        cls.separator("=")
        print(title.center(cls.WIDTH))
        cls.separator("=")

    @staticmethod
    def format_word(word: str) -> str:
        return word if word else "ε (cadeia vazia)"

    @classmethod
    def show_machine(
        cls,
        definition: MachineDefinition
    ) -> None:

        machine = definition.machine

        cls.header("DEFINIÇÃO DA MÁQUINA DE TURING")

        print(
            "Estados:",
            ", ".join(sorted(machine.states))
        )

        print(
            "Alfabeto de entrada:",
            ", ".join(sorted(machine.input_alphabet))
            or "∅"
        )

        print(
            "Alfabeto da fita:",
            ", ".join(sorted(machine.tape_alphabet))
        )

        print("Estado inicial:", machine.initial_state)

        print(
            "Estados finais:",
            ", ".join(sorted(machine.final_states))
            or "∅"
        )

        print("Símbolo branco:", machine.blank_symbol)
        print("Transições:", machine.transition_count)

        print(
            "Cadeias de teste:",
            len(definition.test_words)
        )

        cls.separator()

    @classmethod
    def show_word(
        cls,
        word: str,
        index: int,
        total: int
    ) -> None:

        print()
        cls.header(f"COMPUTAÇÃO {index}/{total}")

        print(
            f"Cadeia: {cls.format_word(word)}"
        )

        cls.separator()

    @staticmethod
    def show_configuration(
        configuration: Configuration,
        transition: Transition | None = None
    ) -> None:

        if transition is not None:
            print(f"  {transition}")

        print(configuration)

        print(
            f"  Estado: {configuration.state} | "
            f"Cabeça: {configuration.head} | "
            f"Leitura: {configuration.read_symbol!r}"
        )

    @classmethod
    def show_result(
        cls,
        result: SimulationResult
    ) -> None:

        cls.separator()

        label = cls.STATUS_LABELS[result.status]

        print(f"RESULTADO: {label}")
        print(f"Estado final: {result.final_state}")
        print(f"Transições executadas: {result.steps}")
        print(f"Posição da cabeça: {result.tape['head']}")

        print(
            "Fita final:",
            "".join(result.tape["content"])
        )

        if result.reason:
            print(f"Motivo: {result.reason}")

        cls.separator()

    @classmethod
    def show_summary(
        cls,
        results: list[SimulationResult]
    ) -> None:

        cls.header("RESUMO DAS COMPUTAÇÕES")

        for index, result in enumerate(results, start=1):

            word = cls.format_word(result.word)
            status = cls.STATUS_LABELS[result.status]

            print(
                f"{index:02d}. {word!r} -> {status} "
                f"({result.steps} passos)"
            )

        cls.separator()

        counts = {
            status: 0
            for status in SimulationStatus
        }

        for result in results:
            counts[result.status] += 1

        print(f"Total: {len(results)}")

        print(
            "Aceitas:",
            counts[SimulationStatus.ACCEPTED]
        )

        print(
            "Rejeitadas:",
            counts[SimulationStatus.REJECTED]
        )

        print(
            "Entradas inválidas:",
            counts[SimulationStatus.INVALID_INPUT]
        )

        print(
            "Inconclusivas:",
            counts[SimulationStatus.STEP_LIMIT_REACHED]
        )

        cls.separator("=")
