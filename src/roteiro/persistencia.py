"""Histórico local em SQLite. Entradas, parâmetros e resultados usam valores JSON."""
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile

from roteiro import contratos


def _abrir_banco():
    conexao = sqlite3.connect(contratos.ARQ_BANCO)
    try:
        conexao.execute("""
            CREATE TABLE IF NOT EXISTS execucoes (
                id INTEGER PRIMARY KEY,
                data_hora TEXT NOT NULL,
                entrada TEXT NOT NULL,
                parametros TEXT NOT NULL,
                resultado TEXT NOT NULL
            )
        """)
    except sqlite3.Error:
        conexao.close()
        raise
    return conexao


def salvar_execucao(entrada: dict, parametros: dict, resultado: dict) -> int:
    """Salva o cenário, método e semente de entrada e a resposta integral de otimizar()."""
    campos = [json.dumps(valor, ensure_ascii=False, allow_nan=False)
              for valor in (entrada, parametros, resultado)]
    agora = datetime.now(timezone.utc).isoformat()
    with closing(_abrir_banco()) as banco, banco:
        cursor = banco.execute(
            "INSERT INTO execucoes (data_hora, entrada, parametros, resultado) VALUES (?, ?, ?, ?)",
            (agora, *campos),
        )
        return cursor.lastrowid


def listar_execucoes() -> list[dict]:
    """Retorna o histórico mais recente primeiro, com os documentos JSON decodificados."""
    with closing(_abrir_banco()) as banco:
        linhas = banco.execute(
            "SELECT id, data_hora, entrada, parametros, resultado FROM execucoes ORDER BY id DESC"
        )
        return [
            {"id": id_, "data_hora": data, "entrada": json.loads(entrada),
             "parametros": json.loads(parametros), "resultado": json.loads(resultado)}
            for id_, data, entrada, parametros, resultado in linhas
        ]


def exportar_execucoes(caminho) -> None:
    """Exporta a lista completa como JSON UTF-8 e substitui o destino após a escrita."""
    destino = Path(caminho)
    banco = Path(contratos.ARQ_BANCO)
    if destino.resolve() == banco.resolve() or (destino.exists() and banco.exists() and destino.samefile(banco)):
        raise ValueError("Escolha um arquivo de exportação diferente do banco.")
    historico = listar_execucoes()
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=destino.parent, delete=False) as arquivo:
        temporario = Path(arquivo.name)
    try:
        temporario.write_text(json.dumps(historico, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temporario.replace(destino)
    finally:
        temporario.unlink(missing_ok=True)
