
import json
import subprocess
import sys

from pathlib import Path

import pytest

from backend.app.cli import main
from backend.app.parsers.json_parser import JSONParser


ROOT = Path(__file__).resolve().parents[1]

JSON_EXAMPLE = ROOT / "examples" / "anbn.json"
JFLAP_EXAMPLE = ROOT / "examples" / "simple.jff"


def test_validate_json(capsys):

    code = main([
        "validate",
        str(JSON_EXAMPLE)
    ])

    output = capsys.readouterr().out

    assert code == 0
    assert "MÁQUINA VÁLIDA" in output


def test_validate_jflap(capsys):

    code = main([
        "validate",
        str(JFLAP_EXAMPLE),
        "--alphabet", "a"
    ])

    output = capsys.readouterr().out

    assert code == 0
    assert "MÁQUINA VÁLIDA" in output


def test_run_accepted_word(capsys):

    code = main([
        "run",
        str(JSON_EXAMPLE),
        "--word", "aabb"
    ])

    output = capsys.readouterr().out

    assert code == 0
    assert "RESULTADO: ACEITA" in output


def test_run_rejected_word(capsys):

    code = main([
        "run",
        str(JSON_EXAMPLE),
        "--word", "abab"
    ])

    output = capsys.readouterr().out

    assert code == 0
    assert "RESULTADO: REJEITADA" in output


def test_run_empty_word(capsys):

    code = main([
        "run",
        str(JSON_EXAMPLE),
        "--word="
    ])

    output = capsys.readouterr().out

    assert code == 0
    assert "cadeia vazia" in output
    assert "RESULTADO: REJEITADA" in output
    assert "CI 000: [q0]_" in output


def test_run_invalid_word(capsys):

    code = main([
        "run",
        str(JSON_EXAMPLE),
        "--word", "abc"
    ])

    output = capsys.readouterr().out

    assert code == 0
    assert "RESULTADO: ENTRADA INVÁLIDA" in output
    assert "CI 000:" not in output


def test_run_default_test_words(capsys):

    code = main([
        "run",
        str(JSON_EXAMPLE),
        "--mode", "none"
    ])

    output = capsys.readouterr().out

    assert code == 0
    assert "Total: 10" in output
    assert "Aceitas: 4" in output
    assert "Rejeitadas: 5" in output
    assert "Entradas inválidas: 1" in output


def test_multiple_custom_words(capsys):

    code = main([
        "run",
        str(JSON_EXAMPLE),
        "--word", "ab",
        "--word", "aabb",
        "--word", "abab",
        "--mode", "none"
    ])

    output = capsys.readouterr().out

    assert code == 0
    assert "Total: 3" in output
    assert "Aceitas: 2" in output
    assert "Rejeitadas: 1" in output


def test_normal_mode(capsys):

    code = main([
        "run",
        str(JSON_EXAMPLE),
        "--word", "aabb",
        "--mode", "normal"
    ])

    output = capsys.readouterr().out

    assert code == 0
    assert "CI 000: [q0]aabb" in output
    assert "δ(q0, a) = (q1, X, D)" not in output


def test_trace_mode(capsys):

    code = main([
        "run",
        str(JSON_EXAMPLE),
        "--word", "aabb",
        "--mode", "trace"
    ])

    output = capsys.readouterr().out

    assert code == 0
    assert "CI 000: [q0]aabb" in output
    assert "CI 001: X[q1]abb" in output
    assert "δ(q0, a) = (q1, X, D)" in output


def test_none_mode(capsys):

    code = main([
        "run",
        str(JSON_EXAMPLE),
        "--word", "ab",
        "--mode", "none"
    ])

    output = capsys.readouterr().out

    assert code == 0
    assert "CI 000:" not in output
    assert "RESULTADO: ACEITA" in output


def test_step_limit(capsys):

    code = main([
        "run",
        str(JSON_EXAMPLE),
        "--word", "aabb",
        "--max-steps", "3"
    ])

    output = capsys.readouterr().out

    assert code == 0
    assert "RESULTADO: INCONCLUSIVA" in output
    assert "Transições executadas: 3" in output

    configurations = [
        line
        for line in output.splitlines()
        if line.startswith("CI ")
    ]

    assert len(configurations) == 4


