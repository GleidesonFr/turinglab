
from dataclasses import dataclass

from backend.app.core.tape import Tape
from backend.app.core.transition import Transition


@dataclass(frozen=True, slots=True)
class Configuration:
    """Representa uma configuração instantânea da MT."""

    step: int
    state: str
    head: int
    left: int
    right: int
    content: tuple[str, ...]

    transition: Transition | None = None

    @classmethod
    def from_tape(
        cls,
        step: int,
        state: str,
        tape: Tape,
        transition: Transition | None = None
    ) -> "Configuration":
        """Captura a configuração atual da fita."""

        left, right = tape.get_bounds()

        return cls(
            step=step,
            state=state,
            head=tape.head,
            left=left,
            right=right,
            content=tuple(tape.get_content()),
            transition=transition
        )

    @property
    def read_symbol(self) -> str:
        """Retorna o símbolo sob a cabeça."""

        index = self.head - self.left

        return self.content[index]

    @property
    def notation(self) -> str:
        """Retorna a notação textual da configuração."""

        index = self.head - self.left

        before = "".join(self.content[:index])
        after = "".join(self.content[index:])

        return f"{before}[{self.state}]{after}"

    @property
    def cell_count(self) -> int:
        """Retorna a quantidade de células armazenadas."""

        return len(self.content)

    def to_dict(self) -> dict:
        """Retorna a configuração em formato serializável."""

        return {
            "step": self.step,
            "state": self.state,
            "head": self.head,
            "left": self.left,
            "right": self.right,
            "content": list(self.content),
            "read_symbol": self.read_symbol,
            "notation": self.notation,
            "transition": (
                self.transition.to_dict()
                if self.transition is not None
                else None
            )
        }

    def __str__(self) -> str:
        return f"CI {self.step:03d}: {self.notation}"
