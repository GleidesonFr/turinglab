
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, StrictStr

from backend.app.core.execution_mode import ExecutionMode

MAX_STATES = 1000
MAX_TRANSITIONS = 10000
MAX_WORD_LENGTH = 1000
MAX_BATCH_WORDS = 20
MAX_STEPS = 10000
MAX_BATCH_STEPS = 100000
MAX_HISTORY_CELLS = 100000
MAX_UPLOAD_BYTES = 512 * 1024
MAX_REQUEST_BYTES = 1024 * 1024

Word = Annotated[
    StrictStr,
    Field(max_length=MAX_WORD_LENGTH)
]

class MachineRequest(BaseModel):
    """Requisição contendo a definição de uma MT."""

    model_config = ConfigDict(extra="forbid")

    machine: dict[str, Any]

class SimulationOptions(MachineRequest):
    """Opções comuns de simulação."""

    mode: ExecutionMode = ExecutionMode.TRACE

    max_steps: int = Field(
        default=MAX_STEPS,
        ge=1,
        le=MAX_STEPS,
        strict=True
    )

class SimulationRequest(SimulationOptions):
    """Requisição de simulação individual."""

    word: Word

class BatchSimulationRequest(SimulationOptions):
    """Requisição de simulação em lote."""

    words: list[Word] = Field(
        min_length=1,
        max_length=MAX_BATCH_WORDS
    )