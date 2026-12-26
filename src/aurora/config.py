import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
DADOS = RAIZ / "dados"
MODELO_PADRAO = "gemini-3.8-flash"


def pasta_var() -> Path:
    """Onde ficam os bancos (reservas/visitantes e sessões)."""
    return Path(os.getenv("AURORA_VAR") or RAIZ / "var")


def nome_do_modelo() -> str:
    return os.getenv("AURORA_MODELO") or MODELO_PADRAO
