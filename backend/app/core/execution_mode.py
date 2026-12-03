from enum import StrEnum

class ExecutionMode(StrEnum):
    """Define o nível de detalhamento da computação"""

    NONE = "none"
    NORMAL = "normal"
    TRACE = "trace"