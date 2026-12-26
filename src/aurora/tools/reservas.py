from google.adk.tools.tool_context import ToolContext

from aurora.repositories import condominio, reservas
from aurora.tools.sessao import apartamento_da_sessao, erro, normalizar_data

DATA_INVALIDA = "Data inválida: use o formato AAAA-MM-DD."
OCUPADA = {"status": "indisponivel", "motivo": "A área já está reservada nessa data."}


def _validar(area: str, data: str) -> tuple[dict | None, str | None, dict | None]:
    dados = condominio.areas().get(area)
    if dados is None:
        return None, None, erro(f"Área desconhecida. Use: {', '.join(condominio.areas())}.")
    dia = normalizar_data(data)
    if dia is None:
        return None, None, erro(DATA_INVALIDA)
    return dados, dia, None


def listar_reservas(tool_context: ToolContext) -> dict:
    """Lista as reservas ativas do apartamento do morador desta conversa."""
    return {"reservas": reservas.listar(apartamento_da_sessao(tool_context))}


def consultar_disponibilidade(area: str, data: str) -> dict:
    """Informa se uma área está livre numa data.

    Args:
        area: id da área comum.
        data: data no formato AAAA-MM-DD.
    """
    _, dia, falha = _validar(area, data)
    if falha:
        return falha
    return {"area": area, "data": dia, "disponivel": not reservas.ocupada(area, dia)}


def reservar_area(area: str, data: str, tool_context: ToolContext) -> dict:
    """Reserva uma área comum para o apartamento do morador desta conversa.

    Áreas com taxa só são gravadas depois que o morador confirma pelo sistema.

    Args:
        area: id da área comum.
        data: data no formato AAAA-MM-DD.
    """
    dados, dia, falha = _validar(area, data)
    if falha:
        return falha
    if dados["taxa"] > 0:
        confirmacao = tool_context.tool_confirmation
        if confirmacao is None:
            if reservas.ocupada(area, dia):
                return OCUPADA
            tool_context.request_confirmation(
                hint=f"Reservar {dados['nome']} em {dia} gera cobrança de R$ {dados['taxa']:.2f}.",
                payload={"area": area, "data": dia, "taxa": dados["taxa"]},
            )
            tool_context.actions.skip_summarization = True
            return {"status": "aguardando_confirmacao"}
        if not confirmacao.confirmed:
            return {"status": "nao_confirmada", "motivo": "O morador negou. Nada foi reservado."}
    codigo = reservas.criar(apartamento_da_sessao(tool_context), area, dia)
    if codigo is None:
        return OCUPADA
    return {"status": "reservada", "codigo": codigo, "area": area, "data": dia}


def cancelar_reserva(area: str, data: str, tool_context: ToolContext) -> dict:
    """Cancela uma reserva do apartamento do morador desta conversa.

    Args:
        area: id da área comum.
        data: data da reserva no formato AAAA-MM-DD.
    """
    _, dia, falha = _validar(area, data)
    if falha:
        return falha
    codigo = reservas.cancelar(apartamento_da_sessao(tool_context), area, dia)
    if codigo is None:
        return erro("O seu apartamento não tem reserva ativa dessa área nessa data.")
    return {"status": "cancelada", "codigo": codigo, "area": area, "data": dia}
