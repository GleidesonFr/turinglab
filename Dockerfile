
FROM python:3.12-slim

# Configurações do Python
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONUTF8=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=8001

WORKDIR /app

# Instalação das dependências
COPY backend/requirements.txt ./backend/requirements.txt

RUN pip install --no-cache-dir \
    -r backend/requirements.txt

# Código da aplicação
COPY backend/ ./backend/
COPY frontend/ ./frontend/
COPY examples/ ./examples/

# Usuário não privilegiado
RUN groupadd --system appgroup && \
    useradd --system --gid appgroup \
    --no-create-home appuser

USER appuser

EXPOSE 8001

HEALTHCHECK --interval=30s --timeout=5s \
    --start-period=15s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.environ.get('PORT', '8001') + '/health', timeout=3)"

# Inicialização da aplicação
CMD ["sh", "-c", "exec python -m uvicorn backend.app.main:app --host 0.0.0.0 --port ${PORT:-8001}"]