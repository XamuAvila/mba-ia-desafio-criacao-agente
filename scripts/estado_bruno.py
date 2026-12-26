"""Lê do relatório da primeira metade o que a segunda precisa: a sessão S1 e o total de eventos."""

import json
import sys
from pathlib import Path

relatorio = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
corpos = {
    resultado["name"].split()[0]: resultado["response"]["data"]
    for iteracao in relatorio
    for resultado in iteracao["results"]
}
print(f"--env-var s1={corpos['02']['session_id']} --env-var eventos_s1={len(corpos['12b'])}")
