
import json

from pathlib import Path

from fastapi import (
    APIRouter,
    File,
    Form,
    UploadFile,
    HTTPException
)

from backend.app.core.exceptions import MachineParseError

from backend.app.parsers.json_parser import JSONParser
from backend.app.parsers.jflap_parser import JFLAPParser

from backend.app.schemas.requests import (
    MachineRequest,
    SimulationRequest,
    BatchSimulationRequest,
    MAX_UPLOAD_BYTES
)

from backend.app.services.simulation_service import (
    SimulationService
)

router = APIRouter(prefix="/api")

PROJECT_ROOT = Path(__file__).resolve().parents[3]
EXAMPLES_DIR = PROJECT_ROOT / "examples"

EXAMPLES = {
    "anbn": {
        "name": "aⁿbⁿ",
        "description": (
            "Reconhece quantidades iguais de a e b."
        ),
        "filename": "anbn.json",
        "format": "json"
    },
    "simple": {
        "name": "aⁿ",
        "description": (
            "Reconhece cadeias não vazias de a."
        ),
        "filename": "simple.jff",
        "format": "jflap"
    }
}

def read_uploaded_file(
    file: UploadFile,
    expected_extension: str
) -> str:
    """Lê um arquivo enviado com limite de tamanho."""

    filename = file.filename or ""

    if (
        Path(filename).suffix.lower()
        != expected_extension
    ):
        raise HTTPException(
            status_code=400,
            detail=(
                f"Envie um arquivo "
                f"{expected_extension}."
            )
        )

    content = file.file.read(
        MAX_UPLOAD_BYTES + 1
    )

    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Arquivo excede 512 KiB."
        )

    try:
        return content.decode("utf-8-sig")

    except UnicodeDecodeError as exc:
        raise MachineParseError(
            "O arquivo deve utilizar codificação UTF-8."
        ) from exc

def parse_form_list(
    content: str,
    field: str
) -> list[str]:
    """Converte uma lista JSON enviada pelo formulário."""

    try:
        value = json.loads(content)

    except json.JSONDecodeError as exc:
        raise MachineParseError(
            f"O campo {field!r} deve ser "
            "uma lista JSON válida."
        ) from exc

    if (
        not isinstance(value, list)
        or not all(
            isinstance(item, str)
            for item in value
        )
    ):
        raise MachineParseError(
            f"O campo {field!r} deve ser "
            "uma lista de strings."
        )

    return value

@router.get("/examples", tags=["Examples"])
def list_examples():

    return {
        "examples": [
            {
                "id": example_id,
                **example
            }
            for example_id, example in EXAMPLES.items()
        ]
    }

@router.get("/examples/{name}", tags=["Examples"])
def get_example(name: str):

    example = EXAMPLES.get(name)

    if example is None:
        raise HTTPException(
            status_code=404,
            detail="Exemplo não encontrado."
        )

    path = EXAMPLES_DIR / example["filename"]

    if example["format"] == "json":

        definition = JSONParser.load(path)

    else:

        definition = JFLAPParser.load(
            path,
            input_alphabet=["a"],
            test_words=["a", "aaa", "", "b"]
        )

    SimulationService.validate_limits(definition)

    return {
        "id": name,
        "name": example["name"],
        "machine": definition.to_dict()
    }

@router.post("/validate", tags=["Machine"])
def validate_machine(request: MachineRequest):

    definition = SimulationService.parse_machine(
        request.machine
    )

    return {
        "valid": True,
        "errors": [],
        "machine": definition.to_dict()
    }

@router.post("/import/json", tags=["Import"])
def import_json(
    file: UploadFile = File(...)
):

    content = read_uploaded_file(
        file,
        expected_extension=".json"
    )

    definition = JSONParser.loads(content)

    SimulationService.validate_limits(definition)

    return {
        "format": "json",
        "machine": definition.to_dict()
    }

@router.post("/import/jflap", tags=["Import"])
def import_jflap(
    file: UploadFile = File(...),
    input_alphabet: str = Form(...),
    test_words: str = Form("[]")
):

    content = read_uploaded_file(
        file,
        expected_extension=".jff"
    )

    alphabet = parse_form_list(
        input_alphabet,
        "input_alphabet"
    )

    words = parse_form_list(
        test_words,
        "test_words"
    )

    definition = JFLAPParser.loads(
        content,
        input_alphabet=alphabet,
        test_words=words
    )

    SimulationService.validate_limits(definition)

    return {
        "format": "jflap",
        "machine": definition.to_dict()
    }

@router.post("/simulate", tags=["Simulation"])
def simulate(request: SimulationRequest):

    return SimulationService.simulate(request)

@router.post("/simulate/batch", tags=["Simulation"])
def simulate_batch(
    request: BatchSimulationRequest
):

    return SimulationService.simulate_batch(request)