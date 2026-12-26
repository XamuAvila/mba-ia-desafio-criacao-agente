from google.adk.apps import App
from google.adk.models.base_llm import BaseLlm
from google.adk.models.google_llm import Gemini
from google.genai import types

from aurora.agents.recepcao import criar_recepcao
from aurora.agents.regulamento import criar_consulta_ao_regulamento
from aurora.agents.reservas import criar_reservas
from aurora.agents.visitantes import criar_visitantes
from aurora.config import nome_do_modelo

NOME_DO_APP = "aurora"


def modelo_gemini() -> Gemini:
    # Repete em 429/5xx: a cota gratuita é por minuto.
    repeticao = types.HttpRetryOptions(attempts=5, initial_delay=2)
    return Gemini(model=nome_do_modelo(), retry_options=repeticao)


def criar_app_adk(modelo: BaseLlm | None = None) -> App:
    modelo = modelo or modelo_gemini()
    consulta = criar_consulta_ao_regulamento(modelo)
    especialistas = [criar_reservas(modelo, consulta), criar_visitantes(modelo, consulta)]
    return App(name=NOME_DO_APP, root_agent=criar_recepcao(modelo, especialistas, consulta))
