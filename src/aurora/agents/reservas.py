from google.adk.agents import LlmAgent
from google.adk.models.base_llm import BaseLlm
from google.adk.tools.agent_tool import AgentTool

from aurora.agents.comum import CONDUTA
from aurora.repositories import condominio
from aurora.tools import reservas


def criar_reservas(modelo: BaseLlm, consulta_regulamento: AgentTool) -> LlmAgent:
    areas = "\n".join(
        f"- {area['id']}: {area['nome']}, taxa R$ {area['taxa']:.2f}"
        for area in condominio.areas().values()
    )
    return LlmAgent(
        name="reservas",
        model=modelo,
        description="Reserva, cancela e lista reservas das áreas comuns e vê datas livres.",
        instruction=(
            f"Você cuida das reservas das áreas comuns.\n{CONDUTA}\n"
            "Nunca diga de quem é uma reserva de data ocupada. Para visitantes, transfira para "
            f"o agente visitantes.\nÁreas:\n{areas}"
        ),
        tools=[
            reservas.listar_reservas,
            reservas.consultar_disponibilidade,
            reservas.reservar_area,
            reservas.cancelar_reserva,
            consulta_regulamento,
        ],
    )
