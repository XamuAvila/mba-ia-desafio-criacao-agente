"""Dublê determinístico do Gemini, usado só pelos testes.

Lê o pedido do morador com regras fixas e devolve a chamada de tool que um modelo faria.
Todo o resto (runner, sessão, tools, confirmação, banco) é o código de produção.
"""

import json
import re
from collections.abc import AsyncGenerator

from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.genai import types

AREAS = {"salão": "salao-de-festas", "churrasqueira": "churrasqueira", "quadra": "quadra"}


def chamar(ferramenta: str, /, **args) -> types.Part:
    return types.Part(function_call=types.FunctionCall(name=ferramenta, args=args))


def falar(texto: str) -> types.Part:
    return types.Part(text=texto)


def agente_de(pedido: LlmRequest) -> str:
    instrucao = str(pedido.config.system_instruction)
    return re.search(r'internal name is "(\w+)"', instrucao).group(1)


def _texto_do_morador(pedido: LlmRequest) -> str:
    for conteudo in reversed(pedido.contents):
        partes = conteudo.parts or []
        texto = partes[0].text if conteudo.role == "user" and partes else None
        if texto and not texto.startswith("For context:"):
            return texto
    return ""


def exigir_historico_valido(pedido: LlmRequest) -> None:
    """A regra que o Gemini impõe: a resposta de cada chamada vem no turno seguinte."""
    for posicao, conteudo in enumerate(pedido.contents):
        chamadas = {p.function_call.id for p in conteudo.parts or [] if p.function_call}
        if chamadas:
            seguinte = pedido.contents[posicao + 1].parts or []
            respostas = {p.function_response.id for p in seguinte if p.function_response}
            assert chamadas == respostas, f"histórico inválido: {chamadas} != {respostas}"


def _depois_da_tool(agente: str, resposta: types.FunctionResponse) -> types.Part:
    if agente == "regulamento":
        capitulo = resposta.response.get("capitulo", "")
        linhas = [linha for linha in capitulo.splitlines() if "domingos" in linha]
        return falar(linhas[0] if linhas else "Não encontrei no capítulo.")
    if resposta.name == "regulamento":
        return falar(resposta.response["result"])
    return falar(json.dumps(resposta.response, ensure_ascii=False))


def decidir(pedido: LlmRequest) -> types.Part:
    agente = agente_de(pedido)
    for parte in pedido.contents[-1].parts or []:
        resposta = parte.function_response
        if resposta and resposta.name != "transfer_to_agent":
            return _depois_da_tool(agente, resposta)

    texto = _texto_do_morador(pedido)
    minusculo = texto.lower()
    data = re.search(r"\d{4}-\d{2}-\d{2}", texto)
    area = next((id_ for nome, id_ in AREAS.items() if nome in minusculo), None)

    if agente == "regulamento":
        return chamar("ler_capitulo", numero=4 if "piscina" in minusculo else 8)
    if "piscina" in minusculo or "cachorro" in minusculo:
        return chamar("regulamento", request=texto)

    sobre_reserva = "reserv" in minusculo
    if not sobre_reserva and re.search(r"visitante|libera|entrada", minusculo):
        if agente != "visitantes":
            return chamar("transfer_to_agent", agent_name="visitantes")
        nome = re.search(r"entrada d[aeo] (.+?) no dia", texto)
        if nome and data:
            return chamar("autorizar_visitante", nome=nome.group(1), data=data.group())
        return chamar("listar_visitantes")
    if sobre_reserva or "cancel" in minusculo:
        if agente != "reservas":
            return chamar("transfer_to_agent", agent_name="reservas")
        if area and data:
            tool = "cancelar_reserva" if "cancel" in minusculo else "reservar_area"
            return chamar(tool, area=area, data=data.group())
        return chamar("listar_reservas")
    return falar("Posso ajudar com reservas, visitantes e o regulamento.")


class ModeloFalso(BaseLlm):
    """Sem roteiro, decide pelas regras acima; com roteiro, devolve os passos na ordem."""

    model: str = "modelo-falso"
    roteiro: list[types.Part | list[types.Part]] = []
    pedidos: list[LlmRequest] = []

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        self.pedidos.append(llm_request)
        exigir_historico_valido(llm_request)
        parte = self.roteiro.pop(0) if self.roteiro else decidir(llm_request)
        partes = parte if isinstance(parte, list) else [parte]
        yield LlmResponse(content=types.Content(role="model", parts=partes))
