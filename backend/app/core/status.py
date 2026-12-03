from enum import StrEnum

class SimulationStatus(StrEnum):
    """Possíveis estados de uma simulação"""

    RUNNING = "running"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    INVALID_INPUT = "invalid_input"
    STEP_LIMIT_REACHED = "step_limit_reached"