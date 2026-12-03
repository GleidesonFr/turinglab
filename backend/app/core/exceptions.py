
class TuringMachineError(ValueError):
    """Exceção base do domínio da Máquina de Turing."""

    pass

class MachineValidationError(TuringMachineError):
    """Indica uma definição formal inválida."""

    def __init__(self, errors: list[str]) -> None:
        self.errors = tuple(errors)

        message = (
            "Definição inválida da Máquina de Turing:\n"
            + "\n".join(
                f"- {error}" for error in self.errors
            )
        )

        super().__init__(message)

    def to_dict(self) -> dict:
        """Retorna os erros em formato serializável."""

        return {
            "type": "machine_validation_error",
            "errors": list(self.errors)
        }

class MachineParseError(TuringMachineError):
    """Indica um erro na importação da máquina"""

    def __init__(self, message: str) -> None:
        super().__init__(message)

    def to_dict(self) -> dict:
        return{
            "type": "machine_parse_error",
            "message": str(self)  
        }