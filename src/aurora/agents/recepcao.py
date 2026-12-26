from google.adk.agents import LlmAgent
from google.adk.models.base_llm import BaseLlm
from google.adk.tools.base_tool import BaseTool

from aurora.agents.comum import CONDUTA


def criar_recepcao(
    modelo: BaseLlm, especialistas: list[LlmAgent], consulta_regulamento: BaseTool
) -> LlmAgent:
    return LlmAgent(
        name="recepcao",
        model=modelo,
        description="Agente principal: recebe o morador e encaminha ao especialista.",
        instruction=(
            f"Você é o assistente do Residencial Aurora e distribui o trabalho.\n{CONDUTA}\n"
            "Transfira para o agente reservas (reservar, cancelar, listar, datas livres) ou "
            "visitantes (autorizar e listar entradas)."
        ),
        sub_agents=especialistas,
        tools=[consulta_regulamento],
    )
