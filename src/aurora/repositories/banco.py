import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager

from aurora.config import pasta_var
from aurora.repositories.condominio import ler

ESQUEMA = (
    """CREATE TABLE IF NOT EXISTS reservas (
        codigo TEXT PRIMARY KEY,
        apartamento TEXT NOT NULL,
        area TEXT NOT NULL,
        data TEXT NOT NULL,
        ativa INTEGER NOT NULL DEFAULT 1
    )""",
    # Exclusividade no instante da gravação: o banco recusa a segunda reserva ativa.
    """CREATE UNIQUE INDEX IF NOT EXISTS uma_reserva_ativa_por_area_e_data
        ON reservas (area, data) WHERE ativa = 1""",
    """CREATE TABLE IF NOT EXISTS visitantes (
        apartamento TEXT NOT NULL,
        nome TEXT NOT NULL,
        data TEXT NOT NULL
    )""",
)


@contextmanager
def transacao() -> Iterator[sqlite3.Connection]:
    conexao = sqlite3.connect(pasta_var() / "condominio.db", timeout=10, autocommit=False)
    conexao.row_factory = sqlite3.Row
    try:
        with conexao:
            yield conexao
    finally:
        conexao.close()


def inicializar() -> None:
    """Cria o banco e carrega os dados iniciais só se ele ainda não existe."""
    pasta_var().mkdir(parents=True, exist_ok=True)
    with transacao() as conexao:
        existe = conexao.execute("SELECT 1 FROM sqlite_master WHERE name = 'reservas'").fetchone()
        for comando in ESQUEMA:
            conexao.execute(comando)
        if not existe:
            _semear(conexao)


def restaurar() -> None:
    """Volta reservas e visitantes ao estado de dados/. As sessões são mantidas."""
    inicializar()
    with transacao() as conexao:
        conexao.execute("DELETE FROM reservas")
        conexao.execute("DELETE FROM visitantes")
        _semear(conexao)


def _semear(conexao: sqlite3.Connection) -> None:
    conexao.executemany(
        "INSERT INTO reservas (codigo, apartamento, area, data) "
        "VALUES (:codigo, :apartamento, :area, :data)",
        ler("reservas.json"),
    )
    conexao.executemany(
        "INSERT INTO visitantes (apartamento, nome, data) VALUES (:apartamento, :nome, :data)",
        ler("visitantes.json"),
    )
