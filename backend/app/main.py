
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles

from backend.app.api.routes import router
from backend.app.api.middleware import RequestSizeLimitMiddleware

from backend.app.core.exceptions import (
    TuringMachineError,
    MachineValidationError
)


app = FastAPI(
    title="Turing Machine Simulator",
    description="Simulador de Máquina de Turing Determinística.",
    version="0.1.0"
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIR = PROJECT_ROOT / "frontend"


app.add_middleware(RequestSizeLimitMiddleware)

app.include_router(router)


app.mount(
    "/static",
    StaticFiles(directory=FRONTEND_DIR),
    name="static"
)


@app.exception_handler(MachineValidationError)
async def machine_validation_handler(
    request: Request,
    exc: MachineValidationError
):
    return JSONResponse(
        status_code=422,
        content={
            "valid": False,
            "type": "machine_validation_error",
            "errors": list(exc.errors)
        }
    )


@app.exception_handler(TuringMachineError)
async def machine_error_handler(
    request: Request,
    exc: TuringMachineError
):
    return JSONResponse(
        status_code=422,
        content={
            "valid": False,
            "type": "machine_parse_error",
            "errors": [str(exc)]
        }
    )


@app.get("/", include_in_schema=False)
def root():
    return FileResponse(
        FRONTEND_DIR / "index.html"
    )


@app.get("/api", tags=["System"])
def api_info():
    return {
        "message": "Turing Machine Simulator API",
        "version": "0.1.0"
    }


@app.get("/health", tags=["System"])
def health_check():
    return {
        "status": "ok"
    }
