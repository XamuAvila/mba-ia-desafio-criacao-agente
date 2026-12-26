from aurora.repositories import banco
from aurora.repositories import reservas as repositorio


def test_codigo_de_reserva_cancelada_nao_volta():
    primeiro = repositorio.criar("101", "quadra", "2030-06-01")
    assert repositorio.cancelar("101", "quadra", "2030-06-01") == primeiro
    assert repositorio.criar("101", "quadra", "2030-06-01") not in (None, primeiro)


def test_nao_cancela_reserva_de_outro_apartamento():
    assert repositorio.cancelar("101", "salao-de-festas", "2030-03-16") is None
    assert [r["codigo"] for r in repositorio.listar("302")] == ["RSV-4821"]


def test_restaurar_volta_ao_estado_inicial():
    repositorio.criar("101", "quadra", "2030-06-01")
    repositorio.cancelar("302", "salao-de-festas", "2030-03-16")
    banco.restaurar()
    assert [r["codigo"] for r in repositorio.listar("101")] == ["RSV-1377"]
    assert [r["codigo"] for r in repositorio.listar("302")] == ["RSV-4821"]


def test_reiniciar_nao_recarrega_os_dados_iniciais():
    repositorio.cancelar("101", "quadra", "2030-03-09")
    banco.inicializar()
    assert repositorio.listar("101") == []
