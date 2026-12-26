# ADR-002: Verificações determinísticas

Status: aceito

## Contexto

Várias regras do enunciado podem ser conferidas por máquina, sem chamar o Gemini e sem
depender de revisão humana.

## Decisão

Um comando roda tudo: `scripts/check.sh`.

| Regra | Ferramenta |
| --- | --- |
| Estilo, erros comuns, imports relativos | Ruff |
| Proibido `InMemorySessionService`/`InMemoryRunner` (persistência) | Ruff `banned-api` |
| Camadas; agente principal não importa o regulamento; só repositórios usam `sqlite3` | import-linter |
| As cinco garantias, inclusive com o modelo se comportando mal | pytest com o dublê `tests/modelo_falso.py` |
| Nenhuma declaração de tool tem parâmetro de apartamento | pytest |
| Histórico enviado ao modelo bem formado (chamada seguida da resposta) | asserção no dublê |
| ADK com versão exata; `dados/` intacto; sem chave; trechos do README existem | `tests/test_entrega.py` |
| Contrato HTTP e passos 1 a 14, com Ctrl+C real | Bruno (`scripts/fluxo_avaliador.sh`) |

O dublê substitui só o modelo: Runner, serviço de sessão, tools, confirmação e banco são os de
produção. Ele existe apenas em `tests/`.

## Fora do check

A qualidade das escolhas do Gemini (transferir para o especialista certo, escolher o capítulo)
só se avalia com chave: `scripts/fluxo_avaliador.sh` sem o argumento `falso`.

Biome, ESLint, tsc e knip não se aplicam: o projeto é só Python.
