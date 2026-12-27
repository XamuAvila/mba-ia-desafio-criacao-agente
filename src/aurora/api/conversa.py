import asyncio
from collections import defaultdict

from google.adk.events.event import Event
from google.adk.flows.llm_flows.functions import REQUEST_CONFIRMATION_FUNCTION_CALL_NAME
from google.adk.models.base_llm import BaseLlm
from google.adk.runners import Runner
from google.adk.sessions.session import Session
from google.adk.sessions.sqlite_session_service import SqliteSessionService
from google.genai import types
from google.genai.errors import APIError

from aurora.agents.assistente import NOME_DO_APP, criar_app_adk
from aurora.config import pasta_var

USUARIO = "morador"
SEM_MODELO = (
    "Resposta registrada. O assistente está indisponível agora; tente de novo em instantes."
)


def pendentes(eventos: list[Event]) -> list[dict]:
    """Confirmações pedidas pelo ADK que ainda não receberam resposta nesta sessão."""
    respondidas = {
        resposta.id
        for evento in eventos
        if evento.author == "user"
        for resposta in evento.get_function_responses()
    }
    return [
        {
            "id": chamada.id,
            "acao": chamada.args["originalFunctionCall"]["name"],
            "detalhes": chamada.args["toolConfirmation"]["payload"],
        }
        for evento in eventos
        for chamada in evento.get_function_calls()
        if chamada.name == REQUEST_CONFIRMATION_FUNCTION_CALL_NAME and chamada.id not in respondidas
    ]


class Conversa:
    def __init__(self, modelo: BaseLlm | None = None) -> None:
        self.sessoes = SqliteSessionService(str(pasta_var() / "sessoes.db"))
        self.runner = Runner(app=criar_app_adk(modelo), session_service=self.sessoes)
        # Uma execução por vez em cada sessão; sessões diferentes correm em paralelo.
        self._travas: defaultdict[str, asyncio.Lock] = defaultdict(asyncio.Lock)

    async def criar(self, apartamento: str) -> str:
        sessao = await self.sessoes.create_session(
            app_name=NOME_DO_APP, user_id=USUARIO, state={"apartamento": apartamento}
        )
        return sessao.id

    async def obter(self, session_id: str) -> Session | None:
        return await self.sessoes.get_session(
            app_name=NOME_DO_APP, user_id=USUARIO, session_id=session_id
        )

    async def enviar(self, session_id: str, texto: str) -> dict:
        async with self._travas[session_id]:
            return await self._executar(session_id, types.Part(text=texto))

    async def confirmar(self, session_id: str, id_: str, confirmado: bool) -> dict | None:
        """None quando não há confirmação pendente com esse id nesta sessão."""
        async with self._travas[session_id]:
            sessao = await self.obter(session_id)
            if id_ not in {pendente["id"] for pendente in pendentes(sessao.events)}:
                return None
            resposta = types.FunctionResponse(
                id=id_,
                name=REQUEST_CONFIRMATION_FUNCTION_CALL_NAME,
                response={"confirmed": confirmado},
            )
            try:
                return await self._executar(session_id, types.Part(function_response=resposta))
            except APIError:
                # A tool roda antes da resposta do modelo: se já rodou, o resultado está gravado.
                atual = await self.obter(session_id)
                novos = atual.events[len(sessao.events) :]
                if not any(e.author != "user" and e.get_function_responses() for e in novos):
                    raise
                return {
                    "resposta": SEM_MODELO,
                    "confirmacoes_pendentes": pendentes(atual.events),
                }

    async def _executar(self, session_id: str, parte: types.Part) -> dict:
        textos = []
        async for evento in self.runner.run_async(
            user_id=USUARIO,
            session_id=session_id,
            new_message=types.Content(role="user", parts=[parte]),
        ):
            if evento.content and not evento.partial:
                textos += [p.text for p in evento.content.parts or [] if p.text and not p.thought]
        sessao = await self.obter(session_id)
        return {"resposta": "\n".join(textos), "confirmacoes_pendentes": pendentes(sessao.events)}
