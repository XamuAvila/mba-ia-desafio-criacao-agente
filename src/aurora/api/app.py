from fastapi import FastAPI, HTTPException
from google.adk.models.base_llm import BaseLlm
from pydantic import BaseModel, StrictBool

from aurora.api.conversa import Conversa
from aurora.repositories import banco, condominio, reservas, visitantes


class NovaSessao(BaseModel):
    apartamento: str


class Mensagem(BaseModel):
    texto: str


class Confirmacao(BaseModel):
    id: str
    confirmado: StrictBool


def criar_api(modelo: BaseLlm | None = None) -> FastAPI:
    """`modelo` só é informado pelos testes; em produção é o Gemini do ambiente."""
    banco.inicializar()
    conversa = Conversa(modelo)
    api = FastAPI(title="Assistente do Residencial Aurora")

    async def exigir_sessao(session_id: str):
        sessao = await conversa.obter(session_id)
        if sessao is None:
            raise HTTPException(404, "sessão não encontrada")
        return sessao

    @api.post("/sessoes", status_code=201)
    async def criar_sessao(corpo: NovaSessao) -> dict:
        if corpo.apartamento not in condominio.apartamentos():
            raise HTTPException(404, "apartamento não encontrado")
        return {"session_id": await conversa.criar(corpo.apartamento)}

    @api.post("/sessoes/{session_id}/mensagens")
    async def enviar_mensagem(session_id: str, corpo: Mensagem) -> dict:
        await exigir_sessao(session_id)
        return await conversa.enviar(session_id, corpo.texto)

    @api.post("/sessoes/{session_id}/confirmacoes")
    async def responder_confirmacao(session_id: str, corpo: Confirmacao) -> dict:
        await exigir_sessao(session_id)
        resultado = await conversa.confirmar(session_id, corpo.id, corpo.confirmado)
        if resultado is None:
            raise HTTPException(409, "não há confirmação pendente com esse id nesta sessão")
        return resultado

    @api.get("/sessoes/{session_id}/eventos")
    async def listar_eventos(session_id: str) -> list[dict]:
        sessao = await exigir_sessao(session_id)
        return [e.model_dump(mode="json", by_alias=True, exclude_none=True) for e in sessao.events]

    @api.get("/apartamentos/{apartamento}/reservas")
    def reservas_do_apartamento(apartamento: str) -> list[dict]:
        return reservas.listar(apartamento)

    @api.get("/apartamentos/{apartamento}/visitantes")
    def visitantes_do_apartamento(apartamento: str) -> list[dict]:
        return visitantes.listar(apartamento)

    return api
