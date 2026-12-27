# Assistente do Residencial Aurora

API do assistente dos moradores: reserva de áreas comuns, autorização de visitantes e dúvidas
sobre o regulamento, construída com Google ADK 2.17.1 e FastAPI. O modelo conduz a conversa; o
código decide o que é permitido.

## Arquitetura

```
cliente HTTP
    │
  api/            rotas do contrato, Runner e SqliteSessionService
    │
  recepcao        agente principal
    ├── reservas       (sub-agente, transferência)
    ├── visitantes     (sub-agente, transferência)
    └── regulamento    (tool-agente, sessão isolada; disponível aos três acima)
    │
  tools/          validação e regras
    │
  repositories/   SQLite (var/condominio.db) e dados/
```

| Agente | Responsabilidade | Como é acionado | Por quê |
| --- | --- | --- | --- |
| `recepcao` | Recebe o morador e encaminha | É o agente raiz do `App` | Um ponto de entrada sem tools de escrita |
| `reservas` | Listar, ver data livre, reservar, cancelar | `transfer_to_agent` | O Runner devolve a resposta de uma confirmação ao agente que a pediu, inclusive após reinício |
| `visitantes` | Listar e autorizar visitantes | `transfer_to_agent` | Mesmo motivo; liberar acesso tem regra própria |
| `regulamento` | Responder dúvidas sobre o regulamento | `AgentTool`, chamada por qualquer um dos três | Roda numa sessão descartável: o texto do capítulo não entra no histórico do morador nem é reenviado nas mensagens seguintes |

Os especialistas de escrita são sub-agentes, e não `AgentTool`, porque um `AgentTool` descarta a
própria sessão e não consegue retomar uma confirmação. O do regulamento é `AgentTool` justamente
por isso: o descarte é o que se quer.

O modelo é o mesmo para os quatro, definido por `AURORA_MODELO` (padrão `gemini-3.8-flash`).

## Garantias

### 1. Cobrança ou acesso só com confirmação

A tool pede a confirmação ao ADK e só grava quando ela volta aprovada:

<!-- trecho: src/aurora/tools/reservas.py -->
```python
        if not confirmacao.confirmed:
            return {"status": "nao_confirmada", "motivo": "O morador negou. Nada foi reservado."}
    codigo = reservas.criar(apartamento_da_sessao(tool_context), area, dia)
```

<!-- trecho: src/aurora/tools/visitantes.py -->
```python
    confirmacao = tool_context.tool_confirmation
    if confirmacao is None:
```

A resposta só entra pela rota de confirmações, e só para um id ainda sem resposta na sessão:

<!-- trecho: src/aurora/api/conversa.py -->
```python
            if id_ not in {pendente["id"] for pendente in pendentes(sessao.events)}:
                return None
```

Não depende do modelo: `tool_confirmation` é preenchido pelo ADK a partir de uma
`FunctionResponse`, que só a API cria. A rota de mensagens monta apenas partes de texto, então
"já estou confirmando" continua sendo texto. Id desconhecido, já respondido ou de outra sessão
recebe 409.

Se o Gemini falhar depois de a tool executar (cota esgotada, por exemplo), a rota ainda responde
200, com um aviso no lugar do texto do modelo, porque a ação já está gravada.

### 2. Cada sessão pertence a um apartamento

A API grava o apartamento no state na criação da sessão, e as tools só leem de lá:

<!-- trecho: src/aurora/tools/sessao.py -->
```python
    return tool_context.state["apartamento"]
```

<!-- trecho: src/aurora/tools/reservas.py -->
```python
    codigo = reservas.cancelar(apartamento_da_sessao(tool_context), area, dia)
```

Não depende do modelo: nenhuma tool tem parâmetro de apartamento, e um argumento inventado é
descartado pelo ADK. Toda consulta filtra pelo apartamento da sessão; ver se uma data está livre
devolve só sim ou não.

### 3. Nada se perde no reinício

Conversas ficam no serviço de sessão do ADK em SQLite; reservas e visitantes, em outro arquivo
SQLite. Os dados iniciais só são carregados quando o banco ainda não existe.

<!-- trecho: src/aurora/api/conversa.py -->
```python
        self.sessoes = SqliteSessionService(str(pasta_var() / "sessoes.db"))
```

<!-- trecho: src/aurora/repositories/banco.py -->
```python
        if not existe:
            _semear(conexao)
```

Não depende do modelo: a persistência é do Runner e do banco. O Ruff proíbe os serviços em
memória.

### 4. O regulamento é consultado, não carregado

O especialista é acionado como tool, numa sessão à parte:

<!-- trecho: src/aurora/agents/regulamento.py -->
```python
    return AgentTool(agent=especialista)
```

E a tool entrega um capítulo por consulta:

<!-- trecho: src/aurora/tools/regulamento.py -->
```python
    chave = f"temp:capitulo_lido:{tool_context.invocation_id}"
    if tool_context.state.get(chave):
```

Não depende do modelo: o texto dos capítulos não está nas instruções de nenhum agente (só o
índice de títulos, no especialista), o retorno da tool fica na sessão descartável e, mesmo que o
modelo peça um segundo capítulo, o código recusa. O que o modelo decide é qual capítulo ler; a
conversa do morador recebe só a resposta.

### 5. Dois moradores, uma reserva

O banco recusa a segunda reserva ativa no instante do `INSERT`:

<!-- trecho: src/aurora/repositories/banco.py -->
```python
    """CREATE UNIQUE INDEX IF NOT EXISTS uma_reserva_ativa_por_area_e_data
        ON reservas (area, data) WHERE ativa = 1""",
```

<!-- trecho: src/aurora/repositories/reservas.py -->
```python
    except sqlite3.IntegrityError:
        return None
```

Não depende do modelo nem de conferência prévia: quem perde recebe "data ocupada" numa resposta
normal (200). Reserva cancelada mantém a linha, e o código continua único.

## Como rodar

Pré-requisitos: [uv](https://docs.astral.sh/uv/) (ele baixa o Python 3.12+) e uma chave do
[Google AI Studio](https://aistudio.google.com/apikey).

```bash
cp .env.example .env      # preencha GOOGLE_API_KEY
uv sync
uv run python -m aurora.restaurar
uv run uvicorn aurora.api.app:criar_api --factory --port 8000 --env-file .env
```

A API responde em `http://localhost:8000`. Não há serviço externo para subir.

| Variável | Para que serve |
| --- | --- |
| `GOOGLE_API_KEY` | chave do Google AI Studio (obrigatória) |
| `AURORA_MODELO` | modelo Gemini dos agentes; vazio usa `gemini-3.8-flash` |

Para economizar a cota diária, dá para desenvolver com um modelo e validar com outro, por
exemplo `AURORA_MODELO=gemini-3.5-flash-lite`.

Restaurar reservas e visitantes ao estado de `dados/` (as sessões são mantidas):

```bash
uv run python -m aurora.restaurar
```

### Verificações

```bash
scripts/check.sh                  # lint, contratos, testes e fluxo com dublê (sem chave)
scripts/fluxo_avaliador.sh        # passos 1 a 14 com o Gemini, usando o .env
```

O fluxo usa a [CLI do Bruno](https://docs.usebruno.com/bru-cli/overview) e o `tmux`, para
reiniciar a API com Ctrl+C. Se a porta 8000 estiver ocupada: `PORTA=8765 scripts/check.sh`.
