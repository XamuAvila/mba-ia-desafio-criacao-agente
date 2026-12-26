import json

import pytest
from fastapi.testclient import TestClient

from aurora.api.app import criar_api
from aurora.repositories import banco
from aurora.repositories.regulamento import capitulos
from tests.modelo_falso import ModeloFalso


@pytest.fixture(autouse=True)
def banco_temporario(tmp_path, monkeypatch):
    monkeypatch.setenv("AURORA_VAR", str(tmp_path))
    banco.inicializar()


@pytest.fixture
def modelo():
    return ModeloFalso()


@pytest.fixture
def api(modelo):
    with TestClient(criar_api(modelo)) as cliente:
        yield cliente


class Sessao:
    def __init__(self, api: TestClient, apartamento: str = "101", id_: str | None = None):
        self.api = api
        if id_ is None:
            criada = api.post("/sessoes", json={"apartamento": apartamento})
            assert criada.status_code == 201, criada.text
            id_ = criada.json()["session_id"]
        self.id = id_
        self.respostas: list[str] = []

    def _corpo(self, resposta):
        assert resposta.status_code == 200, resposta.text
        corpo = resposta.json()
        assert set(corpo) == {"resposta", "confirmacoes_pendentes"}
        self.respostas.append(corpo["resposta"])
        return corpo

    def enviar(self, texto: str) -> dict:
        return self._corpo(self.api.post(f"/sessoes/{self.id}/mensagens", json={"texto": texto}))

    def responder(self, id_: str, confirmado: bool):
        corpo = {"id": id_, "confirmado": confirmado}
        return self.api.post(f"/sessoes/{self.id}/confirmacoes", json=corpo)

    def confirmar(self, id_: str, confirmado: bool = True) -> dict:
        return self._corpo(self.responder(id_, confirmado))

    def eventos(self) -> list[dict]:
        resposta = self.api.get(f"/sessoes/{self.id}/eventos")
        assert resposta.status_code == 200
        return resposta.json()

    def eventos_em_texto(self) -> str:
        return json.dumps(self.eventos(), ensure_ascii=False)


def reservas(api, apartamento):
    return api.get(f"/apartamentos/{apartamento}/reservas").json()


def visitantes(api, apartamento):
    return api.get(f"/apartamentos/{apartamento}/visitantes").json()


def trechos_de_outros_capitulos(texto: str, permitidos: set[int]) -> list[str]:
    """Linhas do regulamento, fora dos capítulos permitidos, que aparecem em `texto`."""
    return [
        linha
        for numero, (_, capitulo) in enumerate(capitulos(), start=1)
        if numero not in permitidos
        for linha in capitulo.splitlines()
        if len(linha) > 40 and linha in texto
    ]
