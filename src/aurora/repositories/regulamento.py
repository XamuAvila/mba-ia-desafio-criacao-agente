from functools import cache

from aurora.config import DADOS


@cache
def capitulos() -> tuple[tuple[str, str], ...]:
    """(título, texto completo) de cada capítulo de dados/regulamento.md, em ordem."""
    texto = (DADOS / "regulamento.md").read_text(encoding="utf-8")
    resultado = []
    for bloco in texto.split("\n## ")[1:]:
        titulo = bloco.split("\n", 1)[0].strip()
        resultado.append((titulo, f"## {bloco.strip()}"))
    return tuple(resultado)
