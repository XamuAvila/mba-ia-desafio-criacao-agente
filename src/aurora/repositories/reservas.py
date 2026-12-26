import sqlite3
import uuid

from aurora.repositories.banco import transacao


def listar(apartamento: str) -> list[dict]:
    with transacao() as conexao:
        linhas = conexao.execute(
            "SELECT codigo, area, data FROM reservas "
            "WHERE apartamento = ? AND ativa = 1 ORDER BY data, area",
            (apartamento,),
        )
        return [dict(linha) for linha in linhas]


def ocupada(area: str, data: str) -> bool:
    with transacao() as conexao:
        consulta = "SELECT 1 FROM reservas WHERE area = ? AND data = ? AND ativa = 1"
        return conexao.execute(consulta, (area, data)).fetchone() is not None


def criar(apartamento: str, area: str, data: str) -> str | None:
    """Grava a reserva e devolve o código, ou None se a área já está ocupada na data."""
    codigo = f"RSV-{uuid.uuid4().hex[:12].upper()}"
    try:
        with transacao() as conexao:
            conexao.execute(
                "INSERT INTO reservas (codigo, apartamento, area, data) VALUES (?, ?, ?, ?)",
                (codigo, apartamento, area, data),
            )
    except sqlite3.IntegrityError:
        return None
    return codigo


def cancelar(apartamento: str, area: str, data: str) -> str | None:
    """Cancela a reserva do próprio apartamento; a linha fica, e o código não se repete."""
    with transacao() as conexao:
        linha = conexao.execute(
            "UPDATE reservas SET ativa = 0 "
            "WHERE apartamento = ? AND area = ? AND data = ? AND ativa = 1 RETURNING codigo",
            (apartamento, area, data),
        ).fetchone()
        return linha["codigo"] if linha else None
