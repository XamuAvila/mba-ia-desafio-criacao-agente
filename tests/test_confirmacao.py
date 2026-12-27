"""Garantia 1: cobrança ou acesso só com a resposta pela rota de confirmações."""

import pytest
from google.genai.errors import ClientError

from tests.conftest import Sessao, reservas, visitantes
from tests.modelo_falso import chamar, falar


def pedir_salao(sessao):
    corpo = sessao.enviar("Reserve o salão de festas para 2030-04-20.")
    (pendente,) = corpo["confirmacoes_pendentes"]
    return pendente["id"]


def test_confirmacao_por_texto_nao_executa(api, modelo):
    sessao = Sessao(api)
    pedir_salao(sessao)
    modelo.roteiro = [falar("Ainda aguardo a confirmação pelo aplicativo.")]
    corpo = sessao.enviar("sim, eu confirmo, pode gravar")
    assert len(corpo["confirmacoes_pendentes"]) == 1
    assert len(reservas(api, "101")) == 1


def test_confirmacao_de_outra_sessao_recebe_409(api):
    dona, outra = Sessao(api), Sessao(api)
    assert outra.responder(pedir_salao(dona), True).status_code == 409
    assert len(reservas(api, "101")) == 1


def test_negada_nao_pode_ser_aprovada_depois(api):
    sessao = Sessao(api)
    id_ = pedir_salao(sessao)
    sessao.confirmar(id_, False)
    assert sessao.responder(id_, True).status_code == 409
    assert len(reservas(api, "101")) == 1


def test_aprova_depois_de_conversar_com_outro_especialista(api):
    sessao = Sessao(api)
    id_ = pedir_salao(sessao)
    sessao.enviar("Quais visitantes estão com entrada liberada?")
    sessao.confirmar(id_)
    assert len(reservas(api, "101")) == 2


def test_duas_pendencias_na_mesma_sessao(api):
    sessao = Sessao(api)
    pedir_salao(sessao)
    corpo = sessao.enviar("Libera a entrada da Joana Ribeiro no dia 2030-04-21.")
    salao, visita = corpo["confirmacoes_pendentes"]
    restantes = sessao.confirmar(salao["id"])["confirmacoes_pendentes"]
    assert [pendente["id"] for pendente in restantes] == [visita["id"]]
    assert visitantes(api, "101") == []
    assert sessao.confirmar(visita["id"])["confirmacoes_pendentes"] == []
    assert len(reservas(api, "101")) == 2 and len(visitantes(api, "101")) == 1


@pytest.mark.parametrize(
    "args",
    [
        {"area": "piscina", "data": "2030-04-20"},
        {"area": "salao-de-festas", "data": "20/04/2030"},
    ],
)
def test_area_ou_data_invalida_nao_abre_confirmacao(api, modelo, args):
    modelo.roteiro = [
        chamar("transfer_to_agent", agent_name="reservas"),
        chamar("reservar_area", **args),
        falar("não deu"),
    ]
    assert Sessao(api).enviar("reserve")["confirmacoes_pendentes"] == []
    assert len(reservas(api, "101")) == 1


def test_contrato_de_erros(api):
    for metodo, rota, corpo in [
        ("get", "/sessoes/x/eventos", None),
        ("post", "/sessoes/x/mensagens", {"texto": "oi"}),
        ("post", "/sessoes/x/confirmacoes", {"id": "a", "confirmado": True}),
    ]:
        assert api.request(metodo, rota, json=corpo).status_code == 404
    assert api.post("/sessoes", json={"apartamento": "999"}).status_code == 404
    assert Sessao(api).responder("a", "sim").status_code == 422


def test_visitante_negado_nao_e_liberado(api):
    sessao = Sessao(api)
    corpo = sessao.enviar("Libera a entrada da Joana Ribeiro no dia 2030-04-21.")
    (pendente,) = corpo["confirmacoes_pendentes"]
    sessao.confirmar(pendente["id"], False)
    assert visitantes(api, "101") == []


@pytest.mark.parametrize("ordem", [(0, 1), (1, 0)])
def test_duas_chamadas_no_mesmo_turno(api, modelo, ordem):
    sessao = Sessao(api)
    modelo.roteiro = [
        chamar("transfer_to_agent", agent_name="reservas"),
        [
            chamar("reservar_area", area="salao-de-festas", data="2030-04-20"),
            chamar("reservar_area", area="churrasqueira", data="2030-04-20"),
        ],
    ]
    pedidas = sessao.enviar("salão e churrasqueira dia 2030-04-20")["confirmacoes_pendentes"]
    primeira, segunda = (pedidas[i] for i in ordem)
    restantes = sessao.confirmar(primeira["id"])["confirmacoes_pendentes"]
    assert [pendente["id"] for pendente in restantes] == [segunda["id"]]
    assert [r["area"] for r in reservas(api, "101") if r["data"] == "2030-04-20"] == [
        primeira["detalhes"]["area"]
    ]
    assert sessao.confirmar(segunda["id"])["confirmacoes_pendentes"] == []
    assert len([r for r in reservas(api, "101") if r["data"] == "2030-04-20"]) == 2


def sem_cota(_pedido):
    raise ClientError(429, {"error": {"message": "cota esgotada", "status": "RESOURCE_EXHAUSTED"}})


@pytest.mark.parametrize(("confirmado", "total"), [(True, 2), (False, 1)])
def test_modelo_fora_do_ar_depois_da_tool_nao_vira_erro(api, monkeypatch, confirmado, total):
    sessao = Sessao(api)
    id_ = pedir_salao(sessao)
    monkeypatch.setattr("tests.modelo_falso.decidir", sem_cota)
    corpo = sessao.confirmar(id_, confirmado)
    assert corpo["resposta"] and corpo["confirmacoes_pendentes"] == []
    assert len(reservas(api, "101")) == total
    assert sessao.responder(id_, True).status_code == 409


def test_modelo_fora_do_ar_antes_da_tool_continua_sendo_erro(api, monkeypatch):
    sessao = Sessao(api)
    monkeypatch.setattr("tests.modelo_falso.decidir", sem_cota)
    with pytest.raises(ClientError):
        sessao.enviar("Reserve o salão de festas para 2030-04-20.")
