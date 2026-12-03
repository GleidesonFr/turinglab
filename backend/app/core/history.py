
from backend.app.core.configuration import Configuration
from backend.app.core.execution_mode import ExecutionMode
from backend.app.core.tape import Tape
from backend.app.core.transition import Transition


class ExecutionHistory:
    """Gerencia as configurações de uma computação."""

    DEFAULT_MAX_CELLS = 1_000_000

    def __init__(
        self,
        mode: ExecutionMode = ExecutionMode.NONE,
        max_cells: int = DEFAULT_MAX_CELLS
    ) -> None:

        if (
            type(max_cells) is not int
            or max_cells <= 0
        ):
            raise ValueError(
                "O limite de células do histórico "
                "deve ser um inteiro positivo."
            )

        self.mode = ExecutionMode(mode)
        self.max_cells = max_cells

        self._configurations: list[Configuration] = []

        self._stored_cells = 0
        self._truncated = False

    @property
    def configurations(self) -> tuple[Configuration, ...]:
        """Retorna as configurações armazenadas."""

        return tuple(self._configurations)

    @property
    def stored_cells(self) -> int:
        """Retorna o total de células armazenadas."""

        return self._stored_cells

    @property
    def truncated(self) -> bool:
        """Indica se o histórico foi truncado."""

        return self._truncated

    def clear(self) -> None:
        """Limpa o histórico de uma execução."""

        self._configurations.clear()
        self._stored_cells = 0
        self._truncated = False

    def record(
        self,
        step: int,
        state: str,
        tape: Tape,
        transition: Transition | None = None
    ) -> Configuration | None:
        """Registra uma nova configuração instantânea."""

        if self.mode == ExecutionMode.NONE:
            return None

        if self._truncated:
            return None

        left, right = tape.get_bounds()

        cell_count = right - left + 1

        if (
            self._stored_cells + cell_count
            > self.max_cells
        ):
            self._truncated = True

            return None

        configuration = Configuration.from_tape(
            step=step,
            state=state,
            tape=tape,
            transition=(
                transition
                if self.mode == ExecutionMode.TRACE
                else None
            )
        )

        self._configurations.append(configuration)

        self._stored_cells += configuration.cell_count

        return configuration

    def __len__(self) -> int:
        return len(self._configurations)
