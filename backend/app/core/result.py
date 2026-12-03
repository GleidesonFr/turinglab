
from dataclasses import dataclass
from copy import deepcopy

from backend.app.core.configuration import Configuration
from backend.app.core.execution_mode import ExecutionMode
from backend.app.core.status import SimulationStatus


@dataclass(frozen=True, slots=True)
class SimulationResult:
    """Representa o resultado de uma simulação."""

    word: str
    status: SimulationStatus
    steps: int
    final_state: str
    tape: dict
    reason: str | None = None
    mode: ExecutionMode = ExecutionMode.NONE
    history: tuple[Configuration, ...] = ()
    history_truncated: bool = False

    @property
    def accepted(self) -> bool | None:
        """Indica o resultado do reconhecimento."""

        if self.status == SimulationStatus.ACCEPTED:
            return True

        if self.status == SimulationStatus.REJECTED:
            return False

        return None

    @property
    def halted(self) -> bool:
        """Indica se a máquina terminou sua computação."""

        return self.status in (
            SimulationStatus.ACCEPTED,
            SimulationStatus.REJECTED
        )

    @property
    def configuration_count(self) -> int:
        """Retorna o total de configurações armazenadas"""

        return len(self.history)

    @property
    def history_complete(self) -> bool:
        """Indica se todas as CIs foram armazenadas"""

        return (
            self.mode != ExecutionMode.NONE
            and not self.history_truncated
            and len(self.history) == self.steps + 1  
        )

    def to_dict(self) -> dict:
        """Retorna o resultado em formato serializável."""

        return {
            "word": self.word,
            "status": self.status.value,
            "accepted": self.accepted,
            "halted": self.halted,
            "steps": self.steps,
            "final_state": self.final_state,
            "tape": deepcopy(self.tape),
            "reason": self.reason,
            "mode": self.mode.value,
            "configuration_count": self.configuration_count,
            "history_truncated": self.history_truncated,
            "history_complete": self.history_complete,
            "history": [
                configuration.to_dict()
                for configuration in self.history
            ]
        }
