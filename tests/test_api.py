
import json

from pathlib import Path

import pytest

from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.schemas.requests import (
    MAX_REQUEST_BYTES,
    MAX_UPLOAD_BYTES
)

ROOT = Path(__file__).resolve().parents[1]

JSON_EXAMPLE = ROOT / "examples" / "anbn.json"
JFLAP_EXAMPLE = ROOT / "examples" / "simple.jff"

@pytest.fixture
def client():

    with TestClient(app) as test_client:
        yield test_client

@pytest.fixture
def machine_data():

    return json.loads(
        JSON_EXAMPLE.read_text(
            encoding="utf-8-sig"
        )
    )

def test_root(client):

    response = client.get("/")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "<title>TuringLab" in response.text

def test_api_info(client):

    response = client.get("/api")

    assert response.status_code == 200
    assert response.json() == {
        "message": "Turing Machine Simulator API",
        "version": "0.1.0"
    }

def test_health(client):

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_openapi(client):

    response = client.get("/openapi.json")

    assert response.status_code == 200

    assert "/api/simulate" in (
        response.json()["paths"]
    )

def test_list_examples(client):

    response = client.get("/api/examples")

    assert response.status_code == 200

    examples = response.json()["examples"]

    assert len(examples) == 2

    assert {item["id"] for item in examples} == {
        "anbn", "simple"
    }

@pytest.mark.parametrize(
    "name",
    ["anbn", "simple"]
)
def test_get_example(client, name):

    response = client.get(
        f"/api/examples/{name}"
    )

    assert response.status_code == 200

    assert "machine" in response.json()

def test_unknown_example(client):

    response = client.get(
        "/api/examples/nonexistent"
    )

    assert response.status_code == 404

def test_validate_machine(client, machine_data):

    response = client.post(
        "/api/validate",
        json={"machine": machine_data}
    )

    assert response.status_code == 200
    assert response.json()["valid"] is True

def test_invalid_machine(client, machine_data):

    machine_data["estado_inicial"] = "q99"

    response = client.post(
        "/api/validate",
        json={"machine": machine_data}
    )

    assert response.status_code == 422

    data = response.json()

    assert data["valid"] is False

    assert data["type"] == (
        "machine_validation_error"
    )

    assert any(
        "estado inicial" in error
        for error in data["errors"]
    )

def test_invalid_machine_structure(
    client,
    machine_data
):

    del machine_data["transicoes"]

    response = client.post(
        "/api/validate",
        json={"machine": machine_data}
    )

    assert response.status_code == 422

    assert response.json()["type"] == (
        "machine_parse_error"
    )

def test_nondeterministic_machine(
    client,
    machine_data
):

    machine_data["transicoes"].append(
        ["q0", "a", "q4", "a", "D"]
    )

    response = client.post(
        "/api/validate",
        json={"machine": machine_data}
    )

    assert response.status_code == 422

