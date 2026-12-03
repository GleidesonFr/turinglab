
from backend.app.core.machine import TuringMachine
from backend.app.core.tape import Tape
from backend.app.core.transition import Transition
from backend.app.core.validator import MachineValidator
from backend.app.core.status import SimulationStatus
from backend.app.core.result import SimulationResult
from backend.app.core.execution_mode import ExecutionMode
from backend.app.core.history import ExecutionHistory
from backend.app.core.configuration import Configuration


class TuringSimulator:
    """Motor computacional de uma Máquina de Turing."""

    DEFAULT_MAX_STEPS = 10000

    def __init__(
        self,
        machine: TuringMachine,
        max_steps: int = DEFAULT_MAX_STEPS,
        mode: ExecutionMode = ExecutionMode.NONE,
        max_history_cells: int = (
            ExecutionHistory.DEFAULT_MAX_CELLS
        )
    ) -> None:

        if (
            type(max_steps) is not int
            or max_steps <= 0
        ):
            raise ValueError(
                "O limite de passos deve ser "
                "um inteiro positivo."
            )

        MachineValidator.validate_or_raise(machine)

        self.machine = machine
        self.max_steps = max_steps

        self.history = ExecutionHistory(
            mode=mode,
            max_cells=max_history_cells
        )

        self.tape = Tape()
        self.word = ""

        self.current_state = machine.initial_state
        self.steps = 0

        self.status = SimulationStatus.RUNNING
        self.reason: str | None = None

        self.last_transition: Transition | None = None

        self.reset()

    @property
    def finished(self) -> bool:
        return self.status != SimulationStatus.RUNNING

    @property
    def mode(self) -> ExecutionMode:
        return self.history.mode

    def get_configuration(self) -> Configuration:
        """Captura a configuração instantânea atual."""

        return Configuration.from_tape(
            step=self.steps,
            state=self.current_state,
            tape=self.tape,
            transition=(
                self.last_transition
                if self.mode == ExecutionMode.TRACE
                else None
            )
        )

    def _record_configuration(self) -> None:
        """Registra a configuração atual no histórico."""

        self.history.record(
            step=self.steps,
            state=self.current_state,
            tape=self.tape,
            transition=self.last_transition
        )

    def reset(self, word: str = "") -> None:
        """Prepara o simulador para uma nova cadeia."""

        MachineValidator.validate_or_raise(self.machine)

        if not isinstance(word, str):
            raise TypeError(
                "A cadeia de entrada deve ser uma string."
            )

        self.word = word
        self.tape.reset(word)

        self.current_state = self.machine.initial_state
        self.steps = 0

        self.status = SimulationStatus.RUNNING
        self.reason = None
        self.last_transition = None

        self.history.clear()

        if not self.machine.is_valid_word(word):

            invalid_symbols = sorted(
                set(word) - self.machine.input_alphabet
            )

            self.status = SimulationStatus.INVALID_INPUT

            self.reason = (
                "Símbolos fora do alfabeto de entrada: "
                + ", ".join(repr(s) for s in invalid_symbols)
            )

            return

        self._record_configuration()

        self._check_halt()

    def _check_halt(self) -> bool:
        """Verifica as condições de parada."""

        if self.machine.is_final_state(
            self.current_state
        ):
            self.status = SimulationStatus.ACCEPTED

            self.reason = (
                f"Estado final "
                f"{self.current_state!r} alcançado."
            )

            return True

        symbol = self.tape.read()

        if not self.machine.has_transition(
            self.current_state,
            symbol
        ):
            self.status = SimulationStatus.REJECTED

            self.reason = (
                "Nenhuma transição definida para "
                f"δ({self.current_state}, {symbol})."
            )

            return True

        if self.steps >= self.max_steps:

            self.status = (
                SimulationStatus.STEP_LIMIT_REACHED
            )

            self.reason = (
                f"Limite de {self.max_steps} "
                "passos atingido sem conclusão."
            )

            return True

        return False

    def step(self) -> Transition | None:
        """Executa uma única transição."""

        if self.finished:
            return None

        if self._check_halt():
            return None

        symbol = self.tape.read()

        transition = self.machine.get_transition(
            self.current_state,
            symbol
        )

        if transition is None:
            return None

        self.tape.write(
            transition.write_symbol
        )

        self.tape.move(
            transition.direction
        )

        self.current_state = (
            transition.next_state
        )

        self.steps += 1

        self.last_transition = transition

        self._record_configuration()

        self._check_halt()

        return transition

    def run(self, word: str) -> SimulationResult:
        """Executa uma cadeia desde o início."""

        self.reset(word)

        return self.resume()

    def resume(self) -> SimulationResult:
        """Continua a execução até uma condição de parada."""

        while not self.finished:
            self.step()

        return self.get_result()

    def run_many(
        self,
        words: list[str]
    ) -> list[SimulationResult]:
        """Executa várias cadeias independentemente."""

        return [
            self.run(word)
            for word in words
        ]

    def get_result(self) -> SimulationResult:
        """Retorna o estado atual da simulação."""

        return SimulationResult(
            word=self.word,
            status=self.status,
            steps=self.steps,
            final_state=self.current_state,
            tape=self.tape.snapshot(),
            reason=self.reason,
            mode=self.mode,
            history=self.history.configurations,
            history_truncated=self.history.truncated
        )
