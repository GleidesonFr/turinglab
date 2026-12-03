
from backend.app.core.simulator import TuringSimulator
from backend.app.core.status import SimulationStatus
from backend.app.core.exceptions import MachineParseError

from backend.app.parsers.json_parser import JSONParser
from backend.app.parsers.machine_definition import (
    MachineDefinition
)

from backend.app.schemas.requests import (
    SimulationRequest,
    BatchSimulationRequest,
    MAX_STATES,
    MAX_TRANSITIONS,
    MAX_WORD_LENGTH,
    MAX_BATCH_WORDS,
    MAX_BATCH_STEPS,
    MAX_HISTORY_CELLS
)

class SimulationService:
    """Coordena as operações do simulador na API."""

    @staticmethod
    def validate_limits(
        definition: MachineDefinition
    ) -> None:

        machine = definition.machine

        if len(machine.states) > MAX_STATES:
            raise MachineParseError(
                f"A API permite até {MAX_STATES} estados."
            )

        if machine.transition_count > MAX_TRANSITIONS:
            raise MachineParseError(
                f"A API permite até "
                f"{MAX_TRANSITIONS} transições."
            )

        if any(
            len(state) > 80
            for state in machine.states
        ):
            raise MachineParseError(
                "Os nomes dos estados devem possuir "
                "até 80 caracteres."
            )

        if len(definition.test_words) > MAX_BATCH_WORDS:
            raise MachineParseError(
                f"O arquivo pode possuir até "
                f"{MAX_BATCH_WORDS} cadeias de teste."
            )

        if any(
            len(word) > MAX_WORD_LENGTH
            for word in definition.test_words
        ):
            raise MachineParseError(
                f"As cadeias podem possuir até "
                f"{MAX_WORD_LENGTH} caracteres."
            )

    @classmethod
    def parse_machine(
        cls,
        data: dict
    ) -> MachineDefinition:

        definition = JSONParser.parse(data)

        cls.validate_limits(definition)

        return definition

    @classmethod
    def simulate(
        cls,
        request: SimulationRequest
    ) -> dict:

        definition = cls.parse_machine(
            request.machine
        )

        simulator = TuringSimulator(
            machine=definition.machine,
            max_steps=request.max_steps,
            mode=request.mode,
            max_history_cells=MAX_HISTORY_CELLS
        )

        result = simulator.run(request.word)

        return result.to_dict()

    @classmethod
    def simulate_batch(
        cls,
        request: BatchSimulationRequest
    ) -> dict:

        total_words = len(request.words)

        if (
            total_words * request.max_steps
            > MAX_BATCH_STEPS
        ):
            raise MachineParseError(
                "O orçamento máximo de passos "
                "por lote foi ultrapassado. "
                f"Limite: {MAX_BATCH_STEPS}."
            )

        definition = cls.parse_machine(
            request.machine
        )

        history_budget = max(
            1,
            MAX_HISTORY_CELLS // total_words
        )

        simulator = TuringSimulator(
            machine=definition.machine,
            max_steps=request.max_steps,
            mode=request.mode,
            max_history_cells=history_budget
        )

        results = []

        counts = {
            status.value: 0
            for status in SimulationStatus
            if status != SimulationStatus.RUNNING
        }

        total_steps = 0

        for word in request.words:

            result = simulator.run(word)

            results.append(
                result.to_dict()
            )

            counts[result.status.value] += 1

            total_steps += result.steps

        return {
            "results": results,
            "summary": {
                "total": total_words,
                "accepted": counts["accepted"],
                "rejected": counts["rejected"],
                "invalid_input": counts["invalid_input"],
                "step_limit_reached": counts[
                    "step_limit_reached"
                ],
                "total_steps": total_steps
            }
        }