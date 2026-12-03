
from fastapi import FastAPI

app = FastAPI(
    title="Turing Machine Simulator",
    description="Simulador de Máquina de Turing Determinística",
    version="0.1.0"
)


@app.get("/")
def root():
    return {
        "message": "Turing Machine Simulator API",
        "version": "0.1.0"
    }


@app.get("/health")
def health_check():
    return {
        "status": "ok"
    }