@pytest.mark.parametrize("value", ["0", "-1", "abc"])
def test_invalid_step_limit(value):

    with pytest.raises(SystemExit) as exc_info:

        main([
            "run",
            str(JSON_EXAMPLE),
            "--max-steps", value
        ])

    assert exc_info.value.code == 2


def test_missing_file(capsys, tmp_path):

    code = main([
        "validate",
        str(tmp_path / "missing.json")
    ])

    error = capsys.readouterr().err

    assert code == 1
    assert "ERRO:" in error


def test_unsupported_extension(capsys, tmp_path):

    code = main([
        "validate",
        str(tmp_path / "machine.txt")
    ])

    error = capsys.readouterr().err

    assert code == 1
    assert "Formato não suportado" in error


def test_jflap_without_alphabet(capsys):

    code = main([
        "validate",
        str(JFLAP_EXAMPLE)
    ])

    error = capsys.readouterr().err

    assert code == 1
    assert "--alphabet" in error


def test_json_with_alphabet(capsys):

    code = main([
        "validate",
        str(JSON_EXAMPLE),
        "--alphabet", "a", "b"
    ])

    assert code == 1
    assert "--alphabet" in capsys.readouterr().err


def test_run_jflap(capsys):

    code = main([
        "run",
        str(JFLAP_EXAMPLE),
        "--alphabet", "a",
        "--word", "aaa",
        "--mode", "trace"
    ])

    output = capsys.readouterr().out

    assert code == 0
    assert "RESULTADO: ACEITA" in output
    assert "Transições executadas: 4" in output


def test_convert_jflap(capsys, tmp_path):

    destination = tmp_path / "converted.json"

    code = main([
        "convert",
        str(JFLAP_EXAMPLE),
        str(destination),
        "--alphabet", "a",
        "--word", "aaa",
        "--word="
    ])

    assert code == 0
    assert destination.exists()

    definition = JSONParser.load(destination)

    assert definition.test_words == ("aaa", "")
    assert definition.machine.transition_count == 3


def test_no_test_words(capsys):

    code = main([
        "run",
        str(JFLAP_EXAMPLE),
        "--alphabet", "a"
    ])

    assert code == 1

    assert (
        "Nenhuma cadeia"
        in capsys.readouterr().err
    )


def test_invalid_machine_file(capsys, tmp_path):

    data = json.loads(
        JSON_EXAMPLE.read_text(encoding="utf-8-sig")
    )

    data["estado_inicial"] = "q99"

    path = tmp_path / "invalid.json"

    path.write_text(
        json.dumps(data),
        encoding="utf-8"
    )

    code = main(["validate", str(path)])

    assert code == 1

    assert (
        "estado inicial"
        in capsys.readouterr().err
    )


def test_all_configurations_are_printed(capsys):

    definition = JSONParser.load(JSON_EXAMPLE)

    from backend.app.core.simulator import TuringSimulator

    result = TuringSimulator(
        definition.machine
    ).run("aaabbb")

    code = main([
        "run",
        str(JSON_EXAMPLE),
        "--word", "aaabbb",
        "--mode", "trace"
    ])

    output = capsys.readouterr().out

    configurations = [
        line
        for line in output.splitlines()
        if line.startswith("CI ")
    ]

    assert code == 0

    assert len(configurations) == result.steps + 1


def test_real_cli_subprocess():

    process = subprocess.run(
        [
            sys.executable,
            "-m",
            "backend.app.cli",
            "run",
            str(JSON_EXAMPLE),
            "--word", "aabb",
            "--mode", "none"
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env={
            **__import__("os").environ,
            "PYTHONIOENCODING": "utf-8"
        },
        timeout=15
    )

    assert process.returncode == 0
    assert "RESULTADO: ACEITA" in process.stdout
    assert process.stderr == ""
