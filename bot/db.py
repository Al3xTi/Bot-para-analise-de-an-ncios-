"""Banco de dados local (SQLite) do bot.

Tabelas:
- anuncios: um registro por anúncio de concorrente
- fotos:    uma "foto" por anúncio por dia (ativo, variações, vendidos)
- fichas:   análise da IA de cada anúncio
- versoes:  versões Mormaii geradas a partir de cada anúncio
"""
import json
import sqlite3
from datetime import date
from pathlib import Path

CAMINHO = Path(__file__).resolve().parent.parent / "dados" / "bot.db"

ESQUEMA = """
CREATE TABLE IF NOT EXISTS anuncios (
    id          TEXT PRIMARY KEY,
    empresa     TEXT NOT NULL,
    plataforma  TEXT NOT NULL,
    descricao   TEXT NOT NULL,
    inicio      TEXT,
    fim         TEXT,
    variacoes   INTEGER DEFAULT 1,
    plataformas INTEGER DEFAULT 1,
    link        TEXT DEFAULT '',
    preco       REAL DEFAULT 0,
    ativo       INTEGER DEFAULT 1,
    midia_url   TEXT DEFAULT '',
    exemplo     INTEGER DEFAULT 0,
    criado      TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS fotos (
    anuncio   TEXT NOT NULL,
    data      TEXT NOT NULL,
    ativo     INTEGER,
    variacoes INTEGER,
    vendidos  INTEGER,
    PRIMARY KEY (anuncio, data)
);
CREATE TABLE IF NOT EXISTS fichas (
    anuncio TEXT PRIMARY KEY,
    json    TEXT NOT NULL,
    criado  TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS versoes (
    anuncio TEXT PRIMARY KEY,
    json    TEXT NOT NULL,
    criado  TEXT DEFAULT CURRENT_TIMESTAMP
);
"""


def conectar() -> sqlite3.Connection:
    CAMINHO.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(CAMINHO)
    con.row_factory = sqlite3.Row
    con.executescript(ESQUEMA)
    return con


def hoje() -> str:
    return date.today().isoformat()


def salvar_anuncio(con, ad: dict) -> None:
    """Insere o anúncio ou atualiza os campos que mudam (variações, ativo...)."""
    existente = con.execute("SELECT * FROM anuncios WHERE id = ?", (ad["id"],)).fetchone()
    if existente is None:
        campos = ["id", "empresa", "plataforma", "descricao", "inicio", "fim", "variacoes",
                  "plataformas", "link", "preco", "ativo", "midia_url", "exemplo"]
        valores = [ad.get(c) for c in campos]
        valores[campos.index("inicio")] = ad.get("inicio") or hoje()
        con.execute(f"INSERT INTO anuncios ({','.join(campos)}) VALUES ({','.join('?' * len(campos))})", valores)
    else:
        mudancas = {k: ad[k] for k in ("descricao", "variacoes", "plataformas", "preco", "ativo", "fim", "link", "midia_url")
                    if ad.get(k) not in (None, "")}
        if mudancas:
            sets = ", ".join(f"{k} = ?" for k in mudancas)
            con.execute(f"UPDATE anuncios SET {sets} WHERE id = ?", [*mudancas.values(), ad["id"]])
    con.commit()


def salvar_foto(con, anuncio: str, ativo: bool, variacoes: int, vendidos=None, data: str | None = None) -> None:
    con.execute(
        "INSERT OR REPLACE INTO fotos (anuncio, data, ativo, variacoes, vendidos) VALUES (?, ?, ?, ?, ?)",
        (anuncio, data or hoje(), int(ativo), variacoes, vendidos),
    )
    con.commit()


def anuncios(con) -> list[dict]:
    return [dict(r) for r in con.execute("SELECT * FROM anuncios")]


def anuncio(con, id_: str) -> dict | None:
    r = con.execute("SELECT * FROM anuncios WHERE id = ?", (id_,)).fetchone()
    return dict(r) if r else None


def fotos(con, anuncio_id: str) -> list[dict]:
    return [dict(r) for r in con.execute("SELECT * FROM fotos WHERE anuncio = ? ORDER BY data", (anuncio_id,))]


def salvar_json(con, tabela: str, anuncio_id: str, dados) -> None:
    con.execute(f"INSERT OR REPLACE INTO {tabela} (anuncio, json) VALUES (?, ?)",
                (anuncio_id, json.dumps(dados, ensure_ascii=False)))
    con.commit()


def ler_json(con, tabela: str, anuncio_id: str):
    r = con.execute(f"SELECT json FROM {tabela} WHERE anuncio = ?", (anuncio_id,)).fetchone()
    return json.loads(r["json"]) if r else None


def remover(con, anuncio_id: str) -> None:
    for t in ("fotos", "fichas", "versoes"):
        con.execute(f"DELETE FROM {t} WHERE anuncio = ?", (anuncio_id,))
    con.execute("DELETE FROM anuncios WHERE id = ?", (anuncio_id,))
    con.commit()
