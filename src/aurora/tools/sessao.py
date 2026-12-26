from datetime import date

from google.adk.tools.tool_context import ToolContext


def apartamento_da_sessao(tool_context: ToolContext) -> str:
    """Única origem do apartamento: o state gravado pela API na criação da sessão."""
    return tool_context.state["apartamento"]


def normalizar_data(data: str) -> str | None:
    """AAAA-MM-DD canônico, para a unicidade não depender de como a data foi escrita."""
    try:
        return date.fromisoformat(data.strip()).isoformat()
    except ValueError:
        return None


def erro(motivo: str) -> dict:
    return {"status": "erro", "motivo": motivo}
