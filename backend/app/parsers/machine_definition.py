
from dataclasses import dataclass

from backend.app.core.machine import TuringMachine


@dataclass(frozen=True, slots=True)
class MachineDefinition:
    """Representa uma máquina importada e suas cadeias."""

    machine: TuringMachine
    test_words: tuple[str, ...] = ()

    def to_dict(self) -> dict:
        """Exporta a definição no formato do professor."""

        return {
            "estados": sorted(self.machine.states),

            "alfabeto_entrada": sorted(
                self.machine.input_alphabet
            ),

            "alfabeto_fita": sorted(
                self.machine.tape_alphabet
            ),

            "estado_inicial": (
                self.machine.initial_state
            ),

            "estados_finais": sorted(
                self.machine.final_states
            ),

            "transicoes": [
                [
                    transition.current_state,
                    transition.read_symbol,
                    transition.next_state,
                    transition.write_symbol,
                    transition.direction
                ]
                for transition in self.machine.transitions
            ],

            "cadeias_teste": list(self.test_words)
        }
