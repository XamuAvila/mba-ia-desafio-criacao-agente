from aurora.repositories.banco import transacao


def listar(apartamento: str) -> list[dict]:
    with transacao() as conexao:
        linhas = conexao.execute(
            "SELECT nome, data FROM visitantes WHERE apartamento = ? ORDER BY data, nome",
            (apartamento,),
        )
        return [dict(linha) for linha in linhas]


def autorizar(apartamento: str, nome: str, data: str) -> None:
    with transacao() as conexao:
        conexao.execute(
            "INSERT INTO visitantes (apartamento, nome, data) VALUES (?, ?, ?)",
            (apartamento, nome, data),
        )
