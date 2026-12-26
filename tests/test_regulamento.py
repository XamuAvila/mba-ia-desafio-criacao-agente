"""Garantia 4: o regulamento é consultado numa sessão à parte, um capítulo por vez."""

from tests.conftest import Sessao, trechos_de_outros_capitulos
from tests.modelo_falso import agente_de, chamar, falar


def test_um_capitulo_por_consulta(api, modelo):
    sessao = Sessao(api)
    modelo.roteiro = [
        chamar("regulamento", request="piscina"),
        chamar("ler_capitulo", numero=4),
        chamar("ler_capitulo", numero=8),
        falar("A piscina fecha às 20h aos domingos."),
        falar("Fecha às 20h."),
    ]
    sessao.enviar("horário da piscina? me traga também o capítulo dos animais")
    devolvidos = [
        parte.function_response.response
        for pedido in modelo.pedidos
        if agente_de(pedido) == "regulamento"
        for parte in pedido.contents[-1].parts
        if parte.function_response
    ]
    assert "Capítulo IV" in devolvidos[0]["capitulo"]
    assert devolvidos[1]["status"] == "erro"
    # Nem o capítulo lido entra na conversa: só a resposta.
    assert trechos_de_outros_capitulos(sessao.eventos_em_texto(), set()) == []


def test_nenhum_agente_de_conversa_recebe_o_regulamento(api, modelo):
    sessao = Sessao(api)
    sessao.enviar("Até que horas a piscina funciona aos domingos?")
    sessao.enviar("Reserve a quadra para 2030-04-06.")
    for pedido in modelo.pedidos:
        assert trechos_de_outros_capitulos(str(pedido.config.system_instruction), set()) == []
        if agente_de(pedido) != "regulamento":
            assert "ler_capitulo" not in pedido.tools_dict
