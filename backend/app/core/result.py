
from dataclasses import dataclass
from copy import deepcopy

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
            "reason": self.reason
        }
