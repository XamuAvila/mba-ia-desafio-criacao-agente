"""API com o dublê no lugar do Gemini, para rodar a coleção Bruno sem chave.

Uso: uv run uvicorn tests.servidor_falso:criar --factory --port 8000
"""

from fastapi import FastAPI

from aurora.api.app import criar_api
from tests.modelo_falso import ModeloFalso


def criar() -> FastAPI:
    return criar_api(ModeloFalso())
