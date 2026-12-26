from google.adk.agents import LlmAgent
from google.adk.models.base_llm import BaseLlm
from google.adk.tools.agent_tool import AgentTool

from aurora.agents.comum import CONDUTA
from aurora.tools import visitantes


def criar_visitantes(modelo: BaseLlm, consulta_regulamento: AgentTool) -> LlmAgent:
    return LlmAgent(
        name="visitantes",
        model=modelo,
        description="Autoriza a entrada de visitantes e lista as autorizações.",
        instruction=(
            f"Você cuida das autorizações de visitantes.\n{CONDUTA}\n"
            "Para reservas de áreas comuns, transfira para o agente reservas."
        ),
        tools=[visitantes.listar_visitantes, visitantes.autorizar_visitante, consulta_regulamento],
    )
