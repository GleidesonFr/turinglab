from dataclasses import dataclass
from typing import Literal

Direction = Literal["E", "D"]

@dataclass(frozen=True, slots=True)
class Transition:
    """
    Representa uma transição da Máquina de Turing

    δ(estado atual, símbolo a ser lido) = (próximo estado, simbolo escrito, direção)
    """

    current_state: str
    read_symbol: str
    next_state: str
    write_symbol: str
    direction: Direction

    @property
    def key(self) -> tuple[str, int]:
        """Retorna a chave de identificação da transição"""

        return self.current_state, self.read_symbol

    def to_dict(self) -> dict:
        """Retorna uma representação serializável"""

        return {
            "current_state": self.current_state,
            "read_symbol": self.read_symbol,
            "next_state": self.next_state,
            "write_symbol": self.write_symbol,
            "direction": self.direction
        }

    def __str__(self) -> str:
        return (
            f"δ({self.current_state}, {self.read_symbol}) = "
            f"({self.next_state}, {self.write_symbol}, "
            f"{self.direction})"
        )