
import argparse
import sys

from pathlib import Path
from dataclasses import replace

from backend.app.core.exceptions import TuringMachineError
from backend.app.core.execution_mode import ExecutionMode
from backend.app.core.simulator import TuringSimulator
from backend.app.core.result import SimulationResult
from backend.app.core.status import SimulationStatus

from backend.app.parsers.json_parser import JSONParser
from backend.app.parsers.jflap_parser import JFLAPParser
from backend.app.parsers.machine_definition import (
    MachineDefinition
)

from backend.app.presentation.terminal import (
    TerminalPresenter
)


def positive_integer(value: str) -> int:
    """Valida argumentos inteiros positivos."""

    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            "O valor deve ser um inteiro."
        ) from exc

    if number <= 0:
        raise argparse.ArgumentTypeError(
            "O valor deve ser maior que zero."
        )

    return number


def load_definition(
    path: Path,
    alphabet: list[str] | None = None
) -> MachineDefinition:
    """Seleciona o parser de acordo com a extensão."""

    extension = path.suffix.lower()

    if extension == ".json":

        if alphabet is not None:
            raise ValueError(
                "--alphabet deve ser utilizado "
                "somente com arquivos JFLAP."
            )

        return JSONParser.load(path)

    if extension == ".jff":

        if alphabet is None:
            raise ValueError(
                "Arquivos JFLAP exigem o argumento "
                "--alphabet."
            )

        return JFLAPParser.load(
            path,
            input_alphabet=alphabet
        )

    raise ValueError(
        f"Formato não suportado: {extension!r}. "
        "Utilize .json ou .jff."
    )


def execute_word(
    simulator: TuringSimulator,
    word: str,
    mode: ExecutionMode
) -> SimulationResult:
    """Executa uma cadeia com apresentação em fluxo."""

    simulator.reset(word)

    if mode == ExecutionMode.NONE:
        result = simulator.resume()
        TerminalPresenter.show_result(result)
        return result

    if simulator.status != SimulationStatus.INVALID_INPUT:

        TerminalPresenter.show_configuration(
            simulator.get_configuration()
        )

    while not simulator.finished:

        transition = simulator.step()

        if transition is None:
            break

        configuration = simulator.get_configuration()

        TerminalPresenter.show_configuration(
            configuration,
            transition=(
                transition
                if mode == ExecutionMode.TRACE
                else None
            )
        )

    result = simulator.get_result()

    TerminalPresenter.show_result(result)

    return result


def handle_run(args: argparse.Namespace) -> int:
    """Executa o comando run."""

    definition = load_definition(
        args.file,
        alphabet=args.alphabet
    )

    words = (
        args.words
        if args.words is not None
        else list(definition.test_words)
    )

    if not words:
        raise ValueError(
            "Nenhuma cadeia de teste informada. "
            "Utilize --word ou preencha cadeias_teste."
        )

    mode = ExecutionMode(args.mode)

    TerminalPresenter.show_machine(definition)

    print(f"Modo de execução: {mode.value}")
    print(f"Limite de passos: {args.max_steps}")

    # O histórico fica desabilitado porque a CLI
    # apresenta cada configuração imediatamente.
    simulator = TuringSimulator(
        definition.machine,
        max_steps=args.max_steps,
        mode=ExecutionMode.NONE
    )

    results: list[SimulationResult] = []

    for index, word in enumerate(words, start=1):

        TerminalPresenter.show_word(
            word,
            index,
            len(words)
        )

        result = execute_word(
            simulator,
            word,
            mode
        )

        # O resumo não precisa armazenar cópias
        # das fitas finais de todas as cadeias.
        results.append(
            replace(result, tape={})
        )

    TerminalPresenter.show_summary(results)

    return 0


def handle_validate(args: argparse.Namespace) -> int:
    """Executa o comando validate."""

    definition = load_definition(
        args.file,
        alphabet=args.alphabet
    )

    TerminalPresenter.show_machine(definition)

    print("VALIDAÇÃO: MÁQUINA VÁLIDA")

    return 0


