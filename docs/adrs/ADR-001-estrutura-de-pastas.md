# ADR-001: Estrutura de pastas em camadas

Status: aceito

## Contexto

As regras do condomínio precisam valer independentemente do que o modelo decidir. Para isso
ficar visível e verificável, o código separa quem conversa de quem grava.

## Decisão

Pacote único em `src/aurora`, com dependências só para baixo:

| Camada | Conteúdo | Pode importar |
| --- | --- | --- |
| `api/` | rotas do contrato, execução do Runner, trava por sessão | agents, repositories, config |
| `agents/` | agente principal, especialistas, composição do `App` | tools, repositories, config |
| `tools/` | funções que o modelo chama; validação e regras | repositories, config |
| `repositories/` | SQLite, leitura de `dados/` | config |
| `config.py` | caminhos e variáveis de ambiente | nada |

`restaurar.py` é o comando de restauração. Testes em `tests/`, coleção Bruno em `bruno/`,
scripts de verificação em `scripts/`. Os bancos ficam em `var/`, fora do Git.

## Consequências

- O apartamento entra nas tools só pelo `ToolContext`; nenhuma camada acima o repassa.
- `agents/recepcao.py` recebe a consulta ao regulamento pronta, sem importar o módulo dela.
- O `import-linter` quebra o check se uma camada importar o que não deve (ADR-002).
