from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from aurora.repositories import reservas as repositorio


def test_gravacoes_concorrentes_so_uma_vence():
    """Sem conferência prévia: quem decide é o índice único, no instante do INSERT."""
    largada = Barrier(16)

    def tentar(n):
        largada.wait()
        return repositorio.criar(str(n), "salao-de-festas", "2030-06-01")

    with ThreadPoolExecutor(16) as executor:
        codigos = list(executor.map(tentar, range(16)))
    assert len([codigo for codigo in codigos if codigo]) == 1
