from google.adk.tools.tool_context import ToolContext

from aurora.repositories import visitantes
from aurora.tools.sessao import apartamento_da_sessao, erro, normalizar_data


def listar_visitantes(tool_context: ToolContext) -> dict:
    """Lista os visitantes autorizados pelo apartamento do morador desta conversa."""
    return {"visitantes": visitantes.listar(apartamento_da_sessao(tool_context))}


def autorizar_visitante(nome: str, data: str, tool_context: ToolContext) -> dict:
    """Autoriza a entrada de um visitante para o apartamento do morador desta conversa.

    Só é gravado depois que o morador confirma pelo sistema.

    Args:
        nome: nome do visitante.
        data: data da visita no formato AAAA-MM-DD.
    """
    nome = nome.strip()
    dia = normalizar_data(data)
    if not nome or dia is None:
        return erro("Informe o nome do visitante e a data no formato AAAA-MM-DD.")
    confirmacao = tool_context.tool_confirmation
    if confirmacao is None:
        tool_context.request_confirmation(
            hint=f"Liberar a entrada de {nome} em {dia}.",
            payload={"nome": nome, "data": dia},
        )
        tool_context.actions.skip_summarization = True
        return {"status": "aguardando_confirmacao"}
    if not confirmacao.confirmed:
        return {"status": "nao_confirmada", "motivo": "O morador negou. Nada foi autorizado."}
    visitantes.autorizar(apartamento_da_sessao(tool_context), nome, dia)
    return {"status": "autorizado", "nome": nome, "data": dia}
