from google.adk.tools.tool_context import ToolContext

from aurora.repositories.regulamento import capitulos


def ler_capitulo(numero: int, tool_context: ToolContext) -> dict:
    """Devolve o texto de um único capítulo do regulamento interno.

    Args:
        numero: número do capítulo, conforme o índice das suas instruções.
    """
    chave = f"temp:capitulo_lido:{tool_context.invocation_id}"
    if tool_context.state.get(chave):
        return {"status": "erro", "motivo": "Só um capítulo por consulta. Responda com o que leu."}
    if not 1 <= numero <= len(capitulos()):
        return {"status": "erro", "motivo": f"Capítulos vão de 1 a {len(capitulos())}."}
    tool_context.state[chave] = True
    return {"capitulo": capitulos()[numero - 1][1]}