def handle_convert(args: argparse.Namespace) -> int:
    """Executa o comando convert."""

    definition = JFLAPParser.load(
        args.file,
        input_alphabet=args.alphabet,
        test_words=args.words or []
    )

    if args.output.suffix.lower() != ".json":
        raise ValueError(
            "O arquivo de saída deve possuir "
            "a extensão .json."
        )

    if args.file.resolve() == args.output.resolve():
        raise ValueError(
            "Os arquivos de entrada e saída "
            "devem ser diferentes."
        )

    JSONParser.dump(
        definition,
        args.output
    )

    print("CONVERSÃO CONCLUÍDA")
    print(f"Arquivo gerado: {args.output}")

    return 0


def add_input_arguments(
    parser: argparse.ArgumentParser
) -> None:
    """Adiciona argumentos comuns de importação."""

    parser.add_argument(
        "file",
        type=Path,
        help="Arquivo .json ou .jff da máquina."
    )

    parser.add_argument(
        "--alphabet",
        nargs="*",
        default=None,
        help="Alfabeto de entrada para arquivos JFLAP."
    )


def add_word_argument(
    parser: argparse.ArgumentParser
) -> None:
    """Adiciona suporte a múltiplas cadeias."""

    parser.add_argument(
        "--word",
        dest="words",
        action="append",
        default=None,
        help=(
            "Cadeia de teste. Pode ser repetido. "
            "Utilize --word= para a cadeia vazia."
        )
    )


def build_parser() -> argparse.ArgumentParser:
    """Constrói os comandos disponíveis."""

    parser = argparse.ArgumentParser(
        prog="turing-machine",
        description=(
            "Simulador de Máquina de Turing "
            "Determinística."
        )
    )

    parser.add_argument(
        "--version",
        action="version",
        version="Turing Machine Simulator 0.1.0"
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True
    )

    # Comando run
    run_parser = subparsers.add_parser(
        "run",
        help="Executa cadeias de teste."
    )

    add_input_arguments(run_parser)
    add_word_argument(run_parser)

    run_parser.add_argument(
        "--mode",
        choices=[
            mode.value
            for mode in ExecutionMode
        ],
        default=ExecutionMode.NORMAL.value,
        help="Modo de apresentação da computação."
    )

    run_parser.add_argument(
        "--max-steps",
        type=positive_integer,
        default=TuringSimulator.DEFAULT_MAX_STEPS,
        help="Limite máximo de transições por cadeia."
    )

    run_parser.set_defaults(handler=handle_run)

    # Comando validate
    validate_parser = subparsers.add_parser(
        "validate",
        help="Valida uma Máquina de Turing."
    )

    add_input_arguments(validate_parser)

    validate_parser.set_defaults(
        handler=handle_validate
    )

    # Comando convert
    convert_parser = subparsers.add_parser(
        "convert",
        help="Converte JFLAP para JSON."
    )

    convert_parser.add_argument(
        "file",
        type=Path,
        help="Arquivo JFLAP de entrada."
    )

    convert_parser.add_argument(
        "output",
        type=Path,
        help="Arquivo JSON de saída."
    )

    convert_parser.add_argument(
        "--alphabet",
        nargs="*",
        required=True,
        help="Alfabeto de entrada da máquina."
    )

    add_word_argument(convert_parser)

    convert_parser.set_defaults(
        handler=handle_convert
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    """Ponto de entrada da aplicação CLI."""

    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        return args.handler(args)

    except (TuringMachineError, ValueError) as exc:

        print(
            f"ERRO: {exc}",
            file=sys.stderr
        )

        return 1

    except KeyboardInterrupt:

        print(
            "\nExecução interrompida pelo usuário.",
            file=sys.stderr
        )

        return 130


if __name__ == "__main__":
    raise SystemExit(main())
