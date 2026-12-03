
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from backend.app.api.routes import router
from backend.app.api.middleware import (
    RequestSizeLimitMiddleware
)

from backend.app.core.exceptions import (
    TuringMachineError,
    MachineValidationError
)

app = FastAPI(
    title="Turing Machine Simulator",
    description=(
        "API REST para simulação de "
        "Máquinas de Turing Determinísticas."
    ),
    version="0.1.0"
)

app.add_middleware(
    RequestSizeLimitMiddleware
)

app.include_router(router)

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

@app.get("/", tags=["System"])
def root():

    return {
        "message": "Turing Machine Simulator API",
        "version": "0.1.0"
    }

@app.get("/health", tags=["System"])
def health_check():

    return {
        "status": "ok"
    }