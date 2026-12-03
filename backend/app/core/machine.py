from collections.abc import Iterable

from backend.app.core.tape import Tape
from backend.app.core.transition import Transition

class TuringMachine:
    """
    Representa a definição formal de uma Máquina de Turing Determinística

    M = (Q, Σ, Γ, δ, q0, B, F)
    """

    def __init__(
        self,
        states: Iterable[str],
        input_alphabet: Iterable[str],
        tape_alphabet: Iterable[str],
        initial_state: str,
        final_states: Iterable[str],
        transitions: Iterable[Transition]
    ) -> None:
        self.states = frozenset(states)
        self.input_alphabet = frozenset(input_alphabet)
        self.tape_alphabet = frozenset(tape_alphabet)
        self.initial_state = initial_state
        self.final_states = frozenset(final_states)
        self.blank_symbol = Tape.BLANK
        self._transitions: dict[tuple[str, str], Transition] = {}
        self._build_transition_function(transitions)

    def _build_transition_function(self, transitions: Iterable[Transition]) -> None:
        """Constrói o índice da função de transição"""

        for transition in transitions:
            if transition.key in self._transitions:
                raise ValueError(
                    "Transição duplicada para "
                    f"{transition.key}."
                    "A máquina deve ser determinística"
                )

            self._transitions[transition.key] = transition

    @property
    def transitions(self) -> tuple[Transition,...]:
        """Retorna todas as transições cadastradas"""

        return tuple(self._transitions.values())

    def get_transition(self, state: str, symbol: str) -> Transition | None:
        """Consulta a função de transição δ"""

        return self._transitions.get((state, symbol))

    def has_transition(self, state: str, symbol: str) -> bool:
        """Verifica se existe uma transição definida"""

        return (state, symbol) in self._transitions

    def is_final_state(self, state: str) -> bool:
        """Verifica se o estado pertence ao conjunto F"""

        return state in self.final_states

    def is_valid_word(self, word: str) -> bool:
        """Verifica se a cadeia pertence a Σ*"""

        return all(
            symbol in self.input_alphabet
            for symbol in word
        )

    @property
    def transition_count(self) -> int:
        """Retorna a quantidade de transições"""

        return len(self._transitions)

    def __repr__(self) -> str:
        return(
            "TuringMachine("
            f"states={len(self.states)}, "
            f"transitions={self.transition_count}, "
            f"initial_state={self.initial_state!r}, "
            f"final_states={sorted(self.final_states)}"
            ")"
        )