def test_import_json(client):

    response = client.post(
        "/api/import/json",
        files={
            "file": (
                "anbn.json",
                JSON_EXAMPLE.read_bytes(),
                "application/json"
            )
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["format"] == "json"

    assert data["machine"]["estado_inicial"] == (
        "q0"
    )

def test_import_invalid_json(client):

    response = client.post(
        "/api/import/json",
        files={
            "file": (
                "invalid.json",
                b"{invalid}",
                "application/json"
            )
        }
    )

    assert response.status_code == 422

def test_import_jflap(client):

    response = client.post(
        "/api/import/jflap",
        files={
            "file": (
                "simple.jff",
                JFLAP_EXAMPLE.read_bytes(),
                "application/xml"
            )
        },
        data={
            "input_alphabet": '["a"]',
            "test_words": '["aaa", ""]'
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["format"] == "jflap"

    assert data["machine"]["cadeias_teste"] == [
        "aaa", ""
    ]

def test_invalid_jflap_alphabet(client):

    response = client.post(
        "/api/import/jflap",
        files={
            "file": (
                "simple.jff",
                JFLAP_EXAMPLE.read_bytes()
            )
        },
        data={
            "input_alphabet": "invalid"
        }
    )

    assert response.status_code == 422

def test_invalid_file_extension(client):

    response = client.post(
        "/api/import/json",
        files={
            "file": (
                "machine.txt",
                b"{}"
            )
        }
    )

    assert response.status_code == 400

def test_invalid_file_encoding(client):

    response = client.post(
        "/api/import/json",
        files={
            "file": (
                "machine.json",
                b"\xff\xfe\xff"
            )
        }
    )

    assert response.status_code == 422

def test_upload_size_limit(client):

    response = client.post(
        "/api/import/json",
        files={
            "file": (
                "large.json",
                b"x" * (MAX_UPLOAD_BYTES + 1)
            )
        }
    )

    assert response.status_code == 413

def test_request_size_limit(client):

    response = client.post(
        "/api/validate",
        content=b"x" * (MAX_REQUEST_BYTES + 1),
        headers={
            "Content-Type": "application/json"
        }
    )

    assert response.status_code == 413

def test_streamed_request_size_limit(client):

    def chunks():
        for _ in range(3):
            yield b"x" * (MAX_REQUEST_BYTES // 2)

    response = client.post(
        "/api/validate",
        content=chunks(),
        headers={
            "Content-Type": "application/json"
        }
    )

    assert response.status_code == 413

@pytest.mark.parametrize(
    "word, expected_status",
    [
        ("ab", "accepted"),
        ("aabb", "accepted"),
        ("abab", "rejected"),
        ("", "rejected"),
        ("abc", "invalid_input")
    ]
)
def test_simulate_words(
    client,
    machine_data,
    word,
    expected_status
):

    response = client.post(
        "/api/simulate",
        json={
            "machine": machine_data,
            "word": word
        }
    )

    assert response.status_code == 200

    assert response.json()["status"] == (
        expected_status
    )

def test_simulate_complete_history(
    client,
    machine_data
):

    response = client.post(
        "/api/simulate",
        json={
            "machine": machine_data,
            "word": "aabb",
            "mode": "trace"
        }
    )

    data = response.json()

    assert response.status_code == 200
    assert data["accepted"] is True
    assert data["steps"] == 19
    assert data["history_complete"] is True

    assert len(data["history"]) == 20

    assert data["history"][0]["notation"] == (
        "[q0]aabb"
    )

    assert data["history"][1]["transition"] == {
        "current_state": "q0",
        "read_symbol": "a",
        "next_state": "q1",
        "write_symbol": "X",
        "direction": "D"
    }

@pytest.mark.parametrize(
    "mode",
    ["none", "normal", "trace"]
)
def test_simulation_modes(
    client,
    machine_data,
    mode
):

    response = client.post(
        "/api/simulate",
        json={
            "machine": machine_data,
            "word": "ab",
            "mode": mode
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["mode"] == mode
    assert data["accepted"] is True

    if mode == "none":

        assert data["history"] == []

    elif mode == "normal":

        assert all(
            ci["transition"] is None
            for ci in data["history"]
        )

    else:

        assert data["history"][0]["transition"] is None

        assert all(
            ci["transition"] is not None
            for ci in data["history"][1:]
        )

def test_simulation_step_limit(
    client,
    machine_data
):

    response = client.post(
        "/api/simulate",
        json={
            "machine": machine_data,
            "word": "aabb",
            "max_steps": 3
        }
    )

    data = response.json()

    assert response.status_code == 200

    assert data["status"] == (
        "step_limit_reached"
    )

    assert data["accepted"] is None
    assert data["steps"] == 3

@pytest.mark.parametrize(
    "max_steps",
    [0, -1, 10001, True, 1.5]
)
def test_invalid_max_steps(
    client,
    machine_data,
    max_steps
):

    response = client.post(
        "/api/simulate",
        json={
            "machine": machine_data,
            "word": "ab",
            "max_steps": max_steps
        }
    )

    assert response.status_code == 422

def test_invalid_execution_mode(
    client,
    machine_data
):

    response = client.post(
        "/api/simulate",
        json={
            "machine": machine_data,
            "word": "ab",
            "mode": "invalid"
        }
    )

    assert response.status_code == 422

def test_word_length_limit(
    client,
    machine_data
):

    response = client.post(
        "/api/simulate",
        json={
            "machine": machine_data,
            "word": "a" * 1001
        }
    )

    assert response.status_code == 422

def test_batch_simulation(
    client,
    machine_data
):

    response = client.post(
        "/api/simulate/batch",
        json={
            "machine": machine_data,
            "words": [
                "ab", "aabb", "abab", "abc", ""
            ],
            "mode": "trace",
            "max_steps": 1000
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["results"]) == 5

    summary = data["summary"]

    assert summary["total"] == 5
    assert summary["accepted"] == 2
    assert summary["rejected"] == 2
    assert summary["invalid_input"] == 1
    assert summary["step_limit_reached"] == 0

    assert summary["total_steps"] == sum(
        result["steps"]
        for result in data["results"]
    )

@pytest.mark.parametrize(
    "words",
    [[], ["a"] * 21]
)
def test_invalid_batch_size(
    client,
    machine_data,
    words
):

    response = client.post(
        "/api/simulate/batch",
        json={
            "machine": machine_data,
            "words": words
        }
    )

    assert response.status_code == 422

def test_batch_computation_budget(
    client,
    machine_data
):

    response = client.post(
        "/api/simulate/batch",
        json={
            "machine": machine_data,
            "words": ["ab"] * 20,
            "max_steps": 10000
        }
    )

    assert response.status_code == 422

def test_machine_state_limit(
    client,
    machine_data
):

    machine_data["estados"].extend(
        f"extra{i}"
        for i in range(1000)
    )

    response = client.post(
        "/api/validate",
        json={"machine": machine_data}
    )

    assert response.status_code == 422

def test_independent_simulation_requests(
    client,
    machine_data
):

    first = client.post(
        "/api/simulate",
        json={
            "machine": machine_data,
            "word": "aabb"
        }
    )

    second = client.post(
        "/api/simulate",
        json={
            "machine": machine_data,
            "word": "abab"
        }
    )

    assert first.status_code == 200
    assert second.status_code == 200

    assert first.json()["accepted"] is True
    assert second.json()["accepted"] is False

def test_history_budget(client):

    machine = {
        "estados": ["q0"],
        "alfabeto_entrada": ["a"],
        "alfabeto_fita": ["a", "_"],
        "estado_inicial": "q0",
        "estados_finais": [],
        "transicoes": [
            ["q0", "a", "q0", "a", "D"],
            ["q0", "_", "q0", "_", "D"]
        ],
        "cadeias_teste": ["a"]
    }

    response = client.post(
        "/api/simulate",
        json={
            "machine": machine,
            "word": "a",
            "mode": "trace",
            "max_steps": 10000
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["steps"] == 10000

    assert data["status"] == (
        "step_limit_reached"
    )

    assert data["history_truncated"] is True
    assert data["history_complete"] is False

    total_cells = sum(
        len(ci["content"])
        for ci in data["history"]
    )

    assert total_cells <= 100000

    assert data["tape"]["head"] == 10000

def test_import_and_simulate_pipeline(client):

    imported = client.post(
        "/api/import/jflap",
        files={
            "file": (
                "simple.jff",
                JFLAP_EXAMPLE.read_bytes()
            )
        },
        data={
            "input_alphabet": '["a"]'
        }
    )

    assert imported.status_code == 200

    response = client.post(
        "/api/simulate",
        json={
            "machine": imported.json()["machine"],
            "word": "aaa",
            "mode": "trace"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["accepted"] is True
    assert data["steps"] == 4
    assert data["final_state"] == "q2"
    assert data["configuration_count"] == 5

def test_hardcore_batch_simulation(client):

    machine = {
        "estados": ["q0"],
        "alfabeto_entrada": ["a"],
        "alfabeto_fita": ["a", "_"],
        "estado_inicial": "q0",
        "estados_finais": [],
        "transicoes": [
            ["q0", "a", "q0", "a", "D"],
            ["q0", "_", "q0", "_", "D"]
        ],
        "cadeias_teste": []
    }

    response = client.post(
        "/api/simulate/batch",
        json={
            "machine": machine,
            "words": ["a"] * 10,
            "mode": "trace",
            "max_steps": 10000
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["summary"]["total_steps"] == 100000

    assert (
        data["summary"]["step_limit_reached"]
        == 10
    )

    total_cells = sum(
        len(ci["content"])
        for result in data["results"]
        for ci in result["history"]
    )

    assert total_cells <= 100000

    assert all(
        result["history_truncated"]
        for result in data["results"]
    )