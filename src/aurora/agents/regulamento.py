from google.adk.agents import LlmAgent
from google.adk.models.base_llm import BaseLlm
from google.adk.tools.agent_tool import AgentTool

from aurora.repositories.regulamento import capitulos
from aurora.tools.regulamento import ler_capitulo


def criar_consulta_ao_regulamento(modelo: BaseLlm) -> AgentTool:
    """Especialista acionado como tool: roda numa sessão própria e descartável.

    O texto do capítulo fica nessa sessão; para a conversa do morador volta só a resposta.
    """
    indice = "\n".join(f"{n}. {titulo}" for n, (titulo, _) in enumerate(capitulos(), start=1))
    especialista = LlmAgent(
        name="regulamento",
        model=modelo,
        description="Responde dúvidas sobre o regulamento interno. Envie a dúvida completa.",
        instruction=(
            "Você responde dúvidas sobre o regulamento interno do Residencial Aurora.\n"
            "Escolha no índice o capítulo do assunto, leia-o com ler_capitulo e responda em "
            "português, só com o que ele diz sobre a pergunta, citando horários e valores "
            "exatamente como estão. Se o capítulo não responder, diga que não encontrou.\n\n"
            f"Índice:\n{indice}"
        ),
        tools=[ler_capitulo],
    )
    return AgentTool(agent=especialista)
